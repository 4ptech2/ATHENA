"""Write the DS-3 reviewer workbook using DS-1 labels and DS-2 document proposals."""
import datetime as dt
import hashlib
import json
import re
import uuid
from collections import Counter
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter

import cv_text
import doc_split


def display(value):
    # More than three digits can be a PAN or part of a masked identifier, even with separators.
    if not isinstance(value, str) or sum(ch.isnumeric() for ch in value) > 3:
        return ""
    return "".join(ch for ch in value if ch.isprintable()).strip()


def write_review(manifest, names, manifest_paths, cached_text, exe, lang, out, cache, kinds=None):
    """`kinds`: the kind BlueForce recorded for each file, by its manifest path (D167); optional."""
    kinds = kinds or {}
    out.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    target = out / f"docs-review-{dt.date.today().isoformat()}.xlsx"
    sidecar = target.with_suffix(".sources.json")
    if target.exists() or sidecar.exists():
        raise SystemExit("A review workbook already exists for today. Choose another output folder.")
    book = Workbook()
    book.properties.identifier = uuid.uuid4().hex
    sources = {}
    docs = book.active
    docs.title = "Documents"
    pages = book.create_sheet("Pages")
    summary = book.create_sheet("Summary")
    docs.append(["BF ID", "Name", "Source", "Pages", "Kind", "Subtype", "How sure", "Why",
                 "Your kind", "Your pages", "Skip", "New file name"])
    pages.append(["Source", "Page", "Kind", "How sure", "Reasons"])
    fills = {band: PatternFill("solid", fgColor=color) for band, color in
             (("Medium", "FFFFEB9C"), ("Low", "FFFFC7CE"))}
    counts = Counter()
    for worker, files in manifest.items():
        is_worker_key = re.fullmatch(r"BFID-[0-9]{2}-[0-9]{5}|(?:r-|BFID-)[0-9]{7}", worker, re.I)
        bf_id = worker if is_worker_key else display(worker)
        name = display(names.get(worker))
        seen = set()
        for file, _ in manifest_paths(files):
            path = Path(file).resolve()
            if path in seen:
                continue
            seen.add(path)
            counts["Sources"] += 1
            basename = display(path.name)
            source = f"Source {counts['Sources']}" + (f" - {basename}" if basename else "")
            try:
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                rows = cached_text(path, cache, exe, lang, max_pages=None)["pages"]
                if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                    raise OSError("Source changed during planning.")
            except (cv_text.ReadError, OSError):
                counts["Unreadable sources"] += 1
                continue
            plan = doc_split.propose(rows, path, kinds.get(file) or kinds.get(str(path)))
            sources[source.split(" - ", 1)[0]] = {
                "path": str(path), "size": path.stat().st_size, "sha256": digest,
                "worker": worker, "bfId": bf_id, "name": name, "pageCount": len(rows),
                "dropped": plan["dropped"], "documents": plan["documents"],
            }
            counts["Dropped blank pages"] += len(plan["dropped"])
            counts["Pages"] += len(rows)
            for number, page in enumerate(rows, 1):
                label = page["label"]
                pages.append([source, number, label["kind"], label["confidence"].title(), ", ".join(label["reasons"])])
            for doc in plan["documents"]:
                band = doc["confidence"].title()
                counts["Documents"] += 1
                counts[band] += 1
                docs.append([bf_id, name, source, ", ".join(map(str, doc["pages"])), doc["kind"],
                             doc.get("subtype"), band, ", ".join(doc["reasons"]), None, None, None, None])
                row = docs[docs.max_row]
                for cell in row[:2]:
                    cell.data_type = "s"  # Manifest strings, including an initial equals sign, are literal labels.
                for cell in row[8:]:
                    cell.number_format = "@"  # Text, so Excel keeps "3-4" in Your pages instead of making it a date.
                if band in fills:
                    for cell in row:
                        cell.fill = fills[band]
    summary.append(["Measure", "Count"])
    for measure in ("Sources", "Unreadable sources", "Pages", "Dropped blank pages", "Documents", "High", "Medium", "Low"):
        summary.append([measure, counts[measure]])
    for sheet, widths in ((docs, (20, 24, 42, 18, 19, 17, 13, 54, 19, 18, 10, 32)),
                          (pages, (42, 10, 19, 13, 54)), (summary, (24, 12))):
        sheet.freeze_panes = "A2"
        for col, width in enumerate(widths, 1):
            sheet.column_dimensions[get_column_letter(col)].width = width
    for col in range(9, 13):  # rows Boss adds below keep Your kind, Your pages, Skip and the name as text too
        docs.column_dimensions[get_column_letter(col)].number_format = "@"
    docs.auto_filter.ref = docs.dimensions
    pages.auto_filter.ref = pages.dimensions
    with target.open("xb") as stream:
        try:
            book.save(stream)
            with sidecar.open("x", encoding="utf-8") as mapping:
                try:
                    json.dump({"review": book.properties.identifier, "sources": sources}, mapping, ensure_ascii=False)
                except Exception:
                    mapping.close()
                    sidecar.unlink()
                    raise
        except Exception:
            stream.close()
            target.unlink()
            raise
    print(f"{counts['Documents']} documents, {counts['Pages']} pages, {counts['Unreadable sources']} unreadable sources")
    return int(bool(counts["Unreadable sources"]))
