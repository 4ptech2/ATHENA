"""Excel and Word copies of figures another program holds (D156): BlueForce asks through reader/cv_service.py.

workbook(spec) gives a .xlsx from {"sheets": [{"name", "columns": [text, ...], "rows": [[value, ...], ...]}]}; a value is
text, a number, true or false, nothing, or {"date": "YYYY-MM-DD"}. document(spec) fills one of our own Word templates
(data/templates) from {"template", "fields": {name: text}, "tables": {name: [[text, ...], ...]}, "keeps": {name: bool}}.

Both work in memory: nothing is read but the template, and nothing is written. Text stays text: what starts with "=" is
never a formula, and what holds "{{" is never a marker. Sizes are limited. Excel 2016 opens both."""
import datetime as dt
import io
import re

import resources
import vcl_docx

SHEETS, ROWS, COLUMNS, CELLS, TEXT = 20, 5000, 40, 100_000, 2000
TABLE_ROWS, FIELDS = 200, 200
NAVY = "FF0B2A4A"
_BAD_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff￾￿]")
_BAD_SHEET = re.compile(r"[\[\]:*?/\\]")

# The Word templates this may fill: the tables by their place in the template, each with its repeating row's fields, and
# the sections that can be left out.
TEMPLATES = {
    "bf-cv": {
        "file": "bf_cv_template.docx",
        "tables": {"personal": (1, ("Label", "Value")), "skills": (2, ("Skill", "Answer")),
                   "experience": (3, ("Company", "Role", "Place", "From", "To")),
                   "wpqs": (4, ("WpqNumber", "WpqProcess", "WpqPosition", "WpqMetal", "WpqThickness", "WpqValid")),
                   "tradeTests": (5, ("TtNumber", "TtBy", "TtIssued", "TtValid")),
                   "ibrs": (6, ("IbrNumber", "IbrBy", "IbrIssued", "IbrValid")),
                   "ids": (7, ("Document", "Number", "Until"))},
        "sections": ("Skills", "Wpq", "Ibr"),
        # A table that is only its repeating row: with no rows, it needs this or the section that holds it left out.
        "needed": "personal", "needs": {"Skills": "skills"},
    },
}


class FillError(Exception):
    """A copy that can't be made, in plain words that name no value from the request."""


def _text(value):
    if not isinstance(value, str):
        raise FillError("Each text value must be text.")
    if len(value) > TEXT:
        raise FillError(f"A value is longer than {TEXT} characters.")
    return _BAD_XML.sub("", value)


def _cell(cell, value):
    if value is None:
        return
    if isinstance(value, bool) or isinstance(value, (int, float)):
        if value != value or value in (float("inf"), float("-inf")):
            raise FillError("A number is not a finite number.")
        cell.value = value
        return
    if isinstance(value, dict) and set(value) == {"date"}:
        try:
            cell.value = dt.date.fromisoformat(str(value["date"]))
        except ValueError:
            raise FillError("A date is written YYYY-MM-DD.") from None
        if cell.value.year < 1900:
            raise FillError("Excel holds no date before 1900.")
        cell.number_format = "dd-mm-yyyy"
        return
    cell.value = _text(value)
    cell.data_type = "s"   # never a formula, whatever it starts with


