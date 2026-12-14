"""Reference interpreter for VCL 0.1 and the VCL 0.2 value functions (milestone M3).

run_tests(text) -> list of TestResult. Executes the spec's OP tree on fixture workbooks built by
vcl_fixtures, with the meanings defined in vcl/semantics.py, and evaluates every TEST.
Error model: a failed PRE logs once, changes nothing and returns -1; a runtime error logs once
and returns -2 (Functions).
"""
import datetime as dt
import fnmatch
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from lark import Token, Tree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "vcl"))
import semantics as S  # noqa: E402
from errcodes import coded  # noqa: E402
from vcl_fixtures import (EXCEL_SANDBOX_MAX, Formula, MAX_FILE_PATH, MAX_FOLDER_PATH, SANDBOX, MockFS,  # noqa: E402
                          Sheet, build_folders, build_workbooks, col_number)
from vcl_parse import parse  # noqa: E402


class VclError(Exception):
    pass


class _Return(Exception):
    def __init__(self, value):
        self.value = value


class _Exit(Exception):
    pass


class _Skip(Exception):
    """SKIP_IF: go on with the next pass of the innermost loop."""


class _Break(Exception):
    """EXIT_LOOP_IF: leave the innermost loop."""


@dataclass
class Rng:
    sheet: Sheet
    r1: int
    c1: int
    r2: int
    c2: int

    def cells(self):
        for r in range(self.r1, self.r2 + 1):
            for c in range(self.c1, self.c2 + 1):
                yield r, c


class FDict:
    """Dictionary with S10 keys: canonical text, case ignored; keeps the first spelling."""
    def __init__(self):
        self.items = {}

    def key(self, k):
        return S.dict_key(k)

    def exists(self, k):
        return self.key(k) in self.items

    def get(self, k):
        return self.items.get(self.key(k), (None, None))[1]

    def put(self, k, v):
        kk = self.key(k)
        orig = self.items[kk][0] if kk in self.items else S.text_of(k)
        self.items[kk] = (orig, v)

    def keys(self):
        return [orig for orig, _ in self.items.values()]


class Arr:
    """A 2-D array from READ_ARRAY: 1-based rows and columns, as Range.Value gives them (D36)."""

    def __init__(self, rows, cols, data):
        self.rows, self.cols, self.data = rows, cols, data   # data: {(row, col): value}

    def check(self, r, c):
        if not (1 <= r <= self.rows and 1 <= c <= self.cols):
            raise VclError(coded(f"subscript out of range (VBA error 9): ARR({r}, {c}) of a {self.rows} x {self.cols} array", "R001"))

    def get(self, r, c):
        self.check(r, c)
        return self.data.get((r, c))

    def set(self, r, c, v):
        self.check(r, c)
        self.data[(r, c)] = v


class Book:
    """THIS_BOOK and ACTIVE_BOOK in a TEST: the fixture workbook, its sheets in FIXTURE order."""

    def __init__(self, sheets):
        self.sheets = sheets   # name -> Sheet

    def sheet(self, name):
        for key, sh in self.sheets.items():
            if key.casefold() == S.text_of(name).casefold():   # Worksheets("name") ignores case
                return sh
        raise VclError(coded(f"subscript out of range (VBA error 9): no sheet {S.text_of(name)!r} in the workbook", "R002"))

    def exists(self, name):
        """SHEET_EXISTS: a sheet of that name, case ignored as Excel does."""
        return any(key.casefold() == S.text_of(name).casefold() for key in self.sheets)

    def add(self, name, after=None):
        """ADD_SHEET (D40): a new empty sheet after `after` (else after the last one). A bad name or one
        already used is an error before anything is added. The dict is changed in place, so the TEST's
        state and assertions see the new sheet."""
        text = S.text_of(name)
        if not S.sheet_name_ok(text):
            raise VclError(coded(f"Excel error 1004: ADD_SHEET: {text!r} is not a valid sheet name (S23)", "R003"))
        if self.exists(text):
            raise VclError(coded(f"Excel error 1004: ADD_SHEET: a sheet named {text!r} already exists", "R004"))
        items = list(self.sheets.items())
        at = len(items) if after is None else next((i + 1 for i, (_, sh) in enumerate(items) if sh is after), None)
        if at is None:
            raise VclError(coded("Excel error 1004: ADD_SHEET: after= is not a sheet of this workbook", "R005"))
        new = Sheet(text)
        items.insert(at, (text, new))
        self.sheets.clear()
        self.sheets.update(items)
        return new

    def copy(self, src, name, after=None):
        """COPY_SHEET (D41): a copy of src (values, fills and number formats) with this name, placed as
        ADD_SHEET places a sheet, and checked the same way before anything is copied."""
        if not any(sh is src for sh in self.sheets.values()):
            raise VclError(coded("COPY_SHEET: the sheet to copy is not in this TEST's workbook", "R006"))
        new = self.add(name, after)
        new.cells, new.fills, new.formats = dict(src.cells), dict(src.fills), dict(src.formats)
        new.hidden = set(src.hidden)
        new.merged = list(src.merged)
        if src.origins is not None:   # an uploaded sheet's copy (D87): its cells come from the same uploaded cells
            new.origins, new.copy_of = dict(src.origins), src.name
        return new


EXCEL_ROWS, EXCEL_COLS = 1048576, 16384   # the size of an Excel 2016 sheet (XFD1048576)
A1_REF = re.compile(r"\$?([A-Za-z]{1,3})\$?(\d+)(?::\$?([A-Za-z]{1,3})\$?(\d+))?")


def a1_range(sheet, ref):
    """RANGE(ws, "B2") or RANGE(ws, "B2:D9") (D36). Other refs stop the TEST with a clear message."""
    m = A1_REF.fullmatch(S.text_of(ref).strip())
    if not m:
        raise VclError(coded(f"RANGE {S.text_of(ref)!r}: the interpreter reads a cell (\"B2\") or a block (\"B2:D9\") only", "R007"))
    c1, r1 = col_number(m.group(1).upper()), int(m.group(2))
    c2, r2 = (col_number(m.group(3).upper()), int(m.group(4))) if m.group(3) else (c1, r1)
    if min(r1, r2, c1, c2) < 1 or max(r1, r2) > EXCEL_ROWS or max(c1, c2) > EXCEL_COLS:
        raise VclError(coded(f"RANGE {S.text_of(ref)!r}: outside an Excel sheet (rows 1 to {EXCEL_ROWS}, columns A to XFD); "
                       "Excel error 1004", "R008"))
    return Rng(sheet, min(r1, r2), min(c1, c2), max(r1, r2), max(c1, c2))


def opts_of(args):
    return {str(a.children[0]): a.children[1] for a in args if isinstance(a, Tree) and a.data == "option"}


def pos_of(args):
    return [a for a in args if not (isinstance(a, Tree) and a.data == "option")]


def call_args(call):
    return call.children[1].children if len(call.children) > 1 else []


# ---------- VCL 0.3 file ops on the mock file system (E11, router Phase 2) ----------
WILDCARDS = "*?"        # FSO reads them as patterns, so a path with one is never used


def ascii_path(path):
    """READ_TEXT and WRITE_TEXT (D48): VBA's Open reads a path through the PC's code page, so a path
    with any character outside printable ASCII is a Bad name, the same on every PC."""
    return all(32 <= ord(ch) <= 126 for ch in path)


def make_folder(fs, root, path):
    """MAKE_FOLDER's status (E11). It makes the folder and every missing folder between it and its
    root, never the root itself, and checks the whole way down before making anything."""
    if not path or not root or any(ch in path for ch in WILDCARDS):
        return "Bad name"
    if len(path) > MAX_FOLDER_PATH:
        return "Too long"
    entry = fs.get(path)
    if entry is not None:
        return "Exists" if entry["kind"] == "folder" else "Blocked by file"
    if not path.casefold().startswith(root.casefold() + "\\"):
        return "Bad name"
    if not fs.is_folder(root):
        return "No folder"
    levels, cur = [], root
    for part in path[len(root) + 1:].split("\\"):
        cur += "\\" + part
        levels.append(cur)
        if fs.is_file(cur):
            return "Blocked by file"
    for level in levels:
        fs.add_folder(level)
    return "Created"


def list_files(fs, root, folder, pattern):
    """LIST_FILES (D44): S24 on the files directly in the folder. A bad, missing or too long folder
    gives an empty list, as ForgeListFiles does: listing never fails and changes nothing."""
    root = root.rstrip("\\")
    if not folder or len(folder) > MAX_FOLDER_PATH or any(ch in folder for ch in WILDCARDS):
        return []
    if folder.casefold() != root.casefold() and not folder.casefold().startswith(root.casefold() + "\\"):
        return []
    if not fs.is_folder(folder):
        return []
    return S.list_files(fs.files_in(folder), pattern)


def read_text(fs, root, path):
    """READ_TEXT (D45): (status, text), in ForgeReadText's order; the text is "" unless Read."""
    if not path or any(ch in path for ch in WILDCARDS) or not ascii_path(path):
        return "Bad name", ""
    if len(path) > MAX_FILE_PATH:
        return "Too long", ""
    if not path.casefold().startswith(root.rstrip("\\").casefold() + "\\"):
        return "Bad name", ""
    if not fs.is_file(path):
        return "Missing", ""
    if fs.get(path)["size"] > S.TEXT_MAX:
        return "Too big", ""
    if fs.get(path)["locked"]:
        return "Locked", ""
    text = S.file_text(fs.text_of(path))
    return ("Not text", "") if text is None else ("Read", text)


def write_text(fs, root, path, text):
    """WRITE_TEXT (D45): a new file holding exactly text, never over anything; ForgeWriteText's order."""
    if not path or any(ch in path for ch in WILDCARDS) or not ascii_path(path):
        return "Bad name"
    if len(path) > MAX_FILE_PATH:
        return "Too long"
    if not path.casefold().startswith(root.rstrip("\\").casefold() + "\\"):
        return "Bad name"
    if not S.text_ok(text):
        return "Not text"
    if "\\" not in path or not fs.is_folder(path.rsplit("\\", 1)[0]):
        return "No folder"
    entry = fs.get(path)
    if entry is not None and (entry["kind"] == "folder" or entry["size"] != len(text)):
        return "Conflict"
    if entry is not None:   # a file of the same size: read it, as ForgeWriteText does
        if entry["locked"]:
            return "Locked"
        return "Already there" if fs.text_of(path) == text else "Conflict"
    fs.add_file(path, len(text), text=text)
    return "Written"


