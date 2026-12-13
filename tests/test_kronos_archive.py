"""D171. Only temporary drives, a loopback server and invented workbook bytes."""
import functools
import hashlib
import http.client
import importlib.util
import io
import json
import os
import re
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "compiler"))
import kronos_archive as archive
import kronos_drive as drive
import kronos_engine as engine

spec = importlib.util.spec_from_file_location("offline_server", ROOT / "packaging/offline/server/serve.py")
serve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(serve)


def workbook(label):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as book:
        book.writestr("xl/workbook.xml", label)
        book.writestr("[Content_Types].xml", "test")
    return buf.getvalue()


BEFORE = workbook("before")
AFTER = workbook("after")


def body(name=None, **extra):
    run = {"kind": "Made a changed copy of a workbook" if name else "Saved the macro",
           "request": "invented", "recipe": "test", "files": [name] if name else [],
           "title": "Test", "when": "2026-12-13"}
    meta = {"run": run, "originalSize": len(BEFORE) if name else 0, "changes": {"cells": 2} if name else None,
            "macro": "" if name else "Sub Example()\r\nEnd Sub\r\n"}
    meta.update(extra)
    return json.dumps(meta).encode() + b"\n" + (BEFORE + AFTER if name else b"")


class Storage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name)
        self.root = self.parent / "storage test"
        drive.init(self.root)
        self.work = self.root / "work"

    def test_desktop_default_and_explicit_drive(self):
        with patch.dict(os.environ, KRONOS_DRIVE=""):
            self.assertEqual(engine.default_data_folder(), Path.home() / "Documents" / "KGC KRONOS")
        with patch.dict(os.environ, KRONOS_DRIVE=str(self.root)):
            self.assertEqual(engine.default_data_folder(), self.work)
        with self.assertRaises(ValueError):
            archive.work_folder("relative")
        with self.assertRaises(ValueError):
            archive.work_folder(self.parent)

    def test_pair_and_hashes_are_compatible_with_s1(self):
        for _ in range(2):
            archive.save(self.root, body("Example.XLSM"))
        _, _, counts, checks = drive.inspect(self.root)
        self.assertEqual((counts["runs"], counts["workbook changes"], checks["integrity"]), (2, 2, 0))
        for file in self.work.glob("runs/*/run.json"):
            run = json.loads(file.read_text())
            folder = self.work / run["book"]
            self.assertEqual((folder / "original.xlsm").read_bytes(), BEFORE)
            self.assertEqual((folder / "changed.xlsm").read_bytes(), AFTER)
            self.assertEqual(json.loads((folder / "changes.json").read_text())["changes"], {"cells": 2})

    def test_no_overwrite_even_on_collision(self):
        with patch.object(archive, "datetime") as clock, patch.object(archive.secrets, "token_hex", return_value="abc"):
            clock.now.return_value.strftime.return_value = "20261213-000000"
            archive.save(self.root, body())
            with self.assertRaises(FileExistsError):
                archive.save(self.root, body(macro="changed"))
        self.assertTrue(next(self.work.glob("runs/*/macro.bas")).read_bytes().startswith(b"Sub Example"))

    def test_bad_payloads_do_not_create_records(self):
        for data in [body("../a.xlsx"), body(r"C:\a.xlsx"), body("a.xlsx:ads"), body("a.exe"),
                     body("a.xlsx", originalSize=-1), body("a.xlsx", originalSize=0), body("a.xlsx")[:-40],
                     body(path="escape"), body() + b"extra", b"{}", b"[]\n"]:
            with self.assertRaises((ValueError, zipfile.BadZipFile)):
                archive.save(self.root, data)
        self.assertFalse(list((self.work / "runs").iterdir()))
        self.assertFalse(list((self.work / "books").iterdir()))

    def test_reject_existing_git_group(self):
        group = self.work / "books" / ("book-" + hashlib.sha256(b"a.xlsx").hexdigest()[:20])
        (group / ".git").mkdir(parents=True)
        with self.assertRaises(ValueError):
            archive.save(self.root, body("a.xlsx"))

    @unittest.skipUnless(os.name == "nt", "Windows junction")
    def test_windows_group_junction(self):
        group = self.work / "books" / ("book-" + hashlib.sha256(b"a.xlsx").hexdigest()[:20])
        outside = self.parent / "outside"
        outside.mkdir()
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(group), str(outside)],
                       capture_output=True, check=True)
        with self.assertRaises(ValueError):
            archive.save(self.root, body("a.xlsx"))
        self.assertFalse(list(outside.iterdir()))


class LocalServer(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "storage"
        drive.init(self.root)
        self.page = ROOT / "web"
        handler = functools.partial(serve.Handler, directory=str(self.page))
        self.server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
        self.addCleanup(self.server.server_close)
        self.port = self.server.server_address[1]
        self.host = f"localhost:{self.port}"
        with patch.object(serve, "ROOT", str(self.page)), patch.object(sys, "path", sys.path.copy()):
            serve.configure(self.server, self.root)
        port = patch.object(serve, "PORT", self.port)
        port.start()
        self.addCleanup(port.stop)
        self.headers = {"Host": self.host, "Origin": "http://" + self.host, "X-Kronos-Save": self.server.token,
                        "Content-Type": "application/octet-stream"}
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(self.server.shutdown)

    def request(self, path="/api/history", data=None, **headers):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            connection.request("GET" if data is None else "POST", path, data, {**self.headers, **headers})
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()

    def test_local_save_and_no_readback(self):
        status, page = self.request("/")
        self.assertEqual(status, 200)
        token = re.search(rb'name="kronos-drive" content="([a-f0-9]+)"', page)[1].decode()
        self.assertEqual(token, self.server.token)
        self.assertEqual(self.request(data=body("test.xlsx"))[0], 201)
        self.assertEqual(self.request("/api/history")[0], 404)
        self.assertEqual(self.request("/work/runs/")[0], 404)
        self.assertEqual(self.request("/app.js")[0], 200)
        self.assertEqual(drive.inspect(self.root)[2]["runs"], 1)

    def test_reject_foreign_origin_host_token_type_and_path(self):
        for key, value in [("Origin", "null"), ("Origin", "http://localhost:9999"), ("Host", "other.invalid"),
                           ("X-Kronos-Save", "wrong"), ("Content-Type", "text/plain")]:
            self.assertEqual(self.request(data=body(), **{key: value})[0], 403)
        self.assertEqual(self.request("/api/history?file=x", body())[0], 404)
        self.assertEqual(self.request(data=b"bad")[0], 400)
        self.assertEqual(self.request(data=b"", **{"Content-Length": str(archive.MAX_BODY + 1)})[0], 413)
        self.assertFalse(list((self.root / "work/runs").iterdir()))

    def test_opt_out_keeps_static_page_and_refuses_post(self):
        serve.configure(self.server, None)
        self.assertEqual(self.request("/")[1], (self.page / "index.html").read_bytes())
        self.assertEqual(self.request(data=body())[0], 404)

    def test_cannot_serve_work_folder(self):
        with patch.object(serve, "ROOT", str(self.root / "work")), patch.object(sys, "path", sys.path.copy()):
            with self.assertRaises(ValueError):
                serve.configure(self.server, self.root)
