"""ATHENA against the real Claude Code CLI, installed and signed out (D147, as D80 did for Codex). Skipped unless
ATHENA_LIVE_CLAUDE=1.

The Windows CI job in .github/workflows/build-exe.yml installs the pinned Claude Code CLI with npm (so it is
claude.cmd, as on Boss's PC) and runs this file. Each test points Claude Code at an empty settings folder
(CLAUDE_CONFIG_DIR) with no API key, so it is signed out even on a PC where someone is signed in: nothing is sent to
Anthropic and no account is needed."""
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "compiler"))
sys.path.insert(0, str(ROOT / "app"))
from athena_ai import AiError, ClaudeAI  # noqa: E402
from athena_controller import SIGN_IN, plain_error  # noqa: E402

LIVE = os.environ.get("ATHENA_LIVE_CLAUDE") == "1"
REQUEST = [{"role": "user", "text": "In the Orders sheet, sort the rows by Order Date, newest first."}]


@unittest.skipUnless(LIVE, "set ATHENA_LIVE_CLAUDE=1 with the Claude Code CLI installed")
class LiveClaude(unittest.TestCase):
    def setUp(self):
        empty = tempfile.mkdtemp(prefix="athena no account ")
        env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
        patcher = mock.patch.dict(os.environ, dict(env, CLAUDE_CONFIG_DIR=empty), clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def claude(self):
        work = Path(tempfile.mkdtemp(prefix="athena live ")) / "claude"   # a space, as in "Documents\ATHENA"
        return ClaudeAI(work, (ROOT / "vcl" / "orchestrator_prompt.txt").read_text(encoding="utf-8"))

    def test_it_is_found(self):
        program = self.claude().program()
        print(f"\nClaude Code found at {program}")
        self.assertIn(Path(program).name.lower(), ("claude.cmd", "claude.exe") if os.name == "nt" else ("claude",))
        self.assertEqual(Path(program), Path(shutil.which("claude")))

    def test_every_flag_is_known(self):
        self.assertEqual(self.claude().check(), [])

    def test_signed_out_is_seen_at_once(self):
        ai = self.claude()
        self.assertEqual(ai.signed_in(), (False, "loggedIn: false"))
        began = time.monotonic()
        with self.assertRaises(AiError) as caught:
            ai.ask(REQUEST)
        self.assertLess(time.monotonic() - began, 60)
        self.assertEqual(str(caught.exception), "Claude Code is not signed in (`claude auth status` says: "
                                                "loggedIn: false)")
        self.assertEqual(plain_error(str(caught.exception))[0], SIGN_IN)

    def test_its_own_reply_when_signed_out_is_read(self):   # the whole command line runs, and its answer is read
        ai = self.claude()
        ai.signed_in_seen = True   # skip the first look, as if the person signed out after it
        began = time.monotonic()
        with self.assertRaises(AiError) as caught:
            ai.ask(REQUEST)
        self.assertLess(time.monotonic() - began, 60)
        self.assertRegex(str(caught.exception), r"^Claude Code is not signed in \(it says: .*[Nn]ot logged in")
        self.assertEqual(plain_error(str(caught.exception))[0], SIGN_IN)


if __name__ == "__main__":
    unittest.main()
