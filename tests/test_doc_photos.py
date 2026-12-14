"""Synthetic DS-8 fixtures. No reader imports or worker data."""
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zlib
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reader"))
import doc_photos as photos


def pdf(rgb=b"\xff\x00\x00\x00\xff\x00"):
    pixels = zlib.compress(rgb)
    stream = b"q 20 0 0 10 1 1 cm /A Do Q\nq 40 0 0 20 5 5 cm /A Do Q"
    objects = [b"<</Type/Catalog/Pages 2 0 R>>",
               b"<</Type/Pages/Count 1/Kids[3 0 R]>>",
               b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 100 100]/Resources<</XObject<</A 4 0 R>>>>/Contents 5 0 R>>",
               b"<</Type/XObject/Subtype/Image/Width 2/Height 1/ColorSpace/DeviceRGB/BitsPerComponent 8"
               b"/Filter/FlateDecode/Length %d>>\nstream\n" % len(pixels) + pixels + b"\nendstream",
               b"<</Length %d>>\nstream\n" % len(stream) + stream + b"\nendstream"]
    data = b"%PDF-1.4\n"
    table = b"xref\n0 6\n0000000000 65535 f \n"
    for i, item in enumerate(objects, 1):
        table += b"%010d 00000 n \n" % len(data)
        data += b"%d 0 obj\n" % i + item + b"\nendobj\n"
    return data + table + b"trailer\n<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n" % len(data)


