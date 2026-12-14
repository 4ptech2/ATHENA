"""DS-5 (D168): how right the document split was, measured against a person's reviewed sheet. Invented sheets only.

`docs-score` reads the reviewed workbook and its sources file, never the documents. A row counts only once the person
filled Your kind or marked Skip; the tune and held-out halves are kept apart; the report is counts only.
"""
import contextlib
import datetime as dt
import io
import json
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reader"))

try:   # doc_files needs pypdfium2 as well as openpyxl; a machine without them skips these tests
    import openpyxl
    import pypdfium2  # noqa: F401
except ImportError:   # pragma: no cover
    openpyxl = None

if openpyxl is not None:
    import cv_read  # noqa: E402
    import doc_files  # noqa: E402
    import doc_score  # noqa: E402

TUNE, HELD, NEW = "r-0000001", "r-0000002", "r-0000003"   # NEW is in no split: a new worker is held out
NAME = "Invented Person"


def source(worker, name, pages, documents, dropped=()):
    return {"path": f"C:\\invented\\{name}", "size": 1, "sha256": "0" * 64, "worker": worker, "bfId": worker,
            "name": NAME, "pageCount": pages, "dropped": list(dropped),
            "documents": [{"pages": p, "kind": k, "confidence": c, "reasons": r, **({"subtype": "other"} if k == "certificate" else {})}
                          for p, k, c, r in documents]}


# Source 1, held out: two right, one right from BlueForce's recorded kind, one wrong page kind, one wrong recorded kind.
S1 = source(HELD, "secret-passbook.pdf", 7, [([1, 2], "cv", "high", ["reads-as-cv"]),
                                            ([3], "aadhaar", "high", ["aadhaar-number"]),
                                            ([4], "bank", "medium", ["recorded-kind"]),
                                            ([5], "other", "low", ["no-readable-ocr-text"]),
                                            ([6], "certificate", "medium", ["recorded-kind"])], dropped=[7])
# Source 2, to tune on: a wrong ID kind, and a certificate the person split in two with an added row.
S2 = source(TUNE, "secret-pan.pdf", 3, [([1], "pan", "high", ["pan-number"]),
                                       ([2, 3], "certificate", "medium", ["numbered-certificate"])])
# Source 3, a new worker (held out): one row not reviewed yet, one skipped.
S3 = source(NEW, "secret-other.pdf", 2, [([1], "bank", "high", ["bank-words"]),
                                        ([2], "certificate", "low", ["numbered-certificate"])])
# Source 4, to tune on: a kind KRONOS does not know, so the source is not measured until the row is fixed.
S4 = source(TUNE, "secret-voter.pdf", 1, [([1], "voter_id", "low", ["voter-words"])])

EDITS = {(1, 0): ("CV", None, None, None), (1, 1): ("Aadhaar", None, None, None), (1, 2): ("Bank", None, None, None),
         (1, 3): ("Bank passbook", None, None, None), (1, 4): ("UAN / PF", None, None, None),
         (2, 0): ("Passport", None, None, None), (2, 1): ("Certificate", "2", None, None),
         (3, 1): (None, None, "Yes", None),
         (4, 0): ("Banana", None, None, None)}
ADDED = [(2, ("Certificate", "3", None, None))]


