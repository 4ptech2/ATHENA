# ATHENA inside BlueForce: the component contract (D178)

Boss, 14 December 2026: "Any new computer that installs BlueForce has the ATHENA capabilities built in the BlueForce app. ATHENA
should live inside the BlueForce app." He chose all four abilities (CV reading, worker documents, Excel and Word copies, the macro
maker), ATHENA **inside BlueForce only** (no separate ATHENA for users), and a private Python and Tesseract **copied from his PC**,
his PC first. The plan and its steps KB-0 to KB-7 are outside the repo, in Boss's plans folder ("ATHENA inside BlueForce").

This file is step KB-0: what BlueForce may ask of ATHENA, and what ATHENA promises in return. `tests/test_athena_component.py`
holds the service to the table below: every call marked **built** is served, and the service serves nothing else.

## What travels inside BlueForce

BlueForce's folder holds one `athena\` folder, made by a builder (KB-1) from a commit of this repo and the PC's own Python and
Tesseract. Nothing is installed: no Program Files, no registry, no PATH.

| Part | What it holds |
| --- | --- |
| `athena\python\` | A trimmed private Python 3.11 with only what ATHENA imports: the standard library, lark, openpyxl (with et_xmlfile) and pypdfium2 |
| `athena\tesseract\` | A private Tesseract with its eng, hin and osd data |
| `athena\app\` | This repo's `compiler\`, `reader\`, `vcl\` and the data files they read (`data\library.json`, `data\domain\`, `data\templates\`) |
| `athena\MANIFEST.json` | The repo commit, the Python and Tesseract versions, the API version, and the SHA-256 of every file in `athena\` |
| `athena\licences\` | Python (PSF), Tesseract and its data (Apache 2.0), PDFium and pypdfium2 (BSD, Apache 2.0), openpyxl and lark (MIT) |

Never in it: a real worker, document, CV text, review sheet or reading. Each computer's ATHENA data lives beside BlueForce's own data
on that computer, never in `athena\` and never in this repo.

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
