"""DS-5 (D168): how right the document split was, measured against a person's reviewed sheet.

It reads the reviewed workbook and its `.sources.json`, never the documents. A row counts only once the person filled
Your kind or marked Skip: an untouched row, even a High one, is never taken as right. Every worker belongs to a half,
"tune" or "held" (a worker the split does not name is held out), and the report gives the held-out half as the result,
with no detail to tune by. Counts only: no name, file, worker key, source number or reason text from a row.
"""
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl

from doc_files import KINDS, Refusal, kind_code, page_numbers, read_json, read_reviews, validated

GROUPS = ("CV", "ID", "Certificates", "Bank", "Other")
TARGETS = {"ID": 98, "Bank": 98, "Certificates": 95}
BANDS = ("high", "medium", "low")
SKIPPED = ("yes", "y", "x", "true", "1")


def group(kind):
    """The folder a kind is filed in, without its number: "2 ID" -> "ID"."""
    return KINDS[kind][1].split(" ", 1)[1]


def read_pair(workbook):
    """The sources and the reviewed rows by source, refused as docs-apply refuses them."""
    workbook = Path(workbook)
    sidecar = workbook.with_suffix(".sources.json")
    if not sidecar.is_file():
        raise Refusal("This workbook needs its matching sources file. Generate a new review pair if missing.")
    mapping = read_json(sidecar)
    sources = mapping["sources"]
    book = openpyxl.load_workbook(workbook, read_only=True)
    try:
        if not mapping["review"] or book.properties.identifier != mapping["review"]:
            raise Refusal("The workbook and source mapping do not match.")
        rows = read_reviews(book, sources)
    finally:
        book.close()
    return sources, rows


def _half():
    return {"pages": {}, "bands": {}, "waiting": Counter(), "skipped": Counter(), "recorded": [0, 0],
            "wrong": Counter(), "reasons": Counter(), "total": 0, "decided": 0, "blank": 0}


def _measure_source(info, rows, got):
    predicted = {}
    for doc in info["documents"]:
        for page in doc["pages"]:
            predicted[page] = doc
    limit = info["pageCount"]
    originals = {tuple(d["pages"]): d for d in info["documents"]}
    truth, decided = {}, set()
    for _, row in rows:
        kind, pages, skip = row[8:11]
        if row[3] in (None, ""):   # a row the person added: their kind for their pages
            for page in page_numbers(pages, limit):
                truth[page] = kind_code(kind)
            continue
        proposed = page_numbers(row[3], limit)
        doc = originals[tuple(proposed)]
        band = doc["confidence"]
        skipped = str(skip or "").strip().lower() in SKIPPED
        if not skipped and not kind:   # waiting: validated() reads nothing else in this row, so neither do we
            got["waiting"][band] += 1
            continue
        selected = proposed if pages in (None, "") else page_numbers(pages, limit)
        if skipped:
            got["skipped"][band] += 1
            decided.update(selected)
            continue
        code = kind_code(kind)
        for page in selected:
            truth[page] = code
        right_kind, right_pages = code == doc["kind"], sorted(selected) == sorted(proposed)
        counts = got["bands"].setdefault(band, {"reviewed": 0, "right": 0, "kind": 0, "pages": 0})
        counts["reviewed"] += 1
        counts["kind"] += right_kind
        counts["pages"] += right_pages
        counts["right"] += right_kind and right_pages
        if "recorded-kind" in doc["reasons"]:
            got["recorded"][0] += right_kind and right_pages
            got["recorded"][1] += 1
    for page, kind in truth.items():
        # A page ATHENA dropped as blank cannot be claimed in the sheet today (validated() refuses it, as docs-apply
        # does), so "blank" is a guess this never sees yet; kept so a later sheet that allows it is measured right.
        doc = predicted.get(page)
        guess = doc["kind"] if doc else "blank"
        tally = got["pages"].setdefault(group(kind), [0, 0])
        tally[1] += 1
        if guess == kind:
            tally[0] += 1
        else:
            got["wrong"][f"{guess} -> {kind}"] += 1
            got["reasons"].update(doc["reasons"] if doc else [])
    decided.update(truth)
    got["total"] += limit
    got["decided"] += len(decided)
    got["blank"] += len(set(info["dropped"]) - decided)


