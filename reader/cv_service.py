"""The CV reader as a small service on the same PC as BlueForce (D153, docs/cv-reader-service.md).

    python reader/cv_service.py --data DIR [--root FOLDER ...] [--port 5185] [--allow-origin URL ...]
                                [--token-file FILE] [--lang eng+hin] [--second auto|on|off] [--parent-pid PID]

    GET  /health   {"ok": true, "api": 4, "engine": "ATHENA CV reader", "ocr": [...], "busy": false,
                    "fill": ["xlsx", "docx"], "commit": "<the code's git commit>" | null,
                    "abilities": ["cv-reading", "copies"], "pid": <this process>}     (commit, abilities, pid: D182)
    POST /read     {"worker": "<id>", "files": [{"path": "<a file under a --root>", "kind": "cv" | "other"},
                                                {"name": "cv.pdf", "data": "<base64>", "kind": "cv"}],
                    "known": {"dateOfBirth": "1991-03-05", "aadhaarLast4": "0124"}}     ("known": optional, API 3)
                   -> {"worker", "bfCv", "mobile", "extraction", "files", "pageCount", "problems"}
    POST /checked  {"worker": "<id>", "saved": <BF CV>, "mobile": "...", "checked": <CheckedFields>,
                    "athenaChecked": ["<path>", ...], ...}
                   -> {"kept": "<id>.json"}, in DIR/checked (or --checked), which `cv_read.py score --checked` reads;
                   refused (400) when `checked` holds an entry by ATHENA: only what a person approved is kept here
    POST /fill/xlsx  {"sheets": [{"name", "columns", "rows"}]} -> {"data": "<base64 .xlsx>"}
    POST /fill/docx  {"template": "bf-cv", "fields", "tables", "keeps"} -> {"data": "<base64 .docx>"}
                   (compiler/athena_fill.py, D156: made in memory; nothing of the request is read from disk or kept)
    POST /ready    {"asOf": "2026-12-15", "workers": [{"worker": "<id>", "bfCv": <BF CV>, "documents": ["CV", ...],
                    "checked": <CheckedFields>, "athenaChecked": [...], "overseas": false, "trade": "Welder"}]}
                   -> {"asOf", "results": [{"worker", "name", "trade", "overseas", "ready", "counts", "items"}]}
    POST /ready/xlsx  the same body -> {"asOf", "data": "<base64 .xlsx>"}: the ready list, expiry dates and summary
                   (reader/ready_check.py, D185: what each worker lacks before "Mark work-ready"; nothing is kept)

`extraction` is BlueForce's AiExtraction (apps/web/src/domain/aiExtraction.ts): at, engine, pagesRead, fields (a field
path to "high", "low" or "missing"), proof (a "high" field's strong proof: documents-agree, check-digit or
passport-lines; a "high" field with none rests on one label), checkedBy (D158: the fields ATHENA checked by itself, by
path, each {"by": "ATHENA", "proof", "master": "agrees" | "silent"}; {} unless the request said what the master
list holds, in "known") and unreadable. `bfCv` is null when no file could be read at all.

It listens on 127.0.0.1 only: nothing on the network can reach it. A request must name this PC (Host), a browser page
must come from an --allow-origin, and with --token-file every request carries the token as X-Reader-Token. Files are
taken from under a --root only. A sent file is written to DIR/uploads only while it is read, and deleted then. What is
kept (the masked text in DIR/text, the checked answers) has every identity number cut to its last four characters
before it is written. DIR must be outside this repo. One file is read at a time; /health answers meanwhile. With --parent-pid (BlueForce's
launcher, KB-2, D182) the service stops by itself once that program has ended, even when it was killed outright.
"""
import argparse
import base64
import binascii
import datetime as dt
import hmac
import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parent / "compiler"))
import cv_checks  # noqa: E402
import cv_read  # noqa: E402
import cv_text  # noqa: E402
import ready_check  # noqa: E402

try:   # the Excel and Word copies need compiler/ and openpyxl beside the reader; reading works without them
    import openpyxl  # noqa: E402, F401
    import athena_fill  # noqa: E402
except ImportError:
    athena_fill = None

API = 4   # 2: /fill/xlsx and /fill/docx; 3 (D158): "known" in /read, checkedBy in its answer, "kronosChecked" in /checked;
          # 4 (D179, KRONOS renamed ATHENA): "athenaChecked", and checkedBy's "by" is "ATHENA" ("kronosChecked" still read)
