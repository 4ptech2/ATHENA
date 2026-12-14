# The KGC KRONOS desktop app (item 5): design

Status: **design, 30 Oct 2026**, from Boss's answers of that day (DECISIONS.md D68 to D71).
**Phase 1, the engine and `vclc ask`, is built (D72, 31 Oct 2026)**. The window, a four-step
wizard designed with Boss on 31 Oct 2026, is next and comes before everything else (D74). Each
phase below is one PR, verified by unit tests and CI.

**Since D147 (Boss, 6 Dec 2026) KRONOS always uses Claude Code** (the Claude Code CLI, `claude -p`), approved by
the company and IT; the Codex adapter is removed, with no fallback. Where this design still names Codex, it is the
history of a phase built before D147 (D72 to D80).

## What it does

A person types an Excel automation request in a window. KRONOS asks the AI on the PC (Claude
Code, D147) for the VCL spec, proves the spec with the toolchain, and hands back the VBA module.

```text
the person types a request in the KRONOS window
  -> KRONOS sends the Orchestrator prompt + the request to Claude Code (claude -p, no tools, on stdin)
  -> Claude replies with one vcl block, or a # QUESTION: line
       question -> KRONOS shows it; the person's answer continues the conversation
  -> KRONOS checks, tests and builds the spec (validator, TESTs in the interpreter, compiler, lint)
       problems -> sent back to Claude with their codes, up to 2 more tries
  -> KRONOS shows what the spec does, assumes and changes, and its TESTs, in plain words
  -> the person ticks the assumptions, gives the real sheet names and saves the .bas module,
     then imports it into Excel (exact steps on screen)
with Show the recipe on (Settings), the person may also edit the spec and press Re-check
```

Only the request-to-VCL step is online. The validator, interpreter, compiler, ForgeLib and the
VBA are the same offline toolchain as today. KRONOS never runs the VBA; the person does, in
Excel, when they choose.

## Decisions it rests on

