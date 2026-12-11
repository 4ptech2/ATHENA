"""CV text to a draft of BlueForce's standard CV form, the BF CV (D149).

The draft has the shape of BlueForce's `domain/bfCv.ts`, and every field says how sure the reader is, as
`domain/aiExtraction.ts` does: "high", "low" (look at it) or "missing". Written rules only, no model. A value is
"high" when the CV labels it and the text was read well; anything guessed is "low". When in doubt it stays empty:
a person types it, which beats a wrong value they may not notice.
"""
import copy
import datetime as dt
import re
from collections import Counter

HIGH, LOW, MISSING = "high", "low", "missing"
SURE_ENOUGH = 75   # the OCR confidence a labelled value needs to be "high"
# What a "high" field rests on when it is strong proof and not just a well-read label (D157): two of the worker's
# documents agree, a check digit passes (an Aadhaar number's Verhoeff digit), or the passport's machine-readable lines
# pass their own check digits. Only `cross_check` finds any of them; a value one document merely labels has none.
AGREE, CHECK_DIGIT, PASSPORT_LINES = "documents-agree", "check-digit", "passport-lines"

PROOF_BY_PATH = {
    "personal.firstName": (AGREE,),
    "personal.lastName": (AGREE,),
    "personal.gender": (AGREE,),
    "personal.dateOfBirth": (AGREE, PASSPORT_LINES),
    "ids.Aadhaar.last4": (CHECK_DIGIT,),
    "ids.Passport.last4": (PASSPORT_LINES,),
    "ids.Passport.expiryDate": (PASSPORT_LINES,),
    "ids.PAN.last4": (AGREE,),
}


def valid_proof(path, label):
    return label if label in PROOF_BY_PATH.get(path, ()) else None


