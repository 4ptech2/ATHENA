"""The ATHENA engine (item 5 Phase 1, docs/athena-app.md, D68 to D72): from a request in plain
English to a proven VBA module, without a window.

    python compiler/vclc.py ask "<request>" [--ai claude|fake] [--replies FILE] [--data DIR]
        [--answer TEXT]... [--arg NAME=VALUE]... [--today YYYY-MM-DD] [--mutation] [--check-ai]

An AI (athena_ai.py) writes the VCL. Everything after that is this repo's offline toolchain, called
in process (not through vclc, whose imports need tests/): the validator, the TESTs in the
reference interpreter, the compiler and the lint. A spec with errors or a failing TEST goes back
to the AI with the coded messages, as vclc prints them, for up to 2 more tries; a question goes to
the person, whose answer continues the conversation. A proven spec becomes one .bas module with a
starter macro (vcl_codegen.starter_sub), saved with Windows line endings.

Every run gets a folder in the data folder, never in the repo (D69):
  <data>/runs/<date>_<time>_<short name>/  request.txt, conversation.jsonl, attempt_N.vcl,
                                           report.txt, report.json and the .bas
--ai fake reads its replies from a JSON list of strings (--replies FILE), for tests and dry runs.
Once a recipe is proven the person may ask for the meaning check (D175): Claude reads the request and the
recipe and answers MATCH or MISMATCH with reasons. It is advice only and never changes the recipe.
Exit code 0 when the spec is proven and the module saved, 1 otherwise.
"""
import argparse
import datetime
import json
import os
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from resources import ROOT  # noqa: E402
from errcodes import code_of, coded, tag  # noqa: E402
from athena_ai import CLAUDE_COMMAND, CLAUDE_TIMEOUT, AiError, ClaudeAI, FakeAI  # noqa: E402
from validator import MODIFIES_RE, ai_texts, validate_text  # noqa: E402
from vba_lint import lint, public_helpers  # noqa: E402
from vcl_corpus import make_candidate  # noqa: E402
from vcl_codegen import (FORGELIB, CompileError, assemble, compile_build_procs, compile_text,  # noqa: E402
                         starter_args, starter_sub, task_signature)
from vcl_fmt import FormatError, format_text  # noqa: E402
from vcl_interp import VclError, run_tests  # noqa: E402
from vcl_mutate import mutate_report  # noqa: E402
from vcl_parse import parse  # noqa: E402
from vcl_pilot import check as pilot_check, pilot_module  # noqa: E402

PROMPT = ROOT / "vcl" / "orchestrator_prompt.txt"
MEANING_PROMPT = ROOT / "vcl" / "meaning_prompt.txt"   # the meaning check's own prompt (D175)
MAX_REASONS, MAX_REASON = 5, 300   # a verdict's reasons: how many, and how long each may be
MAX_TRIES = 3        # in each turn, the AI's first spec and 2 more tries (D68, D74)
MAX_QUESTIONS = 3    # then the person puts the details in the request instead
SPEC_NAME = "spec.vcl"   # the name the repair messages give the spec, as vclc prints a file
PRACTICE_MODULE = "modAthenaPractice"   # the practice run's module (D81)
PRACTICE_MACRO = "TryOnPracticeData"
PRACTICE_WORDS = {"entry": PRACTICE_MACRO, "done_words": "Practice run done", "stopped_words": "The practice run stopped",
                  "paste_to": "into ATHENA (Check a practice run)",
                  "head": ["' Made by ATHENA (D81). Import it with the macro's module into a NEW, empty workbook,",
                           "' run TryOnPracticeData, then paste column A of the sheet ForgePilot into ATHENA."]}
QUESTION = "# QUESTION:"
FENCE = re.compile(r"```[ \t]*([A-Za-z0-9_+-]*)[ \t]*")


def default_data_folder():
    if os.environ.get("ATHENA_DRIVE"):
        from athena_archive import work_folder
        return work_folder(os.environ["ATHENA_DRIVE"])
    return Path.home() / "Documents" / "ATHENA"


def data_folder(path):
    """The data folder, made if missing. Never inside the repo, which is public (D69)."""
    folder = Path(path).expanduser().resolve()
    if folder == ROOT or ROOT in folder.parents:
        raise ValueError(f"the data folder {folder} is inside the repo: ATHENA keeps its runs outside it (D69)")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def normalize(text):
    text = text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    return text + "\n" if text else ""


# ---------- reading a reply ----------

@dataclass
class Reply:
    kind: str            # "spec", "question" or "none"
    text: str = ""       # the spec, or the question
    outside: str = ""    # text outside the vcl block (rule 13 allows two sentences), kept for the log
    problem: str = ""    # why a "none" reply can't be used (coded)


def is_question(text):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return bool(lines) and lines[0].startswith(QUESTION)


def question_text(text):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    first = lines[0][len(QUESTION):].strip()
    return " ".join([first] + [ln.lstrip("#").strip() for ln in lines[1:]]).strip()


def read_reply(text):
    """The one vcl code block of an AI reply; otherwise the whole reply if it starts with VCL or
    # QUESTION: (rule 1 asks for the block, rule 13 allows two sentences before it)."""
    lines = normalize(text).split("\n")
    blocks, outside, i = [], [], 0
    while i < len(lines):
        m = FENCE.fullmatch(lines[i].strip())
        if not m or lines[i].strip() == "```":
            outside.append(lines[i])
            i += 1
            continue
        end = i + 1
        while end < len(lines) and lines[end].strip() != "```":
            end += 1
        if m.group(1).lower() == "vcl":
            blocks.append("\n".join(lines[i + 1:end]))
        else:
            outside += lines[i:end + 1]
        i = end + 1
    if len(blocks) > 1:
        return Reply("none", problem=coded(f"the reply has {len(blocks)} vcl code blocks: reply with exactly one "
                                           "(rule 1)", "K001"))
    if blocks:
        body, rest = normalize(blocks[0]), "\n".join(outside).strip()
        if not body:
            return Reply("none", outside=rest, problem=coded("the vcl code block is empty: put the whole spec in it, "
                                                              "or only # QUESTION: <one short question>", "K002"))
    else:
        body, rest = normalize(text), ""
        if not (body.startswith("VCL") or body.startswith(QUESTION)):
            return Reply("none", problem=coded("the reply has no vcl code block: reply with exactly one code block "
                                               "tagged vcl (rule 1)", "K003"))
    if is_question(body):
        return Reply("question", question_text(body), rest)
    return Reply("spec", body, rest)


# ---------- proving a spec ----------

@dataclass
class Finding:
    stage: str       # "check", "test", "build" or "lint"
    line: int        # the spec line (for "lint", the module line; 0 when there is none)
    severity: str    # "error" or "warning"
    message: str
    code: str = ""


@dataclass
class TestLine:
    line: int
    passed: bool
    result: object
    errors: int
    failed: list = field(default_factory=list)   # (message, code) of each failed assertion


