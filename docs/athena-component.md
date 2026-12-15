# ATHENA inside BlueForce: the component contract (D178)

Boss, 14 December 2026: "Any new computer that installs BlueForce has the ATHENA capabilities built in the BlueForce app. ATHENA
should live inside the BlueForce app." He chose all four abilities (CV reading, worker documents, Excel and Word copies, the macro
maker), ATHENA **inside BlueForce only** (no separate ATHENA for users), and a private Python and Tesseract **copied from his PC**,
his PC first. The plan and its steps KB-0 to KB-7 are outside the repo, in Boss's plans folder ("ATHENA inside BlueForce").

This file is step KB-0: what BlueForce may ask of ATHENA, and what ATHENA promises in return. `tests/test_athena_component.py`
holds the service to the table below: every call marked **built** is served, and the service serves nothing else.

## What travels inside BlueForce

BlueForce's folder holds one `athena\` folder, made by `packaging/build_component.py` (KB-1, D180) from a commit of this repo and
the PC's own Python and Tesseract: nothing is downloaded and nothing is installed (no Program Files, no registry, no PATH).
Built from this PC on 14 December 2026 it is about 105 MB in 1,143 files, against 552 MB for the two installs it comes from.

| Part | What it holds |
| --- | --- |
| `athena\python\` | A trimmed private Python 3.11.9: its programs and DLLs, `Lib\` without its tests, tkinter, IDLE, ensurepip, venv and lib2to3, and in `Lib\site-packages\` only lark, openpyxl (with et_xmlfile) and pypdfium2, each file checked against the hash its installer recorded. `python311._pth` makes it ignore PYTHONPATH, PYTHONHOME, the registry and any other Python on the computer; its import path is its own `Lib`, `Lib\site-packages`, `DLLs`, and `app\reader`, `app\compiler` and `app\vcl`. Each package's `direct_url.json` stays behind: it names the folder it was installed from |
| `athena\tesseract\` | Tesseract 5.5.3 and only the 33 DLLs it loads (read from the programs' import tables, not guessed), with the eng, hin and osd data and the configs the reader's word table needs (`configs\tsv`) |
| `athena\app\` | This repo's `compiler\`, `reader\`, `vcl\`, `blueforce\` (the start module BlueForce's launcher loads, KB-2), `vba\ForgeLib.bas` and the data files they read (`data\library.json`, `data\domain\`, `data\templates\`), exactly as committed (`git archive`). Never `samples\`, `tests\`, `docs\`, `data\verified` or `data\eval` |
| `athena\licences\` | Python (PSF), lark, openpyxl and et_xmlfile (MIT), pypdfium2 and PDFium's parts (Apache 2.0, BSD and others, copied whole from its install), Tesseract (Apache 2.0, from its own doc folder), and `NOTICE.txt`, which says where each text came from |
| `athena\MANIFEST.json` | `"component": "ATHENA"`, the repo commit, the API version, the Python, Tesseract and Leptonica versions, the languages, `"rapidocr": false`, what the copy still needs from Windows, and every file's path, size and SHA-256. The builder refuses a copy that needs anything but Windows' own DLLs (a Visual C++ runtime, for one, is not on every computer) |

**RapidOCR, the reader's optional second OCR engine, is not in it (D180).** It would roughly triple the size, and its ONNX Runtime
crashes the whole program on a computer with an older Visual C++ runtime, which no `try` can catch. The reader works with Tesseract
alone: RapidOCR only filled fields Tesseract missed, never as sure (D151), so without it some fields stay empty and nothing wrong
becomes sure. It can return later as its own option.

Never in it: a real worker, document, CV text, review sheet or reading. Each computer's ATHENA data lives beside BlueForce's own data
on that computer, never in `athena\` and never in this repo. The reader refuses a data folder inside `athena\` (which an update
replaces), so `--data` must be outside it.

**ATHENA finds its own Tesseract.** When the Python running is the copy's (`athena\python` beside a `MANIFEST.json` that says
`"component": "ATHENA"`), the reader takes `athena\tesseract\tesseract.exe` before any other on the computer (only `TESSERACT_EXE`
comes first), and always gives it its own `tessdata` folder, whatever `TESSDATA_PREFIX` says on the computer.

### Building and checking it (KB-1)

    python packaging/build_component.py --out D:\ATHENA\ATHENA-Build\athena-<commit> [--commit HEAD]
    python packaging/check_component.py --component D:\ATHENA\ATHENA-Build\athena-<commit>\athena

The builder writes into a new or empty folder outside the repo (or under its git-ignored `build\`), never over anything; it builds
`athena.partial` and renames it when whole. The check copies the component into a new temp folder and runs it with this PC's Python
and Tesseract hidden (only System32 on PATH, an empty LOCALAPPDATA, no TESSERACT_EXE, and TESSDATA_PREFIX, PYTHONPATH and
PYTHONHOME pointing elsewhere, to show the copy ignores them), with the tests and specs of the component's own commit:
the copy's Python must find itself, its modules and its Tesseract inside the copy; the reader tests must pass from it with no test
skipped for a missing part; its service, started with a fresh key, must refuse `/health` without it and answer with it, from the
process the check started; the macro maker's engine must prove the repo's specs; and the copy must still match its manifest afterwards.
It prints counts, and for a failing step the failing tests' names and the tools' last lines, all about invented files.

## How BlueForce starts it

BlueForce's launcher loads ATHENA's start module from ATHENA's own folder, `athena\app\blueforce\athena_start.mjs` (KB-2, D182),
when BlueForce opens:

    import { startAthena, stopOnExit } from '<BlueForce>/athena/app/blueforce/athena_start.mjs'   // a file:// URL on Windows
    const athena = await startAthena({ athena: '<BlueForce>\\athena', data: "<this PC's ATHENA data>",
      root: '<the worker documents folder>', log: "<ATHENA's log file>" })
    stopOnExit(athena)

The module uses Node's own modules only (no npm, no `fetch`), so the same file runs in the taskbar app's Electron 45 (Node 22) and
the network app's Electron 22 (Node 16.17); its tests run on both (`tests/node/athena_start.test.mjs`). It never throws for a problem
it expects: `athena.state` says what happened, and BlueForce works on without ATHENA.

| State | What it means | What BlueForce shows |
| --- | --- | --- |
| `ready` | ATHENA answered `/health` with the key and an API BlueForce knows (`apis`, default `[4]`) | Only the abilities `athena.health.abilities` lists, and the version: `health.commit` (7 characters) and `health.api` |
| `missing` | No `athena\` here, or not whole (its `MANIFEST.json`, its Python or the service is missing): nothing is started | BlueForce without ATHENA; Digitize uses the drafts in the copy, as today |
| `too-old` | ATHENA answered with an API this BlueForce doesn't know; it is stopped | "Update BlueForce and ATHENA together" |
| `stranger` | Something else answers on port 5185: nothing is started, nothing is stopped | `athena.reason`: "Something else is using port 5185." |
| `failed` | A folder inside `athena\`, a Python that won't start, an ATHENA that ended or did not answer in time (`waitMs`, 30 s) | `athena.reason`, which names the log but never quotes it |
| `stopped` | After `athena.stop()` | |

What `startAthena` does, in order:

1. **Is ATHENA there?** `athena\MANIFEST.json` must say `"component": "ATHENA"`, and `athena\python\python.exe` and
   `athena\app\reader\cv_service.py` must exist; else `missing`.
2. **Folders.** The data folder, the worker documents folder, the key folder and the log must be outside `athena\`, which an update
   replaces (links and junctions are followed; on Windows a name's case does not matter); else `failed`.
3. **One copy.** If something answers on `127.0.0.1:5185`, it is used only when it is the ATHENA this BlueForce started before: it
   must refuse `/health` without a key and answer it with the key the run file names (`adopted` is then true). Anything else is
   `stranger`. A connection not taken within a second counts as a free port: Windows can take two seconds to refuse one to this PC.
4. **A fresh key.** 32 random bytes as hex, in a new file `athena-key-<16 hex>.txt` in the key folder (`%LOCALAPPDATA%\BlueForce\athena`
   by default, which like the rest of `%LOCALAPPDATA%` is this Windows user's own and the administrators'; KB-5 may tighten it with
   `icacls`). Key and run files left by an earlier run are removed first: nothing of ours runs on the port. The key goes into no log,
   no reason and no run file.
5. **Start**, with this process's environment minus `PYTHONHOME`, `PYTHONPATH`, `TESSDATA_PREFIX` and `TESSERACT_EXE` (in any case),
   the data folder as its working folder, no window, and both its outputs appended to the log file (never a pipe; a log over 5 MB
   becomes `<log>.old` at the next start):

       athena\python\python.exe -I -B athena\app\reader\cv_service.py --data <this PC's ATHENA data> --port 5185
           --token-file <the key file> --parent-pid <the launcher's process> [--root <the worker documents folder>]
           [--allow-origin <BlueForce's page origin>]

6. **Healthy before use.** It asks `/health` with the key every quarter second until `waitMs` runs out. An API in `apis`: `ready`,
   and it writes the run file. Another API: `too-old`, and it stops ATHENA. ATHENA ended: `failed`, with its exit code and the
   log's path. Time ran out: `failed`, and it stops ATHENA.

**The run file**, `athena-run.json` in the key folder, is written whole or not at all: `{"pid", "port", "keyFile", "started"}`. It
names the key *file*, never the key, and lets the next start find and adopt this ATHENA. One ATHENA per key folder.

**Stopping.** `athena.stop()` ends ATHENA by its process number (on Windows `taskkill /PID <n> /T /F`, by taskkill's full path and
never by a program's name; elsewhere SIGTERM, then SIGKILL after 10 s), waits up to 10 s, then removes the key file and the run file.
Calling it twice is fine. An adopted ATHENA is ended only after it names itself with the key (`/health`'s `pid`). `stopOnExit(athena)`
does the same when the launcher ends, and on Ctrl+C, a stop or a closed console (synchronously, as Node's `exit` allows; an adopted
ATHENA is then left to the launcher that started it). **A launcher killed outright** runs no exit handler: ATHENA then stops by
itself, because `--parent-pid` makes it watch the launcher (on Windows through a handle to it, so a process number Windows gives
again can't fool it). Close BlueForce normally, not from Task Manager, so the key file goes too; if it stays, the next start removes it.

**The proxy: the page never holds the key.** BlueForce's own server (5182) sends every request under `/athena/` to
`athena.proxy(req, res)`, which forwards it to ATHENA with the key:

- only the built calls of the table below (anything else is 404), at `/athena/<call>`, or at `/<call>` when BlueForce's server
  strips `/athena` first; the query is dropped;
- only from BlueForce's own page: the Host asked for must be `127.0.0.1` or `localhost` (400 otherwise, as the service checks), a
  browser's `Origin` must be the page's own (`http://<that Host>`) or the `origin` option (403 otherwise), and a cross-site request
  is refused (403);
