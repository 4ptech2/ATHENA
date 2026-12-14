# Expressibility gaps

What the corpus helpers could not say in VCL, or only by a workaround (`docs/corpus-plan.md`). The count per
kind is what Stage B reads to decide which ops and functions to add. A gap is a fact about the language, not
a mistake of the helper. The "wording" table lists prompt sentences that misled a helper; they
are fixed together at the end of Phase 6 so the Orchestrator is updated once. The first set is fixed (D94, D97): the FIXTURE
`+boundary` rules, the wrong-sheet TEST, entry macros in a BUILD, fill names, RANGE, date minus date, DICT_GET of a
missing key and RETURN; the rows below stay as the record.

## Gaps in the language

| Pair | Could not do | What the spec does instead |
| --- | --- | --- |
| c013 | month arithmetic ("12 months before today") | `TODAY - 365`, on an ASSUME line |
| c015 | read the fill of a cell (so a macro cannot keep a highlight a person added) | clears every fill it owns on each run, on an ASSUME line |
| c019 | a `reldates` fixture column cannot hold text such as "TBC" | "no valid date" is tested with blank cells only |
| c023 | DEDUPE cannot trim its keys | a two-pass count dictionary with a `dir=up` loop |
| c028 | a SET_FORMULA formula cannot name a sheet whose name has spaces ("Calibration Tracker") | names `CalibrationTracker` and tells the user to rename the tab if it differs |
| c030 | FILTER keeps the rows equal to one value; it cannot hide only the Closed rows | keeps only Open rows, so blank or other statuses are hidden too |
| c030 | no TEST can prove that a row that was reopened shows again (a TEST cannot change a cell between runs, a fixture cannot start with hidden rows) | `runs=2` proves only that a re-run is safe |
| c034, c039, c051 | one fixture column that holds real numbers and non-numbers together (`+boundary` on `int()` or `num()` takes numbers and "" only; `values()` takes quoted text only and stores it as text) | two FIXTURE files, one with numbers and blanks, one with text values such as "n/a" |
| c036, c037, c038 | write rows in key order, or sort a dictionary's keys | writes the rows in first-seen order, then `SORT(USED_RANGE($out))`; every row-counter mutant is then equivalent, because the SORT moves the gap rows down |
| c039, c040, c051, c052 | a set: a dictionary needs a value and a mode on every `DICT_ADD` | `1, mode=keep`; the mode and value mutants are equivalent because only `EXISTS` reads it |
| c043 | the last used row of a sheet, MAX, and "is this row empty" | `LOOP_COLS` over the header columns with `LASTROW` and a flag; the one `>` mutant is equivalent |
| c044 | DEDUPE cannot trim its keys (case is folded already) | an ASSUME says " NCR-003" and "NCR-003" stay different |
| c049 | FIND limited to one column (no column range, and RANGE refuses whole columns) | `FIND(USED_RANGE(...))` with an ASSUME that the NCR number appears only in the NCR No column |
| c050 | the latest value per key (DICT_ADD has no max or latest mode) | `DICT_GET` + `IS_DATE` + compare + overwrite; two equivalent mutants |
| c050 | ROUND, or a percentage | a fraction shown with `FORMAT numfmt="0.0%"`; the fixture counts make every rate exact in binary |
| c057 | build a summary sheet that is made on the first run and rebuilt on every later run (rule 22: only the run that adds a sheet may write to it) | the summary sheet is an argument, ASSUMEd to exist, and rebuilt with CLEAR and WRITE_ROW on every run |
| c057 | alphabetical order of a dictionary's keys (KEYS walks in first-seen order) | writes the rows, then `SORT(USED_RANGE($out), key=1, order=asc, header=yes)` |
| c057 | a `reldates` fixture column that holds text (`+boundary` takes day numbers and blanks only) | "no valid Expiry Date" is tested with blank cells in quals_01 and a second fixture file whose whole Expiry Date column is `text(10)` |
| c068 | a formula's text cannot call COL(), and a TEST can check only the formula text (FORMULA), never the value it computes | PRE pins Planned Date to column 2 and Actual Date to column 3, each cell gets the R1C1 text `=IF(RC3="","",RC3-RC2)` in a LOOP_ROWS, and a second fixture with the columns swapped expects RESULT = -1 |
| c058, c070 | "write/rebuild a summary sheet": create the sheet if it is missing and also rebuild it on every run (rule 22; a BUILD cannot hand a freshly made sheet on, because CALL passes only the caller's own $arguments) | the output sheet is an argument, ASSUMEd to exist, cleared and rebuilt; the helper added a PRE of its own (`COL($out, "PQR Ref") = 0`, `COL($out, "Heat No") = 0`) so a register passed as `out` by mistake is left alone, which nobody asked for |
| c070 | which spelling a dictionary key keeps when later DICT_ADDs differ in case or spaces | stores the cleaned first spelling as the value with `mode=keep` and writes that value, so no TEST depends on how keys are folded |
| c060 | a `reldates` fixture column that holds text such as "TBC" | a separate `values(...)` fixture holds the text dates (same gap as c019 and c057) |
| c054 | "clear old highlights first" as a block clear: the prompt does not say whether RANGE's A1 reference can be built at run time (for example "A2:D" & last row) | clears each row's fill inside the one loop (`FORMAT fill=none`, then green or red), so the heading row keeps any fill it had |
| c063 | one FIXTURE column that holds text dates and real dates together (`+boundary` on a `reldates` column takes only day numbers and ""; there is no documented way to put text in a `dates()` column; V262 rejected the text) | two fixture sheets with the same headings, PlannedText (text dates, blanks and other text in Planned Date, real dates in Actual Date) and ActualText (the reverse), and the same macro runs on both (same gap as c019, c057, c060) |
| c063 | what display format SET_VALUE gives a converted date, and whether a Text-formatted cell accepts one | the cells keep their number format; adding `FORMAT numfmt` would force a whole-sheet MODIFIES and lose the automatic collateral check |
| c063 | a TEST assertion that tells a real date from date-looking text (`VALUE(cell) = "2026-03-05"` is TRUE for both) | proved by `runs=2` with RESULT = 0 (the second run finds nothing left) and an exact RESULT count on the first run |
| c069 | read row visibility in a Function (VISIBLE_COUNT is an assertion function only) | returns the number of rows whose Result is SAME as "Reject", which equals the visible count only because FILTER uses the same SAME test |
| c061, c064 | "On a No WPS / Rejected Welds sheet ...": create the output sheet if it is missing and also rebuild it every run (rule 22) | the output sheet is an argument, ASSUMEd to exist (same as c057, c058, c059, c070) |
| c061, c064 | copy a cell's number format (VCL has no op for it) | the Expiry Date and Report Date values are copied with WRITE_ROW and rely on Excel's default date format on assignment; TESTs check values only |
| c065 | a numeric FIXTURE column that also holds non-numeric text (`+boundary` on `int()`, `num()`, `seq()` and `dates()` takes numbers or dates and "" only; V262) | grn_01 covers blank quantities with numeric ones, and grn_02 holds text-typed quantities ("TBC", "n/a", "20") built with `values()`, so the output cells hold the original text |
| c065 | "On a Short Receipts sheet ...": create the output sheet if it is missing and rebuild it every run (rule 22) | the output sheet is an argument, ASSUMEd to exist (same as c057, c058, c059, c061, c064, c070) |
| c066 | the request names four statuses (Copied, Already there, Missing, Bad name), but COPY_FILE also gives Conflict, Locked and Too long, and in Excel Check copy and Failed | Status shows the op's own word, stated in an ASSUME; the fixture includes Conflict and Locked rows |
| c067 | "if the file holds a different number, update it": WRITE_TEXT never overwrites | a different existing number gives status Conflict in G1 and the file is left unchanged (ASSUMEd); a real gap, because the file can go stale |
| c067 | a spaces-only Actual Date cell in a `dates()` fixture | counts as missing (IS_EMPTY semantics, on an ASSUME) but no TEST covers it, because a `dates()` column cannot hold a spaces-only cell |
| c071, c072 | "on a ... sheet" for every output sheet of a BUILD, rebuilt each run (rule 22) | all the output sheets are arguments and the spec ASSUMEs that every sheet exists (five in c071, three output sheets in c072); it cannot create them on a first run |
| c072 | the request names a "Flag column" that is not among the ITP Tracker's columns | found with COL; if it is missing the spec adds the heading after the last used header in row 1 (SET_VALUE to row 1, the rule 14 exception), which forces `MODIFIES $itp` for the whole sheet and weakens the automatic "nothing else changed" check; compensated with PRE_COUNTA TESTs on the other columns and a second fixture file (insp_02, no Flag column) that tests the heading |
| c072 | a Report Date typed as text in a sort | ASSUMEs real dates, because text sorts unpredictably (text before numbers when descending); no TEST covers it |
| c074, c089 | compare two cells as numbers when they hold numbers typed as text: after IS_NUMBER, `<`, `<=`, `>` and `>=` still compare the two texts ("9" < "10" is false), and there is no NUM() or VAL() | c089 compares through a calculation, `CELL(iss) - CELL(req) < 0`, which does convert text numbers; c074 is not stored: its three tries failed, and try 3, which had the same idea, stopped at a FIXTURE slip before any TEST ran |
| c074, c078, c080, c082, c088 | one fixture column that holds real numbers and a non-number such as "n/a" (same as c034, c039, c051) | c078, c080 and c082 list every value as text in `values(...)` with a full `+boundary`; c088 tests its IS_NUMBER guards with blank cells only |
| c073, c075, c076 | a date fixture column (`reldates`, `dates`) that holds text such as "TBC" (same as c019, c057) | c073 and c075 test the IS_DATE guard with blank cells only; c076 adds two sheets whose whole date column is `values()` text |
| c081, c088, c090, c092 | tell two Worksheet arguments apart, or read a sheet's name: an output sheet that has the register's own headings passes PRE when the two are swapped, and the run would clear the register | c088, c090 and c092 test only a swap the PRE can see; c081 adds the PRE `COL($out, "Job ID") = 0`; needed `SHEET_NAME($ws)` or a PRE that two sheets differ |
| c088 | copy a row by header: COPY_ROW copies columns 1 to n | six `COL()` VARs and a six-value WRITE_ROW |
| c078, c080, c081, c088, c089, c090, c091, c092 | rows in key order (same as c036, c057) | first-seen order, then SORT; the row-counter mutants are then equivalent, except where a fixed last row is written after the SORT (c079's Total, c091's No grade), which catches them |
| c082, c086, c089, c091 | a set (same as c039): DICT_ADD needs a value and a mode, and a Collection is filled only by LIST_FILES | `1, mode=keep`, with its two equivalent mutants; c086 walks `ITEMS(files)` with SAME for every row instead |
| c089 | pass a Dictionary between the TASKs of a BUILD (rule 23: only sheets, books, ranges and values) | FlagWaitingJobs reads the BOM again to rebuild the set WriteJobShortage already had |
| c092 | ignore the spaces inside a key ("PQR 12" against "PQR12"): CLEAN_TEXT only trims and collapses them | an ASSUME says such numbers stay different |
| c075, c090 | one range for "this column, or every data row, below the header", and a whole sheet row | fills are cleared one cell, or one `ROW_RANGE($ws, r, 1, LASTCOL($ws, 1))`, per row inside the loop |
| c087 | FIND in one column (same as c049), and the column of a FIND result (only ROW_OF exists) | a `LOOP_ROWS dir=up` that keeps the last match seen; needed COL_RANGE(ws, col, from, to) or COL_OF(range) |
| c084 | tell a cell that holds only spaces from a truly empty one (IS_EMPTY is true for both) | `IS_EMPTY(x) AND LEN(x) > 0` |
| c084, c086 | the last used row of the sheet (same as c043; ROWS_USED is an assertion only) | LASTROW of one column on an ASSUME; c084 walks each column to its own LASTROW |
| c086 | whether one file exists (FILE_EXISTS is an assertion only) | `LIST_FILES(folder, "*", into=files)` once, then every name compared for every row |
| c087 | return a row number and a reason, and "say so" without changing the sheet | -1 with a MSG for every case where the file gave no heat number: the same RESULT as a failed PRE, told apart only by ERROR_COUNT = 0 |
| c082, c083 | MODIFIES for "one column, plus its heading when it is missing" | `MODIFIES $ws` for the whole sheet, so the automatic check is lost for the other columns; PRE_COUNTA assertions cover them |
| c091 | rewrite a cell's text and keep its type (SET_VALUE of `UPPER(TRIM(cell))` turns a number into text) | compares first, `cell <> UPPER(TRIM(cell))`, and writes only when the text changes |
| c090 | a TEST cannot read a number format (c061, c064: nor can a spec copy one) | relies on Excel showing a written date as a date on the rebuilt sheet |
| c073, c088, c089, c090, c091, c092 | a TEST cannot see a MSG, and no TEST calls modMain.Run | "tell me how many" is proven only as the Function's RESULT; c075 and c077 left the MSG out |
| c094 | a SET_FORMULA that names another sheet whose real name has a space ('Welder Quals'): the formula may only name a sheet every TEST workbook has, and FIXTURE sheet names cannot have spaces (same as c065's request side, D65) | not stored: three tries; a short sheet name would pass but give the real workbook a wrong formula |
| c093 | SET_FORMULA over a range of variable length: RANGE takes only a quoted A1 text | a LOOP_ROWS with SET_FORMULA on each CELL, style=r1c1 |
| c096 | return a value from inside a loop (whether RETURN leaves at once is not said; same as c087) | LET(found, r) then EXIT_LOOP_IF found > 0, which leaves two equivalent mutants |
| c097 | a TEST that re-runs the macro with a different argument (runs=2 repeats the same call), and a Function that reads VISIBLE_COUNT | counts the visible rows again with SAME; the second-customer re-run is not proven |
| c105, c074 | a FIXTURE column that holds numbers and a text such as "n/a" (same as c034, c039, c051, c074) | a blank cell stands for "not a number"; c108 used text(3)+boundary("4", ...) for text numbers |
| c095 | a number format for the column the spec writes without declaring the whole sheet in MODIFIES | ASSUMEs the cells are already formatted |
| c107 | a request that says "tool, started with one macro" but fits one TASK of 39 OP lines: the family build needs a BUILD | not stored: the request was too small for a BUILD (rule 9 is right); a larger build request replaces it |
| c074, c124 | a FIXTURE column with real numbers beside non-numeric text, or real dates beside text dates (same as c034, c105) | numbers typed as text are testable since D94; c124 uses a second fixture file for real dates |
| c119 | one output row per pair of keys (supplier and grade): no composite key that can be split again | not stored; two dictionaries keyed on the joined text, rows written on first sight, two SORTs |
| c126 | a TEST that sees an empty folder (FILE_EXISTS and FILE_COUNT see files only) | the folder's creation is proven only through the statuses the macro writes |
| c127 | a TEST that checks what a formula shows (only its text can be checked, D43) | the formula's text is asserted; its IF logic is untested |
| c128 | a FIXTURE sheet whose name has a space, so "if it isn't there yet" can't be shown with the sheet already there | runs=2 with ERROR_COUNT = 0 proves the second run adds nothing |
| c129 | FIND in one column found by its heading (same as c087) | a loop over the column instead of FIND |
| c106, c107 | a build request that one TASK of under 40 steps can do is answered with a TASK, which the corpus refuses for the family build | not stored; batch 7's build requests ask for steps that can also be run on their own |
| c148, c150, c151, c152, c155, c147 | a BUILD with several no-argument entry macros ("each step should also be a macro I can run on its own"): only modMain.Run may pass SHEET(THIS_BOOK, ...) | c148 and c152 not stored (the request asked for it, D96); the others ASSUME the steps run through Run or RunHeadless's step argument |
| c137, c133 | a FIXTURE column with real numbers beside non-numeric text (same as c034, c105, c124) | c137 not stored; c133 uses two fixture files |
| c119, c135, c138 | a dictionary value with two parts, or a second count per key | a second or third dictionary |
| c119, c135, c143, c158, c159 | SORT with a second key, or a stated tie order | ASSUMEs, or fixtures with no ties |
| c142 | a FIXTURE cell holding an error value, so an IS_ERROR guard can be tested | the guard stays, untested |
| c144 | a TEST that sees an empty folder (same as c126) | the status text proves it |
| c145 | SET_FORMULA on a column range whose last row is known only at run time (same as c093, c127) | a loop with one CELL per row |
| c146 | the number of visible rows in a Function (VISIBLE_COUNT is an assertion only, same as c097) | a counter that repeats FILTER's rule |

## KGC documents (the survey, D107)

What ATHENA needs for KGC's own documents and VCL 0.6 can't say. The jobs (W1 to P5) and the forms are in
`docs/kgc-documents.md`; VCL 0.7 (`docs/kgc-documents-plan.md` Phase 3) answers these rows.

| Jobs | Could not do | What a recipe can do today |
| --- | --- | --- |
| all | a FIXTURE that has a form's layout: merged cells, formulas, number formats, a picture, a print area | a FIXTURE of plain columns, which is not the form |
| R1, R3 | write into a merged range, or merge a new enquiry block over its item rows | write the top-left cells and leave the merging to a person |
| E1, R4, S1 | ROUND, ROUNDUP to a multiple (`-3`), PI, MIN and MAX as value functions | SET_FORMULA, so Excel computes them and no TEST sees the number |
| W3 | `TEXT` in a SET_FORMULA formula (the WPS's `TEXT(R33,"0.00")`) | not allowed: `TEXT` is not on the allowlist |
| W1, W4, R2 | read one workbook and write another | none (macros open no second workbook until March 2027, D36) |
| E4, S3, P4 | mark a text as written by the AI, so a person checks it | an ASSUME line, which nobody sees in the workbook |
| S1, S2, P1 to P5 | fill a Word document: fields, a row, a column or a whole section repeated per item, an optional section, the header and footer | none: VCL has no Word kind |
| S1, S2 | write a number as text in the Indian grouping (`2,89,000`) | FORMAT numfmt on a cell, not in a text |
| R1 | write a cell note (comment) | none |
| P1 | page numbers in a contents table (they depend on Word's layout) | none: typed and checked by a person |

Found by corpus batch 9 (the document jobs, D137, D138):

| Jobs | Could not do | What a recipe can do today |
| --- | --- | --- |
| c168 to c170 | pass a template's sheet whose name has spaces or symbols ('Enq Summary', 'Assumptions & Clarif.') to a Worksheet argument in a TEST | **answered by D138:** `call=StampEnquiry('Enq Summary')` |
| c184 | a Word recipe with none of a repeated part (no equipment sections, no query rows) | **answered by D138:** `REPEAT ... from=[]` removes it |
| c162, c163, c166 | practice data that varies on a template: a template FIXTURE is the form as it is, so every TEST sees the same few rows and a recipe's TESTs can't catch enough deliberate bugs (blank keys, a second job, a value at a boundary) | **not yet:** a FIXTURE line that overrides chosen cells of a template (for example `FIXTURE est_02.xlsx template=estimation set='Enq Summary'!B3="",C3=5`), designed with its own note before it is built; meanwhile such a job uses a plain FIXTURE with the template's columns |
| c176 | a value worked out per row of a REPEAT read from a range (an item's total = Qty x unit price), and a total over the rows (total quantity, grand total): a FIELD or a bound column only copies a value | **not stored** (retired after three rounds): a Word recipe reads the totals from cells the workbook already computes, or the request types them |
| c183 | a REPEAT that takes only some rows of a range (the items of one enquiry, E-9101, out of the whole register): `from=` reads every row of its range, and `match=` works only inside a repeated section | **not stored:** the recipe hard-coded the enquiry's rows of the practice register, which no real register would match; needs a row filter on a REPEAT source, designed with its own note |

## Wording of the prompt to fix

From corpus batch 9 (D140): the helpers' brief added four rules that the prompt implied but did not say. **In the prompt
since D142 (hard rule 25), with the column heading below:**
- a part of a Word template the request does not ask for is left out (`from=[]`, KEEP ... IF FALSE, a field ""), never
  filled with invented placeholder text;
- when a template FIXTURE can't vary enough for the TESTs, use a plain `sheet=` FIXTURE with the template's headings;
- a list on a sheet is read to its last used row, never at the practice form's row numbers;
- text the user typed is never AI_TEXT.
Seen again in the benchmark on the document items (D141): a new column on a sheet gets its heading too (c168), and the
user's own words were marked AI_TEXT again (c168).

| Pair | Sentence | Problem |
| --- | --- | --- |
| c021 | rule 19: "repeat dictionary keys with +dupes(<n>) or values() counts of 2 or more" | different spellings of one key (" h-100 " and "H-100") do not count; the first data row must change the result |
| c025 | rule 19: "at least one blank cell" | V059 wants one in every FIXTURE sheet of every file the SKIP_IF reads |
| c026 | FIXTURE: "+boundary(v1,v2,...) the first data rows hold exactly these values" | every boundary value must also be in `values(...)`, listed no more often than its count (V264) |
| c028 | FIXTURE: "They may be short forms of the real sheet names" | a formula needs the sheet's exact name, so a short form does not work in SET_FORMULA |
| c031, c032 | rule 9 ("One macro or one tool is no reason for a BUILD") against Example 4 ("Make it one tool I can start with one macro") | Example 4's request invites a BUILD that one TASK would do |
| c032 | rule 5: "swap two of the sheets RunHeadless takes" | swap two whose headings differ, or the PRE still passes |
| c019 | rule 15: "guard ... in a nested IF" | SEMANTICS says SKIP_IF NOT IS_DATE(x) guards too |
| c033, c039 | rule 19: "(a "" boundary value in an early row, or +blank(<n>); LASTROW ignores a blank in the last row)" | a `LASTCOL($ws, 1)` mutant survives unless a data row is narrower than the header (a trailing column blank in row 2); and a blank key in the last row means the loop never visits that row |
| c036, c037, c051 | rule 19: "stale=<n> rows" (and Example 4's `stale=2`) | stale must be larger than the number of rows the macro writes, or a deleted CLEAR survives (raised to 6 and 8) |
| c034, c039, c050, c051 | FIXTURE: "+boundary(...) the first data rows hold exactly these values" and "for values(...) the values move up, so the counts stay the same" | a boundary value must fit the column rule (V262: `int()` and `num()` take numbers only) and the list must be the same multiset as the `values(...)` counts (V264); text is possible only with `values()`, which stores text (V033 for bare numbers); the form of a date in `+boundary` for `dates(...)` is not given |
| c042, c043 | rule 15: "Guard with the check itself ..., never with a flag variable set earlier" | read as banning every flag; it only concerns a guard, and a Boolean that is not a guard (`hasOther`) avoids counter mutants such as `+ 1` to `+ 2` |
| c042, c043, c044 | rule 5: "When the test workbook has another sheet, add a wrong-sheet TEST" | unclear whether a spec should add a Notes sheet only to have one |
| c050 | rule 17: "prefer Functions returning a count" | in a BUILD a callee's count that the caller discards cannot be seen by any TEST; the callee should be a Sub, or its result used |
| c050, c052 | rule 23: "its own GOAL, PRE, MODIFIES and ERR" and "a fixture where the callee's PRE fails and one where it gives 0 when Run checks n < 0" | the TASK format marks PRE and MODIFIES optional; the second sentence is hard to parse |
| c051 | rule 19: a blank cell in every column a `SKIP_IF IS_EMPTY` tests | with dictionary lookups this invites a guard pair (one when building, one at the lookup), and one of the two is always an equivalent mutant |
| c036, c038, c041 | DICT_GET and `SET_VALUE(cell, "")` | the prompt never says what DICT_GET gives for a missing key (a Long variable gets 0), or whether `SET_VALUE(cell, "")` leaves the cell empty (c034 used it; c035, c041, c042, c043 used `CLEAR(..., what=contents)`) |
| c037 | SORT | the prompt does not say whether SORT is stable or how it orders text; the spec has an ASSUME that ties come in no fixed order |
| c044 | TEST ASSERTIONS | `VALUE(cell) = "text"` compares with case, `COUNTIF` does not; this is said only under "= and <>" |
| c057 | rule 19: "Give each column that a SKIP_IF IS_EMPTY tests at least one blank cell (a "" boundary value in an early row, or +blank(<n>); ...)" | V059 wants the blank in every FIXTURE sheet that has the column, not once per spec: the second fixture file got V059 (same as c025) |
| c057 | rule 19: "repeat dictionary keys with +dupes(<n>) or values() counts of 2 or more" | a spec with several `DICT_ADD mode=sum` lines needs a key added at least twice through each such line, or `sum` to `overwrite` survives (c057 try 1, two survivors) |
| c057 | SEMANTICS: nothing says what DICT_GET gives for a key that is not there | the helper seeded all three dictionaries with 0 "to be safe", which made two seed lines equivalent mutants (see c036, c038, c041) |
| c057 | rule 22: "Only the run that adds a sheet can write to it, so a tool that rebuilds an output sheet on every run takes that sheet as an argument and ASSUMEs that it exists." | dense, and it conflicts with a plain "build a ... sheet" request; the helper understood it only through Example 4 |
| c057 | rule 19: stale=<n> | nothing says how to choose n; the helper worked out that it must exceed the number of rows the macro writes (stale=6 for 4 rows; same as c036, c037, c051) |
| c057, c068 | MODIFIES: lists "CLEAR what=all or formats" as needing the whole sheet | never says that `CLEAR what=contents` on a CELL, or SET_FORMULA, is allowed under `MODIFIES $ws["<header>"]`; the validator accepts both, so the helper only inferred it |
| c057 | rule 15: guard date comparisons "in a nested IF" | the SEMANTICS line for SKIP_IF says `SKIP_IF NOT IS_DATE(x)` guards x for the rest of the pass; rule 15 should name SKIP_IF (same as c019) |
| c057 | FIXTURE: "For values(...) the values move up, so the counts stay the same." | cryptic; the helper worked out from Examples 3 and 4 that `+boundary` must be a sub-multiset of `values(...)`, and that a boundary list covering every row makes the column fully fixed (see c026) |
| c053, c062 | rule 17: "a TEST can read a cell, not a MSG", against requests that say "tell me how many" | no example shows MSG in a TASK Function; the helpers wrote MSG plus RETURN(count), and c053 dropped `PERF screen_off` because a message box with screen updating off may not repaint |
| c057 | rule 5: the wrong-sheet TEST | for a TASK with two Worksheet arguments it does not say which to swap (a BUILD's wording does); the helper swapped the two |
| c057 | SORT `key=<col>` | stated only inside the DEDUPE paragraph ("cols= are sheet column numbers, as for SORT"); the helper used key=1 on a range that starts at column A |
| c062 | `VALUE(Sheet![Header]n) = "text"` in a TEST | its case- and space-exactness is said only for `=` and `<>` in expressions (see c044); c062 relies on it, and its 20 of 20 is consistent with it but does not prove it |
| c058, c070 | rule 22: "a tool that rebuilds an output sheet on every run takes that sheet as an argument and ASSUMEs that it exists" | when the request says "write a ... sheet" without "rebuilt", the prompt does not say which way to go (ADD_SHEET would leave a stale sheet on a re-run); it never says that "create if missing and rebuild" is impossible, so it reads as if some trick might exist |
| c058 | rule 19: "give each sheet the macro rebuilds (or whose fills it owns) stale=<n> rows" | a negative TEST that passes the register itself as the rebuilt `out` argument made V055 demand stale rows on the register: the sentence does not say a sheet counts as rebuilt whenever any TEST binds it to a rebuilt argument, and gives no way to test a "don't clear the wrong sheet" guard (the helper used a decoy sheet) |
| c070 | rule 19: "repeat dictionary keys with +dupes(<n>) or values() counts of 2 or more" | only exact repeats count for V057; spellings that differ by case or spaces, the very thing the spec normalises, do not, and the sentence does not say "exact" (same as c021) |
| c060 | rule 19: "Give each column that a SKIP_IF IS_EMPTY tests at least one blank cell" | V059 wants it in every FIXTURE sheet of every fixture file that feeds the macro; "each column" reads as once per spec, and the warning names only the first offending line, so the helper had to guess the rest (same as c025, c057) |
| c058 | Dictionary: "KEYS walks them in the order they were first added" | does not say which spelling a key keeps when later adds differ in case; c058 relied on the first spelling (a TEST confirmed it) |
| c058, c070 | SORT | not described at all: the helpers assumed text sorts case-insensitively like Excel and blank rows sort last (the interpreter agreed); "blank rows sort last" is what makes a row counter's start and step equivalent mutants, so one sentence would help authors |
| c055, c060 | rule 14: "The one exception is a header your own spec writes to row 1 ... SET_VALUE(CELL($ws, 1, c), "Checked") or a WRITE_ROW to row 1" | does not say whether a conditional write (inside `IF COL(...) = 0`) to a computed column (`LASTCOL($ws, 1) + 1`) counts; the helpers assumed it does and the validator accepted it |
| c060 | FIXTURE: "+boundary(v1,v2,...) the first data rows hold exactly these values ... For values(...) the values move up, so the counts stay the same." | "move up" is confusing; the helper understood only from Example 3 that the boundary list should be as long as the rows and match the counts |
| c055, c058, c060, c070 | rule 17: return a count and put a second count in a cell, because "a TEST can read a cell, not a MSG" | never says whether to add a MSG when the request says "tell me"; these helpers returned the count only (c053 and c062 added MSG) |
| c058 | rule 5: the wrong-sheet TEST | does not say whether each PRE condition needs its own isolating wrong-sheet TEST; the mutation tool did not require it, and the helper added swapped-argument and decoy TESTs anyway |
| c058, c060 | "status VARs and READ_TEXT's text VAR are String" | does not say what type DICT_GET's `into=` VAR needs; Long for counts and String for text were both accepted |
| c055, c058, c060 | MODIFIES: "Every TEST then checks that nothing else changed ... (unless the whole sheet is declared)" | a spec that adds a heading must declare the whole sheet, which switches that check off, and the prompt does not say to make up for it with PRE_ comparisons; the helpers added COUNTA and COUNTIF checks of the untouched columns |
| c054, c059, c069 | rule 17: "Put a second count in a cell: a TEST can read a cell, not a MSG." | does not say how a TASK should "tell the user" when the request says "tell me"; all three RETURN the count only (same as c053, c062, c055, c058, c060, c070: nine of nine helpers hit it) |
| c054 | "Option names are reserved words: ... fill ..." with the list of fill names (red, green ...) | unclear whether a VAR may be called red; the helper used redRows to be safe |
| c054, c063 | "Loop variables ... never repeat them in VAR." | silent on whether two sequential loops may reuse one variable name; c063 used `r` and `q` just in case |
| c059 | rule 19: "Give each column that a SKIP_IF IS_EMPTY tests at least one blank cell" | does not say it applies to every FIXTURE sheet a TEST passes in; an extra sheet added to close a mutant triggered V059 and cost a try (same as c025, c057, c060) |
| c059 | the prompt never mentions the 90% mutation floor or the corpus gate | and it does not warn that when a SORT follows the row writes, offset and guard mutants are masked, so fixtures with exactly 1 and exactly 2 groups are needed (try 1 scored 87.5%) |
| c059 | rule 22 against "make a ... sheet" | clear in itself, but it conflicts with a request that says "make a ... sheet" (same as c057, c058, c070) |
| c059 | FIXTURE values(...) | does not say that a quoted value with spaces at its ends (" Apex Steel ") is kept exactly; it worked, but the helper had to assume it |
| c063 | FIXTURE: "+boundary(v1,v2,...) the first data rows hold exactly these values ("" is a blank cell; numbers of days for reldates)" | does not say that reldates boundaries accept only numbers and "", or what `dates()` and `text()` boundaries accept; no example for text dates, the usual cleaning case; one sentence ("a column holds one kind of value: use two sheets to test text dates and real dates") would have saved a try |
| c063 | "values(...) ... dates(...)" | does not say that date-looking text in `values("2026-03-05"...)` stays text; it did, but the helper assumed it |
| c063 | PARSE_DATE: "day and month 1 or 2 digits" | means "2026-6-1" counts as a valid text date; the helper kept such values out of the fixtures |
| c069 | TEST ASSERTIONS list VISIBLE_COUNT, but the Value functions list has no way to count visible rows | "tell me how many rows are visible" needed the SAME-count workaround; the prompt could say so or offer such a function |
| c064 | rule 5: "When the test workbook has another sheet, add a wrong-sheet TEST that passes it and expects RESULT = -1 AND ERROR_COUNT = 1." | when the output sheet has the same headings as the source, swapping the two does not stop at PRE; the helper added a Notes sheet and passed that; the prompt could say the wrong sheet must lack the headers the PRE checks |
| c056 | SEMANTICS: "VARs start at 0, "" or FALSE", against Example 1, which still writes `LET(removed, 0)` | the helper copied the example, and the mutator flagged `LET(marked, 0)` as a redundant step (c056 try 1 scored 20 of 24); the example and the rule disagree in spirit |
| c056, c061 | DICT_GET and DICT_ADD: what DICT_GET gives for a key that is not there, and whether an empty key such as TRIM("") may be added | the helpers only read keys the first pass had added, relied on EXISTS, and dropped a blank-key SKIP_IF that the interpreter accepts but the prompt does not promise works in Excel (same as c036, c038, c041, c057) |
| c056 | blanking one cell: SET_VALUE "stores text as exactly that text" | the helper was unsure that `SET_VALUE(cell, "")` gives an empty cell and used `CLEAR(CELL(...), what=contents)` under `MODIFIES $ws["Remark"]`, which validated; the prompt never says which to use (same as c034, c035, c041) |
| c064 | SORT on a header-only or one-row range | nothing says what SORT does there, so the helper first wrote a guard `IF listed > 1` that turned out to be redundant (c059 did the same) |
| c061, c064 | FIXTURE: "+boundary(v1,v2,...)" shows dates only as day offsets for reldates, and "For values(...) the values move up, so the counts stay the same" | the helper assumed `dates(...)` takes yyyy-mm-dd literals (it worked) and does not know whether the boundary list must match the values counts, so it kept them consistent everywhere (same as c026, c060) |
| c061 | rule 14: "check every header you use with a PRE line" | unclear for an output heading copied from another sheet's header cell, as in `WRITE_ROW($out, 1, CELL($quals, 1, cWelder), ...)`; the exception mentions only quoted text; the helper checked the source headers in PRE and none on the output sheet, and it validated |
| c065 | EXPRESSIONS: "= and <> with text on either side they compare that text exactly ... compare numbers or dates only after IS_NUMBER or IS_DATE" | misled the helper: it read this as "after an IS_NUMBER guard, `<` compares numerically", but for text-typed numbers `<`, `>`, `<=` and `>=` compare as text ("10" < "9" is TRUE) even though IS_NUMBER is true for both; try 1 listed a line it should not have and missed another; the prompt never says so; suggested sentence: "IS_NUMBER true for \"25\" does not make < or > numeric on text: subtract first (LET(gap, a - b), IF gap > 0)" |
| c065 | rule 19 and FIXTURE SPEC | nothing says that `+boundary` on int/num/seq/dates accepts only numbers or dates (and "" for a blank); non-numeric text in a numeric column needs `values()`, whose values are all text |
| c065 | rule 5: "When the test workbook has another sheet, add a wrong-sheet TEST that passes it" | unclear whether the rebuilt output sheet itself counts as "another sheet"; the helper added an unrelated Notes sheet, as in Example 3 (same as c064) |
| c065 | rule 11: READ_ARRAY for more than about 1,000 rows | does not say whether the array's columns match the sheet's columns when the data does not start at A1; the helper ASSUMEd it starts at A1 |
| c067 | rule 19 / V059: "at least one blank cell" | seen only when the check runs; does not say it applies to every FIXTURE file that has the sheet (same as c025, c057, c059, c060); it cost a try |
| c067 | "A folder exists when a file is below it" | for the Docs folder the helper had to add a dummy notes.txt or the FOLDER_EXISTS PRE fails; easy to miss when the macro's own output file is the only thing the folder will hold |
| c071, c072 | rule 9: "One macro or one tool is no reason for a BUILD: a TASK is a macro", against a request that says "a tool, started with one macro" | Example 4 has the same phrasing and is a BUILD; the helper decided by size (four steps, well over 40 OP lines); the prompt does not say the OP-line count is the deciding test (same as c031, c032) |
| c071, c072 | rule 23: "each with its own GOAL, PRE, MODIFIES and ERR" | reads as if PRE and MODIFIES are compulsory in every TASK, while the TASK FORMAT marks PRE as optional; a callee with no sheet to check (c072's WriteInspectionSummary) validated without a PRE (same as c050, c052) |
| c071 | rule 15: "never with a flag variable set earlier" | the helper used `LET(old, FALSE)`, `IF IS_DATE(x)`, `IF x < TODAY - 365`, `LET(old, TRUE)` and then `IF IS_EMPTY(pqr) OR old`; the validator accepted it, but the rule can be read as banning every Boolean VAR (same as c042, c043) |
| c071 | FIXTURE: "values(...)+boundary(...)" and "For values(...) the values move up, so the counts stay the same" | does not say that the boundary list must be exactly the same multiset as the `values(...)` counts, with rows equal to the boundary length; the helper learned it from Example 3 and generated the counts with a small script to avoid X008 (same as c026, c060, c061) |
| c071 | "KEYS walks them in the order they were first added" | does not say which spelling KEYS returns when the same key was typed in different case; the helper assumed the first typed and made every first spelling upper case so no TEST depends on it (same as c058, c070) |
| c071, c072 | the mutation scorer is not described anywhere in the prompt | it also changes number arguments, such as 1 to 2 in `LASTCOL($ws, 1)`, and an unread dictionary value or a row counter followed by SORT gives unavoidable equivalents; the helper learned this only by listing every survivor with `mutate_report`, because the CLI prints four |
| c072 | RANGE: "whole columns ... stop a TEST" | suggests whole columns are never allowed, but `COUNTA(Itp!E:E)` in an assertion worked |
| c072 | rule 14: "a header your own spec writes to row 1 ... as quoted text, SET_VALUE(CELL($ws, 1, c), "Checked") ... needs no PRE line" | does not say whether a `COL($ws, "Flag")` lookup of that same not-yet-existing heading is exempt too; it is (the validator accepted it), but the helper had to try it to find out (see c055, c060) |
| c074, c089 | EXPRESSIONS: "compare numbers or dates only after IS_NUMBER or IS_DATE", and rule 15 (same as c065) | still the first fix: `<`, `<=`, `>` and `>=` compare two text-typed numbers as text even after IS_NUMBER, while a calculation converts them; it failed a TEST in c074 try 2 and in c089 try 1, and nothing says the subtraction form works |
| c074, c076, c078, c080, c082 | FIXTURE: "+boundary(v1,v2,...) the first data rows hold exactly these values ("" is a blank cell; numbers of days for reldates)" | does not say the values must fit the column rule (same as c034, c063, c065): five first tries were lost to `+boundary value 'n/a' doesn't fit int()` (or `num()`, `dates()`); rule 15 invites a not-a-number test and the prompt shows no way to build one (c073 and c075 held back for the same doubt) |
| c074, c078, c080, c082, c084, c085, c089 | FIXTURE: "values("a"x<n>,"b"x<n>)" | does not say that `values("10")` stores the text "10", that a value keeps the spaces at its ends, or that a value of only spaces is kept (same as c059, c063) |
| c074, c085 | FIXTURE: "For values(...) the values move up, so the counts stay the same" | does not say each boundary value must appear in `values(...)` that many times (same as c071): it cost c074 its third try; a hint that a full `+boundary` list fixes the whole order would help |
| c076, c083 | rule 19: "Give each column that a SKIP_IF IS_EMPTY tests at least one blank cell" (V059) | holds for every FIXTURE sheet a TEST passes, not one of them (same as c025, c057, c067): it cost each a try |
| c081, c089 | rule 5 and the BUILD rules ("swap two of the sheets"), against rule 19's `stale=<n>` | a sheet passed in the place of a rebuilt argument needs `stale=<n>` rows (V055) even when the run stops at PRE; it cost c081 a try, and c089 then swapped the two sheets that are not rebuilt |
| c088, c090, c092 | BUILD rules: "swap two of the sheets RunHeadless takes" | does not say the swap must be one the PRE refuses: with an output sheet that has the register's headings the obvious swap passes PRE and clears the register (see c064, c065) |
| c088, c089, c090, c091, c092 | rule 23: "Check that VAR (IF n < 0) only when the callee has a PRE the caller doesn't", against Example 4's Run | Run has no PRE and RunHeadless has one, yet Example 4's Run shows the bare result ("...: -1"); c088, c090 and c092 added `IF n < 0` with a second MSG, c089 and c091 kept the example's form; nothing says Run's lines are neither mutated nor tested |
| c082, c083, c090, c092 | rule 19: "put the values that sit exactly on each <, <=, > or >= comparison in the first rows" | nothing says row 2 must be a row every step acts on (a `from=2 -> 3` mutant survived c092 try 1 and c090 try 2) and narrower than the header row when the spec uses `LASTCOL($ws, 1)` (c090 try 1, c083 try 2, c082 try 2; same as c033, c039) |
| c073 | SEMANTICS: "VARs start at 0, "" or FALSE", against Example 1's `LET(removed, 0)` (same as c056) | copying the example gives a guaranteed equivalent mutant, which c073 keeps |
| c073, c076, c077, c082 | blanking one cell (same as c056) | c076 and c082 used `SET_VALUE(cell, "")`, c073 and c077 `CLEAR(..., what=contents)`; c077: that CLEAR under `MODIFIES $ws["Remark"]` is allowed only by what the MODIFIES sentence leaves out |
| c078, c079, c081, c090 | DICT_GET for a key that is not there (same as c056, c061) | c078 guards with EXISTS; c079, c081 and c090 add 0 on every row, which in c081 is the one surviving (equivalent) mutant |
| c078, c090 | "DICT_ADD(<dict>, <key>, <value>, mode=...)" | the four modes (overwrite, keep, sum, count) are never defined: what count does with the value, what sum does to a new key |
| c078, c079, c080, c081, c088, c090, c091 | SORT (same as c037, c064) | SEMANTICS has no SORT entry: where blank keys go (only Example 1's ASSUME says), ties, case, and whether a header-only range is safe; c090 and c091 added a fixture to find out |
| c079, c091 | (no pattern) | a fixed last row after a SORT (a Total, a "No grade" row); writing it at the row counter after the SORT works |
| c079, c088, c091, c092 | (no rule) | a blank group key in a summary: c092 counts it under "(blank)", c091 under the "No grade" the request asks for, c079 and c088 leave the row out, each on an ASSUME |
| c079 | rule 15: "a value from the workbook (a cell, an array element, a dictionary value)" | unclear whether a count the spec itself added to a dictionary still needs IS_NUMBER; the helper kept separate counters |
| c084, c091 | rule 15: "compare typed text with SAME" | reads as absolute, but a clean-up must find cells that differ from their own tidy form, which needs the exact `<>` (the exception is only implied by the SEMANTICS line for = and <>) |
| c084, c085 | TEST ASSERTIONS: "COUNTIF ... text matching ignores case" | nothing says whether `VALUE(cell) = "SMAW"` in an assertion is case-exact, so a TEST may not prove an upper-case result; c085 leaned on RESULT |
| c084 | rule 16: "The goal TEST uses runs=2", with rule 17 (return a count) | for a clean-up the second run rightly returns 0, so the goal TEST can't check the count; a hint to check it in a `runs=1` TEST would help |
| c073, c075, c077 | rule 17: "a TEST can read a cell, not a MSG" | no answer to "tell me" (same as nine pairs of batch 3): c073 kept MSG and RETURN, c075 and c077 RETURN only |
| c082, c083 | rule 14: "a header your own spec writes to row 1 ... needs no PRE line" | does not show "add the heading if it is missing" (`COL` = 0, then `LASTCOL($ws, 1) + 1`), nor say whether an assertion may use `Sheet![Header]` for a heading the macro adds (c083 used column letters) |
| c086, c087 | rule 21: "write each file op's status where the user can see it" | LIST_FILES gives no status; no example uses LIST_FILES or ITEMS; and it is not said whether a MSG counts when the request says to change nothing |
| c087 | "EXIT_IF leaves the procedure ... (use IF ... THEN RETURN(<value>) to return something else)" | does not say plainly that RETURN leaves at once, so the helper nested IF and ELSE instead; and FIND's "(an empty text finds NOTHING)" sits in the match=part clause |
| c091 | MODIFIES: "a CALL that passes $x to a callee that changes it needs a line on $x in the caller ... [headers] must name the same headers" | with two callees that change different columns of one sheet the caller's line contains both; "at least those headers" would say it |
| c089, c091 | rule 23: "keep a Function's result with into=<VAR>" | does not say whether a CALL may drop a Function's result; both made the steps whose count is not reported Subs |
| c075, c090 | rule 19: "stale=<n> ... with a red fill across the whole row" | which rows of a sheet with data get the stale fill cannot be chosen, and how many columns "the whole row" covers is not said |
| c075 | FIXTURE: `+boundary` on `dates(...)` | how a date boundary is written is not said (bare yyyy-mm-dd worked; same as c061) |
| c085 | SAME | trims the ends only; that spaces inside a value need CLEAN_TEXT is nowhere in one place |
| c083 | DICT_GET `into=<var>` | the Types text does not say what type the VAR needs for a value copied from a cell; the helper used Variant |
| c077, c086 | LASTROW | nothing says which column to use when the tested column may be blank in the last rows; both used the key column on an ASSUME |
| c074, c098, c105, c106, c110 | FIXTURE: "+boundary(v1,v2,...) the first data rows hold exactly these values" and "For values(...) the values move up, so the counts stay the same" | does not say that every boundary value must be in values(...) with the same count, that int() and num() boundaries take numbers only, that seq() takes numbers, or how a date boundary is written on dates() (bare yyyy-mm-dd; a quoted date is refused): eight tries were lost to it in this batch, and c106 and c098 did not pass because of it |
| c098, c099 | rule 5: "add a wrong-sheet TEST that passes it" | swapping the source and output sheets makes the checker treat the source as a rebuilt sheet and ask for stale=<n> (V055); say to pass a third sheet |
| c094 | SET_FORMULA: "it may name another sheet only when every TEST workbook has a sheet of that name" with "FIXTURE sheets have no spaces" | together they make a formula naming a real sheet with a space impossible, and nothing says to ask or NOTE instead |
| c093 | RANGE(<ws>, "<A1 ref>") and "style=r1c1 writes the same text to every cell of the range" | suggest a range can be built with &; it must be a literal |
| c099 | Dates: "TODAY + n and TODAY - n ... are dates" | does not say that date minus date gives whole days (it does) |
| c101 | rule 19: "stale=<n>" | still does not say which rows get the stale fill (same as c075, c090) |
| c108 | DICT_GET into= | does not say what the VAR holds when the key is missing (0 in the interpreter) |
| c107 | SORT | does not say whether ties keep their order |
| c074, c115, c117, c120, c124 | FIXTURE `+boundary` (same as D93's first row) | still the first fix: c074 lost its last tries to it, c120 did not pass because of it |
| c098, c119 | rule 5: the wrong-sheet TEST | a swapped source and output sheet still triggers V055 (c098, a sixth try lost) and, when the output sheet has the input's headings, passes PRE (c119): say to pass a third sheet that lacks the headings |
| c118, c119 | "Option names are reserved words: ... key ..." | easy to miss when naming a VAR; c119 lost a try to `key` |
| c113 | FORMAT fill=none | nothing says it is how old highlights are cleared |
| c114 | rule 14 | silent on a heading that may or may not be there (the COL = 0 branch) |
| c116 | DICT_GET into= | still does not say what a missing key gives (same as c108) |
| c126 | MAKE_FOLDER statuses | the request's three words cover only some of the statuses; nothing says how to map the rest |
| c127 | SET_FORMULA style=r1c1 | does not say one CELL is a valid range (it is) or that RANGE needs a literal (same as c093) |
| c124 | TEST assertions | nothing says how to check a date value (`VALUE(...) = "2026-03-15"` works) |
| c130 | rule 23 | does not say that a callee whose count nobody reads should be a Sub; the unused count cost a try |
| c119, c131, c133, c137, c140, c156, c157, c158 | FIXTURE `+boundary` (same as D93, D95) | all ten helpers of batch 7 named it; c137 did not pass because of it |
| c131 | the reserved words | a VAR named like a fill colour (red) breaks FORMAT fill= and stops the run with RESULT -2 and no message; fill names are not listed as reserved |
| c143 | rule 5 and rule 19 | swapping two sheets with the same headings neither fails PRE nor avoids V055 (same as c098, c119) |
| c138 | DICT_GET into= | what a missing key gives (0, and the old value is not kept) is still not said (same as c108, c116) |
| c139, c141 | SET_VALUE of "" and VALUE(...) in a TEST | whether "" clears a cell and whether VALUE compares exactly are not said |
| c144 | MAKE_FOLDER statuses | Created and Exists against a request's Made and Already there (same as c126) |
| c150, c152 | rule 23 | does not say that no Sub but modMain.Run may pass SHEET(THIS_BOOK, ...) |
| c159 | SORT key= | whether key is a sheet column or a column inside the range |

## Tooling notes (not the language)

| Seen in | Note |
| --- | --- |
| all six helpers | `vclc mutate` lists 4 survivors and then "... and N more"; there is no way to list them all (D58 knew this) |
| c036, c050, c051 | plain `mutate` and `--snapshot` give different scores for the same spec: plain mode counts a mutant as caught only when a TEST assertion fails, while `--snapshot` also compares the final workbooks, and the corpus gate uses `--snapshot`; the prompt never mentions it. (Neither mode samples: each gives the same score on every run, D73.) The FORMAT mutants of c050 survive in plain mode |
| c060 | V059 names only the first offending line, and a second fixture file can trip it again after the first is fixed (c057 had the same); a lint that listed every FIXTURE sheet lacking the blank would save a round |
| c066 | the helper had overwritten its try-1 draft before saving it, so `try1.vcl` was rebuilt from its own first draft and `try1.txt` is the real check output of that rebuilt file (it reproduces the same V253), so the repair seed is faithful but reconstructed |
| c071, c072 | `vclc mutate` prints four survivors; `mutate_report` in Python lists them all, and the corpus helpers need that to tell a real fixture gap from an equivalent (already noted by all six helpers of batches 1 and 2) |
| all six helpers of batch 4 | a surviving mutant is printed as `line 120: 2 -> 3`: no OP text, no token when the line holds the number twice (`LASTCOL($ws, 1) + 1`), and no TASK name in a BUILD |
| batch 4 | the helpers were given one command for the corpus gates (`gate.py`, kept outside the repo: layout, check, TESTs, build and lint, and the snapshot mutation score with every survivor listed), which answers the note of batches 1 to 3 that `vclc mutate` shows four; a `vclc gate` would give ATHENA and the next helpers the same |
| c082, c083, c088, c090, c092 | the gates pass with a catchable mutant left (the floor is 90%): six tries "passed but weak"; this batch's helpers were told to read every survivor and close the real ones, which cost five pairs one or two more tries and left no known fixture gap |
| c074, c076, c078, c080, c082 | a FIXTURE data mistake stops at the formatter (`vclc fmt`), reads like a layout problem, gives the column but no line, one problem at a time, and comes before any check or TEST: c074 lost two of its three tries this way (see c060) |
| c081 | V055 names the FIXTURE line but not the TEST that made the sheet count as rebuilt |
| c088, c090, c092 | modMain.Run's OP lines are not mutated; nothing says so |
| c074, c098, c104, c105, c106, c110 | a FIXTURE layout problem still costs a whole try and shows one problem at a time (same as c060, c074): 8 of the batch's failed tries were layout only; a fixture check that lists every problem without using a try would help |
| c101 | the survivor's line number is the line after `--fix` rewrote the layout |
| c098 | V055 names the source sheet without saying the swapped wrong-sheet TEST caused it (same as c081) |
| c074, c098, c106, c120 | layout problems one at a time, each costing a try (same as D93): four pairs lost tries to it again; V059 and V055 are given per fixture file, so a second file brings new warnings after a fix |
| c106, c130 | survivor lines are those of the file `--fix` rewrote, and two same-line `2 -> 3` entries don't say which constant |
| c147, c150, c155, c157 | the gate prints FAIL when only equivalents are under the floor, and survivor lines are those of the `--fix` file (same as D95) |