@dataclass
class Proof:
    spec: str
    kind: str = ""                # "TASK" or "BUILD"
    name: str = ""                # the TASK's PROC or the BUILD's NAME
    findings: list = field(default_factory=list)
    tests: list = field(default_factory=list)
    procedures: list = field(default_factory=list)   # the compiled VBA procedures, without ForgeLib
    module: str = ""              # ForgeLib and the procedures, lint-clean, when the spec is proven
    canonical: object = None      # the spec as `vclc fmt` writes it (None if it can't)
    strength: object = None       # (caught, total) deliberate bugs, with mutation=True
    ai_texts: list = field(default_factory=list)   # [(line, text)] the AI wrote, for a person to check (D112)
    offline_only: bool = False    # proven without VBA: a DOCUMENT or a read= recipe, proven by ATHENA Offline (D118)
    seconds: dict = field(default_factory=dict)

    @property
    def errors(self):
        return [f for f in self.findings if f.severity == "error"]

    @property
    def warnings(self):
        return [f for f in self.findings if f.severity == "warning"]

    @property
    def failing(self):
        return [t for t in self.tests if not t.passed]

    @property
    def ok(self):
        return bool(self.kind and self.tests and (self.module or self.offline_only) and not self.errors
                    and not self.failing)

    def distance(self):
        """How far from proven: the stage that failed (check 3, test 2, build or lint 1), then how many
        problems. A spec whose only problem is a failing TEST is closer than one that doesn't check."""
        stages = {f.stage for f in self.errors}
        stage = 3 if "check" in stages else 2 if "test" in stages or self.failing else 1 if not self.module else 0
        return stage, len(self.errors) + len(self.failing)


def module_title(name):
    return f"ATHENA module: {name}"


OFFLINE_SAVE = ("This recipe runs in ATHENA Offline only, so there is no macro to save: use it on your files there "
                "(a Word file is filled, or a workbook is changed from another one).")


def offline_only_spec(spec):
    """True for a recipe only ATHENA Offline runs: a DOCUMENT (D115), or one whose TEST reads a second workbook
    (read=, D114). The compiler makes no VBA for it."""
    return spec["kind"] == "DOCUMENT" or any(k.get("read") for k in spec.get("keys", []))


def prove(text, today=None, mutation=False, step=None, offline=False):
    """Check, test, build and lint one spec, in that order, stopping at the first stage that fails.
    step(name) is told each stage as it starts: checking, testing, building, measuring.
    offline=True (ATHENA Offline, D118): a recipe only it runs (offline_only_spec) is proven by its checks and TESTs,
    with no VBA; ATHENA.exe (offline=False) refuses it at the build, as the compiler does."""
    step = step or (lambda name: None)
    proof = Proof(normalize(text))
    if is_question(proof.spec):
        message = coded("this is a question, not a spec: ATHENA shows it to the person", "K004")
        proof.findings.append(Finding("check", 1, "error", message, code_of(message)))
        return proof
    step("checking")
    clock = time.perf_counter()
    for p in validate_text(proof.spec):
        proof.findings.append(Finding("check", p.line, p.severity, p.message, p.code))
    proof.seconds["check"] = round(time.perf_counter() - clock, 3)
    if proof.errors:
        return proof
    spec, _ = parse(proof.spec)
    proof.kind = spec["kind"]
    proof.ai_texts = ai_texts(proof.spec)
    try:
        proof.canonical = format_text(proof.spec)
    except FormatError:
        proof.canonical = None
    step("testing")
    clock = time.perf_counter()
    try:
        results = run_tests(proof.spec, today)
    except VclError as exc:
        message = exc.args[0] if exc.args else str(exc)
        proof.findings.append(Finding("test", 0, "error", message, code_of(message)))
        return proof
    proof.tests = [TestLine(r.line, r.passed, r.result, r.errors, [(m, code_of(m)) for m in r.failed])
                   for r in results]
    proof.seconds["test"] = round(time.perf_counter() - clock, 3)
    if proof.failing or not proof.tests:
        return proof
    if offline and offline_only_spec(spec):   # D118: no VBA for it, so nothing to build
        proof.offline_only = True
        proof.name = next((str(k["tree"].children[0]) for k in spec["keys"] if k["key"] in ("NAME", "PROC")), "")
        return proof
    step("building")
    clock = time.perf_counter()
    try:
        if proof.kind == "BUILD":
            proof.name, proof.procedures = compile_build_procs(proof.spec, SPEC_NAME)
        else:
            proof.procedures = [compile_text(proof.spec, SPEC_NAME)]
            proof.name = next(str(k["tree"].children[0]) for k in spec["keys"] if k["key"] == "PROC")
    except CompileError as exc:
        proof.findings.append(Finding("build", 0, "error", str(exc)))
        return proof
    module = assemble(proof.procedures, module_title(proof.name))
    found = lint(module)
    proof.findings += [Finding("lint", line, "error", message) for line, message in found]
    proof.seconds["build"] = round(time.perf_counter() - clock, 3)
    if found:
        return proof
    proof.module = module
    if mutation:
        step("measuring")
        clock = time.perf_counter()
        caught, total, _ = mutate_report(proof.spec, snapshot=True, today=today)
        proof.strength = (caught, total)
        proof.seconds["mutation"] = round(time.perf_counter() - clock, 3)
    return proof


def feedback(proof):
    """The proof's problems as vclc prints them: the repair feedback the corpus helpers used."""
    out = [f"{SPEC_NAME}:{f.line}: {f.severity}: {f.message}{tag(f.message)}"
           for f in proof.findings if f.stage == "check"]
    for f in proof.findings:
        if f.stage == "test":
            out.append(f"FAIL test   {SPEC_NAME}: {f.message}{tag(f.message)}")
    if proof.failing:
        out.append(f"FAIL test   {SPEC_NAME}  ({len(proof.tests) - len(proof.failing)}/{len(proof.tests)} tests)")
        for t in proof.failing:
            out.append(f"       line {t.line}: RESULT={t.result} ERROR_COUNT={t.errors}")
            out += [f"         {message}{f' [{code}]' if code else ''}" for message, code in t.failed]
    out += [f"FAIL build  {SPEC_NAME}: {f.message}" for f in proof.findings if f.stage == "build"]
    lint_found = [f for f in proof.findings if f.stage == "lint"]
    if lint_found:
        out.append("FAIL lint   the compiled module")
        out += [f"       line {f.line}: {f.message}" for f in lint_found]
    return out


def repair_message(reply, proof):
    """What goes back to the AI after a try that is not proven."""
    if proof is None:
        return (f"Your reply could not be used: {reply.problem}{tag(reply.problem)}. Reply with the whole spec in "
                f"one vcl code block, or with only {QUESTION} <one short question> in it.")
    return ("The VBA Forge toolchain checked your spec and it did not pass. Its messages follow, as vclc prints "
            "them. Fix every problem and reply with the whole corrected spec in one vcl code block.\n\n"
            + "\n".join(feedback(proof)))


