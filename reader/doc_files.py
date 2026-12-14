"""File one fully reviewed source at a time (D166). All console diagnostics use row numbers only."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path

import openpyxl
import pypdfium2 as pdf

import cv_text

REPO = Path(__file__).resolve().parents[1]
KINDS = {
    "cv": ("CV", "1 CV", "CV"), "aadhaar": ("Aadhaar", "2 ID", "Aadhaar"),
    "pan": ("PAN", "2 ID", "PAN"), "passport": ("Passport", "2 ID", "Passport"),
    "driving_licence": ("Driving licence", "2 ID", "Driving licence"),
    "voter_id": ("Voter / ration card", "2 ID", "Voter ID"),
    "certificate": ("Certificate", "3 Certificates", "Certificate"),
    "marksheet": ("Certificate", "3 Certificates", "Marksheet"), "bank": ("Bank", "4 Bank", "Bank passbook"),
    "esic": ("ESIC", "5 Other", "ESIC"), "uan_pf": ("UAN / PF", "5 Other", "UAN - PF"),
    "photo": ("Photo", "5 Other", "Photo"), "welding_photo": ("Welding photo", "5 Other", "Welding photo"),
    "other": ("Other", "5 Other", "Other - check"),
}
HEADERS = ("BF ID", "Name", "Source", "Pages", "Kind", "Subtype", "How sure", "Why",
           "Your kind", "Your pages", "Skip", "New file name")
COPIED = cv_text.IMAGES | {".docx", ".txt"}  # filed byte for byte as one document
UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED = re.compile(r"^(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³])(?:\s*\.|$)", re.I)


class Refusal(ValueError):
    """A fixed message safe to print beside a sheet row number."""


def check_name(value):
    if (not isinstance(value, str) or not value.strip() or value != value.strip()
            or value.endswith(".") or len(value.encode("utf-16-le")) > 240
            or UNSAFE.search(value) or RESERVED.match(value)):
        raise Refusal("Choose a safe Windows name of at most 120 characters.")
    return value


def page_numbers(value, limit):
    numbers = []
    for part in str(value).split(","):
        match = re.fullmatch(r"\s*([0-9]{1,9})(?:\s*-\s*([0-9]{1,9}))?\s*", part)
        if not match:
            raise Refusal("Enter page numbers or ranges separated by commas.")
        first, last = int(match[1]), int(match[2] or match[1])
        if not 1 <= first <= last <= limit:
            raise Refusal("Page number is outside this source.")
        numbers.extend(range(first, last + 1))
    return numbers


def git_ignored(top, path):
    """True only when git confirms that `path` is ignored in the work tree at `top` (a tracked file is not)."""
    try:
        done = subprocess.run(["git", "-C", str(top), "check-ignore", "-q", str(path)],
                              capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return False
    return done.returncode == 0


def runtime_home():
    """athena\\ when this code runs from ATHENA's private runtime (its app is athena\\app, KB-1, D180), else None.
    An update replaces that whole folder, so nothing is ever filed in it (D181), as cv_read.outside_repo keeps the
    reader's own data out of it."""
    home = REPO.parent
    return home.resolve() if cv_text.runtime_folder(home) else None


def guarded(path, forbidden):
    """Refuse a path in this repo, an archive or a source folder, and one inside any other git work tree unless
    that work tree ignores it (BlueForce-RealData lives in D:\\BlueForce's private history, which ignores data).
    In ATHENA's private runtime, refuse ATHENA's own folder too (D181)."""
    resolved = path.resolve()
    home = runtime_home()
    if home is not None and resolved.is_relative_to(home):
        raise Refusal("Choose an output folder outside ATHENA's own folder, which an update replaces.")
    if ("rar" in [p.casefold() for p in (*path.parts, *resolved.parts)]
            or any(resolved.is_relative_to(base) for base in forbidden)):
        raise Refusal("Choose an output folder outside repositories, archives and source folders.")
    top = next((p for p in (resolved, *resolved.parents) if (p / ".git").exists()), None)
    if top is not None and not git_ignored(top, resolved):
        raise Refusal("Choose an output folder outside repositories, archives and source folders.")
    return resolved


