"""vclc: the VBA Forge toolchain.

  python compiler/vclc.py drive init|check|report ROOT   manage local KRONOS storage (D170)
  python compiler/vclc.py check  FILES...            the validator: spec.md rules, grammar, type check
  python compiler/vclc.py test   FILES...            run every TEST in the reference interpreter
  python compiler/vclc.py build  FILES... [-o DIR]   compile, assemble, lint, write expected results
  python compiler/vclc.py mutate FILES... [--snapshot]   mutation score of each spec's tests
  python compiler/vclc.py all    FILES... [-o DIR]   check + test + build, stop at the first failure
  python compiler/vclc.py pilot-check RESULTS FILES...  compare an Excel pilot run with the interpreter
  python compiler/vclc.py fmt [--check | --write] FILES...  the canonical text of each spec (vcl_fmt.py)
  python compiler/vclc.py corpus [--mutation] [--report]    check every request and spec pair in data/ (vcl_corpus.py)
  python compiler/vclc.py corpus-add --id ID --request FILE --spec FILE --registers a,b --family F   prove and store a pair
  python compiler/vclc.py export [-o FILE]                  the pairs as JSON Lines, with their VBA compiled fresh
  python compiler/vclc.py bench --prompts DIR | bench CANDIDATES [--today D] [--json FILE]   the benchmark on the
                                                   held-out items: V valid, T tested, M strong, H right (vcl_bench.py, D135)
  python compiler/vclc.py datagen [-o DIR] [--today D] [--only ids]  repairs and contrast examples made from the pairs
                                                   (vcl_datagen.py, D103)
  python compiler/vclc.py ask "<request>" [--ai claude|fake] ...  KGC KRONOS: a request to a proven module (kronos_engine.py)
  python compiler/vclc.py memory [--drive ROOT]   save proven triples and the recipe index
  python compiler/vclc.py sim FILES... [--today D] [--drive ROOT]   run each spec's compiled VBA in the VBA simulator on every TEST and
                                                   compare it with the interpreter (vba_check.py, D99)

sim and memory use --drive ROOT, then KRONOS_DRIVE, otherwise build/.
Options: -o DIR (default dist) and --today YYYY-MM-DD, which pins TODAY for test, build and
mutate runs (default: the real date).

build writes into DIR:
  forge_module.bas      one paste-ready module: the ForgeLib runtime plus one procedure per TASK spec
  builds/<NAME>.bas     one paste-ready module per VCL 0.5 BUILD: ForgeLib plus all its procedures (D49)
  forge_selftest.bas    the ForgeLib self-test: every conformance case, run through ForgeLib in
                        Excel (vcl_selftest.py)
  forge_pilot.bas       the Excel pilot of the specs in vcl_pilot.PILOT_SPECS: runs their TESTs
                        and writes lines to paste back for pilot-check (vcl_pilot.py)
  forge_fixtures.bas    the fixture builders: ForgeFixture_<file>(wb) rebuilds each synthetic
                        test workbook with exactly the data the interpreter tested on, and
                        ForgeSandbox_<file>() builds its VCL 0.3 folders in a new %TEMP% sandbox
  procedures/*.bas      each procedure on its own
  expected/*.json       for every TEST: RESULT, ERROR_COUNT and the final workbook state (values,
                        fills, and the number formats set by FORMAT), and for VCL 0.3 folder
                        FIXTUREs the final mock file system

Exit code 0 when everything passes, 1 otherwise. Nothing here needs Excel.
"""
import datetime
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
# Storage also runs on a clean Python installation without the compiler dependencies.
if __name__ == "__main__" and sys.argv[1:2] == ["drive"]:
    import kronos_drive
    sys.exit(kronos_drive.main(sys.argv[2:]))

from errcodes import tag  # noqa: E402
from vba_lint import lint, public_helpers  # noqa: E402
from vcl_codegen import FORGELIB, CompileError, assemble, compile_build, compile_text, module_title  # noqa: E402
from vcl_fixtures import fixtures_module  # noqa: E402
from vcl_interp import VclError, run_tests  # noqa: E402
from vcl_mutate import mutate_report  # noqa: E402
from vcl_pilot import PILOT_SPECS, check as pilot_check, pilot_module  # noqa: E402
from vcl_selftest import selftest_module  # noqa: E402
from vcl_parse import parse  # noqa: E402
from validator import ai_texts, expand, validate_file  # noqa: E402


