# VBA Forge

VBA Forge is a VBA-only code generator for Excel automation in pressure-vessel fabrication
registers (BOM, weld log, NDE, NCR, calibration and similar). An AI writes each task as a spec in
VCL (VBA Command Language): Claude, in the claude.ai Orchestrator and, through Claude Code, in the ATHENA
desktop app (`docs/athena-app.md`, D68, D147). VBA Forge turns the spec into VBA and proves the macro works with
tests. Only the request-to-VCL step may go online; the toolchain and the VBA stay offline (D69). Each verified spec, with its task in plain English and its proven VBA,
becomes training data for our own model, trained on in-house data only: either from zero or, since D102, a small
open-weight model tuned on it, whichever scores better on the benchmark
(`DECISIONS.md` D25; a spec ATHENA's AI writes counts once the toolchain proves it, D70). From March 2027 that model writes VCL from plain English (D31,
`docs/ai-plan.md`) and the VBA for it, which is used only when a VBA simulator proves it against the recipe's own TESTs;
otherwise the compiler's VBA is used (D90, `docs/ai-vba-plan.md`). It is trained and kept on the new PC's 300 GB
(D91, `docs/athena-storage-plan.md`).

## Current phase

**Phase 0, Foundation (Oct 14 to 31, 2026): Gate 0 is met.** ATHENA.exe is built and waits for IT (D69); ATHENA
Offline (version 5) runs in a browser with nothing installed, and Boss has it working on his work PC (D86 to D89,
D101). The corpus is complete: 150 proven request and recipe pairs, 15 held out (D96). The VBA simulator runs every
compiled macro without Excel and checks it against its TESTs, all 165 specs, examples and pairs (D98 to D100).
The data generator makes repairs and contrast examples from the pairs, and every training request has three
checked paraphrases (D103, D104). Next: ATHENA fills KGC's own Excel and Word documents (D105, `docs/kgc-documents-plan.md`), ending with the
benchmark; then, in Boss's order (D101): ATHENA Offline version 7, storage S1, the VCL
memory and the day-one kit; from March 2027 the new PC's 300 GB as ATHENA's home (D91). All development runs in the
cloud. Every check is automated; running the generated VBA in Excel is optional and never blocks work.

See `CLAUDE.md` for the working rules, `docs/vcl-mvp-plan.md` for the build sequence,
`DECISIONS.md` for the decisions so far and `docs/VBA_Forge_Project_Roadmap.docx` for the full
plan (its phase list is the plan of 14 Oct 2026; the current order is in `CLAUDE.md`, D73).

## Check, test and build the specs

From the repo root, with Python 3.11:

```
python -m pip install --require-hashes -r requirements.txt    # once: lark, pinned
python -m unittest discover tests
python compiler/validator.py specs/*.vcl
python compiler/vclc.py all specs/*.vcl -o dist
python compiler/vclc.py mutate specs/*.vcl --snapshot          # how strong each spec's tests are
```

The validator checks the spec.md rules, the formal grammar (`vcl/grammar.lark`) and the types
(every calculation and date comparison guarded). It prints one line per problem, as
`path:line: error|warning: message`, and ends with `N files checked: N errors, N warnings`. It
exits 1 if there is any error or no files were given; warnings alone exit 0.

`vclc all` runs the validator, then every TEST in the reference interpreter, then builds:

- `dist/forge_selftest.bas` (committed): the ForgeLib self-test, every conformance case run
  through ForgeLib in Excel (D34)
- `dist/forge_pilot.bas` (committed): the Excel pilot of task_12; paste its results back for
  `python compiler/vclc.py pilot-check RESULTS specs/task_12.vcl` (D35, `docs/excel-pilot.md`)
- `dist/forge_module.bas`: one paste-ready module, the ForgeLib runtime plus one procedure per
  spec. It is committed, so you can copy it any time; CI fails if it is out of date.
- `dist/forge_fixtures.bas`: one `ForgeFixture_<file>(wb)` builder per fixture file, with exactly
  the data the interpreter tested on.
- `dist/expected/*.json`: for every TEST, the expected RESULT, ERROR_COUNT and final workbook
  state, so any future Excel run can be compared automatically.

GitHub Actions runs all of this on every push and pull request.

## ATHENA from the command line

`python compiler/vclc.py ask "<request>"` runs one request the way the ATHENA app will
(`docs/athena-app.md`, D72). It asks the AI for the spec (Claude Code by default, D147; `--ai fake --replies
FILE` gives scripted replies), proves the spec with the toolchain above, and sends problems back
for up to 2 more tries. It then saves the module, with a starter macro for the real sheet names
given as `--arg ws="Orders"`. Answers to the AI's questions go in `--answer "..."`. Each run is kept
in `Documents/ATHENA/runs/` (or `--data DIR`), never in the repo.

## ATHENA Offline

ATHENA in the browser, with nothing installed (`docs/athena-offline.md`, D86): a zip with a double-click launcher,
three tiny local servers (Node.js, Python, Windows PowerShell) and a page that runs this repo's toolchain through
Pyodide. `python packaging/build_offline.py` builds it into `build/offline/`; a manual run of the "Build ATHENA
Offline" workflow from `main`, with "release" ticked, publishes it as `athena-offline-v<N>`. A ready-made demo for
colleagues, an invented NCR register with three proven recipes and a Word guide, is in `docs/demo/` (D88).