def inside(root, rel, forbidden):
    path = root / rel
    if not path.resolve().is_relative_to(root) or path.resolve() != path:
        raise Refusal("An output path leads outside its intended folder.")
    return guarded(path, forbidden)


def read_reviews(book, sources):
    sheet = book["Documents"]
    if tuple(c.value for c in sheet[1])[:len(HEADERS)] != HEADERS:
        raise Refusal("The Documents columns differ from the original workbook.")
    grouped = defaultdict(list)
    for n, row in enumerate(sheet.values, 1):
        row = (tuple(row) + (None,) * len(HEADERS))[:len(HEADERS)]  # columns Boss adds on the right are notes
        if n == 1 or not any(v not in (None, "") for v in row):
            continue
        key = str(row[2]).partition(" - ")[0]
        if key not in sources:
            raise Refusal(f"Row {n}: unknown source. Restore its original Source cell.")
        grouped[key].append((n, row))
    return grouped


def kind_code(typed):
    """A kind as Boss may type it: its code (uan_pf), its BlueForce label (UAN / PF) or its file name (UAN - PF)."""
    typed = str(typed).strip().casefold()
    aliases = {}
    for code, (label, _, stem) in KINDS.items():
        if code != "marksheet":
            aliases[label.casefold()] = code
        aliases.setdefault(stem.casefold(), code)
    code = aliases.get(typed, typed.replace(" ", "_"))
    if code not in KINDS:
        raise Refusal("Enter a recognised document kind.")
    return code


def choice(info, doc, kind, selected, name):
    """(kind, file name, pages) for one document to write; `doc` is ATHENA's proposal, or None for an added row."""
    kind = kind_code(kind) if kind else doc["kind"]
    default = KINDS[kind][2]
    if doc and kind == doc["kind"] == "certificate" and doc.get("subtype") not in (None, "other"):
        default += " - " + doc["subtype"].replace("_", " ").upper()
    stem = default if name in (None, "") else check_name(str(name))
    return kind, check_name(stem + Path(info["path"]).suffix.lower()), selected


def validated(info, rows, accept_high):
    """Compare original proposals to the sidecar before trusting the four editable columns. A row whose Pages cell
    is empty is a document Boss added (to split one of ATHENA's proposals): it needs Your kind and Your pages."""
    limit = info["pageCount"]
    originals = {tuple(d["pages"]): d for d in info["documents"]}
    found, used, result, errors = set(), set(info["dropped"]), [], {}
    waiting = False

    def take(selected):
        if len(set(selected)) != len(selected) or used.intersection(selected):
            raise Refusal("A page is assigned more than once.")
        used.update(selected)

    for n, row in rows:
        try:
            kind, pages, skip, name = row[8:12]
            skip_mark = str(skip or "").strip().lower()
            if skip_mark not in ("", "yes", "y", "x", "true", "1"):
                raise Refusal("Mark Skip with Yes or leave it empty.")
            if row[3] in (None, ""):
                if any(v not in (None, "") for v in row[4:8]):
                    raise Refusal("Restore the original document row and use Your pages for corrections.")
                if skip_mark or not kind or pages in (None, ""):
                    raise Refusal("An added row needs Your kind and Your pages, and no Skip.")
                selected = page_numbers(pages, limit)
                take(selected)
                result.append(choice(info, None, kind, selected, name))
                continue
            proposed = tuple(page_numbers(row[3], limit))
            doc = originals.get(proposed)
            if not doc or proposed in found:
                raise Refusal("Restore the original document row and use Your pages for corrections.")
            found.add(proposed)
            if ((row[0] or "") != info["bfId"] or (row[1] or "") != info["name"]
                    or row[4:7] != (doc["kind"], doc.get("subtype"), doc["confidence"].title())):
                raise Refusal("Restore the original worker, kind and confidence columns.")
            auto = accept_high and doc["confidence"] == "high" and all(v in (None, "") for v in row[8:12])
            if not skip_mark and not kind and not auto:
                waiting = True
                continue
            selected = page_numbers(row[3] if pages in (None, "") else pages, limit)
            take(selected)
            if not skip_mark:
                result.append(choice(info, doc, kind, selected, name))
        except Refusal as error:
            errors[n] = str(error)
    first = rows[0][0] if rows else 0
    if found != originals.keys():
        errors.setdefault(first, "An original document row is missing.")
    if not errors and not waiting and used != set(range(1, limit + 1)):
        errors[first] = "A page is neither used nor skipped."
    return result, waiting, errors


