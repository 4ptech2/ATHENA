# The CV reading service: hand-over note for BlueForce's developer

ATHENA's CV reader (D149 to D156) reads a worker's CV and documents and fills in a draft of BlueForce's BF CV, saying
for each field how sure it is. `reader/cv_service.py` offers it as a small web service on the same PC as BlueForce.
This note says what it does, how to install it on BlueForce's server PC, and how BlueForce calls it. **The change to
BlueForce's repo is yours to make**: ATHENA only provides the service and this contract.

## What it gives you

BlueForce already has the place for it. `apps/web/src/data/mockAiExtractor.ts` says "A real OCR service and model
replace this later; the shape stays", and the service returns that shape:

- `bfCv`: a BF CV (`domain/bfCv.ts`), or `null` when no file could be read at all (use `emptyBfCv(candidate)`).
- `extraction`: an `AiExtraction` (`domain/aiExtraction.ts`): `at`, `engine` ("ATHENA CV reader"), `pagesRead`,
  `fields` (a field path from `fieldPaths` mapped to `"high"`, `"low"` or `"missing"`), and `unreadable: true` when
  nothing could be read (then the candidate needs typing, as decision 403 says). It also has `ocr`, the engines used.
  It has `proof` too (11 Dec 2026): for a field marked `"high"` because two of the worker's documents agree
  (`"documents-agree"`), a check digit passes (`"check-digit"`) or the passport's machine-readable lines pass
  (`"passport-lines"`), that kind, by field path. A `"high"` field with no entry rests on one document's label alone.
  `AiExtraction` does not know the key and the flags ignore it.
- `mobile`: the mobile number, 10 digits, apart from the BF CV (as `Candidate.mobile`). `fields.mobile` is its
  confidence; `openFlag` doesn't know that path, so flag it yourself as Server Test does (amber when `"low"` and not
  yet looked at, red when `"missing"` and the box is still empty).
- `bfCv.education` (D155): the schooling written in the CV (10th, 12th, ITI, diploma, degree). The Digitize and Check
  forms have no section for it, so show it there before it is saved: nothing unseen goes into a worker's record.
- A worker with documents and no CV (D155): send them all as `"other"`. The draft then holds only identity documents and
  certificates, and `extraction.source` is `"documents"`.

The Check screen's flags (decision 403: amber "AI not sure / Looks right", red "Not found", `components/bfcv/aiFlags.tsx`)
then work unchanged. When a checker approves, send the saved BF CV and its `CheckedFields` back (`POST /checked`): that
is how the reader is measured and later improved.