def cmd_check(files):
    bad = 0
    for p in files:
        problems = validate_file(p)
        errors = [x for x in problems if x.severity == "error"]
        bad += bool(errors)
        print(f"{'OK  ' if not errors else 'FAIL'} check  {p}")
        for x in problems:
            print(f"       line {x.line}: {x.severity}: {x.message}{tag(x.message)}")
        if errors:
            continue
        for line, text in ai_texts(Path(p).read_text(encoding="utf-8")):   # D112: notes, not problems
            print(f"       line {line}: note: written by the AI, not proven: check it: {text}")
    return bad == 0


def cmd_test(files, today):
    bad = 0
    for p in files:
        try:
            res = run_tests(Path(p).read_text(encoding="utf-8"), today)
        except VclError as e:
            print(f"FAIL test   {p}: {e}{tag(e.args[0] if e.args else '')}")
            bad += 1
            continue
        failed = [r for r in res if not r.passed]
        bad += bool(failed)
        print(f"{'OK  ' if not failed else 'FAIL'} test   {p}  ({len(res) - len(failed)}/{len(res)} tests)")
        for r in failed:
            print(f"       line {r.line}: RESULT={r.result} ERROR_COUNT={r.errors}")
            for problem in r.failed:   # a failed assertion with what it measured, or an UNCHANGED difference
                print(f"         {problem}{tag(problem)}")
    return bad == 0


def lint_report(path, module, helpers=()):
    found = lint(module, helpers)
    path.write_text(module, encoding="utf-8")
    print(f"{'OK  ' if not found else 'FAIL'} lint   {path}  ({len(module.splitlines())} lines)")
    for line, msg in found:
        print(f"       line {line}: {msg}")
    return not found


def cmd_build(files, out_dir, today):
    out = Path(out_dir)
    (out / "procedures").mkdir(parents=True, exist_ok=True)
    (out / "expected").mkdir(parents=True, exist_ok=True)
    procs, fixture_sets, ok, built = [], [], True, 0
    run_day = today or datetime.date.today()
    for p in files:
        path = Path(p)
        text = path.read_text(encoding="utf-8")
        spec, _ = parse(text)
        try:
            if spec and spec.get("kind") == "BUILD":   # D49: one module per BUILD, ForgeLib and every procedure
                name, module = compile_build(text, path.name)
            else:
                vba = compile_text(text, path.name)
        except CompileError as e:
            print(f"FAIL build  {p}: {e}")
            ok = False
            continue
        if spec.get("kind") == "BUILD":
            (out / "builds").mkdir(parents=True, exist_ok=True)
            ok = lint_report(out / "builds" / f"{name}.bas", module) and ok
        else:
            procs.append(vba)
            (out / "procedures" / (path.stem + ".bas")).write_text(vba, encoding="utf-8")
        built += 1
        fixture_sets.append((path.name, [k["tree"] for k in spec["keys"] if k["key"] == "FIXTURE"]))
        expected = {"spec": path.name, "today": run_day.isoformat(),
                    "tests": [{"test_line": r.line, "passed": r.passed, "result": r.result,
                               "error_count": r.errors,
                               "final_state": {sheet: {"cells": [[rc[0], rc[1], v] for rc, v in cells],
                                                       "fills": [[rc[0], rc[1], f] for rc, f in fills],
                                                       "number_formats": [[rc[0], rc[1], f] for rc, f in formats],
                                                       **({"hidden_rows": r.hidden[sheet]} if sheet in r.hidden else {})}
                                               for sheet, (cells, fills, formats) in r.state.items()},
                               **({"final_files": [list(f) for f in r.files]} if r.files else {}),
                               **({"final_texts": [list(f) for f in r.texts]} if r.texts else {})}
                              for r in run_tests(text, run_day)]}
        (out / "expected" / (path.stem + ".json")).write_text(json.dumps(expected, indent=1, default=str),
                                                               encoding="utf-8")
        print(f"OK   build  {p}")
    if not built:
        return False
    if procs:
        ok = lint_report(out / "forge_module.bas", assemble(procs, module_title(len(procs)))) and ok
    forgelib_helpers = public_helpers(FORGELIB.read_text(encoding="utf-8"))
    ok = lint_report(out / "forge_selftest.bas", selftest_module(), forgelib_helpers) and ok
    piloted = [(Path(p).name, Path(p).read_text(encoding="utf-8")) for p in files if Path(p).name in PILOT_SPECS]
    if piloted:
        ok = lint_report(out / "forge_pilot.bas", pilot_module(piloted), forgelib_helpers) and ok
    try:
        fixtures = fixtures_module(fixture_sets)
    except ValueError as e:
        print(f"FAIL build  fixtures: {e}")
        return False
    return lint_report(out / "forge_fixtures.bas", fixtures) and ok


