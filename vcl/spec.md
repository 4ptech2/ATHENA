# VCL 0.7: VBA Command Language (20 Nov 2026)

VCL is the contract between Claude (which writes specs) and VBA Forge (which turns them into
tested VBA). This file is the reference that `validator.py` and the training data follow.
The Orchestrator prompt contains the same reference text, so update both together.
The formal syntax is `vcl/grammar.lark`; the reference meaning of the value functions is
`vcl/semantics.py` (tables in `docs/vcl-semantics.md`); the reasons behind each decision are
in `DECISIONS.md`.

Specs start with `VCL 0.7`. The validator still reads `VCL 0.6` to `VCL 0.1` specs: every 0.6
spec is also valid as 0.7 and gives the same results (E16), every 0.5
spec is also valid as 0.6 once it has its GOAL lines and gives the same results (E15), every
0.4 spec is also valid as 0.5 (E13), every 0.3 spec is also valid as 0.4 and gives the same
results once a DEDUPE `cols=1,2` is written `cols=[1, 2]` (E12), every 0.2 spec is also valid
as 0.3 (E8), every 0.1 spec is also valid as 0.2, and `compiler/vcl_migrate.py` rewrites 0.1
specs into 0.2. `compiler/vcl_goal.py` adds the GOAL lines and the 0.6 line to an older spec,
and `python compiler/vclc.py fmt` prints any spec in its canonical layout (D62).

