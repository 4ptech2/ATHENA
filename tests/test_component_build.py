"""KB-1 (D180): packaging/build_component.py makes athena\\, ATHENA's private runtime for BlueForce, and the reader finds
the runtime's own Tesseract. Every Python and Tesseract folder here is invented: tiny files, and Windows programs made
of nothing but an import table."""
import base64
import contextlib
import hashlib
import io
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "packaging"))
sys.path.insert(0, str(ROOT / "reader"))

import build_component as bc  # noqa: E402
import check_component as cc  # noqa: E402
import cv_read  # noqa: E402
import cv_text  # noqa: E402

RUNTIME = json.dumps({"component": "ATHENA"}).encode()

VERSIONS = ("3.11.9", "5.5.3.test", "1.87.0")


def fake_pe(imports=(), delayed=(), old_delay=False, directories=16):
    """A Windows program that is only its headers and an import table: it loads imports, and delayed on first use.
    old_delay writes the delayed names as an old linker did, as addresses rather than RVAs."""
    base = 0x10000000   # small enough for an old 32-bit address
    names = list(imports) + list(delayed)
    first = 20 * (len(imports) + 1) + 32 * (len(delayed) + 1)
    strings, rvas = b"", []
    for name in names:
        rvas.append(0x1000 + first + len(strings))
        strings += name.encode("ascii") + b"\0"
    body = b"".join(struct.pack("<IIIII", 0, 0, 0, rva, 0) for rva in rvas[:len(imports)]) + bytes(20)
    body += b"".join(struct.pack("<II6I", 0, base + rva, 0, 0, 0, 0, 0, 0) if old_delay else
                     struct.pack("<8I", 1, rva, 0, 0, 0, 0, 0, 0) for rva in rvas[len(imports):]) + bytes(32)
    body += strings
    head = bytearray(0x200)
    head[0:2] = b"MZ"
    struct.pack_into("<I", head, 0x3C, 0x40)
    head[0x40:0x44] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", head, 0x44, 0x8664, 1, 0, 0, 0, 240, 0x22)
    struct.pack_into("<H", head, 0x58, 0x20B)
    struct.pack_into("<Q", head, 0x58 + 24, base)
    struct.pack_into("<I", head, 0x58 + 108, directories)
    directories = 0x58 + 112
    if imports:
        struct.pack_into("<II", head, directories + 8, 0x1000, 20 * (len(imports) + 1))
    if delayed:
        struct.pack_into("<II", head, directories + 8 * 13, 0x1000 + 20 * (len(imports) + 1), 32 * (len(delayed) + 1))
    section = 0x58 + 240
    head[section:section + 8] = b".idata\0\0"
    struct.pack_into("<IIII", head, section + 8, len(body), 0x1000, len(body), 0x200)
    return bytes(head) + body


