# The away session's report (14 and 15 Dec 2026)

This report is for Boss, and for Claude on Boss's PC, who reviews and merges this work.

Claude Code on the web did W1 to W4 of `docs/away-session-2026-12-14.md`, on the public repo `4ptech2/ATHENA`.

- Each piece is on its own branch, started from the previous branch's tip.
- Nothing was pushed to `main`, no pull request was opened, and nothing was released.
- Every test and example uses invented data. `samples/kgc/` was never opened.
- The session ran past midnight, so D184 and this report are dated 15 Dec 2026.

## The four branches

| Branch | Tip | What it does |
| --- | --- | --- |
| `claude/kb4-filer-guard` | `a514614` | W1 (D181). The document filer refuses an output folder inside `athena\`, which an update replaces. It is tested with invented files in a fake `athena\` |
| `claude/kb2-start` | `0bb2f17` | W2 (D182). `blueforce/athena_start.mjs` starts ATHENA with a fresh key, adopts its own earlier copy, proxies the page's calls so the key stays out of the page, and stops it. `/health` adds `commit`, `abilities` and `pid`, and `--parent-pid` stops ATHENA when BlueForce's launcher dies |
| `claude/kb3-help-suggest` | `270809e` | W3 (D183). Help and "Suggest for the corpus" on the macro maker's page. Suggest is plain Python, so the ATHENA menu's `POST /macro` can call it as it is |
| `claude/kb5-7-design` | this report's commit (the design is `b9cdbb7`, with a one-sentence fix in `969894a`) | W4 (D184). `docs/athena-in-blueforce-later.md`: the designs for KB-5 to KB-7, and the Windows clash answered (ATHENA only on 64-bit Windows 10 or later PCs). Then this report |

Each branch holds the ones before it. Merging `claude/kb5-7-design` brings all four; or merge them in order, W1 first.

## The checks on the W4 branch

They ran at `b9cdbb7`. The two commits after it, a one-sentence fix in the design and this report, change only docs.

- **The unit tests** (`tests_scoped.py`: all of `tests/` but `test_fill` and `test_samples`):
  1,204 run, 0 failures, 0 errors, 18 skipped, in 7 minutes 15 seconds. The skips, by reason:
  - 5: Windows junction;
  - 4: set ATHENA_LIVE_CLAUDE=1 with the Claude Code CLI installed (no live AI here, by the rules);
  - 3: needs Tk and a display (ATHENA.exe's window; CI runs them under xvfb-run);
  - 3: pypdfium2 or Tesseract is not installed (Tesseract is not here);
  - 1: Windows batch entry point;
  - 1: a Windows Python;
  - 1: PDF reader or OCR unavailable (Tesseract).
- **`python compiler/validator.py specs/*.vcl`:** 12 files checked: 0 errors, 1 warning. The warning is task_04's 48 OP lines
  (V053), as on main.
- **`python compiler/vclc.py all specs/*.vcl -o dist`:** ALL STAGES PASSED, and `dist/` is unchanged.
- **`python compiler/gen_semantics_doc.py --check`:** `docs/vcl-semantics.md is up to date`.
- **`python compiler/gen_context.py --check`:** `docs/kgc-athena-context.md is up to date (846,960 bytes)`.
- **Node:**
  - Node 22.23.5, `node --test tests/node/athena_start.test.mjs`: 19 tests, 19 pass, 0 fail, 0 skipped.
  - Node 16.17.1 (Electron 22's Node), `node --test tests/node/`: passes. It was downloaded into the session's scratch folder only
    and checked by its SHA-256 (Boss allowed this).
  - Node 16.17's runner counts a file as one test, so the file was also run directly (`node tests/node/athena_start.test.mjs`):
    19 tests, 19 pass, 0 fail, 0 skipped.
  - The unit tests above also run the Node suite on both versions (`tests/test_athena_start.py`, with `ATHENA_NODE16`).
- **The brief's `node --test tests/node/` fails on Node 22,** before any test runs, with "Cannot find module '.../tests/node'". Node 22
  takes a folder given to `--test` as a file. It works on Node 16. Use the file form above.
- **For comparison:**
  - `main` (`99246bb`) before any change: 1,175 run, 0 failures, 0 errors, 19 skipped. That is the same seven reasons, plus
    "Playwright is not installed".
  - W1: 1,176. W2: 1,188, still with that skip.
  - W3: 1,204, with 18 skipped. Pinned Playwright 1.64.1 was installed from `packaging/offline_test/`, so the page's browser tests
    ran, with this machine's Chromium.
- **`test_samples`' second test** (no code, test or data file names `samples/kgc`) was done as a grep instead, without opening the
  folder: none does.

## What could not run here, and why

- **Windows** (this machine runs Linux):
  - taskkill by process number;
  - `--parent-pid`'s watch through a Windows handle;
  - junctions, and a name's case;
  - the KB-1 builder and `packaging/check_component.py`, which need Windows and the real Python and Tesseract installs;
  - the 7 Windows skips above.
- **Tesseract** is not installed, and nothing else could be installed. The OCR tests are the 4 OCR skips above.
- **Old browsers.** The page ran in this machine's Chromium 158, through pinned Playwright. It was not tried in Chromium 109 or
  Firefox 115 (CI's old-browser jobs) or on Windows.
- **Electron and BlueForce.** There is no Electron here, and BlueForce's code is not in this repo. The start module ran on plain
  Node 22 and Node 16.17.1, not inside Electron 45 or 22.
- **A live AI** was never run, by the rules (4 skips).
- **ATHENA.exe's window:** there is no display here (3 skips; CI runs them).
- **`tests/test_fill.py` and `tests/test_samples.py`** were left out, as the brief says.

## The decisions I made on my own

Each is also in its D row.

- **W1 (D181).** The filer's refusal names no folder, like all the filer's messages (row numbers only).
- **W2 (D182):**
  - `/health` also gives `pid`, so BlueForce stops an adopted ATHENA only after ATHENA itself names its process with the key;
  - `abilities` lists `copies` only when the copies work;
  - `stopped` is the state after `stop()`;
  - the proxy checks the page's Host and Origin itself, and calls ATHENA with no Origin. It never forges one, so the service is not
    weakened;
  - `--parent-pid` is optional in the service, and `startAthena` always sends it;
  - a connection not taken within a second counts as a free port.
- **W3 (D183):**
  - the corpus's rule for a request is one function, `vcl_corpus.plain_text`, with the same words;
  - the page says a refusal at once (`suggest_refused`), so nobody waits a minute of measuring for a sure "no";
  - the corpus's plain-words messages moved into `athena_engine.py`, so ATHENA.exe and the page say the same;
  - Suggest is on Review only, one tick per request;
  - History stays at the bottom of the page, where it is; the brief had it on the right.
- **W4 (D184):**
  - two new states, `unsupported` (an old or 32-bit Windows) and `damaged` (not whole), rather than `missing`;
  - BlueForce treats every state but `ready` as "no ATHENA" and shows the reason;
  - ARM PCs count as unsupported until one is tried;
  - one client package for every PC;
  - the package scan uses an allow-list and a deny-list;
  - a separate module, `blueforce/athena_update.mjs`, for the updater;
  - `stranger` after an update does not roll back.
- **All:** `DECISIONS.md` keeps the line endings git holds it with (LF: no carriage returns in the committed file). The brief says it
  uses Windows line endings, which is what a checkout on Windows shows; git sees the same content.

## Questions for Boss

`docs/athena-in-blueforce-later.md` has 12, each with a recommendation. These come first, because the next work waits on them:

1. **KB-6.** May Windows Sandbox be turned on, on your PC? It needs an administrator and a restart. *Recommendation:* yes. It is the
   cleanest test, and it repeats with nobody clicking.
2. **The clash.** May I ask IT, through you, for a list of BlueForce's PCs with their Windows version and whether each is 32-bit or
   64-bit? The list stays outside the repo. *Recommendation:* yes.
3. **KB-5.** Should every PC get the same package, `athena\` included, even old PCs that cannot run it (about 105 MB)?
   *Recommendation:* yes.
4. **KB-5.** Should ATHENA's data folder be backed up with BlueForce's data? *Recommendation:* yes.
5. **KB-7.** Should each update carry all of ATHENA at first, rather than only the changed files? *Recommendation:* yes.
6. **KB-7.** If only ATHENA fails its check after an update, should the PC roll back both? *Recommendation:* yes.
7. **W3.** "Suggest for the corpus" is on Review only, while ATHENA.exe also has it on Save. Should it stay so? *Recommendation:* yes,
   one tick per request.

## Risks

1. **Windows-only paths are unproven** until Claude on Boss's PC runs the tests there: taskkill, the launcher watch's handle,
   junctions, and a name's case.
2. **Electron's own Node may differ** in small ways from plain Node 16.17.1 and 22. It is first proven when BlueForce loads the start
   module (KB-2's wiring).
3. **The page is unproven in Chromium 109 and Firefox 115** until CI's old-browser jobs run on this code.
4. **Many corpus suggestions that carry a workbook description will be refused** by the 1,500-character gate, which Boss kept. They
   are refused at once, in plain words.
5. **Merging.** If Boss's `main` has moved since `99246bb`, the last rows of `DECISIONS.md` (D181 to D184) and CLAUDE.md item 10 may
   need merging by hand.

## For Claude on Boss's PC

- **Merge** the branches in order, W1 to W4, into local `main` with `--no-ff` (CLAUDE.md's local-only rule).
- **Run on Windows:**
  - all five checks, with `test_fill` and `test_samples` included;
  - `node --test tests\node\athena_start.test.mjs` on Node 22;
  - Electron 22's Node 16 through `ATHENA_NODE16`;
  - a fresh `build_component.py` build, which now carries `blueforce\`, then `check_component.py`.
- **Wire BlueForce** for KB-2: `docs/athena-component.md`, "What BlueForce changes".
- **Left alone here, because it is outside item 10:**
  - CLAUDE.md line 303 still says Offline version 9's "next the corpus suggestion and Help", and both are done (D183);
  - CLAUDE.md's repo layout lacks `blueforce/` and `tests/node/`.
