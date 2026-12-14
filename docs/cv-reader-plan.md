# The CV reader (D149)

Boss, 7 Dec 2026: ATHENA learns BlueForce's "Digitize CV" step. Today a person looks at a worker's CV and types it into
BlueForce's standard CV form (the BF CV). The reader does the first pass: it fills in the form and says how sure it is
of each field, and a person checks it.

## What it is, and what it is not

- **It reads; it is not trained.** A few dozen CVs can measure a reader but cannot teach one. The text comes from the
  PDF itself, or from Tesseract (an open OCR model, Apache 2.0) for scans and photos. Plain written rules then find the
  fields.
- **Printed text only.** Handwriting, blurred photos and unusual layouts come out empty or unsure. The reader says so
  instead of guessing.
- **Offline.** No cloud OCR and no AI chat ever sees a CV.

## Rules for the data (non-negotiable)

- Real CVs, their text, drafts and scores stay on Boss's PC, outside this repo. `cv_read.py` refuses to write inside it.
- No CV, page text or single answer goes into an AI chat. Claude sees only totals (how many fields right, wrong or
  missing), and fixes the rules from those.
- Aadhaar, PAN, passport and long account numbers are masked to the last four characters as soon as the text is read,
  before anything is written to disk. This works on what was read: a number the OCR garbled (a letter among the digits,
  or split over two lines) can slip through, so the text folder is personal data all the same.
