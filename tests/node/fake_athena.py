"""A stand-in for ATHENA's CV service in the start module's tests (tests/node/athena_start.test.mjs, D182).

The tests copy it into a temp athena/app/reader/cv_service.py, and blueforce/athena_start.mjs starts it as it starts the
real one. It takes the real one's options, refuses a call without the key from --token-file (401), and answers /health
with what the tests need to see: its process, its folder, its arguments and which of the four hidden variables reached
it. It prints a line to stdout and one to stderr, so the tests see both reach the log. FAKE_ATHENA sets what it does:
slow (waits before it listens), wrong-api (API 3), exit (ends at once with code 3) or never-healthy (/health always
503). POST /fill/docx answers about 2.7 MB, the same bytes every time; any other POST says what it was sent. Nothing is
read from disk but the key, and nothing is kept but fake.pid in its folder. FAKE_ATHENA_PID makes /health name another
process. FAKE_ATHENA_TEST_PID names the test process: the fake ends when it has ended, so a test that fails half-way,
or a test run that is stopped, leaves no fake running.
"""
import argparse
import base64
import hashlib
import hmac
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HIDDEN = ("PYTHONHOME", "PYTHONPATH", "TESSDATA_PREFIX", "TESSERACT_EXE")


def end_with_the_tests():
    """Ends this fake once the test process (FAKE_ATHENA_TEST_PID) has ended. Never os.kill on Windows: there it ends
    the program it names."""
    pid = int(os.environ.get("FAKE_ATHENA_TEST_PID") or 0)
    if pid <= 0:
        return
    if sys.platform == "win32":
        import ctypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.OpenProcess.argtypes = (ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32)
        kernel32.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
        handle = kernel32.OpenProcess(0x00100000, False, pid)   # SYNCHRONIZE
        if not handle:
            os._exit(0)

        def wait():
            kernel32.WaitForSingleObject(handle, 0xFFFFFFFF)
    else:
        def wait():
            while True:
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    return
                except PermissionError:
                    pass
                time.sleep(0.5)

    def watch():
        wait()
        os._exit(0)
    threading.Thread(target=watch, daemon=True).start()


def main():
    parser = argparse.ArgumentParser()
    for name in ("--data", "--port", "--token-file", "--parent-pid", "--checked", "--lang", "--max-pages", "--second"):
        parser.add_argument(name)
    parser.add_argument("--root", action="append", default=[])
    parser.add_argument("--allow-origin", action="append", default=[])
    args = parser.parse_args()
    behaviour = os.environ.get("FAKE_ATHENA", "")
    end_with_the_tests()
    print("fake ATHENA is starting", flush=True)
    print("fake ATHENA writes to stderr too", file=sys.stderr, flush=True)
    with open("fake.pid", "w", encoding="ascii") as out:   # in its folder: the data folder
        out.write(str(os.getpid()))
    if behaviour == "exit":
        sys.exit(3)
    if behaviour == "slow":
        time.sleep(1.5)
    token = None
    if args.token_file:
        with open(args.token_file, encoding="utf-8") as given:
            token = given.read().strip()
    seen = {"argv": sys.argv[1:], "cwd": os.getcwd(), "hidden": sorted(n for n in os.environ if n.upper() in HIDDEN)}
    big = base64.b64encode(b"".join(hashlib.sha256(i.to_bytes(4, "big")).digest() for i in range(62500))).decode()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *values):
            pass

        def send(self, status, value):
            body = json.dumps(value).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def allowed(self):
            if token is not None and not hmac.compare_digest(self.headers.get("X-Reader-Token", ""), token):
                self.send(401, {"error": "The X-Reader-Token is missing or wrong."})
                return False
            return True

        def do_GET(self):
            if not self.allowed():
                return
            if self.path != "/health":
                return self.send(404, {"error": "Not found."})
            if behaviour == "never-healthy":
                return self.send(503, {"error": "Not yet."})
            self.send(200, {"ok": True, "api": 3 if behaviour == "wrong-api" else 4, "engine": "fake ATHENA",
                            "pid": int(os.environ.get("FAKE_ATHENA_PID") or os.getpid()), "commit": None, "abilities": ["cv-reading"], "seen": seen})

        def do_POST(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if not self.allowed():
                return
            if self.path == "/fill/docx":
                return self.send(200, {"data": big})
            self.send(200, {"path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()},
                            "length": len(body), "sha256": hashlib.sha256(body).hexdigest()})

    server = ThreadingHTTPServer(("127.0.0.1", int(args.port)), Handler)
    server.daemon_threads = True
    print(f"fake ATHENA is listening on {server.server_address[1]}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
