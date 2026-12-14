"""S1 runs on invented files in disposable local directories only."""
import csv
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "compiler"))
import athena_drive as drive


class Storage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "local storage" / "ATHENA"
        drive.init(self.root)
        usage = shutil.disk_usage(self.root)
        fake = patch.object(drive.shutil, "disk_usage", return_value=usage._replace(free=drive.RESERVE))
        self.disk = fake.start()
        self.addCleanup(fake.stop)

    def run_drive(self, action, expected=0):
        output = io.StringIO()
        with redirect_stdout(output):
            result = drive.main([action, str(self.root)])
        self.assertEqual(result, expected, output.getvalue())
        return output.getvalue()

    def add(self, name, data=b"made up"):
        path = self.root / name
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("xb") as out:
            out.write(data)
        return path

    def test_cli_without_site_packages(self):
        for action in ("init", "report", "check"):
            proc = subprocess.run([sys.executable, "-S", str(ROOT / "compiler/vclc.py"), "drive",
                                   action, str(self.root)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, int(action != "init" and shutil.disk_usage(self.root).free < drive.RESERVE),
                             proc.stdout + proc.stderr)

    def test_layout_and_repeat_init(self):
        config = self.root / "budgets.json"
        budgets = json.loads(config.read_text())
        self.assertEqual(sum(budgets["limits_bytes"].values()) + budgets["reserve_bytes"], 300 * drive.GB)
        self.assertTrue((self.root / "models/base").is_dir())
        with (self.root / "README.txt").open("ab") as out:
            out.write(b"keep")
        self.run_drive("init")
        self.assertTrue((self.root / "README.txt").read_bytes().endswith(b"keep"))
        with config.open("ab") as out:
            out.write(b"!")
        self.run_drive("init", 1)
        self.run_drive("check", 1)
        self.assertTrue(config.read_bytes().endswith(b"!"))

    def test_uninitialized_and_git_roots(self):
        other = self.root.parent / "other"
        with self.assertRaises(ValueError):
            drive.inspect(other)
        self.assertFalse(other.exists())
        (other / ".git").mkdir(parents=True)
        with self.assertRaises(ValueError):
            drive.init(other / "drive")
        self.assertFalse((other / "drive").exists())

    def test_windows_lists_and_tampering(self):
        for folder in ("apps", "mirror", "models/base", "work/books/invented/20261213-120000"):
            file = self.add(folder + "/version A/file name")
            digest = hashlib.sha256(file.read_bytes()).hexdigest()
            self.add(folder + "/SHA256SUMS", (digest + "  version A\\file name\r\n").encode())
        self.run_drive("check")
        with file.open("ab") as out:
            out.write(b"!")
        self.assertIn("integrity failures", self.run_drive("check", 1))

    def test_missing_unlisted_and_malformed_entries(self):
        self.add("apps/data")
        self.run_drive("check", 1)
        self.add("apps/SHA256SUMS", b"bad\n" + b"0" * 64 + b"  missing\n")
        self.run_drive("check", 1)

    def test_windows_escape_never_read(self):
        for path in (r"..\other", r"D:\other", r"\\host\share\x", "x:stream", "/absolute"):
            with self.subTest(path=path):
                listing = self.add("apps/" + str(len(list((self.root / "apps").iterdir()))) + "/SHA256SUMS",
                                   ("a" * 64 + "  " + path).encode())
                with patch.object(drive, "digest", side_effect=AssertionError):
                    self.assertGreater(drive.manifest_errors([listing]), 0)

    def test_separate_workbook_records(self):
        self.add("work/books/a/one/input.xlsx")
        self.add("work/books/a/two/output.xlsx")
        self.add("work/books/a/SHA256SUMS", b"wrong level")
        _, _, counts, checks = drive.inspect(self.root)
        self.assertEqual(counts["workbook changes"], 2)
        self.assertGreater(checks["integrity"], 0)

    def test_privacy_counts_without_names(self):
        self.add("work/runs/secret/run.txt")
        self.add("repo/nested/renamed")
        self.add("repo/secret.XLSM", b"other")
        self.add("repo/model.gguf", b"weights")
        text = self.run_drive("report", 1)
        self.assertIn("privacy failures  3", text)
        for path in (self.root / "reports").iterdir():
            self.assertNotIn("secret", path.read_text(encoding="utf-8-sig") + text)

    def test_private_files_outside_standard_folders(self):
        self.add("work/invented.txt", b"synthetic copy")
        self.add("repo/different.txt", b"synthetic copy")
        self.assertIn("privacy failures  1", self.run_drive("check", 1))

    def test_report_preserves_unpaired_csv(self):
        csv_file = self.add("reports/ATHENA-storage-2026-12.csv", b"preserve")
        name = drive.report(self.root, date(2026, 12, 1), *drive.inspect(self.root))
        self.assertEqual(name, "ATHENA-storage-2026-12-2")
        self.assertEqual(csv_file.read_bytes(), b"preserve")

    def test_space_and_shared_threshold(self):
        key = "work/practice + sim"
        self.root = self.root.parent / "small"
        with patch.dict(drive.BUDGETS["limits_bytes"], {key: 5}):
            drive.init(self.root)
            self.add("sim/x", b"1234")
            self.assertNotIn("WARNING", self.run_drive("check"))
            self.add("work/practice/y", b"1")
            self.assertIn("WARNING", self.run_drive("check"))
            self.add("work/practice/z", b"2")
            self.assertIn("budget failures  1", self.run_drive("check", 1))
            self.assertEqual(drive.inspect(self.root)[1][key], 6)
        self.root = self.root.parent / "ATHENA"
        self.disk.return_value = self.disk.return_value._replace(free=drive.RESERVE - 1)
        self.assertIn("reserve failures  1", self.run_drive("check", 1))

    def test_reports_are_exclusive_excel_csv_and_growth_rolls_over(self):
        folder = self.root / "reports"
        self.add("work/runs/one/a", b"123")
        self.add("work/runs/one/b", b"456")
        self.add("work/recipes/r.txt")
        self.add("train/runs/run/log")
        self.add("models/base/b")
        self.add("models/release/weights")
        def snapshot(month):
            return drive.report(self.root, month, *drive.inspect(self.root))
        name = snapshot(date(2026, 12, 1))
        original = {p: p.read_bytes() for p in folder.iterdir()}
        self.assertEqual(name, "ATHENA-storage-2026-12")
        self.add("work/runs/one/c", b"1")
        self.assertEqual(snapshot(date(2026, 12, 2)), name + "-2")
        self.add("work/runs/one/d", b"12")
        january = snapshot(date(2027, 1, 1))
        self.assertEqual(original, {p: p.read_bytes() for p in original})
        table = folder / (january + ".csv")
        self.assertTrue(table.read_bytes().startswith(b"\xef\xbb\xbf"))
        with table.open(encoding="utf-8-sig", newline="") as stream:
            rows = {r["item"]: r for r in csv.DictReader(stream)}
        self.assertEqual(rows["work/runs"]["growth_bytes"], "2")
        for item in ("runs", "recipes", "training runs", "released models"):
            self.assertEqual(rows[item]["count"], "1")
        self.assertEqual(rows["integrity"]["status"], "FAIL")

    def test_windows_reparse_point(self):
        class Junction:
            st_mode = 0o040755
            st_file_attributes = 0x400
        with patch.object(Path, "lstat", return_value=Junction()):
            with self.assertRaises(ValueError):
                drive.kind(self.root)

    @unittest.skipUnless(os.name == "nt", "Windows junction")
    def test_real_windows_junction(self):
        target = self.root.parent / "outside"
        target.mkdir()
        link = self.root / "work/runs/link"
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(target)],
                       check=True, capture_output=True)
        self.run_drive("report", 1)
        self.assertFalse(list((self.root / "reports").iterdir()))
