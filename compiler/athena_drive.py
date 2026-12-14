"""Local ATHENA storage (D170). Only init and report create files, always exclusively."""
import argparse
import csv
import hashlib
import json
import re
import shutil
import stat
from datetime import date, timedelta
from pathlib import Path, PureWindowsPath

from errcodes import coded, tag

GB = 10**9
RESERVE = 30 * GB
# The two results folders share a single ceiling. Model bases count toward models.
PLAN = {
    "apps": (3, "Application versions"),
    "repo": (2, "Public code only"),
    "work/runs": (5, "Private run records"),
    "work/books": (50, "Original and changed workbooks"),
    "work/recipes": (2, "Private recipes"),
    "work/practice + sim": (5, "Practice and simulator results"),
    "memory": (5, "Private examples and index"),
    "train/data": (40, "Training datasets"),
    "train/runs": (70, "Training runs and checkpoints"),
    "models": (40, "Released models and models/base"),
    "mirror": (20, "Offline tools"),
    "backup": (25, "Weekly safety copies"),
    "reports": (3, "Monthly reports and logs"),
}
FOLDERS = [p for key in PLAN for p in key.split(" + ")] + ["models/base"]
BUDGETS = {"reserve_bytes": RESERVE, "limits_bytes": {k: n * GB for k, (n, _) in PLAN.items()}}
LISTS = {"sha256sums", "sha256sums.txt", "sha256.txt", "checksums.sha256"}
BOOKS = {".xls", ".xlsx", ".xlsm", ".xlsb", ".xlt", ".xltx", ".xltm", ".xla", ".xlam", ".ods"}
WEIGHTS = {".pt", ".pth", ".ckpt", ".safetensors", ".gguf", ".onnx", ".bin"}
COUNTS = {"runs": "work/runs", "recipes": "work/recipes",
          "training runs": "train/runs", "released models": "models"}