- it passes on only `Content-Type`, `Content-Length` and `Accept`, never the page's cookies, `Authorization` or an `X-Reader-Token`
  of its own, and adds the key and `Host: 127.0.0.1:5185`. ATHENA sees a call from this computer with no `Origin`, which it already
  accepts: the service is not weakened;
- the service's limits hold: `Content-Length` is needed (411) and at most 64 MB (413), checked before anything is forwarded; the
  answer streams back as it comes, and a page that goes away ends its call;
- when ATHENA is not `ready`: 503 `{"error": "ATHENA is not running (<state>)."}`.

With the proxy, `--allow-origin` is no longer needed: the page calls BlueForce's own server, never `127.0.0.1:5185`.

- **This computer only.** ATHENA listens on 127.0.0.1 (port 5185), checks the Host, and answers a browser page only from an
  `--allow-origin` address.
- **Files from one place.** ATHENA reads documents only under `--root`. What it keeps has every identity number cut to its last four.

### What BlueForce changes (KB-2, on Boss's PC)

1. The launcher calls `startAthena(...)` when BlueForce opens, then `stopOnExit(athena)`, and ends normally when BlueForce closes.
2. BlueForce's app server sends `/athena/*` to `athena.proxy(req, res)`.
3. The Digitize page calls `/athena/read` (and `/athena/checked`, `/athena/fill/...`) instead of `http://127.0.0.1:5185`.
4. BlueForce shows ATHENA's state, and when it is ready its version (`health.commit`, 7 characters, and `health.api`) and only the
   abilities `health.abilities` lists.
