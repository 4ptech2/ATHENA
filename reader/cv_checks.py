"""Which fields ATHENA may mark as checked by itself (D158; Boss, 11 Dec 2026: "ATHENA checks by itself").

Nobody was checking the CVs, so a field ATHENA is sure of on strong proof is marked "checked by ATHENA" and a person
looks only at the rest. A field is checked by ATHENA only when all three hold:

1. its kind is one `cv_read.py gate` has cleared (AUTO_KINDS): at least MIN_SURE answers marked sure on strong proof on
   each half of the known answers, and none of them wrong;
2. the reader is "high" on it because of strong proof (`extraction.proof`: two documents agree, a check digit passes, or
   the passport's lines pass), never because one document labels it;
3. the master list does not contradict it. The caller says what the master list holds for this worker (`known`); a value
   that differs means a person looks. Asked nothing, ATHENA checks nothing.

A person still marks the CV work-ready. ATHENA's checks are not a person's: they are never sent to `/checked` and never
used as answers to score or train on. No value is kept here: the result names a path, a proof and whether the master
list agreed.
"""
import re

import cv_fields

BY = "ATHENA"
MIN_SURE = 3   # strong-proof sure answers a kind needs on each half before it may be checked by itself

# the scored kind -> the path of its field in a BF CV
PATHS = {"dateOfBirth": "personal.dateOfBirth", "aadhaarLast4": "ids.Aadhaar.last4",
         "passportLast4": "ids.Passport.last4"}
# What `cv_read.py gate` cleared on 11 Dec 2026. Run it again after any change to the reader's rules: it exits 1 when a
# kind named here no longer qualifies. A kind joins only when it qualifies on both halves.
AUTO_KINDS = ("dateOfBirth", "aadhaarLast4")


def _value_of(cv, kind):
    if kind == "dateOfBirth":
        return str((cv.get("personal") or {}).get("dateOfBirth") or "").strip()
    found = next((i for i in cv.get("ids") or [] if i.get("type") == ("Aadhaar" if kind == "aadhaarLast4" else "Passport")), {})
    return str(found.get("last4") or "").strip()


def _same(kind, master, value):
    """The master list's value and the reader's, as the same value: a date as ISO text, an ID by its last 4 characters."""
    if kind == "dateOfBirth":
        return bool(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", master)) and master == value
    compact = master.replace(" ", "").replace("-", "").upper()
    pattern = r"(?:[X*]{4}|[X*]{8})?[0-9]{4}" if kind == "aadhaarLast4" else r"[X*]*[A-Z0-9]{4}"
    return bool(re.fullmatch(pattern, compact)) and compact[-4:] == value.upper()


def athena_checks(draft, known=None):
    """{path: {"by": "ATHENA", "proof": ..., "master": "agrees" or "silent"}} for the fields ATHENA may mark checked.

    `known` is what the master list holds for this worker, as {"dateOfBirth": "1991-03-05", "aadhaarLast4": "0124"};
    {} says it holds none of these. None means nobody said, and nothing is checked."""
    if known is None:
        return {}
    extraction, cv = draft.get("extraction") or {}, draft.get("bfCv") or {}
    checked = {}
    for kind in AUTO_KINDS:
        path = PATHS[kind]
        value = _value_of(cv, kind)
        proof = cv_fields.valid_proof(path, (extraction.get("proof") or {}).get(path))
        if not value or not proof or (extraction.get("fields") or {}).get(path) != "high":
            continue
        master = str(known.get(kind) or "").strip()
        if master and not _same(kind, master, value):
            continue   # the master list says otherwise: a person looks
        checked[path] = {"by": BY, "proof": proof, "master": "agrees" if master else "silent"}
    return checked