@unittest.skipIf(openpyxl is None, "openpyxl is not installed")
class DocScore(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def review(self, sources, edits=None, added=(), name="docs-review.xlsx", identifier=None):
        """A reviewed pair as docs-plan writes it and a person fills it."""
        book = openpyxl.Workbook()
        book.properties.identifier = uuid.uuid4().hex
        sheet = book.active
        sheet.title = "Documents"
        sheet.append(list(doc_files.HEADERS))
        mapping = {}
        for s, info in enumerate(sources, 1):
            key = f"Source {s}"
            mapping[key] = info
            for r, doc in enumerate(info["documents"]):
                mine = (edits or {}).get((s, r), (None, None, None, None))
                sheet.append([info["bfId"], info["name"], f"{key} - {Path(info['path'].replace(chr(92), '/')).name}",
                              ", ".join(map(str, doc["pages"])), doc["kind"], doc.get("subtype"),
                              doc["confidence"].title(), ", ".join(doc["reasons"]), *mine])
        for s, cells in added:
            sheet.append([None, None, f"Source {s}", None, None, None, None, None, *cells])
        workbook = self.root / name
        book.save(workbook)
        workbook.with_suffix(".sources.json").write_text(
            json.dumps({"review": identifier or book.properties.identifier, "sources": mapping}), encoding="utf-8")
        return workbook

    def split(self, halves):
        path = self.root / "split.json"
        path.write_text(json.dumps(halves), encoding="utf-8")
        return path

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                rc = cv_read.main(list(args))
            except SystemExit as stop:
                rc = stop.code if isinstance(stop.code, int) else 1
                err.write(str(stop.code))
        return rc, out.getvalue(), err.getvalue()

    def test_every_page_and_document_is_counted_by_half(self):
        workbook = self.review([S1, S2, S3, S4], EDITS, ADDED)
        got = doc_score.measure(workbook, {TUNE: "tune", HELD: "held"})
        self.assertEqual(got["sources"], {"tune": 2, "held": 2})
        self.assertEqual(got["refused"], {"tune": 1, "held": 0})   # Source 4: "Banana" is no kind
        held, tune = got["halves"]["held"], got["halves"]["tune"]
        self.assertEqual(held["pages"], {"CV": [2, 2], "ID": [1, 1], "Bank": [1, 2], "Other": [0, 1]})
        self.assertEqual(tune["pages"], {"ID": [0, 1], "Certificates": [2, 2]})
        self.assertEqual(held["bands"], {"high": {"reviewed": 2, "right": 2, "kind": 2, "pages": 2},
                                         "medium": {"reviewed": 2, "right": 1, "kind": 1, "pages": 2},
                                         "low": {"reviewed": 1, "right": 0, "kind": 0, "pages": 1}})
        self.assertEqual(tune["bands"], {"high": {"reviewed": 1, "right": 0, "kind": 0, "pages": 1},
                                         "medium": {"reviewed": 1, "right": 0, "kind": 1, "pages": 0}})
        self.assertEqual((held["waiting"], held["skipped"]), ({"high": 1}, {"low": 1}))   # Source 3, a new worker
        self.assertEqual(held["recorded"], [1, 2])
        self.assertEqual((held["total"], held["decided"], held["blank"]), (9, 7, 1))
        self.assertEqual((tune["total"], tune["decided"], tune["blank"]), (3, 3, 0))
        self.assertEqual(tune["wrong"], {"pan -> passport": 1})
        self.assertEqual(tune["reasons"], {"pan-number": 1})
        self.assertEqual(held["wrong"], {"other -> bank": 1, "certificate -> uan_pf": 1})

    def test_the_report_keeps_the_held_out_half_clean_and_names_nothing(self):
        workbook = self.review([S1, S2, S3, S4], EDITS, ADDED)
        split = self.split({TUNE: "tune", HELD: "held"})
        out = self.root.parent / f"docs-score-out-{uuid.uuid4().hex}"
        self.addCleanup(lambda: [p.unlink() for p in out.glob("*")] and out.rmdir() if out.exists() else None)
        rc, text, err = self.run_cli("docs-score", str(workbook), "--split", str(split), "--out", str(out))
        self.assertEqual((rc, err), (0, ""))
        held, tune = text.split("TUNE HALF")
        self.assertIn("HELD-OUT HALF", held)
        self.assertRegex(held, r"ID +1 of 1 +100\.0% +target 98%: met")
        self.assertRegex(held, r"Bank +1 of 2 +50\.0% +target 98%: not met")
        self.assertRegex(held, r"Certificates +none measured +target 95%")
        self.assertRegex(held, r"High +2 of 2 +100\.0% +\(1 not reviewed yet\)")
        self.assertRegex(held, r"Low +0 of 1 +0\.0% +\(1 skipped\)")
        self.assertIn("BlueForce's recorded kind (D167): 1 of 2 right", held)
        self.assertNotIn("->", held)   # the held-out half gives no detail to tune by
        self.assertNotIn("Reasons", held)
        self.assertIn("pan -> passport: 1", tune)
        self.assertIn("pan-number: 1", tune)
        self.assertIn("1 source not measured", text)
        for private in (NAME, "secret", TUNE, HELD, NEW, "Source 1", "invented"):
            self.assertNotIn(private, text)
        saved = out / f"docs-score-{dt.date.today().isoformat()}.txt"
        self.assertEqual(saved.read_text(encoding="utf-8"), text)

    def test_refusals(self):
        workbook = self.review([S1], EDITS)
        rc, text, err = self.run_cli("docs-score", str(workbook), "--split", str(self.root / "none.json"))
        self.assertEqual(rc, 1)
        self.assertIn("split", err)
        split = self.split({HELD: "held"})
        rc, text, err = self.run_cli("docs-score", str(workbook), "--split", str(split), "--out", str(ROOT / "build"))
        self.assertEqual(rc, 1)
        self.assertIn("inside the repo", err)
        other = self.review([S1], EDITS, name="other.xlsx", identifier="not-this-review")
        rc, text, err = self.run_cli("docs-score", str(other), "--split", str(split))
        self.assertEqual((rc, text), (1, ""))
        self.assertIn("do not match", err)
        workbook.with_suffix(".sources.json").unlink()
        rc, text, err = self.run_cli("docs-score", str(workbook), "--split", str(split))
        self.assertEqual((rc, text), (1, ""))
        self.assertIn("matching sources file", err)

    def test_nothing_reviewed_yet_measures_nothing(self):
        workbook = self.review([S1, S2])
        got = doc_score.measure(workbook, {TUNE: "tune", HELD: "held"})
        self.assertEqual(got["halves"]["held"]["pages"], {})
        self.assertEqual(got["halves"]["held"]["waiting"], {"high": 2, "medium": 2, "low": 1})
        self.assertEqual(got["halves"]["held"]["decided"], 0)
        text = doc_score.report(got)
        self.assertRegex(text, r"ID +none measured +target 98%")

    def test_review_findings_waiting_pages_order_skip_and_a_second_run(self):
        # An untouched row's mistyped Your pages is not read (docs-apply leaves the row waiting); pages in another
        # order are the same pages; a skipped row's own pages count as decided; a second run never overwrites.
        five = source(HELD, "secret-five.pdf", 5, [([1], "aadhaar", "high", ["aadhaar-number"]),
                                                 ([2, 3], "bank", "medium", ["bank-words"]),
                                                 ([4, 5], "other", "low", ["no-matching-signal"])])
        edits = {(1, 0): (None, "9", None, None), (1, 1): ("Bank", "3, 2", None, None),
                 (1, 2): (None, "4-5", "Yes", None)}
        workbook = self.review([five], edits)
        got = doc_score.measure(workbook, {})
        held = got["halves"]["held"]
        self.assertEqual(got["refused"], {"tune": 0, "held": 0})
        self.assertEqual(held["waiting"], {"high": 1})
        self.assertEqual(held["bands"], {"medium": {"reviewed": 1, "right": 1, "kind": 1, "pages": 1}})
        self.assertEqual((held["skipped"], held["decided"], held["total"]), ({"low": 1}, 4, 5))
        text = doc_score.report(got)
        self.assertIn("1 document you left untouched is not measured", text)
        split = self.split({})
        out = self.root.parent / f"docs-score-out-{uuid.uuid4().hex}"
        self.addCleanup(lambda: [p.unlink() for p in out.glob("*")] and out.rmdir() if out.exists() else None)
        for _ in range(2):
            self.assertEqual(self.run_cli("docs-score", str(workbook), "--split", str(split), "--out", str(out))[0], 0)
        stem = f"docs-score-{dt.date.today().isoformat()}"
        self.assertEqual(sorted(p.name for p in out.iterdir()), [f"{stem}-2.txt", f"{stem}.txt"])
        broken = self.root / "broken.json"
        broken.write_text("{not json", encoding="utf-8")
        rc, text, err = self.run_cli("docs-score", str(workbook), "--split", str(broken))
        self.assertEqual((rc, text), (1, ""))
        self.assertIn("split", err)
        self.assertNotIn("Traceback", err)

    def test_the_split_can_be_made_from_the_review_itself(self):
        workbook = self.review([S1, S2, S3])
        halves = self.root.parent / f"halves-{uuid.uuid4().hex}.json"
        self.addCleanup(lambda: halves.unlink() if halves.exists() else None)
        rc, text, err = self.run_cli("split", str(workbook.with_suffix(".sources.json")), "--out", str(halves))
        self.assertEqual((rc, err), (0, ""))
        made = json.loads(halves.read_text(encoding="utf-8"))
        self.assertEqual(sorted(made), sorted([TUNE, HELD, NEW]))
        self.assertEqual(sorted(made.values()).count("tune"), 2)   # first split: alternate by a hash of the worker key


if __name__ == "__main__":
    unittest.main()
