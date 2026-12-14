"""compiler/athena_fill.py (D156): Excel and Word copies of figures another program holds. Invented values only."""
import io
import sys
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "compiler"))
sys.path.insert(0, str(ROOT / "tests"))

import athena_fill
from test_cv_reader import bf_cv_spec

try:
    import openpyxl
except ImportError:
    openpyxl = None

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def parts(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return {n: z.read(n) for n in z.namelist()}


def words(data):
    """The document's text, one line for each paragraph."""
    body = ElementTree.fromstring(parts(data)["word/document.xml"])
    return "\n".join("".join(t.text or "" for t in p.iter(W + "t")) for p in body.iter(W + "p"))


@unittest.skipUnless(openpyxl, "openpyxl is not installed")
class Excel(unittest.TestCase):
    def make(self, *sheets):
        data = athena_fill.workbook({"sheets": list(sheets)})
        return data, openpyxl.load_workbook(io.BytesIO(data))

    def test_text_is_never_a_formula(self):
        tried = ["=1+1", "=HYPERLINK(\"http://x.invalid\")", "+1", "-1", "@SUM(A1)", "007"]
        data, book = self.make({"name": "=Names", "columns": ["=Head"], "rows": [[t] for t in tried]})
        sheet = book.worksheets[0]
        self.assertEqual([c.value for c in sheet["A"]], ["=Head"] + tried)
        self.assertEqual({c.data_type for c in sheet["A"]}, {"s"})
        self.assertNotIn(b"<f>", parts(data)["xl/worksheets/sheet1.xml"])

    def test_numbers_dates_and_the_header_row(self):
        _, book = self.make({"name": "Figures", "columns": ["Count", "On", "Yes", "Nothing"],
                             "rows": [[7, {"date": "2026-03-01"}, True, None]]})
        sheet = book["Figures"]
        self.assertEqual(sheet["A2"].value, 7)
        self.assertEqual(sheet["B2"].value.date().isoformat(), "2026-03-01")
        self.assertEqual(sheet["B2"].number_format, "dd-mm-yyyy")
        self.assertIs(sheet["C2"].value, True)
        self.assertIsNone(sheet["D2"].value)
        self.assertEqual((sheet.freeze_panes, sheet.auto_filter.ref), ("A2", "A1:D2"))

    def test_sheet_names_excel_accepts(self):
        long = "A very long sheet name that Excel would not take"
        _, book = self.make({"name": "By trade / state?", "columns": ["x"]}, {"name": long, "columns": ["x"]},
                            {"name": long, "columns": ["x"]}, {"name": "", "columns": ["x"]})
        self.assertTrue(all(0 < len(n) <= 31 and not set(n) & set("[]:*?/\\") for n in book.sheetnames))
        self.assertEqual(len({n.lower() for n in book.sheetnames}), 4)

    def test_what_is_refused(self):
        one = {"name": "a", "columns": ["x"]}
        for spec in (None, {}, {"sheets": []}, {"sheets": [one] * 21}, {"sheets": [{"name": "a", "columns": []}]},
                     {"sheets": [dict(one, rows=[["1", "2"]])]}, {"sheets": [dict(one, rows=[["x" * 2001]])]},
                     {"sheets": [dict(one, rows=[[{"date": "soon"}]])]}, {"sheets": [dict(one, rows=[[["list"]]])]},
                     {"sheets": [dict(one, rows=[[float("nan")]])]}, {"sheets": [dict(one, rows=[["y"]] * 5001)]}):
            with self.assertRaises(athena_fill.FillError):
                athena_fill.workbook(spec)


class Word(unittest.TestCase):
    def test_every_marker_is_filled_and_rows_repeat(self):
        data = athena_fill.document(bf_cv_spec())
        text = words(data)
        for part in parts(data).values():
            self.assertNotIn(b"{{", part)
        for shown in ("Sample Tester", "BFID-00-00001", "Nationality", "Mockline Yard", "MOCK-9", "Made for a test."):
            self.assertIn(shown, text)

    def test_values_are_text_not_markers_or_markup(self):
        spec = bf_cv_spec()
        spec["fields"]["Headline"] = "{{Name}} {{END Wpq}} <w:p> & \x01done"
        text = words(athena_fill.document(spec))
        self.assertIn("{ {Name}} { {END Wpq}} <w:p> & done", text)

    def test_parts_left_out(self):
        spec = bf_cv_spec()
        self.assertNotIn("IBR certificates", words(athena_fill.document(spec)))   # keeps says no
        spec["tables"]["skills"], spec["keeps"] = [], {}
        text = words(athena_fill.document(spec))
        self.assertNotIn("Skills", text)                                          # no rows to show
        self.assertIn("IBR certificates", text)

    def test_a_file_with_a_gap_is_never_made(self):
        missing = bf_cv_spec()
        del missing["fields"]["Foot"]
        short = bf_cv_spec()
        short["tables"]["experience"] = [["only one"]]
        empty = bf_cv_spec()
        empty["tables"]["personal"] = []
        for spec in (missing, short, empty, {"template": "../../CLAUDE.md"}, {"template": "bf-cv", "tables": {"x": []}}):
            with self.assertRaises(athena_fill.FillError):
                athena_fill.document(spec)


if __name__ == "__main__":
    unittest.main()
