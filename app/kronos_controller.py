"""The KGC KRONOS window's controller (item 5 Phase 2a, docs/kronos-app.md section 2, D74, D75).

The window (app/kronos_app.py) holds no logic: it shows what this controller says and calls its
methods. The controller keeps the wizard's state, 1 Ask, 2 Questions, 3 Review and 4 Save, and drives
the engine (compiler/kronos_engine.py). Engine work, asking the AI and proving a recipe, runs on a
worker thread. Its steps and its end come back as events on a queue, and the window reads them with
poll() every 100 ms, because Tk may be touched only from its own thread. With threaded=False the work
runs at once, for the tests. Nothing here needs a display.

    step      "ask", "question", "review" or "save" (the working panel shows over it while working)
    banner    on Review: "proven" or "not_proven"
    notice    a line for the current step: why the AI gave no reply, or that the work was cancelled
"""
import queue
import re
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "compiler"))
import kronos_engine as engine  # noqa: E402
from kronos_ai import AiError, ClaudeAI  # noqa: E402
from vcl_codegen import CompileError, starter_value  # noqa: E402
from vcl_fmt import FormatError, format_text  # noqa: E402

MIN_REQUEST = 20   # characters: shorter than this is not a request Claude can work from
STEPS = ("ask", "question", "review", "save")
STAGES = {"checking": "Checking the recipe", "testing": "Testing it on practice data",
          "building": "Building the macro", "measuring": "Measuring how strong the tests are"}


LOGIN_WORDS = ("login", "log in", "logged in", "sign in", "signed in", "sign-in", "auth", "401", "credential",
               "token")
GIVE_UP = " (is it signed in? run `claude auth login`)"   # the adapter adds this to every exit-code message
SIGN_IN = ("Claude Code isn't signed in. Open a Command Prompt, type claude auth login, sign in with your Claude "
           "account, then press Try again.")
LIMIT_WORDS = ("usage limit", "hit your limit", "rate limit", "limit reached")   # Claude's own words when it is used up


def duration(seconds):
    if seconds >= 60 and seconds % 60 == 0:
        return f"{seconds // 60} minute{'' if seconds == 60 else 's'}"
    return f"{seconds} seconds"


def plain_error(note):
    """(words, details): what the AI's failure means for the person, and the adapter's own text (D77).
    The adapter adds a signed-in hint to every exit-code message, so only what Claude Code itself said counts."""
    text = note.split("the AI gave no reply: ", 1)[-1].strip()
    low = text.lower()
    if low == "cancelled":
        return "Cancelled.", ""
    if "was not found" in low:
        return ("Claude Code isn't installed on this PC, or KRONOS can't find it. Install Claude Code (the setup "
                "guide has the steps), then press Try again."), text
    if low.startswith("claude code is not signed in"):   # `claude auth status` or its reply said so (D147)
        return SIGN_IN, text
    if low.startswith("claude code can't reach anthropic"):   # it was retrying with no connection (D147)
        return ("Claude Code can't reach Anthropic over the internet. Check the PC is online, then press Try again. "
                "On the work PC, IT may need to let Claude Code through the firewall or proxy."), text
    if low.startswith("claude code stopped with an error"):   # Claude's own error reply, such as a used-up limit
        if any(word in low for word in LIMIT_WORDS):
            return ("Your Claude usage limit is used up for now. Wait until it resets (Claude's message says when), "
                    "then press Try again."), text
        return ("Claude Code stopped with an error. Press Try again. If it keeps happening, open Settings and press "
                "Test Claude."), text
    if "exit code" in low:
        said = text.split(": ", 1)[-1].replace(GIVE_UP, "").lower()
        if any(word in said for word in LOGIN_WORDS):
            return SIGN_IN, text
        return ("Claude Code stopped with an error. Press Try again. If it keeps happening, open Settings and press "
                "Test Claude."), text
    m = re.search(r"within (\d+) seconds", text)
    if m:
        return (f"Claude took longer than {duration(int(m[1]))}. Try again, or make the request smaller. Settings "
                "can allow more time."), text
    if "could not start" in low:
        return "Windows would not start Claude Code. Ask IT whether Claude Code may run on this PC.", text
    if "finished without a reply" in low:
        return "Claude finished without an answer. Press Try again.", text
    if "fake ai has only" in low:
        return "The practice AI has no more replies.", text
    return "Something went wrong with the AI. Press Try again.", text


