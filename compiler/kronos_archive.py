"""Local, append-only saves for KRONOS Offline (D171). Standard library only."""
import hashlib
import io
import json
import re
import secrets
import zipfile
from datetime import datetime
from pathlib import Path

from kronos_drive import kind, validate_root

MAX_BODY = 128 * 1024 * 1024
MAX_META = 4 * 1024 * 1024
KINDS = {"Saved the macro", "Filled a Word template", "Made a changed copy of a workbook"}


def work_folder(drive):
    """Accept only a local, initialized S1 drive, including on subsequent saves."""
    root = Path(drive)
    if not root.is_absolute():
        raise ValueError("absolute path required")
    work = root / "work"
    for folder in (work / "books", work / "runs"):
        validate_root(folder)
        if kind(folder) != "dir":
            raise ValueError("missing work folder")
    if kind(root / "budgets.json") != "file" or kind(root / "README.txt") != "file":
        raise ValueError("initialize storage first")
    return work


def document(data):
    # Only inspect the directory. Never extract or execute anything from the workbook.
    with zipfile.ZipFile(io.BytesIO(data)) as book:
        if "xl/workbook.xml" not in book.namelist() or "[Content_Types].xml" not in book.namelist():
            raise ValueError("not an Excel workbook")


def decode(body):
    # One line of UTF-8 JSON, then the original and changed workbook bytes, if present.
    split = body.find(b"\n", 0, MAX_META + 1)
    if split <= 0 or len(body) > MAX_BODY:
        raise ValueError("invalid record")
    meta = json.loads(body[:split].decode("utf-8"))
    if not isinstance(meta, dict) or set(meta) != {"run", "originalSize", "changes", "macro"}:
        raise ValueError("invalid envelope")
    run = meta["run"]
    if not isinstance(run, dict) or set(run) != {"kind", "title", "recipe", "request", "files", "when"}:
        raise ValueError("invalid run")
    if not all(isinstance(run[k], str) for k in run if k != "files") or run["kind"] not in KINDS:
        raise ValueError("invalid run kind")
    names = run["files"]
    if not isinstance(names, list) or len(names) > 2 or not all(isinstance(n, str) for n in names):
        raise ValueError("invalid file labels")
    size = meta["originalSize"]
    if type(size) is not int or not isinstance(meta["macro"], str):
        raise ValueError("invalid metadata")
    if run["kind"] != "Made a changed copy of a workbook":
        if size or len(body) != split + 1 or meta["changes"] is not None:
            raise ValueError("unexpected attachments")
        return meta, None
    if not names or not re.fullmatch(r'[^\\/:*?"<>|\x00-\x1f]+\.xls[mx]', names[0], re.I):
        raise ValueError("invalid workbook name")
    if not isinstance(meta["changes"], dict) or not 0 < size < len(body) - split - 1:
        raise ValueError("missing workbook pair")
    original = body[split + 1:split + 1 + size]
    changed = body[split + 1 + size:]
    document(original)
    document(changed)
    return meta, (original, changed)


def write_new(folder, name, data):
    with (folder / name).open("xb") as stream:
        stream.write(data)


def encoded(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def save(drive, body):
    meta, pair = decode(body)
    run = meta["run"]
    work = work_folder(drive)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    key = stamp + "-" + secrets.token_hex(6)
    record = work / "runs" / ("offline-" + key)
    if pair:
        name = run["files"][0]
        # The client never chooses a path. The same original name has a stable local group.
        group = work / "books" / ("book-" + hashlib.sha256(name.encode()).hexdigest()[:20])
        validate_root(group)
        group.mkdir(exist_ok=True)
        if kind(group) != "dir":
            raise ValueError("unsafe book group")
        suffix = name[-5:].lower()
        payload = {"original" + suffix: pair[0], "changed" + suffix: pair[1],
                   "changes.json": encoded({"run": record.name, "file": name, "changes": meta["changes"]})}
        hashes = "".join(f"{hashlib.sha256(data).hexdigest()}  {file}\n" for file, data in payload.items())
        book = group / key
        run["book"] = book.relative_to(work).as_posix()
    run_bytes = encoded(run)
    macro = meta["macro"].encode("utf-8")
    record.mkdir()
    if pair:
        book.mkdir()
        for file, data in payload.items():
            write_new(book, file, data)
        write_new(book, "SHA256SUMS", hashes.encode("ascii"))
    if macro:
        write_new(record, "macro.bas", macro)
    write_new(record, "run.json", run_bytes)
