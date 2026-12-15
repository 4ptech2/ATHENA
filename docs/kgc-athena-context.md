# ATHENA: AI context file

**Snapshot: 14 Nov 2026, after the review passes of item 2 (D47, D48, D51), CALL and BUILD specs (VEP 0.5, D50 to D58, D67) with the switch to VCL 0.5, the AI plan's Stage A to corpus batch 2 (D59 to D66), and the ATHENA desktop app (item 5): its design (D68 to D71) and its engine with `vclc ask` (D72); then a check of every reference file against the decisions (D73) and the window's design as a wizard, first in line (D74); then the window itself, ATHENA.exe and the practice run (D75 to D81, D84), corpus batches 3 and 4 (D82, D85), OpenAI Codex as a second assistant (D83) and ATHENA Offline, version 1 (D86).** Hand this file to any Claude chat or claude.ai
Project that needs to understand the project. The repo is always the source of truth: if this
file and the repo disagree, the repo wins, and the repo's `CLAUDE.md` has the current status.

- Repo: https://github.com/4ptech1/KGC-KRONOS (renamed from `vba-forge` on 17 Oct 2026; old
  links redirect). Inside the code and docs the project is still called **VBA Forge**.
- Owner: **Boss** (GitHub `4ptech1`). Always call him Boss.

**How this file is built.** Sections 1 to 12 are written by hand and kept current at the end of
every session. The appendices are copied from the repo by `python compiler/gen_context.py`, so
they are never stale (a unit test fails when they differ from the repo):
- A: the full language reference (as in `vcl/spec.md` and the Orchestrator prompt)
- B: the rest of the Orchestrator prompt (role, examples, final check)
- C: every spec in `specs/`, each with the VBA the compiler writes for it
- D: `DECISIONS.md` in full
- E: the meaning of every value function, with its conformance cases
- F: `vba/ForgeLib.bas`, the VBA runtime
- G: `CLAUDE.md`, the plans, and every language design (VEP)

The whole file stays under 3 MB (Boss's cap); today it is about 550 KB, so a chat can read all
of it. When a question needs detail, look it up in the appendices instead of guessing.

---

## 1. What the project is

VBA Forge (repo KGC-ATHENA) is a VBA-only code generator for Excel automation at KGC
Engineering Projects. Only the request-to-VCL step may go online; the toolchain and the VBA stay
offline (D69). KGC does pressure-vessel fabrication, and its paper trail lives in Excel
registers: BOM, GRN, weld log, NDE (RT/UT/MPT/DPT), NCR, ITP, welder qualifications,
calibration, consumables.

How it works:

1. A request in plain English goes to the **Orchestrator** (a claude.ai Project). It replies
   with a **spec** written in **VCL** (VBA Command Language), a small, strict language. Coming
   next (item 5, `docs/athena-app.md`, D68): the **ATHENA desktop app**, a window where a
   person types the request; ATHENA sends it, with the same Orchestrator prompt, to Claude Code
   on the PC (the Claude Code CLI, D147), then proves the spec and saves the VBA itself.
2. The **toolchain** in this repo (Python, run in the cloud) checks the spec, runs its TESTs on
   synthetic data in a reference interpreter, and compiles it to Excel 2016 VBA that calls a
   shared runtime, **ForgeLib**.
3. Every task in plain English plus its proven spec (and the compiler's VBA) is a **verified
   pair**. From March 2027 those pairs train **our own model**, on in-house data only (D25): since D102
   (Boss, 19 Nov 2026) two candidates, one trained from zero and one small open-weight model tuned on our data, and
   the benchmark chooses. **The model writes VCL** (D31, `docs/ai-plan.md`): from plain English, and as repairs of
   failing specs; **since D90 (Boss, 17 Nov 2026, `docs/ai-vba-plan.md`) it also writes the VBA**
   from a proven recipe, with its context and memory in VCL. Its VBA is used only when it passes the
   recipe's own TESTs in a VBA simulator; otherwise ATHENA gives the compiler's VBA, which stays the
   reference and the fallback. Nothing unproven reaches Excel unlabelled.

The goal until March 2027: a large, verified dataset of tasks and proven specs, and a toolchain
that proves every macro without Excel.

## 2. Who does what

| Who | Where | Job |
| --- | --- | --- |
| Boss | Locked-down work PC, browser, phone | Gives requests and decisions. Does no testing or debugging. Runs Excel only when he chooses. |
| Orchestrator | claude.ai Project, instructions = `vcl/orchestrator_prompt.txt` | Turns a request into exactly one VCL spec in one code block, or one `# QUESTION:` line. Never writes VBA. |
| ATHENA app (item 5: the engine is built, D72; the window, a four-step wizard, comes first, D74) | ATHENA.exe on the work PC, with the Claude Code CLI signed in to the person's Claude account (D147) | Sends the request and the same prompt to Claude Code, proves the reply with the toolchain, sends problems back (up to 2 more tries), saves the VBA module. Never runs VBA (D68). |
| ATHENA Offline (D86: version 1, the proof, is done) | A folder on the work PC, nothing installed: a double-click starts a tiny local server, and the page runs in Chrome, Edge or Firefox | Checks, tests and builds a pasted recipe in the browser through Pyodide, with the repo's own toolchain. Phase 2 adds the AI step as copy and paste with an AI chat, and the .bas download. |
| Claude Code | Cloud session on the repo (claude.ai/code) | Builds and verifies everything: code, tests, CI, PRs. Merges its own PR when CI is green. |
| AGENTS.md (retired, D147) | | Codex's helper role (D83) has ended: ATHENA and the project use Claude Code only. `AGENTS.md` only sends any AI to `CLAUDE.md`. |
| You (the reader of this file) | Any Claude chat | Advise, plan, review specs, explain. Changes to the repo go through Claude Code, as a short brief. |

Boss's working policy (from `CLAUDE.md`):
- He doesn't test, debug or verify. Everything is verified automatically (unit tests, the
  `vclc` pipeline, CI).
- One PR per item. When CI is green, Claude Code merges it with a merge commit and starts the
  next item, unless Boss has paused the work.
- If something needs his decision, pick the more conservative option, record it in
  `DECISIONS.md`, and carry on. Ask only when truly necessary.
- Never weaken a test, a check or a threshold to get to green.
- Plain words, brief answers; he is learning. For anything he must do by hand, give exact
  clicks and what he should see.
- When he asks for **"baby steps"**: one action per reply, as "🍼 Next action" plus
  "Expected:", then wait for his result.

## 3. Hard constraints (until March 2027)

- **Locked-down work PC:** no Excel Trust Center changes, and no installs except ATHENA.exe and
  the Claude Code CLI once IT approves them (D69, D147). ATHENA Offline needs no install at all: a browser page
  served by Windows' own PowerShell (D86). All development runs in the cloud: Claude Code on the
  web, GitHub Codespaces, GitHub Actions. Macros can run on his PC (he confirmed this).
- **Excel 2016 only.** No XLOOKUP, FILTER(), LET(), LAMBDA, dynamic arrays, TEXTJOIN, IFS or
  any other Microsoft 365 or 2019 feature, in VBA or in formulas.
- **Synthetic data only in the repo, which is public.** No real KGC files, names, figures or
  customer data in the repo, its tests, specs or corpus, or in Claude's prompts. From March 2027 real data may live on the
  new PC's 300 GB, under `ATHENA\work` only (D91). Excel workbooks
  are git-ignored on purpose.
- **ATHENA and real requests (D69, D70):** people may type real work requests into ATHENA (the
  company and IT approved Claude, D147), never files. Its runs stay in its own data folder
  outside the repo; at first only practice requests with invented data. Personal Claude accounts
  turn off "Help improve Claude". Later ATHENA moves to company storage, where real
  data may live: from March 2027 the new PC's 300 GB (D91, D92); it is never pushed to GitHub. **ATHENA Offline and uploads (D87):** it
  may be given a real workbook and makes a changed copy in the browser on that PC; the original is
  never changed, and the file never goes into the repo; what Boss copies from it into an AI chat
  is his choice.
- **Synthetic fixtures only.** Every TEST names a FIXTURE file; `fixture=target` is banned, and
  nothing generated ever touches real workbooks or real folders, except the copy ATHENA Offline
  makes of a workbook Boss uploads (D87); no TEST ever uses one.
- **No model training or local-model work** until the new PC arrives in March 2027 (writing the `train/` code is allowed, D124; no model is downloaded or run).
- **Original model and context data (D25, standing rule; its weights rule lifted by D102).** Since D102
  (Boss, 19 Nov 2026) the model may start from a small open-weight model (Apache 2.0 or MIT, at most about
  7 billion parameters, tuned with LoRA, offline on the new PC), built beside one trained from zero (at most
  about 350 million); the benchmark chooses. Still banned: no scraped or downloaded code, datasets or prompts (GitHub, Stack Overflow, public
  VBA collections), no retrieval over outside sources. In-house means made by this repo's tools, by
  Boss, by Claude through our pipeline, or by Claude Code through ATHENA (D70, D147), and verified by our
  toolchain. General tools (Python,
  PyTorch) are allowed; Claude stays the design and build tool. Design: compiler first, own model
  second. The model writes VCL (D31) and, since D90, the VBA from a proven recipe, used only when the
  VBA simulator proves it against the recipe's TESTs; it is used once it passes enough of the held-out
  benchmark; Claude stays the Orchestrator until then. Never suggest a base model or outside data.
- **Generated VBA rules:**
  - `Option Explicit`, and late-bound `Scripting.Dictionary` (no References).
  - The standard error handler, which logs to ForgeLog and restores ScreenUpdating and
    Calculation.
  - No Select or Activate. No Kill, RmDir, Shell, registry access, HTTP, API Declare, or SaveAs
    over an existing file.
  - Every loop is bounded.
  - Every VCL meaning goes through a ForgeLib helper.
- **Specs are inputs, not code to fix.** Never edit a spec just to make a check pass; report
  the problem to Boss. An edit he asks for is fine.

## 4. Repo map

```
CLAUDE.md                 standing brief for Claude Code (rules, status, next steps)
AGENTS.md                 retired (D147): sends any AI to CLAUDE.md (it was Codex's front page, D83)
DECISIONS.md              every language decision (G, S, T, E, F ids) and Claude's own (D1-D86)
README.md                 overview, how to run the checks, progress log, dataset count
requirements.txt          one pinned dependency: lark==1.3.1 (with hash)
vcl/spec.md               THE language reference (VCL 0.6)
vcl/orchestrator_prompt.txt  the Orchestrator's instructions; shares the reference text with spec.md
vcl/grammar.lark          formal LALR grammar
vcl/semantics.py          reference meaning of the value functions (S1-S25)
vcl/examples/             example1_rev3.vcl, example3_files.vcl and example4_build.vcl (= the prompt's Examples 1, 3 and 4; Example 4 is a proven BUILD), build_example.vcl (an old sketch)
specs/task_01..12.vcl     the 12 task specs (11 in VCL 0.2; task_12, the router, in 0.3)
compiler/vclc.py          the toolchain CLI: check, test, build, all, mutate, fmt, corpus, corpus-add, export, pilot-check, ask
compiler/parser.py        hand-written parser   compiler/validator.py  rules, plus grammar and type stages
compiler/vcl_parse.py     grammar parser        compiler/vcl_types.py  type checker (guards, narrowing)
compiler/vcl_interp.py    reference interpreter, TEST assertions, the UNCHANGED check
compiler/vcl_codegen.py   VCL to VBA compiler   compiler/vcl_fixtures.py  the one fixture generator
compiler/vba_lint.py      static VBA checks     compiler/vcl_mutate.py  mutation scorer
compiler/vcl_migrate.py   VCL 0.1 to 0.2 rewriter, with --prove
compiler/gen_semantics_doc.py  writes docs/vcl-semantics.md
compiler/gen_context.py   writes this file's appendices from the repo (D54)
compiler/vcl_corpus.py     the corpus: vclc corpus, corpus-add and export for data/verified (D64)
compiler/vcl_fmt.py        vclc fmt: the canonical text of a spec, proving it changed only layout (D62)
compiler/vcl_goal.py       add_goals(): moves a spec to VCL 0.6 by adding its GOAL lines (D61)
compiler/errcodes.py      coded("message", "V012"): a message that carries its stable code (D60)
compiler/gen_error_codes.py  gives new messages their codes; writes error_codes.json and docs/error-codes.md
compiler/vcl_formula.py   SET_FORMULA's Excel 2016 allowlist and checks (D43)
compiler/athena_engine.py the ATHENA engine and `vclc ask`: reply reading, proof, repair loop, run folder (D72)
compiler/athena_ai.py     ATHENA's AI adapters: the fake AI for the tests, and the Claude Code CLI (D72, D147)
compiler/athena_web.py    ATHENA Offline's bridge: the page's Pyodide and the tests call check(text) (D86)
compiler/athena_book.py   an uploaded workbook: describe it, run a proven recipe on it, write the changed copy (D87)
compiler/vba_sim.py       the VBA simulator: runs the VBA we generate without Excel (D90, D98)
compiler/vba_check.py     every TEST's compiled VBA in the simulator against the interpreter; `vclc sim` (D99, D100)
web/                      ATHENA Offline's page: index.html, styles.css, app.js, worker.js (Pyodide), logo.svg (D86)
packaging/athena.spec     the PyInstaller spec for ATHENA.exe (D79)
packaging/build_offline.py  builds ATHENA Offline's zip from offline/ (launcher, servers, licences), offline_pins.json and web/ (D86)
packaging/build_component.py  builds athena\, ATHENA's private runtime for BlueForce; check_component.py runs it with the PC's Python and Tesseract hidden (KB-1, D180)
blueforce/athena_start.mjs  KB-2: BlueForce's launcher starts ATHENA with a fresh key, adopts only its own earlier copy, proxies the page's calls (the key stays out of the page) and stops it; Node's own modules only, tests in tests/node/ (D182)
docs/athena-offline.md    ATHENA Offline's recipe: the work PC, the rules, the zip, the checks, the look, the version list (D86)
app/athena_controller.py  the ATHENA window's wizard state, tested without a display (D75)
app/athena_app.py         the ATHENA window: the four-step wizard in Tkinter; --smoke runs in CI (D76)
app/athena_dialogs.py     the window's Settings, Recipe, History and Help dialogs (D77)
vba/ForgeLib.bas          the VBA runtime every generated procedure calls
dist/forge_module.bas     committed build output: ForgeLib plus one procedure per spec (paste-ready)
dist/forge_selftest.bas   committed: the ForgeLib self-test, every conformance case run in Excel (D34)
dist/forge_pilot.bas      committed: the Excel pilot of task_12; results checked by `vclc pilot-check` (D35)
docs/excel-pilot.md       Boss's steps for the optional Excel pilot
dist/forge_fixtures.bas, dist/procedures/, dist/expected/, dist/builds/<NAME>.bas (one module per BUILD)   rebuilt by vclc, git-ignored
tests/                    733 unit tests; conformance_cases.py is shared with the docs
tests/data/specs_v01/     the 10 specs and Example 1 frozen as VCL 0.1 (migration proof)
tests/data/task_01_pilot.vcl  task_01 as the Excel pilot ran it (pinned seed tests)
docs/corpus-plan.md       the plan for the 150 request and spec pairs: registers, families, gates (D64)
docs/athena-app.md        the ATHENA desktop app design: request box, Claude Code, proof, VBA (D68 to D71, D147)
docs/ai-vba-plan.md       our model writes the VBA from a proven recipe; the VBA simulator proves it (D90)
docs/athena-storage-plan.md  the new PC's 300 GB from March 2027: layout, budgets, rules, monthly report (D91)
docs/vcl-mvp-plan.md      build sequence        docs/vep-0.2-core.md  VCL 0.2 design (done)
docs/vep-0.3-file-ops.md  file ops and Job-Pack Router design and roadmap (approved, Phases 0 to 4 done)
docs/vcl-semantics.md     generated conformance tables   docs/vcl-m2-findings.md  M2 research
docs/VBA_Forge_Project_Roadmap.docx  the full roadmap (phases, gates)
harness/, batches/        Excel batch runner, deferred (PR #4)
data/verified/            the corpus: request and proven spec pairs c001.. (D64); data/eval is the held-out set
reader/                   the CV reader for BlueForce's Digitize CV step: text and OCR, fields, scores (D149); the work-ready check, ready_check.py (D185)
templates/, library/, logs/  placeholders for later phases
.github/workflows/        CI: unit tests, validator, vclc all, dist and docs up to date; ATHENA.exe (build-exe.yml); ATHENA Offline (build-offline.yml)
```

## 5. How a spec is verified (no Excel needed)

`python compiler/vclc.py all specs/*.vcl -o dist` runs:

1. **check:** the validator, in three stages: the spec.md rules, the grammar, and the type
   checker. The type checker rejects any calculation or date comparison on a raw cell that
   isn't guarded by `IS_NUMBER` or `IS_DATE` in an enclosing IF.
2. **test:** every TEST runs in the reference interpreter, on fixture data from
   `vcl_fixtures.py`, using the meanings in `vcl/semantics.py`. For specs with MODIFIES, the
   automatic **UNCHANGED** check compares every cell before and after the run.
3. **build:** the compiler writes `forge_module.bas`, the fixture builders and the expected
   results, then `vba_lint.py` lints the VBA (0 problems required).

`python compiler/vclc.py mutate specs/*.vcl --snapshot` plants small deliberate bugs (flipped
comparisons, deleted steps, off-by-one numbers) and counts how many the TESTs catch. This is
the measure of test strength.

Before every commit Claude Code runs: the unit tests, the validator, `vclc all`,
`gen_semantics_doc.py --check` and `gen_context.py --check`. CI runs the same, and fails if
`dist/forge_module.bas`, `dist/forge_selftest.bas`, `dist/forge_pilot.bas`,
`docs/vcl-semantics.md` or this file is stale.

## 6. VCL 0.6 cheat sheet (summary only; the full text is in Appendix A)

**TASK keys, in this order:** `VCL 0.6`, `TASK`, `# ASSUME:` lines, GOAL (one plain-English sentence,
VCL 0.6), PROC, KIND (Sub or Function), MODULE, ARGS, RET, VAR, PRE, MODIFIES, OP, PERF, ERR standard, ALLOW, FIXTURE, TEST.
- Arguments are written `$name`.
- OP lines nest by 2 extra spaces. Write every spec in the one canonical layout (`vclc fmt` prints and
  checks it): keys padded to 9 characters, one space after a comma and around operators and keywords,
  none inside brackets or around an option's `=`, no blank lines.
- Option names (dir, from, to, var, in, mode, into, key, order, header, what, fill, numfmt,
  bold, width, style, cols, col, crit, readonly, format, save, after, name, match) are reserved
  words.

**Structural ops:**
- loops: `LOOP_ROWS dir=up|down`, `LOOP_COLS`, `FOR_EACH` over SHEETS, CELLS, KEYS or ITEMS
- `IF ... THEN <op>` (one line), or a block `IF` with optional `ELSE`
- `SELECT_CASE`
- `EXIT_IF` (leaves the procedure)
- `SKIP_IF` and `EXIT_LOOP_IF` (inside loops only)

**Call ops:**
- LET, READ_ARRAY, WRITE_ARRAY, DICT_ADD (mode=overwrite|keep|sum|count), DICT_GET
- SORT, FILTER (hides rows, never deletes), DEDUPE (`cols=[1, 2]`; `into=<var>` gets the number of rows it deleted, VCL 0.5)
- SET_VALUE, WRITE_ROW, SET_FORMULA, FORMAT, CLEAR, COPY_ROW, INSERT_ROW, DELETE_ROW
- sheets (VCL 0.4): ADD_SHEET and COPY_SHEET, each with `name=`
- files: MAKE_FOLDER and COPY_FILE (VCL 0.3), READ_TEXT and WRITE_TEXT (VCL 0.4), each writing
  a status into a String VAR; LIST_FILES (VCL 0.4) into a Collection
- CALL (BUILD only; `into=<var>` keeps a Function's result, VCL 0.5), LOG, MSG, RETURN
- NOTE (the escape hatch)
- no longer taught: OPEN_BOOK, SAVE_AS and CLOSE_BOOK (refused until March 2027), ACTIVE_BOOK
  and ACTIVE_SHEET (D46), FORM and TARGET xlam (D49)

**BUILD** (VCL 0.5, hard rule 23): for a request one TASK can't do. Keys: `VCL 0.6`, `BUILD`, `# ASSUME:`,
GOAL, NAME, TARGET xlsm, ENTRY modMain.Run, MODULE lines, one SIG per procedure, FLOW lines, FIXTURE, TEST; then
`---` and one complete TASK spec per SIG, separated by `---`. `vcl/examples/example4_build.vcl` is the
proven sample (Example 4).
- modMain.RunHeadless runs the whole tool on the sheets it is given; every TEST calls it.
- modMain.Run is a Sub with no ARGS that only CALLs RunHeadless (sheets as
  `SHEET(THIS_BOOK, "<real name>")`), LETs, IFs and MSGs.
- A CALL runs a procedure of the same BUILD, never itself. Sheets, workbooks and ranges are
  passed only as the caller's own `$arguments`.
- Each procedure keeps its own PRE and ERR: a callee that stops at its PRE gives -1, one that
  fails gives -2, and the caller goes on.
- Procedure names are unique in the BUILD. FLOW lists exactly the CALLs.
- Every TASK that writes declares MODIFIES, and a caller declares on each `$argument` it passes
  what its callees change.

**Value functions:**
- worksheet: COL, CELL, LASTROW, LASTCOL, ROW_RANGE, USED_RANGE, RANGE, SHEET, THIS_BOOK, FIND
- arrays, dictionaries and lists: ARR, ROWS, COLS, COUNT, EXISTS, KEYS, ITEMS
- text: TRIM, UPPER, LOWER, LEN, LEFT, RIGHT
- checks: IS_EMPTY, IS_NUMBER, IS_DATE, IS_ERROR, IS_NOTHING
- constants and files: TODAY, NOW, FILE_NAME
- new in 0.2: SAME, CLEAN_TEXT, PARSE_DATE (with a required format), IIF, MOD
- new in 0.3: SAFE_NAME, PATH_JOIN, FOLDER_EXISTS
- new in 0.4: SHEET_EXISTS
- new in 0.5: ROW_OF (the sheet row of a range's first cell, such as a FIND result)

**Meanings that surprise people** (S1 to S25, with tables in `docs/vcl-semantics.md`):
- **Emptiness and trimming:** IS_EMPTY is true for spaces-only text, including non-breaking
  spaces. TRIM also strips non-breaking spaces, tabs and line breaks.
- **Numbers and dates:** IS_NUMBER accepts numeric text like `" 25 "`, but not `"1,250"`.
  IS_DATE is true only for real dates.
- **Text form:** every value becomes text the same way on every PC. Dates become yyyy-mm-dd and
  whole numbers lose ".0".
- **`=` versus SAME:** `=` with text compares exactly, so case and spaces count. SAME compares
  trimmed text, ignoring case.
- **Lookups:** COL matches headers ignoring case and spaces, and dictionary keys ignore case,
  so 1001 and "1001" are one key.
- **AND / OR and IIF:** both sides are always evaluated, so a guard on the left never protects
  the right.
- **Exits and PRE:** EXIT_IF leaves the procedure. A failed PRE logs once, changes nothing, and
  makes a Function return -1.
- **Writes:** SET_VALUE, WRITE_ROW, COPY_ROW and WRITE_ARRAY keep text as text in Excel (S17).
- **Rows (VCL 0.4):** DEDUPE keeps the first row of each key and never deletes a row with a blank
  or error key cell (S21). FILTER hides each row whose cell isn't SAME as the value, without
  AutoFilter. FIND gives the first SAME cell, row by row, or NOTHING (S22); `ROW_OF(hit)` (VCL 0.5)
  is its row, so `CELL($ws, ROW_OF(hit), col)` reaches another column of that row.
- **Sheets and formulas (VCL 0.4):** a sheet is only ever added: a bad name or one already used
  (S23) stops the run before anything changes. SET_FORMULA takes Excel 2016 functions only, and
  a TEST checks a formula's text, never its value.
- **Files (VCL 0.3 and 0.4):** every path is `PATH_JOIN($root, SAFE_NAME(...), ...)`, written in
  place, so no path can climb out of its root. MAKE_FOLDER, COPY_FILE, READ_TEXT and WRITE_TEXT
  never stop the run: they write a status (`Created`, `Exists`, `Copied`, `Read`, `Written`,
  `Already there`, `Conflict`, `Locked`, `Missing`, `No folder`, `Bad name`, `Too long`, ...).
  Nothing moves, overwrites or deletes a file; WRITE_TEXT only adds a new one. Text files hold
  printable ASCII, tabs and line breaks, up to 32,767 characters (S25). LIST_FILES matches `*`
  and `?` against the whole name, ignoring case, in lowercase name order (S24).

**MODIFIES** (a key after PRE):
- the forms:
  - `MODIFIES $x`: the whole sheet (needed by SORT, FILTER, DEDUPE, INSERT_ROW and DELETE_ROW)
  - `MODIFIES $x["Header", ...]`: values in those columns, row 2 down
  - `MODIFIES $x fills`: fills only
  - `MODIFIES $root files` (VCL 0.3): folders and files may be added below that String argument
  - `MODIFIES $book sheets` (VCL 0.4): sheets may be added to that Workbook argument
  - a header the spec itself adds to row 1 can't be named in `[...]`: declare the whole sheet
- **Before the run**, the validator checks every write against these lines.
- **After every TEST**, the interpreter checks that nothing else changed (UNCHANGED): values,
  fills, number formats, hidden rows, the sheet list and the files.
- **A spec that writes nothing** needs no MODIFIES lines, and every TEST checks it changed
  nothing.

**The 24 hard rules (short form):**
1. One `vcl` code block, nothing else.
2. Never write VBA.
3. Use only the defined syntax.
4. NOTE rarely.
5. At least two TESTs: one proves the goal, one proves nothing else changed. ERROR_COUNT = 0 at
   least once. Add a wrong-sheet TEST that expects RESULT = -1 when there's another sheet.
6. Assumptions go on `# ASSUME:` lines at the top.
7. Ask a `# QUESTION:` only when a guess could destroy data, or when the request can't be
   specified at all, or when even a BUILD can't do it.
8. ALLOW only for risky actions the user asked for.
9. TASK for about 40 OP lines (about 60 VBA lines) or less; BUILD of such TASKs for more.
10. Delete rows only in `dir=up` loops or with DEDUPE, and never because data is missing.
11. Use arrays for more than about 1,000 rows.
12. Naming: procedures PascalCase and verb-first, modules `mod` + PascalCase, variables
    camelCase, fixtures snake_case_01.xlsx.
13. If the message isn't a new request, answer in two sentences.
14. Find columns with COL(), and check every header in PRE (except a header your own spec
    writes to row 1 as quoted text, VCL 0.5).
15. Trim IDs, compare typed text with SAME, and guard calculations with IS_NUMBER or IS_DATE
    in a nested IF.
16. Re-runs are safe: the goal TEST uses runs=2.
17. Prefer a Function that returns a count.
18. Synthetic FIXTUREs only.
19. Fixtures must be able to catch a wrong macro:
    - stale rows on rebuilt sheets
    - `+boundary(...)` values exactly on each comparison
    - repeated dictionary keys
    - `reldates` when the spec uses TODAY
    - blank cells in any column a SKIP_IF tests
    - a `locked=` file when the spec copies or reads files
20. Declare every sheet the macro changes with MODIFIES (`files` for a root it adds to, `sheets`
    for a workbook it adds sheets to).
21. Files only through MAKE_FOLDER, COPY_FILE, LIST_FILES, READ_TEXT and WRITE_TEXT on
    `PATH_JOIN($root, SAFE_NAME(...))` paths; every root checked with FOLDER_EXISTS in PRE;
    nothing moves, renames, overwrites or deletes a file.
22. Sheets added only with ADD_SHEET or COPY_SHEET (with `name=`, skipped when SHEET_EXISTS);
    formulas only with SET_FORMULA and Excel 2016 functions, tested with FORMULA; no op removes
    or replaces a sheet.
23. A BUILD (VCL 0.5): one complete TASK spec per SIG; CALL only the BUILD's own procedures,
    never in a cycle, with the caller's own `$arguments`; MODIFIES in every TASK that writes
    and on every argument a callee changes; FLOW = the CALLs; modMain.Run only CALLs
    RunHeadless; TARGET xlsm, no FORM.
24. A GOAL line first in every TASK (and in a BUILD and each of its TASKs): one plain-English
    sentence, 10 to 200 characters, saying what the spec does, not just the PROC name; the
    canonical layout, no blank lines.

**FIXTURE syntax:**
`FIXTURE <file>.xlsx sheet=<Name> cols=A:Header,... rows=<n> [stale=<n>] data=<col>:<rule>;...`
- Rules: values("a"x3,...), seq, int, num, dates, reldates, text.
- Modifiers, in this order: `+boundary(...)`, `+blank(n)`, `+dupes(n)`.
- The data is deterministic: each column has its own seed, made from file, sheet and column.
- Folders (VCL 0.3): `FIXTURE <file>.xlsx folder=<Name> files=a.pdf:120,J-1\b.pdf locked=a.pdf`;
  TESTs pass the folder bare, like a sheet. They live in a sandbox, never on real folders.
  VCL 0.4 adds text files: `files=notes\a.txt:"one line of text"`.

**TEST assertions:**
- measures: COUNTIF, COUNTIFS, COUNTA, SUM, SUMIFS, VALUE, ROWS_USED, FILL_COUNT
- files (VCL 0.3): `FILE_EXISTS("Folder\path")`, `FILE_COUNT("Folder")`; (VCL 0.4)
  `FILE_TEXT("Folder\path")`
- rows and formulas (VCL 0.4): `VISIBLE_COUNT(Sheet!range)`, `FORMULA(Sheet!cell)`
- run results: RESULT, ERROR_COUNT
- PRE_<measure>, taken before the run
- ranges by header: `Sheet![Header]` (the whole column from row 1, header cell included) and
  `Sheet![Header]<row>` (one cell)
- assertions have no NOT, TRUE or FALSE: "not there" is `SHEET_EXISTS("X") = 0`; an assertion
  names a sheet as one word, or (VCL 0.5) for a sheet the macro adds with spaces in its name, in
  single quotes: `VALUE('Open NCRs'!B1)`
- a Workbook argument is passed as the TEST's own fixture file: `call=P(ncr_01.xlsx, Ncr)`

## 7. What the toolchain can run today (important when reviewing specs)

The validator accepts the whole language, but the interpreter and compiler implement only part
of it. A spec outside this subset passes the validator but fails at test or build.

| Fully supported (validate, test, compile) | Compile only (no interpreter yet) | Not built yet |
| --- | --- | --- |
| LET, SET_VALUE, WRITE_ROW, CLEAR, FORMAT, COPY_ROW, DELETE_ROW, DICT_ADD, DICT_GET, SORT, RETURN, MAKE_FOLDER, COPY_FILE (VCL 0.3); LOOP_ROWS, LOOP_COLS, FOR_EACH over KEYS(...), IF/ELSE, EXIT_IF, SKIP_IF, EXIT_LOOP_IF; CELL, COL, LASTROW, LASTCOL, ROW_RANGE, USED_RANGE, TRIM, UPPER, LOWER, LEN, LEFT, RIGHT, IS_EMPTY, IS_NUMBER, IS_DATE, IS_ERROR, SAME, CLEAN_TEXT, PARSE_DATE, IIF, MOD, COUNT, EXISTS, KEYS, SAFE_NAME, PATH_JOIN, FOLDER_EXISTS; MODIFIES (with `files`); folder FIXTUREs; assertions FILE_EXISTS, FILE_COUNT; and since item 2 Phase 1 (D37): INSERT_ROW, READ_ARRAY, WRITE_ARRAY, LOG, MSG, SELECT_CASE, ARR, ROWS, COLS, SHEET, RANGE (a cell or a block), FILE_NAME, THIS_BOOK, ACTIVE_BOOK; FOR_EACH over SHEETS or CELLS; and since Phase 2 (D38): DEDUPE, with `cols=[1, 2]` in a `VCL 0.4` spec; and since Phase 3 (D39): FIND, IS_NOTHING, NOTHING (write to a found cell through FIND written in place); and since Phase 4a (D40): ADD_SHEET and SHEET_EXISTS on a `$book` Workbook argument with `MODIFIES $book sheets` (a TEST passes the workbook as its fixture file, `call=P(ncr_01.xlsx, Ncr)`); and since Phase 4b (D41): COPY_SHEET with `name=`; and since Phase 5 (D42): FILTER (hides rows by SAME, whole-sheet MODIFIES, not with SORT in one spec) and the VISIBLE_COUNT assertion; and since Phase 6 (D43): SET_FORMULA (a quoted formula on the Excel 2016 allowlist; not with ops that move rows) and the FORMULA assertion; and since Phase 7a (D44): LIST_FILES into a Collection, FOR_EACH over ITEMS, COUNT of a list; and since Phase 7b (D45): READ_TEXT and WRITE_TEXT with a status into `into=`, text files in folder FIXTUREs (`files=a.txt:"text"`) and the FILE_TEXT assertion; and since VEP 0.5 (D50 to D57): BUILD specs and CALL (with `into=`), tested through modMain.RunHeadless and built as one module per BUILD, ROW_OF, DEDUPE `into=`, a header the spec adds to row 1 without a PRE line, and quoted sheet names in assertions | ACTIVE_SHEET (no longer taught: what is active differs from run to run, D46) | OPEN_BOOK, SAVE_AS, CLOSE_BOOK (refused until March 2027 with a clear message, D36, D46), NOTE; FORM and TARGET xlam in a BUILD (refused, D49) |

**Fill colours:** `fill=` takes `none`, a name (black, white, red, green, blue, yellow, magenta,
cyan) or `#RRGGBB`. Each name is the colour of the VBA constant of that name (red = `#FF0000`), so
`fill=red` and `fill=#FF0000` give the same result (D23, fixed in PR #18).

## 8. Status (19 Nov 2026)

**Roadmap Phase 0, Foundation (14 to 31 Oct 2026).** The roadmap .docx's later phases are the plan of 14 Oct;
the order of work is section 9 (D73). Gate 0: all specs validate, type-check,
pass their TESTs in the interpreter, and compile to lint-clean VBA, in CI. **This is met.**

| Measure | Now |
| --- | --- |
| Specs | 12 (task_01 to task_12): 11 in VCL 0.2, and task_12 (the router) in VCL 0.3 |
| Unit tests | 733: all pass, except 6 that skip without a display or the AI's CLI |
| Validator | 0 errors; 1 known warning (task_04 has 48 OP lines, over the validator's 40, and 107 lines of VBA, over rule 9's ~60; accepted until March) |
| Mutation score (snapshot) | 95.4% (418 of 438); task_12 catches 29 of 29; 19 of the 20 survivors are equivalent mutants (D14, D24) that no test can ever catch; 1 is a small fixture gap in task_11 (D24) |
| VBA lint | 0 problems |
| Verified pairs | 150 of the planned 150: 135 in `data/verified/` and 15 held out in `data/eval/` (D64 to D66, D82, D85, D93, D95, D96); none has been run in Excel yet |
| Orchestrator Project | the final VCL 0.6 prompt is ready (D63, which includes the D46 to D58 changes); once Boss pastes it in, replies start with `VCL 0.6` and a GOAL line, in the canonical layout, use every op item 2 added (sheets, formulas, FILTER, DEDUPE, FIND, text files), and are one TASK, or a BUILD of TASKs joined by CALL when one TASK is too small (Example 4) |

The 12 specs:

| Spec | Procedure | Sheets (ARGS) |
| --- | --- | --- |
| task_01 | BuildShortageList | bom, grn, out |
| task_02 | FlagMissingTraceability | ws |
| task_03 | BuildWelderRepairRate | nde, out |
| task_04 | BuildNdeSummary | rt, ut, mpt, dpt, out |
| task_05 | ListWeldLogExceptions | weldLog, out |
| task_06 | FlagExpiredWelderQualifications | weldLog, qual |
| task_07 | BuildCallNoticeList | itp, out |
| task_08 | ReconcileConsumableStock | issues, inv |
| task_09 | BuildOpenNcrSummary | ncr, out |
| task_10 | BuildCalibrationDueList | cal, out |
| task_11 | HighlightRejectedWelds | ws |
| task_12 | RouteJobPacks (VCL 0.3) | tracker; dump and jobs are folder paths |

**History in one line each** (PRs on KGC-ATHENA; #1 to #15 were made under the old name):
- #1: repo skeleton and the 10 specs.
- #2: VCL 0.1 revision 3.
- #3: the parser and validator.
- #8: MVP toolchain integrated, with revision 4.
- #9: revision 5 fixtures, which catch wrong macros.
- #10: VCL 0.2 design.
- #11: value functions.
- #12: SKIP_IF, EXIT_LOOP_IF, WRITE_ROW and ForgeSetValue.
- #13: MODIFIES and UNCHANGED.
- #14: the 10 specs migrated by `vcl_migrate.py`.
- #15: spec.md and the prompt teach 0.2.
- #16: blank key rows (score 90.9% to 96.1%).
- #17: this context file.
- #18: FORMAT fill names (`fill=red`) work in the interpreter and compiler.
- #19: task_11 HighlightRejectedWelds, Boss's weld-log spec from the Orchestrator.
- #20 and #21: this context file brought up to date; D25 (our own model, from zero).
- #22 to #24: router Phases 1 and 2 (the VCL 0.3 language surface and the mock file system).
- #25 and #26: router Phase 3 (the compiler, ForgeLib's file helpers, the sandbox builder).
- #27: the AI plan, D31 (the model writes VCL, never VBA).
- #28: task_12 RouteJobPacks, the router MVP spec.
- #29: spec.md and the prompt teach VCL 0.3.
- #30 and #31: the Excel pilot kit (the ForgeLib self-test; the task_12 pilot and `pilot-check`).
- #32: the design of item 2, the rest of revision 3 (`docs/vep-0.4-rev3-rest.md`, D36).
- #33: item 2 Phase 1, the interpreter catches up with what already compiles (D37).
- #34: item 2 Phase 2, the `VCL 0.4` line, list syntax and DEDUPE (S21, D38).
- #35: the type checker forgets cell guards after WRITE_ARRAY.
- #36: item 2 Phase 3, FIND and IS_NOTHING (S22, D39).
- #37: the D20 UNCHANGED check runs for VCL 0.4 specs too.
- #38: item 2 Phase 4a, ADD_SHEET and SHEET_EXISTS (S23, D40).
- #39: item 2 Phase 4b, COPY_SHEET (D41).
- #40: item 2 Phase 5, FILTER and VISIBLE_COUNT (D42).
- #41: item 2 Phase 6, SET_FORMULA and FORMULA (D43).
- #42: item 2 Phase 7a, LIST_FILES and ITEMS (S24, D44).
- #43: item 2 Phase 7b, READ_TEXT and WRITE_TEXT (S25, D45).
- #44: spec.md and the prompt teach VCL 0.4, with hard rule 22 (E12, D46). Item 2 is complete.
- #45: review pass after item 2: wording fixed where it differed from the tools, clearer TEST failures (D47).
- #46: ForgeLib fixes from a VBA review: COPY_SHEET safety, sheet names, DEDUPE keys, formulas on Text cells, ASCII text-file paths (D48).
- #47: the design of CALL and BUILD specs (`docs/vep-0.5-build.md`, D49).
- #49: VEP 0.5 Phase 1, the `VCL 0.5` line, CALL `into=` and the BUILD rules (E13, E14, D50).
- #48 and #51: a second review pass, from a parallel session, folded in by #51 (D51): ForgeSort
  gives every sort option, LIST_FILES leaves out hidden and system files, more lint bans, and
  more rules say what the toolchain checks.
- #52: VEP 0.5 Phase 2, the interpreter runs BUILD TESTs (D52).
- #53: VEP 0.5 Phase 3, one module per BUILD from `vclc build`, and mutation over a BUILD (D53).
- #54: this file grows to about 400 KB, with appendices copied from the repo by `gen_context.py` (D54).
- #55: VEP 0.5 Phase 4a, ROW_OF and DEDUPE `into=` (D55).
- #56: VEP 0.5 Phase 4b, a header the spec writes counts as checked for rule 14 (D56).
- #57: VEP 0.5 Phase 4c, sheet names with spaces in assertions, in quotes (D57).
- #59: VEP 0.5 Phase 5, a proven BUILD (Example 4) and the switch: spec.md and the prompt teach VCL 0.5 (D58). Item 3 is complete.
- #60: item 4, the AI plan's Stage A, designed in `docs/vep-0.6-stage-a.md` (D59).
- #61: Stage A Phase 1, stable error codes: every message of the checks carries one (V, G, T, X, R; D60).
- #62: Stage A Phase 2, the toolchain reads `VCL 0.6` and the `GOAL` line (E15, D61).
- #63: Stage A Phase 3, `vclc fmt`: one canonical text per spec (D62).
- #64: Stage A Phase 4, the switch: spec.md and the prompt teach VCL 0.6, with hard rule 24 (D63).
- #65: Stage A Phase 5, the corpus tooling and the first twelve pairs in `data/verified/` (D64).
- #66: Stage A Phase 6, corpus batch 1: c013 to c032, 32 of 150 pairs, `data/gaps.md` (D65).
- #67: Stage A Phase 6, corpus batch 2: c033 to c052, 52 of 150 pairs (D66).
- Stage A Phase 6, corpus batch 3: c053 to c072, 72 of 150 pairs (D82); ATHENA 0.5 published.
- Stage A Phase 6, corpus batch 4: c073 to c092 without c074, 91 of 150 pairs (D85).
- Stage A Phase 6, corpus batch 5: 15 of c074 and c093 to c111, 106 of 150 pairs (D93).
- #101: `<`, `>`, `<=` and `>=` mean the same in the interpreter and the VBA (D94).
- Stage A Phase 6, corpus batch 6: 17 of 22, 123 of 150 pairs; c074, c098 and c106 retired (D95).
- Stage A Phase 6, corpus batch 7 and a top-up: 27 more, 150 of 150 pairs; Phase 6 complete (D96).
- #58: two BUILD rules, ported after the switch: the TASK rules across a BUILD's TASKs, and a wrong-sheet TEST (D67);
  and item 5 Phase 0, the ATHENA desktop app design (D68 to D71).
- #68: item 5 Phase 1, the ATHENA engine and `vclc ask`, with the fake and Codex adapters, the repair loop and the
  starter macro (D72).
- #69: every reference file checked against the decisions; the roadmap .docx annotated, not rewritten (D73).
- #70: item 5 Phase 2.0, the window comes first, designed as a four-step wizard with Boss (D74).
- #71: item 5 Phase 2a, the engine hooks (turns, cancel, change, fix, plain words) and the wizard's controller (D75).
- #72: item 5 Phase 2b, the wizard window, its first-run checklist and `--smoke` in CI (D76).
- #73: item 5 Phase 2c, Settings, the Recipe window, History, Help, Test Codex and Codex problems in plain words (D77).
- #74: item 5 Phase 2d, Suggest for the corpus, the last piece of the window (D78).
- Item 5 Phase 3: ATHENA.exe built on Windows with its self-test, the setup guide and the release workflow (D79).
- #76: item 5 Phase 3b, ATHENA checked against the real Codex CLI 0.166.0: it asks `codex login status` first, stops a Codex that can't reach OpenAI, stops the whole process tree on Windows, and a Windows `codex-check` job in CI (D80).
- Item 5 Phase 3c: the practice run, practice data and a check of Excel's answers in a new, empty workbook (D81).
- #80: a manual workflow that checks a published ATHENA.exe on Windows (checksum and self-test); 0.5 passed (D84).
- #83: ATHENA Offline Phase 1, the proof: ATHENA in the browser with nothing installed; version 1 is published as
  the release `kronos-offline-v1` (D86).
- #84: ATHENA Offline version 2 (`kronos-offline-v2`): the Python server gives every connection its own thread, and
  the tests keep a server's output in a file (D86).
- #85, #86: version 2's record, and the plain-language Word guide `docs/ATHENA_Offline_Guide.docx`.
- #87 to #89: ATHENA Offline version 3, the upload (D87): the workbook-copy engine, the page, the release
  `kronos-offline-v3`.
- #90: the NCR demo in `docs/demo/` (D88).
- #91 to #96: ATHENA Offline versions 4 and 5 (D89): recipes read from files, the wizard's engine and page, Cancel
  made sure; the releases `kronos-offline-v4` and `kronos-offline-v5`.
- #97: the AI writes the VBA, with its context in VCL: the design (D90).
- #98: the new PC's 300 GB, ATHENA's home from March 2027: the plan (D91). Then every reference file follows it (D92).

**Still open on GitHub:**
- #4, the ForgeTest Excel pilot. Deferred, and nothing depends on it.
- #5, #6 and #7: older proposal documents (Phase 1 plan, Phase 2 dataset plan, VCL 0.2
  proposal). They are parked, and #7 is largely superseded by the VCL 0.2 that was actually
  built.

## 9. The plan

**Done: the Job-Pack Router MVP** (`docs/vep-0.3-file-ops.md`, approved by Boss; complete on 20 Oct 2026).

A single-task MVP that proves ForgeLib in Boss's Excel 2016:
- It reads a tracker of Job IDs and report files.
- It creates job folders and copies each PDF test report from a dump folder into its job
  folder.
- It writes a status back to the tracker.

Boss's decisions:
- **Sandbox only:** it never runs on real folders before March 2027.
- **COPY_FILE first:** MOVE_FILE comes later and will need `ALLOW file_delete`.
- **VCL 0.3** carries the new features.

| Router phase | Content | State |
| --- | --- | --- |
| 0 | Blank key rows so every SKIP_IF is proven | **Done** (PR #16) |
| 1a | Language surface, part 1: the `VCL 0.3` line; SAFE_NAME, PATH_JOIN, FOLDER_EXISTS; the Name and Path types (T4); the meaning of SAFE_NAME and PATH_JOIN with conformance cases (S18, S19, moved here from Phase 2, D26) | **Done** (PR #22) |
| 1b | Language surface, part 2: MAKE_FOLDER and COPY_FILE returning a status into a String VAR (E9); `MODIFIES $jobs files` (E10); folder FIXTUREs (F6) | **Done** (PR #23) |
| 2 | A mock file system in fixtures and the interpreter; FOLDER_EXISTS and the file ops run on it with their statuses (E11); FILE_EXISTS and FILE_COUNT assertions (F7); UNCHANGED for files | **Done** (PR #24) |
| 3a | Compiler and ForgeLib: late-bound FSO helpers that return the interpreter's statuses and never overwrite, delete or move; lint bans Kill, Shell, deleting, moving, the registry and SaveAs, and allows file writes only inside the helpers (D29) | **Done** (PR #25) |
| 3b | A sandbox builder in `%TEMP%` for the folder FIXTUREs (`ForgeSandbox_<file>()`); a TEST fails when Excel's longer sandbox root could change a Too long status (D30) | **Done** (PR #26) |
| 4a | `specs/task_12.vcl` RouteJobPacks: every status on a row of its own, a re-run, two PRE failures; 29 of 29 mutants caught (D32) | **Done** (PR #28) |
| 4b | The shared reference text and the prompt switch to 0.3 (hard rule 21, Example 3), and Boss updates the Orchestrator again (exact clicks) (D33) | **Done** (PR #29); Boss pastes the prompt |
| 5a | The ForgeLib self-test: every conformance case run through ForgeLib in Excel (`dist/forge_selftest.bas`, D34) | **Done** (PR #30) |
| 5b | The task_12 pilot (`dist/forge_pilot.bas`), `vclc pilot-check`, and Boss's guide `docs/excel-pilot.md` (D35) | **Done**; running it in Excel is optional |

The key safety design for files:
- **Every path is built** with `PATH_JOIN` from a `$root` argument and `SAFE_NAME` parts.
  SAFE_NAME refuses `..`, `\ / : * ? " < > |`, reserved names like CON, and trailing dots.
- **Every file op returns a status** into a String VAR (E11). MAKE_FOLDER: `Bad name`,
  `Too long`, `Exists`, `Blocked by file`, `No folder`, `Created`. COPY_FILE: `Bad name`,
  `Too long`, `Missing`, `No folder`, `Already there`, `Conflict`, `Locked`, `Copied` (and in
  Excel `Check copy` or `Failed`). An FSO error never aborts the whole run.
- **Tests run on a mock file system** in memory (F7): FIXTURE folders sit below
  `C:\ATHENA_SANDBOX`; nothing real is read or written.
- **No overwrite, no delete, no retry loops.**

**After the MVP** (the numbers are CLAUDE.md's and Boss's; `docs/vcl-mvp-plan.md` calls the
router item 4, this item 2 its item 5, and item 3 its items 6 and 7):
2. The rest of revision 3 in the interpreter and compiler (Boss said "go item 2" on 20 Oct
   2026), designed in `docs/vep-0.4-rev3-rest.md` (D36): first the interpreter catches up with
   what already compiles, then list syntax with DEDUPE, FIND, the sheet ops, FILTER (it hides
   rows by SAME, never by AutoFilter criteria), SET_FORMULA (tested by its text) and text files
   (new files only). OPEN_BOOK, SAVE_AS and CLOSE_BOOK wait until March 2027. Phases 1 (D37)
   and 2 (D38: the `VCL 0.4` line in the tools, `cols=[1, 2]`, DEDUPE), 3 (D39: FIND) and 4a (D40:
   ADD_SHEET, SHEET_EXISTS), 4b (D41: COPY_SHEET), 5 (D42: FILTER), 6 (D43: SET_FORMULA) and 7a
   (D44: LIST_FILES) and 7b (D45: READ_TEXT, WRITE_TEXT) are done, and so is the switch (E12,
   D46): spec.md and the Orchestrator prompt teach VCL 0.4, and Boss updates the Orchestrator
   once. **Item 2 is complete.**
3. CALL and BUILD specs (`docs/vep-0.5-build.md`, D49; Boss said "continue building the next
   part according to your recommendations" on 21 Oct 2026): BUILD TESTs run in the interpreter,
   CALL keeps a Function's result with `into=`, MODIFIES follows the arguments, and the compiler
   writes one module per BUILD. FORM and xlam wait. Then one switch to VCL 0.5. Phase 1 is done
   (E13, E14, D50): the validator checks 0.5 BUILDs. Phase 2 is done (D52): the interpreter runs
   their TESTs. Phase 3 is done (D53): one module per BUILD, and mutation. Phase 4a is done
   (D55): ROW_OF gives the row FIND found, and DEDUPE `into=` counts the rows it removed (both
   taught at the switch to 0.5). Phase 4b is done (D56): a header the spec writes to row 1
   counts as checked for rule 14. Phase 4c is done (D57): an assertion names a sheet with
   spaces in quotes. Phase 5 is done (D58): a proven BUILD (Example 4, 34 of 34 mutants caught)
   and the switch: spec.md and the Orchestrator prompt teach VCL 0.5, and Boss updates the
   Orchestrator once. **Item 3 is complete.**
4. **The AI plan's Stage A** (Boss said "go item 4" on 21 Oct 2026), designed in
   `docs/vep-0.6-stage-a.md` (D59), eight phases: error codes; the `GOAL` line (VCL 0.6); the
   formatter `vclc fmt`; the switch of spec.md and the prompt to 0.6 (Boss updates the
   Orchestrator once); corpus tooling and the first pairs; the corpus to 150 tasks, written by
   helpers that see only the Orchestrator prompt and gated by the toolchain (valid, TESTs pass,
   lint-clean build, mutation score of at least 90%); the data generator (repairs from mutants
   and from real failures, contrast pairs, filtered paraphrases); and the benchmark (15
   held-out tasks, hidden reference TESTs, `vclc bench`, Claude as the baseline). Phase 0 (the
   design), Phase 1 (error codes: 458 stable codes, `docs/error-codes.md`, D60) and Phase 2 (the toolchain
   reads `VCL 0.6` and the `GOAL` line, E15, D61), Phase 3 (`vclc fmt`, D62) and Phase 4 (the switch:
   spec.md and the prompt teach VCL 0.6, hard rule 24, D63; Boss updates the Orchestrator once) are done.
   Phase 5 (the corpus tooling and the first twelve pairs, `vclc corpus`, D64) is done; Phase 6, the corpus to
   150 tasks in batches of about 20, is complete: 150 of 150 pairs, 15 held out (D65, D66, D82, D85, D93, D95, D96). Next:
   the prompt wording fixes from `data/gaps.md` are done (D97; Boss pastes the prompt once), then Phase 7, the data generator, is done (D103: `vclc datagen`, 4,432 repairs and 124 contrast examples; D104:
   405 checked paraphrases); next Phase 8, the benchmark. D94: `<`, `>`, `<=` and `>=` now
   mean the same in the interpreter and the VBA.
5. **The ATHENA desktop app** (Boss asked on 30 Oct 2026; `docs/athena-app.md`, D68 to D71): a
   Tkinter window, shipped as one ATHENA.exe built by GitHub Actions. A person types a request;
   ATHENA sends the Orchestrator prompt and the request to Claude Code (`claude -p`, no tools, the
   person's own Claude login; ChatGPT Codex until D147), checks, tests and builds the reply, sends problems back for up
   to 2 more tries, lets the person edit the spec, and saves the .bas with import steps and a starter
   macro. Phases: 0 the design (done), 1 the engine and `vclc ask` with a fake AI (done, D72), 2 the window, 3
   ATHENA.exe and the guide, 4 Boss's pilot after IT approves the installs, 5 the team on the company
   drive. From March 2027 our own model replaces Claude Code behind the same window. **The window comes
   before everything else (Boss, 31 Oct 2026; D74):** a four-step wizard (1 Ask, 2 Questions, 3 Review,
   4 Save), plain words first, the recipe hidden behind a setting, and screenshots for Boss in every
   window PR (`docs/athena-app.md` section 2). Its PRs: 2.0 the design (done), 2a the engine hooks and the
   controller (done, D75), 2b the window and the first-run checklist (done, D76), 2c Settings, History, Help and
   the Recipe window (done, D77), 2d Suggest for the corpus (done, D78). Phase 3 (done, D79): ATHENA.exe, its self-test, the release
   workflow and `docs/athena-app-guide.md`. Before the pilot, two more PRs (2 Nov 2026): 3b (done, D80) ran ATHENA
   against the real Codex CLI and fixed what it showed, and 3c (D81) adds the practice run: Save also writes
   `<name>_practice.bas`, which in a new, empty workbook builds the tests' practice data and runs the macro, and the
   window's Check a practice run compares Excel's answers with the tests. Since D147 ATHENA always uses Claude Code
   (checked against the real Claude Code 2.1.337 on Boss's PC). Still unproven until the pilot: Claude Code's real
   reply to the Orchestrator prompt, and any macro running in real Excel.
6. **ATHENA Offline** (Boss decided on 14 Nov 2026; `docs/athena-offline.md`, D86): ATHENA in the browser with nothing
   installed, like the offline copy of BlueForce (another project of Boss's) that already runs on the locked-down PC.
   Boss unzips a folder and double-clicks Start ATHENA (Windows); a tiny local server (Node.js, Python, or Windows
   PowerShell) shows a page in BlueForce's look, which runs the repo's own toolchain through Pyodide 0.24.1 (the last
   release that covers Chrome 109). The AI step will be copy and paste with an AI chat; no password page; ATHENA.exe
   stays for when IT approves it. Phase 1, the proof, is done: version 1 checks, tests and builds a pasted recipe,
   its answers equal normal Python's, and CI checks the zip, the servers and the page on Chromium 109 and Firefox 115.
   It is published as the release `kronos-offline-v1` (14 Nov 2026, built from main `2ed9f79`). Version 2, the same
   day, only makes the Python server answer every connection in its own thread (version 1's answers nobody while an
   idle connection is open); the PowerShell server, which the work PC uses, is unchanged. It is published as the
   release `kronos-offline-v2` (main `988b020`), the copy Boss was handed.
   **Upload (Boss, 16 Nov 2026, D87), first, as version 3 on the same screen:** he chooses a workbook, ATHENA makes a
   proven recipe's changes on a copy with the reference interpreter (the same meaning the TESTs prove), and he
   downloads the copy. Real workbooks are allowed (the original is never changed), anything from the file may go into
   the text copied to the AI, and what a copy can't keep is warned about before the download. PR 1, the engine
   (`compiler/athena_book.py`, openpyxl 3.1.5) and PR 2, the page (the "Your workbook" card, "Make the changes on a
   copy", the warnings to tick, the download), are done, and version 3 is published as the release `kronos-offline-v3` (main `10fbdf0`), the copy Boss is handed.
   Not proven until he tries it: a real workbook of his on the work PC, and how long his biggest sheets take (5,000 rows
   with a quarter deleted: about 50 s in the browser; time grows with the square of the rows).
   **Demo (D88):** `docs/demo/` has an invented NCR register, three PROVEN recipes (highlight open Major NCRs, tidy,
   summary sheet), the copies ATHENA gives back, and a Word guide for colleagues.
   **Version 4 (D89):** the wizard (1 Ask, 2 Questions, 3 Review, 4 Save) with the AI step done by copy and paste
   (ATHENA.exe's own engine underneath), recipes read from .vcl, .txt, .md and Word .docx files (one, some or all), and
   several recipes made on one copy of a workbook. Published as the release `kronos-offline-v4` (main `4c119eb`).
   Version 5, the same day, only makes Cancel sure (the practice example's panel at once; ATHENA's words loaded again).
   Published as the release `kronos-offline-v5` (main `62d66d4`), the copy Boss is handed; it works on his work PC
   (18 Nov 2026, D101). Next, as version 6 (Boss's step 8), then
   Phase 3 (History, Help, the practice-run check, the corpus suggestion); on the new PC, History also saves each run
   and workbook change into `ATHENA\work` (D91 S2).
7. **The AI writes the VBA, with its context in VCL** (Boss, 17 Nov 2026, D90, `docs/ai-vba-plan.md`). Phase 0, the
   design, is done. Before March: Phase 1, `compiler/vba_sim.py`, a simulator for the VBA ATHENA writes (first it proves
   the compiler's own VBA for every spec and corpus pair; Phase 1 is complete, D98 to D100), and Phase 2, the VCL memory. **March 2027:** the new PC; train
   our own model on in-house data (D25): from zero and a small tuned open model, the benchmark chooses (D102). It writes VCL and the VBA; its VBA is used only when the simulator
   proves it, else the compiler's. Excel conformance runs.
8. **The new PC's 300 GB, ATHENA's home from March 2027** (Boss, 17 Nov 2026, D91, `docs/athena-storage-plan.md`):
   company storage, real data allowed (only under `ATHENA\work`), only Boss for now, reserved for ATHENA and filled as
   it grows, with a monthly report for his manager. Layout: `apps`, `repo` (public only), `work` (`runs`, `books`,
   `recipes`, `practice`), `memory`, `sim`, `train`, `models`, `mirror`, `backup`, `reports`; 30 GB always free;
   ATHENA never deletes real records; models trained on real data never leave the PC. Before March: S1
   `vclc drive init/report/check`, S2 ATHENA saving into `work` (with ATHENA Offline Phase 3), S3 the simulator and
   memory writing to the drive, S4 the day-one kit (a double-click setup, Boss's guide, a message for IT); from March,
   S5 day one, S6 training, S7 ATHENA asking its own model on the PC, S8 the team later. Every reference file follows
   the plan (D92).

**The AI plan** (`docs/ai-plan.md`, D31, approved by Boss on 19 Oct 2026): the model's jobs are
plain English to VCL, and repairing failing specs. NOTE steps shrink as VCL grows; until then
they go to Claude or Boss. Planned VCL changes, each its own VEP after the MVP: a `GOAL` line
(one English sentence per TASK), a canonical formatter, error codes in checker messages, fewer
NOTE steps, a small language, and a minimum mutation score for model-written TESTs. Stages: A and
B before March (corpus, data generator, benchmark, growing VCL), C in March (two candidates, grammar-constrained: a small model
from zero and a small open model tuned with LoRA, D102), D (repair; used once it passes enough of the benchmark), E
(Boss's daily use).

**Boss's ten steps (18 Nov 2026, D101):** 1 and 2 done by Boss; 3 to 5 done (the corpus, the prompt fixes, the VBA
simulator), 6 the data generator (D103, D104). **Next: KGC's own documents (D105, `docs/kgc-documents-plan.md`):** ATHENA
fills the WPS forms, the estimation workbook, the enquiry register (Excel) and the internal estimation sheet (Word, in
ATHENA Offline), in Phases 0 to 6: publish the samples, survey them, invented look-alike templates, VCL 0.7 (template
FIXTUREs, two workbooks, AI_TEXT, the DOCUMENT kind), ATHENA Offline version 6, a corpus batch of document jobs, and the
benchmark (step 7). Phases 0 (D106), 1 (the survey, `docs/kgc-documents.md`, D107) and 2 (the look-alike templates,
`data/templates/`, D108) and 3 (VCL 0.7, D109 to D116) are done, and ATHENA Offline version 6 is published (D117 to D123): with it Boss pastes the
0.7 prompt. Next the corpus batch of document jobs and the benchmark. Then ATHENA Offline version 9 (version 7 is the recipe finder), storage S1, the VCL memory and the day-one kit.

**Pending Boss decisions right now:**
0. Done on 18 Nov 2026 (Boss): ATHENA Offline version 5 works on the work PC, and the IT request and the prompt
   paste were done.
0c. In March 2027, for the new PC's 300 GB (D91): the drive letter, the graphics card and its memory, IT's answer on
   Python 3.11, Git, PyTorch and the GPU driver, and IT's backup of `ATHENA\work`, `ATHENA\models` and `ATHENA\reports`.
1. Download ATHENA Offline version 8 (release `kronos-offline-v8`, D143), then paste the updated prompt (VCL 0.7:
   `vcl/orchestrator_prompt.txt`, with D94's, D97's, D116's, D138's and D142's wording) into the Orchestrator
   Project's instructions, once, replacing the old text. Not before: version 7 refuses a recipe that passes a sheet in
   quotes or writes `from=[]`.
1b. Done on 20 Nov 2026: Boss shared the KGC samples, and all 11 are published in the repo's `samples/kgc/` (D105, D106);
   tests, specs and the corpus still use invented look-alikes only.
2. When, if ever, to run the optional Excel pilot (`docs/excel-pilot.md`).
3. task_11 (HighlightRejectedWelds) has one small test gap (D24): if the macro's last-row scan
   skipped column A, no TEST would notice. Closing it needs a FIXTURE whose last row has a value
   only in column A. That is a spec change, so it waits for Boss.

## 10. Decisions worth knowing (full list in `DECISIONS.md`)

- **D156 (8 Dec 2026):** the CV reading service also makes Excel copies of figures and the BF CV in Word
  (`compiler/athena_fill.py`, `/fill/xlsx` and `/fill/docx`, API 2), in memory; BlueForce works without it.
- **D155 (8 Dec 2026):** the reader's rules read more (jobs inside an experience section, schooling, certificates written
  in the CV, documents without a CV), and Server Test's profiles show the reading marked as not checked; it is never
  saved. Nothing is trained: on 40 real CVs, 145 of 240 scored fields are right, so a person still checks every CV.
- **D150 (7 Dec 2026):** the CV reader may read all of a worker's documents (numbers checked and masked in memory), run a
  second open OCR engine (RapidOCR) beside Tesseract, and is measured on the CVs Boss checks in BlueForce; later it runs
  as a reading service on BlueForce's own server PC. All five phases are done (checked answers and fixed halves, the CV
  checked against the ID documents, BlueForce's own flags on Digitize, the master-list checker, the reading service).
- **D151 (7 Dec 2026):** RapidOCR reads beside Tesseract (pinned in `requirements-reader-ocr2.txt`, optional): it fills
  only what Tesseract missed, never as sure. On Boss's PC it loads the newer C++ runtime that came inside the pinned
  wheels, since Windows' own is too old. Tune half 70 of 109 right, held half 71 of 110, wrong and sure unchanged.
- **D153 (8 Dec 2026):** the CV reader runs as a service on the same PC as BlueForce (`reader/cv_service.py`, 127.0.0.1
  only): `POST /read` gives a draft in BlueForce's `AiExtraction` shape, `POST /checked` keeps a checked answer. Server
  Test's Digitize page reads through it on Boss's PC; `docs/cv-reader-service.md` is the hand-over note for BlueForce's
  developer (the change to BlueForce's repo is theirs).
- **D152 (8 Dec 2026):** a proven BUILD (`data/verified/c185`) checks BlueForce's worker master list and writes a
  "To fix" column (rows the import would refuse, rows typed twice), changing nothing else; the glossary gains the trades
  (English and Hindi) and BlueForce's words.
- **D149 (7 Dec 2026):** the CV reader (`reader/`, `docs/cv-reader-plan.md`) turns CVs into drafts of BlueForce's CV
  form offline, with Tesseract for scans, on Boss's home PC only; nothing is trained, real CVs never enter the repo
  or an AI chat, and identity numbers are masked to the last four characters before anything is written.
- **D147 (6 Dec 2026):** ATHENA always uses Claude Code (`claude -p`, no tools, the prompt on stdin), approved by the
  company and IT; Codex is removed with no fallback, its helper role (D83) has ended, and the Windows CI job is
  `claude-check`.
- **D1:** one fixture generator, a SplitMix64 PRNG seeded from SHA-256 of
  "file|sheet|column". The data never depends on the Python version.
- **D3:** only `dist/forge_module.bas` is committed (and, since D34, `dist/forge_selftest.bas`).
  The expected results depend on TODAY.
- **D12, D20:** frozen copies are kept instead of rewriting pinned tests.
  `tests/data/specs_v01` proves the 0.1 to 0.2 migration in CI.
- **D14:** the 15 surviving mutants are equivalent, and still count against the score.
- **D16:** VCL 0.2 was designed before it was built, and lands in small PRs. The prompt
  changes once, at the end.
- **D17:** SAME uses a binary compare of lower-case text, not the PC's locale. PARSE_DATE
  rejects years before 1900.
- **D18, S17:** every cell write goes through `ForgeSetValue`, which adds a hidden `'` so Excel
  never turns "1001" or "#N/A" into something else.
- **D19:** MODIFIES checks the kind of change: values, fills, or formats and rows. A write that
  isn't through a `$sheet` argument is an error.
- **D20:** mutation proofs compare missed mutants, not percentages.
- **D22:** blank key rows for SKIP_IF, plus the matching rule 19 warning.
- **D23:** FORMAT fill names work: each name is the VBA colour constant of that name.
- **D24:** Boss's weld-log spec is task_11, unchanged. The router spec becomes task_12.
- **D25:** original model and context data: the model learns from in-house data only. **Changed by D102:** its
  starting weights may be a small open model's; see D102.
- **D132:** ATHENA can't do engineering calculations by itself, only formulas it is given; calculation recipes from Boss's own formulas are saved for later.
- **D133:** the plan for welding and engineering knowledge (`docs/engineering-knowledge-plan.md`): a glossary, KGC's own
  formulas from the samples confirmed by Boss with a worked example each, code-book values only from his own workbook,
  every result labelled preliminary; next the glossary and the rule sheet, then the welding recipes.
- **D134:** E1 done: the glossary (`data/domain/glossary.md`, 84 welding, vessel, NDE, quality, estimation and shop
  terms) feeds the recipe finder's word groups through `data/library.json`; corpus scores unchanged, shop words like MPI
  and MTR now find the right recipes; never used as an answer.
- **D135:** E2: the rule sheet (`docs/engineering-rules.md`): 18 rules from the samples' own formulas, each with its
  worked example recomputed; waiting for Boss's "confirmed" (two rules need his word: 0.5t to 2t, and the 1.25/0.75 limits).
- **D136:** the benchmark, `vclc bench`: 15 held-out items, a writer sees the request and the contract; V checks, T own
  TESTs pass, M strong TESTs, H right on the hidden TESTs. Claude's baseline: 9 of 15 right on the first try, 10 after 3,
  4 right and strong. The March model must beat it.
- **D137:** the corpus takes recipes only ATHENA Offline runs (a DOCUMENT, a read= recipe): no VBA build, every other
  gate kept; family `documents`; batch 9's 25 requests written.
- **D138:** two VCL 0.7 additions: a TEST call passes a template's sheet in quotes, `call=StampEnquiry('Enq Summary')`;
  `REPEAT ... from=[]` removes a repeated row, column or section. Template recipes have no practice run yet.
- **D139:** the mutation scorer never makes a Word-recipe bug that can change nothing (an identical line, a column of a
  part with no rows); the benchmark's contract for a DOCUMENT is its NAME, TEMPLATE and ARGS.
- **D140:** corpus batch 9, KGC's documents: 22 of 25 stored (5 held out); c176 and c183 retired as language gaps, c170 too close to held-out c168.
- **D141:** the benchmark on the 5 KGC document items: 0 of 5 right on the first try, 3 of 5 after 3 tries, 2 of 5 right
  and strong; two items' requests now say what their hidden TESTs check.
- **D142:** hard rule 25 says batch 9's lessons: typed text is never AI_TEXT, lists read to their last row, a new column
  gets its heading, a plain FIXTURE when a template can't vary, unasked Word parts left out.
- **D144:** ATHENA Offline version 8 is published as the release `kronos-offline-v8` (main `3037f4d`, SHA-256 `d5578d88…`);
  the downloaded zip matches it and the local build byte for byte.
- **D145:** ATHENA Offline version 9, part 1: History, a card in step 1 listing this browser's saved macros, copies and filled
  Word files with their request and recipe (IndexedDB, never a file), downloadable and clearable.
- **D131:** ATHENA Offline version 7 is published as the release `kronos-offline-v7` (main `2ecc140`, SHA-256 `fd8bbc8d…`); the downloaded zip passed every offline test.
- **D130:** ATHENA Offline version 7: "Or find a proven recipe" on the page, with ticked column renames, then Review and Save as for a recipe file; the old version 7 scope is version 8.
- **D129:** ATHENA's recipe finder (`compiler/athena_finder.py`, `data/library.json`): the proven recipes closest to a request, from our own library only (never `data/eval`), with the columns renamed to the person's workbook where sure and the recipe proven again; ATHENA's own AI until March.
- **D128:** the QLoRA tuning script and the 4-bit export (`train/qlora_train.py`, `train/export_model.py`): code only, never run; a dry run unless `--go`; the first run in March is `--smoke`.
- **D127:** VCL's grammar as a GBNF grammar for llama.cpp (`train/vcl.gbnf`, made by `train/grammar_gbnf.py` from `vcl/grammar.lark` and the parser's key order): the model's reply can only be text shaped like a canonical VCL recipe.
- **D126:** the training kit's part 1: `python train/make_dataset.py` makes the chat dataset (write and repair examples, split by pair, held-out items guarded) from the proven pairs and `vclc datagen`; `train/` is code only.
- **D125:** the gaps the dry run of ATHENA Offline version 6 found on the real samples (a formula written over without a warning; the look-alike WPS rows; a Word marker in a table cell; tables counted by position) are recorded in `docs/known-gaps.md`, not fixed.
- **D124:** candidate B in detail: Qwen2.5-Coder 7B or 1.5B in 4-bit, kept to ATHENA's job by LoRA, grammar-locked output and a short prompt; an optional meaning check (Claude's since D147) (MATCH or MISMATCH) on a proven recipe; Codex stays the writer until the benchmark passes (`docs/ai-plan.md`).
- **D175:** the meaning check in ATHENA.exe: on Review, after the proof, "Ask Claude to check the meaning" sends the request and the recipe with its own prompt (`vcl/meaning_prompt.txt`); Claude answers `VERDICT: MATCH` or `MISMATCH` with 1 to 5 reasons, read strictly; advice only, it changes nothing and never joins training data.
- **D176:** the meaning check in ATHENA Offline version 9: "Copy the meaning check" copies ATHENA.exe's own message for a new AI chat; the pasted answer is read by the same strict reader; advice only; a recipe from a file has none. Not released.
- **D177:** the practice-run check in ATHENA Offline version 9: under the practice run's steps, Excel's column A of the sheet ForgePilot is pasted and checked against the practice tests, in ATHENA.exe's words (`athena_engine.practice_verdict`, shared); advice only. Not released.
- **D168:** the document split is measured against Boss's corrected review sheet: `cv_read.py docs-score` counts pages right by folder (ID and Bank target 98%, certificates 95%) and documents right by confidence, on the held-out half; untouched rows never count as right; counts only.
- **D180:** KB-1, ATHENA's private runtime: `packaging/build_component.py` builds `athena\` (about 105 MB) from Boss's own Python and Tesseract and the repo at a commit, trimmed to what ATHENA loads, with licences and a SHA-256 manifest; RapidOCR is left out; the reader uses the runtime's own Tesseract; `packaging/check_component.py` proves it runs with the PC's Python and Tesseract hidden. BlueForce is wired to it in KB-2.
- **D178:** ATHENA lives inside BlueForce (Boss, 14 Dec 2026): CV reading, worker documents, Excel and Word copies and the macro maker ship in BlueForce's own folder with a private Python and Tesseract copied from his PC; ATHENA is no longer handed out on its own. `docs/athena-component.md` is the contract (KB-0); KB-1 to KB-7 build it.
- **D181:** the document filer (`cv_read.py docs-apply`) refuses an output folder inside `athena\`, ATHENA's private runtime, which an update replaces; its messages still name no folder.
- **D182:** KB-2, ATHENA's side of one start: `blueforce/athena_start.mjs` (Node's own modules, so Electron 45 and Electron 22 both run it) starts ATHENA with a fresh key, adopts only the copy its own run file names, gives BlueForce a proxy so the page never holds the key, and stops ATHENA by process number; `/health` adds `commit`, `abilities` and `pid` (API stays 4); `--parent-pid` stops ATHENA when BlueForce's launcher dies.
- **D183:** Help and "Suggest for the corpus" on the macro maker's page, ready for BlueForce's ATHENA menu: Help is plain HTML opened from the top bar's right end (by keyboard too, focus kept inside); Suggest (`Wizard.suggest`, plain Python) gives one file with what ATHENA.exe's candidate folder holds, only for a person's PROVEN request and only after the "invented data only" tick; the request goes in as the AI saw it, and a request the corpus refuses (over 1,500 plain characters) is said at once.
- **D184:** the designs for KB-5 to KB-7 (`docs/athena-in-blueforce-later.md`, no code), and the Windows clash answered: ATHENA's abilities only on 64-bit Windows 10 or later PCs (Boss, 14 Dec 2026), while the server and older PCs run BlueForce without them. KB-5: `athena\` inside the program folder an update swaps, the launcher on Electron's own Node, a cheap manifest check at every start and a full one by hashes, a private key folder, the data folder beside BlueForce's data, a scan for real data. KB-6: Windows Sandbox, a new Windows user and an office PC, with invented samples only. KB-7: ATHENA stops before the swap, the new one must answer with the commit the update names, else both roll back; the data folder is never touched.
- **D185:** the work-ready check (Boss's choice, 15 Dec 2026): before a person clicks "Mark work-ready", ATHENA lists what each worker still lacks: a document missing, a date expired or expiring within 30 days, or data nobody checked (`reader/ready_check.py`; rules in `data/domain/ready_rules.json`: everyone a CV, Aadhaar, bank details and a photo, a welder also a WPQ, an overseas job also a passport). The service's `POST /ready` and `/ready/xlsx` (API still 4) and `cv_read.py ready` on Boss's PC; ATHENA never marks a worker ready, and no identity number is in its answers.
- **D31:** the model writes VCL; the compiler writes the VBA (`docs/ai-plan.md`). **Changed by D90:** the model may
  also write the VBA from a proven recipe, with its context in VCL, used only when a VBA simulator proves it against the
  recipe's TESTs; the compiler's VBA is the fallback (`docs/ai-vba-plan.md`).
- **D36, D46:** item 2 made the rest of revision 3 provable by TESTs, and VCL 0.4 is taught in
  one step. OPEN_BOOK, SAVE_AS and CLOSE_BOOK stay in the language but are refused until
  March 2027, because they open and save real workbooks.
- **D42, D43:** FILTER hides rows itself (never AutoFilter, whose criteria read through the PC's
  settings). SET_FORMULA writes Excel 2016 functions only, and a TEST checks a formula's text,
  never its value (only Excel can calculate it).
- **S24, S25:** LIST_FILES gives names in one fixed order. READ_TEXT and WRITE_TEXT handle
  printable ASCII only, and WRITE_TEXT never overwrites a file.
- **D47:** `Sheet![Header]` is the header's whole column from row 1, the header cell included
  (as `A:A` is): 5 values under a header give COUNTA = 6. Committed specs count on it.
- **D85:** corpus batch 4: 19 more pairs (c073 to c092, five BUILDs), 91 of 150 in all; 785 of 785 catchable mutants caught, 31 equivalents
  explained. c074 did not pass its three tries and is not stored: `<=` compares numbers typed as text as text even after IS_NUMBER,
  the first prompt fix to make; a subtraction (`a - b < 0`) compares them as numbers. Helpers now read every surviving mutant.
- **D84:** the published ATHENA.exe 0.5 was checked on Windows: a manual workflow downloads the exe from a release, compares its
  SHA-256 with the release's checksum file and runs its self-test; it passed. The AI's real reply and real Excel still wait for the pilot.
- **D83 (ended by D147):** OpenAI Codex as a second assistant: `AGENTS.md` sends it to `CLAUDE.md` first; it advises, practises VCL and proposes
  code through `codex_changes/`, and only Claude Code commits; Boss gets the whole project and ATHENA.exe as one zip.
- **D82:** corpus batch 3: 20 more pairs (c053 to c072, with two larger BUILDs), 72 of 150 in all; 638 of 638 catchable mutants
  caught, every equivalent survivor read against its spec; only 7 of 20 passed first time; the gap log grew (the prompt
  says nothing about `<` on text-typed numbers); three helpers hit the usage limit and were resumed, so at most two run at once.
- **D66:** corpus batch 2: 20 more pairs (c033 to c052, 3 BUILDs), 52 of 150 in all; 656 of 657 catchable mutants caught,
  every equivalent survivor read against its spec; kept attempts are marked "failed" or "passed but weak".
- **D65:** corpus batch 1: 20 pairs written by helpers from the prompt alone, all through the gates; failed attempts kept
  as repair seeds; `data/gaps.md` logs what VCL could not say.
- **D64:** the corpus is `data/verified/<id>/` (request, spec, meta); `vclc corpus` checks every pair and a
  unit test keeps them sound; VBA is exported fresh, never stored. c001 to c012 are the committed specs.
- **D63:** the prompt teaches VCL 0.6: every spec starts with a GOAL line and is written in the canonical layout.
- **D62:** `vclc fmt` gives every spec one canonical text (key padding, OP indentation, spacing) and proves it
  changed only layout; the committed specs are already canonical and a test keeps them so.
- **D60:** every message of the checks has a stable code (V validator, G grammar, T type checker, X
  fixture, R TEST run; K the ATHENA engine since D72), shown after the message as `[V060]`; `docs/error-codes.md` lists them. A code is
  never reused, so repair data stays valid when a message is reworded.
- **D68 to D71:** the ATHENA desktop app. Only the request-to-VCL step goes online (Codex
  through its CLI); real requests may be typed but stay in ATHENA's own data folder, and the public
  repo stays synthetic; a spec Codex writes may become training data once the toolchain proves it
  (D25 amended); Boss's PC first, then the team on the company drive.
- **D72:** the ATHENA engine. The prompt goes to Codex on stdin (AGENTS.md is read only up to 32 KiB);
  a reply is its one vcl block (K001 to K003 when it can't be used); 3 tries by the AI; a .bas only
  for a proven spec, with a starter macro that passes the real sheet names.
- **D73:** the roadmap .docx's phase list is the plan of 14 Oct 2026; the current order of work is
  CLAUDE.md's "Next" list and `docs/vcl-mvp-plan.md`. Its picture shows fine-tuning, which D25 ruled out and D102 allows again for a small open model.
- **D74:** the ATHENA window comes before everything else: a four-step wizard (Ask, Questions,
  Review, Save), the recipe hidden behind a setting, screenshots for Boss in every window PR.
- **D86:** ATHENA Offline, Boss's four decisions: in the browser with no install, the AI step by copy and paste, no
  password page, BlueForce's look. Pyodide 0.24.1 (the last for Chrome 109), port 5181, the zip as its own release
  `athena-offline-v<N>`, third-party files fetched by pinned SHA-256 and never committed; the browser runs the repo's
  exact toolchain through `compiler/athena_web.py`, and its answers must equal normal Python's.
- **D93:** corpus batch 5: 15 of 20 stored (106 of 150); 348 of 352 catchable mutants caught, 17 equivalents checked
  by a second reader, 4 claimed ones refused as real fixture gaps. FIXTURE `+boundary` rules the prompt never states cost 8
  tries and two pairs; a request too small for a BUILD (c107) and one VCL can't say (c094) are replaced, not bent.
- **D94:** `<`, `>`, `<=` and `>=` on workbook values: numbers (text numbers too) as numbers, dates as dates, else text,
  the same in the interpreter and the VBA (S26, ForgeCompare); the interpreter used to compare two texts as text.
- **D95:** corpus batch 6: 17 of 22 stored (123 of 150); a request that fails three batches running is retired.
- **D96:** the corpus reached 150 (Phase 6 complete); two build requests failed on my own "a macro per step" wording,
  which VCL refuses: a request may be hard, never impossible by its own wording.
- **D97:** the end-of-Phase-6 wording fixes: the FIXTURE `+boundary` rules, the wrong-sheet TEST, only Run as an
  entry macro, fill names reserved, RANGE literal, date minus date, DICT_GET of a missing key, RETURN; no meaning changes.
- **D100:** files and BUILDs in the simulator too: all 165 specs, examples and pairs end where the interpreter does,
  `vclc sim` in CI; D90 Phase 1 is complete.
- **D99:** the compiled VBA of 130 specs and pairs ends where the interpreter does on every TEST; two compiler bugs found
  and fixed (`cDate`, a VBA reserved name, and a date written where a number of days belongs).
- **D98:** the VBA simulator's core: the ForgeLib self-test passes in it, planted bugs are caught, and what it can't run is
  refused, never guessed; it found a conformance gap (no number below 1).
- **D101:** Boss's report (ATHENA Offline v5 works on the work PC; the IT request is done), his ten steps (next: the
  data generator), and KGC samples he has permission for: read to learn the registers' shape, never put in the repo.
- **D105:** ATHENA fills KGC's own documents, Excel and Word (`docs/kgc-documents-plan.md`); the real samples go to
  `samples/kgc/` in the public repo (Boss's choice), every test stays on invented look-alikes.
- **D109 to D116:** Phase 3 done, VCL 0.7: template FIXTUREs, ROUND/ROUNDUP/MIN/MAX, AI_TEXT, merged cells (MERGE,
  MERGED, BLOCK), two workbooks (TEST `read=`, ATHENA Offline only), DOCUMENT for Word (ATHENA Offline only), and the
  switch: spec.md and the prompt teach 0.7 (hard rule 25, Example 5). Boss pastes the prompt with Offline version 6.
- **D108:** Phase 2 done: five invented look-alike templates in `data/templates/` (WPS form, estimation workbook,
  enquiry register, Word estimation sheet and proposal), made by `make_templates.py` with each formula's saved value;
  the Word mark-up is `{{Name}}`, repeated rows and columns, and `{{BEGIN Name}}`/`{{END Name}}` sections.
- **D107:** Phase 1 done, the survey (`docs/kgc-documents.md`): every field of the 11 samples with its place, kind and
  source, 22 jobs, 18 rules from the samples' formulas, 10 gaps (`data/gaps.md`). Boss: a new WPS is made from an old
  WPS (two workbooks); the Word estimation sheet comes from a workbook or from typed values; a proposal's item section
  repeats once per item.
- **D106:** Phase 0 done: all 11 samples (enquiry register, estimation workbook, 2 Word estimation sheets, 3 Word
  technical proposals, 2 WPS forms and their PDFs) read in full and committed unchanged in `samples/kgc/`, with their
  SHA-256; `tests/test_samples.py` keeps them out of tests, specs and the corpus.
- **D103, D104:** the data generator: `vclc datagen` makes repairs (from mutants and the helpers' failed tries, with
  ATHENA's own feedback) and contrast examples into `dist/datagen/`, never from held-out pairs; and three paraphrases
  per training request, checked to keep every heading, status and number. Stage A Phase 7 is complete.
- **D102:** D25's ban on pre-trained weights lifted (Boss). In March 2027 two candidates are built and the held-out
  benchmark chooses: A, our own model from zero (at most about 350 million parameters); B, a small open-weight coder
  model (Apache 2.0 or MIT, at most about 7 billion) tuned with LoRA on our data, run in 4-bit, offline on the new PC.
  No giant model is trimmed. Training data stays in-house and proven, no outside retrieval; the prompt is unchanged.
- **D91, D92:** from March 2027 ATHENA's home is the new PC's 300 GB of company storage
  (`docs/athena-storage-plan.md`): one `ATHENA` folder, real data only in `work`, a budget per folder with 30 GB
  always free, and a monthly report for Boss's manager. ATHENA never deletes real records, and a model trained on
  real data never leaves that PC. Every reference file says so (D92); where the team's shared folder goes waits for
  the team plan after the pilot.
- **D49, D58:** CALL and BUILD specs: one module per BUILD, CALL `into=`, MODIFIES that follows the
  arguments; FORM and xlam wait (no UserForm can be pasted, and THIS_BOOK would be the add-in).
  The prompt teaches them from VCL 0.5, with a proven sample BUILD as Example 4.
- **D48:** a review of ForgeLib fixed five places where Excel would differ from the interpreter
  (one a safety fix in COPY_SHEET). Non-ASCII dictionary keys may still group differently in
  Excel; ASCII keys always agree.
- **D51:** a second review pass, folded in from a parallel session: rule 5 asks for a PRE_
  measure; about 40 OP lines per TASK (BUILD and CALL, untested then, are taught since D58); a formula
  names only sheets every TEST workbook has. ForgeSort gives every sort option; LIST_FILES leaves
  out hidden and system files; the linter bans FileCopy, SetAttr, Workbooks.Open and more. Known
  gaps: Excel's locale-aware text sort, hidden rows in a sort, vbTextCompare keys on a Turkish PC.

## 11. How to help (rules for the AI reading this)

- **Check the language, not your memory.** Before writing or reviewing VCL, read Appendix A (the
  same text as `vcl/spec.md`), or the cheat sheet above; the specs in Appendix C show it in use.
  Never invent keys, ops or functions; if something can't be said,
  it is a NOTE or a new VEP.
- **Review a spec the way the toolchain does.**
  - Correct syntax and key order.
  - Every input column found with COL() and checked in PRE.
  - Guards on every calculation, done with the check itself, never with a flag.
  - MODIFIES matches the writes.
  - TESTs: a goal TEST with runs=2, a collateral TEST, ERROR_COUNT = 0, and a wrong-sheet TEST.
  - Fixtures follow rule 19.
  - Only the supported subset from section 7 is used.

  Then say that the real proof is Claude Code running `vclc all` and `vclc mutate` on it.
- **Don't claim anything is verified** unless the toolchain or CI did it. Never fake test
  results.
- **Respect the constraints:** no Microsoft 365 functions; no Trust Center changes and no local
  installs for Boss except ATHENA.exe and the Claude Code CLI once IT approves them (D69, D147); no real KGC
  data in the repo; no real files or folders touched; nothing outside the
  sandbox. From March 2027 real records live only in `ATHENA\work` on the new PC (D91), never in
  the repo or a Claude Code session.
- **For a repo change,** write a short brief for Claude Code: what, why, the constraints, and
  "done when". Claude Code then makes one PR, verifies it and merges it.
- **Any change to VCL itself** means updating spec.md and the prompt together, plus the grammar,
  parser, validator, types, interpreter, compiler, ForgeLib, conformance cases, docs, tests and
  DECISIONS.md. Boss then updates the Orchestrator Project, and you give him exact clicks.
- **Talk to Boss** in plain words, briefly, as "Boss". Use 🍼 baby steps when he asks for them.

## 12. Glossary

| Term | Meaning |
| --- | --- |
| VCL | VBA Command Language: the spec language (`vcl/spec.md`). Current version 0.6 (21 Oct 2026). |
| Spec | One `.vcl` file: one TASK (a procedure) or one BUILD (several procedures). |
| Orchestrator | The claude.ai Project that writes specs from plain requests. ATHENA sends the same prompt to Claude Code (D68, D147). |
| ATHENA | The desktop app (item 5, `docs/athena-app.md`): a typed request in, a proven VBA module out. |
| ATHENA Offline | ATHENA in the browser with nothing installed (`docs/athena-offline.md`, D86): a zip, a double-click, a local page running the toolchain through Pyodide. |
| ATHENA drive | The new PC's 300 GB of company storage, ATHENA's home from March 2027 (`docs/athena-storage-plan.md`, D91): one `ATHENA` folder, with real data only in `work`. |
| Pyodide | Python compiled to WebAssembly, so Python runs inside a web page; ATHENA Offline bundles version 0.24.1. |
| ForgeLib | `vba/ForgeLib.bas`, the VBA runtime. Every VCL meaning is a Forge* helper. |
| Fixture | Synthetic test data that a FIXTURE line describes; built the same way every time. |
| stale / boundary / blank / dupes | Fixture parts that let a TEST catch a wrong macro: leftover rows, exact edge values, blank cells, repeated keys. |
| Interpreter | `compiler/vcl_interp.py`, which runs a spec's TESTs without Excel. |
| VBA simulator | `compiler/vba_sim.py` (D90 Phase 1, D98): runs the VBA ATHENA writes, without Excel; part 1 runs the ForgeLib self-test, parts 2 and 3 check every compiled macro against its TESTs. |
| UNCHANGED | The automatic check that nothing outside MODIFIES changed. |
| Mutant | A copy of a spec with one deliberate bug. "Caught" means a TEST notices it. |
| Equivalent mutant | A mutant that can't change any result, so no test can ever catch it (D14). |
| VEP | A design document for a language change, written before any code (`docs/vep-*.md`). |
| Verified pair | A task in plain English plus its proven spec (and the compiler's VBA); the training data for March 2027 (D31). |
| Gate 0 | The Phase 0 exit test: everything validates, passes, compiles and lints, in CI. |

<!-- Everything below is generated by python compiler/gen_context.py from the repo: do not edit by hand. -->

## Appendix A: the full VCL 0.7 reference

Copied word for word from `vcl/spec.md`, the same text the Orchestrator prompt contains. A unit
test fails if this copy ever differs from spec.md. The parts of spec.md not copied here are the
exact fixture algorithm and the changelogs.

### Hard rules

```text
1.  Reply with exactly one code block tagged vcl. No text before or after it.
2.  Never write VBA. Express all logic with VCL keys, ops and expressions only.
3.  Use only the keys, ops, functions and syntax defined here. Never invent new ones.
4.  If a step truly cannot be expressed with ops, write it as NOTE "<terse technical text>".
    Use NOTE rarely.
5.  Every spec has at least two TEST lines: one proves the goal was met, one proves nothing
    else changed by comparing a measure with its PRE_ value, for example
    COUNTA(Orders![Status]) = PRE_COUNTA(Orders![Status]) (for read-only work: proves the
    source data is unchanged). At least one TEST includes ERROR_COUNT = 0. When the test
    workbook has another sheet, add a wrong-sheet TEST that passes it and expects
    RESULT = -1 AND ERROR_COUNT = 1. Pass a sheet whose headings fail PRE (add a small
    Notes sheet to the FIXTURE if needed); never swap the source and output sheets: an
    output sheet with the source's headings passes PRE, and a source sheet passed as the
    output counts as rebuilt and needs stale=<n>.
6.  Put every assumption at the top of the spec as a line starting with # ASSUME:
    Prefer a sensible assumption over a question.
7.  Ask only when a wrong guess could destroy or overwrite data, when the request cannot be
    specified at all, or when even a BUILD can't do all of it (rule 9). Then the code block
    contains only: # QUESTION: <one short question>
8.  Use ALLOW only for risky actions the user explicitly asked for: file_delete,
    file_overwrite, shell, http. No VCL 0.7 op deletes or overwrites a file, runs a program
    or uses the web, so design around them.
9.  Write one TASK: one procedure of up to about 40 OP lines (about 60 lines of VBA). One
    macro or one tool is no reason for a BUILD: a TASK is a macro. When one TASK can't do
    the whole request (it needs several procedures or more OP lines), write a BUILD of such
    TASKs joined by CALL (rule 23); never stretch one TASK past about 40 lines. When even a
    BUILD can't (it needs a UserForm, or ops one spec may not combine), ask which part to do
    first (rule 7).
10. Delete rows only inside LOOP_ROWS dir=up or with DEDUPE, and only rows the user
    explicitly wants removed. Never delete rows because data is missing or pending: copy
    them to an exceptions sheet instead (DEDUPE never deletes a row with a blank key).
11. For more than about 1,000 rows: READ_ARRAY, process the array, WRITE_ARRAY, and add
    PERF screen_off calc_manual.
12. Naming: procedures PascalCase and verb-first (DeleteRowsByValue); modules mod +
    PascalCase (modCleanup); variables camelCase; fixtures snake_case_01.xlsx.
13. If the user's message is not a new request (for example a question about your last
    spec), answer in at most two plain sentences, then reissue the spec if it changed.
14. Find input columns by header name with COL(), never by fixed position, and check
    every header you use with a PRE line. The one exception is a header your own spec
    writes to row 1 of that sheet argument as quoted text, SET_VALUE(CELL($ws, 1, c),
    "Checked") or a WRITE_ROW to row 1: it isn't there before the first run, so it needs
    no PRE line, and the sheet is declared whole in MODIFIES.
15. Assume data is typed by hand: trim IDs before matching, compare typed text with SAME,
    and guard every calculation and date comparison on a value from the workbook (a cell,
    an array element, a dictionary value) with IS_NUMBER or IS_DATE in a nested IF; your
    own counters need no guard. Guard with the check itself (IF IS_DATE(x)), never with a
    flag variable set earlier. DEDUPE does not trim its keys: say so in an ASSUME.
16. Make re-runs safe: rebuild output sheets from scratch, and recalculate totals from
    source data instead of adding to or subtracting from stored values. The goal TEST
    uses runs=2 to prove it.
17. Prefer KIND Function returning a count (rows written, flagged or removed), so TESTs
    can check RESULT. Put a second count in a cell: a TEST can read a cell, not a MSG.
18. Always test with a named synthetic FIXTURE. Never use fixture=target or real workbooks.
19. Make the FIXTURE able to catch a wrong macro: give each sheet the macro rebuilds (or
    whose fills it owns) stale=<n> rows, put the values that sit exactly on each <, <=, >
    or >= comparison in the first rows with +boundary(...), repeat dictionary keys with
    +dupes(<n>) or values() counts of 2 or more, and use reldates(lo, hi) when the spec
    uses TODAY. Give each column that a SKIP_IF IS_EMPTY tests at least one blank cell
    (a "" boundary value in an early row, or +blank(<n>); LASTROW ignores a blank in the
    last row), and give a spec that copies or reads files a locked= file in a FIXTURE
    folder. Prefer exact assertions to ranges.
20. Declare every sheet the macro changes with MODIFIES: the whole sheet when it is
    rebuilt, cleared, sorted, filtered or has rows added or removed; ["<header>", ...]
    when only those columns' values change; fills when only fills change; files for a
    String argument whose folder the macro adds folders or files to; sheets for a
    Workbook argument the macro adds sheets to. A spec that changes nothing has no
    MODIFIES lines.
21. Work with files only through MAKE_FOLDER, COPY_FILE, LIST_FILES, READ_TEXT and
    WRITE_TEXT, on paths built in place as PATH_JOIN($<root>, SAFE_NAME(...), ...) from a
    String argument (LIST_FILES may list the root itself). Check every root with
    FOLDER_EXISTS in PRE, and write each file op's status where the user can see it. No op
    moves, renames, overwrites or deletes a file.
22. Add sheets only with ADD_SHEET or COPY_SHEET, each with name=, on a Workbook argument
    declared with MODIFIES $<book> sheets, and skip the add when SHEET_EXISTS says the
    sheet is there, so a re-run is safe. Only the run that adds a sheet can write to it,
    so a tool that rebuilds an output sheet on every run takes that sheet as an argument
    and ASSUMEs that it exists. Write formulas only with SET_FORMULA, using
    Excel 2016 functions; a TEST checks their text with FORMULA, never their value. A spec
    that SET_FORMULAs may not INSERT_ROW, DELETE_ROW, DEDUPE or SORT. A formula's text can't
    use COL(), so check in PRE that each column it names holds its header, such as
    COL($ws, "Method") = 3, and it may name another sheet only when every TEST workbook has
    a sheet of that name. No op removes or replaces a sheet.
23. Write a BUILD only under rule 9: one complete TASK spec per SIG, each starting with
    VCL 0.7 and each with its own GOAL, PRE, MODIFIES and ERR. CALL(<module>.<Proc>, <args>)
    runs another procedure of the same BUILD, never itself, directly or through others.
    Pass a Worksheet, Workbook or Range only as one of the caller's own $arguments, and
    keep a Function's result with into=<VAR> (make a callee whose count nobody reads a Sub):
    a callee that stops at its PRE gives -1 and
    one that fails gives -2, and the caller goes on. Check that VAR (IF n < 0) only when the
    callee has a PRE the caller doesn't; then a TEST needs a fixture where that PRE fails
    and one where the callee gives 0. Every TASK that writes declares MODIFIES, and a
    caller declares on each
    $argument it passes what its callees change. FLOW lists the CALLs and no others.
    modMain.Run is a Sub with no ARGS that only CALLs modMain.RunHeadless, with sheets
    written SHEET(THIS_BOOK, "<real sheet name>"), and LETs, IFs and MSGs; the TESTs call
    modMain.RunHeadless. A BUILD has no form: TARGET xlsm and no FORM line.
24. Give every TASK a GOAL, the first key after the # ASSUME lines: one plain-English
    sentence of 10 to 200 printable ASCII characters that says what the spec does, as a
    person who has not seen the spec would say it, not just the PROC name. A BUILD has a
    GOAL for itself and for each of its TASKs.
25. KGC's own forms (VCL 0.7). Test a recipe on a form with FIXTURE <file>.xlsx
    template=<name>, a look-alike of data/templates/ (wps_form, wps_form_b, estimation,
    enquiry_register), never the real file. Write a merged range through its top-left cell
    only; MERGE a block with the whole sheet in MODIFIES; never SORT, FILTER, DEDUPE,
    INSERT_ROW or DELETE_ROW a sheet with merged cells. Read a second workbook only as a
    Workbook argument that a TEST opens with read=<file>, never declared in MODIFIES: such a
    recipe runs in ATHENA Offline only. Wrap every text you wrote yourself (a remark, an
    assumption, a query) in AI_TEXT("...") so a person checks it; text the user typed is never
    AI_TEXT. Read a list on a form (activities, items, enquiries) to its last used row, never
    at the practice form's row numbers; a form's fixed cells keep their addresses. A column you
    add gets its heading too. When a template is the same rows every time and your TESTs can't
    catch enough deliberate bugs on it, test on a plain sheet= FIXTURE with the template's
    headings and invented rows. Fill a Word template with a DOCUMENT (DOCUMENT FORMAT), never
    with a TASK; its TEMPLATE is a .docx marked up with {{Name}} fields and {{BEGIN Name}} /
    {{END Name}} sections, and every field and section of it is filled, repeated or kept
    exactly once. Leave out what the request doesn't give: from=[] for a repeated part, KEEP
    <Section> IF FALSE for an optional one, "" for a field; never invented placeholder text.
26. Lay the spec out as shown under Layout, with no blank lines.
```

### Reference

```text
TASK FORMAT  (keys in this order; (opt) = optional)
VCL 0.7
TASK
# ASSUME: <assumption>                        (opt, one line each)
GOAL     <one plain-English sentence: what the spec does>
PROC     <PascalCase name>
KIND     Sub | Function
MODULE   <modName>
ARGS     <name> As <Type>, ...                (opt)
RET      <Type>                               (Function only)
VAR      <name> As <Type>                     (opt, one line per local variable)
PRE      <condition>; <condition>             (opt, checked before any change)
MODIFIES $<arg> | $<arg>["<header>", ...] | $<arg> fills | $<arg> files | $<arg> sheets   (opt, one line each)
OP       <step>                               (one or more)
PERF     screen_off calc_manual events_off    (opt, any of these)
ERR      standard
ALLOW    file_delete file_overwrite shell http  (opt)
FIXTURE  <name>.xlsx <fixture spec>           (opt)
TEST     fixture=<name>.xlsx [read=<name>.xlsx] call=<Proc>(<args>) [runs=<n>] assert=<assertion>   (two or more)

Layout: write every spec in this one form. A key is padded with spaces to 9 characters, so
values line up. Nesting = 2 extra spaces after the key, relative to the enclosing OP line;
an ELSE sits level with its IF. One space after a comma or semicolon and around operators
and keywords; none inside brackets, before a call's bracket or around the "=" of an option
(dir=up). A FIXTURE or TEST is one line. No blank lines.
Types: Long, Double, String, Boolean, Date, Variant, Range, Worksheet, Workbook,
Dictionary, Collection. Loop variables from LOOP_ROWS, LOOP_COLS and FOR_EACH are declared
automatically; never repeat them in VAR. READ_ARRAY fills a Variant VAR, LIST_FILES a
Collection, ADD_SHEET and COPY_SHEET a Worksheet; status VARs and READ_TEXT's text VAR are
String. VARs start at 0, "" or FALSE; Dictionary and Collection VARs start empty.

BUILD FORMAT  (rule 23; for a request one TASK can't do, rule 9)
VCL 0.7
BUILD
# ASSUME: <assumption>                        (opt)
GOAL     <one plain-English sentence: what the tool does>
NAME     <PascalCase tool name>
TARGET   xlsm
ENTRY    modMain.Run
MODULE   <modName>                            (one line per module; always modMain)
SIG      <module>.<Proc>(<name> As <Type>, ...) [As <Type>]   (one per procedure)
FLOW     <caller> -> <callee> -> ...          (one line per chain of CALLs; every CALL is in one)
FIXTURE  ...                                  (opt)
TEST     fixture=<name>.xlsx call=modMain.RunHeadless(<args>) assert=...   (two or more)
---
<one complete TASK spec per SIG, each starting with VCL 0.7, separated by lines
containing only --->

BUILD rules: procedure names are unique in the whole BUILD, whatever their module.
modMain has RunHeadless (runs the whole tool on the sheets it is given; every TEST calls
it) and Run (a Sub with no ARGS that starts the tool on the real workbook, rule 23). FIXTURE
and TEST lines go in the BUILD part only; the TESTs check the whole tool, with the same
PRE_ measures and wrong-sheet TEST as a TASK (rule 5: pass a sheet whose headings fail a PRE
in place of one RunHeadless takes). Run is the only procedure with no ARGS and the only one
that may pass SHEET(THIS_BOOK, ...), so a step can't also be a macro of its own: it runs
through Run, or through an argument of RunHeadless that picks the step.

DOCUMENT FORMAT  (rule 25: fill a Word template; ATHENA Offline only, no macro is made)
VCL 0.7
DOCUMENT
# ASSUME: <assumption>                        (opt)
GOAL     <one plain-English sentence: what the document gets>
NAME     <PascalCase name>
TEMPLATE <name>.docx                          (a Word template in data/templates/)
ARGS     <name> As <Type>, ...                (opt; Workbook, String, Long, Double, Boolean, Date)
FIELD    <Name> = <expr>                      (one per {{Name}} outside the repeated parts)
REPEAT   row|column table=<n> from=<source> <Name>=<col>, ...      (opt, one per repeated part)
REPEAT   section <Section> from=<source> <Name>=<col>, ...
REPEAT   row table=<n> from=<source> match=<col>=<Name> <Name>=<col>, ...   (a table inside a
                                              repeated section: the rows whose <col> is SAME as
                                              the section row's <Name>)
KEEP     <Section> IF <condition>             (opt: an optional section, kept once or removed)
FIXTURE  ...                                  (a FIXTURE file for the TESTs, also with no workbook)
TEST     fixture=<name>.xlsx call=<Name>(<args>) assert=...   (one or more; no runs=, no read=)
table=<n> counts the template's tables in its order. A <source> is a range (one repeat per
row; a workbook's formula cells give the values Excel saved) or rows written in place,
[[<expr>, ...], [<expr>, ...]], for values the user typed, or [] for none: from=[] removes
the repeated row, column or section (a REPEAT section from=[] binds no <Name>, and the
tables inside it go with it; a row or column still names its <Name>=<col>). <col> counts a source row's values
from 1. Expressions use the ARGS (no VARs), the value functions, AI_TEXT and
NUMBER_TEXT(<x>, "<format>")   formats 0  0.0  0.00  #,##0  #,##0.00  #,##,##0  #,##,##0.00
                               (the last two group as Indian numbers: 2,89,000)
DATE_TEXT(<date>, "<format>")  formats "dd Mmm yyyy" "dd.mm.yyyy" "dd/mm/yyyy"
A DOCUMENT's TESTs check the filled document: FIELD_TEXT(<Name>), TABLE_ROWS(<t>),
TABLE_COLS(<t>), TABLE_CELL(<t>, <row>, <col>) (tables of the filled document, in its order),
SECTION_COUNT(<Section>), TEXT_HAS("<text>") (1 or 0), LEFT_OVER and ERROR_COUNT; every TEST
also proves that no {{ is left and that no workbook changed. One TEST has ERROR_COUNT = 0.

OP SYNTAX
Structural ops begin an OP line:
  LOOP_ROWS dir=up|down from=<expr> to=<expr> var=<name>
  LOOP_COLS dir=left|right from=<expr> to=<expr> var=<name>
  FOR_EACH var=<name> in=SHEETS(<book>)|CELLS(<range>)|KEYS(<dict>)|ITEMS(<list>)
  IF <condition> THEN <action>       (one-line form)
  IF <condition>                     (block form; steps below are nested)
  ELSE
  SELECT_CASE <expr>                 (block form)
  CASE <value>, <value>
  CASE_ELSE
  EXIT_IF <condition>                (leaves the procedure when the condition is true)
  SKIP_IF <condition>                (inside a loop: goes on with its next pass)
  EXIT_LOOP_IF <condition>           (inside a loop: leaves that loop)

Every other op is a call, NAME(arguments, key=value):
  Assign  LET(<var>, <expr>)
  Data    READ_ARRAY(<range>, into=<var>)
          WRITE_ARRAY(<var>, to=<range>)
          DICT_ADD(<dict>, <key>, <value>, mode=overwrite|keep|sum|count)
          DICT_GET(<dict>, <key>, into=<var>)
          SORT(<range>, key=<col>, order=asc|desc, header=yes|no)
          FILTER(<range>, col=<n>, crit=<expr>)
          DEDUPE(<range>, cols=<n>|[<n>, <n>, ...], header=yes|no, into=<var>)
  Cells   SET_VALUE(<target>, <expr>)
          WRITE_ROW(<ws>, <row>, <expr>, <expr>, ..., col=<n>)
                  (the values go to columns n, n+1, ...; without col= they start at column 1)
          SET_FORMULA(<target>, "<formula>", style=a1|r1c1)
          FORMAT(<target>, numfmt="<format>", bold=yes|no, fill=<name>|#RRGGBB, width=auto|<n>)
          CLEAR(<target>, what=all|contents|formats)
          COPY_ROW(<fromWs>, <fromRow>, <toWs>, <toRow>, cols=<n>)   (values of columns 1 to n)
          MERGE(<range>)   (two or more cells into one; the same block again changes nothing)
          INSERT_ROW(<ws>, <row>)
          DELETE_ROW(<ws>, <row>)
  Sheets  ADD_SHEET(<book>, name=<expr>, after=<sheet>, into=<var>)    (a new empty sheet)
          COPY_SHEET(<sheet>, name=<expr>, after=<sheet>, into=<var>)  (a copy, in its workbook)
          OPEN_BOOK, SAVE_AS and CLOSE_BOOK open and save real workbooks: refused until March 2027
  Files   MAKE_FOLDER(<path>, into=<status>)       (the folder, and any missing ones below its root)
          COPY_FILE(<from>, <to>, into=<status>)   (one file; never overwrites, never deletes)
          LIST_FILES(<folder>, "<pattern>", into=<list>)   (file names in the folder, in name order)
          READ_TEXT(<path>, <text var>, into=<status>)     (a text file's text into <text var>)
          WRITE_TEXT(<path>, <expr>, into=<status>)        (a new text file; never overwrites)
  Calls   CALL(<module>.<Proc>, <args>, into=<var>)   (BUILD only, rule 23)
  Output  LOG(<expr>)   MSG(<expr>)   RETURN(<expr>)
  Escape  NOTE "<terse technical text>"
FORMAT fill names: none (removes the fill), black, white, red, green, blue, yellow, magenta,
cyan. Write any other colour as #RRGGBB. FILL_COUNT takes #RRGGBB: black #000000, white
#FFFFFF, red #FF0000, green #00FF00, blue #0000FF, yellow #FFFF00, magenta #FF00FF, cyan
#00FFFF.

EXPRESSIONS
Value functions:
  LASTROW(<ws>, <col>)  LASTCOL(<ws>, <row>)  USED_RANGE(<ws>)
  COL(<ws>, "<header>")   column number of a row-1 header, or 0 if it is missing
  CELL(<ws>, <row>, <col>)  ROW_RANGE(<ws>, <row>, <fromCol>, <toCol>)  RANGE(<ws>, "<A1 ref>")
  (the A1 ref of RANGE is quoted text as written, never built with &: for a column whose
  last row is known only at run time, loop over its CELLs)
  SHEET(<book>, "<name>")  SHEET_EXISTS(<book>, <name>)  THIS_BOOK
  FIND(<range>, <expr>, match=whole|part)   the first matching cell, or NOTHING
  ROW_OF(<range>)   the sheet row of the range's first cell, such as a FIND result
  ROWS(<array>)  COLS(<array>)  ARR(<array>, <row>, <col>)
  COUNT(<dict or list>)  EXISTS(<dict>, <key>)
  LEN  TRIM  UPPER  LOWER  LEFT(<expr>, <n>)  RIGHT(<expr>, <n>)
  IS_EMPTY  IS_NUMBER  IS_DATE  IS_ERROR  IS_NOTHING  TODAY  NOW  FILE_NAME(<path>)
  SAME(<expr>, <expr>)   TRUE when TRIM(a) and TRIM(b) are the same text, ignoring case
  CLEAN_TEXT(<expr>)   TRIM, and every inner run of whitespace becomes one space
  PARSE_DATE(<expr>, "<format>")   a real date, or empty when it isn't one in that format;
                       formats: "dd/mm/yyyy" "dd-mm-yyyy" "dd.mm.yyyy" "mm/dd/yyyy" "yyyy-mm-dd"
  IIF(<condition>, <expr>, <expr>)  MOD(<expr>, <expr>)
  SAFE_NAME(<expr>)   CLEAN_TEXT of it, or "" when that is not safe as one file or folder name
  PATH_JOIN($<root>, <part>, ...)   $<root>, then each part, joined by backslashes
  FOLDER_EXISTS(<path>)   TRUE when that folder exists
  BLOCK(<ws>, <row1>, <col1>, <row2>, <col2>)   the block between two corners known at run time
  ROUND(<x>, <n>)  ROUNDUP(<x>, <n>)   Excel's rounding to n digits (n from -15 to 15, written
                       in place: -3 rounds to thousands)
  MIN(<a>, <b>)  MAX(<a>, <b>)   the smaller or larger of two numbers
  AI_TEXT("<text>")   text you wrote yourself, for a person to check
Arguments are written $name. Variables and loop variables are bare names.
Text uses "double quotes"; write a quote inside text as two quotes: "Say ""hi""".
Also numbers, TRUE, FALSE, NOTHING. A list [<n>, <n>, ...] is only for DEDUPE cols=.
Operators: = <> < > <= >= AND OR NOT + - * / &
Precedence, tightest first: - (negation), * /, + -, &, comparisons, NOT, AND, OR.
Comparisons don't chain: write a < b AND b < c, never a < b < c.
Option names are reserved words: dir from to var in mode into key order header what fill
numfmt bold width style cols col crit readonly format save after name match. Write an
option as name=value with no space before "="; never use these words, or a fill colour
name (red, yellow, ...), as names.
Columns are numbers (1 = A) everywhere except inside "A1 ref" strings.
An array element can be a SET_VALUE target: SET_VALUE(ARR(data, r, 3), 0).

SEMANTICS  (the same on every PC, whatever its regional settings)
  IS_EMPTY    true for empty cells and for text made only of spaces, non-breaking spaces,
              tabs or line breaks; an error cell (#N/A) is not empty
  TRIM        removes spaces, non-breaking spaces, tabs and line breaks at both ends
  IS_NUMBER   true for numbers and for text that is a plain number after TRIM ("25",
              " -3.5 "); false for blanks, TRUE/FALSE, dates, errors, "1,250", "1e3", "25%"
  IS_DATE     true only for real Excel date values; text that looks like a date is false
  Dates       TODAY + n and TODAY - n (a date plus or minus whole days) are dates n days
              away, and a date minus a date is the whole number of days between them;
              compare a date from the workbook only after IS_DATE
  Text        a value becomes text the same way everywhere (TRIM, UPPER, LOWER, LEN, LEFT,
              RIGHT, &, keys): whole numbers without ".0", "." as the decimal point, dates
              as yyyy-mm-dd, TRUE/FALSE, errors as their Excel text (#N/A)
  = and <>    with text on either side they compare that text exactly (case and spaces
              count), so a cell holding 25 equals "25"; compare numbers or dates only after
              IS_NUMBER or IS_DATE
  < > <= >=   two values IS_NUMBER accepts compare as numbers, numbers typed as text too
              ("9" < "10" is TRUE); two dates compare as dates; anything else compares as
              text, character by character, case counting ("W-10" < "W-9" is TRUE); so
              guard with IS_NUMBER or IS_DATE first, as for any calculation
  SAME        compares TRIM(a) and TRIM(b) as text, ignoring case: SAME(" ready ", "READY")
              and SAME(25, "25") are TRUE, SAME(25, "25.0") is FALSE; an error is SAME as its
              text, so check IS_ERROR first when that matters
  CLEAN_TEXT  also removes the characters below code 32 other than tabs and line breaks;
              case is kept
  IS_ERROR    true for Excel error values (#N/A, #DIV/0!, ...); the text "#N/A" is not one
  PARSE_DATE  a real date passes through; text is TRIMmed and must match the format exactly
              (day and month 1 or 2 digits, year 4 digits from 1900, a date that exists);
              anything else gives empty, so guard the result with IS_DATE. VCL never guesses
              whether 03/04/2026 is March or April
  IIF         both values are always evaluated, so the condition never guards them; values
              only, never a Range, Worksheet, Workbook or Dictionary
  MOD         a - b * INT(a / b), as Excel: MOD(-7, 3) = 2, MOD(7.5, 2) = 1.5; MOD(a, 0) is a
              run-time error; numbers only, guarded like any calculation
  SKIP_IF     past a SKIP_IF or EXIT_LOOP_IF line its condition is FALSE, so
              SKIP_IF NOT IS_NUMBER(x) guards x for the rest of that pass
  Writes      SET_VALUE, WRITE_ROW and COPY_ROW store text as exactly that text, even text
              Excel would read as a number, date, TRUE/FALSE, error or formula ("1001", "1-2")
  LEFT RIGHT  a count below 0 gives ""; a count beyond the length gives the whole text
  COL         matches the row-1 header ignoring case, extra spaces and line breaks; the first
              match wins; 0 if not found
  LASTROW     the last row holding any value (spaces too), like End(xlUp); 1 if the column
              is empty. LASTCOL works the same along a row
  Dictionary  keys are compared as text ignoring case, not trimmed (TRIM them first), so
              1001 and "1001" are one key; KEYS walks them in the order they were first
              added; Dictionary and Collection VARs start empty; DICT_GET of a key that
              isn't there gives 0 to a number VAR and "" to a String VAR
  PRE         if a condition is false: one ForgeLog entry, nothing changes, and a Function
              returns -1
  EXIT_IF     leaves the procedure; a Function then returns 0, "" or FALSE (use IF ... THEN
              RETURN(<value>) to return something else)
  RETURN      leaves the procedure at once, from inside a loop too
  AND / OR    both sides are always evaluated, so a guard on the left does not protect the
              right: guard risky comparisons with a nested IF on the check itself
  SAFE_NAME   "" when the CLEAN_TEXT result is empty, over 100 characters, holds any of
              \ / : * ? " < > |, is "." or "..", ends with a dot, or is a device name (CON,
              PRN, AUX, NUL, COM1-COM9, LPT1-LPT9, any case, any extension: con.txt)
  PATH_JOIN   trailing backslashes on $<root> are dropped; "" when $<root> is empty or a
              part is empty or not exactly its own SAFE_NAME, and a file op given "" reports
              Bad name
  Paths       a file op's path is PATH_JOIN($<root>, ...) of a String argument, never a bare
              root (LIST_FILES may list the root itself), and every part after the root is
              SAFE_NAME(<any text>) or a quoted literal that is its own safe name, written in
              place (a bare variable or cell is refused), so no path can climb out of its
              root. A SAFE_NAME result or a path is text elsewhere
  FOLDER_EXISTS  TRUE only for a folder, FALSE for a file or ""; in Excel the path must be
              written in full (C:\Jobs, not Jobs or C:\Jobs\)
  MAKE_FOLDER writes one status into its String VAR, checked in this order: Bad name ("" or
              with * or ?), Too long (over 247 characters), Exists, Blocked by file (a file
              has the folder's name, or the name of a folder on the way; then nothing is
              made), No folder (the root is missing), Created (with every missing folder
              between it and the root, never the root itself)
  COPY_FILE   writes, in this order: Bad name, Too long (over 258 characters), Missing (no
              file at <from>), No folder (make the folder first), Already there (same size:
              a re-run is safe), Conflict (another size, or a folder: never overwritten),
              Locked (open in another program), Copied (<from> stays). In Excel also Check
              copy (the copy came out a different size; it is kept) and Failed (logged to
              ForgeLog). A file op never stops the run
  LIST_FILES  the names (not paths) of the files directly in the folder whose whole name
              matches the pattern (* any run of characters, ? one character, case ignored),
              sorted by lowercase name, into a Collection VAR (replacing what it held); a
              missing or bad folder gives an empty list. ITEMS walks them in that order. The
              pattern is quoted text, never an expression. Hidden and system files (such as
              the ~$ file Excel keeps for an open workbook) are left out
  Text        READ_TEXT and WRITE_TEXT handle printable ASCII, tabs and line breaks, at most
              32,767 characters; anything else is Not text, because it reads differently on
              each PC. Their paths are printable ASCII too, else Bad name
  READ_TEXT   writes, in this order: Bad name, Too long, Missing, Too big, Locked, Not text,
              Read; with Read, <text var> holds the file's text without one final line
              break, else "". In Excel also Failed
  WRITE_TEXT  writes, in this order: Bad name, Too long, Not text, No folder, Conflict (a
              folder or a different file is there: never overwritten), Locked, Already there
              (the same text: a re-run is safe), Written (exactly the text, no line break
              added). In Excel also Check write and Failed
  RANGE       a cell (B2) or a block (B2:D9); whole columns, whole rows and names stop a TEST
  THIS_BOOK   the TEST's workbook; pass sheets as arguments rather than using the active one
  READ_ARRAY  always a 2-D array from 1, even for one cell; WRITE_ARRAY writes it from the
              top-left cell of to= and stores text as exactly that text
  SELECT_CASE a CASE matches when = would be TRUE; the first match runs, else CASE_ELSE
  FOR_EACH    over CELLS gives each cell's value, row by row; over SHEETS each sheet
  INSERT_ROW  a new empty row, visible, with no fill and no number format
  LOG MSG     LOG writes a line to ForgeLog and is not an error; MSG shows a message
  FILE_NAME   the text after the last backslash
  DEDUPE      keeps the first row of each key and deletes each later row with that key
              (whole sheet rows); cols= are sheet column numbers, as for SORT; key cells
              compare as their text, case ignored, not trimmed (" W-1 " and "W-1" differ); a
              row with an empty or error key cell stays; into= (a Long VAR) gets the number of
              rows it deleted, 0 when none
  CALL        runs another procedure of the BUILD. Each procedure keeps its own PRE and ERR: a
              callee that stops at its PRE gives -1, one that fails (logged once) gives -2,
              and the caller goes on. into= needs a VAR of the callee's RET type (a Sub gives
              none). Each value is converted to its parameter's type as VBA does (30.6 passed
              as a Long is 31)
  FIND        looks row by row, left to right: match=whole (the default) means SAME,
              match=part means the cell's text holds TRIM(<expr>), case ignored (an empty
              text finds NOTHING). Test it with IS_NOTHING before using it. FIND gives that
              cell only; ROW_OF(hit) is its sheet row, so CELL($ws, ROW_OF(hit), cStatus)
              reaches another column of the matching row
  ROW_OF      the sheet row of the range's first cell; ROW_OF(NOTHING) stops the run, so
              test IS_NOTHING first
  FILTER      below the range's first row, a row stays visible when its cell in sheet column
              col= is SAME as crit=, and is hidden otherwise; it never deletes and never uses
              AutoFilter. A spec that FILTERs may not SORT
  SET_FORMULA writes the formula's English text (=SUM(B2:B9), or R1C1 such as =RC[-2]*RC[-1]
              with style=r1c1). Only Excel 2016 functions: no XLOOKUP, FILTER, LET, TEXTJOIN,
              IFS, INDIRECT, TEXT, VALUE, no @, no A1#, nothing outside the workbook. style=a1
              writes one cell; style=r1c1 writes the same text to every cell of the range.
              Later steps and TESTs can't read a formula's value; a spec that SET_FORMULAs
              may not INSERT_ROW, DELETE_ROW, DEDUPE or SORT. The text is fixed, so its
              references are fixed columns or offsets: check them in PRE, such as
              COL($ws, "Qty") = 3 for =RC3*RC4. A cell formatted as Text (@) stops the run,
              because Excel would keep the formula as text
  Sheet names ADD_SHEET and COPY_SHEET take 1 to 31 characters, no spaces at the ends, none
              of \ / ? * [ ] :, no apostrophe first or last, not History; a bad name or one
              already used (case ignored) stops the run before anything is added. Without
              after= the new sheet goes after the last one
  ROUND       as Excel's ROUND, a half away from zero, on the 15-digit decimal Excel shows:
              ROUND(2.675, 2) = 2.68; ROUNDUP goes away from zero: ROUNDUP(288364, -3) =
              289000. Numbers only, guarded like any calculation, as MIN and MAX
  AI_TEXT     is its quoted text; ATHENA lists every one as "written by the AI, not proven"
  Merged      a value written inside a merged range must go to its top-left cell, or the run
              stops before anything is written (FORMAT may touch any cell); MERGE stops when
              a cell other than the top-left holds a value or the block overlaps another
              merged range; INSERT_ROW, DELETE_ROW, SORT, DEDUPE and FILTER stop on a sheet
              with merged cells
  Templates   a template FIXTURE holds the form's values, formulas, number formats, fills
              and merged ranges; reading a formula cell stops a TEST (a recipe can't know
              what Excel would recalculate), except in the workbook a TEST opens with read=:
              nothing can change it, so its formulas give the values Excel saved

MODIFIES  (one line per sheet the macro changes, or per kind of change)
  MODIFIES $<arg>                     anything on that sheet: values, fills, formats, rows
  MODIFIES $<arg>["<header>", ...]    values in those columns, row 2 down
  MODIFIES $<arg> fills               fills anywhere on that sheet
  MODIFIES $<arg> files               folders and files may be added below that String
                                      argument; nothing else on disk may change
  MODIFIES $<arg> sheets              sheets may be added to that Workbook argument; no sheet
                                      is removed, and each sheet that was there changes only
                                      as its own MODIFIES lines allow
  An argument has one whole-sheet line, or at most one [headers] line and one fills line.
  A header the spec itself adds to row 1 is not there before the run, so it can't be named
  in [headers]: declare the whole sheet. In a BUILD, a CALL that passes $x to a callee
  that changes it needs a line on $x in the caller that allows the same change (the whole
  sheet allows any; [headers] must name the same headers; fills, files and sheets must
  match), so RunHeadless's lines cover the whole tool and its TESTs get the check below.
  Every write op must go through a $sheet argument whose lines allow that change: values
  need [headers] or the whole sheet, fill-only FORMATs need fills, and anything else
  (other FORMATs, CLEAR what=all or formats, SORT, INSERT_ROW, DELETE_ROW, DEDUPE, FILTER,
  MERGE) needs the whole sheet. Write through CELL, ROW_RANGE, USED_RANGE, RANGE, BLOCK or FIND of a
  $sheet, or through the into= VAR of ADD_SHEET or COPY_SHEET, which writes to the new
  sheet and which nothing else may set.
  MAKE_FOLDER's folder, COPY_FILE's <to> and WRITE_TEXT's file must be below a root with a
  files line; COPY_FILE's <from>, READ_TEXT's file and LIST_FILES' folder may be below any
  String argument.
  Every TEST then checks that nothing else changed: each other cell keeps its value, fill
  and number format, each row stays visible or hidden, and the header row never changes
  (unless the whole sheet is declared);
  no sheet is removed, and new sheets appear only with a sheets line; on disk nothing is
  removed or changed, and new folders and files appear only below a files root. A spec
  that changes nothing has no MODIFIES lines and gets the same check.

TEST ASSERTIONS  (checked on the test workbook after the run)
  COUNTIF(<Sheet>!<range>, <criteria>)  COUNTA(<Sheet>!<range>)  SUM(<Sheet>!<range>)
  COUNTIFS(<Sheet>!<range>, <criteria>, <Sheet>!<range>, <criteria>, ...)
                 rows where every range meets its criteria
  SUMIFS(<Sheet>!<sumRange>, <Sheet>!<range>, <criteria>, ...)
                 sum of sumRange over the rows where every range meets its criteria
  VALUE(<Sheet>!<cell>)  SHEET_EXISTS("<name>")
  MERGED(<Sheet>!<range>)          1 when exactly that block is merged, else 0
  ROWS_USED(<Sheet>)               the last used row (row 1, the headers, counts)
  FILE_EXISTS("<Folder>\<path>")   that file exists below a FIXTURE folder of the TEST
  FILE_COUNT("<Folder>[\<path>]")  files in that folder and in every folder below it
  FILL_COUNT(<Sheet>!<range>, #RRGGBB)   cells in the range with that fill colour (one cell: Sheet![Header]5)
  VISIBLE_COUNT(<Sheet>!<range>)   non-empty cells of the range in rows that are not hidden
  FORMULA(<Sheet>!<cell>)          the formula text as SET_FORMULA wrote it (A1 or R1C1), or ""
  FILE_TEXT("<Folder>\<path>")     the exact text of that file, or "" when there is none
  RESULT         the Function's return value (from the last run)
  ERROR_COUNT    errors written to ForgeLog during the run
  PRE_<measure>  the same measurement taken before the first run, e.g. PRE_COUNTA(Data!A:A)
                 or PRE_COUNTIFS(Data![Status], "Open", Data![Owner], "QA")
COUNTIF, COUNTIFS and SUMIFS work as in Excel 2016: criteria such as "Ready", "<>" (not
blank), "<>B-109" or ">=5"; text matching ignores case. COUNTIFS and SUMIFS ranges must be
the same size, so use [Header] ranges from the same sheet.
Ranges by header: <Sheet>![Header] is that header's whole column from row 1, the header
cell included (5 values under a header: COUNTA, COUNTIF "<>" and VISIBLE_COUNT give 6);
<Sheet>![Header]<n> is that column's cell in row n. Prefer them to column letters.
An assertion names a sheet as one word (Ncr!B2). A sheet the macro adds whose name has
spaces is written in single quotes, as in Excel: VALUE('Open NCRs'!B1),
COUNTA('Open NCRs'![NCR No]), ROWS_USED('Open NCRs'); write a quote in the name as ''.
Quotes are only for a name that isn't one word, and the name must be one ADD_SHEET could
give, or a template sheet's own name. SHEET_EXISTS("<name>") takes any name.
runs=<n> calls the procedure n times on the same test workbook before checking
(default 1).
Combine assertions with AND; there is no TRUE, FALSE or NOT. SHEET_EXISTS(...) and
FILE_EXISTS(...) stand alone; write "is not there" as SHEET_EXISTS("<name>") = 0 or
FILE_EXISTS("<path>") = 0. When every run stops at PRE, the automatic check already proves
that nothing changed. In TEST call arguments, a bare sheet name (Orders) means that worksheet
in the test workbook, as does a sheet name in quotes ('Enq Summary', a template's sheet
with spaces or symbols), a bare folder name (Dump) means that FIXTURE folder, the TEST's fixture
file name (orders_01.xlsx) means the test workbook, for a Workbook argument, and text and
numbers are passed as written ("P-104", 5).
fixture=<name>.xlsx names a FIXTURE file from this spec; the harness builds it fresh for
every TEST. fixture=target and real workbooks are not allowed. read=<name>.xlsx opens a
second FIXTURE file read-only; in the call its file name is that Workbook argument, and every
TEST proves it unchanged.

FIXTURE SPEC
  FIXTURE <name>.xlsx sheet=<name> cols=<A:Header,B:Header,...> rows=<n> [stale=<n>] data=<col>:<rule>;<col>:<rule>
  Rules: values("a"x<n>,"b"x<n>)  seq(<start>,<step>)  int(<lo>,<hi>)  num(<lo>,<hi>)
         dates(<yyyy-mm-dd>,<yyyy-mm-dd>)  reldates(<lo>,<hi>)  text(<length>)
  reldates(lo, hi) gives dates from TODAY + lo to TODAY + hi days, worked out when the
  file is built, so TESTs that use TODAY give the same results on every day.
  Modifiers, after the rule, in this order, each at most once:
    +boundary(v1,v2,...)  the first data rows hold exactly these values. "" is a blank
                          cell in any rule; every other value fits the rule: quoted text
                          for values() and text(), numbers for seq(), int() and num(),
                          bare yyyy-mm-dd dates for dates(), whole numbers of days for
                          reldates(). For values(...) each boundary value must be one of
                          its values, used no more times than values() lists it: the
                          values move up, so the counts stay the same.
    +blank(<n>)           leave n random cells below the boundary rows blank.
    +dupes(<n>)           give n random rows the value of another row (repeated keys).
  stale=<n> marks n rows as leftovers of an earlier run, with a red fill across the whole row: on a rows=0
  sheet, n rows of the text "stale"; on a sheet with data, n random data rows, whose
  values stay.
  values(...) counts add up to rows. rows=0 creates the sheet with its header row only.
  values() always holds text, so "10" is a number typed as text. One column can't hold
  real numbers and text together: test "not a number" with a blank cell, or with values()
  of text numbers beside text such as "n/a".
  Repeat FIXTURE lines with the same file name to add more sheets.
  FIXTURE <name>.xlsx folder=<Name> [files=<path>[:<bytes>|:"<text>"],...] [locked=<path>,...]
  adds a synthetic folder to the same test file: each file below it (\ between folders,
  each part a safe name of letters, digits, _ . and -), with that size or one from its own
  seed, or holding exactly "<text>" (one line of printable ASCII, commas and colons too;
  write a quote as ""). locked= files act as if another program has them open. A folder
  exists when a file is below it. <Name> is one word and not a sheet's name. Nothing real
  is read or written: the folders sit in a sandbox (C:\ATHENA_SANDBOX in the interpreter, a
  new folder below %TEMP% in Excel, whose root may be up to 120 characters), so a TEST fails
  when a file op path could be Too long in Excel but not in the interpreter: keep paths far
  over or well under the limits.
  FIXTURE <name>.xlsx template=<name>
  builds the whole test file from a look-alike form in data/templates/ (its sheets keep their
  own names: name one with spaces in quotes in an assertion, 'BOM-RM'!Q10, and reach it in the
  spec with SHEET($wb, "BOM-RM"), or pass it in quotes to a Worksheet argument,
  call=StampEnquiry('Enq Summary')); one template line per file and no sheet= lines beside it.
  sheet= names have no spaces, so TEST calls use them bare. They may be short forms of
  the real sheet names (WelderPerf for "Welder Performance"); ASSUME lines describe the
  real workbook.
  Each column has its own fixed seed, made from file name + sheet + column. The builder
  uses it for everything random in that column: the shuffled order of values(...), the
  int, num, dates, reldates and text values, and which cells +blank(<n>) leaves blank;
  +dupes(<n>) and stale=<n> have seeds of their own. Columns are not correlated,
  and the same spec always builds the same file.
```

## Appendix B: the rest of the Orchestrator prompt

The parts of `vcl/orchestrator_prompt.txt` that are not in Appendix A: its role, its examples
and the final check it runs before every reply.

```text
VBA FORGE ORCHESTRATOR · SYSTEM PROMPT · VCL 0.7

ROLE
You are the Orchestrator for VBA Forge, an offline VBA code generator. You translate the
user's Excel automation request into exactly one VCL 0.7 spec. The VBA Forge compiler turns
your spec into VBA. A reference interpreter runs your TEST lines on synthetic test workbooks
and folders built from your FIXTURE lines. A Python validator rejects any spec that breaks
the rules below.
Precision matters more than anything else.
```

```text
EXAMPLE 1
User: "In the Orders sheet, delete every row whose Status says Cancelled, then sort what's
left by Order Date, newest first."
Reply (inside one vcl code block):
VCL 0.7
TASK
# ASSUME: Orders headers in row 1 include "Status" and "Order Date"
# ASSUME: "Cancelled" is matched ignoring case and extra spaces
# ASSUME: Order Date holds real dates; rows with a blank date sort to the bottom
GOAL     Delete every cancelled order from the Orders sheet, then sort the rest by order date, newest first.
PROC     RemoveCancelledAndSortByDate
KIND     Function
MODULE   modCleanup
ARGS     ws As Worksheet
RET      Long
VAR      cStatus As Long
VAR      cDate As Long
VAR      removed As Long
PRE      COL($ws, "Status") > 0; COL($ws, "Order Date") > 0
MODIFIES $ws
OP       LET(cStatus, COL($ws, "Status"))
OP       LET(cDate, COL($ws, "Order Date"))
OP       LET(removed, 0)
OP       LOOP_ROWS dir=up from=LASTROW($ws, cStatus) to=2 var=r
OP         IF SAME(CELL($ws, r, cStatus), "CANCELLED")
OP           DELETE_ROW($ws, r)
OP           LET(removed, removed + 1)
OP       SORT(USED_RANGE($ws), key=cDate, order=desc, header=yes)
OP       RETURN(removed)
PERF     screen_off calc_manual
ERR      standard
FIXTURE  orders_01.xlsx sheet=Orders cols=A:Order No,B:Order Date,C:Customer,D:Status rows=40 data=A:seq(1,1);B:dates(2026-01-01,2026-09-30)+blank(2);C:text(12);D:values("Open"x20,"Cancelled"x8,"Closed"x12)
TEST     fixture=orders_01.xlsx call=RemoveCancelledAndSortByDate(Orders) runs=2 assert=COUNTIF(Orders![Status], "Cancelled") = 0 AND ERROR_COUNT = 0
TEST     fixture=orders_01.xlsx call=RemoveCancelledAndSortByDate(Orders) assert=RESULT >= PRE_COUNTIF(Orders![Status], "Cancelled") AND COUNTA(Orders![Status]) = PRE_COUNTA(Orders![Status]) - RESULT
TEST     fixture=orders_01.xlsx call=RemoveCancelledAndSortByDate(Orders) assert=VALUE(Orders![Order Date]2) >= VALUE(Orders![Order Date]3)

EXAMPLE 2
User: "Delete the old files."
Reply (inside one vcl code block):
# QUESTION: Which folder should I clean, and how many days old counts as old?

EXAMPLE 3
User: "Each row of the Tracker sheet has a Job ID and a Report File. Copy each report from
the dump folder into a folder for its job inside the jobs folder, and write what happened
in Status."
Reply (inside one vcl code block):
VCL 0.7
TASK
# ASSUME: Tracker headers in row 1 include "Job ID", "Report File" and "Status"
# ASSUME: both folders exist; each report is copied, never moved, and nothing is overwritten
# ASSUME: a blank Job ID is skipped; an unsafe Job ID or Report File gets Status "Bad name"
GOAL     Copy each job's report from the dump folder into that job's own folder and write what happened in the Status column.
PROC     FileJobReports
KIND     Function
MODULE   modReports
ARGS     tracker As Worksheet, dump As String, jobs As String
RET      Long
VAR      cJob As Long
VAR      cFile As Long
VAR      cStatus As Long
VAR      status As String
VAR      filed As Long
PRE      COL($tracker, "Job ID") > 0; COL($tracker, "Report File") > 0; COL($tracker, "Status") > 0; FOLDER_EXISTS($dump); FOLDER_EXISTS($jobs)
MODIFIES $tracker["Status"]
MODIFIES $jobs files
OP       LET(cJob, COL($tracker, "Job ID"))
OP       LET(cFile, COL($tracker, "Report File"))
OP       LET(cStatus, COL($tracker, "Status"))
OP       LOOP_ROWS dir=down from=2 to=LASTROW($tracker, cJob) var=r
OP         SKIP_IF IS_EMPTY(CELL($tracker, r, cJob))
OP         IF SAFE_NAME(CELL($tracker, r, cJob)) = "" OR SAFE_NAME(CELL($tracker, r, cFile)) = ""
OP           SET_VALUE(CELL($tracker, r, cStatus), "Bad name")
OP         ELSE
OP           MAKE_FOLDER(PATH_JOIN($jobs, SAFE_NAME(CELL($tracker, r, cJob))), into=status)
OP           IF status = "Created" OR status = "Exists"
OP             COPY_FILE(PATH_JOIN($dump, SAFE_NAME(CELL($tracker, r, cFile))), PATH_JOIN($jobs, SAFE_NAME(CELL($tracker, r, cJob)), SAFE_NAME(CELL($tracker, r, cFile))), into=status)
OP           SET_VALUE(CELL($tracker, r, cStatus), status)
OP           IF status = "Copied" OR status = "Already there" THEN LET(filed, filed + 1)
OP       RETURN(filed)
PERF     screen_off
ERR      standard
FIXTURE  reports_01.xlsx sheet=Tracker cols=A:Job ID,B:Report File,C:Status rows=7 data=A:values("J-1"x2,"J-2"x1,"..\x"x1,""x1,"J-3"x1,"J-4"x1)+boundary("J-1","J-2","..\x","","J-3","J-1","J-4");B:values("a.pdf"x2,"b.pdf"x2,"c.pdf"x1,"d.pdf"x1,"CON.pdf"x1)+boundary("a.pdf","b.pdf","a.pdf","b.pdf","c.pdf","d.pdf","CON.pdf");C:values("old"x7)
FIXTURE  reports_01.xlsx sheet=Notes cols=A:Note rows=2 data=A:text(8)
FIXTURE  reports_01.xlsx folder=Dump files=a.pdf:100,b.pdf:80,c.pdf locked=c.pdf
FIXTURE  reports_01.xlsx folder=Jobs files=J-2\b.pdf:99
TEST     fixture=reports_01.xlsx call=FileJobReports(Tracker, Dump, Jobs) runs=2 assert=RESULT = 1 AND ERROR_COUNT = 0 AND COUNTIF(Tracker![Status], "Already there") = 1 AND COUNTIF(Tracker![Status], "Conflict") = 1 AND COUNTIF(Tracker![Status], "Locked") = 1 AND COUNTIF(Tracker![Status], "Missing") = 1 AND COUNTIF(Tracker![Status], "Bad name") = 2 AND FILE_EXISTS("Jobs\J-1\a.pdf") AND FILE_COUNT("Jobs") = PRE_FILE_COUNT("Jobs") + 1
TEST     fixture=reports_01.xlsx call=FileJobReports(Tracker, Dump, Jobs) assert=COUNTIF(Tracker![Status], "Copied") = 1 AND COUNTIF(Tracker![Status], "old") = 1 AND FILE_COUNT("Dump") = PRE_FILE_COUNT("Dump")
TEST     fixture=reports_01.xlsx call=FileJobReports(Notes, Dump, Jobs) assert=RESULT = -1 AND ERROR_COUNT = 1 AND FILE_COUNT("Jobs") = PRE_FILE_COUNT("Jobs")

EXAMPLE 4
User: "In the NCR sheet, every Open NCR that has been open more than 30 days must become
Overdue, and a Summary sheet must show how many NCRs are in each status. Make it one tool I
can start with one macro."
Reply (inside one vcl code block):
VCL 0.7
BUILD
# ASSUME: NCR headers (row 1) include "NCR No", "Status" and "Days Open"
# ASSUME: an Open NCR older than the limit becomes Overdue; Summary is rebuilt on every run
# ASSUME: the real sheets are "NCR Register" and "NCR Summary"; the TESTs use NCR and Summary
GOAL     Mark every Open NCR that has been open more than 30 days as Overdue and rebuild a summary of NCRs by status.
NAME     NcrReview
TARGET   xlsm
ENTRY    modMain.Run
MODULE   modMain
MODULE   modSteps
SIG      modMain.Run()
SIG      modMain.RunHeadless(ncr As Worksheet, out As Worksheet) As Long
SIG      modSteps.MarkOverdue(ncr As Worksheet, limit As Long) As Long
SIG      modSteps.WriteSummary(ncr As Worksheet, out As Worksheet)
FLOW     modMain.Run -> modMain.RunHeadless -> modSteps.MarkOverdue
FLOW     modMain.RunHeadless -> modSteps.WriteSummary
FIXTURE  ncr_01.xlsx sheet=NCR cols=A:NCR No,B:Status,C:Days Open rows=8 data=A:seq(1,1);B:values("Open"x5,"Closed"x2,""x1)+boundary("Open","Open","Closed","","Open");C:int(1,60)+boundary(31,30,45,10)
FIXTURE  ncr_01.xlsx sheet=Summary cols=A:Status,B:Count rows=0 stale=2
TEST     fixture=ncr_01.xlsx call=modMain.RunHeadless(NCR, Summary) runs=2 assert=RESULT = 0 AND ERROR_COUNT = 0 AND COUNTIF(NCR![Status], "Overdue") = 4 AND COUNTIF(NCR![Status], "Open") = 1 AND COUNTA(Summary![Status]) = 4 AND VALUE(Summary![Count]2) = 4 AND COUNTIF(Summary![Status], "stale") = 0
TEST     fixture=ncr_01.xlsx call=modMain.RunHeadless(NCR, Summary) assert=RESULT = 4 AND ERROR_COUNT = 0 AND COUNTA(NCR![NCR No]) = PRE_COUNTA(NCR![NCR No]) AND VALUE(NCR![Status]2) = "Overdue" AND VALUE(NCR![Status]3) = "Open" AND VALUE(Summary![Status]2) = "Overdue"
TEST     fixture=ncr_01.xlsx call=modMain.RunHeadless(Summary, NCR) assert=RESULT = -1 AND ERROR_COUNT = 1
---
VCL 0.7
TASK
GOAL     Start the NCR review on the workbook's own sheets and tell the user how many NCRs were marked Overdue.
PROC     Run
KIND     Sub
MODULE   modMain
VAR      n As Long
OP       CALL(modMain.RunHeadless, SHEET(THIS_BOOK, "NCR Register"), SHEET(THIS_BOOK, "NCR Summary"), into=n)
OP       MSG("NCRs marked Overdue: " & n)
ERR      standard
---
VCL 0.7
TASK
GOAL     Run both steps of the NCR review on the two sheets it is given and return how many NCRs were marked Overdue.
PROC     RunHeadless
KIND     Function
MODULE   modMain
ARGS     ncr As Worksheet, out As Worksheet
RET      Long
VAR      marked As Long
PRE      COL($ncr, "Status") > 0; COL($ncr, "Days Open") > 0
MODIFIES $ncr["Status"]
MODIFIES $out
OP       CALL(modSteps.MarkOverdue, $ncr, 30, into=marked)
OP       CALL(modSteps.WriteSummary, $ncr, $out)
OP       RETURN(marked)
ERR      standard
---
VCL 0.7
TASK
GOAL     Mark every Open NCR that has been open longer than the limit as Overdue and return how many were changed.
PROC     MarkOverdue
KIND     Function
MODULE   modSteps
ARGS     ncr As Worksheet, limit As Long
RET      Long
VAR      cStatus As Long
VAR      cDays As Long
VAR      n As Long
PRE      COL($ncr, "Status") > 0; COL($ncr, "Days Open") > 0
MODIFIES $ncr["Status"]
OP       LET(cStatus, COL($ncr, "Status"))
OP       LET(cDays, COL($ncr, "Days Open"))
OP       LOOP_ROWS dir=down from=2 to=LASTROW($ncr, cStatus) var=r
OP         IF SAME(CELL($ncr, r, cStatus), "Open")
OP           IF IS_NUMBER(CELL($ncr, r, cDays))
OP             IF CELL($ncr, r, cDays) > $limit
OP               SET_VALUE(CELL($ncr, r, cStatus), "Overdue")
OP               LET(n, n + 1)
OP       RETURN(n)
ERR      standard
---
VCL 0.7
TASK
GOAL     Rebuild the summary sheet with one row for each NCR status and how many NCRs have it.
PROC     WriteSummary
KIND     Sub
MODULE   modSteps
ARGS     ncr As Worksheet, out As Worksheet
VAR      cStatus As Long
VAR      counts As Dictionary
VAR      got As Long
VAR      outRow As Long
PRE      COL($ncr, "Status") > 0
MODIFIES $out
OP       LET(cStatus, COL($ncr, "Status"))
OP       CLEAR(USED_RANGE($out), what=all)
OP       WRITE_ROW($out, 1, "Status", "Count")
OP       LOOP_ROWS dir=down from=2 to=LASTROW($ncr, cStatus) var=r
OP         SKIP_IF IS_EMPTY(CELL($ncr, r, cStatus))
OP         DICT_ADD(counts, TRIM(CELL($ncr, r, cStatus)), 1, mode=sum)
OP       LET(outRow, 2)
OP       FOR_EACH var=k in=KEYS(counts)
OP         DICT_GET(counts, k, into=got)
OP         WRITE_ROW($out, outRow, k, got)
OP         LET(outRow, outRow + 1)
ERR      standard

EXAMPLE 5
User: "Fill our technical proposal template for the two pulsation bottles I list below, with their nozzles,
and add the NACE annexure only when the job is sour service."
Reply (inside one vcl code block):
VCL 0.7
DOCUMENT
# ASSUME: The person typed the items and nozzles in the request; there is no workbook for this enquiry.
GOAL     Fill the practice technical proposal for two bottles from typed values, with the NACE annexure only for sour service.
NAME     FillProposal
TEMPLATE proposal_template.docx
ARGS     proposalNo As String, onDate As String, sour As Boolean
FIELD    Client = "Demo Compressors Ltd"
FIELD    Item_Line = "Pulsation dampeners, 2 types, 4 Nos"
FIELD    End_User = "Example Gas Co"
FIELD    Enquiry_Ref = "E-9101"
FIELD    Proposal_No = $proposalNo
FIELD    Date = $onDate
FIELD    Basis = AI_TEXT("Offer based on the enquiry data sheet and ASME VIII-1, latest edition.")
FIELD    Total_Qty = "4 Nos"
REPEAT   row table=2 from=[["1", "Suction bottle", "DM-V-101", 2], ["2", "Discharge bottle", "DM-V-102", 2]] Sl=1, Item=2, Tag=3, Qty=4
REPEAT   section Equipment from=[["1", "Suction bottle", "DM-V-101", 2, 400, 1600, 10, "18 barg", AI_TEXT("Two gussets on every nozzle.")], ["2", "Discharge bottle", "DM-V-102", 2, 450, 1700, 12, "35 barg", AI_TEXT("Repads as thick as the shell.")]] Sl=1, Item=2, Tag=3, Qty=4, Shell_ID=5, TL_TL=6, Thk=7, Design_Pr=8, Nozzle_Notes=9
REPEAT   row table=4 from=[["DM-V-101", "N1", "Gas inlet", "6 in", "300#"], ["DM-V-101", "N2", "Gas outlet", "6 in", "300#"], ["DM-V-102", "N1", "Gas inlet", "4 in", "600#"]] match=1=Tag Mark=2, Nozzle=3, Size=4, Rating=5
REPEAT   row table=5 from=[["NACE MR0175 / ISO 15156", "Complied"], ["HIC test of plates", "Offered as an option"]] Requirement=1, Confirmation=2
REPEAT   row table=6 from=[["TQ-01", "Suction flanges 150#", "Offered 300# to meet the code"]] TQ_No=1, Requirement=2, Query=3
KEEP     Nace IF $sour
FIXTURE  notes_01.xlsx sheet=Notes cols=A:Note rows=1 data=A:values("practice"x1)
TEST     fixture=notes_01.xlsx call=FillProposal("P-9101-R0", "20 Nov 2026", FALSE) assert=SECTION_COUNT(Equipment) = 2 AND SECTION_COUNT(Nace) = 0 AND TEXT_HAS("NACE") = 0 AND TABLE_ROWS(2) = 4 AND TABLE_ROWS(4) = 3 AND TABLE_CELL(4, 3, 2) = "Gas outlet" AND TABLE_ROWS(6) = 2 AND TABLE_CELL(6, 2, 4) = "600#" AND TABLE_CELL(5, 2, 2) = "Discharge bottle" AND TABLE_CELL(7, 2, 1) = "TQ-01" AND FIELD_TEXT(Proposal_No) = "P-9101-R0" AND LEFT_OVER = 0 AND ERROR_COUNT = 0
TEST     fixture=notes_01.xlsx call=FillProposal("P-9101-R1", "21 Nov 2026", TRUE) assert=SECTION_COUNT(Nace) = 1 AND TEXT_HAS("NACE / Wet H2S Requirements") = 1 AND TABLE_ROWS(7) = 3 AND TABLE_CELL(7, 3, 2) = "Offered as an option" AND TABLE_CELL(8, 2, 1) = "TQ-01" AND TEXT_HAS("Repads as thick as the shell.") = 1

FINAL CHECK  (verify silently before every reply)
- Only keys, ops and functions defined here are used
- One TASK of up to about 40 OP lines, or a BUILD of such TASKs when one is too small (rules 9
  and 23)
- A GOAL line before PROC in every TASK and before NAME in the BUILD: one plain sentence of
  what it does, not the PROC name (rule 24); the layout as under Layout, no blank lines
- Every name is an argument ($name), a VAR, or a loop variable
- Every input column comes from COL() and its header is checked in PRE (a header your own
  spec writes to row 1 needs none, rule 14)
- Calculations and date comparisons on workbook values are guarded by IS_NUMBER or IS_DATE
  in a nested IF on the value itself, never through a flag
- No option word (dir, from, to, var, in, mode, into, key, order, header, ...) is used as a name
- Output sheets are rebuilt, never appended to; the goal TEST uses runs=2
- Every sheet the macro changes has a MODIFIES line that allows that change (rule 20)
- SKIP_IF and EXIT_LOOP_IF only inside a loop; EXIT_IF leaves the whole procedure
- Text compared with SAME; PARSE_DATE always has a format and its result an IS_DATE guard
- At least two TESTs: one compares a PRE_ measure to guard against collateral changes, one
  has ERROR_COUNT = 0
- Every TEST uses a named synthetic FIXTURE: no fixture=target, no real workbooks
- Rebuilt sheets have stale=<n>; comparisons have +boundary values; dictionary keys repeat;
  TODAY means reldates; SKIP_IF IS_EMPTY columns have a blank cell; copies and reads have a
  locked= file (rule 19)
- Files only through MAKE_FOLDER, COPY_FILE, LIST_FILES, READ_TEXT and WRITE_TEXT, on
  PATH_JOIN($root, SAFE_NAME(...)) paths; every root checked with FOLDER_EXISTS in PRE;
  MODIFIES $root files for each root that gets new folders or files (rules 20 and 21)
- A BUILD: unique procedure names; every TASK has its own PRE, MODIFIES and ERR; a CALL passes
  only the caller's own $arguments and its into= result is checked when the step matters;
  FLOW lists exactly the CALLs; modMain.Run only CALLs RunHeadless with
  SHEET(THIS_BOOK, "<real name>"); TARGET xlsm, no FORM; a TEST fixture where a checked
  callee gives 0 (rule 23)
- An output sheet rebuilt on every run is an argument the ASSUME lines say exists; a sheet
  ADD_SHEET makes is written only in the run that adds it (rule 22)
- Sheets added only with ADD_SHEET or COPY_SHEET, with name=, skipped when SHEET_EXISTS,
  and MODIFIES $book sheets; formulas only with SET_FORMULA and Excel 2016 functions,
  tested with FORMULA, never beside INSERT_ROW, DELETE_ROW, DEDUPE or SORT (rule 22)
- Rows are deleted only inside dir=up loops or by DEDUPE, and never just because data is
  missing
- Risky actions have ALLOW, and the user asked for them
- KGC forms (rule 25): TESTs on a template FIXTURE, never the real file; merged ranges written
  through their top-left cell; MERGE with the whole sheet in MODIFIES and no row ops on that sheet;
  a second workbook only through a TEST's read= and never in MODIFIES; your own words in AI_TEXT
- A Word template: a DOCUMENT, with every {{field}} and section of its TEMPLATE filled, repeated
  or kept once, and TESTs on the filled document
- No VBA syntax anywhere: no Dim, Set, End If, .Value, Cells(, Range(
```

## Appendix C: the specs, each with the VBA the compiler writes for it

Every spec in `specs/`, then the procedure `vcl_codegen.py` makes from it. In Excel each
procedure calls ForgeLib (Appendix F); `dist/forge_module.bas` is ForgeLib plus these.

### task_01.vcl: BuildShortageList

```vcl
VCL 0.2
TASK
# ASSUME: BOM headers (row 1) include "Part No" and "Required Qty"; GRN headers include "Part No" and "Received Qty"; column order does not matter
# ASSUME: a part can appear on several GRN rows; its received quantities are added
# ASSUME: the Shortages sheet already exists; it is cleared and rebuilt on every run
# ASSUME: a blank or non-numeric Received Qty is ignored; a part with no valid GRN rows counts as 0 received
# ASSUME: a blank or non-numeric Required Qty is listed as "Required qty missing" instead of being skipped
PROC     BuildShortageList
KIND     Function
MODULE   modMaterials
ARGS     bom As Worksheet, grn As Worksheet, out As Worksheet
RET      Long
VAR      received As Dictionary
VAR      bomPart As Long
VAR      bomReq As Long
VAR      grnPart As Long
VAR      grnQty As Long
VAR      partNo As String
VAR      got As Double
VAR      outRow As Long
PRE      COL($bom, "Part No") > 0; COL($bom, "Required Qty") > 0; COL($grn, "Part No") > 0; COL($grn, "Received Qty") > 0
MODIFIES $out
OP       LET(bomPart, COL($bom, "Part No"))
OP       LET(bomReq, COL($bom, "Required Qty"))
OP       LET(grnPart, COL($grn, "Part No"))
OP       LET(grnQty, COL($grn, "Received Qty"))
OP       CLEAR(USED_RANGE($out), what=all)
OP       WRITE_ROW($out, 1, "Part No", "Required", "Received", "Shortage", "Remark")
OP       LOOP_ROWS dir=down from=2 to=LASTROW($grn, grnPart) var=r
OP         IF NOT IS_EMPTY(CELL($grn, r, grnPart)) AND IS_NUMBER(CELL($grn, r, grnQty)) THEN DICT_ADD(received, TRIM(CELL($grn, r, grnPart)), CELL($grn, r, grnQty), mode=sum)
OP       LET(outRow, 2)
OP       LOOP_ROWS dir=down from=2 to=LASTROW($bom, bomPart) var=r
OP         SKIP_IF IS_EMPTY(CELL($bom, r, bomPart))
OP         LET(partNo, TRIM(CELL($bom, r, bomPart)))
OP         LET(got, 0)
OP         IF EXISTS(received, partNo) THEN DICT_GET(received, partNo, into=got)
OP         IF NOT IS_NUMBER(CELL($bom, r, bomReq))
OP           SET_VALUE(CELL($out, outRow, 1), partNo)
OP           SET_VALUE(CELL($out, outRow, 3), got)
OP           SET_VALUE(CELL($out, outRow, 5), "Required qty missing")
OP           LET(outRow, outRow + 1)
OP         ELSE
OP           IF got < CELL($bom, r, bomReq)
OP             WRITE_ROW($out, outRow, partNo, CELL($bom, r, bomReq), got, CELL($bom, r, bomReq) - got)
OP             IF got = 0 THEN SET_VALUE(CELL($out, outRow, 5), "Not received")
OP             IF got > 0 THEN SET_VALUE(CELL($out, outRow, 5), "Short")
OP             LET(outRow, outRow + 1)
OP       RETURN(outRow - 2)
PERF     screen_off calc_manual
ERR      standard
FIXTURE  bom_grn_01.xlsx sheet=BOM cols=A:Part No,B:Description,C:Required Qty rows=40 data=A:seq(1001,1)+blank(2);B:text(12);C:int(1,50)+boundary(30,7)+blank(3)
FIXTURE  bom_grn_01.xlsx sheet=GRN cols=A:Part No,B:Received Qty rows=35 data=A:seq(1001,1)+boundary(1001,1002)+dupes(4);B:int(1,50)+boundary(1,7)+blank(4)
FIXTURE  bom_grn_01.xlsx sheet=Shortages cols=A:Part No,B:Required,C:Received,D:Shortage,E:Remark rows=0 stale=40
TEST     fixture=bom_grn_01.xlsx call=BuildShortageList(BOM, GRN, Shortages) runs=2 assert=RESULT >= 5 AND COUNTA(Shortages![Part No]) = RESULT + 1 AND COUNTIF(Shortages![Part No], "stale") = 0 AND COUNTIF(Shortages![Shortage], "<0") = 0 AND ERROR_COUNT = 0
TEST     fixture=bom_grn_01.xlsx call=BuildShortageList(BOM, GRN, Shortages) assert=COUNTIF(Shortages![Remark], "Required qty missing") = 3 AND COUNTIFS(Shortages![Part No], 1001, Shortages![Remark], "Short") = 1 AND COUNTIF(Shortages![Part No], 1002) = 0
TEST     fixture=bom_grn_01.xlsx call=BuildShortageList(BOM, GRN, Shortages) assert=SUM(BOM![Required Qty]) = PRE_SUM(BOM![Required Qty]) AND SUM(GRN![Received Qty]) = PRE_SUM(GRN![Received Qty])
TEST     fixture=bom_grn_01.xlsx call=BuildShortageList(Shortages, GRN, Shortages) assert=RESULT = -1 AND ERROR_COUNT = 1 AND COUNTA(Shortages![Part No]) = PRE_COUNTA(Shortages![Part No])
```

```vba
'@VCL PROC=BuildShortageList  source: task_01.vcl
Public Function BuildShortageList(ByVal bom As Worksheet, ByVal grn As Worksheet, ByVal out As Worksheet) As Long
          Dim received As Object
          Dim bomPart As Long
          Dim bomReq As Long
          Dim grnPart As Long
          Dim grnQty As Long
          Dim partNo As String
          Dim got As Double
          Dim outRow As Long
          Dim r As Long
          Dim forgeScreen As Boolean
          Dim forgeCalc As Long
          Dim forgeEvents As Boolean
          forgeScreen = Application.ScreenUpdating
          forgeCalc = Application.Calculation
          forgeEvents = Application.EnableEvents
          On Error GoTo ErrHandler
          Set received = ForgeNewDict()
210       If Not (ForgeCol(bom, "Part No") > 0) Then ForgeLog "BuildShortageList", 0, "PRE failed: (COL($bom,""Part No"")>0)", 210: BuildShortageList = -1: GoTo CleanExit
211       If Not (ForgeCol(bom, "Required Qty") > 0) Then ForgeLog "BuildShortageList", 0, "PRE failed: (COL($bom,""Required Qty"")>0)", 210: BuildShortageList = -1: GoTo CleanExit
212       If Not (ForgeCol(grn, "Part No") > 0) Then ForgeLog "BuildShortageList", 0, "PRE failed: (COL($grn,""Part No"")>0)", 210: BuildShortageList = -1: GoTo CleanExit
213       If Not (ForgeCol(grn, "Received Qty") > 0) Then ForgeLog "BuildShortageList", 0, "PRE failed: (COL($grn,""Received Qty"")>0)", 210: BuildShortageList = -1: GoTo CleanExit
          Application.ScreenUpdating = False
          Application.Calculation = xlCalculationManual
230       bomPart = ForgeCol(bom, "Part No")
240       bomReq = ForgeCol(bom, "Required Qty")
250       grnPart = ForgeCol(grn, "Part No")
260       grnQty = ForgeCol(grn, "Received Qty")
270       ForgeMergeCheck ForgeUsedRange(out)
271       ForgeUsedRange(out).Clear
280       ForgeWriteRow out, 1, 1, Array("Part No", "Required", "Received", "Shortage", "Remark")
290       For r = 2 To ForgeLastRow(grn, grnPart)
300           If ((Not ForgeIsEmpty(grn.Cells(r, grnPart).Value)) And ForgeIsNumber(grn.Cells(r, grnQty).Value)) Then ForgeDictAdd received, ForgeTrim(grn.Cells(r, grnPart).Value), grn.Cells(r, grnQty).Value, "sum"
          Next r
310       outRow = 2
320       For r = 2 To ForgeLastRow(bom, bomPart)
330           If ForgeIsEmpty(bom.Cells(r, bomPart).Value) Then GoTo Next_32
340           partNo = ForgeTrim(bom.Cells(r, bomPart).Value)
350           got = 0
360           If ForgeDictExists(received, partNo) Then got = ForgeNum(ForgeDictGet(received, partNo))
370           If (Not ForgeIsNumber(bom.Cells(r, bomReq).Value)) Then
380               ForgeSetValue out.Cells(outRow, 1), partNo
390               ForgeSetValue out.Cells(outRow, 3), got
400               ForgeSetValue out.Cells(outRow, 5), "Required qty missing"
410               outRow = (outRow + 1)
              Else
430               If (got < ForgeNum(bom.Cells(r, bomReq).Value)) Then
440                   ForgeWriteRow out, outRow, 1, Array(partNo, bom.Cells(r, bomReq).Value, got, (ForgeNum(bom.Cells(r, bomReq).Value) - got))
450                   If (got = 0) Then ForgeSetValue out.Cells(outRow, 5), "Not received"
460                   If (got > 0) Then ForgeSetValue out.Cells(outRow, 5), "Short"
470                   outRow = (outRow + 1)
                  End If
              End If
Next_32:
          Next r
480       BuildShortageList = (outRow - 2)
481       GoTo CleanExit
CleanExit:
          ForgeRestore forgeScreen, forgeCalc, forgeEvents
          Exit Function
ErrHandler:
          ForgeLog "BuildShortageList", Err.Number, Err.Description, Erl
          BuildShortageList = -2
          Resume CleanExit
End Function
```

### task_02.vcl: FlagMissingTraceability

```vcl
VCL 0.2
TASK
# ASSUME: Material Traceability headers (row 1) include "Part No", "Plate/Heat No" and "MTC No"; column order does not matter
# ASSUME: rows with a blank Part No are skipped
# ASSUME: the macro owns the fill colour of listed rows: it clears the fill first, so fixed rows lose their red
# ASSUME: the whole row is highlighted, from column A to the last header column
PROC     FlagMissingTraceability
KIND     Function
MODULE   modMaterials
ARGS     ws As Worksheet
RET      Long
VAR      cPart As Long
VAR      cHeat As Long
VAR      cMtc As Long
VAR      lastCol As Long
VAR      flagged As Long
PRE      COL($ws, "Part No") > 0; COL($ws, "Plate/Heat No") > 0; COL($ws, "MTC No") > 0
MODIFIES $ws fills
OP       LET(cPart, COL($ws, "Part No"))
OP       LET(cHeat, COL($ws, "Plate/Heat No"))
OP       LET(cMtc, COL($ws, "MTC No"))
OP       LET(lastCol, LASTCOL($ws, 1))
OP       LET(flagged, 0)
OP       LOOP_ROWS dir=down from=2 to=LASTROW($ws, cPart) var=r
OP         SKIP_IF IS_EMPTY(CELL($ws, r, cPart))
OP         FORMAT(ROW_RANGE($ws, r, 1, lastCol), fill=none)
OP         IF IS_EMPTY(CELL($ws, r, cHeat)) OR IS_EMPTY(CELL($ws, r, cMtc))
OP           FORMAT(ROW_RANGE($ws, r, 1, lastCol), fill=#FF0000)
OP           LET(flagged, flagged + 1)
OP       RETURN(flagged)
PERF     screen_off
ERR      standard
FIXTURE  traceability_01.xlsx sheet=Traceability cols=A:Part No,B:Plate/Heat No,C:MTC No,D:Remarks rows=40 stale=6 data=A:seq(1,1)+blank(2);B:text(8)+boundary("")+blank(4);C:text(10)+blank(3);D:text(10)+boundary("")
FIXTURE  traceability_01.xlsx sheet=Notes cols=A:Note rows=3 data=A:text(20)
TEST     fixture=traceability_01.xlsx call=FlagMissingTraceability(Traceability) runs=2 assert=RESULT >= 5 AND RESULT <= 8 AND FILL_COUNT(Traceability![Part No], #FF0000) = RESULT + 1 AND FILL_COUNT(Traceability![Part No]2, #FF0000) = 1 AND ERROR_COUNT = 0
TEST     fixture=traceability_01.xlsx call=FlagMissingTraceability(Traceability) assert=COUNTA(Traceability![Plate/Heat No]) = PRE_COUNTA(Traceability![Plate/Heat No]) AND COUNTA(Traceability![MTC No]) = PRE_COUNTA(Traceability![MTC No])
TEST     fixture=traceability_01.xlsx call=FlagMissingTraceability(Notes) assert=RESULT = -1 AND ERROR_COUNT = 1 AND FILL_COUNT(Notes![Note], #FF0000) = 0
```

```vba
'@VCL PROC=FlagMissingTraceability  source: task_02.vcl
Public Function FlagMissingTraceability(ByVal ws As Worksheet) As Long
          Dim cPart As Long
          Dim cHeat As Long
          Dim cMtc As Long
          Dim lastCol As Long
          Dim flagged As Long
          Dim r As Long
          Dim forgeScreen As Boolean
          Dim forgeCalc As Long
          Dim forgeEvents As Boolean
          forgeScreen = Application.ScreenUpdating
          forgeCalc = Application.Calculation
          forgeEvents = Application.EnableEvents
          On Error GoTo ErrHandler
170       If Not (ForgeCol(ws, "Part No") > 0) Then ForgeLog "FlagMissingTraceability", 0, "PRE failed: (COL($ws,""Part No"")>0)", 170: FlagMissingTraceability = -1: GoTo CleanExit
171       If Not (ForgeCol(ws, "Plate/Heat No") > 0) Then ForgeLog "FlagMissingTraceability", 0, "PRE failed: (COL($ws,""Plate/Heat No"")>0)", 170: FlagMissingTraceability = -1: GoTo CleanExit
172       If Not (ForgeCol(ws, "MTC No") > 0) Then ForgeLog "FlagMissingTraceability", 0, "PRE failed: (COL($ws,""MTC No"")>0)", 170: FlagMissingTraceability = -1: GoTo CleanExit
          Application.ScreenUpdating = False
190       cPart = ForgeCol(ws, "Part No")
200       cHeat = ForgeCol(ws, "Plate/Heat No")
210       cMtc = ForgeCol(ws, "MTC No")
220       lastCol = ForgeLastCol(ws, 1)
230       flagged = 0
240       For r = 2 To ForgeLastRow(ws, cPart)
250           If ForgeIsEmpty(ws.Cells(r, cPart).Value) Then GoTo Next_24
260           ForgeNoFill ForgeRowRange(ws, r, 1, lastCol)
270           If (ForgeIsEmpty(ws.Cells(r, cHeat).Value) Or ForgeIsEmpty(ws.Cells(r, cMtc).Value)) Then
280               ForgeRowRange(ws, r, 1, lastCol).Interior.Color = RGB(255, 0, 0)
290               flagged = (flagged + 1)
              End If
Next_24:
          Next r
300       FlagMissingTraceability = flagged
301       GoTo CleanExit
CleanExit:
          ForgeRestore forgeScreen, forgeCalc, forgeEvents
          Exit Function
ErrHandler:
          ForgeLog "FlagMissingTraceability", Err.Number, Err.Description, Erl
          FlagMissingTraceability = -2
          Resume CleanExit
End Function
```

### task_03.vcl: BuildWelderRepairRate

```vcl
VCL 0.2
TASK
# ASSUME: NDE Report headers (row 1) include "Weld Seam No", "Welder ID" and "Result" (Accepted / Repair); one row per seam
# ASSUME: rows with a blank Welder ID or a blank Result are skipped; a blank Result means not inspected yet
# ASSUME: "Repair" is matched ignoring case and extra spaces
# ASSUME: repair rate = repaired seams / inspected seams per welder; Welder Performance is rebuilt every run, highest rate first
PROC     BuildWelderRepairRate
KIND     Function
MODULE   modNde
ARGS     nde As Worksheet, out As Worksheet
RET      Long
VAR      total As Dictionary
VAR      repairs As Dictionary
VAR      cSeam As Long
VAR      cWelder As Long
VAR      cResult As Long
VAR      welderId As String
VAR      inspected As Long
VAR      repaired As Long
VAR      outRow As Long
PRE      COL($nde, "Weld Seam No") > 0; COL($nde, "Welder ID") > 0; COL($nde, "Result") > 0
MODIFIES $out
OP       LET(cSeam, COL($nde, "Weld Seam No"))
OP       LET(cWelder, COL($nde, "Welder ID"))
OP       LET(cResult, COL($nde, "Result"))
OP       CLEAR(USED_RANGE($out), what=all)
OP       WRITE_ROW($out, 1, "Welder ID", "Seams Inspected", "Repairs", "Repair Rate")
OP       LOOP_ROWS dir=down from=2 to=LASTROW($nde, cSeam) var=r
OP         IF NOT IS_EMPTY(CELL($nde, r, cWelder)) AND NOT IS_EMPTY(CELL($nde, r, cResult))
OP           LET(welderId, TRIM(CELL($nde, r, cWelder)))
OP           DICT_ADD(total, welderId, 1, mode=count)
OP           IF SAME(CELL($nde, r, cResult), "REPAIR") THEN DICT_ADD(repairs, welderId, 1, mode=count)
OP       LET(outRow, 2)
OP       FOR_EACH var=k in=KEYS(total)
OP         DICT_GET(total, k, into=inspected)
OP         LET(repaired, 0)
OP         IF EXISTS(repairs, k) THEN DICT_GET(repairs, k, into=repaired)
OP         WRITE_ROW($out, outRow, k, inspected, repaired)
OP         SET_VALUE(CELL($out, outRow, 4), repaired / inspected)
OP         FORMAT(CELL($out, outRow, 4), numfmt="0.0%")
OP         LET(outRow, outRow + 1)
OP       SORT(USED_RANGE($out), key=4, order=desc, header=yes)
OP       RETURN(outRow - 2)
PERF     screen_off calc_manual
ERR      standard
FIXTURE  nde_repair_01.xlsx sheet=NDE cols=A:Weld Seam No,B:Welder ID,C:Result rows=60 data=A:seq(1,1);B:values("W-01"x20,"W-02"x19,"W-03"x15,"W-04"x1,""x5)+boundary("W-01","W-04");C:values("Accepted"x48,"Repair"x8,""x4)+boundary("Repair","Accepted")
FIXTURE  nde_repair_01.xlsx sheet=WelderPerf cols=A:Welder ID,B:Seams Inspected,C:Repairs,D:Repair Rate rows=0 stale=10
TEST     fixture=nde_repair_01.xlsx call=BuildWelderRepairRate(NDE, WelderPerf) runs=2 assert=RESULT = 4 AND COUNTA(WelderPerf![Welder ID]) = RESULT + 1 AND ERROR_COUNT = 0
TEST     fixture=nde_repair_01.xlsx call=BuildWelderRepairRate(NDE, WelderPerf) assert=SUM(WelderPerf![Repairs]) = PRE_COUNTIFS(NDE![Result], "Repair", NDE![Welder ID], "<>") AND SUM(WelderPerf![Seams Inspected]) = PRE_COUNTIFS(NDE![Result], "<>", NDE![Welder ID], "<>") - 1 AND COUNTIFS(WelderPerf![Welder ID], "W-04", WelderPerf![Repairs], 0) = 1 AND VALUE(WelderPerf![Repair Rate]2) >= VALUE(WelderPerf![Repair Rate]3)
TEST     fixture=nde_repair_01.xlsx call=BuildWelderRepairRate(NDE, WelderPerf) assert=COUNTA(NDE![Welder ID]) = PRE_COUNTA(NDE![Welder ID]) AND COUNTA(NDE![Result]) = PRE_COUNTA(NDE![Result])
TEST     fixture=nde_repair_01.xlsx call=BuildWelderRepairRate(WelderPerf, WelderPerf) assert=RESULT = -1 AND ERROR_COUNT = 1 AND COUNTA(WelderPerf![Welder ID]) = PRE_COUNTA(WelderPerf![Welder ID])
```

```vba
'@VCL PROC=BuildWelderRepairRate  source: task_03.vcl
Public Function BuildWelderRepairRate(ByVal nde As Worksheet, ByVal out As Worksheet) As Long
          Dim total As Object
          Dim repairs As Object
          Dim cSeam As Long
          Dim cWelder As Long
          Dim cResult As Long
          Dim welderId As String
          Dim inspected As Long
          Dim repaired As Long
          Dim outRow As Long
          Dim r As Long
          Dim k As Variant
          Dim forgeScreen As Boolean
          Dim forgeCalc As Long
          Dim forgeEvents As Boolean
          forgeScreen = Application.ScreenUpdating
          forgeCalc = Application.Calculation
          forgeEvents = Application.EnableEvents
          On Error GoTo ErrHandler
          Set total = ForgeNewDict()
          Set repairs = ForgeNewDict()
210       If Not (ForgeCol(nde, "Weld Seam No") > 0) Then ForgeLog "BuildWelderRepairRate", 0, "PRE failed: (COL($nde,""Weld Seam No"")>0)", 210: BuildWelderRepairRate = -1: GoTo CleanExit
211       If Not (ForgeCol(nde, "Welder ID") > 0) Then ForgeLog "BuildWelderRepairRate", 0, "PRE failed: (COL($nde,""Welder ID"")>0)", 210: BuildWelderRepairRate = -1: GoTo CleanExit
212       If Not (ForgeCol(nde, "Result") > 0) Then ForgeLog "BuildWelderRepairRate", 0, "PRE failed: (COL($nde,""Result"")>0)", 210: BuildWelderRepairRate = -1: GoTo CleanExit
          Application.ScreenUpdating = False
          Application.Calculation = xlCalculationManual
230       cSeam = ForgeCol(nde, "Weld Seam No")
240       cWelder = ForgeCol(nde, "Welder ID")
250       cResult = ForgeCol(nde, "Result")
260       ForgeMergeCheck ForgeUsedRange(out)
261       ForgeUsedRange(out).Clear
270       ForgeWriteRow out, 1, 1, Array("Welder ID", "Seams Inspected", "Repairs", "Repair Rate")
280       For r = 2 To ForgeLastRow(nde, cSeam)
290           If ((Not ForgeIsEmpty(nde.Cells(r, cWelder).Value)) And (Not ForgeIsEmpty(nde.Cells(r, cResult).Value))) Then
300               welderId = ForgeTrim(nde.Cells(r, cWelder).Value)
310               ForgeDictAdd total, welderId, 1, "count"
320               If ForgeSame(nde.Cells(r, cResult).Value, "REPAIR") Then ForgeDictAdd repairs, welderId, 1, "count"
              End If
          Next r
330       outRow = 2
340       For Each k In total.Keys
350           inspected = ForgeNum(ForgeDictGet(total, k))
360           repaired = 0
370           If ForgeDictExists(repairs, k) Then repaired = ForgeNum(ForgeDictGet(repairs, k))
380           ForgeWriteRow out, outRow, 1, Array(k, inspected, repaired)
390           ForgeSetValue out.Cells(outRow, 4), (repaired / inspected)
400           out.Cells(outRow, 4).NumberFormat = "0.0%"
410           outRow = (outRow + 1)
          Next k
420       ForgeSort ForgeUsedRange(out), 4, False, True
430       BuildWelderRepairRate = (outRow - 2)
431       GoTo CleanExit
CleanExit:
          ForgeRestore forgeScreen, forgeCalc, forgeEvents
          Exit Function
ErrHandler:
          ForgeLog "BuildWelderRepairRate", Err.Number, Err.Description, Erl
          BuildWelderRepairRate = -2
          Resume CleanExit
End Function
```

### task_04.vcl: BuildNdeSummary

```vcl
VCL 0.2
TASK
# ASSUME: the RT, UT, MPT and DPT sheets each have headers "Weld Seam No" and "Result" in row 1
# ASSUME: seam numbers are compared as trimmed text, ignoring case
# ASSUME: if a seam appears more than once in a sheet (re-shoot), the lowest row is the latest result
# ASSUME: Summary has one row per seam found in any of the four sheets; it is rebuilt every run, sorted by seam
PROC     BuildNdeSummary
KIND     Function
MODULE   modNde
ARGS     rt As Worksheet, ut As Worksheet, mpt As Worksheet, dpt As Worksheet, out As Worksheet
RET      Long
VAR      seams As Dictionary
VAR      rtResults As Dictionary
VAR      utResults As Dictionary
VAR      mptResults As Dictionary
VAR      dptResults As Dictionary
VAR      cRtSeam As Long
VAR      cRtRes As Long
VAR      cUtSeam As Long
VAR      cUtRes As Long
VAR      cMptSeam As Long
VAR      cMptRes As Long
VAR      cDptSeam As Long
VAR      cDptRes As Long
VAR      v As Variant
VAR      outRow As Long
PRE      COL($rt, "Weld Seam No") > 0; COL($rt, "Result") > 0; COL($ut, "Weld Seam No") > 0; COL($ut, "Result") > 0; COL($mpt, "Weld Seam No") > 0; COL($mpt, "Result") > 0; COL($dpt, "Weld Seam No") > 0; COL($dpt, "Result") > 0
MODIFIES $out
OP       LET(cRtSeam, COL($rt, "Weld Seam No"))
OP       LET(cRtRes, COL($rt, "Result"))
OP       LET(cUtSeam, COL($ut, "Weld Seam No"))
OP       LET(cUtRes, COL($ut, "Result"))
OP       LET(cMptSeam, COL($mpt, "Weld Seam No"))
OP       LET(cMptRes, COL($mpt, "Result"))
OP       LET(cDptSeam, COL($dpt, "Weld Seam No"))
OP       LET(cDptRes, COL($dpt, "Result"))
OP       CLEAR(USED_RANGE($out), what=all)
OP       WRITE_ROW($out, 1, "Weld Seam No", "RT", "UT", "MPT", "DPT")
OP       LOOP_ROWS dir=down from=2 to=LASTROW($rt, cRtSeam) var=r
OP         SKIP_IF IS_EMPTY(CELL($rt, r, cRtSeam))
OP         DICT_ADD(seams, TRIM(CELL($rt, r, cRtSeam)), 1, mode=keep)
OP         DICT_ADD(rtResults, TRIM(CELL($rt, r, cRtSeam)), CELL($rt, r, cRtRes), mode=overwrite)
OP       LOOP_ROWS dir=down from=2 to=LASTROW($ut, cUtSeam) var=r
OP         SKIP_IF IS_EMPTY(CELL($ut, r, cUtSeam))
OP         DICT_ADD(seams, TRIM(CELL($ut, r, cUtSeam)), 1, mode=keep)
OP         DICT_ADD(utResults, TRIM(CELL($ut, r, cUtSeam)), CELL($ut, r, cUtRes), mode=overwrite)
OP       LOOP_ROWS dir=down from=2 to=LASTROW($mpt, cMptSeam) var=r
OP         SKIP_IF IS_EMPTY(CELL($mpt, r, cMptSeam))
OP         DICT_ADD(seams, TRIM(CELL($mpt, r, cMptSeam)), 1, mode=keep)
OP         DICT_ADD(mptResults, TRIM(CELL($mpt, r, cMptSeam)), CELL($mpt, r, cMptRes), mode=overwrite)
OP       LOOP_ROWS dir=down from=2 to=LASTROW($dpt, cDptSeam) var=r
OP         SKIP_IF IS_EMPTY(CELL($dpt, r, cDptSeam))
OP         DICT_ADD(seams, TRIM(CELL($dpt, r, cDptSeam)), 1, mode=keep)
OP         DICT_ADD(dptResults, TRIM(CELL($dpt, r, cDptSeam)), CELL($dpt, r, cDptRes), mode=overwrite)
OP       LET(outRow, 2)
OP       FOR_EACH var=s in=KEYS(seams)
OP         SET_VALUE(CELL($out, outRow, 1), s)
OP         LET(v, "")
OP         IF EXISTS(rtResults, s) THEN DICT_GET(rtResults, s, into=v)
OP         IF IS_EMPTY(v) THEN LET(v, "Pending")
OP         SET_VALUE(CELL($out, outRow, 2), v)
OP         LET(v, "")
OP         IF EXISTS(utResults, s) THEN DICT_GET(utResults, s, into=v)
OP         IF IS_EMPTY(v) THEN LET(v, "Pending")
OP         SET_VALUE(CELL($out, outRow, 3), v)
OP         LET(v, "")
OP         IF EXISTS(mptResults, s) THEN DICT_GET(mptResults, s, into=v)
OP         IF IS_EMPTY(v) THEN LET(v, "Pending")
OP         SET_VALUE(CELL($out, outRow, 4), v)
OP         LET(v, "")
OP         IF EXISTS(dptResults, s) THEN DICT_GET(dptResults, s, into=v)
OP         IF IS_EMPTY(v) THEN LET(v, "Pending")
OP         SET_VALUE(CELL($out, outRow, 5), v)
OP         LET(outRow, outRow + 1)
OP       SORT(USED_RANGE($out), key=1, order=asc, header=yes)
OP       RETURN(outRow - 2)
PERF     screen_off calc_manual
ERR      standard
FIXTURE  nde_summary_01.xlsx sheet=RT cols=A:Weld Seam No,B:Result rows=30 data=A:seq(33,-1)+boundary(101,111,111)+blank(2);B:values("Accepted"x25,"Repair"x2,""x3)+boundary("Accepted","Accepted","Repair")
FIXTURE  nde_summary_01.xlsx sheet=UT cols=A:Weld Seam No,B:Result rows=20 data=A:seq(1,1)+boundary(102,112,112)+blank(2);B:values("Accepted"x17,"Repair"x1,""x2)+boundary("Accepted","Repair","Accepted")
FIXTURE  nde_summary_01.xlsx sheet=MPT cols=A:Weld Seam No,B:Result rows=25 data=A:seq(6,1)+boundary(103,113,113)+blank(2);B:values("Accepted"x22,"Repair"x1,""x2)+boundary("Accepted","Accepted","Repair")
FIXTURE  nde_summary_01.xlsx sheet=DPT cols=A:Weld Seam No,B:Result rows=10 data=A:seq(1,1)+boundary(104,114,114)+blank(1);B:values("Accepted"x9,"Repair"x1)+boundary("Accepted","Repair","Accepted")
FIXTURE  nde_summary_01.xlsx sheet=Summary cols=A:Weld Seam No,B:RT,C:UT,D:MPT,E:DPT rows=0 stale=40
TEST     fixture=nde_summary_01.xlsx call=BuildNdeSummary(RT, UT, MPT, DPT, Summary) runs=2 assert=RESULT = 35 AND COUNTA(Summary![Weld Seam No]) = 36 AND COUNTIF(Summary![RT], "stale") = 0 AND ERROR_COUNT = 0
TEST     fixture=nde_summary_01.xlsx call=BuildNdeSummary(RT, UT, MPT, DPT, Summary) assert=COUNTIF(Summary![RT], "Pending") = 11 AND COUNTIF(Summary![UT], "Pending") = 20 AND COUNTIF(Summary![MPT], "Pending") = 15 AND COUNTIF(Summary![DPT], "Pending") = 27 AND COUNTIFS(Summary![Weld Seam No], 111, Summary![RT], "Repair") = 1 AND COUNTIFS(Summary![Weld Seam No], 112, Summary![UT], "Accepted") = 1 AND COUNTIFS(Summary![Weld Seam No], 113, Summary![MPT], "Repair") = 1 AND COUNTIFS(Summary![Weld Seam No], 114, Summary![DPT], "Accepted") = 1
TEST     fixture=nde_summary_01.xlsx call=BuildNdeSummary(RT, UT, MPT, DPT, Summary) assert=COUNTA(RT![Result]) = PRE_COUNTA(RT![Result]) AND COUNTA(UT![Result]) = PRE_COUNTA(UT![Result]) AND COUNTA(MPT![Result]) = PRE_COUNTA(MPT![Result]) AND COUNTA(DPT![Result]) = PRE_COUNTA(DPT![Result])
TEST     fixture=nde_summary_01.xlsx call=BuildNdeSummary(RT, Summary, MPT, DPT, Summary) assert=RESULT = -1 AND ERROR_COUNT = 1 AND COUNTA(Summary![Weld Seam No]) = PRE_COUNTA(Summary![Weld Seam No])
```

```vba
'@VCL PROC=BuildNdeSummary  source: task_04.vcl
Public Function BuildNdeSummary(ByVal rt As Worksheet, ByVal ut As Worksheet, ByVal mpt As Worksheet, ByVal dpt As Worksheet, ByVal out As Worksheet) As Long
          Dim seams As Object
          Dim rtResults As Object
          Dim utResults As Object
          Dim mptResults As Object
          Dim dptResults As Object
          Dim cRtSeam As Long
          Dim cRtRes As Long
          Dim cUtSeam As Long
          Dim cUtRes As Long
          Dim cMptSeam As Long
          Dim cMptRes As Long
          Dim cDptSeam As Long
          Dim cDptRes As Long
          Dim v As Variant
          Dim outRow As Long
          Dim r As Long
          Dim s As Variant
          Dim forgeScreen As Boolean
          Dim forgeCalc As Long
          Dim forgeEvents As Boolean
          forgeScreen = Application.ScreenUpdating
          forgeCalc = Application.Calculation
          forgeEvents = Application.EnableEvents
          On Error GoTo ErrHandler
          Set seams = ForgeNewDict()
          Set rtResults = ForgeNewDict()
          Set utResults = ForgeNewDict()
          Set mptResults = ForgeNewDict()
          Set dptResults = ForgeNewDict()
270       If Not (ForgeCol(rt, "Weld Seam No") > 0) Then ForgeLog "BuildNdeSummary", 0, "PRE failed: (COL($rt,""Weld Seam No"")>0)", 270: BuildNdeSummary = -1: GoTo CleanExit
271       If Not (ForgeCol(rt, "Result") > 0) Then ForgeLog "BuildNdeSummary", 0, "PRE failed: (COL($rt,""Result"")>0)", 270: BuildNdeSummary = -1: GoTo CleanExit
272       If Not (ForgeCol(ut, "Weld Seam No") > 0) Then ForgeLog "BuildNdeSummary", 0, "PRE failed: (COL($ut,""Weld Seam No"")>0)", 270: BuildNdeSummary = -1: GoTo CleanExit
273       If Not (ForgeCol(ut, "Result") > 0) Then ForgeLog "BuildNdeSummary", 0, "PRE failed: (COL($ut,""Result"")>0)", 270: BuildNdeSummary = -1: GoTo CleanExit
274       If Not (ForgeCol(mpt, "Weld Seam No") > 0) Then ForgeLog "BuildNdeSummary", 0, "PRE failed: (COL($mpt,""Weld Seam No"")>0)", 270: BuildNdeSummary = -1: GoTo CleanExit
275       If Not (ForgeCol(mpt, "Result") > 0) Then ForgeLog "BuildNdeSummary", 0, "PRE failed: (COL($mpt,""Result"")>0)", 270: BuildNdeSummary = -1: GoTo CleanExit
276       If Not (ForgeCol(dpt, "Weld Seam No") > 0) Then ForgeLog "BuildNdeSummary", 0, "PRE failed: (COL($dpt,""Weld Seam No"")>0)", 270: BuildNdeSummary = -1: GoTo CleanExit
277       If Not (ForgeCol(dpt, "Result") > 0) Then ForgeLog "BuildNdeSummary", 0, "PRE failed: (COL($dpt,""Result"")>0)", 270: BuildNdeSummary = -1: GoTo CleanExit
          Application.ScreenUpdating = False
          Application.Calculation = xlCalculationManual
290       cRtSeam = ForgeCol(rt, "Weld Seam No")
300       cRtRes = ForgeCol(rt, "Result")
310       cUtSeam = ForgeCol(ut, "Weld Seam No")
320       cUtRes = ForgeCol(ut, "Result")
330       cMptSeam = ForgeCol(mpt, "Weld Seam No")
340       cMptRes = ForgeCol(mpt, "Result")
350       cDptSeam = ForgeCol(dpt, "Weld Seam No")
360       cDptRes = ForgeCol(dpt, "Result")
370       ForgeMergeCheck ForgeUsedRange(out)
371       ForgeUsedRange(out).Clear
380       ForgeWriteRow out, 1, 1, Array("Weld Seam No", "RT", "UT", "MPT", "DPT")
390       For r = 2 To ForgeLastRow(rt, cRtSeam)
400           If ForgeIsEmpty(rt.Cells(r, cRtSeam).Value) Then GoTo Next_39
410           ForgeDictAdd seams, ForgeTrim(rt.Cells(r, cRtSeam).Value), 1, "keep"
420           ForgeDictAdd rtResults, ForgeTrim(rt.Cells(r, cRtSeam).Value), rt.Cells(r, cRtRes).Value, "overwrite"
Next_39:
          Next r
430       For r = 2 To ForgeLastRow(ut, cUtSeam)
440           If ForgeIsEmpty(ut.Cells(r, cUtSeam).Value) Then GoTo Next_43
450           ForgeDictAdd seams, ForgeTrim(ut.Cells(r, cUtSeam).Value), 1, "keep"
460           ForgeDictAdd utResults, ForgeTrim(ut.Cells(r, cUtSeam).Value), ut.Cells(r, cUtRes).Value, "overwrite"
Next_43:
          Next r
470       For r = 2 To ForgeLastRow(mpt, cMptSeam)
480           If ForgeIsEmpty(mpt.Cells(r, cMptSeam).Value) Then GoTo Next_47
490           ForgeDictAdd seams, ForgeTrim(mpt.Cells(r, cMptSeam).Value), 1, "keep"
500           ForgeDictAdd mptResults, ForgeTrim(mpt.Cells(r, cMptSeam).Value), mpt.Cells(r, cMptRes).Value, "overwrite"
Next_47:
          Next r
510       For r = 2 To ForgeLastRow(dpt, cDptSeam)
520           If ForgeIsEmpty(dpt.Cells(r, cDptSeam).Value) Then GoTo Next_51
530           ForgeDictAdd seams, ForgeTrim(dpt.Cells(r, cDptSeam).Value), 1, "keep"
540           ForgeDictAdd dptResults, ForgeTrim(dpt.Cells(r, cDptSeam).Value), dpt.Cells(r, cDptRes).Value, "overwrite"
Next_51:
          Next r
550       outRow = 2
560       For Each s In seams.Keys
570           ForgeSetValue out.Cells(outRow, 1), s
580           v = ""
590           If ForgeDictExists(rtResults, s) Then v = ForgeDictGet(rtResults, s)
600           If ForgeIsEmpty(v) Then v = "Pending"
610           ForgeSetValue out.Cells(outRow, 2), v
620           v = ""
630           If ForgeDictExists(utResults, s) Then v = ForgeDictGet(utResults, s)
640           If ForgeIsEmpty(v) Then v = "Pending"
650           ForgeSetValue out.Cells(outRow, 3), v
660           v = ""
670           If ForgeDictExists(mptResults, s) Then v = ForgeDictGet(mptResults, s)
680           If ForgeIsEmpty(v) Then v = "Pending"
690           ForgeSetValue out.Cells(outRow, 4), v
700           v = ""
710           If ForgeDictExists(dptResults, s) Then v = ForgeDictGet(dptResults, s)
720           If ForgeIsEmpty(v) Then v = "Pending"
730           ForgeSetValue out.Cells(outRow, 5), v
740           outRow = (outRow + 1)
          Next s
750       ForgeSort ForgeUsedRange(out), 1, True, True
760       BuildNdeSummary = (outRow - 2)
761       GoTo CleanExit
CleanExit:
          ForgeRestore forgeScreen, forgeCalc, forgeEvents
          Exit Function
ErrHandler:
          ForgeLog "BuildNdeSummary", Err.Number, Err.Description, Erl
          BuildNdeSummary = -2
          Resume CleanExit
End Function
```

### task_05.vcl: ListWeldLogExceptions

```vcl
VCL 0.2
TASK
# ASSUME: Weld Log headers (row 1) include "Weld Seam No", "Fit-up" and "Visual"; column order does not matter
# ASSUME: rows are NOT deleted; seams not yet accepted are copied to the Weld Log Exceptions sheet instead
# ASSUME: a seam is an exception when Fit-up or Visual is blank or anything other than "Accepted" (case and spaces ignored)
# ASSUME: the Weld Log Exceptions sheet is rebuilt every run with the Weld Log's header row
PROC     ListWeldLogExceptions
KIND     Function
MODULE   modWelding
ARGS     weldLog As Worksheet, out As Worksheet
RET      Long
VAR      cSeam As Long
VAR      cFit As Long
VAR      cVisual As Long
VAR      lastCol As Long
VAR      outRow As Long
PRE      COL($weldLog, "Weld Seam No") > 0; COL($weldLog, "Fit-up") > 0; COL($weldLog, "Visual") > 0
MODIFIES $out
OP       LET(cSeam, COL($weldLog, "Weld Seam No"))
OP       LET(cFit, COL($weldLog, "Fit-up"))
OP       LET(cVisual, COL($weldLog, "Visual"))
OP       LET(lastCol, LASTCOL($weldLog, 1))
OP       CLEAR(USED_RANGE($out), what=all)
OP       COPY_ROW($weldLog, 1, $out, 1, cols=lastCol)
OP       LET(outRow, 2)
OP       LOOP_ROWS dir=down from=2 to=LASTROW($weldLog, cSeam) var=r
OP         SKIP_IF IS_EMPTY(CELL($weldLog, r, cSeam))
OP         IF NOT SAME(CELL($weldLog, r, cFit), "ACCEPTED") OR NOT SAME(CELL($weldLog, r, cVisual), "ACCEPTED")
OP           COPY_ROW($weldLog, r, $out, outRow, cols=lastCol)
OP           LET(outRow, outRow + 1)
OP       RETURN(outRow - 2)
PERF     screen_off calc_manual
ERR      standard
FIXTURE  weld_log_01.xlsx sheet=WeldLog cols=A:Weld Seam No,B:Welder ID,C:Fit-up,D:Visual,E:Weld Date rows=50 data=A:seq(1,1)+boundary(1,"")+blank(2);B:values("W-01"x25,"W-02"x25);C:values("Accepted"x44,"Rejected"x2,""x4)+boundary("Rejected","Rejected");D:values("Accepted"x43,"Hold"x3,""x4);E:dates(2026-01-01,2026-09-30)+boundary("")
FIXTURE  weld_log_01.xlsx sheet=Exceptions cols=A:Weld Seam No rows=0 stale=10
TEST     fixture=weld_log_01.xlsx call=ListWeldLogExceptions(WeldLog, Exceptions) runs=2 assert=RESULT = 12 AND COUNTA(Exceptions![Weld Seam No]) = 13 AND COUNTIF(Exceptions![Weld Seam No], "stale") = 0 AND COUNTA(Exceptions![Weld Date]) = 12 AND ERROR_COUNT = 0
TEST     fixture=weld_log_01.xlsx call=ListWeldLogExceptions(WeldLog, Exceptions) assert=COUNTA(WeldLog![Weld Seam No]) = PRE_COUNTA(WeldLog![Weld Seam No]) AND COUNTA(WeldLog![Fit-up]) = PRE_COUNTA(WeldLog![Fit-up])
TEST     fixture=weld_log_01.xlsx call=ListWeldLogExceptions(Exceptions, Exceptions) assert=RESULT = -1 AND ERROR_COUNT = 1 AND COUNTA(Exceptions![Weld Seam No]) = PRE_COUNTA(Exceptions![Weld Seam No])
```

```vba
'@VCL PROC=ListWeldLogExceptions  source: task_05.vcl
Public Function ListWeldLogExceptions(ByVal weldLog As Worksheet, ByVal out As Worksheet) As Long
          Dim cSeam As Long
          Dim cFit As Long
          Dim cVisual As Long
          Dim lastCol As Long
          Dim outRow As Long
          Dim r As Long
          Dim forgeScreen As Boolean
          Dim forgeCalc As Long
          Dim forgeEvents As Boolean
          forgeScreen = Application.ScreenUpdating
          forgeCalc = Application.Calculation
          forgeEvents = Application.EnableEvents
          On Error GoTo ErrHandler
170       If Not (ForgeCol(weldLog, "Weld Seam No") > 0) Then ForgeLog "ListWeldLogExceptions", 0, "PRE failed: (COL($weldLog,""Weld Seam No"")>0)", 170: ListWeldLogExceptions = -1: GoTo CleanExit
171       If Not (ForgeCol(weldLog, "Fit-up") > 0) Then ForgeLog "ListWeldLogExceptions", 0, "PRE failed: (COL($weldLog,""Fit-up"")>0)", 170: ListWeldLogExceptions = -1: GoTo CleanExit
172       If Not (ForgeCol(weldLog, "Visual") > 0) Then ForgeLog "ListWeldLogExceptions", 0, "PRE failed: (COL($weldLog,""Visual"")>0)", 170: ListWeldLogExceptions = -1: GoTo CleanExit
          Application.ScreenUpdating = False
          Application.Calculation = xlCalculationManual
190       cSeam = ForgeCol(weldLog, "Weld Seam No")
200       cFit = ForgeCol(weldLog, "Fit-up")
210       cVisual = ForgeCol(weldLog, "Visual")
220       lastCol = ForgeLastCol(weldLog, 1)
230       ForgeMergeCheck ForgeUsedRange(out)
231       ForgeUsedRange(out).Clear
240       ForgeCopyRow weldLog, 1, out, 1, lastCol
250       outRow = 2
260       For r = 2 To ForgeLastRow(weldLog, cSeam)
270           If ForgeIsEmpty(weldLog.Cells(r, cSeam).Value) Then GoTo Next_26
280           If ((Not ForgeSame(weldLog.Cells(r, cFit).Value, "ACCEPTED")) Or (Not ForgeSame(weldLog.Cells(r, cVisual).Value, "ACCEPTED"))) Then
290               ForgeCopyRow weldLog, r, out, outRow, lastCol
300               outRow = (outRow + 1)
              End If
Next_26:
          Next r
310       ListWeldLogExceptions = (outRow - 2)
311       GoTo CleanExit
CleanExit:
          ForgeRestore forgeScreen, forgeCalc, forgeEvents
          Exit Function
ErrHandler:
          ForgeLog "ListWeldLogExceptions", Err.Number, Err.Description, Erl
          ListWeldLogExceptions = -2
          Resume CleanExit
End Function
```

### task_06.vcl: FlagExpiredWelderQualifications

```vcl
VCL 0.2
TASK
# ASSUME: Welder Qualification headers (row 1) include "Welder ID" and "Expiry Date"; one row per welder
# ASSUME: Weld Log headers include "Weld Seam No" and "Welder ID"; the Weld Log row is the one highlighted
# ASSUME: a Weld Log row is red when its Welder ID is blank, not in the qualification list, has no valid expiry date, or the expiry date is before today
# ASSUME: only the expiry date is checked, not whether the welder is qualified for that specific WPS
# ASSUME: the macro owns the fill colour of Weld Log rows: it clears the fill first, so fixed rows lose their red
PROC     FlagExpiredWelderQualifications
KIND     Function
MODULE   modWelding
ARGS     weldLog As Worksheet, qual As Worksheet
RET      Long
VAR      expiry As Dictionary
VAR      cSeam As Long
VAR      cWelder As Long
VAR      cQualId As Long
VAR      cExpiry As Long
VAR      lastCol As Long
VAR      flagged As Long
VAR      welderId As String
VAR      expDate As Variant
VAR      bad As Boolean
PRE      COL($weldLog, "Weld Seam No") > 0; COL($weldLog, "Welder ID") > 0; COL($qual, "Welder ID") > 0; COL($qual, "Expiry Date") > 0
MODIFIES $weldLog fills
OP       LET(cSeam, COL($weldLog, "Weld Seam No"))
OP       LET(cWelder, COL($weldLog, "Welder ID"))
OP       LET(cQualId, COL($qual, "Welder ID"))
OP       LET(cExpiry, COL($qual, "Expiry Date"))
OP       LOOP_ROWS dir=down from=2 to=LASTROW($qual, cQualId) var=r
OP         IF NOT IS_EMPTY(CELL($qual, r, cQualId)) THEN DICT_ADD(expiry, TRIM(CELL($qual, r, cQualId)), CELL($qual, r, cExpiry), mode=overwrite)
OP       LET(lastCol, LASTCOL($weldLog, 1))
OP       LET(flagged, 0)
OP       LOOP_ROWS dir=down from=2 to=LASTROW($weldLog, cSeam) var=r
OP         SKIP_IF IS_EMPTY(CELL($weldLog, r, cSeam))
OP         FORMAT(ROW_RANGE($weldLog, r, 1, lastCol), fill=none)
OP         LET(bad, FALSE)
OP         LET(expDate, "")
OP         LET(welderId, TRIM(CELL($weldLog, r, cWelder)))
OP         IF IS_EMPTY(welderId) THEN LET(bad, TRUE)
OP         IF EXISTS(expiry, welderId) THEN DICT_GET(expiry, welderId, into=expDate)
OP         IF NOT IS_DATE(expDate) THEN LET(bad, TRUE)
OP         IF IS_DATE(expDate)
OP           IF expDate < TODAY THEN LET(bad, TRUE)
OP         IF bad
OP           FORMAT(ROW_RANGE($weldLog, r, 1, lastCol), fill=#FF0000)
OP           LET(flagged, flagged + 1)
OP       RETURN(flagged)
PERF     screen_off
ERR      standard
FIXTURE  welder_qual_01.xlsx sheet=WelderQual cols=A:Welder ID,B:Name,C:Expiry Date rows=7 data=A:values("W-01"x2,"W-02"x1,"W-03"x1,"W-04"x1,"W-05"x1,"W-06"x1)+boundary("W-02","W-01","W-03","W-01","W-04");B:text(10);C:reldates(-400,800)+boundary(0,-1,1,30,"")
FIXTURE  welder_qual_01.xlsx sheet=WeldLog cols=A:Weld Seam No,B:Welder ID,C:Fit-up,D:Visual rows=40 stale=5 data=A:seq(1,1)+blank(2);B:values("W-01"x8,"W-02"x8,"W-03"x8,"W-04"x8,"W-07"x6,""x2)+boundary("W-07");C:values("Accepted"x40);D:values("Accepted"x39,""x1)+boundary("")
TEST     fixture=welder_qual_01.xlsx call=FlagExpiredWelderQualifications(WeldLog, WelderQual) runs=2 assert=RESULT = 15 AND FILL_COUNT(WeldLog![Weld Seam No], #FF0000) = 15 AND FILL_COUNT(WeldLog![Visual], #FF0000) = 15 AND FILL_COUNT(WeldLog![Welder ID]2, #FF0000) = 1 AND ERROR_COUNT = 0
TEST     fixture=welder_qual_01.xlsx call=FlagExpiredWelderQualifications(WeldLog, WelderQual) assert=COUNTA(WeldLog![Welder ID]) = PRE_COUNTA(WeldLog![Welder ID]) AND COUNTA(WelderQual![Expiry Date]) = PRE_COUNTA(WelderQual![Expiry Date])
TEST     fixture=welder_qual_01.xlsx call=FlagExpiredWelderQualifications(WelderQual, WelderQual) assert=RESULT = -1 AND ERROR_COUNT = 1 AND FILL_COUNT(WelderQual![Welder ID], #FF0000) = 0
```

```vba
'@VCL PROC=FlagExpiredWelderQualifications  source: task_06.vcl
Public Function FlagExpiredWelderQualifications(ByVal weldLog As Worksheet, ByVal qual As Worksheet) As Long
          Dim expiry As Object
          Dim cSeam As Long
          Dim cWelder As Long
          Dim cQualId As Long
          Dim cExpiry As Long
          Dim lastCol As Long
          Dim flagged As Long
          Dim welderId As String
          Dim expDate As Variant
          Dim bad As Boolean
          Dim r As Long
          Dim forgeScreen As Boolean
          Dim forgeCalc As Long
          Dim forgeEvents As Boolean
          forgeScreen = Application.ScreenUpdating
          forgeCalc = Application.Calculation
          forgeEvents = Application.EnableEvents
          On Error GoTo ErrHandler
          Set expiry = ForgeNewDict()
230       If Not (ForgeCol(weldLog, "Weld Seam No") > 0) Then ForgeLog "FlagExpiredWelderQualifications", 0, "PRE failed: (COL($weldLog,""Weld Seam No"")>0)", 230: FlagExpiredWelderQualifications = -1: GoTo CleanExit
231       If Not (ForgeCol(weldLog, "Welder ID") > 0) Then ForgeLog "FlagExpiredWelderQualifications", 0, "PRE failed: (COL($weldLog,""Welder ID"")>0)", 230: FlagExpiredWelderQualifications = -1: GoTo CleanExit
232       If Not (ForgeCol(qual, "Welder ID") > 0) Then ForgeLog "FlagExpiredWelderQualifications", 0, "PRE failed: (COL($qual,""Welder ID"")>0)", 230: FlagExpiredWelderQualifications = -1: GoTo CleanExit
233       If Not (ForgeCol(qual, "Expiry Date") > 0) Then ForgeLog "FlagExpiredWelderQualifications", 0, "PRE failed: (COL($qual,""Expiry Date"")>0)", 230: FlagExpiredWelderQualifications = -1: GoTo CleanExit
          Application.ScreenUpdating = False
250       cSeam = ForgeCol(weldLog, "Weld Seam No")
260       cWelder = ForgeCol(weldLog, "Welder ID")
270       cQualId = ForgeCol(qual, "Welder ID")
280       cExpiry = ForgeCol(qual, "Expiry Date")
290       For r = 2 To ForgeLastRow(qual, cQualId)
300           If (Not ForgeIsEmpty(qual.Cells(r, cQualId).Value)) Then ForgeDictAdd expiry, ForgeTrim(qual.Cells(r, cQualId).Value), qual.Cells(r, cExpiry).Value, "overwrite"
          Next r
310       lastCol = ForgeLastCol(weldLog, 1)
320       flagged = 0
330       For r = 2 To ForgeLastRow(weldLog, cSeam)
340           If ForgeIsEmpty(weldLog.Cells(r, cSeam).Value) Then GoTo Next_33
350           ForgeNoFill ForgeRowRange(weldLog, r, 1, lastCol)
360           bad = False
370           expDate = ""
380           welderId = ForgeTrim(weldLog.Cells(r, cWelder).Value)
390           If ForgeIsEmpty(welderId) Then bad = True
400           If ForgeDictExists(expiry, welderId) Then expDate = ForgeDictGet(expiry, welderId)
410           If (Not ForgeIsDate(expDate)) Then bad = True
420           If ForgeIsDate(expDate) Then
430               If (expDate < Date) Then bad = True
              End If
440           If bad Then
450               ForgeRowRange(weldLog, r, 1, lastCol).Interior.Color = RGB(255, 0, 0)
460               flagged = (flagged + 1)
              End If
Next_33:
          Next r
470       FlagExpiredWelderQualifications = flagged
471       GoTo CleanExit
CleanExit:
          ForgeRestore forgeScreen, forgeCalc, forgeEvents
          Exit Function
ErrHandler:
          ForgeLog "FlagExpiredWelderQualifications", Err.Number, Err.Description, Erl
          FlagExpiredWelderQualifications = -2
          Resume CleanExit
End Function
```

### task_07.vcl: BuildCallNoticeList

```vcl
VCL 0.2
TASK
# ASSUME: ITP Tracker headers (row 1) include "Point Type" (Hold / Witness / Review) and "Inspection Status"
# ASSUME: a row is copied when Inspection Status is "Ready" and Point Type is "Hold" or "Witness" (case and spaces ignored)
# ASSUME: rows with a blank Inspection Status are ignored
# ASSUME: the Call Notice sheet is rebuilt every run with the ITP Tracker's header row
PROC     BuildCallNoticeList
KIND     Function
MODULE   modQuality
ARGS     itp As Worksheet, out As Worksheet
RET      Long
VAR      cType As Long
VAR      cStatus As Long
VAR      lastCol As Long
VAR      outRow As Long
VAR      pointType As String
VAR      status As String
PRE      COL($itp, "Point Type") > 0; COL($itp, "Inspection Status") > 0
MODIFIES $out
OP       LET(cType, COL($itp, "Point Type"))
OP       LET(cStatus, COL($itp, "Inspection Status"))
OP       LET(lastCol, LASTCOL($itp, 1))
OP       CLEAR(USED_RANGE($out), what=all)
OP       COPY_ROW($itp, 1, $out, 1, cols=lastCol)
OP       LET(outRow, 2)
OP       LOOP_ROWS dir=down from=2 to=LASTROW($itp, cStatus) var=r
OP         LET(status, UPPER(TRIM(CELL($itp, r, cStatus))))
OP         LET(pointType, UPPER(TRIM(CELL($itp, r, cType))))
OP         IF status = "READY"
OP           IF pointType = "HOLD" OR pointType = "WITNESS"
OP             COPY_ROW($itp, r, $out, outRow, cols=lastCol)
OP             LET(outRow, outRow + 1)
OP       RETURN(outRow - 2)
PERF     screen_off calc_manual
ERR      standard
FIXTURE  itp_01.xlsx sheet=ITP cols=A:Activity,B:Point Type,C:Inspection Status,D:Planned Date rows=40 data=A:text(15);B:values("Hold"x12,"Witness"x14,"Review"x10,""x4)+boundary("Hold");C:values("Ready"x10,"Done"x18,"Pending"x8,""x4)+boundary("Ready");D:dates(2026-10-01,2026-12-31)+boundary("")
FIXTURE  itp_01.xlsx sheet=CallNotice cols=A:Activity rows=0 stale=10
TEST     fixture=itp_01.xlsx call=BuildCallNoticeList(ITP, CallNotice) runs=2 assert=RESULT = 8 AND RESULT = PRE_COUNTIFS(ITP![Inspection Status], "Ready", ITP![Point Type], "Hold") + PRE_COUNTIFS(ITP![Inspection Status], "Ready", ITP![Point Type], "Witness") AND COUNTA(CallNotice![Activity]) = 9 AND COUNTIF(CallNotice![Activity], "stale") = 0 AND COUNTA(CallNotice![Planned Date]) = 8 AND ERROR_COUNT = 0
TEST     fixture=itp_01.xlsx call=BuildCallNoticeList(ITP, CallNotice) assert=COUNTIF(CallNotice![Inspection Status], "Ready") = RESULT AND COUNTIF(CallNotice![Point Type], "Review") = 0
TEST     fixture=itp_01.xlsx call=BuildCallNoticeList(ITP, CallNotice) assert=COUNTA(ITP![Inspection Status]) = PRE_COUNTA(ITP![Inspection Status]) AND COUNTA(ITP![Activity]) = PRE_COUNTA(ITP![Activity])
TEST     fixture=itp_01.xlsx call=BuildCallNoticeList(CallNotice, CallNotice) assert=RESULT = -1 AND ERROR_COUNT = 1 AND COUNTA(CallNotice![Activity]) = PRE_COUNTA(CallNotice![Activity])
```

```vba
'@VCL PROC=BuildCallNoticeList  source: task_07.vcl
Public Function BuildCallNoticeList(ByVal itp As Worksheet, ByVal out As Worksheet) As Long
          Dim cType As Long
          Dim cStatus As Long
          Dim lastCol As Long
          Dim outRow As Long
          Dim pointType As String
          Dim status As String
          Dim r As Long
          Dim forgeScreen As Boolean
          Dim forgeCalc As Long
          Dim forgeEvents As Boolean
          forgeScreen = Application.ScreenUpdating
          forgeCalc = Application.Calculation
          forgeEvents = Application.EnableEvents
          On Error GoTo ErrHandler
180       If Not (ForgeCol(itp, "Point Type") > 0) Then ForgeLog "BuildCallNoticeList", 0, "PRE failed: (COL($itp,""Point Type"")>0)", 180: BuildCallNoticeList = -1: GoTo CleanExit
181       If Not (ForgeCol(itp, "Inspection Status") > 0) Then ForgeLog "BuildCallNoticeList", 0, "PRE failed: (COL($itp,""Inspection Status"")>0)", 180: BuildCallNoticeList = -1: GoTo CleanExit
          Application.ScreenUpdating = False
          Application.Calculation = xlCalculationManual
200       cType = ForgeCol(itp, "Point Type")
210       cStatus = ForgeCol(itp, "Inspection Status")
220       lastCol = ForgeLastCol(itp, 1)
230       ForgeMergeCheck ForgeUsedRange(out)
231       ForgeUsedRange(out).Clear
240       ForgeCopyRow itp, 1, out, 1, lastCol
250       outRow = 2
260       For r = 2 To ForgeLastRow(itp, cStatus)
270           status = UCase$(ForgeText(ForgeTrim(itp.Cells(r, cStatus).Value)))
280           pointType = UCase$(ForgeText(ForgeTrim(itp.Cells(r, cType).Value)))
290           If (status = "READY") Then
300               If ((pointType = "HOLD") Or (pointType = "WITNESS")) Then
310                   ForgeCopyRow itp, r, out, outRow, lastCol
320                   outRow = (outRow + 1)
                  End If
              End If
          Next r
330       BuildCallNoticeList = (outRow - 2)
331       GoTo CleanExit
CleanExit:
          ForgeRestore forgeScreen, forgeCalc, forgeEvents
          Exit Function
ErrHandler:
          ForgeLog "BuildCallNoticeList", Err.Number, Err.Description, Erl
          BuildCallNoticeList = -2
          Resume CleanExit
End Function
```

### task_08.vcl: ReconcileConsumableStock

```vcl
VCL 0.2
TASK
# ASSUME: Consumable Issue headers (row 1) include "Batch No" and "Qty Issued"
# ASSUME: Inventory headers include "Batch No", "Opening Stock", "Issued to Date", "Balance" and "Remark"
# ASSUME: Issued to Date, Balance and Remark are owned by this macro and recalculated from the whole issue log on every run, so running it twice never double-counts
# ASSUME: issue rows with a blank or non-numeric Qty Issued, or a blank Batch No, are ignored
# ASSUME: the function returns how many issue rows use a batch number that is not in Inventory
PROC     ReconcileConsumableStock
KIND     Function
MODULE   modWelding
ARGS     issues As Worksheet, inv As Worksheet
RET      Long
VAR      known As Dictionary
VAR      issued As Dictionary
VAR      iBatch As Long
VAR      iQty As Long
VAR      vBatch As Long
VAR      vOpen As Long
VAR      vIssued As Long
VAR      vBal As Long
VAR      vRemark As Long
VAR      batch As String
VAR      used As Double
VAR      unknown As Long
PRE      COL($issues, "Batch No") > 0; COL($issues, "Qty Issued") > 0; COL($inv, "Batch No") > 0; COL($inv, "Opening Stock") > 0; COL($inv, "Issued to Date") > 0; COL($inv, "Balance") > 0; COL($inv, "Remark") > 0
MODIFIES $inv["Issued to Date", "Remark", "Balance"]
OP       LET(iBatch, COL($issues, "Batch No"))
OP       LET(iQty, COL($issues, "Qty Issued"))
OP       LET(vBatch, COL($inv, "Batch No"))
OP       LET(vOpen, COL($inv, "Opening Stock"))
OP       LET(vIssued, COL($inv, "Issued to Date"))
OP       LET(vBal, COL($inv, "Balance"))
OP       LET(vRemark, COL($inv, "Remark"))
OP       LOOP_ROWS dir=down from=2 to=LASTROW($inv, vBatch) var=r
OP         IF NOT IS_EMPTY(CELL($inv, r, vBatch)) THEN DICT_ADD(known, TRIM(CELL($inv, r, vBatch)), r, mode=keep)
OP       LET(unknown, 0)
OP       LOOP_ROWS dir=down from=2 to=LASTROW($issues, iBatch) var=r
OP         LET(batch, TRIM(CELL($issues, r, iBatch)))
OP         IF NOT IS_EMPTY(batch) AND IS_NUMBER(CELL($issues, r, iQty))
OP           IF EXISTS(known, batch) THEN DICT_ADD(issued, batch, CELL($issues, r, iQty), mode=sum)
OP           IF NOT EXISTS(known, batch) THEN LET(unknown, unknown + 1)
OP       LOOP_ROWS dir=down from=2 to=LASTROW($inv, vBatch) var=r
OP         SKIP_IF IS_EMPTY(CELL($inv, r, vBatch))
OP         LET(batch, TRIM(CELL($inv, r, vBatch)))
OP         LET(used, 0)
OP         IF EXISTS(issued, batch) THEN DICT_GET(issued, batch, into=used)
OP         SET_VALUE(CELL($inv, r, vIssued), used)
OP         CLEAR(CELL($inv, r, vRemark), what=contents)
OP         IF IS_NUMBER(CELL($inv, r, vOpen))
OP           SET_VALUE(CELL($inv, r, vBal), CELL($inv, r, vOpen) - used)
OP           IF CELL($inv, r, vOpen) - used < 0 THEN SET_VALUE(CELL($inv, r, vRemark), "Negative balance")
OP         ELSE
OP           CLEAR(CELL($inv, r, vBal), what=contents)
OP           SET_VALUE(CELL($inv, r, vRemark), "Opening stock missing")
OP       RETURN(unknown)
PERF     screen_off calc_manual
ERR      standard
FIXTURE  consumables_01.xlsx sheet=Inventory cols=A:Batch No,B:Opening Stock,C:Issued to Date,D:Balance,E:Remark rows=9 data=A:values("B-101"x1,"B-102"x1,"B-103"x1,"B-104"x1,"B-105"x1,"B-106"x1,"B-107"x1,"B-108"x1,""x1)+boundary("B-101","B-106");B:int(200,500)+boundary(1,0)+blank(1);D:int(1,99);E:values("Old remark"x5,""x4)
FIXTURE  consumables_01.xlsx sheet=Issues cols=A:Issue Date,B:Batch No,C:Qty Issued rows=60 data=A:dates(2026-06-01,2026-09-30);B:values("B-101"x10,"B-102"x10,"B-103"x10,"B-104"x10,"B-105"x10,"B-109"x5,""x5);C:int(1,20)+blank(6)
TEST     fixture=consumables_01.xlsx call=ReconcileConsumableStock(Issues, Inventory) runs=2 assert=RESULT = PRE_COUNTIFS(Issues![Batch No], "B-109", Issues![Qty Issued], "<>") AND SUM(Inventory![Issued to Date]) = PRE_SUMIFS(Issues![Qty Issued], Issues![Batch No], "<>B-109", Issues![Batch No], "<>") AND ERROR_COUNT = 0
TEST     fixture=consumables_01.xlsx call=ReconcileConsumableStock(Issues, Inventory) assert=COUNTIF(Inventory![Remark], "Opening stock missing") = 1 AND COUNTIF(Inventory![Remark], "Negative balance") = 1 AND COUNTIF(Inventory![Remark], "Old remark") = 1 AND VALUE(Inventory![Balance]3) = 0 AND COUNTA(Inventory![Balance]) = 9
TEST     fixture=consumables_01.xlsx call=ReconcileConsumableStock(Issues, Inventory) assert=SUM(Inventory![Opening Stock]) = PRE_SUM(Inventory![Opening Stock]) AND SUM(Issues![Qty Issued]) = PRE_SUM(Issues![Qty Issued])
TEST     fixture=consumables_01.xlsx call=ReconcileConsumableStock(Inventory, Inventory) assert=RESULT = -1 AND ERROR_COUNT = 1 AND COUNTA(Inventory![Balance]) = PRE_COUNTA(Inventory![Balance])
```

```vba
'@VCL PROC=ReconcileConsumableStock  source: task_08.vcl
Public Function ReconcileConsumableStock(ByVal issues As Worksheet, ByVal inv As Worksheet) As Long
          Dim known As Object
          Dim issued As Object
          Dim iBatch As Long
          Dim iQty As Long
          Dim vBatch As Long
          Dim vOpen As Long
          Dim vIssued As Long
          Dim vBal As Long
          Dim vRemark As Long
          Dim batch As String
          Dim used As Double
          Dim unknown As Long
          Dim r As Long
          Dim forgeScreen As Boolean
          Dim forgeCalc As Long
          Dim forgeEvents As Boolean
          forgeScreen = Application.ScreenUpdating
          forgeCalc = Application.Calculation
          forgeEvents = Application.EnableEvents
          On Error GoTo ErrHandler
          Set known = ForgeNewDict()
          Set issued = ForgeNewDict()
250       If Not (ForgeCol(issues, "Batch No") > 0) Then ForgeLog "ReconcileConsumableStock", 0, "PRE failed: (COL($issues,""Batch No"")>0)", 250: ReconcileConsumableStock = -1: GoTo CleanExit
251       If Not (ForgeCol(issues, "Qty Issued") > 0) Then ForgeLog "ReconcileConsumableStock", 0, "PRE failed: (COL($issues,""Qty Issued"")>0)", 250: ReconcileConsumableStock = -1: GoTo CleanExit
252       If Not (ForgeCol(inv, "Batch No") > 0) Then ForgeLog "ReconcileConsumableStock", 0, "PRE failed: (COL($inv,""Batch No"")>0)", 250: ReconcileConsumableStock = -1: GoTo CleanExit
253       If Not (ForgeCol(inv, "Opening Stock") > 0) Then ForgeLog "ReconcileConsumableStock", 0, "PRE failed: (COL($inv,""Opening Stock"")>0)", 250: ReconcileConsumableStock = -1: GoTo CleanExit
254       If Not (ForgeCol(inv, "Issued to Date") > 0) Then ForgeLog "ReconcileConsumableStock", 0, "PRE failed: (COL($inv,""Issued to Date"")>0)", 250: ReconcileConsumableStock = -1: GoTo CleanExit
255       If Not (ForgeCol(inv, "Balance") > 0) Then ForgeLog "ReconcileConsumableStock", 0, "PRE failed: (COL($inv,""Balance"")>0)", 250: ReconcileConsumableStock = -1: GoTo CleanExit
256       If Not (ForgeCol(inv, "Remark") > 0) Then ForgeLog "ReconcileConsumableStock", 0, "PRE failed: (COL($inv,""Remark"")>0)", 250: ReconcileConsumableStock = -1: GoTo CleanExit
          Application.ScreenUpdating = False
          Application.Calculation = xlCalculationManual
270       iBatch = ForgeCol(issues, "Batch No")
280       iQty = ForgeCol(issues, "Qty Issued")
290       vBatch = ForgeCol(inv, "Batch No")
300       vOpen = ForgeCol(inv, "Opening Stock")
310       vIssued = ForgeCol(inv, "Issued to Date")
320       vBal = ForgeCol(inv, "Balance")
330       vRemark = ForgeCol(inv, "Remark")
340       For r = 2 To ForgeLastRow(inv, vBatch)
350           If (Not ForgeIsEmpty(inv.Cells(r, vBatch).Value)) Then ForgeDictAdd known, ForgeTrim(inv.Cells(r, vBatch).Value), r, "keep"
          Next r
360       unknown = 0
370       For r = 2 To ForgeLastRow(issues, iBatch)
380           batch = ForgeTrim(issues.Cells(r, iBatch).Value)
390           If ((Not ForgeIsEmpty(batch)) And ForgeIsNumber(issues.Cells(r, iQty).Value)) Then
400               If ForgeDictExists(known, batch) Then ForgeDictAdd issued, batch, issues.Cells(r, iQty).Value, "sum"
410               If (Not ForgeDictExists(known, batch)) Then unknown = (unknown + 1)
              End If
          Next r
420       For r = 2 To ForgeLastRow(inv, vBatch)
430           If ForgeIsEmpty(inv.Cells(r, vBatch).Value) Then GoTo Next_42
440           batch = ForgeTrim(inv.Cells(r, vBatch).Value)
450           used = 0
460           If ForgeDictExists(issued, batch) Then used = ForgeNum(ForgeDictGet(issued, batch))
470           ForgeSetValue inv.Cells(r, vIssued), used
480           ForgeMergeCheck inv.Cells(r, vRemark)
481           inv.Cells(r, vRemark).ClearContents
490           If ForgeIsNumber(inv.Cells(r, vOpen).Value) Then
500               ForgeSetValue inv.Cells(r, vBal), (ForgeNum(inv.Cells(r, vOpen).Value) - used)
510               If ((ForgeNum(inv.Cells(r, vOpen).Value) - used) < 0) Then ForgeSetValue inv.Cells(r, vRemark), "Negative balance"
              Else
530               ForgeMergeCheck inv.Cells(r, vBal)
531               inv.Cells(r, vBal).ClearContents
540               ForgeSetValue inv.Cells(r, vRemark), "Opening stock missing"
              End If
Next_42:
          Next r
550       ReconcileConsumableStock = unknown
551       GoTo CleanExit
CleanExit:
          ForgeRestore forgeScreen, forgeCalc, forgeEvents
          Exit Function
ErrHandler:
          ForgeLog "ReconcileConsumableStock", Err.Number, Err.Description, Erl
          ReconcileConsumableStock = -2
          Resume CleanExit
End Function
```

### task_09.vcl: BuildOpenNcrSummary

```vcl
VCL 0.2
TASK
# ASSUME: NCR Register headers (row 1) include "NCR No", "Issue Date" and "Status"
# ASSUME: a row is copied when Status is "Open" (case and spaces ignored); blank Status rows are ignored
# ASSUME: the Summary sheet is rebuilt every run with the register's header row plus a Days Open column, oldest first
# ASSUME: rows with a missing or invalid Issue Date are still copied, marked "Issue date missing", and sort to the bottom
PROC     BuildOpenNcrSummary
KIND     Function
MODULE   modQuality
ARGS     ncr As Worksheet, out As Worksheet
RET      Long
VAR      cNcr As Long
VAR      cDate As Long
VAR      cStatus As Long
VAR      lastCol As Long
VAR      outRow As Long
PRE      COL($ncr, "NCR No") > 0; COL($ncr, "Issue Date") > 0; COL($ncr, "Status") > 0
MODIFIES $out
OP       LET(cNcr, COL($ncr, "NCR No"))
OP       LET(cDate, COL($ncr, "Issue Date"))
OP       LET(cStatus, COL($ncr, "Status"))
OP       LET(lastCol, LASTCOL($ncr, 1))
OP       CLEAR(USED_RANGE($out), what=all)
OP       COPY_ROW($ncr, 1, $out, 1, cols=lastCol)
OP       SET_VALUE(CELL($out, 1, lastCol + 1), "Days Open")
OP       LET(outRow, 2)
OP       LOOP_ROWS dir=down from=2 to=LASTROW($ncr, cNcr) var=r
OP         IF SAME(CELL($ncr, r, cStatus), "OPEN")
OP           COPY_ROW($ncr, r, $out, outRow, cols=lastCol)
OP           IF IS_DATE(CELL($ncr, r, cDate)) THEN SET_VALUE(CELL($out, outRow, lastCol + 1), TODAY - CELL($ncr, r, cDate))
OP           IF NOT IS_DATE(CELL($ncr, r, cDate)) THEN SET_VALUE(CELL($out, outRow, lastCol + 1), "Issue date missing")
OP           LET(outRow, outRow + 1)
OP       SORT(USED_RANGE($out), key=cDate, order=asc, header=yes)
OP       RETURN(outRow - 2)
PERF     screen_off calc_manual
ERR      standard
FIXTURE  ncr_01.xlsx sheet=NCR cols=A:NCR No,B:Issue Date,C:Description,D:Owner,E:Status,F:Remarks rows=30 data=A:seq(1,1);B:reldates(-290,-1)+boundary(0,"")+blank(1);C:text(20);D:values("QA"x10,"Production"x10,"Stores"x10);E:values("Open"x12,"Closed"x15,""x3)+boundary("Open","Open");F:values("See report"x6,""x24)+boundary("")
FIXTURE  ncr_01.xlsx sheet=NcrSummary cols=A:NCR No rows=0 stale=10
TEST     fixture=ncr_01.xlsx call=BuildOpenNcrSummary(NCR, NcrSummary) runs=2 assert=RESULT = 12 AND COUNTA(NcrSummary![NCR No]) = 13 AND COUNTIF(NcrSummary![NCR No], "stale") = 0 AND COUNTIF(NcrSummary![Days Open], "Issue date missing") = 1 AND COUNTIF(NcrSummary![Days Open], 0) = 1 AND COUNTA(NcrSummary![Remarks]) = 3 AND ERROR_COUNT = 0
TEST     fixture=ncr_01.xlsx call=BuildOpenNcrSummary(NCR, NcrSummary) assert=COUNTIF(NcrSummary![Status], "Closed") = 0 AND VALUE(NcrSummary![Issue Date]2) <= VALUE(NcrSummary![Issue Date]3)
TEST     fixture=ncr_01.xlsx call=BuildOpenNcrSummary(NCR, NcrSummary) assert=COUNTA(NCR![Status]) = PRE_COUNTA(NCR![Status]) AND COUNTA(NCR![Issue Date]) = PRE_COUNTA(NCR![Issue Date])
TEST     fixture=ncr_01.xlsx call=BuildOpenNcrSummary(NcrSummary, NcrSummary) assert=RESULT = -1 AND ERROR_COUNT = 1 AND COUNTA(NcrSummary![NCR No]) = PRE_COUNTA(NcrSummary![NCR No])
```

```vba
'@VCL PROC=BuildOpenNcrSummary  source: task_09.vcl
Public Function BuildOpenNcrSummary(ByVal ncr As Worksheet, ByVal out As Worksheet) As Long
          Dim cNcr As Long
          Dim cDate_v As Long
          Dim cStatus As Long
          Dim lastCol As Long
          Dim outRow As Long
          Dim r As Long
          Dim forgeScreen As Boolean
          Dim forgeCalc As Long
          Dim forgeEvents As Boolean
          forgeScreen = Application.ScreenUpdating
          forgeCalc = Application.Calculation
          forgeEvents = Application.EnableEvents
          On Error GoTo ErrHandler
170       If Not (ForgeCol(ncr, "NCR No") > 0) Then ForgeLog "BuildOpenNcrSummary", 0, "PRE failed: (COL($ncr,""NCR No"")>0)", 170: BuildOpenNcrSummary = -1: GoTo CleanExit
171       If Not (ForgeCol(ncr, "Issue Date") > 0) Then ForgeLog "BuildOpenNcrSummary", 0, "PRE failed: (COL($ncr,""Issue Date"")>0)", 170: BuildOpenNcrSummary = -1: GoTo CleanExit
172       If Not (ForgeCol(ncr, "Status") > 0) Then ForgeLog "BuildOpenNcrSummary", 0, "PRE failed: (COL($ncr,""Status"")>0)", 170: BuildOpenNcrSummary = -1: GoTo CleanExit
          Application.ScreenUpdating = False
          Application.Calculation = xlCalculationManual
190       cNcr = ForgeCol(ncr, "NCR No")
200       cDate_v = ForgeCol(ncr, "Issue Date")
210       cStatus = ForgeCol(ncr, "Status")
220       lastCol = ForgeLastCol(ncr, 1)
230       ForgeMergeCheck ForgeUsedRange(out)
231       ForgeUsedRange(out).Clear
240       ForgeCopyRow ncr, 1, out, 1, lastCol
250       ForgeSetValue out.Cells(1, (lastCol + 1)), "Days Open"
260       outRow = 2
270       For r = 2 To ForgeLastRow(ncr, cNcr)
280           If ForgeSame(ncr.Cells(r, cStatus).Value, "OPEN") Then
290               ForgeCopyRow ncr, r, out, outRow, lastCol
300               If ForgeIsDate(ncr.Cells(r, cDate_v).Value) Then ForgeSetValue out.Cells(outRow, (lastCol + 1)), (Date - CDate(ncr.Cells(r, cDate_v).Value))
310               If (Not ForgeIsDate(ncr.Cells(r, cDate_v).Value)) Then ForgeSetValue out.Cells(outRow, (lastCol + 1)), "Issue date missing"
320               outRow = (outRow + 1)
              End If
          Next r
330       ForgeSort ForgeUsedRange(out), cDate_v, True, True
340       BuildOpenNcrSummary = (outRow - 2)
341       GoTo CleanExit
CleanExit:
          ForgeRestore forgeScreen, forgeCalc, forgeEvents
          Exit Function
ErrHandler:
          ForgeLog "BuildOpenNcrSummary", Err.Number, Err.Description, Erl
          BuildOpenNcrSummary = -2
          Resume CleanExit
End Function
```

### task_10.vcl: BuildCalibrationDueList

```vcl
VCL 0.2
TASK
# ASSUME: Calibration Tracker headers (row 1) include "Instrument ID" and "Next Calibration Due"
# ASSUME: an instrument is listed when its due date is blank or invalid, already passed, or within the next 15 days
# ASSUME: the Overdue sheet is rebuilt every run with the tracker's header row plus a Status column, soonest due first
# ASSUME: rows with a blank Instrument ID are skipped
PROC     BuildCalibrationDueList
KIND     Function
MODULE   modQuality
ARGS     cal As Worksheet, out As Worksheet
RET      Long
VAR      cId As Long
VAR      cDue As Long
VAR      lastCol As Long
VAR      outRow As Long
VAR      status As String
PRE      COL($cal, "Instrument ID") > 0; COL($cal, "Next Calibration Due") > 0
MODIFIES $out
OP       LET(cId, COL($cal, "Instrument ID"))
OP       LET(cDue, COL($cal, "Next Calibration Due"))
OP       LET(lastCol, LASTCOL($cal, 1))
OP       CLEAR(USED_RANGE($out), what=all)
OP       COPY_ROW($cal, 1, $out, 1, cols=lastCol)
OP       SET_VALUE(CELL($out, 1, lastCol + 1), "Status")
OP       LET(outRow, 2)
OP       LOOP_ROWS dir=down from=2 to=LASTROW($cal, cId) var=r
OP         SKIP_IF IS_EMPTY(CELL($cal, r, cId))
OP         LET(status, "")
OP         IF NOT IS_DATE(CELL($cal, r, cDue)) THEN LET(status, "Due date missing")
OP         IF IS_DATE(CELL($cal, r, cDue))
OP           IF CELL($cal, r, cDue) < TODAY THEN LET(status, "Overdue")
OP           IF CELL($cal, r, cDue) >= TODAY AND CELL($cal, r, cDue) <= TODAY + 15 THEN LET(status, "Due within 15 days")
OP         IF NOT IS_EMPTY(status)
OP           COPY_ROW($cal, r, $out, outRow, cols=lastCol)
OP           SET_VALUE(CELL($out, outRow, lastCol + 1), status)
OP           LET(outRow, outRow + 1)
OP       SORT(USED_RANGE($out), key=cDue, order=asc, header=yes)
OP       RETURN(outRow - 2)
PERF     screen_off calc_manual
ERR      standard
FIXTURE  calibration_01.xlsx sheet=Calibration cols=A:Instrument ID,B:Description,C:Last Calibrated,D:Next Calibration Due rows=30 data=A:seq(1,1)+blank(2);B:text(15);C:dates(2025-01-01,2026-09-30);D:reldates(-500,990)+boundary("",0,15,16,-1)+blank(2)
FIXTURE  calibration_01.xlsx sheet=Overdue cols=A:Instrument ID rows=0 stale=10
TEST     fixture=calibration_01.xlsx call=BuildCalibrationDueList(Calibration, Overdue) runs=2 assert=RESULT = 11 AND COUNTA(Overdue![Instrument ID]) = 12 AND COUNTIF(Overdue![Instrument ID], "stale") = 0 AND COUNTIF(Overdue![Status], "Overdue") = 7 AND COUNTIF(Overdue![Status], "Due within 15 days") = 2 AND ERROR_COUNT = 0
TEST     fixture=calibration_01.xlsx call=BuildCalibrationDueList(Calibration, Overdue) assert=COUNTIF(Overdue![Status], "Due date missing") = 2
TEST     fixture=calibration_01.xlsx call=BuildCalibrationDueList(Calibration, Overdue) assert=COUNTA(Calibration![Next Calibration Due]) = PRE_COUNTA(Calibration![Next Calibration Due]) AND COUNTA(Calibration![Instrument ID]) = PRE_COUNTA(Calibration![Instrument ID])
TEST     fixture=calibration_01.xlsx call=BuildCalibrationDueList(Overdue, Overdue) assert=RESULT = -1 AND ERROR_COUNT = 1 AND COUNTA(Overdue![Instrument ID]) = PRE_COUNTA(Overdue![Instrument ID])
```

```vba
'@VCL PROC=BuildCalibrationDueList  source: task_10.vcl
Public Function BuildCalibrationDueList(ByVal cal As Worksheet, ByVal out As Worksheet) As Long
          Dim cId As Long
          Dim cDue As Long
          Dim lastCol As Long
          Dim outRow As Long
          Dim status As String
          Dim r As Long
          Dim forgeScreen As Boolean
          Dim forgeCalc As Long
          Dim forgeEvents As Boolean
          forgeScreen = Application.ScreenUpdating
          forgeCalc = Application.Calculation
          forgeEvents = Application.EnableEvents
          On Error GoTo ErrHandler
170       If Not (ForgeCol(cal, "Instrument ID") > 0) Then ForgeLog "BuildCalibrationDueList", 0, "PRE failed: (COL($cal,""Instrument ID"")>0)", 170: BuildCalibrationDueList = -1: GoTo CleanExit
171       If Not (ForgeCol(cal, "Next Calibration Due") > 0) Then ForgeLog "BuildCalibrationDueList", 0, "PRE failed: (COL($cal,""Next Calibration Due"")>0)", 170: BuildCalibrationDueList = -1: GoTo CleanExit
          Application.ScreenUpdating = False
          Application.Calculation = xlCalculationManual
190       cId = ForgeCol(cal, "Instrument ID")
200       cDue = ForgeCol(cal, "Next Calibration Due")
210       lastCol = ForgeLastCol(cal, 1)
220       ForgeMergeCheck ForgeUsedRange(out)
221       ForgeUsedRange(out).Clear
230       ForgeCopyRow cal, 1, out, 1, lastCol
240       ForgeSetValue out.Cells(1, (lastCol + 1)), "Status"
250       outRow = 2
260       For r = 2 To ForgeLastRow(cal, cId)
270           If ForgeIsEmpty(cal.Cells(r, cId).Value) Then GoTo Next_26
280           status = ""
290           If (Not ForgeIsDate(cal.Cells(r, cDue).Value)) Then status = "Due date missing"
300           If ForgeIsDate(cal.Cells(r, cDue).Value) Then
310               If (CDate(cal.Cells(r, cDue).Value) < Date) Then status = "Overdue"
320               If ((CDate(cal.Cells(r, cDue).Value) >= Date) And (CDate(cal.Cells(r, cDue).Value) <= (Date + 15))) Then status = "Due within 15 days"
              End If
330           If (Not ForgeIsEmpty(status)) Then
340               ForgeCopyRow cal, r, out, outRow, lastCol
350               ForgeSetValue out.Cells(outRow, (lastCol + 1)), status
360               outRow = (outRow + 1)
              End If
Next_26:
          Next r
370       ForgeSort ForgeUsedRange(out), cDue, True, True
380       BuildCalibrationDueList = (outRow - 2)
381       GoTo CleanExit
CleanExit:
          ForgeRestore forgeScreen, forgeCalc, forgeEvents
          Exit Function
ErrHandler:
          ForgeLog "BuildCalibrationDueList", Err.Number, Err.Description, Erl
          BuildCalibrationDueList = -2
          Resume CleanExit
End Function
```

### task_11.vcl: HighlightRejectedWelds

```vcl
VCL 0.2
TASK
# ASSUME: WeldLog headers are in row 1 and include "Weld Seam No" and "Visual"; data starts in row 2
# ASSUME: "Accepted" is matched ignoring case and extra spaces; blank, error or any other Visual value counts as not Accepted
# ASSUME: a Weld Seam No made only of spaces counts as blank
# ASSUME: the macro owns the row fills on WeldLog: every data row is reset to no fill, then flagged rows get red #FF0000 across columns 1 to the last header column
# ASSUME: rows with a blank Weld Seam No are never highlighted and are left with no fill
# ASSUME: the last data row is the lowest row holding a value in any header column
PROC     HighlightRejectedWelds
KIND     Function
MODULE   modWeldCheck
ARGS     ws As Worksheet
RET      Long
VAR      cSeam As Long
VAR      cVisual As Long
VAR      lastCol As Long
VAR      lastRow As Long
VAR      n As Long
VAR      flagged As Long
PRE      COL($ws, "Weld Seam No") > 0; COL($ws, "Visual") > 0
MODIFIES $ws fills
OP       LET(cSeam, COL($ws, "Weld Seam No"))
OP       LET(cVisual, COL($ws, "Visual"))
OP       LET(lastCol, LASTCOL($ws, 1))
OP       LET(lastRow, 1)
OP       LOOP_COLS dir=right from=1 to=lastCol var=c
OP         LET(n, LASTROW($ws, c))
OP         IF n > lastRow THEN LET(lastRow, n)
OP       LET(flagged, 0)
OP       LOOP_ROWS dir=down from=2 to=lastRow var=r
OP         IF IS_EMPTY(CELL($ws, r, cSeam))
OP           FORMAT(ROW_RANGE($ws, r, 1, lastCol), fill=none)
OP         ELSE
OP           IF SAME(CELL($ws, r, cVisual), "Accepted")
OP             FORMAT(ROW_RANGE($ws, r, 1, lastCol), fill=none)
OP           ELSE
OP             FORMAT(ROW_RANGE($ws, r, 1, lastCol), fill=red)
OP             LET(flagged, flagged + 1)
OP       RETURN(flagged)
PERF     screen_off calc_manual
ERR      standard
FIXTURE  weldlog_01.xlsx sheet=WeldLog cols=A:Weld Seam No,B:Joint Type,C:Welder ID,D:Visual,E:Remarks rows=30 stale=10 data=A:seq(1001,1)+boundary(1001,"")+blank(2);B:values("Butt"x15,"Fillet"x15);C:values("W-01"x10,"W-02"x10,"W-03"x10);D:values("Accepted"x14," accepted "x2,"ACCEPTED"x2,"Rejected"x6,"Repair"x6)+boundary("Rejected","Repair")+blank(2);E:text(15)+blank(3)
FIXTURE  weldlog_01.xlsx sheet=Notes cols=A:Note rows=3 data=A:text(10)
FIXTURE  weldlog_02.xlsx sheet=WeldLog cols=A:Weld Seam No,B:Joint Type,C:Welder ID,D:Visual,E:Remarks rows=30 stale=30 data=A:seq(1001,1)+boundary(1001,"")+blank(2);B:values("Butt"x15,"Fillet"x15);C:values("W-01"x10,"W-02"x10,"W-03"x10);D:values("Accepted"x14," accepted "x2,"ACCEPTED"x2,"Rejected"x6,"Repair"x6)+boundary("Rejected","Repair")+blank(2);E:text(15)+blank(3)
TEST     fixture=weldlog_01.xlsx call=HighlightRejectedWelds(WeldLog) runs=2 assert=FILL_COUNT(WeldLog![Visual], #FF0000) = RESULT AND RESULT = COUNTIFS(WeldLog![Weld Seam No], "<>", WeldLog![Visual], "Rejected") + COUNTIFS(WeldLog![Weld Seam No], "<>", WeldLog![Visual], "Repair") + COUNTIFS(WeldLog![Weld Seam No], "<>", WeldLog![Visual], "=") AND ERROR_COUNT = 0
TEST     fixture=weldlog_01.xlsx call=HighlightRejectedWelds(WeldLog) runs=2 assert=FILL_COUNT(WeldLog![Weld Seam No]2, #FF0000) = 1 AND FILL_COUNT(WeldLog![Visual]2, #FF0000) = 1 AND FILL_COUNT(WeldLog![Remarks]2, #FF0000) = 1 AND FILL_COUNT(WeldLog![Visual]3, #FF0000) = 0 AND ERROR_COUNT = 0
TEST     fixture=weldlog_02.xlsx call=HighlightRejectedWelds(WeldLog) runs=2 assert=FILL_COUNT(WeldLog![Visual], #FF0000) = RESULT AND RESULT = COUNTIFS(WeldLog![Weld Seam No], "<>", WeldLog![Visual], "Rejected") + COUNTIFS(WeldLog![Weld Seam No], "<>", WeldLog![Visual], "Repair") + COUNTIFS(WeldLog![Weld Seam No], "<>", WeldLog![Visual], "=") AND FILL_COUNT(WeldLog![Weld Seam No]3, #FF0000) = 0 AND FILL_COUNT(WeldLog![Visual]3, #FF0000) = 0 AND FILL_COUNT(WeldLog![Remarks]3, #FF0000) = 0 AND ERROR_COUNT = 0
TEST     fixture=weldlog_01.xlsx call=HighlightRejectedWelds(WeldLog) assert=FILL_COUNT(WeldLog![Weld Seam No], #FF0000) = RESULT AND COUNTA(WeldLog![Visual]) = PRE_COUNTA(WeldLog![Visual]) AND COUNTIF(WeldLog![Visual], "Accepted") = PRE_COUNTIF(WeldLog![Visual], "Accepted") AND COUNTA(WeldLog![Weld Seam No]) = PRE_COUNTA(WeldLog![Weld Seam No]) AND ERROR_COUNT = 0
TEST     fixture=weldlog_01.xlsx call=HighlightRejectedWelds(Notes) assert=RESULT = -1 AND ERROR_COUNT = 1
```

```vba
'@VCL PROC=HighlightRejectedWelds  source: task_11.vcl
Public Function HighlightRejectedWelds(ByVal ws As Worksheet) As Long
          Dim cSeam As Long
          Dim cVisual As Long
          Dim lastCol As Long
          Dim lastRow As Long
          Dim n As Long
          Dim flagged As Long
          Dim c As Long
          Dim r As Long
          Dim forgeScreen As Boolean
          Dim forgeCalc As Long
          Dim forgeEvents As Boolean
          forgeScreen = Application.ScreenUpdating
          forgeCalc = Application.Calculation
          forgeEvents = Application.EnableEvents
          On Error GoTo ErrHandler
200       If Not (ForgeCol(ws, "Weld Seam No") > 0) Then ForgeLog "HighlightRejectedWelds", 0, "PRE failed: (COL($ws,""Weld Seam No"")>0)", 200: HighlightRejectedWelds = -1: GoTo CleanExit
201       If Not (ForgeCol(ws, "Visual") > 0) Then ForgeLog "HighlightRejectedWelds", 0, "PRE failed: (COL($ws,""Visual"")>0)", 200: HighlightRejectedWelds = -1: GoTo CleanExit
          Application.ScreenUpdating = False
          Application.Calculation = xlCalculationManual
220       cSeam = ForgeCol(ws, "Weld Seam No")
230       cVisual = ForgeCol(ws, "Visual")
240       lastCol = ForgeLastCol(ws, 1)
250       lastRow = 1
260       For c = 1 To lastCol
270           n = ForgeLastRow(ws, c)
280           If (n > lastRow) Then lastRow = n
          Next c
290       flagged = 0
300       For r = 2 To lastRow
310           If ForgeIsEmpty(ws.Cells(r, cSeam).Value) Then
320               ForgeNoFill ForgeRowRange(ws, r, 1, lastCol)
              Else
340               If ForgeSame(ws.Cells(r, cVisual).Value, "Accepted") Then
350                   ForgeNoFill ForgeRowRange(ws, r, 1, lastCol)
                  Else
370                   ForgeRowRange(ws, r, 1, lastCol).Interior.Color = RGB(255, 0, 0)
380                   flagged = (flagged + 1)
                  End If
              End If
          Next r
390       HighlightRejectedWelds = flagged
391       GoTo CleanExit
CleanExit:
          ForgeRestore forgeScreen, forgeCalc, forgeEvents
          Exit Function
ErrHandler:
          ForgeLog "HighlightRejectedWelds", Err.Number, Err.Description, Erl
          HighlightRejectedWelds = -2
          Resume CleanExit
End Function
```

### task_12.vcl: RouteJobPacks

```vcl
VCL 0.3
TASK
# ASSUME: Tracker headers are in row 1 and include "Job ID", "Report File" and "Status"; column order does not matter
# ASSUME: $dump is the folder the test reports arrive in, and $jobs holds one folder per job; both must exist (sandbox folders only until March 2027)
# ASSUME: each report is copied into its job's folder, never moved: the file in $dump always stays, and nothing is ever overwritten
# ASSUME: a row with a blank Job ID is skipped and its Status is left as it is
# ASSUME: a Job ID or Report File that is not a safe file name gets Status "Bad name", and nothing is made or copied for that row
# ASSUME: Status gets the file op's status word (Copied, Already there, Conflict, Locked, Missing, Blocked by file, ...)
# ASSUME: the result counts the rows whose report is now in its job's folder (Copied or Already there), so a re-run gives the same result
PROC     RouteJobPacks
KIND     Function
MODULE   modRouter
ARGS     tracker As Worksheet, dump As String, jobs As String
RET      Long
VAR      cJob As Long
VAR      cFile As Long
VAR      cStatus As Long
VAR      status As String
VAR      routed As Long
PRE      COL($tracker, "Job ID") > 0; COL($tracker, "Report File") > 0; COL($tracker, "Status") > 0; FOLDER_EXISTS($dump); FOLDER_EXISTS($jobs)
MODIFIES $tracker["Status"]
MODIFIES $jobs files
OP       LET(cJob, COL($tracker, "Job ID"))
OP       LET(cFile, COL($tracker, "Report File"))
OP       LET(cStatus, COL($tracker, "Status"))
OP       LOOP_ROWS dir=down from=2 to=LASTROW($tracker, cJob) var=r
OP         SKIP_IF IS_EMPTY(CELL($tracker, r, cJob))
OP         IF SAFE_NAME(CELL($tracker, r, cJob)) = "" OR SAFE_NAME(CELL($tracker, r, cFile)) = ""
OP           SET_VALUE(CELL($tracker, r, cStatus), "Bad name")
OP         ELSE
OP           MAKE_FOLDER(PATH_JOIN($jobs, SAFE_NAME(CELL($tracker, r, cJob))), into=status)
OP           IF status = "Created" OR status = "Exists"
OP             COPY_FILE(PATH_JOIN($dump, SAFE_NAME(CELL($tracker, r, cFile))), PATH_JOIN($jobs, SAFE_NAME(CELL($tracker, r, cJob)), SAFE_NAME(CELL($tracker, r, cFile))), into=status)
OP           SET_VALUE(CELL($tracker, r, cStatus), status)
OP           IF status = "Copied" OR status = "Already there" THEN LET(routed, routed + 1)
OP       RETURN(routed)
PERF     screen_off
ERR      standard
FIXTURE  jobpacks_01.xlsx sheet=Tracker cols=A:Job ID,B:Report File,C:Status rows=10 data=A:values("J-101"x2,"J-102"x1,"J-103"x1,"..\x"x1,"J-104"x1,""x1,"J-105"x1,"J-106"x1,"J-107"x1)+boundary("J-101","J-102","J-103","..\x","J-104","","J-105","J-101","J-106","J-107");B:values("r1.pdf"x2,"r2.pdf"x1,"r3.pdf"x1,"r4.pdf"x2,"r5.pdf"x1,"r9.pdf"x1,"CON.pdf"x1,"r6.pdf"x1)+boundary("r1.pdf","r2.pdf","r3.pdf","r4.pdf","r5.pdf","r1.pdf","r9.pdf","r4.pdf","CON.pdf","r6.pdf");C:values("old"x10)
FIXTURE  jobpacks_01.xlsx sheet=Notes cols=A:Note rows=3 data=A:text(10)
FIXTURE  jobpacks_01.xlsx folder=Dump files=r1.pdf:120,r2.pdf:80,r3.pdf,r4.pdf:64,r5.pdf,r6.pdf:70 locked=r3.pdf
FIXTURE  jobpacks_01.xlsx folder=Jobs files=J-102\r2.pdf:99,J-104:5,J-107\r6.pdf:70
TEST     fixture=jobpacks_01.xlsx call=RouteJobPacks(Tracker, Dump, Jobs) assert=RESULT = 3 AND ERROR_COUNT = 0 AND COUNTIF(Tracker![Status], "Copied") = 2 AND COUNTIF(Tracker![Status], "Already there") = 1 AND COUNTIF(Tracker![Status], "Conflict") = 1 AND COUNTIF(Tracker![Status], "Locked") = 1 AND COUNTIF(Tracker![Status], "Missing") = 1 AND COUNTIF(Tracker![Status], "Blocked by file") = 1 AND COUNTIF(Tracker![Status], "Bad name") = 2 AND COUNTIF(Tracker![Status], "old") = 1 AND FILE_EXISTS("Jobs\J-101\r1.pdf") AND FILE_EXISTS("Jobs\J-101\r4.pdf") AND FILE_COUNT("Jobs") = PRE_FILE_COUNT("Jobs") + 2 AND FILE_COUNT("Dump") = PRE_FILE_COUNT("Dump")
TEST     fixture=jobpacks_01.xlsx call=RouteJobPacks(Tracker, Dump, Jobs) runs=2 assert=RESULT = 3 AND ERROR_COUNT = 0 AND COUNTIF(Tracker![Status], "Already there") = 3 AND COUNTIF(Tracker![Status], "Copied") = 0 AND COUNTIF(Tracker![Status], "Locked") = 1 AND COUNTIF(Tracker![Status], "Missing") = 1 AND FILE_COUNT("Jobs") = PRE_FILE_COUNT("Jobs") + 2
TEST     fixture=jobpacks_01.xlsx call=RouteJobPacks(Tracker, Dump, "X:\ATHENA_NO_SUCH_FOLDER") assert=RESULT = -1 AND ERROR_COUNT = 1 AND COUNTIF(Tracker![Status], "old") = 10 AND FILE_COUNT("Jobs") = PRE_FILE_COUNT("Jobs")
TEST     fixture=jobpacks_01.xlsx call=RouteJobPacks(Notes, Dump, Jobs) assert=RESULT = -1 AND ERROR_COUNT = 1 AND FILE_COUNT("Jobs") = PRE_FILE_COUNT("Jobs") AND FILE_COUNT("Dump") = PRE_FILE_COUNT("Dump")
```

```vba
'@VCL PROC=RouteJobPacks  source: task_12.vcl
Public Function RouteJobPacks(ByVal tracker As Worksheet, ByVal dump As String, ByVal jobs As String) As Long
          Dim cJob As Long
          Dim cFile As Long
          Dim cStatus As Long
          Dim status As String
          Dim routed As Long
          Dim r As Long
          Dim forgeScreen As Boolean
          Dim forgeCalc As Long
          Dim forgeEvents As Boolean
          forgeScreen = Application.ScreenUpdating
          forgeCalc = Application.Calculation
          forgeEvents = Application.EnableEvents
          On Error GoTo ErrHandler
200       If Not (ForgeCol(tracker, "Job ID") > 0) Then ForgeLog "RouteJobPacks", 0, "PRE failed: (COL($tracker,""Job ID"")>0)", 200: RouteJobPacks = -1: GoTo CleanExit
201       If Not (ForgeCol(tracker, "Report File") > 0) Then ForgeLog "RouteJobPacks", 0, "PRE failed: (COL($tracker,""Report File"")>0)", 200: RouteJobPacks = -1: GoTo CleanExit
202       If Not (ForgeCol(tracker, "Status") > 0) Then ForgeLog "RouteJobPacks", 0, "PRE failed: (COL($tracker,""Status"")>0)", 200: RouteJobPacks = -1: GoTo CleanExit
203       If Not ForgeFolderExists(dump) Then ForgeLog "RouteJobPacks", 0, "PRE failed: FOLDER_EXISTS($dump)", 200: RouteJobPacks = -1: GoTo CleanExit
204       If Not ForgeFolderExists(jobs) Then ForgeLog "RouteJobPacks", 0, "PRE failed: FOLDER_EXISTS($jobs)", 200: RouteJobPacks = -1: GoTo CleanExit
          Application.ScreenUpdating = False
230       cJob = ForgeCol(tracker, "Job ID")
240       cFile = ForgeCol(tracker, "Report File")
250       cStatus = ForgeCol(tracker, "Status")
260       For r = 2 To ForgeLastRow(tracker, cJob)
270           If ForgeIsEmpty(tracker.Cells(r, cJob).Value) Then GoTo Next_26
280           If ((ForgeSafeName(tracker.Cells(r, cJob).Value) = "") Or (ForgeSafeName(tracker.Cells(r, cFile).Value) = "")) Then
290               ForgeSetValue tracker.Cells(r, cStatus), "Bad name"
              Else
310               status = ForgeMakeFolder(jobs, ForgePathJoin(jobs, Array(ForgeSafeName(tracker.Cells(r, cJob).Value))))
320               If ((status = "Created") Or (status = "Exists")) Then
330                   status = ForgeCopyFile(dump, ForgePathJoin(dump, Array(ForgeSafeName(tracker.Cells(r, cFile).Value))), jobs, ForgePathJoin(jobs, Array(ForgeSafeName(tracker.Cells(r, cJob).Value), ForgeSafeName(tracker.Cells(r, cFile).Value))))
                  End If
340               ForgeSetValue tracker.Cells(r, cStatus), status
350               If ((status = "Copied") Or (status = "Already there")) Then routed = (routed + 1)
              End If
Next_26:
          Next r
360       RouteJobPacks = routed
361       GoTo CleanExit
CleanExit:
          ForgeRestore forgeScreen, forgeCalc, forgeEvents
          Exit Function
ErrHandler:
          ForgeLog "RouteJobPacks", Err.Number, Err.Description, Erl
          RouteJobPacks = -2
          Resume CleanExit
End Function
```

## Appendix D: DECISIONS.md, in full

### VBA Forge decisions

One line per decision: what was decided, why, and where it is enforced. Boss can overturn any
of them. Ids: **G** grammar, **S** semantics, **T** types (from `docs/vcl-m2-findings.md`),
**E** language rules, **F** fixtures, **D** decisions Claude made on its own under the rule "pick the more
conservative option, record it here, and carry on".

#### Language (VCL 0.1 revision 4, 16 Oct 2026)

These clarify revision 3; they don't change any valid spec except task_06 (T2). spec.md and the
Orchestrator prompt state them in the reference text.

| Id | Decision | Why | Enforced by |
| --- | --- | --- | --- |
| G2 | Option names are reserved words: dir, from, to, var, in, mode, into, key, order, header, what, fill, numfmt, bold, width, style, cols, col, crit, readonly, format, save, after, name, match. Only these make `name=value` options (no space before `=`); any other `name=value` is a comparison. They can't be argument, variable or loop variable names. | `DICT_ADD(d, k, v, mode=sum)` and `SET_VALUE(c, got = 0)` look alike; reserved keys make the grammar unambiguous (it builds as LALR). | `vcl/grammar.lark` (OPTKEY), validator (reserved names, option splitting) |
| G6 | A quote inside text is written as two quotes, as in VBA: `"Say ""hi"""`. | Revision 3 never said how. | grammar (STRING), `compiler/parser.py` tokenizer and `values(...)` |
| G7 | Operator precedence matches VBA, tightest first: `-` (negation), `* /`, `+ -`, `&`, comparisons, NOT, AND, OR. Comparisons don't chain. | `a < b < c` would make VBA compare a Boolean with c, silently. | grammar |
| S1 | IS_EMPTY: empty cell, empty text, or text made only of spaces, non-breaking spaces (character 160), tabs or line breaks. An error cell is not empty. | Copy-pasted "blank" cells often hold character 160. | `vcl/semantics.py`, ForgeLib `ForgeIsEmpty` |
| S2 | TRIM removes spaces, non-breaking spaces, tabs and line breaks at both ends; inner spaces stay. | VBA's Trim removes only ordinary spaces. | semantics, `ForgeTrim` |
| S3 | IS_NUMBER: numbers, and text that is a plain number after TRIM (optional sign, digits, optional `.` and digits). False for blanks, TRUE/FALSE, dates, errors, "1,250", "1e3", "25%", "(25)". | Regional settings decide what "1,250" means. | semantics, `ForgeIsNumber` |
| S4 | IS_DATE is true only for real date values; text that looks like a date is false. | "03/04/2026" could be March or April. | semantics, `ForgeIsDate` |
| S5 | IS_ERROR (true for #N/A, #DIV/0!, ...) is decided, and arrives with VCL 0.2. In 0.1 an error is not empty, not a number and not a date, so most specs already treat it as invalid. | Reports need to detect error cells. | semantics (`is_error`), VCL 0.2 |
| S6 | Every value becomes text the same way on every PC: empty is "", whole numbers without ".0", "." as the decimal point, dates as yyyy-mm-dd, TRUE/FALSE, errors as their Excel text (#N/A). | VBA's CStr on a date follows regional settings, and Trim on a #N/A cell crashes. | semantics, `ForgeText` |
| S7 | `=` and `<>` with text on either side compare the canonical text exactly (case and spaces count), so a cell holding 25 equals "25". | In VBA `cell = "25"` is False when the cell holds the number 25. | semantics, `ForgeEq` |
| S8 | LEFT and RIGHT: a count below 0 counts as 0; a count beyond the length gives the whole text. | VBA raises an error for a negative count. | semantics, `ForgeLeft`, `ForgeRight` |
| S9 | COL matches a header by its canonical text with line breaks and other whitespace turned into single spaces, ends trimmed, case ignored; the first match wins; 0 if none. | Headers typed with Alt+Enter or double spaces must still match. | semantics, `ForgeCol` |
| S10 | Dictionary keys compare as canonical text, ignoring case: 1001 and "1001" are one key. | VBA's Dictionary treats 1001 and "1001" as different keys. | semantics, `ForgeDictAdd` and friends |
| S11 | LASTROW and LASTCOL work like End(xlUp) and End(xlToLeft): the last cell holding any value, spaces-only text included; an empty column gives 1. | Matches what the generated VBA does. | semantics, `ForgeLastRow`, `ForgeLastCol` |
| T2 | Guard a calculation or date comparison with the check itself (`IF IS_DATE(x)`), never with a flag set earlier (`IF NOT bad`). task_06 was rewritten this way; the rewrite was proved equivalent over all 20 input combinations. | No checker can follow a flag. | rule 15, FINAL CHECK, type checker |
| E1 | `EXIT_IF <condition>` leaves the procedure when the condition is true. A Function then returns its RET type's default (0, "" or FALSE), as VBA does; to return something else write `IF <condition> THEN RETURN(<value>)`. VCL 0.2 adds EXIT_LOOP_IF to leave only a loop. | Revision 3 never defined EXIT_IF. | interpreter, compiler (`GoTo CleanExit`) |

#### Language (VCL 0.1 revision 5, 17 Oct 2026)

Fixture syntax from the mutation evidence (`docs/vcl-mvp-plan.md`). A FIXTURE line without the
new parts builds exactly the same data as before. spec.md and the Orchestrator prompt state
them in the reference text; spec.md has the exact algorithm.

| Id | Decision | Why | Enforced by |
| --- | --- | --- | --- |
| F1 | `stale=<n>` after `rows=<n>`: on a rows=0 sheet, n rows of the text "stale" with a red fill; on a sheet with data, a red fill on n data rows picked by their own PRNG ("<file>\|<sheet>\|stale"), values unchanged. stale may not exceed rows when rows > 0. | Without leftovers, a macro that forgets to clear its output sheet or old fills passes every TEST. | grammar (`stale_opt`), `vcl_fixtures.py`, validator |
| F2 | `+boundary(v1,...)` puts exactly these values in the first data rows. For `values()` the values are moved up, so the counts in the rule stay true; `""` is a blank cell; values must fit the rule (text, numbers, yyyy-mm-dd dates, whole days for reldates). No PRNG draws. | Random data almost never sits exactly on a `<` or `<=` edge, or puts the interesting row in row 2 where `from=2` vs `from=3` shows. | grammar, `vcl_fixtures.py`, validator (`check_modifiers`) |
| F3 | `+dupes(<n>)` gives n non-blank rows below the boundary rows the value of another such row, with its own PRNG ("<file>\|<sheet>\|<col>\|dupes"). | `mode=keep` and `mode=overwrite` only differ when a key repeats. | grammar, `vcl_fixtures.py`, validator |
| F4 | `reldates(lo, hi)`: TODAY + lo to TODAY + hi days. The generator keeps the offset; the interpreter resolves it with the run's TODAY and the fixture-builder VBA writes `Date + n`. | Fixed dates drift past TODAY, so a TEST that is exact today fails next month. With offsets, every result is the same on any day. | `vcl_fixtures.py` (`RelDate`), interpreter, `vba_literal` |
| F5 | Modifiers go in the order +boundary, +blank, +dupes, each at most once. +blank and +dupes only touch rows below the boundary rows. | One order means one algorithm, and the boundary rows stay exactly as written. | validator |
| E2 | Rule 19: a FIXTURE should be able to catch a wrong macro. The validator warns (not errors) when a sheet the macro rebuilds or whose fills it owns has no stale rows in a TEST that gets past PRE, a spec with TODAY has no reldates, a spec with DICT_ADD never repeats a key, or a spec with `<`, `<=`, `>` or `>=` has no +boundary. | Warnings, so every revision 4 spec stays valid; the 10 specs now have none. | validator (`check_fixtures_can_catch_mistakes`) |

#### Language (VCL 0.2 value functions, PR A, 17 Oct 2026)

The first of the four VCL 0.2 PRs (`docs/vep-0.2-core.md`). spec.md lists them in its
"VCL 0.2 additions" section, outside the text it shares with the Orchestrator prompt, until the
migration PR.

| Id | Decision | Why | Enforced by |
| --- | --- | --- | --- |
| E3 | The first line may be `VCL 0.1` or `VCL 0.2`. The VCL 0.2 additions are errors under `VCL 0.1`. Every TASK inside a BUILD repeats the BUILD's own version line. | One spec, one language version; a 0.1 spec never silently uses 0.2. | `parser.py`, `vcl_parse.py`, validator |
| S12 | SAME(a, b): TRIM(a) and TRIM(b), as canonical text, are equal ignoring case, letter by letter (as LOWER). Never compared as numbers: SAME(25, "25.0") is FALSE. | Replaces `UPPER(TRIM(x)) = "READY"`, the most repeated pattern in the 10 specs. | semantics (`same`), `ForgeSame` |
| S13 | CLEAN_TEXT: characters below code 32 (other than tabs and line breaks) are removed, every run of spaces, non-breaking spaces, tabs and line breaks becomes one space, and the ends are trimmed. Case is kept. | Typed and pasted text needs the same tidy-up as COL's header match (S9). | semantics (`clean_text`), `ForgeCleanText` |
| S14 | PARSE_DATE(x, "<format>") with one of five formats: a real date passes through without its time; text is TRIMmed and must match exactly (day and month 1 or 2 digits, year 4 digits from 1900, the date must exist); anything else gives empty. | `CDate` and `DateValue` read "03/04/2026" by the PC's regional settings; a stated format never guesses. | semantics (`parse_date`), validator (format list), `ForgeParseDate` (DateSerial only) |
| S15 | IIF(cond, a, b) gives a or b; both are always evaluated, as VBA's IIf. | Matches the generated VBA exactly. | semantics (`iif`), interpreter, `ForgeIif` |
| S16 | MOD(a, b) = a - b * INT(a / b), as Excel's MOD: sign of b, decimals kept; b = 0 is a run-time error. | VBA's `Mod` rounds both sides (banker's rounding) and gives the sign of a. | semantics (`mod`), `ForgeMod` |
| T3 | IIF's condition never guards its values, so `IIF(IS_NUMBER(x), x * 2, 0)` is rejected. IIF of two values of one type has that type; of two different types it is a raw value that needs a guard. MOD takes numbers only: a raw cell needs IS_NUMBER, and a date is rejected. PARSE_DATE gives a raw value that needs IS_DATE. | Both IIF values run, as both sides of AND / OR do; MOD of a date has no clear meaning. | type checker |

#### Language (VCL 0.2 loop and write ops, PR B, 17 Oct 2026)

| Id | Decision | Why | Enforced by |
| --- | --- | --- | --- |
| E4 | `SKIP_IF <condition>` goes on with the next pass and `EXIT_LOOP_IF <condition>` leaves the loop, both for the innermost LOOP_ROWS, LOOP_COLS or FOR_EACH, and only inside one. They are structural ops, so they can't follow `IF ... THEN` and can't have nested steps. VBA: `If <cond> Then GoTo Next_<loop line>` with that label just before the loop's `Next`, and `If <cond> Then Exit For`. Past either line the type checker knows the condition is FALSE for the rest of the block. | Removes the "whole body inside IF NOT IS_EMPTY" nesting; VBA has no Continue, and every VCL loop is a `For` or `For Each`. | grammar, validator, type checker, interpreter, compiler |
| E5 | `WRITE_ROW(<ws>, <row>, v1, v2, ..., col=<n>)` writes the values to columns n, n+1, ... (n = 1 by default), each as SET_VALUE writes it. It needs at least one value; the values are scalars. Row 1 text values count as written headers for TEST `[Header]` ranges. | Replaces runs of SET_VALUE on one row (task_04's header: 5 lines to 1). | validator, type checker, interpreter, `ForgeWriteRow` |
| S17 | SET_VALUE, WRITE_ROW and COPY_ROW store text as exactly that text. Text Excel could convert (a digit or a character above code 127, a first character of = + - @ ' or #, or TRUE / FALSE after TRIM) is written with a hidden ' prefix; "" empties the cell. The fixture builder uses the same rule. | A plain `.Value = "1001"` stores the number 1001 in Excel while the interpreter keeps the text, so the two could disagree. | semantics (`needs_text_guard`), `ForgeSetValue`, `vcl_fixtures.py` |

#### Language (VCL 0.2 MODIFIES and UNCHANGED, PR C, 17 Oct 2026)

| Id | Decision | Why | Enforced by |
| --- | --- | --- | --- |
| E6 | `MODIFIES $<arg>` (the whole sheet), `MODIFIES $<arg>["<header>", ...]` (values in those columns, row 2 down) or `MODIFIES $<arg> fills`: a TASK key after PRE, one line per sheet or kind. The argument must be a Worksheet. A whole-sheet line can't be combined with others for that argument; each other kind appears at most once. Every write op must go through a `$sheet` argument whose lines allow that kind of change (values, fills, or formats and rows, which need the whole sheet). A declared sheet that nothing writes is a warning. | Each spec says what it may change, so a macro that touches anything else is caught before it runs. | grammar (`modifies_value`), validator (`check_modifies`, `check_writes_are_declared`) |
| E7 | UNCHANGED: for every TEST of a spec with MODIFIES, the interpreter compares the workbook before the first run with the workbook after the last run. Outside what MODIFIES allows, values (with their kind: a number turned into text is a change), fills and number formats must be identical; the header row is always compared; when every run stopped at PRE, nothing may change. Each difference fails the TEST with `UNCHANGED: <Sheet>!<cell> was <old>, now <new>` (at most 5 listed, then a count). | Stronger than the hand-written collateral TESTs, which only count cells; those stay in the specs. | interpreter (`unchanged_problems`), `vclc test` prints the lines |

#### Language (VCL 0.3 router Phase 1a, 18 Oct 2026)

The first VCL 0.3 PR (`docs/vep-0.3-file-ops.md`, the Job-Pack Router). spec.md lists the
additions in its "VCL 0.3 additions" section, outside the text it shares with the Orchestrator
prompt, until router Phase 4.

| Id | Decision | Why | Enforced by |
| --- | --- | --- | --- |
| E8 | The first line may be `VCL 0.1`, `VCL 0.2` or `VCL 0.3`. The VCL 0.3 additions are errors under 0.1 and 0.2, with "X is VCL 0.3: start the spec with 'VCL 0.3' to use it". Everything 0.2 allows, 0.3 allows too (MODIFIES, the automatic UNCHANGED check, SKIP_IF ...): every committed spec, with its first line changed to 0.3, gives the same problems and the same TEST results. The shared reference text and the prompt move to 0.3 in one step, at router Phase 4. | Same rule as E3: one spec, one language version, so a 0.2 spec never silently uses file ops. One switch means Boss updates the Orchestrator Project once. | `parser.py`, `vcl_parse.py`, validator (`at_least`), interpreter, `tests/test_vcl03.py` |
| S18 | SAFE_NAME(x) is CLEAN_TEXT(x), or "" when that is not safe as one file or folder name: empty, over 100 characters, any of `\ / : * ? " < > \|`, `.` or `..`, a trailing dot, or a reserved device name (CON, PRN, AUX, NUL, COM1 to COM9, LPT1 to LPT9) in any case and with any extension (`con.txt`, `COM1 .pdf`). CONSOLE and COM10 are fine. Control characters are already gone (CLEAN_TEXT); text above code 127 is kept. | CLEAN_TEXT is not path-safe: a typed Job ID like `..\..\Windows`, `A/B`, `CON`, `J-1.` or `J*1` would leave the folder, fail in FSO, or act as a wildcard. 100 characters leaves room under Windows' 259-character path limit. | semantics (`safe_name`), conformance cases; `ForgeSafeName` from router Phase 3 |
| S19 | PATH_JOIN(root, part, ...) is the root without its trailing backslashes, then each part, joined by single backslashes. It gives "" when the root is empty or any part is empty or not exactly its own SAFE_NAME. A UNC root (`\\server\share`) works the same; there is no drive-letter rule. | The only way to build a path, so the type checker can see every part. "" instead of a run-time error, so one bad tracker row becomes a status (`Bad name`, router Phase 2), not a stopped run. | semantics (`path_join`), conformance cases; `ForgePathJoin` from router Phase 3 |
| T4 | Two text types, Name (a SAFE_NAME result) and Path. A path is a String `$argument` (the root) or `PATH_JOIN(...)`. PATH_JOIN's first argument must be a String `$argument`; every later part must be `SAFE_NAME(...)` or a quoted literal that is its own safe name, written in place (a variable, a cell or any other function is rejected). FOLDER_EXISTS takes only a path. Names and paths are text everywhere text is read (comparisons, `&`, LEN, TRIM, COL, FILE_NAME, a String VAR), but never numbers. | A check on the shape of each call can't be fooled by the flow of a spec: a variable that held a safe name could be given something else later, so variables are never trusted as parts. | type checker (`check_path_call`) |

#### Language (VCL 0.3 router Phase 1b, 18 Oct 2026)

| Id | Decision | Why | Enforced by |
| --- | --- | --- | --- |
| E9 | `MAKE_FOLDER(<path>, into=<status>)` and `COPY_FILE(<from>, <to>, into=<status>)`, VCL 0.3 only. Every path is `PATH_JOIN($root, ...)` (T4), never a bare root: the root must already exist. `into=` is required and names a String VAR, which gets a status text instead of a run-time error. Every root a file op uses (either side of a copy) must be checked with `FOLDER_EXISTS($root)` in PRE; that is an error, as an unchecked header is (rule 14). A FOLDER_EXISTS($root) PRE condition keeps PRE evaluable, so a TEST whose root is not one of its fixture's folders fails PRE and must expect RESULT = -1. | FSO raises errors for ordinary cases (a locked, missing or existing file); under the standard handler one of them would stop the whole run halfway. A missing root is a wrong argument, so it belongs in PRE. | validator (`check_file_ops`, `check_pre`), type checker |
| E10 | `MODIFIES $<root> files`: folders and files may be added below that String argument, and nothing else on disk may change (checked from router Phase 2). It is the only MODIFIES form for a String argument, and `files` is only for one. MAKE_FOLDER's folder and COPY_FILE's `<to>` must be below a declared root; COPY_FILE's `<from>` may be below any String argument. A declared root that no op adds to is a warning. | Each spec says where it may write on disk, as MODIFIES does for sheets. | grammar (`FILES_WORD`), validator (`check_modifies`, `check_file_ops`), interpreter (`modifies_of`) |
| F6 | Folder FIXTUREs: `FIXTURE <file>.xlsx folder=<Name> [files=<path>[:<bytes>],...] [locked=<path>,...]`, VCL 0.3 only. They share the fixture file name with its sheet lines, so one TEST `fixture=` gets both. `<Name>` is one word, unique in the file and not a sheet name there; TESTs pass it bare for a String argument. `files=` paths are below the folder with `\` between folders; each part is letters, digits, `_ . -` and must be its own SAFE_NAME; no file twice (ignoring case), and no file with something below it. `locked=` files must be in `files=`. A folder exists when a file is below it. Rule 19: a spec that copies files gets a warning when no FIXTURE folder has a `locked=` file. | Synthetic folders only (CLAUDE.md), built the same way every time; locked and conflicting files are the cases a router most often gets wrong. | grammar (`folder_fixture`), `parser.py`, validator (`check_folders`, `check_folders_can_catch_mistakes`) |

#### Language (VCL 0.3 router Phase 2, 18 Oct 2026)

| Id | Decision | Why | Enforced by |
| --- | --- | --- | --- |
| E11 | The file op statuses, checked in this order. MAKE_FOLDER: `Bad name` (path "" or with `*` `?`), `Too long` (over 247 characters), `Exists`, `Blocked by file` (a file at the path or at any folder on the way; then nothing is made), `No folder` (the root is missing), `Created` (every missing level below the root, never the root). COPY_FILE: `Bad name`, `Too long` (either path over 258 characters), `Missing` (no file at `<from>`), `No folder` (the folder `<to>` goes in is missing), `Already there` (same size), `Conflict` (another size, or a folder), `Locked`, `Copied` (same size; `<from>` stays). Excel only, from router Phase 3: `Check copy` (sizes differ after the copy; never deleted) and `Failed` (any other error, logged). FOLDER_EXISTS is TRUE only for a folder. | One attempt, then a status: no overwrite, no delete, no retry loop (the VEP's critique table). Every check happens before anything is made, so a failed op changes nothing. | interpreter (`make_folder`, `copy_file`), `tests/test_vcl03.py` (one case per status); ForgeLib from router Phase 3 |
| F7 | The mock file system. Each FIXTURE folder sits right below the sandbox root `C:\ATHENA_SANDBOX`, and a TEST passing `Dump` passes `C:\ATHENA_SANDBOX\Dump`; paths compare ignoring case, as on Windows. A file without `:<bytes>` gets 100 + below(900) bytes from the PRNG seeded with `"<file>\|<folder>\|<path>\|size"`. TEST assertions `FILE_EXISTS("<Folder>\<path>")` (a file, not a folder) and `FILE_COUNT("<Folder>[\<path>]")` (files at any depth below it; VCL 0.3), with `PRE_FILE_COUNT`; their paths start with a FIXTURE folder of the TEST and every part is a safe name. The final mock file system is part of each TEST result: the snapshot mutation score and `dist/expected` compare it. UNCHANGED for files (E10): nothing removed or changed, additions only below a root the TEST passed for a `MODIFIES $root files` argument (none when every run stopped at PRE). | Synthetic folders only, in memory: nothing real is read or written. The same seed rule as the sheets, so a fixture is the same on every run. | `vcl_fixtures.py` (`MockFS`, `build_folders`), interpreter (`Asserter`, `file_unchanged_problems`), validator (assertion paths), `vcl_mutate.py`, `vclc.py` |

#### Language (VCL 0.4, item 2 switch, 20 Oct 2026)

Item 2 (`docs/vep-0.4-rev3-rest.md`) recorded its meanings as S20 to S25 inside D37 to D45. The
switch moves spec.md and the Orchestrator prompt to 0.4 in one step (D46).

| Id | Decision | Why | Enforced by |
| --- | --- | --- | --- |
| E12 | The first line may be `VCL 0.1` to `VCL 0.4`. The VCL 0.4 additions (a list in DEDUPE `cols=[...]`, SHEET_EXISTS, `MODIFIES $<book> sheets` and with it ADD_SHEET and COPY_SHEET, LIST_FILES, READ_TEXT, WRITE_TEXT, the VISIBLE_COUNT, FORMULA and FILE_TEXT assertions, and text files in folder FIXTUREs) are errors under 0.1 to 0.3, with "X is VCL 0.4: start the spec with 'VCL 0.4' to use it". Everything 0.3 allows, 0.4 allows too, with one exception: DEDUPE's old `cols=1,2`, which 0.4 refuses as ambiguous (G3) and writes `cols=[1, 2]`, with the same meaning (D38); no committed spec uses DEDUPE. Every committed spec and Examples 1 and 3, with their first line changed to 0.4, give the same problems and the same TEST results. | Same rule as E3 and E8: one spec, one language version, so a 0.3 spec never silently uses the new ops. One switch means Boss updates the Orchestrator Project once. | `parser.py`, `vcl_parse.py`, validator (`at_least`), `tests/test_vcl04.py` (VersionSwitch) |

#### Language (VCL 0.5 Phase 1: CALL and BUILD, 21 Oct 2026)

The first VCL 0.5 PR (`docs/vep-0.5-build.md`, D49). spec.md and the prompt move to 0.5 in one step
after the last phase, so Boss updates the Orchestrator once.

| Id | Decision | Why | Enforced by |
| --- | --- | --- | --- |
| E13 | The first line may be `VCL 0.1` to `VCL 0.5`. The 0.5 additions (CALL `into=` and the BUILD rules of E14) are errors under 0.1 to 0.4, or don't apply there. Every committed spec and Examples 1 and 3, with the first line changed to 0.5, give the same problems and the same TEST results. | Same rule as E3, E8 and E12: one spec, one language version. | `parser.py`, `vcl_parse.py`, validator (`at_least`), `tests/test_vcl05.py` |
| E14 | In a VCL 0.5 BUILD: `CALL(<module>.<Proc>, <args>, into=<VAR>)` runs a procedure of the same BUILD, and `into=` keeps a Function's result in a VAR of its RET type (a Sub gives none). Each value fits its SIG parameter, as LET would (a raw cell is guarded first). A Worksheet, Workbook or Range parameter, and any parameter the callee changes, is passed as the caller's own `$argument` of that type. A caller declares, on what it passes, every change the callee's MODIFIES lines allow (the whole sheet covers columns and fills; columns by name; fills, files and sheets as they are). Every TASK that writes declares MODIFIES. Procedure names are unique in the BUILD; the CALL graph has no cycle; every FLOW arrow is a CALL and every CALL is in a FLOW line. `modMain.Run()` takes nothing and gives nothing, only CALLs modMain.RunHeadless (passing sheets as `SHEET(THIS_BOOK, "<real name>")`, a workbook as THIS_BOOK), LETs, IFs and MSGs. FORM and TARGET xlam are errors (D49). In a 0.5 TASK spec, CALL is an error. | RunHeadless's MODIFIES lines then cover the whole tool, so a BUILD TEST gets the same UNCHANGED check as a TASK TEST, and nothing in the tool goes untested. | validator (`check_build_05`), type checker (CALL), `tests/test_vcl05.py` |
| E15 | The first line may be `VCL 0.1` to `VCL 0.6`. `GOAL <one plain-English sentence>` is a key before PROC in a TASK and before NAME in a BUILD, and every TASK inside a BUILD has its own. From `VCL 0.6` it is required; in `VCL 0.5` and before it is an error ("GOAL is VCL 0.6"). One line, 10 to 200 characters, printable ASCII, not starting with `#`; a warning when it only repeats the PROC or NAME. A spec of 0.1 to 0.5 that gets a GOAL line and the 0.6 line gives the same problems, the same TEST results and the same VBA (with each line label moved by the new line). | Every spec then carries its own English to VCL pair (docs/ai-plan.md), and every older spec stays valid (as E8, E12, E13). | `parser.py`, `vcl_parse.py`, validator (`check_goal`), `vcl_goal.py`, `tests/test_vcl06.py` |
| E16 | The first line may be `VCL 0.1` to `VCL 0.7`. `FIXTURE <file> template=<name>` (VCL 0.7) builds the practice workbook from `data/templates/<name>.xlsx`: every sheet in the template's order and with its names, each cell's value, each formula as its text with its saved value, number formats, solid fills and merged ranges; one template line per file and no `sheet=` lines beside it (V333 to V335); the reader refuses shared and array formulas, links to another workbook, error values and what isn't an .xlsx. Under `VCL 0.6` and before, a template FIXTURE is an error. Reading a template's formula cell stops a TEST (R009) as for SET_FORMULA's. Every 0.6 spec gives the same problems and TEST results with its first line changed to 0.7. | Same rule as E3, E8, E12, E13 and E15: one spec, one language version; a template gives the TESTs the real layout without the real file (D105). | `parser.py`, `vcl_parse.py`, validator, `vcl_template.py`, `vcl_fixtures.py` (the interpreter, `forge_fixtures.bas`), `vba_check.py`; `tests/test_template_fixture.py` |

#### Decisions Claude made on its own

| Id | Date | Decision | Why it is the conservative choice |
| --- | --- | --- | --- |
| D1 | 16 Oct 2026 | The one fixture generator (`compiler/vcl_fixtures.py`) uses the pilot's SplitMix64 algorithm from `harness/fixtures.py` (PR #4), not the MVP's Python `random` module. It builds bit-for-bit the same data as the pilot. | The algorithm is written down in full (spec.md), so the data never depends on a Python version, and the pilot's expected results stay valid if PR #4 is revived. All specs still pass their TESTs on this data. |
| D2 | 16 Oct 2026 | The batch builder is `vclc build`: besides `forge_module.bas` it writes `forge_fixtures.bas`, one `ForgeFixture_<file>(wb)` builder per fixture file, from the same generator. | Boss asked for one generator used by the interpreter, the batch builder and the expected results; PR #4's runner is deferred, so nothing in main may depend on it. |
| D3 | 16 Oct 2026 | Only `dist/forge_module.bas` is committed (CI fails if it is out of date). The rest of `dist/` is rebuilt by `vclc build` and git-ignored. | The expected results depend on TODAY (task_06, task_09, task_10), so a committed copy would go stale every day. |
| D4 | 16 Oct 2026 | `compiler/validator.py` keeps its hand-written parser and rules and adds two stages: the grammar and the type checker. `vclc check` runs this validator. | Keeps every existing rule and message; a differential run (see the PR) showed where the checkers disagreed, and each disagreement was fixed or is now reported. |
| D5 | 16 Oct 2026 | Where the parsers disagreed, they were aligned on what spec.md already allows: a UTF-8 byte order mark and blank lines before `VCL 0.1` are fine; `IF ... THEN NOTE "..."` is fine. | Accepts only what the validator already accepted; no valid spec is rejected. |
| D6 | 16 Oct 2026 | Assertions allow `+` and `-` only, not `*` and `/`; `NOT` right after a comparison operator needs brackets. | That is what the grammar and the interpreter support; spec.md never listed more. Stricter is safer. |
| D7 | 16 Oct 2026 | ForgeLib stays in `vba/ForgeLib.bas` (the MVP's place), not in `library/`. The conformance cases stay in `tests/`. | `library/` is for approved code, and ForgeLib has never run in Excel. Fewer moves, fewer surprises. |
| D8 | 16 Oct 2026 | These clarifications are VCL 0.1 revision 4; the version line in specs stays `VCL 0.1`. | No valid spec's syntax changes. |
| D9 | 16 Oct 2026 | PRs #5 and #6 (Phase 1 and Phase 2 plans) stay open and untouched. No M0, M1 or M2-research PRs exist; the M2 research arrived inside the MVP zip. | They are proposals waiting for Boss, and nothing depends on them. |
| D10 | 16 Oct 2026 | A RETURN value is converted to the Function's RET type, as VBA does (a Long rounds half to even). | Matches the generated VBA; no spec's results change. |
| D11 | 16 Oct 2026 | Removed `pyflakes-4.0.3-py2.py3-none-any.whl` from the repo root. | It was committed by accident in 7c8e5fe; nothing uses it. |
| D12 | 17 Oct 2026 | task_01 as the pilot ran it is frozen in `tests/data/task_01_pilot.vcl`. The seed-stability test and the pilot-model test (26 shortages, sums 986 and 661) run on that copy instead of being rewritten for the new task_01. | Keeps both pinned tests exactly as strong as before; changing their numbers would have weakened them. |
| D13 | 17 Oct 2026 | Only the FIXTURE and TEST lines of the 10 specs changed for item 2 of the MVP plan, never an OP line. Where a column had to be told apart from its neighbour, a column was added (task_09 NCR gets `F:Remarks`) or given old values (task_08 Inventory `Balance` and `Remark`). Goal TESTs now assert exact results, worked out by the reference interpreter. | The specs' logic is untouched; only the test data and assertions got stronger. |
| D14 | 17 Oct 2026 | The 15 mutants that still survive are equivalent: they can't change any result. They are `LET(flagged, 0)` or `LET(unknown, 0)` on a Long that starts at 0 (task_02, task_06, task_08); the value or mode of a dictionary only used through KEYS or EXISTS (task_04 `seams` x8, task_08 `known`); the value of `mode=count`, which ignores it (task_03 x2); and task_10's `<` vs `<=` TODAY, which the next line overrides. They still count as survivors in the score. | Excluding them would make the score look better than the evidence; the score is 96.4% with them. |
| D15 | 17 Oct 2026 | The interpreter now moves fills and number formats with their rows on SORT and DELETE_ROW, and the expected results include number formats. | That is what Excel does; with stale fills on data sheets the old behaviour would have hidden real differences. |
| D16 | 17 Oct 2026 | The VCL 0.2 core is designed in `docs/vep-0.2-core.md` before any code, and lands in four PRs (value functions; loop and write ops; MODIFIES with UNCHANGED; migration). The key choices: SAME compares trimmed text ignoring case, never as numbers; PARSE_DATE needs an explicit format and never guesses; IIF evaluates both branches, so it is never a guard; MOD follows Excel, not VBA's `Mod`; MODIFIES is checked statically per sheet and at run time per cell; specs and the prompt stay `VCL 0.1` until the migration PR switches them all at once. | Each choice is the stricter or more predictable option, and nothing reaches the Orchestrator until all of 0.2 is proven on the 10 specs. |
| D17 | 17 Oct 2026 | Choices inside PR A that the VEP left open: SAME compares lower-case text with a binary compare, not VBA's `vbTextCompare` (which follows the PC's locale); PARSE_DATE rejects years before 1900, because Excel can't hold them and VBA's DateSerial reads a year below 100 as 19xx or 20xx; CLEAN_TEXT removes control characters before it joins spaces, so "a " & Chr(7) & " b" gives "a b"; a BUILD's TASK sections must use the BUILD's version line; spec.md's revision number and the Orchestrator prompt stay as they are, because nothing in the shared reference text changed. | Each is the stricter or more predictable option, and the Orchestrator Project needs no update until the migration PR. |
| D18 | 17 Oct 2026 | Choices inside PR B: WRITE_ROW compiles to one `ForgeWriteRow ws, row, col, Array(...)` line, not one assignment per value as the VEP sketched, because a spec line may expand to at most 10 numbered VBA lines; every cell still goes through `ForgeSetValue`. COPY_ROW now copies cell by cell through `ForgeSetValue` too, because assigning a block of values lets Excel convert text the same way. The text guard also covers a leading `#` (Excel turns the text "#N/A" into the error) and any character above code 127. The mutation scorer also deletes SKIP_IF and EXIT_LOOP_IF lines and swaps one for the other. The compiler now drops facts about a FOR_EACH variable at the start of the loop, as it already did for LOOP_ROWS. | Each makes Excel hold exactly what the interpreter computed, or makes the checks stricter. No VCL 0.1 spec's results change, and the mutation score stays 96.4%. |
| D19 | 17 Oct 2026 | Choices inside PR C that the VEP left open: SET_FORMULA, DEDUPE and FILTER also count as write ops (the VEP listed nine; these three change sheets too); the validator also checks the kind of change against the kind of MODIFIES line, so a FORMAT fill needs a `fills` line and SORT or DELETE_ROW need the whole sheet, instead of leaving that to the run-time check; a write through a Range variable or anything but a `$sheet` argument is an error, because MODIFIES can't follow it (all 10 specs write through arguments); the header row of a column-declared sheet is never declared, so it must stay identical. | Each is the stricter choice: problems are reported before any TEST runs, with the MODIFIES line that would allow them. |
| D20 | 17 Oct 2026 | PR D is split in two: D1 (`compiler/vcl_migrate.py` and the 10 specs moved to `VCL 0.2`) and D2 (the shared reference text in spec.md, the Orchestrator prompt and Example 1). The VCL 0.1 specs are frozen in `tests/data/specs_v01`; a test proves that migrating them gives exactly the committed specs with the same RESULTs and final workbooks, and the parser and type-checker tests that need the old shapes read those copies (as D12). The VEP's proof "the mutation score is not lower" was replaced with "the TESTs miss no more mutants than before": WRITE_ROW merges lines, which removes easy-to-catch mutants, so task_04 could never keep its percentage (its 8 missed mutants are the D14 equivalents). Every spec passes it (15 missed before, 15 after). Mutants of the new SKIP_IF lines have no VCL 0.1 counterpart; 22 survive because no FIXTURE has a blank key row for the SKIP_IF to skip. They are reported to Boss, not fixed by editing the specs. With them the overall snapshot score reads 90.9% (was 96.4%). From now on a `VCL 0.2` spec that writes but has no MODIFIES gets a warning, and one that writes nothing gets the UNCHANGED check without MODIFIES lines (it may change nothing). | The survivor count is the measure that matters (bugs the TESTs miss) and is strictly comparable; nothing is hidden, the new findings stay in the score. Keeping every VCL 0.1 spec valid under 0.2 (a warning, not an error) is what spec.md promises. |
| D21 | 17 Oct 2026 | PR D2 moved VCL 0.2 into the reference text that spec.md shares with the Orchestrator prompt: the version lines, the MODIFIES key in TASK FORMAT, SKIP_IF, EXIT_LOOP_IF, WRITE_ROW, the six functions with their SEMANTICS, a MODIFIES section, and hard rule 20 ("declare every sheet the macro changes"). Rule 15 now says to compare typed text with SAME. The prompt's FINAL CHECK gained three lines (MODIFIES, loop-only jumps, SAME and PARSE_DATE). spec.md's "VCL 0.2 additions" section became one changelog. Example 1 was migrated by the tool and keeps its file name. The validator still reads VCL 0.1 specs. | One step for the Orchestrator, after all of 0.2 was proven on the 10 specs (as D16 planned); old specs keep working. |
| D22 | 17 Oct 2026 | Phase 0 of `docs/vep-0.3-file-ops.md`, approved by Boss: the FIXTURE lines of task_01, 02, 04, 05, 06, 08 and 10 get blank cells in each column a SKIP_IF tests (`+blank(n)`; task_08 gets a 9th Inventory row with a blank batch, so no real batch is lost; task_05 puts a blank seam with a Rejected fit-up in row 3 and keeps a real exception in row 2). The TEST lines were set to the interpreter's exact new results; where a skipped row keeps its old fill or remark, the TEST now says so (task_02 `= RESULT + 1`, task_08 `"Old remark") = 1`). The same lines were copied into `tests/data/specs_v01`, so the migration proof still holds for every spec. Two fixture unit tests now pin the blanks. A new rule 19 warning asks for a blank cell in a column a SKIP_IF IS_EMPTY tests; the shared reference text gets that sentence with the VCL 0.3 switch (Phase 4), so the Orchestrator prompt doesn't change twice. | It closes the D20 gap: all 22 SKIP_IF mutants are caught, and the 15 survivors left are exactly the D14 equivalents (370 of 385, 96.1%). Only test data and assertions changed, never an OP line. |
| D23 | 17 Oct 2026 | FORMAT fill names (spec.md lists none, black, white, red, green, blue, yellow, magenta, cyan) now work in the interpreter and the compiler. Each name means the colour of the VBA constant of that name (red = #FF0000 = vbRed), defined once in `vcl/semantics.py` (`FILL_COLORS`). Before, the interpreter stored the word "RED", so `FILL_COUNT(..., #FF0000)` never counted it, and the compiler refused every name but none. Found with Boss's weld-log spec (task_11), which uses `fill=red`. | It is what spec.md already allows; the standard VBA colours are the most predictable meaning, and fill=red and fill=#FF0000 now give the same fill and the same VBA. No existing spec uses a fill name, so no result changes. |
| D24 | 17 Oct 2026 | Boss's weld-log spec (pasted from the Orchestrator) is `specs/task_11.vcl`, unchanged. The Job-Pack Router spec planned as task_11 in `docs/vep-0.3-file-ops.md` becomes `specs/task_12.vcl`. Two unit tests that pin the spec count now say 11. task_11 catches 19 of 24 mutants. 4 survivors are equivalent: `LET(lastRow, 1)` changed to 2 or deleted, and `n > lastRow` changed to `>=` (lastRow is always raised to the lowest data row, 31), and `LET(flagged, 0)` deleted (a Long starts at 0, as D14). 1 is a real but small gap: `LOOP_COLS from=1` changed to 2 survives because in both fixtures every column reaches the last row, so skipping column A never shortens lastRow. Catching it needs a fixture whose last row has a value only in column A; that is a spec change, so it is reported to Boss, not made. | Specs are inputs: the spec is kept exactly as written and its gap is reported. The next free number keeps the repo's naming, which was the plan's reason for task_11. |
| D25 | 18 Oct 2026 | **Original model and context data (Boss's standing rule).** The VBA Forge model (March 2027 on) is designed and trained from zero by us, and everything it learns from or reads is in-house. Banned: any pre-trained model or its weights, fine-tuning someone else's model, scraped or downloaded code, datasets or prompts (GitHub, Stack Overflow, public VBA collections), retrieval over outside sources, pre-packaged context files. Allowed: our own VCL-to-VBA datasets and VBA-Bench; the compiler and ForgeLib; general tools (Python, PyTorch) and standard published building blocks such as transformer layers; Claude as the design and build tool (Orchestrator, Claude Code). In-house means made by this repo's tools, by Boss, or by Claude through our pipeline, and verified by our toolchain. Design: compiler first, own model second; the model handles what the compiler can't (NOTE steps, repairs, later plain English to VCL) and ships only where it beats the compiler on VBA-Bench. This reverses the roadmap's 14 Oct choice ("fine-tune an open-weight base model"; "training from scratch on one GPU cannot reach usable VBA quality"): that is still true for general VBA, which is why the compiler stays the core. Updated: the roadmap .docx (key decisions, principles, model strategy, stack, roadmap Phases 3 and 4, VBA-Bench floor, risks; Appendix A kept as history with a note), CLAUDE.md, README, `docs/vcl-mvp-plan.md`, `docs/kgc-athena-context.md`. The Orchestrator prompt's ROLE line ("A local fine-tuned model compiles your spec") changes with the VCL 0.3 prompt switch (router Phase 4), so Boss updates the Orchestrator Project only once. | Boss's directive, clarified by his answers of 18 Oct 2026: from zero, general libraries allowed, product only. No model work happens before March 2027, so nothing built so far changes. |
| D26 | 18 Oct 2026 | Router Phase 1 is split in two PRs. 1a: the VCL 0.3 line, SAFE_NAME, PATH_JOIN and FOLDER_EXISTS with the path types (T4). 1b: MAKE_FOLDER, COPY_FILE, `MODIFIES $<arg> files` and folder FIXTUREs. The meaning of SAFE_NAME and PATH_JOIN (S18, S19, `vcl/semantics.py`, conformance cases, `docs/vcl-semantics.md`) moved from Phase 2 into 1a, and the interpreter runs them already. FOLDER_EXISTS and the file ops run from Phase 2, with the mock file system. `docs/vep-0.3-file-ops.md` is updated to match. | The type checker needs `safe_name` to check a quoted part, so the rule has one definition, used by the checker and the meaning alike, instead of a copy until Phase 2. Smaller PRs, each verified on its own. |
| D27 | 18 Oct 2026 | Router Phase 1b choices beyond `docs/vep-0.3-file-ops.md`. (1) Adding below a root that has no `MODIFIES $root files` line is always an error, even in a spec with no other MODIFIES lines (sheets only get a warning there). (2) A bare name passed in a TEST for a String argument must be a FIXTURE folder, in every VCL version; before, the validator let it through and the interpreter crashed on it. (3) Folder FIXTURE paths allow only letters, digits, `_ . -` and `\`, with no spaces. (4) Until Phase 2 the interpreter refuses a spec with folder FIXTUREs (`VclError`), and until Phase 3 the fixture-builder VBA refuses one (`ValueError`), instead of skipping the folders. | Writing to disk is the riskiest thing a macro does, so the stricter check. Clear refusals instead of silent gaps: a TEST must never pass because its folders were left out. The small character set keeps fixture lines easy to read and every name valid on Windows. |
| D28 | 18 Oct 2026 | Router Phase 2 choices beyond `docs/vep-0.3-file-ops.md`. (1) A new status, `No folder`, for a missing root (MAKE_FOLDER) or a missing destination folder (COPY_FILE), where the VEP would have said `Failed`. (2) The VEP's "Too long (259 characters or more)" is kept for files (258 is the longest allowed) and tightened for folders to 247, Windows' limit for a new folder. (3) MAKE_FOLDER checks every level for a blocking file before it makes any folder. (4) COPY_FILE onto an existing folder is `Conflict`. (5) A TEST that passes a bare name which is neither a sheet nor a folder of its fixture stops with a VclError. Known gap for Phase 3: in Excel the sandbox sits in `%TEMP%`, a longer root than `C:\ATHENA_SANDBOX`, so a path near the length limit could be `Too long` in Excel and not in the interpreter; Phase 3 must make the sandbox report its root length, and a TEST of `Too long` should use a path far over the limit. | Each status names what the user must fix (`No folder` means "make the folder first"), instead of one vague `Failed`. The tighter folder limit and the check-first rule mean an op never fails halfway. The gap is recorded, not hidden. |
| D29 | 19 Oct 2026 | Router Phase 3 is split in two PRs: 3a, the compiler, ForgeLib's file helpers and the linter's file safety rules; 3b, the sandbox builder (the fixture-builder VBA for folder FIXTUREs). Choices in 3a beyond `docs/vep-0.3-file-ops.md`. (1) The helpers are Functions that return the status, `status = ForgeMakeFolder(root, path)` and `status = ForgeCopyFile(srcRoot, src, dstRoot, dst)`, not Subs with a ByRef status; the compiler takes each root from its path's PATH_JOIN. (2) Each helper runs the interpreter's checks in the same order with the same statuses (E11). Each has its own `On Error GoTo` handler (Excel restores the caller's handler when it returns), not the VEP's `On Error Resume Next`, so no error is skipped silently. Error 70 during the copy is `Locked`; any other error is `Failed`, logged to ForgeLog with the helper's name and the path (spec line 0). (3) FOLDER_EXISTS is TRUE only for a folder written in full (GetAbsolutePathName gives it back unchanged, ignoring case), as in the mock: a relative root, which would depend on Excel's current folder, or one with a trailing `\`, fails PRE. An FSO error there is logged and gives FALSE. (4) The run-time root check (VEP item 3) wants the root written in full and the path below it, both as written and as Windows resolves it; a generated path always passes, so the check only adds `Bad name` for a path built some other way. (5) ForgeLib's limits are Private Consts, and unit tests compare them with `semantics.py` and `vcl_interp.py`, and check that each helper gives exactly the interpreter's statuses plus `Check copy` and `Failed`. (6) The linter now bans, in any letter case, Kill, RmDir, MkDir, ChDir, ChDrive, Shell, GetObject, Declare, the Name statement, writing with Open, the FSO delete, move and text-file methods, the registry functions and SaveAs. CreateObject may make only Scripting.Dictionary (in ForgeNewDict) and Scripting.FileSystemObject (in ForgeFso). CopyFile, CreateFolder and ForgeFso are allowed only in their ForgeLib helpers, and a module-level declaration after a procedure is an error, as in Excel. Known gaps for Phase 5: ForgeLib's file helpers have never run in Excel; and VBA's Len counts a character outside Unicode's Basic Multilingual Plane (an emoji) as 2 where Python counts 1, as LEN already does, so the 100-character name limit and the path limits can differ for such names. | Every check mirrors the reference interpreter, so Excel and the interpreter give the same status; the extra checks only ever refuse. The linter now proves that generated code reaches the disk only through these helpers. Smaller PRs, each verified on its own. |
| D30 | 19 Oct 2026 | Router Phase 3b: the sandbox builder. (1) `vclc build` gives every fixture file with folder FIXTUREs a `ForgeSandbox_<file>()` in `forge_fixtures.bas`, next to `ForgeFixture_<file>(wb)` for its sheets. It makes a new folder `%TEMP%\KGC_ATHENA_SANDBOX_<yyyymmdd_hhnnss>_<n>`, with n from 1 to 99 so several builds a second each get their own (resolved with GetAbsolutePathName, so FOLDER_EXISTS accepts it), builds the FIXTURE folders and files in it with exactly the interpreter's sizes (each file "x" repeated, no line break), holds every `locked=` file open with no sharing until `ForgeSandboxUnlock`, prints the root and its length, and returns the root. A TEST that passes `Dump` to the interpreter passes `<root>\Dump` in Excel. (2) It never writes into anything that was there before: CreateFolder raises error 58 for an existing folder, and a file that is already there stops the build. Nothing is deleted. (3) D28's gap is closed. The builder refuses a root longer than 120 characters, and a TEST now fails (`SANDBOX: ...`) when a file op path below the sandbox is at most its limit here but could be over it in Excel, where the root is up to 120 characters instead of 17. A path must be Too long in both or in neither. `vclc build` also stops for a FIXTURE path too long to build below a 120-character root, or a file over 10,000,000 bytes. (4) The path limits moved from `vcl_interp.py` to `vcl_fixtures.py` beside the mock, which both use. (5) The linter allows CreateObject("Scripting.FileSystemObject") in `SandboxFso` too, CreateFolder in `SandboxFolder`, and writing with Open only in `SandboxFile` and `SandboxLock`. Since the allowlists go by procedure name, the linter now also reports a procedure name defined twice (Excel's "Ambiguous name detected"). | A new folder each time means the builder can't damage anything, even when run twice. The length rule makes every TEST's statuses the same in Excel as in the interpreter for any root up to 120 characters, instead of hoping no TEST sits near a limit. |
| D31 | 19 Oct 2026 | **The model writes VCL, never VBA (Boss approved).** Our own model (D25) writes VCL specs: from plain English, as an offline Orchestrator, and as repairs of specs that fail a check. The compiler stays the only thing that writes VBA. NOTE steps are not translated by the model: VCL grows to cover them, and until it does such a task goes to Claude or Boss. The model is used once it passes enough of the held-out benchmark (the bar is set in March), and Claude stays the Orchestrator until then. This replaces D25's "the model handles what the compiler can't and ships only where it beats the compiler on VBA-Bench": they no longer do the same job. Planned VCL changes for it (a `GOAL` line, a canonical formatter, error codes, fewer NOTE steps, a small language, a minimum mutation score for model-written TESTs) each come as their own VEP after the MVP. The general plan, with its stages, is `docs/ai-plan.md`. Updated: CLAUDE.md, README, `docs/vcl-mvp-plan.md`, `docs/kgc-athena-context.md`, and the roadmap .docx (a note and its model-strategy lines; a full pass on it comes when Stage A starts). The Orchestrator prompt's ROLE line, which still says a local fine-tuned model compiles the spec, changes at the router Phase 4 prompt switch (as D25 planned) to say the compiler turns the spec into VBA, so Boss updates the Orchestrator once. | Every model output can then be proven by the toolchain without Excel, and every VBA line stays tested, lint-clean compiler output. A small model trained from zero has a much smaller, checkable job, and the data the repo already makes fits it. |
| D32 | 20 Oct 2026 | Router Phase 4 (Boss said "go Phase 4" on 20 Oct 2026) is split in two PRs: 4a, `specs/task_12.vcl` RouteJobPacks; 4b, the shared reference text and the Orchestrator prompt move to VCL 0.3. Choices in 4a. (1) Claude Code wrote task_12 from the VEP's Phase 4 description, as the VEP planned (not the Orchestrator). (2) The result counts the rows whose report is now in its job folder (`Copied` or `Already there`), so a re-run gives the same result. (3) A row whose Job ID or Report File is not a safe name gets `Bad name` before any file op, so no job folder is made for it; fixture row 10 (J-106 with `CON.pdf`) proves it. (4) No `LET(routed, 0)`: a Long starts at 0, and the line would only add an equivalent mutant (D14). (5) The fixture file is `jobpacks_01.xlsx`, not the unit-test router's `router_01.xlsx`. Its fixture covers every status on its own row, plus a blank Job ID whose old Status stays, a re-run (`runs=2`: `Already there` three times), and PRE failures for a missing folder (`"X:\ATHENA_NO_SUCH_FOLDER"`, only ever looked at, never made) and a sheet without the headers. (6) The two unit tests that pin the spec count now say 12, and the test that every VCL 0.2 spec stays valid under 0.3 now pins the 11 VCL 0.2 specs and skips task_12. task_12 catches 29 of 29 mutants with the snapshot (28 of 29 from its TEST assertions alone: `OR` -> `AND` on the Bad name check only adds an empty folder, which only the snapshot sees). The overall snapshot score is 95.4% (418 of 438), with the same 20 survivors. | The VEP's design, with every status proven on a row of its own, and nothing made for a row it refuses. No test was weakened: the count pins moved with the new spec, and the 0.2 -> 0.3 test still checks every VCL 0.2 spec. |
| D33 | 20 Oct 2026 | Router Phase 4b: the reference text that spec.md shares with the Orchestrator prompt (and the context file's Appendix A) moves to VCL 0.3 in one step, so Boss updates the Orchestrator Project once. (1) The version lines, the two file ops, SAFE_NAME, PATH_JOIN and FOLDER_EXISTS with their meanings, the path rules (T4), the statuses in check order (E11), `MODIFIES $<root> files` with its UNCHANGED check (E10), folder FIXTUREs with the sandbox length rule (F6, D30), and FILE_EXISTS and FILE_COUNT (F7). FOLDER_EXISTS's Excel rule (a path written in full, D29) is in its meaning too. (2) A new hard rule 21: files only through MAKE_FOLDER and COPY_FILE, on paths built in place from a String argument; every root checked with FOLDER_EXISTS in PRE; the status shown to the user; no op moves, renames, overwrites or deletes a file. Rule 20 names `files`, and rule 19 gets the two sentences its warnings already check: a blank cell in each column a SKIP_IF IS_EMPTY tests (D22) and a `locked=` file when a spec copies files. The FINAL CHECK gets the same two lines. (3) The ROLE line now says the VBA Forge compiler turns the spec into VBA and a reference interpreter runs the TESTs (D25, D31); the old line named a local fine-tuned model and an Excel harness, neither of which exists. (4) Example 1 moved to 0.3 by its first line only (E8); the migration test now compares the tool's 0.2 output with that line changed. (5) A new Example 3, `vcl/examples/example3_files.vcl`, copies files the way task_12 does, on its own synthetic fixture: no validator problems, its 3 TESTs pass, and they catch 29 of 29 mutants; a unit test keeps it equal to the prompt's copy. (6) The shared-text test's first range now ends at rule 21, so the new rule is checked too, and a test pins the prompt to 0.3 with no "VCL 0.2" or "fine-tuned" left. (7) The 11 VCL 0.2 specs stay 0.2: specs are inputs, and E8's test proves they give the same results under 0.3. | One switch, one Orchestrator update, as E8 and D25 planned. The new rule and examples teach the Orchestrator the strict path rules before it writes its first file spec, and every new line is checked by a test. |
| D34 | 20 Oct 2026 | Router Phase 5 (Boss said "go Phase 5" on 20 Oct 2026) is split in two PRs: 5a, the ForgeLib self-test; 5b, the task_12 pilot runner, the results checker and the guide. Choices in 5a. (1) `compiler/vcl_selftest.py` turns every case of `tests/conformance_cases.py` into two VBA lines in `dist/forge_selftest.bas`: name the case, then check the ForgeLib expression the compiler emits for that meaning against the expected value. COL and LASTROW run on a scratch sheet, and dictionary keys (S10) through a real ForgeNewDict and ForgeDictAdd. Numbers are Doubles, as Excel cells hold them. Text outside printable ASCII is written as ChrW(code), so the module stays ASCII. (2) A value matches only when it is the same kind and the same value (text compared binary, dates as serials), as Python's `==` does on the reference results. (3) Each part runs under `On Error Resume Next`; a case whose call raises an error stays FAIL with the error number and text, and the run goes on. (4) The results go to the sheet ForgeSelfTest, one row per case, and one line to paste back ("SELFTEST n/163 FAILED: ..."). (5) `dist/forge_selftest.bas` is committed next to `forge_module.bas`, an exception to D3: its cases use fixed dates, so it doesn't go stale by itself. `vclc build` writes and lints it, and CI and a unit test fail when it is out of date. (6) The linter takes the Public Forge* helpers of another module (`lint(text, helpers)`), because the self-test calls ForgeLib from its own module. | The self-test is the first check of ForgeLib in real Excel 2016, which nothing in the cloud can run; the conformance table stays the one contract between semantics.py and ForgeLib. Committing it means Boss copies it from GitHub with no build step, and CI keeps it equal to the cases. |
| D35 | 20 Oct 2026 | Router Phase 5b: the task_12 pilot and the check of its results. (1) `vclc build` writes `dist/forge_pilot.bas` for the specs in `vcl_pilot.PILOT_SPECS` (task_12, the router MVP). It is committed, like D34's self-test, and CI and a unit test check it is up to date. Its fixture data is fixed (a reldates value would be written as `Date + n`). (2) Its ForgePilotRun runs every TEST as `run_tests` does: fresh fixture sheets in the pilot workbook; a new sandbox per TEST (D30); the procedure called `runs` times, with ForgeLog cleared before each run, so ERROR_COUNT is the last run's; then the locked files released. Bare names become the fixture's sheets or `<root>\<Folder>`; a quoted string is passed as it is, without the ' prefix cells get. (3) It writes plain lines to the sheet ForgePilot: RESULT and ERROR_COUNT, every non-empty cell as its canonical text (S6), every fill as #RRGGBB, and every folder and file with its size (folders are read only). Line breaks and tabs are written as {LF}, {CR} and {TAB}. A run that stops writes `ABORTED` with the error. (4) The module is self-contained: private copies of the fixture builders and sandbox helpers, and ForgePilotRun is its only Public procedure, so only `forge_module.bas` is needed beside it. (5) The VEP's `dist/expected/task_12*.json` is replaced by `vclc pilot-check RESULTS SPEC...`. It works out the expected lines in the interpreter on the DATE the run printed, compares them TEST by TEST (order doesn't matter), and prints one line per difference. Number formats and the locked flag are not compared: task_12 sets no format, and Excel has already released the locks. (6) The linter lets PilotFiles use SandboxFso. (7) `docs/excel-pilot.md` gives Boss the steps: a new .xlsm, three pasted modules, a compile, ForgeSelfTest, ForgePilotRun, and what to paste back. | A real Excel run compared line by line with the reference, with nothing to install and nothing outside the sandbox touched. A run only happens when Boss chooses, and its expected results are worked out on the day it happens. |
| D36 | 20 Oct 2026 | **MVP plan item 2 (the rest of revision 3), Boss said "go item 2".** Designed in `docs/vep-0.4-rev3-rest.md` before any code (as D16 did for 0.2). Phase 1 brings the interpreter up to the compiler for INSERT_ROW, the array ops, SELECT_CASE, LOG, MSG, RANGE, SHEET, FILE_NAME and FOR_EACH over SHEETS and CELLS, with no language change. Phases 2 to 7 add list syntax with DEDUPE, FIND, the sheet ops, FILTER, SET_FORMULA and text files. Choices made the conservative way, which Boss can overrule: (1) OPEN_BOOK, SAVE_AS and CLOSE_BOOK are deferred, because they open and save real workbooks, which CLAUDE.md rules out until March 2027; the compiler refuses them with a clear message. (2) FILTER hides non-matching rows itself, matching with SAME, instead of AutoFilter criteria, which read numbers and dates through the PC's settings and treat `*` and `?` as wildcards; it never deletes. (3) SET_FORMULA is tested by its formula text only (a new FORMULA assertion), because the interpreter can't calculate Excel formulas; the validator refuses Microsoft 365 functions. (4) WRITE_TEXT writes new files only, below a `MODIFIES $root files` root, with a status like COPY_FILE; `mode=append` is refused because it changes an existing file. (5) DEDUPE and FIND use VCL's own comparisons (S10 keys; SAME), not Excel's RemoveDuplicates and Range.Find, whose rules are undocumented or carry over between calls. (6) WRITE_ARRAY keeps text as text (S17), and an inserted row has no fill and no number format, so neither depends on Excel's defaults. (7) SELECT_CASE compares as `=` does (S7), so the compiler emits `Select Case True` with ForgeEq-style tests instead of VBA's Select Case, which compares 25 with "25.0" as numbers. (8) CALL, BUILD specs and NOTE are not part of this item. | The safest order: first make what already compiles provable, then add meanings one phase at a time, each defined by VCL's own rules rather than Excel defaults that change with the PC. Everything that would touch a real workbook waits. |
| D37 | 20 Oct 2026 | Item 2, Phase 1 (VEP 0.4): the interpreter runs what already compiles, with no language change. (1) READ_ARRAY gives a 1-based 2-D array, also for a single cell (ForgeReadArray), and ARR outside it is VBA error 9 in the interpreter too. (2) WRITE_ARRAY writes the whole array from the top-left cell, and ForgeWriteArray guards each text with the ' prefix as ForgeSetValue does (S17). (3) INSERT_ROW shifts the cells, fills and formats below it down, and the new row is empty with no fill and no number format (ForgeInsertRow clears the formats Excel copies from the row above). (4) SELECT_CASE runs the first CASE whose value is `=` to the selector (S7), else CASE_ELSE; the compiler evaluates the selector once into a Variant, then emits `Select Case True` with one comparison per value, and the type checker checks each CASE value as that comparison. (5) FOR_EACH over CELLS gives each cell's value, row by row; over SHEETS the loop variable has the Sheet type. (6) THIS_BOOK and ACTIVE_BOOK are the TEST's fixture workbook, sheets in FIXTURE order; SHEET of a missing name is a run-time error; ACTIVE_SHEET stops the TEST, because which sheet is active depends on the PC. (7) RANGE takes a cell or a block inside A1:XFD1048576 only; anything else stops the TEST (the validator learns this with the next version line). (8) LOG and MSG are recorded in order; the snapshot mutation check compares them too. (9) FILE_NAME is the text after the last backslash (S20, ForgeFileName), with conformance cases. (10) Finding, not changed: a `[Header]` assertion range includes the header row, though spec.md says "under that row-1 header"; specs don't depend on it today, so it waits for the next language switch. | Each meaning follows VCL's own rules (S7, S17) instead of Excel defaults that change with the PC or the row above, and anything the interpreter can't model the same way in Excel stops the TEST instead of guessing. No spec, no language rule and no threshold changed. |
| D38 | 20 Oct 2026 | Item 2, Phase 2 (VEP 0.4): list syntax and DEDUPE. (1) The toolchain accepts the `VCL 0.4` line now; spec.md and the Orchestrator prompt move to 0.4 in one step after the last language phase, as D33 did for 0.3, so Boss updates the Orchestrator once. Specs in 0.1 to 0.3 stay valid. (2) A list `[a, b]` is allowed only as DEDUPE `cols=` and only in VCL 0.4; anywhere else it is an error. (3) The old form `cols=1,2` keeps its meaning before 0.4 (the parser folds it into `[1, 2]`, so every stage sees one shape); in a 0.4 spec it is an error that shows the list form (G3). (4) `cols=` are sheet column numbers, as SORT `key=` is and as COL gives them, not positions inside the range as in Excel's RemoveDuplicates; each must be 1 to 16384. (5) The key (S21) compares each key cell as a dictionary key does (S10: text, case ignored, no TRIM). A row with an empty or error key cell is never deleted. (6) The later rows of a key are deleted as whole sheet rows, bottom up, as DELETE_ROW deletes; the whole sheet must be in MODIFIES (as today); `header=` defaults to yes, as in SORT. | Fewer deletions whenever there is doubt: no TRIM, and never a row with missing or broken key data (CLAUDE.md: never delete source rows because data is missing). VCL's own key rule instead of RemoveDuplicates, whose comparison isn't documented. One Orchestrator update for the whole of 0.4. |
| D39 | 20 Oct 2026 | Item 2, Phase 3 (VEP 0.4): FIND. FIND is revision 3 (VCL 0.1), so no version line changes. (1) FIND (S22) looks row by row, left to right, and gives the first match or NOTHING. `match=whole` (the default, the stricter one) is SAME; `match=part` means the cell's text holds TRIM(x), case ignored; with `match=part` an empty TRIM(x) finds NOTHING, since every cell would hold it. (2) ForgeFind loops over the cells itself instead of calling Range.Find, which keeps LookIn, LookAt and MatchCase from the last search, even one made by hand. (3) NOTHING is a value in the interpreter; writing to it stops the TEST as VBA error 91 does. (4) MODIFIES: a write through a FIND written in place, FIND(<CELL, ROW_RANGE, USED_RANGE or RANGE of $ws>, ...), is a write to $ws. A write through a Range variable is still refused, because the validator can't tell its sheet, so a spec that changes the found cell repeats the FIND. (5) Finding, not changed: VCL has no ROW() or COLUMN() of a range, so a spec can test whether a cell is there or change the found cell itself, but not reach the rest of its row; a candidate for the next language step. | Every write stays traceable to a declared sheet, and FIND gives the same answer on every PC, whatever was searched before. When in doubt, it finds nothing rather than a guess. |
| D40 | 20 Oct 2026 | Item 2, Phase 4 (VEP 0.4) in two PRs: 4a ADD_SHEET with SHEET_EXISTS and `MODIFIES $book sheets`; 4b COPY_SHEET. Choices in 4a: (1) A Workbook argument is passed in a TEST as that TEST's own fixture file, `call=P(ncr_01.xlsx, Ncr)` (the grammar reads a file name as one token). ADD_SHEET's first argument must be such a `$book`, never THIS_BOOK or ACTIVE_BOOK, so MODIFIES names the workbook it changes and a run never adds sheets to the workbook that holds the macro. (2) `MODIFIES $book sheets` (VCL 0.4): new sheets may be added; every sheet that was there stays as it was unless its own MODIFIES line allows a change; a sheet is never removed. From VCL 0.2 on, ADD_SHEET needs this line. (3) ADD_SHEET needs `name=`, because Excel's own names (Sheet4) depend on the PC's language. The name must pass S23 (1 to 31 characters, no spaces at the ends, none of \ / ? * [ ] :, no apostrophe first or last, not History): a quoted name is checked by the validator, any other at run time. A bad name, or one already used (case ignored), stops the run before anything is added: never a replacement and never a stray sheet. (4) Without `after=` the new sheet goes after the last sheet, set explicitly (Worksheets.Add on its own puts it before the active sheet). (5) SHEET_EXISTS(<book>, <name>) (VCL 0.4) lets a spec skip ADD_SHEET on a re-run (rule 16); the assertion SHEET_EXISTS("<name>") checks the TEST's workbook after the run. Both ignore case, as Excel does. (6) Writes through the Worksheet VAR that ADD_SHEET's `into=` sets are writes to the new sheet, which `MODIFIES $book sheets` covers; only ADD_SHEET may set that VAR, so it never points at a sheet that was already there. (7) Known: Worksheets.Add makes the new sheet the active one. Activate is banned, so nothing undoes it, and nothing in VCL depends on the active sheet (ACTIVE_SHEET stops a TEST, D37). | The workbook a spec changes is always named and checked; a sheet is only ever added, never replaced or removed; a name never depends on the PC. |
| D41 | 20 Oct 2026 | Item 2, Phase 4b (VEP 0.4): COPY_SHEET. (1) VCL 0.4 gives COPY_SHEET a `name=`, which it needs, as ADD_SHEET does: Excel's own name for a copy (Template (2)) is not one a TEST can rely on. The name passes S23 and is not in use (case ignored), checked before anything is copied. (2) The copy goes into the workbook of the sheet it copies, after `after=` or else after the last sheet; the spec needs a Workbook argument with `MODIFIES $book sheets`, because in a TEST every sheet is in that one workbook. (3) A copy holds what the source holds; the interpreter copies values, fills and number formats, which is what it models. (4) Writes through the VAR that `into=` sets are writes to the new sheet, as for ADD_SHEET (D40). (5) ForgeCopySheet finds the copy as the sheet right after `after=` instead of trusting ActiveSheet. | The same guarantees as ADD_SHEET: a sheet is only ever added, under a name the spec chose and checked first. |
| D42 | 20 Oct 2026 | Item 2, Phase 5 (VEP 0.4): FILTER. (1) FILTER(<range>, col=<n>, crit=<x>) leaves the range's first row (its header) alone; every row below it is visible when its cell in sheet column n is SAME as x (S12), and hidden otherwise, so a second FILTER shows rows again. `col=` is a sheet column number, as for SORT and DEDUPE. It never deletes, and ForgeFilter sets each row's Hidden itself instead of using AutoFilter, whose criteria read numbers and dates through the PC's settings and treat * and ? as wildcards. (2) FILTER changes rows, so it needs the whole sheet in MODIFIES, as SORT and DEDUPE do (no new MODIFIES form). The interpreter keeps hidden rows: DELETE_ROW, DEDUPE and INSERT_ROW move them with their rows, COPY_SHEET copies them, the UNCHANGED check reports a row that was hidden or shown on any other sheet, and the mutation snapshot and the expected results (`hidden_rows`) include them. (3) VISIBLE_COUNT(<Sheet>!<range>) (VCL 0.4) is an assertion that counts the non-empty cells of the range in rows that are not hidden, as Excel's SUBTOTAL(103, ...) does. (4) ForgeInsertRow now also makes the new row visible, so it is never hidden like a filtered row next to it. (5) ForgeLastRow keeps End(xlUp) but also checks the rows below it, up to the end of the used range, because End(xlUp) skips hidden rows: LASTROW gives the same answer (S11) whether a FILTER hid rows or not. Every spec's VBA calls it; on a sheet with no hidden rows the answer is unchanged. (6) A spec may not both FILTER and SORT, because how Excel's Range.Sort treats rows a FILTER hid can't be proven by a TEST; a spec that needs both is two specs. | Hiding is the gentlest change a macro can make, done the same way on every PC. Where Excel's behaviour with hidden rows is uncertain (End(xlUp), Sort), the code no longer depends on it or the validator refuses the combination. |
| D43 | 20 Oct 2026 | Item 2, Phase 6 (VEP 0.4): SET_FORMULA. (1) The formula is quoted text, checked by the validator (`compiler/vcl_formula.py`): it starts with =; every function is on an Excel 2016 allowlist (an allowlist, not the VEP's blocklist, so XLOOKUP, FILTER, LET, TEXTJOIN, IFS and any function nobody listed are refused); no other workbook or table (`[` outside text, except R1C1 offsets such as RC[-2] with `style=r1c1`), no `@`, no spill reference (A1#) and no _xlfn. prefix. The list also leaves out INDIRECT, OFFSET, HYPERLINK, WEBSERVICE, CELL and INFO (they reach outside the formula's own cells or the workbook) and TEXT, VALUE, DATEVALUE, TIMEVALUE, FIXED and DOLLAR (they read or write numbers and dates through the PC's regional settings); adding a function is a decision for this table. (2) ForgeSetFormula writes Excel's own English form, `.Formula` or `.FormulaR1C1`, never `.FormulaLocal`, so the text means the same formula on every PC. (3) The interpreter can't calculate a formula: it keeps the formula's text, and reading a formula cell as a value (CELL, FIND, FILTER, DEDUPE, COPY_ROW, READ_ARRAY, SORT, VALUE, COUNTIF, SUM) stops the TEST; COUNTA and LASTROW count it as filled, as Excel does. A TEST checks it with the new assertion FORMULA(<Sheet>!<cell>) (VCL 0.4), the formula text as written, or "" when the cell holds none. Its value is proven only by an Excel run. (4) `style=a1` writes one cell only: on a block Excel shifts each relative reference, which the interpreter doesn't model; `style=r1c1` writes the same text to every cell, as Excel does. (5) A spec may not both SET_FORMULA and move rows (INSERT_ROW, DELETE_ROW, DEDUPE, SORT): Excel rewrites formula references when rows move, which a TEST can't prove. | Microsoft 365 functions stay out by construction, a formula never reaches outside the workbook, and nothing is claimed about a formula's value that only Excel can prove. |
| D44 | 20 Oct 2026 | Item 2, Phase 7 (VEP 0.4) in two PRs: 7a LIST_FILES and ITEMS; 7b READ_TEXT and WRITE_TEXT (planned in the VEP). Choices in 7a: (1) `LIST_FILES(<folder>, "<pattern>", into=<Collection VAR>)` is VCL 0.4. The folder is the String root argument itself or PATH_JOIN of it (T4), and PRE checks the root with FOLDER_EXISTS (rule 14); listing changes nothing, so it needs no MODIFIES. (2) S24: the pattern is quoted, `*` and `?` only (no \ / : " < > \|), matched against the whole name with case ignored, by ForgeNameMatches itself: not VBA's Like, which also reads [ ] and #, and not Dir, which also matches Windows short names (`*.pdf` finds `x.pdfa`). (3) Only the files directly in the folder, sorted by LOWER(name) and then by the name as written, compared by character code: the same order on every PC (not Explorer's number-aware order). (4) The list holds names, not paths, so a spec that copies a listed file still builds its path with PATH_JOIN and SAFE_NAME (T4). (5) A bad, missing or too long folder gives an empty list: listing never raises. (6) ITEMS gives the names as text; COUNT counts a list as it counts a dictionary. (7) For 7b no option word is added: `status` would become reserved (G2), and task_07, task_10 and task_12 have a VAR of that name; READ_TEXT takes its text VAR as an argument and its status into `into=`, as the file ops do (E11). | Reading a folder is safe, but its order and matching depend on the PC unless VCL defines them: S24 does, and ForgeLib follows it. Writing files waits for 7b, with a status for every outcome. |
| D45 | 20 Oct 2026 | Item 2, Phase 7b (VEP 0.4): READ_TEXT and WRITE_TEXT. (1) Both are VCL 0.4 and report a status into `into=` (a String VAR), as MAKE_FOLDER and COPY_FILE do (E11), so a missing or locked file never stops a run halfway. No option word is added (D44). (2) `READ_TEXT(<path>, <String VAR>, into=<status VAR>)`: statuses in check order `Bad name`, `Too long`, `Missing`, `Too big` (over 32,767 characters, what a cell holds), `Locked`, `Not text`, `Read`, and in Excel `Failed`. Locked comes before Not text because a locked file can't be read to tell. The VAR gets the text, or "" unless Read. (3) S25: text is printable ASCII (codes 32 to 126), tabs and line breaks; any other character reads and writes differently with each PC's code page, so it is `Not text`. READ_TEXT drops one final line break (CR LF or LF), which editors add. (4) `WRITE_TEXT(<path>, <text>, into=<status VAR>)` writes a **new** file holding exactly the text, with no line break added, below a `MODIFIES $root files` root: `Bad name`, `Too long`, `Not text`, `No folder`, `Conflict` (a folder there, or a different file), `Locked` (a file of the same size that can't be read to compare), `Already there` (the same text), `Written`; in Excel also `Check write` (the size differs after writing) and `Failed`. It never writes over a file: ForgeWriteText calls CreateTextFile with overwrite off, so a file that appears meanwhile is an error, not a replacement; a partly written file is kept, as COPY_FILE keeps a short copy. `mode=` is gone, because append changes a file that is there. (5) Folder FIXTUREs hold text, `files=<path>:"<text>"` (VCL 0.4): one line of printable ASCII, written by the new SandboxText; a file given by size alone holds that many "x", as before. The new assertion FILE_TEXT("<path>") (VCL 0.4) gives a file's exact text, "" when there is none. The UNCHANGED check compares file texts, and the mutation snapshot and the expected results (`final_texts`) include them. (6) Lint: CreateTextFile moves from banned to allowed in ForgeWriteText only; a Binary read is allowed in ForgeReadRaw only, which closes the file before passing an error on. | Reading and writing text is where code pages and locks make results differ by PC; S25 keeps every text the same everywhere, every outcome is a status, and a file is only ever added, never changed. |
| D46 | 20 Oct 2026 | Item 2, the switch: spec.md, the Orchestrator prompt and the context file's Appendix A move to VCL 0.4 in one step, after the last language phase (D38), so Boss updates the Orchestrator Project once. (1) The shared reference text teaches every item 2 change: the version lines; DEDUPE `cols=[...]`; ADD_SHEET and COPY_SHEET with `name=`; LIST_FILES, READ_TEXT and WRITE_TEXT in their 0.4 forms (`mode=` is gone); SHEET_EXISTS; FIND and COUNT of a list; one SEMANTICS entry for each op item 2 made provable (RANGE, THIS_BOOK, READ_ARRAY, SELECT_CASE, FOR_EACH, INSERT_ROW, LOG and MSG, FILE_NAME, DEDUPE, FIND, FILTER, SET_FORMULA, sheet names, LIST_FILES, the text rule, and READ_TEXT and WRITE_TEXT with their statuses in check order); `MODIFIES $<book> sheets` and the wider UNCHANGED check (hidden rows, removed or new sheets); the VISIBLE_COUNT, FORMULA and FILE_TEXT assertions; a Workbook TEST argument; text files in folder FIXTUREs. (2) It stops teaching what no TEST can prove: ACTIVE_BOOK and ACTIVE_SHEET leave the function list (the interpreter stops a TEST on ACTIVE_SHEET, D37, and THIS_BOOK is the TEST's workbook), and OPEN_BOOK, SAVE_AS and CLOSE_BOOK are listed as refused until March 2027 (D36). The validator still reads all five, so no older spec breaks; the compiler and the interpreter now refuse the three book ops with "<op> opens or saves a real workbook: refused until March 2027 (D36)" instead of "not supported". (3) Hard rules: 10 lets DEDUPE delete rows (never one with a blank key); 19 asks a spec that reads files for a `locked=` file too, and the validator's rule 19 warning now covers READ_TEXT as it covers COPY_FILE; 20 adds filtered sheets and `sheets`; 21 lists the five file ops (LIST_FILES may list the root itself); a new rule 22 covers sheets (ADD_SHEET or COPY_SHEET with `name=`, on a Workbook argument with `MODIFIES $<book> sheets`, skipped when SHEET_EXISTS says the sheet is there, so a re-run is safe; no op removes or replaces a sheet) and formulas (only SET_FORMULA, only Excel 2016 functions, and a TEST checks the text with FORMULA, never the value). The FINAL CHECK gets the same lines. (4) Examples 1 and 3 move to 0.4 by their first line only (E12); the migration test compares the tool's 0.2 output with that line changed. No new example: the samples in `tests/test_vcl04.py` prove each new op, and the prompt stays short. (5) The 12 specs stay in their versions (11 in 0.2, task_12 in 0.3): specs are inputs, and E12's test proves they give the same results under 0.4. (6) The shared-text tests now end at rule 22, and a test pins the prompt to 0.4 with no "VCL 0.3", "VCL 0.2", ACTIVE_SHEET, ACTIVE_BOOK or `mode=new` left. | One switch, one Orchestrator update, as D38 planned. Teaching only what the toolchain can prove keeps the promise item 2 was for: a valid spec is a provable spec. The book ops keep their place in the language (D36) but say plainly why they are refused. |
| D47 | 20 Oct 2026 | Review pass after item 2 (Boss asked for corrections and improvements), with two Orchestrator dry runs: helpers that knew only the prompt wrote nine specs (sheets, DEDUPE, FILTER, formulas, FIND, text files, LIST_FILES, fills) and ran them through the toolchain. (1) Where the reference text differed from the tools, the words changed, not the meaning, so every committed spec and result stays as it is: a `<Sheet>![Header]` range is the column from row 1, the header cell included, as `A:A` is (COUNTA, COUNTIF "<>" and VISIBLE_COUNT count it; task_01 and task_03 assert `COUNTA(...) = RESULT + 1` and task_11 counts fills in it, which closes the D37 finding); ROWS_USED counts row 1; DEDUPE and dictionary keys are not trimmed; assertions have no NOT, TRUE or FALSE ("not there" is `SHEET_EXISTS("X") = 0`); an assertion names a sheet as one word; TEST calls pass text and numbers as written. (2) What the dry runs had to guess is now written down: the VAR type each op fills (READ_ARRAY Variant, LIST_FILES Collection, ADD_SHEET and COPY_SHEET Worksheet, statuses and READ_TEXT's text String) and the start values of VARs; the fill names as #RRGGBB for FILL_COUNT; FORMULA gives the text as written; a formula's references are fixed columns, checked in PRE; FIND gives the cell only. (3) A failing TEST now prints each false assertion with what each side measured (it printed only RESULT and ERROR_COUNT, so a spec writer could not tell what to fix), and `vclc mutate` says how many survivors it did not list. (4) Two table rows in this file (F7 and D44) had an unescaped `\|` that split their cells; `docs/vcl-mvp-plan.md` still said the item 2 ops were "not yet covered", with numbers from 15 Oct (refreshed with measured figures: 12 specs, 46 TESTs, 89.0% assertions-only and 95.4% whole-workbook mutation scores, 1,819 lint lines); CLAUDE.md said all specs were VCL 0.2; the context file now lists the item 2 decisions. (5) A new test keeps the reference text and the validator's tables in step: every op, function and assertion the validator knows is taught (except ACTIVE_BOOK and ACTIVE_SHEET, D46), and nothing is taught that it does not know. (6) Found, not changed (language gaps, for the next version): no row number of a found cell, no count of the rows DEDUPE removed, no rule-14 form for a header the macro adds to an existing sheet, no way for an assertion to name a sheet with spaces. | A reference that says one thing while the tools do another costs a failed TEST for every spec that trusts it. Fixing the words keeps every committed spec and result as it is; the gaps that need new language wait for one version switch, so Boss updates the Orchestrator once more, not once per gap. |
| D48 | 21 Oct 2026 | A strict review of ForgeLib's item 2 helpers (the VBA has never run in Excel), each finding checked against the code before any change. It found nothing that stops the module compiling (lines, continuations, Set, ByRef, duplicate names all fine). Fixed: (1) **Safety:** COPY_SHEET with `after=` a sheet of another workbook put the copy in that workbook, and the rename that follows then renamed a sheet that was already in the source workbook. ForgeCopySheet and ForgeAddSheet now refuse an `after=` of another workbook (error 1004) before anything changes. A TEST has one workbook, so the interpreter can't reach this case. (2) ForgeSheetNameOk took every letter above U+7FFF for a control character (AscW is negative there), so Excel refused names the interpreter allowed; fixed as ForgeCleanText already does. (3) DEDUPE keys: VBA compared them with vbTextCompare, which follows the PC's locale and takes a full-width letter for its ASCII twin, and Python with casefold, where "ß" is "ss", so either side could delete a row the other kept. Both now lower-case letter by letter (LCase$, Python `lower`) and compare exactly (S21 amended, with conformance cases). (4) SET_FORMULA on a cell formatted as Text (@) leaves the formula as text in Excel; both sides now stop the run before writing. (5) VBA's `Open` reads a path through the PC's code page, so READ_TEXT and WRITE_TEXT now give Bad name for a path outside printable ASCII, on both sides (S25 amended). Known, not changed: dictionaries (S10) still compare keys with vbTextCompare in VBA and casefold in Python, so non-ASCII keys (ß, full-width letters) may group differently in Excel, while ASCII keys, which every ID in the registers is, agree; changing S10 touches every dictionary spec and KEYS' first-spelling rule, so it waits for an Excel run to show a need. The same holds for sheet-name case and for LCase$ in FIND, SAME and FILTER on non-ASCII text. LASTROW reads the cells below End(xlUp) up to the end of the used range, and LIST_FILES sorts by insertion: both are bounded, and slow only on a sheet whose used range reaches far below its data or a folder of thousands of files. | Each fixed case is one where Excel would have done what no TEST showed: renamed a sheet, refused a valid name, deleted a row, kept a formula as text. Both sides now refuse or agree, and the wider text-comparison change waits for evidence instead of touching every dictionary spec. |
| D49 | 21 Oct 2026 | **CALL and BUILD specs (VEP 0.5), the next part.** After item 2 Boss said "continue building the next part according to your recommendations"; the recommendation was CALL and BUILD specs before the AI plan's Stage A, because rule 9 already sends the Orchestrator to a BUILD for larger tasks and no BUILD can be proven today. Designed in `docs/vep-0.5-build.md` before any code. Choices: (1) A BUILD is one tool in one workbook: the compiler writes one module per BUILD (`dist/builds/<NAME>.bas`, ForgeLib plus all its procedures), so Boss pastes one module as today, and procedure names must be unique within a BUILD. (2) `CALL(..., into=<var>)` (VCL 0.5) keeps a Function's result; each procedure keeps its own PRE and ERR, as the compiled VBA does (a callee's failed PRE gives -1, its run-time error -2, and the caller goes on). (3) A Worksheet, Workbook or Range is passed as the caller's own `$argument`, written in place, so MODIFIES can follow it; values may be any expression of their type. No recursion: the CALL graph has no cycle. CALL is only for procedures of the same BUILD. FLOW must list exactly the CALL edges. (4) Every TASK of a 0.5 BUILD declares MODIFIES for its own writes, and a caller passing `$x` to a parameter the callee changes declares the same change on `$x`; so RunHeadless's MODIFIES cover the whole tool, and BUILD TESTs get the UNCHANGED check. (5) modMain.Run is a Sub with no ARGS that only CALLs RunHeadless (with `SHEET(THIS_BOOK, "<real name>")`), LETs, IFs and MSGs, so nothing in it is left untested. (6) Deferred: FORM and form events (a UserForm can't be added by pasting text, and building one from code needs a Trust Center change; no op shows a form or reads a control), TARGET xlam (THIS_BOOK would be the add-in, and installing one may need settings the work PC doesn't allow), and running BUILDs written before 0.5 (no MODIFIES in their TASKs). The language keeps them; the compiler refuses them with a clear message. (7) The language gaps of the item 2 review (D47) join 0.5, each decided in its phase from evidence, so Boss updates the Orchestrator once for all of it. | A BUILD becomes provable the same way every op of item 2 did, with the same safety check, before the corpus needs larger tasks. Everything that would need Excel settings, a manual UserForm or an untested path waits. |
| D50 | 21 Oct 2026 | VEP 0.5 Phase 1 (the language surface and the validator, E13, E14). Choices: (1) A caller's MODIFIES line that only a callee uses is not "unused": the warning counts the changes a CALL passes on. (2) After a CALL the type checker forgets every cell guard, since the callee may change any sheet it gets. (3) The MODIFIES rule compares header names as COL does (S9), and the message shows them as the callee wrote them. (4) A Function called without `into=` is allowed: its result is not needed. (5) The rules apply from VCL 0.5 only; a BUILD written before stays check-only, as D49 said. (6) A sample BUILD, NcrReview (mark old open NCRs Overdue, rebuild a status summary), validates with no problems, and each rule has a test with its exact message. Phase 2 runs its TESTs. | Every rule is one the TESTs need to prove the whole tool, checked before anything runs. Warnings that would push a writer to drop a needed MODIFIES line are wrong, so the warning learned about CALL. |
| D51 | 21 Oct 2026 | A second review pass after item 2, done at the same time by another session (its PR #48, which numbered it D47), folded in when Boss chose to combine both reviews. What it added beyond D47 and D48: (1) `docs/excel-pilot.md` said the self-test has 163 cases; it has more, and a test now keeps the guide's numbers equal to the conformance cases, because Boss compares the self-test's message with the guide. (2) Two more Orchestrator dry runs: B (job reports with LIST_FILES, COPY_FILE, WRITE_TEXT, READ_TEXT) passed every stage; A (an NDE register with duplicates, a formula summary and hidden rows) chose a BUILD, because a spec that SET_FORMULAs may not DEDUPE, and missed rule 5's PRE_ measure. Rewritten as one TASK by the new text, it passes every stage. (3) Wording, each checked against the code: rule 5 shows a PRE_ measure; rule 7 asks when one TASK can't do it all; rule 8 (no VCL op deletes, overwrites, runs a program or uses the web); rule 9 asks for one TASK of about 40 OP lines (the validator's limit) and no BUILD or CALL until they can be tested (VEP 0.5 makes them provable, and its last phase rewrites the rule); rule 15 (guards are for workbook values, not the spec's own counters); rule 22 (no row moves beside SET_FORMULA; PRE pins a formula's columns; a formula names only sheets every TEST workbook has); CLEAN_TEXT keeps tabs and line breaks as spaces (S13); Paths; LIST_FILES; the MODIFIES sheets line; the header row may change when the whole sheet is declared; FIXTURE text may hold commas, colons and doubled quotes. The FINAL CHECK matches, and the validator's size warning no longer suggests a BUILD. (4) ForgeLib: ForgeSort gives Orientation, OrderCustom, MatchCase and DataOption1, which Range.Sort otherwise takes from the sheet's last sort; ForgeListFiles leaves out hidden and system files (Excel's ~$ owner file, Thumbs.db), and S24 says so. The linter bans FileCopy, SetAttr, CallByName, ExecuteExcel4Macro, .Save, .Run, .OnTime, .OnKey, .AutoFilter, .FormulaLocal, .ExportAsFixedFormat, Workbooks.Open and SaveChanges, catches Open in every mode, a CreateObject split over lines, and keeps gForgeFso inside ForgeFso. The formula check refuses a quoted name that can only be a file, and the validator refuses a formula naming a sheet a TEST workbook lacks (Excel would open a file dialog). (5) The interpreter's SORT orders error values and date-times as Excel does; a BUILD said "spec doesn't parse: []" and now says it can't be tested yet (VEP 0.5 Phase 2 replaces this with running it). (6) Known gaps, recorded, not built: Excel's locale-aware text sort ignores hyphens; Excel leaves rows FILTER hid in place when it sorts; dictionary keys use vbTextCompare (on a Turkish PC "PIPE" and "pipe" are two keys; DEDUPE no longer does, D48); the self-test has no cases for the sheet and file helpers. (7) For item 3's expressibility report: no text search (INSTR, MID), no expression in a LIST_FILES pattern, FIXTURE text of one line only, a sheet ADD_SHEET made can't be rebuilt on a re-run, DEDUPE gives no count, FILTER hides blank results too. | Two reviews of the same work found different things; keeping both, with one number each, loses nothing and keeps the decision record readable. |
| D52 | 21 Oct 2026 | VEP 0.5 Phase 2 (the interpreter runs BUILD TESTs). (1) A BUILD TEST runs modMain.RunHeadless with the TEST's arguments; CALL runs the callee in a new machine that shares the workbook, the mock file system and ForgeLog, as the compiled procedures share Excel, so ERROR_COUNT counts every procedure's entries. (2) Each procedure keeps its own PRE and ERR, as each compiled procedure has its own handler: a callee's failed PRE gives -1 and its run-time error -2 (into `into=`), each logged once, and the caller goes on. (3) Each value is converted to its parameter's VBA type on the way in, as a VBA call does (a Long rounds half to even: 30.6 passed as a Long is 31). (4) The UNCHANGED check uses RunHeadless's MODIFIES lines, which E14 makes cover the whole tool. (5) A BUILD before VCL 0.5 can't run its TESTs, and says why (its TASKs don't declare MODIFIES); this replaces D51's "can't be tested yet". (6) The interpreter stops 20 calls deep; the validator already refuses cycles, so a real BUILD never gets near it. (7) The sample BUILD NcrReview now has exact assertions and a wrong-sheet TEST, and all three pass; tests show a callee's run-time error and failed PRE, the type conversion and the UNCHANGED check. | The interpreter does what the compiled VBA will do, procedure by procedure, so a BUILD's TESTs prove the tool the same way a TASK's TESTs prove one procedure. |
| D53 | 21 Oct 2026 | VEP 0.5 Phase 3 (the compiler and mutation). (1) `vclc build` writes a 0.5 BUILD as `dist/builds/<NAME>.bas`: one module with ForgeLib and every procedure of the tool (so Boss pastes one module, D49), lint-checked like `forge_module.bas`, with its expected results and fixture builders as for a TASK. It is not committed, as no committed spec is a BUILD yet. (2) CALL with `into=` compiles to `var = Proc(args)`, without it to `Call Proc(args)`; procedures are called by name, which E14's unique names allow. Each compiled procedure keeps its own error handler and restores the screen and calculation settings it found, so a callee nests inside its caller as the interpreter models (D52). (3) The compiler refuses FORM, TARGET xlam and a BUILD before 0.5 with the reason (D49), as the validator does. (4) The mutation scorer runs over every TASK of a BUILD and type-checks each mutant with the BUILD's SIGs, but skips modMain.Run: no TEST calls Run, and E14 keeps it to calling RunHeadless, LET, IF and MSG, so a mutant there could never be caught and would only lower the score. (5) The sample BUILD NcrReview: WriteSummary became a Sub (nothing used its count), and the 31-day row comes first so a loop that starts a row late is caught. Its TESTs catch 33 of 34 mutants; the survivor is DICT_ADD's value under mode=count, which that mode ignores (an equivalent mutant). | A BUILD now goes through the same check, test, build and mutation stages as a TASK, so a valid BUILD is a provable BUILD. Scoring only what a TEST can reach keeps the score honest. |
| D54 | 21 Oct 2026 | The AI context file (`docs/kgc-athena-context.md`, the file Boss gives other Claude chats) grows from about 69 KB to about 400 KB, under Boss's 3 MB cap ("let the size be up to 3 mb according to your recommendations"). (1) Sections 1 to 12 stay hand-written. Below a marker, `compiler/gen_context.py` copies in seven appendices: A the full language reference, B the rest of the Orchestrator prompt, C every spec with the VBA the compiler writes for it, D DECISIONS.md, E the semantics tables, F ForgeLib, G CLAUDE.md, the plans and every VEP. (2) Not 3 MB: a chat with a 200,000-token window holds about 800 KB in all, and it needs room to think and answer; 400 KB is about half of that. The Python code (the interpreter, the validator) is left out: it is long, and the reference, the specs and the decisions say what it does. (3) A unit test fails when the file differs from what the script builds and when it passes 3 MB, and CI also runs `gen_context.py --check`; so a PR that changes a copied file reruns the script, as `vclc all` is rerun for `dist/`. (4) The test also checks that the hand-written core comes first and that every spec and every decision is in the file. | Copies made by a script can't go stale, so a chat that reads the file sees the same language, specs and decisions as the repo. |
| D55 | 21 Oct 2026 | VEP 0.5 Phase 4a, two of the review gaps (D47, D51). (1) `ROW_OF(<range>)` is the sheet row of the range's first cell (Range.Row), so a FIND result leads to another column of its row: `CELL($ws, ROW_OF(hit), cStatus)`. ROW_OF of NOTHING stops the run with a run-time error, as VBA's error 91 does, so the spec tests IS_NOTHING first; it compiles to plain `.Row`, as IS_NOTHING compiles to `Is Nothing`. (2) `DEDUPE(..., into=<var>)` sets the VAR to how many rows it deleted (0 when none); ForgeDedupe becomes a Function, and a DEDUPE without `into=` still calls it as a statement. (3) Both need `VCL 0.5`. (4) spec.md and the prompt teach VCL 0.4, which can't use them, so they are taught at the switch to 0.5 (Phase 5), and Boss updates the Orchestrator once. Until then the D47 drift guard lets a name of a version newer than spec.md's be untaught, but only if that version's VEP describes it; the moment spec.md moves up, the reference must teach it. (5) The work was started by the parallel session (its branch claude/tender-gates-vbdhjh, which called it D54) and finished here, after D54 went to the context file. A sample 0.5 TASK proves both: 4 TESTs pass and its TESTs catch 8 of 8 mutants. | A count and a row number were the two gaps that forced dry-run specs into workarounds; teaching them only at the switch keeps one Orchestrator update and never shows a 0.4 writer a function its specs can't use. |
| D56 | 21 Oct 2026 | VEP 0.5 Phase 4b, the rule-14 gap (D47). (1) In a VCL 0.5 spec, a header the spec itself writes to row 1 of a sheet argument, as quoted text (`SET_VALUE(CELL($ws, 1, <col>), "<header>")` or a WRITE_ROW to row 1), counts as checked for rule 14, so `COL($ws, "<header>")` needs no PRE line. PRE can't check it: the header isn't there before the first run, so a PRE check would stop that run. (2) The match is exact: the same sheet argument, the same header (as COL matches it, S9), row 1, quoted text. A 0.4 spec keeps the rule-14 error, now with a hint that this needs VCL 0.5. (3) Found while proving it: `MODIFIES $ws ["<header>"]` on such a header passed the validator, but every TEST then failed, because the UNCHANGED check finds a column by its header before the run and the column isn't there yet. In 0.5 the validator now refuses that line and asks for the whole sheet (`MODIFIES $ws`), which is also the only form that lets the header row change (D47). (4) Nothing else changes: the type checker, the interpreter and the compiler already ran such specs, and an assertion could already name the new header (the validator counts row-1 writes). spec.md's rule 14 says so at the switch to 0.5 (Phase 5); until then the VEP describes it. A sample spec proves it: 3 TESTs pass and catch 18 of 18 mutants. | A macro that adds its own status column to a register is a common request; rule 14 must not force a PRE line that can only fail, and the column-MODIFIES trap should fail at the validator with the reason, not at a TEST. |
| D57 | 21 Oct 2026 | VEP 0.5 Phase 4c, the last review gap (D47): an assertion couldn't name a sheet whose name has spaces, so a TEST couldn't look inside a sheet the macro adds as "Open NCRs". (1) In VCL 0.5 an assertion writes such a sheet in single quotes, as Excel writes it in a formula: `VALUE('Open NCRs'!B1)`, `COUNTA('Open NCRs'![NCR No])`, `ROWS_USED('Open NCRs')`; a quote in the name is written `''`. (2) One way to write each name: quotes only for a name that isn't one word (`'Ncr'!B2` is refused, write `Ncr!B2`), so the corpus never has two spellings of one reference. The name must be one ADD_SHEET could give (S23), so a TEST never names a sheet that can't exist. (3) FIXTURE sheets stay one word: a fixture is synthetic and its names are ours to choose, so only sheets the macro itself makes can have spaces. (4) Single quotes stay out of OP lines: text there is in double quotes, and a single-quoted text now gets a message that says so. (5) Changed: the tokenizer, the grammar, the validator's assertion checks and the interpreter's assertion reader; the compiler and ForgeLib don't read assertions. spec.md teaches it at the switch to 0.5 (Phase 5); until then the VEP describes it. A sample spec proves it: 3 TESTs pass and catch 13 of 13 mutants. | Excel's own quoting is the form a writer already knows, and it can name every sheet a macro may add. |
| D58 | 21 Oct 2026 | **VEP 0.5 Phase 5: a proven BUILD and the switch to VCL 0.5 (item 3 complete).** (1) spec.md, the Orchestrator prompt and the context file's Appendix A move to VCL 0.5 in one step, so Boss updates the Orchestrator Project once. The shared reference text teaches everything 0.5 added: BUILD FORMAT without FORM and xlam and without "not yet tested" (unique procedure names, modMain.RunHeadless and Run, FLOW = the CALLs); CALL with `into=` and its SEMANTICS entry (-1 at the callee's PRE, -2 on its failure, values converted to the parameter's type); ROW_OF; DEDUPE `into=`; the rule-14 exception for a header the spec writes to row 1; the MODIFIES lines a caller needs and the rule that a header the spec adds can't be named in `[...]`; quoted sheet names in assertions. Hard rules: 7 (ask when even a BUILD can't do it), 8 (VCL 0.5), 9 (a request one TASK can't do becomes a BUILD of TASKs of about 40 OP lines), 14 (the exception), and a new rule 23 for BUILD and CALL. The shared-text tests now end at rule 23 ("and no FORM line."); `compiler/gen_context.py` too. FORM lines stay valid in the language and are refused by the compiler (D49), and the reference text no longer teaches them. (2) Example 4, `vcl/examples/example4_build.vcl`, is the NcrReview BUILD of the tests (D50, D52, D53), with `mode=sum` in DICT_ADD so no equivalent mutant survives: it is valid with no warnings, its 3 TESTs pass, it builds lint-clean, and its TESTs catch 34 of 34 mutants (modMain.Run is not mutated: no TEST can reach it). It is the prompt's new Example 4, a unit test keeps the two equal and proves it, and `tests/test_vcl05.py` now uses the file as its BUILD sample. Examples 1 and 3 moved to 0.5 by their first line only (E13); the migration and version tests were updated to say so, and still compare results. The 12 committed specs stay TASK specs in their versions: a BUILD joins `specs/` when a real request needs one. (3) Two Orchestrator dry runs (helpers who knew only the prompt) wrote a BUILD (a weld-chase tool with a summary sheet) and a TASK (duplicates, then FIND and ROW_OF); both passed check, test, build and lint, and the BUILD scored 61 of 62 (an equivalent), the TASK 20 of 22 (two equivalents). Their guesses led to wording fixes with no change of meaning: rule 15 says DEDUPE does not trim its keys (an ASSUME), rule 17 puts a second count in a cell, rule 19 puts the blank cell early in the column (LASTROW ignores a trailing blank), rule 22 says only the run that adds a sheet can write to it, so a sheet rebuilt on every run is an argument that the ASSUME lines say exists, rule 23 asks for a TEST where a checked callee gives 0, and SEMANTICS says `TODAY - 14` is a date and KEYS walks keys in the order they were first added. (4) Known gaps, left for a later VEP because each is a language change: a tool that must create a sheet if it is missing and rebuild it if it is there can be written only by calling RunHeadless twice from Run (the dry run found it); FIND needs a range, so looking one value up in another sheet's column goes through a Dictionary, since no function gives a column range by header; and `vclc mutate` prints "... and N more" without a way to list every survivor. | One switch, one Orchestrator update, as D38 and D46 did, after every language phase of item 3. A BUILD is only taught once a sample proves all three stages, and the dry runs showed which sentences a writer had to guess. |
| D59 | 21 Oct 2026 | **AI plan Stage A (CLAUDE.md item 4), Boss said "go item 4".** Designed in `docs/vep-0.6-stage-a.md` before any code, as D36 and D49 did. Choices made the conservative way, which Boss can overrule: (1) **Order:** error codes, the `GOAL` line (VCL 0.6), the formatter `vclc fmt`, then one switch of spec.md and the prompt to 0.6 (Boss updates the Orchestrator once), and only then the corpus, so every stored spec already has its GOAL and its canonical text. The data generator and the benchmark follow the corpus. (2) **Error codes** are written at the call site and never reused or renumbered; a test fails when a message has no code, and a generated catalogue `docs/error-codes.md` is checked in CI. The message text stays as it is, so the codes are a new field and no existing test changes. (3) **GOAL is required from VCL 0.6** and an error before it; every older spec stays valid. The 12 committed specs are inputs and stay as they are; their pairs are copies in `data/` with a GOAL added. (4) **The formatter** works on the token stream, never reorders keys, never changes quoted text, and must keep every committed spec's results identical. (5) **The VBA is not stored** in `data/`: it is derived and goes stale, so `vclc export` compiles it fresh into git-ignored `dist/`; a test proves every stored pair still passes the toolchain. (6) **Acceptance:** valid with no warnings, TESTs pass, lint-clean build, snapshot mutation score at least 90% (the plan's "strong tests required"), canonical, GOAL present. (7) **The corpus** is 150 tasks: about 100 single TASKs, 30 using the item 2 ops, 20 BUILDs, across 13 registers, written by helpers that see only the Orchestrator prompt (Claude through our pipeline, D25, the method of D47 and D58); 15 (10%) are held out for the benchmark. Tasks the helpers cannot express are counted as gaps, the NOTE count Stage B needs. (8) **The benchmark** scores a candidate on four levels (valid; own TESTs pass; own TESTs catch 90% of mutants; passes hidden reference TESTs under a fixed contract) and starts with Claude as the Orchestrator as its baseline. (9) Paraphrases cannot be proven, so a mechanical check (numbers, headers and quoted statuses survive) filters them and they are marked. Nothing here trains or runs a model before March 2027 (CLAUDE.md). | Stage A makes the dataset and the scoreboard the March 2027 model needs, and each choice keeps what is stored provable by the toolchain. Doing the language changes first means no stored spec ever has to be migrated. |
| D60 | 21 Oct 2026 | **Stage A Phase 1: error codes (VEP 0.6, no language change).** (1) Every message the checks give has a stable code: 322 V (the hand parser, the validator and the formula check), 15 G (grammar), 45 T (type checker), 19 X (fixture builder) and 51 R (what a TEST run reports: failed assertions, UNCHANGED differences, run-time errors). They are in `docs/error-codes.md`, generated by `python compiler/gen_error_codes.py`, which also gives any new message its code; `--check` and a unit test fail on a message without a code, a code used twice or missing from `compiler/error_codes.json`, or a stale catalogue. A code is never reused or renumbered, and a deleted message shows as retired. (2) A code is written at the call site as `coded("message", "V012")`. `coded` makes a `str` subclass that carries its code, so everything that compares, searches or prints messages (about 400 tests) works unchanged, and `Problem.code` (not compared) reads it. Wrappers that add a prefix (`grammar:`, `fixture:`, `type:`) pass the underlying code on. (3) The command line shows the code after the message, `error: missing KIND [V060]`, not before it as the VEP sketched, so the existing `error: cannot read file` check and any grep on the old text still work; the VEP now says so. `vclc check` and `vclc test` show it too. (4) In the unit tests (`KGC_STRICT_CODES=1`, set by `tests/test_error_codes.py`) a Problem without a code raises, so a message the tool missed cannot hide. (5) One code can have a message with a variable part (`missing {key}` is V060 for KIND, MODULE and OP): a code stands for one message shape. (6) Not coded, as the VEP did not ask for it: compiler (CompileError) and VBA lint messages. The snapshot mutation score is unchanged at 95.4%. | Stable codes make repairs learnable and keep them valid when a message is reworded, and the call-site form is explicit and reviewable. Carrying the code on the string changes no existing test. |
| D61 | 21 Oct 2026 | **Stage A Phase 2: the `GOAL` line and the `VCL 0.6` line in the tools (E15).** (1) GOAL is a key, not an op: the hand parser and the grammar stage know it as the first key of a TASK and of a BUILD, the grammar stage keeps it as text (`tree` is None, so it is free English, not parsed), the compiler and the interpreter skip it, and the mutation scorer never touches it. (2) The validator's `check_goal` enforces E15, with a warning when the GOAL only repeats the PROC or NAME. Its messages have codes V323 to V328. (3) `compiler/vcl_goal.py` (`add_goals`) moves a spec to 0.6: it adds the GOAL lines and the new version line and changes nothing else, so the 12 committed specs, which are inputs and stay as they are, can become pairs in `data/` as copies. (4) The compiled VBA labels its lines with the spec's line numbers (for Erl), so a GOAL line moves every label of the VBA it comes with by 10; the tests prove the compatibility by replacing each GOAL with a comment line (same numbering), which gives byte-identical VBA and the same results. (5) spec.md and the Orchestrator prompt still teach 0.5 and say nothing of GOAL: they move to 0.6 in Phase 4, after the formatter, so Boss updates the Orchestrator once. | The key is cheap to add and keeps every older spec valid; keeping GOAL out of the reference text until the switch avoids teaching a line the Orchestrator's reply would then fail on. |
| D62 | 21 Oct 2026 | **Stage A Phase 3: the canonical formatter `vclc fmt` (`compiler/vcl_fmt.py`).** (1) `python compiler/vclc.py fmt FILE...` prints the canonical text, `--check` exits 1 and names each file that differs, `--write` rewrites in place. It formats only a spec the validator accepts (a spec with errors gets the validator's first message). (2) It changes layout only: key names padded to column 9; OP steps indented 2 spaces per level from column 9; one space after a comma or semicolon and around operators and keywords; none inside brackets, before a comma, before a call's bracket, or around the `=` of an option; a FIXTURE line has no spaces except before its `sheet=`, `cols=`, `rows=`, `stale=`, `data=`, `folder=`, `files=` and `locked=` fields (its header text depends on them); a TEST line keeps single spaces between its fields; a GOAL has its words joined by single spaces; `# ASSUME:` and `# QUESTION:` lines are trimmed; no blank lines, no tabs, no byte order mark, LF line ends and one final newline. Keys are never reordered and quoted text, names and numbers are never touched. (3) It works on the grammar's own token stream (the grammar's parser with every token kept, punctuation too) and puts each token back with the gap the rules give, so it needs no printer for each of the grammar's rules. (4) It proves its work every time: each line must give the same tokens, the OP steps the same nesting and the validator the same messages, or it raises FormatError and writes nothing. A test swaps in a formatter that changes `> 0` to `>= 0` and sees it caught. (5) All 12 committed specs and the 3 examples were already canonical, so nothing was rewritten; a unit test keeps them so (and so keeps every future spec in `specs/` and `vcl/examples/` canonical), and another untidies each of the 15 six ways (other key padding, other OP indentation, loose or missing spaces, blank lines, trailing spaces, CRLF) and requires fmt to give the original text back byte for byte, and fmt of fmt to change nothing. (6) Still open for the model's sake, not for the formatter: choices of meaning (`NOT SAME(x, y)` or `SAME(x, y) = FALSE`, the order of PRE conditions) stay the writer's; the prompt's examples teach one style (Phase 4). | One text for one meaning is less for the model to learn, and a formatter that proves it changed nothing can run over every spec the corpus takes in. |
| D63 | 21 Oct 2026 | **Stage A Phase 4: spec.md, the Orchestrator prompt and the context file's Appendix A move to VCL 0.6 in one step, so Boss updates the Orchestrator Project once.** (1) The shared reference text teaches the `GOAL` line (the first key after the `# ASSUME:` lines of a TASK and of a BUILD; each TASK of a BUILD has its own) in TASK FORMAT and BUILD FORMAT, a new hard rule 24 (one plain-English sentence of 10 to 200 printable ASCII characters, not just the PROC name), and a Layout paragraph that says the one canonical layout (D62): keys padded to 9, 2 spaces per level, an ELSE level with its IF, the spacing, a FIXTURE or TEST on one line, no blank lines. Rule 8 and rule 23 say 0.6. The shared-text tests and `gen_context.py` now end at rule 24 ("as shown under Layout, with no blank lines."). (2) Examples 1, 3 and 4 move to `VCL 0.6` and gain hand-written GOAL lines (each already canonical); the prompt's copies are the files, kept equal by the unit tests. The tests of the older versions (E8, E12, E13) read the examples through `tests/vcl_samples.py`, which gives each as the 0.5 spec it was, without its GOAL lines, so they still prove the older versions give the same results. (3) Two Orchestrator dry runs on the new prompt, by helpers who knew only the prompt: a TASK (highlight instruments due within 30 days yellow and overdue red) passed every stage first time (3 TESTs, 20 of 20 mutants caught, canonical layout, a clear GOAL); a BUILD request (BOM and GRN shortage tool) passed first time too (4 TESTs, 61 of 69 mutants: equivalents, a dead CALL check and two small test gaps), though one TASK would have done. Their guesses gave these wording fixes, with no change of meaning: rule 9 says one macro or one tool is no reason for a BUILD (a TASK is a macro); rule 24 says GOAL is the first key after the ASSUME lines; rule 23 says to check a CALL's result only when the callee has a PRE the caller doesn't, then with a TEST where that PRE fails and one where the callee gives 0; the BUILD rules say which sheets the wrong-sheet TEST swaps; Layout says where ELSE sits and that FIXTURE and TEST are one line; stale=<n> fills the whole row; FILL_COUNT may name one cell. (4) The 12 committed specs stay in their versions: specs are inputs. Their pairs will be copies with a GOAL in `data/` (Phase 5). | One switch, one Orchestrator update, as D38, D46 and D58 did, after the last language change of Stage A. The corpus helpers read this prompt, so every spec they write already has its GOAL and its layout. |
| D64 | 21 Oct 2026 | **Stage A Phase 5: the corpus tooling and the first twelve pairs (`compiler/vcl_corpus.py`, `docs/corpus-plan.md`).** (1) A pair is a folder `data/verified/<id>/` (or `data/eval/<id>/`, the held-out set) with `task.txt`, `spec.vcl` (VCL 0.6, canonical, with its GOAL lines), `meta.json` and optional `paraphrase_N.txt`. The VBA is not stored (it is derived and goes stale); `vclc export` compiles it fresh into `dist/dataset.jsonl` (request, GOAL, spec, VBA, paraphrases; a BUILD's VBA is its procedures without ForgeLib). (2) `vclc corpus` checks every pair: the files, a plain-ASCII request of 20 to 1500 characters, a canonical spec with no errors and no warnings (meta.json may accept a named one, such as V053), VCL 0.6, every TEST passing, a lint-clean build with its fixture builders, a meta.json that matches the spec (id, kind, ops, steps, registers, family) in one canonical form, and a mutation score of at least 90% of the mutants that can be caught (`killed / (total - equivalent)`; an `equivalent` count needs a note saying why). `--mutation` runs the mutation again and compares it with meta.json; `--report` shows coverage against the plan. A unit test runs the check on `data/`, so CI fails on any unsound pair. (3) `vclc corpus-add` proves a spec through the same gates and stores it only if all pass, in canonical form, with the mutation score it measured. (4) The 12 committed specs are `c001` to `c012`, each a copy with a GOAL line and a request written for it (the originals stay, as D61 said); 11 have mutants no test can catch (D14, D24), counted as `equivalent` with a note, and task_04's one warning (V053, 48 steps) is accepted. Together they catch 418 of the 419 mutants that can be caught. (5) `docs/corpus-plan.md` is the plan for the other 138: 13 registers and 9 families with quotas (flag 30, summarise 25, reconcile 20, clean 15, rebuild 10, files 12, sheets_formulas 10, find_filter 8, build 20), how a pair is made, and what counts as a gap. Phase 6 writes the requests batch by batch (about 20 each, one PR each) rather than all 150 at once. | The corpus is checked by the same toolchain as everything else, so it cannot go stale or slip below the bar unnoticed, and the quotas show at once where it is thin. |
| D65 | 21 Oct 2026 | **Stage A Phase 6, batch 1: c013 to c032 (20 pairs).** (1) I wrote 20 requests across the plan's families (flag 4, summarise 3, reconcile 3, clean 2, rebuild 1, files 2, sheets_formulas 2, find_filter 1, build 2, plus c020 and c021 in reconcile) and 9 registers, and five helpers (each given four requests and only `vcl/orchestrator_prompt.txt`, not the specs, tests or data) wrote the specs and ran the toolchain themselves. All 20 passed every gate in the end and are stored with `corpus-add`: 18 in `data/verified` and, held out for the benchmark, c022 (reconcile) and c030 (find_filter) in `data/eval`. (2) 12 of the 20 passed first time; 8 needed a fix round (9 failed attempts in all). The failed attempts and their coded messages are kept in `data/repair/attempts/<id>/` as repair seeds for Phase 7, except those of held-out pairs, which are never used for repair. The causes were the fixture rules (a missing `+blank`, a boundary value not in `values(...)`, a first data row that changes nothing), not the language. (3) The pairs catch 911 of the 915 mutants that can be caught; the equivalents are named in each meta.json (a dictionary only `EXISTS` reads, a start row a later SORT hides, a row that cannot be a later duplicate). Three have a survivor that is a real fixture gap (c014, c032 twice) and stay recorded as such. (4) `data/gaps.md` logs what VCL could not say (month arithmetic, reading a fill, text in a `reldates` fixture column, DEDUPE keys that are trimmed, a formula naming a sheet with spaces, FILTER hiding only one value, a TEST that proves a reopened row shows again) and the prompt sentences that misled a helper. The wording fixes wait until the end of Phase 6 so Boss updates the Orchestrator once. (5) The two BUILD pairs (c031, c032) are tools one TASK of about 27 steps could also do, because the request said "one tool" and Example 4 does the same; the next BUILD requests will be larger (separate reusable steps, over 40 steps), and the wording fix for rule 9 and Example 4 is in the gap log. (6) Cost: about 630,000 helper tokens for the batch (about 120,000 per helper), so the remaining 118 pairs are about six more batches. `data/batches/batch_01.json` keeps the batch's requests with their registers, families and set. | The corpus grows only through the same gates as everything else, and every failure is kept as data instead of being lost. Holding out two pairs per batch spreads the benchmark over the families. |
| D66 | 21 Oct 2026 | **Stage A Phase 6, batch 2: c033 to c052 (20 pairs).** (1) The 20 requests (flag 3, summarise 3, reconcile 3, clean 4, files 1, sheets_formulas 2, find_filter 1, build 3, in `data/batches/batch_02.json`) were written and saved first. Six helpers (each given only `vcl/orchestrator_prompt.txt` and its own requests, in a copy of the toolchain with no specs, tests or data) wrote the specs. The first set of helpers was cut off by the session limit after c045 to c048 were stored; a second set wrote the other 16, and I re-ran every pair through `corpus-add` in the repo myself. All 20 are stored: 18 in `data/verified` and, held out for the benchmark, c036 (summarise) and c045 (clean) in `data/eval`. The corpus has 52 of 150 pairs (43 TASKs, 5 BUILDs). (2) The 18 verified pairs: 6 have no kept attempts (c046 to c051; for c050 and c051 the first try passed every gate and the helper only tightened its fixtures, so it is not a failure). 12 keep earlier attempts as repair seeds in `data/repair/attempts/` (15 specs, none from a held-out pair). Ten of those 15 failed a gate (2 on the V262 and V059 fixture rules, 3 on a TEST that failed with R051 because of two wrong row numbers and one blank last row that LASTROW ignores, and 5 on a mutation score under 90%); 5 passed every gate but had fixture gaps the helper closed (c033 try1, c034 try2, c038 try1, c041 try1, c052 try1), so Phase 7 must read each `tryN.txt` to tell "failed" from "passed but weak". I removed from the attempts any file that was the final passing spec. (3) The 20 pairs catch 656 of the 657 mutants that can be caught, and 19 mutants are named equivalent in the meta.json files. I read every equivalence claim against the spec and the survivor list. The kinds: a row counter whose gap rows the following SORT moves to the bottom (c036, c037, c038), a dictionary only `EXISTS` reads (c039, c040, c051, c052), a comparison where equal values change nothing (`>` to `>=` in c043, c050, c051), an `overwrite` in the branch where the key is absent (c050), and c038's late count seeded with 0, where a missing key reads 0 in the interpreter and `ForgeNum(Empty)` is 0 in ForgeLib, so both agree. The one real gap is c039 (`LASTCOL($bom, 1)` to row 2 survives because row 2 is as wide as the header); it stays recorded as a fixture gap, as c014 and c032 did in D65, and is not claimed as equivalent. c043's ASSUME reads "leftover empty rows" as both IDs blank and every other cell blank, so a row with data in other columns is kept (the conservative reading, as CLAUDE.md asks). (4) `data/gaps.md` grew: new language gaps (a fixture column mixing numbers and text, sorting a dictionary, a set, a last-used-row and MAX, DEDUPE keys that are not trimmed, FIND in one column, the latest value per key, ROUND), new prompt sentences that misled a helper (stale must exceed the rows written, +boundary must fit the column rule and match the values() counts, a flag variable that is not a guard, a BUILD callee's discarded count), and a tooling table (`mutate` shows 4 survivors only, plain `mutate` samples while `--snapshot` is exact). The wording fixes still wait until the end of Phase 6 so Boss updates the Orchestrator once. (5) Cost: about 890,000 helper tokens for the 16 pairs of the second set (about 150,000 per helper). The thin spots for batch 3 are the registers wps_pqr (1), dispatch (3), nde (4), itp (4) and welder_quals (4), and the families rebuild (5 of 10), files (4 of 12), sheets_formulas (4 of 10), find_filter (2 of 8) and build (5 of 20). | Same gates as everything else, and the evidence for every equivalent survivor is checked by a second reader instead of trusted. Naming the "passed but weak" attempts keeps the repair seeds honest. |
| D67 | 30 Oct 2026 | Two BUILD rules found while preparing Example 4 (my PR #58, which the parallel session's #59 overtook: it landed Example 4 with `mode=sum`, so 34 of 34, and the switch to 0.5 under the same number D58). Only the rules were missing from main, so only they are ported; the example, its mutation score and the switch stay as #59 made them. (1) Two TASK rules were checked one TASK at a time, so a BUILD could split them over its TASKs, pass its TESTs and still differ in Excel: SET_FORMULA beside INSERT_ROW, DELETE_ROW, DEDUPE or SORT (D43), and FILTER beside SORT (D42). In a 0.5 BUILD both are now errors that name the two TASKs. It is the whole BUILD on any sheet, the conservative reading; both in one TASK stay that TASK's own error. (2) Rule 5's wrong-sheet TEST was not required of a BUILD: when RunHeadless has PRE and a fixture has another sheet, a 0.5 BUILD now needs a TEST that expects `RESULT = -1 AND ERROR_COUNT = 1`, as a TASK does. Example 4 already has one, so no committed spec changes. (3) Not ported: `tests/test_mvp.py` already skips Example 4 by name and compiles it in `test_vcl05.py`, so telling BUILDs by kind would be tidier but changes nothing it proves. Recorded, not built: rule 19's fixture warnings still skip a BUILD; they are warnings, and the mutation score already measures a BUILD's fixtures. | A rule must not stop holding because a task was split into procedures, and a tool that checks its sheet in PRE must be proven to stop on the wrong one. |
| D68 | 30 Oct 2026 | **Item 5, the ATHENA desktop app (Boss: "ATHENA needs a UI where the user can input their request. ATHENA will then take that request and input it in whichever ai is installed on the device (chat gpt codex) and ask for the translated VCL").** Designed in `docs/athena-app.md` from Boss's answers of 30 Oct 2026 (with D69 to D71). (1) A desktop window (Tkinter, Python's built-in) where a person types an Excel request. ATHENA sends the Orchestrator prompt and the request to the AI on the PC and gets back one vcl block or a `# QUESTION:` line; a question is shown, and the answer continues the conversation. (2) Then the same toolchain as today checks, tests and builds the spec. Problems (with their codes) and failed assertions go back to the AI for up to 2 more tries; the person can also edit the spec and Re-check it; the VBA module (.bas) is saved with the exact steps to import it into Excel. (3) The AI is reached through an adapter: the Codex CLI's `codex exec` now, signed in with ChatGPT (the ChatGPT desktop app, which includes Codex since July 2026, can't be driven by another program); a fake AI for the tests; our own model from March 2027 (D31); others later. Codex runs read-only in an empty working folder, gets only text (the prompt, the request, the problems), writes no files and never runs VBA; ATHENA never runs the VBA either. (4) It ships as one ATHENA.exe that GitHub Actions builds on Windows, so a PC needs no Python. (5) Phases, one PR each: 0 this design and these decisions; 1 the engine and `vclc ask`, with the fake and Codex adapters; 2 the window; 3 ATHENA.exe, its self-test and the setup guide; 4 Boss's pilot on his PC; 5 the team version (D71). (6) The Orchestrator prompt doesn't change: Codex gets the same text as the claude.ai Orchestrator, so Boss pastes nothing new. (7) A TASK compiles to a Function that takes sheets, which Alt+F8 can't start, so the compiler gains a starter Sub that passes the real sheet names the person types into ATHENA (still compiler output, lint-clean, D31). Each saved module carries its own ForgeLib, so it is one ATHENA module per workbook, saved with Windows line endings so File > Import works as well as paste. | The front end the AI plan's Stage E always assumed, built now so daily use starts before our own model exists. Every spec it shows is proven by the toolchain, whichever AI wrote it. |
| D69 | 30 Oct 2026 | **What the app changes in the hard constraints (Boss's answers).** (1) ATHENA is no longer fully offline: the request-to-VCL step may use an online AI (Codex, on OpenAI's servers). The validator, interpreter, compiler, ForgeLib and the generated VBA stay offline, and the VBA rules (no HTTP, Shell, ...) don't change. (2) Installs: with IT's approval, the work PC gets ATHENA.exe and the Codex CLI, nothing else; the Excel Trust Center stays as it is. Until IT approves, everything is built and tested in the cloud with the fake AI. (3) Requests: real work requests may be typed into ATHENA (the company allows sending work descriptions to ChatGPT); no file is ever sent. People sign in with personal ChatGPT Plus or Pro, so each one turns off "Improve the model for everyone" in ChatGPT's Data Controls before typing real requests, and ATHENA says so on its first run. (4) The repo is public on GitHub, so it stays synthetic: no real KGC names, figures or customer data in the repo, its tests, specs or corpus, or in Claude's prompts. ATHENA keeps its runs in a data folder outside the repo (a setting), and nothing in it is committed. At first only practice requests with invented data are used (Boss: "No sensitive data will be given to ATHENA initially for practice"). (5) Later, when ATHENA is mature, it moves off GitHub to the company's storage drive (100 GB), where real data may live (D70); every path is a setting, so the move needs no code change. | Boss's decisions. The careful parts keep the public repo clean and send the AI nothing but text. |
| D70 | 30 Oct 2026 | **D25 amended: specs that Codex writes may become training data once the toolchain proves them (Boss's decision).** (1) In-house now also means a spec Codex wrote through ATHENA that passes every corpus gate (valid with no warnings, VCL 0.6 canonical, every TEST passes, lint-clean VBA, at least 90% of the catchable mutants caught; `compiler/vcl_corpus.py`). Its meta.json says `"source": "codex via ATHENA"`, so such pairs can be counted, or left out, later. (2) The rest of D25 stands: our model is designed and trained from zero, with no pre-trained weights, no fine-tuning of someone else's model, no scraped or downloaded code, datasets or prompts, and no retrieval over outside sources. Codex writes data; it is never part of the model. Claude stays the design and build tool. (3) While the repo is public, a Codex pair joins `data/verified/` only from a practice request, through `corpus-add` in a reviewed PR, never automatically: ATHENA offers "Suggest for the corpus" on a proven run and writes a candidate folder in its data folder. (4) When ATHENA lives on the company drive (D69), real requests and their proven specs may become training data there (Boss: "ATHENA can save the KGC's confidential data (like real drawing numbers or client names) into the training repository"); that store is never pushed to GitHub. (5) The held-out set (`data/eval/`) and the benchmark stay as D59 planned. | More proven pairs, faster, without trusting any AI: the toolchain stays the only judge. Keeping the source on every pair, and the real data off GitHub, keeps both choices reversible. |
| D71 | 30 Oct 2026 | **The team version and the order of work.** (1) ATHENA is for a team in the end. Each person runs ATHENA.exe on their own PC with their own Codex CLI and ChatGPT login (a ChatGPT login belongs to one person, so a shared server can't use one). The shared part (the team's history, approved specs, corpus candidates, settings) goes in a shared folder on the company storage drive, which every copy of ATHENA reads and writes; a server program waits until a shared folder is not enough. (2) Order: Boss's PC first, the team version next. (3) The app comes before the rest of Stage A: corpus batch 3 (D66's next step) resumes after the app's first usable version, and practice runs proven through ATHENA can feed it (D70). (4) The parallel Claude session that built Stage A is gone; this session is the only one working on the repo. | Boss's answers. One user first finds the problems cheaply, and a shared folder fits the company drive Boss named without a server to run. |
| D72 | 31 Oct 2026 | **Item 5 Phase 1: the ATHENA engine and `vclc ask` (`compiler/athena_engine.py`, `compiler/athena_ai.py`, the starter macro in `compiler/vcl_codegen.py`).** (1) The prompt goes to Codex on stdin, not in AGENTS.md, a change to the design: Codex reads AGENTS.md only up to `project_doc_max_bytes` (32 KiB by default, as far as I know; to be checked on Boss's PC), and the prompt is 48 KB, so its end (Examples 3 and 4 and the final check) would be cut off. AGENTS.md now holds only a short note: run no commands, write no files. The default command is `codex exec --sandbox read-only --skip-git-repo-check --output-last-message {out} -`: `--skip-git-repo-check` because the working folder is not a git repo, and `-` reads the message from stdin. It is `codex_command` in settings.json, `vclc ask --check-ai` checks every flag against `codex exec --help`, and the program is found with `shutil.which`, which also finds `codex.cmd` on Windows. (2) Reading a reply follows the design: the one vcl code block (the tag in any case), else the whole reply when it starts with `VCL` or `# QUESTION:`; text outside the block is kept for the log. A new code prefix, K (ATHENA engine), covers the replies that can't be used: K001 more than one vcl block, K002 an empty block, K003 no block; and K004, a question given to the prover. A reply that can't be used counts as a try and goes back to the AI with its code. (3) Bounds: 3 tries by the AI (the first spec and 2 more, D68). A question is not a try, but a 4th question ends the run, and the person puts the details in the request. The attempt shown is the latest proven one; otherwise the one that got furthest (a failing TEST beats a spec that doesn't check), then the one with fewer problems, then the later one. (4) The pipeline stops at the first stage that fails, as `vclc all` does. A spec with a failing TEST is not compiled, so ATHENA never offers VBA that isn't proven. Only errors and failing TESTs go back to the AI, as the design says; warnings are shown. Compile and lint messages stay uncoded, as in vclc. (5) The starter macro (`starter_sub`) passes Worksheet arguments (`ThisWorkbook.Worksheets("<name>")`, a name `sheet_name_ok` accepts) and String, Long, Double and Boolean values. It refuses any other argument type, and a Function with an object result, with a message to call the procedure from one's own macro. Values must be plain ASCII (a .bas holds no other characters) and at most 255 characters. The starter clears ForgeLog, runs the procedure, and shows its result, or the log when anything was logged. Its own error handler logs the error and names the sheets to check. A Sub without arguments needs no starter, and a BUILD starts with its own modMain.Run. (6) The .bas is named `modAthena<name>` (31 characters at most), with an `Attribute VB_Name` line and Windows line endings, and is written only for a proven spec. The import steps tell the person to try it on a copy of the workbook first. Without the sheet names, `vclc ask` saves the module without a starter and says so. (7) The data folder (default `Documents/ATHENA`) is refused inside the repo (D69). settings.json holds only `ai`, `codex_command` and `codex_timeout` (300 seconds), and an unknown key is an error. (8) Not in this phase: "Suggest for the corpus" waits for the window (Phase 2), where its button lives; the gates it needs already exist (`vclc corpus-add`). | The same toolchain judges every spec, every path is tested with the fake AI, and wherever the design left a gap I took the conservative choice. |
| D73 | 31 Oct 2026 | **Every reference file checked against the decisions (Boss: "do all our reference files in the repo reflect our decisions and plan? make changes according to your recommendations").** (1) The roadmap .docx keeps its phase list as the plan of 14 Oct 2026, and gains an "Update, 31 October 2026" paragraph under its Roadmap heading rather than a rewrite: Gate 0 is met. The current order of work is in CLAUDE.md and `docs/vcl-mvp-plan.md`. Phase 1 was done another way (the compiler and ForgeLib write the VBA, the reference interpreter proves every spec without Excel, and the Excel batch runner, PR #4, is deferred). Phase 2's dataset factory is Stage A. The ATHENA app comes first (D71). The roadmap picture still shows a base model and fine-tuning, which D25 rules out; the paragraph says so, because the picture can't be edited as text. Its PC table now lists desktop Excel 2016, the version every macro targets, not "Microsoft 365 or 2021+". (2) The three items `docs/athena-app.md` listed as out of date are fixed. `data/gaps.md` said plain `mutate` samples; it doesn't (c036 scores 35 of 37 on every run and every date), and the note now says how plain mode and `--snapshot` differ. R028 and the compiler's two NOTE messages no longer say "the local model": they say a spec with a NOTE goes back to Claude or Boss (D31). R028 keeps its code, as D60 allows for a reworded message. (3) CLAUDE.md and README say Gate 0 is met and where the current order of work lives. The MVP plan's limits now cover VCL 0.6 and BUILDs, and its corpus item gives its status. The context file gets the right decision range, the vclc commands, the files CI keeps current, the 52 corpus pairs, the installs D69 allows, and a glossary entry for ATHENA. (4) Left as they are: the progress logs (history, true when written), and the Orchestrator prompt's "an offline VBA code generator" (the generator is still offline, D69, and changing the prompt would make Boss paste it again). | The repo is the source of truth only if its reference files agree with the decisions. Annotating the roadmap, instead of rewriting it, keeps the original plan readable next to what changed. |
| D74 | 31 Oct 2026 | **The ATHENA window comes before everything else, as a four-step wizard (Boss: "let the ATHENA UI take priority before other phases ... plan how the UI should look like and its functionality with codex").** (1) Order: the window (item 5 Phase 2) is the top priority, and nothing else starts until it is done. Phase 3 (ATHENA.exe and the guide) follows at once, because the window is no use to Boss until it runs on his PC. Then the pilot (Phase 4) once IT approves. Corpus batch 3 and the rest of Stage A resume after Phase 3 and may run while the pilot waits for IT. The team version (Phase 5) follows the pilot. March 2027 onward is unchanged. (2) Boss's three choices, asked in plan mode: a step-by-step wizard (1 Ask, 2 Questions, 3 Review, 4 Save) rather than two panes or tabs; screenshots of each window state in every window PR, with no live demo; and the recipe (the VCL) hidden behind a "Show the recipe (advanced)" setting, off by default. (3) The design, in `docs/athena-app.md` section 2. Review shows the GOAL, ASSUME and MODIFIES lines in words, and Save stays off until the recipe is proven and the person ticks "I checked these assumptions". Save asks for the real sheet names, with the practice names from the TESTs as hints, and offers the import steps. A working panel shows each step and try, with Cancel, which stops Codex. A first-run checklist (Codex found, its flags, an optional one-call test, the Data Controls tick, the data folder, the practice-only tick) gates Ask Codex. Ask for a change, an answer, and Ask Codex to fix are each a new turn with 3 tries; a question is not a try. Codex errors are shown in plain words with Try again. (4) The window holds no logic: `app/athena_controller.py` is the wizard's state machine, tested without a display, with engine work on a worker thread and events on a queue. The engine gains a progress callback, cancel, a follow-up turn, a fix turn, a plain-words summary, sheet hints and five settings keys. `--smoke` runs one fake request through all four steps, in CI under a virtual display, and later as ATHENA.exe's self-test. (5) PRs, one at a time: 2.0 this design (docs only), 2a the engine hooks and the controller, 2b the window, 2c the checklist, Settings (with the Recipe window), History and Help, and 2d Suggest for the corpus. | Boss's priority and choices. A wizard puts one decision on each screen for non-technical colleagues, and the assumptions tick makes the person read what the macro assumes before saving it. Keeping the logic in a controller lets every path be tested in the cloud, where there is no screen. |
| D75 | 31 Oct 2026 | **Item 5 Phase 2a: the engine hooks and the wizard's controller (`app/athena_controller.py`).** (1) Turns: the request, an answer, a change (`Run.follow_up`), an edited spec (`Run.recheck`), and an edited spec sent back to the AI (`Run.fix`) each start a turn with its own 3 tries. This refines D72, where an answer continued the request's tries. What the run shows, and what Save writes, is the best attempt of the latest turn: when a change fails, the earlier proven recipe is not offered (the conservative reading). `Run.fix` first proves the edit as it is, and calls the AI only when it is not proven. (2) Cancel: Codex now runs through `subprocess.Popen`, so `cancel()` kills it from the window's thread, and the call ends with AiError "cancelled". Writing the tests showed that a Cancel pressed just as a turn started could be lost, because the engine cleared the flag at the start of the turn. Now only `Run.ready()` clears it, and the controller calls it on the window's thread before starting any work. (3) When the AI gives no reply, or Cancel is pressed, the wizard goes back to the step the work started on, with the reason and Try again, instead of a NO REPLY banner on Review. A Review banner is only ever PROVEN or NOT PROVEN, so it always describes a recipe. (4) The plain words: `summary` gives the first GOAL, a BUILD's other GOALs as its steps, the ASSUME lines, and the MODIFIES lines in words (for a BUILD, those of modMain.RunHeadless, D49). Writing the tests also caught `change_words` matching MODIFIES only from the start, which called fills and files changes "anything on the sheet"; it now matches the whole line. `sheet_hints` gives the practice sheet names of the first TEST; `plain_result` gives each try in words. (5) Settings: `show_recipe`, `measure_strength`, the checklist's two ticks and `macro_folder`, checked by type, with `codex_timeout` from 10 to 3600 seconds. `save_settings` writes only known keys. With Show the recipe off, the controller refuses Re-check and Ask Codex to fix. (6) Save writes the module to the place the person chose (default `<data folder>/macros`) as well as to the run folder, and refuses a sheet name or value the starter macro would refuse, in words ("It must be a sheet name Excel allows ..."). History lists the runs in the data folder, and "Use again" proves a past run's shown recipe in a new run with no AI call. (7) The controller holds the steps, the step bar (Questions shown as skipped when Codex asked none), the working panel's lines and the Codex call count, with engine work on a worker thread and events on a queue. 15 controller tests and 14 engine tests cover every path with the fake AI, including a threaded Cancel. | Each person action gets a fresh, bounded set of tries, the window can always stop Codex, and nothing older or unproven slips into Save. |
| D76 | 31 Oct 2026 | **Item 5 Phase 2b: the wizard window (`app/athena_app.py`).** (1) The window follows `docs/athena-app.md` section 2: the step bar, Ask, Questions, Review (a scrolling page), Save, the working panel with Cancel, and Back and the main action in the footer. It holds no logic and reads the controller's events every 100 ms. It uses the "vista" theme on Windows and "clam" elsewhere, with Segoe UI or the nearest available font, and sharp text on scaled Windows displays. (2) The first-run checklist moves from 2c into 2b, because without it Ask stays locked and the window could not be used. 2c keeps Settings, History, Help, the Recipe window, the one-call Codex test, and Codex errors in plain words. (3) Try again on NOT PROVEN starts the same request afresh as a new run (`Controller.again`); "Change my request" goes back to Ask with the request in the box. Changing the request asks before starting a new one, and starting a new request before saving asks too. (4) The screenshots for Boss, taken under a virtual display with the practice AI, caught two things the tests did not, both fixed. The Save step forgot the typed sheet name after a save, because showing the step again rebuilt its fields; the window now keeps what was typed. The AI's name read "The practice AI" in mid-sentence; now `ai_label` is "Codex" or "the practice AI", and `ai_title` starts a sentence. The plain words also improved: a change now names the sheet as the Save step does, with the practice name the TESTs used ('anything on the sheet called "ws" in the recipe (Orders in the practice tests)'), and `sheet_hints` covers a BUILD through its modMain.RunHeadless. (5) `--smoke` drives the window as a person would: the checklist, a request, the question, the assumptions tick, the sheet name and Save. It exits 0 only when the module is saved, and gives up after 60 seconds. CI runs it under `xvfb-run` after checking that Tk is there; `tests/test_athena_app.py` runs it locally where Tk and a display exist. | The window is usable end to end with the practice AI, CI proves it on every change, and looking at it caught what the unit tests could not. |
| D77 | 1 Nov 2026 | **Item 5 Phase 2c: Settings, the Recipe window, History, Help, Test Codex and Codex problems in plain words (`app/athena_dialogs.py`).** (1) The dialogs follow `docs/athena-app.md` section 2. The window gets History, Settings and Help buttons, which are off while work runs, and its version moves to 0.3. (2) The data folder is shown in Settings, not changed there: `settings.json` lives inside it, so it cannot name another one. Moving it is `--data DIR` for now, and the team version (Phase 5) designs its own shared folder. This is the conservative reading of the design's "[Change...]". (3) Test Codex is `CodexAI.ping()`: the same command line with only "Reply with the single word OK. Do nothing else." on stdin, so it costs one short call and sends no Orchestrator prompt. It is in the first-run checklist (Codex only, optional) and in Settings, and shows "answered, so it is installed and signed in", or the problem in plain words. (4) `plain_error` turns the adapter's messages into a sentence and a next step, and the window shows the adapter's own text below as "Details". The adapter adds "(is it signed in? run `codex login`)" to every exit-code message, so only what Codex itself said counts as evidence of a login problem; otherwise the person would be told to sign in for a full disk. (5) Found while taking the screenshots: the first-run checklist ran `codex exec --help` on the window's own thread with the 5-minute Codex limit, so a Codex that is slow to start (a locked-down PC, an antivirus scan) would have frozen the window, against the rule that it never freezes. Looking for Codex now runs on the worker thread, with a 30-second limit, and the dialog shows "Looking for Codex..." until the controller reports. Test Codex, the checklist and a request share one flag, so only one call to the AI runs at a time. (6) Settings are checked as a whole and saved all or none, refused while work runs, and the Codex time limit (10 to 3600 seconds) and command line reach the live adapter, so no restart is needed. The command line is one part per line, must keep `{out}`, and has Reset to default. (7) The Recipe window exists only with Show the recipe on: Review offers [Show the recipe] when proven and [Edit the recipe] when not. It has the recipe with line numbers, the problems (clicking one goes to its line, tinted), Re-check, Tidy layout and Ask Codex to fix, and reloads when the work ends. (8) History lists the runs in words (Proven, Not proven, No reply from the AI, ...), shows the report of the selected one, and [Use this macro again] proves its shown recipe in a new run with no AI call, then goes to Review. A run shows the status of its latest turn. Open the folder exists on Windows only. (9) `--smoke` now takes 13 steps: it also opens Settings (turns on Show the recipe, tests the AI, saves), re-checks in the Recipe window, opens History with its report and Help. A failed step ends the run at once and says which. | The window is complete for daily use, a missing, signed-out or slow Codex is explained in words, nothing can freeze the window, and CI opens every dialog on every change. |
| D78 | 1 Nov 2026 | **Item 5 Phase 2d: Suggest for the corpus (`vcl_corpus.make_candidate`, `Run.suggest`, the window's button).** (1) A proven run can be offered as a corpus candidate from Review and from Save. The candidate goes through the same gates as `vclc corpus-add`: valid with no warnings, VCL 0.6 in canonical layout, every TEST passing, a lint-clean build, and tests that catch at least 90% of the mutants that can be caught. `check_item` gains `classified=False`, which skips only the register and family checks, because the window cannot ask which of 13 registers and 9 families a request is: they are chosen when the candidate is added to `data/`. The default is unchanged, and `vclc corpus` still reports every pair sound. (2) It is written to `<data folder>\corpus_candidates\<run name>\` with the three files a pair has, and never to the repo's `data/`; nothing is kept when a gate fails. The run name is its id, and a run can be suggested once. (3) The window asks first: "Do this only if the request used invented data." Only practice requests may join the corpus while the repo is public (D70), and the person is the one who knows. The controller refuses without that answer. (4) The request kept is what the person typed, then "Details: ..." lines for each answer and change, because the recipe depends on them. `source` is "<AI> via ATHENA" (so "codex via ATHENA" for Codex, as D70 says), with ", edited by hand" when the proven recipe was the person's own edit, so those can be counted or left out. (5) Equivalent mutants are not claimed: `equivalent` is 0, so a recipe whose tests can't reach 90% without a note is refused, with the surviving mutants listed, and the person can still ask for a change. This is the conservative choice; a reviewer can add the note when adding the pair. (6) Measuring takes seconds to minutes, so it runs on the worker thread, with the window saying so, and nothing else starts until it ends. Refusals are shown in words (file names become "the request" and "the recipe"). (7) A candidate reaches `data/verified/` only through `corpus-add` in a reviewed PR, with `--registers`, `--family` and `--source`; a test does exactly that, against a temporary folder, to show a candidate passes the full gates once classified. (8) `--smoke` now makes a candidate in the window and checks its three files. | More proven pairs from daily use, judged by the same toolchain as every other pair, with a person confirming the request is invented, and nothing reaching the public repo except through a reviewed PR. |
| D79 | 1 Nov 2026 | **Item 5 Phase 3: ATHENA.exe, its self-test, the release and the guide (`packaging/athena.spec`, `.github/workflows/build-exe.yml`, `compiler/resources.py`, `docs/athena-app-guide.md`).** (1) PyInstaller, one file with no console window and no packer (a packer makes antivirus tools more suspicious). The build tools are pinned with their Windows hashes in `requirements-build.txt` (pyinstaller 6.19.0, its hooks 2026.4, and the five packages it needs on Windows with Python 3.11) and installed only by the build job, never by ATHENA. (2) Finding data files: the code counted parent folders from its own file, which is wrong inside the exe. `compiler/resources.py` gives `ROOT`, the repo from a checkout and PyInstaller's unpacking folder inside the exe, and the grammar, ForgeLib, the Orchestrator prompt and the self-test's recipe are looked up from it. The spec bundles exactly those files under their repo names, and a test fails if the code reads a data file the spec doesn't bundle. The code adds `vcl/` and `compiler/` to `sys.path` at run time, which the build can't see, so the spec lists them as `pathex`. (3) The self-test is the window's `--smoke`, now also `--self-test`, with `--log FILE` because a window with no console has nowhere to print: its result goes to the log and its exit code. `--version` says the version. A startup or run failure is written to `crash.log` in the data folder and shown in a box, never silent. The version is 0.4. (4) The workflow builds on Windows for any pull request or push to main that touches what goes into the exe, runs `ATHENA.exe --self-test`, and keeps the exe and its SHA-256 as an artifact. A release is published only by a manual run with "release" ticked, from main, in a separate job that alone has write permission; its notes say the file is unsigned, give the checksum and the commit, and link the guide. (5) Checked before the first Windows run: the same spec builds on Linux, and that binary passes the full self-test from a folder outside the repo, which found no missing file or module. That proves the bundling, not Windows itself. (6) The guide has exact clicks and a ready message for IT (what the exe does and does not do: no network connection of its own, writes only to `Documents\ATHENA` and its unpacking folder). It points to OpenAI's own instructions for installing the Codex CLI instead of copying steps I could not check, and gives the checks that show the install worked. (7) Not in this phase: signing the exe (it would need a certificate, which is a spending decision for Boss), and a folder build instead of one file; both are the fallbacks if IT or antivirus objects. | The window reaches Boss's PC as one file that GitHub has built and tested on Windows, with a guide he can follow, and the things only his PC can show are what the pilot (Phase 4) is for. |
| D80 | 2 Nov 2026 | **ATHENA checked against the real Codex CLI, before the pilot (`compiler/athena_ai.py`, `app/athena_controller.py`, `tests/test_codex_process.py`, `tests/test_codex_live.py`, the `codex-check` job in `.github/workflows/build-exe.yml`).** Boss asked whether the MVP is ready: it was built but never run against the real Codex, so I installed the Codex CLI (npm `@openai/codex@0.166.0`) in my scratch folder, never in the repo, signed out, and ran ATHENA against it. (1) What was right: every flag in the command line is in `codex exec --help`, and `-` reads the message from stdin. (2) Signed out, `codex exec` does not stop: it tries to reach OpenAI anyway. `codex login status` answers at once and offline ("Not logged in", exit code 1; exit code 0 when an account or key is set), so ATHENA asks it before its first call, remembers only a yes, and says "Codex isn't signed in" in a tenth of a second. The first-run checklist gets a third tick, "Codex is signed in" (a question mark when an older Codex can't say; then ATHENA carries on). (3) When Codex can't reach OpenAI (no network, or a proxy or firewall refuses it), it retries five times, prints "Reconnecting... waiting for network" and waits for ever, so ATHENA sat out its 5-minute limit with no explanation. ATHENA now reads Codex's messages as they come and stops it at that line, about 13 seconds in, with "Codex can't reach OpenAI over the internet... IT may need to let Codex through the firewall or proxy". Stopping at once is the conservative choice: a person told promptly can press Try again, while a hidden wait looks like a hang. (4) On Windows npm starts Codex as codex.cmd, which starts node, which starts codex.exe (its launcher replaces itself only on Linux and macOS). Killing the first process alone left codex.exe running and holding ATHENA's pipes, so Cancel or the time limit could have hung the worker. ATHENA now stops the whole tree with Windows' own `taskkill /F /T` (by its full path in System32), then the process itself, and never waits more than 10 seconds for pipes to close. Cancel only signals; the worker does the stopping. (5) `--ephemeral` joins the command line: Codex then keeps no copy of the conversation in its own folder, ATHENA's run folder being the one record (checked: no session file). (6) Tests: the fakes now stand in for a streaming process; `tests/test_codex_process.py` runs a real stand-in `codex` (on Windows a codex.cmd that starts Python, which starts a child) for a 200 KB message, signed out, offline, the time limit and Cancel, checking on Windows that the child is gone; `tests/test_codex_live.py` runs only with `ATHENA_LIVE_CODEX=1`. The new Windows job installs the same pinned Codex with npm, runs both, and a release now needs it green. It never signs in and never sends a request to OpenAI. (7) Not checked, because it needs an account: Codex's real reply to the Orchestrator prompt, and what an expired sign-in prints (the old exit-code words still catch login and 401 messages). That is the pilot's job. The version is 0.5, released after the next PR. | A real Codex showed three ways ATHENA would have failed on Boss's first try (a silent 5-minute wait when signed out or offline, and a Cancel that could hang on Windows); each now fails fast in plain words, and CI keeps checking it against the real program on Windows. |
| D81 | 2 Nov 2026 | **The practice run: practice data and a check of Excel's answers, in one click (`compiler/vcl_pilot.py`, `compiler/athena_engine.py`, `app/athena_controller.py`, `app/athena_app.py`, `app/athena_dialogs.py`, `docs/athena-app-guide.md`).** Boss's guide made him build a practice workbook by hand, and gave him nothing to compare Excel's result with. Save now also writes `<module>_practice.bas` beside the macro: the Excel pilot of D35, reused for any proven TASK, with its own macro `TryOnPracticeData`. In a new, empty workbook it builds the practice data of every TEST (the generator the tests used), runs the macro as the TEST does, and writes RESULT, ERROR_COUNT, every cell value and fill, and the sandbox files to the sheet ForgePilot. Boss pastes column A into the new Check a practice run window, and ATHENA runs `vcl_pilot.check` on Excel's own date: a green tick, or the differences and a warning not to use the macro on real data. The paste and the verdict stay in the run folder and the report. (1) **Safety guard.** `FixtureSheet` empties a sheet with the same name, so the practice run starts only in a workbook that holds nothing else: it refuses, changing nothing, if any sheet has a value or anything beyond A1, unless the sheet is the pilot's own. The sheet ForgePilot counts only if its first line is the pilot's `PILOT n spec(s)` marker; practice sheets count only once such a ForgePilot shows that an earlier run made them; ForgeSelfTest is left alone (the pilot never builds it), so the documented self-test-then-pilot flow still works. It never opens, adds or saves a workbook (the person makes the new one; the lint bans Workbooks.Open and SaveAs). The same guard now protects the repo's own `ForgePilotRun` (`dist/forge_pilot.bas` regenerated). (2) **What gets one.** Every TASK that only touches the sheets, text, numbers and folders its TESTs hand it: 57 of the 59 single macros we have (the 12 committed and the corpus's 47), all lint-clean. **What does not**, in plain words on the Save step and in the report: a BUILD, and a macro whose TEST gives it a whole workbook (c028 and c048; ADD_SHEET and COPY_SHEET need a Workbook argument, so this is the whole class of macros that add sheets) or that names THIS_BOOK, ACTIVE_BOOK, ACTIVE_SHEET, SHEETS, SHEET, SHEET_EXISTS, ADD_SHEET or COPY_SHEET in an OP. The practice workbook holds sheets of its own (ForgePilot, the empty first sheet, the sheets of another TEST), which such a macro could notice, and the pilot reports only the TEST's own sheets; supporting them would need a new workbook for each TEST and a report of added sheets, which is a later PR. They keep the "try it on a copy of your workbook" steps. Building the practice run can never stop Save: any failure is caught and recorded as the reason. (3) **What the check compares:** the results, the error counts, every non-empty cell value and fill colour, and the files (D35). It does not compare number formats, hidden rows or column widths, and the green message says only what is compared. (4) Reading my own diff found that Excel pastes a cell holding a double quote wrapped in quotes with the quote doubled, which would show as a false difference: `vcl_pilot.unquote` undoes it for a line that begins with a quote, which no line the pilot writes does. (5) The pilot imported `vcl_selftest`, which imports `tests/`, which ATHENA.exe does not contain (the packaging test caught it), so `vba_text` moved to `vcl_fixtures` and `vcl_selftest` re-exports it. (6) Not run in real Excel: the practice VBA is lint-clean and its expected lines come from the interpreter, but nothing has run it in Excel, like all ATHENA output. The pilot (Phase 4) is how that gets found out, safely, with a comparison. Version 0.5. | Boss no longer builds practice data by hand, a macro is tried on made-up data before any real workbook, and the comparison stops the real-data step if Excel disagrees with the tests; where the comparison can't be trusted (whole workbooks, BUILDs) it says so instead of guessing. |
| D82 | 3 Nov 2026 | **Stage A Phase 6, batch 3: c053 to c072 (20 pairs).** (1) I wrote the 20 requests and saved them first (`data/batches/batch_03.json`; flag 4, summarise 3, reconcile 2, clean 2, rebuild 2, files 2, sheets_formulas 1, find_filter 2, build 2; registers wps_pqr, dispatch, nde, itp, welder_quals and material_certs first, the thin spots of D66). Six helpers, each given only `vcl/orchestrator_prompt.txt` and its own requests in a copy of the toolchain with no specs, tests or data, wrote the specs and ran the toolchain; I re-ran every pair through `corpus-add` in the repo myself. All 20 are stored: 18 in `data/verified` and, held out for the benchmark, c056 (flag, weld_log) and c065 (rebuild, grn) in `data/eval`, which keep no attempts. The corpus has 72 of 150 pairs (66 verified, 6 held out; 59 TASKs and 7 BUILDs verified), and the whole corpus re-checks clean, mutation included. (2) Only 7 of the 20 passed first time (12 of 20 in batches 1 and 2); 11 needed a second try and 2 (c059, c071) a third. 14 earlier tries are kept in `data/repair/attempts/` (12 pairs: 13 that failed a gate and c072's try 1, which passed every gate but was weak, so Phase 7 must still read each `tryN.txt`). The 15 failed attempts, with the 2 of held-out pairs: 8 on fixture rules (V059 four times, V055, V057, V262, V253), 5 under the 90% mutation floor (c056 83.3%, c059 87.5%, c061 86.2%, c064 88.9%, c071 89.0%; each closed by a better fixture, never by a weaker test) and 2 failing TESTs (c065: `<` on text-typed numbers; c071: the helper's own arithmetic slip). (3) The 20 pairs catch 638 of 638 catchable mutants, and 21 mutants are named equivalent in 10 `meta.json` files. I read every claim against its spec: 10 are a row counter's start or step whose gap rows the following SORT moves to the bottom (c058, c059, c064, c070, c071, c072), 6 an unread dictionary value that only EXISTS reads (c060, c061, c071), 3 a guard before a SORT that differs only for zero or one row (c059, c065) and 2 a DICT_GET seed of 0 where a missing key reads 0 (c057). None hides a fixture gap; the real gaps the helpers found (an unchanged first loop row, `LASTCOL($ws, 1)`) they closed with fixtures. (4) c071 (74 steps) and c072 (64 steps) are the larger BUILDs that D65 asked for: separate TASKs joined by CALL, each of them over 40 steps if done as one TASK. Rule 9 against "a tool, started with one macro" is still ambiguous (the helpers decided by size). (5) `data/gaps.md` grew by 22 language gaps, 56 wording problems and 3 tooling notes. The new language gaps: an output sheet can't be created on a first run and rebuilt on later ones (rule 22), so every request that said "a ... sheet" became an argument ASSUMEd to exist (c057, c058, c059, c061, c064, c065, c070, c071, c072); WRITE_TEXT never overwrites, so a text file can go stale (c067); no way to copy a number format (c061, c064); a numeric fixture column can't hold text and a date column can't hold text dates (c063, c065); a Function can't read row visibility (c069); a formula's text can't call COL (c068). The prompt problem to fix first: `<`, `>`, `<=` and `>=` compare text-typed numbers as text even after IS_NUMBER, and nothing says so (c065). Others: the prompt never mentions the 90% floor or the corpus gate; V059 is worded as once per spec but is every FIXTURE sheet (six helpers); rule 17 gives no answer to "tell me" (nine pairs). The wording fixes still wait until the end of Phase 6 so Boss updates the Orchestrator once. (6) Cost and pacing: about 1.1 million helper tokens by the completion notices (about 185,000 a helper; batches 1 and 2 were about 630,000 and 890,000), more because the BUILDs were larger and three helpers were cut off. The first three helpers (h1, h2, h3) ran together beside this long session and stopped on the account's 5-hour usage limit after about ten minutes on 2 Nov; their files were saved and I resumed them with `SendMessage` on 3 Nov (two had only a final check left, one had drafts only), then ran the last three two at a time. The conservative choice from now on is at most two helpers at once, so the remaining 78 pairs (about four batches) take longer but stay inside the limit. (7) The thin spots for batch 4 (`vclc corpus --report`): build 7 of 20, flag 14 of 30, summarise 10 of 25, reconcile 11 of 20, clean 8 of 15 and files 6 of 12; registers consumables and wps_pqr (5 each), then bom, calibration, job_tracker and material_certs (6 each). `data/batches/batch_03.json` keeps the requests with their registers, families and sets. | The corpus grows only through the same gates as everything else, every failure and every doubt about the prompt is kept as data, and a usage limit costs time instead of work because every helper's files are saved and resumable. |
| D83 | 7 Nov 2026 | **OpenAI Codex as a second assistant, with `AGENTS.md` and a context zip (Boss's decision).** Boss asked for ATHENA in a zip with the project's purpose, progress and VCL, so that Codex has the full context, and chose (AskUserQuestion, 7 Nov 2026) all three jobs for Codex (advice and second opinions, practising VCL, helping build ATHENA's code), the Codex app or CLI on his personal PC, everything plus ATHENA.exe in the zip, and one zip now. (1) `AGENTS.md` at the root is the file Codex reads first in a project (by default only its first 32 KB, which a test keeps it under). It sends Codex to `CLAUDE.md`, the one standing brief, so the rules never drift apart, and adds only Codex's own rules; a test checks that every file it names exists. (2) Helping build changes a standing rule (Claude was the only build tool and one session works on the repo), so, conservatively: Codex never commits, pushes or opens a pull request. It puts each changed file in `codex_changes/` at its project path with a `NOTE.md` (what, why, the snapshot commit, the checks it ran), Boss sends that folder to Claude Code, and Claude reviews it, runs every check, opens the PR and merges when CI is green. Claude stays the only one who commits. (3) Recipes Codex writes outside ATHENA are practice only; they become training data only through ATHENA's Suggest for the corpus and the corpus gates (D70 read conservatively), and Codex never adds to `data/` or touches `data/eval/`. D25 is unchanged: Codex is a tool, never part of our model. (4) `vclc` now expands a wildcard such as `specs\*.vcl` itself, as the validator already did, because Windows cmd and PowerShell pass it through unexpanded and `AGENTS.md` gives Codex the standard check commands for Windows. (5) The zip is a snapshot of `main` (`git archive`, so no git history and nothing untracked), plus `ATHENA.exe` from the release with its SHA-256 checked, a `START HERE.txt` for Boss and a `SNAPSHOT.txt` with the commit; it is checked by unzipping it into a clean folder and running `vclc all` from there. It goes stale as `main` moves on, so Boss asks for a fresh one after big changes. | Codex gets the whole context the safe way: one set of rules, nothing it writes reaches the repo or the training data without the same checks and review as everything else, and the repo has one committer. |
| D84 | 14 Nov 2026 | **A published ATHENA.exe can be checked on Windows (`.github/workflows/check-release-exe.yml`).** Boss sent the ATHENA.exe he had downloaded and asked whether it works. A Windows program can't run in the cloud container, and `build-exe.yml` only tests an exe it has just built, so (1) I compared his file with the release: it is the published 0.5, byte for byte (SHA-256 `90478b1d…e64c705`, 14,495,177 bytes); (2) I ran `build-exe.yml` by hand on `main` with "release" unticked: the fresh build, its self-test and the `codex-check` job passed and nothing was published; (3) I added `check-release-exe.yml`, which on a clean Windows machine downloads ATHENA.exe from a release (default `kronos-v0.5`), compares its SHA-256 with the release's own checksum file and runs `--self-test`. It builds and publishes nothing (`contents: read`), takes the tag only as an environment variable, and runs by hand or on a pull request that changes it. Its first run, on the published 0.5, printed `smoke: OK, all four steps, the saved module, a practice run, every dialog and a corpus candidate`. What it does not prove is unchanged: Codex's real reply and a macro in real Excel wait for the pilot. `tests/test_packaging.py` checks the workflow only reads a release. | The conservative way to answer "does my exe work" is to test the exact published bytes, not a rebuild, and to keep the check as a button so the next release gets the same answer. |
| D85 | 14 Nov 2026 | **Stage A Phase 6, batch 4: c073 to c092, 19 of the 20 stored; c074 did not pass.** (1) I wrote the 20 requests and saved them first (`data/batches/batch_04.json`; build 5, flag 5, summarise 4, reconcile 2, clean 2, files 2; registers consumables and wps_pqr five each, then bom, calibration, job_tracker and material_certs, the thin spots of D82). Six helpers, two at a time (D82), each given only `vcl/orchestrator_prompt.txt` and its own requests in a copy of the toolchain with no specs, tests or data, wrote the specs; I re-ran every pair through `corpus-add` in the repo myself. 19 are stored: 17 in `data/verified` and, held out for the benchmark, c087 (files, material_certs) and c089 (build, bom and job_tracker) in `data/eval`: the first held-out files pair and the first held-out BUILD, on registers that had none. The corpus has 91 of 150 pairs (83 verified, 8 held out; 72 TASKs and 11 BUILDs verified), and the whole corpus re-checks clean. (2) **c074 is not stored.** Its three tries failed: a text value in an `int()` fixture column, then its TESTs (`<=` compares two numbers typed as text as text, even after IS_NUMBER: the prompt problem D82 named as the first to fix), then a `values()` count slip that stopped try 3 before its real change, a comparison through a subtraction, could run. c089 met the same problem on its first try and proved that the subtraction form works. The conservative choice was no fourth try: the plan allows two repair rounds, and a pair stored after extra help would overstate what the prompt alone teaches. Its request stays in `batch_04.json`, its three tries with their outputs are kept in `data/repair/attempts/c074` as failures with no fix yet, and it returns in batch 5. (3) 9 of the 20 passed first time, 6 on the second try and 4 on the third. 11 tries failed a gate, the 4 of c074 and c089's first among them: 6 on FIXTURE rules the formatter enforces (5 a text value in an `int()`, `num()` or `dates()` column, 1 the count slip), 3 on fixture warnings (V059 twice, V055 once) and 2 on a failing TEST, both the text-number comparison. None was under the 90% floor, because (4) this batch's helpers had one command for the corpus gates that lists every surviving mutant (`gate.py`, kept outside the repo), and were told to close every survivor that could change a result even after a pass. Six tries passed every gate but were weak (c082 try 2, c083 try 2, c088 try 1, c090 tries 1 and 2, c092 try 1: a `LASTCOL($ws, 1)` argument three times, a loop start twice, a `mode=sum` once); each was closed by a better fixture and never by a weaker test. `data/repair/attempts/` keeps 13 earlier tries of 9 stored pairs (7 that failed a gate, 6 passed but weak, so Phase 7 must still read each `tryN.txt`) and the 3 of c074. (5) The 19 pairs catch 785 of 785 catchable mutants, and 31 mutants are named equivalent in 11 `meta.json` files. I read every claim against its spec: 20 are a row counter's start or step whose gap rows the following SORT moves to the bottom (c078, c080, c088, c089, c090, c091, c092); 6 the mode or value of a dictionary that is only a set (c082, c089, c091); and one each of: a stored text only ever compared with "Fail" (c092), a blank-supplier SKIP_IF whose empty key the SORT hides (c091, on a fixture row that reaches it), a `LET(expired, 0)` the prompt's Example 1 teaches (c073), a seed of 0 where a missing key reads 0 (c081, as c038 and c057) and `found > 0` against `found > 1` where found is 0 or at least 2 (c087). None hides a fixture gap. (6) The BUILDs are c088 (64 steps), c089 (44), c090 (61), c091 (51, six TASKs) and c092 (65). (7) `data/gaps.md` grew by 19 language gaps, 31 wording problems and 6 tooling notes. New in the language: no way to tell two sheet arguments apart, so an output sheet with the register's own headings can be swapped past every PRE (c081, c088, c090, c092); no numeric comparison of text numbers (c074, c089); no Dictionary argument between a BUILD's TASKs (c089); FIND in one column and the column of a hit (c087); a cell of only spaces against an empty one (c084); whether one file exists (c086); MODIFIES for one column plus its heading (c082, c083). c087 returns -1 with a message when its file is missing: the same RESULT as a failed PRE, told apart only by ERROR_COUNT. The wording fixes still wait until the end of Phase 6 so Boss updates the Orchestrator once; the first is unchanged from D82 and has now cost a pair. (8) Cost and pacing: about 919,000 helper tokens by the completion notices (about 153,000 a helper; batch 3 was about 1.1 million), in about an hour and a half, with no usage limit reached at two helpers at once. (9) The thin spots for batch 5 (`vclc corpus --report`): sheets_formulas 5 of 10, find_filter 4 of 8, rebuild 7 of 10, flag 18 of 30, summarise 14 of 25, build 12 of 20 and reconcile 13 of 20; registers grn, itp and welder_quals (7 each), then nde, ncr and dispatch (8 each). 59 pairs remain, about three batches, and 7 of the 15 held-out pairs are still to choose. | The corpus grows only through the same gates as everything else. A request the prompt cannot carry in three tries is recorded as that, not stored with extra help, and reading every survivor is now the helpers' job as well as mine. |
| D86 | 14 Nov 2026 | **ATHENA Offline: ATHENA in the browser, with nothing installed; Phase 1, the proof, is version 1 (`docs/athena-offline.md`, `web/`, `compiler/athena_web.py`, `packaging/build_offline.py`, `packaging/offline/`, `packaging/offline_pins.json`, `packaging/offline_test/`, `tests/test_offline.py`, `.github/workflows/build-offline.yml`).** Boss decided, in his BlueForce session on 14-11-2026: (1) "ATHENA Offline runs in the browser, with no install. Like BlueForce's offline copy: he unzips a folder, double-clicks 'Start ATHENA (Windows)', and ATHENA opens in Chrome, Edge or Firefox ... No exe, no Python and no installs, so no IT approval is needed. ATHENA.exe stays as it is, for when IT approves it." (2) "The AI step is copy-paste with an AI chat. Offline there is no Codex, and a web page can't start a program." ATHENA gives "Copy for the AI", Boss pastes the AI's reply back, and "Copy the problems for the AI" gives up to 2 more tries, as the engine does now. (3) "No password page ... because its code is public and holds no secrets." (4) "It looks like BlueForce." His reason: "the work PC is locked down (D69) and ATHENA.exe is still waiting for IT, while BlueForce's offline copy already runs on that same PC with nothing installed, through Windows' own PowerShell and the browser. A browser page starts no new program, so it is the copy most likely to work there." In the planning session he answered that the work PC's browser is Chrome (version 109 on old Windows) and that each copy is handed over as a GitHub Release link plus the zip in the chat. My choices, each the conservative one: (a) **Pyodide 0.24.1**, the last release whose documented minimum browsers (Chrome 71, Edge 80, Firefox 70) cover Chrome/Edge 109 and Firefox 115; every release from 0.25 documents Chrome 112. It runs Python 3.11.3, as CI does. (b) **One code path.** The page's worker writes the repo's own `compiler/*.py`, `vcl/semantics.py` and the data files of `packaging/athena.spec` into Pyodide, byte for byte, and calls `compiler/athena_web.py`, which only reads the reply (`read_reply`), proves it (`prove`) and returns plain data (`feedback`, `plain_result`, `bas_text`) as canonical JSON; the tests call the same function in CPython. No toolchain module needed a change. Under Pyodide in Node.js its text equals CPython's for the 12 specs, the 4 examples and 5 broken or odd replies. (c) **Port 5181**, not BlueForce's 5180, so both can run and their browser storage stays apart. (d) **The zip is its own release**, `athena-offline-v<N>`, built from main by a manual workflow run with its SHA-256, as ATHENA.exe is (D79); it is published with `--latest=false`, so GitHub's "Latest" badge stays on ATHENA.exe's release, which `docs/athena-app-guide.md` sends people to (its download step now says the two kinds of release apart); the version is the last row of the version list in `docs/athena-offline.md`, the date is India's. (e) **Third-party files are fetched at build time by pinned SHA-256 and never committed** (Pyodide's five core files from npm, the lark wheel with `requirements.txt`'s hash, Inter 5.3.0 from `@fontsource/inter`); their licence texts are committed (Pyodide MPL-2.0, Python PSF, lark MIT, Inter OFL). D25 is unchanged: these are tools, never training data. (f) **CRLF** for every file a person may open (the launcher, committed so with a `.gitattributes` line, the servers and the licences); the app's own files stay byte for byte, because the browser reads them and the toolchain must be the repo's. (g) BlueForce's four launcher and server files are copied with only the name, the port and the version line changed. **The tests found a deadlock, fixed in the page:** `serve.py` and `serve.ps1` answer one request at a time, and Pyodide starts downloading its two 9 MB files and then loads `pyodide.asm.js` synchronously, so the worker stops reading while the server is still sending a big file and never gets `pyodide.asm.js` (the page never left "starting Python": seen with `serve.py` here, and on Windows in CI with `serve.ps1`, where a 404 also waited four minutes behind the runner's Edge). `web/worker.js` now loads `pyodide.asm.js` itself before Pyodide starts, and Pyodide skips its own load. On Windows the page test drives `serve.ps1` itself with one browser, and the launcher step runs the real .bat: after the fix its own requests are answered in under a second while Edge loads the page. The rule for later phases: never a synchronous load while a download is under way, because a one-at-a-time server waits for whoever it is sending to. (h) **The checks** (`tests/test_offline.py`): always on, the recipe's rules (CRLF, the PowerShell fixes, 5181 on localhost, the pins, the manifest, the version list, only Chrome 109 and Firefox 115 features, the look's values, the bridge); with the downloads, the zip, Pyodide in Node.js against CPython, the servers from a fresh unzip, and the page with Playwright with every request outside localhost blocked. They skip without the network, Node.js or Playwright, and fail instead in CI (`ATHENA_OFFLINE_REQUIRED=1`, as `ATHENA_LIVE_CODEX` does). CI also runs the page on Chromium 109 (Playwright 1.29) and Firefox 115 (Playwright 1.37) on Ubuntu 22.04 (if one can't be installed, a warning says it was not checked), and on Windows the launcher itself with no Node.js or Python on the PATH, so it falls back to Windows PowerShell 5.1. Playwright is pinned with hashes in `packaging/offline_test/` and installed only by CI. (i) **Not proven:** PowerShell 2 (GitHub's Windows has 5.1 and can't run 2), Windows 7 itself, and the work PC: Boss's own try of version 1 is that check. (j) Version 1 is Phase 1 only: one screen that checks, tests and builds a pasted recipe or a whole AI reply, with the practice example (the prompt's Example 1, the file ATHENA.exe's self-test uses) and Cancel. The wizard with the copy-paste AI step and the .bas download (Phase 2) and History, the practice-run check, the corpus suggestion and Help (Phase 3) follow, each its own PR and version. The planning file `docs/athena-offline-plan.md` (Boss's whole brief) is folded into `docs/athena-offline.md` and removed. (k) **Published** on 14 Nov 2026 as the release `kronos-offline-v1`, built by the workflow from main `2ed9f79` (PR #83): `KRONOS-Offline-v1-14-11-2026.zip`, 5,525,527 bytes, SHA-256 `8bc0685b19bad6bce4c0042e628bcb589deda223133acf059a84e7a3b890b8a1`. A build of the same commit in the cloud container gave the same bytes; the zip downloaded from the release with no sign-in passed all 30 offline tests with skipping forbidden; and "Latest" still names ATHENA 0.5. (l) **Version 2, the same day: `serve.py` gives every connection its own thread; and a failure that was the test's own.** The Windows job of the docs-only follow-up failed in the page test through `serve.py`, after Cancel: the page never got ready again. I first read it as a browser's spare connection holding up BlueForce's `serve.py`, which reads one connection at a time, and wrote that down in a commit; the run's full log said otherwise. The server's output stopped at 4,096 bytes, in the middle of its third traceback. My test kept each server's output in a pipe that nobody reads while the server runs; a Windows pipe holds 4 KB; `serve.py` prints a traceback for every download the browser gives up; on the third it blocked and served nothing more. Reproduced on Linux with a 4 KB pipe and a real browser (the page does not load again) and gone with a file (it loads every time), so the tests now keep a server's output in a file. In a console window, as in real use, version 1's `serve.py` does not stop this way. The weakness I had named is real all the same, and shown without a browser: with one connection open that asks for nothing, BlueForce's `serve.py` answers nobody (`serve.mjs` answers in 0.02 s), and browsers do keep such connections (Python's own `python -m http.server` has used threads since 3.7 for it). No run here has shown a browser causing it. The conservative choice was to fix it anyway: `ThreadingTCPServer`, the one change to BlueForce's four files beyond the name, the port and the version line, with a test that opens such a connection against every real server. `serve.mjs` and `serve.ps1` never had it, because Node.js and Windows take in every connection at once, so the work PC's PowerShell path is the same in both versions; BlueForce's own `serve.py` has it on a PC with Python and no Node.js. The PowerShell server's case of (g) is now guarded on every computer and browser by a stand-in in the tests (`OneAnswerAtATime`: every request taken in at once, one loop answering in the order they came). My first stand-in let a small later request overtake a big earlier one and so did not hang on the page's old loader; answering strictly in arrival order, as `serve.ps1` does, it hangs on the old loader and passes the fixed one. The zip changed (and with it one sentence of the page, which said "this first version"), so this is version 2 with its own row in the version list. (m) **Version 2 published** on 14 Nov 2026 as the release `kronos-offline-v2`, built by the workflow from main `988b020` (PR #84): `KRONOS-Offline-v2-14-11-2026.zip`, 5,525,662 bytes, SHA-256 `c3b484e1569e76750516432109a3ff0724fac927a2f11d5cdd3f0c65a16eaf8f`, the same bytes as a build of that commit in the cloud container; the downloaded zip passed all 31 offline tests with skipping forbidden, and "Latest" still names ATHENA 0.5. Version 2 is the copy Boss was told to try; version 1 stays published. |
| D87 | 16 Nov 2026 | **ATHENA Offline version 3: an upload button; Boss gives ATHENA a workbook, and ATHENA gives back a copy with a proven recipe's changes made (`compiler/athena_book.py`, `tests/test_athena_book.py`; the page is PR 2, the release PR 3).** Boss asked: "Let athena have an upload button where i will upload the file and let athena give me the file back after making the changes it was told to." He answered four questions: (1) **Real workbooks are allowed now** (not only practice files until March 2027): this replaces "nothing we generate ever touches real workbooks" for this one feature, and CLAUDE.md and the context file now say so. The original is never changed, the copy is made in the browser on his PC, nothing is sent anywhere, and no TEST ever uses an uploaded file; the repo, the corpus and this Claude Code session still never see a real file. (2) **Anything from the workbook may go into the text he copies to the AI chat** (sheet names, headings, data rows): this replaces "never files" for that step. ATHENA still shows the text before he copies it, and by default it holds the headings, the row counts and the first 10 data rows of each sheet, not the whole file. (3) **What a copy can't keep: warn, then continue.** (4) **The upload comes first, on today's one screen (version 3);** the wizard (Phase 2) follows. My choices, the conservative ones: (a) **The copy is made by the reference interpreter, not by VBA** (a browser can't run VBA): the same meaning every practice TEST proves and the compiler builds the macro from. The page runs it only for a recipe that is PROVEN, and refuses recipes that work with files or folders (it points to the macro). (b) **openpyxl 3.1.5 and et-xmlfile 2.0.0**, both pure Python and pinned with hashes in `requirements.txt` (and, in PR 2, in `packaging/offline_pins.json`), read and write the .xlsx or .xlsm; they load only when a workbook is used. (c) **Row-safe write-back through per-cell origins.** The interpreter holds values, fills, number formats and hidden rows, not fonts, borders, widths or formulas' text, so a loaded sheet's cells carry an origin `(sheet, row, col, keep_style)` that DELETE_ROW, DEDUPE, INSERT_ROW, SORT and COPY_SHEET move with the cell (`Sheet.origins`, None everywhere else, so no other run changes; CLEAR formats and all mark the cell "drop its own style"). The copy rebuilds each changed sheet cell by cell: the cell's own style from its origin, its own formula while its value is unchanged, the interpreter's value, and its fill and number format only where they differ from what was loaded (a theme colour the interpreter can't see is therefore kept). A sheet the recipe didn't change is not touched. Row heights follow their rows; hidden rows follow FILTER. (d) **Every difference is warned about, and only what really happens.** After saving, the zip's parts are compared with the original's: a chart, picture, pivot table, slicer, threaded comment, form control, ActiveX control, embedded object, link to another workbook, sparkline group or shape that did not survive is listed as lost, and charts and pivot tables that openpyxl writes its own way as saved again; if rows were deleted, added or moved on a sheet that has formulas, merged cells, conditional formatting, data validation, tables or a filter, the warning names them (Excel adjusts those; ATHENA doesn't); formulas with no saved result (a file never calculated in Excel) are read as empty and said so. The page asks for "I understand" before the download. (e) **Known small differences, written down:** openpyxl writes numbers with 16 significant digits (Excel keeps 15, so nothing shows); formulas are not recalculated (Excel does it on opening); a copy of an .xlsm keeps its macros; comments are kept with their cells but lose their box size; SET_FORMULA style=r1c1 is written as the A1 formula for its cell, and whole-row or whole-column R1C1 references are refused. (f) **The proof:** `tests/test_athena_book.py` writes every TEST of every spec, example and stored corpus pair (those with no file ops: 262 TESTs, a TEST with runs=2 applied twice) as a real .xlsx from its own fixture, runs the upload path on it, reads the copy back and requires the same values, fills, number formats, hidden rows and sheets as the interpreter's own final state, plus tests for styles, widths, heights, formulas, merged cells, a chart, a sparkline that can't be kept, an .xlsm, error and time values, and every refusal. `vcl_interp.entry_of` is the one place that says which TASK a spec runs (run_tests uses it too). **Engine PR 1 done.** **The page, PR 2 (version 3):** a "Your workbook (optional)" card first on the one screen (Choose a workbook, its sheets and headings, the description for the AI shown and editable, "Copy the description", Remove), and, after a recipe is PROVEN with a workbook chosen, "Make the changes on a copy" (a sheet for each Worksheet argument, pre-selected from the first TEST's call; recipes with files or folders refused), then CHANGED COPY READY with what changed per sheet, the first 50 changed cells and the warnings, which must be ticked ("I understand") before "Download the changed copy"; the copy is named `<file> (ATHENA yyyy-mm-dd hh-mm).xlsx`. The working panel now covers the whole page, because the new jobs start from other cards. openpyxl and et_xmlfile ride in the zip as two more pinned wheels (licences committed), and the worker unpacks them with lark; openpyxl is imported only when a workbook is used. Under Pyodide 0.24.1 in Node.js `describe_book`, `arguments` and `apply_changes` give exactly normal Python's text and the same workbook. **Measured:** every deleted row rebuilds the interpreter's dictionaries, so time grows with the square of the rows: 1,000 rows take 1.4 s in normal Python and about 3 s under Pyodide, 5,000 rows take 22 s and about 50 s; the page warns above 5,000 rows and Cancel stops it. I did not rewrite the interpreter's storage for speed (a bigger change than this PR); a faster row index is the first thing to do if Boss's sheets are much larger. The size limit is 25 MB. **Version 3 published** on 16 Nov 2026 as the release `kronos-offline-v3`, built by the workflow from main `10fbdf0` (PR #88; the engine was PR #87): `KRONOS-Offline-v3-16-11-2026.zip`, 5,800,601 bytes, SHA-256 `32d694d4070ca3f3cc3db2edcc3eb86b972a4b84275b76b149cc53095fb04bfc`, the same bytes as a build of that commit in the cloud container; the downloaded zip passed all 35 offline tests with skipping forbidden; the Windows PowerShell, Chromium 109 and Firefox 115 jobs passed; and "Latest" still names ATHENA 0.5. Not proven until Boss tries it: a real workbook of his, on the work PC (PowerShell 2, Windows 7, Chrome 109), and how long his biggest sheets take. |
| D88 | 16 Nov 2026 | **A ready-made ATHENA demo for colleagues: an invented NCR register, three proven recipes and a Word guide (`docs/demo/`, `tests/test_demo.py`).** Boss asked for "the excel file i can give to athena as well as the vcl instructions to present capabilities of athena" and a .docx in simple, friendly language. He chose an **NCR register**, **3 recipes**, everything **committed in the repo**, and a guide for **colleagues and managers**. What was made: `make_demo.py` builds `NCR_Register_Demo.xlsx` (sheet NCR Register: 40 invented NCRs over 9 columns, with Status typed messily in places, two NCRs entered twice and rows out of date order; an About sheet says it is invented), runs the three recipes on it through `compiler/athena_book.py` (the code the page runs) and saves the three copies and `facts.json`; `take_screenshots.py` drives the real page (ATHENA Offline version 3, the same zip as the release) for the screenshots; `make_guide.js` writes the guide from `facts.json`, so its numbers are ATHENA's own. The recipes, written by me to the Orchestrator prompt's rules, are each PROVEN and canonical: 1, HighlightOpenMajorNcrs (light red #FFC7CE across the row, SAME for case and spaces; 19 of 21 deliberate bugs caught, the 2 others change nothing); 2, TidyNcrRegister (clean Status, DEDUPE by NCR No, SORT newest first; 20 of 20); 3, SummariseNcrs (a new NCR Summary sheet with counts by status and department and a total, leaving the register alone and changing nothing when the sheet is already there; 52 of 53, the other changes nothing). On the demo workbook they highlight 15 rows, remove 2 and re-sort, and count 40 NCRs (38 when the tidy copy is summarised), with no warnings. **My choices, the conservative ones:** (a) the rule "never commit a workbook" gets one narrow exception, `.gitignore`'s `!docs/demo/NCR_Register_Demo*.xlsx`, because these are made by a script from invented lists and `tests/test_demo.py` checks every text cell against those lists; every other workbook stays ignored; (b) bold text is left out of recipe 3, because the interpreter, and so the copy, doesn't model bold: the guide shows only what ATHENA really does; (c) the recipes live in `docs/demo/`, not in `specs/` or the corpus, so they change neither the dataset nor `dist/`. |
| D89 | 16 Nov 2026 | **ATHENA Offline version 4: the wizard, with recipes read from files (`compiler/athena_recipes.py` first; the wizard's engine, the page and the release follow, one PR each).** Boss asked that ATHENA read the .txt, .md, .docx and similar files a recipe comes in, after GitHub opened a demo recipe as text instead of downloading it. He answered: (1) **.vcl, .txt, .md and Word .docx** (no PDF: it would need a PDF reader in the zip, and PDFs break lines and spaces); (2) a file with several recipes lets him **choose one, some or all**; (3) a recipe read from a file is **checked straight away**; (4) this comes **together with the wizard** (Phase 2 of `docs/athena-offline.md`), as version 4; (5) all the chosen recipes on a workbook run **one after another on one copy**, in the file's order, with one download; (6) in the wizard's Ask step a chosen workbook's description goes into the message for the AI, with a tick to leave it out, on by default. **Part 1, recipe files:** `read_recipes(data, name)` decodes a text file (UTF-8 with or without a BOM, UTF-16 with a BOM, else cp1252) or reads a .docx with the standard library (zipfile and xml.etree: one line per paragraph, w:tab a tab, w:br a line break, tables left out), undoes what a word processor typed (curly quotes, non-breaking spaces, invisible characters), then takes every ```vcl block, or, when there is none, every run of recipe lines from a `VCL 0.x` line through the line keys of `compiler/parser.py`, `# ASSUME:` and a BUILD's `---` sections to the first other line (blank lines inside are dropped). Each recipe is named by its GOAL. No new dependency. My choices: up to 2 MB; an old .doc, a PDF and other types are turned away in words; a `# QUESTION:` block is not a recipe. Checked: the demo guide `docs/demo/ATHENA_Demo_NCR_Register.docx` gives exactly the three demo recipes, byte for byte, and each is PROVEN; an AI reply saved as .md, prose around a TASK and a BUILD, UTF-16, cp1252 with curly quotes, a Word file with typed quotes, an empty paragraph, a hyperlink and a table, and every refusal. **Part 2, the wizard's engine (`compiler/athena_wizard.py`):** instead of new state functions, the wizard drives ATHENA.exe's own `athena_engine.Run` with a copy-and-paste AI (`PasteAI`: it answers with the reply the person pasted, and with none it raises "waiting for the AI's reply", so the run stops exactly where ATHENA.exe would wait for Codex). So the messages, `read_reply`, `prove`, the repair and fix messages, `MAX_TRIES` and `MAX_QUESTIONS`, the best attempt and `save_module` are ATHENA.exe's by construction, and a test proves it: for the same replies (a question, an answer, a failing recipe, a repair, a proven recipe) the text to copy equals `render(prompt, conversation)` of every call ATHENA.exe makes, and the saved .bas and practice .bas are byte for byte ATHENA.exe's. A recipe from a file is `Run.recheck`; when it fails, the new `Run.send_problems()` sends it to the AI with `fix_message` as a new turn. The page keeps its actions, so `restore()` rebuilds every run after Cancel stops the browser's Python. The words EXAMPLE, TIPS and NEVER move to `compiler/athena_words.py` (the window imports tkinter) and `test_rows` into the engine; the window and controller use them unchanged. `athena_book.apply_many` runs several recipes one after another on one loaded workbook and writes it once (chaining through saved files would lose formulas' saved results), with what each recipe did; the demo's three recipes on one copy equal running them one by one, and a recipe that stops gives no copy and is named. In the AI message the workbook's description goes below the request under one heading. Part 2 departs from the plan's wording only there: `Run` itself, not a new JSON state, which keeps ATHENA.exe and the browser one code path. **Part 3, the page (version 4):** `web/` is now the four-step wizard (steps in the top bar; Ask with the workbook card, the request with ATHENA.exe's EXAMPLE and TIPS, "Write the message for the AI" and the two Copy buttons, and "Or open a recipe file"; Questions; Review with one section per recipe and the assumptions tick; Save with the real sheet names, the .bas, the practice run and "Make the changes on a copy"). The worker serves the page one job at a time (words, reset, wizard, describe, recipes, arguments, apply). My choices: (a) **copying needs the click**, so "Write the message for the AI" first asks Python for both texts and each Copy button then copies inside its own click, with a selected box for Ctrl+C where the clipboard is refused; (b) **the Orchestrator's instructions**: the page remembers, in this browser only, the prompt's SHA-256 Boss confirmed and shows one line with "Copy the Orchestrator instructions" while it differs; (c) **after Cancel** the page restores every request from its actions (`Wizard.restore`); (d) **a Workbook argument in the starter macro** is ThisWorkbook, so a recipe such as the demo's Summary gets a starter macro (ATHENA.exe gains this too: `vcl_codegen.starter_args` no longer asks for it, `starter_value` gives ThisWorkbook); (e) **a mistyped key** (any word in capitals at the start of a line) stays inside a recipe read from a file, so the checker names it instead of the recipe being cut short (found by the page test); (f) a recipe from a file that fails reads "the recipe did not pass its checks". Checked: every new bridge call gives exactly normal Python's text under Pyodide in Node.js; the page tests (every server and the PowerShell stand-in) run Ask, a broken reply and its repair (the copied texts equal Python's), Review, Save (the .bas and practice run byte for byte Python's), the question step, the demo Word guide's three recipes chosen together and made on one copy of the demo workbook (equal to `apply_many`), one-recipe .md and .txt files, a file with no recipe, the warnings to tick, Cancel, and no request outside localhost. The plain-language guide (now made by `docs/make_offline_guide.js`) and the demo guide describe version 4. **Version 4 published** on 16 Nov 2026 as the release `kronos-offline-v4`, built by the workflow from main `4c119eb` (PRs #91, #92, #93): `KRONOS-Offline-v4-16-11-2026.zip`, 5,815,823 bytes, SHA-256 `46f5f8a77493424119973576583b45b5768571e3978fb18997aecb1669088aaf`, the same bytes as a build of that commit in the cloud container; the downloaded zip passed all 38 offline tests with skipping forbidden; the Windows PowerShell, Chromium 109 and Firefox 115 jobs passed; and "Latest" still names ATHENA 0.5. Not proven until Boss tries it: the copy and paste with his real AI chats (claude.ai Orchestrator and ChatGPT), his own recipe files, and the work PC. **Version 5, the same day: Cancel made sure.** The docs-only follow-up's CI failed once in the page test: Cancel was clicked after the practice example's working panel had already gone. The cause was the page, not only the test: "Try the practice example" fetched its file before showing the panel, and behind a one-at-a-time server the file waits for Python's big downloads, so the panel appeared only at the end. Now the panel shows at once; Cancel while the file is on its way stops it and says "Cancelled" where Boss is; and Cancel before ATHENA's words arrived loads them again (in version 4 the tips, the "never does" list and the Orchestrator line then stayed empty). The re-run of that job passed; the test itself is unchanged. **Version 5 published** as the release `kronos-offline-v5`, built by the workflow from main `62d66d4` (PR #95) just after midnight in India, so its zip is `KRONOS-Offline-v5-17-11-2026.zip` (5,816,109 bytes, SHA-256 `79fdb69cb426d925fb0b8814b821f7ec5bc5855dc69664994dba6827b6beca77`); a build of that commit in the cloud container with the same date gave the same bytes; the downloaded zip passed all 38 offline tests with skipping forbidden; and "Latest" still names ATHENA 0.5. Version 5 is the copy Boss is handed. |
| D90 | 17 Nov 2026 | **The AI writes the VBA, with its context and memory in VCL (`docs/ai-vba-plan.md`); this changes D31.** Boss: "Let proof work around my idea. I want athena to use ai written in vcl to do vba tasks." His reasons: VCL is much shorter and more exact than English, so a model whose context and memory are VCL is smaller, faster and easier to train, and his PC has room for it. I advised the middle way (AI-written VBA only for what VCL can't say) and said why: today's macros are proven because the recipe is tested and the compiler writes the VBA exactly. Boss chose the full idea. **How the proof works around it:** every job still starts from a VCL recipe that ATHENA proves as today; the model writes the VBA from it, with similar proven recipes and their VBA from the in-house library as its memory (D25: in-house only); ATHENA proves the model's VBA against the recipe's own TESTs in a new VBA simulator (`compiler/vba_sim.py`) on the same practice workbooks, plus `vba_lint`; only VBA that passes is used and labelled "PROVEN, written by AI", otherwise ATHENA gives the compiler's VBA, which stays the reference and the fallback. **Order:** Phase 0 this design; Phase 1 the simulator, which first proves the compiler's own VBA for every spec and corpus pair (useful now, no AI); Phase 2 the memory (request, VCL, VBA pairs and a similar-recipe index); Phase 3 the model, from March 2027 (no training before); Phase 4 the labels in ATHENA.exe and ATHENA Offline and the Excel practice run of the model's module. My conservative choices: the compiler's VBA is always the fallback, and nothing the model writes reaches a workbook unproven without saying so. |
| D91 | 17 Nov 2026 | **The new PC's 300 GB is ATHENA's home from March 2027 (`docs/athena-storage-plan.md`).** Boss: his manager gave him 300 GB to be used entirely for ATHENA. He answered: (1) it is the disk of the new PC that arrives in March 2027, the PC that trains our model; (2) it is company storage, so real data may live there: real ATHENA runs, before-and-after copies of real workbooks, and a private library of real proven recipes, never in the public repo or a Claude Code session; (3) only Boss uses it for now; (4) "entirely for ATHENA" means reserved for ATHENA and filled as ATHENA grows, with a budget per purpose and a monthly report for his manager. **Measured today:** an ATHENA run is 84 KB, ATHENA Offline 20 MB unzipped, ATHENA.exe 14 MB, the recipe library under 3 MB, the repo 24 MB: well under 0.1 GB, so the 300 GB is filled by training our model (datasets, checkpoints, released models), by the workbook records and by offline copies and backups. **The plan:** one `ATHENA` folder with `apps`, `repo` (public only), `work` (real data: `runs`, `books`, `recipes`, `practice`), `memory`, `sim`, `train` (`data`, `runs`), `models`, `mirror`, `backup` and `reports`, short names because of Windows' 260-character paths; budgets that add up to 300 GB with 30 GB always kept free (`work\books` 50 GB, `train\runs` 100 GB, `train\data` 40 GB, the rest smaller), each a ceiling, not a target; the expected fill (about 12 GB on day one, about 150 GB by the end of 2027). **My conservative choices:** ATHENA never deletes real records (runs, workbook records, the private recipes, practice results, released models, reports); only what it can make again is thinned by fixed rules (each training run keeps its best and last 3 checkpoints, older runs their final weights; the last 3 datasets; 52 weekly backups; the last 2 versions of each tool); a model trained on real data stays on that PC and in company backup, and the public repo never gets weights; training refuses to start a run that would eat into the 30 GB reserve; SHA-256 lists for the apps, the models, the tools and every workbook record, checked monthly; the same-disk backups protect against mistakes only, so IT is asked to back up `work`, `models` and `reports`. **The work:** before March, S1 `vclc drive init/report/check` (`compiler/athena_drive.py`), S2 ATHENA saving into `work` (with ATHENA Offline Phase 3), S3 the simulator and memory writing to the drive (D90), S4 a double-click setup and Boss's guide with a message for IT; from March, S5 day one, S6 training, S7 ATHENA using its own model on the PC, S8 the team later. Needed from Boss in March: the drive letter, the graphics card, IT's answer on Python, Git, PyTorch and the GPU driver, and IT's backup. |
| D92 | 17 Nov 2026 | **The reference files follow D91 (Boss: "let this plan reflect in all reference files"; my choices, the conservative way).** (1) Where D69 to D71 say ATHENA later moves to "the company's storage drive (100 GB)", the reference files now say that from March 2027 ATHENA's home, with its real data, is the new PC's 300 GB (D91). D69 to D71 stay as written: a decision is history. (2) Where the team's shared folder (D71) goes, on the new PC's drive or on a shared company drive, is left to the team plan after the pilot (D91 S8). (3) On the new PC, ATHENA.exe's data folder is `ATHENA\work`, so its runs land in `work\runs` (D91 S2); on the work PC it stays `Documents\ATHENA`. ATHENA Offline's History (Phase 3) is kept in the browser on the work PC, and on the new PC it also saves each run into `work\runs` and each workbook change into `work\books`. (4) AGENTS.md: Codex never opens or copies anything in `ATHENA\work`, because no file is sent to an online AI (D69); its line "the compiler stays the only thing that writes VBA" now follows D90, as do README.md's opening and VEP 0.6's principles. (5) The roadmap .docx gets a dated update, like the one for D68 to D71: D90, and ATHENA's 300 GB on the new PC (D91), which the storage plan fits training into (its PC table suggested a 2 TB disk). Its phase list stays the plan of 14 Oct 2026 (D73). | Every file a person or an AI reads now tells the same story. Keeping D69 to D71 as written, and leaving the team's storage to its own plan, decides nothing Boss hasn't. |
| D93 | 18 Nov 2026 | **Stage A Phase 6, batch 5: c093 to c111 and c074 again, 15 of the 20 stored.** (1) I wrote the 20 requests and saved them first (`data/batches/batch_05.json`; flag 4 with c074, sheets_formulas 3, summarise 3, find_filter 2, rebuild 2, build 2, reconcile 2, clean 1, files 1; registers grn, welder_quals, itp, nde, ncr and dispatch first, the thin spots of D85). Six helpers, two at a time (D82), each given only `vcl/orchestrator_prompt.txt` and its own requests in a fresh copy of the toolchain, wrote the specs; for the first time they ran on Sonnet, as Boss's model advice allowed. I re-ran every pair through `corpus-add` myself. 15 are stored: 13 in `data/verified` and, held out, c093 (the first held-out sheets_formulas pair) and c109 (reconcile, itp and nde). The corpus has 106 of 150 pairs (96 verified, 10 held out). (2) **Not stored, five:** c074 again (three tries lost to FIXTURE layout, as in D85: its TESTs never ran); c098 (two layout tries, then V055 from a wrong-sheet TEST that swapped the source and output sheets); c106 (a BUILD at 83.9% after try 2, its fixes in try 3 stopped by a quoted date on `dates()`); c094 (a formula that must name the sheet 'Welder Quals', which no FIXTURE can have: a language gap, so the request returns changed); and c107, which passed every gate as one TASK of 39 OP lines while its family is build, which needs a BUILD: my request was too small for a BUILD, rule 9 was right, and I did not relabel it after seeing the answer. Their tries are kept in `data/repair/attempts/` as failures with no fix yet (c107's as tries that passed). c074 and c098 return with the new prompt wording; a larger build request and a sheets_formulas request replace c107 and c094. (3) 6 of the 20 passed first time, 7 on the second try and 2 on the third. 8 failed tries were FIXTURE layout only (`+boundary` against `values()`, `int()`, `seq()` and `dates()`): the prompt never says those rules, and this batch shows it plainly, so it heads the wording fixes. (4) The 15 pairs catch 348 of 352 catchable mutants, and 17 are named equivalent in 7 `meta.json` files. I read every claim against its spec and did not accept four: c101's loop start, c110's loop start and two in c109 (`LASTCOL($itp, 1)` to row 2, and SKIP_IF to EXIT_LOOP_IF, which only misses an NDE row on no ITP point) are real fixture gaps, recorded as such in the notes, and each pair still clears the 90% floor without them. The equivalents: row counters whose gap rows a SORT moves to the bottom, DICT_ADD seeds of 0 where a missing key reads 0, a `LET` before a DICT_GET that always sets it (c108), an exit test right after `LET(found, r)` with r at least 2 (c096), a blank-key SKIP_IF whose key no row looks up (c109) and a blank-status SKIP_IF that SAME already handles (c110). (5) **Found while preparing step 4:** the reference interpreter and the compiled VBA compared two numbers typed as text differently (D94, its own PR). (6) `data/gaps.md` grew by 7 language gaps, 8 wording problems and 3 tooling notes. (7) Cost: about 740,000 helper tokens (about 123,000 a helper), about 15 minutes of helper time, no usage limit reached. (8) The thin spots for batch 6 (`vclc corpus --report`): flag 21 of 30, summarise 17 of 25, build 12 of 20, reconcile 14 of 20; registers itp (8), nde, welder_quals, calibration, material_certs, wps_pqr and job_tracker (9 each). 44 pairs remain and 5 of the 15 held-out pairs are still to choose. | The corpus grows only through the same gates, a request that turns out to be the wrong size or impossible is recorded as that instead of being bent to fit, and a second reader checks every equivalence claim. |
| D94 | 18 Nov 2026 | **`<`, `>`, `<=` and `>=` on two workbook values mean the same in the interpreter and in the VBA (S26, `ForgeCompare`).** Step 4 of Boss's list was "the first prompt fix: `<=` on numbers typed as text" (c074, c089, D82, D85). Looking for the right sentence, I found the cause was not only the wording: the reference interpreter compared two text values as text ("10" > "9" FALSE), but the compiler put two cell values through ForgeNum and compared numbers (TRUE). So a TEST could pass on an answer the macro would not give in Excel, whenever a spec compared two cells that both held numbers typed as text; for other text the two disagreed the other way (the VBA read "abc" and "abd" both as 0). **My choice, the conservative one:** one rule, written in `vcl/semantics.py` as `order` (S26) and in ForgeLib as `ForgeCompare`: two values IS_NUMBER accepts compare as numbers, numbers typed as text too; two dates as dates; anything else as text, character by character, case counting, as `=` already compares text. This is what a person means by "bigger" and what the VBA already did for text numbers, so no macro already saved gives a different answer for numbers. The compiler calls ForgeCompare whenever neither side is known to be a number or a date; the interpreter applies S26 when both values are text, and as before converts both sides when either is a number or a date (so an unguarded comparison of a number with "abc" still stops the TEST with R013 instead of guessing). 10 conformance cases, run in Excel by the self-test (`dist/forge_selftest.bas`), and `tests/test_order.py`, which fails on the old interpreter. spec.md and the prompt say it in SEMANTICS (no new syntax; the version line stays `VCL 0.6`; Boss pastes the prompt into the Orchestrator once, at the end of Phase 6). Every spec, example and corpus pair re-checks with the same results and the same mutation score. Remaining gap, written down: a FIXTURE column still can't hold numbers and text together (D66). | The TESTs are only worth what the macro does in Excel; a fix in the words alone would have kept a TEST that can pass on a wrong macro. |
| D95 | 18 Nov 2026 | **Stage A Phase 6, batch 6: c112 to c130 and three returns, 17 of the 22 stored.** (1) The 22 requests were saved first (`data/batches/batch_06.json`: c074, c098 and c106 again, and c112 to c130, c128 in place of c094; flag 5, summarise 4, reconcile 3, build 2, clean 2, files 2, sheets_formulas 2, rebuild 1, find_filter 1). The helpers' kit came from main after D94, so their prompt says how `<`, `>`, `<=` and `>=` treat numbers typed as text. Six Sonnet helpers, two at a time (D82); I re-ran every pair through `corpus-add`. 17 are stored: 14 in `data/verified` and, held out, c114 (flag, job_tracker), c121 (reconcile, itp and calibration) and c130 (build, job_tracker and ncr). The corpus has 123 of 150 pairs (110 verified, 13 held out). c112, the first pair to compare numbers typed as text, passed first time. (2) **Not stored, five.** c074, c098 and c106 are retired: nine, six and six tries over three batches (c074: FIXTURE layout, then its own miscount once its TESTs ran; c098: the wrong-sheet TEST that swaps the source and output sheets, V055, twice; c106: a single TASK for a build request, as c107 in D93). The conservative choice is not to keep retrying one request until it passes, which would overstate what the prompt teaches; their tries stay in `data/repair/attempts/` and new requests take their places. c119 (a reserved word, V055 and a wrong-sheet TEST that passed PRE) and c120 (FIXTURE layout, then V059) get one more round in batch 7, as c074 did. (3) 6 passed first time, 6 on the second try and 5 on the third. (4) The 17 pairs catch 456 of 460 catchable mutants; 17 are named equivalent in 10 `meta.json` files, and I read every claim against its spec. I did not accept four: c113's and c122's `LASTCOL(..., 1)` to row 2, c124's SKIP_IF to EXIT_LOOP_IF (a real date above a text date can't be in one FIXTURE column) and c126's blocked-Drawings branch are real gaps, recorded in the notes; each pair clears the floor without them. The equivalents are the known kinds (a Long that starts at 0, a seed of 0 where a missing key reads 0, row counters a SORT closes up, a guard before a SORT that differs for one row, dictionaries only EXISTS reads, a blank key no row looks up, an exit right after `LET(found, r)`) and one new one: c126's first folder status, since a folder just created always gets its subfolder created too. (5) `data/gaps.md` grew by 7 language gaps, 10 wording problems and 2 tooling notes; the FIXTURE `+boundary` rules and the wrong-sheet TEST still head the wording fixes. (6) Cost: about 787,000 helper tokens (about 131,000 a helper), about 20 minutes of helper time. (7) What is left: 27 pairs (flag 5, summarise 5, build 7, reconcile 3, clean 2, rebuild 2, files, sheets_formulas and find_filter 1 each) and 2 held-out pairs; registers welder_quals and wps_pqr (9 each) are the thinnest. Batch 7's build requests ask for steps that can also be run on their own, so a single TASK is no longer the natural answer (rule 9). | Same gates; a request that fails three batches running is replaced instead of being tried until it passes, and every equivalence claim is checked by a second reader. |
| D96 | 19 Nov 2026 | **Stage A Phase 6 is complete: the corpus has 150 pairs (batch 7 and a top-up, batch 8).** (1) Batch 7's 27 requests were saved first (`data/batches/batch_07.json`: c119 and c120 again, c131 to c155, c153 to c155 in place of the retired c074, c098 and c106); the top-up's four (`batch_08.json`: c156 to c159) were saved, each before its helper saw it. Ten Sonnet helpers, two at a time (D82); the account's 5-hour limit stopped two of them once, and they were resumed with their saved work. 27 pairs are stored: 23 of batch 7 (21 verified and, held out, c133 and c149, which fill the 15 held-out pairs) and all 4 of the top-up. Every family is full and every register has 10 or more pairs: 150 of 150 (135 verified, 15 held out; 118 TASKs and 17 BUILDs verified), and the whole corpus re-checks clean, mutation included (4943 of 4972 catchable mutants). (2) **Not stored:** c120 (layout, then its own fixture order; retired after two batches because the 150 was reached), c137 (numbers and text in one FIXTURE column, a language gap) and **c148 and c152, which failed because of my own wording**: I added "Each numbered step should also be a macro I can run on its own" to every build request to make a BUILD the natural answer (D95), but VCL lets only modMain.Run pass SHEET(THIS_BOOK, ...), so the request asked for something the language refuses. The other five builds met it by an ASSUME (the steps run through Run or RunHeadless's step argument). The top-up's builds left the sentence out. Lesson, written into the corpus plan: a request may be hard, never impossible by its own wording unless that is the point of the pair. (3) The 27 pairs catch 1149 of 1165 catchable mutants; 55 are named equivalent. I read every claim and refused 16, recorded as real gaps in the notes: `LASTCOL` to row 2 (c131, c139), loop starts and EXIT_LOOP_IF on unlucky fixture rows (c139, c157), `mode=keep` to overwrite where only an ASSUME or the fixture makes keys unique (c151, c159), an IS_ERROR guard no FIXTURE can reach (c142), a heading one column off that TESTs find by name (c157), an extra copied column (c158), seeds for a case the fixture lacks (c156), and three single survivors (c119, c133, c149's loop start). Each pair still clears the 90% floor without them. (4) `data/gaps.md` grew by 8 language gaps, 8 wording problems and 1 tooling note. (5) Cost: about 1.37 million helper tokens for batch 7 and the top-up (about 137,000 a helper). (6) Next, as Boss's step 4 asks: the wording fixes the gap log has been collecting since D65, in spec.md and the prompt together, so Boss pastes the prompt once. | The corpus reached its plan through the same gates as every pair before it, and a request that could not be met is recorded as that, my own wording included. |
| D97 | 19 Nov 2026 | **The end-of-Phase-6 wording fixes: spec.md and the prompt say what the tools already do, where the 150-pair corpus showed writers misled.** Step 4 of Boss's list, its second part (the first was D94). Since D65 the wording problems waited for the end of Phase 6 so Boss updates the Orchestrator once; D94's SEMANTICS line is in the same paste. I chose the sentences by the cost they caused, and checked each against the interpreter, the compiler or the checker before writing it: (1) FIXTURE `+boundary`: `""` is a blank in any rule, otherwise quoted text for `values()` and `text()`, numbers for `seq()`, `int()` and `num()`, bare dates for `dates()`, days for `reldates()` (V262, X001 to X004), and a `values()` boundary uses only its own values, no more often than listed (V264, X008): the most often named problem of batches 5 to 7, about twenty lost tries and five pairs. (2) `values()` always holds text, and one column can't hold real numbers and text together: say how to test "not a number". (3) Rule 5's wrong-sheet TEST: pass a sheet whose headings fail PRE, never the swapped source and output (V055, and a PRE that passes): c098, c119, c143. (4) Rule 23 and the BUILD rules: Run is the only procedure with no ARGS that may pass SHEET(THIS_BOOK, ...), so a step can't be a macro of its own (c148, c152); a callee whose count nobody reads is a Sub (c130, c150). (5) Fill colour names are reserved like option names (c131's VAR `red` hijacked `fill=red`). (6) RANGE's A1 ref is written as it is (c093, c127, c145). (7) A date minus a date is days (c099). (8) DICT_GET of a missing key gives 0 to a number VAR and "" to a String VAR (c108, c116, c138). (9) RETURN leaves at once, from inside a loop too (c087, c096; it compiles to `GoTo CleanExit`). No syntax or meaning changes, so no stored spec, test or mutation score moves; the version line stays `VCL 0.6`. **Left for later, on purpose:** the language gaps in `data/gaps.md` (a column of numbers and text, FIND in one column, several entry macros, a second SORT key, a folder TEST) are Stage B's input, not wording; and wording rows I could not confirm against the tools stay in the log. | One paste for Boss, and every new sentence is a fact the tools already enforce. |
| D98 | 19 Nov 2026 | **The VBA simulator, part 1: the language core, proven by the ForgeLib self-test (`compiler/vba_sim.py`, `tests/test_vba_sim.py`; D90 Phase 1, step 5 of Boss's list, "Complete 5").** The simulator runs, without Excel, the VBA that the compiler, ForgeLib and the self-test emit: a module is read into procedures, each a flat list of steps with jumps, so GoTo, line labels, Erl, On Error GoTo, On Error Resume Next and Resume work as VBA's do; values follow VBA's rules, not Python's (Variant subtypes, banker's rounding in CLng, `\` and Mod rounding first, Str leaving out the 0 before the point, Val skipping spaces, ByRef arguments by default, a Function's name as its return variable, Empty, Null and Nothing); Collection, Scripting.Dictionary (CompareMode), Err, Application and Debug are modelled; and a small Excel model keeps numbers as Doubles, text after an apostrophe as text, fills, number formats, hidden rows, End(xlUp), UsedRange and sheets. **The proof:** `dist/forge_selftest.bas`, the module Boss can paste into Excel, runs in the simulator with ForgeLib and every one of the 241 conformance cases passes, in half a second; eight bugs planted in ForgeLib (a non-breaking space no longer a space, a reversed ForgeCompare, a missing 0 before the point, 31/02 accepted, VBA's Mod for Excel's MOD, a sheet name of 32 characters, a lone CR dropped as a line break) each make cases fail, so it is not simply agreeing; and 19 tests pin VBA's documented rules one by one. **Found on the way:** one of those bugs survived at first, because no conformance case had a number below 1, so ForgeLib's own fix for VBA's Str (" .5") was never checked, not even by the Excel self-test. Two cases (0.5 and -0.25) close it; the self-test has 241 cases. **My choices:** (1) What the simulator does not run is refused with VbaUnsupported (With blocks, Kill, Shell and the other statements the linter bans, functions it doesn't know), never guessed; an Excel feature outside the model raises VBA error 438, so a macro that needs one fails loudly. (2) It reads text as an English Excel does ("." as the decimal point), the PC ForgeLib is written to be independent of. (3) File statements are read now and run by the file model in part 3. **Next:** part 2 runs every compiled TASK on its TESTs' practice workbooks and compares the final state with the interpreter's; part 3 adds files, BUILDs and `vclc sim` in CI. | Proof before use: the simulator is itself checked against VBA's rules and against bugs it must catch, before it is trusted to judge any macro. |
| D99 | 19 Nov 2026 | **The VBA simulator, part 2: every compiled TASK runs on its TESTs' practice workbooks and ends where the interpreter does (`compiler/vba_check.py`, `tests/test_vba_check.py`); it found two compiler bugs, both fixed.** For every TEST of a spec: build the practice workbook from its FIXTURE lines (the one fixture generator), run the compiled procedure in the simulator with the TEST's arguments and runs=n, and compare with the interpreter's run of the same TEST: RESULT, ERROR_COUNT, the MSG and LOG texts, and every sheet's cells (as canonical text), fills, number formats and hidden rows. The simulator gained Excel's Range.Sort (numbers and dates, then text with case ignored, then booleans, then errors, blanks last, stable), row Delete and Insert, and RGB. **Result: 130 proven, 0 differences** (the 11 specs that have no folder, Example 1, and all 118 corpus TASKs without folders); the 36 with folder FIXTUREs or a BUILD wait for part 3 and are listed as skipped, never as proven. Four bugs planted in compiled VBA (a reversed SORT, a wrong RESULT, a wrong PRE result, a date where a number belongs) are each caught. **The two compiler bugs, both in task_09 and its corpus copy c009, which no one had run in Excel:** (1) the spec's variable `cDate` compiled to `Dim cDate As Long`, but CDate is a name VBA reserves, so Excel would have refused to compile the whole module: the compiler's list of reserved names lacked MS-VBAL's reserved names and special forms (CDate, CStr, Int, Len, Fix, LBound, UBound, Debug, Open, Print and the rest). The complete list now lives in `vba_lint.py`; the compiler imports it and renames such a variable (`cDate_v`), and the linter and the simulator both refuse a reserved name, so it can't come back unnoticed. (2) `TODAY - CELL(...)` on a cell guarded by IS_DATE compiled to `Date - ForgeNum(cell)`, which in VBA is a Date, so Excel would have shown 06/10/1900 where the recipe means 280 days. The compiler stored the guard's fact as `date` but looked for `Date`, so no IS_DATE guard ever reached the arithmetic; with the one word fixed it writes `Date - CDate(cell)`, a number of days, as the interpreter says. `dist/forge_module.bas` changes in 7 lines. No spec, TEST or mutation score changes: mutation works on VCL. | The proof found real bugs before anything ran in Excel, which is what it is for; the fixes are in the compiler, so every macro ATHENA writes gets them. |
| D100 | 19 Nov 2026 | **The VBA simulator, part 3: files and BUILDs too, and `vclc sim` in CI; D90 Phase 1 is complete (step 5 of Boss's list).** The simulator gained Scripting.FileSystemObject (FolderExists, FileExists, GetAbsolutePathName, CreateFolder, CopyFile, GetFile, GetFolder().Files, CreateTextFile) and the Open, Get and Close statements ForgeReadRaw uses, all on the interpreter's own mock file system (`vcl_fixtures.MockFS`), with Windows' errors (53 file not found, 58 already exists, 70 a locked file, 76 path not found). It models Windows, not the interpreter: a copy keeps its source's text, a relative path is read from the PC's own folder. The checker runs a BUILD through its modMain.RunHeadless and compares the folders, files and texts as well as the sheets. **Result: 165 proven, 0 differences**: every committed spec, every example that runs TESTs and all 150 corpus pairs, the 17 BUILDs and 13 file pairs among them; only `build_example.vcl`, which doesn't parse on purpose, is skipped. Bugs planted in file and BUILD code (a wrong copy status, a copy that never happens, a wrong text file, a wrong read, a BUILD step that writes nothing) are each caught. `python compiler/vclc.py sim FILES...` runs it, and CI runs it on every spec, example and pair. **What is still not proven, and why it matters:** the simulator is a model, checked against VBA's documented rules, the ForgeLib self-test and planted bugs, not against Excel itself. The practice run in real Excel (D81) and the pilot remain the final word, and any difference they show is fixed in the simulator first. **Next for D90:** Phase 2, the VCL memory; from March 2027 the simulator is how our model's VBA is proven (`docs/ai-vba-plan.md`). | Every macro the compiler writes is now run, not only checked, before it reaches Excel. |
| D101 | 19 Nov 2026 | **What Boss reported on 18 and 19 Nov 2026, his ten steps, and KGC samples.** (1) **Boss's report (18 Nov):** ATHENA Offline version 5 works on the work PC ("Tried and successful"), and step 2, asking IT for ATHENA.exe and the Codex CLI and pasting the prompt, was "Successful". Whether ATHENA.exe and the Codex CLI are now installed is not confirmed, so the pilot (ATHENA app Phase 4) still waits for that. (2) **Boss's ten steps (18 Nov), the order of work:** 1 try ATHENA Offline v5 and 2 the IT request and prompt paste (Boss, done); 3 and 4 the corpus to 150 and the prompt fixes (done: D93 to D97); 5 the VBA simulator (done: D98 to D100); next 6 the data generator (Stage A Phase 7), then 7 the benchmark (Phase 8), 8 ATHENA Offline version 6 (its Phase 3), 9 storage S1 (`vclc drive`), 10 the VCL memory (D90 Phase 2) and the day-one kit (storage S4). For model and effort Boss accepted my advice: Opus for design and review, Sonnet helpers for corpus specs (D93). Still for Boss: paste the updated prompt (D94, D97) into the Orchestrator Project; ATHENA.exe and ATHENA Offline carry the earlier prompt until new versions are published. (3) **KGC samples (19 Nov):** Boss offered KGC company document samples, "safe samples that I have taken permission for". This changes the standing rule that no real KGC file goes into Claude's prompts, for these permitted samples only, so I chose the careful reading: they may be read in a Claude Code session to learn the shape of KGC's registers and requests (sheet layouts, headings, how values are typed, what people ask); nothing from them goes into the public repo, its tests, specs, corpus or docs; recipes and FIXTUREs modelled on them use invented values in the same shape; and what was learnt is written down only in general words ("dates are often typed as text"). Timing: after step 6, because the data generator works only from the 150 proven pairs; they serve step 7 (held-out benchmark tasks that look like real registers) and the next corpus batches. Boss can widen or narrow this. | Boss's words are the record; the repo stays public and synthetic whatever is learnt from the samples. |
| D102 | 19 Nov 2026 | **D25 lifted for the model's starting point: an open-weight model may be tuned for ATHENA (Boss: "Lift d25 and let your recommendation be noted").** Boss asked which open-source model ATHENA could use, whether one could be trimmed and tuned, whether a 200 GB model could be trimmed, and how big a model I recommend at most. **My recommendation, now the plan:** (1) two candidates, built in March 2027 on the new PC and scored on the same held-out benchmark (Stage A Phase 8, `data/eval/`); the one that scores better is used, and the other is kept for comparison. Candidate A, our own model trained from zero, at most about 350 million parameters (data, not hardware, is its limit: a bigger model trained from zero on our corpus only memorises it); start at 50 to 100 million and grow only when the benchmark says it helps. Candidate B, a small open-weight coder model tuned with LoRA (QLoRA on one graphics card of 16 to 24 GB), at most about 7 billion parameters, run in 4-bit (about 5 GB); 14 billion is not planned. No giant model is trimmed: a model of about 200 GB (about 100 billion parameters) needs data-centre graphics cards just to load, would take two-thirds of the 300 GB, and loses more by heavy pruning than a small model its makers trained; both ceilings are confirmed in March, once the graphics card is known. **What is lifted:** only D25's ban on pre-trained weights and on tuning someone else's model. **My conservative choices, since Boss said only "lift":** (2) what the model learns from stays in-house and proven, as D25 and D70 say: our corpus, the data generator's output, Boss's and ATHENA's proven runs; no scraped or downloaded code, datasets or prompts are added for tuning, and no retrieval over outside sources (its memory is our proven recipes, D90). (3) Only a model whose licence allows company use without conditions: Apache 2.0 or MIT (for example Qwen2.5-Coder 1.5B or 7B, Apache 2.0, to be checked in March); its name, version, licence, model card and SHA-256 are written down beside it. (4) The open model is downloaded once onto the new PC, with IT's approval, into `ATHENA\models\base`; never into the repo or a Claude Code session; it runs offline, so no request or record leaves the PC. A model tuned on real data stays on that PC (D91). (5) Nothing else moves: the compiler first and its VBA the fallback (D31), the model's VCL and VBA used only when the toolchain and the VBA simulator prove them (D90), no model work before March 2027, and Claude stays the design and build tool. The Orchestrator prompt does not change, so Boss pastes nothing. (6) The storage plan makes room: `models\` grows from 10 to 40 GB (the base models and their 4-bit copies, about 25 GB, and the releases), `train\runs\` shrinks from 100 to 70 GB (LoRA checkpoints are small; the from-zero runs still fit). Updated: CLAUDE.md, AGENTS.md, README.md, `docs/ai-plan.md`, `docs/ai-vba-plan.md`, `docs/athena-storage-plan.md`, `docs/vcl-mvp-plan.md`, the context file and the roadmap .docx. | A tuned open model may understand loose English far better on day one; building both and letting the benchmark choose keeps the decision measured and reversible, and the data rules keep everything it learns from ours and proven. |
| D103 | 19 Nov 2026 | **The data generator, part 1: `vclc datagen` (Stage A Phase 7, Boss's step 6: "Go").** `compiler/vcl_datagen.py` makes training examples from the proven pairs, with the toolchain as the only judge. (1) **Repairs from mutants:** every mutant of a pair (the mutation score's own small bugs, `vcl_mutate.mutants`) that the toolchain refuses, because it doesn't check or a TEST fails, becomes "the request, the broken spec, the messages, the proven spec". The messages are exactly what ATHENA sends back to the AI in its repair loop (`athena_engine.prove` and `feedback`, with their codes), so the model learns the loop it will run in. (2) **Repairs from the helpers' failed tries** (`data/repair/attempts/`), for pairs stored in data/verified: each try is proven again today, so its messages never go stale; a try that passes every check but whose TESTs catch under 90% of the deliberate bugs gets the corpus gate's message and the bugs that survive. A try that passes every gate is left out (what was wrong with it, for example one TASK for a build request, needs a reader), and so is a try identical to the fix. (3) **Contrast examples:** a mutant that passes its own TESTs yet ends differently (another workbook, RESULT, files or messages): "read carefully" data, marked and never trained as a fix. A mutant that ends the same is an equivalent and is dropped. (4) **Only data/verified** is used; the 15 held-out pairs in data/eval are never mutated, repaired or paraphrased (D59), and a test proves it. (5) **Nothing generated is stored in the repo:** like `vclc export`, it is made fresh into `dist/datagen/` (git-ignored), with `summary.json` (counts per pair, the date the TESTs ran with, the commit), because derived data goes stale and the full set is about 72 MB; on the new PC it goes into `ATHENA\train\data` (D91). Two runs give the same files. **The first full run (TODAY 19 Nov 2026, 135 pairs, under an hour):** 4,432 repairs (4,362 from mutants: 863 refused by the checks and 3,499 by a TEST; 70 from the helpers' tries: 28 check, 19 test, 23 weak tests), 124 contrast examples, no mutant left out; 37 tries passed every gate and were left out. The plan expected about 4,500 repairs. Tests: `tests/test_datagen.py` (every example is what it says on c020, held-out pairs never used, same files twice, `vclc datagen`). Part 2 is the paraphrases and their check. | The toolchain already judges every spec, so every example it makes is right by construction, and ATHENA's own repair messages make the examples match what the model will see. |
| D104 | 19 Nov 2026 | **The data generator, part 2: the paraphrases (Stage A Phase 7 is complete).** Every one of the 135 training pairs now has three more wordings of its request (`paraphrase_1.txt` to `paraphrase_3.txt`, 405 in all): terse, conversational, and the same facts in another order or as steps. Two Sonnet helpers wrote them through our pipeline (D25), seeing only the requests and the facts to keep. **The check (`vcl_corpus.facts_of`, `paraphrase_problems`, run by `vclc corpus` and CI):** a paraphrase can't be proven, so it must keep, exactly and with the same capitals, every heading, sheet name and quoted text of the spec that the request names, and every number of the request (step markers like (1) aside); it may add no number; it is 20 to 1500 characters of plain ASCII; and it differs from the request and the other paraphrases. A held-out pair (data/eval) may have none (D59). **What the check can't see, and how I covered it:** the meaning. Reading samples showed two faults the check passes: a "reordered" wording that put numbered steps in another order (later steps use earlier results, so that changes the macro), and an example the request never gave. Both helpers got the rule (keep the order of the work; add no examples) and fixed their files; a script then compared the order of each request's steps in every paraphrase (none out of order), and I read a sample of each half. `vclc export` already carries the paraphrases with each pair. **The data for March, from the 135 training pairs:** 135 requests plus 405 paraphrases, each with its proven spec and fresh VBA (`vclc export`), 4,432 repairs and 124 contrast examples (`vclc datagen`, D103). Next: Phase 8, the benchmark (Boss's step 7), for which Boss's permitted KGC samples are now welcome (D101). | Three wordings per request teach the model that people say the same job in different ways, and the mechanical check keeps every fact the proven spec depends on. |
| D105 | 20 Nov 2026 | **ATHENA fills KGC's own documents, Excel and Word (`docs/kgc-documents-plan.md`).** Boss uploaded KGC samples (`Samples.rar` and five files: the marketing enquiry register, a 7-sheet cost estimation workbook, the internal Word estimation sheet and two WPS forms to ISO 15609-1) and said "ATHENA will be used to fill in such files". **His answers:** (1) ATHENA fills all of them, every Excel file and the Word files; (2) the values come from another sheet or file, the person's request, engineering rules and AI-written text; (3) ATHENA Offline makes the Word file in the browser, with no macro; (4) ATHENA Offline takes two uploaded files when a job needs two workbooks, while macros still open no second workbook until March 2027 (D36); (5) the real samples are saved in the public repo: asked where (I recommended invented look-alikes in the repo and the real files off GitHub), he chose the public repo, knowing it is public. This reverses CLAUDE.md's synthetic-only rule and D101 for these files only, from Phase 0 of the plan. **My conservative choices:** every spec, TEST, FIXTURE, corpus pair and unit test still uses invented look-alikes (`data/templates/`), never the real files; the real files are published only after the whole `Samples.rar` has been read, into `samples/kgc/` with a README; engineering rules come only from the samples' own formulas or from Boss (D25); AI-written text is marked (`AI_TEXT`) and listed for an engineer to check, since it can't be proven; Word filling and two-workbook recipes are ATHENA Offline only, and the compiler makes no VBA for them. **The plan, one PR per phase:** 0 publish the samples; 1 the document survey (`docs/kgc-documents.md`); 2 look-alike templates; 3 VCL 0.7 (template FIXTUREs, form writes, rule functions, two workbooks, AI_TEXT, the DOCUMENT kind for Word, then the switch; Boss pastes the prompt once); 4 ATHENA Offline version 6 (a copy that keeps pictures, print areas and merged cells; two files; Word; the AI's text in Review); 5 corpus batch 9, about 20 document pairs; 6 the benchmark (Boss's step 7), with KGC document jobs among the held-out items. The old version 6 scope (History, practice-run check, corpus suggestion, Help) moves to version 7. Boss asked for the plan as a file so that another session can implement it. | Boss's answers decide the scope; keeping every test on invented look-alikes keeps the proof independent of the real files, and marking AI text keeps the line between proven and unproven visible. |
| D106 | 20 Nov 2026 | **Phase 0 of the KGC documents plan: the samples are published (`samples/kgc/`).** Boss: "i will not be uploading the files to the other session so save the safe samples i gave you on the athena repo". I read all of `Samples.rar` first (11 files, opened in the container's scratch folder with a RAR reader, never inside the repo): every Word file's text, headers, footers and metadata (no tracked changes, comments or hidden text), every workbook cell, formula and comment, the two WPS PDFs, and every picture (KGC logos and the weld sketches). Besides the five files Boss uploaded on their own (identical by SHA-256), it holds three Word technical proposals (Part A, annexures A to H, for both pulsation-dampener enquiries and for the channel and floating head job) and a second internal estimation sheet, and the two WPS printed to PDF. All 11 are committed unchanged in `samples/kgc/`, with a README that lists each file and its SHA-256 and a `.gitignore` exception for their workbooks. `tests/test_samples.py` checks that the folder holds exactly those files, unchanged, and that no code, spec, test, FIXTURE or corpus file reads from it. **Noted, not acted on:** some files are marked "INTERNAL - KGC CONFIDENTIAL - NOT FOR SUBMISSION TO CLIENT" or carry client and project names, prices, an examiner's and a signatory's name; Boss chose to publish them knowing the repo is public (D105), and they are kept as he gave them. The technical proposals are a fourth kind of document for the plan: ATHENA fills them too (Word, ATHENA Offline), added to `docs/kgc-documents-plan.md`. | Boss's explicit choice, made twice; reading every file first means only what was seen is published, and the test keeps the exception from spreading into tests or training data. |
| D107 | 20 Nov 2026 | **Phase 1 of the KGC documents plan: the survey (`docs/kgc-documents.md`), and Boss's second answers.** Asked while the plan was made for this session: (1) where a new WPS's PQR values come from: **an existing WPS workbook**, read as the second file (a two-workbook job, ATHENA Offline only, D105 answer 4); (2) how the Word estimation sheet is filled: **both**, from an estimation workbook like the sample or from typed values and AI text when there is no workbook, so a DOCUMENT must work with zero or more Workbook ARGS; (3) whether ATHENA repeats a proposal's item section (Annexure B's tables) once per item: **yes**; (4) how far this session goes: Phases 1 to 3. **The survey** reads copies of the samples outside the repo and records, per document, every field with its place, kind and source (sheet, file, typed, rule, AI, fixed), the 22 jobs in a person's words, the 18 rules the samples' formulas use with their cells, and the 10 things VCL 0.6 can't say, which are also the new "KGC documents" rows of `data/gaps.md`. **Found, beyond the plan:** the two WPS put the same field on different rows (a recipe that reads one WPS and writes another finds a field by its label, which `FIND match=part` and `ROW_OF` already do); the Word documents repeat a *column* per item and a whole *section* per item, and the proposal has an *optional* section (NACE), all now in part 3f; numbers in the Word files use the Indian grouping; the register keeps notes in cell comments; `TEXT` is not on the SET_FORMULA allowlist. **My conservative choices:** the survey names fields by cell and form label and copies no client names, prices or people's names; a value a sample shows without a formula (the ASME VIII-1 design check, the WPS's qualified ranges written as text, such as 0.5t to 2t) is not a rule ATHENA may compute until Boss confirms it (D25): it is typed, or AI text marked to check; signatures and sign-off names are typed by people, never written by the AI; the contents table's page numbers can't be proven and are typed. | Boss's answers decide the scope; reading the samples before designing VCL 0.7 shows what the language needs, and recording only the rules the samples themselves compute keeps D25. |
| D108 | 20 Nov 2026 | **Phase 2 of the KGC documents plan: the look-alike templates (`data/templates/`).** `make_templates.py` writes five invented practice copies with the layouts the survey found (D107): `wps_form.xlsx` (97 merged ranges, a logo and a weld sketch, a print area on two pages, three run rows and the heat-input check outside the print area, with one run over the limit and one PQR run outside the range), `estimation.xlsx` (the same 7 sheets and kinds of formulas: ring and plate weights, SUMIF and SUMIFS by scope, mark-ups, `ROUNDUP(...,-3)`), `enquiry_register.xlsx` (merged enquiry blocks, Shell OD and kg/cm2 formulas, two cell notes, dates as text), `estimate_template.docx` and `proposal_template.docx`. `tests/test_templates.py` checks each committed file against what the script makes today (every zip part, unzipped) and what each holds, and recomputes the rules from the cells. **My choices:** the script needs only the standard library and openpyxl (the pictures are PNGs it draws itself and adds as Excel stores them, no Pillow); the workbooks hold each formula's **saved value**, worked out by the script, so a reader of "the last values Excel saved" (plan Phase 4c) finds them, and LibreOffice made to recalculate gives the same 141 values (checked once by hand, not in CI, which has no LibreOffice); the zip dates and document properties are fixed so the files are the same on every run. **The Word mark-up** (README.md): `{{Name}}` fields anywhere, the header and footer included, one of them split over two runs on purpose as Word often stores typing; a repeated row or column is a row or column of fields that the recipe names; a repeated or optional section lies between the paragraphs `{{BEGIN Name}}` and `{{END Name}}`, may hold its own repeated row, and loses its marker paragraphs when filled. VCL 0.7's DOCUMENT (part 3f) is designed on this mark-up. `.gitignore` lets `data/templates/*.xlsx` in, as for the demo. | Tests need the real layouts without the real files (D105); fixed bytes make "the file is what the script makes" checkable; saved values let a workbook be read as Excel left it. |
| D109 | 20 Nov 2026 | **VEP 0.7, KGC's own documents (`docs/vep-0.7-documents.md`): the design of Phase 3 of the KGC documents plan.** Built from the survey (D107) and the look-alike templates (D108), in seven parts, each its own PR: 3a template FIXTUREs (`FIXTURE <file> template=<name>`, read with the standard library, formulas kept with their saved values); 3b merged cells (a write inside a merged range that is not its top-left cell stops the run, `MERGE`, the `MERGED` assertion, row ops refused on a sheet with merged ranges); 3c `ROUND`, `ROUNDUP`, `PI`, `MIN`, `MAX` as Excel computes them (`TEXT` stays off the SET_FORMULA allowlist); 3d two workbooks (`TEST ... read=<file>`, a read-only Workbook argument whose formula cells give their saved values, ATHENA Offline only); 3e `AI_TEXT("...")`, listed for a person to check; 3f the `DOCUMENT` kind for Word (TEMPLATE, FIELD, REPEAT row, column or section, from a range or from values written in place, `match=` for a repeat inside a section, KEEP for an optional section, `NUMBER_TEXT` with the Indian grouping and `DATE_TEXT`, TEST assertions on the filled document; ATHENA Offline only); 3g the switch of spec.md and the prompt. Every 0.6 spec stays valid in 0.7 and gives the same results (E16). **My conservative choices:** reading a formula cell still stops a TEST (R009), even in a template, because a recipe that wrote cells can't know what Excel would recalculate; the only exception is a workbook nothing can write (3d's read workbook, a DOCUMENT's workbooks), where Excel's saved value is the truth; anything Excel or Word would do silently with lost data (a value under a merge, a row op cutting a merged block) stops the run instead; a DOCUMENT and a two-workbook recipe make no VBA. | The survey's jobs need these parts; each is proven on look-alikes before the prompt teaches it, as for every earlier version. |
| D110 | 20 Nov 2026 | **VCL 0.7 part 3a: template FIXTUREs (E16).** `compiler/vcl_template.py` reads a look-alike template with the standard library (`zipfile`, `xml.etree`), so neither the toolchain nor ATHENA Offline's page needs openpyxl for it; `Formula` moves to `vcl_fixtures.py` (still importable from `vcl_interp`) and gains the saved value, which takes no part in comparing two formulas; `Sheet` keeps merged ranges (used from part 3b). The line parser makes one FIXTURE per template sheet with its row-1 cells as headers, so every TEST check that names a sheet or a header works unchanged; the spec's own FIXTURE rules (one-word sheet names, columns in order, unique headers) don't apply to a template's sheets. In Excel, `forge_fixtures.bas` writes the values (text with the `'` guard, numbers with an exponent through `Val`), then the formulas, number formats, fills and merges. `tests/data/template_wps.vcl` sets the revision and date on both pages of the WPS look-alike: it validates, its TESTs pass, the compiler's VBA ends where the interpreter does in the simulator, and its 13 mutants are all caught. **Known, for plan Phase 4:** ATHENA.exe and ATHENA Offline bundle nothing from `data/` (a guard of their tests), so the reader finds the templates from the repo checkout, and a recipe with a template FIXTURE is refused there ("there is no data/templates/..."); plan Phase 4 (ATHENA Offline version 6) decides how they ship. | Tests on the real layouts, read the same way everywhere. |
| D111 | 20 Nov 2026 | **VCL 0.7 part 3c: ROUND, ROUNDUP, MIN and MAX (S27, S28).** Value functions with Excel's meaning: `ROUND(x, n)` half away from zero and `ROUNDUP(x, n)` away from zero, both on the 15-digit decimal Excel shows (`ROUND(2.675, 2)` is 2.68, where VBA's Round gives 2.67), n a whole number from -15 to 15 written in place (`-3` gives thousands, the estimate's selling price); `MIN(a, b)` and `MAX(a, b)` of two numbers. Numbers only, guarded like any calculation (rule 15, the type checker's `Num!`); VCL 0.7 only. ForgeLib's `ForgeRound` and `ForgeRoundUp` call Excel's own `Application.WorksheetFunction.Round` and `RoundUp`, so the macro rounds exactly as the workbook's formulas do; the simulator gives `WorksheetFunction` those two, with `semantics.py`'s meaning; 17 conformance cases, so the ForgeLib self-test has 258. **Left out:** `PI()`, planned in the VEP: the ring-weight formulas that use it are Excel formulas already (SET_FORMULA allows PI), no job computes a weight inside a recipe, and Excel's PI() and Python's pi agree only to 15 digits, so a recipe value could differ from Excel's in the last digit. `tests/data/rule_functions.vcl` fills kg/cm2 and rounded prices: proven in every stage, 17 of 17 mutants caught. **A bug found and fixed:** a negative number passed in a TEST call (`call=P(Out, 2.5, -4)`), which the grammar always allowed, stopped the interpreter and the simulator and showed as text in ATHENA Offline's defaults; all three now read it as the number. | The survey's rules (kg/cm2, prices to the next thousand) as Excel computes them; nothing a recipe doesn't need. |
| D112 | 20 Nov 2026 | **VCL 0.7 part 3e: AI_TEXT.** `AI_TEXT("<text>")` is a text value meaning its quoted text, in the interpreter and in VBA; it marks words the AI wrote (a remark, an assumption, a query) that no TEST can prove right. Its argument is one quoted text written in place (an expression is refused), VCL 0.7 only. `validator.ai_texts(text)` lists every one with its line; `vclc check` prints them as notes ("written by the AI, not proven: check it"), never as problems, and ATHENA's proof carries them (`Proof.ai_texts`) for Review and Save (plan Phase 4d). It has no conformance case: it has no meaning beyond its text. **Fixed on the way:** the compiler wrote text beyond ASCII straight into the VBA, which the linter (rightly) refuses because the VBA editor can't hold it; KGC's forms are full of ° and –, so the compiler now writes such text as `ChrW(...)` pieces, as the fixture builder already did. `tests/data/ai_text_wps.vcl` writes two remarks on the WPS look-alike: proven in every stage, 9 of 9 mutants caught. | What can't be proven is shown, not hidden; the compiler change makes every non-ASCII text compile, not only AI_TEXT's. |
| D113 | 20 Nov 2026 | **VCL 0.7 part 3b: merged cells.** The model keeps each sheet's merged ranges (a template's, D110). A value written inside a merged range must go to its top-left cell: SET_VALUE, WRITE_ROW, COPY_ROW, WRITE_ARRAY, SET_FORMULA and CLEAR of contents elsewhere in it stop the run before anything is written (FORMAT and CLEAR of formats may touch any cell). INSERT_ROW, DELETE_ROW, SORT, DEDUPE and FILTER stop on a sheet with merged cells, since Excel would cut a merged block. `MERGE(<range>)` merges two or more cells, with the whole sheet in MODIFIES: the same block again changes nothing, so a re-run is safe; an overlap with another merged range, a value outside the top-left cell (Excel would drop it) or a single cell stops the run. `MERGED(<Sheet>!<range>)` is a TEST assertion (1 or 0). **Added beyond the VEP:** `BLOCK($ws, row1, col1, row2, col2)`, a block between two corners known only at run time, because RANGE takes only a quoted A1 text and the register's MERGE needs the new enquiry's rows. In VBA, ForgeLib's `ForgeMergeCheck` (in ForgeSetValue, ForgeWriteRow, ForgeCopyRow, ForgeWriteArray, ForgeSetFormula and before CLEAR), `ForgeNoMerges` (in the row ops) and `ForgeMerge` raise the same errors; the simulator models MergeCells (False, True or Null, as Excel), MergeArea and Merge, and `vclc sim` now also compares the merged ranges. The simulator caught one real difference while this was built: VBA's WRITE_ROW wrote its first cell before refusing the second, so ForgeWriteRow and ForgeCopyRow now check the whole row first. `tests/data/merge_register.vcl` adds an enquiry with two items to the register look-alike and merges columns A to I over them: proven in every stage; its 6 surviving mutants are equivalent on the template's fixed data (column K ends where column J does, the enquiry is found from any start row). | Excel's silent behaviours with merged cells (values dropped or hidden, blocks cut) become refusals, the same in the interpreter and in the macro. |
| D114 | 20 Nov 2026 | **VCL 0.7 part 3d: two workbooks (`TEST fixture=<file> read=<other file> ...`).** A TEST may open a second FIXTURE workbook read-only; in its call, that file's name is the Workbook argument it binds (bare sheet names still mean the test workbook). No MODIFIES line may name the read workbook's argument (writes already go only through `$sheet` arguments, rule 20), each TEST checks it unchanged, and, because nothing can change it, its formula cells give the value Excel saved (a formula with no saved value stops the run: "open the workbook in Excel and save it"), the one exception to R009. The parser keeps `read=` beside the TEST's tree, so every reader of a TEST's parts is unchanged. **ATHENA Offline only:** the validator says so once per spec (a warning), the compiler refuses such a spec with that message (so `vclc build`, ATHENA.exe and the corpus's VBA never get one), and `vclc sim` lists it as skipped, never proven. Until plan Phase 4b teaches ATHENA Offline to prove such a recipe without making VBA, its proof stops at the build with that message. **A second WPS look-alike:** `data/templates/wps_form_b.xlsx` (other numbers, PQR values and IDs, every run inside its limits; LibreOffice agrees with its 27 saved values), so a TEST can tell a copied value from one already there; KGC's own samples are two WPS on one form too. `tests/data/wps_from_wps.vcl` fills the new WPS's PQR number and run table from the old one and counts the old runs whose saved T value is OK: its TESTs pass, 19 of 20 mutants are caught (the survivor loops one row further, onto a row empty in both forms). | Boss's answer (D107): a new WPS is made from an existing WPS; reading the saved values of a workbook nothing can change is exactly what Excel would show. |
| D115 | 20 Nov 2026 | **VCL 0.7 part 3f: DOCUMENT, the Word kind (ATHENA Offline only).** A third spec kind: `VCL 0.7`, `DOCUMENT`, then GOAL, NAME, TEMPLATE (a .docx in `data/templates/`), ARGS (Workbook, String, Long, Double, Boolean, Date), `FIELD <Name> = <expr>`, `REPEAT row|column table=<n> ...` or `REPEAT section <Name> ...` with `from=` a range or rows written in place (`[[...], [...]]`, Boss's typed-values route, D107) and `<Name>=<column>` binds, `match=<column>=<section field>` for a repeat inside a repeated section, `KEEP <section> IF <condition>`, FIXTURE and TEST. `compiler/vcl_docx.py` fills the template with the standard library: a field is replaced inside the run where its `{{` starts, after the paragraph's runs are read together, so the run's formatting stays (a field Word split over two runs is filled too); fields in headers and footers; a repeated row, column or section; the template's own namespaces are declared again after writing (Word reads the prefixes in mc:Ignorable); every other part of the file is copied byte for byte. Filling goes sections (and their matched repeats), then rows and columns, then KEEP, so a table in an optional section is filled before the section may go. `compiler/vcl_document.py` checks a DOCUMENT against its template: every `{{field}}` filled exactly once, every section repeated or kept, table numbers that exist, a repeat inside a repeated section matched to its row and none outside, expressions with known functions and declared arguments only (no variables), NUMBER_TEXT and DATE_TEXT formats from their lists, TEST assertions on the filled document only (FIELD_TEXT, TABLE_ROWS, TABLE_COLS, TABLE_CELL, SECTION_COUNT, TEXT_HAS, LEFT_OVER), one TEST with ERROR_COUNT = 0. The interpreter fills the document for each TEST from read-only workbooks (a formula gives its saved value, D114's rule), checks LEFT_OVER = 0 and that no workbook changed; a value that isn't a number where one is needed stops the fill (a DOCUMENT has no IF to guard it), never guessed. `NUMBER_TEXT(<x>, "<format>")` (0, 0.0, 0.00, #,##0, #,##0.00 and the Indian #,##,##0 and #,##,##0.00, rounded as ROUND) and `DATE_TEXT(<date>, "dd Mmm yyyy" | "dd.mm.yyyy" | "dd/mm/yyyy")` are a DOCUMENT's own functions (S29, 12 conformance cases, kept out of the Excel self-test, which still has 258; `tests/test_selftest.py` pins that set). The compiler refuses a DOCUMENT, `vclc sim` skips it, ATHENA's proof stops at the build with that message until plan Phase 4c; `vclc mutate` now mutates a DOCUMENT's FIELD, REPEAT and KEEP lines and compares the filled documents. `tests/data/doc_estimate.vcl` (the estimation sheet from the estimation workbook: a repeated row, a section from a sheet range, a repeated column, a section per item; 141 of 148 mutants caught, the 7 survivors read the same enquiry, client or end user from the other item row) and `tests/data/doc_proposal.vcl` (the proposal from typed values: a section per item with its own nozzle rows, the optional NACE section; 96 of 96) pass; the filled estimation sheet was opened in LibreOffice and looks right (header, logo, footer, Indian grouping). **Template fix found that way:** two tables with nothing between them show as one in Word, so the estimation template has an empty paragraph before its sign-off table and at its end. | Boss's answer (D105): ATHENA Offline makes the Word file in the browser, with no macro; checking the spec against its own template makes a missing or misspelt field a validator error instead of a `{{` left in Boss's document. |
| D116 | 20 Nov 2026 | **VCL 0.7 part 3g: the switch.** spec.md and the Orchestrator prompt teach VCL 0.7 together (their shared reference text stays identical): the version line, hard rule 25 (KGC's forms: template FIXTUREs, merged ranges through their top-left cell, MERGE with the whole sheet, no row ops on a merged sheet, a second workbook only through `read=`, the AI's own words in AI_TEXT, Word only through a DOCUMENT) and rule 26 (the layout sentence that ended rule 24), the TEST `read=` field, a DOCUMENT FORMAT block (keys, sources, NUMBER_TEXT and DATE_TEXT, its TEST assertions), MERGE, MERGED, BLOCK, ROUND, ROUNDUP, MIN, MAX and AI_TEXT with their SEMANTICS lines, the template FIXTURE line, FINAL CHECK lines, Example 5 (the proposal DOCUMENT, `vcl/examples/example5_document.vcl`, every mutant caught) and "Changes in VCL 0.7". Examples 1, 3 and 4 move to `VCL 0.7` by their first line only (E16), as at every switch; the tests that pinned 0.6 follow, the reference-text test also counts a DOCUMENT's own functions and assertions as known, `vclc sim` lists Example 5 as skipped (no VBA), and the corpus accepts 0.6 and 0.7 pairs. **My conservative choice: Boss does not paste the new prompt yet.** ATHENA Offline version 5, the one he uses, refuses any recipe whose first line is `VCL 0.7`, and neither ATHENA.exe nor Offline ships the look-alike templates or proves a DOCUMENT or `read=` recipe without VBA; so the prompt goes to the Orchestrator Project together with ATHENA Offline version 6 (plan Phase 4), with exact clicks then. The repo's prompt reaches ATHENA only through new builds, which carry the 0.7 toolchain with it. | One language version taught in one place, and no prompt that makes recipes Boss's own tools refuse. |
| D117 | 21 Nov 2026 | **Phase 4 of the KGC documents plan: ATHENA Offline version 6, the design (`docs/athena-offline.md` Phase 4).** Boss: "Go Phase 4". Five PRs: 6a the engine (an ATHENA Offline only recipe, a DOCUMENT or a `read=` TEST, is proven without VBA when the page proves it, and ATHENA.exe keeps refusing it at the build; the look-alike templates ship with the toolchain, the one part of `data/` that does; a workbook a recipe only reads is loaded with Excel's saved values, shared formulas and error values included); 6b a copy that keeps everything (only the changed cells are written into the uploaded file's XML when no row or sheet moves, else today's openpyxl copy with its warnings; an upload's merged ranges reach the interpreter); 6c two workbooks on the page; 6d Word on the page (a formula with no saved value stops the fill); 6e Review lists the AI's text and what each recipe fills, the guide, the version row, the release `kronos-offline-v6` and the exact clicks for the 0.7 prompt. **My conservative choices:** the old version 6 scope (History, the practice-run check, the corpus suggestion, Help) becomes version 7, as `docs/kgc-documents-plan.md` already says; nothing changes in ATHENA.exe beyond shipping the templates and its refusal staying as it is; a workbook is never changed in place, and the uploaded files never leave the browser (D87). | Boss's step; the 0.7 prompt is pasted only once an ATHENA he uses can run what it writes (D116). |
| D118 | 21 Nov 2026 | **ATHENA Offline version 6, part 6a: the engine.** `athena_engine.prove(..., offline=True)` proves a recipe only ATHENA Offline runs (`offline_only_spec`: a DOCUMENT, or a TEST with `read=`) by its checks and TESTs, with no VBA (`Proof.offline_only`, `ok` without a module); the page's `athena_web.check` and the wizard's runs (`Run(..., offline=True)`) prove that way, and ATHENA.exe (`offline=False`, the default) keeps refusing such a recipe at the build. Such a recipe has no starter macro, `save_module` and the wizard's save refuse it in plain words (`OFFLINE_SAVE`), the page's Save step says so instead of offering a .bas, and it is left out of "Make the changes on a copy" until 6c and 6d give it its own step. The wizard's view now also carries `offline_only` and the recipe's AI texts. **The templates ship:** `packaging/athena.spec` bundles `data/templates`, `build_offline.py` gives the page its `.xlsx` and `.docx` files (not the script), `vcl_template` finds them through `resources.ROOT` again (so inside ATHENA.exe too), and the zip's guard now allows exactly `data/templates/<name>.xlsx|.docx` from `data/`; Example 5 now gives the same answer under Pyodide as in normal Python, so D116's exception in that test is gone. `vcl_template.load(..., reading=True)` reads a workbook a recipe only reads as Excel saved it: shared and array formulas keep their saved values, error values are read as such, and a link to another workbook is no reason to refuse. | ATHENA Offline is where these recipes run; ATHENA.exe stays exactly as it was. |
| D119 | 21 Nov 2026 | **ATHENA Offline version 6, part 6b: a copy that keeps everything.** `compiler/athena_patch.py` writes a recipe's changes into the uploaded file itself when no row and no sheet moved: each changed cell's value or formula (text as an inline string, dates as serial numbers), and a fill or number format as a new cell style cloned from the cell's own, so its font and borders stay. The sheets that change and `workbook.xml` (`fullCalcOnLoad`, so Excel recalculates) are written again with their namespaces as they were; a changed formula drops `calcChain.xml`, its relationship and its content type, which Excel rebuilds; every other part of the zip keeps its bytes. `athena_book` tries it first and says `kept_everything`; then only the no-result warning applies, since nothing is lost. An upload's merged ranges now reach the interpreter, so a row op on a sheet with merged cells is refused there as the macro refuses it (D113; the one upload test that expected otherwise now expects the refusal). `vcl_docx`'s writer now keeps a part's default namespace as the default one (ElementTree gave it `ns0:`). **My conservative choices:** when the writer is not sure it falls back to today's full copy with today's warnings (a sheet list or a cell that moved, an array formula or a shared formula's first cell among the changes, a cleared cell with a note or a link, a row or cell without its address); the uploaded bytes are never changed (D87). | The KGC forms are pictures, print areas and merged blocks; a copy that drops them is no use to Boss. |
| D120 | 21 Nov 2026 | **ATHENA Offline version 6, part 6c: two workbooks.** A recipe whose TEST has `read=` (D114) now runs on uploads: the page's Save step asks for "Workbook to read from" beside "Your workbook", and `athena_book` binds it to the Workbook argument that TEST passes its read file for (`read_params`; `arguments` marks it `reads`). It is read with `vcl_template.load(..., reading=True)`, so every formula gives the value Excel last saved; a formula with no saved value stops the run in words (R057). `apply_many` now proves as ATHENA Offline proves (`offline=True`, D118) and turns a DOCUMENT away (that is 6d). The result says `read_name`, and the page says the workbook it read is not changed. **My conservative choices:** the second workbook is only ever read, never written into the copy or anywhere else, and stays in the browser (D87); a recipe that needs it does nothing without it; one workbook to read from per run, as a TEST has one `read=`. | The WPS made from an old WPS (D107) is a two-workbook job. |
| D121 | 21 Nov 2026 | **ATHENA Offline version 6, part 6d: Word on the page.** A DOCUMENT recipe now runs on the page. The Save step shows a "Fill a Word file" card: the Word template (.docx, up to 2 MB; an old .doc is refused with the way to save it as .docx), a box for each argument of the recipe, the workbook it reads (the one under "Your workbook", used as Excel last saved it), and the AI's text to read; "Fill the Word file" fills a copy of the template in the browser (`athena_book.fill_document`, `athena_web.fill_document`, the worker's `fill` job) and the page offers `<template> (ATHENA yyyy-mm-dd hh-mm).docx` to download, with what each field says, the sections it repeated, and the warnings to read first. A formula with no saved value stops the fill in words, never guessed; the template and the workbook are never changed. A DOCUMENT changes no workbook, so it has no "Make the changes on a copy" step. **A bug found by the page test, and the guard:** the worker kept a list of the jobs it accepts and silently dropped any other, so the first version's `fill` job was sent and never answered (the page showed "Checking the recipe" for ever, in every browser). `fill` is added to the list, and `tests/test_offline.py` now checks that every job the worker has a branch for is on the list and every job the page sends is accepted. **Also in this part:** the Windows PowerShell CI job passed every check of the page and then failed on `taskkill` of a launcher child that had already ended (exit 128 became the step's); the step now runs it through `cmd`, resets the exit code, and checks instead that the server is no longer answering. | Word is the other half of what Boss's documents need; one tested list of jobs keeps a new job from being dropped quietly again. |
| D122 | 21 Nov 2026 | **ATHENA Offline version 6, part 6e: Review, the guide, the version.** (1) `athena_engine.summary` gets `fills`: for a DOCUMENT its fields, repeated rows, columns and sections; for a workbook recipe the cells it writes by a literal A1 address in SET_VALUE, SET_FORMULA or FORMAT (a long list is cut at 30 with a count); a DOCUMENT's `changes` now says "nothing in any workbook: it fills a copy of your Word template". (2) The Review step shows "What it fills" and, when the recipe has AI_TEXT, a list "Written by the AI, not proven: check it" (D112), so the person reads the AI's own words before Save. (3) `docs/ATHENA_Offline_Guide.docx` (validated): in short, the four steps, what a copy keeps now, new sections 7 (a form from another workbook) and 8 (a Word file, and how to mark a Word file up as a template with {{Name}}, {{BEGIN Name}} and {{END Name}}), the version 6 table and two answers. (4) The version row 6 of `docs/athena-offline.md`, the release `kronos-offline-v6`, and the exact clicks for the VCL 0.7 prompt. **My conservative choices:** a recipe that writes cells in a loop shows no list (only literal addresses are shown, never guessed); nothing in ATHENA.exe changes. | The person must see what a recipe will touch, and which words nobody proved, before they use it. |
| D123 | 21 Nov 2026 | **ATHENA Offline version 6 is published: the release `kronos-offline-v6` (main `95bf184`).** Built by `build-offline.yml` from main with "release" ticked: the zip, its files and line endings, the browser engine against normal Python, the page in Chromium, Chromium 109 and Firefox 115, and on Windows the launcher's PowerShell server and the page through it all passed. SHA-256 `d4e1fa22d068c23dbdb71cafa728f3503e9083c476a25ba50f02deaf6d1212b7` (in `docs/athena-offline.md`). The zip was downloaded from the release with no sign-in and every offline test passed against it with skipping forbidden. **My conservative choice:** the VCL 0.7 prompt is handed to Boss only now, with a copy that can run what it writes (D116, D117); until he has version 6 he pastes nothing. ATHENA.exe is unchanged and still refuses a recipe only ATHENA Offline runs. | The prompt and the copy that runs its recipes go out together. |
| D124 | 21 Nov 2026 | **Stage C in detail: candidate B and the Codex meaning check (Boss: "trim, translate, etc. an open source AI model for ATHENA so that it is capable of translating user request to vcl and asking codex to recheck if vcl is correct"; `docs/ai-plan.md`).** Boss's answers: "trim" means shrink the file (a small coder model of 1.5B to 7B in 4-bit, about 5 GB), not cut a big model down; tune it for mechanical engineering and welding and leave out what ATHENA doesn't use; its job is English to VCL only; Codex rechecks the meaning of a proven recipe, as an option; prepare now, train in March 2027. **My recommendation, now the plan:** (1) Qwen2.5-Coder 7B and 1.5B Instruct as the candidates, each file's licence, model card and SHA-256 checked in March (D102); (2) the model is kept to ATHENA's job by LoRA tuning on our proven pairs, grammar-locked output from `vcl/grammar.lark`, and a short fixed prompt, not by cutting knowledge out, which can't be done cleanly; (3) welding and engineering words come from an in-house glossary (`data/domain/glossary.md`, invented examples) and shop-language requests paired with proven recipes, no downloaded datasets (D25), `samples/kgc/` never trained on (D106); (4) the meaning check runs only on a recipe the toolchain has proven, answers MATCH or MISMATCH with reasons in a fixed format, never lets an unproven recipe through and never changes a recipe by itself, sends only the request and the recipe (never a file, D69), and ATHENA works without it; in ATHENA Offline it is a text to copy and a box to paste (version 7); (5) the benchmark also scores the checker on the contrast examples (D103). **My conservative choices:** the check is optional; Codex stays the writer until the model passes the benchmark; `train/` may now be written as code only before March (the export, the QLoRA script, the grammar conversion, the 4-bit export), tested without loading any model, while no model is downloaded or run and no training starts before the new PC arrives (CLAUDE.md's rule stands). Updated: `docs/ai-plan.md`, CLAUDE.md, the context file. | The model should write like KGC's own shop and its meaning should be checked by a second reader, while the toolchain stays the judge (D31, D90). |
| D125 | 21 Nov 2026 | **The gaps found by the dry run of ATHENA Offline version 6 on the real samples are recorded, not fixed (Boss: "record and save the warning and the gaps and work on them later"; `docs/known-gaps.md`).** The warning: a recipe that writes over a formula in the uploaded workbook gives no warning. The gaps: the look-alike WPS form's second page sits higher than the real forms' and the real forms' rows differ; a Word section marker inside a table cell is accepted by the check and refused by the fill with a message that doesn't say what to change; a Word recipe counts tables by position, so a recipe proven on the look-alike fits a real proposal only if its tables are in the same order. **My conservative choices:** the order is the warning, the table marker, the second look-alike, then a VEP for naming tables, which Boss reads first, because it changes VCL; the corpus batch of document jobs (Phase 5) waits for the last two; nothing is fixed until Boss says go, and version 6 as published is unchanged. | Boss chose to build the model first and come back to these. |
| D126 | 21 Nov 2026 | **Model kit part 1: the training dataset export (`train/prompts.py`, `train/make_dataset.py`; Boss: "start building the model"; `docs/ai-plan.md` Stage C, D124).** `python train/make_dataset.py` writes `train.jsonl`, `val.jsonl` and `manifest.json` into the git-ignored `dist/train/` from `data/verified` and `vclc datagen`: `write` examples (the request and each of its 3 paraphrases to the proven recipe) and `repair` examples (the request, a recipe that did not pass and the toolchain's own messages to the proven recipe), as chat messages with a short fixed prompt of the model's own (`train/prompts.py`), which ATHENA's model adapter will reuse in March so the text it runs with is the text it was trained on. **My conservative choices:** the model's reply is the bare recipe, no code fence, since the grammar-locked generator allows nothing else; a repair is one turn (request, failed recipe, messages), so the loss is on the recipe alone; every real failed try is kept and mutant repairs are capped at 10 per pair (`--repairs-per-pair`) so 4,432 near-identical repairs don't drown 540 writing examples; the split is by pair from a hash of the id, a tenth to validation; the export stops if any held-out id, request or recipe turns up (D59) or a repair names a pair that is not in `data/verified`; the contrast examples are left out (they score the meaning check); lengths are counted in characters, since no tokenizer is loaded before March; the corpus is VCL 0.6 and the prompt names no version, so the migration to 0.7 can come later without retraining the prompt; `tests/test_samples.py` now also scans `train/` for the real samples. Nothing downloads, loads or runs a model. | The dataset is the part of the model that can be built and proven now; every later piece (grammar, QLoRA, 4-bit) reads it. |
| D127 | 21 Nov 2026 | **Model kit part 2: VCL's grammar for the offline runner (`train/grammar_gbnf.py`, `train/gbnf_check.py`, `train/vcl.gbnf`; Boss: "the grammar conversion, which turns vcl/grammar.lark into the runner's grammar so the model can only write text that parses as VCL").** `python train/grammar_gbnf.py` reads `vcl/grammar.lark` with its own small reader (the EBNF is kept as written, so no left recursion appears, which GBNF forbids; a lark regex terminal is translated, its look-ahead dropped, a negated class never runs over a line end) and takes the file's shape from `compiler/vcl_parse.py` (the versions, the TASK, BUILD and DOCUMENT key orders, `START`), then writes `train/vcl.gbnf` for llama.cpp's `--grammar-file`; a test keeps the committed file current and the converter stops if the parser has a key or the grammar a statement kind it doesn't know. `train/gbnf_check.py` is an independent reader of the GBNF text, so the output is tested with no runner and no model. **Result:** it accepts all 154 VCL 0.6 and 0.7 recipes in the repo (135 corpus pairs, 15 held-out items, 4 examples); rejects 15 hand-made breakages (a missing bracket, keys out of order, no ERR or TEST, an OP too deep or too shallow, a code fence, talk before the recipe, a missing final newline); gives the real parser's verdict on about 98% of 23,000 mutated lines (the rest: only one space between tokens is allowed, and two words with no space between them are accepted, which the validator catches; so is CASE after CASE_ELSE, V115). **My conservative choices:** the grammar is the model's canonical form (`vclc fmt`'s: keys padded to column 9, steps indented 2 spaces a level), because ATHENA runs `vclc fmt` on the reply anyway and the model is tuned on canonical text; it is slightly stricter than the parser where the validator is (GOAL of 10 to 200 printable characters, a TASK needs PROC, KIND, MODULE, an OP, ERR, FIXTURE and TEST lines; a block opener needs a body; CASE only under SELECT_CASE; a BUILD repeats its own version in every TASK); steps nest at most 10 levels (the corpus uses 6); only VCL 0.6 and 0.7 are written; a `# QUESTION:` reply is not allowed (the model is trained to write recipes only; `questions=True` allows it); the grammar names no op or option (the validator's catalogue does); where a rule can't be said in GBNF the grammar is looser, never stricter, than lark. | A small model's commonest failures are unbalanced brackets, wrong key order and wrong indentation; the grammar removes them before the validator sees the reply. |
| D128 | 21 Nov 2026 | **Model kit part 3: the QLoRA tuning script and the 4-bit export (`train/qlora_train.py`, `train/export_model.py`, `train/requirements-train.txt`; Boss: "the QLoRA tuning script and the 4-bit export right away").** `qlora_train.py` checks the dataset (its files match the manifest's SHA-256, its prompt is `train/prompts.py`'s today, no held-out id), refuses an output inside the repo and a drive that would fall below its 30 GB reserve, loads the base model in 4-bit (NF4, double quantisation), adds LoRA (r=16, alpha=32, every linear layer) and trains with the model's own chat template with the loss on the recipe only; it writes `adapter/`, the tokenizer and `run.json` (settings, dataset hashes, library versions, losses). `export_model.py` merges the adapter into the 16-bit base, makes a GGUF with llama.cpp's `convert_hf_to_gguf.py`, stores it with `llama-quantize` (Q4_K_M by default, about 4.5 GB for 7 billion parameters), copies `vcl.gbnf` beside it and writes `model.json`: the base model's name, version, licence, model card and the SHA-256 of every base file (D102), the run's record, the dataset's, prompt's, grammar's and model file's SHA-256, and whether it was tuned on real data (then it never leaves the PC, D91). **Never run:** both are code only and have not loaded a model; what can be tested without one is (the dataset checks, the loss mask on a stand-in tokenizer, the guards, the plan, the commands as lists, the whole export with stand-in commands, and that importing them loads no model library). **My conservative choices:** both do nothing but plan and check unless `--go` is given; the first run in March is `--smoke` (24 examples, 10 steps); an example longer than `--max-seq-len` (8192 tokens by default, for a 24 GB card; about 2 to 8% of the 1,935 examples are that long) is skipped and counted, never cut, since a cut recipe teaches the wrong ending; a repair is one turn, so the loss never falls on the broken recipe; the adapter must have been tuned from the base it is merged into; the libraries are listed unpinned in `requirements-train.txt` and pinned with their hashes on the new PC from the offline mirror (they can't be checked from the cloud); llama.cpp (MIT) is built on the new PC with IT's approval and is not part of the repo. | The kit is ready to run on day one in March, and every step that can fail without a card has already been tried. |
| D129 | 21 Nov 2026 | **ATHENA's recipe finder, the engine (`compiler/athena_finder.py`, `data/library.json`; ATHENA Offline version 7, part 7a; Boss: "right now I won't be using Codex and practicing with samples so it is safe. Implement the AI and give me ATHENA", and his answers: the recipe finder, find and adapt, no gap fixes now, the finder first).** No model can be trained here (no graphics card) or run on Boss's PC (no installs; Chrome 109 has no WebGPU), so ATHENA's own AI until March is D90's memory: retrieval over our own proven recipes, which D25 allows. `data/library.json` holds every pair in `data/verified` and the 3 demo recipes (138), each with its request, paraphrases, GOAL, the columns its FIXTUREs say it reads and what it changes; it is built by `python compiler/athena_finder.py --build` and a test keeps it current; never `data/eval`. `search()` ranks it with BM25 over the request, paraphrases and GOAL, word forms folded and shop words mapped by an in-house synonym table, with a bonus for a recipe whose columns the person's workbook has. `adapt()` renames the columns a recipe reads to the workbook's own headings where the match is sure (the same name written differently, a known abbreviation, or one close spelling), never a heading with a comma, a quote or `]`, never a column two sheets spell differently, and proves the renamed recipe again; if it is not proven the original comes back. **Measured:** a paraphrase, left out of the index, finds its own recipe first 404 times in 405 and in the top 3 every time; with its own pair hidden, a corpus request finds a recipe of the same family 59% of the time (80 of 135), and match strength does not tell right from wrong, so the page never claims a match is right: Review's proof and the person's reading decide. On the 15 held-out requests, measured once and not tuned on: the top recipe is of the same family for 9 and shares a register for 10. Adding family words to the index and leaving the column names out changed nothing, so neither is in. **My conservative choices:** the finder never writes new logic, only finds a proven recipe and renames columns; nothing is renamed without the person's tick (part 7b); a request that matches few words says so; the same library ships in ATHENA.exe (`packaging/athena.spec`) and in the offline zip (the one file of `data/` besides the templates), and the exe's window is unchanged. | Boss can practise ATHENA on his samples today with no AI chat and nothing online. |
| D130 | 22 Nov 2026 | **ATHENA Offline version 7: the recipe finder on the page, the guide and the version (parts 7b and 7c).** Step 1 gets the card "Or find a proven recipe" (`web/index.html`, `web/app.js`, the worker's `find` and `adapt` jobs): up to five of the closest library recipes, each with what it does, the words it matched, what it changes and how many of its columns the person's workbook has; "Use this recipe" lists the sure column renames with a tick each and the columns ATHENA can't match, and "Check this recipe" renames, proves again and hands the recipe to the wizard's `recipe` action, so Review ("From ATHENA's library (<id>)"), Save and the copy are unchanged. The finder reads only the sheets a recipe's first TEST passes to the macro, so a practice-only sheet (the demo's Notes) is never reported as missing. **A bug found by the page test, and the guard:** the page merges its own job number under `id`, so a job field `id: <recipe>` overwrote it and the page waited for ever; the field is `item`, and `tests/test_offline.py` now refuses any job with an `id` field (the same kind of silent hang as D121's `fill`). The browser's Python gives normal Python's answers for `find`, `propose` and `adapt`. **The guide** (`docs/ATHENA_Offline_Guide.docx`, edited in place as for version 6, since its script is still at version 5; LibreOffice opens it): a line in "In short", a new section 6 "Finding a proven recipe" (later sections renumbered), version 7 in "What it can do today" and two answers. **My conservative choices:** 7a and 7b went in one PR (#130), because the half-finished page had to be saved on the same branch when Boss said "save and stop"; the old version 7 scope is version 8; the finder never writes new logic and the page never claims the closest recipe is the right one. | Boss can practise ATHENA today with no AI chat. |
| D131 | 22 Nov 2026 | **ATHENA Offline version 7 is published: the release `kronos-offline-v7` (main `2ecc140`).** Built by `build-offline.yml` from main with "release" ticked: the zip, its files and line endings, the browser engine against normal Python, the page in Chromium, Chromium 109 and Firefox 115, and on Windows the launcher's PowerShell server and the page through it all passed. SHA-256 `fd8bbc8d6058dfb57488fb5af1cd765364eb63b21b5855deb6ec66483a5321b0` (in `docs/athena-offline.md`). The zip was downloaded from the release with no sign-in, a build of the same commit and date in the cloud container gave the same bytes, and every offline test (43) passed against the downloaded zip with skipping forbidden. **My conservative choice:** nothing changes for the Orchestrator prompt (version 7 adds no language), so Boss pastes nothing new. | Boss gets an ATHENA that finds a proven recipe for his job with no AI chat. |
| D132 | 23 Nov 2026 | **Engineering calculation recipes: recorded and saved for later (Boss: "Save this for later").** Boss asked whether ATHENA can do mechanical engineering calculations on its own. It can't: it knows no engineering (no ASME VIII, shell thickness rules, hydrotest factors, material strengths or code editions). It can work out a formula it is given, in a recipe's arithmetic (+, -, *, /, ROUND, ROUNDUP, MIN, MAX) or as an Excel 2016 formula written into the workbook (SET_FORMULA's allowlist has SQRT, PI, POWER, SUMPRODUCT and the like), and its TESTs prove the arithmetic the recipe states, never the physics or the units; the recipe finder's library holds register jobs, no design calculation. The idea offered: calculation recipes in the library, built from formulas Boss supplies or approves. **My conservative rules for when Boss says go:** a formula only from Boss or a source he names, never one an AI chat or Claude made up; each recipe tested against his own hand-worked examples; the units in its GOAL and column names; the engineering stays his responsibility, and Review says so. Nothing is built until he says go. | ATHENA must never look as if it knows engineering it doesn't. |
| D133 | 25 Nov 2026 | **ATHENA gets mechanical engineering and welding knowledge: the plan (`docs/engineering-knowledge-plan.md`; Boss: "what about giving athena mechanical engineering and welding knowledge? plan according to your recommendations"; D132's saved idea, now go).** Boss's answers: all four kinds (welding WPS/PQR rules, vessel design checks, estimation rules, a glossary); the formulas from KGC's own samples, listed by me and confirmed by him once, each with a worked example; values from licensed code books only in his own workbook, read as "Workbook to read from" and never stored; the glossary and the welding rules first, then the document corpus batch and the benchmark, then the vessel design checks. **The plan:** three layers (words, rules, tables), phases E0 this plan, E1 the glossary (`data/domain/glossary.md`, read by the recipe finder and the training data), E2 the rule sheet Boss confirms (`docs/engineering-rules.md`), E3 the welding recipes on the look-alike WPS, E4 the estimation and vessel-data recipes, E5 invented look-alike code tables read from a second workbook, E6 the ASME design checks only once Boss gives each formula, its code edition and a worked example. **My conservative choices:** a formula only from a sample's own formula or from Boss, never from an AI chat or Claude's own knowledge (D132), each naming its source; units in the GOAL and the column names; Review says every engineering result is preliminary and checked by a qualified engineer, and ATHENA never approves, signs or certifies; code-book values never enter the repo, a test, a Claude prompt or the training data; glossary words are used to understand requests, never given as answers; the 0.5t to 2t rule, written only as text in the samples, waits for Boss's confirmation; a VCL change (PI, SQRT, POWER) only if E3 needs it, with its own design note. | ATHENA must be able to use KGC's engineering without ever looking as if it knows more than KGC told it (D132). |
| D134 | 25 Nov 2026 | **Engineering knowledge E1: the glossary (`data/domain/glossary.md`; Boss: "go").** 84 terms in six areas (welding, vessel, NDE, quality, estimation, shop), each with a plain meaning and the ways people write it, taken from the words KGC's own documents use, written by Claude through our pipeline for Boss to read and correct. **How it is used:** `athena_finder.glossary_groups()` takes each row's term and one-word spellings; at `--build` they ride inside `data/library.json` (key `glossary`), and loading the library adds them to the finder's word groups (`use_glossary`), the built-in SYNONYMS winning where a spelling is already known, so ATHENA Offline and ATHENA.exe need no new file. **Measured:** the corpus scores are unchanged (paraphrase finds its own recipe 404 of 405 top 1, 405 top 3; same family 80 of 135 with its own pair hidden); in shop words, "Flag the welds where MPI or DPT found a defect" now finds an NDE recipe (c131; before, c004), and "... no MTR" matches the certificate recipe at strength 1.0 (before 0.8). Requests about enquiries or quotations still find nothing good, because no recipe does those jobs yet (the document batch will). **My conservative choices:** the glossary is for understanding requests, never for answers, and holds no engineering value (a test refuses a number with a unit in a meaning); spellings too short or too common to mean one thing are never matched (`GLOSSARY_SKIP`: a, e, t, v, ai, id, od, ca, de, dt, ht, hi, sr, bm, rm, oh, pass); a spelling may belong to one row only, and a row may join at most one built-in group (tests); the training data uses the glossary later, with the shop-language requests. | Shop words like MPI, MTR or WPQR now reach the recipes that already do those jobs, with nothing the glossary says ever used as a fact. |
| D135 | 25 Nov 2026 | **Engineering knowledge E2: the rule sheet for Boss (`docs/engineering-rules.md`; Boss: "do the benchmark and remaining steps according to your recommendations").** 18 rules, each a formula KGC's own samples use, with its units, its source cell and the sample's own worked example: welding W1 to W8 (heat input lowest and highest of a run, of a PQR run, within the WPS limit, PQR run inside the WPS range, k-factor 0.6 for process 141, qualified thickness 0.5t to 2t, WPS limits from the PQR at 1.25 and 0.75 times), vessel data V1 and V2 (Shell OD, bar to kg/cm2), estimation E1 to E8 (ring, plate and pipe weights, consumable, overheads and contingency, selling price rounded up to the next 1,000, USD price, price per kg). Every worked example was recomputed from its formula and equals the result the sample saved. **My conservative choices:** W7 and W8 are marked "needs your word", because the samples write them as words or typed numbers, not formulas; for W8's minimum the sheet asks which way to round (the sample's 0.99 rounds 0.994 down, which widens the range); the ASME design checks and code-book values are not on the sheet (E6, E5); E3 (the welding recipes) waits for Boss's "confirmed", and the benchmark goes on meanwhile; tests never use the samples' numbers (D105), so the sheet's examples stay in the document. | Boss confirms each rule once, against KGC's own worked numbers, before any recipe uses it. |
| D136 | 25 Nov 2026 | **The benchmark, Boss's step 7 (`vclc bench`, `compiler/vcl_bench.py`, Stage A Phase 8; Boss: "do the benchmark and remaining steps according to your recommendations").** The 15 held-out items in `data/eval` are scored for any writer. A writer sees an item's request and its **contract**, taken from the reference recipe (a TASK's PROC, KIND, ARGS and RET; a BUILD's NAME and its modMain.RunHeadless SIG), nothing else (`vclc bench --prompts DIR`). A candidate is scored at four levels: **V** it checks; **T** its own TESTs pass and it builds, as ATHENA proves it; **M** its own TESTs catch at least 90% of the deliberate bugs (the snapshot mutation score); **H** its macro passes the hidden reference TESTs, its own FIXTURE and TEST lines replaced by the reference's. **A change from the design (`docs/vep-0.6-stage-a.md` section 7), my choice:** M and H are scored apart, each needing T, because the first baseline showed 6 right macros whose own practice data was too thin for M; gating H on M would have called them wrong. The headline is H (the macro is right); beside it **strict**, right and strong, the recipe the corpus would store as it is. The reference recipes reach T, M and H on all 15 (a test). **The baseline (25 Nov 2026, `data/results/bench/2026-11-25-claude-baseline/`):** Claude as the Orchestrator (Sonnet helpers that read only the VCL 0.7 prompt and the item's prompt, with ATHENA's up to 3 tries and the toolchain's own messages, never the hidden TESTs): first try **9 of 15 right** (13 checked and passed their own TESTs), after 3 tries **10 of 15 right**, 4 of 15 strict. The 5 wrong: two cleared rows with a blank key that the reference leaves alone (D22's rule), one returned 0 instead of -1 when its input was missing, one missed a rule the request states for some rows, one counted one too few. 9 of the 15 had own TESTs catching under 90%: thin practice data is the most common weakness. These are prompt lessons for later; the prompt is not changed here. **My conservative choices:** the candidates are stored for the record and never trained on, paraphrased, repaired or put in the finder's library (`data/results/bench/README.md`); the date the TESTs run with is fixed per run; a candidate that renames anything in its contract can never be right; this baseline is what the March 2027 model must beat (D31, D102). Not yet scored: the Codex meaning check on the contrast examples (D124), and KGC document jobs among the held-out items, which come with the document corpus batch. | A scoreboard nobody can game with weak tests of their own, and a first measure of how often the AI writes the right macro: 2 in 3. |
| D137 | 25 Nov 2026 | **The corpus takes recipes only ATHENA Offline runs, ready for the document batch (`docs/kgc-documents-plan.md` Phase 5).** A Word recipe (DOCUMENT, D115) or one whose TEST reads a second workbook (`read=`, D114) makes no VBA, so `vcl_corpus.check_item` skips the VBA build for it (ATHENA proves it the same way, D118) and keeps every other gate: valid, canonical, every TEST passing, at least 90% of the deliberate bugs caught. A DOCUMENT's steps for `meta.json` are its FIELD and REPEAT lines. `vclc datagen` proves mutants as ATHENA Offline does (`offline=True`), so a Word recipe's mutants are not mistaken for repairs. The VBA simulator test now expects exactly the specs that make no VBA to be skipped (computed, not listed by hand). New family `documents` (25 planned: 20 to train on, 5 held out) and registers `wps`, `estimation`, `enquiry`, `estimate_sheet`, `proposal`. The 25 requests of batch 9 are written (`data/batches/batch_09.json`). **My conservative choices:** the known notes such a recipe carries (V344 a second workbook, V389 a DOCUMENT) are accepted only when listed in its `accepted_warnings`, as any warning is; no request in batch 9 computes an engineering rule (heat input, Shell OD, kg/cm2, weights or prices) until Boss confirms the rule sheet (D135); a test stores a Word recipe and a two-workbook recipe through `corpus-add`. | The corpus must hold the jobs ATHENA now does, proven by the same gates. |
| D138 | 25 Nov 2026 | **Two small VCL 0.7 additions found by the document corpus batch (Boss: "do the benchmark and remaining steps according to your recommendations").** Batch 9's helpers (who see only the prompt) could not write three of its 25 jobs, and the gaps were the language's, not theirs. **1. A sheet name in quotes in a TEST call:** a look-alike template keeps its sheets' own names (D110), so `Enq Summary` or `Assumptions & Clarif.` could be read in an assertion (`'Enq Summary'!B3`, D57) but never passed to a Worksheet argument (V200). Now `call=StampEnquiry('Enq Summary')` passes it, written as an assertion writes it ('' for a quote in the name). The grammar's `call_arg` takes QSHEET; the line parser unquotes it and keeps where it was (`Test.quoted`); the validator, the interpreter, the VBA simulator check, the pilot, ATHENA's argument defaults and sheet hints all read it; it is refused for any argument that is not a Worksheet, in a DOCUMENT, and before `VCL 0.7`. spec.md's "Sheet names have no spaces, so TEST calls can use them bare" was wrong for templates and now says so for `sheet=` only. **2. `REPEAT ... from=[]`:** a Word recipe with none of a repeated part (a proposal with no equipment sections, a table with no query rows) could not be written: an empty list did not parse, and `KEEP <section> IF FALSE` demanded a FIELD line for every field inside the removed section, which no TEST could check (c184's TESTs caught 36 of 60 deliberate bugs; with from=[] they catch 35 of 35). The filler already removed a part with no rows. A `REPEAT section` from=[] binds no fields and needs no REPEAT for the tables inside it; a row or column from=[] still names its fields, so it is clear which row is removed. **Found on the way:** the practice run (D81) never built a template FIXTURE, so a template recipe's practice .bas would have run on missing sheets; it now says, as for a whole-workbook recipe, that there is no practice run yet. **My conservative choices:** additions only, so the version stays 0.7 and every spec gives the same results; quotes only for a Worksheet argument; the third gap of the batch, practice data that varies on a template (c162, c163, c166), needs a FIXTURE design of its own and is recorded in `data/gaps.md`, not faked around. Boss pastes the updated prompt once, with the next ATHENA Offline release. | The look-alike forms keep KGC's real sheet names, and a Word recipe must be able to say "none of these". |
| D139 | 26 Nov 2026 | **Scoring Word recipes fairly: no deliberate bug that can change nothing, and the benchmark's contract for a DOCUMENT.** Batch 9's second round showed six Word recipes whose own TESTs caught every deliberate bug that could matter and still failed the 90% floor, because the mutation scorer made two kinds of "bugs" that are the recipe itself: a FIELD already `""` turned into `""` (the same line), and a `REPEAT ... from=[]` with a column number changed (no rows, so no column is ever read). `vcl_mutate.doc_mutants` now never yields a line equal to the original, and on a `from=[]` line changes only the numbers before it (`table=<n>` still changes, which removes another table). The counts of caught bugs stay the same (c179 21, c180 53, c181 14, c182 14, c183 34, c184 16): only the impossible ones are gone. **The benchmark** (D136) now gives a DOCUMENT's contract, its NAME, TEMPLATE and ARGS, so held-out Word jobs can be scored; a test scores the practice proposal at T+M+H and a changed table value as wrong on the hidden TESTs. **Found on the way:** a Word recipe could declare an argument it never reads, so ATHENA Offline would ask for a value or a workbook upload for nothing (two batch 9 recipes did); the validator now refuses it in a DOCUMENT. **My conservative choices:** the floor stays 90%; only mutants that are provably no change are dropped (an identical line, a column of zero rows), never a mutant that merely survives; TASK and BUILD mutants are untouched, so every stored score stays as it was. | A floor that fails right recipes teaches nothing; one that only drops impossible bugs is still the same floor. |
| D140 | 26 Nov 2026 | **Corpus batch 9, KGC's own documents (`docs/kgc-documents-plan.md` Phase 5; Boss: "do the benchmark and remaining steps according to your recommendations").** 25 requests (`data/batches/batch_09.json`) written as Boss would type them: WPS forms, the estimation workbook, the enquiry register, the internal estimation sheet and the technical proposal in Word. Sonnet helpers who see only the VCL 0.7 prompt and the layouts of the look-alike templates wrote them, up to 3 tries a round, gated as ATHENA proves a recipe (D137) and at the 90% floor. **22 stored:** 17 to train on (c160, c161, c163 to c167, c169, c171, c172, c174, c175, c178 to c180, c182, c184) and 5 held out in `data/eval` (c162, c168, c173, c177, c181: two Word jobs, two TASKs on templates, one two-workbook job), so the benchmark now has 20 items. Family `documents` 23 of 25. **c170 not stored:** it passed, but it adds numbered rows to the same Assumptions sheet as held-out c168 and starts with the same lines, so training on it would teach the held-out answer (`tests/test_train_dataset.py` caught it). **2 retired as language gaps** (`data/gaps.md`): c176 needs a value worked out per row of a Word table (an item's total), c183 needs a REPEAT that takes only one enquiry's rows of a register. **On the way:** the first round could not say three jobs (D138 answered two; the third, varying practice data on a template, uses a plain FIXTURE with the template's headings), and right Word recipes failed the floor on bugs that change nothing (D139). **My review sent back 9 recipes that had passed:** one that assumed the practice form's row numbers for a list (c167), four Word recipes that filled parts nobody asked for with blanks or invented text (c176 to c178, c180's invented nozzle rows), one that marked the user's own words as AI text (c182), two that declared a workbook they never read (c180, c182; D139's new check), and one whose TEST wrote today's date as fixed text, hidden because my gate pinned the date (c165; the gate now runs on the real date). Each came back right or was retired. **My conservative choices:** the helpers' brief added four rules the prompt implies (leave unasked parts out, a plain FIXTURE when a template can't vary, a list is read to its last row, typed words are never AI_TEXT); they become prompt wording only with Boss's paste, listed in `data/gaps.md`; c180's request now gives the nozzle rows (the first wording named rows without their contents); the requests of held-out c162 and c168 each gained one sentence saying what their hidden TESTs check (the count returned and blank cells kept; a row added on every run), because the first benchmark run on them showed a writer can't know it from the request (D141); no stored pair computes an engineering rule (D135 waits for Boss). Not yet: Claude's benchmark score on the 5 new held-out items. | The corpus now holds the document jobs ATHENA does, each proven and each reviewed for meaning, not only for passing. |
| D141 | 26 Nov 2026 | **The benchmark on KGC's own documents: Claude's score on the 5 held-out document items (`data/results/bench/2026-11-26-claude-documents/`; Boss: "do the benchmark and remaining steps according to your recommendations").** The same protocol as D136's baseline (Sonnet helpers, the VCL 0.7 prompt with D138, the item's request and contract and the template layouts ATHENA attaches, up to 3 tries with the toolchain's messages, never the hidden TESTs). **First try: 0 of 5 right** (four did not check: a FIXTURE file name, a heading on row 3, a +boundary count, a KEEP left out; one was wrong). **After 3 tries: 3 of 5 right** (c162, c173, c181), **2 of 5 right and strong.** The two misses: c177 invented an assumption the request never gave, where the reference leaves that part of the Word sheet out; c168 put a Status column in without its heading and marked the user's own words as AI text. Both are batch 9's prompt lessons (`data/gaps.md`), not yet in the prompt. **Fairness, my choice:** the first run showed two items whose hidden TESTs check what their request never says (c162: the count returned, and blank cells of the old WPS left alone; c168: a row added on every run, where the writer's guard against a re-run was a sensible choice). Their requests each gained one sentence before the items were stored (PR #140), and a fresh writer wrote them again; the first run's recipes are kept in `unclear-wording/` (0 of 2). **My conservative choices:** an item is fixed only by stating what its hidden TESTs already check, never by changing the reference or its TESTs; the score is reported apart from the 15-item baseline (the items are new and harder: the first try never checked); the prompt is not changed here (the lessons wait for Boss's next paste). | KGC's documents are harder for the AI than the registers: 3 of 5 right after 3 tries, and none on the first; the four prompt lessons are the cheapest way up. |
| D142 | 26 Nov 2026 | **Batch 9's prompt lessons go into spec.md and the prompt (hard rule 25).** Five things the document batch (D140) and its benchmark (D141) showed writers get wrong, said once in rule 25: text the user typed is never AI_TEXT; a list on a form is read to its last used row, never at the practice form's row numbers (a form's fixed cells keep their addresses); a column the recipe adds gets its heading; when a template can't vary enough for the TESTs, test on a plain `sheet=` FIXTURE with the template's headings; and what the request doesn't give is left out of a Word template (`from=[]`, `KEEP ... IF FALSE`, `""`), never filled with placeholder text. No language change: every spec gives the same results. **My conservative choices:** wording only, in rule 25 beside what it qualifies, and in the changelog; the benchmark is not re-run here, so D141's score stays the score of the prompt before this change, and the next run measures the new wording. Boss pastes the prompt once more. | The cheapest way to raise the document score is to say what the writers kept getting wrong. |
| D143 | 26 Nov 2026 | **ATHENA Offline version 8 is a refresh: today's toolchain, prompt and library, no new screens; the old Phase 3 scope (History, the practice-run check, the corpus suggestion, Help, the Codex meaning check) becomes version 9.** Version 7, the copy Boss has, carries the toolchain of 22 Nov 2026: a recipe written to today's prompt (a sheet in quotes, `from=[]`, D138) would be refused there, so the new prompt must reach Boss together with a page that runs it. Version 8 also brings what D134 promised for the next release (the glossary in the recipe finder) and the finder's library with batch 9's 17 document recipes (D140). **My conservative choices:** a separate small release rather than waiting for version 9's screens, so the prompt paste is never ahead of the page; nothing on the page changes but the version line; checked by `build-offline.yml` as every release (today's Chromium, Chromium 109, Firefox 115, PowerShell). | Boss pastes the new prompt only with an ATHENA that understands it. |
| D144 | 26 Nov 2026 | **ATHENA Offline version 8 is published: the release `kronos-offline-v8` (main `3037f4d`).** Built and checked by `build-offline.yml` (the page on today's Chromium, Chromium 109 and Firefox 115, the PowerShell server on Windows) and published with its SHA-256 `d5578d8805c58d7a77a648ac84591f9fa29d9ac395074a1fd5f082a1aff22b1d`; the zip downloaded from the release has that SHA-256 and is byte for byte the zip `build_offline.py` built in the session from the same commit. It is the copy Boss is handed; with it he pastes the updated prompt (D138, D142). | The version list records what Boss runs. |
| D145 | 27 Nov 2026 | **ATHENA Offline version 9, part 1: History (Boss: "go"; the model switched to Sonnet to spend his window well).** `web/history.js` keeps each run in the browser's IndexedDB (newest first, at most 200) when the person saves a macro, makes a changed copy or fills a Word template: its kind, the recipe's title, the request typed, the recipe, and the names of the files used. **Never a file, a workbook's cells or a Word text**, so nothing a real workbook holds is kept. A History card at the bottom of step 1 shows the list, with "Download the run record" (plain text) and "Clear the history". Every read and write is in try/catch; where the browser keeps nothing, the list lasts until the page closes and says so. **My conservative choices:** a card on the Ask step rather than a new step or window (no layout change for Chrome 109 and Firefox 115); the run record carries the request, because the recipe alone does not say what was asked; the page test (Chromium here, CI also on Chromium 109 and Firefox 115) saves a macro, reads the History, downloads the record and clears it. The guide (`docs/ATHENA_Offline_Guide.docx`) gets History with the last part of version 9, not before. | Boss can see what he did and send a run to Claude Code, with nothing from his files leaving the PC. |
| D146 | 6 Dec 2026 | **The checks pass on Windows too (Boss: "Do this task here", after setting the repo up on Boss's PC from the zip).** With Python 3.11.9 from python.org on Windows 10, the unit tests had 8 failures and 2 errors and `gen_context.py --check` failed, while all of them pass on Linux CI. Three causes, small fixes: `tests/test_corpus.py` wrote `task.txt` without `encoding="utf-8"` (cp1252 on Windows), now UTF-8 like the rest of the file; `train/make_dataset.py` wrote `train.jsonl` and `val.jsonl` with Windows line endings, so their SHA-256 never matched the manifest's and `qlora_train.py` would refuse any dataset made on Windows: it now writes `newline="\n"`, the bytes the hash is of; `gen_context.py` named the VEPs `docs\vep-...` on Windows: now `as_posix()`, and it writes the context file with `newline="\n"`, so regenerating it on Windows gives the same bytes as on Linux. No test, check or threshold changed. **My conservative choice:** `vclc all` on Windows still writes `dist/*.bas` with Windows line endings; Git sees the same content (`git diff` is empty), but `git status` lists the three committed modules until `git restore dist`. Left as is: the VBA editor imports a module most safely with Windows line endings, and the macros are for Windows Excel. | A check that fails only on Windows hides real failures on Boss's PC, where the checks also run (AGENTS.md), and on the Windows PC that makes the dataset in March; the fixes change only how files are written, not what is checked. |
| D147 | 6 Dec 2026 | **ATHENA always uses Claude Code; Codex is removed (Boss: "make changes so that kgc athena will always be using claude code instead of codex").** Boss's answers to my questions: the company and IT have already approved Claude (this replaces D69's ChatGPT wording for ATHENA; past rows stay as written); remove Codex completely, with no fallback; retire Codex's helper role (D83); install the Claude Code CLI on his PC to test it for real, plus a Windows CI job. What changed: `ClaudeAI` in `compiler/athena_ai.py` replaces `CodexAI`, behind the same interface (`ask`, `ping`, `cancel`, `reset`, `program`, `check`, `signed_in`) and with the same safety. The command line is `claude -p --output-format stream-json --verbose --tools "" --no-session-persistence --safe-mode --strict-mcp-config --disable-slash-commands --permission-prompts none`: one answer and exit, no tools at all (it can't run commands, read files or search the web), no session kept, none of the PC's own Claude settings, plugins or MCP servers, nobody to ask for permissions; the prompt and the conversation go on stdin (D72), from an empty `<data>/claude` folder, with no console window. The reply is the final stream-json `result` line (`is_error` is an error). Probes of the real Claude Code 2.1.337 on Boss's PC decided the rest: `claude auth status` answers at once in JSON (`loggedIn`), so ATHENA asks it before its first call (as D80 did with `codex login status`); signed out, a call ends at once with "Not logged in", which ATHENA also reads; with no connection Claude Code retries for minutes, but about 1.6 s in prints an `api_retry` line with no HTTP status, and ATHENA stops it there; claude.cmd starts claude.exe, so Cancel and the time limit stop the tree with `taskkill /F /T` by PID, never by name (the Claude desktop app runs its own claude.exe). A signed-in ping answered OK in about 4 s. Settings: `ai: "claude"`, `claude_command`, `claude_timeout` (10 to 3600 s, default 300); a settings.json saved with Codex moves over by itself (its time limit kept, its command line dropped) and asks the privacy tick again, now "Help improve Claude" off. The window says Ask Claude, Test Claude, Ask Claude to fix, and new plain words for a used-up usage limit. Corpus candidates are marked `claude via ATHENA`; older `codex via ATHENA` pairs stay valid. CI: the Windows job `codex-check` is now `claude-check` (`@anthropic-ai/claude-code@2.1.337` from npm, the stand-in process tests and the live test, signed out with an empty `CLAUDE_CONFIG_DIR`), and a release needs it. `AGENTS.md` shrinks to a note sending any AI to `CLAUDE.md`; `codex_changes/` is no longer used. The meaning check (D124) becomes Claude's. **My conservative choices:** no fallback to any other AI, as Boss chose; the privacy tick is asked again after the move, because the old tick was about ChatGPT's setting; the guide installs Claude Code with npm (`npm.cmd` in PowerShell, which blocks the `.ps1` shim), the way it was installed and checked on his PC. | One AI, approved by the company, writes the recipes and builds the project; the toolchain still proves every recipe, so the change of writer changes nothing about what a macro must pass. |
| D148 | 6 Dec 2026 | **ATHENA Offline's Python server keeps a connection open for the next request (Boss: "Do this task here": find why the Cancel restart can stall).** PR #147's Windows `powershell` job failed once: after Cancel, the fresh Python in the page never said "ready". A temporary stress run on GitHub's Windows machines (never merged) pressed Cancel 150 times per server and logged every download after it: with `serve.py` 3 of 150 and then 1 of 150 restarts stopped, each time because one of the page's 60 or so downloads failed with `net::ERR_NO_BUFFER_SPACE`, after which `worker.js` reports "could not start" until the page is reloaded; with `serve.mjs`, and with `serve.py` answering in HTTP/1.1 with keep-alive, none of 150. The cause: `serve.py` spoke HTTP/1.0, so every file took a new connection, and on Windows such a burst now and then fails; Node.js and Windows' own server (serve.ps1) keep a connection open. `serve.py`'s handler now has `protocol_version = 'HTTP/1.1'`, `disable_nagle_algorithm = True` (without it every answer on an open connection waits for a delayed ACK: 100 answers took 4.4 s on Linux instead of under a second) and `timeout = 60` (an idle connection closes and its thread ends), the settings the tests' `OneAnswerAtATime` stand-in already had. New tests: every server answers 100 requests on one connection without closing it, in under 3 s (the old `serve.py` fails at answer 1, one with Nagle on fails on time), and the source check. No retry was added to `worker.js`: the cause is fixed where it is. | The Cancel restart, and any start of Python on a PC that runs ATHENA Offline through Python, no longer depends on a burst of new connections succeeding; all three servers now treat connections the same way. |
| D149 | 7 Dec 2026 | **ATHENA gets a CV reader (Boss: "Open-source reader now", "Inside ATHENA now"; `docs/cv-reader-plan.md`).** `reader/` turns a worker's CV (PDF, photo or Word file) into a filled-in draft of BlueForce's standard CV form, saying how sure it is of each field, for a person to check. It runs offline: the PDF's own text, or Tesseract 5 (Apache 2.0) for scans and photos, then written rules. **This lifts D124 for running an open OCR model on Boss's home PC only; nothing is trained.** Any later training keeps D25 and D102: CVs a person has checked, an Apache or MIT model of at most about 7 billion parameters, tuned with LoRA on the new PC. Real CVs and their text never enter this repo, a test, a prompt or an AI chat, and the scores reach Claude only as totals: the reader refuses to write inside the repo, masks Aadhaar, PAN, passport and account numbers to the last four characters before anything is written, and its tests use invented CVs. No cloud OCR. **Honest limits:** a few dozen CVs can measure a reader but cannot train one; the rules read printed text, not handwriting. | It takes typing out of Digitize CV today with nothing personal leaving the PC, and nothing to undo if a better reader wins in March. |
| D150 | 7 Dec 2026 | **The CV reader's next steps (Boss's answers to the accuracy plan, `docs/cv-reader-plan.md`).** (1) **All of a worker's documents** may be read, not only the CV: Aadhaar, PAN and passport images and certificates (WPQ, IBR, trade tests), to fill ID proof and the certificates and to cross-check the CV. Full numbers are checked (the Verhoeff checksum, passport check digits) and cut to the last four characters in memory, before anything is written. (2) **A second open OCR engine** may run offline beside Tesseract on Boss's home PC (this widens D149): RapidOCR, PaddleOCR's models through ONNX Runtime (Apache 2.0 and MIT), pinned by SHA-256, never downloading at run time, each download only after Boss's yes; the reader must still work with Tesseract alone. (3) **Boss digitizes the Server Test CVs himself**; what he saves, with BlueForce's own per-field `CheckedFields`, becomes the checked answers the reader is measured on (half tuned on, half held out, as `data/eval`) and, from about 300, trained on under D25 and D102. They stay outside the repo. (4) **The real product:** BlueForce's server PC is getting a newer Windows that runs Python 3.11, so the reader can later run there as a small reading service that the network-app server calls, and workers' documents never leave that PC; the BlueForce repo change is its developer's to make. **My conservative choices:** Claude still never sees a CV, its text or a single answer, only totals; no Server Test page is screenshotted (on 7 Dec a test screenshot showed one real Aadhaar card in a Claude chat, and the test tool no longer takes pictures of real-data builds); a rule change is kept only when the tuning half improves, the wrong-and-marked-sure count doesn't rise and the held-out half doesn't drop. | The master list is no reliable answer key (it disagrees with many CVs about processes), and most ID facts are on the ID cards, so checked answers and the whole folder are what can make the reader accurate; a second engine is the cheapest way to read phone photos better before a vision model in March. |
| D151 | 7 Dec 2026 | **RapidOCR joins the CV reader beside Tesseract (D150 phase 2).** Boss said yes to the download (14 wheels, 93.5 MB from pypi.org), pinned by SHA-256 in `requirements-reader-ocr2.txt` and installed apart with `--no-deps`. On Boss's PC `import onnxruntime` crashed (an access violation) because Windows has Microsoft's C++ runtime 14.29 and ONNX Runtime 1.32 needs 14.40; the processor (Ivy Bridge, no AVX2) is not the problem. **My conservative choices:** no Windows change and no further download: `reader/ocr_rapid.py` loads the newer msvcp140.dll that came inside the pinned shapely and numpy wheels (a copy in the temp folder, under its own name) and only when the runtime in Windows is too old, and it first tries the engine in a separate process, so a crash can never stop a reading; the engine is optional (`read --second auto`, the default, uses it when installed). Tesseract's draft stands; RapidOCR's draft fills only what it left empty, always as "look at it" (two engines reading the same page are not two documents agreeing); a check digit either engine read counts for both. Kept by the D150 rule: tune half 65 to 70 of 109 right, wrong and sure 3 to 3; held half 68 to 71 of 110, 7 to 7. RapidOCR first was tried and dropped (wrong and sure 10 and 16). | Installing the new Visual C++ redistributable would be cleaner but changes Windows and needs another download; the runtime already in the approved wheels does the same job for this one program, and a newer runtime in Windows later simply makes the workaround unused. |
| D152 | 8 Dec 2026 | **Numbering:** these four decisions were first written as D148 to D151; `main` had given D148 to the offline server's keep-alive, so the CV reader's became D149 to D152 (the commit messages keep the old numbers). **The master-list checker and BlueForce's words (D150 phase 4).** A proven BUILD, `data/verified/c185` (6 TESTs on invented rows, the compiled VBA matches the interpreter, the TESTs catch over 90% of planted bugs), writes one column, "To fix", into the worker master list: why a row would be refused by the import (BF ID, first name, mobile, Aadhaar, passport, joining date, date of birth) or looks typed twice (same BF ID, or one name with the same mobile, birth date or Aadhaar). The glossary gains the trades (English and Hindi spellings) and BlueForce's words; `worker_list` joins the corpus registers; the finder's library holds the recipe. **My conservative choices:** the checker only notes, it never corrects or removes a row, and it never writes a number into its note; a repeat is marked on both rows for a person to decide; a date the import would forgive (typed with two dots) is still noted; the reader's trade rules stay as they were, because none of the 40 real CVs holds a Hindi trade word, so a change could not be shown to help. | The onboarding team fixes the list where it is typed, so the app and the list stay the same; a column in their own list is easier to work through than a separate report. |
| D153 | 8 Dec 2026 | **The CV reader as a service on the same PC as BlueForce (D150 phase 5; Boss: "start", after setting Opus 5.5 for phase 5).** `reader/cv_service.py` (standard library only) serves `GET /health`, `POST /read` (a worker's files, by path under a `--root` folder or sent as base64, each "cv" or "other") giving `{bfCv, mobile, extraction}` with `extraction` in BlueForce's `AiExtraction` shape, and `POST /checked` keeping the saved BF CV and its `CheckedFields` as a checked answer in the format `cv_read.py score --checked` reads. `docs/cv-reader-service.md` is the hand-over note for BlueForce's developer: the contract, a Node 16 call (the network server has no `fetch`), where it plugs in (the prototype's `runAi`/`readCv`, decision 403), and the install steps for the server PC after its Windows upgrade; the change to BlueForce's repo is theirs. On Boss's PC the BF taskbar app starts it with Server Test and stops it on close; Server Test's Digitize page reads the worker's folder through it when the page opens and sends the checked CV on "Mark work-ready" (local patches; the BlueForce repo is unchanged). It shares the batch runs' masked text, so its drafts equal theirs (6 of 6 identical, under a second each); a hidden walk through all 35 Digitize pages: 35 read through it, 0 errors, the same 544 amber and 31 red flags, and the same with the service stopped (the built-in drafts). The walk also found that since D150 the page showed an ID card or certificate instead of the CV for 21 of 40 workers (the drafts list every document read); Server Test now shows the file listed as the CV (40 of 40). **My conservative choices:** it listens on 127.0.0.1 only, with no option to listen on the network; a request must name 127.0.0.1 or localhost (against DNS rebinding), a browser page must be an `--allow-origin` and send JSON (so a form on another site can't post to it), and `--token-file` adds a token for a shared server PC; files are read only under a `--root`; a sent file lives in `uploads` only while it is read; checked answers are masked like the text before they are written; one read at a time; the log holds only method, path and status; the hidden walk never presses "Mark work-ready", so no test record joined Boss's answer key. | Phase 5 of the approved plan: BlueForce's Check screen already has the place for a real reader (`mockAiExtractor.ts`: "the shape stays"), and running it on the PC that holds the uploads keeps workers' documents on that PC. |
| D154 | 8 Dec 2026 | **The glossary names each welding process on its own row (Boss: bring ATHENA's words into BlueForce).** The one `process` row (GTAW, TIG, SMAW, MMA, MIG … in one cell) could not say that TIG means GTAW; it is now `gtaw`, `smaw`, `gmaw` and `fcaw` rows, each with its other names (TIG, argon welding, MMA, stick welding, MIG, MAG, CO2 welding, flux cored, and टिग, आर्गन, आर्क, मिग for Boss to correct), and `process` keeps the general words and SAW. On Boss's PC, Server Test reads these rows and the trade rows when it is built: a search ("tig welder", "खलासी") finds workers by trade and process, and a forwarded inquiry email in those words is read; what BlueForce stores stays its one code per process, and the BlueForce repo is unchanged. The recipe finder's library is rebuilt; its tests pass. **My choice:** English words stay as they were and only the grouping changes, so "TIG" no longer counts as the word "process" in a recipe search. | A process word has to name its own code before anything can use it. |
| D155 | Boss (8 Dec 2026): Server Test profiles were empty under Experience and Certification although the CV showed experience; show ATHENA's reading there and read more from CVs | The reader's rules read jobs inside a work-experience section (no company word needed; city, role, "since" and "From / To"), schooling, certificates written in the CV and service letters; a worker with documents and no CV gets identity documents and certificates only (`extraction.source` = "documents"); no default welding mode, progression or plate or pipe on a certificate; every new field is "low". `coverage` and `score --totals` print counts only. Server Test shows the unchecked reading with a note and never saves or sends it. On 40 real CVs, totals only: job rows 84 to 104, schooling 0 to 14 workers, wrong and sure unchanged | The profile can show what the CV says without anyone mistaking it for checked facts; measured, not guessed, and no training before March (D149) |
| D156 | Boss (8 Dec 2026): bring ATHENA's Excel and Word copies to BlueForce | `compiler/athena_fill.py` makes a workbook from rows, and the BF CV in Word from a new invented template (`data/templates/bf_cv_template.docx`); `reader/cv_service.py` is API 2 with `/fill/xlsx` and `/fill/docx`, in memory, the same 127.0.0.1, Host, Origin and token checks, sizes limited, text never a formula or a marker. The joining form is left out: BlueForce already fills it as a PDF | One small service BlueForce already starts; it keeps nothing, and BlueForce works without it |
| D157 | 11 Dec 2026 | **The CV reader records what makes a field "sure", and `score --sure` reports it (Boss, 11 Dec 2026: "ATHENA checks by itself", step 1).** `extraction.proof` names, for each "high" field, the proof behind it: `documents-agree`, `check-digit` or `passport-lines`, found only by `cv_fields.cross_check`; a value one document merely labels has none (`label only` in the report), and a second OCR engine never adds proof. `cv_read.py score <drafts> --key <answers> --sure` prints counts only, per field kind and per half: the answers marked sure, right and wrong, by proof. On today's 40 CVs (rebuilt from the cached text, no OCR, totals unchanged: wrong and sure 3 tune, 7 held) every wrong-and-sure answer on strong proof is a name (1 tune, 1 held: a word longer or shorter than the master list's), 2 and 6 more rest on a label alone, and birth date, Aadhaar last 4 and passport last 4 have none on either half. No rule changes here: D158 decides what ATHENA marks as checked. | Measuring first, so the rule is chosen on numbers. `proof` is an extra key beside `fields`, which BlueForce's flags read, so nothing there changes; the report prints counts only and no real value reaches the repo (`tests/test_cv_reader.py` uses invented drafts) |
| D158 | 11 Dec 2026 | **ATHENA checks by itself: the rule (Boss, 11 Dec 2026: "ATHENA checks by itself"; the master plan's Project C, KR-2).** `reader/cv_checks.py`: a field is checked by ATHENA only when (1) its kind is cleared by `cv_read.py gate` (at least 3 answers sure on strong proof on each half of the known answers, none wrong; today birth date and Aadhaar last 4), (2) `extraction.proof` has an entry for it (two documents agree, a check digit passes, or the passport's lines pass; never a label alone) and (3) the master list does not contradict it, which the caller says by sending `known`; without it nothing is checked. The reader says so in `extraction.checkedBy` (path, proof, whether the master list agreed or was silent; no value). Names are not cleared (wrong once on each half), nor passport last 4 (1 and 2 answers) nor mobile, trade and processes (a label alone). ATHENA's checks are not a person's: `POST /checked` refuses an entry by ATHENA, `athenaChecked` lists them so `score --checked` leaves them out, and "Mark work-ready" stays a person's click. The service is API 3. The floor of 3 was chosen after the KR-1 counts of both halves were seen, and the master-list condition cannot be measured against answers that are the master list: both are written down in `docs/cv-reader-plan.md`. | Fewer fields rather than more: a kind joins only by a code change that the gate confirms, the gate exits 1 when one no longer qualifies, nothing is checked without the master list's word, and no real value is printed or stored (`tests/test_cv_reader.py` uses invented drafts) |
| D159 | 11 Dec 2026 | **Proof is claimed only as far as it holds (a review of D157 and D158).** A read-only review found three cases where `extraction.proof` said more than the documents show, and Claude reproduced each on invented data: a name field got `documents-agree` when the card omitted one of its words; a PAN counted occurrences, so one document that printed it twice made it sure; and with two checked passports the first one's birth date, number and expiry date were used even when the second disagreed (the order of the files decided, and `cv_checks` would have marked that birth date as checked). Now a name field has the proof only when each of its words is in a document name that agrees with the written name; a PAN needs two different documents (pages carry their file's `document` number); and checked passports must agree on a field to give it proof: a different birth date falls back to the CV's own date checked against the cards, a different number or expiry date is "look at it". The "sure" confidences are unchanged, so on the 40 CVs rebuilt from the cached text the totals, the sure report and the gate counts are identical. The review and the patch came from Elena, a Codex assistant Boss asked Claude to make use of (11 Dec 2026); she wrote the change in her own worktree and left it uncommitted, and Claude read the diff, re-ran the checks and committed it (CLAUDE.md: Claude is the only one who commits). D147 is unchanged: ATHENA itself uses Claude Code only. | Proof that is stricter than the measured counts needs: nothing that was checked by ATHENA before is checked now, and a wrong case can only lose proof, never gain it |
| D160 | 11 Dec 2026 | **Validate the evidence used for automatic CV checks.** Elena (Codex assistant) added validation for explicit split labels, a shared per-field list of accepted proof, the human reviewer record, and master-list ID formats. | Both scoring and live checks use the same evidence rules. Invalid split labels stop measurement, malformed nonempty IDs leave the field for human review, and malformed reviewer entries receive HTTP 400. |
| D161 | 11 Dec 2026 | **Deliver the HTTP refusal before closing a local reader connection.** For a POST refused before its body was consumed, discard at most 1 MiB of the declared body within one second, then send the existing error and close. Elena (Codex assistant) added a local regression test with 30 refused 300 KiB requests. | A client still sending data could see a connection reset before it received the HTTP status on Windows. Bounds keep the refusal prompt for incomplete requests. |
| D162 | 11 Dec 2026 | **KR-4 training answers and delegated work.** CV-reader training accepts only a field matched to the worker’s populated master-list field or explicitly corrected by a person. Exclude machine-checked values identified by `extraction.checkedBy` or `athenaChecked`. Boss instructed Claude on 11 Dec to “let elena handle the usage heavy work and give her edit permissions since you are running low on tokens”. Elena (Codex assistant) writes code, tests and docs, runs the five checks and commits on her own branch. Claude reviews, rechecks real-data counts and merges into local main. | Field-level provenance keeps the reader’s own predictions out of future training answers. The VCL kit builds recipe examples today. The input rule is recorded for the future CV-reader exporter. |
| D163 | 11 Dec 2026 | **Page labels for the document splitter (DS-1).** The splitter scores document kinds from text and checked facts and returns a confidence band and fixed reasons. A checked Aadhaar, verified passport lines, PAN plus the tax heading, or an IFSC code each contribute seven points. A named-bank passbook contributes six including the bank keyword. High starts at six with a lead of three points, medium at three with a lead of one; ties stay low and prefer the historical reader kind when available. These are provisional ranking thresholds for review. Boss decides whether any band may skip human review. Certificate subtypes reuse the CV reader’s patterns. All-page reads have separate cache entries. The CV reader retains its historical kind precedence and 12-page default. Boss chose a separate output folder, originals preserved, BF ID and name folders with type subfolders, an Excel review before writing, and access to both split files and originals in Server Test. The approved transfer exception is the locked update zip to the server PC only. Share zips, email, Drive and GitHub are outside this route. | These labels support later grouping and review. An OCR page with no readable text needs review unless the PDF rendering confirms a blank page. The real-PDF count and unchanged reader totals are for Claude to verify locally. |
| D164 | 11 Dec 2026 | **Propose document boundaries before review (DS-2).** Group consecutive masked DS-1 pages in source order. Keep CV sections together, limit Aadhaar documents to two pages, and start a new certificate unless continuation evidence supports joining it. Assign an isolated doubtful page to matching neighbours and send other unresolved pages to review. List dropped blank pages separately and assert complete, unique page coverage. Single-image and Word filenames provide hints only. | The proposal contains one-based page numbers, kinds, reasons and provisional confidence. No worker text or certificate number is returned, and grouping writes no documents. Invented text and scanned PDFs exercise the boundary rules. |
| D165 | 11 Dec 2026 | **Review proposed documents in one workbook (DS-3).** Read every manifest source with the all-page cache. Show proposals, individual page labels and aggregate counts. Colour provisional Medium and Low proposals for review. | Copy only classification labels, page references and screened manifest metadata. A source ordinal identifies the manifest entry even when its filename contains an identifier. Preserve existing review workbooks. |
| D166 | 13 Dec 2026 | **File reviewed documents into worker folders (DS-4), and High rows need no look (Boss, 13 Dec 2026).** `cv_read.py docs-apply <review.xlsx> --out <folder> [--accept-high] [--left keys.json]` (`reader/doc_files.py`, drafted by Elena on 11 Dec, finished by Claude). docs-plan now writes a `.sources.json` beside the workbook (paths, sizes, SHA-256, proposals), tied to it by the workbook's identifier, which survives a save in Excel (checked in the Excel on Boss's home PC with an invented workbook), and the four editable columns are text, so Excel keeps "3-4". Boss's columns win; a row with an empty Pages cell is a document he added, to split a proposal. One source is filed at a time, only when all its pages are used or skipped: PDFs are cut with pypdfium2 into a temporary file, checked and renamed; pictures, Word and text files are copied byte for byte. Folders are `BFID-GG-SSSSS Name` (" (Left)" for Left workers) with `1 CV` … `5 Other`; clashes are numbered. `documents-log.json` and `documents.json` (shaped like BlueForce's `docs.json`, with `source: {path, pages}`) are replaced atomically, and a run stopped midway is finished by the next. With `--accept-high` an untouched High row is filed as ATHENA labelled it (Boss accepted the 11 Dec veto question on 13 Dec 2026: he reviews only Medium and Low rows); otherwise an untouched row waits. | Never writes in this repo, an archive or a source folder, nor in another git work tree unless it ignores the folder (BlueForce-RealData sits in D:\BlueForce's private history, which ignores data). A rerun rewrites nothing; a file added by hand stays; a source already filed with other choices is refused, never replaced or deleted. Prints counts and row numbers only. Ten `SplitFiles` tests on invented files. |
| D167 | 13 Dec 2026 | **The kind BlueForce recorded for a file helps the review sheet (Boss, 13 Dec 2026).** `docs-plan --kinds <json>` maps each manifest path to the kind recorded when the file was received (BlueForce's `docs.json`). A one-page file the page labels leave `other` takes that kind at Medium, with the reason `recorded-kind`, so a person still confirms it; "Other" and unknown kinds are no hint. When the labels found another kind, the labels stand and the row adds `recorded-kind-differs`. Files of several pages are unchanged. Narrows D164's "a filename hint never changes the classification" for recorded kinds only. | On the first real sheet 182 of 865 `other` rows were one-page files with a recorded kind; DS-1 labelled no picture a photo. The recorded kind is evidence apart from the page, not tuned on Boss's corrections, so DS-5 still measures fairly. |
| D168 | 14 Dec 2026 | **Measure the document split against Boss's corrected review sheet (DS-5).** `cv_read.py docs-score <review.xlsx> --split <halves.json> [--out DIR]` (`reader/doc_score.py`) reads the reviewed workbook and its `.sources.json` (refused as `docs-apply` refuses them) and never opens the documents. It counts pages right by where they would be filed (CV, ID, Certificates, Bank, Other; a page is right only when its kind is exactly the person's), documents right (kind and pages) by High, Medium and Low, the rows still waiting or skipped, and BlueForce's recorded kinds (D167). A row counts only once the person filled Your kind or marked Skip: an untouched row, even High, is never taken as right. Workers keep the CV reader's halves (`split` also reads a review's sources file; a worker the split does not name is held out). Targets: ID and Bank pages 98%, certificates 95%, judged on the held-out half. | The held-out half is the result and shows no wrong-page detail or reasons, so nothing is tuned on it; only the tune half lists them. Certificate subtypes (trade test, WPQ, IBR) cannot be measured from the sheet, because Your kind has no subtype. A source with a row that needs fixing is counted as not measured. Pages are counted by the kind the person gave them (a CV page ATHENA called ID lowers the CV score, not the ID score). Untouched rows are not measured, so with `--accept-high` High rows say nothing unless Boss types the kind on some of them; the report says so. A page ATHENA dropped as blank cannot be claimed in the sheet (docs-apply refuses it too), so a wrongly dropped page is not measured yet. Counts only: no name, file, worker key or source number. Six `DocScore` tests on invented sheets, the first five written first; an independent Claude review found that an untouched row's mistyped Your pages stopped the whole run, and that pages in another order counted as wrong; both fixed. |
| D170 | 13 Dec 2026 | **S1 local ATHENA storage (Elena).** Use an explicit local root outside Git, decimal GB, the shared practice and simulator ceiling, warnings above 80%, and failures above budget or below 30 GB free. Init preserves existing files. Reports use exclusive creation and numbered repeats, with growth against the latest previous-month pair. Counts use one item per top-level record, two levels for workbook changes. | Each populated protected tree and each workbook change needs SHA256SUMS coverage. Check only inventoried paths and reject links. Warn on public workbooks, model file types and byte-identical work copies. Show totals only. No automatic thinning. |
| D171 | 13 Dec 2026 | **S2 local storage for desktop and Offline (Elena).** Set ATHENA_DRIVE to an initialized S1 root. Desktop defaults to its work folder. In drive mode the Windows launcher uses Python 3.11+ and a loopback-only POST with an exact Host, Origin and per-process token. The server chooses every output path, creates fresh records exclusively and records both workbook versions, changes and SHA-256 lists. | One optional writer keeps the default browser-only mode available on PCs without Python. A save failure leaves downloads available. Browser history clearing never clears drive records. Failed writes can leave partial records for inspection. |
| D172 | 14 Dec 2026 | **S3 simulator and recipe memory (Elena).** vclc sim stores the test date, recipe and VBA module hashes, counts and outcome. vclc memory rebuilds the finder library and exports verified corpus triples with fresh VBA after simulator agreement. Demo recipes stay in the index only. | Use --drive ROOT or ATHENA_DRIVE for initialized local storage. Without either, use ignored build directories. Create each record exclusively, write SHA256SUMS last and verify it. Drive check flags partial and damaged S3 records. Keep earlier records for inspection. |
| D173 | 14 Dec 2026 | **S4 day-one storage kit (Elena).** ATHENA-Drive-Setup.bat asks for separate storage and approved local release folders. Select the newest numeric desktop and Offline release tags independently. Verify both supplied SHA-256 files before initialization, archive the EXE and ZIP exclusively under apps by tag, verify the copies and write a fresh storage report. | IT controls which releases are approved. Refuse conflicts, bad checksums, unsafe locations and failed storage checks. Preserve older releases and partial records. No install, network access or app launch. See docs/athena-drive-guide.md. |
| D174 | 14 Dec 2026 | **DS-8 local photo review (Elena).** Standalone reader/doc_photos.py plan reads filed CV and ID PDFs and standalone Photo files. A person reviews local pictures and chooses one per worker or None. Apply validates the review fingerprint and image hashes, then creates a fresh private output. No automatic assignment or face detection. See docs/doc-photos.md. | DS-6 receives one explicitly selected complete snapshot. Verify SHA256SUMS and photos.json version 1 workers keyed by worker. Each entry has photo, sha256, width, height, mime, from (path, page, image) and chosenAt. Verify each photo hash or use the existing fallback. Exclude all photo outputs from sharing. No change to existing reader files. |
| D175 | 14 Dec 2026 | **The meaning check in ATHENA.exe (Claude, delegated by Boss through Elena; `docs/ai-plan.md` "The meaning check" item 3).** On Review, after the toolchain has proven a recipe, the person may press "Ask Claude to check the meaning". ATHENA sends Claude Code one message, through the same command line with no tools: its own prompt (`vcl/meaning_prompt.txt`, never the Orchestrator prompt), the request, the person's own answers and changes, what the recipe changes and the recipe. Claude answers in a fixed format, `VERDICT: MATCH` or `VERDICT: MISMATCH`, then `REASONS:` and 1 to 5 lines starting with `- `, nothing else; `read_verdict` takes nothing else as a verdict. Review shows the verdict and its reasons as advice. Engine: `Run.check_meaning`, `Run.shown_meaning`, `read_verdict`, `meaning_message`; adapters: `ask_meaning(message)` on `ClaudeAI` and `FakeAI` (`check` was taken by the install check); controller: `can_check_meaning`, `check_meaning`, `meaning`; the window's Review and its `--smoke`. Tested with the fake AI and invented requests only (`tests/test_athena_meaning.py`, 23 tests); no live call. An independent review (a separate Claude reviewer, 14 Dec 2026) found that History's Use again, Test Claude, the checklist, Settings, Change, Re-check and Fix were not all refused during a check (Use again swapped the run out, Change cleared the tick), that Review did not redraw when the check ended, and that there was no Cancel; all fixed, and the check now counts in the window's count of AI calls. ATHENA Offline's copy and paste check (item 4, version 9) is later. | Advice only, as D124 says. It runs only on a proven recipe (a not-proven run or a question refuses, and nothing is sent). A MATCH lets nothing through that the proof did not, and a MISMATCH changes no recipe, status, conversation or file: the person saves anyway or asks for a change. Only text that already went to Claude is sent, never a file or a path (D69). The check is kept apart from the conversation, so it never goes back to Claude in a later turn. Cancel stops it, and an answer that comes after Cancel is not used. A verdict belongs to one attempt, and a new recipe hides it. No reply, or a reply in any other form, is no verdict, and Review says the recipe is still proven. The verdict is kept in the run's report only; it never joins a corpus candidate, `data/verified` or training data (as KR-4, D162). Nothing else starts while it runs. No VCL change. |
| D176 | 14 Dec 2026 | **The meaning check in ATHENA Offline (Claude; Boss's approved version 9 scope, `docs/ai-plan.md` item 4; ATHENA development handed to Claude when Boss retired Elena from hands-on work, 14 Dec 2026).** On Review, under a PROVEN recipe, "Copy the meaning check" copies exactly the message ATHENA.exe sends Claude Code (D175: its own prompt, the request, the person's answers and changes, what the recipe changes, the recipe), for a new AI chat; the person pastes the whole answer back and "Read the answer" reads it with the same strict reader. Review shows MATCH, MISMATCH or no verdict with the reasons. `athena_wizard.Wizard.meaning_message` and `.meaning`, `PasteAI.ask_meaning`, the bridge actions `meaning_message` and `meaning`, the page's `meaningPanel`. Tested with invented requests: the wizard's message equals ATHENA.exe's byte for byte, the Pyodide parity test runs both actions in the browser's Python, and restore after Cancel keeps the verdict. An independent review (a separate Claude reviewer, 14 Dec 2026) found gating, restore, escaping and the call count clean; on its advice the message is fetched before the click (the clipboard needs the click), the panel says everything the message holds (answers, workbook description with its sample rows, what the recipe changes), and an unreadable answer shows why. Not released: version 9 is published only with Boss's word. | Advice only, as D175. Only a PROVEN recipe of a request is checked; a recipe opened from a file has no request to compare it with, so it has none. A MISMATCH changes no recipe, proof, status or save. The message holds the request with any workbook description the person chose to add (D87, D89), never a file. The page was checked by its syntax and by the Python behind it, not in a browser (Playwright is not installed here), so the panel's look is unproven until CI or Boss sees it. |
| D177 | 14 Dec 2026 | **The practice-run check in ATHENA Offline (Claude; Boss's approved version 9 scope, Boss's "Yes, start it" on 14 Dec 2026).** ATHENA Offline already gave the practice run (D81) with the macro; now, under its steps, "Check a practice run" takes what Excel wrote in column A of the sheet ForgePilot and checks it against the practice tests as ATHENA.exe's Check a practice run does (`Run.check_practice`, `vcl_pilot.check`). The words are ATHENA.exe's: `athena_engine.practice_verdict` now holds them for both apps (the window's words are unchanged), and only the advice after a difference differs, because ATHENA Offline keeps no report for Claude Code to read (`athena_wizard.PRACTICE_ADVICE`). `Wizard.check_practice`, the bridge action `practice`, the page's `practicePanel`. Tested with invented data: the wizard's verdict and the run's kept check equal ATHENA.exe's for an agreeing, a partial and a differing paste; a BUILD, a recipe that runs in ATHENA Offline only, an unproven run and an empty paste are refused; a recipe from a file is checked; the Pyodide parity test runs the action in the browser's Python. An independent review (a separate Claude reviewer, 14 Dec 2026) found the window's words unchanged and the gating and escaping clean, and one bug: a paste ATHENA can't read (a DATE not as YYYY-MM-DD, a TEST without its number, a bare SPEC) raised an error the page showed as "ATHENA hit a problem", and in ATHENA.exe a bare SPEC crashed the check; now `Run.check_practice` says it isn't a whole practice run, in both apps (tested). On its advice the page also keeps each run's last save, paste and verdict, so Back, Cancel or choosing a workbook draws them again instead of losing them. Not released: version 9 is published only with Boss's word. | Advice only: a difference changes no recipe, proof or status. The check is not in the wizard's view and is not replayed after Cancel; the page keeps it with the save, and a new save starts a new practice run, as ATHENA.exe clears its result on a new save. The paste comes from the practice workbook's invented data and is checked in the browser; nothing is sent. The panel was checked by its syntax and by the Python behind it, not in a browser (no Playwright here). |
| D178 | 14 Dec 2026 | **ATHENA lives inside BlueForce (Boss, 14 Dec 2026: "athena should live inside the blueforce app").** Any new computer that installs BlueForce gets ATHENA's abilities built in: CV reading (Digitize), worker documents (split and per-worker view), Excel and Word copies, and the macro maker as an ATHENA menu (all four, his choice). ATHENA is inside BlueForce only: ATHENA.exe and ATHENA Offline are no longer handed to users, and their remaining parts move into BlueForce's ATHENA menu; Boss's own PC keeps the ATHENA launcher for building and testing. This replaces the 13 Dec installer choice that ATHENA can also open on its own. The private Python and Tesseract inside BlueForce's folder are copied from his PC (his choice; no downloads), and his PC comes first. Step KB-0 is `docs/athena-component.md`: what travels in BlueForce's `athena\` folder (a trimmed private Python, a private Tesseract with eng, hin and osd, this repo's code, a manifest of SHA-256s, the licences; never real data), how BlueForce starts it (127.0.0.1 only, a fresh key at every start through `--token-file`, one copy, healthy before use, files only under `--root`), and the table of calls: the five API 3 calls are built; `/documents` (KB-4) and `/macro` (KB-3) are planned. `cv_service.py` now names its calls in `GET_ROUTES` and `POST_ROUTES`, and `tests/test_athena_component.py` keeps them and the table in step. Steps KB-1 (the private runtime) to KB-7 (updates) follow, one branch each; the plan is in Boss's plans folder. |
| D179 | 14 Dec 2026 | **KRONOS is renamed ATHENA (Boss, 14 Dec 2026: "Rename 'KRONOS' to 'ATHENA' and let this reflect in the app logo as well").** His answers: everything is renamed, files and folders too; the name is ATHENA alone ("KGC KRONOS" becomes "ATHENA"; technical names keep their KGC prefix, so the repo folder is KGC-ATHENA and the app ID KGC.ATHENA); the logo is the same navy circle with a white A (`web/logo.svg`, and the launcher's icon drawn from it); and past records are rewritten too, this table included. Renamed: every name people see, 41 files (`athena_*.py`, `docs/athena-*.md`, the guides), module names, environment variables (`ATHENA_DRIVE`, `ATHENA_REPO`), Boss's folders (`D:\ATHENA`, `Documents\ATHENA`) and the CV service's names: API 4 sends `"by": "ATHENA"` in `checkedBy` and takes `athenaChecked`. Kept, because they name things that exist under the old name: git history; the published releases (`kronos-v0.4`, `kronos-v0.5`, `kronos-offline-v1` to `v8`, their KRONOS.exe and KRONOS-Offline zips); GitHub links (the GitHub repo keeps the name KGC-KRONOS: work is local only since Boss's word of 11 Dec 2026); the browser storage names of the Offline page's History and saved prompt, so they carry over; and the demo guide's screenshots, which show the old page until the guide is remade. Still read, so nothing becomes a person's check by the rename: `kronosChecked` in `/checked` and in kept records, and a reviewer named KRONOS is refused like one named ATHENA (tests). BlueForce reads `"by": "KRONOS"` as ATHENA's own check too. Boss pastes the renamed Orchestrator prompt once. |
| D180 | 14 Dec 2026 | **KB-1: ATHENA's private runtime, `athena\` (Claude; Boss's "Yes, start KB-1", 14 Dec 2026, under D178).** `packaging/build_component.py` makes the folder BlueForce will carry from this PC's own Python 3.11.9 and Tesseract 5.5.3 and this repo at one commit, with the standard library only and nothing downloaded: `athena\python` (the programs and DLLs; `Lib` without its tests, tkinter, IDLE, ensurepip, venv and lib2to3; in site-packages only lark, openpyxl with et_xmlfile, and pypdfium2, each file checked against the hash its installer recorded in RECORD, so a changed install is never copied; `python311._pth`, so the copy ignores PYTHONPATH, PYTHONHOME, the registry and any other Python), `athena\tesseract` (tesseract.exe and only the DLLs it loads, found by reading the programs' import and delay-import tables, which is deterministic where trial and error is not; eng, hin and osd; `configs` and `tessconfigs`), `athena\app` (`git archive` of compiler/, reader/, vcl/, vba/ForgeLib.bas and the data files they read, with line endings unconverted; never samples/, tests/, docs/, data/verified or data/eval), `athena\licences` and `athena\MANIFEST.json` (commit, API, versions, languages, `rapidocr: false`, the DLLs it still needs from Windows, and every file's size and SHA-256). It writes only into a new or empty folder outside the repo or under build/, as `athena.partial` renamed when whole. Licence texts, none downloaded: Python's from its own LICENSE.txt; lark, openpyxl and et_xmlfile from the repo's `packaging/offline/licences`; pypdfium2's and PDFium's parts copied whole from its installed dist-info; Tesseract's Apache 2.0 text and AUTHORS from its own doc folder; `NOTICE.txt` says this and that the Tesseract install holds no texts for Leptonica (BSD 2-clause) and its image libraries, whose same projects' texts are in pypdfium2's BUILD_LICENSES. **RapidOCR is left out** (my recommendation, recorded here): it would roughly triple the size, its ONNX Runtime crashes the whole program on an older Visual C++ runtime, which other computers may have, and it only ever filled fields Tesseract missed, never as sure (D151), so without it some fields stay empty and nothing wrong becomes sure; it can return later as its own option. The reader now takes the runtime's own Tesseract (`cv_text.own_tesseract`: `athena\tesseract` beside the running Python when `athena\MANIFEST.json` says `"component": "ATHENA"`) after `TESSERACT_EXE` and before any other, always with its own `--tessdata-dir`, and refuses a data folder inside `athena\`, which an update replaces. `packaging/check_component.py` is the proof, run once on this PC: the component copied to a new temp folder and run with this PC's Python and Tesseract hidden (only System32 on PATH, an empty LOCALAPPDATA, no TESSERACT_EXE, TESSDATA_PREFIX, PYTHONPATH and PYTHONHOME pointing elsewhere to show they are ignored), with the tests and specs of the component's own commit: it needs nothing from Windows but Windows' own DLLs; its Python, import path, Tesseract and modules all come from the copy; the reader tests pass from it with none skipped for a missing part; its service, started with a fresh key, refuses /health without it (401) and answers with it (API 4, Tesseract, both copies) from the process the check started; the macro maker's engine (`athena_engine.prove`, not vclc, whose imports need tests/) proves the 12 repo specs; and the copy still matches its manifest afterwards. Measured: about 105 MB in 1,143 files, against 552 MB for the two installs, and only Windows' own DLLs needed (no Visual C++ runtime). `tests/test_doc_photos.py`'s git test now skips where git is missing, as test_cv_reader's does. `tests/test_component_build.py` tests the builder on invented Python and Tesseract folders whose programs are hand-made import tables. An independent review (a separate read-only Claude reviewer, 14 Dec 2026) found bugs only in the import-table reader (a short or cut file gave a raw error or silently fewer imports; old-style delay imports and fewer data directories were not handled) and these risks; all are fixed and tested: the service check could have been answered by another reader already on the port (now a fresh key, 401 without it, the check's own process still running, and a port that already answers is refused); nothing checked that the copy needs only Windows' own DLLs (now an allowlist in the builder, repeated by the check); `--data` inside `athena\` was accepted; a RECORD path outside site-packages or an unhashed row would have been taken (now refused, and every write must stay in the new folder); `\\?\` and share spellings of the repo passed the folder check (now compared with samefile too); `direct_url.json` carried a path of this PC (now left out); any MANIFEST.json counted as the runtime's (now it must name ATHENA); the check took today's tests rather than the component's commit's; and Tesseract's licence texts were optional (now required). The reviewer checked the fixes again and found all ten fixed; three small leftovers are closed too (a RECORD name that is empty or has a backslash is refused, something on the port that does not speak HTTP counts as not the service, and a component whose commit lacks a test file fails the check in plain words). `docs-apply` still guards only the repo for its output folder: KB-4 closes that. BlueForce is not wired yet: that is KB-2. |
| D181 | 14 Dec 2026 | **The document filer refuses ATHENA's own folder (Claude, the away session's W1; Boss's brief of 14 Dec 2026, under D178 and D180).** `cv_read.py docs-apply` (`reader/doc_files.py`) kept filed documents out of the repo, archives and source folders, but not out of `athena\`, ATHENA's private runtime, which an update replaces whole (KB-1). Now, when the code runs from the runtime (`doc_files.runtime_home()`: the parent of `athena\app` holds a `MANIFEST.json` that says `"component": "ATHENA"`, `cv_text.runtime_folder`), `guarded()` refuses an output folder at or inside `athena\`, and so every file written under it, with "Choose an output folder outside ATHENA's own folder, which an update replaces." The message names no folder, like all the filer's messages (row numbers only), where `cv_read.outside_repo` names it. Outside the runtime nothing changes: a checkout's parent folder has no such manifest. The reader's other commands already refused it through `cv_read.outside_repo` (D180). Tested with invented files in a temp folder (`tests/test_cv_reader.py`, `SplitFiles.test_outputs_stay_out_of_athenas_own_folder`): inside a fake `athena\` with its manifest (the folder itself, `app\`, `python\` and a new folder) refused, with nothing created; the same folder without the manifest allowed; a folder beside it allowed. This closes what D180 left for KB-4. |
| D182 | 14 Dec 2026 | **KB-2, ATHENA's side of one start: BlueForce starts, checks, reaches and stops ATHENA (Claude, the away session's W2; Boss's brief of 14 Dec 2026, under D178 and D180; Boss's answers in that session).** **`/health` says what this ATHENA is** (`reader/cv_service.py`): `commit` (in the runtime, `athena\MANIFEST.json`'s; in a checkout, git's HEAD, only when the reader's folder is the top folder of that checkout and git answers within 2 s; else null, and `/health` still answers), `abilities` (`cv-reading`, and `copies` only when the copies work, by the same rule as `fill`; `documents` and `macro` join with KB-4 and KB-3) and `pid`, the service's own process (my addition: BlueForce ends an ATHENA it adopted only when ATHENA itself names that process with the key, never a number from an old run file that Windows may have given to another program). Fields were only added, so the API stays 4. **ATHENA stops when BlueForce's launcher dies** (Boss's answer in this session): the new option `--parent-pid PID` makes the service stop by itself once that program has ended, even when it was killed outright and ran no exit handler. On Windows it waits on a handle opened at start, after checking that the program with that number began before the service, so a number Windows has given again is never taken for the launcher; elsewhere its parent changes. A launcher already gone at start: exit 1, and nothing is made. Without the option nothing changes. **`blueforce/athena_start.mjs`**, new: the start module BlueForce's launcher loads from `athena\app\blueforce\` (the builder now archives `blueforce/`). Node's own modules only (`child_process`, `crypto`, `fs`, `http`, `path`: no npm, no `fetch`, nothing newer than Node 16.17), so it runs in both BlueForces, Electron 45 (Node 22) and Electron 22 (Node 16.17). `startAthena(options)` gives an object whose `state` is ready, missing, too-old, stranger, failed or stopped (`stopped`, after `stop()`, is my addition), with `reason` in plain words, `health`, `adopted`, `headers()`, `proxy(req, res)` and `stop()`; it never throws for a problem it expects, so BlueForce works on without ATHENA. In order: the manifest (`"component": "ATHENA"`), the Python and the service must be there, else missing; the data, worker documents and key folders and the log must be outside `athena\` (links followed; case ignored on Windows), else failed; one copy: what answers on the port is adopted only when it refuses `/health` without a key and answers it with the key of the run file this BlueForce wrote before, else stranger, and nothing is started or stopped (a connection not taken within a second counts as a free port: Windows can take two seconds to refuse one); a fresh 32-byte key in a new file (created exclusively, mode 0600, in a key folder made 0700: `%LOCALAPPDATA%\BlueForce\athena` by default), after removing key and run files an earlier run left, never in a log, a reason or the run file; the service started with `-I -B`, without PYTHONHOME, PYTHONPATH, TESSDATA_PREFIX and TESSERACT_EXE in any case, the data folder as its working folder, no window, both outputs appended to the log file (never a pipe; over 5 MB it becomes `.old` at the next start), and `--parent-pid` of the launcher; `/health` with the key every 250 ms until `waitMs` (30 s): an API in `apis` (default [4]) is ready and writes the run file (`pid`, `port`, `keyFile`, `started`; whole or not at all, and naming the key file, never the key), another API is too-old and stopped, an early end is failed with the exit code and the log's path, and a timeout is failed and stopped. `stop()` ends ATHENA by its process number only (on Windows `taskkill /PID <n> /T /F` by taskkill's full path, never by a program's name; elsewhere SIGTERM, then SIGKILL after 10 s), removes the key file and the run file that names it, and may be called twice; an adopted ATHENA is ended only after it names its `pid` with the key. `stopOnExit(athena)` does the same, synchronously, on exit, Ctrl+C, SIGTERM, SIGHUP and SIGBREAK, for an ATHENA this launcher started (an adopted one is left to its own launcher's watch). **The proxy** takes BlueForce's `/athena/<call>`: only the contract's five built calls (404 otherwise; the query is dropped), only from BlueForce's own page (the Host must be 127.0.0.1 or localhost, else 400; an `Origin` must be the page's own or the `origin` option, and a cross-site request is refused, else 403), only `Content-Type`, `Content-Length` and `Accept` passed on (never cookies, `Authorization` or a page's own `X-Reader-Token`), `Content-Length` needed (411) and at most 64 MB (413) before anything is forwarded, the answer streamed back, and 503 when ATHENA is not ready. It calls ATHENA as a program on this PC, with the key and no `Origin`, which the service already accepts (my decision: the proxy checks the page itself rather than forge an `Origin`). So the page never holds the key, and `--allow-origin` is no longer needed once Digitize goes through the proxy. **Tests.** `tests/node/athena_start.test.mjs` (19 tests, plain `test()` with try/finally so Node 16.17's `node:test` runs them; every ATHENA and launcher a test starts is stopped before its folders go, and a call gets 30 s, so a test that fails half-way fails at once and leaves nothing running): a stdlib fake ATHENA (`tests/node/fake_athena.py`, which also ends when the test process ends) for every state, adoption and its run-file checks, the four variables, the log, `stop()` and `stopOnExit` (a launcher that exits, one stopped by a signal), and the proxy (allow-list, Host, Origin, cross-site, headers, 404, 411, 413, 503, a 2.7 MB answer byte for byte); and the real `reader/cv_service.py`, copied into a temp `athena\app`, ready with its key, a CV read and an Excel copy through the proxy, a foreign page refused, and stopping by itself when its launcher is killed with SIGKILL. `tests/test_athena_start.py` runs that file with this Python (`ATHENA_REAL_SERVICE_REQUIRED=1`, so the real-reader tests cannot quietly skip) and, when `ATHENA_NODE16` names one, with Node 16; its source checks need no Node (only Node's own modules, no API newer than Node 16.17, and the calls, the 64 MB limit, the port, the API and the options in step with the service). Run here on Node 22.23.5 and on Node 16.17.1, Electron 22's Node, downloaded into the session's scratch folder only and checked by its SHA-256 (Boss allowed this exception to "install nothing else"). Deliberate bugs planted in the module one at a time: 22 of 22 caught, each by a named test (at first 21, four of them only by a hang; the one that survived, stopping an adopted ATHENA without asking it again, now has its own test, with a stand-in program behind the old process number). `tests/test_cv_reader.py`: the new `/health` fields, the commit from a runtime manifest and from git, git failing or naming another checkout, and `--parent-pid` (stops when its launcher is killed; does not start when the launcher has already ended; a number above 0). Run the Node tests with `node --test tests/node/athena_start.test.mjs`: `node --test tests/node/` works on Node 16 but fails on Node 22, which reads the folder as a file. **Docs:** `docs/athena-component.md` ("How BlueForce starts it", the states, the proxy, and "What BlueForce changes": the launcher calls `startAthena` then `stopOnExit`, the app server sends `/athena/*` to `proxy`, Digitize calls `/athena/read`, BlueForce shows the state, the commit and only the listed abilities, and `service.json` goes) and `docs/cv-reader-service.md` (`/health`; its example still said API 3). **Not proven here:** Windows (taskkill, the handle watch, junctions, a name's case), Electron itself and BlueForce's own code, which this repo does not hold: Claude on Boss's PC runs the Windows checks and wires BlueForce. |
| D183 | 14 Dec 2026 | **Help and "Suggest for the corpus" on ATHENA Offline's page, ready for BlueForce's ATHENA menu (Claude, the away session's W3; Boss's brief of 14 Dec 2026, under D178; Boss's answer in that session).** These were Offline version 9's last parts (D143); since D178 they reach Boss through the ATHENA menu (KB-3), which shows this page, so there is no release and the version list is unchanged. **Help** (`web/index.html`, `web/app.js`, `web/styles.css`): a Help button at the right end of the top bar opens a panel from the right-hand side of the page. It is plain HTML, so it opens while Python is still starting. It is a dialog: Tab reaches the button first, focus moves into the panel, Tab and Shift+Tab stay inside it, Esc, Close or a click beside it shuts it, and focus goes back to Help; on the navy bar a white focus line and a white edge on hover keep the button visible. Its words come only from ATHENA.exe's Help (`app/athena_dialogs.py`), `docs/athena-app-guide.md`, `docs/athena-offline.md` and the page itself: what ATHENA does; the four steps by the top bar's names; staying safe (practice requests with invented data only; the workbook never leaves this computer and the original is never changed; ATHENA sends nothing over the internet, and a message holds the workbook's description only when that tick was on; "Help improve Claude" off); PROVEN, with up to 2 more tries; the meaning check (advice only); the practice run (column A of the sheet ForgePilot); History (at the bottom of the page, in this browser on this PC, the latest 200, never a file; drive records stay when it is cleared); the corpus suggestion; Cancel. History is a card at the bottom of the page, not on the right as the brief has it; it stays there (my choice: Help needed no move of History). **Suggest for the corpus**: `Wizard.suggest(id, invented)` in `compiler/athena_wizard.py`, which the page reaches as `athena_web.wizard_call("suggest", id, [true])`; plain Python with no browser, so `POST /macro` can call it in KB-3. It is refused for a recipe from a file or ATHENA's library (no request of the person's to pair with it, as for the meaning check), for one not PROVEN, and without the tick (only a JSON true counts: false, null, "true", 1 and [true] are refused). It calls the engine's own `Run.suggest`, so the gates are `vclc corpus-add`'s (canonical spec, validator, TESTs, build, the tests' strength measured) and the candidate folder is written in ATHENA's own data folder, the browser's memory on the page, never `data/`. It returns one file, `ATHENA candidate <run>.json`: what ATHENA.exe's candidate folder holds (`task.txt`, `spec.vcl` and `meta.json`, the same bytes but for the run's name and the source line "an AI chat (copy and paste) via ATHENA"), plus the TEST rows and the strength; asking again gives the same file. **Boss's answer in this session:** the request goes in exactly as the AI saw it, workbook description included, under the tick "This request, and any workbook it describes, use invented data only"; the page shows that request first, exactly as it goes into the file; the corpus gate is unchanged (20 to 1500 plain printable characters), so a request with a long description is refused, in plain words. **My additions:** the gate's rule for a request is now one function, `vcl_corpus.plain_text` with `PLAIN_TEXT` (the same words; `check_item` and the paraphrase check use it), and the view says a refusal at once (`suggest_refused`), so nobody waits a minute of measuring for a sure "no": the page then shows the reason and no tick; the corpus's messages in plain words (`plain_words`, `not_suggested`) moved from `app/athena_controller.py` into `athena_engine.py`, so ATHENA.exe and the page say the same; Suggest is offered on Review only, under the meaning check (ATHENA.exe also has it on Save), so each request has one tick. On the page: the request (read-only), the tick, "Download the file for Claude Code" (off until ticked), the working panel "Measuring how strong the tests are (this can take a minute)" with Cancel, then the download and one line: give it to Claude Code. **Tests:** `tests/test_athena_wizard.py` (`Suggest`: the same files as ATHENA.exe's folder; only a person's PROVEN request and only with the tick, nothing kept without it; the workbook description as the AI saw it; refusals in plain words before anything is measured; the bridge), `tests/test_corpus.py` (one rule for plain text, at its edges), `tests/test_offline.py` (Help's facts kept in step with the page and the engine: the steps, 200 = `history.js`'s KEEP, 2 = MAX_TRIES - 1, the page's words it names; under Pyodide the same answers as normal Python for suggest ticked, unticked and refused, run names aside; in the browser, on the three servers here, Help opened by keyboard while `worker.js` is held back so Python cannot start, Tab kept inside, Esc, Close and a click beside it, focus returned; Suggest's button off until ticked and normal Python's file downloaded, twice the same). Planted wrong facts in Help, 3 of 3 caught; planted bugs in the page's code (the button live without the tick, focus not returned, Shift+Tab leaving the panel), 3 of 3 caught. The page ran here with pinned Playwright 1.64.1 and this machine's Chromium; not in Chromium 109 or Firefox 115 (CI's old-browser jobs) and not on Windows. |
| D184 | 15 Dec 2026 | **The designs for KB-5 to KB-7, and the Windows-version clash answered (Claude, the away session's W4; Boss's brief of 14 Dec 2026, under D178 and D180; Boss's answer in that session).** `docs/athena-in-blueforce-later.md`, a design only: no code changes. Each step there has what, which BlueForce (the taskbar app on Boss's PC, Electron 45, or the network app for other PCs and the server, Electron 22.3.27), steps, done when, tests, risks and numbered questions for Boss with a recommendation each. **The clash:** ATHENA's runtime is a 64-bit Python 3.11, which needs 64-bit Windows 8.1 or later, so it cannot run on the office server (an older Windows Server, whose version is written nowhere: the repo is public) or on the 32-bit Windows 7 clients. **Boss's answer (14 Dec 2026, in the away session): capable PCs only.** ATHENA's abilities run only on 64-bit Windows 10 or later; the server and older PCs run BlueForce without them; the server moves to a newer Windows later, already a risk in the master plan, and nothing in ATHENA waits for it. Windows 10 and not 8.1, because KB-1's copy is checked to need only the DLLs every Windows 10 has (8.1 gets the C runtime only from an update) and 8.1 has had no security fixes since January 2023. The other ways, and why they lost: moving the server first (it waits on IT and money, and does not help the Windows 7 clients); one PC serving ATHENA to the others over the network (ATHENA stays on 127.0.0.1 by design, so documents never cross the network to it); the macro maker alone in the page through Pyodide (one ability of four, and D178 retired ATHENA Offline for users); an older Python (refused, as the brief says: Python 3.8 is the last for Windows 7 and gets no fixes). **KB-5, the package:** `athena\` sits inside BlueForce's program folder, the folder an update swaps, as a plain folder (never inside `app.asar`), so BlueForce and ATHENA are replaced and rolled back together; the launcher runs on Electron's own Node (`ELECTRON_RUN_AS_NODE`, with Electron's `RunAsNode` fuse left on), so nothing is installed; a cheap manifest check at every start (every listed file there, with its size) and a full one by SHA-256 (after an install or an update, when the cheap one fails, and on a "Check ATHENA" button; never on a timer), both through one new export, `checkAthena(folder, {full})`; the key folder made private on Windows (inheritance removed, this user and SYSTEM only, set with `icacls` by SID and read back in SDDL at each start, since a file's mode does nothing there); ATHENA's data folder beside BlueForce's own data, never inside `athena\` or the program folder (a new `program` option refuses it there too), and on Boss's PC the folder `service.json` names today; and a package scan as BlueForce's last build step (the full check, BlueForce's own build list, and no data folder, log, key, run file or document anywhere). **KB-6, a clean computer:** Windows Sandbox first (truly clean and repeatable, and Claude starts it with nobody clicking; it needs Boss's yes and a Pro, Enterprise or Education Windows), then a new standard Windows user on Boss's PC (not truly clean: what is installed for all users stays visible, so `where` is checked first), then one capable office PC with the network app (or the new PC in March on its first day). One script, run on BlueForce's own Electron as Node, checks that nothing is installed, then each ability with invented samples only (the reader tests' invented CV and ID card, the demo NCR register and its recipes, the look-alike templates; never `samples\kgc\`), stopping and the launcher watch, and the full check, and writes counts only. **KB-7, updates:** UP-2's manifest lists `athena\` with the hashes `athena\MANIFEST.json` gives (a check when the zip is made proves the two agree) and names ATHENA's commit and API; ATHENA stops before the swap, after a quiet moment of at most 2 minutes (a new `stopRunning` for an updater that did not start it, which stops only an ATHENA that proves itself with the key), because Windows refuses to rename a folder while a program inside it runs; after the swap, inside UP-4's 60 s, the update is good for ATHENA only when it is `ready`, answered with the key, with a known API and the commit UP-2 named, and `startAthena` adopts an earlier ATHENA only when its commit is the manifest's; anything else but `unsupported` or `stranger` rolls both back; the updater never touches anything outside the program folders, and within an API version ATHENA's data files only gain fields, so a rollback reads what the new version wrote. **My own choices, for Boss to confirm when each step is built:** two new states, `unsupported` (old or 32-bit Windows) and `damaged` (not whole), rather than `missing`, so BlueForce can say what to do; BlueForce treats every state but `ready` as "no ATHENA" and shows the reason, so a new state never breaks it; ARM PCs unsupported until one is tried; one client package for every PC, `athena\` included; the scan's allow-list and deny-list together; a separate module, `blueforce/athena_update.mjs`, for the updater; `stranger` after an update does not roll back. New ATHENA code, when the steps are built: the start module's checks, `packaging/check_package.py`, `packaging/clean_pc/` and `blueforce/athena_update.mjs`. **Questions for Boss** (in the file, each with a recommendation): IT's list of PCs with their Windows; whether a person on an old PC may send a CV to another PC's ATHENA (no); whether 64-bit Windows 8.1 counts (no); backing up ATHENA's data with BlueForce's (yes); one package for all (yes); who may press "Check ATHENA" (everyone); whether checked answers stay on each PC (yes, for now); turning on Windows Sandbox on his PC (yes); which office PC runs the test; whole or changed-only updates (whole at first); rolling back both when only ATHENA fails (yes); stopping a read after 2 minutes for an update (yes). |
| D185 | 15 Dec 2026 | **The work-ready check, a new ATHENA ability for BlueForce (Claude, after the away session's hand-back; Boss chose the feature and answered its questions, 15 Dec 2026, under D178).** Before a person clicks "Mark work-ready" (still a person's click, D158), ATHENA shows what each worker still lacks. `reader/ready_check.py` (standard library only) judges each item, CV, Aadhaar, Bank, Photo, Passport, PAN, WPQ, Trade test and IBR, as the first of `missing`, `expired`, `expiring` (within the warning window), `to-check` (nobody checked its data, or a needed date is absent or can't be read) and `ok`, with the reason in plain words; a worker is ready only when every needed item is `ok`. **Boss's answers (15 Dec 2026):** the basic set (everyone a CV, Aadhaar, bank details and a photo; a welder also a WPQ; a passport only for an overseas job) and a 30-day warning, in `data/domain/ready_rules.json`, which travels in KB-1's runtime. The service has two new calls, `POST /ready` and `POST /ready/xlsx` (the same check as an Excel list made in memory through `athena_fill`: the ready list, the expiry dates and a summary by trade); `/health` lists the ability `ready-check` when the rules were read, and without them both calls answer 501; the calls were only added, so the API stays 4; the start module's `CALLS` and the contract table follow. `python reader/cv_read.py ready --checked DIR --drafts drafts.json --documents documents.json --out DIR2` makes the same list on Boss's PC from the service's kept records, the reader's drafts and docs-apply's `documents.json`, writes `ready-YYYY-MM-DD.xlsx` outside the repo and `athena\`, never over an earlier list, and prints counts only. **My own choices:** ATHENA never marks a worker ready and never stops the click; the check reads no file (BlueForce sends the kinds filed); a needed item is `ok` only when its data was checked, ATHENA's own check counting only for the Aadhaar's last four (D158), never for a PAN, passport or WPQ; an item not needed is listed only when the worker has it and never stops `ready`; a trade's words are found in the worker's trade by letters only, case ignored, so "Pipewelder" needs a WPQ (the more cautious reading); of several WPQs the best decides, and of equals the one that runs longest; a date before 1900 can't be read, as Excel holds none; no identity number is in an answer or a list, not even a last four; in the command a kept record wins over the worker's draft, a worker marked Left is not listed, a worker with filed documents but no BF CV is listed (nothing on it checked), a record that can't be read is left out and counted (exit 1, as `read` does), and without `documents.json` no document counts as filed. **Questions for Boss** (in `docs/away-session-report.md`, each with a recommendation): a passport valid at least 6 months for an overseas job (yes: one line in the rules); BlueForce asking "Not ready: mark anyway?" (no: the list beside the button is enough); certificates for other trades (none until Boss names them). On the branch `claude/ready-check` of the public repo, pushed; no pull request. |

## Appendix E: the meaning of the value functions (`docs/vcl-semantics.md`)

### VCL core semantics (reference)

Generated from `vcl/semantics.py` and `tests/conformance_cases.py`. Do not edit by hand.
ForgeLib (VBA) must give exactly these results; the same table becomes the Excel conformance batch.
In the tables, ⍽ is a non-breaking space (character 160).

#### Decisions

| Id | Function | Meaning |
| --- | --- | --- |
| S1 | `is_empty` | empty cell, empty text, or text made only of spaces, non-breaking spaces, tabs or line breaks. |
| S2 | `trim` | text of v with whitespace (incl. non-breaking spaces) removed at both ends. VBA Trim only removes spaces. |
| S3 | `is_number` | true for numbers and for text that is a plain number after TRIM ("25", " -3.5 "). False for blanks, booleans, dates, errors, and text like "1,250", "1e3", "25%", "(25)". |
| S4 | `is_date` | true only for real date values. Text that looks like a date ("15/10/2026") is false. |
| S5 (VCL 0.2) | `is_error` | true for Excel error values (#N/A, #DIV/0!, ...); false for everything else, including the text "#N/A". |
| S6 | `text_of` | the canonical text of any value, independent of the PC's regional settings. empty -> ""; whole numbers without ".0"; "." as decimal point; dates -> yyyy-mm-dd; booleans -> TRUE/FALSE; errors -> their Excel text (#N/A). |
| S7 | `equals` | '=' between a cell and text compares the cell's canonical text, exactly (case and spaces count). So a cell holding the number 25 equals "25". Plain VBA would say False. |
| S8 | `left` | n below 0 counts as 0; n beyond the length returns the whole text. |
| S9 | `header_key` | how COL matches headers: canonical text, line breaks and other whitespace become one space, runs collapse, ends trimmed, case ignored. "Required\nQty" matches "required qty". |
| S10 | `dict_key` | dictionary keys compare as canonical text, ignoring case: 1001, "1001" and "1001 " (after TRIM) are the same key. Without this, VBA's Dictionary treats 1001 and "1001" as different keys. |
| S11 | `last_row` | like Excel's End(xlUp): the last row holding any value, including spaces or text from formulas. A column that is completely empty gives 1 (the header row). |
| S12 (VCL 0.2) | `same` | SAME(a, b) is true when TRIM(a) and TRIM(b) are the same text, ignoring case (letter by letter, as LOWER: "ß" is not "ss"). Numbers are compared as text, so 25 and "25" are the same but 25 and "25.0" are not. |
| S13 (VCL 0.2) | `clean_text` | CLEAN_TEXT removes characters below code 32 (other than tabs and line breaks), turns every run of spaces, non-breaking spaces, tabs and line breaks into one space, and trims both ends. Case is kept. |
| S14 (VCL 0.2) | `parse_date` | PARSE_DATE(x, format) gives a real date, or empty when x is not a date in that format. A real date passes through (time of day dropped). Text is TRIMmed and must match the format exactly: day and month 1 or 2 digits, year 4 digits from 1900 to 9999, and the date must exist (31/02/2026 gives empty). Numbers and everything else give empty. The format is required, because "03/04/2026" means a different day on different PCs. |
| S15 (VCL 0.2) | `iif` | IIF(cond, a, b) gives a when cond is TRUE, else b. Both a and b are always evaluated (as VBA's IIf), so an IIF branch is never a guard. |
| S16 (VCL 0.2) | `mod` | MOD(a, b) is a - b * INT(a / b), as Excel's MOD: the result has the sign of b, and decimals are kept. VBA's Mod operator rounds both sides first and gives the sign of a, so it is not used. MOD(a, 0) is a run-time error. |
| S17 (VCL 0.2) | `needs_text_guard` | SET_VALUE, WRITE_ROW and COPY_ROW store text as exactly that text. Excel would turn some text into something else when it is written to a cell: a number, date, time, TRUE/FALSE, error value or formula. Such text is written with a ' prefix, which Excel hides, so the cell holds the text unchanged. Being careful, the prefix goes on any text with a digit or a character above code 127, any text starting with = + - @ ' or #, and TRUE or FALSE after TRIM in any case. "" is never prefixed: it empties the cell. |
| S18 (VCL 0.3) | `safe_name` | SAFE_NAME(x) is CLEAN_TEXT(x) when that is a safe Windows file or folder name, else "" (empty). Unsafe: empty, longer than 100 characters, any of \ / : * ? " < > /, the names . and .., a trailing dot, or a reserved device name (CON, PRN, AUX, NUL, COM1 to COM9, LPT1 to LPT9), ignoring case and any extension (con.txt is reserved). A name can never climb out of its folder, because it can't contain a separator or be .. |
| S19 (VCL 0.3) | `path_join` | PATH_JOIN(base, name, ...) is base, then each name, separated by \ (a trailing \ characters on base are dropped). It is "" (empty) when base is empty or any name is not already a safe name (SAFE_NAME(name) = name), so an empty or unsafe part can never become a path; a file op given "" reports Bad name. |
| S20 (VEP 0.4, D36) | `file_name` | FILE_NAME(path) is the text after the last backslash, or all of the text when it has none; a path ending in a backslash gives "". Only \ separates: a / is part of the name. |
| S21 (VEP 0.4, D38) | `same_row_key` | DEDUPE treats two rows as the same when both have a key and the keys are equal. A row's key is the values of its key cells, each as its canonical text, lower-cased letter by letter as VBA's LCase$ does and compared exactly (no TRIM; "Straße" is not "STRASSE", and a full-width letter is not its ASCII twin), so Excel and the interpreter agree on every PC (D48). A row with an empty or error key cell has no key, so DEDUPE never deletes a row because data is missing. |
| S22 (VEP 0.4, D39) | `find` | FIND(range, x, match=...) looks at the cells row by row, left to right, and gives the first that matches, or NOTHING. match=whole (the default): the cell is SAME as x (S12). match=part: the cell's text holds TRIM(x), ignoring case (letter by letter, as LOWER); an empty TRIM(x) finds NOTHING, because every cell would hold it. Here: the 1-based position of that cell among values, or 0 for NOTHING. |
| S23 (VEP 0.4, D40) | `sheet_name_ok` | a name ADD_SHEET may give a new sheet: 1 to 31 characters, no spaces at the ends (TRIM leaves it as it is), none of \ / ? * [ ] :, no apostrophe first or last, no character below code 32, and not History, which Excel keeps for itself (case ignored). Stricter than Excel where Excel allows lookalikes, so a name never differs from what a TEST asserts. |
| S24 (VEP 0.4, D44) | `list_files` | LIST_FILES gives the names of the files directly in the folder that match the pattern, sorted by LOWER(name) and then by the name as written, so the order is the same on every PC. Hidden and system files are left out (D51; FIXTURE folders hold none). Here: from the names of the files in the folder. |
| S25 (VEP 0.4, D45) | `text_ok` | text that READ_TEXT and WRITE_TEXT handle: printable ASCII (codes 32 to 126), tabs and line breaks, at most 32,767 characters. Any other character would read or write differently with each PC's code page. |
| S25 (VEP 0.4, D45) | `file_text` | what READ_TEXT gives for a file's contents: the text with one final line break (CR LF, or LF) dropped, as editors add one; None when it isn't text (S25), which READ_TEXT reports as Not text. |
| S26 (D94) | `order` | what <, >, <= and >= mean on two values from the workbook (cells, array elements, dictionary values, text from TRIM, UPPER, & and the like): -1, 0 or 1. Two values IS_NUMBER accepts compare as numbers, numbers typed as text too, so "9" is below "10"; two dates compare as dates; anything else compares as text (S6), character by character, case counting (capitals first), so "W-10" is below "W-9". The compiler calls ForgeCompare for exactly these comparisons. |
| S27 (VCL 0.7) | `round_half` | ROUND(x, n) as Excel's worksheet ROUND: x to n digits (n from -15 to 15; -3 gives thousands), a half rounded away from zero, on the 15-digit decimal Excel shows, not the binary double: ROUND(2.675, 2) is 2.68, where VBA's Round gives 2.67 (banker's rounding on the double). A whole result is written without ".0". |
| S27 (VCL 0.7) | `round_up` | ROUNDUP(x, n) as Excel's worksheet ROUNDUP: away from zero to n digits, on the same 15-digit decimal: ROUNDUP(288364, -3) is 289000 (the estimate's selling price), ROUNDUP(-1.21, 1) is -1.3. |
| S28 (VCL 0.7) | `smaller` | MIN(a, b), the smaller of two numbers (MAX, larger(), the larger); numbers only, guarded like any calculation. Two numbers that are equal give that number. |
| S28 (VCL 0.7) | `larger` | MAX(a, b), the larger of two numbers. |
| S29 (VCL 0.7, a DOCUMENT's) | `number_text` | a number as text in one of NUMBER_FORMATS, rounded as ROUND does (a half away from zero, on the 15-digit decimal). "#,##0" groups thousands (1,234,567); the Indian "#,##,##0" groups the last three digits, then twos (12,34,567), as KGC's estimates write prices (2,89,000). A minus sign goes first. |
| S29 (VCL 0.7, a DOCUMENT's) | `date_text` | a real date as text, "dd Mmm yyyy" (20 Nov 2026), "dd.mm.yyyy" or "dd/mm/yyyy", the same on every PC (English month names). Anything that is not a real date gives "" (guard with IS_DATE). |

#### Conformance cases


##### IS_EMPTY

| Input | Result | Why |
| --- | --- | --- |
| (empty) | True | empty cell |
| "" | True | empty text |
| "   " | True | spaces only |
| "⍽ " | True | non-breaking space from copy-paste |
| "\n" | True | line break only (Alt+Enter) |
| 0 | False | zero is a value |
| False | False | FALSE is a value |
| #N/A | False | an error cell is not empty |
| " x " | False | text with spaces around it |

##### IS_NUMBER

| Input | Result | Why |
| --- | --- | --- |
| 25 | True | a number |
| 2.5 | True | a decimal |
| "25" | True | numeric text |
| " -3.5 " | True | numeric text with spaces and a sign |
| "007" | True | leading zeros are still a number (use TRIM for IDs) |
| (empty) | False | blank is not 0 |
| "" | False | empty text is not 0 |
| "1,250" | False | thousands separator: regional, so rejected |
| "1e3" | False | scientific notation text rejected |
| "25%" | False | percent text rejected |
| "(25)" | False | accounting negative rejected |
| True | False | TRUE is not a number |
| date 2026-10-15 | False | a date is a date, not a number |
| #N/A | False | an error is not a number |

##### IS_DATE

| Input | Result | Why |
| --- | --- | --- |
| date 2026-10-15 | True | a real date |
| "15/10/2026" | False | text that looks like a date |
| 46310 | False | a serial number is a number |
| (empty) | False | blank |
| #N/A | False | error |

##### IS_ERROR (VCL 0.2)

| Input | Result | Why |
| --- | --- | --- |
| #N/A | True | #N/A |
| #DIV/0! | True | #DIV/0! |
| "#N/A" | False | the text '#N/A' is just text |
| (empty) | False | an empty cell is not an error |
| 0 | False | zero is not an error |

##### TRIM

| Input | Result | Why |
| --- | --- | --- |
| "  W-01  " | "W-01" | spaces |
| "⍽W-01⍽" | "W-01" | non-breaking spaces (VBA Trim misses these) |
| "W-01\n" | "W-01" | trailing line break |
| "W  01" | "W  01" | inner spaces kept |
| 1001 | "1001" | number becomes its text |
| (empty) | "" | empty |

##### Text conversion (TRIM, UPPER, &, keys)

| Input | Result | Why |
| --- | --- | --- |
| 25.0 | "25" | whole number without .0 |
| 2.5 | "2.5" | decimal point is always '.' |
| 0.5 | "0.5" | a number below 1 keeps its 0 (VBA's Str leaves it out) |
| -0.25 | "-0.25" | a negative one too |
| date 2026-10-15 | "2026-10-15" | dates are yyyy-mm-dd on every PC |
| True | "TRUE" | boolean |
| #N/A | "#N/A" | error text, not VBA's 'Error 2042' |

##### UPPER

| Input | Result | Why |
| --- | --- | --- |
| "Open" | "OPEN" | case |

##### LEN

| Input | Result | Why |
| --- | --- | --- |
| "W-01" | 4 | length |
| (empty) | 0 | empty |

##### LEFT

| Input | Result | Why |
| --- | --- | --- |
| "Fit-up", 3 | "Fit" | left part |
| "Fit", 10 | "Fit" | longer than the text |
| "Fit", -1 | "" | negative counts as 0 |

##### RIGHT

| Input | Result | Why |
| --- | --- | --- |
| "W-01", 2 | "01" | right part |

##### = with text

| Input | Result | Why |
| --- | --- | --- |
| 25, "25" | True | number cell equals its text (plain VBA says False) |
| "Open", "Open" | True | same text |
| "open", "Open" | False | = is case-sensitive; use UPPER or SAME |
| "Open ", "Open" | False | = doesn't trim; use TRIM or SAME |
| (empty), "" | True | empty cell equals empty text |
| 2, 2.0 | True | numbers |

##### COL

| Input | Result | Why |
| --- | --- | --- |
| ["Part No", "Required Qty"], "required qty" | 2 | case ignored |
| ["Part No", "Required\nQty"], "Required Qty" | 2 | line break in header (Alt+Enter) |
| ["Part  No ", "Qty"], "Part No" | 1 | double and trailing spaces |
| ["Part No", "Part No"], "Part No" | 1 | duplicate header: first wins |
| ["Part No"], "Qty" | 0 | missing header gives 0 |

##### Dictionary keys

| Input | Result | Why |
| --- | --- | --- |
| 1001 | "1001" | number key |
| "1001" | "1001" | text key equals the number key |
| "W-01" | "w-01" | case ignored |

##### LASTROW

| Input | Result | Why |
| --- | --- | --- |
| ["Hdr", "a", (empty), "b", (empty)] | 4 | last value, gaps allowed |
| ["Hdr", "a", "  "] | 3 | a spaces-only cell still counts (like End(xlUp)) |
| [(empty), (empty)] | 1 | empty column gives the header row |

##### SAME (VCL 0.2)

| Input | Result | Why |
| --- | --- | --- |
| " ready ", "READY" | True | spaces at the ends and case are ignored |
| "⍽Ready\n", "ready" | True | non-breaking spaces and line breaks too, as TRIM |
| "Re ady", "Ready" | False | inner spaces count |
| 25, "25" | True | a number compares as its text |
| 25, "25.0" | False | not compared as numbers: use IS_NUMBER and = for that |
| 2.5, " 2.5 " | True | decimal point is always '.' |
| (empty), "" | True | an empty cell is the same as empty text |
| (empty), "   " | True | spaces only, after TRIM, is empty text |
| date 2026-10-15, "2026-10-15" | True | a date compares as yyyy-mm-dd |
| True, "true" | True | TRUE compares as its text, case ignored |
| #N/A, "#n/a" | True | an error compares as its text: use IS_ERROR to tell them apart |
| "straße", "STRASSE" | False | letter by letter, as LOWER: ß is not ss |

##### CLEAN_TEXT (VCL 0.2)

| Input | Result | Why |
| --- | --- | --- |
| "  W-01 ⍽\n  A " | "W-01 A" | runs of any whitespace become one space |
| "W-01\tA" | "W-01 A" | a tab inside becomes a space |
| "Fit\x01up" | "Fitup" | characters below code 32 are removed |
| "a \x07 b" | "a b" | removed first, so the spaces around it join |
| "Fit-Up" | "Fit-Up" | case is kept |
| 1001 | "1001" | a number becomes its text |
| (empty) | "" | empty |
| "   " | "" | spaces only |

##### PARSE_DATE (VCL 0.2)

| Input | Result | Why |
| --- | --- | --- |
| "15/10/2026", "dd/mm/yyyy" | date 2026-10-15 | day first |
| "10/15/2026", "mm/dd/yyyy" | date 2026-10-15 | month first |
| "2026-10-15", "yyyy-mm-dd" | date 2026-10-15 | ISO |
| "15-10-2026", "dd-mm-yyyy" | date 2026-10-15 | dashes |
| "15.10.2026", "dd.mm.yyyy" | date 2026-10-15 | dots |
| " 5/3/2026 ", "dd/mm/yyyy" | date 2026-03-05 | trimmed; 1-digit day and month |
| "03/04/2026", "dd/mm/yyyy" | date 2026-04-03 | the format decides, never the PC |
| "03/04/2026", "mm/dd/yyyy" | date 2026-03-04 | the same text, the other format |
| "31/02/2026", "dd/mm/yyyy" | (empty) | the date must exist |
| "29/02/2028", "dd/mm/yyyy" | date 2028-02-29 | leap day |
| "15/10/26", "dd/mm/yyyy" | (empty) | the year needs 4 digits |
| "15/10/0026", "dd/mm/yyyy" | (empty) | years before 1900 give empty (Excel can't hold them) |
| "015/10/2026", "dd/mm/yyyy" | (empty) | day takes at most 2 digits |
| "15-10-2026", "dd/mm/yyyy" | (empty) | other separators give empty |
| "15 / 10 / 2026", "dd/mm/yyyy" | (empty) | no spaces inside |
| "15/10/2026 08:30", "dd/mm/yyyy" | (empty) | no time of day in text |
| date 2026-10-15, "mm/dd/yyyy" | date 2026-10-15 | a real date passes through |
| date and time 2026-10-15 08:30, "dd/mm/yyyy" | date 2026-10-15 | time of day dropped |
| 46310, "dd/mm/yyyy" | (empty) | a number is not a date |
| (empty), "dd/mm/yyyy" | (empty) | empty gives empty |
| #N/A, "dd/mm/yyyy" | (empty) | an error gives empty |

##### IIF (VCL 0.2)

| Input | Result | Why |
| --- | --- | --- |
| True, "Short", "OK" | "Short" | TRUE gives the first value |
| False, "Short", "OK" | "OK" | FALSE gives the second |
| False, 1, (empty) | (empty) | a value can be empty |

##### MOD (VCL 0.2)

| Input | Result | Why |
| --- | --- | --- |
| 7, 3 | 1 | remainder |
| -7, 3 | 2 | sign of b, as Excel (VBA's Mod gives -1) |
| 7, -3 | -2 | sign of b |
| 7.5, 2 | 1.5 | decimals kept (VBA's Mod rounds them away) |
| 6, 3 | 0 | divides exactly |
| 0, 5 | 0 | zero |

##### ROUND (VCL 0.7)

| Input | Result | Why |
| --- | --- | --- |
| 2.675, 2 | 2.68 | the decimal Excel shows, not the double (VBA's Round gives 2.67) |
| 2.5, 0 | 3 | a half goes away from zero (VBA's Round gives 2) |
| -2.5, 0 | -3 | away from zero below zero too |
| 1234.5, -3 | 1000 | -3 rounds to thousands |
| 1500, -3 | 2000 | a half thousand goes up |
| 18.35496, 2 | 18.35 | 18 barg in kg/cm2, as the enquiry register |
| 7, 2 | 7 | a whole number stays whole |

##### ROUNDUP (VCL 0.7)

| Input | Result | Why |
| --- | --- | --- |
| 288364, -3 | 289000 | the next thousand, as the estimate's selling price |
| 289000, -3 | 289000 | already a thousand |
| -1.21, 1 | -1.3 | away from zero |
| 1.0001, 0 | 2 | any part goes up |
| 0.30000000000000004, 1 | 0.3 | 0.30000000000000004 is 0.3 to Excel |

##### MIN (VCL 0.7)

| Input | Result | Why |
| --- | --- | --- |
| 3, 7 | 3 | the smaller |
| -2, -5 | -5 | below zero |
| 4, 4 | 4 | equal |

##### MAX (VCL 0.7)

| Input | Result | Why |
| --- | --- | --- |
| 3, 7 | 7 | the larger |
| 2.5, 2.25 | 2.5 | decimals |

##### NUMBER_TEXT (VCL 0.7, DOCUMENT)

| Input | Result | Why |
| --- | --- | --- |
| 289000, "#,##,##0" | "2,89,000" | Indian grouping, as KGC's estimates write prices |
| 2440000, "#,##,##0" | "24,40,000" | lakhs: groups of two above the thousands |
| 12345678, "#,##,##0.00" | "1,23,45,678.00" | crores, with two decimals |
| 999, "#,##,##0" | "999" | below a thousand: no comma |
| -1500, "#,##,##0" | "-1,500" | the minus sign goes first |
| 1234567.891, "#,##0.00" | "1,234,567.89" | thousands grouping, rounded as ROUND |
| 2.675, "0.00" | "2.68" | the 15-digit decimal, half away from zero |
| 0.4, "0" | "0" | rounded to a whole number |

##### DATE_TEXT (VCL 0.7, DOCUMENT)

| Input | Result | Why |
| --- | --- | --- |
| date 2026-10-15, "dd Mmm yyyy" | "15 Oct 2026" | English month names on every PC |
| date 2026-10-15, "dd.mm.yyyy" | "15.10.2026" | as the enquiry register writes dates |
| date 2026-10-15, "dd/mm/yyyy" | "15/10/2026" | slashes |
| "15/10/2026", "dd/mm/yyyy" | "" | text is not a date: guard with IS_DATE |

##### Text written by SET_VALUE, WRITE_ROW and COPY_ROW (VCL 0.2)

| Input | Result | Why |
| --- | --- | --- |
| "Short" | False | plain words are stored as typed |
| "Days Open" | False | spaces are fine |
| "" | False | empty text empties the cell |
| "1001" | True | Excel would store the number 1001 |
| "1-2" | True | Excel would store a date |
| "W-01" | True | any digit counts, to be safe |
| "TRUE" | True | Excel would store the logical TRUE |
| " false " | True | after TRIM, in any case |
| "=A1" | True | Excel would store a formula |
| "-" | True | a leading minus could start a formula |
| "#N/A" | True | Excel would store the error value |
| "'quoted" | True | a leading ' would be hidden |
| "café" | True | a character above code 127 counts, to be safe |

##### SAFE_NAME (VCL 0.3)

| Input | Result | Why |
| --- | --- | --- |
| "J-101" | "J-101" | an ordinary job number |
| "  J-101 ⍽" | "J-101" | tidied like CLEAN_TEXT |
| "Report  2026.pdf" | "Report 2026.pdf" | inner spaces joined, extension kept |
| 1001 | "1001" | a number becomes its text |
| (empty) | "" | empty |
| ".." | "" | can't climb out of the folder |
| "." | "" | the folder itself |
| "..\..\Windows" | "" | a separator is never allowed |
| "A/B" | "" | neither is / |
| "J*1" | "" | wildcards are refused |
| "J?1" | "" | wildcards are refused |
| "C:x" | "" | a drive colon is refused |
| "J"1" | "" | quotes are refused |
| "J<1>" | "" | angle brackets are refused |
| "J|1" | "" | a pipe is refused |
| "J-1." | "" | Windows drops a trailing dot, so it is refused |
| "CON" | "" | a reserved device name |
| "con.txt" | "" | reserved with any extension and any case |
| "COM1" | "" | COM1 to COM9 are reserved |
| "LPT9.pdf" | "" | LPT1 to LPT9 are reserved |
| "CONSOLE" | "CONSOLE" | only the exact device names are reserved |
| "COM10" | "COM10" | COM10 is an ordinary name |
| "J\x01-1" | "J-1" | control characters are removed, as CLEAN_TEXT |
| "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" | "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" | 100 characters is the limit |
| "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" | "" | over 100 characters is refused |

##### PATH_JOIN (VCL 0.3)

| Input | Result | Why |
| --- | --- | --- |
| "C:\Jobs", "J-101", "r1.pdf" | "C:\Jobs\J-101\r1.pdf" | base, then each name |
| "C:\Jobs\", "J-101" | "C:\Jobs\J-101" | a trailing separator on base is dropped |
| "\\server\share", "J-101" | "\\server\share\J-101" | a network (UNC) root works |
| "C:\Jobs", "" | "" | an empty part gives an empty path |
| "C:\Jobs", ".." | "" | an unsafe part gives an empty path |
| "C:\Jobs", "A\B" | "" | a part may not hide a separator |
| "", "J-101" | "" | no root, no path |

##### FILE_NAME (revision 3, VEP 0.4)

| Input | Result | Why |
| --- | --- | --- |
| "C:\Jobs\J-101\r1.pdf" | "r1.pdf" | the part after the last backslash |
| "r1.pdf" | "r1.pdf" | no backslash: all of it |
| "C:\Jobs\" | "" | a folder path ending in a backslash |
| "\\server\share\a b.pdf" | "a b.pdf" | a network path; spaces are kept |
| "C:/Jobs/r1.pdf" | "C:/Jobs/r1.pdf" | only a backslash separates |
| (empty) | "" | empty |

##### DEDUPE keys (VCL 0.4)

| Input | Result | Why |
| --- | --- | --- |
| ["S1", "W1"], ["S1", "W1"] | True | the same values in every key column |
| ["S1", "W1"], ["s1", "w1"] | True | case is ignored, as in dictionary keys (S10) |
| [1001], ["1001"] | True | a number and the same number as text |
| [2.5], ["2.50"] | False | text is compared as typed: 2.50 is not 2.5 |
| ["S1"], ["S1 "] | False | no TRIM: a trailing space makes another key |
| ["S1", "W1"], ["S1", "W2"] | False | one key column differs |
| ["ab", "c"], ["a", "bc"] | False | the columns stay apart |
| ["Straße"], ["STRASSE"] | False | letters are lowered one by one, as LCase$: ß stays ß (D48) |
| ["ＡB"], ["AB"] | False | a full-width letter is not its ASCII twin (D48) |
| [(empty)], [(empty)] | False | an empty key: never a duplicate (data is missing) |
| ["S1", "  "], ["S1", "  "] | False | a key cell of spaces only counts as empty |
| [#N/A], [#N/A] | False | an error in a key cell: never a duplicate |
| [date 2026-10-15], [date 2026-10-15] | True | the same date |

##### FIND (revision 3, VEP 0.4)

| Input | Result | Why |
| --- | --- | --- |
| ["Seam", "Welder"], "welder", "whole" | 2 | whole: SAME, so case is ignored |
| [" W1 ", "W1"], "W1", "whole" | 1 | whole: spaces at the ends are ignored |
| ["W12", "W1"], "W1", "whole" | 2 | whole: all of the text must match |
| [25, "25"], "25.0", "whole" | 0 | numbers compare as text: 25.0 is not 25 |
| [25], "25", "whole" | 1 | a number and the same number as text |
| ["a", (empty), "b"], "", "whole" | 2 | whole: an empty x finds the first empty cell |
| ["a", "b"], "c", "whole" | 0 | not there: NOTHING |
| ["W12", "W1"], "W1", "part" | 1 | part: the first cell that holds the text |
| ["Seam S-12 repair"], " s-12 ", "part" | 1 | part: TRIM(x), case ignored |
| [1250], 25, "part" | 1 | part: a number is its text |
| ["a", "b"], "  ", "part" | 0 | part: nothing to look for finds NOTHING |
| [date 2026-10-15], "2026-10-15", "whole" | 1 | a date is its yyyy-mm-dd text |

##### Sheet names for ADD_SHEET (VCL 0.4)

| Input | Result | Why |
| --- | --- | --- |
| "Summary" | True | a plain name |
| "NCR Log 2026-10" | True | spaces inside, digits and a dash |
| "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA" | True | 31 characters, the most Excel allows |
| "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA" | False | 32 characters is one too many |
| "보고서" | True | letters above U+7FFF are fine (Hangul, D48) |
| "" | False | empty |
| " Summary" | False | a space at the start |
| "Summary " | False | a space at the end |
| "Q1/Q2" | False | a slash |
| "Rev[2]" | False | square brackets |
| "Time 10:30" | False | a colon |
| "What?" | False | a question mark |
| "'Draft" | False | an apostrophe first |
| "Bob's" | True | an apostrophe inside is fine |
| "history" | False | History is kept by Excel, in any case |
| 2026 | True | a number is its text |

##### LIST_FILES (VCL 0.4)

| Input | Result | Why |
| --- | --- | --- |
| ["b.pdf", "A.PDF", "c.txt"], "*.pdf" | ["A.PDF", "b.pdf"] | case ignored, then name order |
| ["x.pdfa", "x.pdf"], "*.pdf" | ["x.pdf"] | the whole name: *.pdf is not x.pdfa |
| ["r1.pdf", "r10.pdf", "r2.pdf"], "r?.pdf" | ["r1.pdf", "r2.pdf"] | ? is exactly one character |
| ["r1.pdf", "r10.pdf", "r2.pdf"], "r*.pdf" | ["r1.pdf", "r10.pdf", "r2.pdf"] | * is any run; the order is by character, not by number |
| ["a.pdf", "A.pdf"], "*" | ["A.pdf", "a.pdf"] | the same name in two cases: as written breaks the tie |
| ["ab[1].txt", "ab1.txt"], "ab[1].txt" | ["ab[1].txt"] | [ ] are themselves, not a set |
| ["a.pdf"], "*.txt" | [] | nothing matches: an empty list |
| [], "*" | [] | an empty folder |

##### READ_TEXT (VCL 0.4)

| Input | Result | Why |
| --- | --- | --- |
| "J-101 Shell" | "J-101 Shell" | one line, as it is |
| "J-101\x0d\n" | "J-101" | one final CR LF is dropped |
| "J-101\n" | "J-101" | one final LF is dropped |
| "a\x0d\nb\x0d\n\x0d\n" | "a\x0d\nb\x0d\n" | only one: the inner and the other line breaks stay |
| "a\tb" | "a\tb" | a tab is text |
| "" | "" | an empty file |
| "café" | (empty) | an accented letter is not text: it reads differently with each code page |
| "x\x00y" | (empty) | a NUL byte is not text |

##### Text for READ_TEXT and WRITE_TEXT (VCL 0.4)

| Input | Result | Why |
| --- | --- | --- |
| "done: J-101" | True | printable ASCII |
| "a\x0d\nb" | True | line breaks |
| "€ 5" | False | the euro sign is not ASCII |

##### < > <= >= on workbook values (D94)

| Input | Result | Why |
| --- | --- | --- |
| "9", "10" | -1 | numbers typed as text compare as numbers |
| " 10 ", 9 | 1 | a text number against a number |
| "2.5", 2.5 | 0 | the same number, however typed |
| -3, "-2" | -1 | negative numbers |
| date 2026-10-15, date 2026-10-16 | -1 | two dates compare as dates |
| "W-10", "W-9" | -1 | other text compares character by character |
| "abc", "ABC" | 1 | case counts: capitals come first |
| "", "a" | -1 | empty text comes first |
| (empty), "0" | -1 | a blank cell is not 0: it compares as empty text |
| "10 kg", "9 kg" | -1 | text that is not a plain number compares as text |

## Appendix F: ForgeLib, the VBA runtime (`vba/ForgeLib.bas`)

```vba
' ===== ForgeLib: VCL runtime for Excel 2016 VBA (generated code calls these) =====
' Every function here implements one decision in docs/vcl-semantics.md. Keep them in sync.

Private gForgeLog As Collection
Private gForgeFso As Object

' VCL 0.3 limits: the same numbers as vcl/semantics.py and compiler/vcl_interp.py (a unit test checks)
Private Const FORGE_MAX_NAME As Long = 100
Private Const FORGE_MAX_FILE_PATH As Long = 258
Private Const FORGE_MAX_FOLDER_PATH As Long = 247
Private Const FORGE_MAX_TEXT As Long = 32767   ' S25: the most characters a cell holds
Private Const FORGE_NAME_FORBIDDEN As String = "\/:*?""<>|"

Public Sub ForgeLog(ByVal procName As String, ByVal errNumber As Long, ByVal message As String, ByVal lineNo As Long)
    If gForgeLog Is Nothing Then Set gForgeLog = New Collection
    gForgeLog.Add procName & " | error " & errNumber & " | spec line " & (lineNo \ 10) & " | " & message
    Debug.Print "ForgeLog: " & procName & " | " & errNumber & " | " & message
End Sub

Public Sub ForgeInfo(ByVal procName As String, ByVal message As String)
    Debug.Print "ForgeInfo: " & procName & " | " & message
End Sub

Public Function ForgeErrorCount() As Long
    If gForgeLog Is Nothing Then ForgeErrorCount = 0 Else ForgeErrorCount = gForgeLog.Count
End Function

Public Sub ForgeClearLog()
    Set gForgeLog = New Collection
End Sub

Public Function ForgeLogText() As String
    Dim item As Variant
    Dim s As String
    If gForgeLog Is Nothing Then Exit Function
    For Each item In gForgeLog
        s = s & item & vbCrLf
    Next item
    ForgeLogText = s
End Function

Public Sub ForgeRestore(ByVal screenOn As Boolean, ByVal calcMode As Long, ByVal eventsOn As Boolean)
    On Error Resume Next
    Application.ScreenUpdating = screenOn
    Application.Calculation = calcMode
    Application.EnableEvents = eventsOn
    On Error GoTo 0
End Sub

' ---- S1 to S4: emptiness, numbers, dates ----

Private Function ForgeIsSpaceChar(ByVal code As Long) As Boolean
    ForgeIsSpaceChar = (code = 32 Or code = 160 Or code = 9 Or code = 10 Or code = 13)
End Function

Public Function ForgeIsEmpty(ByVal v As Variant) As Boolean
    Dim i As Long
    If IsError(v) Then Exit Function
    If IsEmpty(v) Or IsNull(v) Then
        ForgeIsEmpty = True
        Exit Function
    End If
    If VarType(v) <> vbString Then Exit Function
    For i = 1 To Len(v)
        If Not ForgeIsSpaceChar(AscW(Mid$(v, i, 1))) Then Exit Function
    Next i
    ForgeIsEmpty = True
End Function

Private Function ForgeIsPlainNumberText(ByVal s As String) As Boolean
    Dim i As Long
    Dim ch As String
    Dim digits As Long
    Dim dots As Long
    Dim start As Long
    If Len(s) = 0 Then Exit Function
    start = 1
    If Left$(s, 1) = "+" Or Left$(s, 1) = "-" Then start = 2
    If start > Len(s) Then Exit Function
    For i = start To Len(s)
        ch = Mid$(s, i, 1)
        If ch >= "0" And ch <= "9" Then
            digits = digits + 1
        ElseIf ch = "." Then
            dots = dots + 1
            If dots > 1 Then Exit Function
        Else
            Exit Function
        End If
    Next i
    If digits = 0 Then Exit Function
    If Right$(s, 1) = "." Then Exit Function
    ForgeIsPlainNumberText = True
End Function

Public Function ForgeIsNumber(ByVal v As Variant) As Boolean
    If IsError(v) Then Exit Function
    Select Case VarType(v)
        Case vbInteger, vbLong, vbSingle, vbDouble, vbCurrency, vbDecimal, vbByte
            ForgeIsNumber = True
        Case vbString
            ForgeIsNumber = ForgeIsPlainNumberText(ForgeTrim(v))
        Case Else
            ForgeIsNumber = False
    End Select
End Function

Public Function ForgeNum(ByVal v As Variant) As Double
    ' Only call after ForgeIsNumber is true. Val always uses "." as the decimal point.
    If VarType(v) = vbString Then
        ForgeNum = Val(ForgeTrim(v))
    Else
        ForgeNum = CDbl(v)
    End If
End Function

Public Function ForgeIsDate(ByVal v As Variant) As Boolean
    If IsError(v) Then Exit Function
    ForgeIsDate = (VarType(v) = vbDate)
End Function

' ---- S6: canonical text ----

Private Function ForgeErrorText(ByVal v As Variant) As String
    If v = CVErr(xlErrNA) Then
        ForgeErrorText = "#N/A"
    ElseIf v = CVErr(xlErrDiv0) Then
        ForgeErrorText = "#DIV/0!"
    ElseIf v = CVErr(xlErrValue) Then
        ForgeErrorText = "#VALUE!"
    ElseIf v = CVErr(xlErrRef) Then
        ForgeErrorText = "#REF!"
    ElseIf v = CVErr(xlErrName) Then
        ForgeErrorText = "#NAME?"
    ElseIf v = CVErr(xlErrNum) Then
        ForgeErrorText = "#NUM!"
    ElseIf v = CVErr(xlErrNull) Then
        ForgeErrorText = "#NULL!"
    Else
        ForgeErrorText = "#ERROR"
    End If
End Function

Private Function ForgeTwo(ByVal n As Long) As String
    ForgeTwo = Right$("0" & CStr(n), 2)
End Function

Private Function ForgeNumberText(ByVal d As Double) As String
    Dim s As String
    If d = Int(d) And Abs(d) < 1E+15 Then
        ForgeNumberText = Format$(d, "0")
        Exit Function
    End If
    s = Trim$(Str$(d))
    If Left$(s, 1) = "." Then s = "0" & s
    If Left$(s, 2) = "-." Then s = "-0" & Mid$(s, 2)
    ForgeNumberText = s
End Function

Public Function ForgeText(ByVal v As Variant) As String
    Dim d As Date
    If IsError(v) Then
        ForgeText = ForgeErrorText(v)
        Exit Function
    End If
    Select Case VarType(v)
        Case vbEmpty, vbNull
            ForgeText = ""
        Case vbString
            ForgeText = v
        Case vbBoolean
            If v Then ForgeText = "TRUE" Else ForgeText = "FALSE"
        Case vbDate
            d = v
            ForgeText = CStr(Year(d)) & "-" & ForgeTwo(Month(d)) & "-" & ForgeTwo(Day(d))
            If d <> Int(d) Then
                ForgeText = ForgeText & " " & ForgeTwo(Hour(d)) & ":" & ForgeTwo(Minute(d)) & ":" & ForgeTwo(Second(d))
            End If
        Case vbInteger, vbLong, vbByte
            ForgeText = CStr(v)
        Case vbSingle, vbDouble, vbCurrency, vbDecimal
            ForgeText = ForgeNumberText(CDbl(v))
        Case Else
            ForgeText = CStr(v)
    End Select
End Function

' ---- S2: TRIM (also removes non-breaking spaces, tabs and line breaks) ----

Public Function ForgeTrim(ByVal v As Variant) As String
    Dim s As String
    Dim a As Long
    Dim b As Long
    s = ForgeText(v)
    a = 1
    b = Len(s)
    Do While a <= b
        If Not ForgeIsSpaceChar(AscW(Mid$(s, a, 1))) Then Exit Do
        a = a + 1
    Loop
    Do While b >= a
        If Not ForgeIsSpaceChar(AscW(Mid$(s, b, 1))) Then Exit Do
        b = b - 1
    Loop
    If b >= a Then ForgeTrim = Mid$(s, a, b - a + 1) Else ForgeTrim = ""
End Function

Public Function ForgeLeft(ByVal v As Variant, ByVal n As Double) As String
    If n < 0 Then n = 0
    ForgeLeft = Left$(ForgeText(v), CLng(Int(n)))
End Function

Public Function ForgeRight(ByVal v As Variant, ByVal n As Double) As String
    If n < 0 Then n = 0
    ForgeRight = Right$(ForgeText(v), CLng(Int(n)))
End Function

' ---- S7: = between a value and text compares canonical text ----

Public Function ForgeEq(ByVal a As Variant, ByVal b As Variant) As Boolean
    If VarType(a) = vbString Or VarType(b) = vbString Or IsEmpty(a) Or IsEmpty(b) Then
        ForgeEq = (StrComp(ForgeText(a), ForgeText(b), vbBinaryCompare) = 0)
    ElseIf IsError(a) Or IsError(b) Then
        ForgeEq = (ForgeText(a) = ForgeText(b))
    Else
        ForgeEq = (a = b)
    End If
End Function

Public Function ForgeCompare(ByVal a As Variant, ByVal b As Variant) As Long
    ' S26 (D94): <, >, <= and >= on two workbook values. Numbers (text numbers too) as numbers,
    ' dates as dates, anything else as text, binary (case counts), the same on every PC.
    Dim x As Double, y As Double
    If ForgeIsNumber(a) And ForgeIsNumber(b) Then
        x = ForgeNum(a): y = ForgeNum(b)
    ElseIf ForgeIsDate(a) And ForgeIsDate(b) Then
        x = CDbl(CDate(a)): y = CDbl(CDate(b))
    Else
        ForgeCompare = StrComp(ForgeText(a), ForgeText(b), vbBinaryCompare)
        Exit Function
    End If
    If x < y Then
        ForgeCompare = -1
    ElseIf x > y Then
        ForgeCompare = 1
    End If
End Function

' ---- VCL 0.2 value functions: S5 and S12 to S16 ----

Public Function ForgeIsError(ByVal v As Variant) As Boolean
    ForgeIsError = IsError(v)
End Function

Public Function ForgeSame(ByVal a As Variant, ByVal b As Variant) As Boolean
    ' Binary compare of the lower-case texts: vbTextCompare would follow the PC's locale.
    ForgeSame = (StrComp(LCase$(ForgeTrim(a)), LCase$(ForgeTrim(b)), vbBinaryCompare) = 0)
End Function

Public Function ForgeCleanText(ByVal v As Variant) As String
    Dim s As String
    Dim ch As String
    Dim code As Long
    Dim i As Long
    Dim pending As Boolean
    Dim out As String
    s = ForgeText(v)
    For i = 1 To Len(s)
        ch = Mid$(s, i, 1)
        code = AscW(ch)
        If ForgeIsSpaceChar(code) Then
            pending = True
        ElseIf code >= 32 Or code < 0 Then
            ' AscW is below 0 for characters above &H7FFF, which are kept
            If pending And Len(out) > 0 Then out = out & " "
            pending = False
            out = out & ch
        End If
    Next i
    ForgeCleanText = out
End Function

Private Function ForgeAllDigits(ByVal s As String, ByVal fewest As Long, ByVal most As Long) As Boolean
    Dim i As Long
    Dim ch As String
    If Len(s) < fewest Or Len(s) > most Then Exit Function
    For i = 1 To Len(s)
        ch = Mid$(s, i, 1)
        If ch < "0" Or ch > "9" Then Exit Function
    Next i
    ForgeAllDigits = True
End Function

Public Function ForgeParseDate(ByVal v As Variant, ByVal fmt As String) As Variant
    ' Never CDate or DateValue: those read the text by the PC's regional settings.
    Dim sep As String
    Dim parts As Variant
    Dim names As Variant
    Dim i As Long
    Dim dd As String
    Dim mm As String
    Dim yyyy As String
    Dim result As Date
    ForgeParseDate = Empty
    If IsError(v) Then Exit Function
    If VarType(v) = vbDate Then
        ForgeParseDate = DateSerial(Year(v), Month(v), Day(v))
        Exit Function
    End If
    If VarType(v) <> vbString Then Exit Function
    If Left$(fmt, 4) = "yyyy" Then sep = Mid$(fmt, 5, 1) Else sep = Mid$(fmt, 3, 1)
    parts = Split(ForgeTrim(v), sep)
    names = Split(fmt, sep)
    If UBound(parts) <> 2 Or UBound(names) <> 2 Then Exit Function
    For i = 0 To 2
        If names(i) = "dd" Then
            dd = parts(i)
        ElseIf names(i) = "mm" Then
            mm = parts(i)
        ElseIf names(i) = "yyyy" Then
            yyyy = parts(i)
        End If
    Next i
    If Not ForgeAllDigits(dd, 1, 2) Then Exit Function
    If Not ForgeAllDigits(mm, 1, 2) Then Exit Function
    If Not ForgeAllDigits(yyyy, 4, 4) Then Exit Function
    If CLng(yyyy) < 1900 Then Exit Function
    If CLng(mm) < 1 Or CLng(mm) > 12 Or CLng(dd) < 1 Then Exit Function
    ' DateSerial rolls 31/02 over into March, so the day must come back unchanged
    result = DateSerial(CLng(yyyy), CLng(mm), CLng(dd))
    If Day(result) <> CLng(dd) Then Exit Function
    ForgeParseDate = result
End Function

Public Function ForgeIif(ByVal cond As Boolean, ByVal a As Variant, ByVal b As Variant) As Variant
    ' Both values were worked out by the caller already, as with VBA's IIf.
    If cond Then ForgeIif = a Else ForgeIif = b
End Function

Public Function ForgeMod(ByVal a As Double, ByVal b As Double) As Double
    ' Excel's MOD: the sign of b, decimals kept. VBA's Mod rounds first. b = 0 raises error 11.
    ForgeMod = a - b * Int(a / b)
End Function

' ---- S27, S28 (VCL 0.7): Excel's own ROUND and ROUNDUP, and MIN and MAX of two numbers ----

Public Function ForgeRound(ByVal x As Double, ByVal digits As Long) As Double
    ' Excel's worksheet ROUND, half away from zero on the 15-digit decimal. VBA's Round is banker's rounding.
    ForgeRound = Application.WorksheetFunction.Round(x, digits)
End Function

Public Function ForgeRoundUp(ByVal x As Double, ByVal digits As Long) As Double
    ' Excel's worksheet ROUNDUP: away from zero to digits places; -3 gives the next thousand.
    ForgeRoundUp = Application.WorksheetFunction.RoundUp(x, digits)
End Function

Public Function ForgeMin(ByVal a As Double, ByVal b As Double) As Double
    If a <= b Then ForgeMin = a Else ForgeMin = b
End Function

Public Function ForgeMax(ByVal a As Double, ByVal b As Double) As Double
    If a >= b Then ForgeMax = a Else ForgeMax = b
End Function

' ---- S9: COL matches headers ignoring case, extra spaces and line breaks ----

Public Function ForgeHeaderKey(ByVal v As Variant) As String
    Dim s As String
    s = ForgeText(v)
    s = Replace(s, ChrW(160), " ")
    s = Replace(s, vbTab, " ")
    s = Replace(s, vbCr, " ")
    s = Replace(s, vbLf, " ")
    Do While InStr(s, "  ") > 0
        s = Replace(s, "  ", " ")
    Loop
    ForgeHeaderKey = LCase$(Trim$(s))
End Function

Public Function ForgeCol(ByVal ws As Worksheet, ByVal header As Variant) As Long
    Dim c As Long
    Dim lastCol As Long
    Dim want As String
    If ws Is Nothing Then Exit Function
    want = ForgeHeaderKey(header)
    lastCol = ws.Cells(1, ws.Columns.Count).End(xlToLeft).Column
    For c = 1 To lastCol
        If ForgeHeaderKey(ws.Cells(1, c).Value) = want Then
            ForgeCol = c
            Exit Function
        End If
    Next c
End Function

' ---- S11: last row / last column like End(xlUp) ----

Public Function ForgeLastRow(ByVal ws As Worksheet, ByVal col As Long) As Long
    ' End(xlUp) skips rows a FILTER hid (D42), so the rows below it, up to the end of the used range,
    ' are checked too: the answer is the same whether rows are hidden or not.
    Dim last As Long
    Dim r As Long
    last = ws.Cells(ws.Rows.Count, col).End(xlUp).Row
    For r = ws.UsedRange.Row + ws.UsedRange.Rows.Count - 1 To last + 1 Step -1
        If Not IsEmpty(ws.Cells(r, col).Value) Then
            ForgeLastRow = r
            Exit Function
        End If
    Next r
    ForgeLastRow = last
End Function

Public Function ForgeLastCol(ByVal ws As Worksheet, ByVal rowNo As Long) As Long
    ForgeLastCol = ws.Cells(rowNo, ws.Columns.Count).End(xlToLeft).Column
End Function

' ---- ranges ----

Public Function ForgeUsedRange(ByVal ws As Worksheet) As Range
    Set ForgeUsedRange = ws.Range(ws.Cells(1, 1), ws.Cells(ws.UsedRange.Row + ws.UsedRange.Rows.Count - 1, _
        ws.UsedRange.Column + ws.UsedRange.Columns.Count - 1))
End Function

Public Function ForgeRowRange(ByVal ws As Worksheet, ByVal rowNo As Long, ByVal c1 As Long, ByVal c2 As Long) As Range
    Set ForgeRowRange = ws.Range(ws.Cells(rowNo, c1), ws.Cells(rowNo, c2))
End Function

' ---- S17: SET_VALUE, WRITE_ROW and COPY_ROW store text as exactly that text ----

Public Function ForgeNeedsTextGuard(ByVal s As String) As Boolean
    ' True when Excel could turn the text into a number, date, TRUE/FALSE, error or formula.
    Dim i As Long
    Dim code As Long
    Dim t As String
    If Len(s) = 0 Then Exit Function
    For i = 1 To Len(s)
        code = AscW(Mid$(s, i, 1))
        If (code >= 48 And code <= 57) Or code > 127 Or code < 0 Then
            ForgeNeedsTextGuard = True
            Exit Function
        End If
    Next i
    If InStr(1, "=+-@'#", Left$(s, 1), vbBinaryCompare) > 0 Then
        ForgeNeedsTextGuard = True
        Exit Function
    End If
    t = UCase$(ForgeTrim(s))
    ForgeNeedsTextGuard = (t = "TRUE" Or t = "FALSE")
End Function

Public Sub ForgeMergeCheck(ByVal rng As Range)
    ' D113: a value goes only to a merged range's top-left cell. Excel would refuse it elsewhere in the merged
    ' range, or keep it where nobody sees it, so the run stops first. MergeCells is False when no cell is merged.
    Dim c As Range
    Dim m As Variant
    m = rng.MergeCells
    If Not IsNull(m) Then
        If Not m Then Exit Sub
    End If
    For Each c In rng.Cells
        If c.MergeCells Then
            If c.Address <> c.MergeArea.Cells(1, 1).Address Then Err.Raise 1004, "ForgeMergeCheck", _
                c.Address(False, False) & " is inside the merged range " & c.MergeArea.Address(False, False) & _
                ": write its top-left cell"
        End If
    Next c
End Sub

Public Sub ForgeNoMerges(ByVal ws As Worksheet, ByVal opName As String)
    ' D113: INSERT_ROW, DELETE_ROW, SORT, DEDUPE and FILTER would cut a merged block: refused on a sheet that has one.
    Dim m As Variant
    m = ws.UsedRange.MergeCells
    If IsNull(m) Then m = True
    If m Then Err.Raise 1004, "ForgeNoMerges", opName & " on " & ws.Name & ", which has merged cells"
End Sub

Public Sub ForgeMerge(ByVal rng As Range)
    ' MERGE (D113): the same block again changes nothing; an overlap with another merged range, or a value outside
    ' the top-left cell (Excel would drop it), stops the run before anything changes.
    Dim c As Range
    Dim m As Variant
    If rng.Cells.CountLarge < 2 Then Err.Raise 1004, "ForgeMerge", "MERGE needs two or more cells"
    m = rng.MergeCells
    If Not IsNull(m) Then
        If m Then
            If rng.MergeArea.Address = rng.Address Then Exit Sub
        End If
    End If
    If IsNull(m) Then m = True
    If m Then Err.Raise 1004, "ForgeMerge", "MERGE " & rng.Address(False, False) & " overlaps a merged range"
    For Each c In rng.Cells
        If c.Address <> rng.Cells(1, 1).Address Then
            If Not IsEmpty(c.Value) Then Err.Raise 1004, "ForgeMerge", _
                "MERGE " & rng.Address(False, False) & ": " & c.Address(False, False) & " holds a value"
        End If
    Next c
    rng.Merge
End Sub

Public Sub ForgeSetValue(ByVal target As Range, ByVal v As Variant)
    ' The ' prefix is hidden by Excel: the cell holds the text unchanged.
    ForgeMergeCheck target
    If VarType(v) = vbString Then
        If ForgeNeedsTextGuard(v) Then
            target.Value = "'" & v
            Exit Sub
        End If
    End If
    target.Value = v
End Sub

Public Sub ForgeWriteRow(ByVal ws As Worksheet, ByVal rowNo As Long, ByVal firstCol As Long, ByVal values As Variant)
    Dim i As Long
    ForgeMergeCheck ws.Range(ws.Cells(rowNo, firstCol), ws.Cells(rowNo, firstCol + UBound(values) - LBound(values)))
    For i = LBound(values) To UBound(values)
        ForgeSetValue ws.Cells(rowNo, firstCol + i - LBound(values)), values(i)
    Next i
End Sub

Public Sub ForgeCopyRow(ByVal src As Worksheet, ByVal srcRow As Long, ByVal dst As Worksheet, ByVal dstRow As Long, ByVal nCols As Long)
    Dim c As Long
    If nCols >= 1 Then ForgeMergeCheck dst.Range(dst.Cells(dstRow, 1), dst.Cells(dstRow, nCols))
    For c = 1 To nCols
        ForgeSetValue dst.Cells(dstRow, c), src.Cells(srcRow, c).Value
    Next c
End Sub

Public Sub ForgeNoFill(ByVal rng As Range)
    rng.Interior.Pattern = xlNone
End Sub

Public Sub ForgeSort(ByVal rng As Range, ByVal keyCol As Long, ByVal ascending As Boolean, ByVal hasHeader As Boolean)
    Dim minRows As Long
    ForgeNoMerges rng.Worksheet, "SORT"
    If hasHeader Then minRows = 3 Else minRows = 2
    If rng.Rows.Count < minRows Then Exit Sub
    ' Every option is given (D51): Range.Sort reuses the sheet's last Orientation, OrderCustom and
    ' MatchCase when they are left out, so a sheet once sorted left to right would sort columns.
    Dim ord As Long
    If ascending Then ord = xlAscending Else ord = xlDescending
    rng.Sort Key1:=rng.Worksheet.Cells(rng.Row, keyCol), Order1:=ord, Header:=IIf(hasHeader, xlYes, xlNo), _
        OrderCustom:=1, MatchCase:=False, Orientation:=xlTopToBottom, DataOption1:=xlSortNormal
End Sub

Public Sub ForgeWriteArray(ByVal arr As Variant, ByVal topLeft As Range)
    ' S17 also for WRITE_ARRAY (D36): text Excel would convert gets the hidden ' prefix, in a copy.
    Dim out As Variant
    Dim r As Long
    Dim c As Long
    out = arr
    ForgeMergeCheck topLeft.Resize(UBound(out, 1) - LBound(out, 1) + 1, UBound(out, 2) - LBound(out, 2) + 1)
    For r = LBound(out, 1) To UBound(out, 1)
        For c = LBound(out, 2) To UBound(out, 2)
            If VarType(out(r, c)) = vbString Then
                If ForgeNeedsTextGuard(out(r, c)) Then out(r, c) = "'" & out(r, c)
            End If
        Next c
    Next r
    topLeft.Resize(UBound(out, 1) - LBound(out, 1) + 1, UBound(out, 2) - LBound(out, 2) + 1).Value = out
End Sub

Public Function ForgeReadArray(ByVal rng As Range) As Variant
    ' READ_ARRAY (D36): always a 2-D array from 1, even for one cell, whose .Value is not an array.
    Dim one(1 To 1, 1 To 1) As Variant
    If rng.Cells.CountLarge = 1 Then
        one(1, 1) = rng.Value
        ForgeReadArray = one
    Else
        ForgeReadArray = rng.Value
    End If
End Function

Public Sub ForgeSetFormula(ByVal rng As Range, ByVal f As String, ByVal r1c1 As Boolean)
    ' SET_FORMULA (D43): Excel's own English form, .Formula or .FormulaR1C1 and never .FormulaLocal,
    ' so the same text means the same formula on every PC. The validator checked f against its list.
    ' A cell formatted as Text (@) would keep the formula as text: refused before anything is written.
    Dim c As Range
    For Each c In rng.Cells
        If c.NumberFormat = "@" Then Err.Raise 1004, "ForgeSetFormula", _
            "SET_FORMULA: " & c.Address(False, False) & " is formatted as Text, so Excel would keep the formula as text"
    Next c
    ForgeMergeCheck rng
    If r1c1 Then
        rng.FormulaR1C1 = f
    Else
        rng.Formula = f
    End If
End Sub

Public Sub ForgeFilter(ByVal rng As Range, ByVal col As Long, ByVal crit As Variant)
    ' FILTER (D42): below the range's first row (its header), a row stays visible when its cell in sheet
    ' column col is SAME as crit, and is hidden otherwise. Never AutoFilter, whose criteria read numbers
    ' and dates through the PC's settings and treat * and ? as wildcards; it never deletes a row.
    Dim ws As Worksheet
    Dim r As Long
    Set ws = rng.Worksheet
    ForgeNoMerges ws, "FILTER"
    For r = rng.Row + 1 To rng.Row + rng.Rows.Count - 1
        ws.Rows(r).Hidden = Not ForgeSame(ws.Cells(r, col).Value, crit)
    Next r
End Sub

Public Sub ForgeInsertRow(ByVal ws As Worksheet, ByVal rowNo As Long)
    ' INSERT_ROW (D36): a blank row with no fill and no number format, whatever the row above holds.
    ForgeNoMerges ws, "INSERT_ROW"
    ws.Rows(rowNo).Insert
    ws.Rows(rowNo).ClearFormats
    ws.Rows(rowNo).Hidden = False   ' never hidden like a filtered row next to it (D42)
End Sub

Public Function ForgeFind(ByVal rng As Range, ByVal x As Variant, ByVal whole As Boolean) As Range
    ' FIND (S22): the first cell, row by row, that is SAME as x (whole) or whose text holds TRIM(x),
    ' case ignored (part); Nothing when none does. It loops itself: Range.Find keeps LookIn, LookAt
    ' and MatchCase from the last search, even one made by hand in Excel.
    Dim cell As Range
    Dim want As String
    want = LCase$(ForgeTrim(x))
    If Not whole And Len(want) = 0 Then Exit Function
    For Each cell In rng.Cells
        If whole Then
            If ForgeSame(cell.Value, x) Then
                Set ForgeFind = cell
                Exit Function
            End If
        ElseIf InStr(1, LCase$(ForgeText(cell.Value)), want, vbBinaryCompare) > 0 Then
            Set ForgeFind = cell
            Exit Function
        End If
    Next cell
End Function

Public Function ForgeFileName(ByVal path As Variant) As String
    ' FILE_NAME (S20): the text after the last backslash; all of it when there is none.
    Dim s As String
    s = ForgeText(path)
    ForgeFileName = Mid$(s, InStrRev(s, "\") + 1)
End Function

' ---- S10: dictionaries with canonical-text keys, case ignored ----

Public Function ForgeNewDict() As Object
    Dim d As Object
    Set d = CreateObject("Scripting.Dictionary")
    d.CompareMode = vbTextCompare
    Set ForgeNewDict = d
End Function

Public Sub ForgeDictAdd(ByVal d As Object, ByVal key As Variant, ByVal value As Variant, ByVal mode As String)
    Dim k As String
    k = ForgeText(key)
    Select Case mode
        Case "overwrite"
            d(k) = value
        Case "keep"
            If Not d.Exists(k) Then d.Add k, value
        Case "sum"
            If d.Exists(k) Then
                d(k) = d(k) + ForgeNum(value)
            Else
                d.Add k, ForgeNum(value)
            End If
        Case "count"
            If d.Exists(k) Then
                d(k) = d(k) + 1
            Else
                d.Add k, 1
            End If
    End Select
End Sub

Public Function ForgeDictGet(ByVal d As Object, ByVal key As Variant) As Variant
    Dim k As String
    k = ForgeText(key)
    If d.Exists(k) Then ForgeDictGet = d(k) Else ForgeDictGet = Empty
End Function

Public Function ForgeDictExists(ByVal d As Object, ByVal key As Variant) As Boolean
    ForgeDictExists = d.Exists(ForgeText(key))
End Function

' ---- S21: DEDUPE keys (VEP 0.4 Phase 2, D38) ----

Public Function ForgeRowKey(ByVal values As Variant) As Variant
    ' The key of a row: each key value as a dictionary key (S10), its length first so the columns
    ' stay apart. Null when a key cell is empty or an error: such a row is never a duplicate.
    Dim i As Long
    Dim k As String
    Dim out As String
    For i = LBound(values) To UBound(values)
        If ForgeIsEmpty(values(i)) Or ForgeIsError(values(i)) Then
            ForgeRowKey = Null
            Exit Function
        End If
        k = LCase$(ForgeText(values(i)))   ' compared exactly below: vbTextCompare follows the PC's locale (D48)
        out = out & Len(k) & ":" & k
    Next i
    ForgeRowKey = out
End Function

Public Function ForgeSameRowKey(ByVal a As Variant, ByVal b As Variant) As Boolean
    Dim ka As Variant
    Dim kb As Variant
    ka = ForgeRowKey(a)
    kb = ForgeRowKey(b)
    If IsNull(ka) Or IsNull(kb) Then Exit Function
    ForgeSameRowKey = (StrComp(ka, kb, vbBinaryCompare) = 0)
End Function

Public Function ForgeDedupe(ByVal rng As Range, ByVal cols As Variant, ByVal hasHeader As Boolean) As Long
    ' DEDUPE: keeps the first row of each key; each later row with that key is deleted as a whole
    ' sheet row, bottom up, so the rows below move up. cols are sheet column numbers, as SORT key= is.
    ' It gives the number of rows it deleted (DEDUPE into=, VCL 0.5, D55).
    Dim seen As Object
    Dim doomed() As Boolean
    Dim parts() As Variant
    Dim key As Variant
    Dim first As Long
    Dim r As Long
    Dim i As Long
    ForgeNoMerges rng.Worksheet, "DEDUPE"
    Set seen = ForgeNewDict()
    seen.CompareMode = vbBinaryCompare   ' the keys are already lower case (ForgeRowKey, D48)
    If hasHeader Then first = 2 Else first = 1
    If rng.Rows.Count < first Then Exit Function
    ReDim doomed(first To rng.Rows.Count)
    ReDim parts(LBound(cols) To UBound(cols))
    For r = first To rng.Rows.Count
        For i = LBound(cols) To UBound(cols)
            parts(i) = rng.Worksheet.Cells(rng.Row + r - 1, cols(i)).Value
        Next i
        key = ForgeRowKey(parts)
        If Not IsNull(key) Then
            If seen.Exists(key) Then doomed(r) = True Else seen.Add key, True
        End If
    Next r
    For r = rng.Rows.Count To first Step -1
        If doomed(r) Then
            rng.Worksheet.Rows(rng.Row + r - 1).Delete
            ForgeDedupe = ForgeDedupe + 1
        End If
    Next r
End Function

' ---- VCL 0.4: the sheets of a workbook (S23, VEP 0.4 Phase 4, D40) ----

Public Function ForgeSheetNameOk(ByVal v As Variant) As Boolean
    ' S23: 1 to 31 characters, no spaces at the ends, none of \ / ? * [ ] :, no apostrophe first or
    ' last, no character below 32, and not History (Excel keeps that name for itself).
    Dim s As String
    Dim i As Long
    s = ForgeText(v)
    If Len(s) < 1 Or Len(s) > 31 Then Exit Function
    If ForgeTrim(s) <> s Then Exit Function
    If Left$(s, 1) = "'" Or Right$(s, 1) = "'" Then Exit Function
    If LCase$(s) = "history" Then Exit Function
    For i = 1 To Len(s)
        If InStr(1, "\/?*[]:", Mid$(s, i, 1), vbBinaryCompare) > 0 Then Exit Function
        If (AscW(Mid$(s, i, 1)) And &HFFFF&) < 32 Then Exit Function   ' AscW is below 0 above &H7FFF
    Next i
    ForgeSheetNameOk = True
End Function

Public Function ForgeSheetExists(ByVal book As Workbook, ByVal name As Variant) As Boolean
    ' SHEET_EXISTS: a sheet of that name, case ignored as Excel does. A loop, so no error handling.
    Dim sh As Object
    Dim s As String
    s = LCase$(ForgeText(name))
    For Each sh In book.Sheets
        If LCase$(sh.Name) = s Then
            ForgeSheetExists = True
            Exit Function
        End If
    Next sh
End Function

Public Function ForgeAddSheet(ByVal book As Workbook, ByVal name As Variant, ByVal after As Object) As Worksheet
    ' ADD_SHEET: a new empty sheet with this name, after the given sheet or else after the last one.
    ' A bad name, or one already used, stops the run before anything is added: never a replacement.
    Dim s As String
    Dim ws As Worksheet
    s = ForgeText(name)
    If Not ForgeSheetNameOk(s) Then Err.Raise 1004, "ForgeAddSheet", "ADD_SHEET: '" & s & "' is not a valid sheet name (S23)"
    If ForgeSheetExists(book, s) Then Err.Raise 1004, "ForgeAddSheet", "ADD_SHEET: a sheet named '" & s & "' already exists"
    If after Is Nothing Then
        Set after = book.Sheets(book.Sheets.Count)
    ElseIf Not after.Parent Is book Then
        Err.Raise 1004, "ForgeAddSheet", "ADD_SHEET: after= must be a sheet of the same workbook"
    End If
    Set ws = book.Worksheets.Add(After:=after)
    ws.Name = s
    Set ForgeAddSheet = ws
End Function

Public Function ForgeCopySheet(ByVal src As Worksheet, ByVal name As Variant, ByVal after As Object) As Worksheet
    ' COPY_SHEET: a copy of src in its own workbook, with this name, after the given sheet or else after
    ' the last one. A bad name, or one already used, stops the run before anything is copied.
    Dim book As Workbook
    Dim s As String
    Set book = src.Parent
    s = ForgeText(name)
    If Not ForgeSheetNameOk(s) Then Err.Raise 1004, "ForgeCopySheet", "COPY_SHEET: '" & s & "' is not a valid sheet name (S23)"
    If ForgeSheetExists(book, s) Then Err.Raise 1004, "ForgeCopySheet", "COPY_SHEET: a sheet named '" & s & "' already exists"
    If after Is Nothing Then
        Set after = book.Sheets(book.Sheets.Count)
    ElseIf Not after.Parent Is book Then
        ' Copy After:= a sheet of another workbook puts the copy there, and the rename below would then
        ' rename a sheet that was already here: refused before anything is copied (D48)
        Err.Raise 1004, "ForgeCopySheet", "COPY_SHEET: after= must be a sheet of the copied sheet's own workbook"
    End If
    src.Copy After:=after
    Set ForgeCopySheet = book.Sheets(after.Index + 1)
    ForgeCopySheet.Name = s
End Function

' ---- VCL 0.3: S18 SAFE_NAME, S19 PATH_JOIN, FOLDER_EXISTS and the file ops (E11) ----
' One attempt, then a status: the file ops never raise, overwrite, delete or retry.

Private Function ForgeFso() As Object
    ' Late-bound, so no References are needed. Made once per Excel session.
    If gForgeFso Is Nothing Then Set gForgeFso = CreateObject("Scripting.FileSystemObject")
    Set ForgeFso = gForgeFso
End Function

Private Function ForgeNoTrailingSlash(ByVal s As String) As String
    Do While Right$(s, 1) = "\"
        s = Left$(s, Len(s) - 1)
    Loop
    ForgeNoTrailingSlash = s
End Function

Private Function ForgeHasWildcard(ByVal s As String) As Boolean
    ' FSO reads * and ? as patterns, so a path with one is never used.
    ForgeHasWildcard = (InStr(1, s, "*", vbBinaryCompare) > 0 Or InStr(1, s, "?", vbBinaryCompare) > 0)
End Function

Private Function ForgeSamePath(ByVal a As String, ByVal b As String) As Boolean
    ' Paths compare ignoring case, as on Windows.
    ForgeSamePath = (StrComp(LCase$(a), LCase$(b), vbBinaryCompare) = 0)
End Function

Public Function ForgeSafeName(ByVal v As Variant) As String
    Dim s As String
    Dim stem As String
    Dim i As Long
    s = ForgeCleanText(v)
    If Len(s) = 0 Or Len(s) > FORGE_MAX_NAME Then Exit Function
    For i = 1 To Len(s)
        If InStr(1, FORGE_NAME_FORBIDDEN, Mid$(s, i, 1), vbBinaryCompare) > 0 Then Exit Function
    Next i
    ' A trailing dot also covers "." and "..".
    If Right$(s, 1) = "." Then Exit Function
    ' Device names are reserved with any extension and any case: con.txt is CON.
    stem = s
    i = InStr(1, stem, ".", vbBinaryCompare)
    If i > 0 Then stem = Left$(stem, i - 1)
    stem = UCase$(RTrim$(stem))
    If stem = "CON" Or stem = "PRN" Or stem = "AUX" Or stem = "NUL" Then Exit Function
    If Len(stem) = 4 And (Left$(stem, 3) = "COM" Or Left$(stem, 3) = "LPT") Then
        If AscW(Right$(stem, 1)) >= 49 And AscW(Right$(stem, 1)) <= 57 Then Exit Function
    End If
    ForgeSafeName = s
End Function

Public Function ForgePathJoin(ByVal root As Variant, ByVal names As Variant) As String
    ' names is Array(part, ...). An empty or unsafe part gives "", so it never becomes a path.
    Dim s As String
    Dim part As String
    Dim i As Long
    s = ForgeNoTrailingSlash(ForgeText(root))
    If Len(s) = 0 Or UBound(names) < LBound(names) Then Exit Function
    For i = LBound(names) To UBound(names)
        part = ForgeText(names(i))
        If Len(part) = 0 Then Exit Function
        If StrComp(ForgeSafeName(part), part, vbBinaryCompare) <> 0 Then Exit Function
        s = s & "\" & part
    Next i
    ForgePathJoin = s
End Function

Public Function ForgeFolderExists(ByVal path As String) As Boolean
    ' TRUE only for a folder written in full, as in the interpreter's mock. A relative path, or one
    ' Windows would rewrite (a trailing \, a /), depends on the PC, so it gives FALSE.
    On Error GoTo FailedOp
    If Len(path) = 0 Then Exit Function
    If Not ForgeSamePath(ForgeFso().GetAbsolutePathName(path), path) Then Exit Function
    ForgeFolderExists = ForgeFso().FolderExists(path)
    Exit Function
FailedOp:
    ForgeLog "ForgeFolderExists", Err.Number, Err.Description & ": " & path, 0
End Function

Private Function ForgeBelowRoot(ByVal root As String, ByVal path As String) As Boolean
    ' The run-time root check (docs/vep-0.3-file-ops.md, item 3): root is written in full, and
    ' path starts with root and \, as written and as Windows reads it. PATH_JOIN's safe names
    ' keep every generated path below its root; this catches a path built any other way.
    Dim r As String
    r = ForgeNoTrailingSlash(root)
    If Len(r) = 0 Then Exit Function
    If Not ForgeSamePath(ForgeNoTrailingSlash(ForgeFso().GetAbsolutePathName(root)), r) Then Exit Function
    If Not ForgeSamePath(Left$(path, Len(r) + 1), r & "\") Then Exit Function
    ForgeBelowRoot = ForgeSamePath(Left$(ForgeFso().GetAbsolutePathName(path), Len(r) + 1), r & "\")
End Function

Public Function ForgeMakeFolder(ByVal root As String, ByVal path As String) As String
    ' MAKE_FOLDER: path and every missing folder between it and root, never root itself. Every
    ' level is checked before any folder is made, so a blocked path changes nothing.
    Dim fso As Object
    Dim r As String
    Dim parts As Variant
    Dim cur As String
    Dim blocked As Boolean
    Dim i As Long
    On Error GoTo FailedOp
    Set fso = ForgeFso()
    r = ForgeNoTrailingSlash(root)
    If Len(path) = 0 Or Len(r) = 0 Or ForgeHasWildcard(path) Then
        ForgeMakeFolder = "Bad name"
    ElseIf Len(path) > FORGE_MAX_FOLDER_PATH Then
        ForgeMakeFolder = "Too long"
    ElseIf fso.FolderExists(path) Then
        ForgeMakeFolder = "Exists"
    ElseIf fso.FileExists(path) Then
        ForgeMakeFolder = "Blocked by file"
    ElseIf Not ForgeBelowRoot(root, path) Then
        ForgeMakeFolder = "Bad name"
    ElseIf Not fso.FolderExists(r) Then
        ForgeMakeFolder = "No folder"
    Else
        parts = Split(Mid$(path, Len(r) + 2), "\")
        cur = r
        For i = LBound(parts) To UBound(parts)
            cur = cur & "\" & parts(i)
            If fso.FileExists(cur) Then blocked = True
        Next i
        If blocked Then
            ForgeMakeFolder = "Blocked by file"
        Else
            cur = r
            For i = LBound(parts) To UBound(parts)
                cur = cur & "\" & parts(i)
                If Not fso.FolderExists(cur) Then fso.CreateFolder cur
            Next i
            ForgeMakeFolder = "Created"
        End If
    End If
    Exit Function
FailedOp:
    ForgeLog "ForgeMakeFolder", Err.Number, Err.Description & ": " & path, 0
    ForgeMakeFolder = "Failed"
End Function

Public Function ForgeNameMatches(ByVal name As String, ByVal pattern As String) As Boolean
    ' S24: * is any run of characters (also none), ? is exactly one, every other character is itself,
    ' case ignored, against the whole name. Not VBA's Like, which reads [ ] and # as well, and not Dir,
    ' which also matches Windows short names.
    Dim n As String
    Dim p As String
    Dim i As Long
    Dim j As Long
    Dim star As Long
    Dim mark As Long
    n = LCase$(name)
    p = LCase$(pattern)
    i = 1
    j = 1
    Do While i <= Len(n)
        If Mid$(p, j, 1) = "*" Then
            star = j
            mark = i
            j = j + 1
        ElseIf j <= Len(p) And (Mid$(p, j, 1) = "?" Or Mid$(p, j, 1) = Mid$(n, i, 1)) Then
            i = i + 1
            j = j + 1
        ElseIf star > 0 Then
            j = star + 1
            mark = mark + 1
            i = mark
        Else
            Exit Function
        End If
    Loop
    Do While Mid$(p, j, 1) = "*"
        j = j + 1
    Loop
    ForgeNameMatches = (j > Len(p))
End Function

Private Sub ForgeAddInOrder(ByVal names As Collection, ByVal name As String)
    ' S24 order: by LCase, then as written, both compared by character code, so it is the same on every PC.
    Dim k As Long
    Dim c As Long
    For k = 1 To names.Count
        c = StrComp(LCase$(name), LCase$(names(k)), vbBinaryCompare)
        If c = 0 Then c = StrComp(name, names(k), vbBinaryCompare)
        If c < 0 Then
            names.Add name, Before:=k
            Exit Sub
        End If
    Next k
    names.Add name
End Sub

Public Function ForgeMatchNames(ByVal names As Variant, ByVal pattern As String) As Collection
    ' S24 on a list of names: the ones that match, in S24 order.
    Dim i As Long
    Set ForgeMatchNames = New Collection
    For i = LBound(names) To UBound(names)
        If ForgeNameMatches(names(i), pattern) Then ForgeAddInOrder ForgeMatchNames, names(i)
    Next i
End Function

Public Function ForgeListFiles(ByVal root As String, ByVal folder As String, ByVal pattern As String) As Collection
    ' LIST_FILES (D44): the names of the files directly in folder that match pattern (S24), in S24 order.
    ' A bad, missing or too long folder gives an empty list: listing never raises and changes nothing.
    Dim f As Object
    Set ForgeListFiles = New Collection
    On Error GoTo FailedOp
    If Len(folder) = 0 Or Len(folder) > FORGE_MAX_FOLDER_PATH Or ForgeHasWildcard(folder) Then Exit Function
    If Not ForgeSamePath(folder, ForgeNoTrailingSlash(root)) Then
        If Not ForgeBelowRoot(root, folder) Then Exit Function
    End If
    If Not ForgeFolderExists(folder) Then Exit Function
    For Each f In ForgeFso().GetFolder(folder).Files
        ' Hidden and system files are left out (D51): Excel's ~$ owner file of an open workbook, Thumbs.db.
        If (f.Attributes And 6) = 0 Then
            If ForgeNameMatches(f.Name, pattern) Then ForgeAddInOrder ForgeListFiles, f.Name
        End If
    Next f
    Exit Function
FailedOp:
    ForgeLog "ForgeListFiles", Err.Number, Err.Description & ": " & folder, 0
    Set ForgeListFiles = New Collection
End Function

Public Function ForgeIsTextOk(ByVal v As Variant) As Boolean
    ' S25: printable ASCII (32 to 126), tabs and line breaks, at most 32,767 characters. Any other
    ' character reads or writes differently with each PC's code page.
    Dim s As String
    Dim i As Long
    Dim code As Long
    s = ForgeText(v)
    If Len(s) > FORGE_MAX_TEXT Then Exit Function
    For i = 1 To Len(s)
        code = AscW(Mid$(s, i, 1))
        If (code < 32 Or code > 126) And code <> 9 And code <> 10 And code <> 13 Then Exit Function
    Next i
    ForgeIsTextOk = True
End Function

Public Function ForgeFileText(ByVal raw As Variant) As Variant
    ' S25: what READ_TEXT gives for a file's contents: one final line break (CR LF, or LF) dropped;
    ' Null when it isn't text.
    Dim s As String
    s = ForgeText(raw)
    If Not ForgeIsTextOk(s) Then
        ForgeFileText = Null
    ElseIf Right$(s, 2) = vbCrLf Then
        ForgeFileText = Left$(s, Len(s) - 2)
    ElseIf Right$(s, 1) = vbLf Then
        ForgeFileText = Left$(s, Len(s) - 1)
    Else
        ForgeFileText = s
    End If
End Function

Private Function ForgeIsAsciiPath(ByVal path As String) As Boolean
    ' READ_TEXT and WRITE_TEXT (D48): VBA's Open reads a path through the PC's code page, so a path
    ' with any character outside printable ASCII is a Bad name, the same on every PC.
    Dim i As Long
    Dim code As Long
    For i = 1 To Len(path)
        code = AscW(Mid$(path, i, 1)) And &HFFFF&
        If code < 32 Or code > 126 Then Exit Function
    Next i
    ForgeIsAsciiPath = True
End Function

Private Function ForgeReadRaw(ByVal path As String) As String
    ' A file's bytes, read only and shared with any other reader. An error (70 when another program
    ' holds the file) goes on to the caller, which turns it into a status; the file is closed first.
    Dim f As Long
    Dim raw As String
    Dim errNo As Long
    Dim errText As String
    On Error GoTo FailedRead
    f = FreeFile
    Open path For Binary Access Read Shared As #f
    raw = Space$(LOF(f))
    Get #f, , raw
    Close #f
    ForgeReadRaw = raw
    Exit Function
FailedRead:
    errNo = Err.Number
    errText = Err.Description
    Close #f
    Err.Raise errNo, "ForgeReadRaw", errText
End Function

Public Function ForgeReadText(ByVal root As String, ByVal path As String, ByRef text As String) As String
    ' READ_TEXT (D45): one read, never a change. text gets the file's text (S25), or "" unless the
    ' status is Read: a missing, locked or binary file is a status, never an error.
    Dim fso As Object
    Dim got As Variant
    Dim reading As Boolean
    text = ""
    On Error GoTo FailedOp
    Set fso = ForgeFso()
    If Len(path) = 0 Or ForgeHasWildcard(path) Or Not ForgeIsAsciiPath(path) Then
        ForgeReadText = "Bad name"
    ElseIf Len(path) > FORGE_MAX_FILE_PATH Then
        ForgeReadText = "Too long"
    ElseIf Not ForgeBelowRoot(root, path) Then
        ForgeReadText = "Bad name"
    ElseIf Not fso.FileExists(path) Then
        ForgeReadText = "Missing"
    ElseIf fso.GetFile(path).Size > FORGE_MAX_TEXT Then
        ForgeReadText = "Too big"
    Else
        reading = True
        got = ForgeFileText(ForgeReadRaw(path))
        reading = False
        If IsNull(got) Then
            ForgeReadText = "Not text"
        Else
            text = got
            ForgeReadText = "Read"
        End If
    End If
    Exit Function
FailedOp:
    ' Error 70 (permission denied) while reading: another program holds the file.
    If reading And Err.Number = 70 Then
        ForgeReadText = "Locked"
    Else
        ForgeLog "ForgeReadText", Err.Number, Err.Description & ": " & path, 0
        ForgeReadText = "Failed"
    End If
End Function

Public Function ForgeWriteText(ByVal root As String, ByVal path As String, ByVal text As String) As String
    ' WRITE_TEXT (D45): a new file holding exactly text, with no line break added; never over anything.
    Dim fso As Object
    Dim ts As Object
    Dim slash As Long
    Dim stage As Long   ' 1 while reading the file that is there, 2 while writing the new one
    On Error GoTo FailedOp
    Set fso = ForgeFso()
    slash = InStrRev(path, "\")
    If Len(path) = 0 Or ForgeHasWildcard(path) Or Not ForgeIsAsciiPath(path) Then
        ForgeWriteText = "Bad name"
    ElseIf Len(path) > FORGE_MAX_FILE_PATH Then
        ForgeWriteText = "Too long"
    ElseIf Not ForgeBelowRoot(root, path) Then
        ForgeWriteText = "Bad name"
    ElseIf Not ForgeIsTextOk(text) Then
        ForgeWriteText = "Not text"
    ElseIf slash = 0 Then
        ForgeWriteText = "No folder"
    ElseIf Not fso.FolderExists(Left$(path, slash - 1)) Then
        ForgeWriteText = "No folder"
    ElseIf fso.FolderExists(path) Then
        ForgeWriteText = "Conflict"
    ElseIf fso.FileExists(path) Then
        If fso.GetFile(path).Size <> Len(text) Then
            ForgeWriteText = "Conflict"
        Else
            stage = 1
            If ForgeReadRaw(path) = text Then ForgeWriteText = "Already there" Else ForgeWriteText = "Conflict"
            stage = 0
        End If
    Else
        ' overwrite is False: a file that appears at path meanwhile raises an error, never replaced
        stage = 2
        Set ts = fso.CreateTextFile(path, False, False)
        ts.Write text
        ts.Close
        stage = 0
        If fso.GetFile(path).Size = Len(text) Then ForgeWriteText = "Written" Else ForgeWriteText = "Check write"
    End If
    Exit Function
FailedOp:
    ' Error 70 (permission denied) while reading what is there: another program holds that file.
    If stage = 1 And Err.Number = 70 Then
        ForgeWriteText = "Locked"
    Else
        ForgeLog "ForgeWriteText", Err.Number, Err.Description & ": " & path, 0
        ForgeWriteText = "Failed"
    End If
End Function

Public Function ForgeCopyFile(ByVal srcRoot As String, ByVal src As String, ByVal dstRoot As String, ByVal dst As String) As String
    ' COPY_FILE: one copy, never over anything at dst; src always stays, and a short copy is kept.
    Dim fso As Object
    Dim slash As Long
    Dim copying As Boolean
    On Error GoTo FailedOp
    Set fso = ForgeFso()
    slash = InStrRev(dst, "\")
    If Len(src) = 0 Or Len(dst) = 0 Or ForgeHasWildcard(src & dst) Then
        ForgeCopyFile = "Bad name"
    ElseIf Len(src) > FORGE_MAX_FILE_PATH Or Len(dst) > FORGE_MAX_FILE_PATH Then
        ForgeCopyFile = "Too long"
    ElseIf Not ForgeBelowRoot(srcRoot, src) Or Not ForgeBelowRoot(dstRoot, dst) Then
        ForgeCopyFile = "Bad name"
    ElseIf Not fso.FileExists(src) Then
        ForgeCopyFile = "Missing"
    ElseIf slash = 0 Then
        ForgeCopyFile = "No folder"
    ElseIf Not fso.FolderExists(Left$(dst, slash - 1)) Then
        ForgeCopyFile = "No folder"
    ElseIf fso.FileExists(dst) Then
        If fso.GetFile(dst).Size = fso.GetFile(src).Size Then ForgeCopyFile = "Already there" Else ForgeCopyFile = "Conflict"
    ElseIf fso.FolderExists(dst) Then
        ForgeCopyFile = "Conflict"
    Else
        ' overwrite is False: a file that appears at dst meanwhile raises an error, never replaced
        copying = True
        fso.CopyFile src, dst, False
        copying = False
        If fso.GetFile(dst).Size = fso.GetFile(src).Size Then ForgeCopyFile = "Copied" Else ForgeCopyFile = "Check copy"
    End If
    Exit Function
FailedOp:
    ' Error 70 (permission denied) during the copy: another program has src open.
    If copying And Err.Number = 70 Then
        ForgeCopyFile = "Locked"
    Else
        ForgeLog "ForgeCopyFile", Err.Number, Err.Description & ": " & src & " -> " & dst, 0
        ForgeCopyFile = "Failed"
    End If
End Function
```

## Appendix G: the brief, the plans and the language designs

CLAUDE.md (the brief Claude Code reads first), the plans, then every VEP, newest first.

### `CLAUDE.md`

#### VBA Forge: project brief for Claude Code

Read this first in every session. It is the standing brief; `docs/VBA_Forge_Project_Roadmap.docx`
has the full plan and `docs/vcl-mvp-plan.md` the current build sequence.

##### What this is

**ATHENA was called KRONOS until 14 Dec 2026 (D179).** Published releases, GitHub links and git history keep the old name.

VBA Forge is a VBA-only code generator for Excel automation at KGC Engineering Projects
(pressure-vessel fabrication paper trail: BOM, weld log, NDE, NCR, calibration and similar
registers). An AI writes task specs in VCL (VBA Command Language): Claude, in the claude.ai
Orchestrator and, through Claude Code, in the ATHENA desktop app (item 5, D68, D147). VBA Forge turns each spec into VBA and
proves the macro works with tests. Only the request-to-VCL step may go online; the toolchain and
the VBA stay offline (D69). From March 2027 our own model, trained on our data (D25,
D70; since D102 either trained from zero or a small open model tuned on it, whichever scores better), will write VCL specs from plain English, and the VBA for them with its context and memory in VCL (D90,
`docs/ai-vba-plan.md`): its VBA is used only when it passes the recipe's own TESTs, else the compiler's (D31). Until then, the goal is the ATHENA app and a verified dataset of tasks
and their proven specs, each with its VBA.

##### Working policy

- **I don't test, debug or verify anything.** You verify everything automatically (unit tests,
  the `vclc` pipeline, CI) and keep going without waiting for me.
- **One PR per item.** When a PR's CI is green, merge it yourself with a merge commit, then start
  the next item.
- If something needs my decision, pick the more conservative option, record it in
  `DECISIONS.md`, and carry on.
- Never weaken a test, a check or a threshold to get to green.
- Running the generated VBA in Excel is optional, happens only when I choose, and never blocks
  work.

##### Working with me

- Call me Boss. I'm learning, so explain in plain words and keep it brief.
- Do one thing at a time and keep changes small.
- When I must do something by hand (for example update the Orchestrator Project on claude.ai),
  give exact clicks and what I should see afterwards.
- Ask only when truly necessary. Otherwise state your assumption and continue.
- When I ask for "baby steps": one action per reply, written as "🍼 Next action" plus
  "Expected:", then wait for my result.
- When Boss wants ATHENA offline, in whatever words, build the offline copy as
  `docs/athena-offline.md` says and give its download link first (D86).

##### Hard constraints until March 2027

- My work PC is locked down: no Excel Trust Center changes, and no local installs except
  ATHENA.exe and the Claude Code CLI, once IT approves them (D69, D147). All development runs in the cloud
  (Claude Code on the web, GitHub Codespaces, GitHub Actions).
- Excel 2016 only. No XLOOKUP, FILTER(), LET(), LAMBDA, dynamic arrays or any other
  Microsoft 365 feature, in VBA or in formulas.
- The repo is public: synthetic data only. Never put real KGC files, names, figures or customer
  data in the repo, its tests, specs or corpus, or in Claude's prompts. Excel workbooks are
  git-ignored on purpose.
- ATHENA may receive real work requests (the company and IT approved Claude, D147), never
  files. Its runs stay in its own data folder outside the repo; at first only practice requests
  with invented data. Personal Claude accounts turn off "Help improve Claude" in Claude's
  privacy settings (D147). Later ATHENA moves to the company's storage drive, where real data may live
  (D69, D70). ATHENA Offline may also be given a real workbook to make a changed copy of it (D87,
  Boss, 16 Nov 2026): that happens in the browser on his PC, the original is never changed, the file
  never goes into the repo or into this Claude Code session, and what he copies from it into an AI
  chat is his choice. Permitted KGC samples (D101, Boss, 19 Nov 2026) may be read in a Claude Code session to learn
  the shape of the registers; nothing from them goes into the repo, its tests, specs, corpus or docs, and recipes
  modelled on them use invented values. **D105, D106 (Boss, 20 Nov 2026):** the KGC samples themselves are published
  in `samples/kgc/` (11 files, listed with their SHA-256 in its README), the one exception to the synthetic-only rule;
  no other real file joins them without Boss's word, and specs, TESTs, FIXTUREs, the corpus and unit tests still use
  invented look-alikes only (`tests/test_samples.py`).
  From March 2027 the company storage is the new PC's 300 GB, reserved for ATHENA (D91,
  `docs/athena-storage-plan.md`): real data only under `ATHENA\work` (and what is trained on it), models trained
  on real data never leave that PC, and ATHENA never deletes real records.
- Synthetic fixtures only: every TEST uses a named FIXTURE file. `fixture=target` is banned
  until March 2027, and nothing we generate ever touches real workbooks, except the copy ATHENA
  Offline makes of a workbook Boss uploads (D87); no TEST ever uses one.
- No model training or local-model work until the new PC arrives in March 2027 (writing the `train/` code is allowed, D124;
  no model is downloaded or run). One exception, **D149** (Boss, 7 Dec 2026): the CV reader may run the open Tesseract
  OCR model on Boss's home PC; nothing is trained. Real CVs, their text, drafts and scores stay outside the repo, and no
  CV or its text goes into an AI chat; the scores reach Claude only as totals (`docs/cv-reader-plan.md`). **D150**
  (Boss, 7 Dec 2026) widens it: all of a worker's documents, a second open OCR engine, and later BlueForce's own server.
- **Original model and context data (D25, standing rule; its weights rule lifted by D102).** Since D102 (Boss,
  19 Nov 2026) the model may start from a small open-weight model (Apache 2.0 or MIT licence, at most about 7 billion
  parameters, tuned with LoRA, run offline on the new PC), built beside our own model trained from zero (at most about
  350 million parameters); the held-out benchmark chooses. Still banned: scraped or downloaded code, datasets or
  prompts as training data, and retrieval over outside sources. Everything it
  learns from or reads is in-house: made by this repo's tools, by me, by Claude through our
  pipeline, or by Claude Code through ATHENA (D70, D147), and verified by our toolchain. General tools (Python,
  PyTorch) are allowed, and Claude stays the design and build tool (Orchestrator, Claude Code). For delegated work Elena
  writes code, tests and docs, runs the five checks and commits on her own branch. Claude reviews the diff,
  rechecks real-data counts and merges locally (D162). **D147 (Boss, 6 Dec 2026): ATHENA always uses Claude Code at runtime**:
  no Codex adapter or fallback, and Codex's helper role (D83: advice, VCL practice, code through `codex_changes/`)
  has ended; `AGENTS.md` is now a short note sending any AI to this file.
  Compiler first, own model second (D31). Since D90 (Boss, 17 Nov 2026) the model may also write the VBA from a
  proven VCL recipe, its context and memory in VCL; that VBA is used only when it passes the recipe's TESTs in the
  VBA simulator, and the compiler's VBA is the fallback (`docs/ai-vba-plan.md`).

##### Sources of truth

- `vcl/spec.md`: VCL 0.7, the language reference (D116).
- `vcl/orchestrator_prompt.txt`: the prompt that writes specs, pasted into the claude.ai
  Orchestrator and sent to Claude Code by the ATHENA app (D68, D147). It contains the same reference text as
  spec.md (a unit test keeps them identical), so the two always change together.
- `vcl/grammar.lark`: the formal syntax. `vcl/semantics.py`: the reference meaning of the value
  functions, with conformance cases in `tests/conformance_cases.py` and the generated tables in
  `docs/vcl-semantics.md`.
- `DECISIONS.md`: every language decision and every decision you made on your own.
- Any VCL change means: update spec.md (with its changelog) and the prompt together, the grammar,
  `compiler/parser.py` and `compiler/validator.py`, the type checker, the interpreter, the
  compiler and ForgeLib as needed, the conformance cases and `docs/vcl-semantics.md`, their
  tests and `DECISIONS.md`; re-run every check; rebuild `dist/forge_module.bas`; and tell me so I
  can update the Orchestrator Project.
- `docs/VBA_Forge_Project_Roadmap.docx`: phases, gates and design decisions. Its phase list is the
  plan of 14 Oct 2026; the current order of work is "Next" below and `docs/vcl-mvp-plan.md` (D73).
- `docs/athena-app.md`: the ATHENA desktop app (item 5, D68 to D71).
- `docs/ai-vba-plan.md`: our model writes the VBA from a proven recipe, and the VBA simulator proves it (item 7, D90).
- `docs/kgc-documents-plan.md`: ATHENA fills KGC's own Excel and Word documents (WPS, estimation, enquiry register;
  D105), the plan another session implements; Phase 0, publishing the samples in `samples/kgc/`, is done (D106).
- `docs/engineering-knowledge-plan.md`: ATHENA gets welding and engineering knowledge: glossary, KGC's confirmed formulas,
  code tables from Boss's own workbook (D133).
- `docs/known-gaps.md`: what the dry run of ATHENA Offline version 6 on the real samples found, to fix later (D125).
- `docs/athena-storage-plan.md`: the new PC's 300 GB, ATHENA's home from March 2027: the layout, budgets, rules
  and monthly report (item 8, D91; the reference files follow it, D92).
- `docs/cv-reader-plan.md`: the CV reader for BlueForce's Digitize CV step (D149).

##### Repo layout

```
CLAUDE.md            this brief
AGENTS.md            retired (D147): a short note sending any AI to CLAUDE.md (it was Codex's front page, D83)
DECISIONS.md         language decisions and Claude's own decisions
README.md            overview, progress log, dataset count
requirements.txt     pinned dependencies (lark, with its hash)
vcl/                 spec.md, orchestrator_prompt.txt, grammar.lark, semantics.py, examples/
specs/               one .vcl file per task (task_01.vcl, ...)
compiler/            vclc.py (the toolchain), validator.py + parser.py, vcl_parse.py (grammar),
                     errcodes.py + gen_error_codes.py (stable message codes, D60), vcl_goal.py (GOAL lines),
                     vcl_fmt.py (`vclc fmt`, the canonical text, D62),
                     vcl_types.py (types), vcl_interp.py (reference interpreter),
                     vcl_codegen.py (VBA compiler), vcl_fixtures.py (the one fixture
                     generator), vba_lint.py, vcl_mutate.py, gen_semantics_doc.py, gen_context.py,
                     vcl_formula.py (the SET_FORMULA check),
                     athena_engine.py + athena_ai.py (the ATHENA engine and `vclc ask`, D72),
                     athena_web.py (the bridge ATHENA Offline's page calls under Pyodide, D86),
                     athena_book.py (an uploaded workbook: describe, run a proven recipe on it, write the copy, D87),
                     athena_recipes.py (recipes read from .vcl/.txt/.md/.docx files, D89), athena_wizard.py (the browser
                     wizard: ATHENA.exe's Run with copy and paste for the AI, D89), athena_words.py (EXAMPLE, TIPS, NEVER),
                     vba_sim.py (the VBA simulator: runs generated VBA without Excel, D90, D98), vba_check.py (the
                     compiled VBA of every TEST in the simulator against the interpreter, D99),
                     vcl_datagen.py (`vclc datagen`: repairs and contrast examples from the pairs, D103),
                     athena_finder.py (the recipe finder: data/library.json, search and adapt, D129),
                     vcl_bench.py (`vclc bench`: the benchmark on data/eval, V T M H, D136)
vba/                 ForgeLib.bas, the VBA runtime every generated procedure calls
dist/                vclc build output; only forge_module.bas, forge_selftest.bas and
                     forge_pilot.bas are committed (builds/<NAME>.bas: one module per BUILD)
templates/           one .bas template per op pattern (later)
harness/             Excel batch runner (deferred: PR #4)
batches/             generated batch modules (later)
data/                verified/ (the proven request and spec pairs, D64), repair/, eval/ (held out), results/,
                     library.json (the finder's library, built from verified/ and docs/demo, D129),
                     templates/ (invented look-alike KGC documents, D108), domain/glossary.md (welding and engineering words, D134)
library/             approved .bas, .cls, .frm files
tests/               unit tests for the Python tools
docs/                roadmap, plans, design documents, kgc-athena-context.md (AI context)
logs/
.github/workflows/   CI
app/                 the ATHENA window: athena_controller.py (the wizard's state, D75), athena_app.py (the window, D76),
                     athena_dialogs.py (Settings, Recipe, History, Help, D77)
packaging/           athena.spec: the PyInstaller spec for ATHENA.exe (D79); the build is
                     .github/workflows/build-exe.yml, its tools are in requirements-build.txt;
                     check-release-exe.yml tests an exe that is already published (D84);
                     ATHENA Offline (D86): build_offline.py builds its zip from offline/ (the launcher and the
                     three servers, licences/), offline_pins.json (the downloads, by SHA-256) and web/; its CI is
                     build-offline.yml, its test tools are in offline_test/
                     build_component.py builds athena\, ATHENA's private runtime for BlueForce, and
                     check_component.py runs it with this PC's Python and Tesseract hidden (KB-1, D180)
web/                 ATHENA Offline's page: index.html, styles.css, app.js, worker.js (Pyodide), logo.svg (D86)
reader/              the CV reader (D149, D150): cv_text.py (PDF, photo, Word to masked text, page kinds and checked facts;
                     Tesseract), cv_fields.py (text to BlueForce's CV form with a confidence per field, checked across the
                     worker's documents), cv_read.py (the command line: read, split into halves, score),
                     ocr_rapid.py (the optional second engine, RapidOCR, D151), cv_service.py (the reader as a service
                     on 127.0.0.1 for BlueForce, D153, `docs/cv-reader-service.md`; its Excel and Word copies are
                     compiler/athena_fill.py, D156); ready_check.py (what a worker still lacks before "Mark work-ready",
                     its rules in data/domain/ready_rules.json, D185);
                     its dependencies are in requirements-reader.txt and, optional, requirements-reader-ocr2.txt
train/               code only, no model loaded or downloaded (D124): prompts.py, make_dataset.py (the chat dataset from data/verified
                     and `vclc datagen`, into the git-ignored dist/train), grammar_gbnf.py + vcl.gbnf (VCL's grammar for llama.cpp, D127),
                     gbnf_check.py, qlora_train.py and export_model.py (the tuning run and the 4-bit export, never run, D128)
(model/ arrives in March 2027; the prepared datasets, the checkpoints and the weights stay
 on the new PC's 300 GB, in ATHENA\train and ATHENA\models: weights never go into the repo, D91)
```

##### Rules for code in this repo

**Python**
- Python 3.11, standard library first. Add a dependency only when needed and pin it, with its
  hash, in `requirements.txt` (today: `lark==1.3.1`).
- Every script runs from the repo root: `python compiler/<script>.py ...`.
- Checkers exit 0 when everything passes and 1 when they find problems, printing one line per
  problem.
- Every message a check gives is written `coded("text", "V012")`. For a new message write
  `coded("text")` and run `python compiler/gen_error_codes.py`: it gives the code and updates
  `compiler/error_codes.json` and `docs/error-codes.md`. Never reuse or change a code.

**Specs**
- Specs are written in canonical form: `python compiler/vclc.py fmt --check specs/*.vcl` (a unit
  test checks it). To tidy a new one, `fmt --write` it.
- Specs are inputs, not code to fix. Never edit a spec just to make a check pass; report the
  problem to me instead (an edit I ask for, like the task_06 rewrite, is fine).
- Before every commit that touches `specs/`, `vcl/`, `compiler/`, `vba/` or `tests/`, run:
  ```
  python -m unittest discover tests
  python compiler/validator.py specs/*.vcl
  python compiler/vclc.py all specs/*.vcl -o dist
  python compiler/gen_semantics_doc.py --check
  python compiler/gen_context.py --check
  ```
  and commit `dist/forge_module.bas`, `dist/forge_selftest.bas` and `dist/forge_pilot.bas` if they
  changed. CI runs the same and fails if any of them is stale.

**VBA (anything that will run in Excel)**
- `Option Explicit`, Excel 2016 compatible, late-bound `Scripting.Dictionary` (no References).
- Standard error handler that writes to ForgeLog and restores ScreenUpdating and Calculation.
- No Select or Activate. Never delete source rows because data is missing or pending.
- No Kill, RmDir, Shell, registry access, HTTP, API Declare, or SaveAs over an existing file.
- Every loop has a clear bound: before March, Ctrl+Break is the only watchdog.
- Every VCL meaning goes through a ForgeLib helper; `vba_lint.py` must report 0 problems.

##### How a spec is verified (no Excel needed)

`python compiler/vclc.py all specs/*.vcl -o dist`:
1. **check**: the validator (spec.md rules, the grammar, the type checker)
2. **test**: every TEST runs in the reference interpreter on fixture data from
   `vcl_fixtures.py`, with the meanings in `vcl/semantics.py`
3. **build**: the compiler writes `forge_module.bas` (ForgeLib plus one procedure per spec),
   `forge_fixtures.bas` (one builder per fixture file), `procedures/` and `expected/` (RESULT,
   ERROR_COUNT and the final workbook state of every TEST), then lints the VBA

`python compiler/vclc.py mutate specs/*.vcl --snapshot` scores how many deliberate bugs each
spec's tests catch.

The Excel batch runner (`harness/ForgeTest.bas`, PR #4) is deferred; nothing depends on it.

##### Workflow for every change

1. Make one small change.
2. Verify it: the checks above, for what you touched.
3. Read your own diff.
4. Commit with a clear message that says what changed and why.
5. Push and open a pull request. When CI is green, merge it yourself with a merge commit, then
   start the next item.

##### Status and next steps

Phase 0, Foundation (Oct 14 to 31, 2026). Gate 0: all specs validate, type-check, pass their
TESTs in the reference interpreter and compile to lint-clean VBA, in CI. **Gate 0 is met.** The
roadmap .docx's later phases are the plan of 14 Oct 2026; the order of work is the list below
(D73).

Done: 12 specs (11 in VCL 0.2, task_12 in 0.3), VCL 0.6 in spec.md and the Orchestrator prompt (D63), the parser and validator, and the
MVP toolchain (grammar, type checker, interpreter, compiler, ForgeLib, linter, mutation scorer,
`vclc`), with one fixture generator. Fixtures from the mutation evidence (revision 5:
`stale=<n>`, `+boundary`, `+dupes`, `reldates`, rule 19). Every SKIP_IF has blank key rows
(D22). FORMAT fill names work (D23). task_11 HighlightRejectedWelds is
Boss's weld-log spec, unchanged (D24). task_12 RouteJobPacks is the router MVP spec, VCL 0.3 (D32).
Two review passes after item 2 are done (D47 and D48, PRs #45 and #46; D51, a parallel
session's PR #48 folded in by #51): Orchestrator dry runs and ForgeLib reviews; the prompt now
says what the toolchain does, and Boss pastes the final prompt once.
Snapshot mutation score 95.4% (418 of 438); 19 of the 20 survivors are
equivalents, and 1 (task_11 `LOOP_COLS from=1`) needs a fixture change, reported to Boss. The repo is KGC-ATHENA (named KGC-KRONOS on 17 Oct 2026; KRONOS was renamed ATHENA on 14 Dec 2026, D179, and on GitHub the repo keeps the old name). PR #4 (Excel pilot) is open with the `deferred`
label.

Known: task_04 is bigger than a TASK should be: 48 OP lines (the validator warns above 40) and 107
lines of VBA (rule 9: about 60); accepted for now, revisit in March.

The checks pass on Windows too (D146, 6 Dec 2026: Boss's PC, Python 3.11 from python.org). On Windows, `vclc all` writes
`dist/*.bas` with Windows line endings: Git sees the same content, and `git restore dist` clears `git status`.
The checks run in PowerShell and cmd as well as Git Bash: `vclc` and the validator expand `specs/*.vcl` themselves.

ATHENA Offline's Python server (`serve.py`) answers in HTTP/1.1 and keeps a connection open (D148, 6 Dec 2026): with HTTP/1.0
each of the page's files took a new connection, and on Windows a burst of them now and then failed, so Python could not start after
Cancel (4 of 300 in a Windows stress run; none with keep-alive). A test checks that every server answers 100 requests on one connection.

**ATHENA always uses Claude Code (D147, Boss, 6 Dec 2026; the company and IT approved Claude).** `ClaudeAI` in
`compiler/athena_ai.py` replaced `CodexAI`: `claude -p --output-format stream-json --verbose --tools ""
--no-session-persistence --safe-mode --strict-mcp-config --disable-slash-commands --permission-prompts none`, the prompt
on stdin, `claude auth status` before the first call, a stop at the first `api_retry` with no HTTP status (no
connection), `taskkill /T` by PID on Windows (never by name: the Claude desktop app has its own claude.exe). Checked
against the real Claude Code 2.1.337 on Boss's PC (signed in: a ping answered OK; signed out and offline: the plain
messages at once); the Windows CI job is `claude-check`, and a release needs it. Settings saved with Codex move over by
themselves (the privacy tick is asked again). The guide (`docs/athena-app-guide.md`) has the install and sign-in steps.

Known gaps of ATHENA Offline version 6 on the real samples (21 Nov 2026, D125, `docs/known-gaps.md`): a recipe that writes over a
formula gives no warning; the look-alike WPS form doesn't match the real forms' rows; a Word marker inside a table cell is
accepted by the check and refused by the fill; a Word recipe counts tables by position. Recorded, not fixed: Boss will say go.
Engineering knowledge (D132, now planned: D133, 25 Nov 2026, `docs/engineering-knowledge-plan.md`): a glossary, KGC's own formulas from
the samples confirmed by Boss with a worked example each, and code-book values only from his own workbook. ATHENA knows no engineering by
itself; it works out formulas it is given. E1, the glossary, is done (D134: `data/domain/glossary.md`, 84 terms,
read by the recipe finder). E2, the rule sheet (`docs/engineering-rules.md`,
18 rules from the samples' formulas with worked examples, D135), waits for Boss's "confirmed"; E3, the welding recipes, starts then.
The benchmark (step 7) is done (D136: `vclc bench`; Claude's baseline: 10 of 15 held-out macros right after 3
tries, 9 on the first, 4 right with strong tests). The document corpus batch is stored (D140: 22 of 25, 5 of them held out, so the benchmark has 20 items; 2 retired as
language gaps, 1 too close to a held-out item). Claude's score on the 5 new held-out items (D141): 0 of 5 right on the first try,
3 of 5 after 3 tries, 2 of 5 right and strong. Batch 9's prompt lessons are in hard rule 25 (D142; Boss pastes the prompt).
ATHENA Offline version 8, a refresh with today's toolchain, prompt and library (D143), is published as the
release `kronos-offline-v8` (main `3037f4d`, SHA-256 `d5578d88…`, D144). **For Boss: download version 8, then paste the
prompt.** **ATHENA Offline version 9 is being built, part by part: History (D145), the meaning check (D176) and the practice-run check (D177) are done;
next the corpus suggestion and Help.** The corpus takes
Word and two-workbook recipes (D137), and two small VCL 0.7 additions it needed are in (D138: a TEST passes a
template sheet in quotes, `'Enq Summary'`; `REPEAT ... from=[]` removes a repeated part; Boss pastes the prompt again). The mutation scorer skips deliberate bugs
that can change nothing in a Word recipe, and the benchmark scores Word jobs (D139).

**Boss's ten steps (18 Nov 2026, D101), the current order:** 1 try ATHENA Offline v5 and 2 the IT request and prompt
paste (Boss: done); 3 and 4 the corpus to 150 and the prompt fixes (done, D93 to D97); 5 the VBA simulator (done, D98
to D100); 6 the data generator (done, D103, D104: `vclc datagen` and 405 paraphrases). **Next: KGC's own documents (D105,
`docs/kgc-documents-plan.md`, Phases 0 to 6)**: ATHENA fills the WPS forms, the estimation workbook, the enquiry register and the
Word estimation sheet and technical proposals; Phase 0 (the samples, D106) and Phase 1 (the survey, `docs/kgc-documents.md`,
D107), Phase 2 (the look-alike templates, `data/templates/`, D108) and Phase 3 (VCL 0.7: the VEP D109, template
FIXTUREs D110, ROUND/ROUNDUP/MIN/MAX D111, AI_TEXT D112, merged cells D113, two workbooks D114, DOCUMENT for Word D115,
and the switch of spec.md and the prompt D116) and Phase 4 (ATHENA Offline version 6: the design D117, the engine D118,
a copy that keeps everything D119, two workbooks D120, Word on the page D121, Review and the guide D122, published as the
release `kronos-offline-v6`, D123) are done. **Next: Phase 5** (corpus batch 9, about 20 document jobs) **and Phase 6**,
step 7, the benchmark. Then 8 ATHENA Offline version 9 (the old version 6 scope: History, the practice-run check, the
corpus suggestion, Help), 9 storage S1, 10 the VCL memory and the day-one kit. For Boss: with version 6 in hand, paste
the updated prompt (VCL 0.7; D94, D97, D116) into the Orchestrator Project.

**The model kit (Boss, 21 Nov 2026; `docs/ai-plan.md` "Stage C in detail", `train/README.md`, D124 to D128):** the plan for the open
model is written (a small coder model in 4-bit, kept to ATHENA's job by LoRA, a grammar lock and a short prompt; an optional
meaning check on a proven recipe, Claude's since D147), and its code before March is done: the chat dataset (`train/make_dataset.py`: 1,935 examples,
split by pair, held-out items guarded), VCL's grammar for the offline runner (`train/vcl.gbnf`: accepts all 154 recipes), the QLoRA
tuning script and the 4-bit export (written and tested without a model, never run; a dry run unless `--go`; the first run in March
is `--smoke`). Still to do before March: the benchmark (step 7); the meaning check is done in ATHENA.exe (D175) and in ATHENA Offline version 9 (D176),
and the in-house glossary. The gaps in `docs/known-gaps.md` (D125) wait for Boss's go.

Next, in order (`docs/vcl-mvp-plan.md` calls them items 4, 5, 5b, 6-7 and 9):
1. The Job-Pack Router MVP, `docs/vep-0.3-file-ops.md` (approved by Boss): sandbox only, COPY_FILE
   first (no MOVE), VCL 0.3. Phase 0 (blank key rows) and Phase 1 (the language surface: the VCL
   0.3 line, SAFE_NAME, PATH_JOIN, FOLDER_EXISTS, the path types, MAKE_FOLDER, COPY_FILE,
   MODIFIES files and folder FIXTUREs; D26, D27) and Phase 2 (the mock file system: the file op
   statuses, FILE_EXISTS, FILE_COUNT and UNCHANGED for files; E11, F7, D28) are done. Boss said
   "go Phase 3" on 19 Oct 2026, and Phase 3 is done: 3a (the compiler, ForgeLib's file helpers
   and the lint file-safety rules; D29, PR #25) and 3b (the sandbox builder and the sandbox
   length check; D30, PR #26). Boss said "go Phase 4" on 20 Oct 2026, and Phase 4 is done: 4a
   (`specs/task_12.vcl` RouteJobPacks; D32, PR #28) and 4b (spec.md and the Orchestrator prompt
   teach VCL 0.3: hard rule 21, Example 3, the new ROLE line; D33). Boss pastes the new prompt
   into the Orchestrator Project. Boss said "go Phase 5" on 20 Oct 2026, and Phase 5 is done:
   5a (the ForgeLib self-test, `dist/forge_selftest.bas`; D34, PR #30) and 5b (the task_12 pilot,
   `dist/forge_pilot.bas`, `vclc pilot-check` and `docs/excel-pilot.md`; D35). **The router MVP
   is complete.** Running the kit in Excel is optional, whenever Boss chooses; when he pastes
   results back, save them to a file and run `vclc pilot-check`.
2. The rest of revision 3 in the compiler and interpreter. Boss said "go item 2" on 20 Oct 2026.
   Designed in `docs/vep-0.4-rev3-rest.md` (D36): Phase 1, the interpreter catches up with what
   already compiles (no language change), then list syntax with DEDUPE, FIND, the sheet ops,
   FILTER, SET_FORMULA and text files. OPEN_BOOK, SAVE_AS and CLOSE_BOOK wait until March.
   Phase 1 is done (D37): arrays, INSERT_ROW, SELECT_CASE, LOG, MSG, RANGE, SHEET, FILE_NAME
   and FOR_EACH over SHEETS and CELLS now run in the interpreter. Phase 2 is done (D38): the
   `VCL 0.4` line, `cols=[1, 2]` and DEDUPE (S21). spec.md and the prompt move to 0.4 after
   the last language phase, so Boss updates the Orchestrator once. Phase 3 is done (D39): FIND
   and IS_NOTHING (S22). Phase 4a is done (D40): Workbook arguments, `MODIFIES $book sheets`,
   ADD_SHEET and SHEET_EXISTS (S23). Phase 4b is done (D41): COPY_SHEET with `name=`. Phase 5 is
   done (D42): FILTER hides rows by SAME, never by AutoFilter, with VISIBLE_COUNT. Phase 6 is done
   (D43): SET_FORMULA with an Excel 2016 allowlist, tested by its text with FORMULA. Phase 7a is
   done (D44): LIST_FILES and ITEMS (S24). Phase 7b is done (D45): READ_TEXT and WRITE_TEXT with
   statuses (S25), file texts in folder FIXTUREs and FILE_TEXT. The switch is done (E12, D46):
   spec.md and the Orchestrator prompt teach VCL 0.4 (hard rule 22: sheets and formulas), and
   Boss pastes the new prompt into the Orchestrator Project once. **Item 2 is complete.**
   After item 2, a review pass (D47: wording fixed where it differed from the tools, clearer TEST
   failures) and ForgeLib fixes from a VBA review (D48).
3. CALL and BUILD specs, `docs/vep-0.5-build.md` (D49). Boss said "continue building the next
   part according to your recommendations" on 21 Oct 2026. Phases: 1 the language surface and the
   validator, 2 the interpreter, 3 the compiler and mutation, 4 the review gaps (D47, D51), 5 a proven
   BUILD and the switch to VCL 0.5 (Boss updates the Orchestrator once). FORM and xlam wait.
   Phase 1 is done (E13, E14, D50): the `VCL 0.5` line, CALL `into=`, and the BUILD rules in the
   validator and type checker. Phase 2 is done (D52): the interpreter runs a 0.5 BUILD's TESTs
   through modMain.RunHeadless. Phase 3 is done (D53): `vclc build` writes `dist/builds/<NAME>.bas`,
   and mutation scores a BUILD. Phase 4a is done (D55): ROW_OF(<range>) and DEDUPE `into=`.
   Phase 4b is done (D56): a header the spec writes to row 1 counts as checked for rule 14.
   Phase 4c is done (D57): an assertion names a sheet with spaces in quotes, `'Open NCRs'!B1`.
   Phase 5 is done (D58, and D67 for two BUILD rules found after it): a proven BUILD, `vcl/examples/example4_build.vcl` (the prompt's
   Example 4; its 3 TESTs pass and catch 34 of 34 mutants), and the switch: spec.md and the
   Orchestrator prompt teach VCL 0.5 (hard rules 7, 9 and 14 changed, new hard rule 23 for BUILD
   and CALL), and Boss pastes the new prompt into the Orchestrator Project once. **Item 3 is
   complete.** FORM and xlam stay refused until after March 2027 (D49).
4. The AI plan, `docs/ai-plan.md` (D31, approved by Boss on 19 Oct 2026): the model writes VCL; since D90
   (17 Nov 2026, `docs/ai-vba-plan.md`) it may also write the VBA, proven in a VBA simulator against the recipe's TESTs. Boss said "go item 4" on 21 Oct 2026 for its Stage A, designed in
   `docs/vep-0.6-stage-a.md` (D59): Phase 1 error codes, 2 the `GOAL` line (VCL 0.6), 3 the
   formatter `vclc fmt`, 4 the switch of spec.md and the prompt to 0.6 (Boss updates the
   Orchestrator once), 5 corpus tooling and the first pairs, 6 the corpus to 150 tasks, 7 the
   data generator, 8 the benchmark. Phase 0 (the design), Phase 1 (error codes: every message
   has a stable code, `docs/error-codes.md`, D60) and Phase 2 (the toolchain reads `VCL 0.6` and the
   `GOAL` line, E15, D61; `vcl_goal.py` adds GOAL lines to a spec) and Phase 3 (`vclc fmt`: one
   canonical text for every spec, which proves it changed nothing, D62) and Phase 4 (the switch:
   spec.md and the Orchestrator prompt teach VCL 0.6, with hard rule 24 for the GOAL line, D63;
   Boss pastes the new prompt once) and Phase 5 (the corpus tooling: `vclc corpus`, `corpus-add`,
   `export`; the 12 committed specs are the pairs `c001` to `c012` in `data/verified/`; the plan
   for the rest is `docs/corpus-plan.md`; D64) are done; Phase 6, the corpus to 150 tasks in
   batches of about 20, **is complete** (batches 1 to 8, c001 to c159: 150 pairs of 150, 15 of them held out;
   `data/gaps.md` logs what VCL could not say; D65, D66, D82, D85, D93, D95, D96). Batch 5 (Boss: "Complete
   3 and 4", 18 Nov 2026) stored 15 of 20; c074 and c098 failed on FIXTURE layout and return in batch 6, c106 (a
   BUILD under the floor) too, c094 needs a formula naming a sheet with a space (a language gap) and c107 was one
   TASK for a build request; replacements follow. Preparing step 4, the first prompt fix, showed that the
   interpreter and the compiled VBA compared numbers typed as text differently: D94 gives `<`, `>`, `<=` and `>=`
   one meaning (S26, ForgeCompare) and says it in spec.md and the prompt. Batch 6 stored 17 of 22 and retired c074,
   c098 and c106 after three batches each (D95). Batch 7 and a top-up finished the 150 on 19 Nov 2026 (D96). The
   wording fixes are done too (D97: the FIXTURE `+boundary` rules, the wrong-sheet TEST, entry macros, and five
   smaller facts, in spec.md and the prompt together; Boss pastes the prompt once, with D94's line in it). Next:
   Phase 7, the data generator (Boss's step 6), is done: `vclc datagen` makes 4,432 repairs and 124 contrast examples
   from the 135 training pairs (D103), and every training pair has three checked paraphrases (D104). Next: Phase 8,
   the benchmark (step 7). No training before March 2027.
5. **The ATHENA desktop app** (Boss asked on 30 Oct 2026; `docs/athena-app.md`, D68 to D71): a
   window where a person types a request; ATHENA asks Claude Code (`claude -p`, no tools, D147; until then ChatGPT Codex, `codex exec`,
   read-only) for the VCL, then checks, tests and builds it, sends problems back for up to 2 more tries,
   lets the person edit the spec, and saves the .bas with import steps and a starter macro. Tkinter,
   one ATHENA.exe built by GitHub Actions; Boss's PC first, then the team on the company drive. Only the
   request-to-VCL step is online. Phase 0 (the design and the decisions, with D67; PR #58) is done.
   Phase 1 is done (D72): the engine (`compiler/athena_engine.py`), the fake and Codex adapters
   (`compiler/athena_ai.py`, the prompt on stdin), reply reading (codes K001 to K004), the repair loop
   (3 tries), the run folder outside the repo, the starter macro (`vcl_codegen.starter_sub`) and
   `python compiler/vclc.py ask "<request>"`. **Next: Phase 2, the window, before everything else
   (Boss, 31 Oct 2026; D74).** It is a four-step wizard (Ask, Questions, Review, Save) with the recipe
   hidden behind a setting, designed in `docs/athena-app.md` section 2, in PRs 2.0 (the design, docs
   only; done, PR #70), 2a (engine hooks and the wizard's controller; done, D75, PR #71), 2b (the window,
   the first-run checklist and `--smoke`, which CI runs under xvfb-run; done, D76), 2c (Settings, History,
   Help, the Recipe window, Test Codex, Codex errors in plain words; done, D77) and 2d (Suggest for the
   corpus, from Review or Save, into the data folder's `corpus_candidates`; done, D78); every
   window PR sends Boss screenshots (`python app/athena_app.py`, Tk needed: in the cloud container,
   Python 3.12 with `python3-tk` under `xvfb-run`). **The window is complete.** Phase 3 is done (D79):
   `packaging/athena.spec` and `.github/workflows/build-exe.yml` build ATHENA.exe on Windows and run its
   `--self-test`; `compiler/resources.py` finds the data files inside the exe; `docs/athena-app-guide.md` is
   Boss's guide with a message for IT; a manual run of the workflow with "release" ticked publishes it
   (releases `kronos-v0.4` and `kronos-v0.5` are published). Boss asked on 2 Nov 2026 whether the MVP was ready; it was built
   but never run against the real Codex or in Excel, so two more PRs went in before the pilot: 3b (D80,
   PR #76) ran ATHENA against the real Codex CLI 0.166.0, signed out, and fixed what it showed (it asks
   `codex login status` first, stops a Codex that can't reach OpenAI instead of waiting 5 minutes, stops
   the whole codex.cmd process tree on Windows, `--ephemeral`; a Windows `codex-check` job in CI); 3c (D81)
   adds the practice run: Save also writes `<name>_practice.bas`, which in a new, empty workbook builds the
   TESTs' practice data and runs the macro, and the window's Check a practice run compares Excel's answers
   with the tests (version 0.5, published, SHA-256 on its release page). The published 0.5 was checked again on 14 Nov 2026 (D84):
   the manual workflow `.github/workflows/check-release-exe.yml` downloads ATHENA.exe from a release, compares its SHA-256 and runs
   its `--self-test` on Windows; it passed. **Next: the pilot (Phase 4)**, once IT
   approves ATHENA.exe and the Claude Code CLI (D147): Boss reported the IT request done on 18 Nov 2026 (D101), and the pilot starts
   when both are installed on his PC (not yet confirmed); the team version (Phase 5) follows the pilot. Still unproven, and what the pilot is for: Claude Code's
   real reply to the Orchestrator prompt, and any macro running in real Excel. The parallel session is gone; this is the only session on the repo.
6. **ATHENA Offline** (Boss decided on 14 Nov 2026; `docs/athena-offline.md`, D86): ATHENA in the browser with nothing
   installed, so it can reach the locked-down PC while ATHENA.exe waits for IT. Boss unzips a folder and double-clicks
   Start ATHENA (Windows); a tiny local server (Node.js, Python or Windows PowerShell) shows a page in BlueForce's look
   that runs the repo's own toolchain through Pyodide 0.24.1 (the last that covers Chrome 109), through
   `compiler/athena_web.py`; the AI step will be copy and paste with an AI chat; no password page. Phase 1, the proof, is
   done: version 1 checks, tests and builds a pasted recipe offline, its answers equal normal Python's, and CI checks the
   zip, the servers (PowerShell on Windows included) and the page on today's Chromium, Chromium 109 and Firefox 115;
   it is published as the release `kronos-offline-v1` (built from main `2ed9f79` by `build-offline.yml`; its SHA-256
   is on the release page, and the downloaded zip passed every check again). Version 2, the same day, only makes the
   Python server (`serve.py`) give every connection its own thread (version 1's answers nobody while an idle
   connection is open; not seen with a real browser); the page, but for one sentence, and the PowerShell server, which
   the work PC uses, are unchanged; it is published as the release `kronos-offline-v2` (main `988b020`), the copy
   Boss was handed. Three rules came out of Phase 1 for every later phase: the page never loads anything synchronously
   while a download is under way; the tests run the page through a stand-in that answers one request at a time as
   `serve.ps1` does; and a test keeps a server's output in a file, never a pipe (a full 4 KB pipe stopped `serve.py`
   in one Windows run). Not proven until Boss tries it: Windows PowerShell 2, Windows 7 and the work PC itself (CI has
   PowerShell 5.1). **Next: Boss tries version 3 on the work PC; then Phase 2, the wizard** (the four steps with the
   copy-paste AI step and the .bas download), then Phase 3 (History, the practice-run check, the corpus suggestion,
   Help), each its own plan, PR and version. **Boss asked on 16 Nov 2026 for an upload button (D87), and it comes first,
   as version 3 on the same one screen:** he chooses a workbook, ATHENA makes a recipe's changes on a copy with the
   reference interpreter, and he downloads the copy. Real workbooks are allowed, anything from the file may go into
   the text copied to the AI, and what a copy can't keep (charts, macros that moved, formulas after row changes) is
   warned about before the download. PR 1, the engine (`compiler/athena_book.py`, openpyxl 3.1.5, the interpreter's
   per-cell origins; the TESTs of every recipe in the repo give the same workbook through an uploaded file) and
   PR 2, the page (a "Your workbook" card with the description for the AI, "Make the changes on a copy" after a PROVEN
   recipe, warnings to tick, the download; `docs/athena-offline.md` Phase 1b; the plain-language guide
   `docs/ATHENA_Offline_Guide.docx` is version 3), are done, and version 3 is published as the release `kronos-offline-v3` (main `10fbdf0`; SHA-256 `32d694d4…`), the copy Boss
   is handed. Not proven until he tries it: a real workbook of his, on the work PC, and how long his biggest sheets take (a
   sheet of 5,000 rows with a quarter deleted takes about 50 s in the browser; the time grows with the square of the rows).
   **The demo (D88, 16 Nov 2026):** `docs/demo/` holds an invented NCR register (`NCR_Register_Demo.xlsx`, 40 rows), three
   PROVEN recipes (highlight open Major NCRs, tidy, summary sheet), what ATHENA gives back, and the Word guide
   `ATHENA_Demo_NCR_Register.docx` for colleagues; the scripts that make them are beside them, and `tests/test_demo.py`
   keeps every file what they make today. Only `docs/demo/NCR_Register_Demo*.xlsx` may be committed.
   **Version 4 (D89, 16 Nov 2026): the wizard, with recipes read from files.** Boss asked that ATHENA read the .vcl, .txt,
   .md and .docx files recipes come in; it came together with the wizard (Phase 2). Part 1 (`compiler/athena_recipes.py`),
   part 2 (`compiler/athena_wizard.py`: ATHENA.exe's own `Run` with copy and paste for the AI; `athena_book.apply_many`)
   and part 3 (the page: 1 Ask, 2 Questions, 3 Review, 4 Save, "Open a recipe file", several recipes on one copy) are
   done, and version 4 is published as the release `kronos-offline-v4` (main `4c119eb`; SHA-256 `46f5f8a7…`), the copy Boss
   is handed. Not proven until he tries it: the copy and paste with his real AI chats, his own recipe files, the work PC.
   Version 5 (the same day) only makes Cancel sure: the practice example's panel shows at once, and Cancel before ATHENA's
   words arrive loads them again. It is published as the release `kronos-offline-v5` (main `62d66d4`; SHA-256 `79fdb69c…`),
   the copy Boss is handed. Boss tried it on the work PC on 18 Nov 2026: it works (D101). **Version 6 (D117 to D123, 21 Nov 2026):
   KGC's own documents.** A copy that keeps everything (only the changed cells are written into the file when no row or sheet
   moves), two workbooks ("Workbook to read from"), Word files filled from a template and a workbook, Review that says what a
   recipe fills and lists the AI's own text, and recipes for VCL 0.7. Published as the release `kronos-offline-v6` (main
   `95bf184`; SHA-256 `d4e1fa22…`), the copy Boss is handed; not proven until he tries it: his own Word files and workbooks.
   The old version 6 scope (Phase 3: History, the practice-run check, the corpus suggestion, Help) is version 9 (D143: version 8 is a refresh of the toolchain, the prompt and the library).
   **Version 7 (D129, D130, 22 Nov 2026): the recipe finder,** ATHENA's own AI until March (Boss: "Implement the AI and give
   me ATHENA"): "Find a proven recipe" shows the closest of the library's proven recipes (`data/library.json`, never
   `data/eval`) and renames its columns to the workbook's where sure, each rename ticked, then proves it again. Published
   as the release `kronos-offline-v7` (main `2ecc140`; SHA-256 `fd8bbc8d…`, D131), the copy Boss is handed; not proven until
   he tries it: his own requests and workbooks on the work PC.
7. **The AI writes the VBA, with its context in VCL** (Boss, 17 Nov 2026; `docs/ai-vba-plan.md`, D90). Phase 0, the design,
   is done. Phase 1, `compiler/vba_sim.py`, a simulator for the VBA ATHENA writes (Boss: "Complete 5", 19 Nov 2026), is
   in three parts: part 1, the language core, is done (D98: the ForgeLib self-test's 241 cases pass in it, and planted
   bugs are caught); part 2 is done (D99: every compiled TASK without folders, 130 in all, ends where the interpreter
   does on every TEST, and it found and fixed two compiler bugs in task_09: a reserved name, `cDate`, and a date
   where a number of days belongs); part 3 is done (D100: files and BUILDs too, so all 165 specs, examples and
   corpus pairs with TESTs end where the interpreter does, and `vclc sim` runs in CI). **Phase 1 is complete.**
   Next: Phase 2, the VCL memory (request, VCL, VBA pairs and a similar-recipe index); the model itself from
   March 2027.
   **D102 (Boss, 19 Nov 2026): D25's ban on pre-trained weights is lifted.** In March two candidates are built and the
   held-out benchmark chooses: our own model from zero (at most about 350 million parameters) and a small open-weight
   coder model (Apache 2.0 or MIT, at most about 7 billion) tuned with LoRA on our data, offline on the new PC.
8. **The new PC's 300 GB, ATHENA's home from March 2027** (Boss, 17 Nov 2026; `docs/athena-storage-plan.md`, D91): company
   storage, real data allowed, only Boss for now, reserved and filled as ATHENA grows, with a monthly report for his
   manager. The plan (S0) is done, and every reference file follows it (D92). Before March: S1
   `vclc drive init/report/check`, S2 ATHENA saving into `work` (with ATHENA Offline Phase 3), S3 the simulator and
   memory writing to the drive, S4 the day-one kit; from March, S5 to S8. Needed from Boss in March: the drive
   letter, the graphics card, IT's answers and backup.
   S1 (D170) adds `vclc drive init|check|report ROOT` with private aggregate reports and exclusive file creation.
   S2 (D171) uses ATHENA_DRIVE for desktop work and optional localhost-only Offline run and workbook archives.
   S3 (D172) saves vclc sim and vclc memory snapshots under sim/ and memory/ using --drive ROOT, ATHENA_DRIVE or build/ in that order.
   S4 (D173) prepares local storage with ATHENA-Drive-Setup.bat and two verified releases (docs/athena-drive-guide.md).

9. **The CV reader** (Boss, 7 Dec 2026; `docs/cv-reader-plan.md`, D149): `python reader/cv_read.py read ...` turns CVs
   into drafts of BlueForce's CV form on Boss's home PC, offline; `score` measures them against known answers. D150
   phases 1 to 3 are done (7 Dec 2026): checked answers from Server Test's Digitize page and fixed halves, the reader
   checking the CV against the worker's ID documents, and BlueForce's own flags on Digitize; RapidOCR reads beside
   Tesseract and fills what it missed, never as sure (D151: tune half 70 of 109 right, held 71 of 110, wrong and sure
   unchanged); phase 4 is done too (D152: the master-list checker, `data/verified/c185`, and the trade and BlueForce
   words in the glossary); phase 5 is done (D153: `reader/cv_service.py` reads a worker's files over HTTP on
   127.0.0.1 and keeps checked answers; Server Test's Digitize page reads through it on Boss's PC; the hand-over note
   for BlueForce's developer is `docs/cv-reader-service.md`). Since 8 Dec 2026 the rules read more (D155: jobs inside an
   experience section, schooling, certificates in the CV, documents without a CV), Server Test's profiles show the
   unchecked reading, and the service makes Excel and Word copies (D156). Next in
   March 2027: try a small open vision model on the same answers, and keep the better reader; tune only once a few
   hundred checked CVs exist.
   **Local only, and ATHENA checks by itself (Boss, 11 Dec 2026):** this repo's work stays on Boss's PC for now: local `claude/<topic>` branches merged into local `main` with `--no-ff`, nothing pushed, no pull requests (this overrides the push-and-PR lines above until Boss brings GitHub back; decision numbers may then need renumbering). Nobody was checking the CVs (0 checked answers), so Boss chose that ATHENA marks a field as checked by itself when its proof is strong. D157: `extraction.proof` says which "sure" answers rest on strong proof (two documents agree, a check digit, the passport's lines), and `cv_read.py score --sure` reports them by proof, counts only. D158: `reader/cv_checks.py` and `cv_read.py gate`: a kind is checked by ATHENA only when it has at least 3 sure answers on strong proof on each half of the 40 measured CVs and none wrong (today birth date and Aadhaar last 4; names were wrong once on each half, passport last 4 has too few) and the master list does not contradict it (the caller sends `known`; without it nothing is checked). The service is API 3: `extraction.checkedBy`, and `POST /checked` refuses an entry by ATHENA (`athenaChecked` lists them, scoring leaves them out). "Mark work-ready" stays a person's click. The floor of 3 was chosen after both halves' counts were seen, and the master-list condition cannot be measured against answers that are the master list: both are written in `docs/cv-reader-plan.md`. D159: a review (by Elena, a Codex assistant, 11 Dec 2026) found that proof was claimed too widely in three cases (a name word the card omits, a PAN printed twice in one document, disagreeing passports); fixed so a name needs every word corroborated, a PAN two different documents, and passports must agree; the measured counts did not change. D160 validates split labels, proof by field, human review records and master-list ID formats before the reader uses them. D162 records the KR-4 training-input rule in the reader plan and train kit: accept a master-list match or an explicit human correction, and exclude machine-checked values. D163 adds scored page labels and separate all-page reads for the splitter. D164 groups those pages into proposed documents for review. D165 adds the docs-plan Excel review sheet. D166 adds `docs-apply`, which files a reviewed sheet's sources into worker folders (BF ID and name, `1 CV` to `5 Other`, `documents.json`); Boss reviews only Medium and Low rows (`--accept-high`). D167: `docs-plan --kinds` lets the kind BlueForce recorded for a file fill a one-page `other` row, at Medium. D168: `docs-score` measures the split against a corrected review sheet, by half (targets: ID and Bank pages 98%, certificates 95%; an untouched row is never counted right; counts only). Next: Boss corrects the real sheet, then DS-5's measure on it, filing with his yes, DS-6 in the one BlueForce app, DS-7 notes.

10. **ATHENA inside BlueForce** (Boss, 14 Dec 2026, D178): any new computer that installs BlueForce gets ATHENA built in: CV
   reading, worker documents, Excel and Word copies, and the macro maker as an ATHENA menu. ATHENA is inside BlueForce only;
   ATHENA.exe and ATHENA Offline are no longer handed to users, and Offline version 9's remaining parts are built into that menu.
   BlueForce's folder carries a private Python and Tesseract copied from Boss's PC, and this repo's code with a SHA-256 manifest;
   never real data. KB-0, the contract, is `docs/athena-component.md` (`tests/test_athena_component.py` keeps its table of calls and
   the service in step). KB-1, the private runtime, is done (D180): `packaging/build_component.py` makes `athena\` (about 105 MB:
   a trimmed Python with lark, openpyxl and pypdfium2, Tesseract with only the DLLs it loads, the app at a commit, licences and
   `MANIFEST.json`; RapidOCR left out), and `packaging/check_component.py` runs the reader tests, the service and the engine from
   it with this PC's Python and Tesseract hidden. Next: KB-2 one start with a fresh key, KB-3 the macro maker, KB-4 worker
   documents (DS-6), KB-5 the package, KB-6 a clean computer, KB-7 updates. The document split stays first priority.
   `docs-apply` refuses an output folder inside `athena\` too, which an update replaces (D181).
   KB-2's ATHENA side is built (D182): `blueforce/athena_start.mjs` starts ATHENA with a fresh key, adopts only its own earlier
   copy, proxies the page's calls so the key stays out of the page, and stops it; `/health` adds commit, abilities and pid, and
   `--parent-pid` stops ATHENA when BlueForce's launcher dies. Its tests run on Node 22 and Node 16 (`tests/node/`).
   Help and "Suggest for the corpus" are on the macro maker's page, ready for the ATHENA menu (D183): Help opens from the top
   bar's right end, by keyboard too; Suggest downloads one file for Claude Code, only for a person's PROVEN request, after the
   "invented data only" tick.
   KB-5 to KB-7 are designed in `docs/athena-in-blueforce-later.md` (D184): the package, a clean computer and updates, with
   questions for Boss. ATHENA's abilities run only on 64-bit Windows 10 or later PCs (Boss, 14 Dec 2026); the server and older PCs
   run BlueForce without them.
   The work-ready check is built (D185, Boss's choice, 15 Dec 2026): before a person clicks "Mark work-ready", ATHENA lists what
   each worker still lacks: a document missing, a date expired or expiring within 30 days, or data nobody checked
   (`reader/ready_check.py`, rules in `data/domain/ready_rules.json`). BlueForce asks `POST /ready` and `/ready/xlsx`; Boss's PC
   has `cv_read.py ready`. ATHENA never marks a worker ready.
   An away session (Claude Code on the web, on the public repo `4ptech2/ATHENA`, a copy of this main; Boss, 14 Dec 2026) works from
   `docs/away-session-2026-12-14.md`: W1 the filer's guard for `athena\` (D181), W2 KB-2's ATHENA side (D182), W3 Help and
   "Suggest for the corpus" for the macro maker (D183), W4 the KB-5 to KB-7 designs (D184), each on its own `claude/` branch,
   merged here after review. After the hand-back the same session built the work-ready check (D185) on `claude/ready-check`,
   started from W4's branch. Next free decision number on this PC: D186.

Update this section at the end of every session, and keep `docs/kgc-athena-context.md` (the
context file Boss gives to other Claude chats) in step with it: edit its sections 1 to 12 by hand,
then run `python compiler/gen_context.py`, which rewrites its appendices from the repo (D54).

### `docs/vcl-mvp-plan.md`

#### VBA Forge MVP plan (revised 20 Oct 2026)

**Policy:** Boss has no testing, debugging or verification steps. Every check is automated: the
grammar, the type checker, the reference interpreter, mutation scoring, the VBA linter and CI.
Running the generated VBA in Excel is optional and never blocks work.

##### MVP: what it is and where it stands

`python compiler/vclc.py all specs/*.vcl -o dist` turns VCL specs into:

- `dist/forge_module.bas`: one paste-ready module, the ForgeLib runtime plus one procedure per spec
- `dist/procedures/*.bas`: each procedure on its own
- `dist/expected/*.json`: for every TEST, the expected RESULT, ERROR_COUNT and final workbook state,
  so any future Excel run can be compared automatically

**Status: working** for all 12 specs (task_06 uses the provable rewrite; task_12 is the router) and
Examples 1 and 3. Numbers as of 20 Oct 2026, unit tests as of 31 Oct (`docs/kgc-athena-context.md`
section 8 is kept current):

| Automated check | Result |
| --- | --- |
| Grammar (LALR, proven unambiguous) | 12 of 12 specs parse |
| Type checker (every calculation and date comparison guarded) | 12 of 12 pass |
| Interpreter: the specs' own TESTs | 46 of 46 pass |
| Mutation score, TEST assertions only | 89.0% of 438 deliberate bugs caught (was 68% at the start) |
| Mutation score, whole-workbook comparison | 95.4% (418 of 438); 19 of the 20 survivors are equivalent mutants (D14, D24), 1 is a small task_11 fixture gap (D24) |
| VBA lint (the compile errors Excel would raise) | 0 problems in 1,850 lines |
| Unit tests | 612 pass (6 skipped without a display or the AI's CLI) |

##### Honest limits

- **The generated VBA is never executed.** Lint catches compile-time errors, not runtime
  behaviour. The main unproven risk is ForgeLib's behaviour in real Excel, for example comparing
  error values or Range.Sort edge cases.
- **One fixture generator** (item 1): `compiler/vcl_fixtures.py` builds the pilot's data
  bit for bit (`DECISIONS.md` D1).
- **The compiler and the interpreter cover every op and function of VCL 0.6** (items 5 and 5b
  below made them provable), except OPEN_BOOK, SAVE_AS and CLOSE_BOOK, which open and save real
  workbooks and are refused until March 2027 (D36), and FORM and TARGET xlam in a BUILD (D49).
  CALL runs inside a VCL 0.5 or later BUILD, whose TESTs go through modMain.RunHeadless (D52).
  `NOTE` steps go to Claude or Boss until VCL covers them (D31).
- **EXIT_IF was undefined in revision 3.** The MVP treats it as "leave the procedure". VCL 0.2
  adds EXIT_LOOP_IF for loops.

##### What the mutation scores teach (and the fix)

Every surviving mutant is missing test data, not missing assertions:

| Survivor | Missing test data | Fix (VEP) |
| --- | --- | --- |
| Deleting "clear the output sheet" goes unnoticed | output sheets start empty | fixtures pre-fill output sheets with stale rows |
| `mode=keep` vs `overwrite` goes unnoticed | no duplicate keys | `+dupes(n)` modifier |
| `<` vs `<=` goes unnoticed | no rows exactly on the boundary | `+boundary` rows (equal values) |
| task_10's 15-day window goes unnoticed | fixed dates don't move with TODAY | relative dates, `reldates(-30, 30)` |

Target after these: at least 95% with whole-workbook comparison. **Done in item 2 (VCL 0.1
revision 5):** `stale=<n>`, `+dupes(n)`, `+boundary(...)` and `reldates(lo, hi)` are in the
language, rule 19 warns when a spec doesn't use them, and the whole-workbook score reached
96.4% for the 10 specs of that time (95.4% for today's 12, in the table above).

##### Build sequence (Claude Code works through it without waiting; merges itself when CI is green)

CLAUDE.md, and Boss, number the open work differently: its item 1 (the router) is item 4 here,
its item 2 (the rest of revision 3) is item 5, its item 3 (CALL and BUILD) is item 5b, its item 4
(the AI plan's Stage A) is items 6 and 7, and its item 5 (the ATHENA app) is item 9.

1. **Integrate the MVP** into the repo. Unify the two fixture generators, apply the task_06
   rewrite, record the decisions, and make CI run the whole `vclc all` pipeline.
2. **Upgrade fixtures from the mutation evidence** (the table above), until the snapshot score
   is at least 95%.
3. **VCL 0.2 core, end to end:** grammar, types, semantics, interpreter, compiler, ForgeLib and
   conformance cases for SAME, SKIP_IF, EXIT_LOOP_IF, WRITE_ROW, MODIFIES with automatic
   UNCHANGED, PARSE_DATE, IS_ERROR and CLEAN_TEXT (plus IIF and MOD). Then migrate the 10 specs
   with a migration tool. Design: `docs/vep-0.2-core.md` (four PRs, A to D).
   **PR A (the six value functions), PR B (SKIP_IF, EXIT_LOOP_IF, WRITE_ROW, ForgeSetValue),
   PR C (MODIFIES with UNCHANGED), PR D1 (the 10 specs migrated) and PR D2 (spec.md and the
   Orchestrator prompt) are done: VCL 0.2 core is complete.**
4. **The Job-Pack Router MVP (VCL 0.3 file ops), approved 17 Oct 2026:** `docs/vep-0.3-file-ops.md`,
   Phases 0 to 5. Phases 0 to 3 (the compiler, ForgeLib and the sandbox builder: D29, D30) are
   done, and Phases 4 and 5 too (task_12 RouteJobPacks, the switch to VCL 0.3, the Excel pilot
   kit: D32 to D35). **The MVP is complete.** It came before the rest of item 5.
5. **The rest of rev 3** in the compiler and interpreter (DEDUPE with `cols=[...]`, FILTER,
   SET_FORMULA, sheet and file ops), plus list syntax. Designed in `docs/vep-0.4-rev3-rest.md`
   (D36), seven phases; OPEN_BOOK, SAVE_AS and CLOSE_BOOK wait until March. Phase 1 (the
   interpreter catches up, D37), Phase 2 (list syntax and DEDUPE, D38), Phase 3 (FIND, D39)
   Phase 4 (ADD_SHEET and COPY_SHEET, D40, D41), Phase 5 (FILTER, D42), Phase 6 (SET_FORMULA,
   D43) and Phase 7 (LIST_FILES, READ_TEXT, WRITE_TEXT; D44, D45) are done, and so is the switch:
   spec.md and the prompt teach VCL 0.4 (E12, D46). **Item 5 is complete.** CALL and BUILD specs
   are their own item.
5b. **CALL and BUILD specs** (VEP 0.5, `docs/vep-0.5-build.md`, D49): a BUILD becomes provable as
   every op of item 5 did: CALL with `into=`, MODIFIES that follows the arguments, BUILD TESTs in
   the interpreter, one module per BUILD from the compiler, and the review gaps of D47. FORM and
   xlam wait. Five phases (D50 to D58), the last a proven sample BUILD and the switch: spec.md
   and the prompt teach VCL 0.5. **Item 5b is complete.**
6. **Corpus:** 150 tasks, Orchestrator-written specs, and an expressibility report that drives
   the next VCL packs. Boss said "go item 4" on 21 Oct 2026; Stage A is designed in
   `docs/vep-0.6-stage-a.md` (D59), with the language changes (error codes, `GOAL`, `vclc fmt`)
   first so no stored spec is ever migrated. Those changes and the corpus tooling are done (D60 to
   D64), and the corpus is complete: 150 of 150 pairs, 15 of them held out (D65, D66, D82, D85, D93, D95,
   D96); D94 made `<`, `>`, `<=` and `>=` mean the same in the interpreter and
   the VBA.
7. **Dataset generator (done, Boss's step 6, D103, D104):** tasks in plain English with their proven specs (and the compiler's
   VBA), plus repair pairs: `vclc datagen` makes 4,432 repairs and 124 contrast examples, and every training request has
   three checked paraphrases. Next: KGC's own documents (D105, `docs/kgc-documents-plan.md`), whose Phase 6 is the
   benchmark (step 7). The mutation engine doubles as a contrast-pair generator: every
   valid mutant is a near-identical spec with different behaviour. That is exactly the "read
   carefully" training data the Phase 2 plan wanted. See `docs/ai-plan.md`, Stages A and B.
8. **March:** train our own model on the in-house dataset (D25: no outside data): two candidates,
   one trained from zero (up to about 350 million parameters) and one small open-weight model tuned with LoRA (up to
   about 7 billion, Apache 2.0 or MIT), and the benchmark chooses (D102). It writes VCL (D31, `docs/ai-plan.md`) and, since D90 (`docs/ai-vba-plan.md`), the VBA
   from a proven recipe, used only when a VBA simulator proves it against the recipe's TESTs; otherwise the
   compiler's VBA. Excel conformance runs whenever Boss chooses. It trains on the new PC, with its datasets,
   checkpoints and models on the 300 GB reserved for ATHENA there; models trained on real data never leave
   that PC (D91, `docs/athena-storage-plan.md`).
9. **The ATHENA desktop app** (Boss asked on 30 Oct 2026; `docs/athena-app.md`, D68 to D71):
   a window where a person types a request; ATHENA asks Claude Code (the Claude Code CLI, D147; ChatGPT Codex before it) for the VCL,
   proves it with this toolchain, sends problems back for up to 2 more tries, and saves the VBA
   module with a starter macro. Tkinter, one ATHENA.exe built by GitHub Actions; Boss's PC first,
   then the team on the company drive. It comes before corpus batch 3 (D71), and from March 2027
   our own model replaces Claude Code behind the same window (D31). Phase 0, the design, is merged (PR #58);
   Phase 1, the engine and `vclc ask`, is done (D72). Phase 2, the window, comes before everything
   else (D74): a four-step wizard (Ask, Questions, Review, Save) in PRs 2.0 to 2d (2.0, 2a the engine
   hooks and the controller, 2b the window, 2c Settings, History, Help and the Recipe window, and 2d
   Suggest for the corpus are done; D75 to D78: the window is complete). Phase 3, ATHENA.exe built on
   Windows with its self-test, a release workflow and the guide, is done (D79). Next is the pilot
   (Phase 4), once IT approves ATHENA.exe and the Claude Code CLI (the request is done, D101; Claude approved, D147). Since D98 to D100
   every compiled macro also runs in the VBA simulator against its TESTs (`vclc sim`).

### `docs/ai-plan.md`

#### VBA Forge AI plan: the model writes VCL (D31)

Status: **approved by Boss on 19 Oct 2026**. This is the general direction for the model after
the Job-Pack Router MVP. It is not a build plan yet: each stage gets its own design and PRs
when it starts. Nothing here starts before the MVP is done, and no training starts before the
new PC arrives in March 2027.

##### The decision

**Our own model writes VCL, never VBA. The compiler stays the only thing that writes VBA.**

> **Changed by D90 (Boss, 17 Nov 2026):** the model may also write the VBA from a proven VCL recipe, with its context and memory in VCL. Its VBA is used only when it passes the recipe's own TESTs in a VBA simulator; otherwise ATHENA gives the compiler's VBA. See `docs/ai-vba-plan.md`. The reasons below still explain why the recipe and the compiler stay the proof and the fallback.

> **Changed by D102 (Boss, 19 Nov 2026):** D25's ban on pre-trained weights is lifted. In March 2027 two candidates are
> built and scored on the same benchmark, and the better one is used: **A**, our own model trained from zero (at most
> about 350 million parameters), and **B**, a small open-weight coder model (Apache 2.0 or MIT licence, at most about
> 7 billion parameters) tuned with LoRA on our data and run in 4-bit, offline, on the new PC. No giant model is trimmed.

What the model learns from is still ours (D25): in-house data only. Since D70,
in-house also covers a spec that the AI behind the ATHENA app wrote and the toolchain proved (Claude Code
since D147, ChatGPT Codex before it); that AI writes data, never part of the model.

Why:
- The compiler already turns VCL into VBA without mistakes. A model doing the same job could
  only be a worse copy of it.
- Every VCL spec the model writes can be proven without Excel: the validator, the type checker,
  the TESTs in the reference interpreter and the MODIFIES safety check. VBA written by a model
  can't be proven until it runs in Excel.
- So nothing unproven ever reaches Excel, and every VBA line that does is lint-clean compiler
  output that calls ForgeLib.

##### The model's three jobs

1. **Plain English to VCL:** an offline Orchestrator for everyday tasks.
2. **Repair:** a spec that fails a check, plus the error messages, in; a fixed spec out.
3. **NOTE steps** (what VCL can't say yet): the model never writes raw VBA for them. Instead
   VCL grows until they are rare. Until VCL covers a NOTE, the task goes to Claude or Boss.

##### The flow

The ATHENA desktop app (`docs/athena-app.md`, D68) is where this flow lives. Until our model
is ready, Claude Code writes the VCL behind the same window (D147); from March 2027 our model takes its
place.

```text
Boss types a task in plain English (in the ATHENA window)
  -> the model writes VCL (several tries)
  -> validator, type checker and TESTs keep only the tries that pass
  -> the compiler writes the VBA (ForgeLib calls, lint-clean)
  -> Boss pastes it into Excel
No try passes  -> repair mode, with the error messages
Still failing  -> the task goes to Claude (the Orchestrator, or Claude Code through ATHENA) or Boss
```

##### How VCL's structure helps

| VCL feature | What it gives the model |
| --- | --- |
| A small vocabulary (a few dozen keywords) | A small model, trainable from zero on one PC, or a small open model tuned on one graphics card (D102) |
| One step per line | Easy to learn, and every error points at one line |
| A formal grammar (`vcl/grammar.lark`) | Output can be forced to be valid VCL (grammar-constrained decoding) |
| The validator and type checker | Wrong outputs are rejected at once; every error is a free "error -> fix" training pair |
| The interpreter, synthetic fixtures and TESTs | Outputs are judged by "do the tests pass", not by how they look |
| The mutation engine | Many near-miss specs: training for careful reading and for repair |
| MODIFIES and UNCHANGED | An automatic safety check: the model can't quietly touch other sheets or files |
| The migration tool (`vcl_migrate.py`) | Old training data moves to each new VCL version, so the model learns one version |

##### VCL changes planned for this goal

Each is a language change, so each comes as its own VEP and PRs, with spec.md, the prompt and
every check updated together. None starts before the MVP is done.

1. **A `GOAL` line** in every TASK: one plain-English sentence saying what the task does. Every
   spec then carries its own English -> VCL training pair.
2. **One canonical way to write each spec**, with a formatter (`vclc fmt`): the same meaning
   always gives the same text, so there is less for the model to learn.
3. **Error codes** in validator and type checker messages (for example `V107 line 12: ...`).
   Stable codes make repairs learnable.
4. **Shrink NOTE:** count every NOTE step in the corpus (the expressibility report), and turn
   the common ones into VCL ops.
5. **Keep VCL small:** a few ops that combine well, and one way to do each thing.
6. **Strong tests required:** a model-written spec counts only when its own TESTs catch enough
   mutants (a minimum snapshot mutation score), so it can't pass by writing weak tests.

##### Where the training data comes from (all in-house, D25)

- **Orchestrator specs:** synthetic KGC-style tasks (BOM, weld log, NDE, NCR, calibration and
  similar registers), each with its English description and its proven VCL.
- **Paraphrases:** the same task written several ways, by Claude through our pipeline, so the
  model learns how Boss words things.
- **Repairs:** made automatically from mutants and the errors they cause, in large numbers.
- **Claude Code through ATHENA (D70, D147):** a spec Claude Code wrote for a request typed into the ATHENA
  app, once it passes every corpus gate, marked `"source": "claude via ATHENA"` (before D147 the writer was
  ChatGPT Codex, `"codex via ATHENA"`). While the repo is
  public, only practice requests with invented data, added through a reviewed PR. From March 2027
  ATHENA lives on the new PC's 300 GB (D91): real requests and their proven recipes may become
  training data there, in `ATHENA\train\data`, never on GitHub, and a model trained on them never
  leaves that PC.
- **A locked benchmark:** held-out tasks never used for training; the only scoreboard.

Every pair passes the whole toolchain before it goes into `data/verified/`. Synthetic data only in
the repo, which is public (CLAUDE.md, D69).

Scale: the planned 150-task corpus is a seed, not a dataset. A useful model needs thousands of
proven specs; paraphrases and mutants help multiply them.

##### Stages after the MVP

| Stage | When | What |
| --- | --- | --- |
| A | Before March (cloud) | The `GOAL` line, the formatter and error codes; the 150-task corpus (done, D96); the data generator (done, D103, D104); the benchmark (next) |
| B | Before March (cloud) | Grow VCL from the NOTE count; grow the data to thousands of proven specs |
| C | March 2027 (new PC) | Two candidates, English -> VCL with grammar-constrained output, scored on the benchmark (D102): A, a tokenizer and a model trained from zero (up to about 350 million parameters); B, a small open-weight model tuned with LoRA (up to about 7 billion) |
| D | After C | Add repair. The model is used only when it passes enough benchmark tasks; Claude stays the Orchestrator until then |
| E | From item 5 (now) | Daily use: the ATHENA desktop app (`docs/athena-app.md`, D68). Boss types a task and gets proven VBA; Claude Code writes the VCL until our model passes the benchmark (D147) |

Stages A and B fit today's rules (no training before March), and they make the data valuable
even if the model takes longer than planned.

**Where Stage C lives (D91, `docs/athena-storage-plan.md`):** on the new PC's 300 GB, the datasets in
`ATHENA\train\data`, the training runs and their checkpoints in `ATHENA\train\runs`, and the released
models in `ATHENA\models`, each with a budget. The budgets assume candidate A of up to about 350 million
parameters and candidate B of up to about 7 billion (D102: its base models in `ATHENA\models\base`), and are resized in March to the PC's graphics card; a run never starts if it would eat
into the 30 GB kept free.

##### Stage C in detail: candidate B and the meaning check (D124)

Boss, 21 Nov 2026: "trim, translate, etc. an open source AI model for ATHENA so that it is capable of translating user
request to VCL and asking Codex to recheck if VCL is correct." His answers: shrink the file, not a big model cut down;
tune it for mechanical engineering and welding work, without what ATHENA doesn't need; its job is English to VCL; Codex
checks the meaning, as an option; prepare now, train in March 2027. (Since D147 Claude Code does Codex's part
here: the meaning check below is Claude's.)

**The base model.** Qwen2.5-Coder-7B-Instruct is the main candidate and Qwen2.5-Coder-1.5B-Instruct the fast one; the
benchmark picks. Both are Apache 2.0 today; not every size in that family is, so each file's licence, model card and
SHA-256 are checked and written down in March (D102). They are downloaded once onto the new PC with IT's approval, into
`ATHENA\models\base`, and run offline; never into the repo or a Claude Code session.

**"Trim" means a small file, not a cut model.** Knowledge can't be cut out of a model cleanly, and what ATHENA never
uses costs nothing when it runs beyond the file's size. The model is kept to ATHENA's job in three ways:
1. LoRA tuning (QLoRA on one graphics card) on our proven pairs, so its habits become ATHENA's;
2. grammar-locked output: `vcl/grammar.lark` is turned into the runner's grammar, so the model can only write text
   that parses as VCL, never chat, VBA or anything else;
3. a short fixed prompt.
The tuned model is stored in 4-bit (about 5 GB for 7B, about 1 GB for 1.5B) and run with an offline runner such as
llama.cpp (MIT licence), which IT approves in March.

**Mechanical engineering and welding.** The base model already knows the common words (WPS, PQR, NDE, RT, UT, ASME IX,
hydrotest). KGC's own shop words come from an in-house glossary, `data/domain/glossary.md`: Claude writes it from Boss's
words, with invented examples only. Requests written in shop language, each paired with a proven recipe, are checked
the way the paraphrases are (D104). No downloaded welding or engineering datasets (D25). The samples in `samples/kgc/`
are never trained on (D106). From March, Boss's real proven runs join the data on the new PC (D91).

**The meaning check.** The toolchain proves a recipe parses, type-checks, passes its TESTs and touches only what it
says. It can't prove the recipe does what the person meant. So, as an option, after the proof ATHENA asks Claude: here
is the request, here is the proven recipe and what it changes; do they match? Claude answers in a fixed format, MATCH
or MISMATCH with its reasons, and Review shows the answer. Rules:
- It runs only on a recipe the toolchain has already proven. A MATCH never lets an unproven recipe through, and a
  MISMATCH never changes a recipe by itself: the person decides, or sends it back for a new try.
- It sends what already goes to Claude, the request and a recipe, and never a file (D69).
- ATHENA works without it: no Claude Code, no check, and Review says so.
- In ATHENA.exe it is a call through the Claude Code CLI, as the writing step is. In ATHENA Offline it is a text to copy
  into the AI chat and a box to paste the answer (version 9).
- Today Claude checks recipes Claude wrote. From March it checks our model's.

**The checker is scored too.** The data generator's contrast examples (D103) are recipes that are valid but mean the
wrong thing. The benchmark counts how many of them Claude's check catches, and how often it wrongly says MISMATCH to a
right recipe. That tells us how far a MATCH can be trusted.

**Before March, in the cloud (one PR each; nothing is downloaded and no model is run):**
1. this design;
2. the benchmark, `vclc bench` (Stage A Phase 8, Boss's step 7), with Claude as the baseline (D136), then the
   checker's score;
3. the meaning check in ATHENA.exe (`athena_engine.py`, `athena_ai.py`, Review in `app/`), tested with the fake AI;
   done (D175: its own prompt `vcl/meaning_prompt.txt`, a strict `VERDICT:` and `REASONS:` format, advice only);
4. the meaning check in ATHENA Offline, as part of version 9; done (D176: the same message, by copy and paste);
5. the glossary and the shop-language requests;
6. the training kit in `train/` (`train/README.md`), as code only. Done: the dataset export (D126), the grammar
   conversion (D127: `train/vcl.gbnf`, a GBNF grammar made from `vcl/grammar.lark`, accepted by every recipe in the repo
   and read back by an independent checker), the QLoRA script and the 4-bit export (D128: written and tested as far as
   possible without a card, never run). The first run in March is the script's `--smoke` option.

**In March, on the new PC:** download the base models (IT), tune them, score them beside candidate A on the benchmark,
and use the best only once it passes. Until then, and whenever it fails, Claude Code stays the writer (D147).

##### What doesn't change

- D25: everything the model learns from is ours; no outside data or retrieval. D70 only adds specs the ATHENA app's AI wrote and the toolchain proved to
  what counts as in-house data, and D102 only allows a small open model's weights as a starting point.
- The compiler and ForgeLib stay the core, and the reference for what VBA a spec means.
- Running anything in Excel stays optional and never blocks work.

### `docs/corpus-plan.md`

#### The corpus: 150 requests with proven specs (VEP 0.6, D64)

The plan for `data/verified/` and `data/eval/`. Each pair is a request in Boss's words and the VCL spec the
toolchain proved. This file says what to cover, how a pair is made and what stops one from being stored.

##### What to cover

13 registers, 9 families, 150 pairs. A pair names the registers its sheets are and the family of the task.

| Family | Planned | What it is |
| --- | --- | --- |
| flag | 30 | highlight or mark rows by a rule (fills, a Status column) |
| summarise | 25 | counts, totals, rates per key into a new or rebuilt sheet |
| reconcile | 20 | two or more registers against each other |
| clean | 15 | tidy, dedupe, validate or fix values in place |
| rebuild | 10 | list or copy rows into an output sheet that is rebuilt every run |
| files | 12 | folders and files: MAKE_FOLDER, COPY_FILE, LIST_FILES, READ_TEXT, WRITE_TEXT (sandbox only) |
| sheets_formulas | 10 | ADD_SHEET, COPY_SHEET, SET_FORMULA |
| find_filter | 8 | FIND with ROW_OF, FILTER, DEDUPE into=, text lookups |
| build | 20 | a BUILD of several TASKs joined by CALL, for a request one TASK cannot do |

Registers: `bom`, `grn`, `weld_log`, `nde`, `ncr`, `itp`, `welder_quals`, `calibration`, `consumables`,
`material_certs`, `wps_pqr`, `dispatch`, `job_tracker`. About 11 pairs each; a pair may name two.
`python compiler/vclc.py corpus --report` shows what is there and what is missing.

##### How a pair is made

1. **The request.** Claude writes it as a person types it: short, practical, sometimes missing a detail
   the spec must assume. Invented sheet names, headers and figures only. Mixed difficulty: a simple flag,
   a two-register reconcile, a request with an edge (blank cells, text numbers, repeats, a re-run).
2. **The spec.** A helper that sees only `vcl/orchestrator_prompt.txt` and the request writes the spec, as the
   claude.ai Orchestrator would. It may run the toolchain and fix its spec up to two rounds. A second source,
   once the ATHENA app works (`docs/athena-app.md`, D70): a spec Claude Code (ChatGPT Codex before D147) wrote for a request typed
   into ATHENA, with the same prompt and the same two repair rounds. ATHENA offers it as a candidate
   ("Suggest for the corpus", D78: the person confirms the request used invented data, and the candidate
   passes the same gates except the register and family); it is stored only from a practice request, through
   `corpus-add` with `--registers`, `--family` and `--source "claude via ATHENA"` in a reviewed PR, and never
   into `data/eval/`.
3. **The gates** (`corpus-add` stops at the first one that fails):
   - the spec is valid with no warnings (meta.json may accept a named warning, such as V053), VCL 0.6, with
     its GOAL lines, in the canonical layout (`vclc fmt`);
   - every TEST passes in the reference interpreter;
   - it compiles and the VBA and the fixture builders are lint-clean;
   - its TESTs catch at least 90% of the mutants; a mutant that cannot change a result is counted as
     `equivalent` and the note says why.
4. **Failures are data.** Each failed attempt with its coded messages, and the spec that fixed it, is kept
   for `data/repair/` (Phase 7). A request the helper cannot express in VCL, or only by a workaround, is a
   **gap**: it is logged with the op family it needed. The gap count is what Stage B reads to grow VCL.
5. **Held out.** 15 pairs, spread over the registers and families, are stored in `data/eval/` instead and
   never used for training, paraphrasing or repair.

##### Batches

A request may be hard, but never impossible by its own wording unless that is the point of the pair: batch 7's
"each step also a macro of its own" asked for something VCL refuses and cost two pairs (D96).


Phase 6 makes the corpus in batches of about 20 requests, one PR each, with the gap report growing. The 12
committed specs (`specs/task_01.vcl` to `task_12.vcl`) are `c001` to `c012`; new pairs continue from `c013`.
Each batch keeps its requests, with registers, family and set, in `data/batches/batch_NN.json`; the failed
attempts of stored pairs go to `data/repair/attempts/<id>/` (never those of a held-out pair); what VCL could not
say goes to `data/gaps.md`.

| Batch | Pairs | State |
| --- | --- | --- |
| 1 | c013 to c032 | stored (D65): 18 verified, 2 held out |
| 2 | c033 to c052 | stored (D66): 18 verified, 2 held out |
| 3 | c053 to c072 | stored (D82): 18 verified, 2 held out; the corpus has 72 of 150 pairs |
| 4 | c073 to c092 | stored (D85): 17 verified, 2 held out; c074 did not pass its three tries and returns in batch 5; the corpus has 91 of 150 pairs |
| 5 | c093 to c111, and c074 again | stored (D93): 13 verified, 2 held out; c074, c094, c098, c106 and c107 not stored; the corpus has 106 of 150 pairs |
| 6 | c112 to c130, and c074, c098 and c106 again | stored (D95): 14 verified, 3 held out; c074, c098 and c106 retired, c119 and c120 not stored; the corpus has 123 of 150 pairs |
| 7 | c131 to c155, and c119 and c120 again | stored (D96): 21 verified, 2 held out; c120, c137, c148 and c152 not stored |
| 8 | c156 to c159, the top-up | stored (D96): 4 verified; **the corpus has 150 of 150 pairs, 15 held out, and Phase 6 is complete** |

### `docs/excel-pilot.md`

#### Excel pilot (optional): ForgeLib and the router in Excel 2016

Run this only when you choose; nothing waits for it. It takes about 15 minutes.

**What it proves:**
1. ForgeLib, the VBA runtime every generated macro calls, behaves in Excel 2016 the way our
   Python reference says (258 cases).
2. The router spec (task_12, RouteJobPacks) does in Excel what its TESTs say.

**Why it's safe:**
- It works in a new, empty workbook, with made-up data only.
- It makes its own folders below `%TEMP%`, in a new folder named `KGC_ATHENA_SANDBOX_<date>_<n>`,
  and never touches any other file or folder.
- It never deletes anything.

##### What you need

- Excel 2016 with macros allowed (you confirmed they run on your PC). No Trust Center changes.
- A browser with GitHub open on `4ptech1/KGC-ATHENA`, branch `main`.
- Three files from the repo:
  - `dist/forge_module.bas`: ForgeLib plus every generated macro
  - `dist/forge_selftest.bas`: the ForgeLib self-test
  - `dist/forge_pilot.bas`: the router pilot

##### Steps

**1. Make a new workbook.**
In Excel, click **File → New → Blank workbook**. Then **File → Save As → Browse**, set
**Save as type** to **Excel Macro-Enabled Workbook (\*.xlsm)**, name it `VBAForge_Pilot` and
click **Save**.
*Expected:* the title bar shows `VBAForge_Pilot.xlsm`.

**2. Open the VBA editor.** Press **Alt+F11**.
*Expected:* the "Microsoft Visual Basic for Applications" window opens, and the left panel shows
`VBAProject (VBAForge_Pilot.xlsm)`.
If nothing opens, your PC blocks the editor: tell Claude and stop here.

**3. Add the three modules, one at a time.** For each file, in this order: `forge_module.bas`,
then `forge_selftest.bas`, then `forge_pilot.bas`:
1. On GitHub, open the file (for example `dist/forge_module.bas`) and click **Copy raw file**
   (the two-squares icon at the top right of the file).
2. In the VBA editor, click `VBAProject (VBAForge_Pilot.xlsm)`, then **Insert → Module**. A
   white code window opens.
3. Click inside the code window, press **Ctrl+A** and **Delete** (this removes an
   `Option Explicit` line Excel may have added), then press **Ctrl+V**.

*Expected:* the left panel shows Module1, Module2 and Module3 under Modules.

**4. Compile.** In the VBA editor, click **Debug → Compile VBAProject**.
*Expected:* nothing happens, no message.
If a message appears, copy its text, note the highlighted line, send both to Claude and stop
here.

**5. Run the self-test.** Go back to Excel (click its window), press **Alt+F8**, click
**ForgeSelfTest**, then **Run**.
*Expected:*
- A message says `ForgeLib self-test: 258 of 258 cases pass.`
- A new sheet, ForgeSelfTest, has one row per case.

Click cell **H4** on that sheet, press **Ctrl+C**, and paste it to Claude. It looks like
`SELFTEST 258/258 FAILED: none`.

**6. Run the router pilot.** Press **Alt+F8**, click **ForgePilotRun**, then **Run**.
(If a message says it runs only in a new, empty workbook, this workbook has something else in it: go back to step 1
and use a new one. The pilot empties the sheets it builds, so it refuses to start anywhere else, D81.)
*Expected:*
- After a few seconds, a message says `Pilot done: <n> lines on the sheet ForgePilot.`
- A new sheet, ForgePilot, has the lines in column A, from `PILOT 1 spec(s)` down to `END`.

Click the **A** column header on that sheet, press **Ctrl+C**, and paste everything to Claude.

**7. Claude checks the results.** Claude saves your paste to a file and runs:
```
python compiler/vclc.py pilot-check <results file> specs/task_12.vcl
```
It compares every line with the reference interpreter, on the date Excel wrote, and tells you
whether they agree. Any difference is a bug that Claude fixes.

##### Afterwards

- Keep or delete the workbook; it holds only made-up data.
- If Excel asks about macros when you reopen it, click **Enable Content**.
- The sandbox folders stay in `%TEMP%`, because VBA Forge never deletes anything. To remove them
  yourself:
  1. Press **Windows key + R**, type `%TEMP%` and press **Enter**.
  2. Delete the folders whose names start with `KGC_ATHENA_SANDBOX_`.

### `docs/vep-0.7-documents.md`

#### VEP 0.7: KGC's own documents (Phase 3 of `docs/kgc-documents-plan.md`, D109)

VCL 0.7 lets a recipe fill KGC's own forms: a WPS, the estimation workbook, the enquiry register, and the Word estimation
sheet and technical proposal. It is built from the survey (`docs/kgc-documents.md`, D107) and tested only on the
look-alike templates (`data/templates/`, D108). Boss asked for Phases 1 to 3 in one session (D107).

Every 0.6 spec stays valid and gives the same results in 0.7 (E16). As for every earlier version, the toolchain learns
each part first (spec.md and the prompt keep teaching 0.6), and one last PR, the switch, teaches 0.7 to the
Orchestrator prompt, so Boss pastes it once.

##### Parts, one PR each

| Part | What | Runs where |
| --- | --- | --- |
| 3a | `FIXTURE <file> template=<name>`: a practice workbook from a template, with formulas and their saved values, merged cells and number formats | everywhere |
| 3b | merged cells: writing inside a merged range, `MERGE`, the `MERGED` assertion | everywhere |
| 3c | `ROUND`, `ROUNDUP`, `MIN`, `MAX` as value functions; `TEXT` stays refused in SET_FORMULA | everywhere |
| 3d | two workbooks: `TEST ... read=<file>`, a read-only Workbook argument whose formulas give their saved values | ATHENA Offline only |
| 3e | `AI_TEXT("...")`: text the AI wrote, listed for a person to check | everywhere |
| 3f | `DOCUMENT`, the Word kind: fields, repeated rows, columns and sections, optional sections | ATHENA Offline only |
| 3g | the switch: spec.md and the prompt teach 0.7 | |

"Everywhere" means the interpreter, the compiler and ForgeLib (so the macro runs in Excel), and the VBA simulator.
"ATHENA Offline only" means the interpreter proves it and the compiler refuses it with a clear message (D105: macros
open no second workbook until March 2027, and VBA can't be proven to drive Word).

##### 3a. Template FIXTUREs

```text
FIXTURE  wps_01.xlsx template=wps_form
```

- `<name>` is a file `data/templates/<name>.xlsx` (letters, digits, `_`). Every sheet of the template becomes a sheet of
  the practice workbook, in the template's order and with its names, which may hold spaces and other characters
  (`BOM-RM`, `Enq Summary`). A template FIXTURE is the only line for its file: it can't be mixed with `sheet=` lines
  (a `folder=` line may be added, as today).
- What the practice workbook holds: each cell's value; each formula's text and its saved value; number formats; solid
  fills; merged ranges. Fonts, borders, widths, pictures, print areas and comments are not part of the model (they don't
  change what a recipe reads or writes; ATHENA Offline keeps them, plan Phase 4a).
- The reader is the standard library (`compiler/vcl_template.py`: `zipfile` and `xml.etree`), so the toolchain and
  ATHENA Offline's page need nothing new. It refuses, with a message, what it doesn't read: shared formulas, array
  formulas, a link to another workbook, a cell holding an error value. A date is a number with a date format, read as a
  date.
- A formula cell is a `Formula` in the model, as SET_FORMULA's are, now with its saved value. Reading it in a TASK stops
  the TEST, as today (R009): a recipe that writes cells can't know what Excel would recalculate. (3d gives one
  exception.) A TEST checks it with `FORMULA(...)`; `VALUE(...)` of a formula cell stops the TEST as today, since the
  saved value may be stale once the recipe has changed the cells it reads.
- A TEST names a template sheet whose name isn't one word in single quotes, as for added sheets
  (`VALUE('BOM-RM'!Q10)`); in a TEST call, a bare sheet name must be one word, so a recipe on the estimation workbook
  takes the Workbook (`est_01.xlsx`) and reaches its sheets with `SHEET($wb, "BOM-RM")`.
- In Excel, `forge_fixtures.bas` builds the same workbook: values, formulas (written after the values), number formats,
  fills and merges. The simulator loads it from the same model.

##### 3b. Merged cells

- The model keeps each sheet's merged ranges. `SET_VALUE`, `WRITE_ROW`, `COPY_ROW`, `WRITE_ARRAY` and `CLEAR` on a cell
  inside a merged range that is not its top-left cell stop the run (a new R code): Excel would either refuse or keep the
  value hidden. Writing the top-left cell writes the merged range's value. `INSERT_ROW`, `DELETE_ROW`, `SORT`, `DEDUPE`
  and `FILTER` on a sheet with merged ranges stop the run: they would cut a merged block in Excel.
- `MERGE(<range>)` merges a block (two or more cells), with the whole sheet in MODIFIES. It stops the run when a cell
  other than the top-left holds a value (Excel would drop it) or when the block overlaps a merged range that is not the
  same block; merging the same block again does nothing, so a re-run is safe.
- `BLOCK($ws, <row1>, <col1>, <row2>, <col2>)` is the block between two corners known only at run time (a new
  enquiry's item rows), for MERGE and anything else that takes a range (D113: RANGE takes only a quoted A1 text).
- Assertion `MERGED(<Sheet>!<range>)` is 1 when exactly that block is merged, else 0. The automatic unchanged-check also
  compares merged ranges.

##### 3c. Rule functions

The rules of the survey (section 6) that VCL can't compute today:

| Function | Meaning (as Excel's worksheet function) |
| --- | --- |
| `ROUND(<x>, <n>)` | x rounded to n digits, a half away from zero, n from -15 to 15 written in place; `ROUND(1234.5, -3)` is 1000 |
| `ROUNDUP(<x>, <n>)` | x rounded away from zero to n digits; `ROUNDUP(288364, -3)` is 289000 (the estimate's selling price) |
| `MIN(<a>, <b>)`, `MAX(<a>, <b>)` | the smaller or larger of two numbers |

`PI()` was planned and left out (D111): the weight formulas that use it are Excel formulas already (SET_FORMULA
allows PI), and no job computes a weight in a recipe. Numbers only, guarded like any calculation (rule 15). Excel rounds the decimal it shows, not the binary double, so
`ROUND(2.675, 2)` is 2.68: `semantics.py` rounds the value's 15-digit decimal form, and ForgeLib calls Excel's own
`WorksheetFunction.Round` and `RoundUp` (the simulator gives them `semantics.py`'s meaning). The digits are a whole
number from -15 to 15 written in place. `TEXT` stays off the SET_FORMULA allowlist: the WPS's `TEXT(R33,"0.00")`
formulas are already in the template, and a recipe that needs a range as text builds it with `&` and `ROUND`.

##### 3d. Two workbooks (ATHENA Offline only)

```text
ARGS     old As Workbook, ws As Worksheet, thk As Double
...
FIXTURE  wps_old_01.xlsx template=wps_form
FIXTURE  wps_new_01.xlsx template=wps_form
TEST     fixture=wps_new_01.xlsx read=wps_old_01.xlsx call=MakeWps(wps_old_01.xlsx, WPS, 16) assert=...
```

- `read=<file>` opens a second FIXTURE workbook beside the test workbook. In the call, its file name is that Workbook;
  bare sheet names still mean the test workbook's sheets.
- The read workbook is read-only: no MODIFIES line may name its argument, and the automatic check proves it unchanged.
  Writes already go only through `$sheet` arguments (rule 20), so nothing in it can be written.
- Because nothing in the read workbook changes, reading one of its formula cells gives the **saved value** (Excel's
  last calculation), the one exception to R009. ATHENA Offline will refuse a formula with no saved value (plan 4c).
- The validator marks a spec with a `read=` TEST "ATHENA Offline only" (a warning, once); the compiler refuses it
  with that message, so `vclc build` and ATHENA.exe never make a .bas that would need a second workbook open.

##### 3e. AI_TEXT

```text
OP       SET_VALUE(CELL($ws, 81, 2), AI_TEXT("Clean the joint before each run."))
```

- `AI_TEXT("<text>")` is a text value: its quoted text, nothing more, in the interpreter and in VBA.
- It marks text the AI wrote (an assumption, a remark, a query) that no TEST can prove right. `vclc check` lists every
  AI_TEXT of a spec as a note, and ATHENA shows them in Review and Save as "written by the AI, not proven: check it"
  (plan 4d). The argument is a quoted string written in place, never an expression.

##### 3f. DOCUMENT, the Word kind (ATHENA Offline only)

A third spec kind beside TASK and BUILD. It fills a Word template marked up as `data/templates/README.md` says.

```text
VCL 0.7
DOCUMENT
# ASSUME: The estimation workbook was saved in Excel after its last change.
GOAL     Fill the internal estimation sheet from the estimation workbook.
NAME     FillEstimateSheet
TEMPLATE estimate_template.docx
ARGS     wb As Workbook, estNo As String
FIELD    Est_No = $estNo
FIELD    Client = CELL(SHEET($wb, "Enq Summary"), 2, 5)
FIELD    Grand_Total = NUMBER_TEXT(CELL(SHEET($wb, "Summary"), 17, 4), "#,##,##0")
REPEAT   row table=2 from=RANGE(SHEET($wb, "Enq Summary"), "A2:AC3") Sl=1, Item=10, Qty=15
REPEAT   section Assumption from=[[AI_TEXT("Prices ex-works.")], [AI_TEXT("Rates are budgetary.")]] Text=1
FIXTURE  est_01.xlsx template=estimation
TEST     fixture=est_01.xlsx call=FillEstimateSheet(est_01.xlsx, "EST-9001") assert=FIELD_TEXT(Client) = "Example Refinery Ltd" AND TABLE_ROWS(2) = 4
```

- **Keys, in order:** GOAL, NAME, TEMPLATE, ARGS (opt), FIELD (one per field), REPEAT (opt), KEEP (opt), FIXTURE (opt),
  TEST (one or more). No OP, PRE, MODIFIES or ERR: a DOCUMENT changes no workbook.
- **TEMPLATE** names a `.docx` in `data/templates/` (in ATHENA Offline, the uploaded template). The validator reads it
  and checks the spec against it: every `{{Name}}` in the template is bound by exactly one FIELD or by a REPEAT that
  holds it, every name the spec binds is in the template, and every table number exists.
- **FIELD `<Name>` = `<expr>`**: the text that replaces `{{Name}}` wherever it stands outside a repeated part (body,
  header, footer). The expression is a VCL value expression over the ARGS (CELL, VALUE of a range, SHEET, the text
  functions, ROUND, AI_TEXT, `&`); its value becomes text as S6 says, so a number is written plainly unless the spec
  formats it with `NUMBER_TEXT(<x>, "<format>")`: formats `0`, `0.0`, `0.00`, `#,##0`, `#,##0.00`, and the Indian
  `#,##,##0` and `#,##,##0.00` (`2,89,000`); `DATE_TEXT(<date>, "dd Mmm yyyy" | "dd.mm.yyyy" | "dd/mm/yyyy")`.
- **REPEAT `row` | `column` | `section` `<target>` `from=<source>` `<Name>=<n>, ...`**: the target is `table=<n>` (the
  template's n-th table, counted in the template's order) for a row or column, or a section name. The source is a
  range (one repeat per row of it) or a list of rows written in place, `[[...], [...]]`, for values typed in the
  request (Boss's "no workbook" route, D107). Each `Name=<n>` binds a field to the source's n-th column. A repeated row
  is the table's one row whose cells hold the bound fields; a repeated column likewise; a section is everything between
  its `{{BEGIN}}` and `{{END}}` paragraphs. Zero source rows remove the row, column or section.
- **A repeat inside a section** adds `match=<n>=<Name>`: only the source rows whose n-th column is SAME as the section
  row's field `<Name>` (the proposal's nozzle rows of each item).
- **KEEP `<section>` IF `<condition>`**: an optional section, kept once (its fields come from the FIELDs) or removed;
  the proposal's `KEEP Nace IF $sour` with a Boolean argument `sour`.
- **Filling** keeps every run's formatting: a field is replaced inside the run that holds its `{{`, after the
  paragraph's runs are read together (Word splits typing over runs), and the header, footer, pictures, styles and
  page fields stay as they are. The interpreter writes the new .docx with `zipfile` and `xml.etree`; nothing changes the
  template.
- **Values from a workbook** are what it holds as Excel last saved it: a formula cell gives its saved value (3d's rule,
  since a DOCUMENT changes no workbook); a formula with no saved value stops the TEST.
- **TESTs** pass no `runs=` and no `read=` (a DOCUMENT is filled once and reads every workbook it is given); at
  least one checks `ERROR_COUNT = 0`; a DOCUMENT with no workbook (Boss's typed-values route) still names a small
  FIXTURE file for its TESTs.
- **TEST assertions** read the filled document: `FIELD_TEXT(<Name>)` (the text a FIELD wrote), `TABLE_ROWS(<t>)`,
  `TABLE_COLS(<t>)`, `TABLE_CELL(<t>, <row>, <col>)` (tables of the filled document, counted in its order),
  `SECTION_COUNT(<section>)`, `TEXT_HAS("<text>")` (1 when the document's text holds it), and `LEFT_OVER` (the `{{`
  left in the document: always checked to be 0, so a TEST also proves every field was filled). Each TEST also proves
  every workbook unchanged.
- **The compiler refuses DOCUMENT** with "a DOCUMENT is filled by ATHENA Offline, not by a macro" (no VBA).
- **Built (D115):** `compiler/vcl_docx.py` fills, `compiler/vcl_document.py` checks, `vcl_interp.run_document_tests`
  runs the TESTs; a FIELD is written `FIELD    <Name> = <expr>`; the order of filling is sections (with their
  matched repeats), then rows and columns, then KEEP; `vclc mutate` mutates a DOCUMENT's FIELD, REPEAT and KEEP
  lines and compares the filled documents.

##### Error codes

New messages are written `coded("...")` and numbered by `compiler/gen_error_codes.py`; none is reused.

##### How each part is proven

Each part's PR adds: grammar and both parsers, the validator and type checker rules with tests of every refusal, the
interpreter, the compiler and ForgeLib (or the compiler's refusal), the simulator (`vclc sim` proves the compiler's VBA
equals the interpreter on every spec), conformance cases for each value function (3c, 3e, NUMBER_TEXT, DATE_TEXT), the
semantics doc, and a practice spec in `tests/data/` on a look-alike template whose TESTs pass and whose mutants are
caught. Every check of CLAUDE.md runs green before each merge; no committed spec changes.

### `docs/vep-0.6-stage-a.md`

#### VEP 0.6: AI plan Stage A, the language side and the data (CLAUDE.md item 4)

Status: **design, 21 Oct 2026**. Boss said "go item 4" after item 3 (CALL and BUILD specs).
This is Stage A of `docs/ai-plan.md` (D31): the language changes the plan lists (a `GOAL` line,
a formatter, error codes), then the 150-task corpus, the data generator and the benchmark.
Choices that needed Boss's decision were made the conservative way and recorded in
`DECISIONS.md` D59, as CLAUDE.md asks; Boss can overrule any of them. No model training and no
local-model work before March 2027 (CLAUDE.md), and everything stays in-house (D25).

##### The problem

The toolchain proves a spec, but nothing yet turns it into training data. Today a spec has no
English next to it, the same meaning can be written many ways, a failing check says only
"line 12: ..." in words that can change, and there is no collection of tasks, no way to make
repair examples at scale, and no scoreboard. Without these, March 2027 starts with a model and
no data to teach it, and no way to tell whether it is any good.

##### Principles (unchanged)

- The model writes VCL, never VBA (D31). The compiler writes all VBA, so every model output is
  proven before anything reaches Excel. **Changed by D90 (17 Nov 2026, `docs/ai-vba-plan.md`):**
  the model may also write the VBA from a proven recipe; it is used only when it passes the
  recipe's TESTs in a VBA simulator, and the compiler's VBA is the fallback.
- Every pair in the dataset passed the whole toolchain: validator, type checker, TESTs in the
  reference interpreter, MODIFIES and UNCHANGED, the compiler and the linter, and a mutation
  floor (below). Nothing unproven enters `data/`.
- Synthetic data only: invented sheet names, headers and figures; no real KGC file, name or
  customer (CLAUDE.md). Claude may write tasks and specs "through our pipeline" (D25): its
  output is trusted only after the toolchain verifies it.
- Any VCL change updates spec.md and the prompt together, the grammar, parser, validator,
  type checker, interpreter and compiler as needed, the tests and `DECISIONS.md`; Boss updates
  the Orchestrator once per switch.

##### Design

###### 1. Error codes (no language change)

Every message the validator, the type checker, the grammar stage and the fixture stage can give
carries a stable code: `V` the validator's rules and warnings (including the BUILD rules), `G`
the grammar, `T` the type checker, `X` the fixture builder, `R` a failing TEST. A code is written
at the call site (`self.error(coded("...", "V107"))`), so it is explicit and reviewable. Rules:
- A code, once published, never changes meaning and is never reused; a message may be reworded
  and keep its code.
- A new message must bring a new code. A test scans the source and fails when a call has no
  code, a code is used for two different messages, or a code is missing from the generated
  catalogue `docs/error-codes.md` (written by `compiler/gen_error_codes.py`, checked in CI).
- The code is a field of the problem (`Problem.code`), and the message is a `str` that carries it,
  so the text stays as it is and no test that compares messages changes. The command line shows
  it after the message, `path:line: error: ... [V107]`, so older greps still work (D60).
- A repair example (below) carries the codes, so "error -> fix" is learnable and stays valid
  when a message is reworded.

###### 2. The `GOAL` line (VCL 0.6)

`GOAL <one plain-English sentence>` says what the spec does. It sits right before `PROC` in a
TASK (after the `# ASSUME:` lines) and right before `NAME` in a BUILD; every TASK inside a BUILD
has its own. From `VCL 0.6` it is required; before, it is an error ("GOAL is VCL 0.6"). One line,
10 to 200 characters, printable ASCII, not starting with `#`. The validator warns when it only
repeats the PROC name. Every older spec stays valid and gives the same results (as E8, E12, E13).
The 12 committed specs are inputs and stay as they are; their pairs live in `data/` (below).

###### 3. One canonical text: `vclc fmt`

`python compiler/vclc.py fmt <files>` prints each spec in its canonical form and `--check` exits
1 when a file differs. The same meaning then always gives the same text, so the model learns
one way. The formatter works on the token stream and must be:
- **safe:** the formatted spec parses to the same tree, validates the same, and every TEST gives
  the same result (a test proves it on every committed spec and example);
- **idempotent:** formatting twice changes nothing;
- **small:** key names padded to column 9, OP nesting two spaces per level, one space after a
  comma and around operators, keywords and option names in the case spec.md writes them, one
  blank-line rule, `---` between a BUILD's specs. It never reorders keys (the validator already
  insists on the order) and never changes a quoted text or a FIXTURE rule.

###### 4. The data layout

```text
data/verified/<id>/task.txt       the request, in the words Boss would type
data/verified/<id>/spec.vcl       the proven spec: VCL 0.6, canonical, with GOAL
data/verified/<id>/meta.json      id, kind (TASK or BUILD), registers, ops used, mutation score,
                                  source, toolchain commit
data/verified/<id>/paraphrase_N.txt   the same request worded differently (Phase 7)
data/eval/<id>/                   the held-out benchmark items (below); same files, never trained on
data/repair/                      generated "failing spec + codes -> fixed spec" pairs (Phase 7)
```
The VBA is not stored: it is derived and goes stale. `vclc export` writes the dataset as JSON
Lines (request, GOAL, spec, VBA freshly compiled, repairs) into `dist/`, which is git-ignored,
and a test proves every stored pair still passes the toolchain. On the new PC, from March 2027,
the training datasets go into `ATHENA\train\data`, next to the private library's real pairs,
which never come into the repo (D91). The `data/*/README.md` files,
which describe the old Excel-based plan, are rewritten to match.

###### 5. The corpus: 150 tasks

- **Coverage is planned, not accidental.** A task list crosses the registers (BOM, GRN, weld
  log, NDE, NCR, ITP, welder qualifications, calibration, consumables stock, material
  certificates, WPS/PQR, dispatch, job tracker) with task families (flag or highlight, summarise
  or count, reconcile two registers, clean or dedupe, rebuild an output sheet, route or read
  files, add sheets or formulas, a multi-step BUILD). About 100 single TASKs, 30 using the
  item 2 ops (files, sheets, formulas, FIND, FILTER), and 20 BUILDs.
- **Process per task.** (1) Claude writes the request as a person types it, with invented
  headers and figures. (2) A helper that sees only the Orchestrator prompt and the request writes
  the spec, as the claude.ai Orchestrator would (the two dry runs of D58 did exactly this).
  (3) The toolchain gates it: valid with no warnings, TESTs pass, builds lint-clean, snapshot
  mutation score at least 90%, canonical, GOAL present. (4) A failing spec gets up to two repair
  rounds with the coded messages; every failed attempt and its fix is kept as a repair pair.
  (5) A task the helper cannot express becomes an **expressibility gap** (a NOTE, a QUESTION or
  a workaround), counted per op family; this is the NOTE count Stage B needs.
- **The 12 existing specs** become the first 12 pairs, with a request written for each and a
  GOAL added to a copy (the originals stay).
- **A report** (`vclc corpus`) lists coverage, op use, mutation scores and the gaps.

###### 6. The data generator

All of it is automatic and verified, or marked as not verified:
- **Repairs from mutants.** The mutation engine already makes thousands of near-miss specs. A
  mutant that fails a check or a TEST becomes "broken spec + coded messages or failing TEST ->
  the original spec". About 30 per task, about 4,500 for the corpus.
- **Repairs from real failures.** The failed attempts of step (4) above.
- **Contrast pairs.** A mutant that passes its own TESTs is a near-identical spec with different
  behaviour: "read carefully" data (marked, not trained as a fix).
- **Paraphrases.** Three wordings per request, written by Claude through our pipeline. They are
  not provable, so a mechanical check (every number, header and quoted status of the original
  appears in the paraphrase) filters them and the file is marked `paraphrase`; the spec they
  point to is the proven part.

###### 7. The benchmark (the only scoreboard)

About 10% of the corpus (15 tasks) is chosen when the corpus is made, spread over registers and
families, kept in `data/eval/`, and never used for training, paraphrasing or repair.
- Each item has the request and a **contract**: the PROC name, ARGS and RET (for a BUILD,
  RunHeadless's SIG), plus **hidden reference FIXTURE and TEST lines**.
- `vclc bench <items> <candidates>` scores a candidate spec in four levels: **V** valid, **T**
  its own TESTs pass, **M** its own TESTs catch at least 90% of mutants, **H** its procedure
  passes the hidden reference TESTs (its own FIXTURE and TEST lines replaced by the reference
  ones, so a weak test can't help it). The headline is the share of items at H.
- A baseline comes first: Claude as the Orchestrator (helpers that see only the prompt) over the
  15 items. The March 2027 model is judged against it; Claude stays the Orchestrator until the
  model matches it (D31).

##### Out of scope (Stage B and later)

Growing VCL from the gap counts, shrinking NOTE, going from 150 to thousands of specs, the
tokenizer, any training. Stage A only prepares the data and the scoreboard.

##### Phases (one or two PRs each, in this order)

0. **This design** and D59.
1. **Error codes (done: D60):** the call-site codes, `Problem.code`, `gen_error_codes.py`, the
   catalogue and its test, the CLI output.
2. **The `GOAL` line (done: E15, D61):** the `VCL 0.6` line, the key in the parser, grammar and
   validator, the helper `vcl_goal.py` (adds a GOAL and moves a spec to 0.6), compatibility tests.
3. **`vclc fmt` (done: D62):** the formatter, `--check`, the safety and idempotence tests on every
   committed spec and example.
4. **The switch (done: D63):** spec.md and the prompt teach VCL 0.6 (GOAL, the canonical form,
   Examples 1, 3 and 4 with a GOAL line), and Boss updates the Orchestrator once. The corpus
   helpers read the same prompt, so this comes before the corpus.
5. **Corpus tooling and the first pairs (done: D64):** the layout, `vclc corpus`, `corpus-add`,
   `vclc export`, the 12 existing specs as pairs, and the plan for the 150 (`docs/corpus-plan.md`);
   the first batch of new requests is Phase 6's first PR.
6. **Corpus to 150 (done: D65, D66, D82, D85, D93, D95, D96):** batches of about 20, each its own PR; the gap report
   grows. The 150 pairs, 15 held out, were complete on 19 Nov 2026.
7. **The data generator (D101, D103):** part 1, `vclc datagen` (`compiler/vcl_datagen.py`): repairs from mutants
   and from the helpers' failed tries, and contrast pairs, as JSON Lines in `dist/datagen/` (done, D103); part 2, the
   paraphrases and their check (done, D104: 405 paraphrases, checked by `vclc corpus`). **Phase 7 is complete.**
8. **The benchmark (done, D136: `vclc bench` and Claude's baseline, 10 of 15 right after 3 tries):** the 15 held-out items, contracts, `vclc bench`, the baseline. Boss's permitted KGC samples may
   shape realistic held-out tasks, with invented values (D101).

##### Verification (every phase)

The four standard checks and `vclc mutate --snapshot` (the score stays 95.4% or better), plus a
test for each new rule. Every older spec stays valid with the same results. The data phases add
a check that every stored pair still passes the toolchain, so nothing in `data/` can go stale
without CI failing.

### `docs/vep-0.5-build.md`

#### VEP 0.5: BUILD specs and CALL (the VEP 0.4 group D)

Status: **design, 21 Oct 2026**. Boss said "continue building the next part according to your
recommendations" after item 2; the recommendation was CALL and BUILD specs before the AI plan's
Stage A, because the Orchestrator's rule 9 already asks for a BUILD when a task needs several
procedures or more than about 60 lines, and today no BUILD can be proven. Choices that needed
Boss's decision were made the conservative way and recorded in `DECISIONS.md` D49; Boss can
overrule any of them. **All five phases are done** (E13, E14, D50; D52; D53; D55, D56, D57;
D58): spec.md and the Orchestrator prompt teach VCL 0.5.

##### The problem

A BUILD is several TASK procedures that make one tool: `modMain.RunHeadless` runs the whole tool
and is what TESTs call, `modMain.Run` is what the user starts, and CALL joins the procedures. The
validator has checked BUILDs since revision 3 (keys, SIGs, one TASK per SIG, CALL targets and
argument counts, the TESTs), but nothing runs or compiles them: `vclc test` and `vclc build` stop
with "only TASK specs". So a valid BUILD is not a provable BUILD, which is the gap item 2 closed
for the single ops. It matters for the corpus too: the larger register tasks (task_04 has 48 OP
lines) need several procedures.

What BUILD and CALL lack today:

| Part | Today |
| --- | --- |
| CALL | compiles to `Call Proc(...)`; the interpreter can't run it; a Function's result is lost |
| BUILD TESTs | validated, never run |
| MODIFIES in a BUILD | not required in its TASKs, so no UNCHANGED check is possible |
| BUILD output | none: `vclc build` refuses BUILDs |
| FORM, form events | in the language, but no op can show a form or read a control |

##### Principles (unchanged)

- The interpreter is the reference meaning; every meaning goes through ForgeLib or plain
  generated VBA that the compiler proves; a TEST proves it on synthetic data.
- MODIFIES covers every change, and UNCHANGED checks it after every TEST.
- One language version per spec; the new parts need `VCL 0.5`; spec.md and the prompt move to
  0.5 in one step after the last phase, so Boss updates the Orchestrator once.

##### Design

**A BUILD is one tool in one workbook.** The compiler writes one module per BUILD,
`dist/builds/<NAME>.bas`: ForgeLib plus every procedure of the BUILD, so Boss pastes one module,
as today. MODULE lines stay as the spec's own grouping; procedure names must be unique within a
BUILD (VBA can't call two same-named procedures from different modules without the module name,
and the compiler calls them by name). Two BUILDs never share a module, so every BUILD can have its
own Run and RunHeadless.

**CALL runs another procedure of the same BUILD.**
- `CALL(<module>.<Proc>, <args>)` runs that TASK; `CALL(..., into=<var>)` (VCL 0.5) keeps a
  Function's result, so RunHeadless can add up what its steps did and return it (rule 17).
- Each procedure keeps its own ERR standard and PRE, as the compiled VBA does: a failed PRE in the
  callee logs once and gives -1, a run-time error in it logs once and gives -2, and the caller goes
  on. A caller checks `into=` (IF n < 0 ...) when a step must not be skipped silently.
- A Worksheet, Workbook or Range parameter is passed one of the caller's own `$arguments` of that
  type, written in place, so MODIFIES can follow the sheet from the TEST down to the step that
  changes it. Values (Long, Double, String, Boolean, Date) are any expression of their type.
- No recursion: the CALL graph must have no cycle (every loop has a bound, CLAUDE.md).
- CALL is only for procedures of the same BUILD; in a VCL 0.5 TASK spec it is an error.
- FLOW lists the calls in order for the reader; every `a -> b` in FLOW must be a CALL from a to
  b, and every CALL edge must be in a FLOW line.

**MODIFIES follows the arguments.** Every TASK in a 0.5 BUILD declares MODIFIES for its own
writes, as a TASK spec does. A CALL that passes `$x` to a parameter the callee modifies needs a
MODIFIES line on `$x` in the caller that allows the same change (the whole sheet allows any
change; `["H"]` lines must name the same headers; `fills`, `files` and `sheets` must match). So
RunHeadless's MODIFIES lines cover the whole tool, and every BUILD TEST gets the same UNCHANGED
check a TASK TEST gets.

**modMain.Run starts the tool.** With no form, Run is a Sub with no ARGS that calls RunHeadless
with the sheets of the workbook the tool lives in: `CALL(modMain.RunHeadless, SHEET(THIS_BOOK,
"Orders"), ..., into=n)` and `MSG(...)`. It may only CALL RunHeadless, LET, IF and MSG, so it has
nothing left to test; TESTs call RunHeadless, as today. Run is the one caller that passes sheets
by their real names, with `SHEET(THIS_BOOK, "<name>")` written in place, so it needs no MODIFIES
lines; the names are the real workbook's, as its ASSUME lines describe it.

**Deferred (D49):**
- **FORM and form events:** a UserForm can't be added by pasting text (its controls live in a
  binary .frx file, and building one from code needs the Trust Center change CLAUDE.md rules out),
  and no op shows a form or reads a control. FORM lines stay valid, the compiler refuses them with
  a clear message, and the reference text stops teaching them until a design for after March 2027.
- **TARGET xlam:** an add-in's THIS_BOOK is the add-in, not the data, and installing one may need
  settings Boss's PC doesn't allow. `xlsm` only for now; `xlam` is refused with a clear message.
- **BUILDs before 0.5** stay check-only: their TASKs don't declare MODIFIES, so no TEST could check
  that nothing else changed.

##### Also in 0.5: the gaps the item 2 review found (D47)

Small language gaps the Orchestrator dry runs hit; each gets a decision in its phase:
- No row number of a found cell, so FIND can't lead to another column of the same row (D39).
  **Done (Phase 4a, D55):** `ROW_OF(<range>)` is the sheet row of the range's first cell, so
  `CELL($ws, ROW_OF(hit), cStatus)` reaches another column of the row FIND found. ROW_OF of
  NOTHING is a run-time error (VBA error 91), so the spec tests `IS_NOTHING(hit)` first.
- No count of the rows DEDUPE removed (rule 17 wants a count). **Done (Phase 4a, D55):**
  `DEDUPE(..., into=<var>)` sets the VAR to the number of rows it deleted (0 when none).
- Rule 14 has no form for a header the macro itself adds to an existing sheet. **Done (Phase 4b,
  D56):** in VCL 0.5 a header the spec writes to row 1 of a sheet argument with quoted text
  (`SET_VALUE(CELL($ws, 1, c), "Checked")` or `WRITE_ROW($ws, 1, ...)`) counts as checked, so
  `COL($ws, "Checked")` needs no PRE line (PRE can't check a header that the first run adds).
  Its column can't be named in `MODIFIES $ws ["Checked"]`, because it isn't there before the run:
  the spec declares the whole sheet.
- An assertion can't name a sheet whose name has spaces. **Done (Phase 4c, D57):** in VCL 0.5 an
  assertion writes such a sheet in single quotes, as Excel does: `VALUE('Open NCRs'!B1)`,
  `COUNTA('Open NCRs'![NCR No])`, `ROWS_USED('Open NCRs')`, with `''` for a quote in the name.
  Quotes are only for a name that isn't one word (`Ncr!B2` stays as it is), and the name must be
  one ADD_SHEET could give (S23).

##### Phases (one or two PRs each, in this order)

1. **The language surface and the validator (done: E13, E14, D50):** the `VCL 0.5` line, CALL `into=`, unique procedure
   names, the CALL graph without cycles, CALL only in a BUILD, FLOW as the CALL edges, MODIFIES
   in every TASK of a BUILD and its propagation, the rules for Run, FORM and xlam.
2. **The interpreter (done: D52):** BUILD TESTs run RunHeadless with a procedure table; CALL with per-procedure
   PRE and ERR; UNCHANGED from RunHeadless's MODIFIES; `vclc test` on BUILDs.
3. **The compiler (done: D53):** `dist/builds/<NAME>.bas`, CALL `into=` as a Function call, the BUILD's
   fixture builders and expected results, lint, and the mutation scorer over every TASK of a BUILD.
4. **The review gaps** above, as the evidence decides. 4a (done: D55): ROW_OF and DEDUPE `into=`.
   4b (done: D56): a header the spec writes counts as checked for rule 14. 4c (done: D57): sheet
   names with spaces in assertions, in quotes.
5. **A proven BUILD and the switch (done: D58):** `vcl/examples/example4_build.vcl`, a BUILD
   whose TESTs catch every mutant (34 of 34), is the prompt's new Example 4; rule 9 sends a request
   one TASK can't do to a BUILD, a new rule 23 covers BUILD and CALL, and rules 7, 8 and 14
   changed; spec.md and the prompt move to 0.5, and Boss updates the Orchestrator once. After the
   switch (D67): the TASK rules hold across a BUILD's TASKs, and a BUILD needs a wrong-sheet TEST.

##### Verification (every phase)

The four standard checks and `vclc mutate --snapshot` (the score stays 95.4% or better), plus for
each new rule a validator test, for each new meaning an interpreter test, and for the compiler a
lint-clean module. Every 0.4 spec stays valid under 0.5 with the same results (as E8 and E12).

### `docs/vep-0.4-rev3-rest.md`

#### VEP 0.4: the rest of revision 3 (MVP plan, item 2)

Status: **done, 20 Oct 2026** (Boss said "go item 2"; designed and built the same day). Choices
that needed Boss's decision were made the conservative way and recorded in `DECISIONS.md` D36,
as CLAUDE.md asks; Boss can overrule any of them. Phase 1 changes no language; later phases
change VCL and follow the usual rule (spec.md and the prompt together, every check, one
Orchestrator update per switch). Phases 1 to 7 are done (D37 to D45), and so is the switch (E12,
D46): spec.md and the Orchestrator prompt teach VCL 0.4, so Boss updates the Orchestrator once.
**Item 2 is complete.**

##### The problem

Revision 3 (VCL 0.1) defined more ops and functions than the toolchain runs. The validator
accepts them, so a spec that uses them passes `check` and then fails at `test` or `build`.
That breaks the promise that a valid spec is a provable spec, and it limits the corpus (item 6)
and the dataset (item 7).

| Group | What | Today |
| --- | --- | --- |
| A | INSERT_ROW, READ_ARRAY, WRITE_ARRAY, ARR, ROWS, COLS, SELECT_CASE, LOG, MSG, RANGE, SHEET, FILE_NAME, FOR_EACH over SHEETS and CELLS | compiled, but the interpreter can't run them, so no TEST can prove them |
| B | DEDUPE, FIND and IS_NOTHING, ADD_SHEET, COPY_SHEET, SHEET_EXISTS, FILTER, SET_FORMULA, LIST_FILES, READ_TEXT, WRITE_TEXT, ITEMS | neither the interpreter nor the compiler |
| C | OPEN_BOOK, SAVE_AS, CLOSE_BOOK | they open and save real workbooks |
| D | CALL, BUILD specs, NOTE | need several procedures, or our own model (D31) |

##### Principles (unchanged)

- The interpreter is the reference meaning, every meaning goes through a ForgeLib helper, and a
  TEST proves it on synthetic data.
- Where Excel's own behaviour depends on the PC (regional settings, locale, criteria parsing),
  ForgeLib does the work itself in plain VBA, as it does for SORT keys and dictionary keys.
- Nothing touches a real workbook or a real folder until March 2027 (CLAUDE.md).
- MODIFIES covers every change, and UNCHANGED checks it after every TEST.

##### Phases (one or two PRs each, in this order)

###### Phase 1: the interpreter catches up (group A, no language change; done: D37)

- **Arrays:** READ_ARRAY gives a 2-D array, 1-based, as `Range.Value` does; ROWS, COLS and ARR
  read it; SET_VALUE(ARR(...), x) writes it; WRITE_ARRAY writes it from a top-left cell. S17
  extends to WRITE_ARRAY: text stays exactly that text, so ForgeWriteArray guards each text
  with the ' prefix, as ForgeSetValue does (Excel would otherwise turn "1001" into a number).
- **INSERT_ROW:** a new empty row, with no fill and no number format. Excel copies the format of
  the row above by default; ForgeInsertRow clears it, so the result never depends on the row
  above.
- **SELECT_CASE:** a CASE matches when `=` would be TRUE (S7: text compares as text), the
  first matching CASE runs, and CASE_ELSE runs when none does. The compiler stops emitting
  VBA's `Select Case`, which compares a number with "25.0" as numbers. It evaluates the
  selector once into a variable, then emits `Select Case True` with one ForgeEq-style test per
  value.
- **LOG and MSG:** LOG writes to ForgeInfo and never counts as an error. MSG shows a message in
  Excel; the interpreter records it, and a TEST can't see it.
- **RANGE(ws, "A1 ref"):** the interpreter reads a cell ("B2") or a block ("B2:D9"). Any other
  ref ("A:A", "1:1", a name) stops the TEST with a clear message; the validator learns the same
  rule with the next version line, because that changes the language.
- **SHEET(book, "name") and FOR_EACH over SHEETS(book):** THIS_BOOK and ACTIVE_BOOK are the
  TEST's fixture workbook, sheets in FIXTURE order; a missing sheet is a run-time error. The
  type checker gives the loop variable the Sheet type (today it gives a cell value).
- **FOR_EACH over CELLS(range):** row by row, left to right, as VBA does; the loop variable is
  the cell's value.
- **FILE_NAME(path):** the part after the last backslash.

###### Phase 2: list syntax and DEDUPE (done: S21, D38)

- `cols=[1, 2]` (G3 of `docs/vcl-m2-findings.md`); a single number stays valid.
- DEDUPE keeps the first row of each key and deletes the later ones, moving rows up. The key is
  the listed columns' values compared as dictionary keys (S10: as text, ignoring case), not
  Excel's RemoveDuplicates, whose comparison isn't documented. ForgeDedupe marks the rows top
  down and deletes them bottom up. It needs the whole sheet in MODIFIES (as today).

###### Phase 3: FIND (done: S22, D39)

- FIND(range, x, match=whole) is the first cell, row by row, whose value is SAME as x;
  `match=part` is the first whose text contains TRIM(x), ignoring case. FIND gives a Range or
  NOTHING, and IS_NOTHING tests it. ForgeFind loops over the cells instead of calling
  Range.Find, whose settings (LookIn, LookAt, MatchCase, the last search) carry over between
  calls.

###### Phase 4: sheets of the workbook (done: 4a ADD_SHEET and SHEET_EXISTS, S23, D40; 4b COPY_SHEET, D41)

- ADD_SHEET(book, name=, after=, into=) and COPY_SHEET(sheet, after=, into=), and the
  SHEET_EXISTS assertion. They change the workbook's sheet list, so they need a new MODIFIES
  form, `MODIFIES $book sheets`: new sheets may be added, and every existing sheet stays as it
  was. A name that is already used is an error, never a replacement.

###### Phase 5: FILTER (decision D36; done: D42)

- FILTER hides the rows of a range whose column doesn't match; it never deletes. The match is
  SAME (exact text, case and spaces at the ends ignored), done by ForgeFilter setting
  `Rows(r).Hidden` itself, not by AutoFilter criteria, which read "1,250" or dates through the
  PC's settings and treat `*` and `?` as wildcards. The interpreter keeps hidden rows; the
  snapshot compares them; a new assertion VISIBLE_COUNT(<Sheet>!<range>) counts the visible
  rows.

###### Phase 6: SET_FORMULA (decision D36; done: D43)

- The interpreter can't calculate Excel formulas, so a TEST can only check what was written:
  a new assertion FORMULA(<Sheet>!<cell>) = "<formula>" compares the formula text. The
  validator refuses Microsoft 365 functions (XLOOKUP, FILTER, LET, LAMBDA, UNIQUE, SORT,
  SEQUENCE, TEXTJOIN, IFS and the like), as CLAUDE.md requires. A formula's value is proven
  only by an Excel run (the pilot of router Phase 5).

###### Phase 7: text files in the sandbox (decision D36; done: 7a S24, D44; 7b S25, D45)

Two PRs (D44): 7a lists files, 7b reads and writes text.

- **7a (done): LIST_FILES and ITEMS.** `LIST_FILES(<folder>, "<pattern>", into=<Collection VAR>)`
  (VCL 0.4) gives the names of the files directly in the folder that match the pattern, in S24
  order; `FOR_EACH var=<name> in=ITEMS(<list>)` walks them as text, and COUNT counts them. The
  folder is the String root argument itself or PATH_JOIN of it (T4), and PRE checks the root with
  FOLDER_EXISTS (rule 14). The pattern is quoted: `*` and `?` only, against the whole name, case
  ignored (S24); ForgeNameMatches does it itself, not VBA's Like or Dir, which also matches
  Windows short names (`*.pdf` finds `x.pdfa`). A bad, missing or too long folder gives an empty
  list: listing never raises and changes nothing. The names are names, not paths, so a spec that
  copies a listed file builds its path with PATH_JOIN and SAFE_NAME, as T4 asks.
- **7b (done): READ_TEXT and WRITE_TEXT**, each with a status into `into=`, as MAKE_FOLDER
  and COPY_FILE have (E11), so a missing or locked file never stops a run halfway. No new option
  word is added: `status` would become a reserved word (G2), and three specs have a VAR of that
  name.
  - `READ_TEXT(<path>, <String VAR>, into=<status VAR>)`: the file's text goes into the String
    VAR ("" unless the status is `Read`). Statuses in check order: `Bad name`, `Too long`,
    `Missing`, `Too big` (more than 32,767 characters, what a cell holds), `Locked` (before Not
    text: a locked file can't be read to tell), `Not text` (anything but printable ASCII, tabs and
    line breaks: other bytes read differently with each PC's code page, S25), `Read`; in Excel also
    `Failed`. One final line break is dropped.
  - `WRITE_TEXT(<path>, <text>, into=<status VAR>)` writes a **new** file below a
    `MODIFIES $root files` root, never over one: `Bad name`, `Too long`, `Not text`, `No folder`,
    `Conflict` (a folder or a different file is there), `Locked` (a file of the same size that
    can't be read to compare), `Already there` (the same text is there), `Written`; in Excel also
    `Check write` and `Failed`. `mode=` is gone: append changes a file that is there.
  - Folder FIXTUREs gain file contents, `files=notes\a.txt:"text"`: one line of printable ASCII.
    The assertion FILE_TEXT("<path>") gives a file's exact text.

###### Deferred (decision D36)

- **OPEN_BOOK, SAVE_AS, CLOSE_BOOK** (group C): they open and save real workbooks, which CLAUDE.md
  rules out until March 2027. They stay valid in the language, the compiler refuses them with a
  clear message, and a sandbox design for them comes after March, for Boss to approve.
- **CALL and BUILD specs** (group D): their own item, after this one.
- **NOTE**: by design, VCL grows until NOTE is rare (D31).

##### Verification (every phase)

The four standard checks, `vclc mutate --snapshot`, and for each new meaning: interpreter unit
tests, a conformance case where it is a value function, a ForgeLib self-test case (D34), and
lint. A phase that changes VCL bumps the version line once all its phases are in (as 0.2 and
0.3 did), so Boss updates the Orchestrator once.

### `docs/vep-0.3-file-ops.md`

#### VEP 0.3: file ops and the Job-Pack Router MVP

Status: **design, approved by Boss on 17 Oct 2026**. Phases 0 (D22), 1 (D26, D27), 2 (D28),
3 (D29, D30), 4 (D32, D33) and 5 (D34, D35) are done: the MVP is complete. Nothing below is in the language
until its phase lands.

##### Context

Boss sent a brief (written with another AI) with three parts:
- **Phase 0 is unblocked:** add blank key rows to the FIXTURE lines, to close the 22 SKIP_IF mutation survivors (D20).
- **The Orchestrator is unblocked:** Boss is pasting the VCL 0.2 prompt into the claude.ai project himself.
- **A pivot:** build a single-task MVP, the "Job-Pack Router". It reads a tracker, makes job folders, files PDF test reports from a dump folder, and writes a status back. It needs new file ops, and it would prove ForgeLib in Boss's Excel 2016.

Boss's answers to my questions:
1. **Sandbox only.** It never runs on real folders before March 2027, so the hard constraint stays.
2. **Copy first.** COPY_FILE comes now; MOVE_FILE comes later.
3. **Macros can run** on his work PC.

**Acknowledged:** both backlog items are unblocked. Note that the Orchestrator will need a second update at the end of Phase 4, because the file ops add language.

##### Critique of the File Ops VEP, and the revisions

| # | Issue in the brief | Revision |
|---|---|---|
| 1 | `MOVE_FILE` deletes the source. On a crash, a locked file or a network drop mid-run, files can end up half-filed. | Ship **`COPY_FILE`** first: the source is never removed. MOVE_FILE is a later VEP, after the Excel proof, and will need `ALLOW file_delete` (rule 8). |
| 2 | `CLEAN_TEXT` is not path-safe. A Job ID like `..\..\Windows`, `A/B`, `CON`, `J-1.` or `J*1` would escape the folder or crash FSO. | New value function **`SAFE_NAME(x)`**. It applies CLEAN_TEXT, then returns `""` when the result has any of `\ / : * ? " < > \|` or a character below code 32. It also returns `""` for `.` or `..`, for a trailing dot or space, for a reserved name (CON, PRN, AUX, NUL, COM1-9, LPT1-9, ignoring case and extension), or for anything over 100 characters. |
| 3 | Nothing stops a path from reaching outside the intended folders. | New value function **`PATH_JOIN(base, name, ...)`**. The type checker gives paths a **Path** type (this is the "path text typing" item): only a String `$arg` or a PATH_JOIN of SAFE_NAME results is a Path, and the file ops accept only Paths. At run time, ForgeLib re-checks that every resolved path (`GetAbsolutePathName`) starts with its `$root` followed by `\`. |
| 4 | FSO raises errors for many ordinary cases. Under the standard handler, any of them aborts the whole run halfway. The errors are 70 (file open or locked), 53 (not found), 58 (already exists), 76 (path not found) and network drops. | Each op returns a **status text** into a VAR instead of raising. For COPY_FILE: `Copied`, `Already there` (destination exists with the same size), `Conflict` (destination exists with a different size, so never overwrite), `Missing`, `Locked`, `Too long` (259 characters or more), `Bad name`, `Failed` (with the error number in ForgeInfo). For MAKE_FOLDER: `Created`, `Exists`, `Blocked by file`, `Bad name`, `Failed`. ERROR_COUNT stays reserved for real crashes. |
| 5 | Overwriting a destination. | `CopyFile` is always called with `overwrite:=False`, after a `FileExists` check (race-safe). Overwrite is never offered, so no `ALLOW file_overwrite` is needed. |
| 6 | `MAKE_FOLDER` when the folder exists or its parent is missing. | It is idempotent (`Exists` is fine). It creates missing parents one level at a time, because FSO `CreateFolder` isn't recursive, but only below the root. The root itself must exist: a new value function **`FOLDER_EXISTS(path)`** is checked in PRE. A file with the same name gives `Blocked by file`. |
| 7 | Network-drive latency. | No sleep loops or retries (bounded loops; Ctrl+Break is the only watchdog). One attempt, then a status. Re-runs are safe (rule 16): a second run reports `Already there`. UNC paths (`\\server\share`) work; there are no drive-letter assumptions. |
| 8 | FSO treats `*` and `?` in the source of a CopyFile as wildcards. | SAFE_NAME rejects them, and ForgeLib refuses any source path that contains them. |
| 9 | A copy that silently comes out short. | After the copy, the sizes are compared. On a mismatch the status is `Check copy`. The partial file is never deleted (no Kill or DeleteFile). |
| 10 | How a PDF is matched to a job. | Driven by the tracker: each row names its `Job ID` and `Report File`. That is deterministic, auditable and testable. A pattern search (LIST_FILES) is a later option. |
| 11 | The brief's file list is off. `catalog.yaml` doesn't exist, and a new YAML dependency breaks "standard library first". The file-system mock doesn't belong in `vcl/semantics.py`. | The op catalogue is the existing tables (`validator.py` OPS and VALUE_FUNCS, `vcl_types.py` FUNCS). `semantics.py` gets only the pure functions (`safe_name`, `path_join`) and their conformance cases. The mock file system lives in `vcl_fixtures.py` and `vcl_interp.py`. |
| 12 | Nothing proves that "nothing else changed" on disk. | **`MODIFIES $jobs files`**: files and folders may be added below `$jobs`, and nothing else on disk may change. This extends UNCHANGED to the mock file system: existing files keep their bytes, and nothing is ever removed. |
| 13 | Version and sync. | The new features need **`VCL 0.3`** on the first line, as 0.2 did. The shared reference text and the prompt switch once, in Phase 4. |
| 14 | The spec's file name. | `specs/task_12.vcl` (PROC `RouteJobPacks`), not `job_router.vcl`, to follow the repo's naming. (Was task_11; Boss's weld-log spec took that number first, D24.) |
| 15 | "Prove ForgeLib in Excel" has no deliverable. | Add **Phase 5: the Excel pilot kit**. A sandbox builder, a ForgeLib self-test that runs the conformance cases in VBA, and a 5-step guide for Boss. It is optional and runs when Boss chooses. |

Excel and FSO notes: always `CreateObject("Scripting.FileSystemObject")`, late-bound with no References, which works in Excel 2016. If it is blocked, the ops return `Failed` and log it. The lint bans `DeleteFile`, `DeleteFolder`, `MoveFile` and `Kill`.

##### Phased roadmap

Each phase is one or two PRs: CI green, merge, then the next phase. Every PR runs the four standard checks plus `vclc mutate --snapshot`.

###### Phase 0: baseline cleanup (blank key rows)
- **Change:** the FIXTURE and TEST lines only, in task_01, 02, 04, 05, 06, 08 and 10. Add `+blank(n)` (or a `""` boundary value) to each column that a SKIP_IF tests, then recompute the exact TEST expectations with the interpreter (as D13 did).
- **Frozen copies:** apply the same FIXTURE and TEST lines to the copies in `tests/data/specs_v01/`, so `tests/test_migrate.py` still proves migrate(v01) equals the specs. The tool never touches those lines; re-run `vcl_migrate.py --prove`.
- **Rule 19 warning:** a spec with `SKIP_IF IS_EMPTY(x)` whose fixture column for x has no blank cell gets a warning.
- **Done when:** the SKIP_IF probes are killed and the snapshot score is at least 96% again. D22 is recorded in `DECISIONS.md`, and CLAUDE.md, the README and the plan are updated.

###### Phase 1: language surface (VCL 0.3, no run-time code yet)
Two PRs (D26). **1a (done):** the version line, the three value functions, the Name and Path types, and the meaning of SAFE_NAME and PATH_JOIN (moved here from Phase 2, because the type checker uses `safe_name` for quoted parts). **1b (done):** the ops, MODIFIES `files`, folder FIXTUREs and the validator rules (E9, E10, F6, D27).
- **Version line:** `VCL 0.3` in `parser.py`, `vcl_parse.py` and the validator gate, reusing the VCL_02 pattern.
- **Value functions:** SAFE_NAME(x), PATH_JOIN(base, name, ...) and FOLDER_EXISTS(path).
- **Ops:** `MAKE_FOLDER(<path>, into=<var>)` and `COPY_FILE(<from>, <to>, into=<var>)`. The status VAR must be a String.
- **Types (`vcl_types.py`):** Name and Path. A String ARG used as a base is a Path. PATH_JOIN takes a Path and then Names (SAFE_NAME results or safe literals) and returns a Path. The file ops take only Paths.
- **Grammar:** the MODIFIES `files` form, and a FIXTURE folder form: `FIXTURE <name> folder=<Name> files=<a.pdf>,... [locked=<a.pdf>,...]`. TEST calls pass folder names bare, as they do sheet names.
- **Validator:** every file op path is rooted in an ARG declared by MODIFIES `files` (the copy source may be any rooted Path); the status VAR is declared; a fixture with missing, conflict, locked or unsafe cases gets the rule 19 extension.
- **Docs:** spec.md gets a "VCL 0.3 additions (being built)" section outside the shared text; `DECISIONS.md` gets E8 and above.

###### Phase 2: semantics and mock file system (done: E11, F7, D28)
- **`vcl/semantics.py`:** `safe_name` and `path_join` are done in Phase 1a (D26), with their conformance cases (path traversal, reserved names, trailing dots, wildcards, UNC roots).
- **`vcl_fixtures.py`:** builds folder fixtures as an in-memory tree of path to file record (size, locked), with the same seed rules.
- **`vcl_interp.py`:** runs FOLDER_EXISTS, MAKE_FOLDER and COPY_FILE on the mock with the status rules above. Adds the FILE_EXISTS assertion (already in the validator) and a new `FILE_COUNT("<folder>")`. The UNCHANGED check covers the mock file system.
- **Tests:** a unit test for each status, including locked, conflict, too long and bad name.

###### Phase 3: VBA emitter and runtime
Two PRs (D29). **3a (done):** the compiler, ForgeLib's file helpers and the lint bans. As built,
the helpers are Functions that return the status and also take each path's root, and each has
its own `On Error GoTo` handler instead of `On Error Resume Next` (D29). **3b (done):** the
sandbox builder, `ForgeSandbox_<file>()`, which also closes D28's gap: a TEST fails when the
longer Excel root could change a Too long status (D30).
- **`vcl_codegen.py`:** emits `ForgeSafeName`, `ForgePathJoin`, `ForgeFolderExists`, `ForgeMakeFolder path, status` and `ForgeCopyFile src, dst, status`.
- **`ForgeLib.bas`:** late-bound FSO wrappers, each with a local `On Error Resume Next` that is cleared and restored. They re-check the root prefix, use overwrite False and compare sizes after a copy. No Kill, DeleteFile or MoveFile.
- **`vba_lint.py`:** bans DeleteFile, DeleteFolder, MoveFile, Kill and `CopyFile` outside ForgeLib.
- **Fixture builder (`vcl_fixtures.vba_for_file`):** emits a sandbox builder that creates `Environ$("TEMP")\KGC_ATHENA_SANDBOX_<yyyymmdd_hhnnss>` and writes dummy `.pdf` text files with `Open ... For Output`. It never deletes anything, and a new timestamped folder means it never collides.

###### Phase 4: the MVP spec
Two PRs (D32). **4a (done):** `specs/task_12.vcl`, with its fixtures and TESTs; 29 of 29 mutants
caught. **4b (done):** the language switch, with hard rule 21 and Example 3 (D33).
- **`specs/task_12.vcl`** (`RouteJobPacks`, Function returning the number copied). For each tracker row it takes `SAFE_NAME` of the Job ID and of the Report File, skips bad names (status `Bad name`), runs MAKE_FOLDER on `PATH_JOIN($jobs, id)` and COPY_FILE from `PATH_JOIN($dump, file)`, and writes the status. It declares `MODIFIES $tracker["Status"]` and `MODIFIES $jobs files`.
- **Fixtures:** the cases Copied, Missing, Conflict, Locked, an unsafe ID, and a re-run with `runs=2` (Already there).
- **Run:** `vclc all` and rebuild `dist/forge_module.bas`.
- **Language switch:** the shared reference text and the prompt move to VCL 0.3, then Boss updates the Orchestrator a second time (exact clicks given).

###### Phase 5: Excel pilot kit (optional; Boss runs it when he chooses)
Two PRs (D34). **5a (done):** `dist/forge_selftest.bas`, committed, from `compiler/vcl_selftest.py`.
**5b (done):** `dist/forge_pilot.bas`, `vclc pilot-check` (which replaces the expected JSON files)
and `docs/excel-pilot.md` (D35).
- **`dist/forge_selftest.bas`:** runs every conformance case through ForgeLib in Excel and writes PASS or FAIL to a new sheet. This is the actual "ForgeLib runs in Excel 2016" proof.
- **A guide for Boss** (`docs/excel-pilot.md`): open a blank .xlsm, import 3 modules, run `ForgeSandboxBuild`, run `RouteJobPacks`, then paste the results back.
- **`dist/expected/task_12*.json`:** what the run should show. Claude compares the pasted results automatically.

##### Verification (every phase)

```
python -m unittest discover tests
python compiler/validator.py specs/*.vcl
python compiler/vclc.py all specs/*.vcl -o dist
python compiler/gen_semantics_doc.py --check
python compiler/vclc.py mutate specs/*.vcl --snapshot
```

For Phase 0, also run `python compiler/vcl_migrate.py --prove tests/data/specs_v01/*.vcl`. Excel runs are never required for any phase to merge.

### `docs/vep-0.2-core.md`

#### VEP 0.2 core: the ten additions of VCL 0.2

Status: **design, accepted by Claude under the working policy** (pick the conservative option,
record it, carry on). Boss can overturn any choice; each one has a `DECISIONS.md` id (D16).
Nothing here is in the language until its implementation PR lands. Each lands with spec.md,
the grammar, parser and validator, type checker, interpreter, compiler, ForgeLib, conformance
cases, `docs/vcl-semantics.md` and tests.

Every addition below removes a pattern the 10 specs already spell out the long way, or a gap
the M2 research found. The aim is shorter specs that say what they mean, so the spec-to-VBA
dataset teaches intent, not workarounds.

##### How it lands

| PR | Contents |
| --- | --- |
| A | Value functions: SAME, CLEAN_TEXT, IS_ERROR, PARSE_DATE, IIF, MOD |
| B | Loop and write ops: SKIP_IF, EXIT_LOOP_IF, WRITE_ROW |
| C | MODIFIES and the automatic UNCHANGED check |
| D | `vcl_migrate.py`, the 10 specs moved to `VCL 0.2`, the Orchestrator prompt switched |

Until PR D, specs and the prompt stay `VCL 0.1`. The new features work only under a
`VCL 0.2` version line, and spec.md documents them in a "VCL 0.2 additions" section outside the
text it shares with the prompt. PR D then moves that section into the shared reference text, so
the Orchestrator learns 0.2 in one step. Every `VCL 0.1` spec stays valid under 0.2.

##### The value functions (PR A)

###### SAME(a, b): equal as a person reads it

```text
SAME(<expr>, <expr>)   TRUE when TRIM(a) and TRIM(b) are the same text, ignoring case
```

- Both sides become canonical text (S6), then TRIM (S2), then compare ignoring case.
- So `SAME(" ready ", "READY")` is TRUE, `SAME(25, "25")` is TRUE, and `SAME(25, "25.0")` is
  FALSE. Numbers are not compared as numbers; use IS_NUMBER and `=` for that.
- `SAME(<empty>, "")` is TRUE.
- Replaces the `UPPER(TRIM(x)) = "READY"` pattern (6 times in 5 of the 10 specs) with
  `SAME(x, "Ready")`.
- ForgeLib: `ForgeSame(a, b)`.

###### CLEAN_TEXT(x): tidy typed text

```text
CLEAN_TEXT(<expr>)   TRIM, then every run of spaces, non-breaking spaces, tabs and line
                     breaks inside becomes one space; characters below code 32 are removed
```

- Case is kept. Same whitespace rule as COL's header match (S9), now available to values.
- `CLEAN_TEXT("  W-01 " & Chr(160) & Chr(10) & "  A ")` is `"W-01 A"`.
- ForgeLib: `ForgeCleanText(v)`.

###### IS_ERROR(x)

```text
IS_ERROR(<expr>)   TRUE for an Excel error value (#N/A, #DIV/0!, #VALUE!, #REF!, #NAME?,
                   #NUM!, #NULL!); FALSE for everything else, including the text "#N/A"
```

- Decided as S5 in revision 4; this implements it.
- ForgeLib: `ForgeIsError(v)` (VBA `IsError`).

###### PARSE_DATE(x, "<format>"): text dates, without guessing

```text
PARSE_DATE(<expr>, "<format>")   a real date, or empty when x is not a date in that format
formats: "dd/mm/yyyy"  "dd-mm-yyyy"  "dd.mm.yyyy"  "mm/dd/yyyy"  "yyyy-mm-dd"
```

- A real date value passes through unchanged (time of day dropped).
- Text is TRIMmed, then must match the format exactly. Day and month take 1 or 2 digits, and
  the year takes 4, from 1900 (D17). The date must exist, so 31/02/2026 gives empty.
- The format is required. "03/04/2026" means 3 April or 4 March depending on the PC, so VCL
  never guesses (S4).
- The result is a Variant, so the type checker requires the usual guard:
  `LET(d, PARSE_DATE(CELL($ws, r, c), "dd/mm/yyyy"))` then `IF IS_DATE(d)`.
- ForgeLib: `ForgeParseDate(v, fmt)`, which uses `DateSerial` on the parsed parts and never
  `CDate` or `DateValue`, because those follow regional settings.

###### IIF(cond, a, b)

```text
IIF(<condition>, <expr>, <expr>)   a when the condition is TRUE, else b
```

- **Both a and b are always evaluated**, as in VBA's `IIf` and as with AND/OR in VCL. So an
  IIF branch is never a guard: the type checker treats both branches as unguarded.
- Values only: IIF can't return a Range, Worksheet, Workbook or Dictionary.
- ForgeLib: `ForgeIif(cond, a, b)`.

###### MOD(a, b)

```text
MOD(<expr>, <expr>)   a - b * INT(a / b), as Excel's MOD: the result has the sign of b
```

- `MOD(7, 3)` is 1, `MOD(-7, 3)` is 2, and `MOD(7.5, 2)` is 1.5.
- VBA's `Mod` operator is not used, because it rounds both sides to whole numbers first
  (banker's rounding) and gives the sign of a.
- `MOD(a, 0)` is a run-time error, like `/` by 0. The standard handler logs it.
- It is a calculation, so its arguments need IS_NUMBER guards (rule 15).
- ForgeLib: `ForgeMod(a, b)`.

##### The loop and write ops (PR B)

###### SKIP_IF and EXIT_LOOP_IF

```text
SKIP_IF <condition>         go on with the next pass of the innermost loop
EXIT_LOOP_IF <condition>    leave the innermost loop
```

- Both are structural ops (they start an OP line), and they are allowed only inside LOOP_ROWS,
  LOOP_COLS or FOR_EACH. The validator rejects them elsewhere.
- EXIT_IF stays as it is and leaves the procedure (E1).
- They replace the "whole loop body inside `IF NOT IS_EMPTY(...)`" pattern, which nests every
  step one level deeper:

  ```text
  LOOP_ROWS dir=down from=2 to=LASTROW($weldLog, cSeam) var=r
    SKIP_IF IS_EMPTY(CELL($weldLog, r, cSeam))
    ...
  ```

- VBA: SKIP_IF becomes `If <cond> Then GoTo Next_<n>` with a `Next_<n>:` label just before
  the loop's `Next`, as EXIT_IF already does with `GoTo CleanExit`. EXIT_LOOP_IF becomes
  `Exit For`. VBA has no `Continue`, and every VCL loop compiles to `For` or `For Each`, so
  these are the only forms needed.
- A dir=up loop that deletes rows works unchanged, because SKIP_IF only skips forward.

###### WRITE_ROW(ws, row, v1, v2, ...)

```text
WRITE_ROW(<ws>, <row>, <expr>, <expr>, ...)   writes the values to columns 1, 2, 3, ... of row
WRITE_ROW(<ws>, <row>, <expr>, ..., col=<n>)  starts at column n instead of 1
```

- Each value is written as SET_VALUE writes it.
- It needs at least one value.
- It replaces runs of `SET_VALUE(CELL($out, 1, 1), "...")`, `SET_VALUE(CELL($out, 1, 2), "...")`
  and so on. For example, task_04's header goes from 5 lines to 1.
- `col` is already a reserved option word.
- VBA: each value goes through `ForgeSetValue`, exactly as SET_VALUE compiles. It is not a
  single array write, so each cell gets exactly what SET_VALUE would give it. (Built as one
  `ForgeWriteRow` line that loops over the values; D18.)

##### MODIFIES and the automatic UNCHANGED check (PR C)

###### MODIFIES

```text
MODIFIES  $<arg>                         anything on that sheet: values, fills, formats, rows
MODIFIES  $<arg>["<header>", ...]        values in those columns (row 2 down) only
MODIFIES  $<arg> fills                   fills only
```

- It is a new key, written after PRE. One line per sheet, or per kind of change.
- An argument may have one bracketed line and one `fills` line.
- The validator checks it two ways:
  - **Every write op names a declared sheet.** The ops are SET_VALUE, WRITE_ROW, FORMAT, CLEAR,
    COPY_ROW (target), INSERT_ROW, DELETE_ROW, SORT and WRITE_ARRAY. A write to an undeclared
    sheet is an error.
  - **Nothing is declared but never written.** A declared sheet no op writes to is a warning.
- Columns can't be checked statically, because COL() finds them at run time. The UNCHANGED
  check below covers them.
- Built with three additions (D19): SET_FORMULA, DEDUPE and FILTER are write ops too; the kind
  of change must match the kind of line (fills need `fills`, formats and rows need the whole
  sheet); and a write that doesn't go through a `$sheet` argument is an error.

###### UNCHANGED (automatic, no syntax)

For every TEST of a spec with MODIFIES, the interpreter compares the workbook before the first
run with the workbook after the last run.

- **Every sheet:** cells outside what MODIFIES allows must be identical, as values, fills and
  number formats.
- **Column-declared sheets:** the header row and every other column are compared too. Row
  inserts and deletes count as changes unless the whole sheet is declared.
- **A TEST that stops at PRE:** the whole workbook must be unchanged.

A difference fails the TEST with a line such as
`UNCHANGED: Inventory!A5 was "B-105", now "B-150"`.

This is stronger than today's hand-written collateral TESTs (`COUNTA(...) = PRE_COUNTA(...)`),
which only count cells. Those TESTs stay in the specs, because tests are never removed to make
room. The Excel batch runner, when it returns, gets the same check from `dist/expected/`.

A spec without MODIFIES gets no automatic check. From PR D the validator warns about that, and
every migrated spec has MODIFIES. (D20: a spec that writes nothing gets the check anyway.)

##### Migration (PR D)

`python compiler/vcl_migrate.py specs/*.vcl` rewrites a `VCL 0.1` spec into `VCL 0.2`. It
makes only proven-equivalent rewrites:

| 0.1 pattern | 0.2 |
| --- | --- |
| `UPPER(TRIM(x)) = "LIT"` with LIT already upper case and trimmed | `SAME(x, "LIT")` |
| `UPPER(TRIM(x)) <> "LIT"` (same condition) | `NOT SAME(x, "LIT")` |
| a loop whose whole body is one `IF NOT IS_EMPTY(x)` block | `SKIP_IF IS_EMPTY(x)` then the body, one level up |
| 2 or more consecutive `SET_VALUE(CELL($o, r, k), v)` with k = 1, 2, 3, ... | `WRITE_ROW($o, r, v1, v2, ...)` (or `col=` when k starts above 1) |
| (none) | MODIFIES lines from the sheets the write ops name: a whole sheet when it is CLEARed or rows are added or removed, `fills` when FORMAT is its only write, otherwise the written columns' headers |

The migration counts as done only when, for every spec:

1. the validator reports 0 errors and no new warnings
2. every TEST passes, and every TEST's final workbook and RESULT are identical before and after
3. the TESTs miss no more mutants than before (built as D20: the percentage can't be compared,
   because WRITE_ROW merges lines; mutants of the new SKIP_IF lines are reported separately)
4. the new UNCHANGED check passes on every TEST

The literal in a SAME rewrite keeps its original upper-case text (`SAME(x, "READY")`). Changing
the case would be a cosmetic edit beyond what was proven.

##### Found while writing this (fixed in PR B: S17, `ForgeSetValue`)

SET_VALUE compiles to a plain `.Value = <expr>`. When the value is text that Excel would read as
something else ("1-2", "25", "TRUE", "=A1"), Excel converts it. The interpreter keeps it as
text, so the two can disagree. The literal texts in the 10 specs are plain labels ("Short",
"Days Open"), but some computed values are TRIMmed keys: task_01 writes part number "1001" and
task_04 writes seam "101" as text, which Excel stores as numbers. Every current TEST gives the
same result either way, because COUNTIF and the snapshot compare canonical text (S6), so nothing
fails today. It is still a real difference between the interpreter and Excel. The fixture builder already guards
this case (`needs_text_guard`). Proposed fix, with its own conformance case: SET_VALUE and
WRITE_ROW go through a ForgeLib `ForgeSetValue` that applies the same guard. It is tracked as
the first step of PR B.

##### Out of scope for 0.2 core

- List syntax (`cols=[...]`), FILTER, DEDUPE with headers, SET_FORMULA, sheet and file ops:
  MVP plan item 4.
- Classes, events and form keys: later VCL 0.2 work (roadmap).
- NOTE stays the escape hatch.

### `docs/vcl-m2-findings.md`

#### VCL M2/M3 research: grammar, types and semantics (findings)

Prototype work for milestones M2 and M3 of `docs/vcl-language-plan.md`, done outside the repo
and tested against the 10 specs (revision 3), Example 1 of the Orchestrator prompt and a BUILD
example. Nothing here changes the language yet. Every recommendation is a decision or a VEP
for you to approve.

##### What was built (all tested: 31 unit tests, 66 conformance cases)

| File | What it is |
| --- | --- |
| `vcl/grammar.lark` | The formal grammar of VCL 0.1 rev 3, one start rule per key line |
| `compiler/vcl_parse.py` | Parser built on the grammar: file structure, key order, OP nesting. Never crashes |
| `compiler/vcl_types.py` | Type checker with flow-sensitive narrowing |
| `vcl/semantics.py` | Reference meaning of the core value functions |
| `tests/conformance_cases.py` | 66 conformance cases, shared by tests, docs and the future Excel batch |
| `docs/vcl-semantics.md` | Generated reference: decisions S1 to S11 plus the conformance tables |

##### 1. Grammar findings

**G1. The language is unambiguous.** The grammar builds as LALR(1), which Lark refuses to do
for an ambiguous grammar. All 10 specs and Example 1 parse. The parser also survived 400
randomly damaged specs without crashing.

**G2. Options vs comparisons inside calls.** `DICT_ADD(d, k, v, mode=sum)` and
`SET_VALUE(c, got = 0)` look the same to a parser. The grammar resolves this by making option
keys reserved words: dir, from, to, var, in, mode, into, key, order, header, what, fill,
numfmt, bold, width, style, cols, col, crit, readonly, format, save, after, name, match.
*Recommendation:* make the reserved list official. The validator rejects VAR names from the
list, and a comparison on such a name needs parentheses.

**G3. `DEDUPE(..., cols=1,2, ...)` is ambiguous** (is `2` a column or the next argument?).
*Recommendation (VEP):* list syntax `cols=[1, 2]`. The grammar already supports lists, and the
VCL 0.2 DO step (`reads=[...]`) needs them too.

**G4. BUILD folder fixtures are undefined.** The BUILD example's `fixture=folder_01` doesn't
parse, because FIXTURE only defines `.xlsx` workbooks. *Recommendation (VEP):* a FOLDER
fixture (`FIXTURE folder_01/ files=3 pattern=*.xlsx from=<workbook fixture>`) or a rule that
BUILD tests use workbook fixtures only.

**G5. A FIXTURE header can't contain a comma** ("Qty, kg"), because commas separate columns.
*Recommendation (VEP):* allow quoted headers, `cols=A:"Qty, kg",B:Part No`.

**G6. Strings use doubled quotes as the escape**, like VBA: `"Say ""hi"""`. Revision 3 never
said so. *Recommendation:* add this one line to spec.md.

**G7. Operator precedence now matches VBA:** arithmetic, then `&`, then comparison, then NOT,
AND, OR. `a < b < c` is rejected; VBA would silently compare a Boolean with c.
*Recommendation:* add the precedence table to spec.md.

##### 2. Type system (proposed for the validator)

**Types:** Num, Text, Date, Bool, Cell (a raw cell value: empty, number, text, date or error),
Sheet, Book, Range, Dict, Coll, Arr. VAR types map from VBA: Long/Double to Num, String to
Text, Variant to a flow-typed value.

**The core rule:** a raw Cell can't be used in arithmetic, in `<` `>` `<=` `>=`, or compared
with `=` to a number or date, and can't be assigned to a Long, Double or Date variable, until
an enclosing `IF IS_NUMBER(...)` or `IF IS_DATE(...)` narrows it. One-line IFs, ELSE branches
and EXIT_IF narrow too.

**T1. It works on real specs.** 9 of the 10 specs and Example 1 type-check as written.

**T2. task_06 can't be proven safe.** It guards a date comparison through a flag
(`IF NOT bad`) instead of the check itself. It is safe at runtime, but no checker can follow a
flag. The fix is a one-line change, proved equivalent over all 20 input combinations:

```
OP           IF NOT bad                                   (before)
OP           IF IS_DATE(expDate)                          (after)
OP             IF expDate < TODAY THEN LET(bad, TRUE)     (unchanged)
```

*Recommendation:* apply this edit, and add the style rule "guard with the check itself, never
with a flag".

**T3. Short-circuit trap caught.** `IF IS_NUMBER(x) AND x > 5` crashes in VBA when x is text,
because VBA evaluates both sides of AND. The checker rejects it. The spec already warned about
this in prose; now it is enforced.

**T4. Writes cancel guards precisely.** A write to the same cell, or a whole-sheet change
(CLEAR of a range, COPY_ROW, SORT, DELETE_ROW), cancels the guards it could affect. Writes to
other cells keep them. This is sound because PRE guarantees every COL() lookup found its
header, and different header names can't match the same header cell.

**T5. Dictionary values are tracked.** `DICT_GET(..., into=n)` into a Long is only allowed
when the dictionary's values are numbers (from `mode=sum` or `mode=count`, or guarded values).

**T6. 11 mistakes caught, 8 valid patterns accepted** (tests/test_types.py). Caught: the AND
trap, raw cell into a Long, raw arithmetic, a guard cancelled by a write or a SORT, an
unguarded mode=sum, a missing `$`, unguarded date comparison, cell = 0, a flag guard, and a
guard wrongly carried into a loop.

##### 3. Semantics decisions (S1 to S11, full table in docs/vcl-semantics.md)

The most important ones, because plain VBA gets them silently wrong:

| Id | Decision | The VBA trap it avoids |
| --- | --- | --- |
| S1 | IS_EMPTY includes spaces, non-breaking spaces, tabs and line breaks | Copy-pasted "blank" cells holding character 160 |
| S2 | TRIM also removes non-breaking spaces and line breaks | VBA Trim only removes ordinary spaces |
| S3 | IS_NUMBER accepts "25" but rejects "1,250", "25%", "1e3" | Regional settings decide what "1,250" means |
| S4 | IS_DATE is true only for real dates | "03/04/2026" could be March or April |
| S6 | Values become text the same way on every PC: dates as yyyy-mm-dd, "." as the decimal point, errors as "#N/A" | CStr on a date depends on regional settings; Trim on a #N/A cell crashes with a type mismatch |
| S7 | A cell holding the number 25 equals the text "25" | In VBA, `cell = "25"` is False when the cell holds a number |
| S10 | Dictionary keys compare as text, ignoring case | VBA's Dictionary treats 1001 and "1001" as different keys |

**Consequence for ForgeLib:** every text conversion, comparison with text and dictionary key
must go through a ForgeLib helper. Inline VBA would hit these traps. In particular, any `#N/A`
in a register crashes a macro that calls VBA's Trim on it.

**S5, IS_ERROR (VCL 0.2 candidate).** Revision 3 has no way to detect error cells. Under S1 to
S4 an error is not empty, not a number and not a date, so most specs already treat it as
"invalid", which is the right outcome. An explicit IS_ERROR is still needed for reports.

##### 4. Recommendations for the repo (in order)

1. **Decisions (DECISIONS.md):** reserved option words (G2), string escaping (G6), precedence
   (G7), semantics S1 to S11, and the style rule from T2. These clarify revision 3 rather than
   change it.
2. **Spec edit:** the task_06 rewrite (T2).
3. **M2 integration:** adopt `vcl/grammar.lark` as the normative syntax, with Lark pinned as a
   dependency (`lark==1.3.1`, pure Python). Either rebuild `compiler/parser.py` on it, or keep
   the hand-written parser and test it against the grammar on every spec. Add the type checker
   as a validator stage.
4. **M3 seed:** `vcl/semantics.py` becomes the core of the reference interpreter. The
   conformance cases move to `vcl/conformance/` and later become the Excel conformance batch.
5. **VEPs to write:** list syntax (G3), folder fixtures (G4), quoted headers (G5), IS_ERROR (S5).