**How good it is today** (8 Dec 2026, 40 real CVs on Boss's PC, against the master list): 145 of 240 scored fields are
right (about 60%; 141 of 219, about 64%, before years of experience and IBR were scored too); 10 were wrong yet marked
sure; every other miss is flagged amber or red. Nothing is trained: it is open OCR and rules. A person still checks
every CV, except the fields ATHENA checks by itself (below).

## Showing a reading nobody has checked yet

Server Test shows the draft's jobs, certificates and schooling on the staff profile, under the note "Read from the CV by
ATHENA — not checked yet", with a button to check it. If BlueForce does the same, keep these rules: only where the
profile's own list is empty; never to employers or on the worker's own page; never in Find, on the BF CV or in a saved
record; and never sent to `POST /checked`, which is for what a person has approved.

## Checked by ATHENA (D158, 11 Dec 2026)

Boss decided that ATHENA checks by itself: nobody was checking the CVs, so a field ATHENA is sure of on strong proof is
shown as checked, and a person looks at the rest. A field is in `checkedBy` only when **all** of these hold:

1. its kind has been cleared by `python reader/cv_read.py gate` on the 40 measured CVs: at least 3 answers sure on
   strong proof on each half of the known answers, none wrong. Today: **birth date** (5 and 4 answers) and **Aadhaar
   last 4** (12 and 10). Names are wrong once on each half; passport last 4 has only 1 and 2 answers; mobile, trade and
   processes are never on strong proof;
2. `extraction.proof` has an entry for it: two of the worker's documents agree, a check digit passes, or the passport's
   lines pass; never one document's label;
3. `known` was sent and the master list does not contradict it (a different value means a person looks).

What BlueForce should do with it: show those fields as "Checked by ATHENA", with a label of their own, unlike a person's
check and unlike "not checked yet". **"Mark work-ready" stays a person's click**, and it is the person who saves the
CV. Never send ATHENA's checks to `POST /checked` as a person's; list them in `athenaChecked` instead. They are not
answers to score or to train on (KR-4).

## The contract (API version 4)

The service listens on `127.0.0.1` only (default port 5185): nothing on the network can reach it, so call it from
BlueForce's server on the same PC, never from client PCs. All bodies are JSON, UTF-8.

`GET /health` → `200 {"ok": true, "api": 4, "engine": "ATHENA CV reader", "ocr": ["Tesseract", "RapidOCR"], "busy": false,
"fill": ["xlsx", "docx"], "commit": "<40 hex characters>", "abilities": ["cv-reading", "copies", "ready-check"],
"pid": 4321}`
(`fill` is empty when this PC cannot make the files; `/read` works the same either way). Since D182 it also says what this
ATHENA is: `commit`, the git commit of its code (from `athena\MANIFEST.json` inside BlueForce, from git in a checkout, else
`null`); `abilities`, what this copy can do (`cv-reading`, `copies` only when it can make the Excel and Word files, and
`ready-check` when the work-ready rules were read, D185; planned: `documents` in KB-4 and `macro` in KB-3, added when built);
and `pid`, its own process. The fields and calls were added and nothing changed, so the API stays 4.

**Started by BlueForce (KB-2, D182).** Inside BlueForce, the launcher starts the service with `blueforce/athena_start.mjs`
(`docs/athena-component.md`, "How BlueForce starts it"): a fresh key at every start through `--token-file`, and `--parent-pid`,
the launcher's own process. With `--parent-pid` the service stops by itself once that program has ended, even when it was killed
outright and ran no exit handler, and it does not start when that program has already ended.

`POST /read`

```json
{"worker": "c-000123",
 "files": [{"path": "c-000123/cv.pdf", "kind": "cv"},
           {"path": "c-000123/aadhaar.jpg", "kind": "other"},
           {"name": "photo-of-cv.jpg", "data": "<base64>", "kind": "cv"}],
 "known": {"dateOfBirth": "1991-03-05", "aadhaarLast4": "0124"}}
```

- `worker` (optional): letters, digits, `-` and `_`, at most 64; it is only echoed back.
- Each file is either `path`, a file under one of the service's `--root` folders (relative to it, or absolute inside
  it), or `name` with `data` in base64. `kind` is `"cv"` (the default) or `"other"`: other documents (Aadhaar, PAN,
  passport, certificates) check and fill the identity fields and certificates. At most 40 files and 64 MB a request.
- Files read: `.pdf`, `.docx`, `.txt`, `.jpg`, `.jpeg`, `.png`, `.tif`, `.tiff`, `.bmp`, `.webp`; at most 12 pages a
  file.
- `known` (optional, API 3, D158): what the master list holds for this worker, as text: `dateOfBirth` as `YYYY-MM-DD`,
  `aadhaarLast4` and `passportLast4` as the last four characters (a masked number is fine). Send `{}` for an empty master record, or an empty string or `null` for a
  kind the list holds nothing of. At most 10 entries of 40 characters; other keys are ignored. It is only compared with
  the reading: it is never stored, logged or sent back. **Without `known`, ATHENA checks nothing.**

→ `200 {"worker", "bfCv", "mobile", "extraction", "files": [names read], "pageCount", "problems": ["name: why", ...]}`.
For master-list IDs, spaces and hyphens are removed. Aadhaar accepts four digits, optionally preceded by four or eight mask characters. Passport accepts four letters or digits, optionally preceded by mask characters. Masks use X (either case) or *. A malformed nonempty value leaves that field for human review.

A file that can't be read is listed in `problems`; the others are still read.

`extraction.checkedBy` (D158) holds the fields ATHENA checked by itself, by field path, each
`{"by": "ATHENA", "proof": "documents-agree" | "check-digit" | "passport-lines", "master": "agrees" | "silent"}`;
`master` says whether the master list's value (from `known`) matched the reading or held nothing. It holds no value.
Today only `personal.dateOfBirth` and `ids.Aadhaar.last4` can be there (see "Checked by ATHENA" below).

`POST /checked`

```json
{"worker": "c-000123", "saved": { "...the BF CV as approved...": "" }, "mobile": "9000012345",
 "checked": { "personal.dateOfBirth": {"by": "BF OBS", "at": "2027-04-01T10:00:00Z", "changed": true} },
 "start": { "...the draft the checker started from (optional)...": "" }, "fields": { "...extraction.fields (optional)": "" }}
```

