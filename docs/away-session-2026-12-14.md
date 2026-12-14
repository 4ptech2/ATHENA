# ATHENA away session: KB-2 onward (written 14 Dec 2026)

This file has two parts. **Part A is for Boss:** how to set up the session and hand its work back. **Part B is for the Claude
Code session on the web** that does the work. The same file is in the repo as `docs/away-session-2026-12-14.md`.

---

## Part A: for Boss

### Before the session (once)

1. Done: Boss made the repo **https://github.com/4ptech2/ATHENA** and chose to make it **public** (14 Dec 2026). Anyone can read
   everything in it, so it holds ATHENA's code and invented data only, as the old public repo did.
2. Claude on this PC pushes ATHENA's `main` there, and nothing else.
   - Expected: Claude answers with the commit it pushed.
3. On claude.ai/code: choose the repo **4ptech2/ATHENA**. If it is not listed, click to give the Claude GitHub app access, and add
   that one repo.
   - Keep the environment's network on the default ("Trusted"), so it can install the pinned Python packages.
4. Paste this one line as the first message:

   > Read `docs/away-session-2026-12-14.md` and follow Part B. Start with W1.

### After the session

5. When it says it is done, tell Claude on this PC: **"the away session is done"**. Claude fetches its `claude/` branches from
   4ptech2/ATHENA, reviews them, runs every check on this PC, and merges them locally, as usual.
6. The repo stays as it is. Claude on this PC does not push anything else there without your word.

---

## Part B: for the Claude Code session on the web

### B1. Who you work for

- **Boss** owns this project. Call him Boss, write in plain, short words, and explain any choice you make in one line.
- **Claude on Boss's PC** reviews your work tomorrow, runs the checks on Windows, and merges it there. You never merge.
- Read `CLAUDE.md` first. Where this file and `CLAUDE.md` differ, this file wins for this session.
- When something needs Boss's decision, pick the more careful choice, write it in `DECISIONS.md` and in your report, and carry on.
  Do not wait for answers: Boss is not watching this session.

### B2. Rules (all of them, every time)

- **This repo is public.** Every commit and branch you push can be read by anyone at once, and cannot be taken back. Nothing
  private goes into it: no real names, numbers, documents, paths of real files, passwords or keys.
- **Git.**
  - Work on the branches named below, each started from the previous branch's tip, and push only those `claude/` branches.
  - **Never push to `main`. Never open a pull request.** If the tool offers one, decline it. Never merge, rebase or force-push `main`.
  - Never publish anything or make a release.
  - End every commit message with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- **Data.**
  - Invented data only, in tests and examples. Never real names, workers, documents or CVs.
  - **Never open `samples/kgc/`.** Leave out `tests/test_fill.py` and `tests/test_samples.py`, which read those files (B5 shows how).
- **AI.**
  - No live AI calls. Use the fake AI the tests already use, and never run `claude`, Codex or any model.
- **Installs.**
  - You may install, in this cloud machine only, the exact pinned versions in `requirements.txt`, `requirements-reader.txt` and
    `packaging/offline_test/` (if pinned there).
  - The Offline tests may download the files `packaging/offline_pins.json` lists; each one must match its SHA-256.
  - For the page's browser tests: `python -m pip install --require-hashes -r requirements.txt -r packaging/offline_test/current.txt`,
    then `python -m playwright install chromium` (the browser that pinned Playwright names).
  - Install nothing else. If something needs another package, write it down instead.
- **Tests.**
  - Never weaken a test, a check or a threshold to get to green.
  - Write the tests first where you can.
- **Decision numbers.**
  - **D181 to D184 are yours**, one per piece of work (below).
  - Append each as a row at the end of `DECISIONS.md`, in that file's style (it uses Windows line endings: keep them).
  - Do not use any other number.
- **Docs.**
  - With each piece, update `CLAUDE.md` item 10 (one or two sentences).
  - Edit sections 1 to 12 of `docs/kgc-athena-context.md` only by hand where needed.
  - Then run `python compiler/gen_context.py`.