## The AI and the VBA (D90)

From March 2027 our own model writes the VCL recipe from plain English and, by Boss's decision of 17 Nov 2026, the VBA from that proven recipe, with its context and memory in VCL (`docs/ai-vba-plan.md`). Its VBA is used only when it passes the recipe's own TESTs in a VBA simulator; otherwise ATHENA gives the compiler's VBA.

## Dataset count

Dataset count: 150 proven pairs of the planned 150: 135 in `data/verified/` and 15 held out in
`data/eval/` (D96). Stage A Phase 6 is complete.

## Progress log

- **2026-10-14:** Repo set up. Added the 10 task specs (VCL 0.1 rev 2), `vcl/spec.md`, the
  Orchestrator prompt, the starter checker and the roadmap; all 10 specs pass the checker. Added
  the project folders, `.gitignore` and the spec-check CI workflow.
- **2026-10-14:** VCL 0.1 revision 3: synthetic fixtures only (`fixture=target` removed),
  COUNTIFS/SUMIFS assertions, per-column fixture seeds, and exact goal TESTs for task_07 and
  task_08.
- **2026-10-14:** `compiler/parser.py` and `compiler/validator.py` replace the starter checker,
  with unit tests in `tests/`. All 10 specs validate with 0 errors (task_04 gets a size
  warning).
- **2026-10-16:** MVP toolchain integrated: grammar, type checker, reference interpreter, VBA
  compiler, ForgeLib runtime, VBA linter, mutation scorer and the `vclc` CLI. One fixture
  generator for everything. VCL 0.1 revision 4 records the M2 decisions (`DECISIONS.md`);
  task_06 rewritten so its date check is provably guarded. The validator also runs the grammar
  and the type checker. All 10 specs check, pass their 39 TESTs and compile to lint-clean VBA.
- **2026-10-17:** VCL 0.1 revision 5: fixtures that catch wrong macros. New FIXTURE parts
  `stale=<n>`, `+boundary(...)`, `+dupes(n)` and `reldates(lo, hi)`, and rule 19 (validator
  warnings). All 10 specs' fixtures and goal TESTs upgraded (no OP line changed); the
  whole-workbook mutation score rose from 84% to 96.4%, and every surviving mutant is
  equivalent.
- **2026-10-17:** VCL 0.2, PR A: the six value functions SAME, CLEAN_TEXT, IS_ERROR,
  PARSE_DATE, IIF and MOD, through the whole toolchain (semantics and 52 new conformance
  cases, validator, type checker, interpreter, compiler, ForgeLib). They work only in specs
  that start with `VCL 0.2`; the 10 specs and the Orchestrator prompt stay `VCL 0.1` until
  the migration PR.
- **2026-10-17:** VCL 0.2, PR B: SKIP_IF, EXIT_LOOP_IF and WRITE_ROW. SET_VALUE, WRITE_ROW and
  COPY_ROW now keep text as text in Excel (`ForgeSetValue`), closing a gap between the
  interpreter and Excel for keys like "1001".
- **2026-10-17:** VCL 0.2, PR C: MODIFIES says which sheets, columns and fills a spec may change.
  The validator checks every write against it, and the interpreter checks every TEST cell by
  cell (UNCHANGED). Nothing changes for the 10 specs until PR D adds MODIFIES lines to them.
- **2026-10-17:** VCL 0.2, PR D1: `compiler/vcl_migrate.py` moved the 10 specs to VCL 0.2 (SAME,
  SKIP_IF, WRITE_ROW, MODIFIES), with proven rewrites only: every TEST gives the same RESULT
  and final workbook, and the TESTs miss no more mutants than before (15). The new SKIP_IF
  lines expose 22 mutants no TEST catches, because no fixture has blank key rows; with them
  the snapshot score reads 90.9%. The Orchestrator prompt switches in PR D2.
- **2026-10-17:** VCL 0.2, PR D2: spec.md and the Orchestrator prompt teach VCL 0.2 (the new
  functions, SKIP_IF, EXIT_LOOP_IF, WRITE_ROW, MODIFIES and hard rule 20); Example 1 migrated.
  The Orchestrator Project on claude.ai needs the new prompt.
- **2026-10-17:** Repo renamed KGC-ATHENA. Phase 0 of the Job-Pack Router plan
  (`docs/vep-0.3-file-ops.md`): blank key rows in the fixtures, so every SKIP_IF is proven by a
  TEST. Snapshot mutation score 96.1% (370 of 385); the 15 left are the D14 equivalents.