# Every call served, and the Reader method that answers it. docs/athena-component.md (D178) lists the same calls as built;
# tests/test_athena_component.py keeps the two in step. /ready and /ready/xlsx (D185) are calls added, so the API stays 4.
GET_ROUTES = {"/health": "health"}
POST_ROUTES = {"/read": "read", "/checked": "keep_checked", "/fill/xlsx": "fill_xlsx", "/fill/docx": "fill_docx",
               "/ready": "ready", "/ready/xlsx": "ready_xlsx"}
PORT = 5185
MAX_BODY = 64 * 1024 * 1024     # bytes: a worker's files, sent as base64
MAX_FILES = 40
WORKER = re.compile(r"[A-Za-z0-9_-]{1,64}")
KINDS = ("cv", "other")
KEPT_FROM_CHECK = ("saved", "mobile", "checked", "start", "startMobile", "fields", "athenaChecked")
MAX_KNOWN = 10         # entries in a request's "known"
MAX_KNOWN_TEXT = 40    # characters in each of its values
COMMIT = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")   # a git commit: SHA-1, or SHA-256 in a SHA-256 repository


def commit():
    """The commit of the code this process runs, for /health (D182): athena\\MANIFEST.json's in ATHENA's private runtime
    (KB-1, D180); else git's HEAD when this code is the top folder of a git checkout and git answers within 2 s; else
    None. It never raises: /health answers whatever this finds."""
    repo = cv_read.REPO
    try:
        if cv_text.runtime_folder(repo.parent):
            value = json.loads((repo.parent / "MANIFEST.json").read_text(encoding="utf-8")).get("commit")
        else:
            done = subprocess.run(["git", "-C", str(repo), "rev-parse", "--show-toplevel", "HEAD"], capture_output=True,
                                  encoding="utf-8", errors="replace", timeout=2,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            lines = done.stdout.splitlines() if done.returncode == 0 else []
            value = lines[1].strip() if len(lines) == 2 and os.path.samefile(lines[0], repo) else None
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return None
    return value if isinstance(value, str) and COMMIT.fullmatch(value) else None


def _validate_checked(checked):
    if not isinstance(checked, dict) or len(checked) > 500:
        raise Refused(400, "checked must be an object with at most 500 entries.")
    for path, entry in checked.items():
        if not isinstance(path, str) or len(path) > 120:
            raise Refused(400, "A checked field path must be text of at most 120 characters.")
        if not isinstance(entry, dict) or entry.keys() != {"by", "at", "changed"}:
            raise Refused(400, "Each checked entry must contain exactly by, at and changed.")
        reviewer = entry["by"]
        if not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer) > 80:
            raise Refused(400, "The reviewer must be nonempty text of at most 80 characters.")
        if re.match(r"^[\W_]*(athena|kronos)", reviewer, re.IGNORECASE):   # KRONOS: the name before D179
            raise Refused(400, "ATHENA checks must be listed separately in athenaChecked.")
        if not isinstance(entry["at"], str) or not isinstance(entry["changed"], bool):
            raise Refused(400, "A checked entry requires text for at and a boolean for changed.")


def _known(body):
    """What the master list holds for this worker, from a request's "known" (D158): None when the request has none,
    and then ATHENA checks nothing. Only the kinds cv_checks knows are kept; the rest is ignored. Never stored."""
    known = body.get("known")
    if known is None:
        return None
    if (not isinstance(known, dict) or len(known) > MAX_KNOWN
            or any(not isinstance(v, (str, type(None))) or len(v or "") > MAX_KNOWN_TEXT for v in known.values())):
        raise Refused(400, '"known" is what the master list holds, as text: {"dateOfBirth": "1991-03-05", '
                           '"aadhaarLast4": "0124"}; "" or null for a kind it holds nothing of.')
    return {kind: value for kind, value in known.items() if kind in cv_checks.PATHS}


