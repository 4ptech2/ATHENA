# The away session's report (14 and 15 Dec 2026)

This report is for Boss, and for Claude on Boss's PC, who reviews and merges this work.

Claude Code on the web did W1 to W4 of `docs/away-session-2026-12-14.md`, on the public repo `4ptech2/ATHENA`.

- Each piece is on its own branch, started from the previous branch's tip.
- Nothing was pushed to `main`, no pull request was opened, and nothing was released.
- Every test and example uses invented data. `samples/kgc/` was never opened.
- The session ran past midnight, so D184 and this report are dated 15 Dec 2026.

## Hand-back steps for Claude on Boss's PC (16 Dec 2026): start here

These steps replace the two "For Claude on Boss's PC" lists below where they differ. **Boss's choices (16 Dec 2026):**

- merge into local `main` and push nothing to GitHub, `main` included;
- ask Boss the open questions only when the next work needs an answer, one at a time, each with its recommendation;
- after the merge and the checks, report to Boss and stop.

**1. Fetch** the five branches, without touching local `main`:

```
git fetch https://github.com/4ptech2/ATHENA "refs/heads/claude/*:refs/remotes/away/claude/*"
```

Each branch holds the ones before it. Each tip must be the commit below; the message Boss pasted names the same commits,
and the last one, which holds this section. If a tip differs, stop and tell Boss.