### B3. Where things stand

- ATHENA is a VBA macro maker and a CV and document reader for KGC (see `CLAUDE.md`). It was called KRONOS until 14 Dec 2026 (D179).
- **ATHENA inside BlueForce** (D178): every computer that installs BlueForce gets ATHENA built in. BlueForce is a separate app whose
  code is *not* in this repo. The contract between them is `docs/athena-component.md`. Read it fully.
- **KB-1 is done** (D180):
  - `packaging/build_component.py` makes `athena\`, ATHENA's private runtime: a trimmed 64-bit Python 3.11.9, Tesseract, this repo's code at a
    commit, licences and `MANIFEST.json`. It is about 105 MB and 1,143 files.
  - `packaging/check_component.py` runs it with the computer's own Python and Tesseract hidden.
  - Both need Windows and the real installs, so here you only run their unit tests (`tests/test_component_build.py`), which use fakes.
- Inside the runtime:
  - The app is `athena\app\` (a `git archive` of `compiler/`, `reader/`, `vcl/`, `vba/ForgeLib.bas`, `data/library.json`,
    `data/domain`, `data/templates`).
  - Python is `athena\python\python.exe`, run with `-I -B`.
  - `cv_text.runtime_folder(folder)` is true when `folder/MANIFEST.json` says `"component": "ATHENA"`.
- **What BlueForce does today** (facts from Boss's PC; you cannot see this code):
  - BlueForce on Boss's PC is an Electron 45 window (Node 22). It starts a small Node launcher (`launcher.mjs`) that serves the
    password page on `127.0.0.1:5183` and the BlueForce app on `127.0.0.1:5182`.
  - The launcher starts ATHENA's reader only if a `service.json` file names a Python. It runs that system Python, with **no key**,
    and its log goes to a file. It kills the child when the launcher exits.
  - The Digitize page calls `http://127.0.0.1:5185` straight from the browser.
- **BlueForce's network app** (in the BlueForce repo) is Electron **22.3.27 (Node 16)**. It is the version planned for other PCs and for
  the office server.
  - The office server runs an **older Windows Server** that Python 3.11 does not support, and the plan also lists some **32-bit
    Windows 7** clients. Write the server's exact version in no file: this repo is public.
  - Updates are planned as UP-2 to UP-4:
    - UP-2: a locked update zip with a manifest of SHA-256 hashes.
    - UP-3: the server installs it, swapping `app` and `app-previous` with a health check and rollback.
    - UP-4: PCs download the new client from the server into `%LOCALAPPDATA%\BlueForce\app-new`, check hashes, swap, restart, and
      roll back if the new version has not started within 60 s.
- **A known clash for you to design around:** the private runtime is 64-bit Python 3.11, and Python 3.11 needs **64-bit Windows 8.1 or
  later**. It cannot run on the office server or on 32-bit Windows 7.

### B4. The work, in order

Do W1 to W4 in this order. Each is its own branch, started from the previous branch's tip, so that `DECISIONS.md` rows never
clash. After each piece: run its tests, read your own diff, commit, push the branch, and go on.

#### W1. The document filer refuses ATHENA's own folder (branch `claude/kb4-filer-guard`, D181)

