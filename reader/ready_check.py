"""The work-ready check (D185; Boss, 15 Dec 2026): what a worker still lacks before a person clicks "Mark work-ready".

One worker in, a checklist out. The request says which documents are filed (DS-4's kinds) and carries the worker's BF
CV with the checks made on it: a person's (`checked`, as /checked takes them) and ATHENA's own (`athenaChecked`).
Nothing is read from a disk. Each item gets the first of these that applies:

1. missing: never filed (for a WPQ, a trade test or an IBR: none with a number on the BF CV);
2. expired: its expiry date is before the day of the check;
3. expiring: it expires within the rules' warnDays of that day (30, Boss's choice);
4. to-check: a date it needs is not on the BF CV or can't be read, or nobody checked its data;
5. ok.

The rules (data/domain/ready_rules.json) say what a worker needs: everyone's items, a trade's (its words found in the
worker's trade, letters only and case ignored, so "welder" is in "Pipewelder": the more cautious reading) and a passport
when the job is overseas. A worker is ready when every needed item is
ok. An item no rule needs is listed only when it is there, and never stops a worker being ready. Of several WPQs (trade
tests, IBRs) the best decides: ok before to-check before expiring before expired, then the one that runs longest. A
person's check counts for every item; ATHENA's own only for the Aadhaar last 4 (D158).

ATHENA never marks a worker work-ready and never stops a person doing it: it only shows what is left. No identity
number is in the answer, not even its last 4. Standard library only; `sheets` gives the Excel list's spec for
athena_fill.workbook.
"""
import datetime as dt
import json
import re
from pathlib import Path

RULES = Path(__file__).resolve().parents[1] / "data" / "domain" / "ready_rules.json"
VERSION = 1
MAX_WORKERS, MAX_DOCUMENTS, MAX_CHECKED, MAX_ATHENA = 5000, 200, 500, 200
# DS-4's kinds as BlueForce shows them (reader/doc_files.py KINDS; a test keeps the two the same)
KINDS = ("CV", "Aadhaar", "PAN", "Passport", "Driving licence", "Voter / ration card", "Certificate", "Bank", "ESIC",
         "UAN / PF", "Photo", "Welding photo", "Other")
ITEMS = ("CV", "Aadhaar", "Bank", "Photo", "Passport", "PAN", "WPQ", "Trade test", "IBR")   # in a checklist's order
FILED = {"CV": "CV", "Aadhaar": "Aadhaar", "Bank": "bank details", "Photo": "photo", "Passport": "passport",
         "PAN": "PAN"}                                                     # an item found among the filed documents
LISTED = {"WPQ": ("wpqs", "WPQ"), "Trade test": ("tradeTests", "trade test"), "IBR": ("ibrs", "IBR")}   # on the BF CV
COUNTS = {"ok": "ok", "missing": "missing", "expired": "expired", "expiring": "expiring", "to-check": "toCheck"}
SHOWN = {"ok": "OK", "missing": "Missing", "expired": "Expired", "expiring": "Expiring", "to-check": "To check"}
RANK = {"ok": 0, "to-check": 1, "expiring": 2, "expired": 3}   # the best of several entries decides
FOREVER = 10 ** 6   # the days an entry with no expiry date runs, when entries are compared
WORKER = re.compile(r"[A-Za-z0-9_-]{1,64}")
ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
TRADE = re.compile(r"[A-Za-z]+(?: [A-Za-z]+)*")


class ReadyError(ValueError):
    """A request or a rules file the check can't use, said in plain words."""


def load_rules(path=RULES):
    """The rules file, checked: version 1, warnDays from 1 to 365, and lists of known items without repeats."""
    path = Path(path)
    try:
        rules = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ReadyError(f"The work-ready rules can't be read ({path.name}).") from None
    if not isinstance(rules, dict):
        raise ReadyError("The work-ready rules must be one JSON object.")
    unknown = set(rules) - {"version", "about", "warnDays", "everyone", "trades", "overseas"}
    if unknown:
        raise ReadyError("The work-ready rules have an entry ATHENA does not know: " + ", ".join(sorted(unknown)) + ".")
    if not _whole(rules.get("version")) or rules["version"] != VERSION:
        raise ReadyError(f'The work-ready rules must say "version": {VERSION}.')
    warn = rules.get("warnDays")
    if not _whole(warn) or not 1 <= warn <= 365:
        raise ReadyError("warnDays must be a whole number of days from 1 to 365.")
    if not isinstance(rules.get("about", ""), str):
        raise ReadyError("about must be text.")
    trades = rules.get("trades", {})
    if not isinstance(trades, dict):
        raise ReadyError("trades must be an object: a trade's words and the items that trade needs.")
    seen = set()
    for words in trades:
        if not TRADE.fullmatch(words) or len(words) > 40 or words.casefold() in seen:
            raise ReadyError("A trade in the rules is words of letters, at most 40 characters, named once.")
        seen.add(words.casefold())
    return {"version": VERSION, "warnDays": warn, "everyone": _items(rules.get("everyone"), "everyone"),
            "trades": {words: _items(items, f"The trade {words}") for words, items in trades.items()},
            "overseas": _items(rules.get("overseas", []), "overseas")}


