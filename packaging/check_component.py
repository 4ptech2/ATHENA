"""Check a built athena\\ on this PC (KB-1, D180): ATHENA runs from its own copy, with this PC's Python and Tesseract
hidden. Counts only.

    python packaging/check_component.py --component DIR\\athena [--port N]

The component is copied into a new temp folder, with the repo's reader tests (and the one contract file a test reads)
put beside its app, so their ROOT is the copy's app. Then, with only System32 on PATH, an empty LOCALAPPDATA, no
TESSERACT_EXE or TESSDATA_PREFIX, PYTHONPATH and PYTHONHOME pointing at this PC's own Python (to show they are ignored),
and the temp folder as the current folder, the copy's own python.exe (-I -B):
  1. shows that it, its import path, its Tesseract and lark, openpyxl and pypdfium2 all come from the copy;
  2. runs the reader tests: none may fail, and none may skip for want of Tesseract, PDFs or Excel;
  3. starts reader/cv_service.py on a free port and asks /health: the manifest's API, Tesseract, Excel and Word;
  4. proves the repo's specs with the macro maker's engine (athena_engine.prove: lark, the interpreter, the
     compiler and ForgeLib; the road KB-3 takes);
and the copy must still match its manifest afterwards (nothing written into it). Every invented file the tests make is
in the temp folder, which is removed at the end. Exit 0 when every step passes, 1 otherwise.
"""
import argparse
import hashlib
import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ("test_cv_reader.py", "test_doc_score.py", "test_doc_photos.py", "test_athena_component.py")
BESIDE = ("docs/athena-component.md",)   # read by test_athena_component.py
NEEDED_SKIP_WORDS = ("tesseract", "ocr", "pdf", "pypdfium2", "openpyxl", "lark")   # such a skip means a part is missing

PROVE = r"""
import json, sys
import athena_engine
from pathlib import Path
proofs = [athena_engine.prove(Path(name).read_text(encoding="utf-8"), offline=True) for name in sys.argv[1:]]
print(json.dumps({"specs": len(proofs), "proven": sum(p.ok for p in proofs)}))
"""

PROBE = r"""
import json, sys
import cv_text, lark, openpyxl, pypdfium2
exe = cv_text.find_tesseract()
print(json.dumps({"executable": sys.executable, "path": sys.path, "tesseract": exe,
                  "languages": sorted(cv_text.tesseract_languages(exe)) if exe else [],
                  "modules": [m.__file__ for m in (cv_text, lark, openpyxl, pypdfium2)]}))
"""

RUNNER = r"""
import json, sys, unittest
suite = unittest.defaultTestLoader.discover(sys.argv[1])   # as the repo runs them: python -m unittest discover tests
result = unittest.TextTestRunner(stream=open(sys.argv[2], "w", encoding="utf-8"), verbosity=1).run(suite)
print(json.dumps({"run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
                  "skipped": [why for _, why in result.skipped],
                  "problems": [test.id() for test, _ in result.failures + result.errors]}))
"""


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def matches(athena, manifest):
    """(files that differ from the manifest or are missing, files the manifest does not list)."""
    listed = {e["path"]: e["sha256"] for e in manifest["entries"]}
    have = {p.relative_to(athena).as_posix() for p in athena.rglob("*") if p.is_file()} - {"MANIFEST.json"}
    wrong = sorted(p for p, digest in listed.items() if p not in have or sha256(athena / p) != digest)
    return wrong, sorted(have - set(listed))


def hidden_env(temp):
    """A Windows environment with nothing of this PC's Tesseract in it, and this PC's Python only where the copy must
    ignore it."""
    system = os.environ.get("SystemRoot", r"C:\Windows")
    empty, scratch = temp / "empty-localappdata", temp / "tmp"
    empty.mkdir()
    scratch.mkdir()
    return {"SystemRoot": system, "SYSTEMDRIVE": os.environ.get("SYSTEMDRIVE", "C:"),
            "PATH": str(Path(system) / "System32"), "LOCALAPPDATA": str(empty), "TEMP": str(scratch),
            "TMP": str(scratch), "USERPROFILE": str(temp), "HOMEDRIVE": os.environ.get("SYSTEMDRIVE", "C:"),
            "PYTHONHOME": sys.base_prefix, "PYTHONPATH": str(Path(sys.base_prefix) / "Lib" / "site-packages")}


def under(path, folder):
    path, folder = Path(path).resolve(), Path(folder).resolve()
    return path == folder or folder in path.parents


def tail(done, lines=6):
    """The last lines a step printed when it failed: the tools' own messages about invented files."""
    text = (done.stderr or b"").decode("utf-8", "replace").strip() or (done.stdout or b"").decode("utf-8", "replace")
    return ["  | " + line for line in text.strip().splitlines()[-lines:]]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def health(port, wait=30):
    """The service's /health answer, or None if it never answered."""
    until = time.monotonic() + wait
    while time.monotonic() < until:
        try:
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            connection.request("GET", "/health")
            answer = connection.getresponse()
            return json.loads(answer.read()) if answer.status == 200 else None
        except OSError:
            time.sleep(0.5)
    return None


