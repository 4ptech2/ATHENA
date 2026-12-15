"""The CV reader's command line (D149, docs/cv-reader-plan.md).

    python reader/cv_read.py read --manifest cvs.json --out DIR      {"<worker>": ["<file>", ...]} -> DIR/drafts.json
    python reader/cv_read.py read FILE_OR_FOLDER --out DIR           one draft per file
    python reader/cv_read.py score DIR/drafts.json --key answers.json --xlsx DIR/scores.xlsx
    python reader/cv_read.py score DIR/drafts.json --checked CHECKED_DIR --split split.json --half tune --xlsx ...
    python reader/cv_read.py split DIR/drafts.json --out split.json
    python reader/cv_read.py score DIR/drafts.json --key answers.json --totals      the counts only, no report
    python reader/cv_read.py coverage DIR/drafts.json                              how many drafts hold each list
    python reader/cv_read.py score DIR/drafts.json --key answers.json --split split.json --half tune --sure
                                                                                   the answers marked sure, by proof (D157)
    python reader/cv_read.py gate DIR/drafts.json --key answers.json --split split.json
                                                       which field kinds ATHENA may check by itself (D158); exit 1 if one no longer qualifies
    python reader/cv_read.py ready --checked CHECKED_DIR --drafts DIR/drafts.json --documents documents.json --out DIR2
                                                       the work-ready list (D185): DIR2/ready-YYYY-MM-DD.xlsx, counts printed

`--key` holds what is known about each worker (a master list); `--checked` holds BF CVs a person checked, one
<worker>.json each ({"saved": <BF CV>, "mobile": "..."}): every field of them is scored (D150). `split` gives each
worker a half once and for all, "tune" or "held"; workers new to it go to "held". Rules are tuned on "tune" only, and
"held" is scored at the end of a round, as data/eval is for the recipes.

DIR must be outside this repo: drafts and text come from people's CVs and are never committed. The text of each file
(identity numbers already masked) is kept in DIR/text, so a change to the rules needs no second OCR run;
`read --cache DIR2` keeps it in DIR2 instead, so a trial run beside DIR reuses it. `score --totals` and `coverage` print
counts only, never a value: they are what may reach an AI chat.
Exit code 1 when a file could not be read (the others are still done).
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cv_checks  # noqa: E402
import cv_fields  # noqa: E402
import cv_text  # noqa: E402
import ocr_rapid  # noqa: E402
import ready_check  # noqa: E402

REPO = HERE.parent
ENGINE = "ATHENA CV reader"
CACHE_VERSION = 2   # raise it when cv_text reads or masks differently (2: turned upright, boxes, facts, kinds)


def outside_repo(path):
    path = Path(path).resolve()
    if path == REPO or REPO in path.parents:
        sys.exit(f"{path} is inside the repo. CV text and drafts are personal data: choose a folder outside {REPO}.")
    home = REPO.parent   # in ATHENA's private runtime the app is athena\app, and an update replaces athena\ (D180)
    if cv_text.runtime_folder(home) and (path == home or home in path.parents):
        sys.exit(f"{path} is inside ATHENA's own folder, which an update replaces. CV text and drafts are personal data: "
                 f"choose a folder outside {home}.")
    return path


def cached_text(path, cache, exe, lang, max_pages, rapid=False):
    """The file's masked text, read once and kept in `cache`; `rapid`: as RapidOCR reads it, kept apart."""
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if max_pages is None:
        digest += ".all"
    if rapid:
        kept, settings = cache / f"{digest}.rapid.json", [CACHE_VERSION, "rapid", ocr_rapid.VERSION, max_pages]
    else:
        kept, settings = cache / f"{digest}.json", [CACHE_VERSION, lang, max_pages]
    if kept.exists():
        data = json.loads(kept.read_text(encoding="utf-8"))
        if data.get("settings") == settings:
            return data
    data = {"settings": settings,
            **cv_text.read_file(path, exe, lang, max_pages, rapid=ocr_rapid.read if rapid else None)}
    kept.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def _share_facts(pages, others):
    """Both engines' readings of a page keep every checked fact either one found: a check digit that passes is
    proof whichever engine read it."""
    for page, other in zip(pages, others):
        seen = {(f["kind"], f["last4"]) for f in page["facts"]}
        page["facts"] = page["facts"] + [f for f in other["facts"] if (f["kind"], f["last4"]) not in seen]


def manifest_paths(files):
    """Yield each source and whether the manifest lists it as a CV."""
    if isinstance(files, dict):
        return [(f, True) for f in files.get("cv", [])] + [(f, False) for f in files.get("other", [])]
    return [(f, True) for f in files]