def review_mark(choices):
    """What Boss chose for a source, so a later run can tell a changed review from the one already filed."""
    return hashlib.sha256(json.dumps(sorted(choices), ensure_ascii=False).encode()).hexdigest()


def dump_atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as file:
        temp = Path(file.name)
        try:
            json.dump(data, file, ensure_ascii=False, indent=1)
            file.flush()
            os.fsync(file.fileno())
        except BaseException:
            file.close()
            temp.unlink()
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


@contextmanager
def output_lock(root, forbidden):
    """OS releases this lock even if the command is interrupted."""
    path = inside(root, ".documents.lock", forbidden)
    with path.open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise Refusal("Another filing run is active. Try again when it finishes.") from error
        yield


def available(path, reserved, numbered):
    num = 1  # an unnumbered "Aadhaar.pdf" counts as the first, so the next is "Aadhaar 2.pdf"
    candidate = path if not numbered else path.with_name(path.stem + " 1" + path.suffix)
    while candidate.exists() or candidate.is_symlink() or candidate in reserved:
        num += 1
        tail = f" {num}{path.suffix}"
        stem = path.stem
        while len((stem + tail).encode("utf-16-le")) > 240:
            stem = stem[:-1]
        candidate = path.with_name(stem + tail)
    reserved.add(candidate)
    return candidate


def build_file(temp, raw, suffix, pages):
    if suffix == ".pdf":
        with pdf.PdfDocument(raw) as source, pdf.PdfDocument.new() as dest:
            dest.import_pages(source, pages=[n - 1 for n in pages])
            dest.save(str(temp))
        with pdf.PdfDocument(str(temp)) as check:
            if len(check) != len(pages):
                raise Refusal("The saved PDF page count differs from the review.")
    else:
        if pages != [1]:
            raise Refusal("A picture or Word file must be copied as one document.")
        temp.write_bytes(raw)


def folder_for(info, left):
    key = info["worker"]
    if re.fullmatch(r"BFID-0[1-9]-[0-9]{5}", key, re.I):
        label = key.upper()
    else:
        match = re.fullmatch(r"(?:r-|BFID-)?([0-9]{7})", key, re.I)
        if not match:
            raise Refusal("Unknown worker ID.")
        group, serial = divmod(int(match[1]), 100000)
        if group not in (10, 12, 13, 14, 15, 16, 17, 18, 19):
            raise Refusal("Unknown worker ID group.")
        if group == 12:
            serial += 90000
        if serial > 99999:
            raise Refusal("Worker ID is outside the display range.")
        label = f"BFID-{1 if group in (10, 12) else group - 10:02}-{serial:05}"
    tail = " (Left)" if key in left else ""
    name = UNSAFE.sub(" ", info["name"]).strip(" .")
    value = (label + " " + name).rstrip()
    while len((value + tail).encode("utf-16-le")) > 240:
        value = value[:-1]
    return check_name(value.rstrip(" .") + tail)


