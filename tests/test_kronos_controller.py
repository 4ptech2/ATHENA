"""Item 5 Phase 2a (D74, D75): the KRONOS window's controller, the four-step wizard, with a fake AI and no
display."""
import datetime
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
sys.path.insert(0, str(ROOT / "compiler"))
from kronos_ai import AiError, ClaudeAI, FakeAI  # noqa: E402
from kronos_ai import CLAUDE_COMMAND  # noqa: E402
from kronos_controller import Controller, plain_error  # noqa: E402
import kronos_engine as engine  # noqa: E402
from vcl_pilot import expected_lines  # noqa: E402

DAY = datetime.date(2026, 10, 21)
EXAMPLES = ROOT / "vcl" / "examples"
GOOD = (EXAMPLES / "example1_rev3.vcl").read_text(encoding="utf-8")
BUILD = (EXAMPLES / "example4_build.vcl").read_text(encoding="utf-8")
BROKEN_TEST = GOOD.replace('COUNTIF(Orders![Status], "Cancelled") = 0 AND ERROR_COUNT = 0',
                           'COUNTIF(Orders![Status], "Cancelled") = 5 AND ERROR_COUNT = 0')
BROKEN_CHECK = GOOD.replace("OP       LET(removed, 0)\n", "OP       FROB(removed, 0)\n")
QUESTION = "```vcl\n# QUESTION: Which sheet holds the orders?\n```"
REQUEST = "In the Orders sheet, delete every cancelled order, then sort the rest by date, newest first."


def block(spec):
    return f"```vcl\n{spec}```\n"


class Words(unittest.TestCase):   # Claude Code problems in plain words (D77, D147)
    GAVE = "the AI gave no reply: "
    HINT = " (is it signed in? run `claude auth login`)"   # the adapter adds it to every exit-code message

    def test_each_problem(self):
        cases = [(self.GAVE + "Claude Code (claude) was not found: install it, run `claude auth login`, and try again "
                  "(docs/kronos-app-guide.md)", "Claude Code isn't installed on this PC"),
                 (self.GAVE + "Claude Code is not signed in (`claude auth status` says: loggedIn: false)",
                  "Claude Code isn't signed in. Open a Command Prompt, type claude auth login"),
                 (self.GAVE + "Claude Code is not signed in (it says: Not logged in · Please run /login); run "
                  "`claude auth login`", "Claude Code isn't signed in. Open a Command Prompt, type claude auth login"),
                 (self.GAVE + "Claude Code stopped with exit code 1: Error: not logged in" + self.HINT,
                  "Claude Code isn't signed in."),
                 (self.GAVE + "Claude Code stopped with exit code 2: panic: boom" + self.HINT,
                  "Claude Code stopped with an error. Press Try again."),
                 (self.GAVE + "Claude Code stopped with an error: API Error: 500 Internal server error",
                  "Claude Code stopped with an error. Press Try again."),
                 (self.GAVE + "Claude Code stopped with an error: Claude AI usage limit reached|1765000000",
                  "Your Claude usage limit is used up for now."),
                 (self.GAVE + "Claude Code stopped with an error: You've hit your limit · resets 5pm",
                  "Your Claude usage limit is used up for now."),
                 (self.GAVE + "Claude Code gave no reply within 300 seconds", "Claude took longer than 5 minutes."),
                 (self.GAVE + "Claude Code gave no reply within 90 seconds", "Claude took longer than 90 seconds."),
                 (self.GAVE + "Claude Code gave no reply within 60 seconds", "Claude took longer than 1 minute."),
                 (self.GAVE + "Claude Code could not start (PermissionError: denied)",
                  "Windows would not start Claude Code."),
                 (self.GAVE + "Claude Code finished without a reply", "Claude finished without an answer."),
                 (self.GAVE + "the fake AI has only 2 replies", "The practice AI has no more replies."),
                 (self.GAVE + "Claude Code can't reach Anthropic's servers: it is retrying with no connection",
                  "Claude Code can't reach Anthropic over the internet."),
                 (self.GAVE + "something nobody planned for", "Something went wrong with the AI."),
                 ("cancelled", "Cancelled.")]
        for note, start in cases:
            words, details = plain_error(note)
            self.assertTrue(words.startswith(start), (note, words))

    def test_the_signed_in_hint_the_adapter_adds_is_not_evidence(self):
        words, details = plain_error(self.GAVE + "Claude Code stopped with exit code 3: disk full" + self.HINT)
        self.assertTrue(words.startswith("Claude Code stopped with an error."))
        self.assertIn("disk full", details)