def put(path, data=b"invented"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def record_line(rel, data):
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode("ascii")
    return f"{rel},sha256={digest},{len(data)}"


def fake_python(top):
    """An invented Python 3.11 folder with everything the builder copies and everything it must leave out."""
    kernel = ["KERNEL32.dll"]
    for name in ("python.exe", "pythonw.exe"):
        put(top / name, fake_pe(["python311.dll", *kernel]))
    put(top / "python311.dll", fake_pe(["VCRUNTIME140.dll", "VERSION.dll", *kernel]))
    put(top / "python3.dll", fake_pe(["python311.dll"]))
    for name in ("vcruntime140.dll", "vcruntime140_1.dll"):
        put(top / name, fake_pe(kernel))
    put(top / "LICENSE.txt", b"An invented Python licence.")
    for name in ("NEWS.txt", "Doc/python.chm", "Scripts/pip.exe", "tcl/tk8.6/tk.tcl", "include/Python.h"):
        put(top / name)
    put(top / "DLLs" / "_ssl.pyd", fake_pe(["libssl-3.dll", "python311.dll"]))
    put(top / "DLLs" / "libssl-3.dll", fake_pe(kernel))
    for name in ("_tkinter.pyd", "tcl86t.dll", "tk86t.dll", "_testcapi.pyd", "_ctypes_test.pyd"):
        put(top / "DLLs" / name, fake_pe(kernel))
    put(top / "DLLs" / "py.ico")
    for name in ("os.py", "json/__init__.py", "unittest/__init__.py", "email/mime/text.py"):
        put(top / "Lib" / name, b"# invented")
    for name in ("test/test_os.py", "tkinter/__init__.py", "idlelib/idle.py", "ensurepip/__init__.py",
                 "unittest/test/test_case.py", "ctypes/test/test_x.py", "__pycache__/os.cpython-311.pyc",
                 "json/__pycache__/x.pyc", "lib2to3/main.py", "turtledemo/x.py", "venv/__init__.py"):
        put(top / "Lib" / name, b"# left out")
    packages = top / "Lib" / "site-packages"
    dists = {"lark-1.3.1": ["lark/__init__.py", "lark/grammars/common.lark"],
             "openpyxl-3.1.5": ["openpyxl/__init__.py"],
             "et_xmlfile-2.0.0": ["et_xmlfile/__init__.py"],
             "pypdfium2-5.15.2": ["pypdfium2/__init__.py", "pypdfium2_raw/pdfium.dll", "pypdfium2_cfg/__init__.py"]}
    for dist, files in dists.items():
        info = f"{dist}.dist-info"
        lines = []
        for rel in files + [f"{info}/METADATA"]:
            data = fake_pe(["KERNEL32.dll"]) if rel.endswith(".dll") else f"# invented {rel}".encode()
            put(packages / rel, data)
            lines.append(record_line(rel, data))
        if dist.startswith("pypdfium2"):
            data = b"Invented Apache text."
            put(packages / info / "licenses" / "LICENSES" / "Apache-2.0.txt", data)
            lines.append(record_line(f"{info}/licenses/LICENSES/Apache-2.0.txt", data))
            lines.append("../../Scripts/pypdfium2.exe,sha256=AAAA,1")
            put(packages / "pypdfium2" / "__pycache__" / "x.pyc")
            lines.append("pypdfium2/__pycache__/x.pyc,,")
            put(packages / info / "direct_url.json", b'{"url": "file:///C:/Users/Someone/Downloads/x.whl"}')
            lines.append(f"{info}/direct_url.json,,")
        lines.append(f"{info}/RECORD,,")
        put(packages / info / "RECORD", ("\n".join(lines) + "\n").encode())
    for name in ("pip/__init__.py", "rapidocr_onnxruntime/__init__.py", "onnxruntime/__init__.py", "numpy/__init__.py",
                 "distutils-precedence.pth"):
        put(packages / name, b"# not ATHENA's")
    return top


def fake_tesseract(top):
    """An invented Tesseract folder: the program, the DLLs it loads, and others it never does."""
    put(top / "tesseract.exe", fake_pe(["LIBTESSERACT-5.DLL", "KERNEL32.dll"]))
    put(top / "libtesseract-5.dll", fake_pe(["LibLeptonica-6.dll", "libstdc++-6.dll", "msvcrt.dll"],
                                            delayed=["libarchive-13.dll"]))
    put(top / "libleptonica-6.dll", fake_pe(["zlib1.dll", "msvcrt.dll"]))
    for name in ("zlib1.dll", "libstdc++-6.dll", "libarchive-13.dll", "libcairo-2.dll"):
        put(top / name, fake_pe(["KERNEL32.dll"]))
    put(top / "lstmtraining.exe", fake_pe(["libtesseract-5.dll", "libcairo-2.dll"]))
    put(top / "tesseract.1.html")
    put(top / "doc" / "LICENSE", b"Invented Apache text.")
    put(top / "doc" / "AUTHORS", b"Invented authors.")
    for name in ("eng", "hin", "osd", "fra"):
        put(top / "tessdata" / f"{name}.traineddata")
    for name in ("configs/tsv", "configs/hocr", "tessconfigs/batch", "ScrollView.jar", "pdf.ttf"):
        put(top / "tessdata" / name)
    return top


def listed(folder):
    return {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}


class ImportTables(unittest.TestCase):
    def test_imports_and_delayed_imports_are_read(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "x.dll"
            path.write_bytes(fake_pe(["a.dll", "B.DLL"], delayed=["c.dll"]))
            self.assertEqual(bc.pe_imports(path), ["a.dll", "B.DLL", "c.dll"])
            path.write_bytes(fake_pe())
            self.assertEqual(bc.pe_imports(path), [])
            path.write_bytes(fake_pe(["a.dll"], delayed=["old.dll"], old_delay=True))
            self.assertEqual(bc.pe_imports(path), ["a.dll", "old.dll"])
            path.write_bytes(fake_pe(["a.dll"], delayed=["c.dll"], directories=2))   # no delay-import directory
            self.assertEqual(bc.pe_imports(path), ["a.dll"])
            for broken in (b"not a program", b"MZ", fake_pe(["a.dll"])[:0x210]):
                path.write_bytes(broken)
                with self.assertRaisesRegex(bc.Refused, "not a readable Windows program"):
                    bc.pe_imports(path)

    @unittest.skipUnless(os.name == "nt", "a Windows Python")
    def test_this_python_loads_its_dll(self):
        names = [n.lower() for n in bc.pe_imports(Path(sys.base_prefix) / "python.exe")]
        self.assertIn(f"python{sys.version_info.major}{sys.version_info.minor}.dll", names)

    def test_only_what_tesseract_loads_is_taken(self):
        with tempfile.TemporaryDirectory() as temp:
            top = fake_tesseract(Path(temp))
            inside, windows = bc.dll_closure(["tesseract.exe"], top)
        self.assertEqual(inside, {"tesseract.exe", "libtesseract-5.dll", "libleptonica-6.dll", "zlib1.dll",
                                  "libstdc++-6.dll", "libarchive-13.dll"})
        self.assertEqual(windows, {"kernel32.dll", "msvcrt.dll"})


    def test_only_windows_own_dlls_may_come_from_the_computer(self):
        self.assertEqual(bc.not_windows(["KERNEL32.dll", "api-ms-win-crt-heap-l1-1-0.dll", "msvcrt.dll", "WINSPOOL.DRV",
                                         "vcruntime140.dll", "MSVCP140.dll", "zlib1.dll"]),
                         ["MSVCP140.dll", "vcruntime140.dll", "zlib1.dll"])


class Build(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.python = fake_python(self.temp / "Python311")
        self.tesseract = fake_tesseract(self.temp / "Tesseract-OCR")
        self.out = self.temp / "out"

    def build(self, **kw):
        return bc.build(self.out, "HEAD", self.python, self.tesseract, say=lambda *_: None, found_versions=VERSIONS, **kw)

    def test_a_trimmed_copy_with_every_file_in_its_manifest(self):
        manifest = self.build()
        athena = self.out / "athena"
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["athena"])
        files = listed(athena)
        self.assertEqual(files - {"MANIFEST.json"}, {e["path"] for e in manifest["entries"]})
        self.assertEqual(json.loads((athena / "MANIFEST.json").read_text(encoding="utf-8")), manifest)
        for entry in manifest["entries"]:
            body = (athena / entry["path"]).read_bytes()
            self.assertEqual((len(body), hashlib.sha256(body).hexdigest()), (entry["size"], entry["sha256"]), entry)
        self.assertEqual((manifest["files"], manifest["bytes"]),
                         (len(manifest["entries"]), sum(e["size"] for e in manifest["entries"])))

        python = {f[len("python/"):] for f in files if f.startswith("python/")}
        self.assertEqual({f for f in python if "/" not in f},
                         {"python.exe", "pythonw.exe", "python311.dll", "python3.dll", "vcruntime140.dll",
                          "vcruntime140_1.dll", "python311._pth"})
        self.assertEqual({f for f in python if f.startswith("DLLs/")}, {"DLLs/_ssl.pyd", "DLLs/libssl-3.dll"})
        self.assertEqual({f for f in python if f.startswith("Lib/") and "site-packages" not in f},
                         {"Lib/os.py", "Lib/json/__init__.py", "Lib/unittest/__init__.py", "Lib/email/mime/text.py"})
        packages = {f.split("/")[2] for f in python if f.startswith("Lib/site-packages/")}
        self.assertEqual(packages, {"lark", "lark-1.3.1.dist-info", "openpyxl", "openpyxl-3.1.5.dist-info", "et_xmlfile",
                                    "et_xmlfile-2.0.0.dist-info", "pypdfium2", "pypdfium2-5.15.2.dist-info",
                                    "pypdfium2_raw", "pypdfium2_cfg"})
        self.assertFalse([f for f in python if "__pycache__" in f or f.endswith("direct_url.json")])
        self.assertEqual((athena / "python" / "python311._pth").read_bytes(),
                         b"Lib\r\nLib\\site-packages\r\nDLLs\r\n..\\app\\reader\r\n..\\app\\compiler\r\n..\\app\\vcl\r\n"
                         b"import site\r\n")

        self.assertEqual({f[len("tesseract/"):] for f in files if f.startswith("tesseract/")},
                         {"tesseract.exe", "libtesseract-5.dll", "libleptonica-6.dll", "zlib1.dll", "libstdc++-6.dll",
                          "libarchive-13.dll", "tessdata/eng.traineddata", "tessdata/hin.traineddata",
                          "tessdata/osd.traineddata", "tessdata/configs/tsv", "tessdata/configs/hocr",
                          "tessdata/tessconfigs/batch"})
        self.assertEqual(manifest["fromWindows"], {"python": ["kernel32.dll", "version.dll"],
                                                   "tesseract": ["kernel32.dll", "msvcrt.dll"]})
        head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        self.assertEqual((manifest["commit"], manifest["rapidocr"], manifest["languages"]), (head, False, ["eng", "hin", "osd"]))
        sys.path.insert(0, str(ROOT / "reader"))
        import cv_service
        self.assertEqual(manifest["api"], cv_service.API)
        self.assertEqual((manifest["python"], manifest["tesseract"], manifest["leptonica"]), VERSIONS)
        licences = {f[len("licences/"):] for f in files if f.startswith("licences/")}
        self.assertTrue({"NOTICE.txt", "python-LICENSE.txt", "lark-MIT.txt", "openpyxl-MIT.txt", "et_xmlfile-MIT.txt",
                         "tesseract-LICENSE.txt", "pypdfium2/LICENSES/Apache-2.0.txt"} <= licences, licences)
        self.assertIn(head, (athena / "licences" / "NOTICE.txt").read_text(encoding="utf-8"))

    def test_the_app_is_the_commit_and_nothing_private(self):
        manifest = self.build()
        app = sorted(e["path"][len("app/"):] for e in manifest["entries"] if e["path"].startswith("app/"))
        allowed = ("compiler/", "reader/", "vcl/", "blueforce/", "vba/ForgeLib.bas", "data/library.json", "data/domain/",
                   "data/templates/")
        self.assertEqual([p for p in app if not p.startswith(allowed)], [])
        for never in ("samples/", "tests/", "docs/", "data/verified", "data/eval", "__pycache__"):
            self.assertEqual([p for p in app if never in p], [], never)
        for needed in ("reader/cv_service.py", "reader/cv_text.py", "compiler/athena_fill.py", "compiler/resources.py",
                       "vcl/grammar.lark", "vcl/semantics.py", "data/templates/bf_cv_template.docx",
                       "blueforce/athena_start.mjs"):   # the start module BlueForce's launcher loads (KB-2, D182)
            self.assertIn(needed, app)
        for name in ("reader/cv_service.py", "data/templates/bf_cv_template.docx"):
            committed = subprocess.run(["git", "-C", str(ROOT), "show", f"HEAD:{name}"], capture_output=True).stdout
            self.assertEqual((self.out / "athena" / "app" / name).read_bytes(), committed, name)

    def test_a_changed_install_is_never_copied(self):
        put(self.python / "Lib" / "site-packages" / "lark" / "__init__.py", b"# changed after it was installed")
        with self.assertRaisesRegex(bc.Refused, "does not match its RECORD"):
            self.build()
        self.assertFalse(self.out.exists() and any(self.out.iterdir()))

    def test_a_record_must_stay_in_site_packages_and_hash_its_files(self):
        record = self.python / "Lib" / "site-packages" / "et_xmlfile-2.0.0.dist-info" / "RECORD"
        kept = record.read_bytes()
        for line, why in ((b"et_xmlfile/../../../evil.py,sha256=AAAA,1\n", "outside site-packages"),
                          (b"C:/evil.py,sha256=AAAA,1\n", "outside site-packages"),
                          (b"et_xmlfile/__init__.py,,\n", "no hash"),
                          (b"et_xmlfile\\..\\..\\evil.py,sha256=AAAA,1\n", "never writes"),
                          (b",sha256=AAAA,1\n", "never writes")):
            record.write_bytes(kept + line)
            with self.assertRaisesRegex(bc.Refused, why):
                self.build()
        self.assertFalse(self.out.exists() and any(self.out.iterdir()))

    def test_a_copy_that_needs_more_than_windows_is_refused(self):
        put(self.tesseract / "libleptonica-6.dll", fake_pe(["zlib1.dll", "VCRUNTIME140.dll"]))
        with self.assertRaisesRegex(bc.Refused, "Tesseract needs vcruntime140.dll"):
            self.build()
        put(self.tesseract / "libleptonica-6.dll", fake_pe(["zlib1.dll"]))
        put(self.python / "DLLs" / "libssl-3.dll", fake_pe(["MSVCP140.dll"]))
        with self.assertRaisesRegex(bc.Refused, "Python needs msvcp140.dll"):
            self.build()
        self.assertFalse(self.out.exists() and any(self.out.iterdir()))

    def test_what_the_reader_needs_must_be_there(self):
        (self.tesseract / "tessdata" / "configs" / "tsv").unlink()
        with self.assertRaisesRegex(bc.Refused, "configs/tsv"):
            self.build()
        put(self.tesseract / "tessdata" / "configs" / "tsv")
        (self.tesseract / "tessdata" / "hin.traineddata").unlink()
        with self.assertRaisesRegex(bc.Refused, "hin"):
            self.build()
        (self.python / "Lib" / "site-packages" / "openpyxl-3.1.5.dist-info" / "RECORD").rename(self.temp / "RECORD")
        put(self.tesseract / "tessdata" / "hin.traineddata")
        with self.assertRaisesRegex(bc.Refused, "openpyxl"):
            self.build()
        (self.temp / "RECORD").rename(self.python / "Lib" / "site-packages" / "openpyxl-3.1.5.dist-info" / "RECORD")
        (self.tesseract / "doc" / "AUTHORS").unlink()
        with self.assertRaisesRegex(bc.Refused, "AUTHORS"):
            self.build()

    def test_never_into_the_repo_and_never_over_a_folder(self):
        for inside in (ROOT, ROOT / "reader", ROOT / "docs" / "athena"):
            with self.assertRaisesRegex(bc.Refused, "inside the repo"):
                bc.check_out(inside)
        if os.name == "nt":   # the same folders written another way
            with self.assertRaisesRegex(bc.Refused, "inside the repo"):
                bc.check_out("\\\\?\\" + str(ROOT / "reader" / "new-folder"))
        under_build = ROOT / "build" / f"component-test-{uuid.uuid4().hex}"
        self.assertEqual(bc.check_out(under_build), under_build.resolve())
        self.assertFalse(under_build.exists())
        put(self.out / "something.txt")
        with self.assertRaisesRegex(bc.Refused, "not empty"):
            self.build()
        self.assertEqual(listed(self.out), {"something.txt"})
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            self.assertEqual(bc.main(["--out", str(self.out), "--python", str(self.python),
                                      "--tesseract", str(self.tesseract)]), 1)
        self.assertIn("is not empty", said.getvalue())


class CheckHelpers(unittest.TestCase):
    def test_a_changed_missing_or_added_file_is_seen(self):
        with tempfile.TemporaryDirectory() as temp:
            athena = Path(temp) / "athena"
            put(athena / "a.txt", b"one")
            put(athena / "MANIFEST.json", b"{}")
            manifest = {"entries": [{"path": "a.txt", "sha256": hashlib.sha256(b"one").hexdigest()}]}
            self.assertEqual(cc.matches(athena, manifest), ([], []))
            put(athena / "a.txt", b"two")
            put(athena / "b.txt")
            self.assertEqual(cc.matches(athena, manifest), (["a.txt"], ["b.txt"]))
            (athena / "a.txt").unlink()
            self.assertEqual(cc.matches(athena, manifest), (["a.txt"], ["b.txt"]))
            self.assertTrue(cc.under(athena / "b.txt", athena))
            self.assertFalse(cc.under(Path(temp) / "athena-other" / "b.txt", athena))

    def test_a_port_that_does_not_speak_http_is_not_the_service(self):
        import socket
        import threading
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)

        def babble():
            connection, _ = listener.accept()
            connection.recv(1024)
            connection.sendall(b"not http at all\r\n")
            connection.close()

        thread = threading.Thread(target=babble, daemon=True)
        thread.start()
        try:
            self.assertIsNone(cc.ask(listener.getsockname()[1]))
        finally:
            thread.join(timeout=10)
            listener.close()
        self.assertIsNone(cc.ask(cc.free_port()))   # nothing at all on the port

    def test_a_file_missing_from_the_commit_is_said_plainly(self):
        if subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True).returncode:
            self.skipTest("not a git checkout")
        head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True,
                              text=True).stdout.strip()
        self.assertTrue(cc.committed(head, "tests/test_component_build.py"))
        with self.assertRaisesRegex(cc.NotInCommit, "not in commit"):
            cc.committed(head, "tests/no_such_test.py")

    def test_the_hidden_environment(self):
        with tempfile.TemporaryDirectory() as temp:
            env = cc.hidden_env(Path(temp))
            self.assertEqual(sorted(p.name for p in Path(temp).iterdir()), ["empty-localappdata", "empty-tessdata", "tmp"])
        self.assertNotIn("TESSERACT_EXE", env)
        self.assertEqual(env["TESSDATA_PREFIX"], str(Path(temp) / "empty-tessdata"))
        self.assertEqual(env["PATH"], str(Path(env["SystemRoot"]) / "System32"))
        self.assertEqual(env["PYTHONHOME"], sys.base_prefix)   # traps the copy must ignore
        self.assertEqual(env["LOCALAPPDATA"], str(Path(temp) / "empty-localappdata"))