class Refused(Exception):
    """A request the service won't do: the HTTP status, and why in plain words."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def _masked(value):
    """Every string in a JSON value with its identity numbers cut to the last four (cv_text.mask)."""
    if isinstance(value, str):
        return cv_text.mask(value)
    if isinstance(value, list):
        return [_masked(item) for item in value]
    if isinstance(value, dict):
        return {key: _masked(item) for key, item in value.items()}
    return value


class Reader:
    """What the service does, apart from HTTP."""

    def __init__(self, data, roots=(), exe=None, lang="eng", rapid=False, max_pages=cv_text.MAX_PAGES, checked=None,
                 rules=ready_check.RULES):
        self.data = cv_read.outside_repo(data)
        self.cache, self.uploads = self.data / "text", self.data / "uploads"
        self.checked = cv_read.outside_repo(checked) if checked else self.data / "checked"
        for folder in (self.cache, self.checked, self.uploads):
            folder.mkdir(parents=True, exist_ok=True)
        for left in self.uploads.iterdir():   # a file sent while the service last stopped
            left.unlink()
        self.roots = [Path(root).resolve() for root in roots]
        self.exe, self.lang, self.rapid, self.max_pages = exe, lang, rapid, max_pages
        self.lock = threading.Lock()
        self.commit = commit()   # the code this process loaded: worked out once
        try:   # the work-ready check (D185): read once; when its rules can't be read, it is off and not listed
            self.rules, self.rules_problem = ready_check.load_rules(rules), None
        except ready_check.ReadyError as problem:
            self.rules, self.rules_problem = None, str(problem)

    def health(self):
        ocr = (["Tesseract", "RapidOCR"] if self.rapid else ["Tesseract"]) if self.exe else []
        # abilities (D182): only what this copy can do, so BlueForce shows only that. "ready-check" (D185) when the
        # work-ready rules were read. Planned: "documents" (KB-4) and "macro" (KB-3), added when they are built.
        abilities = ["cv-reading"] + (["copies"] if athena_fill else []) + (["ready-check"] if self.rules else [])
        return {"ok": True, "api": API, "engine": cv_read.ENGINE, "ocr": ocr, "busy": self.lock.locked(),
                "fill": ["xlsx", "docx"] if athena_fill else [], "commit": self.commit,
                "abilities": abilities, "pid": os.getpid()}

    def _filled(self, make, body):
        if not athena_fill:
            raise Refused(501, "This copy of the reader makes no Excel or Word files.")
        try:
            data = getattr(athena_fill, make)(body)
        except athena_fill.FillError as error:
            raise Refused(400, str(error)) from None
        return {"data": base64.b64encode(data).decode("ascii")}

    def fill_xlsx(self, body):
        return self._filled("workbook", body)

    def fill_docx(self, body):
        return self._filled("document", body)

    def ready(self, body):
        """What each worker still lacks before a person marks them work-ready (D185). Nothing is read or kept."""
        if self.rules is None:
            raise Refused(501, f"The work-ready check is off: {self.rules_problem}")
        try:
            as_of, workers = ready_check.validate(body)
        except ready_check.ReadyError as error:
            raise Refused(400, str(error)) from None
        return {"asOf": as_of.isoformat(), "results": [ready_check.check(one, self.rules, as_of) for one in workers]}

    def ready_xlsx(self, body):
        """The same check as an Excel list: the ready list, the expiry dates and a summary by trade (D185)."""
        answer = self.ready(body)
        return {"asOf": answer["asOf"], **self._filled("workbook", ready_check.sheets(answer["results"]))}

    def _under_root(self, given):
        path = Path(given)
        tries = [path] if path.is_absolute() else [root / path for root in self.roots]
        for found in (p.resolve() for p in tries):
            if any(found == root or root in found.parents for root in self.roots) and found.is_file():
                return found
        if not self.roots:
            raise Refused(403, "This service was started without --root: send the file itself.")
        if not any(any(p.resolve() == r or r in p.resolve().parents for r in self.roots) for p in tries):
            raise Refused(403, f"{path.name} is not in a folder this service reads from.")
        raise Refused(404, f"{path.name} was not found.")

    def _file(self, item, sent):
        """(the file to read, its name, its kind); a sent file is written to DIR/uploads and listed in `sent`."""
        if not isinstance(item, dict):
            raise Refused(400, "Each file is {\"path\": ...} or {\"name\": ..., \"data\": ...}.")
        kind = item.get("kind", "cv")
        if kind not in KINDS:
            raise Refused(400, 'A file\'s kind is "cv" or "other".')
        if isinstance(item.get("path"), str) and item["path"].strip():
            path = self._under_root(item["path"])
            name = path.name
        elif isinstance(item.get("data"), str):
            name = Path(str(item.get("name") or "")).name
            if not name:
                raise Refused(400, "A sent file needs its name.")
            try:
                raw = base64.b64decode(item["data"], validate=True)
            except (binascii.Error, ValueError):
                raise Refused(400, f"{name}: its data is not base64.") from None
            path = self.uploads / (secrets.token_hex(12) + Path(name).suffix.lower())
            path.write_bytes(raw)
            sent.append(path)
        else:
            raise Refused(400, "Each file is {\"path\": ...} or {\"name\": ..., \"data\": ...}.")
        if Path(name).suffix.lower() not in cv_text.SUPPORTED:
            raise Refused(415, f"{name}: only {', '.join(sorted(cv_text.SUPPORTED))} files are read.")
        return path, name, kind

    def read(self, body):
        worker = body.get("worker")
        if worker is not None and not (isinstance(worker, str) and WORKER.fullmatch(worker)):
            raise Refused(400, "worker is letters, digits, - and _ (at most 64).")
        files = body.get("files")
        if not isinstance(files, list) or not files:
            raise Refused(400, "files lists the worker's files.")
        if len(files) > MAX_FILES:
            raise Refused(413, f"At most {MAX_FILES} files at a time.")
        known = _known(body)
        sent = []
        with self.lock:
            try:
                given, names = {"cv": [], "other": []}, {}
                for item in files:
                    path, name, kind = self._file(item, sent)
                    given[kind].append(str(path))
                    names[path.name] = name
                draft = cv_read.read_one(given, self.cache, self.exe, self.lang, self.max_pages, self.rapid)
            finally:
                for path in sent:
                    path.unlink(missing_ok=True)

        def named(text):   # a sent file's own name, not the name it had in DIR/uploads
            for temporary, name in names.items():
                text = text.replace(temporary, name)
            return text
        extraction = {**draft["extraction"], "checkedBy": cv_checks.athena_checks(draft, known)}
        return {"worker": worker, "bfCv": draft["bfCv"], "mobile": draft["mobile"], "extraction": extraction,
                "files": [named(f) for f in draft["files"]], "pageCount": draft["pageCount"],
                "problems": [named(p) for p in draft["problems"]]}

    def keep_checked(self, body):
        worker = body.get("worker")
        if not (isinstance(worker, str) and WORKER.fullmatch(worker)):
            raise Refused(400, "worker is letters, digits, - and _ (at most 64).")
        if not isinstance(body.get("saved"), dict):
            raise Refused(400, "saved is the BF CV as the checker saved it.")
        if "checked" in body:
            _validate_checked(body["checked"])
        if "kronosChecked" in body:   # the name before D179, still read: these were never a person's checks
            if "athenaChecked" in body:
                raise Refused(400, "Send athenaChecked only (kronosChecked is its old name).")
            body = {**{k: v for k, v in body.items() if k != "kronosChecked"}, "athenaChecked": body["kronosChecked"]}
        by_athena = body.get("athenaChecked")
        if by_athena is not None and not (isinstance(by_athena, list) and len(by_athena) <= 200
                                          and all(isinstance(p, str) and len(p) <= 120 for p in by_athena)):
            raise Refused(400, "athenaChecked is a list of field paths.")
        record = {"id": worker, "at": dt.datetime.now().isoformat(timespec="seconds"),
                  **_masked({key: body[key] for key in KEPT_FROM_CHECK if key in body})}
        target = self.checked / f"{worker}.json"
        part = target.with_suffix(".part")
        part.write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
        part.replace(target)
        return {"kept": target.name}


def handler(reader, origins=(), token=None, log=True):
    """The HTTP side: checks who is asking, then hands the request to `reader`."""
    origins = set(origins)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = f"ATHENA-CV-reader/{API}"

        def log_message(self, fmt, *args):   # the method, path and status only: never what was read
            if log:
                sys.stderr.write(f"{self.log_date_time_string()} {fmt % args}\n")

        def _cors(self):
            origin = self.headers.get("Origin")
            return {"Access-Control-Allow-Origin": origin, "Vary": "Origin"} if origin in origins else {"Vary": "Origin"}

        def _send(self, status, value, extra=None):
            body = json.dumps(value, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            for name, text in {"Content-Type": "application/json; charset=utf-8", "Content-Length": str(len(body)),
                               "Cache-Control": "no-store", **self._cors(), **(extra or {})}.items():
                self.send_header(name, text)
            self.end_headers()
            self.wfile.write(body)

        def _check(self):
            """Refused unless the request names this PC, comes from an allowed page and carries the token."""
            port = self.server.server_address[1]
            if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
                raise Refused(400, "Ask for 127.0.0.1 or localhost.")
            origin = self.headers.get("Origin")
            if origin is not None and origin not in origins:
                raise Refused(403, "This page may not use the CV reader.")
            if token is not None and not hmac.compare_digest(self.headers.get("X-Reader-Token", ""), token):
                raise Refused(401, "The X-Reader-Token is missing or wrong.")

        def _refused(self, refused, unread_post=False):
            self.close_connection = True
            if unread_post:
                # Closing over unread POST data can reset a Windows client before it receives the refusal.
                length = self.headers.get("Content-Length", "")
                if length.isascii() and length.isdecimal() and len(length) <= 20:
                    remaining = min(int(length), 1024 * 1024)
                    deadline = time.monotonic() + 1.0
                    previous_timeout = self.connection.gettimeout()
                    try:
                        while remaining:
                            timeout = deadline - time.monotonic()
                            if timeout <= 0:
                                break
                            self.connection.settimeout(timeout)
                            chunk = self.rfile.read1(min(remaining, 64 * 1024))
                            if not chunk:
                                break
                            remaining -= len(chunk)
                    except OSError:
                        pass  # Send the refusal if the connection still permits it.
                    finally:
                        self.connection.settimeout(previous_timeout)
            self._send(refused.status, {"error": refused.message}, {"Connection": "close"})

        def do_OPTIONS(self):   # a browser page's preflight before its POST
            port = self.server.server_address[1]
            if (self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}")
                    or self.headers.get("Origin") not in origins):
                return self._refused(Refused(403, "This page may not use the CV reader."))
            self.send_response(204)
            for name, text in {**self._cors(), "Access-Control-Allow-Methods": "GET, POST",
                               "Access-Control-Allow-Headers": "Content-Type, X-Reader-Token",
                               "Access-Control-Max-Age": "600", "Content-Length": "0"}.items():
                self.send_header(name, text)
            self.end_headers()

        def do_GET(self):
            try:
                self._check()
                name = GET_ROUTES.get(self.path.split("?")[0])
                if name is None:
                    raise Refused(404, "Not found.")
                self._send(200, getattr(reader, name)())
            except Refused as refused:
                self._refused(refused)

        def do_POST(self):
            unread_post = True
            try:
                self._check()
                name = POST_ROUTES.get(self.path.split("?")[0])
                if name is None:
                    raise Refused(404, "Not found.")
                route = getattr(reader, name)
                if not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
                    raise Refused(415, "Send JSON (Content-Type: application/json).")
                length = self.headers.get("Content-Length")
                if length is None or not length.isdigit():
                    raise Refused(411, "Content-Length is needed.")
                if int(length) > MAX_BODY:
                    raise Refused(413, f"At most {MAX_BODY // (1024 * 1024)} MB at a time.")
                try:
                    payload = self.rfile.read(int(length))
                    unread_post = False
                    body = json.loads(payload.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    raise Refused(400, "The body is not JSON.") from None
                if not isinstance(body, dict):
                    raise Refused(400, "The body is a JSON object.")
                self._send(200, route(body))
            except Refused as refused:
                self._refused(refused, unread_post=unread_post)
            except Exception as error:   # never the file's text or name: they may be a person's
                sys.stderr.write(f"The reader failed: {type(error).__name__}\n")
                self._refused(Refused(500, f"The reader failed ({type(error).__name__})."))

    return Handler


def launcher(pid):
    """Waits on the program that started this service, BlueForce's launcher (--parent-pid, D182), so that ATHENA never
    outlives it, even when it was killed outright and ran no exit handler. Gives a function that returns once that
    program has ended, or None when it has ended already. On Windows it waits on a handle to the program, opened now,
    after checking that the program with that number began before this one, so a number Windows has since given to a
    newer program is never taken for the launcher. Elsewhere this process's parent changes when the launcher ends."""
    if sys.platform == "win32":
        return _windows_launcher(pid)
    if os.getppid() == pid:
        def parent_gone():
            while os.getppid() == pid:
                time.sleep(1)
        return parent_gone
    if not _running(pid):   # not this process's parent: asked by its number
        return None

    def gone():
        while _running(pid):
            time.sleep(1)
    return gone


