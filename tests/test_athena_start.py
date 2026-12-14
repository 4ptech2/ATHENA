"""blueforce/athena_start.mjs: how BlueForce's launcher starts, reaches and stops ATHENA (KB-2, D182).

The module's own tests are tests/node/athena_start.test.mjs, for Node's test runner: a fake ATHENA
(tests/node/fake_athena.py) in temp folders, and twice the real reader/cv_service.py. This file runs them, with this
Python for ATHENA, when Node.js is installed, and skips with the reason when it is not. With ATHENA_NODE16 naming a Node 16
program it runs them with that one too: the network BlueForce's Electron 22 carries Node 16.17. Without Node it still
checks that the module uses only Node's own modules and keeps in step with the service: its calls, size limit, port, API
and options. Invented data only.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODULE = ROOT / "blueforce" / "athena_start.mjs"
SUITE = ROOT / "tests" / "node" / "athena_start.test.mjs"
sys.path.insert(0, str(ROOT / "reader"))

import cv_service  # noqa: E402


def run_suite(case, node):
    """The Node suite, run with `node` (the test file itself: Node 21 and later read a folder as a file); its output goes
    to a file, never a pipe. The real-service tests must run: this Python can run the reader."""
    with tempfile.TemporaryDirectory() as folder:
        log = Path(folder) / "node.log"
        with log.open("wb") as out:
            done = subprocess.run([node, "--test", str(SUITE)], cwd=ROOT, stdout=out, stderr=subprocess.STDOUT,
                                  timeout=900, env={**os.environ, "ATHENA_TEST_PYTHON": sys.executable,
                                                    "ATHENA_REAL_SERVICE_REQUIRED": "1"})
        text = log.read_text(encoding="utf-8", errors="replace")
    case.assertEqual(done.returncode, 0, text[-6000:])
    case.assertRegex(text, r"(?m)^# pass [1-9]")
    case.assertRegex(text, r"(?m)^# fail 0\s*$")


class NodeSuite(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_the_start_module_s_own_tests(self):
        run_suite(self, shutil.which("node"))

    def test_the_start_module_s_own_tests_on_node_16(self):
        node16 = os.environ.get("ATHENA_NODE16")
        if not node16:
            self.skipTest("set ATHENA_NODE16 to a Node 16 program to run them as Electron 22 would")
        version = subprocess.run([node16, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
        self.assertRegex(version, r"^v16\.")
        run_suite(self, node16)


class StaysInStep(unittest.TestCase):
    """No Node needed: what the module may use, and what it shares with reader/cv_service.py."""

    text = MODULE.read_text(encoding="utf-8")

    def test_only_node_s_own_modules_and_nothing_newer_than_node_16(self):
        imports = re.findall(r"^import .+ from '([^']+)';$", self.text, re.M)
        self.assertEqual(sorted(imports), ["node:child_process", "node:crypto", "node:fs", "node:http", "node:path"])
        self.assertEqual(len(re.findall(r"^import\b", self.text, re.M)), len(imports))
        for newer in ("fetch(", "require(", "import(", "AbortSignal.timeout", "structuredClone", "fs.cpSync",
                      ".findLast(", "Object.groupBy", ".toSorted(", "Promise.withResolvers", "Array.fromAsync"):
            self.assertNotIn(newer, self.text, newer)

    def test_its_calls_size_limit_port_and_api_are_the_service_s(self):
        calls = re.search(r"export const CALLS = Object\.freeze\(\[([^\]]*)\]\);", self.text).group(1)
        self.assertEqual(re.findall(r"'([A-Z]+ /[a-z/]+)'", calls),
                         [f"GET {path}" for path in cv_service.GET_ROUTES] + [f"POST {path}" for path in cv_service.POST_ROUTES])
        size = 1
        for factor in re.search(r"export const MAX_BODY = ([0-9 *]+);", self.text).group(1).split("*"):
            size *= int(factor)
        self.assertEqual(size, cv_service.MAX_BODY)
        self.assertEqual(int(re.search(r"export const PORT = (\d+);", self.text).group(1)), cv_service.PORT)
        apis = re.search(r"export const API = Object\.freeze\(\[([\d, ]+)\]\);", self.text).group(1)
        self.assertIn(cv_service.API, [int(n) for n in apis.split(",")])

    def test_every_option_it_passes_is_one_the_service_takes(self):
        given = set(re.findall(r"'(--[a-z-]+)'", self.text))
        takes = set(re.findall(r'add_argument\("(--[a-z-]+)"', (ROOT / "reader" / "cv_service.py").read_text(encoding="utf-8")))
        self.assertEqual(given, {"--data", "--port", "--token-file", "--parent-pid", "--root", "--allow-origin"})
        self.assertLessEqual(given, takes)

    def test_it_never_passes_on_the_variables_that_point_elsewhere(self):
        hidden = re.search(r"const HIDDEN = new Set\(\[([^\]]*)\]\);", self.text).group(1)
        self.assertEqual(sorted(re.findall(r"'([A-Z_]+)'", hidden)),
                         ["PYTHONHOME", "PYTHONPATH", "TESSDATA_PREFIX", "TESSERACT_EXE"])


if __name__ == "__main__":
    unittest.main()
