"""The Claude Code adapter against a real process (D147, as D80 did for Codex): a stand-in `claude` program, started
the way the real one is.

On Windows npm starts Claude Code as claude.cmd, which starts claude.exe; the stand-in copies that: claude.cmd starts
Python, which starts a second process, so stopping it must stop the whole tree. Nothing here needs Claude Code, a
network or an account; the Windows CI job runs this file too."""
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "compiler"))
from athena_ai import AiError, ClaudeAI  # noqa: E402

WINDOWS = os.name == "nt"

STAND_IN = textwrap.dedent('''
    import json, os, subprocess, sys, time
    from pathlib import Path
    here = Path(__file__).resolve().parent
    mode = (here / "mode.txt").read_text().strip()
    args = sys.argv[1:]

    def say(item):
        sys.stdout.write(json.dumps(item) + "\\n")
        sys.stdout.flush()

    if args[:1] == ["--child"]:   # what claude.exe is to claude.cmd on Windows: the process that does the work
        time.sleep(600)
        sys.exit(0)
    if args[:2] == ["auth", "status"]:   # Claude Code 2.1.337 answers in JSON, exit code 1 when signed out
        signed_in = mode != "signed_out"
        say({"loggedIn": signed_in, "authMethod": "claude.ai" if signed_in else "none", "apiProvider": "firstParty",
             **({"subscriptionType": "pro"} if signed_in else {})})
        sys.exit(0 if signed_in else 1)
    if args[:1] != ["-p"]:
        sys.exit(2)
    with open(here / "calls.txt", "a") as f:
        f.write(" ".join(args) + "\\n")
    message = sys.stdin.buffer.read()
    say({"type": "system", "subtype": "init", "session_id": "s1", "tools": []})
    if mode == "reply":
        text = "got %d bytes, ending %r" % (len(message), message[-12:].decode())
        say({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}})
        say({"type": "result", "subtype": "success", "is_error": False, "result": text})
        sys.exit(0)
    if mode == "said_signed_out":   # what 2.1.337 says when nobody is signed in
        said = "Not logged in \\u00b7 Please run /login"
        say({"type": "result", "subtype": "success", "is_error": True, "result": said})
        sys.exit(1)
    if os.name == "nt":   # a child that keeps running unless the whole tree is stopped
        child = subprocess.Popen([sys.executable, __file__, "--child"])
        (here / "child.txt").write_text(str(child.pid))
    if mode == "offline":   # what 2.1.337 prints with no connection, about 1.6 s in; then it retries for minutes
        time.sleep(1)
        say({"type": "system", "subtype": "api_retry", "attempt": 1, "max_retries": 10, "retry_delay_ms": 600,
             "error_status": None, "error": "unknown", "session_id": "s1"})
    time.sleep(600)
''')


def running(pid):
    """Is a Windows process with this pid still running? (os.kill would stop it on Windows.)"""
    found = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, check=False)
    return str(pid) in found.stdout


class RealProcess(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="athena claude "))   # a space, as in "Documents\ATHENA"
        (self.dir / "stand_in.py").write_text(STAND_IN, encoding="utf-8")
        if WINDOWS:
            self.program = self.dir / "claude.cmd"
            self.program.write_text(f'@"{sys.executable}" "%~dp0stand_in.py" %*\r\n', encoding="ascii")
        else:
            self.program = self.dir / "claude"
            self.program.write_text(f"#!{sys.executable}\n" + STAND_IN, encoding="utf-8")
            self.program.chmod(0o755)
            (self.dir / "stand_in.py").unlink()
        self.work = self.dir / "work folder"

    def tearDown(self):
        child = self.dir / "child.txt"
        if WINDOWS and child.exists():   # never leave a stand-in running, even when a test fails: by its PID only
            subprocess.run(["taskkill", "/F", "/T", "/PID", child.read_text().strip()], capture_output=True,
                           check=False)

    def claude(self, mode, timeout=120):
        (self.dir / "mode.txt").write_text(mode, encoding="ascii")
        return ClaudeAI(self.work, "THE PROMPT " * 20000, timeout=timeout, which=lambda name: str(self.program))

    def calls(self):
        path = self.dir / "calls.txt"
        return path.read_text().splitlines() if path.exists() else []

    def assert_child_stopped(self):
        if WINDOWS:
            pid = int((self.dir / "child.txt").read_text())
            for _ in range(50):
                if not running(pid):
                    break
                time.sleep(0.2)
            self.assertFalse(running(pid), "the stand-in's child process is still running")

    def test_a_reply(self):   # about 200 KB on stdin: more than any pipe holds, so it must be fed as Claude Code reads
        ai = self.claude("reply")
        reply = ai.ask([{"role": "user", "text": "Sort the Orders sheet by date."}])
        self.assertRegex(reply, r"^got 2\d{5} bytes, ending '.*by date\.\\n'$")
        (call,) = self.calls()
        self.assertIn("--tools  --no-session-persistence", call)   # the empty tools list arrived as one argument
        self.assertEqual(ai.signed_in(), (True, "signed in (claude.ai, pro)"))

    def test_signed_out(self):
        ai = self.claude("signed_out")
        self.assertEqual(ai.signed_in(), (False, "loggedIn: false"))
        with self.assertRaisesRegex(AiError, "not signed in"):
            ai.ping()
        self.assertEqual(self.calls(), [])   # `claude -p` never started

    def test_a_reply_that_says_signed_out(self):
        ai = self.claude("said_signed_out")
        with self.assertRaisesRegex(AiError, r"^Claude Code is not signed in \(it says: Not logged in · Please run "
                                             r"/login\); run `claude auth login`$"):
            ai.ping()

    def test_offline_stops_at_once(self):
        ai = self.claude("offline")
        began = time.monotonic()
        with self.assertRaisesRegex(AiError, r"^Claude Code can't reach Anthropic's servers: it is retrying with no "
                                             r"connection$"):
            ai.ping()
        self.assertLess(time.monotonic() - began, 30)
        self.assert_child_stopped()

    def test_the_time_limit(self):
        ai = self.claude("hang", timeout=3)
        began = time.monotonic()
        with self.assertRaisesRegex(AiError, "^Claude Code gave no reply within 3 seconds$"):
            ai.ping()
        self.assertLess(time.monotonic() - began, 30)
        self.assert_child_stopped()

    def test_cancel(self):   # the window's Cancel, from another thread
        ai = self.claude("hang")
        threading.Timer(2, ai.cancel).start()
        began = time.monotonic()
        with self.assertRaisesRegex(AiError, "^cancelled$"):
            ai.ping()
        self.assertLess(time.monotonic() - began, 30)
        self.assert_child_stopped()


if __name__ == "__main__":
    unittest.main()