def signature(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def project(records):
    workers = {}
    for rec in records.values():
        if not rec["files"]:
            continue
        worker = workers.setdefault(rec["worker"], {"folders": [], "left": rec["left"], "files": []})
        if rec["folder"] not in worker["folders"]:
            worker["folders"].append(rec["folder"])
        worker["files"].extend(rec["files"])
    return {"workers": workers}


def publish(temp, final):
    if os.name == "nt":
        os.rename(temp, final)  # Windows rename refuses an existing destination.
    else:
        os.link(temp, final)
        temp.unlink()


def finish_pending(root, forbidden, ledger, log, index):
    """Roll forward a verified batch after interruption; both JSON files are atomic replacements."""
    pending = ledger["pending"]
    done = ledger["done"]
    before = project(done)
    after = project({**done, pending["key"]: pending["record"]})
    if index.exists() and read_json(index) not in (before, after):
        raise Refusal("The document index changed outside ATHENA.")
    for item in pending["staged"]:
        temp = inside(root, item["temp"], forbidden)
        final = inside(root, item["final"], forbidden)
        if temp.exists():
            if signature(temp) != item["digest"]:
                raise Refusal("A staged output changed. Check the pending run.")
            if final.exists() and os.path.samefile(temp, final):
                temp.unlink()  # POSIX interruption between link and unlink
            else:
                publish(temp, final)
        elif not final.is_file() or signature(final) != item["digest"]:
            raise Refusal("A pending output is missing or changed.")
    dump_atomic(index, after)
    done[pending["key"]] = pending["record"]
    del ledger["pending"]
    dump_atomic(log, ledger)


def file_source(root, forbidden, info, raw, choices, folder, left, numbered, ledger, log, index, key):
    files, staged, temps, reserved = [], [], [], set()
    pending_saved = False
    try:
        for kind, name, pages in choices:
            requested = inside(root, Path(folder) / KINDS[kind][1] / name, forbidden)
            requested.parent.mkdir(parents=True, exist_ok=True)
            final = available(requested, reserved, numbered[requested] > 1)
            check_name(final.name)
            with tempfile.NamedTemporaryFile(dir=final.parent, prefix=".athena-", delete=False) as file:
                temp = Path(file.name)
            temps.append(temp)
            suffix = Path(info["path"]).suffix.lower()
            build_file(temp, raw, suffix, pages)
            rel = final.relative_to(root).as_posix()
            files.append({"path": rel, "name": final.name, "kind": KINDS[kind][0],
                          "kb": (temp.stat().st_size + 1023) // 1024, "viewable": suffix != ".docx",
                          "source": {"path": info["path"], "pages": pages}})
            staged.append({"temp": temp.relative_to(root).as_posix(), "final": rel, "digest": signature(temp)})
        written = sum(len(f["source"]["pages"]) for f in files)
        skipped = info["pageCount"] - sum(len(pages) for _, _, pages in choices)
        if written + skipped != info["pageCount"]:
            raise Refusal("Output and skipped pages do not match the source.")
        record = {"worker": info["worker"], "folder": folder, "left": info["worker"] in left, "files": files,
                  "sha256": info["sha256"], "review": review_mark(choices),
                  "pagesWritten": written, "pagesSkipped": skipped}
        ledger["pending"] = {"key": key, "record": record, "staged": staged}
        dump_atomic(log, ledger)
        pending_saved = True
        finish_pending(root, forbidden, ledger, log, index)
        return record
    finally:
        if not pending_saved:
            ledger.pop("pending", None)
            for temp in temps:
                temp.unlink(missing_ok=True)


def apply_review(workbook, output, accept_high=False, left_path=None):
    try:
        return _apply(workbook, output, accept_high, left_path)
    except Refusal as error:
        print(str(error), file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError, pdf.PdfiumError):
        print("The review, source mapping or filing records could not be read or saved.", file=sys.stderr)
    return 1


def _apply(workbook, output, accept_high, left_path):
    sidecar = workbook.with_suffix(".sources.json")
    if not sidecar.is_file():
        raise Refusal("This workbook needs its matching sources file. Generate a new review pair if missing.")
    mapping = read_json(sidecar)
    sources = mapping["sources"]
    left = read_json(Path(left_path)) if left_path else []
    if not isinstance(left, list) or not all(isinstance(k, str) for k in left):
        raise Refusal("Left must be a JSON list of worker keys.")
    forbidden = {REPO}
    for info in sources.values():
        path = Path(info["path"])
        if not path.is_absolute():
            raise Refusal("The source mapping needs absolute paths.")
        forbidden.add(path.resolve().parent)
    root = guarded(output, forbidden)
    book = openpyxl.load_workbook(workbook, read_only=True)
    try:
        if not mapping["review"] or book.properties.identifier != mapping["review"]:
            raise Refusal("The workbook and source mapping do not match.")
        rows = read_reviews(book, sources)
    finally:
        book.close()
    jobs, owners, folders = [], defaultdict(set), {}
    counts = Counter()
    for key, info in sources.items():
        worker = info["worker"]
        try:
            folder = folder_for(info, left)
        except Refusal as error:
            if worker not in folders:
                print(f"{key}: {error}", file=sys.stderr)
                counts["refused"] += 1
            folders[worker] = None
            continue
        folders[worker] = folder
        owners[folder.casefold()].add(worker)
        jobs.append((key, info, folder))
    ready, numbered = [], Counter()
    for key, info, folder in jobs:
        try:
            if len(owners[folder.casefold()]) > 1:
                raise Refusal("Two worker IDs would use the same folder.")
            path = Path(info["path"])
            if path.stat().st_size != info["size"] or signature(path) != info["sha256"]:
                raise Refusal("The source changed after review.")
            choices, waiting, errors = validated(info, rows[key], accept_high)
            if errors:
                for n, message in sorted(errors.items()):
                    print(f"{key}, row {n}: {message}", file=sys.stderr)
                counts["refused"] += 1
                continue
            if waiting:
                counts["waiting"] += 1
                continue
            for kind, name, _ in choices:
                requested = inside(root, Path(folder) / KINDS[kind][1] / name, forbidden)
                numbered[requested] += 1
            ready.append((key, info, folder, choices))
        except (OSError, Refusal) as error:
            print(f"{key}: {error if isinstance(error, Refusal) else 'Source is unavailable.'}", file=sys.stderr)
            counts["refused"] += 1
    if ready:
        root.mkdir(parents=True, exist_ok=True)
        with output_lock(root, forbidden):
            log = inside(root, "documents-log.json", forbidden)
            index = inside(root, "documents.json", forbidden)
            ledger = read_json(log) if log.exists() else {"version": 1, "done": {}}
            if ledger.get("version") != 1 or not isinstance(ledger.get("done"), dict):
                raise Refusal("The filing log is unrecognised.")
            if "pending" in ledger:
                finish_pending(root, forbidden, ledger, log, index)
            if index.exists() and (not log.exists() or read_json(index) != project(ledger["done"])):
                raise Refusal("The document index is not the index recorded by ATHENA.")
            if ledger["done"] and not index.exists():
                raise Refusal("The document index is missing.")
            for source_key, info, folder, choices in ready:
                try:
                    raw = Path(info["path"]).read_bytes()
                    if hashlib.sha256(raw).hexdigest() != info["sha256"]:
                        raise Refusal("The source changed after review.")
                    key = json.dumps([info["worker"], os.path.normcase(info["path"])])
                    if key in ledger["done"]:
                        if ledger["done"][key]["sha256"] != info["sha256"]:
                            raise Refusal("A different version of this source was already filed.")
                        if ledger["done"][key].get("review") != review_mark(choices):
                            raise Refusal("Already filed with other choices. ATHENA leaves filed files as they are.")
                        counts["already"] += 1
                        continue
                    if any(r["folder"].casefold() == folder.casefold() and r["worker"] != info["worker"]
                           for r in ledger["done"].values()):
                        raise Refusal("Another worker already uses that folder.")
                    suffix = Path(info["path"]).suffix.lower()
                    if suffix == ".pdf":
                        with pdf.PdfDocument(raw) as doc:
                            actual = len(doc)
                    elif suffix in COPIED:
                        actual = 1
                    else:
                        raise Refusal("Only PDFs, pictures, Word and text files can be filed.")
                    if actual != info["pageCount"]:
                        raise Refusal("The original page count differs from the review.")
                    record = file_source(root, forbidden, info, raw, choices, folder, left, numbered, ledger, log,
                                         index, key)
                    counts["filed"] += 1
                    counts["files"] += len(record["files"])
                    counts["pages written"] += record["pagesWritten"]
                    counts["pages skipped"] += record["pagesSkipped"]
                except (Refusal, OSError, pdf.PdfiumError) as error:
                    if "pending" in ledger:
                        raise
                    print(f"{source_key}: {error if isinstance(error, Refusal) else 'Could not file this source.'}",
                          file=sys.stderr)
                    counts["refused"] += 1
    print(f"{counts['filed']} sources filed ({counts['files']} files, {counts['pages written']} pages written, "
          f"{counts['pages skipped']} skipped), {counts['already']} already filed, "
          f"{counts['waiting']} waiting for review, {counts['refused']} refused")
    return int(bool(counts["refused"]))

