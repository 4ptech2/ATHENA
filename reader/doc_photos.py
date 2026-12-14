"""DS-8. Local review of embedded pictures and filed photos. Never select by inference."""
import argparse
from collections import Counter
import hashlib
import json
import re
import stat
import subprocess
import struct
import sys
import zlib
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath

WORKER = re.compile(r"(?:r-[0-9]{7}|BFID-0[0-9]-[0-9]{5})")
MAX_BYTES = 64 * 1024 * 1024
MAX_PIXELS = 16_000_000
ID_KINDS = {"Aadhaar", "PAN", "Passport", "Driving licence", "Voter / ration card"}


def require(condition):
    if not condition:
        raise ValueError("invalid photo input")


def local(path):
    """Check each component before descending. Reject links and Windows reparse points."""
    require(path.is_absolute() and not path.drive.startswith("\\\\") and ".." not in path.parts)
    for part in (*reversed(path.parents), path):
        require(":" not in part.name and not part.name.endswith((" ", ".")))
        info = part.lstat()
        require(not stat.S_ISLNK(info.st_mode) and
                not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    return path


def fresh(path, source):
    local(path.parent)
    require(path.name and path.name not in (".", "..") and ":" not in path.name
            and not path.name.endswith((" ", ".")) and not path.is_relative_to(source))
    # Test the prospective directory itself, including directory-only rules.
    # Refuse missing Git, malformed repositories and tracked but missing files.
    for parent in (path, *path.parents):
        require(parent.name.casefold() != ".git")
        if parent != path and (parent / ".git").exists():
            rel = path.relative_to(parent).as_posix() + "/"
            git = ["git", "-C", str(parent)]
            ignored = subprocess.run([*git, "check-ignore", "-q", "--", rel], capture_output=True)
            require(ignored.returncode == 0)
            tracked = subprocess.run([*git, "--literal-pathspecs", "ls-files", "--", rel], capture_output=True)
            require(tracked.returncode == 0 and not tracked.stdout)
    path.mkdir()


def read(path):
    require(local(path).is_file() and 0 < path.stat().st_size <= MAX_BYTES)
    return path.read_bytes()


def write(path, data):
    with path.open("xb") as out:
        out.write(data)


def encode(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=True, indent=1) + "\n").encode("ascii")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dimensions(w, h):
    require(w > 0 and h > 0 and w * h <= MAX_PIXELS)
    return w, h