def measure(workbook, halves):
    """Counts for each half: pages right by folder group, documents right by confidence band, the rows still waiting
    or skipped, and BlueForce's recorded kinds (D167). A source with a row that needs fixing is not measured."""
    sources, rows = read_pair(workbook)
    counted = {"tune": 0, "held": 0}
    refused = {"tune": 0, "held": 0}
    measured = defaultdict(_half)
    for key, info in sources.items():
        half = halves.get(info["worker"], "held")
        counted[half] += 1
        mine = rows.get(key, [])
        _, _, errors = validated(info, mine, False)
        if errors:
            refused[half] += 1
            continue
        _measure_source(info, mine, measured[half])
    plain = {}
    for half, got in measured.items():
        plain[half] = {**got, "bands": {b: got["bands"][b] for b in BANDS if b in got["bands"]},
                       "waiting": dict(got["waiting"]), "skipped": dict(got["skipped"]),
                       "wrong": dict(got["wrong"]), "reasons": dict(got["reasons"])}
    return {"sources": counted, "refused": refused, "halves": plain}


def _percent(right, total):
    return f"{100 * right / total:.1f}%"


def _section(got):
    lines = ["  Pages right, by where they would be filed:"]
    for name in GROUPS:
        right, total = got["pages"].get(name, (0, 0)) if got else (0, 0)
        target = TARGETS.get(name)
        aim = ""
        if target:
            aim = f"target {target}%" + ((": met" if right * 100 >= target * total else ": not met") if total else "")
        shown = f"{right} of {total:<6} {_percent(right, total):>7}" if total else "none measured"
        lines.append(f"    {name:<14}{shown:<22}{aim}".rstrip())
    lines.append("  Documents right (kind and pages), by how sure ATHENA was:")
    for band in BANDS:
        counts = (got or {}).get("bands", {}).get(band, {})
        reviewed, right = counts.get("reviewed", 0), counts.get("right", 0)
        notes = [f"{n} {words}" for n, words in (((got or {}).get("waiting", {}).get(band, 0), "not reviewed yet"),
                                                 ((got or {}).get("skipped", {}).get(band, 0), "skipped")) if n]
        shown = f"{right} of {reviewed:<6} {_percent(right, reviewed):>7}" if reviewed else "none reviewed"
        lines.append((f"    {band.title():<14}{shown:<22}" + (f"({', '.join(notes)})" if notes else "")).rstrip())
    right, total = (got or {}).get("recorded", (0, 0))
    lines.append(f"  BlueForce's recorded kind (D167): {right} of {total} right")
    if got:
        lines.append(f"  Pages: {got['total']} in the measured files, {got['decided']} decided by you, "
                     f"{got['blank']} blank and unused")
    return lines


def _files(got, half):
    n, refused = got["sources"][half], got["refused"][half]
    return f"{n} file{'s' if n != 1 else ''}" + (f", {refused} not measured" if refused else "")


def _ranked(counts):
    return [f"    {key}: {n}" for key, n in sorted(counts.items(), key=lambda item: (-item[1], item[0]))] or ["    none"]


def report(got):
    """The measure in plain words, counts only. The held-out half is the result and comes first; only the tune half
    shows which kinds were mistaken and on what signals, so nothing is tuned on the held-out half."""
    held, tune = got["halves"].get("held"), got["halves"].get("tune")
    lines = ["DS-5: how right the document split was, against your reviewed sheet (counts only).", "",
             f"HELD-OUT HALF (the result): {_files(got, 'held')}", *_section(held), "",
             f"TUNE HALF (ATHENA may be tuned on this half only): {_files(got, 'tune')}", *_section(tune),
             "  Wrong pages, ATHENA's kind -> your kind:", *_ranked((tune or {}).get("wrong", {})),
             "  Reasons on the wrong pages:", *_ranked((tune or {}).get("reasons", {})), ""]
    refused = sum(got["refused"].values())
    if refused:
        lines.append(f"{refused} source{'s' if refused != 1 else ''} not measured: a row needs fixing "
                     "(docs-apply names the row).")
    waiting = sum(sum(h["waiting"].values()) for h in got["halves"].values())
    if waiting:
        lines.append(f"{waiting} document{'s' if waiting != 1 else ''} you left untouched {'are' if waiting != 1 else 'is'} "
                     "not measured: to measure High rows too, type their kind on some of them.")
    lines.append("Pages are counted by the kind you gave them. A rule changed on the tune half is judged only on the "
                 "held-out half. A percent from a few pages says little.")
    return "\n".join(lines) + "\n"