→ `200 {"kept": "c-000123.json"}`, written to the service's checked folder (one file per worker; a later one replaces
it). Every string in it has its identity numbers cut to the last four characters first.

`checked` is optional. When supplied, it must be an object with at most 500 field paths, each at most 120 characters. Each entry contains exactly three keys: `by` (nonblank text, up to 80 characters), `at` (text) and `changed` (boolean). Invalid entries receive HTTP 400. Reviewer names beginning with ATHENA are reserved, including case, leading punctuation and whitespace variations.

`checked` is for what a person approved. An entry in it with `"by": "ATHENA"` is refused with `400`, and nothing is
kept. To say which fields ATHENA checked and the person left alone, list their paths in `"athenaChecked": [...]`
(API 3): they are kept, and `cv_read.py score --checked` leaves them out, because nobody looked at them.

`POST /fill/xlsx` (D156): an Excel copy of figures BlueForce already shows.

```json
{"sheets": [{"name": "By trade", "columns": ["Trade", "Available"], "rows": [["Welder", 12], ["Fitter", 3]]}]}
```

A value is text, a number, true or false, `null`, or `{"date": "2027-04-01"}`. Text stays text, so `=1+1` is never a
formula. At most 20 sheets, 40 columns, 5,000 rows a sheet, 100,000 cells and 2,000 characters a value.

`POST /fill/docx` (D156): the BF CV as a Word file, from ATHENA's template `data/templates/bf_cv_template.docx`.

```json
{"template": "bf-cv",
 "fields": {"Kind": "Welder BF CV", "Bfid": "BFID-00-00001", "Name": "Sample Tester", "Headline": "Welder",
            "ExperienceNote": "", "WpqNote": "", "TtNote": "", "IbrNote": "", "IdNote": "", "Foot": ""},
 "tables": {"personal": [["Gender", "Male"]], "skills": [], "experience": [], "wpqs": [], "tradeTests": [],
            "ibrs": [], "ids": []},
 "keeps": {"Skills": false, "Wpq": true, "Ibr": true}}
```

Every field must be given; a file with a gap is refused. `personal` needs at least one row. The columns of each table
are in `compiler/athena_fill.py`. Both answers are `200 {"data": "<base64 of the file>"}`. The files are made in memory:
the service keeps nothing of the request.

`POST /ready` (D185): what each worker still lacks before a person clicks "Mark work-ready". BlueForce sends what it holds;
ATHENA reads no file and keeps nothing.

```json
{"asOf": "2026-12-15",
 "workers": [{"worker": "BFID-00-00042", "bfCv": { "...the saved or draft BF CV...": "" },
              "documents": ["CV", "Aadhaar", "Bank", "Photo"],
              "checked": { "personal.firstName": {"by": "BF OBS", "at": "2026-12-10T10:00:00Z", "changed": false} },
              "athenaChecked": ["ids.Aadhaar.last4"], "overseas": false, "trade": "Welder"}]}
```

- `asOf` (optional): the day of the check, `YYYY-MM-DD`; without it, today on this PC.
- `worker`: letters, digits, `-` and `_`, at most 64. `bfCv`: the worker's BF CV, saved or draft.
- `documents`: the kinds filed for the worker, in DS-4's names (`CV`, `Aadhaar`, `PAN`, `Passport`, `Driving licence`,
  `Voter / ration card`, `Certificate`, `Bank`, `ESIC`, `UAN / PF`, `Photo`, `Welding photo`, `Other`); `[]` when none.
