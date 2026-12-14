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
| `athena\app\` | This repo's `compiler\`, `reader\`, `vcl\`, `vba\ForgeLib.bas` and the data files they read (`data\library.json`, `data\domain\`, `data\templates\`), exactly as committed (`git archive`). Never `samples\`, `tests\`, `docs\`, `data\verified` or `data\eval` |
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

BlueForce's launcher starts ATHENA when BlueForce opens and stops it when BlueForce closes:

    athena\python\python.exe -I -B athena\app\reader\cv_service.py --data <this PC's ATHENA data>
        --token-file <a fresh key file> --root <the worker documents folder> --allow-origin <BlueForce's own address>

- **A fresh key at every start.** The launcher writes a random key to a file only this Windows user can read, passes it with
  `--token-file`, and sends it as `X-Reader-Token` on every call. A call without it is refused.
- **This computer only.** ATHENA listens on 127.0.0.1 (port 5185), checks the Host, and answers a browser page only from BlueForce's
  own address.
- **One copy.** If the port is taken, the launcher asks `/health` with its key; anything else answering there is not ATHENA, and
  BlueForce says so instead of starting a second copy.
- **Healthy before use.** BlueForce shows ATHENA's abilities only after `/health` answers with an API it knows. If ATHENA is missing,
  stopped or too old, BlueForce works on and says which ability is unavailable (Digitize falls back to the drafts in the copy, as today).
- **Files from one place.** ATHENA reads documents only under `--root`. What it keeps has every identity number cut to its last four.

## The calls

All bodies are JSON in UTF-8. The shapes of the built calls are in `docs/cv-reader-service.md` ("The contract (API version 4)");
the planned calls get their exact shapes, and this table its **built** mark, in the step that builds them.

| Call | Ability | State | What it does |
| --- | --- | --- | --- |
| `GET /health` | all | built | Alive, the API version, the OCR engines, busy or not, which copies it can make |
| `POST /read` | CV reading | built | Reads a worker's CV and documents into BlueForce's CV form, with a confidence per field |
| `POST /checked` | CV reading | built | Keeps the answers a person checked (never ATHENA's own checks) |
| `POST /fill/xlsx` | Excel and Word copies | built | Makes an Excel copy in memory |
| `POST /fill/docx` | Excel and Word copies | built | Makes a Word copy of the BF CV in memory |
| `GET /documents` | worker documents | planned, KB-4 | One worker's filed documents by kind (ID proof, CV, Bank, Certificates, Other), from DS-4's `documents.json` |
| `GET /documents/file` | worker documents | planned, KB-4 | One filed document's bytes, only from under the filed folder |
| `POST /macro` | macro maker | planned, KB-3 | One call of the macro maker's wizard (`compiler/athena_web.py`, the bridge ATHENA Offline's page uses), run by the private Python instead of the browser's |

`/health` will also list ATHENA's commit and which abilities this copy has, so BlueForce can show only those (KB-2).

## The macro maker's AI step

Where Claude Code is installed and signed in, the macro maker asks it as ATHENA.exe does (D147). Elsewhere it shows the text to copy
into an AI chat and takes the answer pasted back, as ATHENA Offline does. Which logins see the ATHENA menu is decided in KB-3.

## What changes elsewhere

- ATHENA.exe and ATHENA Offline are no longer handed to users; their remaining parts (Offline version 9's corpus suggestion and Help)
  are built into BlueForce's ATHENA menu (KB-3). Boss's own PC keeps the ATHENA launcher for building and testing.
- The 13 December installer choice "ATHENA can also be opened on its own" is replaced by "inside BlueForce only".
- The deployment handoff's K-1 to K-4 become KB-0 to KB-2, all Claude's.