def validate(body, today=None):
    """(the day of the check, the workers) from a request's body, or ReadyError in plain words. Without asOf the day
    is today on this PC."""
    if not isinstance(body, dict):
        raise ReadyError("The request must be an object with a list of workers.")
    if body.get("asOf") is None:
        as_of = today or dt.date.today()
    else:
        as_of = day(body["asOf"])
        if as_of is None:
            raise ReadyError("asOf must be a date written YYYY-MM-DD.")
    workers = body.get("workers")
    if not isinstance(workers, list) or not 1 <= len(workers) <= MAX_WORKERS:
        raise ReadyError(f"workers must be a list of 1 to {MAX_WORKERS} workers.")
    return as_of, [_worker(number, one) for number, one in enumerate(workers, start=1)]


def check(worker, rules, as_of):
    """The checklist of one worker (as validate gives it) on the day as_of."""
    cv = worker.get("bfCv") if isinstance(worker.get("bfCv"), dict) else {}
    filed = {kind for kind in worker.get("documents") or () if isinstance(kind, str)}
    checked = worker.get("checked") if isinstance(worker.get("checked"), dict) else {}
    people = {path for path, entry in checked.items() if _by_person(entry)}
    athena = {path for path in worker.get("athenaChecked") or () if isinstance(path, str)}
    trade = _text(worker.get("trade")) or _text(cv.get("trade"))
    overseas = worker.get("overseas") is True
    wanted = _needs(rules, trade, overseas)
    ids = _ids(cv)
    items = []
    for name in ITEMS:
        judged = _judge(name, cv, ids, filed, people, athena, rules["warnDays"], as_of)
        if judged is None and name not in wanted:
            continue
        items.append({"item": name, "required": name in wanted, **(judged or _missing(name))})
    needed = [item for item in items if item["required"]]
    personal = cv.get("personal") if isinstance(cv.get("personal"), dict) else {}
    name = " ".join(part for part in (_text(personal.get("firstName")), _text(personal.get("lastName"))) if part)
    return {"worker": worker.get("worker"), "name": name, "trade": trade, "overseas": overseas,
            "ready": all(item["status"] == "ok" for item in needed),
            "counts": {key: sum(item["status"] == status for item in needed) for status, key in COUNTS.items()},
            "items": items}


def sheets(results):
    """The Excel list's spec for athena_fill.workbook: the ready list in the given order, every expiry date (soonest
    first) and the workers by trade. Names and BF IDs, never an identity number."""
    ready_rows, dated, trades = [], [], {}
    for result in results:
        needed = [item for item in result["items"] if item["required"]]
        ready_rows.append([result["worker"], result["name"], result["trade"], "Yes" if result["ready"] else "No"]
                          + [", ".join(item["item"] for item in needed if item["status"] == status)
                             for status in ("missing", "expired", "expiring", "to-check")])
        for item in result["items"]:
            if item["date"]:
                label = f"{item['item']} {item['detail']}" if item["detail"] else item["item"]
                dated.append([result["worker"], result["name"], label, "Yes" if item["required"] else "No",
                              {"date": item["date"]}, item["days"], SHOWN[item["status"]]])
        row = trades.setdefault(result["trade"].casefold(), [result["trade"] or "No trade", 0, 0, 0])
        row[1] += 1
        row[2 if result["ready"] else 3] += 1
    dated.sort(key=lambda row: row[4]["date"])
    by_trade = sorted((row for key, row in trades.items() if key), key=lambda row: row[0].casefold())
    ready = sum(1 for result in results if result["ready"])
    by_trade += ([trades[""]] if "" in trades else []) + [["All workers", len(results), ready, len(results) - ready]]
    return {"sheets": [
        {"name": "Ready list", "columns": ["BF ID", "Name", "Trade", "Ready", "Missing", "Expired", "Expiring",
                                           "To check"], "rows": ready_rows},
        {"name": "Expiry dates", "columns": ["BF ID", "Name", "Document", "Needed", "Expires", "Days left", "Status"],
         "rows": dated},
        {"name": "Summary", "columns": ["Trade", "Workers", "Ready", "Not ready"], "rows": by_trade}]}


