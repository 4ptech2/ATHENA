"""Append-only simulator and recipe finder snapshots (D172)."""
import argparse
import hashlib
import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path

from athena_drive import BUDGETS, kind, manifest_errors, validate_root

BUILD = Path(__file__).absolute().parents[1] / "build"


def destination(area, drive=None):
    if area not in ("sim", "memory"):
        raise ValueError("unknown area")
    if drive is None:
        drive = os.environ.get("ATHENA_DRIVE")
    if drive is not None:
        root = Path(drive)
        if not root.is_absolute():
            raise ValueError("absolute drive required")
        target = root / area
        validate_root(target)
        config = root / "budgets.json"
        if (kind(target) != "dir" or kind(root / "README.txt") != "file"
                or kind(config) != "file" or json.loads(config.read_text(encoding="utf-8")) != BUDGETS):
            raise ValueError("initialize storage first")
        return target
    target = BUILD / area
    for folder in [*reversed(target.parents), target]:
        if kind(folder) == "file":
            raise ValueError("invalid build folder")
    target.mkdir(parents=True, exist_ok=True)
    return target


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def snapshot(folder, files):
    """Only internal filenames. The final inventory marks a complete run."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    record = folder / ("s3-" + stamp + "-" + secrets.token_hex(8))
    kind(folder)
    record.mkdir()
    inventory = []
    for name, content in files.items():
        if name not in ("results.json", "triples.jsonl", "library.json"):
            raise ValueError("unknown output")
        with (record / name).open("xb") as out:
            out.write(content.encode("utf-8"))
        inventory.append(f"{sha(content)}  {name}\n")
    with (record / "SHA256SUMS").open("xb") as out:
        out.write("".join(inventory).encode("ascii"))
    if manifest_errors(list(record.iterdir())):
        raise ValueError("snapshot failed verification")
    return record


def memory(argv):
    import athena_finder as finder
    from vba_check import check_text
    from vcl_corpus import vba_of

    parser = argparse.ArgumentParser(prog="vclc memory")
    parser.add_argument("--drive")
    args = parser.parse_args(argv)
    try:
        folder = destination("memory", args.drive)
        entries = finder.build_library()
        rows = []
        for entry in entries:
            if entry["source"] != "corpus":
                continue
            name = entry["id"] + ".vcl"
            result = check_text(entry["spec"], name, finder.BUILD_DAY)
            if result.skipped:
                continue
            if not result.proven or not result.tests:
                raise ValueError("unproven VBA")
            row = {k: entry[k] for k in ("id", "kind", "registers", "family", "request",
                                         "goal", "spec", "paraphrases")}
            row["vba"] = vba_of(entry["spec"], name)
            rows.append(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
        if not rows:
            raise ValueError("empty memory")
        record = snapshot(folder, {"triples.jsonl": "".join(rows), "library.json": finder.library_text(entries)})
    except (OSError, ValueError, finder.FinderError):
        print("Memory save failed. Check the storage location and recipe proofs.")
        return 1
    print(f"{len(rows)} triples, {len(entries)} indexed, saved as {record.name}")
    return 0
