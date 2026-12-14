"""D172 uses disposable drives and an invented recipe from the public specs."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "compiler"))
import athena_drive as drive
import athena_finder as finder
import athena_snapshots as snapshots
import vba_check
import vclc
from vcl_corpus import vba_of


class Snapshots(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.root = base / "Local drive"
        self.build = base / "build"
        self.spec = ROOT / "specs/task_01.vcl"
        drive.init(self.root)
        for ctx in (patch.object(snapshots, "BUILD", self.build), patch.dict(os.environ)):
            ctx.start()
            self.addCleanup(ctx.stop)
        os.environ.pop("ATHENA_DRIVE", None)

    def cli(self, *args):
        with redirect_stdout(io.StringIO()):
            return vclc.main(["vclc", *map(str, args)])

    def test_sim_drive_and_build_repeats(self):
        for base, args in ((self.build, []), (self.root, ["--drive", self.root])):
            folder = base / "sim"
            self.assertEqual(self.cli("sim", self.spec, "--today", "2026-12-14", *args), 0)
            first, = folder.iterdir()
            file = first / "results.json"
            before = file.read_bytes()
            data = json.loads(before)
            self.assertEqual(data["today"], "2026-12-14")
            row, = data["results"]
            self.assertEqual((row["status"], row["tests"]), ("passed", 4))
            self.assertEqual(len(row["module_sha256"]), 64)
            self.assertEqual(row["spec_sha256"], snapshots.sha(self.spec.read_text(encoding="utf-8")))
            self.assertEqual(self.cli("sim", self.spec, *args), 0)
            self.assertEqual(len(list(folder.iterdir())), 2)
            self.assertEqual(file.read_bytes(), before)
            self.assertEqual(drive.manifest_errors(list(drive.walk(folder))), 0)

    def test_failures_and_skips_disclose_no_details(self):
        os.environ["ATHENA_DRIVE"] = str(self.root)
        failed = vba_check.Outcome("private")
        failed.differences.append("private error")
        skipped = vba_check.Outcome("private")
        skipped.skipped = "private reason"
        with patch.object(vba_check, "check_text", side_effect=[failed, skipped]):
            self.assertEqual(self.cli("sim", self.spec, self.spec), 1)
        result, = (self.root / "sim").glob("*/results.json")
        text = result.read_text()
        self.assertNotIn("private", text)
        self.assertNotIn(self.spec.name, text)
        self.assertEqual([row["status"] for row in json.loads(text)["results"]], ["failed", "skipped"])
        self.assertFalse(self.build.exists())

    def test_memory_triples_and_searchable_index(self):
        item = finder._entry("sample", "corpus", "Example request", [], self.spec.read_text(encoding="utf-8"))
        demo = dict(item, id="demo-x", source="demo")
        with patch.object(finder, "build_library", return_value=[item, demo]):
            for root in (self.build, self.root):
                if root == self.root:
                    os.environ["ATHENA_DRIVE"] = str(root)
                self.assertEqual(self.cli("memory"), 0)
                record, = (root / "memory").iterdir()
                entries = finder.load_library(record / "library.json")
                self.assertEqual([x["id"] for x in entries], ["sample", "demo-x"])
                self.assertTrue(finder.search("Example request", entries=entries))
                row = json.loads((record / "triples.jsonl").read_bytes())
                self.assertEqual(row["request"], item["request"])
                self.assertEqual(row["spec"], item["spec"])
                self.assertEqual(row["vba"], vba_of(item["spec"], "sample.vcl"))
                self.assertEqual(drive.manifest_errors(list(record.iterdir())), 0)

    def test_failed_proof_creates_no_snapshot(self):
        item = dict(id="sample", source="corpus", spec="invalid")
        with patch.object(finder, "build_library", return_value=[item]):
            self.assertEqual(self.cli("memory", "--drive", self.root), 1)
        self.assertFalse(list((self.root / "memory").iterdir()))

    def test_missing_unsafe_or_invalid_drive_never_falls_back(self):
        for path in ("relative", self.root / ".." / self.root.name, self.root.parent / "missing"):
            self.assertEqual(self.cli("sim", self.spec, "--drive", path), 1)
        os.environ["ATHENA_DRIVE"] = "bad"
        self.assertEqual(self.cli("sim", self.spec, "--drive", self.root), 0)
        (self.root / "memory/.git").mkdir()
        self.assertEqual(self.cli("memory", "--drive", self.root), 1)
        self.assertFalse(self.build.exists())

    def test_incomplete_and_corrupt_records(self):
        record = snapshots.snapshot(self.root / "sim", {"results.json": "{}"})
        self.assertEqual(drive.inspect(self.root)[-1]["integrity"], 0)
        with (record / "results.json").open("ab") as out:
            out.write(b"x")
        self.assertEqual(drive.inspect(self.root)[-1]["integrity"], 1)
        (self.root / "memory/s3-partial").mkdir()
        self.assertEqual(drive.inspect(self.root)[-1]["integrity"], 2)

    @unittest.skipUnless(os.name == "nt", "Windows junction")
    def test_windows_junction(self):
        outside = self.root.parent / "outside"
        outside.mkdir()
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(self.build), str(outside)],
                       check=True, capture_output=True)
        self.assertEqual(self.cli("sim", self.spec), 1)
        self.assertFalse(list(outside.iterdir()))
