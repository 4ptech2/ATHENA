"""The AI adapters of the KGC KRONOS engine (item 5 Phase 1, D68, D72; Claude Code since D147).

Each adapter answers one question: ask(conversation) -> the AI's reply text. A conversation is a
list of {"role": "user" | "assistant", "text": ...}, oldest first, and every call sends all of
it, so nothing depends on the AI remembering an earlier call. ask_meaning(message) sends one finished
message instead, with no Orchestrator prompt: the meaning check, whose message the engine writes (D175).

  FakeAI    the tests' AI: replies from a script, and keeps every conversation it was sent
  ClaudeAI  the Claude Code CLI (`claude -p`), signed in with the person's Claude account

Claude Code gets the Orchestrator prompt and the conversation as one message on stdin: the prompt is
about 48 KB, too long for a Windows command line. It runs in an empty working folder of KRONOS's data
folder with no tools at all (`--tools ""`), so it can only answer in text; `--safe-mode` and
`--strict-mcp-config` leave out the person's own CLAUDE.md files, plugins, hooks and MCP servers, so
every PC gets the same answer; `--no-session-persistence` keeps Claude Code from storing its own copy
of the conversation (KRONOS keeps the run); `--permission-prompts none` refuses anything that would
ask. The reply comes back on stdout as stream-json: one JSON object a line, the last of type "result".
The command line is a setting, because Claude Code's flags may change.

Checked against the real Claude Code CLI 2.1.337 on Windows (D147): every flag is in `claude --help`,
and the prompt on stdin works. What it does that KRONOS must handle:
  - Signed out, it stops at once (exit code 1, a "result" that says "Not logged in"), and
    `claude auth status` answers at once in JSON ("loggedIn": false, exit code 1), so KRONOS asks first.
  - When it can't reach Anthropic (no network, or a firewall or proxy blocks it), it retries up to ten
    times for minutes and prints nothing in the single-result JSON. In stream-json it reports each try
    at once, {"type": "system", "subtype": "api_retry", "error_status": null}: a retry with no HTTP
    status means no connection at all, so KRONOS stops it at the first one (1.6 s in the test).
On Windows the npm install starts Claude Code as claude.cmd, which starts claude.exe: stopping it means
stopping that whole tree (taskkill /T), or claude.exe keeps running. KRONOS stops only the process it
started, by its number, never by name: the Claude desktop app runs programs called claude.exe too.

Both adapters can be cancelled from another thread (the window's Cancel, D74): cancel() stops the
call in progress, which then raises AiError("cancelled"), and reset() makes the adapter ready again.
"""
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path


class AiError(Exception):
    """The AI gave no reply: not installed, not signed in, too slow, or it failed."""


class FakeAI:
    """Replies from a script, in order. Every conversation it was sent is kept in `seen`, and every meaning
    check's message in `checked`; both take the next reply. A reply may be text, an exception to raise, or a
    function of the conversation or message (for the cancel tests)."""

    name = "fake"

    def __init__(self, replies):
        self.replies = list(replies)
        self.seen, self.checked = [], []
        self.cancel_event = threading.Event()

    def ask(self, conversation):
        if self.cancel_event.is_set():
            raise AiError("cancelled")
        self.seen.append([dict(m) for m in conversation])
        return self._next(conversation)

    def ask_meaning(self, message):
        if self.cancel_event.is_set():
            raise AiError("cancelled")
        self.checked.append(message)
        return self._next(message)

    def _next(self, sent):
        used = len(self.seen) + len(self.checked)
        if used > len(self.replies):
            raise AiError(f"the fake AI has only {len(self.replies)} replies")
        reply = self.replies[used - 1]
        if isinstance(reply, Exception):
            raise reply
        return reply(sent) if callable(reply) else reply

    def ping(self):
        return "OK"

    def cancel(self):
        self.cancel_event.set()

    def reset(self):
        self.cancel_event.clear()


# The message goes in on stdin; the reply comes back on stdout as stream-json (checked against 2.1.337, D147).
CLAUDE_COMMAND = ["claude", "-p", "--output-format", "stream-json", "--verbose", "--tools", "",
                  "--no-session-persistence", "--safe-mode", "--strict-mcp-config", "--disable-slash-commands",
                  "--permission-prompts", "none"]
PING_MESSAGE = "Reply with the single word OK. Do nothing else."
CHECK_TIMEOUT = 30   # seconds: `claude --help` and `claude auth status` answer at once, so a slow one is a problem
CLAUDE_TIMEOUT = 300   # seconds: a spec of about 50 lines can take a few minutes
CREATE_NO_WINDOW = 0x08000000   # Windows: the Claude Code process opens no console window
NOT_SIGNED_IN = "not logged in"   # what Claude Code's reply says when nobody is signed in (2.1.337)
POLL = 0.1        # seconds between looks at a running Claude Code
STOP_WAIT = 10    # seconds to wait for a stopped Claude Code, and for its pipes to close