def check(component, port=None, say=print):
    """Run every step; True when all pass. Prints counts and yes/no only."""
    component = Path(component).resolve()
    manifest = json.loads((component / "MANIFEST.json").read_text(encoding="utf-8"))
    wrong, extra = matches(component, manifest)
    say(f"component: {manifest['files']} files, {manifest['bytes'] / 1e6:.1f} MB, commit {manifest['commit'][:7]}, "
        f"API {manifest['api']}; {len(wrong)} not matching the manifest, {len(extra)} not in it")
    ok = not wrong and not extra
    temp = Path(tempfile.mkdtemp(prefix="athena-check-"))
    service = None
    try:
        athena = temp / "athena"
        shutil.copytree(component, athena)
        app = athena / "app"
        added = []
        (app / "tests").mkdir()
        for name in TESTS:
            shutil.copyfile(ROOT / "tests" / name, app / "tests" / name)
            added.append(f"app/tests/{name}")
        for name in BESIDE:
            (app / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, app / name)
            added.append(f"app/{name}")
        (temp / "specs").mkdir()
        for spec in sorted((ROOT / "specs").glob("*.vcl")):
            shutil.copyfile(spec, temp / "specs" / spec.name)
        env = hidden_env(temp)
        python = athena / "python" / "python.exe"

        def run(*args, timeout=1800):
            return subprocess.run([str(python), "-I", "-B", *args], cwd=temp, env=env, capture_output=True,
                                  timeout=timeout)

        probe = run("-c", PROBE, timeout=120)
        seen = json.loads(probe.stdout) if probe.returncode == 0 else None
        if seen:
            outside = [p for p in [seen["executable"], *seen["path"], seen["tesseract"] or "", *seen["modules"]]
                       if not under(p, athena)]
            good = not outside and set(manifest["languages"]) <= set(seen["languages"])
            say(f"probe: Python, {len(seen['path'])} import folders, Tesseract and 4 modules from the copy: "
                f"{'yes' if not outside else f'no, {len(outside)} from elsewhere'}; languages "
                f"{'+'.join(seen['languages'])}")
        else:
            good = False
            say(f"probe: the copy's Python did not run (exit {probe.returncode})")
            for line in tail(probe):
                say(line)
        ok &= good

        (temp / "runner.py").write_text(RUNNER, encoding="utf-8")
        tests = run(str(temp / "runner.py"), str(app / "tests"), str(temp / "tests.log"))
        if tests.returncode in (0, 1) and tests.stdout.strip():
            got = json.loads(tests.stdout.decode("utf-8").strip().splitlines()[-1])
            missing = [why for why in got["skipped"] if any(w in why.lower() for w in NEEDED_SKIP_WORDS)
                       and "rapidocr" not in why.lower()]   # RapidOCR is left out on purpose (D180)
            good = not got["failures"] and not got["errors"] and not missing and got["run"] > 0
            say(f"reader tests from the copy: {got['run']} run, {got['failures']} failures, {got['errors']} errors, "
                f"{len(got['skipped'])} skipped ({len(missing)} for a missing part)")
            for why in sorted(set(got["skipped"])):
                say(f"  skipped {got['skipped'].count(why)}: {why}")
            for name in got["problems"]:
                say(f"  PROBLEM {name}")
        else:
            good = False
            say(f"reader tests from the copy: did not run (exit {tests.returncode})")
            for line in tail(tests):
                say(line)
        ok &= good

        port = port or free_port()
        service = subprocess.Popen([str(python), "-I", "-B", str(app / "reader" / "cv_service.py"), "--data",
                                    str(temp / "service-data"), "--port", str(port)], cwd=temp, env=env,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        answer = health(port)
        good = bool(answer) and answer.get("api") == manifest["api"] and answer.get("ocr") == ["Tesseract"] \
            and answer.get("fill") == ["xlsx", "docx"]
        say(f"service /health from the copy: {'yes' if good else 'no'} "
            f"(api {answer.get('api') if answer else '-'}, ocr {answer.get('ocr') if answer else '-'}, "
            f"fill {answer.get('fill') if answer else '-'})")
        ok &= good
        service.terminate()
        service.wait(timeout=30)
        service = None

        specs = sorted(str(p) for p in (temp / "specs").glob("*.vcl"))
        (temp / "prove.py").write_text(PROVE, encoding="utf-8")
        proved = run(str(temp / "prove.py"), *specs)
        got = json.loads(proved.stdout) if proved.returncode == 0 else {"specs": len(specs), "proven": None}
        good = got["proven"] == len(specs) > 0
        say(f"the macro maker's engine from the copy: {got['proven']} of {len(specs)} repo specs proven "
            "(checked, tested and built to lint-clean VBA)")
        for line in [] if proved.returncode == 0 else tail(proved):
            say(line)
        ok &= good

        wrong, extra = matches(athena, manifest)
        extra = [p for p in extra if p not in added]
        good = not wrong and not extra
        say(f"the copy after the runs: {len(wrong)} files changed, {len(extra)} new files")
        ok &= good
    finally:
        if service:
            service.kill()
        shutil.rmtree(temp, ignore_errors=True)   # the temp folder this run made, with only invented files in it
    say("ALL STEPS PASSED" if ok else "SOME STEPS FAILED")
    return ok


def main(argv):
    ap = argparse.ArgumentParser(prog="check_component.py", description="Run ATHENA from a built athena\\ folder.")
    ap.add_argument("--component", required=True, help="the athena folder build_component.py made")
    ap.add_argument("--port", type=int, help="the port for the service check (default: a free one)")
    args = ap.parse_args(argv)
    if os.name != "nt":
        print("check_component.py: the component is for Windows")
        return 1
    return 0 if check(args.component, args.port) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