5. The old way goes: `service.json` and the system Python that started the reader until now.

## The calls

All bodies are JSON in UTF-8. The shapes of the built calls are in `docs/cv-reader-service.md` ("The contract (API version 4)");
the planned calls get their exact shapes, and this table its **built** mark, in the step that builds them.

| Call | Ability | State | What it does |
| --- | --- | --- | --- |
| `GET /health` | all | built | Alive, the API version, the OCR engines, busy or not, which copies it can make, and since KB-2 its commit, its abilities and its process |
| `POST /read` | CV reading | built | Reads a worker's CV and documents into BlueForce's CV form, with a confidence per field |
| `POST /checked` | CV reading | built | Keeps the answers a person checked (never ATHENA's own checks) |
| `POST /fill/xlsx` | Excel and Word copies | built | Makes an Excel copy in memory |
| `POST /fill/docx` | Excel and Word copies | built | Makes a Word copy of the BF CV in memory |
| `POST /ready` | work-ready check | built | What each worker still lacks before "Mark work-ready": missing, expired, expiring or unchecked (D185) |
| `POST /ready/xlsx` | work-ready check | built | The same check as an Excel list in memory: the ready list, the expiry dates and a summary by trade (D185) |
| `GET /documents` | worker documents | planned, KB-4 | One worker's filed documents by kind (ID proof, CV, Bank, Certificates, Other), from DS-4's `documents.json` |
| `GET /documents/file` | worker documents | planned, KB-4 | One filed document's bytes, only from under the filed folder |
| `POST /macro` | macro maker | planned, KB-3 | One call of the macro maker's wizard (`compiler/athena_web.py`, the bridge ATHENA Offline's page uses), run by the private Python instead of the browser's; its actions include `suggest` (D183) |