def taskkill(pid):
    """Windows: stop a process and every process it started (claude.cmd and claude.exe)."""
    program = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "taskkill.exe"
    subprocess.run([str(program), "/F", "/T", "/PID", str(pid)], stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW,
                   timeout=STOP_WAIT, check=False)


def render(prompt, conversation):
    """The one message the AI reads: the Orchestrator prompt, then the conversation so far."""
    out = [prompt.rstrip("\n"), "", "CONVERSATION",
           "The user's messages and your earlier replies follow, oldest first. Reply to the last USER",
           "message, following every rule above.", ""]
    for message in conversation:
        out += ["===== USER =====" if message["role"] == "user" else "===== YOUR EARLIER REPLY =====",
                message["text"].rstrip("\n"), ""]
    return "\n".join(out)


class ClaudeAI:
    """The Claude Code CLI. In the tests, `popen` stands in for subprocess.Popen, `clock` for time.monotonic and
    `kill_tree` for taskkill."""

    name = "claude"

    def __init__(self, workdir, prompt, command=None, timeout=CLAUDE_TIMEOUT, popen=subprocess.Popen,
                 which=shutil.which, windows=None, clock=time.monotonic, kill_tree=taskkill):
        self.workdir = Path(workdir)
        self.prompt = prompt
        self.command = list(command or CLAUDE_COMMAND)
        self.timeout = timeout
        self.popen = popen
        self.which = which
        self.windows = os.name == "nt" if windows is None else windows
        self.clock = clock
        self.kill_tree = kill_tree
        self.cancel_event = threading.Event()
        self.signed_in_seen = False   # `claude auth status` said signed in once: not asked again

    def program(self):
        """The full path of the Claude Code program (on Windows this finds claude.cmd as well as claude.exe)."""
        found = self.which(self.command[0])
        if not found:
            raise AiError(f"Claude Code ({self.command[0]}) was not found: install it, run `claude auth login`, "
                          "and try again (docs/kronos-app-guide.md)")
        return found

    def _run(self, args, stdin=b"", timeout=None, watch=False):
        """Run Claude Code to the end, reading what it prints as it comes. It is stopped (the whole process tree
        on Windows) when the person cancels, when the time limit passes, and, with watch, at its first retry
        with no HTTP status: Claude Code can't reach Anthropic at all."""
        limit = timeout or self.timeout
        extra = {"creationflags": CREATE_NO_WINDOW} if self.windows else {}
        if self.cancel_event.is_set():
            raise AiError("cancelled")
        try:
            proc = self.popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              cwd=str(self.workdir), **extra)
        except OSError as exc:
            raise AiError(f"Claude Code could not start ({type(exc).__name__}: {exc})") from None
        out, err, offline = [], [], threading.Event()

        def feed():
            try:
                proc.stdin.write(stdin)
            except (OSError, ValueError):
                pass   # Claude Code stopped before it read everything: its exit code says why
            finally:
                try:
                    proc.stdin.close()
                except (OSError, ValueError):
                    pass

        def read(pipe, lines, watching):
            try:
                for line in iter(pipe.readline, b""):
                    lines.append(line)
                    if watching and no_connection(line):
                        offline.set()
            except (OSError, ValueError):
                pass   # the pipe closed because Claude Code was stopped

        threads = [threading.Thread(target=feed, daemon=True),
                   threading.Thread(target=read, args=(proc.stdout, out, watch), daemon=True),
                   threading.Thread(target=read, args=(proc.stderr, err, False), daemon=True)]
        for thread in threads:
            thread.start()
        deadline, why = self.clock() + limit, None
        while proc.poll() is None:
            why = ("cancelled" if self.cancel_event.is_set() else "offline" if offline.is_set()
                   else "slow" if self.clock() >= deadline else None)
            if why:
                self._stop(proc)
                break
            self.cancel_event.wait(POLL)   # Cancel wakes it at once
        for thread in threads:
            thread.join(STOP_WAIT)
        for pipe, reader in ((proc.stdout, threads[1]), (proc.stderr, threads[2])):
            if not reader.is_alive():   # closing a pipe a reader still waits on could wait too
                try:
                    pipe.close()
                except (OSError, ValueError):
                    pass
        if why == "cancelled" or self.cancel_event.is_set():
            raise AiError("cancelled")
        if why == "slow":
            raise AiError(f"Claude Code gave no reply within {limit} seconds")
        if why == "offline":
            said = [line.strip() for line in b"".join(err).decode("utf-8", "replace").splitlines() if line.strip()]
            raise AiError("Claude Code can't reach Anthropic's servers: it is retrying with no connection"
                          + (": " + " | ".join(said[-3:]) if said else ""))
        return subprocess.CompletedProcess(args, proc.returncode, b"".join(out), b"".join(err))

    def _stop(self, proc):
        """Stop Claude Code. On Windows claude.cmd starts claude.exe, so the whole tree goes."""
        if self.windows:
            try:
                self.kill_tree(proc.pid)
            except (OSError, subprocess.SubprocessError):
                pass   # proc.kill() below still stops the first process
        try:
            proc.kill()
        except OSError:
            pass
        try:
            proc.wait(STOP_WAIT)
        except subprocess.TimeoutExpired:
            pass

    def cancel(self):
        """Stop the call in progress (from another thread): it raises AiError("cancelled")."""
        self.cancel_event.set()

    def reset(self):
        self.cancel_event.clear()

    def ask(self, conversation):
        return self._exec(render(self.prompt, conversation))

    def ask_meaning(self, message):
        """The meaning check (D175): one finished message, the engine's, with the same command line and no
        Orchestrator prompt. Returns Claude's reply as it is; the engine reads the verdict."""
        return self._exec(message)

    def ping(self):
        """One cheap call, with the same command line and no Orchestrator prompt: is Claude Code installed and
        signed in? Returns its reply (the window's Test Claude, D77, D147)."""
        return self._exec(PING_MESSAGE)

    def signed_in(self):
        """`claude auth status`, which answers at once in JSON: (True, said) when someone is signed in,
        (False, said) when not, (None, said) when this Claude Code can't say. AiError when it won't run."""
        self.workdir.mkdir(parents=True, exist_ok=True)
        done = self._run([self.program(), "auth", "status"], timeout=CHECK_TIMEOUT)
        text = (done.stdout or b"").decode("utf-8", "replace")
        try:
            status = json.loads(text)
        except ValueError:
            status = None
        if isinstance(status, dict) and isinstance(status.get("loggedIn"), bool):
            if status["loggedIn"]:
                how = ", ".join(str(status[k]) for k in ("authMethod", "subscriptionType") if status.get(k))
                return True, f"signed in ({how})" if how else "signed in"
            return False, "loggedIn: false"
        lines = [line.strip() for line in (text + (done.stderr or b"").decode("utf-8", "replace")).splitlines()
                 if line.strip()]
        return None, " | ".join(lines[-3:]) or f"exit code {done.returncode}"

    def _exec(self, message):
        if not self.signed_in_seen:   # one quick look before the first call (D80, D147)
            state, said = self.signed_in()
            if state is False:
                raise AiError(f"Claude Code is not signed in (`claude auth status` says: {said})")
            self.signed_in_seen = state is True
        self.workdir.mkdir(parents=True, exist_ok=True)
        done = self._run([self.program()] + self.command[1:], message.encode("utf-8"), watch=True)
        result, texts = read_stream(done.stdout or b"")
        if result is not None and result.get("is_error"):
            said = str(result.get("result") or result.get("subtype") or "an error").strip()
            if NOT_SIGNED_IN in said.lower():
                self.signed_in_seen = False
                raise AiError(f"Claude Code is not signed in (it says: {said}); run `claude auth login`")
            raise AiError(f"Claude Code stopped with an error: {said}")
        if done.returncode != 0:
            tail = (done.stderr or b"").decode("utf-8", "replace").strip().splitlines()[-5:]
            raise AiError(f"Claude Code stopped with exit code {done.returncode}: " + (" | ".join(tail) or "no message")
                          + " (is it signed in? run `claude auth login`)")
        reply = (str(result.get("result") or "") if result is not None else "").strip() or "\n".join(texts).strip()
        if not reply:
            raise AiError("Claude Code finished without a reply")
        return reply

    def check(self):
        """Problems with the command line: every flag in it must appear in `claude --help`."""
        try:
            program = self.program()
        except AiError as exc:
            return [str(exc)]
        self.workdir.mkdir(parents=True, exist_ok=True)
        try:
            done = self._run([program, "--help"], timeout=CHECK_TIMEOUT)
        except AiError as exc:
            return [str(exc)]
        text = (done.stdout or b"").decode("utf-8", "replace") + (done.stderr or b"").decode("utf-8", "replace")
        if done.returncode != 0:
            return [f"`claude --help` stopped with exit code {done.returncode}"]
        return [f"`claude --help` doesn't list {flag}: update the Claude Code command line in settings.json"
                for flag in self.command[1:] if flag.startswith("--") and flag not in text]


def json_lines(data):
    """Each line of stream-json as an object; a line that isn't a JSON object is skipped."""
    for line in data.decode("utf-8", "replace").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                item = json.loads(line)
            except ValueError:
                continue
            if isinstance(item, dict):
                yield item


def no_connection(line):
    """A stream-json retry with no HTTP status: Claude Code can't reach Anthropic at all (D147)."""
    if b'"api_retry"' not in line:
        return False
    for item in json_lines(line):
        if item.get("type") == "system" and item.get("subtype") == "api_retry" and item.get("error_status") is None:
            return True
    return False


def read_stream(data):
    """(the final "result" object or None, the assistant's text blocks in order) from stream-json."""
    result, texts = None, []
    for item in json_lines(data):
        if item.get("type") == "result":
            result = item
        elif item.get("type") == "assistant":
            for block in (item.get("message") or {}).get("content") or []:
                if isinstance(block, dict) and block.get("type") == "text" and block.get("text"):
                    texts.append(block["text"])
    return result, texts