def _worker(number, one):
    """One worker of a request, checked, with its optional parts filled in."""
    if not isinstance(one, dict):
        raise ReadyError(f"Worker {number}: each worker must be an object.")
    if not isinstance(one.get("worker"), str) or not WORKER.fullmatch(one["worker"]):
        raise ReadyError(f"Worker {number}: worker must be the BF ID: letters, digits, - and _, at most 64.")
    if not isinstance(one.get("bfCv"), dict):
        raise ReadyError(f"Worker {number}: bfCv must be an object, the worker's saved or draft BF CV.")
    documents = one.get("documents")
    if not isinstance(documents, list) or len(documents) > MAX_DOCUMENTS:
        raise ReadyError(f"Worker {number}: documents must be a list of at most {MAX_DOCUMENTS} filed kinds.")
    if any(kind not in KINDS for kind in documents):
        raise ReadyError(f"Worker {number}: each document is one of the filed kinds: {', '.join(KINDS)}.")
    checked = one.get("checked", {})
    try:
        _marks(checked)
    except ReadyError as problem:
        raise ReadyError(f"Worker {number}: {problem}") from None
    athena = one.get("athenaChecked", [])
    if (not isinstance(athena, list) or len(athena) > MAX_ATHENA
            or any(not isinstance(path, str) or len(path) > 120 for path in athena)):
        raise ReadyError(f"Worker {number}: athenaChecked must be a list of at most {MAX_ATHENA} field paths, "
                         "each text of at most 120 characters.")
    if not isinstance(one.get("overseas", False), bool):
        raise ReadyError(f"Worker {number}: overseas must be true or false.")
    trade = one.get("trade")
    if trade is not None and (not isinstance(trade, str) or len(trade) > 60):
        raise ReadyError(f"Worker {number}: trade must be text of at most 60 characters.")
    return {"worker": one["worker"], "bfCv": one["bfCv"], "documents": list(documents), "checked": checked,
            "athenaChecked": list(athena), "overseas": one.get("overseas", False), "trade": trade}


def _marks(checked):
    """A person's checks, held to the rules /checked holds them to (cv_service._validate_checked)."""
    if not isinstance(checked, dict) or len(checked) > MAX_CHECKED:
        raise ReadyError(f"checked must be an object with at most {MAX_CHECKED} entries.")
    for path, entry in checked.items():
        if not isinstance(path, str) or len(path) > 120:
            raise ReadyError("A checked field path must be text of at most 120 characters.")
        if not isinstance(entry, dict) or entry.keys() != {"by", "at", "changed"}:
            raise ReadyError("Each checked entry must contain exactly by, at and changed.")
        reviewer = entry["by"]
        if not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer) > 80:
            raise ReadyError("The reviewer must be nonempty text of at most 80 characters.")
        if _athena(reviewer):
            raise ReadyError("ATHENA checks must be listed separately in athenaChecked.")
        if not isinstance(entry["at"], str) or not isinstance(entry["changed"], bool):
            raise ReadyError("A checked entry requires text for at and a boolean for changed.")


def _judge(name, cv, ids, filed, people, athena, warn, as_of):
    """An item's status, words and date, or None when it is not there."""
    if name in LISTED:
        return _listed(name, cv, people, warn, as_of)
    if name not in filed:
        return None
    if name == "CV":
        if people:
            return _said("ok", "Filed, and a person checked the BF CV.", "person")
        return _said("to-check", "Filed; nobody has checked the BF CV yet.")
    if name in ("Aadhaar", "PAN"):
        path = f"ids.{name}.last4"
        if not _text(ids.get(name, {}).get("last4")):
            return _said("to-check", "Filed; its last 4 digits are not on the BF CV.")
        if path in people:
            return _said("ok", "Filed, and a person checked its last 4 digits.", "person")
        if name == "Aadhaar" and path in athena:   # D158: ATHENA's own check counts here and nowhere else
            return _said("ok", "Filed, and ATHENA checked its last 4 digits.", "ATHENA")
        return _said("to-check", "Filed; nobody has checked its last 4 digits yet.")
    if name == "Passport":
        by = "person" if "ids.Passport.expiryDate" in people else None
        return _dated(ids.get("Passport", {}).get("expiryDate"), by, warn, as_of, needs_date=True)
    return _said("ok", "Filed.")   # bank details and a photo: filed is enough


