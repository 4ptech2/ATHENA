"""The meaning check in KRONOS.exe (D175, docs/ai-plan.md "The meaning check"): after the toolchain proves a recipe, the
person may ask Claude whether it does what they asked. Claude answers MATCH or MISMATCH with reasons, in a fixed
format; the answer is advice only. All with the fake AI and invented requests: nothing here needs Claude Code."""
import datetime
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "compiler"))
sys.path.insert(0, str(ROOT / "app"))
sys.path.insert(0, str(ROOT / "tests"))   # the Claude Code stand-in of test_kronos
import kronos_engine as K  # noqa: E402
from kronos_ai import AiError, ClaudeAI, FakeAI  # noqa: E402
from kronos_controller import Controller  # noqa: E402
from test_kronos import Recorder  # noqa: E402

DAY = datetime.date(2026, 10, 21)
GOOD = (ROOT / "vcl" / "examples" / "example1_rev3.vcl").read_text(encoding="utf-8")
BROKEN_TEST = GOOD.replace('COUNTIF(Orders![Status], "Cancelled") = 0 AND ERROR_COUNT = 0',
                           'COUNTIF(Orders![Status], "Cancelled") = 5 AND ERROR_COUNT = 0')
QUESTION = "```vcl\n# QUESTION: Which sheet holds the orders?\n```"
REQUEST = "In the Orders sheet, delete every cancelled order, then sort the rest by date, newest first."
MATCH = "VERDICT: MATCH\nREASONS:\n- It deletes the cancelled orders and sorts the rest by date, newest first.\n"
MISMATCH = ("VERDICT: MISMATCH\nREASONS:\n- The request asks for oldest first, but the recipe sorts newest first.\n"
            "- The recipe also clears the Notes column, which the request did not ask for.\n")


def block(spec):
    return f"```vcl\n{spec}```\n"


class ReadVerdict(unittest.TestCase):
    def test_a_match_with_its_reason(self):
        self.assertEqual(K.read_verdict(MATCH), K.Verdict(
            "MATCH", ["It deletes the cancelled orders and sorts the rest by date, newest first."], ""))

    def test_a_mismatch_with_two_reasons_and_windows_line_endings(self):
        verdict = K.read_verdict(MISMATCH.replace("\n", "\r\n"))
        self.assertEqual((verdict.kind, len(verdict.reasons), verdict.problem), ("MISMATCH", 2, ""))

    def test_anything_outside_the_fixed_format_is_no_verdict(self):
        bad = {"words before it": "Here is my check.\n" + MATCH,
               "words after it": MATCH + "Hope this helps.\n",
               "a code block": "```\n" + MATCH + "```\n",
               "lower case": MATCH.replace("MATCH", "match"),
               "another verdict": MATCH.replace("MATCH", "PROBABLY"),
               "both verdicts": MATCH.replace("MATCH", "MATCH or MISMATCH"),
               "no reasons line": "VERDICT: MATCH\n- It does.\n",
               "no reason": "VERDICT: MISMATCH\nREASONS:\n",
               "an empty reason": "VERDICT: MATCH\nREASONS:\n- \n",
               "a reason that is not a bullet": "VERDICT: MATCH\nREASONS:\nIt does.\n",
               "six reasons": "VERDICT: MISMATCH\nREASONS:\n" + "- One thing differs.\n" * 6,
               "a reason too long": "VERDICT: MATCH\nREASONS:\n- " + "x" * 301 + "\n",
               "a blank line inside": "VERDICT: MATCH\n\nREASONS:\n- It does.\n",
               "nothing": "   \n"}
        for why, text in bad.items():
            with self.subTest(why):
                verdict = K.read_verdict(text)
                self.assertIsNone(verdict.kind)
                self.assertEqual(verdict.reasons, [])
                self.assertTrue(verdict.problem)


class Prompt(unittest.TestCase):
    def test_a_prompt_of_its_own(self):   # never the Orchestrator prompt, which a unit test keeps equal to spec.md
        text = K.MEANING_PROMPT.read_text(encoding="utf-8")
        self.assertNotEqual(K.MEANING_PROMPT, K.PROMPT)
        for words in ("VERDICT: MATCH", "VERDICT: MISMATCH", "REASONS:", "Do not write a new recipe"):
            self.assertIn(words, text)
        self.assertNotIn("VERDICT", K.PROMPT.read_text(encoding="utf-8"))