class OwnTesseract(unittest.TestCase):
    def test_the_runtime_uses_its_own_tesseract(self):
        with tempfile.TemporaryDirectory() as temp:
            athena = Path(temp) / "athena"
            put(athena / "python" / "python.exe")
            put(athena / "tesseract" / "tesseract.exe")
            other = Path(temp) / "elsewhere" / "tesseract.exe"
            put(other)
            env = {"PATH": str(Path(temp) / "nothing"), "LOCALAPPDATA": str(Path(temp) / "nothing")}
            with mock.patch.dict(os.environ, env, clear=True), \
                    mock.patch.object(sys, "executable", str(athena / "python" / "python.exe")):
                self.assertIsNone(cv_text.own_tesseract())   # no MANIFEST.json: not the runtime
                put(athena / "MANIFEST.json", b"{}")   # someone else's manifest
                self.assertIsNone(cv_text.own_tesseract())
                self.assertNotEqual(cv_text.find_tesseract(), str(athena / "tesseract" / "tesseract.exe"))
                put(athena / "MANIFEST.json", RUNTIME)
                own = str(athena / "tesseract" / "tesseract.exe")
                self.assertEqual(cv_text.find_tesseract(), own)
                self.assertEqual(cv_text._own_data(own), ["--tessdata-dir", str(athena / "tesseract" / "tessdata")])
                self.assertEqual(cv_text._own_data(str(other)), [])   # another Tesseract keeps its own ways
                os.environ["TESSERACT_EXE"] = str(other)
                self.assertEqual(cv_text.find_tesseract(), str(other))   # the launcher may still name one

    def test_no_data_is_kept_inside_the_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            athena = Path(temp) / "athena"
            put(athena / "MANIFEST.json", RUNTIME)
            with mock.patch.object(cv_read, "REPO", athena / "app"):
                for inside in (athena / "data", athena, athena / "app" / "reader" / "out"):
                    with self.assertRaises(SystemExit):
                        cv_read.outside_repo(inside)
                self.assertEqual(cv_read.outside_repo(Path(temp) / "ATHENA-data"), (Path(temp) / "ATHENA-data").resolve())
                (athena / "MANIFEST.json").unlink()   # a checkout's parent folder is not the runtime
                self.assertEqual(cv_read.outside_repo(athena / "data"), (athena / "data").resolve())


if __name__ == "__main__":
    unittest.main()