def kind(path):
    """Never descend through a link, a Windows junction or another reparse point."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return "absent"
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("link")
    if stat.S_ISDIR(info.st_mode):
        return "dir"
    if stat.S_ISREG(info.st_mode):
        return "file"
    raise ValueError("special file")


def validate_root(root):
    if not root.name or ".." in root.parts or root.drive.startswith("\\\\"):
        raise ValueError("local directory required")
    for part in [*reversed(root.parents), root]:
        if kind(part) == "file" or kind(part / ".git") != "absent":
            raise ValueError("unsafe location")


def init(root):
    validate_root(root)
    readme = root / "README.txt"
    config = root / "budgets.json"
    for folder in FOLDERS:
        current = root
        for part in folder.split("/"):
            current /= part
            if kind(current) == "file":
                raise ValueError("layout conflict")
    if kind(readme) == "dir" or kind(config) == "dir":
        raise ValueError("layout conflict")
    if config.exists() and json.loads(config.read_text(encoding="utf-8")) != BUDGETS:
        raise ValueError("budget conflict")
    for folder in FOLDERS:
        (root / folder).mkdir(parents=True, exist_ok=True)
    if not readme.exists():
        with readme.open("x", encoding="utf-8") as out:
            print("ATHENA storage. Keep 30 GB free. Never publish private records or models.", file=out)
            for key, (limit, description) in PLAN.items():
                print(f"{key}  {limit} GB  {description}", file=out)
            print("Use SHA256SUMS in apps, models, mirror and each work/books/<book>/<change>.", file=out)
            print("One line per file, with its SHA-256, two spaces and its relative path.", file=out)
    if not config.exists():
        with config.open("x", encoding="utf-8") as out:
            json.dump(BUDGETS, out, indent=2)
            out.write("\n")


def walk(folder):
    for path in folder.iterdir():
        if kind(path) == "dir":
            yield from walk(path)
        else:
            yield path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def manifest_errors(files):
    """Compare against the inventory. Never open a path supplied by a list."""
    payload = {p for p in files if p.name.lower() not in LISTS}
    inventory = {p.as_posix().casefold(): p for p in payload}
    if len(inventory) != len(payload):
        return 1
    verified = set()
    errors = 0
    for listing in set(files) - payload:
        lines = listing.read_text(encoding="utf-8-sig").splitlines()
        if not lines:
            errors += 1
        for line in lines:
            match = re.fullmatch(r"([0-9a-fA-F]{64})[ \t]+[*]?(.+)", line)
            if not match:
                errors += 1
                continue
            name = PureWindowsPath(match[2])
            if name.anchor or ".." in name.parts or ":" in match[2]:
                errors += 1
                continue
            target = inventory.get(listing.parent.joinpath(*name.parts).as_posix().casefold())
            if target is None or target in verified or digest(target) != match[1].lower():
                errors += 1
            else:
                verified.add(target)
    return errors + len(payload - verified)


def privacy_errors(files):
    public = files["repo"]
    sizes = {p.stat().st_size for p in public}
    private = {digest(p) for key in files if key.startswith("work/") for p in files[key]
               if p.stat().st_size in sizes}
    return sum(1 for p in public if p.suffix.lower() in BOOKS | WEIGHTS or (private and digest(p) in private))


def inspect(root):
    validate_root(root)
    for folder in ["work", "train", *FOLDERS]:
        if kind(root / folder) != "dir":
            raise ValueError("missing folder")
    config = root / "budgets.json"
    if kind(root / "README.txt") != "file" or kind(config) != "file":
        raise ValueError("missing initialization")
    if json.loads(config.read_text(encoding="utf-8")) != BUDGETS:
        raise ValueError("bad initialization")
    files = {key: [] if key.startswith("work/") else list(walk(root / key))
             for key in FOLDERS if key != "models/base"}
    # Include misplaced records in privacy checks without double-counting budgeted folders.
    work_folders = {root / key: key for key in files if key.startswith("work/")}
    files["work/other"] = []
    work = root / "work"
    for path in walk(work):
        top = work / path.relative_to(work).parts[0]
        files[work_folders.get(top, "work/other")].append(path)
    sizes = {key: sum(p.stat().st_size for folder in key.split(" + ") for p in files[folder]) for key in PLAN}
    counts = {}
    for label, folder in COUNTS.items():
        entries = (p.relative_to(root / folder).parts for p in files[folder])
        counts[label] = len({parts[0] for parts in entries if parts[-1].lower() not in LISTS
                             and not (folder == "models" and parts[0].lower() == "base")})
    errors = sum(manifest_errors(files[key]) for key in ("apps", "models", "mirror"))
    # S3 records are independent. Other files in sim and memory predate snapshots.
    for area, required in (("sim", {"results.json"}), ("memory", {"library.json", "triples.jsonl"})):
        for record in (root / area).iterdir():
            if record.name.startswith("s3-") and kind(record) == "dir":
                paths = list(record.iterdir())
                if {p.name for p in paths} != required | {"SHA256SUMS"} or any(kind(p) != "file" for p in paths):
                    errors += 1
                else:
                    errors += int(bool(manifest_errors(paths)))
    records = {}
    for path in files["work/books"]:
        parts = path.relative_to(root / "work/books").parts
        if len(parts) < 3:
            errors += 1
        else:
            records.setdefault(parts[:2], []).append(path)
    counts["workbook changes"] = len(records)
    errors += sum(manifest_errors(paths) for paths in records.values())
    disk = shutil.disk_usage(root)
    checks = {"integrity": errors, "privacy": privacy_errors(files),
              "reserve": int(disk.free < RESERVE),
              "budget": sum(sizes[k] > limit for k, limit in BUDGETS["limits_bytes"].items())}
    return disk, sizes, counts, checks


def previous(reports, today):
    last = today.replace(day=1) - timedelta(days=1)
    stem = f"ATHENA-storage-{last:%Y-%m}"
    candidates = {}
    for path in reports.glob(stem + "*.csv"):
        match = re.fullmatch(stem + r"(?:-(\d+))?\.csv", path.name)
        if match and kind(path.with_suffix(".txt")) == "file":
            candidates[int(match[1] or 1)] = path
    if not candidates:
        return {}
    with candidates[max(candidates)].open(encoding="utf-8-sig", newline="") as stream:
        return {row["item"]: int(row["bytes"]) for row in csv.DictReader(stream) if row["item"] in PLAN}


def report(root, today, disk, sizes, counts, checks):
    reports = root / "reports"
    before = previous(reports, today)
    rows = [("item", "bytes", "budget_bytes", "growth_bytes", "status", "count")]
    lines = [f"ATHENA storage {today:%Y-%m}", "All sizes in bytes. Growth is against last month."]
    for label, value in zip(("total", "used", "free"), (disk.total, disk.used, disk.free)):
        rows.append((label, value, "", "", "", ""))
        lines.append(f"Drive {label}  {value:,}")
    growth = {}
    for key, size in sizes.items():
        limit = BUDGETS["limits_bytes"][key]
        if key in before:
            growth[key] = size - before[key]
        status = "WARNING" if size * 5 > limit * 4 else "OK"
        rows.append((key, size, limit, growth.get(key, ""), status, ""))
        change = f"{growth[key]:+,}" if key in growth else "no baseline"
        lines.append(f"{key}  {size:,} / {limit:,}  {change}  {status}")
    for label, count in counts.items():
        rows.append((label, "", "", "", "", count))
        lines.append(f"{label}  {count}")
    for label, errors in checks.items():
        status = "FAIL" if errors else "OK"
        rows.append((label, "", "", "", status, errors))
        lines.append(f"{label}  {status}  {errors}")
    if growth and max(growth.values()) > 0:
        summary = f"This month {max(growth, key=growth.get)} grew the most."
    elif growth:
        summary = "No folder grew since last month."
    elif any(sizes.values()):
        summary = f"This month {max(sizes, key=sizes.get)} holds the most data."
    else:
        summary = "This month the storage folders are empty."
    lines.extend(["Thinned by this tool  none", summary])
    rows.extend([("thinned", "", "", "", "none", 0), (summary, "", "", "", "", "")])
    stem = f"ATHENA-storage-{today:%Y-%m}"
    number = 1
    while True:
        name = stem if number == 1 else f"{stem}-{number}"
        text, table = (reports / (name + ext) for ext in (".txt", ".csv"))
        if not text.exists() and not table.exists():
            break
        number += 1
    with text.open("x", encoding="utf-8") as out:
        out.write("\n".join(lines) + "\n")
    with table.open("x", encoding="utf-8-sig", newline="") as out:
        csv.writer(out).writerows(rows)
    return name


def main(argv):
    parser = argparse.ArgumentParser(prog="vclc drive")
    parser.add_argument("action", choices=["init", "check", "report"])
    parser.add_argument("root", type=Path, help="local ATHENA folder outside Git")
    args = parser.parse_args(argv)
    root = args.root.absolute()
    try:
        if args.action == "init":
            init(root)
            print("Storage ready")
            return 0
        disk, sizes, counts, checks = inspect(root)
        if args.action == "report":
            print(report(root, date.today(), disk, sizes, counts, checks))
        for key, size in sizes.items():
            if size * 5 > BUDGETS["limits_bytes"][key] * 4:
                print(f"WARNING  {key} above 80%")
        for key, errors in checks.items():
            print(f"{key} failures  {errors}")
        return int(any(checks.values()))
    except (OSError, ValueError, KeyError, TypeError, csv.Error):
        message = coded("Storage operation failed. Check the local folder, layout, links, permissions and budgets.", "K005")
        print(f"{message}{tag(message)}")
        return 1