Target: Excel 2016 desktop. Specs never rely on Microsoft 365 functions such as XLOOKUP or
dynamic arrays; every op compiles to plain VBA. (The `FILTER` op hides rows itself, without
AutoFilter; it is not Microsoft 365's FILTER function, which SET_FORMULA refuses.)

## Hard rules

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

## Reference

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

## Fixture generation (exact algorithm)

The FIXTURE SPEC seed rule, in full. `compiler/vcl_fixtures.py` implements it, and the
interpreter, the expected results and the fixture-builder VBA all use that one
implementation. It must never change, because the expected results and the dataset depend
on it.

```text
seed       first 8 bytes (big-endian) of SHA-256("<file>|<sheet>|<column letter>"),
           for example "bom_grn_01.xlsx|BOM|C"
PRNG       SplitMix64 on that seed; below(n) = uniform 0..n-1 by rejection sampling
values()   every value in the order written, then a Fisher-Yates shuffle
           (i from the last index down to 1, j = below(i + 1))
seq()      start + i * step, no randomness
int()      lo + below(hi - lo + 1), row by row
num()      lo + (hi - lo) * next() / 2^64, rounded to 2 decimals, row by row
dates()    first date + below(days + 1) days, row by row
reldates() TODAY + lo + below(hi - lo + 1) days, row by row; TODAY is the day the file is
           built (the fixture-builder VBA writes Date + n)
text(n)    n letters A-Z, each "ABC...Z"[below(26)], row by row

Then the modifiers, always in this order:
+boundary(v1..vk)  rows 2 to k+1 hold exactly v1 to vk. For values() each vi is moved up
           (swapped with the first later row that holds it), so the counts stay the same;
           for the other rules vi replaces the generated value. No PRNG draws.
+blank(n)  a partial Fisher-Yates over the rows below the boundary rows (all rows when
           there are none) picks the n rows to blank, drawing from the column's PRNG
+dupes(n)  its own PRNG, seeded from "<file>|<sheet>|<column letter>|dupes": a partial
           Fisher-Yates over the non-blank rows below the boundary rows picks n targets;
           each target, in pick order, takes the value of source[below(len(source))],
           where source is the other non-blank rows below the boundary rows
stale=n    a red (#FF0000) fill across the header's columns. rows=0: n new rows of the
           text "stale". With data: a partial Fisher-Yates with its own PRNG, seeded from
           "<file>|<sheet>|stale", picks the n data rows; their values stay
```

A values() entry of `""` is a blank cell, and so is a column without a data rule.

VCL 0.3 folder FIXTUREs: a file without `:<bytes>` gets 100 + below(900) bytes, from the
PRNG seeded with "<file>|<folder>|<path as written>|size", for example
"router_01.xlsx|Dump|r3.pdf|size". Such a file holds that many "x" characters. A VCL 0.4
file written `:"<text>"` holds exactly that text, with no PRNG draws.

## Changes after VCL 0.7 (25 Nov 2026)

Found by the document corpus batch (D137, D138). Both are additions: every spec stays valid and gives the same results.

- A TEST call may pass a sheet name in quotes to a Worksheet argument, `call=StampEnquiry('Enq Summary')`, as an
  assertion names it: a look-alike template keeps its sheets' own names, spaces and symbols included (D138).
- A DOCUMENT's `REPEAT ... from=[]` has no rows and removes the repeated row, column or section; a `REPEAT section`
  from=[] binds no fields (D138).
- Hard rule 25 says five things batch 9 and the benchmark showed (D142): typed text is never AI_TEXT; a list on a form
  is read to its last row; a column you add gets its heading; a plain FIXTURE when a template can't vary; and what the
  request doesn't give is left out of a Word template, never filled with placeholder text.

## Changes in VCL 0.7 (20 Nov 2026)

Designed in `docs/vep-0.7-documents.md` (KGC's own documents, `docs/kgc-documents-plan.md` Phase 3) and built in
its parts 3a to 3f. Every VCL 0.6 spec stays valid and gives the same results (E16). Details and reasons:
`DECISIONS.md` D109 to D116.

- The version line is `VCL 0.7` (E16).
- `FIXTURE <file> template=<name>`: a test workbook from a look-alike form in `data/templates/` (D110).
- Merged cells: writes go to a merged range's top-left cell; `MERGE`, `MERGED`, `BLOCK`; row ops refused on a
  sheet with merged cells (D113).
- `ROUND`, `ROUNDUP`, `MIN`, `MAX` with Excel's meaning (S27, S28, D111).
- `TEST ... read=<file>`: a second workbook, read-only, whose formulas give their saved values; ATHENA Offline
  only (D114).
- `AI_TEXT("...")`: text the AI wrote, listed for a person to check (D112).
- `DOCUMENT`: a spec that fills a Word template, with `NUMBER_TEXT` and `DATE_TEXT`; ATHENA Offline only (D115).
- Hard rule 25 (KGC's forms) and rule 26 (the layout, rule 24's last sentence before).

## Wording after the corpus (19 Nov 2026)

No new syntax and no new meaning; the version line stays `VCL 0.6`. The 150-pair corpus showed which sentences
misled the writers (`data/gaps.md`); these say what the tools already do. Details and reasons: `DECISIONS.md` D97.

- FIXTURE `+boundary`: which values fit which rule, and that a `values()` boundary uses only its own values.
  `values()` always holds text, and one column can't hold real numbers and text together.
- Rule 5: the wrong-sheet TEST passes a sheet whose headings fail PRE, never the swapped source and output.
- Rule 23 and the BUILD rules: Run is the only procedure with no ARGS, so a step can't be a macro of its own; a
  callee whose count nobody reads is a Sub.
- Fill colour names are reserved like option names; RANGE's A1 ref is written as it is; a date minus a date is
  days; DICT_GET of a missing key gives 0 or ""; RETURN leaves at once.

## Changes after VCL 0.6 (18 Nov 2026)

No new syntax, and the version line stays `VCL 0.6`. Details and reasons: `DECISIONS.md` D94.

- `<`, `>`, `<=` and `>=` on two values from the workbook have one meaning, in the interpreter and
  in the VBA: numbers (numbers typed as text too) as numbers, dates as dates, anything else as
  text (SEMANTICS, S26). Before, the interpreter compared two text values as text ("10" > "9" was
  FALSE) while the compiled VBA compared numbers, so a TEST could pass on an answer Excel would not
  give. ForgeLib gains ForgeCompare, and the self-test checks it in Excel.

## Changes in VCL 0.6 (21 Oct 2026)

Designed in `docs/vep-0.6-stage-a.md` (the AI plan's Stage A, CLAUDE.md item 4) and built in
its Phases 1 to 4. Every VCL 0.5 spec stays valid and gives the same results once it has its
GOAL lines (E15). Details and reasons: `DECISIONS.md` (E15, D59 to D63).

- The version line is `VCL 0.6` (E15).
- `GOAL <one plain-English sentence>` starts every TASK, and a BUILD and each TASK in it: 10 to
  200 printable ASCII characters that say what the spec does, not just the PROC name. It
  gives every spec its own English to VCL pair, for the model that will write specs (hard
  rule 24, D61).
- One canonical layout, which `python compiler/vclc.py fmt` prints and checks: keys padded to
  9 characters, 2 spaces per nesting level, one space after a comma and around operators and
  keywords, none inside brackets or around an option's `=`, no blank lines. The Layout lines
  of the reference say it; the examples already follow it (D62).
- Every message the checks give has a stable code, shown after it, such as `[V060]`, and listed
  in `docs/error-codes.md` (D60). The reference text doesn't change for it.
- Examples 1, 3 and 4 moved to 0.6 and gained their GOAL lines (D63). The 12 specs stay in
  their versions (11 in 0.2, task_12 in 0.3).
- After two Orchestrator dry runs, the wording says that one macro or one tool is no reason
  for a BUILD (rule 9), GOAL is the first key after the ASSUME lines (rule 24), a CALL's
  result is checked only when the callee has a PRE the caller doesn't (rule 23), an ELSE
  sits level with its IF, stale=<n> fills the whole row, and FILL_COUNT may name one cell.

## Changes in VCL 0.5 (21 Oct 2026)

Designed in `docs/vep-0.5-build.md` (CALL and BUILD specs, MVP plan item 3) and built in its
Phases 1 to 5. Every VCL 0.4 spec stays valid and gives the same results (E13). Details and
reasons: `DECISIONS.md` (E13, E14, D49 to D58).

- The version line is `VCL 0.5` (E13).
- A BUILD is provable: its TESTs call modMain.RunHeadless and run in the interpreter, `vclc
  build` writes one lint-checked module per BUILD (`dist/builds/<NAME>.bas`), and the mutation
  scorer covers every TASK of it (D52, D53). Hard rule 9 now sends a request one TASK can't do
  to a BUILD, and the new hard rule 23 covers BUILD and CALL.
- CALL runs a procedure of the same BUILD, with `into=` for a Function's result. The
  validator checks unique procedure names, argument types, no recursion, FLOW = the CALLs,
  MODIFIES in every TASK and on every `$argument` a callee changes, and the shape of
  modMain.Run (E14, D49, D50).
- FORM and TARGET xlam are refused until after March 2027, and the reference text no longer
  teaches them (D49).
- `ROW_OF(<range>)` gives the row of a FIND result, and `DEDUPE ... into=<var>` counts the
  rows it deleted (D55).
- A header the spec writes to row 1 needs no PRE line (rule 14, D56).
- An assertion names a sheet with spaces in single quotes, `'Open NCRs'!B1` (D57).
- Examples 1 and 3 moved to 0.5 by their first line only; the new Example 4, a BUILD, is
  proven: its 3 TESTs pass and catch 34 of 34 mutants (D58).
- After two Orchestrator dry runs, the wording says that DEDUPE keys are not trimmed (rule 15),
  a second count goes in a cell (rule 17), a blank cell belongs early in its column (rule 19),
  a sheet rebuilt on every run is an argument (rule 22), a TEST needs a fixture where a
  checked callee gives 0 (rule 23), `TODAY - 14` is a date, and KEYS keeps insertion order.
- The specs stay in their versions (11 in 0.2, task_12 in 0.3).

## Changes in VCL 0.4 (20 Oct 2026)

Designed in `docs/vep-0.4-rev3-rest.md` (the rest of revision 3, MVP plan item 2) and built in
its Phases 1 to 7. Every VCL 0.3 spec stays valid and gives the same results, once a DEDUPE
`cols=1,2` is written `cols=[1, 2]` (E12). Details and reasons: `DECISIONS.md` (E12, S20 to
S25, D36 to D46).

- The version line is `VCL 0.4` (E12).
- Every revision 3 op and function that compiled now also runs in the interpreter, so a TEST
  can prove it: arrays, INSERT_ROW, SELECT_CASE, LOG, MSG, RANGE, SHEET, FILE_NAME (S20), and
  FOR_EACH over SHEETS and CELLS (D37).
- DEDUPE, with key columns as a list, `cols=[1, 2]`; a row with a blank key stays (S21, D38).
- FIND and IS_NOTHING, by VCL's own matching (S22, D39).
- ADD_SHEET and COPY_SHEET with `name=` (S23), SHEET_EXISTS, Workbook arguments passed as the
  TEST's fixture file, and `MODIFIES $<book> sheets` (D40, D41).
- FILTER hides rows by SAME, without AutoFilter, and the VISIBLE_COUNT assertion (D42).
- SET_FORMULA on an Excel 2016 list of functions, and the FORMULA assertion (D43).
- LIST_FILES and ITEMS (S24); READ_TEXT and WRITE_TEXT with statuses (S25); text files in
  folder FIXTUREs and the FILE_TEXT assertion (D44, D45).
- Hard rules 10, 19, 20 and 21 grow to cover these, and the new rule 22 covers sheets and
  formulas. OPEN_BOOK, SAVE_AS and CLOSE_BOOK stay refused until March 2027 (D36).
- The specs stay in their versions (11 in 0.2, task_12 in 0.3); Examples 1 and 3 moved to 0.4
  by their first line only (D46).
- After a review with Orchestrator dry runs, the wording was corrected where it differed from
  the tools, with no change of meaning: a [Header] range includes the header cell, DEDUPE and
  dictionary keys are not trimmed, assertions have no NOT, TRUE or FALSE, and the VAR types
  the ops fill, the fill colours, ROWS_USED, FIND and formula references are spelled out (D47).
- A review of ForgeLib made three meanings the same in Excel and the interpreter on every PC:
  DEDUPE keys ignore case letter by letter, a READ_TEXT or WRITE_TEXT path outside printable
  ASCII is Bad name, and SET_FORMULA refuses a cell formatted as Text (D48).
- A second review pass (D51) made more rules say what the toolchain checks: hard rules 5 (a
  PRE_ measure), 7, 8, 9 (about 40 OP lines; BUILD and CALL are not used until they can be
  tested), 15, 19 and 22 (pin a formula's columns in PRE), and the CLEAN_TEXT, Paths,
  LIST_FILES, MODIFIES and FIXTURE text entries.

## Changes in VCL 0.3 (20 Oct 2026)

Designed in `docs/vep-0.3-file-ops.md` (the Job-Pack Router) and built in router Phases 1 to 4.
Every VCL 0.2 spec stays valid and gives the same results (E8). Details and reasons:
`DECISIONS.md` (E8 to E11, S18, S19, T4, F6, F7, D26 to D30, D32, D33).

- The version line is `VCL 0.3` (E8).
- Value functions SAFE_NAME, PATH_JOIN and FOLDER_EXISTS, and the path rules of the type
  checker: no path can climb out of its root (S18, S19, T4).
- MAKE_FOLDER and COPY_FILE, which write a status into a String VAR instead of stopping the
  run (E9, E11), and `MODIFIES $<root> files` (E10). Nothing moves, overwrites or deletes a
  file.
- Folder FIXTUREs, the FILE_EXISTS and FILE_COUNT assertions, and the UNCHANGED check for
  files (F6, F7), run on a mock file system by the interpreter; in Excel, ForgeLib's file
  helpers (D29) and a sandbox builder (D30). A TEST fails when Excel's longer sandbox root
  could change a Too long status (D30).
- Hard rule 21 (files); rule 20 names files; rule 19 asks for a blank cell in each column a
  SKIP_IF IS_EMPTY tests and a locked= file when a spec copies files (D22, D33).
- `specs/task_12.vcl` RouteJobPacks is the first 0.3 spec (D32); the 11 others stay 0.2.
  Example 1 moved to 0.3 (its first line only), and the prompt gained Example 3, which copies
  files (D33).

## Changes in VCL 0.2 (17 Oct 2026)

Designed in `docs/vep-0.2-core.md` and built in five PRs (A, B, C, D1, D2). Every VCL 0.1 spec
stays valid. Details and reasons: `DECISIONS.md` (E3 to E7, S5, S12 to S17, T3, D17 to D20).

- The version line is `VCL 0.2` (E3).
- Value functions SAME, CLEAN_TEXT, IS_ERROR, PARSE_DATE, IIF and MOD (S5, S12 to S16, T3).
- SKIP_IF and EXIT_LOOP_IF inside loops (E4), and WRITE_ROW (E5).
- SET_VALUE, WRITE_ROW and COPY_ROW store text as exactly that text (S17).
- MODIFIES, a key after PRE, and the automatic UNCHANGED check on every TEST (E6, E7, D20);
  hard rule 20.
- The 10 specs and Example 1 were moved to 0.2 by `compiler/vcl_migrate.py`, with proven
  rewrites only (D20).

## Changes in revision 5

Fixtures that can tell a right macro from a wrong one, from the mutation evidence in
`docs/vcl-mvp-plan.md`. Valid revision 4 specs stay valid and build the same data, because
a FIXTURE line without the new parts is generated exactly as before. Details: `DECISIONS.md`
(F1 to F5).

- `stale=<n>` on a FIXTURE line: leftover rows of an earlier run (F1).
- `+boundary(v1,...)`: exact values in the first data rows (F2).
- `+dupes(<n>)`: repeated values, for dictionary keys (F3).
- `reldates(lo, hi)`: dates relative to TODAY (F4).
- Modifiers go in the order +boundary, +blank, +dupes, each at most once (F5).
- Rule 19: fixtures able to catch a wrong macro. The validator warns when a rebuilt sheet
  has no stale rows, a spec with TODAY has no reldates, a spec with a dictionary never
  repeats a key, or a spec with `<`, `<=`, `>` or `>=` has no +boundary.

## Changes in revision 4

Clarifications from the M2 research (`docs/vcl-m2-findings.md`); valid revision 3 specs stay
valid, except task_06, which was rewritten (T2). Details and reasons: `DECISIONS.md`.

- Option names are reserved words (G2): only they make `name=value` options, and they can't
  be names.
- A quote inside text is written as two quotes (G6).
- Operator precedence matches VBA, and comparisons don't chain (G7).
- SEMANTICS now states S1 to S11: emptiness, TRIM, numbers, dates, canonical text, `=` with
  text, LEFT/RIGHT, COL, dictionary keys and LASTROW behave the same on every PC.
- Rule 15: guard with the check itself, never with a flag (T2).
- `EXIT_IF` leaves the procedure; a Function then returns 0, "" or FALSE.
- New section above: the exact fixture generation algorithm.

## Changes in revision 3

- Synthetic fixtures only: `fixture=target` is removed and every TEST names a FIXTURE file
  (new hard rule 18, also in the Orchestrator's FINAL CHECK). Example 1 now builds
  `orders_01.xlsx`.
- `COUNTIFS(...)` and `SUMIFS(...)` assertions with Excel 2016 criteria; they work with
  `PRE_` and with `[Header]` ranges.
- Fixtures: each column has its own fixed seed (file name + sheet + column) for the order of
  `values(...)`, the other random values and the `+blank(<n>)` cells; `values(...)` counts
  add up to rows.
- Fixture sheet names may be short forms of the real names, with no spaces; ASSUME lines
  describe the real workbook.
- FORMAT fill names are listed: none, black, white, red, green, blue, yellow, magenta, cyan.
- This file now shows all hard rules, 1 to 18.

## Changes in revision 2

- `COL(<ws>, "<header>")`: find columns by header name, so specs survive column moves.
- `ROW_RANGE(<ws>, <row>, <fromCol>, <toCol>)`: one row's cells, for highlighting.
- `COPY_ROW(<fromWs>, <fromRow>, <toWs>, <toRow>, cols=<n>)`: copy a row's values.
- `FILL_COUNT(<Sheet>!<range>, #RRGGBB)`: assertion that counts highlighted cells.
- `<Sheet>![Header]` and `<Sheet>![Header]<n>`: assertion ranges by header name.
- `runs=<n>` on TEST: run the procedure n times before checking, to prove re-runs are safe.
- SEMANTICS section: exact meaning of IS_EMPTY, IS_NUMBER, IS_DATE, COL, dictionary keys,
  PRE failure (Function returns -1) and AND / OR evaluation.
- Fixtures: `<rule>+blank(<n>)` for deliberate blanks; `rows=0` for a header-only sheet.
- Rules 10 and 14 to 17: no deleting rows for missing data, header-based columns checked by
  PRE, dirty-data guards, safe re-runs, and Functions that return a count.