@unittest.skipUnless(importlib.util.find_spec("pypdfium2"), "requires the pinned PDF package")
class Photos(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "Filed examples"
        self.run = self.base / "Run 1"
        self.out = self.base / "Chosen"
        self.choice = self.base / "choices.json"
        self.root.mkdir()
        self.rows = {}
        self.add("r-1000001", "One", "1 CV", "CV", "cv.pdf", pdf())
        self.add("r-1000002", "Two", "2 ID", "Passport", "id.pdf",
                 pdf().replace(b"100 100", b"020 010"))
        self.add("r-1000003", "Three", "4 Bank", "Bank", "bank.pdf", pdf())

    def add(self, key, folder, sub, kind, name, data):
        rel = f"{folder}/{sub}/{name}"
        file = self.root / rel
        file.parent.mkdir(parents=True)
        file.write_bytes(data)
        self.rows[key] = {"folders": [folder], "left": False,
                          "files": [{"kind": kind, "path": rel, "source": {"path": "never-open"}}]}

    def plan(self):
        (self.root / "documents.json").write_bytes(photos.encode({"workers": self.rows}))
        counts = photos.plan(self.root, self.run)
        raw = (self.run / "candidates.json").read_bytes()
        self.groups = json.loads(raw)["workers"]
        self.review = {"manifest": photos.sha(raw), "workers": {k: "none" for k, v in self.groups.items() if v}}
        return counts

    def apply(self):
        self.choice.write_bytes(photos.encode(self.review))
        return photos.apply(self.run, self.choice, self.out)

    def test_plan_and_manual_choice(self):
        counts = self.plan()
        self.assertEqual(counts, dict(workers=3, offered=2, sources=2, candidates=2,
                                      full_pages=1, duplicates=2, errors=0))
        self.assertFalse(self.out.exists())
        html = (self.run / "review.html").read_text(encoding="utf-8")
        self.assertNotIn("never-open", html)
        self.assertNotIn("http:", html)
        self.assertNotIn(" checked", html)
        self.assertIn("Full page", html)
        key = "r-1000001"
        digest, = self.groups[key]
        self.review["workers"][key] = digest
        self.assertEqual(self.apply(), {"reviewed": 2, "chosen": 1})
        index = (self.out / "photos.json").read_bytes()
        self.assertEqual((self.out / "SHA256SUMS").read_text(), photos.sha(index) + "  photos.json\n")
        chosen = json.loads(index)["workers"]
        self.assertEqual(list(chosen), [key])
        row = chosen[key]
        self.assertEqual(row["from"], {"path": "One/1 CV/cv.pdf", "page": 1, "image": 1})
        img = (self.out / row["photo"]).read_bytes()
        self.assertEqual(photos.sha(img), digest)
        self.assertEqual(photos.size(img, "png"), (2, 1))
        self.assertEqual(zlib.decompress(img[41:])[:7], b"\0\xff\0\0\0\xff\0")
        with self.assertRaises(FileExistsError):
            self.apply()
        self.assertEqual((self.out / "photos.json").read_bytes(), index)

    def test_none_and_incomplete(self):
        self.plan()
        self.review["workers"].pop("r-1000001")
        with self.assertRaises(ValueError):
            self.apply()
        self.review["workers"]["r-1000001"] = "none"
        self.assertEqual(self.apply()["chosen"], 0)
        self.assertFalse((self.out / "chosen").exists())

    def test_photo_and_damaged_sources(self):
        body = next(photos.embedded(pdf(), {"errors": 0}))[0]
        self.add("r-1000004", "Four", "5 Other", "Photo", "photo.png", body)
        self.add("r-1000005", "Five", "1 CV", "CV", "bad.pdf", b"bad")
        self.add("r-1000006", "Six", "5 Other", "Photo", "fake.jpg", b"bad")
        self.assertEqual(self.plan()["errors"], 2)
        self.assertIn(photos.sha(body), self.groups["r-1000004"])
        self.assertFalse(self.groups["r-1000005"])

    def test_foreign_picture_and_repeat_plan(self):
        body = next(photos.embedded(pdf(b"\x00" * 6), {"errors": 0}))[0]
        self.add("r-1000004", "Four", "5 Other", "Photo", "photo.png", body)
        self.plan()
        other, = self.groups["r-1000001"]
        self.assertNotIn(other, self.groups["r-1000004"])
        self.review["workers"]["r-1000004"] = other
        with self.assertRaises(ValueError):
            self.apply()
        with self.assertRaises(FileExistsError):
            photos.plan(self.root, self.run)
        self.assertFalse(self.out.exists())

    def test_tampering_and_unknown_worker(self):
        self.plan()
        self.review["workers"]["r-0"] = "none"
        with self.assertRaises(ValueError):
            self.apply()
        del self.review["workers"]["r-0"]
        digest, = self.groups["r-1000001"]
        self.review["workers"]["r-1000001"] = digest
        with (self.run / self.groups["r-1000001"][digest]["file"]).open("ab") as out:
            out.write(b"x")
        with self.assertRaises(ValueError):
            self.apply()
        self.assertFalse(self.out.exists())
        self.review["manifest"] = "wrong"
        with self.assertRaises(ValueError):
            self.apply()

    def test_traversal_and_other_worker(self):
        for name in ("../x.pdf", "One/../x.pdf", "Two/2 ID/id.pdf", "One/1 CV/x.pdf:bad", "One\\1 CV\\cv.pdf"):
            self.rows["r-1000001"]["files"][0]["path"] = name
            with self.assertRaises(ValueError):
                list(photos.sources(self.rows["r-1000001"], self.root))

    def test_ds4_display_key_multiple_folders_and_duplicate_owner(self):
        key = "BFID-01-90002"
        folder = key + " Example (Left)"
        self.add(key, folder, "5 Other", "Photo", "Custom 2.pdf", pdf())
        row = self.rows[key]
        row["left"] = True
        row["folders"].insert(0, key + " Earlier Name")
        self.assertEqual(self.plan()["offered"], 3)
        self.review["workers"][key] = next(iter(self.groups[key]))
        self.assertEqual(self.apply()["chosen"], 1)
        entry = json.loads((self.out / "photos.json").read_bytes())["workers"][key]
        self.assertEqual(entry["from"]["path"], folder + "/5 Other/Custom 2.pdf")
        row["folders"].append("oNe")
        with self.assertRaises(ValueError):
            list(photos.records({"workers": self.rows}))

    def test_photo_pdf_and_repeated_image_notice(self):
        self.add("r-1000004", "Four", "5 Other", "Photo", "photo.PDF", pdf())
        counts = self.plan()
        self.assertEqual((counts["sources"], counts["offered"], counts["errors"]), (3, 3, 0))
        self.assertEqual(len(self.groups["r-1000004"]), 1)
        html = (self.run / "review.html").read_text(encoding="utf-8")
        self.assertEqual(html.count("Same picture in 3 workers"), 3)
        self.assertEqual(self.apply()["chosen"], 0)

    def test_jpeg_frame_with_camera_padding(self):
        frame = bytes.fromhex("ffd8 ffc0 000b 08 0003 0004 01 011100 ffd9")
        self.assertEqual(photos.size(frame + b"\x00\xff\r\n", "jpg"), (4, 3))
        for bad in (frame[:-2], frame + b"unexpected"):
            with self.assertRaises(ValueError):
                photos.size(bad, "jpg")

    def test_git_only_ignored_directories(self):
        if shutil.which("git") is None:   # ATHENA's private runtime has no git (KB-1, D180), as test_cv_reader allows
            self.skipTest("git is not installed")
        repo = self.base / "Private repository"
        subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
        (repo / ".gitignore").write_text("Review */\nChosen/\n", encoding="ascii")
        self.run = repo / "Review 1"
        self.out = repo / "Chosen"
        self.plan()
        self.review["workers"]["r-1000001"] = next(iter(self.groups["r-1000001"]))
        self.assertEqual(self.apply()["chosen"], 1)
        self.assertTrue((self.out / "photos.json").is_file())
        with self.assertRaises(ValueError):
            photos.plan(self.root, repo / "Visible")
        self.assertFalse((repo / "Visible").exists())
        with self.assertRaises(ValueError):
            photos.fresh(repo / ".git" / "Chosen", self.root)

    def test_private_output_and_cli(self):
        self.plan()
        (self.base / ".git").mkdir()
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(photos.main(["plan", str(self.root), "--out", str(self.out)]), 1)
        self.assertFalse(self.out.exists())
        self.assertNotIn(str(self.root), output.getvalue())

    @unittest.skipUnless(os.name == "nt", "Windows junction")
    def test_junction(self):
        link = self.base / "linked"
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(self.root)],
                       capture_output=True, check=True)
        with self.assertRaises(ValueError):
            photos.local(link)