def copy_file(fs, src, dst):
    """COPY_FILE's status (E11). One attempt; it never overwrites, deletes or makes folders."""
    if not src or not dst or any(ch in src + dst for ch in WILDCARDS):
        return "Bad name"
    if len(src) > MAX_FILE_PATH or len(dst) > MAX_FILE_PATH:
        return "Too long"
    source = fs.get(src)
    if source is None or source["kind"] != "file":
        return "Missing"
    if "\\" not in dst or not fs.is_folder(dst.rsplit("\\", 1)[0]):
        return "No folder"
    target = fs.get(dst)
    if target is not None:
        return "Already there" if target["kind"] == "file" and target["size"] == source["size"] else "Conflict"
    if source["locked"]:
        return "Locked"
    fs.add_file(dst, source["size"])
    return "Copied"


def value(sh, r, c):
    """A cell's value for an op. A formula has no value here: only an Excel run can prove what it gives."""
    v = sh.get(r, c)
    if isinstance(v, Formula) and sh.read_only:   # D114: nothing can change a workbook read with read=, so Excel's
        if v.saved is None:                        # saved value is the cell's value
            raise VclError(coded(f"{sh.name}!{_letters(c)}{r} holds a formula ({v.text}) with no saved value: open the "
                                 "workbook in Excel and save it, so the value is there", "R057"))
        return v.saved
    if isinstance(v, Formula):
        raise VclError(coded(f"{sh.name}!{_letters(c)}{r} holds a formula ({v.text}), which the interpreter can't "
                       "calculate: a TEST checks it with FORMULA(...)", "R009"))
    return v


def cell_text(v):
    """A cell's text in the TEST state: a formula's own text, any other value as S6 text."""
    return v.text if isinstance(v, Formula) else S.text_of(v)


def merge_of(sh, r, c):
    """The merged range (row1, col1, row2, col2) that holds this cell, or None (VCL 0.7, D113)."""
    for m in sh.merged:
        if m[0] <= r <= m[2] and m[1] <= c <= m[3]:
            return m
    return None


def check_write(sh, cells):
    """D113: a value written inside a merged range must go to its top-left cell. Excel would refuse it, or keep the
    value where nobody sees it, so the run stops (ForgeMergeCheck in VBA)."""
    for r, c in cells:
        m = merge_of(sh, r, c)
        if m and (r, c) != (m[0], m[1]):
            raise VclError(coded(f"{sh.name}!{_letters(c)}{r} is inside the merged range "
                                 f"{_letters(m[1])}{m[0]}:{_letters(m[3])}{m[2]}: write its top-left cell "
                                 f"{_letters(m[1])}{m[0]}", "R052"))


def check_no_merges(sh, op):
    """D113: a row op on a sheet with merged ranges would cut a merged block in Excel, so the run stops
    (ForgeNoMerges in VBA)."""
    if sh.merged:
        raise VclError(coded(f"{op} on {sh.name}, which has merged cells: Excel would cut a merged block", "R053"))


def merge(sh, r1, c1, r2, c2):
    """MERGE (D113): merge a block of two or more cells. The same block again changes nothing (a re-run is safe);
    a value outside the top-left cell (Excel would drop it) or an overlap with another merged range stops the run."""
    block = (r1, c1, r2, c2)
    if (r1, c1) == (r2, c2):
        raise VclError(coded(f"MERGE needs two or more cells, got {_letters(c1)}{r1}", "R054"))
    if block in sh.merged:
        return
    for m in sh.merged:
        if not (m[2] < r1 or m[0] > r2 or m[3] < c1 or m[1] > c2):
            raise VclError(coded(f"MERGE {_letters(c1)}{r1}:{_letters(c2)}{r2} overlaps the merged range "
                                 f"{_letters(m[1])}{m[0]}:{_letters(m[3])}{m[2]}", "R055"))
    for r in range(r1, r2 + 1):
        for c in range(c1, c2 + 1):
            if (r, c) != (r1, c1) and sh.get(r, c) is not None:
                raise VclError(coded(f"MERGE {_letters(c1)}{r1}:{_letters(c2)}{r2}: {_letters(c)}{r} holds a value, "
                                     "which Excel would drop", "R056"))
    sh.merged.append(block)


def delete_row(sh, row):
    """Delete a whole sheet row: the rows below move up, with their fills, formats and hidden state."""
    sh.cells = {(r - (r > row), c): v for (r, c), v in sh.cells.items() if r != row}
    sh.fills = {(r - (r > row), c): v for (r, c), v in sh.fills.items() if r != row}
    sh.formats = {(r - (r > row), c): v for (r, c), v in sh.formats.items() if r != row}
    sh.hidden = {r - (r > row) for r in sh.hidden if r != row}
    if sh.origins is not None:
        sh.origins = {(r - (r > row), c): v for (r, c), v in sh.origins.items() if r != row}


MAX_CALL_DEPTH = 20   # the validator refuses CALL cycles (D49); this only guards the interpreter


def proc_name(task):
    """A TASK's "module.Proc", as CALL and SIG write it."""
    found = {k["key"]: str(k["tree"].children[0]) for k in task["keys"]
             if k["key"] in ("MODULE", "PROC") and k["tree"] is not None}
    return f"{found.get('MODULE', '')}.{found.get('PROC', '')}"


def params_of(task):
    """A TASK's ARGS as [(name, VBA type)]."""
    return [(str(p.children[0]), str(p.children[1])) for k in task["keys"] if k["key"] == "ARGS" and k["tree"] is not None
            for p in k["tree"].children]


