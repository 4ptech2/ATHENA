# ATHENA Offline

ATHENA in the browser, with nothing installed (D86). Boss unzips a folder on his locked-down work PC, double-clicks
**Start ATHENA (Windows)**, and ATHENA opens in Chrome, Edge or Firefox. A tiny local server (Node.js, Python, or
Windows' own PowerShell) shows the page, and the page runs this repo's toolchain through **Pyodide** (Python compiled
to WebAssembly), bundled in the zip. No exe, no Python, no installs, so no IT approval. ATHENA.exe stays as it is,
for when IT approves it.

It copies the offline copy of BlueForce, another project of Boss's, which already runs on that PC: its launcher,
servers, rules and look. This file is ATHENA's own copy of that recipe, so any session can rebuild it.

**Standing rule (CLAUDE.md):** when Boss wants ATHENA offline, in whatever words, build the offline copy as this file
says and give its download link first.

## 1. Boss's decisions (14-11-2026, D86)

1. It runs in the browser, with no install, like BlueForce's offline copy.
2. The AI step is copy-paste with an AI chat ("Copy for the AI", then paste the reply back), with "Copy the problems
   for the AI" for up to 2 more tries, as the engine does now. (Phase 2.)
3. No password page: ATHENA's code is public and holds no secrets.
4. It looks like BlueForce (section 8).

**Version 3 (16-11-2026, D87), Boss's upload button:** "Let athena have an upload button where i will upload the file and
let athena give me the file back after making the changes it was told to." He answered: real workbooks are allowed now
(the original is never changed; the copy is made in the browser on his PC); anything from the workbook may go into the
text he copies to the AI chat; what a copy can't keep is warned about and he may go on; and the upload comes first, on
today's one screen, before the wizard.

He also answered: the work PC's browser is **Chrome** (on old Windows that is version 109, its last), and each copy
is handed over as **a GitHub Release link plus the zip as a file in the chat**.

## 2. How it works

```
Start ATHENA (Windows).bat  ->  server/serve.mjs | serve.py | serve.ps1  ->  http://localhost:5181/
  app/index.html + app.js      the page (plain HTML, CSS and JavaScript, no framework, no build step)
  app/worker.js                a classic Web Worker: loads Pyodide from app/pyodide/, unpacks the lark wheel from
                               app/wheels/, writes the toolchain files from app/toolchain/manifest.json into
                               Pyodide's file system under /athena, and calls athena_web.check(text)
  compiler/athena_web.py       the bridge: reads the pasted reply (athena_engine.read_reply), proves it
                               (athena_engine.prove), returns plain data as canonical JSON
```

- **The upload (D87).** The page can take a workbook (.xlsx or .xlsm, up to 25 MB), describe it, and make a PROVEN
  recipe's changes on a copy. The copy is made by the reference interpreter, the same meaning every practice TEST proves
  and the compiler builds the macro from, not by VBA (a browser can't run it). `compiler/athena_book.py` loads the
  workbook with openpyxl into the interpreter's sheets, runs the procedure, and writes the copy: each loaded cell
  carries an origin that DELETE_ROW, DEDUPE, INSERT_ROW, SORT and COPY_SHEET move with it, so a cell's font, border,
  note, link and its row's height travel with it; a cell's own formula stays while its value is unchanged; a sheet the
  recipe didn't change is not touched. `athena_web.describe_book`, `arguments` and `apply_changes` are what the worker
  calls (section 2's table).
- **One source of truth.** The browser runs the very same `compiler/*.py`, `vcl/semantics.py` and the data files of
  `packaging/athena.spec`, byte for byte (a test checks it). Never fork or edit the toolchain for the browser: if a
  module needs a change to run there, make it in the shared module, so ATHENA.exe and the browser keep passing the
  same tests. Phase 1 needed no change at all.
- **What can't run in the browser:** tkinter (the window), and subprocess and threading for Claude Code. Importing
  `athena_ai` is fine there; only using Claude Code would fail. The browser's "AI" is Boss's copy and paste (Phase 2),
  using the engine's own message builders and retry logic.
- **Identical results.** `athena_web.check` returns one canonical JSON text: under Pyodide in Node.js it must equal
  normal Python's, as a string, for the 12 specs, the examples and a few broken replies (validator messages, TEST
  results and the .bas, byte for byte).
- **Nothing loads from the internet.** Pyodide, the wheel, the fonts and the toolchain all come from the local
  server; the page test blocks every request outside localhost and fails on any.

The files in the repo:

| Path | What |
| --- | --- |
| `web/` | the page: `index.html`, `styles.css`, `app.js`, `worker.js`, `logo.svg` |
| `compiler/athena_web.py` | the bridge the worker and the tests both call |
| `compiler/athena_book.py` | an uploaded workbook: `describe`, `arguments`, `apply` (D87) |
| `packaging/offline/` | the launcher (committed with CRLF; `.gitattributes` keeps it so), `server/serve.{mjs,py,ps1}`, `licences/` |
| `packaging/build_offline.py` | builds `ATHENA-Offline/` and the zip, standard library only |
| `packaging/offline_pins.json` | every downloaded file, with its URL and SHA-256 |
| `packaging/offline_test/` | Playwright for the page test, pinned with hashes (today's Chromium, Chromium 109, Firefox 115); CI only |
| `tests/test_offline.py`, `tests/offline_pyodide.js` | the tests (section 6) |
| `.github/workflows/build-offline.yml` | CI: build, old browsers, PowerShell on Windows, release |

## 3. The work PC, as BlueForce met it

- Windows, an older version (Explorer looks like Windows 7 or Server 2008 R2, perhaps over Remote Desktop).
- The folder sits on a mapped network drive (a letter such as Y:). **Never write the real folder path into the repo:
  it is public.**
- No Node.js or Python, so the launcher falls back to PowerShell, probably version 2.
- No default web browser: `Start-Process "http://..."` fails with "No application is associated with the specified
  file".
- A browser that runs the app: Chrome or Edge 109+, or Firefox 115+, the last versions for Windows 7 and 8.1.
  Internet Explorer can't.

## 4. The rules (keep every one)

The errors BlueForce met, and the rule for each:

1. **HTTP 500 on every page (PowerShell):** `serve.ps1` found its folder through `$PSScriptRoot`, which was empty on
   that PC. Rule: the .bat passes the app folder in,
   `powershell -NoProfile -ExecutionPolicy Bypass -File "server\serve.ps1" "%CD%\app"`, and `serve.ps1` takes it as
   `param([string]$AppFolder)`. Never rely on `$PSScriptRoot` alone.
2. **A red "Start-Process: No application is associated" error:** the PC has no default browser (the app was running
   anyway). Rule: never a bare `Start-Process "http://..."`. `Open-Browser` uses the default browser only when one is
   set and isn't Internet Explorer; otherwise it looks for Chrome, Edge or Firefox by name in `%LOCALAPPDATA%`,
   Program Files (x86) and Program Files; if none is found it prints one plain line telling the person to open one
   and type the address. Nothing in a server script may end in a red PowerShell error.
3. **A text file shown as one jumbled line:** Notepad before Windows 10 (1809) ignores Unix line endings. Rule: the
   launcher, the servers and the licence texts keep Windows line endings (CRLF); check with `file`: "with CRLF line
   terminators". The app's own files (page, Pyodide, toolchain) stay byte for byte as in the repo and in Pyodide's
   package: the browser reads them, not Notepad, and the toolchain must be the repo's exact files.
4. **A blank page in Internet Explorer.** Rule: the message to Boss says to use Chrome, Edge or Firefox. (The page
   itself says so too, in one line, in a browser without WebAssembly such as Internet Explorer; `index.html` hides
   that line at once everywhere else, so it never flashes while the page loads.)

Also keep:

- The servers listen on localhost / 127.0.0.1 only, never on the network. "Port ... is busy" means the app is already
  running.
- No Node.js advice for old Windows: current Node.js needs Windows 10 or later. On older Windows the PowerShell server
  is the way.
- Boss never runs commands in a terminal: everything is a double-click.
- **ATHENA's first finding (D86): the worker loads `pyodide.asm.js` itself, first.** `serve.ps1` answers the
  requests in the order they come, each to its end before the next. Pyodide starts downloading its two big files (the
  Python library and the `.wasm`, 9 MB each) and then loads `pyodide.asm.js` synchronously, so the worker stops
  reading while the server is still sending a big file, and the server never gets to `pyodide.asm.js`: the page never
  got past "starting Python" (on Windows in CI, where the launcher step also waited four minutes for a 404 behind the
  Edge window that `Open-Browser` had opened). `web/worker.js` now does
  `importScripts('pyodide/pyodide.js', 'pyodide/pyodide.asm.js')`, and Pyodide skips its own load; the same requests
  are then answered in under a second. **Never add a synchronous load** (`importScripts`, a synchronous
  XMLHttpRequest) while a download is under way: such a server waits for whoever it is sending to.
- **ATHENA's second finding (D86, version 2): `serve.py` gives every connection its own thread.** A browser keeps
  spare connections open without asking for anything. BlueForce's `serve.py` reads one connection at a time, so while
  such a connection is open it answers nobody: a test shows it without a browser (one idle connection, and version
  1's `serve.py` gives no answer; `serve.mjs` answers in 0.02 s). No run here has shown a browser causing it, but
  Python's own `python -m http.server` has used threads since 3.7 for exactly this. `ThreadingTCPServer` is the one
  change to BlueForce's four files beyond the name, the port and the version line. `serve.mjs` and `serve.ps1` never
  had the weakness: Node.js and Windows take in every connection at once. BlueForce's own `serve.py` has it, on a PC
  with Python and no Node.js.
- **The third finding (D148): `serve.py` keeps a connection open for the next request.** Python's server spoke HTTP/1.0,
  so each of the 60 or so files Python's start loads took a new connection. On Windows a burst of new connections now
  and then fails (`net::ERR_NO_BUFFER_SPACE`), and one failed download stops Python's start for good ("could not
  start" until a reload): after Cancel, 4 of 300 restarts in a stress run on GitHub's Windows machines, none of 150
  with `serve.mjs` or with `serve.py` in HTTP/1.1. Its handler now has `protocol_version = 'HTTP/1.1'`,
  `disable_nagle_algorithm = True` (or each answer on an open connection waits about 40 ms, 200 ms on Windows) and
  `timeout = 60`. A test asks every server for 100 files on one connection: none may close it, and all within 3 s.
- **How the tests keep both.** A stand-in in `tests/test_offline.py` (`OneAnswerAtATime`) answers the way `serve.ps1`
  does, on any computer: every request is taken in at once, and one loop answers them in the order they came. The
  page test runs through it on every browser (the page's old loader hangs on it), and on Windows through `serve.ps1`
  itself. A second test opens a connection that asks for nothing and then fetches a file from each real server.
- **A test keeps a server's output in a file, never in a pipe.** The one failed Windows run of the page test was the
  test's own fault: nobody reads a pipe while the server runs, a Windows pipe holds 4 KB, `serve.py` prints a
  traceback for every download the browser gives up, and in the middle of its third one it blocked and served nothing
  more. In a console window, as in real use, that can't happen. (I first took that failure for the spare connection
  above; the log, cut off at 4,096 bytes, said otherwise.)

## 5. The zip

```
ATHENA-Offline-v<N>-<DD-MM-YYYY>.zip          the version and the build date, India time; Windows only
  ATHENA-Offline/                             always this name, so Boss's folder keeps its name
    Start ATHENA (Windows).bat                node -> py -3 -> python -> PowerShell, in that order (CRLF)
    server/serve.mjs                          Node.js: http://localhost:5181/, 127.0.0.1 only
    server/serve.py                           Python 3: the same
    server/serve.ps1                          PowerShell only: the same (rules 1 and 2)
    app/                                      the page, its scripts and fonts, Pyodide, the lark wheel, the
                                              toolchain with its manifest, and licences/
```

- **Port 5181**, not BlueForce's 5180: Boss may run both at once, and a different port keeps each app's browser
  storage apart.
- No guide inside the zip and no Mac or Linux launcher: what Boss does is said in the chat (section 7). The Node.js
  and Python servers stay, because the .bat falls back to them.
- **Versions:** N starts at 1 and goes up by one with every rebuild that is handed over. The version and date show in
  the page's top bar ("Version 1 · 14-11-2026") and in the server window's start message ("ATHENA Offline, version
  1, built 14-11-2026"). The version list at the end of this file has one row per copy; `build_offline.py` builds the
  version of its last row.
- **Third-party files are never committed.** `build_offline.py` downloads each once into `build/offline-cache/`
  (git-ignored) and refuses any whose SHA-256 differs from `packaging/offline_pins.json`. Their licence texts are
  committed in `packaging/offline/licences/` and go into `app/licences/`.
- The zip is written with sorted names and fixed times (the build day at noon), so the same inputs give the same
  bytes; beside it go `<zip>.sha256.txt` and `build-info.json`.

### The parts and their versions

| Part | Version | From | Licence |
| --- | --- | --- | --- |
| Pyodide (Python 3.11.3) | 0.24.1 | the npm package `pyodide`: `pyodide.js`, `pyodide.asm.js`, `pyodide.asm.wasm`, `python_stdlib.zip`, `pyodide-lock.json` | MPL-2.0 (Pyodide's repository at tag 0.24.1; its npm `package.json` says Apache-2.0); Python itself PSF |
| lark | 1.3.1 | PyPI, the same wheel and hash as `requirements.txt` | MIT |
| openpyxl | 3.1.5 | PyPI, the same wheel and hash as `requirements.txt`; imported only when a workbook is used | MIT |
| et_xmlfile | 2.0.0 | PyPI, the same wheel and hash as `requirements.txt`; the one library openpyxl needs | MIT (and the PSF licence for code taken from Python) |
| Inter | 5.3.0 | the npm package `@fontsource/inter`: Latin 400, 600 and 700, woff2 | OFL-1.1 |

**Why Pyodide 0.24.1.** Pyodide's own docs (`docs/usage/index.md` at each release tag) give these minimum browsers:

| Pyodide | Python | Chrome | Edge | Firefox |
| --- | --- | --- | --- | --- |
| 0.21.3 to 0.24.1 | 3.10.2, then 3.11.2 and 3.11.3 | 71 | 80 | 70 |
| 0.25.1, 0.26.4, 0.27.8, 0.28.3, 0.29.5 | 3.11.3 to 3.13.2 | 112 | not listed | 112 |

Every release from 0.25 on documents a minimum above Chrome/Edge 109, so 0.24.1 is the last that covers Chrome 109,
and it covers Firefox 115. It runs Python 3.11.3, the Python this repo's CI uses. Don't move to a newer Pyodide
while the work PC may be on Windows 7 or 8.1.

**Notes that save time.** In Node.js, pass `new Uint8Array(buffer)` to `pyodide.unpackArchive` and `FS.writeFile`
(a Node `Buffer` fails with "Unknown typed array type 'Buffer'"); `require('app/pyodide/pyodide.js')` works there, so
the Node test runs the zip's own files. In the page's classic worker, `importScripts('pyodide/pyodide.js')`. Every
server must send `.wasm` as `application/wasm`; the other files may be `application/octet-stream`.

## 6. Building, checking and releasing

**Build** (from the repo root, with Python 3.11 and the network for the first build):

```
python packaging/build_offline.py
```

It writes `build/offline/ATHENA-Offline/`, the zip, its `.sha256.txt` and `build-info.json`.

**A new copy for Boss:** make the change, add a row for version N+1 to the version list below (with "(added after
the release)" in its commit column and what changed in a few words), and open the PR. When CI is green, merge, then
release: GitHub, Actions, **Build ATHENA Offline**, Run workflow, branch `main`, tick "release". It publishes
`athena-offline-v<N>` with the zip and its SHA-256, as `build-exe.yml` does for ATHENA.exe (D79). GitHub's "Latest"
badge stays on the newest ATHENA (ATHENA.exe) release (`--latest=false`), so give Boss this release's own link:
`https://github.com/4ptech1/KGC-KRONOS/releases/tag/kronos-offline-v<N>`. Then put the release's commit into the
version list in a docs-only PR.

**The checks** (`tests/test_offline.py`; in CI they run with `ATHENA_OFFLINE_REQUIRED=1`, so they fail instead of
skipping):

| Check | Where |
| --- | --- |
| The launcher is CRLF, tries node, py -3, python, PowerShell in that order, and passes `"%CD%\app"` | always |
| `serve.ps1` keeps `param([string]$AppFolder)`, `Open-Browser` and no bare `Start-Process "http`; all three servers use 5181 on localhost only and send `.wasm` as `application/wasm`; `serve.py` gives every connection its own thread | always |
| The pins are well formed, lark's equals `requirements.txt`, every licence is committed; the test tools are pinned with hashes | always |
| The manifest holds every module `athena_web` imports, every `compiler/*.py` and every `athena.spec` data file | always |
| The page uses only what Chrome 109 and Firefox 115 have and names no outside address; the worker loads `pyodide.asm.js` first; the look is BlueForce's values | always |
| `athena_web` answers a proven recipe, a broken one, a failing TEST, a question, a reply with no recipe and a whole AI reply | always |
| The zip's name and file list, nothing stray; CRLF and the version line where they belong; the toolchain byte for byte; the same inputs give the same bytes | needs the downloads |
| Under Pyodide in Node.js, `athena_web.check` equals normal Python's text, with the same steps | needs the downloads and Node.js |
| From a freshly unpacked zip, `serve.mjs` and `serve.py` (and on Windows `serve.ps1`, started as the .bat starts it but opening no browser) serve every file, `.wasm` as `application/wasm`, and nothing outside `app/` (404; Windows itself answers 403 to a path that climbs out); each still answers while a connection that asks for nothing is open | needs the downloads |
| With Playwright and every request outside localhost blocked: the version line, Cancel while Python starts, Python ready, the example PROVEN with exactly normal Python's answer, a broken recipe NOT PROVEN with its problems, an empty box, no page errors | needs Playwright; through each server and the PowerShell stand-in; CI: today's Chromium, Chromium 109 and Firefox 115 on Ubuntu 22.04, and Chromium on Windows through all three servers and the stand-in |
| The upload: the TESTs of every recipe in the repo (262), written as real .xlsx files and run through `athena_book`, end with the interpreter's own workbook; styles, notes, links, formulas, merged cells, a chart, an .xlsm and every refusal (`tests/test_athena_book.py`) | always (needs openpyxl, which CI installs) |
| The upload under Pyodide in Node.js: `describe_book`, `arguments` and `apply_changes` equal normal Python's text, with the same steps, and the copy holds the same cells | needs the downloads and Node.js |
| The upload in the page: a workbook chosen, described, a recipe proven, the changes made, the copy downloaded and read back; what a copy can't keep must be ticked first; an .xls and a non-workbook are turned away; no request leaves localhost | needs Playwright; through each server and the PowerShell stand-in; CI: all the browsers above |
| The launcher itself on Windows with no Node.js or Python on the PATH: it falls back to PowerShell, which serves the page and the `.wasm` file and prints the version | CI, `powershell` job |

What CI can't check: Windows PowerShell 2 (GitHub's Windows machines have 5.1, and version 2 can't be run there), and
Windows 7 itself. Boss's own PC is that check. If an old browser can't be installed in CI, the job says so as a
warning and that browser was not checked.

## 7. What to tell Boss at each handover

Start with the download link and "This is version N, built DD-MM-YYYY.", then:

1. Close the black window if it's open.
2. Delete the old ATHENA-Offline folder.
3. Right-click the zip, choose Extract All..., then Extract.
4. Double-click Start ATHENA (Windows).
5. If the browser doesn't open by itself, open Chrome, Edge or Firefox and type localhost:5181.

Mention anything new in one line, say that Internet Explorer can't show ATHENA, say what he can do now, and send the
zip and screenshots in the chat.

## 8. The look (BlueForce's values)

BlueForce is built with React and Ant Design; ATHENA Offline recreates the look with CSS variables (`web/styles.css`).

- **Font:** Inter, bundled in `app/fonts` (no Google Fonts), falling back to "Segoe UI", system-ui, sans-serif. Text
  black #000000; secondary text #595959.
- **Top bar:** 96 px high, navy #0B2A6F, white title, small lines in #D6DEEF; it stays at the top while the page
  scrolls. **Logo:** a navy #0B2A6F circle with a bold white "K" (`web/logo.svg`).
- **Left sidebar** (if a layout has one): #F7F7F7, black text at 15 px, items 40 px high with radius 8, hover #EFE6D4,
  the current item underlined.
- **Page:** white #FFFFFF. **Cards and panels:** light grey #F5F5F5, no border, no line under the title, radius 8.
- **Buttons, all of them:** light orange #FFD8A8, bold (700) black text, no border, radius 8; on hover or press navy
  #0B2A6F with white text. Main and secondary buttons look the same.
- **Boxes** (text boxes, text areas, dropdowns, date fields): sand-beige fill #EFE6D4, no border; hover #E5D9C2;
  pressed #DBCDB2; while typing, white with a mid-grey edge #595959. An open dropdown list is white, its chosen row
  #EFE6D4, its hovered row #F7F2E8.
- **Tables:** 12 px text; 12 px semibold headers on a light band #F7F2E8; a thin black line under every row and under
  the header, none between columns; cells 8 px top and bottom and 4 px each side; every other row #EFE6D4; hover
  #E5D9C2.
- **Status colours, for status only:** green #1E8E5A (the PROVEN banner #00870E with white text), amber #B26A00, red
  #C8372D. ATHENA's window colours map onto these: accent to navy, ok to green, warn to amber, note to red, bg to
  white, panel to #F5F5F5, line to #000000 for table lines and #BFBFBF for soft edges.
- **Pop-ups with fields:** centred, the label on the left and its box on the right, 12 px between fields, one main
  button, no Cancel (close with the X). The one exception is the "working" panel, which keeps its Cancel button.
- **Corners:** radius 8 everywhere. **Keyboard focus:** a visible navy outline.
- **Words:** plain and short, as the ATHENA window writes them. Keep its EXAMPLE, TIPS and NEVER texts
  (`app/athena_app.py`).
- Works from 1280 px down to about 900 px wide; phone width is not needed, but nothing may scroll sideways.

## 9. The phases

Each phase is one pull request with green CI and screenshots for Boss, and hands over a new version.

**Phase 1, the proof (done, versions 1 and 2, D86):** the decision; this file; `build_offline.py`; the four server files; a
one-screen page in BlueForce's look that loads Pyodide offline and checks, tests and builds a pasted recipe (or a
whole AI reply), showing PROVEN or the problems, with the practice example and Cancel; the CI checks; the release
workflow.

**Phase 1b, the upload (version 3, D87, done):** a "Your workbook (optional)" card at the top of the page: Choose a
workbook, its sheets and headings, and "Copy the description" (the description is shown first and can be edited: sheet
names, headings, row counts and the first 10 data rows of each sheet). When a recipe is PROVEN and a workbook is
chosen, "Make the changes on a copy" asks for the recipe's arguments (a sheet for each Worksheet, pre-selected from the
first TEST's call), runs it, and shows CHANGED COPY READY with what changed per sheet (cells, rows deleted, added and
moved, fills, hidden rows), the first 50 changed cells, and warnings that must be ticked before "Download the changed
copy": what the copy loses (pictures, sparklines, shapes, features of Excel 2010 and later that openpyxl drops), what it
saves again (charts and pivot tables), what Excel would have adjusted and ATHENA doesn't after rows moved (formulas,
merged cells, conditional formatting, data validation, tables, a filter), and formulas that had no saved result. The
copy is named `<file> (ATHENA yyyy-mm-dd hh-mm).xlsx` (`.xlsm` stays `.xlsm`, with its macros). Recipes that work with
files or folders are refused for a workbook (use the macro). No History yet: nothing is kept after the page closes.
**Known differences, so nobody is surprised:** numbers are written with 16 digits (Excel keeps 15); formulas are not
recalculated (Excel does it on opening) and a formula keeps its text only while its cell's value is unchanged, never
adjusted for moved rows; a note keeps its text but not its box size; SET_FORMULA style=r1c1 becomes the A1 formula for
its cell, and whole-row or whole-column R1C1 references are refused; theme colours are kept as they are. **Speed:** every
deleted row moves the rows below it, so time grows with the square of the rows: about 1 s for 1,000 rows and 22 s for
5,000 in normal Python; under Pyodide in the browser 1,000 rows take about 3 s and 5,000 about 50 s, so a sheet of
10,000 rows with half of them deleted may take 3 to 4 minutes (the page says so above 5,000 rows, and Cancel stops it).

**Phase 2, the wizard (done, version 4, D89)** (Boss's brief, 14-11-2026, and his answers of 16-11-2026): ATHENA.exe's four-step wizard, in BlueForce's look.

- Top bar: the logo, "ATHENA", the steps (1 Ask, 2 Questions, 3 Review, 4 Save) with the current one marked,
  History and Help on the right, and the version line.
- Step 1, Ask: the request box, with ATHENA's EXAMPLE and TIPS. Then "Copy request for the Orchestrator" (Boss's
  claude.ai Orchestrator project has ATHENA's instructions as its project instructions, so this copies the request
  and the conversation so far only; if `vcl/orchestrator_prompt.txt` is newer than what Boss last put in that
  project, tell him in one line, with the exact clicks to update it) and "Copy request with instructions (a new Claude
  chat)" (the Orchestrator prompt and the request as one message, exactly what ATHENA sends Claude Code, D147). One
  short line of steps: paste it into the AI chat, copy the AI's whole reply, paste it below. A large "Paste the AI's
  reply" box, and "Check the reply". The message with instructions is about 48 KB: call
  `navigator.clipboard.writeText` inside the click handler, and fall back to selecting the text in a box for Ctrl+C.
- Step 2, Questions: when the reply is a question (the engine tells them apart), show it. Boss's answer goes into the
  next "Copy..." (the conversation continues), and he pastes the next reply.
- While the toolchain works: a panel covers the step with what is happening and a Cancel button (Cancel stops the
  worker and starts a fresh one). The page never freezes.
- Step 3, Review: the PROVEN (green) or NOT PROVEN (amber) banner, and the same parts as the ATHENA window: what the
  macro does, its assumptions with the tick, what it changes, what it never does, how it was tested, and "Show the
  recipe (advanced)". When the checks fail: the problems in plain words, and "Copy the problems for the AI" (the
  engine's own repair message), up to 2 more tries; after that, the closest attempt with its problems, as ATHENA
  does.
- Step 4, Save: the real sheet names (as ATHENA asks today), then "Download the macro (.bas)" (the browser saves it to
  Downloads), with the numbered import steps and the starter macro's name.
- Its tests: a practice request through all four steps with a scripted "AI reply" (a proven spec pasted in), and the
  downloaded .bas byte for byte what CPython's engine writes for the same reply.

How version 4 does it (D89):

- **One engine with ATHENA.exe.** `compiler/athena_wizard.py` drives ATHENA.exe's own `athena_engine.Run`; only the AI is new:
  `PasteAI` answers with the reply Boss pasted, and with none it stops the run where ATHENA.exe would wait for Claude Code. So the
  message "with instructions" is exactly what ATHENA.exe sends Claude Code (`athena_ai.render`), the repair message, the 3 tries a
  turn, the 3 questions, the best attempt and the saved .bas and practice .bas are ATHENA.exe's, byte for byte (tested).
  "for the Orchestrator" copies only the newest message, since that chat already holds the instructions and the conversation.
- **Copying.** "Write the message for the AI" first asks Python for both texts, so each Copy button copies inside its own
  click (the clipboard needs the click); where the clipboard is refused, the text is shown selected for Ctrl+C.
- **The Orchestrator's instructions.** The page remembers, in this browser only, the SHA-256 of the prompt Boss said he put in
  his Orchestrator project; while it differs, Ask shows one line with "Copy the Orchestrator instructions" and "I have updated
  them".
- **Recipe files** (`compiler/athena_recipes.py`): "Open a recipe file…" takes a .vcl, .txt, .md or Word .docx (up to 2 MB). One
  recipe is checked at once; several are listed by their GOAL with tick boxes and "Choose all". A recipe from a file that is
  not proven can still go to the AI: "Send the problems to the AI" sends it with its problems (`fix_message`) as a new turn.
- **The workbook in the message.** With a workbook chosen, its description goes below the request, under one heading, unless
  "Include my workbook's description" is unticked.
- **Save.** Each PROVEN recipe whose assumptions are ticked gets its real sheet names, "Download the macro (.bas)", the
  import steps, and "Download the practice run (.bas)" with its steps. A Workbook argument needs no name: the starter macro
  passes ThisWorkbook (ATHENA.exe gains this too). With a workbook chosen, "Make the changes on a copy" runs all the PROVEN
  recipes in order on one copy (`athena_book.apply_many`), shows what each one did and then all together, with the warnings
  to tick and one download.
- **Cancel** stops the browser's Python as before; the page then starts a fresh one and rebuilds every request from the
  actions it kept (`Wizard.restore`), so nothing pasted is lost.
- Still Phase 3: History, the practice-run check, the corpus suggestion and Help.
- Boss tried version 5 on the work PC on 18 Nov 2026: it works (D101). Phase 3 comes as version 9 (D117, D129, D143): version 6 is
  Phase 4, KGC's own documents, and version 7 is the recipe finder.

**Phase 4, KGC's own documents (version 6, D117)** (`docs/kgc-documents-plan.md` Phase 4; Boss: "Go Phase 4",
21-11-2026). Version 6 runs VCL 0.7 recipes (D109 to D116), and with it Boss pastes the 0.7 prompt into his
Orchestrator project. One PR each:

- **6a, the engine.** A recipe that is ATHENA Offline only (a DOCUMENT, or a TEST with `read=`) is proven without VBA
  when the page proves it (`athena_engine.prove(..., offline=True)`, through the wizard's runs): its checks and TESTs
  must pass, and Save offers no .bas for it. ATHENA.exe keeps refusing such a recipe at the build, with D114's and
  D115's words. The look-alike templates (`data/templates/*.xlsx` and `*.docx`) ship with the toolchain in ATHENA.exe
  and in the zip, the one part of `data/` that does (a test keeps it to that folder), so a recipe whose TESTs use a
  template FIXTURE is proven in the browser too. A workbook a recipe only reads (the `read=` one, or a DOCUMENT's) is
  loaded with Excel's saved values: `vcl_template.load(..., reading=True)` also takes shared formulas and error values,
  which a template refuses.
- **6b, a copy that keeps everything.** When no row or sheet moves (no DELETE_ROW, INSERT_ROW, SORT, DEDUPE,
  ADD_SHEET or COPY_SHEET), `athena_book` writes only the changed cells into the uploaded file's own XML: values,
  formulas, fills and number formats (a new cell style beside the cell's own), hidden rows; every other part of the
  file stays byte for byte, so pictures, print areas, page setup, merged cells, data validation, notes and charts all
  survive. Excel recalculates on opening (`fullCalcOnLoad`), and a changed formula drops the calculation chain, which
  Excel rebuilds. Otherwise, or for a cell the writer can't patch (a shared formula's first cell), today's openpyxl
  copy, with today's warnings. An uploaded workbook's merged ranges reach the interpreter, so D113's rules hold there.
  **Done (D119):** `compiler/athena_patch.py`. The sheets that change and `workbook.xml` are written again with their
  namespaces as they were (the sheet's own stays the default one); every cell, row and element the recipe left alone
  is as it was, and every other part keeps its bytes. It also falls back to the full copy when it is not sure: a sheet
  list or a cell that moved, an array formula or a shared formula's first cell among the changes, a cleared cell with
  a note or link, a row or cell without its address. In the round trip of every recipe's TESTs, 304 of the 549 copies
  come from it. `tests/test_keep_everything.py`: the WPS look-alike comes back with its pictures, print area and 97
  merged ranges, and only its four written cells differ.
- **6c, two workbooks.** "Workbook to fill" and "Workbook to read from": a recipe with a `read=` TEST asks for both, and
  its read Workbook argument is bound to the second, which is never changed.
  **Done (D120):** the first upload stays "Your workbook", the one the copy is made of; the Save step's card asks for
  "Workbook to read from (<argument>)" with its own button when a recipe reads one (`athena_book.arguments` marks it
  `reads`, by the first TEST with `read=`). `athena_book.apply_many(..., read=(bytes, name))` reads it with
  `vcl_template.load(..., reading=True)`, as Excel last saved it, binds it to that argument and never changes it; a
  formula there with no saved value stops the run in words. Without it nothing is done ("choose it under Workbook to
  read from"). `tests/test_read_upload.py`, and a page test: the new WPS filled from the old one, the page's answer
  and copy exactly normal Python's.
- **6d, Word.** For a DOCUMENT: "Choose the Word template" (.docx, up to 2 MB, with `{{fields}}` as the guide says)
  and, when it takes a Workbook, the workbook; "Fill the Word file" proves the recipe, fills the template from the
  workbook's last values saved by Excel and downloads `<template> (ATHENA yyyy-mm-dd hh-mm).docx`. A formula with no
  saved value stops the fill ("open it in Excel and save it"), never guessed; a workbook ATHENA just changed must be
  opened and saved in Excel first.
  **Done (D121):** the Save step's "Fill a Word file" card (template, one box per argument, the workbook, the AI's text),
  `athena_book.fill_document`, `athena_web.fill_document` and the worker's `fill` job; `tests/test_word_fill.py` and a page
  test that fills the look-alike estimation sheet from the look-alike workbook, the page's answer and Word file exactly
  normal Python's. The worker's list of accepted jobs lacked `fill`, so the page waited for ever; `tests/test_offline.py`
  now guards that list.
- **6e, Review and the guide.** Review lists every AI_TEXT ("written by the AI, not proven: check it") and what each
  recipe fills (cells, or the template's fields and sections). `docs/ATHENA_Offline_Guide.docx` gains the new steps and
  how Boss turns his own Word file into a template (type `{{Client}}` where the client's name goes). The version row,
  then the release `kronos-offline-v6`, and the exact clicks for the 0.7 prompt.
  **Done (D122):** `engine.summary` now says `fills` (a DOCUMENT's fields and repeated parts; for a workbook recipe the cells it
  writes by a literal address, at most 30 and then a count) and a DOCUMENT's `changes` says it changes no workbook; Review shows
  "What it fills" and, when the recipe has AI_TEXT, "Written by the AI, not proven: check it" with each sentence; the
  guide has the new sections 7 (a form from another workbook) and 8 (a Word file, and how to mark a template up), and
  the version row 6.

**Version 7, the recipe finder (D129, D130)** (Boss, 21-11-2026: "Implement the AI and give me ATHENA"; no model can
be trained or run yet, so ATHENA's own AI is the memory of D90: retrieval over our own proven recipes). In step 1 a card
"Or find a proven recipe": the person describes the job (and may have chosen a workbook), clicks "Find a proven recipe",
and sees up to five of the closest recipes from `data/library.json` (every `data/verified` pair and the three demo
recipes, never `data/eval`), each with what it does, the words it matched, what it changes and how many of its columns
the workbook has. "Use this recipe" lists, with a tick each, the column renames ATHENA is sure of (the same name written
differently, a known abbreviation, one close spelling) and the columns it can't match; "Check this recipe" renames the
ticked ones, proves the recipe again (`athena_finder.adapt`) and hands it to the wizard's `recipe` action, so Review,
Save and the copy work as for a recipe file, with "From ATHENA's library (<id>)" on Review. Nothing goes online and
nothing new is written; the page only ever sends the request and the workbook's headings to its own Python. Found by
the page test: a job field named `id` overwrote the page's own job number and the page waited for ever, so the field is
`item` and a test keeps every job free of `id`.

**Phase 3, the rest (version 9 since D143; version 8 refreshes the toolchain). All done: History (D145), the meaning check (D176), the practice-run check (D177), and the corpus suggestion and Help (D183). They are ready for BlueForce's ATHENA menu (KB-3, D178), which shows this page; no release:** History (past runs kept in this browser on this PC in IndexedDB, every read and write in
try/catch, newest first, with "Download the run record", like the runs folder ATHENA keeps; say plainly that clearing
the browser's data removes them); the practice run (download its module, and a box to paste Excel's result back for
`vcl_pilot.check`, with the verdict; done, D177: "Check a practice run" under the practice run's steps, ATHENA.exe's words); the meaning check (done, D176: ATHENA.exe's message by copy and paste, advice only); "Suggest for the corpus" (D70: downloads the candidate file for Boss to send to
Claude Code; nothing goes into `data/` from the page; done, D183: under a PROVEN request of the person's on Review, the
request exactly as it goes into the file, workbook description included, then the tick "This request, and any workbook
it describes, use invented data only", and only then "Download the file for Claude Code": one JSON file with what
ATHENA.exe's candidate folder holds, `task.txt`, `spec.vcl` and `meta.json`, plus the TEST rows. The corpus's own gates
decide, as in ATHENA.exe; a request it refuses, such as one over 1,500 characters, is said at once, before the tests'
strength is measured; not for a recipe from a file or the library, which has no request of the person's); and Help
(done, D183: a Help button at the right end of the top bar opens a panel from the right-hand side, plain HTML, so it opens
while Python is still starting; Tab reaches it, focus moves into it and stays there, Esc or Close shuts it and focus
returns; what ATHENA does, the four steps, staying safe, PROVEN, the meaning check, the practice run, History, the corpus
suggestion and Cancel, from ATHENA.exe's Help and this page; a test keeps its facts in step with the page and the engine).
**Optional local drive history (S2, D171).** On a PC with Python 3.11 or later, initialize a local
folder outside Git with `vclc drive init ROOT`. Set `ATHENA_DRIVE` to its absolute path before starting the apps.
ATHENA.exe uses its work folder unless an explicit data folder is supplied. The Windows Offline launcher
selects the Python server in drive mode. Without that setting, the usual Node, Python and PowerShell
startup order and browser history stay unchanged.

Look for “Local drive saving is on” before using the page. Wait for confirmation before closing it.
Every successful History action keeps a private run record in work\runs. A macro save also keeps the BAS.
A workbook change stores the original, changed copy, change summary and SHA256SUMS under work\books.
The folder groups changes by a hash of the original name. Only the target workbook is archived.
A read-only input and a Word template remain outside the archive. Clearing browser history leaves drive records intact.

The server accepts saves only from its own localhost page and never offers a download of archived records.
One request may carry up to 128 MiB including both workbooks, with up to 4 MiB of metadata.
If a save fails, keep the download and check local storage. An interrupted write may leave an incomplete
record. Retrying creates a separate record. No automatic cleanup runs.

**Never**, in any phase: run VBA, open Excel, change a file in place, or call the internet; the page loads only from
localhost. No change to ATHENA.exe, the Codex adapter or ATHENA.exe's release; no password page; no real KGC data in the
repo, its tests or a Claude Code session (a workbook Boss chooses stays in his browser, and the original is never
changed: D87).

Boss's whole brief, word for word, with BlueForce's original four files, is in the git history:
`docs/athena-offline-plan.md` at commit 3657aff (removed when Phase 1 landed).

## Versions

| Version | Date | Built from (main) | What changed |
| --- | --- | --- | --- |
| 1 | 14-11-2026 | `2ed9f79` | The proof: one screen that checks, tests and builds a pasted recipe in the browser, offline, with the practice example and Cancel. |
| 2 | 14-11-2026 | `988b020` | The Python server (`serve.py`) gives every connection its own thread: version 1's answers nobody while a connection is open that asks for nothing, as a browser's spare one (not seen with a real browser). One sentence of the page no longer says "this first version". The PowerShell and Node.js servers are as in version 1. |
| 3 | 16-11-2026 | `10fbdf0` | **Upload (D87):** choose a workbook (.xlsx or .xlsm) on the page, copy a description of it for the AI, and, once a recipe is PROVEN, make its changes on a copy and download it, with a warning for whatever a copy can't keep. openpyxl 3.1.5 and et_xmlfile 2.0.0 join the zip. |
| 4 | 16-11-2026 | `4c119eb` | **The wizard (D89):** 1 Ask, 2 Questions, 3 Review, 4 Save, as ATHENA.exe has them, with the AI step done by copy and paste (the message for the claude.ai Orchestrator, or with the instructions for ChatGPT or a new chat). **Recipe files:** open a .vcl, .txt, .md or Word .docx file, choose one, some or all of its recipes, and they are checked straight away. Several recipes run one after another on one copy of the workbook. The .bas and its practice run download from Save. |
| 5 | 17-11-2026 | `62d66d4` | **Cancel, made sure (D89):** "Try the practice example" shows the working panel the moment it is clicked (its file can wait behind Python's own downloads, and version 4's panel then came too late to Cancel); Cancel before the file arrives stops it, says so where Boss is, and, when it comes before ATHENA's words, loads them again (in version 4 the tips, the "never does" list and the Orchestrator line then stayed empty). Found by a CI run of version 4's page test. |
| 6 | 21-11-2026 | `95bf184` | **KGC's own documents (D117 to D122):** **a copy that keeps everything** (when no row and no sheet moves, only the changed cells are written into your file itself, so pictures, print areas, merged cells and notes stay), **two workbooks** (a recipe that reads a second workbook asks for "Workbook to read from", read as Excel last saved it and never changed), **Word** (choose a .docx template and fill it from the workbook; fields, repeated rows, columns and sections, prices as 2,89,000; a formula with no saved value stops the fill), **the AI's text marked** (Review lists every sentence the AI wrote, "not proven: check it", and what each recipe fills). Recipes for VCL 0.7 now run here; ATHENA.exe is unchanged. The old version 6 scope (History, the practice-run check, the corpus suggestion, Help) is now version 7. |
| 7 | 22-11-2026 | `2ecc140` | **ATHENA's recipe finder (D129, D130):** "Or find a proven recipe" in step 1 shows the closest of about 140 proven recipes in ATHENA's own library for the job described, with no AI chat and nothing online; "Use this recipe" changes its column names to the workbook's where ATHENA is sure (each change ticked by the person) and proves it again, then Review and Save work as for a recipe file. The old version 7 scope (History, the practice-run check, the corpus suggestion, Help) is now version 8. |
| 8 | 26-11-2026 | `3037f4d` | **Today's toolchain and prompt, no new screens (D143):** recipes may pass a sheet whose name has spaces in quotes, `'Enq Summary'`, and a Word recipe may leave a repeated part out with `from=[]` (D138); a Word recipe that declares an argument it never reads is refused (D139); the recipe finder knows KGC's shop words from the glossary (D134) and its library has KGC's own document jobs from batch 9: WPS forms, the estimation workbook, the enquiry register and the proposal in Word (D140); the prompt to copy into the AI chat is today's, with hard rule 25's new lessons (D142). |
| 9 | 27-11-2026 | (added after the release) | **History (D145):** a History card at the bottom of step 1 lists the macros you saved, the copies you made and the Word files you filled in this browser on this PC, newest first, with "Download the run record" (the request and the recipe, never a file) and "Clear the history". Where the browser keeps nothing, the list lasts until the page is closed and says so. **The meaning check (D176):** under a PROVEN recipe, "Copy the meaning check" copies ATHENA.exe's own message for a new AI chat, and "Read the answer" shows MATCH or MISMATCH with the reasons, as advice that changes nothing. **The practice-run check (D177):** under the practice run's steps, paste what Excel wrote in column A of the sheet ForgePilot and "Check the practice run" says, in ATHENA.exe's words, whether Excel gave the same answers as the practice tests, with the differences if not. |

Each copy is the release `athena-offline-v<N>`, and its SHA-256 is on its release page and in the `.sha256.txt`
beside the zip:

| Version | SHA-256 of the zip |
| --- | --- |
| 1 | `8bc0685b19bad6bce4c0042e628bcb589deda223133acf059a84e7a3b890b8a1` |
| 2 | `c3b484e1569e76750516432109a3ff0724fac927a2f11d5cdd3f0c65a16eaf8f` |
| 3 | `32d694d4070ca3f3cc3db2edcc3eb86b972a4b84275b76b149cc53095fb04bfc` |
| 4 | `46f5f8a77493424119973576583b45b5768571e3978fb18997aecb1669088aaf` |
| 5 | `79fdb69cb426d925fb0b8814b821f7ec5bc5855dc69664994dba6827b6beca77` |
| 6 | `d4e1fa22d068c23dbdb71cafa728f3503e9083c476a25ba50f02deaf6d1212b7` |
| 7 | `fd8bbc8d6058dfb57488fb5af1cd765364eb63b21b5855deb6ec66483a5321b0` |
| 8 | `d5578d8805c58d7a77a648ac84591f9fa29d9ac395074a1fd5f082a1aff22b1d` |

For each, a second build of the same commit on another machine gave the same bytes, and the zip downloaded from the
release with no sign-in passed every offline test with skipping forbidden.