def plain_words(message):
    """A corpus message with its file names in words: the person never sees task.txt or spec.vcl."""
    for old, new in (("task.txt must be", "the request must be"), ("plain printable ASCII", "plain characters, no "
                     "accents or symbols"), ("task.txt", "the request"), ("spec.vcl line", "recipe line"),
                     ("spec.vcl", "the recipe"), ("meta.json", "the details"), ("mutants", "planted mistakes")):
        message = message.replace(old, new)
    return message


class Controller:
    def __init__(self, data, ai=None, today=None, threaded=True):
        self.data = engine.data_folder(data)
        self.settings = engine.load_settings(self.data)
        self.ai = ai if ai is not None else engine.make_ai(self.settings, self.data)
        self.today, self.threaded = today, threaded
        self.events = queue.Queue()
        self.run = None
        self.step, self.working, self.origin = "ask", False, "ask"
        self.notice, self.notice_detail = "", ""
        self.testing, self.test_result = False, None   # Test Claude: (ok, words, details) when it is done
        self.checklist_items = None                    # start_checklist: [(item, ok, detail)] when it is done
        self.suggesting, self.suggest_result = False, None   # Suggest for the corpus: (ok, words) when done
        self.checking, self.meaning_error = False, ""          # the meaning check (D175), on the worker thread
        self._meaning_run = None                               # the run being checked, for Cancel
        self.asked = False            # Claude asked a question in this run (the step bar shows Questions)
        self.assumptions_ok = False   # the person ticked "I checked these assumptions"
        self.saved = None             # the path of the module the person saved
        self.practice_result = None   # (ok, words, details) of the last practice run checked (D81)
        self.lines = []               # the working panel: one line per try, in plain words
        self.stage = ""               # the working panel: the step now running
        self.started_at = 0.0

    # ---------- the first-run checklist ----------

    @property
    def checklist_done(self):
        return self.settings["data_controls_confirmed"] and self.settings["practice_confirmed"]

    def checklist(self):
        """[(item, ok, detail)]: what the first-run dialog shows."""
        items = []
        if isinstance(self.ai, ClaudeAI):
            try:
                found, problems = self.ai.program(), []
                problems = self.ai.check()
                items += [("claude_found", True, found), ("claude_flags", not problems, "; ".join(problems))]
            except AiError as exc:
                items += [("claude_found", False, str(exc)), ("claude_flags", False, "")]
            items.append(self._signed_in() if items[0][1] else ("claude_signed_in", False, ""))
        else:
            items += [("claude_found", True, "the practice AI"), ("claude_flags", True, ""),
                      ("claude_signed_in", True, "")]
        return items + [("data_controls", self.settings["data_controls_confirmed"], ""),
                        ("data_folder", True, str(self.data)),
                        ("practice", self.settings["practice_confirmed"], "")]

    def _signed_in(self):
        """("claude_signed_in", ok, detail): ok is True, False, or None when this Claude Code can't say (D80)."""
        try:
            state, said = self.ai.signed_in()
        except AiError as exc:
            state, said = None, str(exc)
        return ("claude_signed_in", state, said)

    def start_checklist(self):
        """Look for Claude on the worker thread: starting it can take seconds on a locked-down PC, and the window
        must not freeze (D77). checklist_items is [(item, ok, detail)] when it is done."""
        if self.working or self.testing or self.checking:
            raise ValueError("wait for the work to finish first")
        self.testing, self.checklist_items = True, None   # one call to the AI at a time
        if not self.threaded:
            self._look()
            return
        threading.Thread(target=self._look, daemon=True).start()

    def _look(self):
        try:
            items = self.checklist()
        except Exception as exc:   # the dialog must hear about any failure
            items = [("claude_found", False, f"{type(exc).__name__}: {exc}"), ("claude_flags", False, ""),
                     ("claude_signed_in", False, ""), ("data_controls", self.settings["data_controls_confirmed"], ""),
                     ("data_folder", True, str(self.data)), ("practice", self.settings["practice_confirmed"], "")]
        self.events.put({"type": "checklist", "items": items})

    def confirm_checklist(self, data_controls, practice):
        self.settings["data_controls_confirmed"] = bool(data_controls)
        self.settings["practice_confirmed"] = bool(practice)
        engine.save_settings(self.data, self.settings)

    def set_setting(self, key, value):
        self.apply_settings({key: value})

    def apply_settings(self, changes):
        """Check, save and apply settings (the Settings dialog's Save): all or none. The Claude time limit and
        command line reach the live adapter, so no restart is needed (D77)."""
        if self.working or self.testing or self.checking:
            raise ValueError("wait for the work to finish, or cancel it, before changing settings")
        changed = dict(self.settings, **changes)
        engine.check_settings(changed)
        engine.save_settings(self.data, changed)
        self.settings = changed
        if isinstance(self.ai, ClaudeAI):
            self.ai.timeout, self.ai.command = changed["claude_timeout"], list(changed["claude_command"])

    # ---------- Test Claude (one call) ----------

    def test_ai(self):
        """One cheap call to the AI, on the worker thread; test_result is (ok, words, details) when it is done."""
        if self.working or self.testing or self.checking:
            raise ValueError("wait for the work to finish first")
        self.testing, self.test_result = True, None
        if not self.threaded:
            self._test()
            return
        threading.Thread(target=self._test, daemon=True).start()

    def _test(self):
        name = self.ai_label
        try:
            getattr(self.ai, "reset", lambda: None)()
            reply = self.ai.ping()
            ok, words, details = bool(reply.strip()), f"{self.ai_title} answered, so it is installed and signed in.", ""
            if not ok:
                words, details = plain_error("Claude Code finished without a reply")
        except AiError as exc:
            ok, (words, details) = False, plain_error(str(exc))
        except Exception as exc:   # the dialog must hear about any failure
            ok, words, details = False, f"Something went wrong inside KRONOS: {type(exc).__name__}: {exc}", ""
        self.events.put({"type": "tested", "ok": ok, "words": words, "details": details, "name": name})

    # ---------- the steps ----------

    def can_ask(self, text):
        return bool(self.checklist_done and not self.working and not self.testing and not self.suggesting
                    and not self.checking and len(text.strip()) >= MIN_REQUEST)

    def ask(self, text):
        """Step 1: a new request, so a new run."""
        if not self.can_ask(text):
            raise ValueError(f"a request needs the first-run checklist and at least {MIN_REQUEST} characters")
        self.run = engine.Run(text, self.ai, self.data, self.today, self.settings["measure_strength"],
                              progress=self._progress)
        self.asked, self.assumptions_ok, self.saved = False, False, None
        self.practice_result = None
        self._start(self.run.start, "ask")

    def answer(self, text):
        """Step 2: the answer to Claude's question."""
        self._need("question")
        self._start(lambda: self.run.answer(text), "question")

    def change(self, text):
        """Review's "Ask for a change": a new turn with its own tries."""
        self._need("review")
        self.assumptions_ok = False
        self._start(lambda: self.run.follow_up(text), "review")

    def retry(self):
        """Try again after no reply or Cancel, from the step the work started on."""
        if self.run is None or self.run.status not in ("ai_error", "cancelled") or self.working:
            raise ValueError("there is nothing to try again")
        self._start(self.run.retry, self.step)

    def again(self):
        """NOT PROVEN's Try again: the same request from the start, as a new run."""
        if self.working or self.run is None:
            raise ValueError("there is nothing to try again")
        text = self.run.request
        self.new_request()
        self.ask(text)

    def cancel(self):
        if self.working and self.run is not None:
            self.run.cancel()
        elif self.checking and self._meaning_run is not None:   # the meaning check (D175)
            self._meaning_run.cancel()

    def _idle(self):
        """Refuse before anything changes while a check runs on the worker thread (Test Claude, the checklist,
        Suggest for the corpus, the meaning check)."""
        if self.testing or self.suggesting or self.checking:
            raise ValueError("wait for the check in progress to finish")

    def _need(self, step):
        self._idle()
        if self.working or self.step != step or self.run is None:
            raise ValueError(f"not on the {step} step")

    def _start(self, work, origin):
        if self.testing or self.suggesting or self.checking:
            raise ValueError("wait for the check in progress to finish")
        if self.run is not None:
            self.run.ready()   # here, on the window's thread, so a Cancel pressed from now on is never lost
        self.working, self.origin, self.notice, self.notice_detail = True, origin, "", ""
        self.suggest_result, self.meaning_error = None, ""
        self.lines, self.stage, self.started_at = [], "", time.monotonic()
        if not self.threaded:
            self._work(work)
            return
        threading.Thread(target=self._work, args=(work,), daemon=True).start()

    def _work(self, work):
        try:
            work()
            self.events.put({"type": "done"})
        except Exception as exc:   # the window must hear about any failure, or it would wait for ever
            self.events.put({"type": "failed", "message": f"{type(exc).__name__}: {exc}"})

    def _progress(self, kind, info):
        self.events.put({"type": "progress", "kind": kind, **info})

    def poll(self):
        """Read the worker's events (from the window's thread); returns them, after updating the state."""
        out = []
        while True:
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                return out
            out.append(event)
            if event["type"] == "progress":
                self._heard(event)
            elif event["type"] == "checklist":
                self.testing, self.checklist_items = False, event["items"]
            elif event["type"] == "suggested":
                self.suggesting, self.suggest_result = False, (event["ok"], event["words"])
            elif event["type"] == "meaning":
                self.checking, self.meaning_error, self._meaning_run = False, event["error"], None
            elif event["type"] == "tested":
                self.testing, self.test_result = False, (event["ok"], event["words"], event["details"])
            elif event["type"] == "done":
                self.working = False
                self._settle()
            else:
                self.working, self.step = False, self.origin
                self.notice = f"Something went wrong inside KRONOS: {event['message']}"

    def _heard(self, event):
        kind, name = event["kind"], self.ai_label
        if kind == "asking":
            self.stage = f"{self.ai_title} is writing the recipe (try {event['try']} of {event['of']})"
        elif kind == "tried":
            then = "" if event["proven"] else f", so KRONOS sent the problems back to {name}"
            self.lines.append(f"Try {event['try']}: {event['result']}{then}")
        else:
            self.stage = STAGES.get(kind, kind)

    def _settle(self):
        status = self.run.status
        if status == "question":
            self.step, self.asked = "question", True
        elif status in ("proven", "not_proven"):
            self.step = "review"
            if self.lines and status == "not_proven" and self.lines[-1].endswith(f"back to {self.ai_label}"):
                self.lines[-1] = self.lines[-1].split(", so KRONOS")[0]   # the last try was not sent back
        else:   # ai_error or cancelled: back where the work started, with Try again
            self.step = self.origin
            self.notice, self.notice_detail = plain_error("cancelled" if status == "cancelled" else self.run.note)

    @property
    def ai_label(self):
        """The AI's name inside a sentence; ai_title starts a sentence with it."""
        return "Claude" if getattr(self.ai, "name", "") == "claude" else "the practice AI"

    @property
    def ai_title(self):
        return self.ai_label[0].upper() + self.ai_label[1:]

    @property
    def calls(self):
        return self.run.calls if self.run else 0

    def elapsed(self):
        return int(time.monotonic() - self.started_at) if self.working else 0

    def back(self):
        if self.working:
            return
        self.step = {"question": "ask", "review": "ask", "save": "review"}.get(self.step, self.step)

    def new_request(self):
        if self.working or self.checking:
            raise ValueError("wait for the work to finish, or cancel it")
        self.run, self.step, self.notice, self.asked = None, "ask", "", False
        self.suggest_result, self.meaning_error = None, ""
        self.assumptions_ok, self.saved, self.lines = False, None, []
        self.practice_result = None

    @property
    def request(self):
        return self.run.request if self.run else ""

    @property
    def question(self):
        return self.run.question if self.run else ""

    def step_bar(self):
        """[(step, state)]: state is done, current, todo or skipped (Questions when Claude asked none)."""
        here = STEPS.index(self.step)
        out = []
        for i, step in enumerate(STEPS):
            if i == here:
                state = "current"
            elif step == "question" and not self.asked and here > i:
                state = "skipped"
            else:
                state = "done" if i < here else "todo"
            out.append((step, state))
        return out

    def conversation(self):
        return self.run.conversation() if self.run else []

    # ---------- step 3, Review ----------

    @property
    def banner(self):
        return self.run.status if self.step == "review" and self.run else ""

    def shown(self):
        """The attempt Review and Save show: the latest turn's best."""
        return self.run.best() if self.run else None

    def review(self):
        """What Review shows: the summary in words, the tests, and the result of each try."""
        attempt = self.shown()
        proof = attempt.proof if attempt else None
        words = engine.summary(proof) if proof and proof.kind else {"does": "", "steps": [], "assumes": [],
                                                                    "changes": [], "warnings": []}
        return {"banner": self.banner, "note": self.run.note if self.run else "", "summary": words,
                "tests": test_rows(proof) if proof else [], "tries": list(self.lines),
                "strength": proof.strength if proof else None, "meaning": self.meaning()}

    def set_assumptions(self, ok):
        self.assumptions_ok = bool(ok)

    def can_save(self):
        return (self.step == "review" and not self.working and not self.checking and self.banner == "proven"
                and self.assumptions_ok)

    def go_save(self):
        if not self.can_save():
            raise ValueError("only a proven recipe, with its assumptions ticked, goes on to Save")
        self.step = "save"

    # ---------- step 4, Save ----------

    def sheet_fields(self):
        """[(argument, type, hint)] for "Your real sheet names"; None for a BUILD, which names its own."""
        attempt = self.shown()
        needs = self.run.starter_args()
        if needs is None:
            return None
        hints = engine.sheet_hints(attempt.proof.spec)
        return [(name, typ, hints.get(name, "")) for name, typ in needs]

    @staticmethod
    def check_value(typ, value):
        """"" when the value is fine, else what is wrong, in words."""
        if not value.strip():
            return "Type the real sheet name." if typ == "Worksheet" else "Type a value."
        try:
            starter_value("x", typ, value)
        except CompileError as exc:
            return re.sub(r"^the value for \$x \(\w+\) ", "It ", str(exc))
        return ""

    def default_save_path(self):
        attempt = self.shown()
        folder = Path(self.settings["macro_folder"]) if self.settings["macro_folder"] else self.data / "macros"
        return folder / f"{engine.module_name(attempt.proof.name)}.bas"

    def save(self, values, dest=None, practice=True):
        """Write the module (with its starter macro) to dest, or to the default place, and with practice its
        practice run beside it (D81); returns the path."""
        if self.step != "save" or self.working or self.checking:
            raise ValueError("not on the Save step, or the meaning check is still running")
        fields = self.sheet_fields() or []
        wrong = [f"{name}: {problem}" for name, typ, hint in fields
                 for problem in [self.check_value(typ, values.get(name, ""))] if problem]
        if wrong:
            raise ValueError("; ".join(wrong))
        self.saved = self.run.save_module(values, dest=Path(dest) if dest else self.default_save_path(),
                                          practice=practice)
        self.practice_result = None
        return self.saved

    def import_steps(self):
        attempt = self.shown()
        name = self.saved.name if self.saved else f"{engine.module_name(attempt.proof.name)}.bas"
        macro = self.run.macro or ("Run" if attempt.proof.kind == "BUILD" else "Run" + attempt.proof.name)
        return engine.import_steps(name, macro)

    # ---------- the practice run (D81) ----------

    def practice_file(self):
        """The practice run saved beside the module, or None."""
        return self.run.practice_file if self.saved and self.run and self.run.practice_file else None

    def practice_words(self):
        """One line for the Save step about the practice run."""
        if self.practice_file():
            return (f"Saved beside it: {self.practice_file().name}. In a new, empty workbook it builds the practice "
                    "data KRONOS tested with and runs the macro the same way, so you can check Excel does the same.")
        if self.saved and self.run.practice_note:
            return f"No practice run for this one: {self.run.practice_note}."
        return "Saving also makes a practice run, to try the macro in Excel on practice data first (recommended)."

    def practice_steps(self):
        if not self.practice_file():
            return []
        return engine.practice_steps(self.saved.name, self.practice_file().name)

    def check_practice(self, text):
        """(ok, words, details) for what the person pasted from the sheet ForgePilot; kept as practice_result."""
        if not self.practice_file():
            raise ValueError("save the macro with its practice run first")
        if self.checking:
            raise ValueError("wait for the meaning check to finish")
        if not text.strip():
            return False, "Paste column A of the sheet ForgePilot first.", ""
        problems = self.run.check_practice(text)
        tests = sum(1 for line in text.splitlines() if line.strip().startswith("TEST "))
        if not problems:
            result = (True, f"Excel gave the same answers as KRONOS's practice tests: {tests} test{'' if tests == 1 else 's'}"
                            ", with the same results, cell values and colours. The macro is ready to try on a copy of "
                            "your workbook.", "")
        elif any(p.startswith(("no DATE line", "no END line")) for p in problems):
            result = (False, "That isn't a whole practice run. On the sheet ForgePilot click the A column header, "
                             "press Ctrl+C, and paste everything here again.", "\n".join(problems[:20]))
        else:
            result = (False, f"Excel did something different from KRONOS's tests ({len(problems)} "
                             f"difference{'' if len(problems) == 1 else 's'}). Don't use this macro on real data yet: "
                             "open History and send this run's report to Claude Code.", "\n".join(problems[:20]))
        self.practice_result = result
        return result

    # ---------- the recipe (only with Show the recipe on) ----------

    def recipe(self):
        attempt = self.shown()
        return attempt.proof.spec if attempt else ""

    def problems(self):
        """[(spec line, message)] of the recipe shown, for the Recipe window's list."""
        attempt = self.shown()
        if attempt is None:
            return []
        return [(f.line if f.stage in ("check", "test") else 0, f"{f.message}{f' [{f.code}]' if f.code else ''}")
                for f in attempt.proof.findings] + \
               [(t.line, f"{m}{f' [{c}]' if c else ''}") for t in attempt.proof.failing for m, c in t.failed]

    def _need_recipe(self):
        self._idle()
        if not self.settings["show_recipe"]:
            raise ValueError("turn on Show the recipe in Settings first")
        if self.working or self.run is None or self.step not in ("review", "save"):
            raise ValueError("there is no recipe to work on")

    def recheck(self, text):
        self._need_recipe()
        self.assumptions_ok = False
        self._start(lambda: self.run.recheck(text), "review")

    def fix(self, text):
        self._need_recipe()
        self.assumptions_ok = False
        self._start(lambda: self.run.fix(text), "review")

    @staticmethod
    def tidy(text):
        """The recipe in the canonical layout (`vclc fmt`), or ValueError with its first problem."""
        try:
            return format_text(text)
        except FormatError as exc:
            raise ValueError(str(exc.args[0][0]) if exc.args and exc.args[0] else "the recipe has errors") from None

    # ---------- Suggest for the corpus (D78) ----------

    def can_suggest(self):
        return bool(self.run and self.run.proven() and self.step in ("review", "save") and not self.working
                    and not self.testing and not self.suggesting and not self.checking)

    def suggest(self, invented_data):
        """Offer the proven recipe as a corpus candidate, on the worker thread (measuring the tests' strength
        takes a while). The person must say the request used invented data only: while the repo is public, only
        practice requests may join its corpus (D70). suggest_result is (ok, words) when it is done."""
        if not invented_data:
            raise ValueError("only a request that used invented data may be suggested")
        if not self.can_suggest():
            raise ValueError("there is no proven recipe to suggest")
        self.suggesting, self.suggest_result = True, None
        if not self.threaded:
            self._suggest()
            return
        threading.Thread(target=self._suggest, daemon=True).start()

    def _suggest(self):
        try:
            folder, problems = self.run.suggest()
            if problems:
                ok, words = False, "Not suggested: " + " ".join(
                    plain_words(re.sub(r"^[^:]+: ", "", line)) for line in problems[:3])
            else:
                ok, words = True, f"Saved as a candidate in {folder}"
        except Exception as exc:   # the window must hear about any failure
            ok, words = False, f"Something went wrong inside KRONOS: {type(exc).__name__}: {exc}"
        self.events.put({"type": "suggested", "ok": ok, "words": words})

    # ---------- the meaning check (D175) ----------

    def can_check_meaning(self):
        return bool(self.run and self.run.status == "proven" and self.run.proven() and self.step in ("review", "save")
                    and not self.working and not self.testing and not self.suggesting and not self.checking)

    def check_meaning(self):
        """Ask the AI whether the proven recipe does what the person asked, on the worker thread. It is advice: the
        verdict changes nothing, and the person decides. meaning() says how it went once checking is False."""
        if not self.can_check_meaning():
            raise ValueError("there is no proven recipe to check")
        run = self._meaning_run = self.run   # this run, whatever happens to self.run meanwhile
        run.ready()   # a Cancel pressed during an earlier call must not stop this one
        self.checking, self.meaning_error = True, ""
        if not self.threaded:
            self._check_meaning(run)
            return
        threading.Thread(target=self._check_meaning, args=(run,), daemon=True).start()

    def _check_meaning(self, run):
        try:
            run.check_meaning()
            error = ""
        except Exception as exc:   # the window must hear about any failure
            error = f"Something went wrong inside KRONOS: {type(exc).__name__}: {exc}"
        self.events.put({"type": "meaning", "error": error})

    def meaning(self):
        """What Review shows of the meaning check of the recipe shown now: None before one, else {verdict, ok,
        words, reasons}. ok is True only for a MATCH, and even then the proof is what counts."""
        if self.meaning_error and not self.checking:
            return {"verdict": None, "ok": False, "words": self.meaning_error, "reasons": []}
        shown = self.run.shown_meaning() if self.run and not self.checking else None
        if shown is None:
            return None
        name, title = self.ai_label, self.ai_title
        if shown["verdict"] == "MATCH":
            words = (f"{title} thinks the recipe does what you asked. This is advice only: the proof above is what "
                     "counts, and you still check the assumptions.")
        elif shown["verdict"] == "MISMATCH":
            words = (f"{title} thinks the recipe may not do what you asked. Nothing was changed: read the reasons, "
                     "then save it anyway or ask for a change.")
        elif shown["problem"].startswith("the AI gave no reply"):
            words = (f"No meaning check: {plain_error(shown['problem'])[0]} The recipe is still proven; the check is "
                     "optional.")
        else:
            words = (f"No meaning check: {name}'s answer was not in the fixed format, so KRONOS did not use it. The "
                     "recipe is still proven; the check is optional.")
        return {"verdict": shown["verdict"], "ok": shown["verdict"] == "MATCH", "words": words,
                "reasons": list(shown["reasons"])}

    # ---------- History ----------

    def history(self, limit=200):
        """[{name, request, status, when}] of past runs, newest first."""
        runs = self.data / "runs"
        rows = []
        for folder in sorted(runs.iterdir(), reverse=True)[:limit] if runs.exists() else []:
            report = engine.read_report(folder)
            if report is not None:
                when = re.match(r"(\d{4}-\d\d-\d\d)_(\d\d)(\d\d)", folder.name)
                rows.append({"name": folder.name, "request": report.get("request", ""),
                             "status": report.get("status", ""),
                             "when": f"{when[1]} {when[2]}:{when[3]}" if when else ""})
        return rows

    def _run_folder(self, name):
        folder = self.data / "runs" / name
        if Path(name).name != name or not folder.is_dir():
            raise ValueError(f"no run named {name!r}")
        return folder

    def history_report(self, name):
        return (self._run_folder(name) / "report.txt").read_text(encoding="utf-8")

    def use_again(self, name):
        """A past run's shown attempt, proven again in a new run (no AI call), then Review."""
        if self.working:
            raise ValueError("wait for the work to finish, or cancel it")
        self._idle()
        folder = self._run_folder(name)
        report = engine.read_report(folder) or {}
        spec = folder / f"attempt_{report.get('best')}.vcl"
        if not report.get("best") or not spec.exists():
            raise ValueError("that run has no recipe to use again")
        self.run = engine.Run(report["request"], self.ai, self.data, self.today, self.settings["measure_strength"],
                              progress=self._progress)
        self.asked, self.assumptions_ok, self.saved = False, False, None
        self.practice_result = None
        text = spec.read_text(encoding="utf-8")
        self._start(lambda: self.run.recheck(text), "ask")


test_rows = engine.test_rows   # moved into the engine, so KRONOS Offline's page shows the same rows (D89)