class Machine:
    def __init__(self, spec, bound_args, log, today=None, fs=None, book=None, procs=None, depth=0):
        self.spec = spec
        self.procs = procs or {}   # a BUILD's procedures, "module.Proc" -> TASK (D49)
        self.depth = depth
        self.log = log
        self.book = book if isinstance(book, Book) else Book(book if book is not None else {})
        self.messages = []   # LOG and MSG texts: never errors, never part of ERROR_COUNT (D36)
        self.fs = fs if fs is not None else MockFS()
        self.args = bound_args
        self.today = today or dt.date.today()
        self.vars = {}
        self.types = {}
        self.proc = ""
        self.pre_failed = False
        self.file_paths = []   # (path, its length limit) for every file op (D30)
        self.kind = "Sub"
        self.ret = None
        for k in spec["keys"]:
            t = k["tree"]
            if t is None:
                continue
            if k["key"] == "PROC":
                self.proc = str(t.children[0])
            elif k["key"] == "KIND":
                self.kind = str(t.children[0])
            elif k["key"] == "RET":
                self.ret = str(t.children[0])
            elif k["key"] == "VAR":
                name, typ = str(t.children[0]), str(t.children[1])
                self.types[name] = typ
                self.vars[name] = {"Long": 0, "Double": 0.0, "String": "", "Boolean": False,
                                   "Dictionary": FDict(), "Collection": []}.get(typ)

    # ---------- expressions ----------
    def ev(self, t):
        if isinstance(t, Token):
            k = t.type
            if k == "NUMBER":
                return S.to_number(str(t))
            if k == "STRING":
                return str(t)[1:-1].replace('""', '"')
            if k == "COLOR":
                return str(t).upper()
            if k == "ARG":
                return self.args[str(t)[1:]]
            name = str(t)
            if name == "TODAY":
                return self.today
            if name == "NOW":
                return dt.datetime.combine(self.today, dt.datetime.now().time())
            if name in ("TRUE", "FALSE"):
                return name == "TRUE"
            if name in ("THIS_BOOK", "ACTIVE_BOOK"):
                return self.book
            if name == "NOTHING":
                return None
            if name == "ACTIVE_SHEET":
                raise VclError(coded("ACTIVE_SHEET depends on what was active in Excel: pass the sheet as an argument", "R010"))
            if name in self.vars:
                return self.vars[name]
            return name  # an option word such as up, sum, desc
        d = t.data
        if d == "call":
            return self.ev_call(t)
        if d == "not_op":
            return not self.ev(t.children[0])
        if d == "and_expr":
            vals = [self.ev(c) for c in t.children]   # VBA evaluates every side
            return all(vals)
        if d == "or_expr":
            vals = [self.ev(c) for c in t.children]
            return any(vals)
        if d == "neg":
            return -self.num(self.ev(t.children[0]))
        if d == "concat":
            return "".join(S.text_of(self.ev(c)) for c in t.children)
        if d in ("sum", "product"):
            cur = self.ev(t.children[0])
            for i in range(1, len(t.children), 2):
                cur = self.arith(cur, str(t.children[i]), self.ev(t.children[i + 1]))
            return cur
        if d == "comparison":
            a, op, b = self.ev(t.children[0]), str(t.children[1]), self.ev(t.children[2])
            return self.compare(a, op, b)
        raise VclError(coded(f"can't evaluate {d}", "R011"))

    def index(self, v):
        """A row or column number. Excel raises error 1004 for anything below 1."""
        n = int(self.num(v))
        if n < 1:
            raise VclError(coded("Excel error 1004: row or column number below 1", "R012"))
        return n

    def num(self, v):
        if isinstance(v, (dt.date, dt.datetime)):
            return v
        if S.is_number(v):
            return S.to_number(v)
        raise VclError(coded(f"type mismatch: {S.text_of(v)!r} is not a number", "R013"))

    def arith(self, a, op, b):
        a, b = self.num(a), self.num(b)
        if isinstance(a, dt.date) and not isinstance(b, dt.date):
            return a + dt.timedelta(days=b) if op == "+" else a - dt.timedelta(days=b)
        if isinstance(a, dt.date) and isinstance(b, dt.date) and op == "-":
            return (a - b).days
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if b == 0:
            raise VclError(coded("division by zero", "R014"))
        return a / b

    def compare(self, a, op, b):
        if op in ("=", "<>"):
            eq = S.equals(a, b) if not (isinstance(a, str) or isinstance(b, str)) or True else None
            return eq if op == "=" else not eq
        if isinstance(a, str) and isinstance(b, str):   # S26 (D94): text numbers as numbers, else text
            x, y = S.order(a, b), 0
        else:
            x, y = self.num(a), self.num(b)
        return {"<": x < y, ">": x > y, "<=": x <= y, ">=": x >= y}[op]

    def target(self, t):
        """A range used as the target of SET_VALUE, CLEAR, FORMAT, SORT."""
        v = self.ev_call(t, as_target=True) if isinstance(t, Tree) and t.data == "call" else self.ev(t)
        if v is None:   # NOTHING, as FIND gives when no cell matches
            raise VclError(coded("object variable not set (VBA error 91): the range is NOTHING; test it with IS_NOTHING first", "R015"))
        if not isinstance(v, Rng):
            raise VclError(coded("expected a range", "R016"))
        return v

    def ev_call(self, t, as_target=False):
        name = str(t.children[0])
        args = call_args(t)
        pos = pos_of(args)
        e = self.ev
        if name == "CELL":
            sh, r, c = e(pos[0]), self.index(e(pos[1])), self.index(e(pos[2]))
            return Rng(sh, r, c, r, c) if as_target else value(sh, r, c)
        if name == "ROW_RANGE":
            sh = e(pos[0])
            r, c1, c2 = self.index(e(pos[1])), self.index(e(pos[2])), self.index(e(pos[3]))
            return Rng(sh, r, min(c1, c2), r, max(c1, c2))
        if name == "USED_RANGE":
            sh = e(pos[0])
            return Rng(sh, 1, 1, sh.max_row(), sh.max_col())
        if name == "BLOCK":   # VCL 0.7 (D113): from (row1, col1) to (row2, col2), corners in any order
            sh = e(pos[0])
            r1, c1, r2, c2 = (self.index(e(p)) for p in pos[1:5])
            return Rng(sh, min(r1, r2), min(c1, c2), max(r1, r2), max(c1, c2))
        if name == "COL":
            sh = e(pos[0])
            return S.col([value(sh, 1, c) for c in range(1, sh.max_col() + 1)], e(pos[1]))
        if name == "LASTROW":
            sh, c = e(pos[0]), self.index(e(pos[1]))
            return S.last_row([sh.get(r, c) for r in range(1, sh.max_row() + 1)])
        if name == "LASTCOL":
            sh, r = e(pos[0]), self.index(e(pos[1]))
            return S.last_row([sh.get(r, c) for c in range(1, sh.max_col() + 1)])
        if name == "TRIM":
            return S.trim(e(pos[0]))
        if name == "UPPER":
            return S.upper(e(pos[0]))
        if name == "LOWER":
            return S.lower(e(pos[0]))
        if name == "LEN":
            return S.length(e(pos[0]))
        if name == "LEFT":
            return S.left(e(pos[0]), self.num(e(pos[1])))
        if name == "RIGHT":
            return S.right(e(pos[0]), self.num(e(pos[1])))
        if name == "IS_EMPTY":
            return S.is_empty(e(pos[0]))
        if name == "IS_NUMBER":
            return S.is_number(e(pos[0]))
        if name == "IS_DATE":
            return S.is_date(e(pos[0]))
        if name == "SAME":
            return S.same(e(pos[0]), e(pos[1]))
        if name == "CLEAN_TEXT":
            return S.clean_text(e(pos[0]))
        if name == "IS_ERROR":
            return S.is_error(e(pos[0]))
        if name == "PARSE_DATE":
            return S.parse_date(e(pos[0]), e(pos[1]))
        if name == "IIF":
            cond, a, b = e(pos[0]), e(pos[1]), e(pos[2])   # VBA's IIf evaluates both values
            return S.iif(cond, a, b)
        if name == "MOD":
            a, b = self.num(e(pos[0])), self.num(e(pos[1]))
            if b == 0:
                raise VclError(coded("division by zero", "R017"))
            return S.mod(a, b)
        if name == "AI_TEXT":   # VCL 0.7 (D112): its text, nothing more
            return e(pos[0])
        if name == "NUMBER_TEXT":   # VCL 0.7 (D115), a DOCUMENT's
            return S.number_text(self.num(e(pos[0])), e(pos[1]))
        if name == "DATE_TEXT":
            return S.date_text(e(pos[0]), e(pos[1]))
        if name in ("ROUND", "ROUNDUP"):   # VCL 0.7 (S27)
            x, digits = self.num(e(pos[0])), int(self.num(e(pos[1])))
            return (S.round_up if name == "ROUNDUP" else S.round_half)(x, digits)
        if name in ("MIN", "MAX"):   # VCL 0.7 (S28)
            a, b = self.num(e(pos[0])), self.num(e(pos[1]))
            return S.smaller(a, b) if name == "MIN" else S.larger(a, b)
        if name == "SAFE_NAME":
            return S.safe_name(e(pos[0]))
        if name == "PATH_JOIN":
            return S.path_join(*[e(a) for a in pos])
        if name == "FOLDER_EXISTS":
            return self.fs.is_folder(S.text_of(e(pos[0])))
        if name == "EXISTS":
            return e(pos[0]).exists(e(pos[1]))
        if name == "COUNT":
            d = e(pos[0])
            return len(d.items) if isinstance(d, FDict) else len(d)
        if name == "KEYS":
            return e(pos[0]).keys()
        # rev 3 functions the compiler already compiled (VEP 0.4 Phase 1, D36)
        if name == "RANGE":
            return a1_range(e(pos[0]), e(pos[1]))
        if name == "SHEET":
            return e(pos[0]).sheet(e(pos[1]))
        if name == "SHEETS":
            return list(e(pos[0]).sheets.values())
        if name == "CELLS":
            rng = self.target(pos[0])
            return [value(rng.sheet, r, c) for r, c in rng.cells()]   # row by row, as For Each
        if name == "ARR":
            return e(pos[0]).get(self.index(e(pos[1])), self.index(e(pos[2])))
        if name == "ROWS":
            return e(pos[0]).rows
        if name == "COLS":
            return e(pos[0]).cols
        if name == "FILE_NAME":
            return S.file_name(e(pos[0]))
        if name == "FIND":   # S22: the first matching cell, row by row, or NOTHING (D39)
            rng = self.target(pos[0])
            cells = list(rng.cells())
            i = S.find([value(rng.sheet, r, c) for r, c in cells], e(pos[1]), str(opts_of(args).get("match", "whole")))
            return Rng(rng.sheet, *cells[i - 1], *cells[i - 1]) if i else None
        if name == "IS_NOTHING":
            return e(pos[0]) is None
        if name == "ROW_OF":   # VCL 0.5 (D55): the row of the range's first cell, as Range.Row
            rng = e(pos[0])
            if rng is None:   # VBA error 91: NOTHING has no row
                raise VclError(coded("ROW_OF(NOTHING): FIND found no cell; test it with IS_NOTHING first", "R018"))
            return rng.r1
        if name == "SHEET_EXISTS":   # VCL 0.4 (D40)
            return e(pos[0]).exists(e(pos[1]))
        if name == "ITEMS":   # what LIST_FILES gave, in its order (D44)
            return list(e(pos[0]))
        raise VclError(coded(f"{name} is not supported by the MVP interpreter", "R019"))

    # ---------- statements ----------
    def assign(self, name, value):
        typ = self.types.get(name)
        if typ == "Long" and not isinstance(value, bool):
            value = round(self.num(value)) if value is not None else 0   # VBA rounds half to even
        elif typ == "Double":
            value = float(self.num(value)) if value is not None else 0.0
        elif typ == "String":
            value = S.text_of(value)
        self.vars[name] = value

    def action(self, call):
        name = str(call.children[0])
        args = call_args(call)
        pos, opts = pos_of(args), opts_of(args)
        e = self.ev
        if name == "LET":
            self.assign(str(pos[0]), e(pos[1]))
        elif name == "SET_VALUE" and isinstance(pos[0], Tree) and str(pos[0].children[0]) == "ARR":
            ap = pos_of(call_args(pos[0]))
            e(ap[0]).set(self.index(e(ap[1])), self.index(e(ap[2])), e(pos[1]))
        elif name == "SET_VALUE":
            rng = self.target(pos[0])
            v = e(pos[1])
            check_write(rng.sheet, rng.cells())
            for r, c in rng.cells():
                rng.sheet.set(r, c, v)
        elif name == "MERGE":   # VCL 0.7 (D113)
            rng = self.target(pos[0])
            merge(rng.sheet, rng.r1, rng.c1, rng.r2, rng.c2)
        elif name == "CLEAR":
            rng = self.target(pos[0])
            what = str(opts["what"]) if "what" in opts else "all"
            if what in ("all", "contents"):
                check_write(rng.sheet, rng.cells())
            for r, c in rng.cells():
                if what in ("all", "contents"):
                    rng.sheet.set(r, c, None)
                if what in ("all", "formats"):
                    rng.sheet.fills.pop((r, c), None)
                    rng.sheet.formats.pop((r, c), None)
                    origins = rng.sheet.origins
                    if origins is not None and (r, c) in origins:   # D87: the copy drops the cell's own style too
                        origins[(r, c)] = origins[(r, c)][:3] + (False,)
        elif name == "FORMAT":
            rng = self.target(pos[0])
            for r, c in rng.cells():
                if "fill" in opts:
                    f = e(opts["fill"])
                    if str(f).lower() == "none":
                        rng.sheet.fills.pop((r, c), None)
                    elif str(f).startswith("#"):
                        rng.sheet.fills[(r, c)] = str(f).upper()
                    else:
                        rng.sheet.fills[(r, c)] = S.FILL_COLORS[str(f).lower()]
                if "numfmt" in opts:
                    rng.sheet.formats[(r, c)] = e(opts["numfmt"])
        elif name == "WRITE_ROW":
            sh, r = e(pos[0]), self.index(e(pos[1]))
            c = self.index(e(opts["col"])) if "col" in opts else 1
            values = [e(a) for a in pos[2:]]
            check_write(sh, [(r, c + i) for i in range(len(values))])
            for i, v in enumerate(values):
                sh.set(r, c + i, v)
        elif name == "COPY_ROW":
            src, r, dst, r2 = e(pos[0]), self.index(e(pos[1])), e(pos[2]), self.index(e(pos[3]))
            n = self.index(e(opts["cols"]))
            check_write(dst, [(r2, c) for c in range(1, n + 1)])
            for c in range(1, n + 1):
                dst.set(r2, c, value(src, r, c))
        elif name == "INSERT_ROW":   # a new empty row, no fill, no number format (D36)
            sh, row = e(pos[0]), self.index(e(pos[1]))
            check_no_merges(sh, "INSERT_ROW")
            sh.cells = {(r + (r >= row), c): v for (r, c), v in sh.cells.items()}
            sh.fills = {(r + (r >= row), c): v for (r, c), v in sh.fills.items()}
            sh.formats = {(r + (r >= row), c): v for (r, c), v in sh.formats.items()}
            sh.hidden = {r + (r >= row) for r in sh.hidden}   # the new row is visible (ForgeInsertRow)
            if sh.origins is not None:
                sh.origins = {(r + (r >= row), c): v for (r, c), v in sh.origins.items()}
        elif name == "READ_ARRAY":   # always 2-D and 1-based, even for one cell (ForgeReadArray)
            rng = self.target(pos[0])
            data = {(r - rng.r1 + 1, c - rng.c1 + 1): value(rng.sheet, r, c) for r, c in rng.cells()}
            self.assign(str(opts["into"]), Arr(rng.r2 - rng.r1 + 1, rng.c2 - rng.c1 + 1, data))
        elif name == "WRITE_ARRAY":   # from the top-left cell of to=; text stays text (S17)
            arr, top = e(pos[0]), self.target(opts["to"])
            check_write(top.sheet, [(top.r1 + r - 1, top.c1 + c - 1) for r in range(1, arr.rows + 1)
                                    for c in range(1, arr.cols + 1)])
            for r in range(1, arr.rows + 1):
                for c in range(1, arr.cols + 1):
                    top.sheet.set(top.r1 + r - 1, top.c1 + c - 1, arr.data.get((r, c)))
        elif name in ("LOG", "MSG"):
            self.messages.append((name, S.text_of(e(pos[0]))))
        elif name == "DELETE_ROW":
            check_no_merges(e(pos[0]), "DELETE_ROW")
            delete_row(e(pos[0]), int(e(pos[1])))
        elif name == "DEDUPE":   # S21: keep the first row of each key, delete the later whole rows (D38)
            rng, cols = self.target(pos[0]), opts["cols"]
            check_no_merges(rng.sheet, "DEDUPE")
            items = cols.children if isinstance(cols, Tree) and cols.data == "list_lit" else [cols]
            keys = [int(self.num(e(c))) for c in items]
            first = rng.r1 + (1 if str(opts.get("header", "yes")) == "yes" else 0)
            bad = [c for c in keys if not 1 <= c <= EXCEL_COLS]
            if bad and first <= rng.r2:   # Excel reads a key cell only when there is a row to check
                raise VclError(coded(f"Excel error 1004: DEDUPE cols= column {bad[0]} is outside the sheet", "R020"))
            seen, doomed = set(), []
            for r in range(first, rng.r2 + 1):   # marked top down ...
                key = S.row_key([value(rng.sheet, r, c) for c in keys])
                if key is not None and key in seen:
                    doomed.append(r)
                elif key is not None:
                    seen.add(key)
            for r in reversed(doomed):   # ... deleted bottom up, as ForgeDedupe does
                delete_row(rng.sheet, r)
            if "into" in opts:   # VCL 0.5 (D55): how many rows it deleted
                self.assign(str(opts["into"]), len(doomed))
        elif name == "SET_FORMULA":   # D43: the formula text as written; the interpreter never calculates it
            rng, r1c1 = self.target(pos[0]), str(opts.get("style", "a1")) == "r1c1"
            cells = list(rng.cells())
            if len(cells) > 1 and not r1c1:
                raise VclError(coded("SET_FORMULA style=a1 on more than one cell: Excel shifts each relative reference, "
                               "which the interpreter doesn't model; write it with style=r1c1", "R021"))
            if any(rng.sheet.formats.get((r, c)) == "@" for r, c in cells):   # D48: Excel would keep it as text
                raise VclError(coded("SET_FORMULA on a cell formatted as Text (@): Excel would store the formula as "
                               "text, not as a formula", "R022"))
            check_write(rng.sheet, cells)
            for r, c in cells:
                rng.sheet.set(r, c, Formula(str(pos[1])[1:-1].replace('""', '"'), r1c1))
        elif name == "FILTER":   # D42: below the range's first row, a row stays visible when SAME, else hidden
            rng, crit = self.target(pos[0]), e(opts["crit"])
            check_no_merges(rng.sheet, "FILTER")
            col = self.index(e(opts["col"]))
            if col > EXCEL_COLS:
                raise VclError(coded(f"Excel error 1004: FILTER col= column {col} is beyond column XFD", "R023"))
            for r in range(rng.r1 + 1, rng.r2 + 1):
                if S.same(value(rng.sheet, r, col), crit):
                    rng.sheet.hidden.discard(r)
                else:
                    rng.sheet.hidden.add(r)
        elif name in ("ADD_SHEET", "COPY_SHEET"):   # VCL 0.4 (D40, D41): never a replacement
            after = e(opts["after"]) if "after" in opts else None
            if name == "ADD_SHEET":
                new = e(pos[0]).add(e(opts["name"]), after)
            else:
                new = self.book.copy(e(pos[0]), e(opts["name"]), after)
            if "into" in opts:
                self.assign(str(opts["into"]), new)
        elif name == "DICT_ADD":
            d, k, v = e(pos[0]), e(pos[1]), e(pos[2])
            mode = str(opts["mode"])
            if mode == "overwrite":
                d.put(k, v)
            elif mode == "keep":
                if not d.exists(k):
                    d.put(k, v)
            elif mode == "sum":
                d.put(k, (d.get(k) or 0) + self.num(v))
            elif mode == "count":
                d.put(k, (d.get(k) or 0) + 1)
        elif name == "DICT_GET":
            self.assign(str(opts["into"]), e(pos[0]).get(e(pos[1])))
        elif name == "SORT":
            check_no_merges(self.target(pos[0]).sheet, "SORT")
            self.sort(self.target(pos[0]), int(self.num(e(opts["key"]))),
                      str(opts.get("order", "asc")) == "asc", str(opts.get("header", "yes")) == "yes")
        elif name == "LIST_FILES":   # D44: names, S24 order; a Collection VAR
            target = pos[0]
            is_join = isinstance(target, Tree) and target.data == "call" and str(target.children[0]) == "PATH_JOIN"
            root = S.text_of(e(pos_of(call_args(target))[0] if is_join else target))
            pattern = str(pos[1])[1:-1].replace('""', '"')
            self.assign(str(opts["into"]), list_files(self.fs, root, S.text_of(e(target)), pattern))
        elif name in ("READ_TEXT", "WRITE_TEXT"):   # D45: a status into into=, never an error
            target = pos[0]
            is_join = isinstance(target, Tree) and target.data == "call" and str(target.children[0]) == "PATH_JOIN"
            root = S.text_of(e(pos_of(call_args(target))[0] if is_join else target))
            path = S.text_of(e(target))
            self.file_paths.append((path, MAX_FILE_PATH))
            if name == "READ_TEXT":
                status, text = read_text(self.fs, root, path)
                self.assign(str(pos[1]), text)
            else:
                status = write_text(self.fs, root, path, S.text_of(e(pos[1])))
            self.assign(str(opts["into"]), status)
        elif name == "MAKE_FOLDER":
            target = pos[0]
            is_join = isinstance(target, Tree) and target.data == "call" and str(target.children[0]) == "PATH_JOIN"
            root = S.text_of(e(pos_of(call_args(target))[0] if is_join else target)).rstrip("\\")
            path = S.text_of(e(target))
            self.file_paths.append((path, MAX_FOLDER_PATH))
            self.assign(str(opts["into"]), make_folder(self.fs, root, path))
        elif name == "COPY_FILE":
            src, dst = S.text_of(e(pos[0])), S.text_of(e(pos[1]))
            self.file_paths += [(src, MAX_FILE_PATH), (dst, MAX_FILE_PATH)]
            self.assign(str(opts["into"]), copy_file(self.fs, src, dst))
        elif name == "CALL":   # D49: another procedure of the BUILD, with its own PRE and ERR, as in VBA
            target = str(pos[0])
            callee = self.procs.get(target)
            if callee is None:
                raise VclError(coded(f"CALL {target}: no such procedure in this BUILD", "R024"))
            if self.depth >= MAX_CALL_DEPTH:
                raise VclError(coded(f"CALL {target}: more than {MAX_CALL_DEPTH} calls deep", "R025"))
            bound = {}
            for (pname, ptype), a in zip(params_of(callee), pos[1:]):
                bound[pname] = as_type(e(a), ptype)   # VBA converts each value to its parameter's type
            child = Machine(callee, bound, self.log, self.today, self.fs, self.book, self.procs, self.depth + 1)
            got = child.run()   # a failed PRE gives -1 and a run-time error -2: logged, and this one goes on
            self.file_paths += child.file_paths
            self.messages += child.messages
            if "into" in opts:
                self.assign(str(opts["into"]), got)
        elif name == "RETURN":
            raise _Return(e(pos[0]) if pos else None)
        elif name in ("OPEN_BOOK", "SAVE_AS", "CLOSE_BOOK"):
            raise VclError(coded(f"{name} opens or saves a real workbook: refused until March 2027 (D36)", "R026"))
        else:
            raise VclError(coded(f"{name} is not supported by the MVP interpreter", "R027"))

    def sort(self, rng, key, ascending, header):
        sh = rng.sheet
        first = rng.r1 + (1 if header else 0)
        rows = [{c: value(sh, r, c) for c in range(rng.c1, rng.c2 + 1)} for r in range(first, rng.r2 + 1)]
        fills = [{c: sh.fills.get((r, c)) for c in range(rng.c1, rng.c2 + 1)} for r in range(first, rng.r2 + 1)]
        formats = [{c: sh.formats.get((r, c)) for c in range(rng.c1, rng.c2 + 1)} for r in range(first, rng.r2 + 1)]
        origins = [{c: None if sh.origins is None else sh.origins.get((r, c)) for c in range(rng.c1, rng.c2 + 1)}
                   for r in range(first, rng.r2 + 1)]

        def rank(v):  # Excel: numbers and dates < text < booleans < errors; blanks always last
            if isinstance(v, bool):
                return (2, v)
            if S.is_error(v):   # D51: all equal, after booleans (they used to sort by memory address)
                return (3, 0)
            if isinstance(v, (dt.date, dt.datetime)):   # D51: by Excel's serial, time of day included
                moment = v if isinstance(v, dt.datetime) else dt.datetime(v.year, v.month, v.day)
                return (0, (moment - dt.datetime(1899, 12, 30)).total_seconds() / 86400)
            if isinstance(v, (int, float)):
                return (0, v)
            return (1, str(v).casefold())

        order = list(range(len(rows)))
        filled = [i for i in order if rows[i][key] is not None]
        empty = [i for i in order if rows[i][key] is None]
        filled.sort(key=lambda i: rank(rows[i][key]), reverse=not ascending)
        for offset, i in enumerate(filled + empty):
            r = first + offset
            for c in range(rng.c1, rng.c2 + 1):   # Range.Sort moves values and cell formats
                sh.set(r, c, rows[i][c])
                for store, saved in ((sh.fills, fills), (sh.formats, formats), (sh.origins, origins)):
                    if store is None:
                        continue
                    if saved[i][c]:
                        store[(r, c)] = saved[i][c]
                    else:
                        store.pop((r, c), None)

    def block(self, nodes):
        for n in nodes:
            s, kind = n["stmt"], n["kind"]
            if kind == "call":
                self.action(s)
            elif kind == "if_inline":
                if s.children[1].data == "note":
                    raise VclError(coded("NOTE steps can't be run: the interpreter runs only VCL ops, so a spec with a "
                                         "NOTE goes back to Claude or Boss (D31)", "R028"))
                if self.ev(s.children[0]):
                    self.action(s.children[1])
            elif kind == "if_block":
                self.block(n["children"] if self.ev(s.children[0]) else n["else"])
            elif kind == "exit_if":
                if self.ev(s.children[0]):
                    raise _Exit()
            elif kind == "skip_if":
                if self.ev(s.children[0]):
                    raise _Skip()
            elif kind == "exit_loop_if":
                if self.ev(s.children[0]):
                    raise _Break()
            elif kind in ("loop_rows", "loop_cols"):
                o = {str(x.children[0]): x.children[1] for x in s.children}
                a, b = int(self.num(self.ev(o["from"]))), int(self.num(self.ev(o["to"])))
                step = -1 if str(o.get("dir", "down")) in ("up", "left") else 1
                var = str(o["var"])
                for i in range(a, b + step, step) if (b - a) * step >= 0 else []:
                    self.vars[var] = i
                    if not self.loop_pass(n["children"]):
                        break
            elif kind == "select_case":   # the first CASE with a value = the selector (S7); else CASE_ELSE
                sel = self.ev(s.children[0])
                for case in n["children"]:
                    if case["kind"] == "case_else" or any(self.compare(sel, "=", self.ev(v))
                                                          for v in case["stmt"].children):
                        self.block(case["children"])
                        break
            elif kind == "for_each":
                o = {str(x.children[0]): x.children[1] for x in s.children}
                var = str(o["var"])
                for item in list(self.ev(o["in"])):
                    self.vars[var] = item
                    if not self.loop_pass(n["children"]):
                        break
            else:
                raise VclError(coded(f"{kind} is not supported by the MVP interpreter", "R029"))

    def loop_pass(self, body):
        """One pass of a loop body. False when EXIT_LOOP_IF leaves the loop."""
        try:
            self.block(body)
        except _Skip:
            pass
        except _Break:
            return False
        return True

    def run(self):
        for k in self.spec["keys"]:
            if k["key"] == "PRE" and k["tree"] is not None:
                for i, cond in enumerate(k["tree"].children):
                    try:
                        ok = self.ev(cond)
                    except (VclError, AttributeError, TypeError, KeyError) as ex:
                        ok = False
                    if not ok:
                        self.pre_failed = True
                        self.log.append((self.proc, 0, f"PRE failed: condition {i + 1}"))
                        return -1 if self.kind == "Function" else None
        value, given = None, False
        try:
            self.block(self.spec["ops"])
        except _Return as r:
            value, given = r.value, True
        except _Exit:
            pass
        except (VclError, AttributeError, TypeError, KeyError, ValueError, ZeroDivisionError) as ex:
            self.log.append((self.proc, 13, f"runtime error: {ex}"))
            return -2 if self.kind == "Function" else None
        try:
            return self.result(value, given)
        except (VclError, TypeError, ValueError) as ex:
            self.log.append((self.proc, 13, f"runtime error: {ex}"))
            return -2 if self.kind == "Function" else None

    def result(self, value, given):
        """A Function's return value in its RET type, as VBA converts it. Without a RETURN
        (the end of the procedure, or EXIT_IF) VBA gives the type's default: 0, "" or FALSE."""
        if self.kind != "Function":
            return None
        if not given:
            return {"Long": 0, "Double": 0.0, "String": "", "Boolean": False}.get(self.ret)
        if self.ret == "Long":
            return round(self.num(value))   # VBA rounds half to even, like Python's round
        if self.ret == "Double":
            return float(self.num(value))
        if self.ret == "String":
            return S.text_of(value)
        if self.ret == "Boolean" and isinstance(value, bool):
            return value
        if self.ret == "Boolean":
            raise VclError(coded(f"type mismatch: {S.text_of(value)!r} is not TRUE or FALSE", "R030"))
        return value