def fix_message(proof):
    """What goes to the AI with a spec the person edited and that is not proven (Ask Claude to fix, D74, D147)."""
    return ("I edited your spec by hand. Here it is with the toolchain's messages, as vclc prints them. Fix "
            "every problem, keep my changes where you can, and reply with the whole corrected spec in one vcl "
            "code block.\n\n```vcl\n" + proof.spec + "```\n\n" + "\n".join(feedback(proof)))


# ---------- the spec in plain words (the window's Review and Save steps, D74) ----------

def test_rows(proof):
    """[{line, passed, checks, why}]: each TEST, what it checks (its assert= part) and why it failed."""
    lines = proof.spec.splitlines()
    rows = []
    for t in proof.tests:
        text = lines[t.line - 1] if 0 < t.line <= len(lines) else ""
        checks = text.split("assert=", 1)[1].strip() if "assert=" in text else text
        rows.append({"line": t.line, "passed": t.passed, "checks": checks,
                     "why": [m for m, c in t.failed]})
    return rows


def change_words(value, hints=None):
    """One MODIFIES value in words; hints {argument: practice sheet name} add the name the TESTs used."""
    m = MODIFIES_RE.fullmatch(value.strip())
    if not m:
        return value.strip()
    hint = (hints or {}).get(m["arg"])
    sheet = f'the sheet called "{m["arg"]}" in the recipe' + (f" ({hint} in the practice tests)" if hint else "")
    if m["cols"]:
        cols = [c.strip().strip('"') for c in m["cols"].split(",") if c.strip()]
        names = cols[0] if len(cols) == 1 else ", ".join(cols[:-1]) + " and " + cols[-1]
        return f"the {names} column{'' if len(cols) == 1 else 's'} of {sheet}"
    if m["fills"]:
        return f"the fill colours of {sheet}"
    if m["files"]:
        return f'files in the folder called "{m["arg"]}" in the recipe: it only adds copies, never deletes or moves'
    if m["sheets"]:
        return f'the sheets of the workbook called "{m["arg"]}" in the recipe: it may add or copy sheets'
    return f"anything on {sheet}"


def owner_part(spec_text):
    """The part of a spec whose MODIFIES and TESTs speak for it: a BUILD's modMain.RunHeadless (D49)."""
    parts = spec_text.split("\n---\n")
    return next((part for part in parts if re.search(r"^PROC\s+RunHeadless\s*$", part, re.M)), parts[0])


def summary(proof):
    """What a spec does, assumes and changes, in words: {does, steps, assumes, changes, warnings}.
    For a BUILD, what changes is what its modMain.RunHeadless declares (D49)."""
    lines = proof.spec.splitlines()
    goals = [ln[4:].strip() for ln in lines if re.match(r"GOAL\s", ln)]
    assumes = [ln.split(":", 1)[1].strip() for ln in lines if ln.startswith("# ASSUME:")]
    hints = sheet_hints(proof.spec)
    changes = [change_words(ln.split(None, 1)[1], hints) for ln in owner_part(proof.spec).splitlines()
               if re.match(r"MODIFIES\s", ln) and len(ln.split(None, 1)) == 2]
    if proof.kind == "DOCUMENT":   # a DOCUMENT changes no workbook: it fills a copy of the person's Word template (D115)
        changes = ["nothing in any workbook: it fills a copy of your Word template and leaves the template as it is"]
    return {"does": goals[0] if goals else "", "steps": goals[1:] if proof.kind == "BUILD" else [],
            "assumes": assumes, "changes": changes, "fills": fills_of(proof.spec, proof.kind),
            "warnings": [f.message for f in proof.warnings]}


FILLS_SHOWN = 30


def fills_of(spec_text, kind):
    """What a recipe fills, for Review (D122): a DOCUMENT's fields and repeated parts of the Word template, or the cells a
    recipe writes by address (RANGE with a literal A1 reference in SET_VALUE, SET_FORMULA and FORMAT). [] when there is
    nothing to say; a long list is cut with a count, never silently."""
    if kind == "DOCUMENT":
        found = []
        for line in spec_text.splitlines():
            m = re.match(r"FIELD\s+(\w+)\s*=", line)
            if m:
                found.append(f"field {m.group(1)}")
            m = re.match(r"REPEAT\s+(row|column|section)\s+(?:table=(\d+)|(\w+))", line)
            if m:
                found.append(f"{m.group(1)}s of table {m.group(2)}" if m.group(2) else f"section {m.group(3)}")
        found = list(dict.fromkeys(found))
    else:
        found, seen = [], set()
        for line in spec_text.splitlines():
            if not re.match(r"OP\s+(?:.*\bTHEN\s+)?(SET_VALUE|SET_FORMULA|FORMAT)\(", line):
                continue
            for ref in re.findall(r'RANGE\([^"()]*,\s*"([A-Za-z]{1,3}[0-9]+(?::[A-Za-z]{1,3}[0-9]+)?)"\)', line):
                if ref.upper() not in seen:
                    seen.add(ref.upper())
                    found.append(ref.upper())
        found = [f"cells by address: {', '.join(found)}"] if found else []
    if len(found) > FILLS_SHOWN:
        found = found[:FILLS_SHOWN] + [f"and {len(found) - FILLS_SHOWN} more"]
    return found


def sheet_hints(spec_text):
    """{argument: the practice sheet name its first TEST passes}, for the Save step's placeholders. For a
    BUILD, the arguments of its modMain.RunHeadless, which its TESTs call."""
    build = re.match(r"VCL [0-9.]+\nBUILD\n", spec_text) is not None
    try:
        proc, kind, args, ret = task_signature(owner_part(spec_text) if build else spec_text)
    except CompileError:
        return {}
    proc = f"modMain.{proc}" if build else proc
    for ln in spec_text.splitlines():
        m = re.match(rf"TEST\s.*\bcall=\s*{re.escape(proc)}\(([^)]*)\)", ln)
        if m:
            given = [v.strip() for v in re.findall(r"'(?:[^']|'')*'|\"(?:[^\"]|\"\")*\"|[^,]+", m.group(1))]
            given = [v[1:-1].replace("''", "'") if v.startswith("'") else v for v in given]   # 'Enq Summary' (D138)
            return {name: value for (name, typ), value in zip(args, given) if typ == "Worksheet" and value}
    return {}


def plain_result(attempt):
    """One try in plain words, for the working panel."""
    proof = attempt.proof
    if proof is None:
        return "the reply had no recipe in it"
    if proof.ok:
        return f"it passed every check and {len(proof.tests)} of {len(proof.tests)} practice tests"
    if any(f.stage == "check" for f in proof.errors):
        count = sum(f.stage == "check" for f in proof.errors)
        return f"the recipe broke {count} rule{'' if count == 1 else 's'} of the checker"
    if proof.failing or any(f.stage == "test" for f in proof.errors):
        return f"{len(proof.tests) - len(proof.failing)} of {len(proof.tests)} practice tests passed"
    return "the macro could not be built"