def read_one(files, cache, exe, lang, max_pages, rapid=False, first="tesseract"):
    """One draft from a worker's files, and the problems met. `files` is a list of CV files, or
    {"cv": [...], "other": [...]}: the other documents (ID cards, certificates) check and fill the identity fields.
    `rapid`: RapidOCR reads the scans too, and fills what the `first` engine's draft left empty (cv_fields.combine)."""
    files = manifest_paths(files)
    pages, seconds, problems, count = [], [], [], 0
    for document, (file, from_cv) in enumerate(files):
        try:
            data = cached_text(Path(file), cache, exe, lang, max_pages)
            second = cached_text(Path(file), cache, exe, lang, max_pages, rapid=True) if rapid else None
        except (cv_text.ReadError, OSError) as error:
            problems.append(f"{Path(file).name}: {error}")
            continue
        pages += [dict(page, fromCv=from_cv, document=document) for page in data["pages"]]
        if second and data["pages"] and len(second["pages"]) == len(data["pages"]):
            _share_facts(pages[-len(data["pages"]):], second["pages"])
            seconds += [dict(page, fromCv=from_cv, document=document) for page in second["pages"]]
            _share_facts(seconds[-len(data["pages"]):], data["pages"])
        else:
            seconds += [dict(page, fromCv=from_cv, document=document) for page in data["pages"]]
        count += data["pageCount"]
    files = [f for f, _ in files]
    result = cv_fields.extract(pages) if pages else {"bfCv": None, "mobile": "", "fields": {}, "proof": {},
                                                     "unreadable": True}
    if rapid and pages:
        other = cv_fields.extract(seconds)
        result = cv_fields.combine(*((result, other) if first == "tesseract" else (other, result)))
    extraction = {"at": dt.datetime.now().isoformat(timespec="seconds"), "engine": ENGINE, "pagesRead": len(pages),
                  "ocr": ["Tesseract", "RapidOCR"] if rapid else ["Tesseract"],
                  "fields": result["fields"], "proof": result.get("proof", {}),
                  **({"unreadable": True} if result["unreadable"] else {}),
                  **({"source": result["source"]} if result.get("source") else {})}
    return {"bfCv": result["bfCv"], "mobile": result["mobile"], "extraction": extraction,
            "files": [Path(f).name for f in files], "pageCount": count, "problems": problems}


def manifest_of(args):
    if args.manifest:
        data = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        return {key: files for key, files in data.items() if files}
    if not args.source:
        sys.exit("Give a file, a folder or --manifest.")
    source = Path(args.source)
    if source.is_file():
        return {source.name: [str(source)]}
    return {p.relative_to(source).as_posix(): [str(p)] for p in sorted(source.rglob("*"))
            if p.is_file() and p.suffix.lower() in cv_text.SUPPORTED}


def engines(lang="eng+hin", second="auto"):
    """(Tesseract's path or None, the languages of `lang` it has, whether RapidOCR reads too). Call it before any PDF is
    opened, so RapidOCR's C++ runtime can still be chosen (ocr_rapid)."""
    exe = cv_text.find_tesseract()
    if exe:
        have = cv_text.tesseract_languages(exe)
        lang = "+".join(part for part in lang.split("+") if part in have) or "eng"
    else:
        print("Tesseract was not found: scans and photos can't be read.")
    rapid = False
    if second != "off" and exe:
        rapid = ocr_rapid.engine() is not None
        print("RapidOCR reads the scans too." if rapid else f"RapidOCR is not used: {ocr_rapid.why_not()}.")
    return exe, lang, rapid