def as_type(value, typ):
    """A CALL argument converted to its parameter's VBA type, as the call does in VBA (D49)."""
    if typ == "Long" and not isinstance(value, bool) and value is not None:
        return round(S.to_number(value) if isinstance(value, str) else value)   # half to even, as VBA
    if typ == "Double" and not isinstance(value, bool) and value is not None:
        return float(S.to_number(value) if isinstance(value, str) else value)
    if typ == "String":
        return S.text_of(value)
    return value


# ---------- TEST assertions ----------
def _crit_match(v, crit):
    """Excel COUNTIF criteria: optional operator, then a number or text (* and ? wildcards)."""
    crit = S.text_of(crit)
    op = "="
    for o in ("<=", ">=", "<>", "<", ">", "="):
        if crit.startswith(o):
            op, crit = o, crit[len(o):]
            break
    if crit == "":
        blank = v is None or v == ""
        return blank if op == "=" else (not blank if op == "<>" else False)
    if S.is_number(crit) and op != "=" or (S.is_number(crit) and isinstance(v, (int, float)) and not isinstance(v, bool)):
        if not (isinstance(v, (int, float)) and not isinstance(v, bool)):
            return op == "<>"
        x, y = v, S.to_number(crit)
        return {"=": x == y, "<>": x != y, "<": x < y, ">": x > y, "<=": x <= y, ">=": x >= y}[op]
    text = S.text_of(v).casefold()
    hit = fnmatch.fnmatchcase(text, crit.casefold())
    return hit if op == "=" else (not hit if op == "<>" else False)