- `checked` (optional): a person's checks, held to the rules of `/checked`. `athenaChecked` (optional): the paths ATHENA
  checked (the keys of `/read`'s `extraction.checkedBy`).
- `overseas` (optional): the job is overseas, so a passport is needed. `trade` (optional): the job's trade; without it, the BF
  CV's.
- At most 5,000 workers a request.

→ `200 {"asOf", "results": [{"worker", "name", "trade", "overseas", "ready", "counts": {"ok", "missing", "expired",
"expiring", "toCheck"}, "items": [{"item", "required", "status", "why", "checkedBy", "date", "days", "detail"}]}]}`

- Each item is one of CV, Aadhaar, Bank, Photo, Passport, PAN, WPQ, Trade test and IBR.
- `status` is the first of these that applies: `missing`; `expired`; `expiring` (within 30 days); `to-check` (nobody checked
  its data, or a needed date is absent or can't be read); `ok`. `why` says it in plain words, as "Expires on 2027-01-05, in
  21 days."
- `ready` is true only when every needed item is `ok`. `counts` counts the needed items only.
- An item that is not needed is listed only when the worker has it, and it never stops `ready`.
- The answer holds no identity number, not even a last four.

What is needed is in `data/domain/ready_rules.json` (Boss, 15 Dec 2026): everyone a CV, Aadhaar, bank details and a photo; a
welder also a WPQ (the trade's words are found in the worker's trade, so "Pipe Welder" needs one); an overseas job also a
passport. ATHENA's own check counts only for the Aadhaar's last four (D158). **ATHENA never marks a worker work-ready and
never stops the click:** show the list beside the button.

`POST /ready/xlsx` (D185): the same body → `200 {"asOf", "data": "<base64 .xlsx>"}`. The list has three sheets: one row a
worker, every dated document soonest first, and a summary by trade. It needs `copies` as well as `ready-check`.

**Errors** are `{"error": "<plain words>"}` with 400 (a bad request), 401 (token missing or wrong), 403 (a file outside
the roots, or a browser page not allowed), 404, 411, 413 (too big), 415 (not JSON, or a file type it doesn't read), 500
or 501 (this copy can't do it: `copies` or `ready-check` is not in `abilities`). **Reading takes time:** a page of PDF
text is instant, a scan or photo about 7 seconds a page with both engines, so a worker's folder can take a minute or two.
The masked text of every file is kept (by the file's SHA-256), so a file read once comes back at once. One request is read
at a time; `/health` answers meanwhile (`busy`).

## Calling it from the network-app server

The server runs on Electron 22's Node 16, which has no `fetch`: use `node:http`. A sketch (types from `domain/`):

```ts
import { request } from 'node:http'

export function readCv(worker: string, files: { path: string; kind: 'cv' | 'other' }[]): Promise<ReaderAnswer> {
  const body = Buffer.from(JSON.stringify({ worker, files }))
  return new Promise((resolve, reject) => {
    const req = request(
      { host: '127.0.0.1', port: 5185, path: '/read', method: 'POST', timeout: 300000,
        headers: { 'Content-Type': 'application/json', 'Content-Length': body.length } },
      (res) => {
        const chunks: Buffer[] = []
        res.on('data', (c) => chunks.push(c))
        res.on('end', () => {
          const answer = JSON.parse(Buffer.concat(chunks).toString('utf8'))
          res.statusCode === 200 ? resolve(answer) : reject(new Error(answer.error))
        })
      },
    )
    req.on('timeout', () => req.destroy(new Error('The CV reader took too long')))
    req.on('error', reject)
    req.end(body)
  })
}
// interface ReaderAnswer { worker: string | null; bfCv: BfCv | null; mobile: string; extraction: AiExtraction;
//                          files: string[]; pageCount: number; problems: string[] }
```

Where it goes: the network server has no CV-reading step yet (8 Dec 2026). The prototype's `runAi` and `readCv` in
`apps/web/src/data/MockOnboardingRepository.ts` show the flow: when a CV arrives, read it, keep `extraction` and
`bfCv`, move the candidate to `awaiting_approval`, or to `needs_typing` when `unreadable`. Pass the uploads as paths
under `C:\BlueForce-Data\files` (start the service with that folder as `--root`), so nothing is copied. If the
service doesn't answer, treat the CV as unread (needs typing): BlueForce must work without it.

## Installing it on the server PC (after its Windows upgrade)

1. **Python 3.11** (64-bit, from python.org), for all users.
2. **Tesseract 5** (Apache 2.0) with English and Hindi (`eng`, `hin`, `osd`). The reader finds it through the
   `TESSERACT_EXE` environment variable, in `PATH`, or in `C:\Program Files\Tesseract-OCR`.
3. **ATHENA's reader:** the `reader/` folder and `requirements-reader.txt` from this repo, in a folder of their own,
   e.g. `C:\ATHENA-Reader`. Then `python -m pip install --require-hashes -r requirements-reader.txt`.
   For the Excel and Word copies, add beside it, in the same layout: `compiler\athena_fill.py`, `compiler\vcl_docx.py`,
   `compiler\errcodes.py`, `compiler\resources.py` and `data\templates\bf_cv_template.docx`, and install `openpyxl`
   (pinned in `requirements.txt`).
4. Optional, more accurate on phone photos: RapidOCR, `python -m pip install --no-deps --require-hashes -r
   requirements-reader-ocr2.txt` (93.5 MB). If Windows' Microsoft C++ runtime is older than 14.40, the reader loads the
   newer one that comes inside those packages (D151); installing the current Visual C++ Redistributable also does.
5. A data folder, e.g. `C:\BlueForce-Data\cv-reader`: it holds the masked text (`text\`) and the checked answers
   (`checked\`). Sent files are written to `uploads\` only while they are read. Back it up with the rest of
   `C:\BlueForce-Data`.
6. Start it when Windows starts (a scheduled task "At startup", run whether a user is logged on or not, as the same
   account as BlueForce Server):

```
"C:\Program Files\Python311\python.exe" -I C:\ATHENA-Reader\reader\cv_service.py --data C:\BlueForce-Data\cv-reader --root C:\BlueForce-Data\files
```

   Add `--token-file C:\BlueForce-Data\cv-reader\token.txt` (a random string of 16 or more characters, readable only
   by that account) if other people log on to the server PC: then every request carries it as `X-Reader-Token`.
7. Check: `http://127.0.0.1:5185/health` in a browser on the server PC answers `"ok": true`.

## What it keeps, and privacy

- Workers' files are read where they are; a file sent as `data` is written to `uploads\` only while it is read, then
  deleted (and any left over from a crash is deleted when the service starts).
- Any 12-digit Aadhaar-like number is checked (Verhoeff) and cut to its last four characters right after reading,
  before anything is written; passport and PAN numbers too. The kept text, the drafts and the checked answers hold only
  last fours, as BlueForce's own rule says.
- Nothing goes on the internet: no cloud OCR, nothing downloaded at run time. The service's log lists only the method,
  path and status of each request, never a name or a file.
- The Excel and Word copies are made from what BlueForce sends and handed straight back: nothing is written.
- The work-ready check (D185) keeps nothing either. Its answer and its Excel list hold names and BF IDs, never an identity
  number; `cv_read.py ready` writes its list only outside the repo and outside `athena\`, and prints counts only.
- A browser page may call it only if its address is given with `--allow-origin` (Server Test on Boss's PC uses
  `http://localhost:5182`); requests must name `127.0.0.1` or `localhost`.

## The work-ready list on Boss's PC (D185)

The same check runs without BlueForce, on what Boss's PC already holds:

```
python reader/cv_read.py ready --checked DATA\checked --drafts DIR\drafts.json --documents WORKERS\documents.json --out LISTS
```

- `--checked`: the service's kept records, the BF CVs a person checked. `--drafts`: what `read --manifest` drafted, one
  draft a worker (a folder read drafts one a file, and those are not workers). A worker in both is judged by the kept
  record. At least one of the two is needed. A worker is matched by the same key in every file: a worker written two ways
  (an `r-` number in one file, a `BFID-` ID in another) counts as two, and the counts below show it.
- `--documents`: the `documents.json` that `docs-apply` wrote: what each worker has filed. A worker it marks Left is not
  listed. Without it, no document counts as filed.
- `--overseas`: every worker's job is overseas, so a passport is needed. `--as-of YYYY-MM-DD`: another day than today.
- It writes `LISTS\ready-YYYY-MM-DD.xlsx` (never over an earlier list: the next is `-2`), the same three sheets as
  `/ready/xlsx`, and prints counts only: workers ready and not, needed items not OK, documents expiring within 30 days,
  workers with no filed documents or no BF CV, and records that could not be read (then the exit code is 1).

## Where it runs today

On Boss's home PC, for Server Test (BlueForce with the real workers, this PC only): the BF taskbar app starts the
service when it opens and stops it when it closes, and Server Test's Digitize page asks it to read the worker's folder
when the page opens (8 Dec 2026: all 35 Digitize pages read through it, 0 errors; without the service the pages use the
drafts built into the copy). "Mark work-ready" sends the checked CV to `POST /checked`.

Since 8 Dec 2026 (all in Server Test's own patches; BlueForce's repo is unchanged):

- the staff profile shows the unchecked reading, under the rules above;
- the BF CV has "Word copy" beside Print (BF Team only), and the BlueForce list has the workforce report and the
  master list's rows to fix as Excel. The Word copy leaves out the printed CV's line "checked against it by the
  BlueForce onboarding team", which is not true of a worker nobody has checked;
- searches and forwarded inquiry emails read ATHENA's glossary (`data/domain/glossary.md`: TIG, MMA, Hindi and Roman
  trade words); what is stored stays one code per process;
- every build runs the master-list check (`data/verified/c185`) on the master list and shows its rows in the app. An
  import in BlueForce could run the same check before it accepts a file.