# ---------- the module ----------

def module_name(name):
    """The VBA module's name: modAthena plus the spec's name, at most 31 characters as Excel allows."""
    return ("modAthena" + name)[:31]


def bas_text(name, module):
    """The .bas file: an Attribute VB_Name line for File > Import, and Windows line endings."""
    return (f'Attribute VB_Name = "{name}"\n' + module).replace("\r\n", "\n").replace("\n", "\r\n")


def import_steps(file_name, macro):
    return ["1. Make a copy of the workbook and open the copy in Excel 2016.",
            "2. Press Alt+F11 to open the VBA editor.",
            f"3. Click File > Import File..., choose {file_name} and click Open. A module named "
            f"{file_name[:-4]} appears under Modules.",
            "4. Close the VBA editor. Press Alt+F8, choose " + macro + " and click Run.",
            "5. To keep the macro, save the workbook as an Excel Macro-Enabled Workbook (.xlsm).",
            "One ATHENA module per workbook: each module carries its own ForgeLib, and two would clash. "
            "If Excel shows a yellow bar saying macros are disabled, click Enable Content."]


def practice_module(proof):
    """(text, why): the practice run of a proven TASK (D81): vcl_pilot's module, which builds the TESTs'
    practice data in a new, empty workbook, runs the macro as each TEST does, and writes what it found
    for ATHENA to check. (None, why not) for a BUILD, or if the module fails lint."""
    if proof.kind != "TASK":
        return None, "a set of macros (BUILD) has no practice run yet; try it on a copy of a workbook"
    try:
        text = pilot_module([(SPEC_NAME, proof.spec)], PRACTICE_WORDS)   # ValueError: why it can't be piloted
    except ValueError as exc:
        return None, str(exc)
    except Exception as exc:   # the practice run is an extra: whatever a spec looks like, Save must still work
        return None, f"the practice run could not be built ({type(exc).__name__}: {exc})"
    found = lint(text, public_helpers(FORGELIB.read_text(encoding="utf-8")))
    if found:
        return None, "the practice run failed lint: " + "; ".join(f"line {n}: {m}" for n, m in found[:3])
    return text, ""


PRACTICE_EMPTY = "Paste column A of the sheet ForgePilot first."
PRACTICE_NOT_WHOLE = ("That isn't a whole practice run. On the sheet ForgePilot click the A column header, press "
                      "Ctrl+C, and paste everything here again.")


def practice_verdict(problems, pasted, advice):
    """ATHENA's words for a practice run's check (D81), the same in ATHENA.exe and ATHENA Offline (D177):
    (agrees, words, the first 20 differences). advice ends the words when Excel did something different: where
    the person sends the differences."""
    tests = sum(1 for line in str(pasted).splitlines() if line.strip().startswith("TEST "))
    if not problems:
        return True, (f"Excel gave the same answers as ATHENA's practice tests: {tests} test{'' if tests == 1 else 's'}"
                      ", with the same results, cell values and colours. The macro is ready to try on a copy of "
                      "your workbook."), []
    if any(p.startswith(("no DATE line", "no END line")) for p in problems):
        return False, PRACTICE_NOT_WHOLE, problems[:20]
    return False, (f"Excel did something different from ATHENA's tests ({len(problems)} "
                   f"difference{'' if len(problems) == 1 else 's'}). Don't use this macro on real data yet: {advice}"), \
        problems[:20]


def practice_steps(module_file, practice_file):
    return ["Try it safely first, on practice data:",
            "1. In Excel 2016 click File > New > Blank workbook (a new, empty one: the practice run refuses any "
            "other).",
            f"2. Press Alt+F11. Click File > Import File..., choose {module_file}, click Open; do the same for "
            f"{practice_file}.",
            f"3. Close the VBA editor. Press Alt+F8, choose {PRACTICE_MACRO} and click Run. It builds the practice "
            "sheets ATHENA tested with, runs the macro the same way, and lists what it found on the sheet ForgePilot.",
            "4. On the sheet ForgePilot click the A column header, press Ctrl+C, and paste it into ATHENA: Check a "
            "practice run. ATHENA says whether Excel gave the same answers as its practice tests."]


# ---------- the meaning check (D175) ----------

@dataclass
class Verdict:
    kind: object         # "MATCH", "MISMATCH", or None when the answer was not a verdict
    reasons: list = field(default_factory=list)
    problem: str = ""    # why the answer was not a verdict


def read_verdict(text):
    """The AI's answer to the meaning check, read strictly: VERDICT: MATCH or VERDICT: MISMATCH, then REASONS:, then
    1 to 5 lines that each start with "- ", and nothing else. Anything else is no verdict, never a guess."""
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").strip().split("\n")]

    def no(why):
        return Verdict(None, [], f"the answer was not in the fixed format: {why}")

    first = re.fullmatch(r"VERDICT: (MATCH|MISMATCH)", lines[0])
    if not first:
        return no("it must start with VERDICT: MATCH or VERDICT: MISMATCH")
    if len(lines) < 2 or lines[1] != "REASONS:":
        return no("the second line must be REASONS:")
    reasons = []
    for line in lines[2:]:
        reason = re.fullmatch(r"- (\S.*)", line)
        if not reason:
            return no("every reason must be one line that starts with '- '")
        if len(reason[1]) > MAX_REASON:
            return no(f"a reason is longer than {MAX_REASON} characters")
        reasons.append(reason[1])
    if not 1 <= len(reasons) <= MAX_REASONS:
        return no(f"it must give 1 to {MAX_REASONS} reasons")
    return Verdict(first[1], reasons, "")


def meaning_message(asked, proof):
    """The one message the meaning check sends: its own prompt, what the person asked (the request, then their
    answers and changes), what the proven recipe changes, and the recipe. Never a file or a path (D69). A recipe the
    person edited by hand, or brought back from History, goes to the AI here for the first time."""
    changes = summary(proof)["changes"] or ["nothing in the workbook: it only reads"]
    out = [MEANING_PROMPT.read_text(encoding="utf-8").rstrip("\n"), "", "THE REQUEST", asked[0]]
    if asked[1:]:
        out += ["", "WHAT THE PERSON ADDED"] + [f"- {text}" for text in asked[1:]]
    out += ["", "WHAT THE RECIPE CHANGES"] + [f"- {change}" for change in changes] + ["", "THE RECIPE"]
    return "\n".join(out) + "\n" + proof.spec


def plain_words(message):
    """A corpus message with its file names in words: the person never sees task.txt or spec.vcl."""
    for old, new in (("task.txt must be", "the request must be"), ("plain printable ASCII", "plain characters, no "
                     "accents or symbols"), ("task.txt", "the request"), ("spec.vcl line", "recipe line"),
                     ("spec.vcl", "the recipe"), ("meta.json", "the details"), ("mutants", "planted mistakes")):
        message = message.replace(old, new)
    return message