| | Decision |
| --- | --- |
| Where | Boss's Windows work PC, with IT's approval to install KRONOS.exe and the Claude Code CLI (D69, D147) |
| AI link | The Claude Code CLI (`claude -p`), signed in with the person's Claude account (D147; until then the Codex CLI, D68) |
| Data | Real work requests may be typed (the company and IT approved Claude, D147); no file is ever sent. Personal Claude Pro/Max accounts, so "Help improve Claude" is turned off in Claude's privacy settings. Practice requests only at first (D69) |
| Repo | Public on GitHub, so it stays synthetic. KRONOS's runs live in its own data folder, never in the repo (D69) |
| Training data | A spec Claude Code wrote that passes every corpus gate may join the corpus, marked `claude via KRONOS` (older pairs say `codex via KRONOS`). While the repo is public: practice requests only, through a reviewed PR (D70) |
| Later | KRONOS moves off GitHub onto company storage, where real data may live (D69, D70). From March 2027 that is the new PC's 300 GB, reserved for KRONOS, with its data folder in `KRONOS\work` (D91, D92, `docs/kronos-storage-plan.md`) |
| Users | Boss first; then a team, each person with their own Claude Code CLI and login, sharing a folder on the company drive (D71; which drive is for the team plan after the pilot, D92) |
| Window | Tkinter (Python's built-in), shipped as one KRONOS.exe that GitHub Actions builds (D68) |

## The parts

### 1. The engine (no window): `compiler/kronos_engine.py`, `compiler/kronos_ai.py`
- **AI adapters**, one small class each with `ask(conversation) -> reply text`:
  - `fake`, for the tests: replies from a script;
  - `claude`: runs the Claude Code CLI (D147; it replaced `codex`, the Codex CLI);
  - later, `own` (our model, March 2027, D31).
  Settings choose the adapter.
- **The Claude Code call (D147):**
  - KRONOS keeps an empty working folder in its data folder (`claude`), and runs Claude Code there.
  - The Orchestrator prompt and the conversation go on stdin, as one message (D72): the prompt is about 48 KB,
    too long for a Windows command line.
  - The default command line: `claude -p --output-format stream-json --verbose --tools "" --no-session-persistence
    --safe-mode --strict-mcp-config --disable-slash-commands --permission-prompts none`: one answer and exit, no
    tools (it can't run commands, read files or search the web), no session kept, none of the PC's own Claude
    settings, plugins or MCP servers, and nobody to ask for permissions.
  - The reply comes back on stdout as stream-json: the final `result` line holds the answer, or `is_error`.
  - Before the first call KRONOS asks `claude auth status` (JSON, at once, offline) whether someone is signed in.
  - It has a time limit, and the Windows process opens no console window.
  - Each call is stateless: KRONOS resends the conversation so far (the request, the earlier
    replies, the answers or problems), so nothing depends on a saved session.
  - The exact flags are checked against `claude --help` when KRONOS first runs. A settings
    field can override the command line if Claude Code changes them.
- **Reading a reply** (nothing in the repo does this yet):
  - take the one ```` ```vcl ```` block;
  - otherwise, take the whole reply if it starts with `VCL` or `# QUESTION:`.
  - Text outside the block is kept for the log: rule 13 allows two sentences before a
    reissued spec.
  - A QUESTION reply is caught before the tests run (the interpreter refuses it, R046).
- **The pipeline**, in process (not through `vclc`, whose import needs `tests/`):
  - `validator.validate_text`; then `vcl_fmt.format_text` (shown, not forced);
  - `vcl_interp.run_tests`;
  - `vcl_codegen.compile_text` plus `assemble` (a TASK) or `compile_build` (a BUILD);
  - `vba_lint.lint`;
  - optionally `vcl_mutate.mutate_report` as "test strength".

  One result object holds every problem with its code, every TEST with its failed
  assertions, the module text and timings.
- **The repair loop:**
  - If the spec has errors or a failing TEST, KRONOS sends back the coded messages and failed
    assertions (as `vclc` prints them; this is the feedback the corpus helpers used), asking
    for the corrected spec in one vcl block.
  - At most 2 more tries. Then the best attempt is shown with its problems, and the person can
    edit it.
- **The starter macro (a compiler addition):**
  - A TASK compiles to a Function that takes sheets, and Alt+F8 can't run that.
  - KRONOS asks for the real sheet name behind each sheet argument (for `$ncr`, say,
    "NCR Register").
  - The compiler then adds a `Run<Proc>` Sub that passes `ThisWorkbook.Worksheets("<name>")`
    and shows the result. A BUILD already has `modMain.Run`.
  - It is compiler output, lint-clean and tested like the rest (D31).
- **The module file:** ForgeLib plus the procedures, as `assemble` writes it today. It is
  saved with Windows line endings and an `Attribute VB_Name` line, so File > Import works as
  well as paste. One KRONOS module per workbook: each module carries its own ForgeLib, and two
  in one workbook would clash.
- **The run folder:** each run gets
  `<data folder>\runs\<date>_<time>_<short name>\`, holding:
  - `request.txt` and `conversation.jsonl` (every message both ways);
  - `attempt_N.vcl`;
  - `report.txt` and `report.json`;
  - the `.bas`.

  The data folder is `Documents\KGC KRONOS` by default (a setting) and never inside the repo. On the new PC, from
  March 2027, it is `KRONOS\work` on the 300 GB, so the runs land in `work\runs` (D91 S2, `docs/kronos-storage-plan.md`).
- **Corpus candidates (D70; built in Phase 2d, D78):**
  - "Suggest for the corpus" (on Review and Save) asks "only if the request used invented data",
    runs the corpus gates (`vcl_corpus.make_candidate`, the same as `corpus-add` except the
    register and family) on a proven run, then writes `<data folder>\corpus_candidates\<run>\`
    with `task.txt` (the request, then "Details:" lines for the answers and changes), `spec.vcl` and
    `meta.json` (`"source": "claude via KRONOS"`). A recipe whose tests catch under 90% of the
    mutants that can be caught is refused, with the survivors listed.
  - While the repo is public, a candidate reaches `data/verified/` only from a practice
    request, through `corpus-add` in a reviewed PR (with `--registers`, `--family` and `--source`).
- **`python compiler/vclc.py ask "<request>"`**: the same engine from the command line, for
  tests and for anyone without the window.

### 2. The window: a four-step wizard (`app/kronos_app.py`, Tkinter; D74)

Boss chose a step-by-step wizard (31 Oct 2026), the recipe hidden behind a setting, and
screenshots of the window in every window PR.

**Principles**
- Plain words for non-technical colleagues, one thing per screen. The recipe (the VCL) stays
  hidden unless Settings turns it on.
- The window never freezes, always says what it is doing, and Cancel always works.
- Nothing unproven is offered as a macro: Save exists only for a proven recipe.
- KRONOS never runs a macro and never opens a workbook.
- It fits a 1366x768 laptop (smallest window 900x640, resizable) and reads well at 100 to 150%
  display scaling.

**The frame (every screen)**
```text
+----------------------------------------------------------------------+
| KGC KRONOS 0.2                              History  Settings  Help   |
|  (1) Ask  >  (2) Questions  >  (3) Review  >  (4) Save               |
+----------------------------------------------------------------------+
|                         ... the current step ...                     |
+----------------------------------------------------------------------+
|                                   [ Back ]   [ Next / main action ]  |
+----------------------------------------------------------------------+
```
The step bar ticks the done steps and highlights the current one. Questions is greyed out ("no
questions") when Claude asked none.

**Step 1, Ask**
- "What should Excel do?": a large box, with an example as its placeholder ("In the Calibration
  sheet, list every instrument due in the next 15 days on a sheet called Due List").
- Three tips: name the sheets and the column headers; say what must change and what must stay;
  practice requests with invented data only, for now.
- [Ask Claude] (or Ctrl+Enter) works once the first-run checklist is done and the box holds at
  least 20 characters.

**The working panel** (whenever Claude or the checks run)
```text
  Claude is writing the recipe (try 1 of 3)
  [==========            ]   0:42
  v Asking Claude  v Checking   ... Testing   . Building
  Claude calls used: 1                                       [ Cancel ]
```
Each try is a line in plain words ("Try 1: 2 of 3 tests passed, so KRONOS sent the problems back
to Claude"). Cancel stops Claude Code and returns to the step it came from, with [Try again].

**Step 2, Questions** (only when Claude asks)
- "Claude has a question before it can write the macro", and the question in a box.
- A "Your answer" box and [Send answer]. [Show the conversation] opens the history so far.
- Back returns to Ask. Changing the request there starts a new request; a confirm box says the
  old one stays in History.

**Step 3, Review**
- A banner:
  - PROVEN (green): "Passed every check and 3 of 3 practice tests".
  - NOT PROVEN (amber): "Claude couldn't get it right in 3 tries", with [Try again], [Change my
    request] and, when the recipe setting is on, [Edit the recipe].
  - When Claude gives no reply, or Cancel is pressed, the wizard goes back to the step it came
    from, with the reason in plain words and [Try again] (D75).
- **What it does:** the GOAL lines.
- **What it assumes:** the ASSUME lines, under "Check these match your workbook", with one
  required tick ("I checked these assumptions") before Next.
- **What it changes:** the MODIFIES lines in words ("the Status column of the NCR sheet"; "the
  whole Due List sheet, rebuilt on every run").
- **What it never does:** fixed text (no deleting or moving files, no internet, no Excel
  security changes, nothing outside the named sheets).
- **How it was proven:** the checks and n of n tests; [Show the tests] (a table of what each test
  checks and its result); [Measure strength] (mutation) when Settings turns it on.
- **Does it do what you meant? (optional, D175):** on a PROVEN recipe only, [Ask Claude to check the
  meaning] sends Claude the request, the person's answers and changes, what the recipe changes and the
  recipe (its own prompt, `vcl/meaning_prompt.txt`; never a file). Claude answers MATCH or MISMATCH with
  reasons in a fixed format, and Review shows them as advice: a MISMATCH changes nothing, and the person
  saves anyway or asks for a change. No reply, or one in another form, says the recipe is still proven.
  While it runs, [Cancel] stops it and nothing else starts; it counts as one more call to Claude.
- **Ask for a change:** a small box and [Send change]. It continues the conversation (rule 13)
  and comes back to Review.
- [Next: Save the macro] works only when the recipe is PROVEN and the assumptions are ticked.

**Step 4, Save**
- "Your real sheet names": one field per sheet argument, labelled with the recipe's name for it.
  The placeholder is the practice sheet name its TEST used. Each field is checked as you type
  (`sheet_name_ok`); text and number arguments get their own fields. A BUILD shows "this tool
  already names its sheets" and no fields.
- [Save macro file...]: a Save As dialog. The default is `modKronos<Name>.bas` in
  `Documents\KGC KRONOS\macros`. Then "Saved: <path>" and [Open the folder].
- "First, try it on practice data" (D81): saving also writes `<name>_practice.bas` beside the macro.
  In a new, empty workbook, its macro `TryOnPracticeData` builds the practice data the TESTs used,
  runs the macro as each TEST does, and writes what it found on the sheet ForgePilot.
  [Check a practice run...] opens a window with the 4 steps and a box: Boss pastes column A of
  ForgePilot, and KRONOS says "Excel gave the same answers as KRONOS's practice tests" (green) or
  lists the differences and says not to use the macro on real data (red). A BUILD, and a macro that
  is given a whole workbook or looks at the workbook itself, get no practice run and the Save step
  says why.
- "How to use it in Excel": the 5 numbered steps (`import_steps`) and [Copy steps].
- [Start a new request] goes back to step 1.

**Dialogs**
- **First-run checklist** (on first start; Ask Claude stays off until it is done; built in 2b and 2c,
  D76, D77):
  1. Claude Code is found (`ClaudeAI.program`);
  2. its flags match `claude --help` (`ClaudeAI.check`, 30-second limit), and `claude auth status` says
     someone is signed in (`ClaudeAI.signed_in`);
  3. [Test Claude], optional: one tiny prompt (`ClaudeAI.ping`), using one call, showing "answered, so
     it is installed and signed in" or the problem in plain words;
  4. a required tick: 'I turned off "Help improve Claude" (claude.ai > Settings > Privacy)'; settings saved
     while KRONOS used Codex ask it again (D147);
  5. the data folder, shown;
  6. a required tick: "Practice requests with invented data only, for now".

  Steps 1 and 2 run on the worker thread, so the dialog says "Looking for Claude..." and the window
  never freezes.
- **Settings** (kept in the data folder as `settings.json`; saved all or none, live):
  - the data folder, shown (to move it, start KRONOS with `--data DIR`; D77);
  - where Save suggests putting macros (empty: `macros` in the data folder);
  - how long to wait for Claude (10 to 3600 seconds, default 300);
  - the Claude Code command line (advanced), one part per line, with Reset to default;
  - **Show the recipe (advanced)**, off by default;
  - Measure test strength, off by default;
  - [Test Claude] and [Run the checklist again].
- **Recipe window** (only when Show the recipe is on; Review offers [Show the recipe], and [Edit the
  recipe] when not proven): the VCL, editable, with line numbers; the problems (click one to jump
  to its line, tinted); [Re-check], [Tidy layout] (`vclc fmt`) and [Ask Claude to fix].
- **History:** past runs (when, request, status in words). Selecting one shows its report. [Open
  the folder] (Windows). [Use this macro again] proves its shown recipe in a new run, with no AI
  call, and goes to Review.
- **Help/About:** what KRONOS does, the four steps, staying safe, where things are kept, the
  setup guide, the AI in use and the data folder.

**Working with Claude Code (D147)**
- The `ClaudeAI` adapter: the prompt and the whole conversation on stdin, no tools, the stream-json reply, no
  console window, stateless calls.
- Claude Code runs through `subprocess.Popen` with a time limit, so Cancel can stop it. The time limit
  is a setting.
- **Turns and tries:** a request, an answer, a change, or "Ask Claude to fix" is one turn, and each
  turn gets 3 tries (the first spec and 2 repairs). A question is not a try; a 4th question ends
  the run.
- **Claude Code's errors in plain words** (`plain_error`, D77, D147), each with [Try again] and the adapter's own
  text under it as "Details":
  - not found: install it, and see the guide;
  - not signed in (`claude auth status`, or Claude Code's own "Not logged in" reply): run `claude auth login` in a
    Command Prompt (the adapter's own signed-in hint on every exit-code message does not count);
  - can't reach Anthropic: check the PC is online; on the work PC IT may need to let it through;
  - a used-up usage limit: wait until it resets;
  - any other error: try again, or use Test Claude in Settings;
  - too slow: try again, make the request smaller, or allow more time in Settings;
  - would not start: ask IT; no answer: try again;
  - Cancel: "Cancelled".
- The working panel counts the Claude calls (1 to 3 per turn), for Claude's usage limits.

**How it is built**
- `app/kronos_app.py` holds only Tkinter: ttk, the "vista" theme on Windows and "clam"
  elsewhere, Segoe UI and Consolas with fallbacks. It has the frame, one frame per step, the
  working panel and the dialogs, and no logic.
- `app/kronos_controller.py` is the wizard's state machine between the window and the engine
  (ask, question, review and save, with the working panel over them; D75).
  Engine work runs on a worker thread, and its events come back on a queue that the window
  reads every 100 ms (Tk is not thread-safe). It is unit-tested without a display.
- The engine gains:
  - a progress callback;
  - `Run.cancel()`;
  - `Run.follow_up(text)` and `Run.fix(text)`, each a new turn;
  - `summary(proof)` (the GOAL, ASSUME and MODIFIES lines and the warnings in words);
  - `sheet_hints(spec)`;
  - the settings `show_recipe`, `measure_strength`, `data_controls_confirmed`,
    `practice_confirmed` and `macro_folder`.
- `python app/kronos_app.py [--data DIR] [--ai fake --replies FILE]` starts it. `--smoke` runs
  one fake request through all four steps, saves the module and closes. CI runs it under a
  virtual display, and later it is KRONOS.exe's `--self-test`.

### 3. KRONOS.exe
- **The build** (D79):
  - A Windows job in GitHub Actions (`.github/workflows/build-exe.yml`) builds one KRONOS.exe
    from `packaging/kronos.spec` with PyInstaller: one file, no console window, no packer. The
    tools are pinned with their hashes in `requirements-build.txt`; they never run inside KRONOS.
  - It bundles the program's modules and exactly the data files the code reads: the grammar, the
    Orchestrator prompt, ForgeLib and the self-test's recipe. They are found through
    `compiler/resources.py`, which points at the repo or at the exe's unpacking folder.
- **The self-test:** `KRONOS.exe --self-test --log FILE` runs one request end to end with the
  practice AI, then opens every dialog and makes a corpus candidate. It writes to the log (a
  window has no console) and exits 0 on success. CI runs it on the built exe. `--version` says the
  version.
- **Delivery:**
  - Boss downloads the exe from a GitHub Release, which a manual run of the workflow publishes
    from main (a separate job with write permission), with its checksum and exact clicks in the
    guide.
  - The window title shows the version (0.5 from D80 and D81; the first release was 0.4).
  - The exe is unsigned, so IT may need to allow it. Signing, and a folder build instead of one
    file, are the fallbacks if IT or antivirus objects.
  - A failure at start is written to `crash.log` in the data folder and shown in a box.
- **The guide**, `docs/kronos-app-guide.md`, with exact clicks: install the Claude Code CLI,
  `claude auth login`, Claude's privacy setting, download KRONOS.exe, the first run, a practice request,
  importing the .bas, running the starter macro.
- **Checked against the real Claude Code CLI** (D147, version 2.1.337, on Boss's PC, signed in and signed out):
  - Every flag is in `claude --help`; a signed-in ping answered "OK" in about 4 seconds.
  - `claude auth status` answers at once in JSON (`loggedIn`), so KRONOS asks it before its first call; the
    first-run checklist shows "Claude Code is signed in". Signed out, a call also ends at once with "Not logged in".
  - With no connection Claude Code retries for minutes; about 1.6 seconds in it prints a stream-json `api_retry`
    line with no HTTP status, and KRONOS stops it there, in plain words.
  - On Windows claude.cmd starts claude.exe, so Cancel and the time limit stop the whole tree (`taskkill /T`,
    always by the process number, never by name: the Claude desktop app runs its own claude.exe).
  - The `claude-check` job runs the adapter on Windows against a stand-in process tree and the
    real Claude Code (npm, signed out); a release needs it green.
- Before D147 the same checks were made on the Codex CLI 0.166.0 (D80).
- **The practice run** (D81): `compiler/vcl_pilot.py` (the Excel pilot of D35) is reused for any
  proven TASK, with its own macro name and words. It starts only in a workbook that holds nothing
  else, because it empties the sheets it builds; it never opens, adds or saves a workbook. KRONOS
  checks the pasted result with `vcl_pilot.check` on Excel's own date (`Run.check_practice`) and
  keeps the paste and the verdict in the run folder. Like all KRONOS output it has not run in real
  Excel yet: this is how the pilot will find out, with a comparison.

### 4. The team version (later, D71)
- Each person: KRONOS.exe, their own Claude Code CLI and Claude login.
- **Shared folder on the company drive:**
  - the team's history;
  - approved specs;
  - corpus candidates;
  - the settings the team shares.
- **Writing safely:** each run is written as a new folder (so two people never write the same
  file), and settings changes take a lock file.
- A server program waits until a shared folder is not enough.
- **The move off GitHub** comes first, for Boss alone, on the new PC from March 2027 (D91): the data folder points at
  `KRONOS\work` and the training store at `KRONOS\train\data`, on its 300 GB. Real data may then go into the training
  store there, never into GitHub (D70), and a model trained on it never leaves that PC. Where the team's shared folder
  goes, that drive or a shared company drive, is decided in the team plan after the pilot (D92).

## Phases (one PR each)

| Phase | What | Done when |
| --- | --- | --- |
| 0 | This design and D68 to D71; the reference files say the same | merged (PR #58) |
| 1 | The engine, `vclc ask`, the fake and Codex adapters, reply reading, the repair loop, the run folder, the starter macro | done (D72): unit tests with the fake AI cover every path (spec, question, repair, give up), and the starter macro is lint-clean |
| 2.0 | The window's design (the wizard) and the new order of work (D74) | the docs agree |
| 2a | The engine hooks (progress, cancel, follow-up, fix, summary, sheet hints, settings) and the wizard's controller | done (D75): controller tests with the fake AI cover every path |
| 2b | The wizard window: the frame, the four steps, the working panel, Cancel, the first-run checklist and `--smoke` | done (D76): it starts and runs a fake request in CI under a virtual display; Boss got screenshots of each step |
| 2c | Settings (with Show the recipe and the Recipe window), History, Help, the one-call Codex test, Codex errors in plain words | done (D77): controller tests, a 13-step smoke test that opens every dialog, and screenshots |
| 2d | Suggest for the corpus: the corpus gates on a proven run, and a candidate folder in the data folder (never `data/`) | done (D78): tests; the candidate passes the gates, and `corpus-add` takes it |
| 3 | KRONOS.exe, `--self-test`, the release and the guide | done (D79): the Windows job builds the exe and its self-test passes; the release and the guide are published |
| 3b | KRONOS against the real Codex CLI, signed out: sign-in check, offline stop, Windows process tree, `--ephemeral` | done (D80): real-process tests on Linux and Windows, and the Windows job against the real Codex |
| 3c | The practice run: practice data and a check of Excel's answers, in a new empty workbook | done (D81): the practice module is lint-clean for every proven single macro we have (all but 2 of 59), the guard and the check are tested, and the self-test covers it |
| 3d | KRONOS always uses Claude Code: the Claude Code adapter replaces Codex's, with the same safety (D147) | done (D147): unit and stand-in process tests, the real Claude Code on Boss's PC, and the Windows job against it |
| 4 | Boss's pilot on his PC, after IT approves the installs | three practice requests through Claude Code, each proven; problems logged |
| 5 | The team version on the company drive | two copies share one folder in a test |

**Order (D74):** the window comes first, and nothing else starts until it is done. Then Phase 3, so
it reaches Boss's PC, then the pilot once IT approves. The rest of Stage A (corpus batch 3, the
data generator, the benchmark) resumes after Phase 3 and may run while the pilot waits for IT.
The team version follows the pilot.

## Risks

- **Claude Code's flags change.** KRONOS checks the help text, and the command line is a setting. CI checks the
  pinned version on Windows (D147); a new Claude Code version is checked by changing the pin.
- **IT blocks an unsigned exe.** IT allows it, or KRONOS runs from a folder with Python as the
  fallback.
- **Pro/Max usage limits.** A request costs one to three Claude calls.
- **Data.** Personal accounts, so "Help improve Claude" is off. The repo is public, so practice data
  only, and runs stay on the PC.

## Notes for Phase 1 (found while designing, 30 Oct 2026)

Phase 1 used these notes; D72 records what it decided where they left a choice.

**Reading a reply and running the toolchain**
- Nothing in the repo extracts a ```` ```vcl ```` block from an AI reply. Left in, the fence gives only V007
  and V008 on lines 1 and 2. Rule 13 allows up to two sentences before a reissued spec, and a BUILD
  holds `---` lines.
- A `# QUESTION:` reply passes the validator, but `run_tests` raises R046 and the compiler refuses
  it, so catch it first. A NOTE step validates, gives RESULT -2 in the interpreter, and the compiler
  refuses it.
- Call the toolchain in process, not through `vclc`. Importing `vclc` pulls in `vcl_selftest`, which
  imports `tests/conformance_cases.py`, and the exe won't have `tests/`. The functions:
  - `validator.validate_text` (Problem: line, severity, message with `.code`);
  - `vcl_interp.run_tests(text, today)` (TestResult: passed, result, errors, failed with codes, log);
  - for a TASK, `vcl_codegen.compile_text` plus `assemble(procs, module_title(1))`; for a BUILD,
    `compile_build`;
  - `vba_lint.lint`, `vcl_fmt.format_text`, and `vcl_mutate.mutate_report` for "test strength".
- `vclc build` alone skips the validator, and with the default `-o dist` it overwrites the committed
  `dist/forge_module.bas`. `assemble` reads `vba/ForgeLib.bas` on every call, and the compiler needs
  `compiler/` on `sys.path`.
- The corpus helpers' repair feedback was plain `vclc` output, and it works well:
  - `path:line: error: message [Vnnn]`;
  - `ASSERT: ... is false (left X, right Y) [R051]`.

**Windows**
- Files are written with CRLF unless `newline=` is given (good for a .bas).
- cmd.exe doesn't expand `specs/*.vcl`.
- Messages can echo non-ASCII characters, so print them with care.
- The prompt is about 48 KB, too long for a command line: send it on stdin or in `AGENTS.md`.
- Run the AI's CLI with `CREATE_NO_WINDOW`, from a worker thread so the window keeps responding.

**The Codex CLI** (history: KRONOS used it until D147; web search, 30 Oct 2026; the cloud can't reach developers.openai.com, so check
`codex exec --help` on Boss's PC, and make the command line a setting)
- `codex exec` prints only the final message to stdout; progress goes to stderr.
- Flags: `-o`/`--output-last-message <file>`, `--json` (JSON lines), `--sandbox read-only` (reported
  as exec's default), `--output-schema <file>`, and `codex exec resume --last`.
- It reads `AGENTS.md` at the working folder's root.
- It signs in with ChatGPT (`codex login`) or an API key. A native Windows installer exists.
- A Codex SDK exists too (TypeScript; the Python `openai-codex` is still beta), but use the CLI. Keep
  every call stateless.

**Out of date when designing, now fixed (D73)**
- `data/gaps.md` said plain `mutate` samples; mutation is deterministic, and the note now says
  how the two modes differ.
- R028 and `vcl_codegen` said "NOTE steps need the local model", against D31; they now say a spec
  with a NOTE goes back to Claude or Boss.
- The roadmap .docx listed "Desktop Excel (Microsoft 365 or 2021+)"; it now says Excel 2016.

## Not in scope

- Running VBA, opening or editing workbooks.
- UserForms (FORM waits, D49).
- A server program (the team version starts with a shared folder).
- Training any model before March 2027.