def cmd_mutate(files, snapshot, today):
    tk = tt = 0
    for p in files:
        k, t, surv = mutate_report(Path(p).read_text(encoding="utf-8"), snapshot=snapshot, today=today)
        tk, tt = tk + k, tt + t
        print(f"{100 * k / t if t else 100:5.1f}%  mutate {p}  ({k}/{t})")
        for line, what in surv[:4]:
            print(f"        survives: line {line}: {what}")
        if len(surv) > 4:
            print(f"        ... and {len(surv) - 4} more")
    if tt:
        print(f"Overall mutation score: {100 * tk / tt:.1f}%")
    return True


def main(argv):
    if argv[1:2] == ["memory"]:
        import kronos_snapshots
        return kronos_snapshots.memory(argv[2:])
    if argv[1:2] == ["drive"]:
        import kronos_drive
        return kronos_drive.main(argv[2:])
    if len(argv) < 2 or argv[1] not in ("check", "test", "build", "mutate", "all", "pilot-check", "fmt", "corpus",
                                        "corpus-add", "export", "ask", "sim", "datagen", "bench"):
        print(__doc__)
        return 1
    cmd = argv[1]
    if cmd == "ask":
        import kronos_engine
        return kronos_engine.main(argv[2:])
    if cmd in ("corpus", "corpus-add", "export"):
        import vcl_corpus
        return vcl_corpus.main(argv[1:])
    if cmd == "bench":   # Stage A Phase 8: the benchmark, the only scoreboard (D135)
        import vcl_bench
        return vcl_bench.main(argv[2:])
    if cmd == "datagen":   # Stage A Phase 7: the data generator (D103)
        import vcl_datagen
        return vcl_datagen.main(argv[2:])
    if cmd == "sim":   # D90 Phase 1: the compiled VBA in the VBA simulator against the interpreter (D99, D100)
        import vba_check
        return vba_check.main(argv[2:])
    if cmd == "fmt":
        import vcl_fmt
        return vcl_fmt.main(argv[2:])
    if cmd == "pilot-check":
        if len(argv) < 4:
            print("pilot-check needs the pasted results file and the piloted spec files")
            return 1
        pasted = Path(argv[2]).read_text(encoding="utf-8").splitlines()
        problems = pilot_check(pasted, [(Path(p).name, Path(p).read_text(encoding="utf-8")) for p in argv[3:]])
        for problem in problems:
            print(problem)
        print("PILOT OK: Excel and the interpreter agree" if not problems else f"PILOT: {len(problems)} differences")
        return 0 if not problems else 1
    out_dir = "dist"
    today = None
    files = []
    args = argv[2:]
    i = 0
    while i < len(args):
        if args[i] in ("-o", "--today"):
            if i + 1 >= len(args):
                print(f"{args[i]} needs a value")
                return 1
            if args[i] == "-o":
                out_dir = args[i + 1]
            else:
                try:
                    today = datetime.date.fromisoformat(args[i + 1])
                except ValueError:
                    print(f"--today needs a date like 2026-10-16, got {args[i + 1]!r}")
                    return 1
            i += 2
            continue
        if not args[i].startswith("--"):
            files.append(args[i])
        i += 1
    files = expand(files)   # Windows cmd and PowerShell leave specs\*.vcl to us, as the validator does (D83)
    if not files:
        print("no spec files given")
        return 1
    if cmd == "check":
        return 0 if cmd_check(files) else 1
    if cmd == "test":
        return 0 if cmd_test(files, today) else 1
    if cmd == "build":
        return 0 if cmd_build(files, out_dir, today) else 1
    if cmd == "mutate":
        return 0 if cmd_mutate(files, "--snapshot" in args, today) else 1
    ok = cmd_check(files) and cmd_test(files, today) and cmd_build(files, out_dir, today)
    print("\nALL STAGES PASSED" if ok else "\nSTOPPED: see the FAIL lines above")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