class Wizard(unittest.TestCase):
    def controller(self, *replies, ready=True, threaded=False):
        self.ai = FakeAI(replies)
        c = Controller(Path(tempfile.mkdtemp()) / "KGC KRONOS", ai=self.ai, today=DAY, threaded=threaded)
        if ready:
            c.confirm_checklist(True, True)
        return c

    def ask(self, c, text=REQUEST):
        c.ask(text)
        c.poll()
        return c

    def test_the_checklist_comes_first(self):
        c = self.controller(block(GOOD), ready=False)
        self.assertFalse(c.can_ask(REQUEST))
        with self.assertRaises(ValueError):
            c.ask(REQUEST)
        self.assertEqual([(item, ok) for item, ok, detail in c.checklist()],
                         [("claude_found", True), ("claude_flags", True), ("claude_signed_in", True),
                          ("data_controls", False), ("data_folder", True), ("practice", False)])
        c.confirm_checklist(True, False)
        self.assertFalse(c.can_ask(REQUEST))
        c.confirm_checklist(True, True)
        self.assertTrue(c.can_ask(REQUEST))
        self.assertFalse(c.can_ask("too short"))
        again = Controller(c.data, ai=self.ai)   # kept in settings.json
        self.assertTrue(again.checklist_done)

    def test_a_proven_recipe_first_time(self):
        c = self.ask(self.controller(block(GOOD)))
        self.assertEqual((c.step, c.banner, c.working, c.calls), ("review", "proven", False, 1))
        self.assertEqual(c.step_bar(), [("ask", "done"), ("question", "skipped"), ("review", "current"),
                                        ("save", "todo")])
        self.assertEqual(c.lines, ["Try 1: it passed every check and 3 of 3 practice tests"])
        review = c.review()
        self.assertEqual(review["summary"]["changes"],
                         ['anything on the sheet called "ws" in the recipe (Orders in the practice tests)'])
        self.assertEqual(len(review["summary"]["assumes"]), 3)
        self.assertEqual([(t["line"], t["passed"]) for t in review["tests"]], [(29, True), (30, True), (31, True)])

    def test_a_question_and_its_answer(self):
        c = self.ask(self.controller(QUESTION, block(GOOD)))
        self.assertEqual((c.step, c.question), ("question", "Which sheet holds the orders?"))
        self.assertEqual(c.step_bar()[1], ("question", "current"))
        with self.assertRaises(ValueError):
            c.change("not now")
        c.answer("The sheet is called Orders.")
        c.poll()
        self.assertEqual((c.step, c.banner), ("review", "proven"))
        self.assertEqual(c.step_bar()[1], ("question", "done"))

    def test_a_repair_and_the_working_panel(self):
        c = self.controller(block(BROKEN_TEST), block(GOOD), threaded=False)
        c.ask(REQUEST)
        events = c.poll()
        kinds = [e.get("kind") for e in events if e["type"] == "progress"]
        self.assertEqual(kinds[:6], ["asking", "checking", "testing", "tried", "asking", "checking"])
        self.assertEqual(c.lines, ["Try 1: 2 of 3 practice tests passed, so KRONOS sent the problems back to "
                                   "the practice AI", "Try 2: it passed every check and 3 of 3 practice tests"])
        self.assertEqual((c.banner, c.calls), ("proven", 2))

    def test_not_proven_after_three_tries(self):
        c = self.ask(self.controller(block(BROKEN_CHECK), block(BROKEN_TEST), block(BROKEN_CHECK)))
        self.assertEqual((c.step, c.banner), ("review", "not_proven"))
        self.assertEqual(c.lines[-1], "Try 3: the recipe broke 1 rule of the checker")   # not sent back
        self.assertIn("no spec passed after 3 tries", c.review()["note"])
        c.set_assumptions(True)
        self.assertFalse(c.can_save())
        with self.assertRaises(ValueError):
            c.go_save()

    def test_try_again_after_not_proven(self):   # the same request, as a new run
        c = self.ask(self.controller(block(BROKEN_TEST), block(BROKEN_TEST), block(BROKEN_TEST), block(GOOD)))
        first = c.run
        c.again()
        c.poll()
        self.assertEqual((c.step, c.banner, c.request), ("review", "proven", REQUEST))
        self.assertIsNot(c.run, first)
        self.assertEqual(len(c.history()), 2)

    def test_no_reply_and_try_again(self):
        c = self.ask(self.controller(AiError("Claude Code gave no reply within 300 seconds"), block(GOOD)))
        self.assertEqual((c.step, c.notice), ("ask", "Claude took longer than 5 minutes. Try again, or make the "
                                                     "request smaller. Settings can allow more time."))
        self.assertEqual(c.notice_detail, "Claude Code gave no reply within 300 seconds")   # the adapter's own words
        c.retry()
        c.poll()
        self.assertEqual((c.step, c.banner, c.notice), ("review", "proven", ""))

    def test_cancel_stops_the_ai(self):   # threaded, as in the window
        started = threading.Event()

        def slow(conversation):
            started.set()
            self.ai.cancel_event.wait(10)
            raise AiError("cancelled")

        c = self.controller(slow, block(GOOD), threaded=True)
        c.ask(REQUEST)
        self.assertTrue(started.wait(10))
        self.assertTrue(c.working)
        c.cancel()
        self.wait_for(c)
        self.assertEqual((c.step, c.notice), ("ask", "Cancelled."))
        c.retry()
        self.wait_for(c)
        self.assertEqual((c.step, c.banner), ("review", "proven"))

    def wait_for(self, c):
        for _ in range(500):   # at most 10 seconds
            c.poll()
            if not c.working:
                return
            time.sleep(0.02)
        self.fail("the worker never finished")

    def test_a_change_after_review(self):
        c = self.ask(self.controller(block(GOOD), "Done: I kept the cancelled rows.\n" + block(GOOD)))
        c.set_assumptions(True)
        c.change("Please also keep the cancelled rows on a sheet called Cancelled.")
        self.assertFalse(c.assumptions_ok)   # a new recipe needs a new look at its assumptions
        c.poll()
        self.assertEqual((c.step, c.banner, c.calls), ("review", "proven", 2))
        self.assertEqual([m["role"] for m in self.ai.seen[1]], ["user", "assistant", "user"])

    def test_save_with_the_real_sheet_names(self):
        c = self.ask(self.controller(block(GOOD)))
        self.assertFalse(c.can_save())
        c.set_assumptions(True)
        c.go_save()
        self.assertEqual(c.sheet_fields(), [("ws", "Worksheet", "Orders")])
        self.assertEqual(c.check_value("Worksheet", ""), "Type the real sheet name.")
        self.assertTrue(c.check_value("Worksheet", "Orders/2026").startswith("It must be a sheet name Excel allows"))
        self.assertTrue(c.check_value("Long", "12x").startswith("It must be a whole number"))
        self.assertEqual(c.check_value("Worksheet", "Order Book"), "")
        with self.assertRaisesRegex(ValueError, "ws: It must be a sheet name"):
            c.save({"ws": "Orders/2026"})
        self.assertEqual(c.default_save_path(), c.data / "macros" / "modKronosRemoveCancelledAndSort.bas")
        path = c.save({"ws": "Order Book"})
        self.assertEqual(path, c.default_save_path())
        self.assertIn('ThisWorkbook.Worksheets("Order Book")', path.read_text(encoding="ascii"))
        dest = Path(tempfile.mkdtemp()) / "chosen.bas"
        self.assertEqual(c.save({"ws": "Orders"}, dest), dest)
        self.assertTrue(dest.exists())
        self.assertEqual(c.import_steps()[2][:43], "3. Click File > Import File..., choose chos")
        c.back()
        self.assertEqual(c.step, "review")

    def test_a_build_names_its_own_sheets(self):
        c = self.ask(self.controller(block(BUILD)))
        self.assertEqual(c.review()["summary"]["changes"],
                         ['the Status column of the sheet called "ncr" in the recipe (NCR in the practice tests)',
                          'anything on the sheet called "out" in the recipe (Summary in the practice tests)'])
        c.set_assumptions(True)
        c.go_save()
        self.assertIsNone(c.sheet_fields())
        c.save({})
        self.assertIn("choose Run and click Run", c.import_steps()[3])

    def test_the_practice_run(self):   # D81
        c = self.ask(self.controller(block(GOOD)))
        c.set_assumptions(True)
        c.go_save()
        self.assertIsNone(c.practice_file())
        self.assertTrue(c.practice_words().startswith("Saving also makes a practice run"))
        self.assertEqual(c.practice_steps(), [])
        with self.assertRaisesRegex(ValueError, "practice run first"):
            c.check_practice("PILOT")
        dest = Path(tempfile.mkdtemp()) / "chosen.bas"
        c.save({"ws": "Orders"}, dest)
        self.assertEqual(c.practice_file(), dest.with_name("chosen_practice.bas"))
        self.assertTrue(c.practice_words().startswith("Saved beside it: chosen_practice.bas."))
        self.assertIn("choose chosen.bas, click Open; do the same for chosen_practice.bas.", c.practice_steps()[2])
        good = expected_lines([(engine.SPEC_NAME, c.recipe())], DAY)
        ok, words, details = c.check_practice("\r\n".join(good))
        self.assertTrue(ok)
        self.assertEqual(words, "Excel gave the same answers as KRONOS's practice tests: 3 tests, with the same "
                                "results, cell values and colours. The macro is ready to try on a copy of your "
                                "workbook.")
        self.assertEqual(c.practice_result, (ok, words, details))
        self.assertEqual(c.check_practice("  \n"), (False, "Paste column A of the sheet ForgePilot first.", ""))
        ok, words, details = c.check_practice("\n".join(good[:-3]))
        self.assertFalse(ok)
        self.assertTrue(words.startswith("That isn't a whole practice run."))
        ok, words, details = c.check_practice("\n".join(line.replace("RESULT=8", "RESULT=9") for line in good))
        self.assertFalse(ok)
        self.assertTrue(words.startswith("Excel did something different from KRONOS's tests (2 differences). Don't use"))
        self.assertIn("TEST line 30: Excel has 'TEST 30 RESULT=9 ERRORS=0'", details)
        self.assertEqual(words, "Excel did something different from KRONOS's tests (2 differences). Don't use this "
                                "macro on real data yet: open History and send this run's report to Claude Code.")
        for unreadable in ["DATE 14/12/2026", "SPEC"]:   # D177: the window shows these words, not a crash
            with self.assertRaisesRegex(ValueError, "^That isn't a whole practice run. On the sheet ForgePilot"):
                c.check_practice(unreadable)
        c.save({"ws": "Orders"}, dest, practice=False)   # saved again without it
        self.assertIsNone(c.practice_file())
        self.assertIsNone(c.practice_result)

    def test_a_build_has_no_practice_run(self):
        c = self.ask(self.controller(block(BUILD)))
        c.set_assumptions(True)
        c.go_save()
        c.save({})
        self.assertIsNone(c.practice_file())
        self.assertTrue(c.practice_words().startswith("No practice run for this one: a set of macros (BUILD)"))

    def test_the_recipe_is_hidden_unless_turned_on(self):
        c = self.ask(self.controller(block(GOOD), block(GOOD)))
        with self.assertRaisesRegex(ValueError, "Show the recipe"):
            c.recheck(BROKEN_TEST)
        c.set_setting("show_recipe", True)
        self.assertEqual(c.recipe(), GOOD)
        c.recheck(BROKEN_TEST)   # the person's edit, proven by hand
        c.poll()
        self.assertEqual((c.step, c.banner), ("review", "not_proven"))
        self.assertTrue(any(line == 29 and text.endswith("[R051]") for line, text in c.problems()))
        c.fix(BROKEN_TEST)   # Ask Claude to fix: the edit goes back with its problems
        c.poll()
        self.assertEqual((c.banner, c.calls), ("proven", 2))
        self.assertIn("I edited your spec by hand", self.ai.seen[1][-1]["text"])
        self.assertEqual(c.tidy(GOOD), GOOD)
        with self.assertRaises(ValueError):
            c.tidy(GOOD.replace("OP       LET(removed, 0)\n", "OP       FROB(removed, 0)\n"))

    def test_history_and_use_again(self):
        c = self.ask(self.controller(block(GOOD)))
        (row,) = c.history()
        self.assertEqual((row["request"], row["status"]), (REQUEST, "proven"))
        self.assertIn("Status: PROVEN", c.history_report(row["name"]))
        c.new_request()
        self.assertEqual((c.step, c.run), ("ask", None))
        c.use_again(row["name"])   # no AI call: the fake has no reply left
        c.poll()
        self.assertEqual((c.step, c.banner, c.calls, len(c.history())), ("review", "proven", 0, 2))
        with self.assertRaises(ValueError):
            c.history_report("../settings.json")

    def test_back_and_new_request(self):
        c = self.ask(self.controller(QUESTION))
        c.back()
        self.assertEqual(c.step, "ask")
        self.assertEqual(c.request, REQUEST)   # kept, so the person can change it
        c.new_request()
        self.assertEqual((c.step, c.request, c.asked), ("ask", "", False))

    def test_a_failure_inside_kronos_is_reported(self):
        c = self.controller(block(GOOD))
        c._start(lambda: 1 / 0, "ask")
        c.poll()
        self.assertEqual((c.working, c.step), (False, "ask"))
        self.assertEqual(c.notice, "Something went wrong inside KRONOS: ZeroDivisionError: division by zero")

    def test_settings_are_checked_saved_and_reach_claude(self):
        claude = ClaudeAI(Path(tempfile.mkdtemp()), "P", which=lambda name: "/opt/claude")
        c = Controller(Path(tempfile.mkdtemp()), ai=claude, today=DAY, threaded=False)
        c.apply_settings({"claude_timeout": 600, "show_recipe": True, "macro_folder": "D:\\Macros",
                          "claude_command": ["claude", "-p", "--output-format", "stream-json", "--verbose"]})
        self.assertEqual((claude.timeout, claude.command[-3:]), (600, ["--output-format", "stream-json", "--verbose"]))
        self.assertTrue(Controller(c.data, ai=claude).settings["show_recipe"])   # kept in settings.json
        for changes, words in [({"claude_timeout": 5}, "from 10 to 3600"),
                               ({"claude_timeout": "soon"}, "whole number of seconds"),
                               ({"claude_command": []}, "list of strings"),
                               ({"show_recipe": "yes"}, "must be true or false")]:
            with self.assertRaisesRegex(ValueError, words):
                c.apply_settings(dict(changes, macro_folder="E:\\Other"))   # all or none
            self.assertEqual(c.settings["macro_folder"], "D:\\Macros")
        c.apply_settings({"claude_command": list(CLAUDE_COMMAND)})
        self.assertEqual(claude.command, list(CLAUDE_COMMAND))

    def test_no_settings_change_while_working(self):
        c = self.controller(block(GOOD), threaded=True)
        c.working = True
        with self.assertRaisesRegex(ValueError, "wait for the work"):
            c.apply_settings({"show_recipe": True})

    def test_test_claude(self):
        c = self.controller()
        c.test_ai()
        c.poll()
        self.assertEqual(c.test_result, (True, "The practice AI answered, so it is installed and signed in.", ""))
        self.assertFalse(c.testing)

    def test_test_claude_failing(self):
        class Down(FakeAI):
            def ping(self):
                raise AiError("Claude Code (claude) was not found: install it")
        c = Controller(Path(tempfile.mkdtemp()), ai=Down([]), today=DAY, threaded=False)
        c.test_ai()
        c.poll()
        ok, words, details = c.test_result
        self.assertFalse(ok)
        self.assertTrue(words.startswith("Claude Code isn't installed on this PC"))
        self.assertIn("was not found", details)

    def test_test_claude_threaded_blocks_asking(self):
        gate = threading.Event()

        class Slow(FakeAI):
            def ping(self):
                gate.wait(10)
                return "OK"
        c = Controller(Path(tempfile.mkdtemp()), ai=Slow([]), today=DAY, threaded=True)
        c.confirm_checklist(True, True)
        c.test_ai()
        self.assertTrue(c.testing)
        self.assertFalse(c.can_ask(REQUEST))   # one call to the AI at a time
        with self.assertRaises(ValueError):
            c.test_ai()
        gate.set()
        for _ in range(500):
            c.poll()
            if not c.testing:
                break
            time.sleep(0.02)
        self.assertEqual(c.test_result[0], True)
        self.assertTrue(c.can_ask(REQUEST))

    def test_suggest_for_the_corpus(self):   # D78
        c = self.ask(self.controller(QUESTION, block(GOOD)))
        c.answer("The sheet is called Orders.")
        c.poll()
        self.assertTrue(c.can_suggest())
        with self.assertRaisesRegex(ValueError, "invented data"):
            c.suggest(False)   # the person must say the request used invented data only
        c.suggest(True)
        c.poll()
        ok, words = c.suggest_result
        self.assertTrue(ok and words.startswith("Saved as a candidate in "), words)
        folder = c.data / "corpus_candidates" / c.run.name
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["meta.json", "spec.vcl", "task.txt"])
        self.assertEqual((folder / "task.txt").read_text(encoding="utf-8"),
                         REQUEST + "\nDetails: The sheet is called Orders.\n")   # the answer the recipe depends on
        self.assertEqual((folder / "spec.vcl").read_text(encoding="utf-8"), GOOD)
        c.suggest(True)   # once
        c.poll()
        self.assertEqual(c.suggest_result, (False, "Not suggested: already suggested"))
        c.new_request()
        self.assertIsNone(c.suggest_result)

    def test_nothing_to_suggest_until_proven(self):
        c = self.ask(self.controller(block(BROKEN_TEST), block(BROKEN_TEST), block(BROKEN_TEST)))
        self.assertFalse(c.can_suggest())
        with self.assertRaisesRegex(ValueError, "no proven recipe"):
            c.suggest(True)
        self.assertFalse((c.data / "corpus_candidates").exists())

    def test_a_request_the_corpus_would_refuse_is_not_suggested(self):
        c = self.ask(self.controller(block(GOOD)), REQUEST.replace("Orders", "Bestellungen \u00fcber"))
        c.suggest(True)
        c.poll()
        ok, words = c.suggest_result
        self.assertFalse(ok)
        self.assertIn("the request must be 20 to 1500 characters of plain characters, no accents or symbols", words)
        self.assertNotIn("task.txt", words)
        self.assertFalse((c.data / "corpus_candidates" / c.run.name).exists())   # nothing is kept

    def test_suggest_blocks_other_work_while_it_runs(self):
        gate = threading.Event()
        c = self.controller(block(GOOD), threaded=True)
        c.ask(REQUEST)
        self.wait_for(c)
        real = c.run.suggest
        c.run.suggest = lambda: (gate.wait(10), real())[1]
        c.suggest(True)
        self.assertTrue(c.suggesting)
        self.assertFalse(c.can_ask(REQUEST))
        with self.assertRaises(ValueError):
            c.change("not while measuring")
        gate.set()
        self.wait_for_suggest(c)
        self.assertTrue(c.suggest_result[0])

    def wait_for_suggest(self, c):
        for _ in range(500):
            c.poll()
            if not c.suggesting:
                return
            time.sleep(0.02)
        self.fail("the suggestion never finished")

    def test_the_checklist_looks_on_the_worker_thread(self):   # a slow Claude Code must not freeze the window (D77)
        gate, seen = threading.Event(), []

        class Slow(FakeAI):
            def ping(self):
                return "OK"

        class SlowClaude(ClaudeAI):
            def program(self):
                seen.append(threading.current_thread() is threading.main_thread())
                gate.wait(10)
                return "/opt/claude"

            def check(self):
                return []

            def signed_in(self):
                seen.append(threading.current_thread() is threading.main_thread())
                return True, "signed in (claude.ai, pro)"
        c = Controller(Path(tempfile.mkdtemp()), ai=SlowClaude(Path(tempfile.mkdtemp()), "P"), today=DAY,
                       threaded=True)
        c.start_checklist()
        self.assertTrue(c.testing and c.checklist_items is None)
        self.assertFalse(c.can_ask(REQUEST))
        with self.assertRaises(ValueError):
            c.start_checklist()
        gate.set()
        for _ in range(500):
            c.poll()
            if c.checklist_items is not None:
                break
            time.sleep(0.02)
        self.assertEqual(seen, [False, False])   # installed? signed in? Neither on the window's thread
        self.assertEqual(dict((i, ok) for i, ok, d in c.checklist_items)["claude_found"], True)
        self.assertFalse(c.testing)

    def test_a_failure_while_looking_is_reported(self):
        class Broken(ClaudeAI):
            def program(self):
                raise RuntimeError("boom")
        c = Controller(Path(tempfile.mkdtemp()), ai=Broken(Path(tempfile.mkdtemp()), "P"), today=DAY, threaded=False)
        c.start_checklist()
        c.poll()
        found = dict((i, (ok, d)) for i, ok, d in c.checklist_items)
        self.assertEqual(found["claude_found"], (False, "RuntimeError: boom"))
        self.assertFalse(c.testing)

    def test_the_checklist_finds_no_claude(self):
        ai = ClaudeAI(Path(tempfile.mkdtemp()), "P", which=lambda name: None)
        c = Controller(Path(tempfile.mkdtemp()), ai=ai, today=DAY, threaded=False)
        found = dict((item, (ok, detail)) for item, ok, detail in c.checklist())
        self.assertFalse(found["claude_found"][0])
        self.assertIn("claude auth login", found["claude_found"][1])
        self.assertEqual(found["claude_signed_in"], (False, ""))   # nothing to ask
        self.assertEqual(c.ai_label, "Claude")

    def test_the_checklist_asks_whether_claude_is_signed_in(self):   # `claude auth status` (D80, D147)
        class Status(ClaudeAI):
            def __init__(self, answer):
                super().__init__(Path(tempfile.mkdtemp()), "P", which=lambda name: "/opt/claude")
                self.answer = answer

            def check(self):
                return []

            def signed_in(self):
                if isinstance(self.answer, Exception):
                    raise self.answer
                return self.answer

        for answer, expected in [((True, "signed in (claude.ai, pro)"), (True, "signed in (claude.ai, pro)")),
                                 ((False, "loggedIn: false"), (False, "loggedIn: false")),
                                 ((None, "error: unknown command 'auth'"), (None, "error: unknown command 'auth'")),
                                 (AiError("Claude Code gave no reply within 30 seconds"),
                                  (None, "Claude Code gave no reply within 30 seconds"))]:
            c = Controller(Path(tempfile.mkdtemp()), ai=Status(answer), today=DAY, threaded=False)
            found = dict((item, (ok, detail)) for item, ok, detail in c.checklist())
            self.assertEqual(found["claude_signed_in"], expected)


if __name__ == "__main__":
    unittest.main()
