"""DS-2: propose document boundaries in one source using its masked DS-1 pages (D164)."""
import re
from pathlib import Path

if __package__:
    from . import cv_fields, cv_text
else:
    import cv_fields
    import cv_text


_BANDS = ("low", "medium", "high")
_PAGE_MARK = re.compile(r"\bpage\s+(\d+)\s*(?:of|/)\s*(\d+)\b", re.I)


def _filename_hint(source):
    path = Path(source)
    if path.suffix.lower() not in cv_text.IMAGES | {".docx"}:
        return None
    words = re.findall(r"[^\W_]+", path.stem.casefold())
    aliases = {"cv": "cv", "resume": "cv", "biodata": "cv", "pan": "pan", "aadhaar": "aadhaar",
               "aadhar": "aadhaar", "passport": "passport", "passbook": "bank", "bank": "bank",
               "licence": "driving_licence", "license": "driving_licence", "voter": "voter_id", "esic": "esic",
               "uan": "uan_pf", "pf": "uan_pf", "marksheet": "marksheet", "certificate": "certificate",
               "photo": "photo", "photograph": "photo"}
    hints = {aliases[w] for w in words if w in aliases}
    return hints.pop() if len(hints) == 1 else None


# The kinds BlueForce recorded for a file when it was received (docs.json), as splitter kinds (D167). "Other" is no hint.
RECORDED = {"Aadhaar": "aadhaar", "PAN": "pan", "Passport": "passport", "Driving licence": "driving_licence",
            "Voter / ration card": "voter_id", "Certificate": "certificate", "Bank": "bank", "ESIC": "esic",
            "UAN / PF": "uan_pf", "Photo": "photo", "Welding photo": "photo", "CV": "cv"}


def _page(page):
    text = cv_text.mask(page["text"])
    label = page.get("label") or cv_text.page_label(text, page.get("facts", []))
    kind, band = label["kind"], label["confidence"]
    reasons = list(label["reasons"])
    if kind == "blank" and page.get("source") == "ocr":
        kind, band, reasons = "other", "low", ["no-readable-ocr-text"]
    elif kind in ("cv", "certificate", "other") and cv_fields.reads_as_cv({"kind": kind, "text": text}):
        kind = "cv"
        reasons.append("reads-as-cv")
    elif kind == "certificate" and _cert_numbers(text):
        reasons.append("numbered-certificate")
    elif band == "low" and kind != "blank":
        kind = "other"
    return {"kind": kind, "confidence": band, "reasons": reasons, "text": text,
            "subtype": label.get("subtype"), "original": label["kind"]}


def _cert_numbers(text):
    # Never treat two masked suffixes as proof that full certificate numbers match.
    return {m[1].upper() for m in cv_fields.CERT_NUMBER.finditer(text)
            if re.search(r"\d", m[1]) and not re.search(r"X{2,}|\*", m[1], re.I)}


def _cert_continuation(page, doc, numbers):
    if page["kind"] not in ("other", "certificate") or page["original"] not in ("other", "certificate"):
        return None
    if page["subtype"] not in (None, "other", doc.get("subtype")) and doc.get("subtype") != "other":
        return None
    incoming = _cert_numbers(page["text"])
    if incoming and numbers:
        return "matching-certificate-number" if incoming == numbers else None
    mark = _PAGE_MARK.search(page["text"])
    if mark:
        return "certificate-page-marker" if 1 < int(mark[1]) <= int(mark[2]) else None
    # Short labelled certificates are common. Only an unlabelled, nonempty tail gets this fallback.
    if page["original"] == "other" and not incoming and 0 < len(page["text"].split()) <= 12:
        return "short-certificate-continuation"
    return None


def propose(pages, source, recorded=None):
    """Return documents and dropped blank pages, numbered from one. No source text or identifiers are returned.

    Each document has kind, pages, confidence and reasons. Certificates also have a subtype. An ambiguous page
    is 'other' for review. A filename hint on a standalone image or Word document never changes its classification.
    `recorded` is the kind BlueForce recorded for the file (D167): a one-page file the labels leave 'other' takes it,
    at medium so a person still looks; when the labels found another kind, they stand and the row says so.
    """
    items = [_page(page) for page in pages]
    anchors = [p["kind"] for p in items]
    for i in range(1, len(items) - 1):
        if anchors[i] == "other" and anchors[i - 1] == anchors[i + 1] and anchors[i - 1] not in ("other", "blank"):
            items[i]["kind"] = anchors[i - 1]
            items[i]["reasons"].append("matching-neighbours")

    documents, dropped = [], []
    doc = None
    numbers = set()
    for number, page in enumerate(items, 1):
        kind = page["kind"]
        if kind == "blank":
            dropped.append(number)
            doc = None
            continue
        join = doc is not None and kind == doc["kind"] and kind != "other"
        if doc is not None and doc["kind"] == "certificate":
            reason = _cert_continuation(page, doc, numbers)
            join = bool(reason) or (kind == "certificate" and "matching-neighbours" in page["reasons"])
            if join and reason:
                page["reasons"].append(reason)
        elif join and kind == "aadhaar":
            join = len(doc["pages"]) < 2
        if not join:
            doc = {"kind": kind, "pages": [], "confidence": page["confidence"], "reasons": []}
            if kind == "certificate":
                doc["subtype"] = page["subtype"] or "other"
            documents.append(doc)
            numbers = set()
        doc["pages"].append(number)
        if doc["kind"] == "certificate":
            numbers.update(_cert_numbers(page["text"]))
        if _BANDS.index(page["confidence"]) < _BANDS.index(doc["confidence"]):
            doc["confidence"] = page["confidence"]
        for reason in page["reasons"]:
            if reason not in doc["reasons"]:
                doc["reasons"].append(reason)

    if len(items) == 1 and documents:
        hint = _filename_hint(source)
        if hint:
            documents[0]["filename_hint"] = hint
        kind = RECORDED.get(recorded)
        only = documents[0]
        if kind and only["kind"] == "other":
            only.update(kind=kind, confidence="medium")
            only["reasons"].append("recorded-kind")
            if kind == "certificate":
                only["subtype"] = "other"
        elif kind and only["kind"] != kind:
            only["reasons"].append("recorded-kind-differs")
    assigned = dropped + [n for document in documents for n in document["pages"]]
    assert sorted(assigned) == list(range(1, len(items) + 1)), "Every page must be assigned exactly once."
    return {"documents": documents, "dropped": dropped}