class Runs(unittest.TestCase):
    def setUp(self):
        self.data = Path(tempfile.mkdtemp())

    def proven(self, *replies, request=REQUEST):
        """A run started with the fake AI's replies (proven, unless the replies say otherwise)."""
        ai = FakeAI(replies)
        run = K.Run(request, ai, self.data, DAY)
        run.start()
        return run, ai

    def test_a_match_is_advice_kept_beside_the_proof(self):
        run, ai = self.proven(block(GOOD), MATCH)
        self.assertEqual(run.status, "proven")
        before = (run.folder / "conversation.jsonl").read_text(encoding="utf-8")
        shown = run.proven()
        result = run.check_meaning()
        self.assertEqual(result, {"attempt": shown.number, "verdict": "MATCH", "problem": "",
                                  "reasons": ["It deletes the cancelled orders and sorts the rest by date, newest "
                                              "first."]})
        self.assertEqual(run.shown_meaning(), result)
        self.assertEqual((run.status, run.proven(), len(run.attempts)), ("proven", shown, 1))
        # the check is not part of the conversation, so it never goes back to the AI with a later turn
        self.assertEqual((run.folder / "conversation.jsonl").read_text(encoding="utf-8"), before)
        report = json.loads((run.folder / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["meaning"], result)
        self.assertEqual(report["status"], "proven")
        text = (run.folder / "report.txt").read_text(encoding="utf-8")
        self.assertIn("Meaning check (advice only, attempt 1): MATCH", text)
        self.assertIn("  - It deletes the cancelled orders", text)

    def test_what_is_sent_is_the_request_and_the_recipe_and_nothing_else(self):
        run, ai = self.proven(block(GOOD), MATCH)
        run.check_meaning()
        (sent,) = ai.checked
        prompt = K.MEANING_PROMPT.read_text(encoding="utf-8").rstrip("\n")
        self.assertTrue(sent.startswith(prompt + "\n\nTHE REQUEST\n" + REQUEST + "\n"))
        self.assertIn("\nWHAT THE RECIPE CHANGES\n", sent)
        for change in K.summary(run.proven().proof)["changes"]:
            self.assertIn(f"- {change}\n", sent)
        self.assertTrue(sent.endswith("\nTHE RECIPE\n" + GOOD))
        self.assertNotIn(str(self.data), sent)   # no path, and no file: only text that already went to Claude
        self.assertEqual(len(ai.seen), 1)          # the writing call; the check is apart from it

    def test_answers_and_changes_are_part_of_what_was_asked(self):
        run, ai = self.proven(QUESTION, block(BROKEN_TEST), block(GOOD), MATCH, request="Delete the cancelled ones.")
        self.assertEqual(run.status, "question")
        self.assertEqual(run.answer("The sheet is called Orders."), "proven")
        run.check_meaning()
        sent = ai.checked[0]
        self.assertIn("THE REQUEST\nDelete the cancelled ones.\n\nWHAT THE PERSON ADDED\n- The sheet is called "
                      "Orders.\n", sent)
        (repair,) = [m["text"] for m in run.messages if m["kind"] == "repair"]
        self.assertNotIn(repair, sent)   # KRONOS's own repair messages are not what the person asked

    def test_a_mismatch_never_changes_the_recipe(self):
        run, ai = self.proven(block(GOOD), MISMATCH)
        shown = run.proven()
        spec = (run.folder / f"attempt_{shown.number}.vcl").read_text(encoding="utf-8")
        result = run.check_meaning()
        self.assertEqual((result["verdict"], len(result["reasons"])), ("MISMATCH", 2))
        self.assertEqual((run.status, run.proven(), len(run.attempts)), ("proven", shown, 1))
        self.assertEqual(run.calls, 2)   # the writing call and the check: the count the window shows has both
        self.assertEqual((run.folder / f"attempt_{shown.number}.vcl").read_text(encoding="utf-8"), spec)
        self.assertEqual(run.module_file, None)

    def test_only_a_proven_recipe_is_checked(self):
        run, ai = self.proven(block(BROKEN_TEST), block(BROKEN_TEST), block(BROKEN_TEST), MATCH)
        self.assertEqual(run.status, "not_proven")
        with self.assertRaises(ValueError):
            run.check_meaning()
        question, ai2 = self.proven(QUESTION, MATCH)
        self.assertEqual(question.status, "question")
        with self.assertRaises(ValueError):
            question.check_meaning()
        self.assertEqual((ai.checked, ai2.checked), ([], []))   # nothing was sent
        self.assertIsNone(run.shown_meaning())

    def test_no_reply_or_an_unreadable_one_is_no_verdict_and_the_recipe_stays_proven(self):
        for reply, problem in ((AiError("Claude Code was not found"), "the AI gave no reply: Claude Code was not "
                                                                       "found"),
                               ("It looks right to me.", "the answer was not in the fixed format")):
            with self.subTest(problem):
                run, ai = self.proven(block(GOOD), reply)
                result = run.check_meaning()
                self.assertEqual((result["verdict"], result["reasons"]), (None, []))
                self.assertTrue(result["problem"].startswith(problem), result["problem"])
                self.assertEqual(run.status, "proven")

    def test_a_new_recipe_drops_the_verdict(self):
        run, ai = self.proven(block(GOOD), MATCH, block(GOOD))
        run.check_meaning()
        self.assertIsNotNone(run.shown_meaning())
        self.assertEqual(run.follow_up("Keep the header row bold."), "proven")
        self.assertIsNone(run.shown_meaning())   # the verdict was about attempt 1, and attempt 2 is shown now
        self.assertEqual(run.meaning["attempt"], 1)
        report = json.loads((run.folder / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["meaning"]["attempt"], 1)
        self.assertNotIn("Meaning check", (run.folder / "report.txt").read_text(encoding="utf-8"))

    def test_a_verdict_never_joins_a_corpus_candidate(self):   # advice, never a training label (as KR-4)
        run, ai = self.proven(block(GOOD), MATCH)
        run.check_meaning()
        folder, problems = run.suggest()
        self.assertEqual(problems, [])
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["meta.json", "spec.vcl", "task.txt"])
        self.assertNotIn("meaning", json.loads((folder / "meta.json").read_text(encoding="utf-8")))
        for path in folder.iterdir():
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("VERDICT", text)
            self.assertNotIn("It deletes the cancelled orders and sorts", text)   # the reason


class Adapters(unittest.TestCase):
    def test_the_fake_ai_checks_from_the_same_script(self):
        self.assertFalse(hasattr(FakeAI([]), "check"))   # `vclc ask --check-ai` looks for an install check by that name
        ai = FakeAI([block(GOOD), MATCH])
        ai.ask([{"role": "user", "text": REQUEST}])
        self.assertEqual(ai.ask_meaning("THE MESSAGE"), MATCH)
        self.assertEqual((ai.checked, len(ai.seen)), (["THE MESSAGE"], 1))
        with self.assertRaises(AiError):
            ai.ask_meaning("again")
        ai.cancel()
        with self.assertRaises(AiError):
            ai.ask_meaning("x")

    def test_claude_code_gets_the_message_alone_with_the_same_command_line(self):
        runner = Recorder(reply=MATCH.rstrip("\n"))
        work = Path(tempfile.mkdtemp()) / "claude"
        claude = ClaudeAI(work, "THE ORCHESTRATOR PROMPT", popen=runner, which=lambda name: "/opt/claude/bin/claude")
        self.assertEqual(claude.ask_meaning("THE MEANING MESSAGE"), MATCH.rstrip("\n"))
        (args, kwargs), = runner.calls
        self.assertEqual(args[args.index("--tools") + 1], "")   # no tools: it reads no file and runs nothing
        self.assertEqual(runner.input.decode("utf-8"), "THE MEANING MESSAGE")
        self.assertEqual(len(runner.status), 1)   # `claude auth status` first, as for every call
        self.assertEqual(kwargs["cwd"], str(work))


class Wizard(unittest.TestCase):
    def controller(self, *replies, threaded=False):
        self.ai = FakeAI(replies)
        c = Controller(Path(tempfile.mkdtemp()) / "KGC KRONOS", ai=self.ai, today=DAY, threaded=threaded)
        c.confirm_checklist(True, True)
        c.ask(REQUEST)
        c.poll()
        return c

    def test_review_offers_the_check_and_shows_a_match(self):
        c = self.controller(block(GOOD), MATCH)
        self.assertEqual((c.step, c.banner), ("review", "proven"))
        self.assertIsNone(c.review()["meaning"])
        self.assertTrue(c.can_check_meaning())
        c.check_meaning()
        c.poll()
        meaning = c.review()["meaning"]
        self.assertEqual((meaning["verdict"], meaning["ok"]), ("MATCH", True))
        self.assertIn("advice", meaning["words"])
        self.assertEqual(meaning["reasons"], ["It deletes the cancelled orders and sorts the rest by date, newest "
                                              "first."])
        self.assertEqual((c.step, c.banner), ("review", "proven"))

    def test_a_mismatch_leaves_the_choice_to_the_person(self):
        c = self.controller(block(GOOD), MISMATCH)
        c.set_assumptions(True)
        c.check_meaning()
        c.poll()
        meaning = c.review()["meaning"]
        self.assertEqual((meaning["verdict"], meaning["ok"], len(meaning["reasons"])), ("MISMATCH", False, 2))
        self.assertIn("Nothing was changed", meaning["words"])
        self.assertTrue(c.can_save())   # the person decides: save it anyway, or ask for a change
        c.go_save()
        self.assertEqual(c.step, "save")

    def test_no_check_without_a_proven_recipe(self):
        c = self.controller(block(BROKEN_TEST), block(BROKEN_TEST), block(BROKEN_TEST))
        self.assertEqual(c.banner, "not_proven")
        self.assertFalse(c.can_check_meaning())
        with self.assertRaises(ValueError):
            c.check_meaning()

    def test_no_reply_says_the_recipe_is_still_proven(self):
        c = self.controller(block(GOOD), AiError("Claude Code was not found"))
        c.check_meaning()
        c.poll()
        meaning = c.review()["meaning"]
        self.assertEqual((meaning["verdict"], meaning["ok"]), (None, False))
        self.assertIn("still proven", meaning["words"])
        self.assertIn("isn't installed", meaning["words"])
        self.assertEqual(c.banner, "proven")

    def test_a_change_drops_the_verdict(self):
        c = self.controller(block(GOOD), MATCH, block(GOOD))
        c.check_meaning()
        c.poll()
        c.change("Keep the header row bold.")
        c.poll()
        self.assertEqual(c.banner, "proven")
        self.assertIsNone(c.review()["meaning"])
        self.assertTrue(c.can_check_meaning())

    def test_nothing_else_starts_while_it_checks(self):
        gate = threading.Event()
        c = self.controller(block(GOOD), lambda message: (gate.wait(10), MATCH)[1])
        c.set_assumptions(True)
        c.threaded = True
        name = c.history()[0]["name"]
        c.apply_settings({"show_recipe": True})
        c.check_meaning()
        self.assertTrue(c.checking)
        self.assertFalse(c.can_save())   # nothing writes the run's report while the check does
        run = c.run
        for action in (c.new_request, c.test_ai, c.start_checklist, lambda: c.apply_settings({"show_recipe": False}),
                       lambda: c.use_again(name), lambda: c.recheck(GOOD), lambda: c.fix(GOOD)):
            with self.assertRaises(ValueError):
                action()
        self.assertIs(c.run, run)            # History's Use again did not swap the run out
        self.assertTrue(c.assumptions_ok)    # a refused change, Re-check or Fix leaves the tick alone
        self.assertFalse(c.testing)
        self.assertFalse(c.can_check_meaning())
        self.assertFalse(c.can_ask(REQUEST))
        self.assertFalse(c.can_suggest())
        with self.assertRaises(ValueError):
            c.change("Keep the header row bold.")
        gate.set()
        for _ in range(100):
            c.poll()
            if not c.checking:
                break
            threading.Event().wait(0.05)
        self.assertFalse(c.checking)
        self.assertEqual(c.review()["meaning"]["verdict"], "MATCH")
        self.assertTrue(c.can_save())

    def wait(self, c):
        for _ in range(200):
            c.poll()
            if not c.checking:
                return
            threading.Event().wait(0.05)
        self.fail("the check never ended")

    def test_cancel_stops_the_check_and_its_answer_is_not_used(self):
        gate, started = threading.Event(), threading.Event()
        c = self.controller(block(GOOD), lambda message: (started.set(), gate.wait(10), MATCH)[2])
        c.threaded = True
        c.check_meaning()
        self.assertTrue(started.wait(10))   # Claude is answering now
        c.cancel()
        gate.set()
        self.wait(c)
        meaning = c.review()["meaning"]
        self.assertEqual((meaning["verdict"], meaning["ok"]), (None, False))
        self.assertIn("Cancelled.", meaning["words"])
        self.assertIn("still proven", meaning["words"])
        self.assertEqual((c.banner, c.run.status), ("proven", "proven"))
        c.check_meaning()   # and it can be asked again
        self.wait(c)
        self.assertEqual(c.run.meaning["problem"], "the AI gave no reply: the fake AI has only 2 replies")

    def test_a_failure_inside_kronos_is_reported_and_ends_the_check(self):
        c = self.controller(block(GOOD), RuntimeError("boom"))
        c.check_meaning()
        c.poll()
        meaning = c.review()["meaning"]
        self.assertFalse(c.checking)
        self.assertEqual((meaning["verdict"], meaning["ok"]), (None, False))
        self.assertIn("Something went wrong inside KRONOS: RuntimeError: boom", meaning["words"])
        c.change("Keep the header row bold.")   # new work clears the old error
        self.assertIsNone(c.review()["meaning"]) if c.banner == "proven" else None
        self.assertEqual(c.meaning_error, "")

    def test_the_check_also_works_from_save(self):
        c = self.controller(block(GOOD), MATCH)
        c.set_assumptions(True)
        c.go_save()
        self.assertTrue(c.can_check_meaning())
        c.check_meaning()
        c.poll()
        self.assertEqual((c.step, c.review()["meaning"]["verdict"]), ("save", "MATCH"))


if __name__ == "__main__":
    unittest.main()