def sheet_text(tok):
    """A sheet's name from an assertion: Ncr, or 'Open NCRs' in quotes with '' for a quote (VCL 0.5, D57)."""
    s = str(tok)
    return s[1:-1].replace("''", "'") if s.startswith("'") else s


class Asserter:
    def __init__(self, books_after, books_before, result, errors, fs_after=None, fs_before=None):
        self.after, self.before, self.result, self.errors = books_after, books_before, result, errors
        self.fs_after = fs_after if fs_after is not None else MockFS()
        self.fs_before = fs_before if fs_before is not None else MockFS()

    def cells(self, ref, pre):
        book = self.before if pre else self.after
        sheet_name = sheet_text(ref.children[0])
        sh = book[sheet_name]
        r = str(ref.children[1])
        if r.startswith("["):
            header, _, row = r[1:].partition("]")
            c = S.col([sh.get(1, x) for x in range(1, sh.max_col() + 1)], header)
            if c == 0:
                raise VclError(coded(f"no header [{header}] on {sheet_name}", "R031"))
            if row:
                return sh, [(int(row), c)]
            return sh, [(rr, c) for rr in range(1, sh.max_row() + 1)]
        from vcl_fixtures import col_number
        import re
        parts = r.replace("$", "").split(":")
        def split(p):
            m = re.match(r"([A-Z]+)(\d*)", p)
            return col_number(m.group(1)), (int(m.group(2)) if m.group(2) else None)
        c1, r1 = split(parts[0])
        c2, r2 = split(parts[-1])
        r1 = r1 or 1
        r2 = r2 or sh.max_row()
        return sh, [(rr, cc) for rr in range(r1, r2 + 1) for cc in range(c1, c2 + 1)]

    def values(self, ref, pre):
        sh, pts = self.cells(ref, pre)
        return [value(sh, r, c) for r, c in pts]

    def ev(self, t):
        if isinstance(t, Token):
            if t.type == "NUMBER":
                return S.to_number(str(t))
            if t.type == "STRING":
                return str(t)[1:-1].replace('""', '"')
            if str(t) == "RESULT":
                return self.result
            if str(t) == "ERROR_COUNT":
                return self.errors
            raise VclError(coded(f"unknown name {t}", "R032"))
        d = t.data
        if d == "a_neg":
            return -self.ev(t.children[0])
        if d == "a_sum":
            cur = self.ev(t.children[0])
            for i in range(1, len(t.children), 2):
                rhs = self.ev(t.children[i + 1])
                cur = cur + rhs if str(t.children[i]) == "+" else cur - rhs
            return cur
        if d == "a_func":
            name = str(t.children[0])
            pre = name.startswith("PRE_")
            fn = name[4:] if pre else name
            args = t.children[1:]
            if fn == "COUNTA":   # a formula cell counts, as in Excel, without being calculated
                sh, pts = self.cells(args[0], pre)
                return sum(1 for r, c in pts if sh.get(r, c) is not None)
            if fn == "MERGED":   # D113: 1 when exactly that block is merged
                sh, pts = self.cells(args[0], pre)
                (r1, c1), (r2, c2) = pts[0], pts[-1]
                return 1 if (r1, c1, r2, c2) in sh.merged else 0
            if fn == "FORMULA":   # D43: the formula text as written, or "" when the cell holds none
                sh, pts = self.cells(args[0], pre)
                v = sh.get(*pts[0])
                return v.text if isinstance(v, Formula) else ""
            if fn == "COUNTIF":
                return sum(1 for v in self.values(args[0], pre) if _crit_match(v, self.ev(args[1])))
            if fn == "SUM":
                return sum(v for v in self.values(args[0], pre) if isinstance(v, (int, float)) and not isinstance(v, bool))
            if fn in ("COUNTIFS", "SUMIFS"):
                if fn == "SUMIFS":
                    target, pairs = self.values(args[0], pre), args[1:]
                else:
                    target, pairs = None, args
                cols = [(self.values(pairs[i], pre), self.ev(pairs[i + 1])) for i in range(0, len(pairs), 2)]
                n = len(cols[0][0])
                hits = [i for i in range(n) if all(_crit_match(vals[i], crit) for vals, crit in cols)]
                if fn == "COUNTIFS":
                    return len(hits)
                return sum(target[i] for i in hits if isinstance(target[i], (int, float)) and not isinstance(target[i], bool))
            if fn == "VALUE":
                v = self.values(args[0], pre)[0]
                return v
            if fn == "FILL_COUNT":
                sh, pts = self.cells(args[0], pre)
                color = str(args[1]).upper()
                return sum(1 for p in pts if sh.fills.get(p, "").upper() == color)
            if fn == "ROWS_USED":
                return (self.before if pre else self.after)[sheet_text(args[0])].max_row()
            if fn == "VISIBLE_COUNT":   # the non-empty cells of the range in rows not hidden (D42)
                sh, pts = self.cells(args[0], pre)
                return sum(1 for r, c in pts if r not in sh.hidden and sh.get(r, c) is not None)
            if fn == "SHEET_EXISTS":   # after the run, case ignored as Excel does (D40)
                return Book(self.before if pre else self.after).exists(self.ev(args[0]))
            if fn == "FILE_TEXT":   # D45: what a file holds, exactly; "" when there is none
                fs = self.fs_before if pre else self.fs_after
                path = SANDBOX + "\\" + self.ev(args[0])
                return fs.text_of(path) if fs.is_file(path) else ""
            if fn in ("FILE_EXISTS", "FILE_COUNT"):   # a path below the sandbox, starting with a FIXTURE folder
                fs = self.fs_before if pre else self.fs_after
                path = SANDBOX + "\\" + self.ev(args[0])
                return fs.is_file(path) if fn == "FILE_EXISTS" else fs.files_below(path)
            raise VclError(coded(f"assertion function {name} is not supported by the MVP interpreter", "R033"))
        if d == "a_cond":
            if len(t.children) == 1:
                return bool(self.ev(t.children[0]))
            a, op, b = self.ev(t.children[0]), str(t.children[1]), self.ev(t.children[2])
            if op in ("=", "<>"):
                eq = (a == b) if not (isinstance(a, str) or isinstance(b, str)) else S.text_of(a) == S.text_of(b)
                return eq if op == "=" else not eq
            if a is None or b is None:
                return False
            return {"<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b}[op]
        raise VclError(coded(f"can't evaluate assertion part {d}", "R034"))

    def sides(self, cond):
        """What each side of a failed comparison measured, so a failing TEST says what to fix."""
        if len(cond.children) != 3:
            return ""
        try:
            a, b = self.ev(cond.children[0]), self.ev(cond.children[2])
        except (VclError, KeyError, TypeError):
            return ""
        return f" (left {shown(a)}, right {shown(b)})"


def shown(v):
    """A measured value in a message: text in quotes, a blank as blank."""
    if v is None or v == "":
        return "blank"
    return f'"{v}"' if isinstance(v, str) else S.text_of(v)


def assertion_text(t, nested=False):
    """An assertion part written back as in the TEST line, for messages."""
    if isinstance(t, Token):
        return str(t)
    if t.data == "a_func":
        return f"{t.children[0]}({', '.join(assertion_text(c) for c in t.children[1:])})"
    if t.data == "sheet_ref":
        return f"{t.children[0]}!{t.children[1]}"
    if t.data == "a_neg":
        return "-" + assertion_text(t.children[0], nested=True)
    text = " ".join(assertion_text(c, nested=t.data == "a_sum") for c in t.children)
    return f"({text})" if nested and t.data == "a_sum" else text


# ---------- MODIFIES: the automatic UNCHANGED check (VCL 0.2) ----------
def modifies_of(spec):
    """{arg: {"whole": True} or {"cols": [header, ...], "fills": True}} from the MODIFIES lines."""
    out = {}
    for k in spec["keys"]:
        if k["key"] != "MODIFIES" or k["tree"] is None:
            continue
        kids = k["tree"].children
        entry = out.setdefault(str(kids[0])[1:], {})
        if len(kids) == 1:
            entry["whole"] = True
        elif isinstance(kids[1], Tree):
            entry.setdefault("cols", []).extend(str(h)[1:-1].replace('""', '"') for h in kids[1].children)
        elif kids[1].type == "FILES_WORD":
            entry["files"] = True   # VCL 0.3: a root folder, checked on the mock file system (router Phase 2)
        elif kids[1].type == "SHEETS_WORD":
            entry["sheets"] = True   # VCL 0.4: new sheets may be added to a Workbook argument (D40)
        else:
            entry["fills"] = True
    return out


WRITE_OPS = {"SET_VALUE", "WRITE_ROW", "FORMAT", "CLEAR", "COPY_ROW", "INSERT_ROW", "DELETE_ROW", "SORT",
             "WRITE_ARRAY", "SET_FORMULA", "DEDUPE", "FILTER", "ADD_SHEET", "COPY_SHEET", "MERGE"}


def writes_anything(spec):
    """True when any op of the spec writes to a sheet. A VCL 0.2 spec that writes nothing gets
    the UNCHANGED check without MODIFIES lines: it may change nothing (D20)."""
    def calls(nodes):
        for n in nodes:
            stmt = n["stmt"]
            if n["kind"] == "call":
                yield str(stmt.children[0])
            elif n["kind"] == "if_inline" and isinstance(stmt.children[1], Tree) and stmt.children[1].data == "call":
                yield str(stmt.children[1].children[0])
            yield from calls(n["children"])
            yield from calls(n.get("else", []))
    return any(name in WRITE_OPS for name in calls(spec["ops"]))


def needs_unchanged_check(spec, modifies):
    """MODIFIES lines, or (VCL 0.2 and later, D20) a spec that writes nothing: it may change nothing."""
    return bool(modifies) or (spec.get("version", "VCL 0.1") != "VCL 0.1" and not writes_anything(spec))


def _letters(c):
    out = ""
    while c:
        c, rest = divmod(c - 1, 26)
        out = chr(65 + rest) + out
    return out


def _kind(v):
    if v is None:
        return "empty"
    if isinstance(v, Formula):
        return "formula"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, (int, float)):
        return "num"
    if isinstance(v, (dt.date, dt.datetime)):
        return "date"
    if isinstance(v, S.XlError):
        return "error"
    return "text"