- **2026-10-17:** FORMAT fill names (`fill=red` and the rest) now work in the interpreter and
  the compiler (PR #18). task_11 HighlightRejectedWelds added: Boss's weld-log spec from the
  Orchestrator, unchanged. It checks, passes its 5 TESTs and compiles to lint-clean VBA. Snapshot
  mutation score 95.1% (389 of 409); task_11 catches 19 of 24, and its 5 survivors are
  explained in D24.
- **2026-10-18:** Standing rule D25, "Original model and context data": the March 2027 model is
  designed and trained from zero on in-house data only (no pre-trained weights, no outside
  code, datasets, prompts or retrieval). The roadmap .docx, CLAUDE.md and the context file say so.
- **2026-10-18:** Job-Pack Router Phase 1a: the `VCL 0.3` line and SAFE_NAME, PATH_JOIN and
  FOLDER_EXISTS. The type checker accepts a path only when it starts from a String `$argument`
  and every part is SAFE_NAME(...) or a safe literal, so no path can climb out of its root.
  Every VCL 0.2 spec gives the same results under 0.3. Snapshot mutation score unchanged (95.1%).
- **2026-10-18:** Job-Pack Router Phase 1b: MAKE_FOLDER and COPY_FILE (each writes a status
  into a String variable instead of stopping the run), `MODIFIES $root files`, and folder
  FIXTUREs with locked files. The validator checks every rule; the mock file system that runs
  them comes in Phase 2.
- **2026-10-18:** Job-Pack Router Phase 2: the interpreter runs FOLDER_EXISTS, MAKE_FOLDER and
  COPY_FILE on a mock file system in memory, with a status for every case (Copied, Already
  there, Conflict, Locked, Missing, No folder, Bad name, Too long, ...), the FILE_EXISTS and
  FILE_COUNT assertions, and an UNCHANGED check for files. A sample router spec passes all its
  TESTs, which catch 29 of its 31 mutants (the other 2 change nothing). Phase 3 waits for Boss.
- **2026-10-19:** Job-Pack Router Phase 3a: the compiler turns SAFE_NAME, PATH_JOIN,
  FOLDER_EXISTS, MAKE_FOLDER and COPY_FILE into calls of new ForgeLib helpers. They use a
  late-bound FileSystemObject, never overwrite, delete or retry, and return the interpreter's
  status for every case. The linter now bans Kill, Shell, deleting, moving, renaming, the
  registry and SaveAs, and allows file writes only inside those helpers (D29).
- **2026-10-19:** Job-Pack Router Phase 3b: `forge_fixtures.bas` gets a sandbox builder,
  `ForgeSandbox_<file>()`, which makes each fixture's folders and files (exact sizes, locked
  files held open) in a new folder below `%TEMP%` and never touches anything else. A TEST now
  fails when a path is so close to the Windows length limit that Excel's longer sandbox root
  could change its status (D30). Phase 3 is done; Phase 4 (the router spec, task_12) waits for Boss.
- **2026-10-19:** The AI plan, `docs/ai-plan.md` (D31, approved by Boss): our own model will
  write VCL, never VBA, and the compiler stays the only thing that writes VBA, so every model
  output is proven by the toolchain without Excel. Planned VCL changes (a `GOAL` line, a
  formatter, error codes, fewer NOTE steps) come after the MVP.
- **2026-10-20:** Job-Pack Router Phase 4a: `specs/task_12.vcl` RouteJobPacks, the router MVP
  spec (VCL 0.3). For each tracker row it makes the job's folder and copies the job's report into
  it from the dump folder, never overwriting or deleting, and writes the status back. Its TESTs
  show every status on a row of its own, a re-run, and two PRE failures, and catch all 29 of its
  mutants. 12 specs; snapshot mutation score 95.4% (418 of 438). Next: 4b, the switch of the
  reference text and the Orchestrator prompt to VCL 0.3 (D32).
- **2026-10-20:** Job-Pack Router Phase 4b: spec.md and the Orchestrator prompt teach VCL 0.3.
  They have the file ops and their statuses, a new hard rule 21 for files, rule 19's checks for
  blank cells and locked files, a corrected ROLE line (the compiler writes the VBA), and a
  proven Example 3 that copies files (D33). Boss pastes the new prompt into the Orchestrator
  Project once.
- **2026-10-20:** Job-Pack Router Phase 5a: `dist/forge_selftest.bas`, the ForgeLib self-test.
  Pasted next to `forge_module.bas` in Excel, it runs all 163 conformance cases through ForgeLib
  and writes PASS or FAIL for each, plus one line to paste back. It is the first check of ForgeLib
  in real Excel 2016, and it runs only when Boss chooses (D34).
- **2026-10-20:** Job-Pack Router Phase 5b: `dist/forge_pilot.bas` runs task_12's TESTs in Excel,
  each on fresh synthetic sheets and a new sandbox, and writes lines to paste back;
  `vclc pilot-check` compares them with the interpreter line by line. `docs/excel-pilot.md`
  gives the steps. The router MVP is complete; running it in Excel is optional (D35).
- **2026-10-20:** Item 2 of the MVP plan, the rest of revision 3, is designed in
  `docs/vep-0.4-rev3-rest.md` (D36): seven phases, starting with the interpreter catching up
  with what already compiles. Ops that would open or save real workbooks wait until March.
- **2026-10-20:** Item 2, Phase 1: the interpreter now runs the array ops, INSERT_ROW,
  SELECT_CASE, LOG, MSG, RANGE, SHEET, FILE_NAME (S20) and FOR_EACH over SHEETS and CELLS, so
  specs that use them can be proven by TESTs. No language change (D37).
- **2026-10-20:** Item 2, Phase 2: DEDUPE runs everywhere (interpreter, compiler, ForgeLib), with
  key columns as a list, `cols=[1, 2]`, in the new `VCL 0.4` line. It keeps the first row of each
  key and never deletes a row with a blank or error key cell (S21, D38).
