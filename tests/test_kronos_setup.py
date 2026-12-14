"""Exercise the storage kit with inert bytes and disposable local folders."""
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "compiler"))
import kronos_drive as drive
import kronos_setup as kit


class Setup(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.root = base / "Storage & tests"
        self.source = base / "Approved apps"
        self.source.mkdir()
        self.exe = self.release("kronos-v0.10", "KRONOS.exe")
        self.zip = self.release("kronos-offline-v10", "KRONOS-Offline-v10-14-12-2026.zip")
        # CI machines may have less than the 30 GB reserved on the target machine.
        reserve = patch.object(drive, "RESERVE", 0)
        reserve.start()
        self.addCleanup(reserve.stop)

    def release(self, tag, name):
        package = self.source / tag / name
        package.parent.mkdir()
        data = tag.encode("ascii")
        package.write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()
        package.with_name(name + ".sha256.txt").write_bytes(f"{digest}  {name}\r\n".encode("ascii"))
        return package

    def test_numeric_selection_repeats_and_upgrades(self):
        self.release("kronos-v0.9", "KRONOS.exe")
        self.release("kronos-offline-v9", "KRONOS-Offline-v9-01-12-2026.zip")
        self.assertEqual(kit.setup(self.root, self.source)[0], 2)
        saved = {p: p.read_bytes() for p in drive.walk(self.root)}
        for original in (self.exe, self.zip):
            copy = self.root / "apps" / original.relative_to(self.source)
            self.assertEqual(copy.read_bytes(), original.read_bytes())
        self.assertEqual(kit.setup(self.root, self.source)[0], 0)
        self.release("kronos-v1.0", "KRONOS.exe")
        self.assertEqual(kit.setup(self.root, self.source)[0], 1)
        self.assertTrue(all(p.read_bytes() == data for p, data in saved.items()))
        self.assertEqual(len(list((self.root / "reports").iterdir())), 6)
        self.assertFalse(any(drive.inspect(self.root)[-1].values()))

    def test_newest_corrupt_never_falls_back(self):
        self.release("kronos-v0.9", "KRONOS.exe")
        with self.exe.open("ab") as f:
            f.write(b"changed")
        with self.assertRaises(kit.SetupError):
            kit.setup(self.root, self.source)
        self.assertFalse(self.root.exists())

    def test_conflict_never_overwrites(self):
        kit.setup(self.root, self.source)
        target = self.root / "apps" / self.exe.relative_to(self.source)
        with target.open("ab") as f:
            f.write(b"changed")
        before = target.read_bytes()
        with self.assertRaises(kit.SetupError):
            kit.setup(self.root, self.source)
        self.assertEqual(target.read_bytes(), before)
        self.assertEqual(len(list((self.root / "reports").iterdir())), 2)

    def test_bad_version_and_missing_partner(self):
        bad = self.source / "kronos-offline-v11"
        bad.mkdir()
        with self.assertRaises(ValueError):
            kit.setup(self.root, self.source)
        self.release("kronos-offline-v12", "KRONOS-Offline-v10-01-12-2026.zip")
        with self.assertRaises(kit.SetupError):
            kit.setup(self.root, self.source)
        self.assertFalse(self.root.exists())

    def test_unsafe_folders(self):
        self.root.mkdir()
        (self.root / "unrelated").touch()
        for root in (Path("relative"), self.source, self.source / "inside", self.root,
                     self.root / ".." / "other"):
            with self.assertRaises(ValueError):
                kit.setup(root, self.source)
        self.assertEqual(len(list(self.root.iterdir())), 1)
        (self.source / ".git").mkdir()
        with self.assertRaises(ValueError):
            kit.setup(self.root.parent / "new", self.source)

    def test_budget(self):
        with patch.dict(drive.BUDGETS["limits_bytes"], apps=1):
            with self.assertRaisesRegex(kit.SetupError, "insufficient storage"):
                kit.setup(self.root, self.source)
        self.assertFalse(list((self.root / "apps").iterdir()))

    @unittest.skipUnless(os.name == "nt", "Windows junction")
    def test_source_junction(self):
        link = self.source / "kronos-v1"
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(self.exe.parent)],
                       capture_output=True, check=True)
        with self.assertRaises(ValueError):
            kit.setup(self.root, self.source)
        self.assertFalse(self.root.exists())

    @unittest.skipUnless(os.name == "nt", "Windows batch entry point")
    def test_double_click_twice(self):
        import shutil
        if shutil.disk_usage(self.source).free < drive.BUDGETS["reserve_bytes"] + 1000000:
            self.skipTest("requires 30 GB free")
        for count in (2, 0):
            result = subprocess.run(["cmd.exe", "/d", "/c", str(ROOT / "KRONOS-Drive-Setup.bat")], cwd=ROOT,
                                    input=f'"{self.root}"\n{self.source}\nx\n',
                                    text=True, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0)
            self.assertIn(f"New copies: {count}", result.stdout)
        self.assertEqual(len(list((self.root / "reports").iterdir())), 4)