| Order | Branch | Tip | Decision | What |
| --- | --- | --- | --- | --- |
| 1 | `claude/kb4-filer-guard` | `a514614` | D181 | W1: the document filer refuses `athena\` |
| 2 | `claude/kb2-start` | `0bb2f17` | D182 | W2: KB-2's start module, `/health`'s commit and abilities |
| 3 | `claude/kb3-help-suggest` | `270809e` | D183 | W3: Help and "Suggest for the corpus" on the macro maker's page |
| 4 | `claude/kb5-7-design` | `4c6472b` | D184 | W4: the KB-5 to KB-7 designs and this report |
| 5 | `claude/ready-check` | in Boss's message | D185 | the work-ready check |

**2. Before merging, check two things:**

- `git log --oneline 99246bb..main`: has local `main` moved since `99246bb`, the copy pushed on 14 Dec? If it has, expect
  conflicts in `DECISIONS.md`'s last rows and in CLAUDE.md item 10. Keep both sides. Never merge
  `docs/kgc-athena-context.md` by hand: take either side, then run `python compiler/gen_context.py`.
- Did local `main` use any of D181 to D185? `99246bb` said "Next free decision number on this PC: D185". If D185 (or another of
  them) is taken, give this work's row the next free number at its merge. Change it everywhere the branch cites it: search
  the piece's changes for the old number in DECISIONS.md, CLAUDE.md, docs, code comments and tests. Then tell Boss.

**3. Review and merge one piece at a time**, in the table's order:

- Read each piece's diff against the one before: W1 against `99246bb`, W2 against W1's tip, and so on.
- Merge it with `git merge --no-ff <tip>` and a message naming the piece and its decision. One merge a piece, so any one can be
  undone alone.

**4. Run on Windows** after the last merge, and after any merge that had a conflict:

- the five checks of CLAUDE.md, **with** `test_fill` and `test_samples` (the away session left them out: they read
  `samples/kgc/`);
- `node --test tests\node\athena_start.test.mjs` on Node 22, and Electron 22's Node 16 through `ATHENA_NODE16`;
- a fresh `packaging\build_component.py` build (it now carries `blueforce\` and `data\domain\ready_rules.json`), then
  `packaging\check_component.py`;
- `dist\*.bas` should not change; commit them only if they did.

If something fails, find the cause and fix it on a local `claude/` branch as usual. Never weaken a test to get to green.

**5. Report to Boss and stop.** Say what merged, the checks' counts, and anything renumbered or fixed. Then wait for his next
step. Push nothing to GitHub.

**6. The open questions:** 7 in "Questions for Boss" below and 4 in the D185 section. Ask each only when the next work needs it.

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

## After the hand-back: the work-ready check (D185, 15 Dec 2026)

After W1 to W4, Boss asked for a new ATHENA feature suited to BlueForce, planned first and built after his answers. He chose
the work-ready check.

**What it does.** Before a person clicks "Mark work-ready", ATHENA lists what the worker still lacks: a document not filed, a
date expired or expiring within 30 days, or data nobody checked. ATHENA never marks anyone ready and never stops the click.

- `reader/ready_check.py` is the check, standard library only. Its rules are `data/domain/ready_rules.json`, with Boss's
  answers: everyone needs a CV, Aadhaar, bank details and a photo; a welder also a WPQ; an overseas job also a passport; a
  warning 30 days before a date.
- The service has `POST /ready` and `POST /ready/xlsx` (an Excel list of three sheets: one row a worker, every dated
  document soonest first, a summary by trade), and `/health` lists the ability `ready-check`. Calls were only added, so the
  API stays 4. The start module's `CALLS` and the contract table follow.
- On Boss's PC, `python reader/cv_read.py ready ...` makes the same Excel list from the kept records, the drafts and
  `documents.json`, and prints counts only.

**The branch** is `claude/ready-check`, started from W4's tip `4c6472b`, so it holds W1 to W4 too. Merging it brings all five.

| Commit | What |
| --- | --- |
| `e46bc94` | Phase 1: the check, its rules and 49 tests |
| `9e8d7d0` | Phase 2: the two calls, `/health`, the contract table and the start module, with their tests |
| `1461dae` | Phase 3: `cv_read.py ready` and its 11 tests |
| `68a873e` | Phase 4: the docs, D185, CLAUDE.md item 10 and the context file |
| this section's commit | this section only |

**The checks** ran at each phase's commit, in a fresh copy of the branch. At `68a873e`:

- the unit tests: 1,268 run, 0 failures, 0 errors, 18 skipped, for the same seven reasons as on the W4 branch;
- the validator: 12 files checked, 0 errors, 1 warning (task_04's V053, as before);
- `vclc all`: all stages passed, and `dist/` is unchanged;
- `gen_semantics_doc.py --check` and `gen_context.py --check`: up to date;
- the start module's Node tests: 19 of 19 pass on Node 22 and on Node 16.17.1.

Also:

- **Planted bugs:** 18 in `ready_check.py` and 22 in the `ready` command, one at a time. The tests caught all 40.
- **End to end:** the real service with a fresh key and one invented welder, through `/ready` and `/ready/xlsx`; then
  `cv_read.py ready` on invented records. The answers held no identity digits, and the service kept nothing.

**My own calls** (each is in D185 too):

1. A needed item is OK only when its data was checked. ATHENA's own check counts only for the Aadhaar's last four (D158).
2. An item that is not needed (a passport at home, a PAN, a trade test) is listed only when the worker has it, and never stops
   "ready".
3. The trade's words are found anywhere in the worker's trade, letters only, so "Pipewelder" needs a WPQ. That is the more
   cautious reading.
4. Of several WPQs the best one decides; of two equally good ones, the one that runs longest.
5. No identity number is in any answer or list, not even a last four.
6. The command:
   - a kept record wins over the worker's draft;
   - a worker marked Left is not listed;
   - a worker with filed documents but no BF CV is listed, with nothing checked;
   - a record that can't be read is left out and counted, and the exit code is then 1;
   - without `documents.json`, no document counts as filed.

**Questions for Boss**, each with my recommendation:

1. Should an overseas job need a passport valid for at least 6 more months? *Recommendation:* yes. It is one rule in the file
   and a few lines in the check.
2. Should BlueForce ask "Not ready: mark anyway?" before the click? *Recommendation:* no. The list beside the button is
   enough, and the click stays as it is.
3. Does BlueForce know, for each worker, whether the next job is overseas? *Recommendation:* if not, let the person tick
   "overseas job" in the box; until then a passport is asked for only when the job is known to be overseas.
4. Do other trades need a certificate, such as a trade test? *Recommendation:* none until you name them. Each is one line in
   the rules file.

**Risks:**

1. BlueForce's worker IDs and `documents.json`'s keys are not proven to be the same, and a worker written two ways (an `r-`
   number in one file, a `BFID-` ID in another) counts as two. The command prints how many workers have no entry in
   `documents.json` and how many filed workers have no BF CV, so a mismatch shows at once.
2. Until `docs-apply` has filed real documents, Boss's PC has no `documents.json`, and the list says every document is
   missing. The command says so in a line.
3. The check sees only what the BF CV holds. A WPQ with no number is not counted, and a passport whose expiry date the
   reader missed is "to check".

**Review:** a self-review of the whole branch, by me. No second reviewer was used, because this session uses helpers
only when Boss asks. It found nothing serious. The small points left, none of which blocks:

1. `packaging/check_component.py` does not run `test_ready_check.py` from the private runtime. It does run
   `test_cv_reader.py`, which calls `/ready` and `/ready/xlsx`, and whose health test fails if the rules file is missing.
2. The CV counts as checked when a person checked any one field of the BF CV.
3. A worker written two ways in different files counts as two (Risk 1 above).
4. A folder read's drafts (one per file, not per worker) can't be used: each counts as a record that could not be read.
   The guide says to use `read --manifest`.
5. The Excel list stops at `athena_fill`'s limits (5,000 rows a sheet, 100,000 cells), about 5,000 workers with two dated
   documents each, and says so in plain words.
6. CLAUDE.md's repo-layout line for `cv_read.py` does not name `ready` (nor the other later commands).

**For Claude on Boss's PC:**

- Merge `claude/ready-check` after W1 to W4 (it holds them), into local `main` with `--no-ff`.
- Run on Windows: the five checks; the Node tests on both versions; a fresh `build_component.py` build, which now carries
  `ready_check.py` and `ready_rules.json`, then `check_component.py`.
- Try `cv_read.py ready` on Boss's real kept records and drafts, with the list outside the repo. It prints counts only.
- Wire BlueForce: `docs/athena-component.md`, "The work-ready check (D185)".
- D185 is taken here. The next free number on Boss's PC is D186.