- **What:** `reader/doc_files.py`, in `_apply` (about line 390), keeps filed documents out of the repo (`forbidden = {REPO}`). It
  does not keep them out of `athena\`, which an update replaces.
- **Fix:** do what `reader/cv_read.py` `outside_repo` does since D180. When `cv_text.runtime_folder(REPO.parent)` is true, refuse an
  output folder at or inside `REPO.parent` as well. Use the same plain-words message style.
- **Tests:** add them beside the existing `docs-apply` tests in `tests/test_cv_reader.py`, with invented files in a temp folder:
  - output inside a fake `athena\` that has `MANIFEST.json` is refused;
  - the same folder without the manifest is allowed;
  - a folder outside it is allowed.
- **Done when:** the tests pass, and D181 is written.

#### W2. KB-2, ATHENA's side of "one start" (branch `claude/kb2-start`, D182)

The goal of KB-2 (from the plan): *BlueForce opens with ATHENA healthy; a call without the key is refused; closing BlueForce stops
ATHENA.* BlueForce's own wiring is done on Boss's PC tomorrow. You build everything ATHENA owns, so that tomorrow's wiring is a
few lines.

**(a) `/health` says what this ATHENA is.**
- `docs/athena-component.md` says `/health` "will also list ATHENA's commit and which abilities this copy has". Build it in
  `reader/cv_service.py`:
  - `"commit"`: from `MANIFEST.json` when running inside the runtime (`cv_text.runtime_folder(cv_read.REPO.parent)`). Otherwise
    `git rev-parse HEAD` if git answers quickly, else `null`. Never fail `/health` over this.
  - `"abilities"`: the built ones, `["cv-reading", "copies"]`. Name the planned ones in the docs: `"documents"` (KB-4) and `"macro"`
    (KB-3).
- These fields are added, nothing changes, so **API stays 4**. Say so in `docs/cv-reader-service.md` and in the contract.
- Mark the line in `docs/athena-component.md` as built.
- `tests/test_athena_component.py` keeps the contract and the service in step: run it. Add service tests where the existing
  `/health` tests are (`grep -rn "health" tests/test_cv_reader.py`). That file's tests use invented data and are allowed. Some of
  them skip without Tesseract here; that is fine.

**(b) `blueforce/athena_start.mjs`: the start module BlueForce will load from `athena\app\blueforce\`.**
- A new top-level folder, `blueforce/`, for code BlueForce loads from ATHENA.
- Write it as an ES module using **Node built-ins only**, no npm packages and no `fetch`, so it runs on **Node 16** (Electron 22) and
  **Node 22** (Electron 45). Use `http`, `crypto`, `fs`, `path` and `child_process`.
- Exports:

  - `startAthena(options)` returns a promise of an `athena` object. It never throws for an expected problem; it reports it.
    - **Options:**
      - `athena`: the path of the `athena\` folder;
      - `data`: this computer's ATHENA data folder;
      - `root`: the worker documents folder (optional);
      - `origin`: BlueForce's page origin (optional);
      - `port` (default 5185);
      - `keyFolder`: where the key file goes (default `%LOCALAPPDATA%\BlueForce\athena` on Windows, `~/.blueforce/athena` elsewhere);
      - `log`: the log file path;
      - `waitMs` (default 30000);
      - `apis`: the API versions this BlueForce knows (default `[4]`);
      - `python`: **tests only**; it replaces `athena\python\python.exe`.
    - **The object:**
      - `state`, which is one of `ready`, `missing`, `too-old`, `stranger` or `failed`;
      - `reason`, in plain words, without file contents;
      - `health`, the last `/health` answer;
      - `adopted`, true when it found its own earlier ATHENA still running;
      - `headers()`, which gives `{"X-Reader-Token": key}`;
      - `proxy(req, res)`;
      - `stop()`.
  - **The steps, in order:**
    1. **Is ATHENA there?** `athena/MANIFEST.json` must say `"component": "ATHENA"`, and the Python and
       `app/reader/cv_service.py` must exist. If not, the state is `missing` and nothing starts. BlueForce keeps working without
       ATHENA.
    2. **Folders.** Refuse a `data` or `root` folder at or inside `athena\`, with state `failed`. An update replaces `athena\`.
    3. **One copy.** If something already answers `GET /health` on `127.0.0.1:<port>`, read the run file
       (`<keyFolder>/athena-run.json`: `pid`, `port`, `keyFile`, `started`) and ask again with that key.
       - A 200 with a known API means ATHENA *adopts* it: state `ready`, `adopted` true.
       - Anything else means state `stranger`, with the reason "Something else is using port 5185". Nothing is started.
    4. **A fresh key.**
       - Make 32 random bytes as hex and write them to a new file in `keyFolder`. Create the folder with mode 0o700 and the file
         with flag `wx` and mode 0o600.
       - On Windows, `%LOCALAPPDATA%` is readable only by this user; say in the docs that KB-5 may tighten it with `icacls`.
       - The key never goes into a log, a reason or the run file (the run file names the key *file*).
    5. **Start.**
       - Run `<python> -I -B <athena>/app/reader/cv_service.py --data <data> --port <port> --token-file <keyfile>`, adding
         `--root` and `--allow-origin` when given. Read `cv_service.py`'s options and follow them exactly.
       - Use `cwd` = `data` and `windowsHide: true`, not detached.
       - **stdout and stderr go to the log file opened for appending, never a pipe.** A full pipe once stopped a server here.
       - The environment is this process's, without `PYTHONHOME`, `PYTHONPATH`, `TESSDATA_PREFIX` and `TESSERACT_EXE`. Compare
         names without case on Windows.
    6. **Healthy before use.** Ask `/health` with the key until `waitMs` runs out, checking each time that the child is still
       running.
       - A 200 whose `api` is in `apis` means `ready`; then write the run file.
       - Another API means `too-old`, and it stops the child.
       - The child ends means `failed`; the reason gives the exit code and the log's path, not its lines.
       - Time runs out means `failed`, and it stops the child.
  - **`stop()`** ends the child by **PID**: on Windows `taskkill /PID <pid> /T /F`, never by name (Claude's own programs share names).
    Elsewhere it uses `child.kill()`. It waits up to 10 s, then removes the key file and the run file. Calling it twice is fine.
    - Also export `stopOnExit(athena)`, which stops ATHENA on the process's `exit` (synchronously, `spawnSync` for taskkill).
  - **`proxy(req, res)`** is the recommended way for BlueForce's page to reach ATHENA, so the key never reaches the page.
    - BlueForce's own server (5182) will send `/athena/<call>` to it, and it forwards to `127.0.0.1:<port>/<call>` with the key.
    - **Only the contract's built calls are forwarded:** `GET /health`, `POST /read`, `POST /checked`, `POST /fill/xlsx` and
      `POST /fill/docx`. Anything else gets a 404.
    - It removes any incoming `X-Reader-Token`, `Cookie` and `Authorization`, and sets `Host` as the service expects.
    - Check how `cv_service.py` treats `Origin` and `Host` and make the proxy's requests pass its checks *honestly*: do not weaken
      the service.
    - Keep the service's body-size limit. Stream the answer back.
    - When ATHENA is not `ready`, answer 503 with `{"error": "<plain words>"}`.
- **Tests:** `tests/node/athena_start.test.mjs`, run with `node --test tests/node/`. Also write a Python wrapper,
  `tests/test_athena_start.py`, that runs it when `node` is installed and skips with a reason otherwise, so the five checks include
  it.
  - Use a **fake ATHENA**: a temp folder with a `MANIFEST.json`, an `app/reader/cv_service.py` file, and the `python` option pointing at
    this machine's Python running `tests/node/fake_athena.py`.
    - The fake is a small stdlib server that honours `--port` and `--token-file`. It answers 401 without the key, and reports the
      environment it was started with.
    - Its behaviour is set by an environment variable: slow start, wrong API, exit at once, never healthy.
  - Cover:
    - `missing`;
    - data inside `athena\` refused;
    - `ready` with 401 without the key and 200 with it;
    - `stranger`, with nothing started;
    - adopting an earlier run;
    - `too-old`, stopped;
    - an early exit;
    - a timeout, stopped;
    - `stop()` removes the key and the run file, and the child is gone;
    - the four variables are not passed on;
    - the log is a file;
    - the proxy: the allow-list, the key added, incoming key headers removed, 404 and 503.
  - Also run it once against the **real** `reader/cv_service.py` with this machine's Python, if its imports work here (skip with the
    reason if not).

**(c) It travels in the runtime.**
- Add `"blueforce"` to `APP_PATHS` in `packaging/build_component.py`, so the module lands in `athena\app\blueforce\`.
- Keep `NEVER` as it is. Update `tests/test_component_build.py`'s expectations.

**(d) Docs.**
- `docs/athena-component.md` "How BlueForce starts it": BlueForce loads `athena\app\blueforce\athena_start.mjs`. Describe the
  states, the run file, the proxy at `/athena/`, and that `--allow-origin` is no longer needed once the page goes through the proxy.
- List the BlueForce-side changes for tomorrow in a short "What BlueForce changes (KB-2, on Boss's PC)" list:
  - the launcher calls `startAthena`, then `stopOnExit`;
  - the app server routes `/athena/*` to `proxy`;
  - the Digitize page calls `/athena/read` instead of `127.0.0.1:5185`;
  - BlueForce shows ATHENA's state and version.
- **Done when:** the Node tests and the Python tests pass, the contract test passes, and D182 is written.

#### W3. KB-3 parts: Help and "Suggest for the corpus" in the macro maker (branch `claude/kb3-help-suggest`, D183)

- **Why here:** ATHENA Offline version 9 still lacks two parts, the corpus suggestion and Help (`docs/athena-offline.md`, Phase 3).
  D178 moves them into BlueForce's ATHENA menu, which will show the same page (`web/`) with the private Python behind `POST /macro`
  instead of Pyodide (KB-3). So build them **in `web/` and `compiler/athena_web.py`**, with the Python side written as plain
  functions that need no browser, so both Pyodide today and `/macro` tomorrow can call them.
- **Help.**
  - A Help panel on the page, in plain words: what ATHENA does; the four steps (Ask, Questions, Review, Save); practice requests use
    invented data only; a real workbook never leaves this computer and the original is never changed; what "proven", the meaning check
    and the practice run mean; and where History is kept.
  - Take the facts from ATHENA.exe's Help (`app/athena_dialogs.py`, `HelpDialog`), `docs/athena-app-guide.md` and
    `docs/athena-offline.md`. Do not invent features.
  - Keep the page's look (`web/styles.css`), make it keyboard-usable, and let it open from the right-hand side where History is.
- **Suggest for the corpus** (D70; ATHENA.exe has it: `compiler/athena_engine.py` `suggest`, `app/athena_controller.py` `suggest` with
  its invented-data tick).
  - On the page it offers, after a PROVEN recipe, a download of the candidate file for Boss to give Claude Code. Nothing goes into
    `data/` from the page.
  - The person must tick "this request uses invented data only" first, as in ATHENA.exe. Without the tick, no file.
  - The file holds what ATHENA.exe's candidate folder holds (the request, the recipe, the checks' results), as one file.
- **Tests:**
  - Python unit tests for the new `athena_web.py` functions (find the existing ones with `grep -rln athena_web tests/`).
  - If the page's browser tests can run here with pinned tools (`packaging/offline_test/`), add cases. Otherwise say plainly in
    the report that the page was not tried in a browser.
  - Do not change Pyodide's version, the pins, or the servers in `offline/`.
- **Docs:** `docs/athena-offline.md` Phase 3 (both parts done, D183) and `docs/athena-component.md` (they are ready for the ATHENA
  menu). **Do not** make a release or change the published version list.
- **Done when:** the tests pass, and D183 is written.

#### W4. Designs for KB-5, KB-6 and KB-7 (branch `claude/kb5-7-design`, D184, docs only)

- Write `docs/athena-in-blueforce-later.md`: one section per step, each with *what*, *which BlueForce* (the taskbar app on Boss's PC
  or the network app on other PCs and the server), *steps*, *done when*, *tests*, *risks*, and *questions for Boss* (numbered, each
  with your recommendation).
  - **KB-5, the package:** BlueForce's build makes one folder (the app, the launcher, `athena\`) that starts with no Node or Python
    installed. Cover:
    - where `athena\` sits;
    - how its `MANIFEST.json` is checked at start (cheap: sizes; full: hashes, when);
    - the key folder's permissions;
    - where ATHENA's data folder lives, beside BlueForce's data and never inside `athena\`;
    - and that the package holds no real data.
  - **KB-6, a clean computer:** how to prove all four abilities on a PC or Windows user with no Python, Tesseract or Node. Compare a
    second PC, a new Windows user, and Windows Sandbox (turning Sandbox on needs Boss's yes), and write the test steps with sample
    data only.
  - **KB-7, updates:** ATHENA travels inside UP-2 to UP-4, so an update replaces BlueForce and `athena\` together and can be undone.
    Cover:
    - the manifest in the update zip;
    - stopping ATHENA before the swap;
    - the health check after it (`/health` with the key, and the `commit` from W2);
    - rollback;
    - and that ATHENA's data folder is never touched.
  - **The Windows-version clash (must be answered):** the runtime needs 64-bit Windows 8.1 or later. It cannot run on the office
    server (an older Windows Server) or on 32-bit Windows 7 clients. Lay out the choices for Boss with a recommendation:
    - ATHENA's abilities only on 64-bit Windows 10 or later PCs, and BlueForce elsewhere works on without them;
    - or move the server to a newer Windows first (already a recorded risk in the master plan);
    - or another way you find.
    - Do not choose an older Python: Python 3.8 is the last for Windows 7 and gets no fixes.
- **Done when:** the file is written and linked from `CLAUDE.md` item 10, and D184 is written (a design, no code).

### B5. The checks (run them before pushing each branch; all must pass)

```
python -m pip install --require-hashes -r requirements.txt      # once; also requirements-reader.txt if its pins have hashes
python tests_scoped.py                                           # the unit tests without test_fill and test_samples (below)
python compiler/validator.py specs/*.vcl
python compiler/vclc.py all specs/*.vcl -o dist
python compiler/gen_semantics_doc.py --check
python compiler/gen_context.py --check
node --test tests/node/                                          # from W2 on
```

- `tests_scoped.py` is a scratch file: keep it **outside the repo** (for example `/tmp/tests_scoped.py`) and run it from the repo
  root with `python /tmp/tests_scoped.py`.

  ```python
  import sys, unittest
  EXCLUDE = {"test_fill", "test_samples"}
  def flat(s):
      for t in s:
          if isinstance(t, unittest.TestSuite):
              yield from flat(t)
          else:
              yield t
  suite = unittest.defaultTestLoader.discover("tests")
  kept = unittest.TestSuite(t for t in flat(suite) if t.__class__.__module__.split(".")[-1] not in EXCLUDE)
  res = unittest.TextTestRunner(verbosity=1, stream=sys.stderr).run(kept)
  print(f"run {res.testsRun}, failures {len(res.failures)}, errors {len(res.errors)}, skipped {len(res.skipped)}")
  for t, _ in res.failures + res.errors:
      print("PROBLEM", t.id())
  sys.exit(0 if res.wasSuccessful() else 1)
  ```

- **What to expect here:**
  - Skips for missing Tesseract, Windows-only tests, and the live-Claude tests are normal: list each skip reason with its count in
    your report.
  - `vclc all` must not change `dist/forge_module.bas`, `dist/forge_selftest.bas` or `dist/forge_pilot.bas`. If git shows them
    changed only in line endings, run `git checkout -- dist`.
  - A failure that is not yours, that is, one that also fails on `main` before your change: do not fix it in passing. Write it in
    the report.

### B6. The hand-back

- **Last commit, on the W4 branch:** `docs/away-session-report.md`, containing:
  - for each branch: its name, its tip commit, and what it does in two lines;
  - the checks' counts on the W4 branch (tests run, failures, errors, skips by reason; the validator, vclc and the two `--check` lines);
  - what you could not run here, and why (Windows, Tesseract, a browser);
  - the decisions you made on your own;
  - your questions for Boss, each with a recommendation;
  - and at most five risks.
- Push all four branches, and say in your last message: **"Done. Four branches pushed: …"** with their names and tips.
- If you stop early (time or a blocker), push what you have, write the report with what is left, and say so plainly.