MONTHS = {m: i + 1 for i, m in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"))}
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"

STATES = ("Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat", "Haryana",
          "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur",
          "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana",
          "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal", "Delhi", "Jammu and Kashmir", "Puducherry")
STATE_ALIASES = {r"\bU\.\s?P\b\.?": "Uttar Pradesh", r"\bM\.\s?P\b\.?": "Madhya Pradesh", r"\bOrissa\b": "Odisha",
                 r"\bA\.\s?P\b\.?": "Andhra Pradesh", r"\bW\.\s?B\b\.?": "West Bengal"}
COUNTRIES = {"India": r"\bindia\b", "UAE": r"\b(uae|u\.a\.e|dubai|abu\s?dhabi|sharjah)\b",
             "Saudi Arabia": r"\b(saudi|ksa|jubail|riyadh|dammam|yanbu)\b", "Qatar": r"\b(qatar|doha)\b",
             "Oman": r"\b(oman|muscat|sohar)\b", "Kuwait": r"\bkuwait\b", "Bahrain": r"\bbahrain\b"}

TRADE_WORDS = (  # the longer names first
    ("Pipe Fabricator", r"pipe\s*fabricator"), ("Fabricator", r"fabricator"), ("Pipe Fitter", r"pipe\s*fitter"),
    ("Assembly Fitter", r"assembly\s*fitter"), ("Fitter", r"fitter"), ("Welder", r"welder|welding"),
    ("Grinderman", r"grinder\s?man|\bgrinder\b"), ("Rigger", r"\brigger\b"), ("Helper", r"\bhelper\b"),
    ("Supervisor", r"\bsupervisor\b"), ("Foreman", r"\bforeman\b"), ("Electrician", r"\belectrician\b"),
    ("Turner", r"\bturner\b"), ("CNC Operator", r"cnc\s*operator"))
PROCESS_WORDS = (("GTAW", r"\b(gtaw|tig|argon)\b"), ("SMAW", r"\b(smaw|arc|stick)\b"),
                 ("GMAW", r"\b(gmaw|mig|mag|co2)\b"), ("FCAW", r"\b(fcaw|flux[\s-]?core[d]?)\b"))
_AFTER_MATERIAL = r"(?=\s*(?:pipe|plate|&|and\b|,|/|\+|weld|material|$))"
MATERIAL_WORDS = (
    ("Carbon steel", r"(?i:carbon\s*steel|mild\s*steel)|\bCS\b" + _AFTER_MATERIAL + r"|\bM\.?S\b\.?" + _AFTER_MATERIAL),
    ("Low-alloy steel", r"(?i:alloy\s*steel|cr[\s-]?mo)|\bP-?(?:11|22|91)\b"),
    ("Stainless steel", r"(?i:stainless)|\bS\.?S\b\.?" + _AFTER_MATERIAL + r"|\bSS\s?3\d\d\b"))
COMPANY = re.compile(r"\b(ltd|limited|pvt|private|llc|l\.l\.c|company|corporation|corp|engineering|engineers|industries|"
                     r"industrial|fabricators|fabrications?|constructions?|contracting|contractors?|enterprises?|"
                     r"infratech|infra|projects|group|services|works|heavy|steels?|est)\b\.?", re.I)
PHONE_WORD = re.compile(r"\b(mob(ile)?|phone|ph|contact|cell|whats\s?app|tel|call)\b|मोबाइल", re.I)
LABEL_WORDS = (r"father|mother|husband|wife|date\s*of|d\.?o\.?b|mobile|phone|contact|e-?mail|gender|sex|marital|"
               r"nationality|religion|language|passport|aadha?ar|education|qualification|experience|objective|skill|"
               r"declaration|hobbies|permanent|present|address|post\s*applied|position|designation")
NOT_A_NAME = re.compile(r"\b(curriculum|vitae|resume|bio|data|objective|profile|address|mobile|email|welder|fitter|"
                        r"welding|fabricator|application|post|certificate|government|govt|india|dear|sir|subject|"
                        r"education|experience|company|limited|pvt|ltd|name|father|date|birth|male|female)\b", re.I)


class Draft:
    def __init__(self):
        self.fields = {}
        self.proof = {}   # path -> AGREE, CHECK_DIGIT or PASSPORT_LINES, only for a field that is "high" on that proof

    def note(self, path, confidence, proof=None):
        self.fields[path] = confidence
        if proof and confidence == HIGH:
            self.proof[path] = proof
        else:
            self.proof.pop(path, None)


def sure(page, labelled=True):
    return HIGH if labelled and page["confidence"] >= SURE_ENOUGH else LOW


def _entries(pages):
    for number, page in enumerate(pages):
        boxes = page.get("boxes") or []
        for i, line in enumerate(page["text"].split("\n")):
            line = re.sub(r"[ \t ]+", " ", line).strip(" |\t")
            if line:
                yield line, number, boxes[i] if i < len(boxes) else None


def lines_of(pages):
    """[(line, page number)], blank lines left out, runs of spaces made one."""
    return [(line, number) for line, number, _ in _entries(pages)]


def boxes_of(pages):
    """Where each line of `lines_of(pages)` sits on its scan, [left, top, right, bottom], or None."""
    return [box for _, _, box in _entries(pages)]


def beside(lines, boxes, i):
    """The lines a scan shows on the same row as line i, to its right, then those just below it: where a table's value
    sits when Tesseract reads the table column by column."""
    box, page = boxes[i] if boxes else None, lines[i][1]
    if not box:
        return []
    height = max(box[3] - box[1], 1)
    middle = (box[1] + box[3]) / 2
    right, below = [], []
    for j, (line, other_page) in enumerate(lines):
        other = boxes[j]
        if j == i or other_page != page or not other:
            continue
        if other[1] <= middle <= other[3] and other[0] >= box[2] - height:
            right.append((other[0], line))
        elif 0 <= other[1] - box[3] <= 1.6 * height and other[0] < box[2] and other[2] > box[0]:
            below.append((other[1], line))
    return [line for _, line in sorted(right)] + [line for _, line in sorted(below)]


# ---- dates -----------------------------------------------------------------------------------------------------------

def parse_date(text, first_year=1950, last_year=None):
    """The first date in `text` as YYYY-MM-DD (day first, as in India), or None."""
    last_year = last_year or dt.date.today().year + 30
    patterns = (
        (r"(?<!\d)(\d{1,2})\s*[./\-]\s*(\d{1,2})\s*[./\-]\s*(\d{4}|\d{2})(?!\d)", lambda g: (g[2], g[1], g[0])),
        (r"(?<!\d)(\d{1,2})\s*(?:st|nd|rd|th)?[\s\-.,/]*(" + _MONTH + r")[\s\-.,/']*(\d{4}|\d{2})(?!\d)",
         lambda g: (g[2], g[1], g[0])),
        (r"\b(" + _MONTH + r")[\s\-.]*(\d{1,2})\s*(?:st|nd|rd|th)?\s*,\s*(\d{4})", lambda g: (g[2], g[0], g[1])),
    )
    for pattern, order in patterns:
        for m in re.finditer(pattern, text, re.I):
            year, month, day = order(m.groups())
            month = MONTHS.get(month[:3].lower()) if month[0].isalpha() else int(month)
            year = int(year)
            if year < 100:
                year += 2000 if year <= dt.date.today().year % 100 + 20 else 1900
            try:
                date = dt.date(year, month or 0, int(day))
            except ValueError:
                continue
            if first_year <= date.year <= last_year:
                return date.isoformat()
    return None


# ---- the fields ------------------------------------------------------------------------------------------------------

def clean_name(value):
    value = re.split(r"(?i)\b(?:" + LABEL_WORDS + r")\b|\d|[|(]", value)[0]
    value = re.sub(r"(?i)^\s*(?:mr|mrs|ms|miss|shri|smt)\b\.?\s*", "", value)
    value = re.sub(r"[^A-Za-z. ]", " ", value)
    words = [w for w in value.replace(".", " ").split() if w]
    if not 1 <= len(words) <= 5 or sum(len(w) for w in words) < 3 or NOT_A_NAME.search(" ".join(words)):
        return None
    return " ".join(w.capitalize() if w.isupper() or w.islower() else w for w in words)


def lines_naming(lines, name):
    """How many lines hold every word of `name`: a person's own name is usually written more than once."""
    wanted = set(name.lower().split())
    return sum(1 for line, _ in lines if wanted <= set(re.sub(r"[^a-z]+", " ", line.lower()).split()))


def find_name(lines, pages):
    """A labelled name beats an unlabelled one; among several, the one the file repeats most (a scanned CV often
    comes with certificates and ID cards, which name examiners and relatives too). On a scan, sure only when repeated."""
    label = re.compile(r"^\W{0,3}(?:(?:candidate|applicant|full|your)(?:['’]s)?\s+name|name\s+of\s+(?:the\s+)?"
                       r"(?:candidate|applicant)|name)\b(?!\s+of\b)\s*[:\-–—=|.]*\s*(.*)$", re.I)
    labelled, loose = [], []
    for i, (line, page) in enumerate(lines):
        m = label.match(line)
        if m:
            value = m.group(1) or (lines[i + 1][0] if i + 1 < len(lines) else "")
            name = clean_name(value.lstrip(" :-"))
            if name:
                labelled.append((name, page))
    # No label: a CV usually opens with the person's name, or ends with it in brackets under the signature.
    top = [entry for entry in lines if entry[1] == 0][:8]
    signed = [(m.group(1), page) for line, page in lines for m in [re.fullmatch(r"\(\s*([A-Za-z. ]{5,40})\s*\)", line)] if m]
    for line, page in top + signed:
        if re.fullmatch(r"[A-Za-z. ]{5,40}", line) and 2 <= len(line.split()) <= 4 and not NOT_A_NAME.search(line):
            name = clean_name(line)
            if name:
                loose.append((name, page))
    for found, is_labelled in ((labelled, True), (loose, False)):
        if found:
            name, page = max(found, key=lambda f: lines_naming(lines, f[0]))   # the first of equals
            # A scan also needs the name twice: one misread or someone else's "Name:" must not look certain.
            confirmed = pages[page]["source"] != "ocr" or lines_naming(lines, name) >= 2
            return name, sure(pages[page], is_labelled and confirmed)
    return None, MISSING


BIRTH_LABEL = re.compile(r"date\s*of\s*birth|\bd\.?\s?o\.?\s?b\b\.?|birth\s*date|born\s*on|जन्म\s*(?:तिथि|तारीख)", re.I)


def _birth_in(text):
    # OCR drops the separators of a date; beside a birth label, three groups of digits are still a date.
    text = re.sub(r"(?<!\d)(\d{1,2})\s+(\d{1,2})\s+((?:19|20)\d\d)(?!\d)", r"\1/\2/\3", text)
    return parse_date(text, 1950, dt.date.today().year - 15)


def find_birth(lines, pages, boxes=None):
    for i, (line, page) in enumerate(lines):
        m = BIRTH_LABEL.search(line)
        if not m:
            continue
        # On the label's line, or one of the two below it (a table is often read column by column).
        for step, text in enumerate([line[m.end():]] + [after for after, _ in lines[i + 1:i + 3]]):
            date = _birth_in(text)
            if date:
                return date, sure(pages[page], step == 0 or not re.search(r"\d", line[m.end():]))
        # Or where the scan shows it: on the label's row to its right, or just below the label.
        for text in beside(lines, boxes, i)[:3]:
            date = _birth_in(text)
            if date:
                return date, LOW
    return None, MISSING


def find_gender(lines, pages):
    for line, page in lines:
        m = re.search(r"\b(?:gender|sex)\b\s*[:\-–—/|.]*\s*(female|male)\b", line, re.I)
        if m:
            return m.group(1).capitalize(), sure(pages[page])
    for line, _ in lines:
        m = re.search(r"\b(FEMALE|MALE|Female|Male)\b", line)
        if m and len(line) < 40:
            return m.group(1).capitalize(), LOW
    return None, None


def find_mobile(lines, pages):
    number = re.compile(r"(?<!\d)(?:\+?\s?91[\s\-]?|0)?([6-9]\d{4}[\s\-]?\d{5})(?!\d)")
    found = None
    for line, page in lines:
        for m in number.finditer(line):
            digits = re.sub(r"\D", "", m.group(1))
            if PHONE_WORD.search(line):
                return digits, sure(pages[page])
            found = found or digits
    return (found, LOW) if found else (None, MISSING)


def address_block(lines):
    """The address as written (the permanent one when there are two), and the page it is on."""
    label = re.compile(r"^\W{0,3}(permanent|present|current|residential|postal|local)?\s*(?:/\s*\w+\s*)?address\b"
                       r"\s*[:\-–—.]*\s*(.*)$", re.I)
    stop = re.compile(r"^\W{0,3}(?:" + LABEL_WORDS + r"|name)\b", re.I)
    found = []
    for i, (line, page) in enumerate(lines):
        m = label.match(line)
        if not m:
            continue
        parts = [m.group(2)]
        for after, _ in lines[i + 1:i + 4]:
            if stop.match(after) or "@" in after or PHONE_WORD.search(after):
                break
            parts.append(after)
            if re.search(r"(?<!\d)[1-9]\d{2}\s?\d{3}(?!\d)", after):
                break
        block = ", ".join(p.strip(" ,:-") for p in parts if p.strip(" ,:-"))
        if block:
            found.append(((m.group(1) or "").lower(), block, page))
    found.sort(key=lambda f: f[0] != "permanent")
    return (found[0][1], found[0][2]) if found else (None, None)


def find_address(lines, pages, draft):
    address = {"locality": "", "district": "", "state": "", "pincode": ""}
    block, page = address_block(lines)
    if not block:
        draft.note("personal.permanentAddress.pincode", MISSING)
        return address
    confidence = sure(pages[page])
    pin = re.search(r"(?<!\d)([1-9]\d{2})\s?(\d{3})(?!\d)", block)
    if pin:
        address["pincode"] = pin.group(1) + pin.group(2)
    draft.note("personal.permanentAddress.pincode", confidence if pin else MISSING)
    states = [s for s in STATES if re.search(r"\b" + s + r"\b", block, re.I)]
    states += [full for pattern, full in STATE_ALIASES.items() if re.search(pattern, block)]
    if states:
        address["state"] = states[0]
        draft.note("personal.permanentAddress.state", confidence)
    place = r"\s*[.:\-–]+\s*([A-Za-z]+(?: [A-Za-z]+)?)"
    for key, pattern in (("district", r"\b(?:dist(?:t|rict)?|dis)\b"), ("postOffice", r"\b(?:p\.?\s?o|post)\b"),
                         ("locality", r"\b(?:vill(?:age)?|v\.?p\.?o)\b")):
        m = re.search(pattern + place, block, re.I)
        if m:
            address[key] = m.group(1).title()
            draft.note(f"personal.permanentAddress.{key}", LOW)
    address["line"] = block[:160]
    draft.note("personal.permanentAddress.line", LOW)
    return address


def find_ids(lines, pages, draft):
    ids = []
    text_of = [p["text"] for p in pages]

    def add(kind, last4, confidence, extra=None):
        ids.append({"type": kind, "last4": last4, **(extra or {})})
        draft.note(f"ids.{kind}.last4", confidence)

    for kind, mention, number in (
            ("Aadhaar", r"aadh?aa?r|\badhar\b|आधार|uidai|unique identification", r"XXXX XXXX (\d{4})"),
            ("PAN", r"\bpan\b|income\s*tax|permanent account", r"XXXXXX(\d{3}[A-Z])"),
            ("Passport", r"pass\s?port", r"XXXX(?!X| )(\d{4})")):
        hit = None
        for line, page in lines:   # the number on the line that names it
            m = re.search(number, line)
            if m and re.search(mention, line, re.I):
                hit = (m.group(1), sure(pages[page]), page)
                break
        if not hit:                # or on a page that names it
            for page, text in enumerate(text_of):
                m = re.search(number, text)
                if m and re.search(mention, text, re.I):
                    hit = (m.group(1), LOW, page)
                    break
        if not hit:
            continue
        extra = {}
        if kind == "Passport":
            text = text_of[hit[2]]
            for key, label in (("expiryDate", r"(?:date\s*of\s*expiry|expiry\s*date|valid\s*(?:up\s?to|till|until))"),
                               ("issueDate", r"(?:date\s*of\s*issue|issue\s*date)")):
                m = re.search(label + r"(.{0,40})", text, re.I)
                date = parse_date(m.group(1), 1980) if m else None
                if date:
                    extra[key] = date
                    draft.note(f"ids.Passport.{key}", LOW)
            m = re.search(r"\b(ECNR|ECR)\b", text)
            if m:
                extra["emigration"] = m.group(1)
                draft.note("ids.Passport.emigration", LOW)
        add(kind, hit[0], hit[1], extra)
    return ids


def find_trade(lines, pages):
    label = re.compile(r"(?:post|position)\s+applied(?:\s+for)?|applied\s+for|designation|\btrade\b|job\s+title|"
                       r"\bcategory\b", re.I)
    for line, page in lines:
        m = label.search(line)
        if m:
            rest = line[m.end():]
            for trade, pattern in TRADE_WORDS:
                if re.search(pattern, rest, re.I):
                    return trade, sure(pages[page])
    text = "\n".join(line for line, _ in lines)
    counts = {}
    for trade, pattern in TRADE_WORDS:
        n = len(re.findall(pattern, text, re.I))
        if n:
            counts[trade] = n
            text = re.sub(pattern, " ", text, flags=re.I)   # "pipe fitter" is not also a "fitter"
    if not counts:
        return None, MISSING
    return max(counts, key=lambda t: (counts[t], t == "Welder")), LOW


def find_skills(pages, trade, draft):
    text = "\n".join(p["text"] for p in pages)
    read_well = min((p["confidence"] for p in pages if p["text"].strip()), default=0) >= SURE_ENOUGH
    skills = {}

    def put(field, picked, other=None, confidence=None):
        if picked or other:
            skills[field] = {"picked": picked, **({"other": other} if other else {})}
            draft.note(f"skills.{field}", confidence or (HIGH if read_well else LOW))

    if trade in (None, "Welder"):
        put("processes", [code for code, word in PROCESS_WORDS if re.search(word, text, re.I)])
        positions = re.findall(r"(?<![\w.])([1-6])\s?G(R?)(?![\w])", text, re.I)
        put("positions", sorted({n + "G" for n, _ in positions}),
            "6GR" if any(n == "6" and r for n, r in positions) else None)
        put("platePipe", [name for name, word in (("Plate", r"\bplates?\b"), ("Pipe", r"\bpip(?:e|es|ing|eline)\b"))
                          if re.search(word, text, re.I)], confidence=LOW)
        if "processes" not in skills:
            draft.note("skills.processes", MISSING)
        if "positions" not in skills:
            draft.note("skills.positions", MISSING)
    put("materials", [name for name, word in MATERIAL_WORDS if re.search(word, text, re.M)], confidence=LOW)
    return skills


# ---- the sections of a CV (D155) -------------------------------------------------------------------------------------

SECTION_HEADS = tuple((name, re.compile(pattern, re.I)) for name, pattern in (
    ("experience", r"(?:(?:work(?:ing)?|professional|job|industrial|past|previous)\s*)?experiences?(?:\s*(?:details?|"
                   r"summary|records?))?|(?:details?\s*of\s*)?(?:work\s*)?experience|employment(?:\s*(?:history|records?|"
                   r"details?))?|work\s*history|अनुभव"),
    ("education", r"(?:(?:educational?|academic)\s*)(?:qualifications?|details?|background|records?)?|education|"
                  r"qualifications?|शिक्षा|शैक्षणिक\s*योग्यता"),
    ("certificates", r"(?:technical|professional)\s*(?:qualifications?|certificates?)|certificat(?:es?|ions?)(?:\s*details?)?"),
    ("other", r"personal\s*(?:details?|information|profile|data)|(?:technical\s*|key\s*)?skills?|strengths?|hobbies|"
              r"declaration|languages?(?:\s*known)?|(?:career\s*)?objective|(?:job\s*)?(?:responsibilit(?:y|ies)|duties)|"
              r"passport\s*details?|व्यक्तिगत\s*विवरण")))
PAPERS = ("aadhaar", "passport", "pan", "certificate")
CV_MARKS = re.compile(r"curriculum\s*vitae|\bresume\b|\bbio[\s-]?data\b|work\s*experience|declaration|"
                      r"personal\s*details|\bobjective\b", re.I)


def heading_of(line):
    text = re.sub(r"^\W{0,4}(?:\d{1,2}\s*[.)]\s*)?", "", line).strip(" :-–—|.•*#=>~_()[]")
    if not text or len(text) > 45:
        return None
    return next((name for name, pattern in SECTION_HEADS if pattern.fullmatch(text)), None)


def reads_as_cv(page):
    """Whether the page's words are a CV's: cv_text calls a CV's page that says "certificate" a certificate. A heading
    alone does not make one of a page that certifies something: certificates have "Qualification" headings too."""
    if page.get("kind") == "cv" or CV_MARKS.search(page["text"]):
        return True
    return not re.search(r"certify", page["text"], re.I) and any(
        heading_of(line.strip()) in ("experience", "education") for line in page["text"].split("\n"))


def sections_of(lines, pages):
    """The section each line stands in: "experience", "education", "certificates", "other" or None. A heading holds until
    the next one; a scanned paper in the same file (a card, a certificate) belongs to none."""
    found, current = [], None
    papers = {n for n, p in enumerate(pages) if p.get("kind") in PAPERS and not reads_as_cv(p)}
    for line, page in lines:
        if page in papers:
            found.append(None)
            continue
        current = heading_of(line) or current
        found.append(current)
    return found


# ---- jobs ------------------------------------------------------------------------------------------------------------

_FULL_DATE = r"\d{1,2}\s*[./\-]\s*\d{1,2}\s*[./\-]\s*(?:19|20)?\d\d"
_DATE = (r"(?:" + _FULL_DATE + r"|" + _MONTH + r"[\s\-.,']*\d{2,4}|\d{1,2}\s*[./\-]\s*(?:19|20)\d\d|"
         r"(?<!\d)(?:19|20)\d\d(?!\d))")
_PRESENT = r"(?:present|till\s*(?:date|now|today|present)|to\s*date|now|current(?:ly)?|continu\w*)"
SPAN = re.compile(r"(?:\bfrom\b[\s:.\-]*)?(" + _DATE + r")[\s:.|]*(?:\bto\b|\btill\b|\bup\s?to\b|\buntil\b|-|–|—|~)"
                  r"[\s:.\-–—|]*(" + _DATE + r"|" + _PRESENT + r")", re.I)
SINCE = re.compile(r"\bsince\b[\s:.\-]*(" + _DATE + r")|(" + _DATE + r")\s*(?:to\s*)?onwards?\b", re.I)
FROM_LINE = re.compile(r"^\W{0,3}from\b(?:\s*date)?[\s:.\-]*(" + _DATE + r")\W*$", re.I)
TO_LINE = re.compile(r"^\W{0,3}to\b(?:\s*date)?[\s:.\-]*(" + _DATE + r"|" + _PRESENT + r")\W*$", re.I)
COLUMNS = re.compile(r"(?<![\w/.\-])(" + _FULL_DATE + r")[\s|:;,/]+(" + _FULL_DATE + r")(?![\w/])")
NOT_WORK = re.compile(r"birth|valid|expiry|issue|passport|batch|passing|passed|school|board|\biti\b|college", re.I)
COMPANY_LABEL = re.compile(r"^\W{0,3}(?:name\s*of\s*(?:the\s*)?)?(?:company|employer|organi[sz]ation|firm|contractor)"
                           r"(?:['’]s)?(?:\s*name)?\s*[:\-–=|]+\s*(.+)$|\bM/[sS]\.?\s*(.+)$", re.I)
ROLE_ONLY = re.compile(r"(?:\b(?:as|an?|the|sr|senior|jr|junior|tig|mig|mag|arc|smaw|gtaw|fcaw|argon|co2|pipe|plate|"
                       r"structural|ibr|welder|welding|fitter|fabricator|grinder(?:man)?|rigger|helper|supervisor|foreman|"
                       r"electrician|turner|cnc|operator|assembly|work(?:ed|ing)?|duration|period|from|to|since|date|at|"
                       r"in|with|and|cum|designation|position|post|years?|yrs?|months?)\b|[\W\d_])*", re.I)
CITIES = re.compile(r"\b(Dubai|Abu\s?Dhabi|Sharjah|Jubail|Riyadh|Dammam|Yanbu|Jeddah|Doha|Muscat|Sohar|Mumbai|Pune|"
                    r"Vadodara|Baroda|Surat|Hazira|Dahej|Jamnagar|Ahmedabad|Ankleshwar|Vapi|Silvassa|Mundra|Taloja|Tarapur|"
                    r"Nashik|Nagpur|Chennai|Coimbatore|Hyderabad|Visakhapatnam|Vizag|Bangalore|Bengaluru|Mangalore|Kochi|"
                    r"Kolkata|Haldia|Paradip|Raipur|Rourkela)\b", re.I)


def _day(text, end=False):
    full = parse_date(text, 1970)
    if full:
        return full
    m = re.search(r"(" + _MONTH + r")[\s\-.,']*(\d{4}|\d{2})", text, re.I)
    if m:
        year = int(m.group(2)) + (2000 if len(m.group(2)) == 2 else 0)
        return f"{year}-{MONTHS[m.group(1)[:3].lower()]:02d}-01"
    m = re.search(r"(\d{1,2})\s*[./\-]\s*((?:19|20)\d\d)", text)
    if m and 1 <= int(m.group(1)) <= 12:
        return f"{m.group(2)}-{int(m.group(1)):02d}-01"
    m = re.search(r"(19|20)\d\d", text)
    return f"{m.group(0)}-{'12' if end else '01'}-01" if m else None


def periods(lines, sections):
    """[(line number, the line without its dates, from, to or None)] for every written period of time."""
    found, used = [], set()
    for i, (line, _) in enumerate(lines):
        if i in used or sections[i] == "education" or NOT_WORK.search(line):
            continue
        here = sections[i] == "experience"
        m = SPAN.search(line) or (COLUMNS.search(line) if here else None)
        if m:
            found.append((i, line[:m.start()] + " " + line[m.end():], m.group(1), m.group(2)))
            continue
        m = SINCE.search(line)
        if m:
            found.append((i, line[:m.start()] + " " + line[m.end():], m.group(1) or m.group(2), None))
            continue
        m = FROM_LINE.match(line)
        if m:
            for j in range(i + 1, min(i + 3, len(lines))):
                other = TO_LINE.match(lines[j][0])
                if other:
                    found.append((i, "", m.group(1), other.group(1)))
                    used.add(j)
                    break
    return found


def _company_name(text):
    text = re.sub(r"(?i)^\W*(?:company|employer|worked (?:in|at|with)|working (?:in|at|with)|organi[sz]ation)"
                  r"(?:\s+name)?\s*[:\-–]*\s*", "", text)
    text = re.sub(r"\s*\b(?:from|since|duration|period)\b.*$", "", text, flags=re.I).strip(" ,:-–|()")
    return ROLE_TAIL.sub("", text).strip(" ,:-–|()")[:80]


def _unlabelled_name(text):
    """What is left of a period's own line, when it can be a company's name: two words or more that are not only a
    job title."""
    text = _company_name(re.split(r"[|,;:]|\s[-–]\s", text.strip(" ,:-–|()."))[0])
    words = re.findall(r"[A-Za-z]{2,}", text)
    if len(words) < 2 or len(text) > 60 or ROLE_ONLY.fullmatch(text) or re.search(r"(?i)\b(?:" + LABEL_WORDS + r")\b", text):
        return ""
    return text


ROLE_TAIL = re.compile(r"[\s,]+(?:as\s+.*|(?:(?:tig|arc|mig|pipe|structural|assembly)\s+)*"
                       r"(?:welder|fitter|fabricator|grinder|rigger|helper))$", re.I)


def find_jobs(lines, draft, sections):
    """Jobs from the written periods. Inside a work-experience section a job stands without a company word (D155); a
    company that is not found stays empty and says so. Everything is "low": a person checks it."""
    spans = periods(lines, sections)
    taken = {i for i, *_ in spans}
    jobs = []
    for i, rest, first, last in spans:
        here = sections[i] == "experience"
        steps = (-1, -2, 1) + ((-3, 2, 3) if here else ())
        near = [rest]
        for step in steps:
            j = i + step
            if 0 <= j < len(lines) and j not in taken and (not here or sections[j] == "experience"):
                near.append(lines[j][0])
        labelled = next((m.group(1) or m.group(2) for m in map(COMPANY_LABEL.search, near) if m), None)
        company = labelled or next((c for c in near[:4] if COMPANY.search(c) and not heading_of(c)), None)
        if not company and not here:
            continue
        company = _company_name(company) if company else _unlabelled_name(rest)
        start = _day(first)
        end = None if last is None or re.match(r"(?i)" + _PRESENT, last) else _day(last, end=True)
        if not start or start > dt.date.today().isoformat() or (end and end < start):
            continue
        # The line of the period first, then those just above and below it: a table's row is one of them.
        around = [rest] + [lines[j][0] for j in (i + 1, i - 1) if 0 <= j < len(lines) and j not in taken] + near
        text = " ".join(around)
        titles = text.replace(company, " ") if company else text   # "Fabricators" in a company's name is no job title
        said = re.search(r"\bas\s+(?:an?\s+)?([A-Za-z0-9 +/&]{3,40})", titles, re.I)
        role = next((t for t, p in TRADE_WORDS if said and re.search(p, said.group(1), re.I)), None) or \
            next((t for t, p in TRADE_WORDS if re.search(p, titles, re.I)), "")
        country = next((c for c, p in COUNTRIES.items() if re.search(p, text, re.I)), "")
        place = CITIES.search(text) or re.search(r"\b([A-Z][a-z]{3,})\s*,\s*(?:" + "|".join(STATES) + r")\b", text)
        city = " ".join(place.group(1).split()).title() if place else ""
        if not company and not role and not country:
            continue
        job = {"company": company, "role": role, "city": city, "country": country, "start": start,
               "serviceCertificate": False}
        if end:
            job["end"] = end
        if any(j["start"] == start and (j["company"] == company or not company) for j in jobs):
            continue
        n = len(jobs)
        for key in ("company", "role", "city", "country", "start", "end"):
            if job.get(key):
                draft.note(f"experience.jobs.{n}.{key}", LOW)
        if not company:
            draft.note(f"experience.jobs.{n}.company", MISSING)
        jobs.append(job)
        if len(jobs) == 10:
            break
    return jobs


SERVICE_LETTER = re.compile(r"experience\s*(?:certificate|letter)|service\s*certificate|relieving\s*letter|"
                            r"to\s*whom\s*(?:so\s*)?ever\s*it\s*may\s*concern", re.I)
COMMON_WORDS = {"pvt", "private", "ltd", "limited", "llc", "company", "corporation", "engineering", "engineers",
                "industries", "industrial", "fabricators", "fabrication", "construction", "constructions", "contracting",
                "enterprises", "infra", "infratech", "projects", "group", "services", "works", "heavy", "steel", "and",
                "the", "est", "co"}


def letter_names(letter, company):
    """Whether an experience letter names this company: every word of its name that is its own."""
    own = set(re.findall(r"[a-z]{3,}", company.lower())) - COMMON_WORDS
    return bool(own) and own <= set(re.findall(r"[a-z]{3,}", letter.lower()))


# ---- schooling written in the CV (D155) ------------------------------------------------------------------------------

QUALIFICATIONS = (
    ("ITI", r"(?<![A-Za-z])I\.?\s?T\.?\s?I(?![A-Za-z])|\bN\.?C\.?V\.?T\b|\bS\.?C\.?V\.?T\b|industrial\s+training|आई\s*टी\s*आई"),
    ("Diploma", r"(?i:\bdiploma\b)|डिप्लोमा"),
    ("Degree", r"\bB\.\s?(?:A|E|Sc|Com|Tech)\b\.?|\b(?:BSc|BCom|BTech|B\.?Tech)\b|(?i:\bgraduat(?:e|ion)\b|\bbachelor)|स्नातक"),
    ("12th", r"(?i:\b12\s?th\b|\bintermediate\b|\bhigher\s+secondary\b|\bsenior\s+secondary\b)|\bXII\b|\bH\.?S\.?C\b|बारहवीं"),
    ("10th", r"(?i:\b10\s?th\b|\bmatric(?:ulation)?\b|\bhigh\s*school\b|(?<!higher )(?<!senior )\bsecondary\s+school\b)|"
             r"\bS\.?S\.?[CL]\.?C?\b|दसवीं|हाई\s*स्कूल"))
PASSED = re.compile(r"(?i)\bpass(?:ed|ing)?\b|\bboard\b|\buniversity\b|\bcompleted\b|उत्तीर्ण")
INSTITUTE = re.compile(r"(?i)school|college|institut|board|universit|vidyalaya|polytechnic|training\s+cent|विद्यालय|बोर्ड")


def find_education(lines, sections, draft):
    """[{"id", "qualification", "yearPassed"?, "institute"?}] in BlueForce's shape: from the schooling and certificate
    sections, or from a line that says it was passed."""
    rows = []
    for i, (line, _) in enumerate(lines):
        if sections[i] == "experience" or heading_of(line):
            continue
        if sections[i] not in ("education", "certificates") and not PASSED.search(line):
            continue
        found = [name for name, word in QUALIFICATIONS if re.search(word, line)]
        for name in found:
            if any(r["qualification"] == name for r in rows):
                continue
            row = {"id": f"edu-{len(rows) + 1}", "qualification": name}
            years = [int(y) for y in re.findall(r"(?<![\d/.\-])(?:19[7-9]\d|20[0-4]\d)(?!\d)", line)]
            if not years and i + 1 < len(lines):
                only = re.fullmatch(r"\W*(?:(?i:year|passing|passed)\W*(?i:of\s+passing)?\W*)?((?:19|20)\d\d)\W*",
                                    lines[i + 1][0])
                years = [int(only.group(1))] if only else []
            if years and len(found) == 1 and max(years) <= dt.date.today().year:
                row["yearPassed"] = str(max(years))
            if len(found) == 1:
                for part in re.split(r"[,|;:]|\s[-–]\s|\bfrom\b|\bin\b", line):
                    part = re.sub(r"(?:19|20)\d\d", "", part).strip(" .()-–")
                    if INSTITUTE.search(part) and not any(re.search(word, part) for _, word in QUALIFICATIONS) \
                            and 5 <= len(part) <= 70:
                        row["institute"] = part
                        break
            for key in ("qualification", "yearPassed", "institute"):
                if key in row:
                    draft.note(f"education.{len(rows)}.{key}", LOW)
            rows.append(row)
    return rows


# ---- the worker's other documents (D150) -----------------------------------------------------------------------------

GENDER_WORDS = (("Female", r"\bfemale\b|महिला|स्त्री"), ("Male", r"\bmale\b|पुरुष"))


def id_cards(pages):
    """[{"name", "dateOfBirth", "gender", "page"}] read from the Aadhaar card pages: the name is the Latin line above the
    birth date, the gender the line below it, as the card prints them."""
    cards = []
    for number, page in enumerate(pages):
        if page.get("kind") != "aadhaar":
            continue
        rows = [re.sub(r"\s+", " ", r).strip(" |") for r in page["text"].split("\n")]
        rows = [r for r in rows if r]
        for i, row in enumerate(rows):
            m = BIRTH_LABEL.search(row) or re.search(r"\byear\s*of\s*birth\b", row, re.I)
            if not m:
                continue
            card = {"page": number}
            date = _birth_in(row[m.end():]) or (_birth_in(rows[i + 1]) if i + 1 < len(rows) else None)
            if date:
                card["dateOfBirth"] = date
            for above in reversed(rows[max(0, i - 3):i]):
                if re.fullmatch(r"[A-Za-z. ]{4,40}", above) and 2 <= len(above.split()) <= 4:
                    name = clean_name(above)
                    if name:
                        card["name"] = name
                        break
            for near in rows[i:i + 3]:
                gender = next((g for g, words in GENDER_WORDS if re.search(words, near, re.I)), None)
                if gender:
                    card["gender"] = gender
                    break
            if len(card) > 1:
                cards.append(card)
            break
    return cards


def name_words(name):
    return set(re.sub(r"[^a-z]+", " ", name.lower()).split())


def same_person(one, other):
    """Two written names of one person: the same words, or the shorter (two words at least) inside the longer."""
    a, b = name_words(one), name_words(other)
    small, large = sorted((a, b), key=len)
    return bool(small) and (a == b or (len(small) >= 2 and small <= large))


CERT_KINDS = (("ibrs", r"\bIBR\b|indian\s+boiler\s+regulations?|boiler\s+board"),
              ("wpqs", r"\bWPQR?\b|\bWQT\b|welder\s*(?:performance\s*)?qualification|welder\s+qualification"),
              ("tradeTests", r"trade\s*test"))
CERT_NUMBER = re.compile(r"(?:certificate|cert|wpq|wqt|report|registration|regd|serial|ref|test)\.?\s*(?:no|number|#)\b\.?"
                         r"\s*[:\-–.]*\s*([A-Z0-9][A-Z0-9/\-]{2,24})", re.I)
CERT_ISSUED = r"(?:date\s*of\s*(?:issue|test(?:ing)?|welding)|issue\s*date|test\s*date|issued\s*on|dated?)"
CERT_EXPIRES = r"(?:valid\s*(?:till|until|up\s?to|upto)|expiry(?:\s*date)?|expires?\s*on|date\s*of\s*expiry|validity)"


def _one_of(text, *choices):
    """The one choice the text names, or "" when it names none or several."""
    found = [value for value, word in choices if re.search(word, text, re.I)]
    return found[0] if len(found) == 1 else ""


def certificate(kind, text):
    """One certificate of `kind` in BlueForce's shape from the text that tells of it, or None without its number. Only
    what is written is taken; a detail that is not written stays empty."""
    number = next((m.group(1) for m in CERT_NUMBER.finditer(text) if re.search(r"\d", m.group(1))), "")
    if not number or "X" * 4 in number:
        return None
    cert = {"number": number, "issuedBy": ""}
    for key, label in (("issueDate", CERT_ISSUED), ("expiryDate", CERT_EXPIRES)):
        m = re.search(label + r"\s*[:\-–.]*\s*(.{0,30})", text, re.I)
        date = parse_date(m.group(1), 1980) if m else None
        if date:
            cert[key] = date
    if kind == "tradeTests":
        cert["trade"] = next((t for t, p in TRADE_WORDS if re.search(p, text, re.I)), "")
    if kind == "wpqs":
        position = re.search(r"(?<![\w.])([1-6])\s?G(R?)(?!\w)", text, re.I)
        cert["details"] = {
            "wpsNumber": "", "process": next((c for c, w in PROCESS_WORDS if re.search(w, text, re.I)), ""),
            "position": (position.group(1) + "G" + position.group(2).upper()) if position else "",
            "mode": _one_of(text, ("Manual", r"\bmanual\b"), ("Semi-automatic", r"\bsemi[\s-]?auto")),
            "baseMetal": "", "pNumberRange": "",
            "platePipe": _one_of(text, ("Plate", r"\bplate\b"), ("Pipe", r"\bpipe\b")),
            "thicknessQualified": "", "backing": "",
            "progression": _one_of(text, ("Uphill", r"\bup[\s-]?hill\b"), ("Downhill", r"\bdown[\s-]?hill\b")),
            "currentPolarity": "", "fillerSpec": "", "fillerClass": ""}
    return cert


def certificates(pages):
    """{"tradeTests": [...], "wpqs": [...], "ibrs": [...]} from the certificate pages. All of it is "look at it":
    certificates vary too much to be sure."""
    found = {"tradeTests": [], "wpqs": [], "ibrs": []}
    for page in sorted(pages, key=lambda p: p.get("fromCv", True)):   # the worker's other papers first
        if page.get("kind") != "certificate" or (page.get("fromCv", True) and reads_as_cv(page)):
            continue
        kind = next((k for k, words in CERT_KINDS if re.search(words, page["text"], re.I)), None)
        cert = certificate(kind, page["text"]) if kind else None
        if cert and not any(c["number"] == cert["number"] for c in found[kind]):
            found[kind].append(cert)
    return found


def cv_certificates(lines, found):
    """Certificates written in the CV's own text (D155), added to `found`: a line naming the kind, with the number on it
    or just below. A certificate page that holds the same number stands."""
    def kind_of(text):
        return next((k for k, words in CERT_KINDS if re.search(words, text, re.I)), None)

    for i, (line, _) in enumerate(lines):
        kind = kind_of(line)
        if not kind:
            continue
        block = line
        for after, _ in lines[i + 1:i + 3]:
            if kind_of(after) or heading_of(after):
                break
            block += "\n" + after
        cert = certificate(kind, block)
        if cert and not any(c["number"] == cert["number"] for c in found[kind]):
            found[kind].append(cert)
    return found


def evidence(pages):
    """What the worker's documents prove: checked numbers, passport lines, ID card details."""
    facts = [dict(f, page=n, document=p.get("document", n)) for n, p in enumerate(pages) for f in p.get("facts", [])]
    return {"aadhaar": [f for f in facts if f["kind"] == "aadhaar" and f.get("checked")],
            "passport": [f for f in facts if f["kind"] == "passport"],
            "pan": [f for f in facts if f["kind"] == "pan" and f.get("person")],
            "cards": id_cards(pages), "certificates": certificates(pages),
            "letters": [p["text"] for p in pages if SERVICE_LETTER.search(p["text"]) and not reads_as_cv(p)]}


def cross_check(cv, draft, found):
    """'Sure' only when two documents agree or a check digit passes (D150); otherwise 'look at it'. Fills what the CV
    lacks from the ID documents, never sure from one document alone."""
    personal = cv["personal"]
    cards, passports = found["cards"], [f for f in found["passport"] if f.get("checked")]
    names = [c["name"] for c in cards if c.get("name")] + \
            [f"{f['given']} {f['surname']}" for f in passports if f.get("given")]
    births = [c["dateOfBirth"] for c in cards if c.get("dateOfBirth")]
    proven_births = {f["dateOfBirth"] for f in passports if f.get("dateOfBirth")}
    genders = [c["gender"] for c in cards if c.get("gender")] + [f["sex"] for f in passports if f.get("sex")]

    written = f"{personal.get('firstName', '')} {personal.get('lastName', '')}".strip()
    if written:
        agreeing = [name_words(n) for n in names if same_person(written, n)]
        for key in ("firstName", "lastName"):
            if key == "firstName" or personal.get(key):
                words = name_words(personal.get(key, ""))
                proved = words and any(words <= source for source in agreeing)
                draft.note(f"personal.{key}", HIGH if agreeing else LOW, AGREE if proved else None)
    elif names:
        words = Counter(names).most_common(1)[0][0].split()
        personal["firstName"], personal["lastName"] = " ".join(words[:-1]) or words[0], words[-1] if len(words) > 1 else ""
        draft.note("personal.firstName", LOW)
        draft.note("personal.lastName", LOW if personal["lastName"] else MISSING)

    born = personal.get("dateOfBirth")
    if len(proven_births) == 1:
        personal["dateOfBirth"] = next(iter(proven_births))
        draft.note("personal.dateOfBirth", HIGH, PASSPORT_LINES)
    elif born:
        draft.note("personal.dateOfBirth", HIGH if born in births else LOW, AGREE)
    elif births:
        personal["dateOfBirth"] = Counter(births).most_common(1)[0][0]
        draft.note("personal.dateOfBirth", LOW)

    if personal.get("gender"):
        draft.note("personal.gender", HIGH if personal["gender"] in genders else LOW, AGREE)
    elif genders:
        personal["gender"] = Counter(genders).most_common(1)[0][0]
        draft.note("personal.gender", HIGH if len(set(genders)) == 1 and len(genders) >= 2 else LOW, AGREE)

    ids = {i["type"]: i for i in cv["ids"]}
    proven = Counter(f["last4"] for f in found["aadhaar"])
    if proven:
        last4, times = proven.most_common(1)[0]
        mine = ids.get("Aadhaar")
        # Two different checked numbers may be a relative's card in the folder: then it is only "look at it".
        if not mine:
            ids["Aadhaar"] = {"type": "Aadhaar", "last4": last4}
        elif mine["last4"] not in proven:
            mine["last4"] = last4
        draft.note("ids.Aadhaar.last4", HIGH if len(proven) == 1 else LOW, CHECK_DIGIT)
    elif "Aadhaar" in ids:
        draft.note("ids.Aadhaar.last4", LOW)
    if passports:
        mine = ids.setdefault("Passport", {"type": "Passport"})
        for key in ("last4", "expiryDate"):
            values = [p[key] for p in passports if p.get(key)]
            if values:
                agreed = len(set(values)) == 1
                if agreed or not mine.get(key):
                    mine[key] = values[0]
                draft.note(f"ids.Passport.{key}", HIGH if agreed else LOW, PASSPORT_LINES)
    elif "Passport" in ids:
        draft.note("ids.Passport.last4", LOW)
    pans = Counter(f["last4"] for f in found["pan"])
    if pans and "PAN" not in ids:
        ids["PAN"] = {"type": "PAN", "last4": pans.most_common(1)[0][0]}
    if "PAN" in ids:
        documents = {f["document"] for f in found["pan"] if f["last4"] == ids["PAN"]["last4"]}
        draft.note("ids.PAN.last4", HIGH if len(documents) >= 2 else LOW, AGREE)
    cv["ids"] = list(ids.values())

    for kind, certs in found["certificates"].items():
        cv[kind] = certs
        for n, cert in enumerate(certs):
            for key in ("number", "issueDate", "expiryDate", "trade"):
                if cert.get(key):
                    draft.note(f"{kind}.{n}.{key}", LOW)
            for key, value in cert.get("details", {}).items():
                if value and key in ("process", "position"):
                    draft.note(f"{kind}.{n}.details.{key}", LOW)


def _empty_cv():
    return {"candidateId": "", "personal": {"firstName": "", "lastName": "", "nationality": "Indian",
            "permanentAddress": {"locality": "", "district": "", "state": "", "pincode": ""}},
            "ids": [], "experience": {"none": False, "jobs": []}, "tradeTests": [], "skills": {}, "wpqs": [],
            "ibrs": [], "education": [], "notInCv": []}


def documents_only(pages):
    """A draft for a worker with documents and no CV (D155): identity and certificates, nothing a CV would say."""
    cv, draft = _empty_cv(), Draft()
    unreadable = not any(len(re.findall(r"\w", p["text"])) >= 20 for p in pages)
    if not unreadable:
        cross_check(cv, draft, evidence(pages))
    return {"bfCv": cv, "mobile": "", "fields": draft.fields, "proof": draft.proof, "unreadable": unreadable,
            "source": "documents"}


def extract(pages):
    """{"bfCv", "mobile", "fields", "unreadable"} from [{"text", "source", "confidence", ...}]. Pages with
    "fromCv": False come from the worker's other documents: they are only used to check and fill the identity fields,
    for the certificates and for service letters. With no CV page at all, "source" is "documents"."""
    if pages and not any(p.get("fromCv", True) for p in pages):
        return documents_only(pages)
    found = evidence(pages)
    pages = [p for p in pages if p.get("fromCv", True)]
    letters = sum(len(re.findall(r"\w", p["text"])) for p in pages)
    scanned = [p["confidence"] for p in pages if p["source"] == "ocr"]
    unreadable = letters < 150 or (len(scanned) == len(pages) and sum(scanned) / max(len(scanned), 1) < 35)
    draft = Draft()
    cv = _empty_cv()
    if unreadable:
        return {"bfCv": cv, "mobile": "", "fields": {}, "proof": {}, "unreadable": True}
    lines, boxes = lines_of(pages), boxes_of(pages)
    sections = sections_of(lines, pages)
    personal = cv["personal"]

    name, confidence = find_name(lines, pages)
    if name:
        words = name.split()
        personal["firstName"] = " ".join(words[:-1]) if len(words) > 1 else words[0]
        personal["lastName"] = words[-1] if len(words) > 1 else ""
    draft.note("personal.firstName", confidence)
    draft.note("personal.lastName", confidence if personal["lastName"] else MISSING)
    born, confidence = find_birth(lines, pages, boxes)
    if born:
        personal["dateOfBirth"] = born
    draft.note("personal.dateOfBirth", confidence)
    gender, confidence = find_gender(lines, pages)
    if gender:
        personal["gender"] = gender
        draft.note("personal.gender", confidence)
    personal["permanentAddress"] = find_address(lines, pages, draft)
    cv["ids"] = find_ids(lines, pages, draft)
    trade, confidence = find_trade(lines, pages)
    if trade:
        cv["trade"] = trade
    draft.note("trade", confidence)
    mobile, confidence = find_mobile(lines, pages)
    draft.note("mobile", confidence)
    cv["skills"] = find_skills(pages, trade, draft)
    cv["experience"]["jobs"] = find_jobs(lines, draft, sections)
    for job in cv["experience"]["jobs"]:
        job["serviceCertificate"] = any(letter_names(letter, job["company"]) for letter in found["letters"])
    cv["education"] = find_education(lines, sections, draft)
    cv_certificates(lines, found["certificates"])
    cross_check(cv, draft, found)
    return {"bfCv": cv, "mobile": mobile or "", "fields": draft.fields, "proof": draft.proof, "unreadable": False}


def combine(first, second):
    """One draft from two OCR engines' readings of the same pages (D150). `first` stands; what it left empty is taken
    from `second`, and never as sure: two engines reading the same page are not two documents agreeing."""
    if not second or second.get("unreadable"):
        return first
    if first.get("unreadable"):
        return dict(second, fields={p: LOW if c == HIGH else c for p, c in second["fields"].items()}, proof={})
    cv, fields, mobile = copy.deepcopy(first["bfCv"]), dict(first["fields"]), first["mobile"]
    other, theirs = second["bfCv"], second["fields"]

    def take(*prefixes):
        for path, confidence in theirs.items():
            if any(path == p or path.startswith(p + ".") for p in prefixes):
                fields[path] = LOW if confidence == HIGH else confidence

    mine, its = cv["personal"], other["personal"]
    if not mine.get("firstName") and its.get("firstName"):
        mine["firstName"], mine["lastName"] = its["firstName"], its.get("lastName", "")
        take("personal.firstName", "personal.lastName")
    for key in ("dateOfBirth", "gender"):
        if not mine.get(key) and its.get(key):
            mine[key] = its[key]
            take(f"personal.{key}")
    if not any(mine["permanentAddress"].values()) and any(its["permanentAddress"].values()):
        mine["permanentAddress"] = dict(its["permanentAddress"])
        take("personal.permanentAddress")
    have = {i["type"] for i in cv["ids"]}
    for found in other["ids"]:
        if found["type"] not in have:
            cv["ids"].append(dict(found))
            take(f"ids.{found['type']}")
    if not cv.get("trade") and other.get("trade"):
        cv["trade"] = other["trade"]
        take("trade")
    if not mobile and second["mobile"]:
        mobile = second["mobile"]
        take("mobile")
    if not any(cv["skills"].values()) and any(other["skills"].values()):
        cv["skills"] = copy.deepcopy(other["skills"])
        take("skills")
    if not cv["experience"]["jobs"] and other["experience"]["jobs"]:
        cv["experience"]["jobs"] = copy.deepcopy(other["experience"]["jobs"])
        take("experience.jobs")
    for kind in ("tradeTests", "wpqs", "ibrs", "education"):
        if not cv.get(kind) and other.get(kind):
            cv[kind] = copy.deepcopy(other[kind])
            take(kind)
    proof = {p: kind for p, kind in first.get("proof", {}).items() if fields.get(p) == HIGH}
    return {**first, "bfCv": cv, "mobile": mobile, "fields": fields, "proof": proof}