def _show(v):
    if v is None:
        return "(empty)"
    if isinstance(v, Formula):
        return v.text
    return '"' + v + '"' if isinstance(v, str) else S.text_of(v)


def unchanged_problems(modifies, sheet_args, before, after, stopped_at_pre, limit=5, book_args=()):
    """Cells MODIFIES doesn't allow to change that did change, as "UNCHANGED: ..." lines.
    sheet_args maps each sheet name to the arguments the TEST passed it as; book_args are the
    Workbook arguments (VCL 0.4), whose MODIFIES $book sheets lets new sheets appear (D40). When
    every run stopped at PRE, nothing may change at all."""
    found = []
    may_add = not stopped_at_pre and any(modifies.get(arg, {}).get("sheets") for arg in book_args)
    for name in sorted(set(before) | set(after)):
        if name not in before and may_add:
            continue   # a new sheet: everything on it is new
        if name not in before or name not in after:
            found.append(coded(f"UNCHANGED: sheet {name} was {'added' if name in after else 'removed'}", "R035"))
            continue
        allowed = {}
        if not stopped_at_pre:
            for arg in sheet_args.get(name, ()):
                for key, value in modifies.get(arg, {}).items():
                    allowed[key] = value if key != "cols" else allowed.get("cols", []) + value
        if allowed.get("whole"):
            continue
        b, a = before[name], after[name]
        wanted = {S.header_key(h) for h in allowed.get("cols", [])}
        cols = {c for c in range(1, b.max_col() + 1) if S.header_key(b.get(1, c)) in wanted and b.get(1, c) is not None}
        for (r, c) in sorted(set(b.cells) | set(a.cells)):
            bv, av = b.cells.get((r, c)), a.cells.get((r, c))
            if (r >= 2 and c in cols) or (_kind(bv), cell_text(bv)) == (_kind(av), cell_text(av)):
                continue
            found.append(coded(f"UNCHANGED: {name}!{_letters(c)}{r} was {_show(bv)}, now {_show(av)}", "R036"))
        for r in sorted(b.hidden ^ a.hidden):   # FILTER hides rows (D42)
            found.append(coded(f"UNCHANGED: {name} row {r} was {'hidden' if r in b.hidden else 'visible'}, "
                         f"now {'hidden' if r in a.hidden else 'visible'}", "R037"))
        stores = [("number format", b.formats, a.formats)]
        if not allowed.get("fills"):
            stores.insert(0, ("fill", b.fills, a.fills))
        for what, bs, as_ in stores:
            for (r, c) in sorted(set(bs) | set(as_)):
                if bs.get((r, c)) != as_.get((r, c)):
                    found.append(coded(f"UNCHANGED: {name}!{_letters(c)}{r} {what} was {bs.get((r, c)) or 'none'}, "
                                 f"now {as_.get((r, c)) or 'none'}", "R038"))
    if len(found) > limit:
        found = found[:limit] + [f"UNCHANGED: ... and {len(found) - limit} more changes"]
    return found