def size(data, ext):
    require(len(data) <= MAX_BYTES)
    if ext == "png":
        require(data.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR") and data.endswith(b"IEND\xaeB\x60\x82"))
        return dimensions(*struct.unpack(">II", data[16:24]))
    # Camera padding may follow EOI. Keep the original bytes and reject arbitrary trailers.
    require(ext == "jpg" and data.startswith(b"\xff\xd8")
            and data.rstrip(b"\x00\xff \t\r\n").endswith(b"\xff\xd9"))
    pos = 2
    while pos + 4 < len(data) and data[pos] == 255:
        pos += 1
        if data[pos] == 255:
            continue
        marker = data[pos]
        length = int.from_bytes(data[pos + 1:pos + 3], "big")
        require(length >= 2 and pos + 1 + length <= len(data))
        if marker in (192, 193, 194):
            require(length >= 8)
            h, w = struct.unpack(">HH", data[pos + 4:pos + 8])
            return dimensions(w, h)
        pos += length + 1
    raise ValueError("no frame")


def png(bitmap):
    """Convert PDFium's padded rows to PNG without an optional imaging dependency."""
    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))

    w, h = dimensions(bitmap.width, bitmap.height)
    channels = {"L": 1, "BGR": 3, "BGRX": 4, "BGRA": 4}[bitmap.mode]
    color = {"L": 0, "BGR": 2, "BGRX": 2, "BGRA": 6}[bitmap.mode]
    buf = memoryview(bitmap.buffer).cast("B")
    rows = bytearray()
    for y in range(h):
        start = y * bitmap.stride
        row = bytes(buf[start:start + w * channels])
        rows.append(0)
        if channels == 1:
            rows.extend(row)
            continue
        step = 4 if color == 6 else 3
        converted = bytearray(w * step)
        for i in range(step):
            converted[i::step] = row[(2, 1, 0, 3)[i]::channels]
        rows.extend(converted)
    header = struct.pack(">IIBBBBB", w, h, 8, color, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def embedded(data, counts):
    import pypdfium2 as pdf

    with pdf.PdfDocument(data) as doc:
        for n in range(len(doc)):
            page = doc[n]
            try:
                area = page.get_width() * page.get_height()
                objects = page.get_objects(filter=[pdf.raw.FPDF_PAGEOBJ_IMAGE])
                for i, image in enumerate(objects, 1):
                    try:
                        dimensions(*image.get_px_size())
                        x, y, right, top = image.get_bounds()
                        full = abs((right - x) * (top - y)) >= area * 0.8
                        # Copy to independent PNG bytes while PDFium owns the bitmap.
                        yield png(image.get_bitmap()), n + 1, i, full
                    except (pdf.PdfiumError, ValueError, KeyError):
                        counts["errors"] += 1
            finally:
                page.close()


def records(index):
    """DS-4 keys workers by internal key or display BF ID, each with one or more folders."""
    workers = index["workers"]
    require(isinstance(workers, dict) and workers)
    owners = set()
    for key, worker in workers.items():
        require(WORKER.fullmatch(key))
        folders = worker["folders"]
        require(isinstance(folders, list) and folders and isinstance(worker["files"], list))
        for folder in folders:
            require(isinstance(folder, str) and folder and folder.casefold() not in owners)
            owners.add(folder.casefold())
        yield dict(worker, worker=key)


def sources(row, root):
    for item in row["files"]:
        kind = item["kind"]
        if kind not in ID_KINDS | {"CV", "Photo"}:
            continue
        rel = item["path"]
        parts = rel.split("/")
        require(len(parts) == 3 and parts[0] in row["folders"] and "\\" not in rel
                and all(p and p not in (".", "..") and ":" not in p and not PureWindowsPath(p).is_reserved()
                        for p in parts))
        expected = "1 CV" if kind == "CV" else "5 Other" if kind == "Photo" else "2 ID"
        require(parts[1] == expected)
        path = root.joinpath(*parts)
        ext = path.suffix.lower()
        if kind == "Photo" and ext in (".jpg", ".jpeg", ".png"):
            yield path, rel, "png" if ext == ".png" else "jpg"
        elif ext == ".pdf":
            yield path, rel, "pdf"


def plan(root, out):
    import pypdfium2 as pdf

    rows = list(records(json.loads(read(root / "documents.json"))))
    for row in rows:
        list(sources(row, root))  # Validate every mapping before creating any output.
    fresh(out, root)
    images = out / "images"
    images.mkdir()
    counts = dict(workers=len(rows), offered=0, sources=0, candidates=0, full_pages=0, duplicates=0, errors=0)
    workers = {}
    for row in rows:
        key = row["worker"]
        choices = workers[key] = {}
        for path, rel, ext in sources(row, root):
            counts["sources"] += 1
            try:
                data = read(path)
                pictures = embedded(data, counts) if ext == "pdf" else [(data, None, None, False)]
                for body, page, number, full in pictures:
                    fmt = "png" if page else ext
                    w, h = size(body, fmt)
                    digest = sha(body)
                    if digest in choices:
                        counts["duplicates"] += 1
                        continue
                    name = f"images/{key}-{digest}.{fmt}"
                    write(out / name, body)
                    choices[digest] = {"file": name, "width": w, "height": h, "fullPage": full,
                                       "mime": "image/png" if fmt == "png" else "image/jpeg",
                                       "from": {"path": rel, "page": page, "image": number}}
                    counts["full_pages"] += int(full)
                    counts["candidates"] += 1
            except (FileNotFoundError, pdf.PdfiumError, ValueError, struct.error):
                counts["errors"] += 1
        counts["offered"] += int(bool(choices))
    manifest = encode({"version": 1, "workers": workers, "counts": counts})
    write(out / "candidates.json", manifest)
    write(out / "review.html", preview(workers, sha(manifest)).encode("utf-8"))
    return counts


def preview(workers, token):
    page = ["""<!doctype html><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:;
style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>KRONOS | Choose photos</title>
<style>
body{font:16px system-ui;margin:auto;max-width:1100px;background:#f4f7fa;color:#193149;padding:24px}
header{position:sticky;top:0;background:#193149;color:white;padding:15px;z-index:1}
button{padding:10px;font-weight:bold;border:none;background:#85e5ce;color:#17343b}
fieldset{border:0;background:white;margin:24px 0;padding:16px}
legend{font-weight:bold;background:#dce9f3;padding:6px}
label{display:inline-grid;vertical-align:top;padding:10px;gap:6px;cursor:pointer}
label:has(:checked){outline:3px solid teal;background:#eafaf6}
img{width:210px;height:225px;object-fit:contain}
</style><h1>Choose profile photos</h1>
<p>Check each picture carefully. A scan may show a whole document. Leave it out if unsure.
Click a picture to select it. Keep this private review on this PC.</p>
<header><button id="save">Save choices on this PC</button> <span id="status"></span></header>"""]
    occurrences = Counter(digest for group in workers.values() for digest in group)
    for key, group in workers.items():
        if not group:
            continue
        page.append(f'<fieldset><legend>{key}</legend><label><input type="radio" name="{key}" value="none">None</label>')
        for digest, row in group.items():
            label = "Full page — check" if row["fullPage"] else "Picture"
            if occurrences[digest] > 1:
                label += f' | Same picture in {occurrences[digest]} workers'
            if row["from"]["page"]:
                label += f' · page {row["from"]["page"]}'
            page.append(f'<label><input type="radio" name="{key}" value="{digest}">'
                        f'<img loading="lazy" src="{row["file"]}" alt="Candidate">{label}'
                        f' · {row["width"]} × {row["height"]}</label>')
        page.append("</fieldset>")
    page.append("""<script>
const choices = () => Object.fromEntries(Array.from(document.querySelectorAll('input:checked'), e=>[e.name,e.value]));
document.onchange = () => document.querySelector('#status').textContent =
    Object.keys(choices()).length + ' reviewed of ' + document.querySelectorAll('fieldset').length;
document.querySelector('#save').onclick = () => {
    const workers = choices();
    if(Object.keys(workers).length !== document.querySelectorAll('fieldset').length){
        alert('Choose one picture or None for every worker shown.'); return;
    }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([JSON.stringify({manifest:'TOKEN',workers})],{type:'application/json'}));
    a.download='choices.json'; a.click(); setTimeout(()=>URL.revokeObjectURL(a.href),10000);
};
</script>""".replace("TOKEN", token))
    return "\n".join(page)


def apply(run, choices, out):
    manifest = read(run / "candidates.json")
    review = json.loads(read(choices))
    require(review["manifest"] == sha(manifest))
    index = json.loads(manifest)
    require(index["version"] == 1)
    groups = index["workers"]
    selected = review["workers"]
    require(isinstance(selected, dict) and set(selected) == {k for k, group in groups.items() if group})
    require(bool(selected))
    approved = {}
    for key, digest in selected.items():
        if digest == "none":
            continue
        require(WORKER.fullmatch(key) and re.fullmatch("[0-9a-f]{64}", digest))
        require(digest in groups[key])
        row = groups[key][digest]
        ext = {"image/png": "png", "image/jpeg": "jpg"}[row["mime"]]
        require(row["file"] == f"images/{key}-{digest}.{ext}")
        data = read(run / row["file"])
        require(sha(data) == digest and size(data, ext) == (row["width"], row["height"]))
        approved[key] = dict(photo=f"chosen/{key}/{digest}.{ext}", sha256=digest,
                             width=row["width"], height=row["height"], mime=row["mime"],
                             chosenAt=datetime.now(timezone.utc).isoformat(), **{"from": row["from"]})
    fresh(out, run)
    for key, entry in approved.items():
        target = out / entry["photo"]
        target.parent.mkdir(parents=True)
        body = read(run / groups[key][entry["sha256"]]["file"])
        require(sha(body) == entry["sha256"])
        write(target, body)
        require(sha(read(target)) == entry["sha256"])
    index = encode({"version": 1, "workers": approved})
    write(out / "photos.json", index)
    write(out / "SHA256SUMS", (sha(index) + "  photos.json\n").encode("ascii"))
    return {"reviewed": len(selected), "chosen": len(approved)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("plan", "apply"):
        command = commands.add_parser(action)
        command.add_argument("source", type=Path)
        if action == "apply":
            command.add_argument("choices", type=Path)
        command.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "plan":
            counts = plan(args.source, args.out)
        else:
            counts = apply(args.source, args.choices, args.out)
    except (KeyError, ValueError, OSError, TypeError, AttributeError, ImportError, OverflowError):
        print("Stopped. Check local paths, packages, index and choices. Use a fresh output folder.")
        return 1
    print(json.dumps(counts, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