`/health` also lists ATHENA's commit (`commit`), which abilities this copy has (`abilities`: `cv-reading`, `copies` only when
it can make the files, `ready-check` when the work-ready rules were read (D185); `documents` in KB-4 and `macro` in KB-3, when
they are built) and its own process (`pid`), so BlueForce shows only those (built in KB-2, D182; the fields and calls were added,
so the API stays 4). The Excel ready list needs `copies` as well as `ready-check`.

## The work-ready check (D185)

Before a person clicks "Mark work-ready" (still a person's click, D158), BlueForce shows what the worker still lacks. It shows
this only when `/health` lists `ready-check`; the Excel list also needs `copies`. The shapes are in `docs/cv-reader-service.md`.

- **Beside "Mark work-ready":** a small box, filled from `/athena/ready` through KB-2's proxy with the worker's BF CV, the kinds
  filed for them, a person's checks and ATHENA's own (the keys of `extraction.checkedBy`). Each needed item shows its status and
  its `why`.
- **`overseas`** comes from the job the worker is going to, when BlueForce knows it; otherwise it is false.
- **A "Ready list" button** on the workforce list asks `/athena/ready/xlsx` for every worker and saves the Excel file where the
  person chooses.
- **The click is never stopped, and ATHENA marks nobody:** the box only says what is left. When ATHENA is not running, the box
  says so and the button works as before.
- What is needed is `data/domain/ready_rules.json` (Boss, 15 Dec 2026): everyone a CV, Aadhaar, bank details and a photo; a
  welder also a WPQ; an overseas job also a passport; a warning 30 days before a date. It travels in `athena\`, so a change to
  it reaches every PC with an update.

## The macro maker's AI step

Where Claude Code is installed and signed in, the macro maker asks it as ATHENA.exe does (D147). Elsewhere it shows the text to copy
into an AI chat and takes the answer pasted back, as ATHENA Offline does. Which logins see the ATHENA menu is decided in KB-3.

## What changes elsewhere

- ATHENA.exe and ATHENA Offline are no longer handed to users; their remaining parts (Offline version 9's corpus suggestion and Help)
  are built into BlueForce's ATHENA menu (KB-3). Boss's own PC keeps the ATHENA launcher for building and testing.
  **Both parts are ready for the menu (D183).** Help is plain HTML in `web/index.html`, opened from the top bar's right end,
  so it opens before Python has started. Suggest for the corpus is the wizard's `suggest` action (`compiler/athena_wizard.py`,
  through `athena_web.wizard_call`), plain Python that needs no browser, so `POST /macro` can call it as it is: only for a
  person's PROVEN request, only with the "invented data only" tick, and it returns one file for the person to download and
  give Claude Code. Nothing goes into `data/`; the candidate folder it writes is in ATHENA's own data folder.
- The 13 December installer choice "ATHENA can also be opened on its own" is replaced by "inside BlueForce only".
- The deployment handoff's K-1 to K-4 become KB-0 to KB-2, all Claude's.