def read(args):
    out = outside_repo(args.out)
    cache = outside_repo(args.cache) if args.cache else out / "text"
    out.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    exe, lang, rapid = engines(args.lang, args.second)
    if exe and args.second == "on" and not rapid:
        return 1
    manifest = manifest_of(args)
    drafts, failed = {}, 0
    for n, (key, files) in enumerate(manifest.items(), start=1):
        drafts[key] = read_one(files, cache, exe, lang, args.max_pages, rapid, args.first)
        failed += len(drafts[key]["problems"])
        print(f"{n}/{len(manifest)}: {drafts[key]['extraction']['pagesRead']} pages"
              + (", unreadable" if drafts[key]["extraction"].get("unreadable") else "")
              + (f", {len(drafts[key]['problems'])} problem(s)" if drafts[key]["problems"] else ""), flush=True)
    (out / "drafts.json").write_text(json.dumps(drafts, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(drafts)} drafts in {out / 'drafts.json'}; {failed} file(s) could not be read")
    return 1 if failed else 0


# ---- scoring ---------------------------------------------------------------------------------------------------------

SCORED = ("name", "dateOfBirth", "mobile", "trade", "processes", "aadhaarLast4", "passportLast4", "experienceYears",
          "ibr")
RESULTS = ("right", "right, marked unsure", "wrong, marked unsure", "WRONG, marked sure", "missing")


def _words(name):
    return sorted(re.sub(r"[^a-z]+", " ", str(name).lower()).split())


def years_of(jobs, today=None):
    """The years the jobs cover together, overlaps counted once, to one decimal; a job with no end runs to today."""
    today = today or dt.date.today()
    spans = []
    for job in jobs:
        try:
            start = dt.date.fromisoformat(job.get("start") or "")
            end = dt.date.fromisoformat(job["end"]) if job.get("end") else today
        except ValueError:
            continue
        spans.append((start, min(end, today)))
    days, reached = 0, dt.date.min
    for start, end in sorted(spans):
        start = max(start, reached)
        if end > start:
            days += (end - start).days
            reached = end
    return round(days / 365.25, 1)


def answer_of(draft, field):
    """(the value the draft gives, its confidence) for one scored field."""
    cv, fields = draft.get("bfCv") or {}, draft["extraction"]["fields"]
    personal = cv.get("personal", {})
    if field == "name":
        value = f"{personal.get('firstName', '')} {personal.get('lastName', '')}".strip()
        return value, fields.get("personal.firstName")
    if field == "dateOfBirth":
        return personal.get("dateOfBirth", ""), fields.get("personal.dateOfBirth")
    if field == "mobile":
        return draft.get("mobile", ""), fields.get("mobile")
    if field == "trade":
        return cv.get("trade", ""), fields.get("trade")
    if field == "processes":
        return cv.get("skills", {}).get("processes", {}).get("picked", []), fields.get("skills.processes")
    if field == "experienceYears":
        return years_of(cv.get("experience", {}).get("jobs", [])), None
    if field == "ibr":
        return ("Yes" if cv.get("ibrs") else ""), None
    kind = "Aadhaar" if field == "aadhaarLast4" else "Passport"
    found = next((i["last4"] for i in cv.get("ids", []) if i["type"] == kind), "")
    return found, fields.get(f"ids.{kind}.last4")


def same(field, expected, got):
    if field == "name":
        return _words(expected) == _words(got)
    if field == "processes":
        return set(expected) == set(got)
    if field == "experienceYears":   # a master list's round number: within a year, or a fifth of it
        return abs(float(expected) - float(got)) <= max(1.0, 0.2 * float(expected))
    return str(expected) == str(got)


def judge(field, expected, draft):
    got, confidence = answer_of(draft, field)
    if not got:
        return "missing", got
    if same(field, expected, got):
        return ("right" if confidence == "high" else "right, marked unsure"), got
    return ("WRONG, marked sure" if confidence == "high" else "wrong, marked unsure"), got


def score_rows(drafts, key):
    """[(worker, field, expected, got, result)] for every known answer of every drafted worker."""
    rows = []
    for worker, answers in key.items():
        draft = drafts.get(worker)
        if not draft:
            continue
        for field in SCORED:
            if field == "ibr" and answers.get(field) == "No" and not answer_of(draft, field)[0]:
                continue   # no IBR claimed and none held: nothing to judge
            if answers.get(field):
                result, got = judge(field, answers[field], draft)
                rows.append((worker, field, answers[field], got, result))
    return rows


# ---- the sure answers (D157) -----------------------------------------------------------------------------------------

# Where each scored field's confidence, and the proof behind it, sit in a draft's extraction (`answer_of` reads the same).
# experienceYears and ibr are worked out from other fields and are never sure.
FIELD_PATH = {"name": "personal.firstName", "dateOfBirth": "personal.dateOfBirth", "mobile": "mobile", "trade": "trade",
              "processes": "skills.processes", "aadhaarLast4": "ids.Aadhaar.last4",
              "passportLast4": "ids.Passport.last4"}
SURE_RESULTS = ("right", "WRONG, marked sure")
LABEL_ONLY = "label only"   # sure because one document labels it and the text was read well: no strong proof


def sure_rows(drafts, key):
    """[(field, the proof behind it, result)] for every known answer the reader marked sure. The proof is one of
    cv_fields.AGREE, CHECK_DIGIT, PASSPORT_LINES, or LABEL_ONLY. A draft read before D157 records none: all label only."""
    rows = []
    for worker, field, _, _, result in score_rows(drafts, key):
        if result in SURE_RESULTS and field in FIELD_PATH:
            path = FIELD_PATH[field]
            proof = cv_fields.valid_proof(path, drafts[worker]["extraction"].get("proof", {}).get(path))
            rows.append((field, proof or LABEL_ONLY, result))
    return rows


def _tally(rows):
    right = sum(1 for r in rows if r[2] == "right")
    return f"{len(rows)} sure: {right} right, {len(rows) - right} WRONG"


def sure_report(drafts, key, half=""):
    """Counts only: for each field the reader can mark sure, how many answers it marked sure and how many of them were
    right and wrong against the known answers, and the same for each kind of proof behind them."""
    rows = sure_rows(drafts, key)
    scored = [w for w in key if w in drafts]
    recorded = sum(1 for w in scored if "proof" in drafts[w].get("extraction", {}))
    lines = [f"Sure answers{half}: {len(scored)} CVs, proof recorded in {recorded} of them"]
    for field in [*FIELD_PATH, "All"]:
        mine = [r for r in rows if field == "All" or r[0] == field]
        by_proof = ", ".join(f"{kind} {_tally([r for r in mine if r[1] == kind])}"
                             for kind in sorted({r[1] for r in mine}))
        lines.append(f"  {field}: {_tally(mine)}" + (f"; by proof: {by_proof}" if by_proof else ""))
    return lines


def read_split(file):
    halves = json.loads(Path(file).read_text(encoding="utf-8"))
    if not isinstance(halves, dict):
        sys.exit("The split file must contain an object.")
    bad = sum(label not in ("tune", "held") for label in halves.values())
    if bad:
        sys.exit(f"Invalid split labels: {bad}. Expected tune or held.")
    return halves


def gate_counts(drafts, key, halves):
    """{kind: {half: (answers marked sure on strong proof, how many of them wrong)}} for every kind the reader can mark
    sure, the two halves kept apart. A sure answer on a label alone is not strong proof and is not counted."""
    counts = {kind: {} for kind in FIELD_PATH}
    for half in ("tune", "held"):
        mine = {w: d for w, d in drafts.items() if halves.get(w, "held") == half}
        strong = [r for r in sure_rows(mine, key) if r[1] != LABEL_ONLY]
        for kind in FIELD_PATH:
            rows = [r for r in strong if r[0] == kind]
            counts[kind][half] = (len(rows), sum(1 for r in rows if r[2] != "right"))
    return counts


def gate_verdict(kind, by_half):
    """"" when a kind may be checked by ATHENA: at least cv_checks.MIN_SURE answers sure on strong proof on each half and
    none wrong. Otherwise why not, in plain words."""
    if any(wrong for _, wrong in by_half.values()):
        return "wrong answers"
    if any(sure < cv_checks.MIN_SURE for sure, _ in by_half.values()):
        return f"too few (needs {cv_checks.MIN_SURE} on each half)"
    return "" if kind in cv_checks.PATHS else "no rule for it"


def gate(args):
    """Prints, counts only, which field kinds qualify to be checked by ATHENA, and exits 1 when one that
    cv_checks.AUTO_KINDS names no longer does: run it after any change to the reader's rules."""
    drafts = json.loads(Path(args.drafts).read_text(encoding="utf-8"))
    key = json.loads(Path(args.key).read_text(encoding="utf-8"))
    halves = read_split(args.split)
    counts = gate_counts(drafts, key, halves)
    print(f"A kind may be checked by ATHENA with at least {cv_checks.MIN_SURE} answers sure on strong proof on each "
          f"half, none wrong ({len(drafts)} CVs).")
    allowed, lost = [], []
    for kind, by_half in counts.items():
        why = gate_verdict(kind, by_half)
        shown = "; ".join(f"{half} {sure} sure, {wrong} wrong" for half, (sure, wrong) in by_half.items())
        print(f"  {kind}: {shown}: " + ("QUALIFIES" if not why else f"no, {why}")
              + (" (checked by ATHENA today)" if kind in cv_checks.AUTO_KINDS else ""))
        if not why:
            allowed.append(kind)
        if kind in cv_checks.AUTO_KINDS and why:
            lost.append(kind)
    print("Checked by ATHENA today: " + (", ".join(cv_checks.AUTO_KINDS) or "nothing")
          + (f". NO LONGER QUALIFY: {', '.join(lost)}" if lost else ". All of them still qualify."))
    could = [k for k in allowed if k not in cv_checks.AUTO_KINDS]
    if could:
        print(f"Qualify but not yet checked by ATHENA (a code change): {', '.join(could)}")
    return 1 if lost else 0


# ---- checked answers (D150) ------------------------------------------------------------------------------------------

NOT_SCORED = {"personal.nationality"}   # the form starts with "Indian": a match says nothing about the reader
GROUPS = (("Name", r"personal\.(firstName|lastName)$"), ("Birth date and gender", r"personal\.(dateOfBirth|gender)$"),
          ("Address", r"personal\.(permanent|current)Address\."), ("Mobile", r"mobile$"), ("Trade", r"trade$"),
          ("ID proof", r"ids\."), ("Skills", r"skills\."), ("Jobs", r"experience\."), ("Education", r"education\."),
          ("Certificates", r"(tradeTests|wpqs|ibrs)\."))


def _id_key(item):
    return item.get("type") if isinstance(item, dict) and "last4" in item and "type" in item else None


def field_paths(cv):
    """Every filled field of a BF CV as a path, as BlueForce's fieldPaths (domain/aiExtraction.ts) names them, and the
    education rows BlueForce keeps beside them."""
    paths = []

    def walk(value, path):
        if value is None or isinstance(value, bool):
            return
        if isinstance(value, str):
            if value.strip():
                paths.append(path)
        elif isinstance(value, list):
            for i, item in enumerate(value):
                walk(item, f"{path}.{_id_key(item) or i}")
        elif isinstance(value, dict):
            if "picked" in value:
                if value["picked"] or (value.get("other") or "").strip():
                    paths.append(path)
                return
            for key, inner in value.items():
                if not (key == "type" and path.startswith("ids.")):
                    walk(inner, f"{path}.{key}" if path else key)

    walk({"personal": cv.get("personal", {}), "ids": cv.get("ids", []),
          "experience": {"jobs": cv.get("experience", {}).get("jobs", [])}, "tradeTests": cv.get("tradeTests", []),
          "skills": cv.get("skills", {}), "wpqs": cv.get("wpqs", []), "ibrs": cv.get("ibrs", []),
          "education": [{k: v for k, v in item.items() if k not in ("id", "fileName")}
                        for item in cv.get("education") or []]}, "")
    return paths


def value_at(cv, path):
    current = cv
    for part in path.split("."):
        if current is None:
            return None
        if isinstance(current, list):
            current = (current[int(part)] if part.isdigit() and int(part) < len(current)
                       else None if part.isdigit() else next((i for i in current if _id_key(i) == part), None))
        elif isinstance(current, dict):
            current = current.get(part)
        else:
            return None
    return current


def _norm(path, value):
    """A field's value made comparable: case, spaces and punctuation don't count; a list is a set."""
    if value is None:
        return ""
    if isinstance(value, dict):
        items = list(value.get("picked", [])) + ([value["other"]] if (value.get("other") or "").strip() else [])
        return tuple(sorted(_norm("", item) for item in items))
    value = str(value)
    if path == "mobile":
        return re.sub(r"\D", "", value)[-10:]
    if path.endswith(("firstName", "lastName")):
        return " ".join(sorted(re.sub(r"[^a-z]+", " ", value.lower()).split()))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", value.lower()).split())


def checked_rows(drafts, checked):
    """[(worker, path, expected, got, result)] for every filled field of every checked BF CV the reader drafted, but
    not a field ATHENA checked itself (`athenaChecked`, D158): no person looked at it, so it is no known answer."""
    rows = []
    for worker, record in checked.items():
        draft = drafts.get(worker)
        saved = record.get("saved")
        if not draft or not saved:
            continue
        cv, fields = draft.get("bfCv") or {}, draft["extraction"]["fields"]
        # "kronosChecked": the same list in a record kept before KRONOS was renamed ATHENA (D179)
        by_athena = set(record.get("athenaChecked") or []) | set(record.get("kronosChecked") or [])
        wanted = {p: value_at(saved, p) for p in field_paths(saved) if p not in NOT_SCORED and p not in by_athena}
        if saved.get("trade"):
            wanted["trade"] = saved["trade"]
        if record.get("mobile"):
            wanted["mobile"] = record["mobile"]
        for path, expected in wanted.items():
            got = draft.get("mobile", "") if path == "mobile" else cv.get("trade") if path == "trade" else value_at(cv, path)
            if not _norm(path, got):
                result = "missing"
            elif _norm(path, got) == _norm(path, expected):
                result = "right" if fields.get(path) == "high" else "right, marked unsure"
            else:
                result = "WRONG, marked sure" if fields.get(path) == "high" else "wrong, marked unsure"
            rows.append((worker, path, expected, got, result))
    return rows


def group_of(path):
    return next((name for name, pattern in GROUPS if re.match(pattern, path)), "Other")


# ---- coverage ----------------------------------------------------------------------------------------------------------

def coverage_of(drafts):
    """How many drafts hold each list, and how many rows: counts only, nothing read from any file."""
    counts = Counter({"drafts": 0, "unreadable": 0, "from documents only": 0})
    names = ("experience", "trade test", "WPQ", "IBR", "education")
    for name in names:
        counts.update({name: 0, f"{name} rows": 0})
    counts.update({f"jobs with a {key}": 0 for key in ("role", "city", "country", "service certificate")})
    for draft in drafts.values():
        counts["drafts"] += 1
        extraction = draft.get("extraction", {})
        if extraction.get("unreadable"):
            counts["unreadable"] += 1
            continue
        counts["from documents only"] += extraction.get("source") == "documents"
        cv = draft.get("bfCv") or {}
        jobs = cv.get("experience", {}).get("jobs", [])
        for name, rows in zip(names, (jobs, cv.get("tradeTests"), cv.get("wpqs"), cv.get("ibrs"), cv.get("education"))):
            if rows:
                counts[name] += 1
                counts[f"{name} rows"] += len(rows)
        for key in ("role", "city", "country"):
            counts[f"jobs with a {key}"] += sum(1 for job in jobs if job.get(key))
        counts["jobs with a service certificate"] += sum(1 for job in jobs if job.get("serviceCertificate"))
    return counts


def coverage(args):
    for name, count in coverage_of(_drafts_of(args)).items():
        print(f"{name}: {count}")
    return 0


# ---- the halves --------------------------------------------------------------------------------------------------------

def split(args):
    """Gives every drafted worker a half, "tune" or "held"; one already given keeps it, and a new one is "held".
    The input may also be a document review's sources file (D168): its workers are the sources' workers."""
    out = outside_repo(args.out)
    drafts = json.loads(Path(args.drafts).read_text(encoding="utf-8"))
    if isinstance(drafts, dict) and set(drafts) == {"review", "sources"} and isinstance(drafts["sources"], dict):
        drafts = {info["worker"]: None for info in drafts["sources"].values()}
    halves = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    first = not halves
    order = sorted(drafts, key=lambda w: hashlib.sha256(w.encode()).hexdigest())
    for n, worker in enumerate(order):
        if worker not in halves:
            halves[worker] = ("tune" if n % 2 == 0 else "held") if first else "held"
    out.write_text(json.dumps(dict(sorted(halves.items())), indent=1), encoding="utf-8")
    counts = Counter(halves.values())
    print(f"{counts['tune']} to tune on, {counts['held']} held out, in {out}")
    return 0


def docs_score(args):
    """DS-5 (D168): the document split measured against a reviewed sheet, by half, counts only."""
    import zipfile
    from openpyxl.utils.exceptions import InvalidFileException
    from doc_files import Refusal
    from doc_score import measure, report
    out = outside_repo(args.out) if args.out else None
    if not Path(args.split).is_file():
        sys.exit(f"No split file at {args.split}. Make one first: "
                 "cv_read.py split <review>.sources.json --out <halves.json>")
    try:
        halves = read_split(args.split)
    except (OSError, ValueError):
        sys.exit("The split file could not be read. Make it again with the split command.")
    if out:
        try:
            out.mkdir(parents=True, exist_ok=True)
        except OSError:
            sys.exit(f"{out} is not a folder ATHENA can write in.")
    try:
        text = report(measure(Path(args.workbook), halves))
    except Refusal as error:
        print(error, file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, InvalidFileException):
        print("The review workbook or its sources file could not be read.", file=sys.stderr)
        return 1
    print(text, end="")
    if out:
        stem, n = f"docs-score-{dt.date.today().isoformat()}", 1
        while True:
            target = out / (f"{stem}.txt" if n == 1 else f"{stem}-{n}.txt")
            try:
                with target.open("x", encoding="utf-8") as saved:
                    saved.write(text)
                break
            except FileExistsError:
                n += 1
    return 0


# ---- the work-ready list (D185) ----------------------------------------------------------------------------------------

def ready(args):
    """The work-ready list (D185): every worker kept, drafted or filed, checked against data/domain/ready_rules.json,
    in --out as ready-YYYY-MM-DD.xlsx, never replacing a list. A kept record wins over the worker's draft, and a worker
    docs-apply marked Left is not listed. It prints counts only. ATHENA marks nobody work-ready: a person does."""
    if not args.checked and not args.drafts:
        sys.exit("Give --checked, --drafts or both.")
    out = outside_repo(args.out)
    as_of = ready_check.day(args.as_of) if args.as_of else dt.date.today()
    if as_of is None:
        sys.exit("--as-of must be a date written YYYY-MM-DD.")
    try:
        rules = ready_check.load_rules()
    except ready_check.ReadyError as problem:
        sys.exit(str(problem))
    if str(REPO / "compiler") not in sys.path:
        sys.path.append(str(REPO / "compiler"))
    try:
        import openpyxl  # noqa: F401   (requirements.txt)
        import athena_fill
    except ImportError:
        sys.exit("The work-ready list needs openpyxl: install requirements.txt.")
    filed, left = _filed(args.documents) if args.documents else ({}, set())

    def normal(entry):   # a record's worker, held to what /ready holds a worker to, or None when it can't be read
        worker = entry.get("worker") if isinstance(entry, dict) else None
        if not isinstance(worker, str) or not ready_check.WORKER.fullmatch(worker):
            return None
        try:
            return ready_check.validate({"asOf": as_of.isoformat(), "workers": [
                {**entry, "documents": filed.get(worker, []), "overseas": args.overseas}]})[1][0]
        except ready_check.ReadyError:
            return None

    found, unread, no_cv = {}, 0, 0
    for entry in (_kept(args.checked) if args.checked else []) + (_drafted(args.drafts) if args.drafts else []):
        worker = entry.get("worker") if isinstance(entry, dict) else None
        if isinstance(worker, str) and (worker in found or worker in left):
            continue   # kept records come first, so a person's checks win over the draft; Left is not listed
        one = normal(entry)
        if one is None:
            unread += 1
        else:
            found[worker] = one
    no_entry = sum(1 for worker in found if worker not in filed) if args.documents else 0
    for worker in sorted(set(filed) - set(found) - left):   # filed, but no BF CV was kept or drafted
        one = normal({"worker": worker, "bfCv": {}})
        if one is None:
            unread += 1
        else:
            found[worker], no_cv = one, no_cv + 1
    results = [ready_check.check(found[worker], rules, as_of) for worker in sorted(found)]
    try:
        data = athena_fill.workbook(ready_check.sheets(results))
    except athena_fill.FillError as problem:
        sys.exit(f"The list could not be made: {problem}")
    try:
        out.mkdir(parents=True, exist_ok=True)
    except OSError:
        sys.exit(f"{out} is not a folder ATHENA can write in.")
    stem, n = f"ready-{as_of.isoformat()}", 1
    while True:
        target = out / (f"{stem}.xlsx" if n == 1 else f"{stem}-{n}.xlsx")
        try:
            with target.open("xb") as saved:
                saved.write(data)
            break
        except FileExistsError:
            n += 1
    needed = Counter()
    for result in results:
        needed.update(result["counts"])
    dated = Counter(item["status"] for result in results for item in result["items"])
    ready_ones = sum(1 for result in results if result["ready"])
    print(f"Workers: {len(results)} ({ready_ones} ready, {len(results) - ready_ones} not ready)")
    print(f"Needed items not OK: {needed['missing']} missing, {needed['expired']} expired, "
          f"{needed['expiring']} expiring, {needed['toCheck']} to check")
    print(f"Dated documents: {dated['expiring']} expiring within {rules['warnDays']} days, {dated['expired']} expired")
    if not args.documents:
        print("No documents.json was given, so no document counts as filed.")
    for label, count in (("Workers with no entry in documents.json", no_entry),
                         ("Workers in documents.json with no BF CV", no_cv),
                         ("Workers marked Left, not listed", len(left)),
                         ("Records that could not be read, left out", unread)):
        if count:
            print(f"{label}: {count}")
    print(f"The list: {target}")
    return 1 if unread else 0


def _kept(folder):
    """The service's kept records (DIR/checked, D153) as workers: the BF CV a person saved and the fields checked;
    None for a record that can't be read."""
    if not Path(folder).is_dir():
        sys.exit(f"{folder} is not a folder: give the service's folder of checked BF CVs.")
    entries = []
    for file in sorted(Path(folder).glob("*.json")):
        try:
            record = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            record = None
        if not isinstance(record, dict) or not isinstance(record.get("saved"), dict):
            entries.append(None)
            continue
        # "kronosChecked": the same list in a record kept before KRONOS was renamed ATHENA (D179)
        athena, kronos = record.get("athenaChecked") or [], record.get("kronosChecked") or []
        entries.append({"worker": record.get("id") or file.stem, "bfCv": record["saved"],
                        "checked": record.get("checked") or {},
                        "athenaChecked": athena + kronos if isinstance(athena, list) and isinstance(kronos, list)
                        else None})
    return entries


def _drafted(path):
    """The reader's drafts (`read`) as workers: no person checked them; ATHENA's own checks (extraction.checkedBy,
    D158) count where the rules let them."""
    try:
        drafts = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        sys.exit(f"{path} could not be read: give the drafts.json the read command wrote.")
    if not isinstance(drafts, dict):
        sys.exit(f"{path} is not a drafts file: give the drafts.json the read command wrote.")
    entries = []
    for worker, draft in sorted(drafts.items()):
        extraction = draft.get("extraction") if isinstance(draft, dict) else None
        by_athena = (extraction.get("checkedBy") if isinstance(extraction, dict) else None) or {}
        if not isinstance(draft, dict) or not isinstance(by_athena, dict):
            entries.append(None)
            continue
        entries.append({"worker": worker, "bfCv": draft.get("bfCv") or {}, "athenaChecked": list(by_athena)})
    return entries


def _filed(path):
    """({worker: [the kinds filed]}, {workers marked Left}) from the documents.json docs-apply wrote (D166)."""
    try:
        workers = json.loads(Path(path).read_text(encoding="utf-8"))["workers"]
        filed = {worker: list(dict.fromkeys(file["kind"] for file in info["files"]
                                            if file.get("kind") in ready_check.KINDS))
                 for worker, info in workers.items()}
        left = {worker for worker, info in workers.items() if info.get("left") is True}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        sys.exit(f"{path} could not be read: give the documents.json docs-apply wrote.")
    return filed, left


# ---- the report --------------------------------------------------------------------------------------------------------

def _table(sheet, title, rows, labels, key):
    sheet.append([title, "Answers", *RESULTS])
    totals = Counter()
    for label in labels:
        counts = Counter(r[4] for r in rows if key(r) == label)
        if counts:
            totals.update(counts)
            sheet.append([label, sum(counts.values()), *[counts[r] for r in RESULTS]])
    sheet.append(["All", sum(totals.values()), *[totals[r] for r in RESULTS]])
    return totals


def _shown(value):
    if isinstance(value, dict):
        return ", ".join(list(value.get("picked", [])) + ([value["other"]] if value.get("other") else []))
    return ", ".join(value) if isinstance(value, list) else "" if value is None else str(value)


def _drafts_of(args):
    """The drafts, or the half of them --split and --half ask for."""
    drafts = json.loads(Path(args.drafts).read_text(encoding="utf-8"))
    if args.half and not args.split:
        sys.exit("--half needs --split.")
    if args.split:
        halves = read_split(args.split)
        drafts = {w: d for w, d in drafts.items() if halves.get(w, "held") == args.half}
    return drafts


def score(args):
    import openpyxl   # in requirements.txt
    if not args.key and not args.checked:
        sys.exit("Give --key, --checked or both.")
    if not args.xlsx and not args.totals and not args.sure:
        sys.exit("Give --xlsx, --totals, --sure or any of them.")
    if args.sure and not args.key:
        sys.exit("--sure needs --key.")
    xlsx = outside_repo(args.xlsx) if args.xlsx else None
    drafts = _drafts_of(args)
    by_field = []
    book = openpyxl.Workbook()
    summary = book.active
    summary.title = "Summary"
    details = book.create_sheet("Details")
    details.append(["Answer key", "Worker", "Field", "Known answer", "Reader's answer", "Result"])
    printed = []
    if args.key:
        key = json.loads(Path(args.key).read_text(encoding="utf-8"))
        rows = score_rows(drafts, key)
        totals = _table(summary, "Known answers (" + Path(args.key).name + ")", rows, SCORED, lambda r: r[1])
        by_field += [(name, Counter(r[4] for r in rows if r[1] == name)) for name in SCORED]
        unreadable = sum(1 for w in key if drafts.get(w, {}).get("extraction", {}).get("unreadable"))
        summary.append(["CVs scored", sum(1 for w in key if w in drafts), "of them unreadable", unreadable])
        summary.append([])
        for w, f, e, g, r in rows:
            details.append(["known", w, f, _shown(e), _shown(g), r])
        printed.append(("known answers", totals, sum(1 for w in key if w in drafts)))
        sure_lines = sure_report(drafts, key, f" ({args.half} half)" if args.half else "") if args.sure else []
    if args.checked:
        checked = {}
        for file in sorted(Path(args.checked).glob("*.json")):
            record = json.loads(file.read_text(encoding="utf-8"))
            checked[record.get("id") or file.stem] = record
        rows = checked_rows(drafts, checked)
        totals = _table(summary, "Checked BF CVs", rows, [name for name, _ in GROUPS] + ["Other"],
                        lambda r: group_of(r[1]))
        by_field += [(name, Counter(r[4] for r in rows if group_of(r[1]) == name))
                     for name in [name for name, _ in GROUPS] + ["Other"]]
        scored = len({r[0] for r in rows})
        summary.append(["CVs scored", scored])
        summary.append(["Fields that needed no change", totals["right"] + totals["right, marked unsure"]])
        summary.append(["Wrong and marked sure", totals["WRONG, marked sure"]])
        for w, f, e, g, r in rows:
            details.append(["checked", w, f, _shown(e), _shown(g), r])
        printed.append(("checked BF CVs", totals, scored))
    summary.column_dimensions["A"].width = 30
    for letter in "BCDEFG":
        summary.column_dimensions[letter].width = 22
    for letter, width in zip("ABCDEF", (12, 14, 34, 28, 28, 24)):
        details.column_dimensions[letter].width = width
    if xlsx:
        book.save(xlsx)
    half = f" ({args.half} half)" if args.half else ""
    for name, totals, scored in printed:
        print(f"Against {name}{half}: {scored} CVs, {sum(totals.values())} answers: "
              + ", ".join(f"{totals[r]} {r}" for r in RESULTS))
    if args.totals:
        for name, counts in by_field:
            if counts:
                print(f"  {name}: {sum(counts.values())} answers: " + ", ".join(f"{counts[r]} {r}" for r in RESULTS))
    if args.sure:
        print("\n".join(sure_lines))
    if xlsx:
        print(f"Report in {xlsx}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read CVs into drafts of BlueForce's CV form, offline.")
    sub = parser.add_subparsers(dest="command", required=True)
    r = sub.add_parser("read")
    r.add_argument("source", nargs="?")
    r.add_argument("--manifest")
    r.add_argument("--out", required=True)
    r.add_argument("--cache", help="the folder of read text, when not OUT/text")
    r.add_argument("--lang", default="eng+hin")
    r.add_argument("--max-pages", type=int, default=cv_text.MAX_PAGES)
    r.add_argument("--second", choices=("auto", "on", "off"), default="auto",
                   help="RapidOCR beside Tesseract: when installed (auto), required (on) or never (off)")
    r.add_argument("--first", choices=("tesseract", "rapid"), default="tesseract",
                   help="the engine whose draft stands; the other fills what it left empty")
    apply = sub.add_parser("docs-apply", help="file reviewed sources in worker folders")
    apply.add_argument("workbook")
    apply.add_argument("--out", required=True, help="worker output directory")
    apply.add_argument("--left", help="JSON list of worker keys marked Left")
    apply.add_argument("--accept-high", action="store_true", help="also accept untouched High rows")
    plan = sub.add_parser("docs-plan", help="write a document review workbook from all manifest pages")
    plan.add_argument("--manifest", required=True)
    plan.add_argument("--out", required=True)
    plan.add_argument("--cache", required=True)
    plan.add_argument("--names", help="optional JSON object mapping worker keys to display names")
    plan.add_argument("--kinds", help="optional JSON object mapping manifest paths to the kind BlueForce recorded")
    plan.add_argument("--lang", default="eng+hin")
    measure = sub.add_parser("docs-score", help="how right the document split was, against a reviewed sheet (D168)")
    measure.add_argument("workbook")
    measure.add_argument("--split", required=True, help="the halves file the split command wrote")
    measure.add_argument("--out", help="a folder outside the repo for docs-score-YYYY-MM-DD.txt")
    s = sub.add_parser("score")
    s.add_argument("drafts")
    s.add_argument("--key")
    s.add_argument("--checked")
    s.add_argument("--split")
    s.add_argument("--half", choices=("tune", "held"))
    s.add_argument("--xlsx")
    s.add_argument("--totals", action="store_true", help="print the counts for each field")
    s.add_argument("--sure", action="store_true",
                   help="print, with --key, how many answers the reader marked sure, right and wrong, and on what proof")
    c = sub.add_parser("coverage")
    c.add_argument("drafts")
    c.add_argument("--split")
    c.add_argument("--half", choices=("tune", "held"))
    h = sub.add_parser("split")
    h.add_argument("drafts")
    h.add_argument("--out", required=True)
    g = sub.add_parser("gate", help="which field kinds ATHENA may check by itself (D158), counts only")
    g.add_argument("drafts")
    g.add_argument("--key", required=True)
    g.add_argument("--split", required=True)
    w = sub.add_parser("ready", help="the work-ready list, ready-YYYY-MM-DD.xlsx (D185); counts only")
    w.add_argument("--checked", help="the service's folder of checked BF CVs (DIR/checked)")
    w.add_argument("--drafts", help="the drafts.json the read command wrote")
    w.add_argument("--documents", help="the documents.json docs-apply wrote: what each worker has filed")
    w.add_argument("--overseas", action="store_true", help="every worker's job is overseas, so a passport is needed")
    w.add_argument("--as-of", help="the day of the check, YYYY-MM-DD (default: today)")
    w.add_argument("--out", required=True, help="a folder outside the repo for the list")
    args = parser.parse_args(argv)
    if args.command == "docs-apply":
        from doc_files import apply_review
        return apply_review(Path(args.workbook), Path(args.out), args.accept_high, args.left)
    if args.command == "docs-plan":
        from doc_review import write_review
        out, cache = outside_repo(args.out), outside_repo(args.cache)
        exe, lang, _ = engines(args.lang, "off")
        names = json.loads(Path(args.names).read_text(encoding="utf-8")) if args.names else {}
        if not isinstance(names, dict):
            parser.error("--names must contain a JSON object mapping worker keys to names")
        kinds = json.loads(Path(args.kinds).read_text(encoding="utf-8")) if args.kinds else {}
        if not isinstance(kinds, dict) or not all(isinstance(v, str) for v in kinds.values()):
            parser.error("--kinds must contain a JSON object mapping file paths to kinds")
        return write_review(manifest_of(args), names, manifest_paths, cached_text, exe, lang, out, cache, kinds)
    if args.command == "docs-score":
        return docs_score(args)
    return {"read": read, "score": score, "split": split, "coverage": coverage, "gate": gate,
            "ready": ready}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