@dataclass
class TestResult:
    line: int
    passed: bool
    result: object
    errors: int
    failed: list = field(default_factory=list)
    log: list = field(default_factory=list)
    state: dict = field(default_factory=dict)
    files: list = field(default_factory=list)   # VCL 0.3: the mock file system after the last run
    messages: list = field(default_factory=list)   # LOG and MSG texts of the last run (D36)
    hidden: dict = field(default_factory=dict)   # sheet -> the rows hidden after the last run (D42)
    texts: list = field(default_factory=list)    # (path below the sandbox, text) of every text file (D45)
    merged: dict = field(default_factory=dict)   # sheet -> its merged ranges after the last run (D113)
    document: bytes = None                       # a DOCUMENT's filled .docx (D115)


def files_of(fs):
    """Every folder and file below the sandbox root, as (path below it, kind, size, locked), sorted."""
    prefix = SANDBOX.casefold() + "\\"
    return sorted((e["path"][len(prefix):], e["kind"], e["size"], e["locked"])
                  for k, e in fs.entries.items() if k.startswith(prefix))


def texts_of(fs):
    """Every file that holds text (from a FIXTURE or WRITE_TEXT), as (path below the sandbox, text)."""
    prefix = SANDBOX.casefold() + "\\"
    return sorted((e["path"][len(prefix):], e["text"]) for k, e in fs.entries.items()
                  if k.startswith(prefix) and e["kind"] == "file" and e.get("text") is not None)


def file_unchanged_problems(roots, before, after, stopped_at_pre, limit=5):
    """E10: nothing on disk is removed or changed, and new folders and files appear only below a
    root the TEST passed for a MODIFIES $root files argument (nowhere when every run stopped at PRE)."""
    allowed = [] if stopped_at_pre else [r.rstrip("\\").casefold() + "\\" for r in roots]
    prefix = len(SANDBOX) + 1
    found = []
    for key in sorted(set(before.entries) | set(after.entries)):
        b, a = before.entries.get(key), after.entries.get(key)
        if b == a:
            continue
        what = f"{(a or b)['kind']} {(a or b)['path'][prefix:]}"
        if b is None:
            if not any(key.startswith(root) for root in allowed):
                found.append(coded(f"UNCHANGED: {what} was added", "R039"))
        elif a is None:
            found.append(coded(f"UNCHANGED: {what} was removed", "R040"))
        else:
            def show(e):
                return f"{e['kind']}, {e['size']} bytes{', locked' if e['locked'] else ''}"
            found.append(coded(f"UNCHANGED: {what} was {show(b)}, now {show(a)}", "R041"))
    if len(found) > limit:
        found = found[:limit] + [f"UNCHANGED: ... and {len(found) - limit} more file changes"]
    return found


def sandbox_length_problems(paths):
    """D30: in Excel the sandbox root is longer than C:\\ATHENA_SANDBOX (up to EXCEL_SANDBOX_MAX
    characters), so a path below it is longer there too. A path whose Too long status could be
    different in Excel fails the TEST: it must be far over its limit or well under it."""
    found = []
    for path, limit in dict.fromkeys(paths):
        if not path.casefold().startswith(SANDBOX.casefold() + "\\"):
            continue
        most = len(path) - len(SANDBOX) + EXCEL_SANDBOX_MAX
        if len(path) <= limit < most:
            found.append(coded(f"SANDBOX: {path[len(SANDBOX) + 1:]} has {len(path)} characters here but up to {most} in "
                         f"Excel's sandbox, where it would be Too long (over {limit}): make it far longer or shorter", "R042"))
    return found


def entry_of(spec):
    """What runs a parsed spec's procedure: (the TASK to run, the procedures a CALL can reach, the keys that hold its
    TESTs and FIXTUREs). A VCL 0.5 BUILD runs through its modMain.RunHeadless, which CALLs the rest (D49)."""
    procs = {}
    if spec["kind"] == "BUILD":   # D49: its TESTs run modMain.RunHeadless, which CALLs the rest
        if spec.get("version", "VCL 0.1") in ("VCL 0.1", "VCL 0.2", "VCL 0.3", "VCL 0.4"):
            raise VclError(coded("a BUILD runs its TESTs from VCL 0.5 on: before, its TASKs don't declare MODIFIES, so "
                           "no TEST could check that nothing else changed (D49)", "R044"))
        procs = {proc_name(task): task for task in spec["tasks"] if task}
        if "modMain.RunHeadless" not in procs:
            raise VclError(coded("a BUILD's TESTs call modMain.RunHeadless, which it doesn't have", "R045"))
        return procs["modMain.RunHeadless"], procs, spec["keys"]
    if spec["kind"] != "TASK":
        raise VclError(coded(f"a {spec['kind']} has no TESTs to run", "R046"))
    return spec, procs, spec["keys"]


def test_number(v):
    """A number a TEST passes: NUMBER, or neg_number for a negative one (-4), which the grammar allows (D111)."""
    if isinstance(v, Tree) and v.data == "neg_number":
        return -S.to_number(str(v.children[0]))
    return S.to_number(str(v))


def check_assertions(asserter, assertion):
    """The messages of a TEST's assertions that fail or can't be checked (none: every one holds)."""
    failed = []
    for cond in assertion.children:
        try:
            ok = asserter.ev(cond)
        except (VclError, KeyError, TypeError) as ex:
            failed.append(coded(f"ASSERT: {assertion_text(cond)} can't be checked: {ex}", "R050"))
            continue
        if not ok:
            failed.append(coded(f"ASSERT: {assertion_text(cond)} is false{asserter.sides(cond)}", "R051"))
    return failed


# ---------------------------------------------------------------- DOCUMENT (VCL 0.7 part 3f, D115)

class DocAsserter(Asserter):
    """A DOCUMENT TEST's assertions, on the filled document's Report (vcl_docx.Report)."""

    def __init__(self, report, errors):
        super().__init__({}, {}, None, errors)
        self.report = report

    def ev(self, t):
        if isinstance(t, Token) and str(t) == "LEFT_OVER":
            return self.report.left_over
        if isinstance(t, Tree) and t.data == "a_func":
            name, args = str(t.children[0]), t.children[1:]
            word = lambda i: str(args[i])   # noqa: E731  (a bare name: a field or a section)
            if name == "FIELD_TEXT":
                return self.report.fields.get(word(0), "")
            if name == "SECTION_COUNT":
                return self.report.sections.get(word(0), 0)
            if name == "TEXT_HAS":
                return 1 if S.text_of(super().ev(args[0])) in self.report.text else 0
            if name in ("TABLE_ROWS", "TABLE_COLS", "TABLE_CELL"):
                n = int(super().ev(args[0]))
                if not 1 <= n <= len(self.report.tables):
                    raise VclError(coded(f"the filled document has {len(self.report.tables)} tables, not {n}", "R060"))
                table = self.report.tables[n - 1]
                if name == "TABLE_ROWS":
                    return len(table)
                if name == "TABLE_COLS":
                    return max((len(row) for row in table), default=0)
                r, c = int(super().ev(args[1])), int(super().ev(args[2]))
                if not 1 <= r <= len(table) or not 1 <= c <= len(table[r - 1]):
                    raise VclError(coded(f"table {n} of the filled document has no cell ({r}, {c})", "R061"))
                return table[r - 1][c - 1]
        return super().ev(t)


def doc_rows(machine, tree):
    """A REPEAT's source as rows of texts: a range (each row of it, formulas as Excel saved them) or a list of rows
    written in place ([[...], [...]]), or none ([], VCL 0.7 D138: the repeated part is removed)."""
    if isinstance(tree, Tree) and tree.data == "empty_list":
        return []
    if isinstance(tree, Tree) and tree.data == "list_lit":
        rows = []
        for row in tree.children:
            items = row.children if isinstance(row, Tree) and row.data == "list_lit" else [row]
            rows.append([S.text_of(machine.ev(x)) for x in items])
        return rows
    rng = machine.target(tree)
    return [[S.text_of(value(rng.sheet, r, c)) for c in range(rng.c1, rng.c2 + 1)] for r in range(rng.r1, rng.r2 + 1)]


def doc_plan(spec, machine):
    """The interpreter's meaning of a DOCUMENT's FIELD, REPEAT and KEEP lines: a vcl_docx.Plan of texts."""
    from vcl_docx import Plan, Repeat
    plan = Plan()
    for k in spec["keys"]:
        t = k["tree"]
        if k["key"] == "FIELD":
            plan.fields[str(t.children[0])] = S.text_of(machine.ev(t.children[1]))
        elif k["key"] == "REPEAT":
            kind, target = str(t.children[0]), t.children[1]
            target = int(target.children[1]) if len(target.children) == 2 else str(target.children[0])
            source, rest = t.children[2], t.children[3:]
            match = None
            if rest and isinstance(rest[0], Tree) and rest[0].data == "match_opt":
                match = (int(rest[0].children[1]), str(rest[0].children[2]))
                rest = rest[1:]
            binds = {str(b.children[0]): int(b.children[1]) for b in rest}
            plan.repeats.append(Repeat(kind, target, doc_rows(machine, source), binds, match))
        elif k["key"] == "KEEP":
            plan.keeps[str(t.children[0])] = bool(machine.ev(t.children[1]))
    return plan