- Tests, examples and documents in this repo use invented CVs only.
- Nothing is trained (D124's rule stands except for running the OCR model, D149).

## Parts

| File | What it does |
| --- | --- |
| `reader/cv_text.py` | A PDF, photo, Word or text file to page text with a reading confidence; masks identity numbers |
| `reader/cv_fields.py` | Text to a BF CV draft (the shape of BlueForce's `domain/bfCv.ts`), with `high`, `low` or `missing` per field, as `domain/aiExtraction.ts` |
| `reader/cv_read.py` | `read` makes drafts for a list of CVs; `score` compares drafts with known answers and writes an Excel report |
| `reader/ocr_rapid.py` | The optional second engine, RapidOCR (D151): `read --second auto/on/off` |

## Running it

Python 3.11, `python -m pip install --require-hashes -r requirements.txt -r requirements-reader.txt`, and Tesseract 5
with the English and Hindi language files. Optional, the second engine: `python -m pip install --require-hashes
--no-deps -r requirements-reader-ocr2.txt` (93.5 MB; `read` uses it when installed).

```
python reader/cv_read.py read --manifest cvs.json --out <folder outside the repo>
python reader/cv_read.py score <folder>/drafts.json --key answers.json --xlsx <folder>/scores.xlsx
```

`cvs.json` is `{"<worker>": ["<file>", ...]}`; `answers.json` is `{"<worker>": {"name": "...", "dateOfBirth":
"YYYY-MM-DD", "mobile": "...", "trade": "...", "processes": [...], "aadhaarLast4": "...", "passportLast4": "..."}}`,
leaving out what is not known.

## How it is judged

Each field is counted as right, right but marked unsure, wrong but marked unsure, **wrong and marked sure** (the one
that matters most: a checker may not look), or missing. A change to the rules is kept only when wrong-and-sure does not
rise.

## First results (7 Dec 2026, totals only)

40 workers' CVs, 38 of them scans or phone photos, against the answers the master list knows (219): 113 right, 49
wrong (23 of them marked sure), 57 not found. Name 17 of 40, birth date 18 of 30, mobile 26 of 40, trade 35 of 40,
passport ending 7 of 8, Aadhaar ending 3 of 28 (it is mostly on the ID card, not in the CV), processes 7 of 33 exactly
(20 CVs list more than the master list, which is no perfect answer key).

## Next (D150, Boss's answers of 7 Dec 2026)

In this order; each phase is its own change.

1. **Checked answers.** What Boss saves on BlueForce's Digitize page, with BlueForce's per-field `CheckedFields`, is
   exported outside the repo and becomes the answer key: half to tune on, half held out (as `data/eval`). `score`
   reads it and reports wrong-and-sure and the fields that needed no change. **Done (7 Dec 2026):** `cv_read.py split`
   gives each worker a half once and for all (new workers are held out), and `score --checked DIR --split ... --half`
   scores every field of the saved BF CVs, grouped as name, birth date and gender, address, mobile, trade, ID proof,
   skills, jobs and certificates (nationality is not scored: the form starts with it). The flags' per-field choices
   join in phase 3. Against the master list: tune half 54 of 109 right (10 wrong and sure), held half 59 of 110 (13).
2. **A more accurate reader.** Pages turned upright (Tesseract's orientation check), small photos enlarged, adaptive
   thresholding tried, the language chosen per page; a second open engine (RapidOCR: PaddleOCR's models through ONNX
   Runtime, Apache 2.0 and MIT, pinned, offline); word positions kept, so a label finds its value on the same row or
   below; each page typed (CV, Aadhaar, PAN, passport, certificate, bank, other); readers for the standard documents
   (passport machine-readable lines with their check digits, the Aadhaar card with the Verhoeff checksum before
   masking, PAN, WPQ, IBR and trade-test certificates); "sure" only when two documents agree or a checksum passes;
   processes, positions and materials from the glossary's words. **Done without a download (7 Dec 2026):** pages
   turned upright (orientation check; a JPEG photo is drawn through pypdfium2, so it can be turned and enlarged with no
   other library), small photos enlarged to 2,400 pixels, English alone on a Latin page, adaptive thresholding when a
   reading is poor; a box for every scanned line (`beside`: a birth date on the label's row or just below); page kinds;
   facts read before masking (Aadhaar's Verhoeff check, the passport's machine-readable lines and their check digits,
   PAN's format; only last fours, dates, sex and names are kept); the Aadhaar card's name, birth date and gender;
   certificates (WPQ, IBR, trade test: number and dates, always "look at it"); the worker's other documents read
   beside the CV (`{"cv": [...], "other": [...]}` manifests), for identity fields only; name, birth date, gender and
   ID numbers are "sure" only when two documents agree or a check digit passes. Against the master list: tune half 54
   to 65 of 109 right, wrong and sure 10 to 3, not found 30 to 17; held half 59 to 68 of 110, wrong and sure 13 to 7,
   not found 27 to 14 (Aadhaar ending 3 to 16 of 28). A twelve-digit run in any spacing that passes the Verhoeff check
   is masked too. **RapidOCR, done (7 Dec 2026, D151):** after Boss's yes, 14 wheels pinned in
   `requirements-reader-ocr2.txt`; `reader/ocr_rapid.py` reads the same upright pictures; Tesseract's draft stands and
   RapidOCR's fills only what it left empty, never as sure (`cv_fields.combine`); a check digit either engine read
   counts for both. On this PC ONNX Runtime needs a newer C++ runtime than Windows has, so the newer msvcp140.dll inside
   the pinned wheels is loaded first (tried in a separate process before, since a wrong runtime crashes). Against the
   master list: tune half 65 to 70 of 109 right, wrong and sure 3 to 3, not found 17 to 11; held half 68 to 71 of 110,
   7 to 7, 14 to 11 (Aadhaar ending 16 to 22 of 28). RapidOCR first was worse (wrong and sure 10 and 16). About 7
   seconds a page. **Waiting:** the processes rule (the master list is no answer key for it; Boss's checked CVs will be).
3. **BlueForce's own flags.** Server Test's Digitize page shows the reader's doubts on each field, with BlueForce's
   amber "AI not sure / Looks right" and red "Not found" (`aiFlags.tsx`, decision 403), and drafts fill ID proof and
   certificates too. **Done (7 Dec 2026)** in Server Test's patches (the BlueForce repo is unchanged): the saved record
   keeps the reader's confidences and the checker's "Looks right" and edits (BlueForce's `CheckedFields`).
4. **A master-list checker** for the onboarding team: a proven recipe that marks, in the workbook, the rows the import
   would refuse. **Done (8 Dec 2026, D152):** `data/verified/c185` writes a "To fix" column (refusals and rows typed
   twice) and changes nothing else; the glossary holds the trades and BlueForce's words. On Boss's PC, totals only: 81
   rows noted in 14 seconds, the same 37 refusal reasons as the converter and one more (a date typed with two dots).
5. **A reading service** (`reader/cv_service.py`): `POST /read` gives `{bfCv, extraction}` in BlueForce's
   `AiExtraction` shape, `POST /checked` keeps a checked answer. First for Server Test on Boss's PC; then on BlueForce's
   server PC once its Windows is upgraded, with a hand-over note for BlueForce's developer. **Done (8 Dec 2026, D153):**
   the service listens on 127.0.0.1 only and reads files under its `--root` folders or sent as base64; the BF taskbar
   app starts it with Server Test, whose Digitize page reads the worker's folder through it when the page opens (35 of
   35 pages, the same flags as the batch, 0 errors) and sends the checked CV on "Mark work-ready". The hand-over note is
   `docs/cv-reader-service.md`.

## Reading more from each CV (8 Dec 2026, D155)

Server Test's profiles were empty under Experience and Certification: a profile holds only the master list's facts until
someone marks the worker work-ready, and the reader's drafts were used only on Digitize. The profile now shows them,
marked as not checked, and the rules read more: jobs inside a work-experience section need no company word and give the
city and role; "since", "onwards" and "From / To" lines are read; a service letter that names the company marks the job;
schooling is read; certificates written in the CV are read; a worker with documents and no CV gets a draft of identity
documents and certificates only; a certificate no longer gets a default welding mode, progression or plate or pipe.

Totals on the same 40 CVs, before and after: workers with experience 26 to 27, job rows 84 to 104, jobs with a city 0 to
24, with a role 76 to 87, with a service letter 0 to 11, workers with schooling 0 to 14, WPQ rows 25 to 25. Against the
master list, wrong and sure stayed at 3 (tune) and 7 (held). `cv_read.py coverage` prints these counts, and `score
--totals` the count for each field; the score now includes years of experience and IBR.

A CV that says only "5 years at ..." with no dates still gives no job: BlueForce needs a start date. Training waits for
March 2027 and a few hundred checked CVs; each "Mark work-ready" adds one.

## Which "sure" answers rest on proof (11 Dec 2026)

Boss (11 Dec 2026): nobody is checking the CVs (no checked answer since 7 Dec), so ATHENA should mark a field as checked
by itself when its proof is strong, and a person should look only at the doubtful ones. Step one is to measure what
"sure" is worth, field by field, which the existing score could not say: it counted wrong-and-sure, not what made the
reader sure.

Each draft's `extraction` now has `proof`: for a field the reader marked "high" because **two of the worker's documents
agree** (`documents-agree`), **a check digit passes** (`check-digit`, an Aadhaar number's Verhoeff digit) or **the
passport's machine-readable lines pass their own check digits** (`passport-lines`), the kind of proof, by field path.
Only `cv_fields.cross_check` finds any of them. A value that one document merely labels and the OCR read well (mobile,
trade, processes, address, skills) is still "high" but has no proof: the report calls it `label only`. A second OCR
engine never adds proof (`combine`). It is an extra key beside `fields`; BlueForce's flags read `fields` only and are
unchanged.

"Two documents agree" is meant strictly (D159, found in a review and reproduced on invented data): a name field has the
proof only when each of its words is in a document name that agrees with the written name (the match itself is as
permissive as before, so the "sure" totals did not change); a PAN needs two different documents (every page carries its
file's `document` number: a number repeated on one page or across the pages of one file counts once); and when the
worker's checked passports disagree, the passport's proof is dropped for that field: a different birth date means the CV's
own date is checked against the cards as usual, a different number or expiry date means "look at it". Rebuilt from the
cached text again, the 40 CVs' totals and sure report are identical to the table below.

`python reader/cv_read.py score <drafts> --key <answers> --split <halves> --half tune|held --sure` prints, counts only,
for each field the reader can mark sure: how many answers were sure, how many of them right and wrong against the
known answers, and the same for each kind of proof. Today's drafts rebuilt from the cached text (no OCR run; the totals
line is the same as before the change: wrong and sure 3 tune, 7 held):

| Basis of "sure" | Tune: sure / wrong | Held: sure / wrong | Fields |
| --- | --- | --- | --- |
| check digit | 12 / 0 | 10 / 0 | Aadhaar last 4 |
| passport lines | 3 / 0 | 4 / 0 | birth date (2 and 2), passport last 4 (1 and 2) |
| documents agree | 7 / 1 | 6 / 1 | birth date (3 and 2), **name (4 and 4, 1 wrong each)** |
| label only | 18 / 2 | 32 / 6 | mobile, trade, processes |

What it shows: every wrong-and-sure answer on strong proof is a **name**. In both cases the documents agreed on a name
that is a word longer or shorter than the master list's (`same_person` accepts the shorter name inside the longer). All the
others (2 tune, 6 held) rest on a label alone. Birth date, Aadhaar last 4 and passport last 4 have **no wrong-and-sure
answer on either half**. Gender and PAN are not in the known answers, so nothing here measures them.

How far to trust that: 20 CVs a half, and 4 to 12 sure answers for each field on strong proof. Zero wrong in a dozen is
encouraging, not proof; the real argument for a check digit is that it is arithmetic. Also, the known answers **are** the
master list, so "the master list does not contradict it" cannot be tested against them: it would remove every wrong
answer by definition. The measure here is therefore the proof alone, which is the stricter test.

## Checked by ATHENA (11 Dec 2026, D158)

The rule Boss chose ("ATHENA checks by itself") is in `reader/cv_checks.py`. A field is **checked by ATHENA** when all
three hold, and the reader says so in `extraction.checkedBy` (by path: `{"by": "ATHENA", "proof", "master"}`, no value):

D160 makes the gate and the live checks use the same table of permitted proof for each field. An unknown or misplaced label counts as label only. Both the gate and half-specific scoring stop on an invalid split label and report the number of invalid labels. Workers without a split entry belong to the held half.

1. **Its kind is cleared by the gate.** `python reader/cv_read.py gate <drafts> --key <answers> --split <halves>` counts,
   per kind and per half, the answers the reader marked sure **on strong proof** (a label alone never counts). A kind
   qualifies with at least 3 on each half and none wrong. `AUTO_KINDS` in `cv_checks.py` names the kinds that do; the gate
   exits 1 when one no longer qualifies, so it is run after every change to the reader's rules. A kind joins by a code
   change, never by itself.
2. **It rests on strong proof**: `extraction.proof` has an entry (two documents agree, a check digit passes, the
   passport's lines pass).
3. **The master list does not contradict it.** The caller sends what the list holds (`known` in `POST /read`); a different
   value leaves the field to a person. With no `known`, ATHENA checks nothing.

Today (40 CVs, 20 a half, drafts rebuilt from the cached text):

| Kind | Tune: sure on proof / wrong | Held: sure on proof / wrong | Checked by ATHENA |
| --- | --- | --- | --- |
| birth date | 5 / 0 | 4 / 0 | yes |
| Aadhaar last 4 | 12 / 0 | 10 / 0 | yes |
| passport last 4 | 1 / 0 | 2 / 0 | no: too few answers to say (3 needed on each half) |
| name | 4 / 1 | 4 / 1 | no: wrong once on each half (the documents agreed on a name a word longer or shorter than the master list's) |
| mobile, trade, processes | 0 | 0 | no: sure on a label alone, never on proof |

Honest limits. The floor of 3 was chosen after the KR-1 counts of both halves were seen, so the held half is a check on a
decision made with both in view, not a blind test; it errs on the side of fewer fields (it keeps passport last 4 out).
Zero wrong in 4 to 12 answers is encouraging, not proof; what makes the two kinds sound is that their proof is
arithmetic (a check digit) or two documents agreeing. The master-list condition (3) cannot be measured against these
answers, since they are the master list: the numbers above are the proof's alone. Gender and PAN also have a proof but no
known answers, so they are not cleared. Fields ATHENA checks are **not a person's checks**: `POST /checked` refuses them,
`athenaChecked` lists them so scoring leaves them out, and "Mark work-ready" stays a person's click. Showing them in Server Test is KR-3.

### Choosing CV-reader training answers (KR-4, D162)

Select answers one field at a time. Use a value matched to a populated field in that worker's master-list record,
or the corrected value a person explicitly saved. A blank master-list field supplies no answer. A person clicking
"Mark work-ready" or saving a whole CV supplies no evidence that they corrected any particular field.

Exclude every path marked as machine-checked in the draft's `extraction.checkedBy` or the saved record's
`athenaChecked`. Keep the reader's original value out of the training answers even if it was marked sure and passed
the gate. If a person later corrects that field, only the separately recorded human correction can qualify, with its
source retained. Omit any candidate whose source cannot be established.

## From March 2027 (the new PC)

1. Try a small open vision model (Apache 2.0 or MIT, at most about 7 billion parameters, D102) on the same answers; the
   better reader stays.
2. Only when a few hundred drafts have been checked by a person: tune with LoRA on them, offline (D25).
3. Worker ID documents go on that PC only if the company allows it (D91 covers KGC's work data, not this). The reading
   service itself can run on BlueForce's own server PC (D150), where the documents already are.
## Document splitter page labels (DS-1, D163)

Use `read_file(max_pages=None)` for the splitter. Each page has a `label` with its kind, score, confidence band and reason codes. Aadhaar backs carry `side: back`; certificates carry a subtype. Reasons contain fixed signal names only. Empty OCR results go to review when a page may contain a picture. A photo caption can identify a photo; image recognition is outside this text classifier.

The reader’s default stays at 12 pages and uses its historical kind precedence. Full reads use separate cache files for each OCR engine. Review the scoring bands on representative pages before deciding which labels can be applied automatically.
### Document grouping (DS-2, D164)

Pass the masked all-page read for one file and its source filename to `doc_split.propose(pages, source)`. The result contains `documents` and `dropped` (one-based blank-page numbers). Each document lists its pages in source order, kind, provisional confidence and reasons. The lowest component band determines the document band. Certificates also carry a subtype. No document is written at this stage.

An isolated doubtful page between two matching kinds takes that kind. Unresolved pages use `other` for “Other - check”. A blank interrupts adjacency. Consecutive CV sections stay together, Aadhaar packets hold at most two pages, and certificates need continuation evidence. A filename hint for a standalone picture or Word file does not change the content label. DS-3 can use these proposals for human review.
### Document review sheet (D165)

Run `python reader/cv_read.py docs-plan --manifest cvs.json --out REVIEW_DIR --cache TEXT_DIR`.
It writes `docs-review-YYYY-MM-DD.xlsx`; use a fresh output folder for another run on the same day.
Worker keys and source lists follow the read command. Use optional `--names names.json` for a worker-key-to-display-name mapping.
An absent name stays blank. Repeated paths within a worker count once. Source numbers follow manifest order, including files that fail to read.
A safe basename follows the number when available. Identifier-like metadata is withheld.
Documents shows provisional confidence and empty correction columns. Pages includes dropped blanks.
Summary gives counts, including unreadable sources. An unreadable source gives exit status 1.

### Measuring the split (DS-5, D168)

Once Boss has corrected the review sheet (filled Your kind, Your pages or Skip), measure how right ATHENA was:

```
python reader/cv_read.py split REVIEW_DIR/docs-review-YYYY-MM-DD.sources.json --out HALVES.json
python reader/cv_read.py docs-score REVIEW_DIR/docs-review-YYYY-MM-DD.xlsx --split HALVES.json --out SCORE_DIR
```

`split` may reuse the CV reader's halves file: a worker keeps the half they already have, and a new worker is held out.
`docs-score` reads only the workbook and its sources file, never the documents, and prints counts (also saved as
`docs-score-YYYY-MM-DD.txt` in SCORE_DIR, never overwritten). The held-out half is the result: pages right for CV, ID
(target 98%), Certificates (95%), Bank (98%) and Other, documents right by High, Medium and Low, and BlueForce's recorded
kinds (D167). Only the tune half lists the wrong pages and their reasons, so rules are changed on it alone. A row the
person did not touch is never counted right, and a source with a row that needs fixing is not measured (docs-apply names
the row). Certificate subtypes are not measured: Your kind has none.

What it cannot see: rows left untouched (so to measure High rows, type the kind on some of them too), and a page
ATHENA dropped as blank, which the sheet cannot claim today (docs-apply refuses it as well). Pages are counted by the
kind the person gave them, so a page ATHENA called ID but that is really a CV lowers the CV score.