def _running(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:   # someone else's program: still running
        return True
    return True


def _windows_launcher(pid):
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
    kernel32.GetProcessTimes.restype = wintypes.BOOL

    def began(handle):   # when the program started, in 100 ns steps; None when Windows does not say
        times = [wintypes.FILETIME() for _ in range(4)]
        if not kernel32.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
            return None
        return times[0].dwHighDateTime << 32 | times[0].dwLowDateTime

    synchronize, query_limited, no_such_program, infinite = 0x00100000, 0x1000, 87, 0xFFFFFFFF
    handle = kernel32.OpenProcess(synchronize | query_limited, False, pid)
    if not handle:
        if ctypes.get_last_error() == no_such_program:
            return None
        sys.stderr.write("The program that started the CV reader can't be watched: it runs until it is stopped.\n")
        return threading.Event().wait   # never returns
    theirs, ours = began(handle), began(kernel32.GetCurrentProcess())
    if (theirs is not None and ours is not None and theirs > ours) or kernel32.WaitForSingleObject(handle, 0) == 0:
        return None   # that number now names a newer program, or the launcher has ended
    return lambda: kernel32.WaitForSingleObject(handle, infinite)


def serve(reader, port=PORT, origins=(), token=None, log=True):
    """The server, listening on 127.0.0.1 (port 0: any free port); call serve_forever() on it."""
    server = ThreadingHTTPServer(("127.0.0.1", port), handler(reader, origins, token, log))
    server.daemon_threads = True
    return server


def main(argv=None):
    parser = argparse.ArgumentParser(description="The CV reader as a service on this PC, for BlueForce.")
    parser.add_argument("--data", required=True, help="folder outside the repo: text, checked answers, uploads")
    parser.add_argument("--checked", help="where checked answers go (default DATA/checked)")
    parser.add_argument("--root", action="append", default=[], help="a folder whose files may be read by path")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--allow-origin", action="append", default=[], help="a page allowed to call it, e.g. "
                        "http://localhost:5182")
    parser.add_argument("--token-file", help="a file holding the token every request must carry")
    parser.add_argument("--lang", default="eng+hin")
    parser.add_argument("--max-pages", type=int, default=cv_text.MAX_PAGES)
    parser.add_argument("--second", choices=("auto", "on", "off"), default="auto",
                        help="RapidOCR beside Tesseract: when installed (auto), required (on) or never (off)")
    parser.add_argument("--parent-pid", type=int, help="the program that started this service (BlueForce's launcher): "
                        "the service stops once it has ended (D182)")
    args = parser.parse_args(argv)
    waiting = None
    if args.parent_pid is not None:
        if args.parent_pid <= 0:
            parser.error("--parent-pid is a process number above 0")
        waiting = launcher(args.parent_pid)
        if waiting is None:
            print("The program that started the CV reader has already ended, so it does not start.", file=sys.stderr)
            return 1
    token = None
    if args.token_file:
        token = Path(args.token_file).read_text(encoding="utf-8").strip()
        if len(token) < 16:
            sys.exit(f"The token in {args.token_file} is shorter than 16 characters.")
    for root in args.root:
        if not Path(root).is_dir():
            sys.exit(f"{root} is not a folder.")
    exe, lang, rapid = cv_read.engines(args.lang, args.second)
    if exe and args.second == "on" and not rapid:
        return 1
    reader = Reader(args.data, args.root, exe, lang, rapid, args.max_pages, args.checked)
    try:
        server = serve(reader, args.port, args.allow_origin, token)
    except OSError as error:
        print(f"Port {args.port} can't be used ({error.strerror}): is the CV reader already running?")
        return 1
    print(f"The CV reader is listening on http://127.0.0.1:{server.server_address[1]}/ (this PC only). "
          "Press Ctrl+C to stop it.", flush=True)
    if waiting:
        def stop_with_the_launcher():
            waiting()
            print("The program that started the CV reader has ended, so the CV reader stops.", file=sys.stderr,
                  flush=True)
            server.shutdown()
        threading.Thread(target=stop_with_the_launcher, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