def run_document_tests(spec, today):
    """Each TEST of a DOCUMENT: build its workbooks (read-only: a DOCUMENT changes no workbook, so a formula gives its
    saved value), fill the template, check the assertions on the filled document, LEFT_OVER = 0, and that no
    workbook changed."""
    from vcl_docx import DocxError, fill
    from vcl_template import load_docx_template
    template = next((str(k["tree"].children[0]) for k in spec["keys"] if k["key"] == "TEMPLATE"), "")
    data = load_docx_template(template)
    trees = [k["tree"] for k in spec["keys"] if k["key"] == "FIXTURE"]
    books = build_workbooks(trees, today)
    params = [str(p.children[0]) for kk in spec["keys"] if kk["key"] == "ARGS" for p in kk["tree"].children]
    results = []
    for k in spec["keys"]:
        if k["key"] != "TEST":
            continue
        kids = k["tree"].children
        fixture, call_vals = str(kids[0]), [v for v in kids[2:] if not (isinstance(v, Tree) and v.data == "assertion")]
        assertion = kids[-1]
        if fixture not in books:
            raise VclError(coded(f"TEST uses fixture {fixture}, but no FIXTURE line builds it", "R062"))
        book = {name: sh.snapshot() for name, sh in books[fixture].items()}
        for sh in book.values():
            sh.read_only = True
        before = {name: sh.snapshot() for name, sh in book.items()}
        bound = {}
        for pname, v in zip(params, call_vals):
            if isinstance(v, Token) and v.type == "FILENAME":
                if str(v) != fixture:
                    raise VclError(coded(f"TEST passes {v} for ${pname}, but its fixture is {fixture}", "R063"))
                bound[pname] = Book(book)
            elif isinstance(v, Token) and v.type == "QSHEET":
                raise VclError(coded(f"TEST passes {v} for ${pname}: a DOCUMENT takes no Worksheet argument", "R067"))
            elif isinstance(v, Token) and v.type == "STRING":
                bound[pname] = str(v)[1:-1].replace('""', '"')
            elif isinstance(v, Token) and v.type == "NAME" and str(v) in ("TRUE", "FALSE"):
                bound[pname] = str(v) == "TRUE"
            else:
                bound[pname] = test_number(v)
        log, failed = [], []
        machine = Machine({"keys": []}, bound, log, today, book=Book(book))
        try:
            filled, report = fill(data, doc_plan(spec, machine))
        except (VclError, DocxError, AttributeError, TypeError, ValueError) as ex:
            log.append(("", 13, f"runtime error: {ex}"))
            failed.append(coded(f"the document could not be filled: {ex}", "R064"))
            results.append(TestResult(k["line"], False, None, len(log), failed, list(log)))
            continue
        failed += check_assertions(DocAsserter(report, len(log)), assertion)
        if report.left_over:
            failed.append(coded(f"the filled document still holds {report.left_over} {{{{ (a field nothing filled)", "R065"))
        for name, sh in book.items():
            old = before[name]
            if (sh.cells, sh.fills, sh.formats) != (old.cells, old.fills, old.formats):
                failed.append(coded(f"the workbook {fixture} changed on sheet {name}: a DOCUMENT changes no workbook", "R066"))
        results.append(TestResult(k["line"], not failed, None, len(log), failed, list(log), document=filled))
    return results


def run_tests(text, today=None):
    """Run every TEST of a TASK spec, or of a VCL 0.5 BUILD through its modMain.RunHeadless (D49).
    today pins TODAY (default: the real date)."""
    spec, problems = parse(text)
    if problems or not spec:
        raise VclError(coded(f"spec doesn't parse: {problems[:3]}", "R043"))
    if spec["kind"] == "DOCUMENT":   # VCL 0.7 (D115)
        return run_document_tests(spec, today or dt.date.today())
    spec, procs, keys = entry_of(spec)
    today = today or dt.date.today()
    trees = [k["tree"] for k in keys if k["key"] == "FIXTURE"]
    books = build_workbooks(trees, today)
    systems = build_folders(trees)
    results = []
    for k in keys:
        if k["key"] != "TEST":
            continue
        t = k["tree"]
        kids = t.children
        fixture = str(kids[0])
        rest = kids[1:]
        target, i = rest[0], 1
        call_vals = []
        while i < len(rest) and not (isinstance(rest[i], Token) and rest[i].type == "INT") and not (isinstance(rest[i], Tree) and rest[i].data == "assertion"):
            call_vals.append(rest[i])
            i += 1
        runs = 1
        if i < len(rest) and isinstance(rest[i], Token) and rest[i].type == "INT":
            runs = int(rest[i])
            i += 1
        assertion = rest[i]
        if fixture not in systems:   # every FIXTURE line, sheet or folder, gives its file a mock file system
            raise VclError(coded(f"TEST uses fixture {fixture}, but no FIXTURE line builds it", "R047"))
        book = {name: sh.snapshot() for name, sh in books.get(fixture, {}).items()}
        before = {name: sh.snapshot() for name, sh in book.items()}
        read = k.get("read", "")   # VCL 0.7 (D114): a second workbook, read-only
        if read and read not in books:
            raise VclError(coded(f"TEST reads {read}, but no FIXTURE line builds it", "R058"))
        read_book = {name: sh.snapshot() for name, sh in books.get(read, {}).items()} if read else {}
        for sh in read_book.values():
            sh.read_only = True
        read_before = {name: sh.snapshot() for name, sh in read_book.items()}
        fs = systems[fixture].snapshot()
        fs_before = fs.snapshot()
        params = [str(p.children[0]) for kk in spec["keys"] if kk["key"] == "ARGS" for p in kk["tree"].children]
        wb = Book(book)   # THIS_BOOK, ACTIVE_BOOK and every Workbook argument: this TEST's fixture file
        bound, book_args = {}, []
        for pname, v in zip(params, call_vals):
            if isinstance(v, Token) and v.type == "FILENAME" and read and str(v) == read:   # D114: the read workbook
                bound[pname] = Book(read_book)
            elif isinstance(v, Token) and v.type == "FILENAME":   # VCL 0.4 (D40)
                if str(v) != fixture:
                    raise VclError(coded(f"TEST passes {v} for ${pname}, but its fixture is {fixture}", "R048"))
                bound[pname] = wb
                book_args.append(pname)
            elif isinstance(v, Token) and v.type in ("NAME", "QSHEET") and sheet_text(v) in book:
                bound[pname] = book[sheet_text(v)]
            elif isinstance(v, Token) and v.type == "QSHEET":   # VCL 0.7 (D138): 'Enq Summary'
                raise VclError(coded(f"TEST passes {v}, but {fixture} has no sheet {sheet_text(v)}", "R068"))
            elif isinstance(v, Token) and v.type == "NAME":   # a FIXTURE folder (F6)
                if not fs.is_folder(SANDBOX + "\\" + str(v)):
                    raise VclError(coded(f"TEST passes {v}, which is neither a sheet nor a folder of {fixture}", "R049"))
                bound[pname] = SANDBOX + "\\" + str(v)
            elif isinstance(v, Token) and v.type == "STRING":
                bound[pname] = str(v)[1:-1]
            else:
                bound[pname] = test_number(v)
        log = []
        result = None
        stopped_at_pre = True
        file_paths = []
        for _ in range(runs):
            log.clear()
            machine = Machine(spec, bound, log, today, fs, wb, procs)
            result = machine.run()
            stopped_at_pre = stopped_at_pre and machine.pre_failed
            file_paths += machine.file_paths
        asserter = Asserter(book, before, result, len(log), fs, fs_before)
        failed = check_assertions(asserter, assertion)
        modifies = modifies_of(spec)
        if needs_unchanged_check(spec, modifies):
            sheet_args = {}
            for pname, v in zip(params, call_vals):
                if isinstance(v, Token) and v.type in ("NAME", "QSHEET"):
                    sheet_args.setdefault(sheet_text(v), []).append(pname)
            failed += unchanged_problems(modifies, sheet_args, before, book, stopped_at_pre, book_args=book_args)
            roots = [bound[a] for a, kinds in modifies.items() if kinds.get("files") and isinstance(bound.get(a), str)]
            failed += file_unchanged_problems(roots, fs_before, fs, stopped_at_pre)
        failed += sandbox_length_problems(file_paths)
        for name, sh in read_book.items():   # D114: the workbook a TEST reads never changes
            old = read_before[name]
            if (sh.cells, sh.fills, sh.formats, sorted(sh.merged)) != (old.cells, old.fills, old.formats, sorted(old.merged)):
                failed.append(coded(f"the workbook the TEST reads ({read}) changed on sheet {name}", "R059"))
        state = {name: (sorted((rc, cell_text(v)) for rc, v in sh.cells.items()), sorted(sh.fills.items()),
                        sorted(sh.formats.items()))
                 for name, sh in book.items()}
        hidden = {name: sorted(sh.hidden) for name, sh in book.items() if sh.hidden}
        merged = {name: sorted(sh.merged) for name, sh in book.items() if sh.merged}
        results.append(TestResult(k["line"], not failed, result, len(log), failed, list(log), state, files_of(fs),
                                   list(machine.messages), hidden, texts_of(fs), merged))
    return results


if __name__ == "__main__":
    total_fail = 0
    for p in sys.argv[1:]:
        try:
            res = run_tests(Path(p).read_text(encoding="utf-8"))
        except VclError as ex:
            print(f"ERROR {p}: {ex}")
            total_fail += 1
            continue
        bad = [r for r in res if not r.passed]
        total_fail += len(bad)
        print(f"{'PASS' if not bad else 'FAIL'} {p}  ({len(res) - len(bad)}/{len(res)} tests; RESULTs {[r.result for r in res]})")
        for r in bad:
            print(f"     line {r.line}: RESULT={r.result} ERROR_COUNT={r.errors} log={r.log[:2]}")
    sys.exit(1 if total_fail else 0)