def workbook(spec):
    """The bytes of a .xlsx with a navy header row, the header kept in view and filter buttons on every sheet."""
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    sheets = spec.get("sheets") if isinstance(spec, dict) else None
    if not isinstance(sheets, list) or not 1 <= len(sheets) <= SHEETS:
        raise FillError(f"A workbook has 1 to {SHEETS} sheets.")
    book = openpyxl.Workbook()
    book.remove(book.active)
    names, cells = set(), 0
    for number, sheet in enumerate(sheets, start=1):
        if not isinstance(sheet, dict):
            raise FillError("Each sheet has a name, columns and rows.")
        columns, rows = sheet.get("columns"), sheet.get("rows", [])
        if not isinstance(columns, list) or not 1 <= len(columns) <= COLUMNS:
            raise FillError(f"A sheet has 1 to {COLUMNS} columns.")
        if not isinstance(rows, list) or len(rows) > ROWS:
            raise FillError(f"A sheet has at most {ROWS} rows.")
        cells += len(columns) * (len(rows) + 1)
        if cells > CELLS:
            raise FillError(f"A workbook has at most {CELLS} cells.")
        base = _BAD_SHEET.sub(" ", _text(sheet.get("name") or "")).strip(" '")[:31] or f"Sheet{number}"
        name, again = base, 1
        while name.lower() in names:
            again += 1
            name = f"{base[:27]} {again}"
        names.add(name.lower())
        page = book.create_sheet(name)
        widths = []
        for i, heading in enumerate(columns, start=1):
            cell = page.cell(row=1, column=i)
            _cell(cell, _text(heading))
            cell.font = Font(bold=True, color="FFFFFFFF")
            cell.fill = PatternFill("solid", fgColor=NAVY)
            cell.alignment = Alignment(vertical="center")
            widths.append(len(cell.value or ""))
        for r, row in enumerate(rows, start=2):
            if not isinstance(row, list) or len(row) > len(columns):
                raise FillError("A row is a list no longer than the columns.")
            for i, value in enumerate(row, start=1):
                cell = page.cell(row=r, column=i)
                _cell(cell, value)
                shown = 10 if isinstance(value, dict) else len(str(cell.value if cell.value is not None else ""))
                widths[i - 1] = max(widths[i - 1], shown)
        for i, width in enumerate(widths, start=1):
            page.column_dimensions[get_column_letter(i)].width = min(max(width + 3, 9), 60)
        page.freeze_panes = "A2"
        page.auto_filter.ref = f"A1:{get_column_letter(len(columns))}{len(rows) + 1}"
        page.page_setup.orientation = "landscape"
        page.page_setup.fitToWidth, page.page_setup.fitToHeight = 1, 0
        page.sheet_properties.pageSetUpPr.fitToPage = True
        page.print_title_rows = "1:1"
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def _marker_free(value):
    return _text(value).replace("{{", "{ {")


def template_bytes(name):
    return (resources.ROOT / "data" / "templates" / TEMPLATES[name]["file"]).read_bytes()


def document(spec):
    """The bytes of a .docx made from one of TEMPLATES. Every field of the template must be given: a file with a marker
    left in it is refused."""
    if not isinstance(spec, dict) or spec.get("template") not in TEMPLATES:
        raise FillError("template is one of: " + ", ".join(sorted(TEMPLATES)) + ".")
    shape = TEMPLATES[spec["template"]]
    fields, tables, keeps = spec.get("fields", {}), spec.get("tables", {}), spec.get("keeps", {})
    if not isinstance(fields, dict) or len(fields) > FIELDS:
        raise FillError(f"fields is at most {FIELDS} names and their text.")
    if not isinstance(tables, dict) or set(tables) - set(shape["tables"]):
        raise FillError("tables names: " + ", ".join(shape["tables"]) + ".")
    if not isinstance(keeps, dict) or set(keeps) - set(shape["sections"]):
        raise FillError("keeps names: " + ", ".join(shape["sections"]) + ".")
    repeats = []
    for name, (number, columns) in shape["tables"].items():
        rows = tables.get(name, [])
        if not isinstance(rows, list) or len(rows) > TABLE_ROWS:
            raise FillError(f"A table has at most {TABLE_ROWS} rows.")
        if any(not isinstance(row, list) or len(row) != len(columns) for row in rows):
            raise FillError(f"Each row of {name} has {len(columns)} values.")
        repeats.append(vcl_docx.Repeat("row", number, [[_marker_free(v) for v in row] for row in rows],
                                       {column: i for i, column in enumerate(columns, start=1)}))
    if not tables.get(shape["needed"]):
        raise FillError(f"{shape['needed']} needs at least one row.")
    kept = {name: bool(keeps.get(name, True)) and bool(tables.get(shape["needs"].get(name), True))
            if name in shape["needs"] else bool(keeps.get(name, True)) for name in shape["sections"]}
    plan = vcl_docx.Plan(fields={str(k): _marker_free(v) for k, v in fields.items()}, repeats=repeats, keeps=kept)
    try:
        out, report = vcl_docx.fill(template_bytes(spec["template"]), plan)
    except vcl_docx.DocxError:
        raise FillError("The template could not be filled.") from None
    if report.left_over:
        raise FillError("A field of the template was not given, so no file was made.")
    return out