def _listed(name, cv, people, warn, as_of):
    """The best of the BF CV's WPQs (trade tests, IBRs) that have a number, or None when there is none."""
    key = LISTED[name][0]
    entries = cv.get(key) if isinstance(cv.get(key), list) else []
    judged = []
    for number, entry in enumerate(entries):
        if isinstance(entry, dict) and _text(entry.get("number")):
            by = "person" if f"{key}.{number}.number" in people else None
            judged.append(_dated(entry.get("expiryDate"), by, warn, as_of, needs_date=False,
                                 detail=_detail(name, entry)))
    if not judged:
        return None
    return min(judged, key=lambda one: (RANK[one["status"]], -(FOREVER if one["days"] is None else one["days"])))


def _dated(raw, by, warn, as_of, needs_date, detail=None):
    """An item judged by its expiry date as the BF CV holds it, and by who checked it (a person, or nobody)."""
    later = "" if by else " Not checked yet."
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        if needs_date:
            return _said("to-check", "Filed; its expiry date is not on the BF CV." + later, by, detail=detail)
        return _said("ok" if by else "to-check", "No expiry date on the BF CV." + later, by, detail=detail)
    when = day(raw.strip() if isinstance(raw, str) else raw)
    if when is None:
        return _said("to-check", "Its expiry date on the BF CV can't be read." + later, by, detail=detail)
    days = (when - as_of).days
    if days < 0:
        status, why = "expired", f"Expired on {when.isoformat()}, {_days(-days)} ago."
    elif days == 0:
        status, why = "expiring", "Expires today."
    elif days <= warn:
        status, why = "expiring", f"Expires on {when.isoformat()}, in {_days(days)}."
    else:
        status, why = ("ok" if by else "to-check"), f"Valid until {when.isoformat()}."
    return _said(status, why + later, by, when.isoformat(), days, detail)


def _missing(name):
    if name in LISTED:
        return _said("missing", f"No {LISTED[name][1]} on the BF CV.")
    return _said("missing", f"No {FILED[name]} filed.")


def _said(status, why, by=None, date=None, days=None, detail=None):
    return {"status": status, "why": why, "checkedBy": by, "date": date, "days": days, "detail": detail}


def _needs(rules, trade, overseas):
    """The items a worker needs: everyone's, those of each trade whose words are in the worker's trade (letters only,
    case ignored, so "welder" is in "Pipewelder" and "TIG Welder"), and the overseas ones."""
    wanted = set(rules["everyone"])
    letters = _letters(trade)
    for words, items in rules["trades"].items():
        if _letters(words) in letters:
            wanted.update(items)
    if overseas:
        wanted.update(rules["overseas"])
    return wanted


def _detail(name, entry):
    """What tells one entry from another, never its number: a WPQ's process and position, a trade test's trade."""
    if name == "WPQ":
        details = entry.get("details") if isinstance(entry.get("details"), dict) else {}
        return " ".join(part for part in (_text(details.get("process")), _text(details.get("position"))) if part) or None
    if name == "Trade test":
        return _text(entry.get("trade")) or None
    return None


def _ids(cv):
    """The BF CV's identity entries by type, the first of each."""
    found = {}
    for entry in cv.get("ids") if isinstance(cv.get("ids"), list) else []:
        if isinstance(entry, dict) and isinstance(entry.get("type"), str):
            found.setdefault(entry["type"], entry)
    return found


def _items(value, where):
    if not isinstance(value, list) or any(item not in ITEMS for item in value):
        raise ReadyError(f"{where} must be a list of items, each one of: {', '.join(ITEMS)}.")
    if len(set(value)) != len(value):
        raise ReadyError(f"{where} names an item twice.")
    return list(value)


def day(value):
    """The date of text written YYYY-MM-DD (from 1900 on, as Excel holds dates), or None."""
    if not isinstance(value, str) or not ISO.fullmatch(value):
        return None
    try:
        when = dt.date.fromisoformat(value)
    except ValueError:
        return None
    return when if when.year >= 1900 else None


def _days(count):
    return "1 day" if count == 1 else f"{count} days"


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def _letters(text):
    return re.sub(r"[^a-z]", "", text.casefold())


def _whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _athena(reviewer):
    return re.match(r"^[\W_]*(athena|kronos)", reviewer, re.IGNORECASE) is not None


def _by_person(entry):
    """A check a person made: an entry of `checked` whose reviewer is named, and is not ATHENA."""
    return isinstance(entry, dict) and bool(_text(entry.get("by"))) and not _athena(entry["by"])
