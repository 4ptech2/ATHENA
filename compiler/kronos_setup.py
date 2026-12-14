"""Day-one storage kit (D173). Only copy approved local release files."""
import csv
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

import kronos_drive as drive


class SetupError(ValueError):
    """Only fixed messages without private paths may be shown."""


def newest(source, prefix, pattern):
    candidates = []
    for item in source.iterdir():
        match = re.fullmatch(prefix + r"(\d+(?:\.\d+)*)", item.name)
        if match:
            candidates.append((tuple(map(int, match[1].split("."))), item))
    if not candidates:
        raise SetupError("missing release")
    version = max(v for v, _ in candidates)
    folder, = [p for v, p in candidates if v == version]
    if drive.kind(folder) != "dir":
        raise SetupError("bad release folder")
    package, = [p for p in folder.iterdir() if re.fullmatch(pattern, p.name)]
    checksum = folder / (package.name + ".sha256.txt")
    if drive.kind(package) != "file" or drive.kind(checksum) != "file" or not package.stat().st_size:
        raise SetupError("missing package or checksum")
    line = checksum.read_text(encoding="utf-8-sig").strip()
    match = re.fullmatch(r"([0-9a-fA-F]{64})[ \t]+\*?" + re.escape(package.name), line)
    if not match or drive.digest(package) != match[1].lower():
        raise SetupError("release checksum mismatch")
    return package, match[1].lower()


def setup(root, source):
    for path in (root, source):
        if not path.is_absolute():
            raise SetupError("absolute paths required")
        drive.validate_root(path)
    if root.is_relative_to(source) or source.is_relative_to(root):
        raise SetupError("separate folders required")
    if drive.kind(root) == "dir" and any(root.iterdir()):
        config = root / "budgets.json"
        if (drive.kind(root / "README.txt") != "file" or drive.kind(config) != "file"
                or json.loads(config.read_text(encoding="utf-8")) != drive.BUDGETS):
            raise SetupError("unrelated folder")

    desktop = newest(source, "kronos-v", r"KRONOS\.exe")
    offline = newest(source, "kronos-offline-v", r"KRONOS-Offline-v\d+-\d{2}-\d{2}-\d{4}\.zip")
    if not offline[0].name.startswith("KRONOS-Offline-v" + offline[0].parent.name.split("-v")[1] + "-"):
        raise SetupError("Offline version mismatch")

    drive.init(root)
    disk, sizes, _, checks = drive.inspect(root)
    if any(checks.values()):
        raise SetupError("existing drive check failed")
    pending = []
    extra = 0
    for package, digest in (desktop, offline):
        folder = root / "apps" / package.parent.name
        target = folder / package.name
        listing = f"{digest}  {package.name}\n".encode("ascii")
        if drive.kind(folder) != "absent":
            if ({p.name for p in folder.iterdir()} != {package.name, "SHA256SUMS"}
                    or drive.kind(target) != "file" or drive.digest(target) != digest):
                raise SetupError("conflicting release")
            continue
        extra += package.stat().st_size + len(listing)
        pending.append((package, digest, folder, listing))
    if disk.free - extra < drive.RESERVE or sizes["apps"] + extra > drive.BUDGETS["limits_bytes"]["apps"]:
        raise SetupError("insufficient storage")
    for package, digest, folder, listing in pending:
        folder.mkdir()
        target = folder / package.name
        with package.open("rb") as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst)
        if drive.digest(target) != digest:
            raise SetupError("copy checksum mismatch")
        with (folder / "SHA256SUMS").open("xb") as out:
            out.write(listing)
    state = drive.inspect(root)
    if any(state[-1].values()):
        raise SetupError("final drive check failed")
    return len(pending), drive.report(root, date.today(), *state)


def main():
    if sys.version_info < (3, 11):
        print("Ask IT for Python 3.11 or later.")
        return 1
    try:
        root = Path(input("Full path to new or initialized KRONOS storage: ").strip().strip('"'))
        source = Path(input("Full path to approved release folder: ").strip().strip('"'))
        count, report = setup(root, source)
    except SetupError as error:
        print(f"Setup stopped: {error}. See docs/kronos-drive-guide.md.")
        return 1
    except (OSError, ValueError, EOFError, csv.Error, KeyError, TypeError):
        print("Setup stopped. Check the two paths, release names, checksums and space.")
        print("Keep partial files for IT. See docs/kronos-drive-guide.md.")
        return 1
    print(f"Ready. Packages verified: 2. New copies: {count}.")
    print(f"See reports/{report}.txt and .csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