def not_suggested(problems):
    """What the person reads when the corpus gates refuse a suggestion (ATHENA.exe's and ATHENA Offline's words):
    the first three problems, without the run's name, in plain words."""
    return "Not suggested: " + " ".join(plain_words(re.sub(r"^[^:]+: ", "", line)) for line in problems[:3])


# ---------- one run ----------

@dataclass
class Attempt:
    number: int
    source: str                   # "ai" or "person" (an edited spec, Re-check)
    reply: object = None          # the Reply, for an AI attempt
    proof: object = None          # the Proof, when there was a spec to prove


def read_report(folder):
    """A run folder's report.json as a dict, or None when it is missing or unreadable (History)."""
    try:
        report = json.loads((Path(folder) / "report.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return report if isinstance(report, dict) else None


def short_name(request):
    words = re.findall(r"[a-z0-9]+", request.lower())[:4]
    return "-".join(words)[:30].strip("-") or "request"


class Run:
    """One request, start to end: the conversation, every attempt, and the run folder.

    The conversation goes in turns (D74): the request, an answer to a question, a change the person
    asks for, an edited spec sent back to the AI, or an edited spec re-checked by hand. Each turn gets
    MAX_TRIES tries by the AI, and what the run shows is the best attempt of the latest turn.
    progress(kind, info) hears each step: asking (with the try), checking, testing, building,
    measuring, and tried (with the try's result in words). cancel() may be called from another thread.
    """

    def __init__(self, request, ai, data, today=None, mutation=False, now=None, progress=None, offline=False):
        self.request = request.strip()
        if not self.request:
            raise ValueError("the request is empty")
        self.ai, self.today, self.mutation = ai, today, mutation
        self.offline = offline   # ATHENA Offline's runs prove its own recipes without VBA (D118)
        self.progress = progress or (lambda kind, info: None)
        self.started = now or datetime.datetime.now()
        self.folder = self._new_folder(data_folder(data) / "runs")
        self.messages, self.attempts = [], []
        self.status, self.question, self.note = "new", "", ""
        self.questions = self.calls = self.turn_start = 0
        self.cancelled = False
        self.module_file, self.macro = None, ""
        self.practice_file, self.practice_note, self.practice_check = None, "", None   # D81
        self.meaning = None   # the latest meaning check: {attempt, verdict, reasons, problem} (D175)
        self._write("request.txt", self.request + "\n")

    def _new_folder(self, runs):
        base = f"{self.started:%Y-%m-%d_%H%M%S}_{short_name(self.request)}"
        for n in range(1, 100):
            folder = runs / (base if n == 1 else f"{base}_{n}")
            try:
                folder.mkdir(parents=True)
                return folder
            except FileExistsError:
                continue
        raise ValueError(f"too many runs named {base}")

    def _write(self, name, text):
        (self.folder / name).write_text(text, encoding="utf-8", newline="\n")

    @property
    def name(self):
        return self.folder.name

    def conversation(self):
        return [{"role": m["role"], "text": m["text"]} for m in self.messages]

    def _say(self, role, kind, text):
        message = {"role": role, "kind": kind, "text": text,
                   "time": datetime.datetime.now().isoformat(timespec="seconds")}
        self.messages.append(message)
        with open(self.folder / "conversation.jsonl", "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(message, ensure_ascii=False) + "\n")

    def _attempt(self, source, reply, proof):
        attempt = Attempt(len(self.attempts) + 1, source, reply, proof)
        self.attempts.append(attempt)
        if proof is not None:
            self._write(f"attempt_{attempt.number}.vcl", proof.spec)
        return attempt

    def _stop(self, status, note=""):
        self.status, self.note = status, note
        self.save_report()
        return self.status

    @property
    def ai_tries(self):
        return sum(a.source == "ai" for a in self.attempts)

    @property
    def turn_tries(self):
        return sum(a.source == "ai" for a in self.attempts[self.turn_start:])

    def _new_turn(self):
        self.turn_start = len(self.attempts)

    def cancel(self):
        """Stop the AI call in progress (from another thread); the run ends this turn as cancelled. It stays
        cancelled until ready() (the window calls it, on its own thread, before the next piece of work)."""
        self.cancelled = True
        getattr(self.ai, "cancel", lambda: None)()

    def ready(self):
        self.cancelled = False
        getattr(self.ai, "reset", lambda: None)()

    def start(self):
        if self.status != "new":
            raise ValueError("this run has already started")
        self._say("user", "request", self.request)
        self._new_turn()
        return self._converse()

    def answer(self, text):
        """The person's answer to the AI's question."""
        if self.status != "question":
            raise ValueError("the AI has asked no question")
        if not text.strip():
            raise ValueError("the answer is empty")
        self.question = ""
        self._say("user", "answer", text.strip())
        self._new_turn()
        return self._converse()

    def follow_up(self, text):
        """A change the person asks for once the run has a result (rule 13: the AI reissues the spec)."""
        if self.status not in ("proven", "not_proven"):
            raise ValueError("a change can be asked for only once there is a result")
        if not text.strip():
            raise ValueError("the change is empty")
        self._say("user", "change", text.strip())
        self._new_turn()
        return self._converse()

    def retry(self):
        """Ask the AI again after it gave no reply or was cancelled; the turn keeps its tries."""
        if self.status not in ("ai_error", "cancelled"):
            raise ValueError("only a run whose AI gave no reply, or was cancelled, is retried")
        return self._converse()

    def _converse(self):
        while self.turn_tries < MAX_TRIES:   # each pass adds an attempt or returns
            if self.cancelled:
                return self._stop("cancelled", "cancelled")
            self.progress("asking", {"try": self.turn_tries + 1, "of": MAX_TRIES})
            self.calls += 1
            try:
                text = self.ai.ask(self.conversation())
            except AiError as exc:
                if self.cancelled:
                    return self._stop("cancelled", "cancelled")
                return self._stop("ai_error", f"the AI gave no reply: {exc}")
            if self.cancelled:
                return self._stop("cancelled", "cancelled")
            self._say("assistant", "reply", text)
            reply = read_reply(text)
            if reply.kind == "question":
                self.questions += 1
                if self.questions > MAX_QUESTIONS:
                    return self._stop("not_proven", f"the AI asked more than {MAX_QUESTIONS} questions: put the "
                                                    "details in the request and start a new run")
                self.question = reply.text
                return self._stop("question")
            step = lambda name: self.progress(name, {})   # noqa: E731
            proof = prove(reply.text, self.today, self.mutation, step, self.offline) if reply.kind == "spec" else None
            attempt = self._attempt("ai", reply, proof)
            self.progress("tried", {"try": self.turn_tries, "result": plain_result(attempt),
                                    "proven": proof is not None and proof.ok})
            if proof is not None and proof.ok:
                return self._stop("proven")
            if self.turn_tries < MAX_TRIES:
                self._say("user", "repair", repair_message(reply, proof))
        best = self.best()
        return self._stop("not_proven", f"no spec passed after {MAX_TRIES} tries"
                          + (f": attempt {best.number} came closest; edit it and Re-check" if best else ""))

    def recheck(self, text):
        """The person's edited spec, proven like the AI's (no AI call): a turn of its own."""
        if not text.strip():
            raise ValueError("the spec is empty")
        self._new_turn()
        proof = prove(text, self.today, self.mutation, lambda name: self.progress(name, {}), self.offline)
        self._attempt("person", None, proof)
        self.question = ""   # an edited spec answers any question still open
        return self._stop("proven" if proof.ok else "not_proven", "" if proof.ok else "the edited spec is not proven")

    def fix(self, text):
        """The person's edited spec: proven first, and if it is not, sent to the AI with its problems."""
        if self.recheck(text) == "proven":
            return self.status
        self._say("user", "fix", fix_message(self.attempts[-1].proof))
        return self._converse()

    def send_problems(self):
        """The latest turn's closest attempt, not proven, goes to the AI with its problems (fix_message) as a new
        turn: what "Copy the problems for the AI" does for a recipe that came from a file (D89)."""
        best = self.best()
        if best is None or best.proof.ok:
            raise ValueError("there is no recipe with problems to send")
        self._say("user", "fix", fix_message(best.proof))
        self._new_turn()
        return self._converse()

    def best(self):
        """The latest turn's latest proven attempt, else the one closest to proven (Proof.distance; the later
        one on a tie)."""
        proved = [a for a in self.attempts[self.turn_start:] if a.proof is not None]
        if not proved:
            return None
        return min(reversed(proved), key=lambda a: (False, -a.number) if a.proof.ok else (True, a.proof.distance()))

    def proven(self):
        best = self.best()
        return best if best is not None and best.proof.ok else None

    def asked(self):
        """What the person asked, in their own words: the request, then their answers and changes. ATHENA's own
        repair and fix messages are left out."""
        return [self.request] + [m["text"] for m in self.messages
                                 if m["role"] == "user" and m["kind"] in ("answer", "change")]

    def check_meaning(self):
        """The optional meaning check (D175): ask the AI whether the proven recipe does what the person asked.
        Advice only: it changes no recipe, status or conversation, so a later turn never sends it back to the AI.
        Returns self.meaning, {attempt, verdict ("MATCH", "MISMATCH" or None), reasons, problem}."""
        attempt = self.proven()
        if attempt is None or self.status != "proven":
            raise ValueError("only a proven recipe has its meaning checked")
        ask = getattr(self.ai, "ask_meaning", None)
        if ask is None:
            raise ValueError(f"the {self.ai.name} AI has no meaning check")
        self.calls += 1   # an AI call like any other: the count the window shows includes it
        try:
            verdict = read_verdict(ask(meaning_message(self.asked(), attempt.proof)))
        except AiError as exc:
            verdict = Verdict(None, [], f"the AI gave no reply: {'cancelled' if self.cancelled else exc}")
        if self.cancelled:   # Cancel while the AI answered: its answer is not used
            verdict = Verdict(None, [], "the AI gave no reply: cancelled")
        self.meaning = {"attempt": attempt.number, "verdict": verdict.kind, "reasons": list(verdict.reasons),
                        "problem": verdict.problem}
        self.save_report()
        return self.meaning

    def shown_meaning(self):
        """The meaning check of the recipe shown now, or None: a verdict is about one attempt only."""
        attempt = self.proven()
        if self.meaning and attempt is not None and self.meaning["attempt"] == attempt.number:
            return self.meaning
        return None

    def starter_args(self):
        """The arguments the starter macro needs values for ([] for none, None when there is no starter)."""
        attempt = self.proven()
        if attempt is None:
            raise ValueError("no proven spec yet")
        if attempt.proof.offline_only:   # no macro at all (D118)
            return None
        return None if attempt.proof.kind == "BUILD" else starter_args(attempt.proof.spec)

    def save_module(self, values=None, starter=True, dest=None, practice=True):
        """Write the proven spec's .bas to the run folder, and to dest when given (the window's Save As);
        with a starter macro for a TASK unless starter=False, and with practice the practice run beside it
        (practice_module, D81). Returns the path written for the person (dest, or the run folder's copy).
        ValueError when a value is missing or wrong."""
        attempt = self.proven()
        if attempt is None:
            raise ValueError("no proven spec yet")
        if attempt.proof.offline_only:
            raise ValueError(OFFLINE_SAVE)
        proof, values = attempt.proof, dict(values or {})
        procedures, macro = list(proof.procedures), "Run"
        needs = self.starter_args()
        if needs is None and proof.kind == "TASK":
            macro = proof.name
        elif needs is not None:
            missing = [f"${n} ({t})" for n, t in needs if n not in values]
            if starter and missing:
                raise ValueError("the starter macro needs a value for " + ", ".join(missing))
            if starter:
                try:
                    procedures.append(starter_sub(proof.spec, values))
                except CompileError as exc:
                    raise ValueError(str(exc)) from None
                macro = "Run" + proof.name
            else:
                macro = ""
        module = assemble(procedures, module_title(proof.name))
        found = lint(module)
        if found:
            raise ValueError("the module failed lint: " + "; ".join(f"line {n}: {m}" for n, m in found[:5]))
        name = module_name(proof.name)
        path = self.folder / f"{name}.bas"
        path.write_bytes(bas_text(name, module).encode("ascii"))
        if dest is not None:
            Path(dest).parent.mkdir(parents=True, exist_ok=True)
            Path(dest).write_bytes(bas_text(name, module).encode("ascii"))
        self.module_file, self.macro = path.name, macro
        self.practice_file, self.practice_note, self.practice_check = None, "", None
        if practice:
            text, self.practice_note = practice_module(proof)
            if text is not None:
                body = bas_text(PRACTICE_MODULE, text).encode("ascii")
                (self.folder / f"{PRACTICE_MODULE}.bas").write_bytes(body)
                where = Path(dest) if dest is not None else path
                self.practice_file = where.with_name(f"{where.stem}_practice.bas")
                self.practice_file.write_bytes(body)
        self.save_report()
        return Path(dest) if dest is not None else path

    def check_practice(self, pasted):
        """Compare what Excel wrote in a practice run (column A of the sheet ForgePilot, pasted) with what the
        interpreter gives on Excel's date (vcl_pilot.check, D81). Returns the differences, [] when they agree;
        the paste and the verdict are kept in the run folder."""
        attempt = self.proven()
        if attempt is None or attempt.proof.kind != "TASK":
            raise ValueError("a practice run needs a proven single macro")
        lines = [line for line in str(pasted).replace("\r\n", "\n").replace("\r", "\n").split("\n")]
        try:
            problems = pilot_check(lines, [(SPEC_NAME, attempt.proof.spec)])
        except (ValueError, IndexError):   # a line it can't read (a DATE not as YYYY-MM-DD, a TEST without its number)
            raise ValueError(PRACTICE_NOT_WHOLE) from None   # D177: not column A of the sheet ForgePilot
        date = next((line.split(" ", 1)[1].strip() for line in lines if line.strip().startswith("DATE ")), "")
        self.practice_check = {"agrees": not problems, "date": date, "differences": len(problems),
                               "first": problems[:20]}
        self._write("practice_paste.txt", "\n".join(lines).rstrip("\n") + "\n")
        self._write("practice_check.txt", "\n".join(problems or ["PRACTICE OK: Excel and ATHENA agree"]) + "\n")
        self.save_report()
        return problems

    # ---------- suggest for the corpus (D78; ATHENA Offline's too, D183) ----------

    def candidate_request(self):
        """The request as the corpus keeps it: what the person typed, then their answers and changes, which
        the proven recipe depends on."""
        later = [m["text"] for m in self.messages if m["role"] == "user" and m["kind"] in ("answer", "change")]
        return "\n".join([self.request] + [f"Details: {text}" for text in later])

    def suggest(self):
        """Offer the proven recipe as a corpus candidate: the same gates as `vclc corpus-add`, written to
        <data folder>/corpus_candidates/<run>/, never to the repo's data/. Returns (folder, problems)."""
        attempt = self.proven()
        if attempt is None:
            raise ValueError("no proven recipe yet")
        source = f"{self.ai.name} via ATHENA" + (", edited by hand" if attempt.source == "person" else "")
        folder = self.folder.parent.parent / "corpus_candidates" / self.name
        return folder, make_candidate(folder, self.candidate_request(), attempt.proof.spec, source)

    # ---------- the report ----------

    STATUS_WORDS = {"new": "NOT STARTED", "question": "WAITING FOR AN ANSWER: the AI asked a question",
                    "proven": "PROVEN: the spec passed every check and every TEST",
                    "not_proven": "NOT PROVEN", "ai_error": "NO REPLY from the AI", "cancelled": "CANCELLED"}

    def report_lines(self):
        out = [f"ATHENA run {self.name}", f"Request: {self.request}", f"AI: {self.ai.name}",
               f"Status: {self.STATUS_WORDS[self.status]}" + (f" ({self.note})" if self.note else ""),
               f"Tries: {self.ai_tries} by the AI, {len(self.attempts) - self.ai_tries} by hand; "
               f"{self.questions} question{'' if self.questions == 1 else 's'}"]
        if self.status == "question":
            out.append(f"The AI asks: {self.question}")
        best = self.best()
        if best is not None and best.proof.ok:
            words = summary(best.proof)
            out += ["", f"What it does: {words['does']}"]
            out += ["What it assumes:"] + [f"  - {a}" for a in words["assumes"]] if words["assumes"] else []
            out += ["What it changes:"] + [f"  - {c}" for c in words["changes"]] if words["changes"] else []
        meaning = self.shown_meaning()
        if meaning is not None:
            out += ["", f"Meaning check (advice only, attempt {meaning['attempt']}): "
                    + (meaning["verdict"] or f"no verdict ({meaning['problem']})")]
            out += [f"  - {reason}" for reason in meaning["reasons"]]
        for a in self.attempts:
            out += [""] + self.attempt_lines(a, a is best)
        if self.module_file:
            out += ["", f"Module: {self.module_file}"]
            if self.macro:
                out += import_steps(self.module_file, self.macro)
            else:
                out.append("No starter macro: call the procedure from your own macro, or give the real sheet names.")
            if self.practice_file:
                out += ["", f"Practice run: {self.practice_file.name}"] + practice_steps(self.module_file,
                                                                                          self.practice_file.name)
            elif self.practice_note:
                out += ["", f"No practice run: {self.practice_note}"]
        if self.practice_check is not None:
            check = self.practice_check
            out += ["", f"Practice run in Excel ({check['date'] or 'no date'}): "
                    + ("Excel and ATHENA agree" if check["agrees"] else f"{check['differences']} difference(s)")]
            out += [f"  {line}" for line in check["first"]]
        return out

    def attempt_lines(self, attempt, best):
        head = f"Attempt {attempt.number} ({'AI' if attempt.source == 'ai' else 'edited by hand'})"
        proof = attempt.proof
        if proof is None:
            return [f"{head}: not a spec: {attempt.reply.problem}{tag(attempt.reply.problem)}"]
        out = [f"{head}: {'PROVEN' if proof.ok else 'NOT PROVEN'}{' (the one shown)' if best else ''}",
               f"  Checks: {len(proof.errors)} error(s), {len(proof.warnings)} warning(s)"]
        if proof.tests:
            out.append(f"  TESTs: {len(proof.tests) - len(proof.failing)} of {len(proof.tests)} passed")
        if proof.module:
            out.append(f"  VBA: {len(proof.module.splitlines())} lines, lint-clean")
        if proof.strength:
            out.append(f"  Test strength: {proof.strength[0]} of {proof.strength[1]} deliberate bugs caught")
        if proof.canonical is not None and proof.canonical != proof.spec:
            out.append("  Layout: `vclc fmt` would tidy it (shown, not forced)")
        out += ["  " + line for line in feedback(proof)]
        return out

    def report(self):
        def attempt_json(a):
            p = a.proof
            item = {"number": a.number, "source": a.source, "file": f"attempt_{a.number}.vcl" if p else None,
                    "reply": a.reply.kind if a.reply else None, "problem": a.reply.problem if a.reply else ""}
            if p is not None:
                item.update({"proven": p.ok, "kind": p.kind, "name": p.name, "seconds": p.seconds,
                             "canonical": p.canonical == p.spec if p.canonical is not None else None,
                             "strength": list(p.strength) if p.strength else None,
                             "findings": [vars(f) for f in p.findings],
                             "tests": [{"line": t.line, "passed": t.passed, "result": t.result, "errors": t.errors,
                                        "failed": [{"message": m, "code": c} for m, c in t.failed]} for t in p.tests]})
            return item
        best = self.best()
        return {"run": self.name, "request": self.request, "ai": self.ai.name, "status": self.status,
                "note": self.note, "question": self.question, "questions": self.questions,
                "today": self.today.isoformat() if self.today else None,
                "best": best.number if best else None, "module": self.module_file,
                "practice": self.practice_file.name if self.practice_file else None,
                "practice_check": self.practice_check, "meaning": self.meaning,
                "attempts": [attempt_json(a) for a in self.attempts]}

    def save_report(self):
        self._write("report.txt", "\n".join(self.report_lines()) + "\n")
        self._write("report.json", json.dumps(self.report(), indent=1, default=str) + "\n")


# ---------- settings and the AI ----------

SETTINGS = {"ai": "claude", "claude_command": CLAUDE_COMMAND, "claude_timeout": CLAUDE_TIMEOUT,
            # the window (D74): the recipe and test strength are off by default; the first-run checklist's
            # two ticks; where Save suggests putting the module ("" is <data folder>/macros)
            "show_recipe": False, "measure_strength": False, "data_controls_confirmed": False,
            "practice_confirmed": False, "macro_folder": ""}
FLAGS = ("show_recipe", "measure_strength", "data_controls_confirmed", "practice_confirmed")


def check_settings(settings, where="settings"):
    if settings["ai"] not in ("claude", "fake"):
        raise ValueError(f"the ai setting must be claude or fake, got {settings['ai']!r}")
    if not (isinstance(settings["claude_command"], list) and settings["claude_command"]
            and all(isinstance(a, str) for a in settings["claude_command"])):
        raise ValueError("claude_command must be a list of strings, starting with the program")
    if isinstance(settings["claude_timeout"], bool) or not isinstance(settings["claude_timeout"], int) \
            or not 10 <= settings["claude_timeout"] <= 3600:
        raise ValueError("claude_timeout must be a whole number of seconds from 10 to 3600")
    bad = [k for k in FLAGS if not isinstance(settings[k], bool)]
    if bad:
        raise ValueError(f"{where}: {', '.join(bad)} must be true or false")
    if not isinstance(settings["macro_folder"], str):
        raise ValueError("macro_folder must be a folder name, or empty")


def load_settings(data):
    """settings.json in the data folder over the defaults; a key it doesn't know is an error."""
    settings = {k: (list(v) if isinstance(v, list) else v) for k, v in SETTINGS.items()}
    path = Path(data) / "settings.json"
    if path.exists():
        loaded = from_codex(json.loads(path.read_text(encoding="utf-8")))
        unknown = sorted(set(loaded) - set(SETTINGS))
        if unknown:
            raise ValueError(f"{path}: unknown settings {', '.join(unknown)}")
        settings.update(loaded)
    check_settings(settings, str(path))
    return settings


def from_codex(loaded):
    """Settings saved while ATHENA used Codex move to Claude Code (D147): the time limit is kept, the old command
    line is dropped, and the privacy tick is asked again, because it was about ChatGPT's setting."""
    old_keys = {"codex_command", "codex_timeout"}
    if not isinstance(loaded, dict) or not (old_keys & set(loaded) or loaded.get("ai") == "codex"):
        return loaded
    moved = {k: v for k, v in loaded.items() if k not in old_keys}
    if "codex_timeout" in loaded and "claude_timeout" not in moved:
        moved["claude_timeout"] = loaded["codex_timeout"]
    if moved.get("ai") == "codex":
        moved["ai"] = "claude"
    moved["data_controls_confirmed"] = False
    return moved


def save_settings(data, settings):
    """Write settings.json in the data folder: the known keys only, checked first."""
    check_settings(settings)
    known = {k: settings[k] for k in SETTINGS}
    (Path(data) / "settings.json").write_text(json.dumps(known, indent=1, sort_keys=True) + "\n",
                                              encoding="utf-8", newline="\n")


def make_ai(settings, data, replies=None):
    if settings["ai"] == "fake":
        if replies is None:
            raise ValueError("the fake AI needs its replies (--replies FILE)")
        return FakeAI(replies)
    return ClaudeAI(Path(data) / "claude", PROMPT.read_text(encoding="utf-8"), settings["claude_command"],
                    settings["claude_timeout"])


# ---------- vclc ask ----------

def say(text=""):
    """Print without failing on a character the console can't show (Windows, D72)."""
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    print(str(text).encode(encoding, "replace").decode(encoding))


def ask_person(prompt):
    if not sys.stdin.isatty():
        return None
    try:
        return input(prompt).strip() or None
    except EOFError:
        return None


def parse_args(argv):
    ap = argparse.ArgumentParser(prog="vclc ask", description="A request in plain English to a proven VBA module.")
    ap.add_argument("request", nargs="?", default="")
    ap.add_argument("--ai", choices=("claude", "fake"))
    ap.add_argument("--replies", help="the fake AI's replies: a JSON list of strings")
    ap.add_argument("--data", help="the data folder (default: Documents/ATHENA)")
    ap.add_argument("--answer", action="append", default=[], help="an answer to the AI's next question")
    ap.add_argument("--arg", action="append", default=[], metavar="NAME=VALUE",
                    help="the real sheet name (or value) behind an argument, for the starter macro")
    ap.add_argument("--today", type=datetime.date.fromisoformat, help="pins TODAY for the TESTs")
    ap.add_argument("--mutation", action="store_true", help="also measure test strength (slower)")
    ap.add_argument("--check-ai", action="store_true", help="check the AI's command line and stop")
    return ap.parse_args(argv)


def main(argv):
    try:
        args = parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 1
    try:
        data = data_folder(args.data or default_data_folder())
        settings = load_settings(data)
        if args.ai:
            settings["ai"] = args.ai
        replies = json.loads(Path(args.replies).read_text(encoding="utf-8")) if args.replies else None
        ai = make_ai(settings, data, replies)
    except (OSError, ValueError) as exc:
        say(f"vclc ask: {exc}")
        return 1
    if args.check_ai:
        problems = ai.check() if hasattr(ai, "check") else []
        for problem in problems:
            say(problem)
        say(f"the {ai.name} command line looks right" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0
    values = {}
    for item in args.arg:
        name, sep, value = item.partition("=")
        if not sep:
            say(f"vclc ask: --arg needs NAME=VALUE, got {item!r}")
            return 1
        values[name.strip().lstrip("$")] = value
    try:
        run = Run(args.request, ai, data, args.today, args.mutation)
    except ValueError as exc:
        say(f"vclc ask: {exc}")
        return 1
    say(f"Asking {ai.name} for the VCL spec ...")
    run.start()
    answers = list(args.answer)
    for _ in range(MAX_QUESTIONS):   # each answer is one more turn; the run stops asking after MAX_QUESTIONS
        if run.status != "question":
            break
        say(f"The AI asks: {run.question}")
        answer = answers.pop(0) if answers else ask_person("Your answer: ")
        if answer is None:
            say('No answer given: run it again with --answer "..."')
            break
        run.answer(answer)
    if run.status == "proven":
        needs = run.starter_args() or []
        for name, typ in needs:
            if name not in values:
                hint = "the real sheet name" if typ == "Worksheet" else f"the value ({typ})"
                typed = ask_person(f"{hint} for ${name}: ")
                if typed is not None:
                    values[name] = typed
        missing = [n for n, _ in needs if n not in values]
        try:
            run.save_module(values, starter=not missing)
        except ValueError as exc:
            run.note = f"the module was not saved: {exc}"
            run.save_report()
    for line in run.report_lines():
        say(line)
    say(f"\nRun folder: {run.folder}")
    return 0 if run.status == "proven" and run.module_file else 1