- **2026-10-20:** Item 2, Phase 3: FIND and IS_NOTHING run everywhere. FIND gives the first cell,
  row by row, that is SAME as the value (or holds it, with `match=part`), or NOTHING; ForgeFind
  loops itself instead of using Excel's Range.Find (S22, D39). Also fixed: the type checker now
  forgets cell guards after WRITE_ARRAY (#35).
- **2026-10-20:** Item 2, Phase 4a: ADD_SHEET and SHEET_EXISTS run everywhere, on a Workbook
  argument declared with `MODIFIES $book sheets`. A sheet is only ever added: a bad name (S23) or
  one already used stops the run first. Also fixed: the D20 UNCHANGED check now runs for VCL 0.4
  specs too (#37).
- **2026-10-20:** Item 2, Phase 4b: COPY_SHEET runs everywhere. It needs `name=` (checked first,
  never a replacement) and copies into the workbook of its sheet, under `MODIFIES $book sheets`
  (D41).
- **2026-10-20:** Item 2, Phase 5: FILTER runs everywhere. Below the header, a row stays visible when
  its cell is SAME as the value and is hidden otherwise; nothing is deleted and AutoFilter is never
  used. The new VISIBLE_COUNT assertion counts what stays visible. LASTROW no longer depends on
  hidden rows in Excel (D42).
- **2026-10-20:** Item 2, Phase 6: SET_FORMULA runs everywhere. A formula is checked against an Excel
  2016 allowlist (no Microsoft 365 function, nothing outside the workbook) and written in Excel's
  English form; TESTs check its text with FORMULA, since only Excel can calculate it (D43).
- **2026-10-20:** Item 2, Phase 7a: LIST_FILES and ITEMS run everywhere. A spec can list the files
  directly in a sandbox folder that match `*`/`?` patterns, in an order that is the same on every PC
  (S24, D44).
- **2026-10-20:** Item 2, Phase 7b: READ_TEXT and WRITE_TEXT run everywhere, each with a status
  (like COPY_FILE): text is printable ASCII only (S25), and WRITE_TEXT only ever adds a new file.
  Folder FIXTUREs can hold text files, and FILE_TEXT checks what was written (D45). Every phase of
  item 2 is now in the toolchain; spec.md and the prompt move to VCL 0.4 next.
- **2026-10-20:** Item 2, the switch: spec.md and the Orchestrator prompt teach VCL 0.4. They have
  every op item 2 made provable, with its meaning, a new hard rule 22 for sheets and formulas, and
  rules 10, 19, 20 and 21 grown to match; ops no TEST can prove (ACTIVE_SHEET, and OPEN_BOOK,
  SAVE_AS and CLOSE_BOOK until March 2027) are no longer taught. Every spec gives the same
  results under 0.4 (E12, D46). Boss pastes the new prompt into the Orchestrator Project once.
  Item 2 is complete.
- **2026-10-21:** Review pass after item 2. Two Orchestrator dry runs wrote nine specs from the
  prompt alone; where the prompt's words differed from the tools, the words were fixed (no
  meaning changed): `[Header]` ranges include the header cell, keys are not trimmed, assertions
  have no NOT, and the VAR types, fill colours and formula references are spelled out. A failing
  TEST now says which assertion failed and what it measured. Stale docs refreshed, and a new test
  keeps the reference text and the validator in step (D47).
- **2026-10-21:** ForgeLib fixes from a strict review of the item 2 VBA (D48). COPY_SHEET can no
  longer rename a sheet of the wrong workbook. Excel and the interpreter now agree on sheet names
  above U+7FFF and on DEDUPE keys. A formula never lands as text in a Text-formatted cell, and
  text-file paths must be plain ASCII.
- **2026-10-21:** CALL and BUILD specs designed in `docs/vep-0.5-build.md` (D49): a BUILD (several
  procedures making one tool) becomes provable the way every op of item 2 did. CALL keeps a
  Function's result, MODIFIES follows the arguments, BUILD TESTs run in the interpreter, and the
  compiler writes one module per BUILD. Forms and add-ins wait. Five phases, then one switch to
  VCL 0.5.
- **2026-10-21:** VEP 0.5 Phase 1: the `VCL 0.5` line, `CALL(..., into=)` for a Function's result,
  and the BUILD rules in the validator and type checker (E13, E14, D50). Sheets pass as
  `$arguments`, so MODIFIES follows them. There is no recursion, FLOW must match the CALLs, and
  modMain.Run only starts the tool. A sample BUILD (NcrReview) validates clean; Phase 2 will run its
  TESTs.
- **2026-10-21:** A second review pass, done at the same time by another session (PR #48) and folded
  in by #51 (D51). Two more Orchestrator dry runs; the prompt asks for one TASK until BUILD can be
  tested, and states rule 5's PRE_ measure. ForgeSort gives every sort option, LIST_FILES leaves
  out hidden files, the linter closes more gaps (FileCopy, Workbooks.Open and more), and formulas
  can't name a missing sheet. Every spec's result is unchanged.
- **2026-10-21:** VEP 0.5 Phase 2: the interpreter runs a 0.5 BUILD's TESTs through
  modMain.RunHeadless. Each CALL runs its procedure with its own PRE and error handling, as the
  VBA will, and values convert to their parameter types. The UNCHANGED check covers the whole tool
  (D52). The sample BUILD proves its three TESTs.
- **2026-10-21:** VEP 0.5 Phase 3: `vclc build` writes each 0.5 BUILD as one paste-ready module,
  `dist/builds/<NAME>.bas`, lint-clean. CALL `into=` compiles to a Function call. The mutation
  scorer covers every procedure of a BUILD except modMain.Run, which no TEST calls (D53). The
  sample BUILD's TESTs catch 33 of 34 mutants; the survivor is an equivalent mutant.
- **2026-10-21:** The AI context file grows to about 400 KB (Boss's cap is 3 MB). Its appendices
  are copied from the repo by `compiler/gen_context.py`: the full language reference, every spec with
  its VBA, DECISIONS.md, the semantics, ForgeLib, the brief, the plans and the designs. A unit test
  and CI keep the copies up to date (D54).
- **2026-10-21:** VEP 0.5 Phase 4a: `ROW_OF(<range>)` gives the row FIND found, so a spec can
  change another column of that row, and `DEDUPE(..., into=n)` counts the rows it removed. Both
  need `VCL 0.5` and are taught at the switch to 0.5 (D55).
- **2026-10-21:** VEP 0.5 Phase 4b: a header the spec writes to row 1 itself (a new "Checked"
  column, say) counts as checked for rule 14 in VCL 0.5, and its column must be declared with the
  whole sheet in MODIFIES (D56).
- **2026-10-21:** VEP 0.5 Phase 4c: a TEST names a sheet whose name has spaces in single quotes,
  as Excel does (`VALUE('Open NCRs'!B1)`), in VCL 0.5. All four review gaps are closed (D57).
- **2026-10-21:** VEP 0.5 Phase 5, the switch: spec.md and the Orchestrator prompt teach VCL 0.5.
  A request one TASK can't do now becomes a BUILD of TASKs joined by CALL, with hard rule 23 and a
  proven Example 4 (`vcl/examples/example4_build.vcl`: 3 TESTs, 34 of 34 mutants caught). The
  review gaps (ROW_OF, DEDUPE `into=`, a header the spec adds, quoted sheet names) are taught too.
  Boss pastes the new prompt into the Orchestrator Project once (D58). Item 3 is complete.
- **2026-10-21:** Item 4, the AI plan's Stage A, is designed in `docs/vep-0.6-stage-a.md` (D59):
  error codes, a `GOAL` line, a formatter, the 150-task corpus, the data generator and the
  benchmark, in eight phases. No training before March 2027.
- **2026-10-21:** Stage A Phase 1: every message the checks give now has a stable code (V validator,
  G grammar, T type checker, X fixture, R TEST run; 452 in all), shown after the message on the
  command line (`error: missing KIND [V060]`) and listed in `docs/error-codes.md`. A tool and a
  unit test keep new messages coded (D60).
- **2026-10-21:** Stage A Phase 2: the toolchain reads `VCL 0.6` and the `GOAL` line, one plain-English
  sentence per spec that is required from 0.6 (an error before). Older specs stay valid with the same
  results; `compiler/vcl_goal.py` adds the GOAL lines to a spec. spec.md and the prompt still teach 0.5
  until the switch in Phase 4 (E15, D61).
- **2026-10-21:** Stage A Phase 3: `python compiler/vclc.py fmt` gives every spec one canonical text
  (`--check` and `--write` too), and proves each time that it changed only layout: the same tokens, the
  same nesting, the same validator messages. The committed specs and examples were already canonical (D62).
- **2026-10-21:** Stage A Phase 4, the switch: spec.md and the Orchestrator prompt teach VCL 0.6. Every
  spec starts with a GOAL line (hard rule 24) and is written in the one canonical layout; Examples 1, 3
  and 4 have their GOAL lines. Two Orchestrator dry runs passed every stage first time and gave small
  wording fixes. Boss pastes the new prompt into the Orchestrator Project once (D63).
- **2026-10-21:** Stage A Phase 5: the corpus tooling. `data/verified/` holds pairs of a plain-English
  request and the spec the toolchain proved (`c001` to `c012` are the 12 committed specs, each with a
  request and a GOAL line). `python compiler/vclc.py corpus` checks every pair (valid, canonical, TESTs
  pass, lint-clean build, at least 90% of the catchable mutants caught), `corpus-add` proves and stores a
  new one, and `export` writes the dataset with its VBA compiled fresh. `docs/corpus-plan.md` plans the
  other 138 (D64).
- **2026-10-21:** Stage A Phase 6, batch 1: 20 more pairs (c013 to c032). Helpers who saw only the Orchestrator
  prompt wrote the specs; each passed the whole toolchain before it was stored, 18 in `data/verified` and 2
  held out in `data/eval`. The corpus has 32 of 150 pairs. The failed attempts are kept as repair seeds and
  `data/gaps.md` logs what VCL could not say (D65).
- **2026-10-21:** Stage A Phase 6, batch 2: 20 more pairs (c033 to c052), 18 in `data/verified` and 2 held out in
  `data/eval`, with 3 more BUILDs. The corpus has 52 of 150 pairs. The pairs catch 656 of the 657 catchable
  mutants; every equivalent survivor was read against its spec. `data/gaps.md` grew with new language gaps, prompt
  wording problems and a tooling table (D66).
- **2026-10-30:** Two BUILD rules found after the switch: a BUILD may not split SET_FORMULA from row
  moves, or FILTER from SORT, across its TASKs, and it needs a wrong-sheet TEST when RunHeadless has PRE (D67).
- **2026-10-30:** Item 5, the ATHENA desktop app, designed (`docs/athena-app.md`, D68 to D71): a
  window where a person types a request; ATHENA asks ChatGPT Codex for the VCL, proves it with the
  toolchain and saves the VBA. D25 now lets a proven Codex spec become training data (D70). The repo
  stays public and synthetic; ATHENA keeps its runs outside it. Nothing built yet; Phase 1 is next.
- **2026-10-31:** Item 5 Phase 1, the ATHENA engine (D72): `python compiler/vclc.py ask "<request>"`
  asks the AI (Codex, or a fake AI for the tests) for the spec, proves it with the toolchain, sends
  problems back for up to 2 more tries, and saves a .bas with a starter macro for Alt+F8. Each run
  keeps its conversation, attempts and report in a folder outside the repo. 46 new unit tests.
- **2026-10-31:** Every reference file checked against the decisions (D73). The roadmap .docx gets an
  update note (Gate 0 is met; its later phases are the plan of 14 Oct, and the current order is in
  CLAUDE.md) and lists Excel 2016. The NOTE messages and a corpus tooling note are corrected.
- **2026-10-31:** The ATHENA window comes before everything else (D74). With Boss it is designed as a
  four-step wizard (Ask, Questions, Review, Save) with the recipe hidden behind a setting
  (`docs/athena-app.md` section 2), built in PRs 2a to 2d with screenshots for Boss in each.
- **2026-10-31:** Item 5 Phase 2a (D75): the engine hooks the window needs (each person action a turn
  with 3 tries, Cancel that stops Codex, Ask for a change, Ask Codex to fix, the recipe in plain
  words) and the wizard's controller, tested without a display. The tests caught two bugs, now fixed.
- **2026-10-31:** Item 5 Phase 2b (D76): the ATHENA window, a four-step wizard (Ask, Questions, Review,
  Save) with its first-run checklist. `python app/athena_app.py --smoke` takes a practice request through
  every step, and CI runs it on a virtual display. Boss got screenshots of each step.
- **2026-11-01:** Item 5 Phase 2c (D77): the window gets Settings (with Show the recipe), the Recipe window,
  History, Help, a one-call Test Codex, and Codex problems explained in plain words. Looking for Codex now
  runs off the window's thread with a 30-second limit, so a slow Codex cannot freeze it. `--smoke` opens
  every dialog in CI.
- **2026-11-01:** Item 5 Phase 2d (D78): Suggest for the corpus. A proven run can be offered as a training
  example, after the person confirms the request used invented data. It passes the corpus gates and is kept in
  ATHENA's own data folder, never in the repo. The ATHENA window is complete; Phase 3 (ATHENA.exe) is next.
- **2026-11-01:** Item 5 Phase 3 (D79): ATHENA.exe. GitHub builds it on Windows (PyInstaller, one file),
  runs its `--self-test`, and a manual run publishes a release. The program finds its data files through
  `compiler/resources.py`, so it works from a checkout or from the exe. `docs/athena-app-guide.md` has the
  exact clicks and a message for IT. Next is the pilot, once IT approves.
- **2026-11-02:** Item 5 Phase 3b (D80): ATHENA checked against the real Codex CLI (0.166.0, signed out). It now
  asks `codex login status` before the first call, stops a Codex that can't reach OpenAI at once and says so in
  plain words (it used to wait for the 5-minute limit), stops the whole codex.cmd process tree on Windows, and
  adds `--ephemeral`. A Windows job in CI installs the same Codex with npm and runs ATHENA against it.
- **2026-11-02:** Item 5 Phase 3c (D81): the practice run. Save also writes `<name>_practice.bas`: in a new,
  empty workbook it builds the practice data the tests used and runs the macro, and the window's Check a practice
  run compares what Excel did with what the tests expect. It refuses to run in a workbook that holds anything
  else. A BUILD, and a macro given a whole workbook, get no practice run and the Save step says why. Version 0.5 is published.
- **2026-11-03:** Stage A Phase 6, batch 3: 20 more pairs (c053 to c072), 18 in `data/verified` and 2 held out in
  `data/eval`, with two larger BUILDs (74 and 64 steps). The corpus has 72 of 150 pairs. The pairs catch 638 of 638
  catchable mutants; every equivalent survivor was read against its spec. Only 7 of 20 passed first time, and the
  14 earlier tries are kept as repair seeds. `data/gaps.md` grew by 22 language gaps, 56 wording problems and 3
  tooling notes; the first prompt fix to make is that `<` and `>` compare text-typed numbers as text. Three helpers
  hit the usage limit and were resumed, so from now on at most two run at once (D82).
- **2026-11-07:** OpenAI Codex as a second assistant (D83). `AGENTS.md` is Codex's front page: it sends Codex to
  `CLAUDE.md` first and adds Codex's rules (advise, practise VCL, propose code through `codex_changes/`; only Claude
  commits). `vclc` now expands `specs\*.vcl` itself, for Windows. Boss gets the whole project plus ATHENA.exe as one
  zip for the Codex app on his own PC.
- **2026-11-14:** The published ATHENA.exe 0.5 checked on Windows (D84). A new manual workflow, "Check a published
  ATHENA.exe", downloads the exe from a release, compares its SHA-256 with the release's checksum file and runs its
  self-test; it passed, and so did a fresh build of `main`. Nothing was published.
- **2026-11-14:** Stage A Phase 6, batch 4 (D85): 19 more pairs (c073 to c092 without c074), 17 in `data/verified` and 2
  held out in `data/eval` (the first held-out files pair and the first held-out BUILD), with five BUILDs. The corpus has
  91 of 150 pairs. The pairs catch 785 of 785 catchable mutants, and 31 equivalents are explained. c074 did not pass its
  three tries and is not stored: `<=` compares numbers typed as text as text, the first prompt fix to make. `data/gaps.md`
  grew by 19 language gaps, 31 wording problems and 6 tooling notes. Six helpers ran two at a time with no usage limit.
- **2026-11-14:** ATHENA Offline, Phase 1 (D86): ATHENA in the browser with nothing installed, for the locked-down PC
  while ATHENA.exe waits for IT. Version 1 checks, tests and builds a pasted recipe through Pyodide 0.24.1, offline, in
  BlueForce's look; its answers equal normal Python's for every spec. CI checks the zip, the three servers (the
  launcher's PowerShell fallback on Windows included) and the page on today's Chromium, Chromium 109 and Firefox 115.
  The tests found that Pyodide's loader deadlocks a server that answers one request at a time, as BlueForce's PowerShell
  server does; the page now loads Pyodide's main script first. Version 1 is published as the release
  `kronos-offline-v1`. Version 2 followed the same day: BlueForce's Python server reads one connection at a time
  and answers nobody while an idle one is open, so it now gives every connection its own thread; the PowerShell and
  Node.js servers never had the weakness. (The one failed Windows run that led there was the test's own fault: a full
  4 KB pipe for the server's output. The tests now use a file.) Version 2 is published as the release
  `kronos-offline-v2`.
- **2026-11-16:** ATHENA Offline version 3, the upload (D87): choose a real workbook, make a proven recipe's changes on a copy
  with the reference interpreter (openpyxl reads and writes it; fonts, borders, notes and formulas follow their cells), and
  download it, with warnings to tick for whatever a copy can't keep. The TESTs of every recipe in the repo (262) give the
  same workbook through an uploaded file. The NCR demo (D88): an invented register, three proven recipes, what ATHENA
  gives back and a Word guide for colleagues. Version 4 (D89): the four-step wizard (Ask, Questions, Review, Save) on
  ATHENA.exe's own engine with copy and paste for the AI, and recipes read from .vcl, .txt, .md and Word files, one or
  several at a time, made on one copy of a workbook.
- **2026-11-17:** ATHENA Offline version 5 (D89): Cancel made sure; published as `kronos-offline-v5`. The AI will write
  the VBA with its context in VCL (D90, `docs/ai-vba-plan.md`): its VBA is used only when a VBA simulator proves it
  against the recipe's own TESTs, else the compiler's. The new PC's 300 GB becomes ATHENA's home from March 2027
  (D91, `docs/athena-storage-plan.md`): a folder layout, budgets, rules and a monthly report. Every reference file now
  says the same, and the roadmap .docx has a dated update for D90 and D91 (D92).
- **2026-11-18:** Corpus batch 5 (D93): 15 of 20 stored, 106 of 150 pairs; five did not pass or could not be said in
  VCL and return or are replaced. Batch 5's helpers ran on Sonnet. `<`, `>`, `<=` and `>=` now mean the same in the
  interpreter and the VBA (D94). Corpus batch 6 (D95): 17 of 22 stored, 123 of 150; c074, c098 and c106 retired.
- **2026-11-19:** Corpus batch 7 and a top-up (D96): 27 more pairs, **150 of 150**, every family full. Two build
  requests failed on my own wording (a macro per step, which VCL refuses), and the lesson is in the corpus plan.
  The prompt wording fixes from the gap log are in spec.md and the prompt (D97); Boss pastes the prompt once.
  The VBA simulator, part 1 (D98): `compiler/vba_sim.py` runs generated VBA without Excel; the ForgeLib self-test's
  241 cases pass in it, and bugs planted in ForgeLib are caught. Part 2 (D99): every compiled TASK without folders
  (130) runs on its TESTs and ends where the interpreter does; it found two compiler bugs in task_09, now fixed.
  Part 3 (D100): files and BUILDs too, all 165 specs, examples and pairs; `python compiler/vclc.py sim` in CI.
  D90 Phase 1 is complete.
  Boss's report: ATHENA Offline version 5 works on his work PC, and the IT request is done. KGC samples he has
  permission for may be read to learn the shape of real registers, never stored in the repo (D101).
  Boss lifted D25's ban on pre-trained weights (D102): in March 2027 our own model trained from zero (up to about
  350 million parameters) and a small open-weight model tuned on our data (up to about 7 billion, Apache 2.0 or MIT)
  are both built, and the benchmark chooses. What the model learns from stays in-house and proven.
  The data generator (Boss's step 6): `vclc datagen` makes 4,432 repairs and 124 contrast examples from the 135
  training pairs (D103), and every training request has three paraphrases, checked to keep every heading, status
  and number (D104). Next: the benchmark.
- **2026-11-20:** Boss shared KGC's own documents (WPS forms, a cost estimation workbook, the enquiry register,
  the internal Word estimation sheet): ATHENA will fill such files. The plan, for another session to implement, is
  `docs/kgc-documents-plan.md` (D105): publish the samples, survey them, look-alike templates, VCL 0.7 with Word
  documents and two workbooks, ATHENA Offline version 6, a corpus batch of document jobs, then the benchmark.
  Phase 0 is done (D106): the 11 KGC samples, including 3 Word technical proposals and the WPS as PDFs, are in
  `samples/kgc/` at Boss's request, unchanged and listed with their SHA-256; tests never read them.
- **2026-11-21:** ATHENA fills KGC's own documents (plan Phases 1 to 4, D107 to D123): the survey of the samples, invented
  look-alike templates, VCL 0.7 (template FIXTUREs, merged cells, ROUND and ROUNDUP, AI_TEXT, two workbooks, DOCUMENT for
  Word) and ATHENA Offline version 6, published as the release `kronos-offline-v6`: a copy that keeps pictures and merged
  cells, a second workbook to read from, Word files filled from a template, and Review that lists the AI's own words. The
  0.7 prompt is pasted only with version 6. Next: a corpus batch of document jobs, then the benchmark.
- **2026-11-21:** The model kit (D124 to D128, `docs/ai-plan.md` "Stage C in detail", `train/README.md`): the plan for the
  small open model that will write VCL from March 2027 (kept to ATHENA's job by LoRA tuning, a grammar lock and a short
  prompt; Codex rechecks the meaning as an option), and its code, with no model loaded or downloaded: the chat dataset
  (1,935 examples, held-out items guarded), VCL's grammar for the offline runner (accepts all 154 recipes in the repo), the
  QLoRA tuning script and the 4-bit export (written, never run). The gaps the dry run of version 6 found on the real samples
  are recorded in `docs/known-gaps.md` (D125) and wait for Boss's go.
- **2026-11-22:** ATHENA Offline version 7, the recipe finder (D129, D130): ATHENA's own AI until March, with no model and
  nothing online. "Find a proven recipe" shows the closest of about 140 proven recipes in ATHENA's library for the job
  described, changes its column names to the workbook's where it is sure (each change ticked) and proves it again; then
  Review and Save work as for a recipe file. The old version 7 scope (History, the practice-run check, the corpus
  suggestion, Help) is version 8.
- **2026-11-25:** The plan for ATHENA's welding and engineering knowledge (D133, `docs/engineering-knowledge-plan.md`):
  a glossary, KGC's own formulas from the samples confirmed by Boss with a worked example each, and code-book values only
  from his own workbook. Next: the glossary and the rule sheet for Boss to confirm, then the welding recipes.
  E1 is done (D134): the glossary of welding, vessel, NDE, estimation and shop words, read by the recipe finder.
  E2 (D135): the rule sheet for Boss to confirm, `docs/engineering-rules.md`: 18 rules from KGC's own formulas, each with
  its worked example recomputed.
  The benchmark (Boss's step 7, D136): `vclc bench` scores any writer on the 15 held-out requests. Claude's baseline: 10
  of 15 macros right after ATHENA's 3 tries (9 on the first), 4 right with strong tests; the March model must beat it.
- **2026-11-26:** Corpus batch 9, KGC's own documents (D140): 22 of 25 stored, 17 to train on and 5 held out, so
  the benchmark has 20 items; 2 retired as language gaps, 1 too close to a held-out item. Two small VCL 0.7 additions it needed (D138: a sheet name in
  quotes in a TEST call, `REPEAT ... from=[]`) and fair scoring of Word recipes (D139). Boss pastes the prompt again.
  The benchmark on the 5 document items (D141): 0 of 5 right on the first try, 3 of 5 after ATHENA's 3 tries, 2 of 5
  right and strong.
- **2026-12-06:** ATHENA always uses Claude Code (D147, Boss; the company and IT approved Claude). The Codex adapter
  is gone, with no fallback: `ClaudeAI` runs `claude -p` with the prompt on stdin, no tools, no saved session and none
  of the PC's own Claude settings, reads the stream-json reply, asks `claude auth status` first, stops at once when
  Claude Code can't reach Anthropic, and stops the whole claude.cmd process tree on Windows. Checked against the real
  Claude Code 2.1.337 on Boss's PC; the Windows CI job is now `claude-check`. Settings saved with Codex move over by
  themselves. `AGENTS.md` is retired: Codex's helper role has ended.
- **2026-12-07:** The CV reader (D149, `docs/cv-reader-plan.md`): `reader/` turns a worker's CV (PDF, photo or Word)
  into a draft of BlueForce's CV form with a confidence per field, offline, with Tesseract for scans. Aadhaar, PAN,
  passport and account numbers are masked before anything is written, it refuses to write inside the repo, and its
  tests use invented CVs only.
