"""ATHENA Offline's wizard (D89): compiler/athena_wizard.py drives ATHENA.exe's own engine with copy and paste.

The big check: for the same replies, the wizard gives the AI exactly the messages ATHENA.exe gives Claude Code, and
saves exactly the .bas ATHENA.exe saves.
"""
import datetime as dt
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "compiler"))

import athena_engine as engine  # noqa: E402
import athena_web  # noqa: E402
import athena_wizard as kw  # noqa: E402
from athena_ai import FakeAI, render  # noqa: E402
from vcl_pilot import expected_lines  # noqa: E402

TODAY = dt.date(2026, 11, 16)
EXAMPLE = (ROOT / "vcl" / "examples" / "example1_rev3.vcl").read_text(encoding="utf-8")
BROKEN = EXAMPLE.replace("GOAL ", "GOLA ", 1)
REQUEST = "Delete every cancelled order from the Orders sheet, then sort the rest by order date, newest first."
QUESTION = "```vcl\n# QUESTION: Which sheet holds the orders?\n```"
PROMPT = engine.PROMPT.read_text(encoding="utf-8")


def reply(spec):
    return f"Here is the spec.\n\n```vcl\n{spec}```\n"


class Wizard(unittest.TestCase):
    def setUp(self):
        self.data = Path(tempfile.mkdtemp(prefix="athena wizard "))
        self.addCleanup(shutil.rmtree, self.data, True)
        self.wizard = kw.Wizard(self.data / "browser", TODAY)

    def test_the_same_messages_as_athena_exe(self):
        replies = [QUESTION, reply(BROKEN), reply(EXAMPLE)]
        fake = FakeAI(replies)
        exe = engine.Run(REQUEST, fake, self.data / "exe", TODAY)
        self.assertEqual(exe.start(), "question")
        self.assertEqual(exe.answer("The sheet is Orders."), "proven")

        w = self.wizard
        self.assertEqual(w.ask("r1", REQUEST)["status"], "waiting")
        self.assertEqual(w.message("r1"), render(PROMPT, fake.seen[0]))
        self.assertEqual(w.message("r1", instructions=False), REQUEST + "\n")
        view = w.paste("r1", replies[0])
        self.assertEqual((view["status"], view["question"]), ("question", "Which sheet holds the orders?"))
        self.assertEqual(w.answer("r1", "The sheet is Orders.")["status"], "waiting")
        self.assertEqual(w.message("r1"), render(PROMPT, fake.seen[1]))
        view = w.paste("r1", replies[1])
        self.assertEqual((view["status"], view["newest"], view["tries"]), ("waiting", "repair", 1))
        self.assertEqual(w.message("r1"), render(PROMPT, fake.seen[2]))
        self.assertTrue(w.message("r1", instructions=False).startswith("The VBA Forge toolchain checked your spec"))
        view = w.paste("r1", replies[2])
        self.assertEqual(view["status"], "proven")
        self.assertTrue(view["best"]["proven"])
        self.assertEqual(view["best"]["summary"], engine.summary(exe.proven().proof))
        self.assertEqual(view["starter"], [{"name": "ws", "type": "Worksheet", "default": "Orders"}])
        self.assertEqual([a["proven"] for a in view["attempts"]], [False, True])

        saved = w.save("r1", {"ws": "Orders"})
        path = exe.save_module({"ws": "Orders"})
        self.assertEqual(saved["bas"].encode("ascii"), path.read_bytes())   # byte for byte ATHENA.exe's module
        self.assertEqual(saved["bas_name"], path.name)
        self.assertEqual(saved["practice"].encode("ascii"), exe.practice_file.read_bytes())
        self.assertEqual(saved["macro"], exe.macro)
        self.assertEqual(saved["steps"], engine.import_steps(path.name, exe.macro))

    def test_three_tries_then_the_closest_attempt(self):
        w = self.wizard
        w.ask("r1", REQUEST)
        for n in range(1, 4):
            view = w.paste("r1", reply(BROKEN))
        self.assertEqual(view["status"], "not_proven")
        self.assertIn("no spec passed after 3 tries", view["note"])
        self.assertFalse(view["best"]["proven"])
        self.assertTrue(view["best"]["problems"])
        with self.assertRaises(kw.WizardError):
            w.paste("r1", reply(EXAMPLE))   # the turn is over: ATHENA isn't waiting any more

    def test_a_recipe_from_a_file_and_its_problems_sent_to_the_ai(self):
        w = self.wizard
        view = w.recipe("f1", EXAMPLE, "recipes.docx")
        self.assertEqual(view["status"], "proven")
        self.assertIn("recipes.docx", view["request"])
        view = w.recipe("f2", BROKEN, "recipes.docx")
        self.assertEqual(view["status"], "not_proven")
        view = w.send_problems("f2")
        self.assertEqual((view["status"], view["newest"]), ("waiting", "fix"))
        text = w.message("f2", instructions=False)
        self.assertTrue(text.startswith("I edited your spec by hand."))
        self.assertIn("GOLA", text)
        self.assertEqual(w.paste("f2", reply(EXAMPLE))["status"], "proven")

    def test_a_workbook_argument_needs_no_name_the_starter_passes_this_workbook(self):
        summary = (ROOT / "docs" / "demo" / "recipe_3_summary.vcl").read_text(encoding="utf-8")
        view = self.wizard.recipe("f1", summary, "recipe_3_summary.vcl")
        self.assertEqual(view["starter"], [{"name": "ws", "type": "Worksheet", "default": "NCR"}])
        saved = self.wizard.save("f1", {"ws": "NCR Register"})
        self.assertIn('SummariseNcrs(ThisWorkbook, ThisWorkbook.Worksheets("NCR Register"))', saved["bas"])
        self.assertEqual(saved["macro"], "RunSummariseNcrs")

    def test_the_workbook_goes_below_the_request(self):
        self.assertEqual(kw.request_text(REQUEST, None), REQUEST)
        text = kw.request_text(REQUEST, "The workbook orders.xlsx has 1 sheet:\n")
        self.assertEqual(text, f"{REQUEST}\n\n{kw.BOOK_HEADING}\nThe workbook orders.xlsx has 1 sheet:")
        self.wizard.ask("r1", REQUEST, "The workbook orders.xlsx has 1 sheet:")
        self.assertIn(kw.BOOK_HEADING, self.wizard.message("r1", instructions=False))

    def test_restore_rebuilds_every_run(self):
        actions = [["r1", "ask", REQUEST, None], ["r1", "paste", reply(BROKEN)], ["f1", "recipe", EXAMPLE, "a.vcl"],
                   ["r1", "paste", reply(EXAMPLE)]]
        for action in actions:
            getattr(self.wizard, {"ask": "ask", "paste": "paste", "recipe": "recipe"}[action[1]])(action[0], *action[2:])
        before = {id: self.wizard.view(id) for id in self.wizard.runs}
        again = kw.Wizard(self.data / "again", TODAY).restore(actions)
        self.assertEqual(again, before)

    def test_what_the_person_must_put_right(self):
        w = self.wizard
        for call, words in ((lambda: w.ask("r1", "too short"), "Write a little more"),
                            (lambda: w.paste("nope", "x"), "start it again"),
                            (lambda: w.recipe("f1", "  "), "empty")):
            with self.assertRaises(kw.WizardError) as caught:
                call()
            self.assertIn(words, str(caught.exception))
        w.ask("r1", REQUEST)
        for call, words in ((lambda: w.answer("r1", "x"), "hasn't asked"), (lambda: w.paste("r1", " "), "Paste"),
                            (lambda: w.save("r1"), "Only a proven"), (lambda: w.send_problems("r1"), "no recipe")):
            with self.assertRaises(kw.WizardError) as caught:
                call()
            self.assertIn(words, str(caught.exception))
        w.paste("r1", reply(EXAMPLE))
        with self.assertRaises(kw.WizardError) as caught:
            w.save("r1", {})
        self.assertIn("Fill in ws", str(caught.exception))


MATCH = "VERDICT: MATCH\nREASONS:\n- It deletes the cancelled orders and sorts the rest newest first.\n"
MISMATCH = "VERDICT: MISMATCH\nREASONS:\n- The request asks for oldest first.\n"


class Meaning(unittest.TestCase):   # the meaning check in ATHENA Offline (D176): ATHENA.exe's, by copy and paste
    def setUp(self):
        self.data = Path(tempfile.mkdtemp(prefix="athena meaning "))
        self.addCleanup(shutil.rmtree, self.data, True)
        self.wizard = kw.Wizard(self.data / "browser", TODAY)

    def proven(self, id="r1"):
        self.wizard.ask(id, REQUEST)
        self.assertEqual(self.wizard.paste(id, reply(EXAMPLE))["status"], "proven")

    def test_the_same_message_as_athena_exe(self):
        fake = FakeAI([QUESTION, reply(EXAMPLE), MATCH])
        exe = engine.Run(REQUEST, fake, self.data / "exe", TODAY)
        exe.start()
        self.assertEqual(exe.answer("The sheet is Orders."), "proven")
        exe.check_meaning()
        w = self.wizard
        w.ask("r1", REQUEST)
        w.paste("r1", QUESTION)
        w.answer("r1", "The sheet is Orders.")
        w.paste("r1", reply(EXAMPLE))
        self.assertIsNone(w.view("r1")["meaning"])
        self.assertTrue(w.view("r1")["can_check_meaning"])
        self.assertEqual(w.meaning_message("r1"), fake.checked[0])   # byte for byte what ATHENA.exe sends Claude Code
        view = w.meaning("r1", MATCH)
        self.assertEqual(view["meaning"], exe.shown_meaning())
        self.assertEqual((view["status"], view["best"]["number"]), ("proven", exe.proven().number))

    def test_a_mismatch_or_an_unreadable_answer_changes_nothing(self):
        self.proven()
        before = self.wizard.view("r1")
        for answer, verdict in ((MISMATCH, "MISMATCH"), ("Looks fine to me.", None)):
            view = self.wizard.meaning("r1", answer)
            self.assertEqual(view["meaning"]["verdict"], verdict)
            self.assertEqual({k: v for k, v in view.items() if k != "meaning"},
                             {k: v for k, v in before.items() if k != "meaning"})
        self.assertTrue(self.wizard.view("r1")["meaning"]["problem"].startswith("the answer was not in the fixed format"))
        saved = self.wizard.save("r1", {"ws": "Orders"})   # the person decides: it still saves
        self.assertTrue(saved["bas"].startswith("Attribute VB_Name"))

    def test_only_a_proven_request_is_checked(self):
        w = self.wizard
        w.ask("r1", REQUEST)   # waiting for the AI
        w.recipe("f1", EXAMPLE, "a.vcl")   # proven, but from a file: there is no request to compare it with
        w.ask("r2", REQUEST)
        w.paste("r2", reply(BROKEN))
        w.paste("r2", reply(BROKEN))
        self.assertEqual(w.paste("r2", reply(BROKEN))["status"], "not_proven")
        for id, words in (("r1", "Only a PROVEN recipe"), ("f1", "has no request"), ("r2", "Only a PROVEN recipe"),
                          ("nope", "start it again")):
            self.assertFalse(w.view(id)["can_check_meaning"]) if id != "nope" else None
            for call in (lambda: w.meaning_message(id), lambda: w.meaning(id, MATCH)):
                with self.subTest(id=id), self.assertRaises(kw.WizardError) as caught:
                    call()
                self.assertIn(words, str(caught.exception))
        self.proven("r3")
        with self.assertRaises(kw.WizardError) as caught:
            w.meaning("r3", "   ")
        self.assertIn("Paste the AI's whole answer", str(caught.exception))
        self.assertIsNone(w.view("r3")["meaning"])

    def test_the_workbook_description_and_the_answers_go_with_the_request(self):
        fake = FakeAI([QUESTION, reply(EXAMPLE), MATCH])
        book = "Sheet Orders: columns Order ID, Status, Order Date (invented rows)."
        exe = engine.Run(kw.request_text(REQUEST, book), fake, self.data / "exe", TODAY)
        exe.start()
        exe.answer("The sheet is Orders.")
        exe.check_meaning()
        w = self.wizard
        w.ask("r1", REQUEST, book)
        self.assertFalse(w.view("r1")["can_check_meaning"])
        w.paste("r1", QUESTION)
        self.assertEqual(w.view("r1")["status"], "question")
        with self.assertRaises(kw.WizardError):   # a question open: nothing proven yet
            w.meaning_message("r1")
        w.answer("r1", "The sheet is Orders.")
        w.paste("r1", reply(EXAMPLE))
        sent = w.meaning_message("r1")
        self.assertEqual(sent, fake.checked[0])
        self.assertIn(book, sent)
        self.assertIn("WHAT THE PERSON ADDED\n- The sheet is Orders.", sent)

    def test_restore_with_several_runs_and_verdicts(self):
        actions = [["r1", "ask", REQUEST, None], ["f1", "recipe", EXAMPLE, "a.vcl"], ["r2", "ask", REQUEST, None],
                   ["r1", "paste", reply(EXAMPLE)], ["r1", "meaning", MISMATCH], ["r2", "paste", reply(BROKEN)],
                   ["r2", "paste", reply(EXAMPLE)], ["r2", "meaning", "not a verdict"], ["r1", "meaning", MATCH]]
        w = self.wizard
        for action in actions:
            getattr(w, action[1])(action[0], *action[2:])
        before = {id: w.view(id) for id in w.runs}
        again = kw.Wizard(self.data / "again", TODAY).restore(actions)
        self.assertEqual(again, before)
        self.assertEqual((again["r1"]["meaning"]["verdict"], again["r2"]["meaning"]["verdict"], again["f1"]["meaning"]),
                         ("MATCH", None, None))

    def test_a_new_recipe_hides_the_verdict_and_restore_keeps_it(self):
        self.proven()
        self.wizard.meaning("r1", MATCH)
        actions = [["r1", "ask", REQUEST, None], ["r1", "paste", reply(EXAMPLE)], ["r1", "meaning", MATCH]]
        again = kw.Wizard(self.data / "again", TODAY).restore(actions)
        self.assertEqual(again["r1"]["meaning"]["verdict"], "MATCH")
        self.assertEqual(again, {"r1": self.wizard.view("r1")})
        self.wizard.runs["r1"].recheck(EXAMPLE)   # a new attempt of the same recipe
        self.assertIsNone(self.wizard.view("r1")["meaning"])


class Practice(unittest.TestCase):   # the practice-run check in ATHENA Offline (D177): ATHENA.exe's, by paste
    def setUp(self):
        self.data = Path(tempfile.mkdtemp(prefix="athena practice "))
        self.addCleanup(shutil.rmtree, self.data, True)
        self.wizard = kw.Wizard(self.data / "browser", TODAY)

    def test_the_same_verdict_as_athena_exe(self):
        exe = engine.Run(REQUEST, FakeAI([reply(EXAMPLE)]), self.data / "exe", TODAY)
        self.assertEqual(exe.start(), "proven")
        good = expected_lines([(engine.SPEC_NAME, exe.proven().proof.spec)], TODAY)
        w = self.wizard
        w.ask("r1", REQUEST)
        w.paste("r1", reply(EXAMPLE))
        w.save("r1", {"ws": "Orders"})
        before = w.view("r1")
        pastes = ["\r\n".join(good), "\n".join(good[:-3]),
                  "\n".join(line.replace("RESULT=", "RESULT=9", 1) if line.startswith("TEST ") else line for line in good)]
        for pasted in pastes:
            problems = exe.check_practice(pasted)
            got = w.check_practice("r1", pasted)
            self.assertEqual((got["agrees"], got["details"]), (not problems, problems[:20]))
            self.assertEqual(w.runs["r1"].practice_check, exe.practice_check)   # the same check, kept the same way
        tests = sum(1 for line in good if line.startswith("TEST "))
        self.assertEqual(w.check_practice("r1", pastes[0])["words"],
                         f"Excel gave the same answers as ATHENA's practice tests: {tests} tests, with the same results, "
                         "cell values and colours. The macro is ready to try on a copy of your workbook.")
        self.assertEqual(w.check_practice("r1", pastes[0])["details"], [])
        self.assertTrue(w.check_practice("r1", pastes[1])["words"].startswith("That isn't a whole practice run."))
        differing = len(exe.check_practice(pastes[2]))
        self.assertEqual(w.check_practice("r1", pastes[2])["words"],
                         f"Excel did something different from ATHENA's tests ({differing} differences). Don't use this "
                         "macro on real data yet: send the differences below, with the recipe, to Claude Code.")
        kept = w.runs["r1"].practice_check
        for unreadable in ["DATE 14/12/2026", "TEST results", "SPEC", "DATE", "\n".join(good[:3] + ["TEST x"])]:
            with self.assertRaises(kw.WizardError) as caught:   # the wrong sheet, or a cell that only looks like one
                w.check_practice("r1", unreadable)
            self.assertEqual(str(caught.exception), engine.PRACTICE_NOT_WHOLE)
            self.assertEqual(w.runs["r1"].practice_check, kept)   # refused before anything is kept
        self.assertEqual(w.view("r1"), before)   # advice only: the recipe, its status and the conversation stay

    def test_only_a_proven_macro_with_a_practice_run_is_checked(self):
        w = self.wizard
        w.ask("r1", REQUEST)
        with self.assertRaisesRegex(kw.WizardError, "Only a proven recipe has a practice run."):
            w.check_practice("r1", "PILOT 1 spec(s)")
        with self.assertRaisesRegex(kw.WizardError, "ATHENA lost this request"):
            w.check_practice("nobody", "PILOT 1 spec(s)")
        build = (ROOT / "vcl" / "examples" / "example4_build.vcl").read_text(encoding="utf-8")
        self.assertEqual(w.recipe("b1", build, "build.vcl")["status"], "proven")
        with self.assertRaisesRegex(kw.WizardError, r"^This recipe has no practice run: a set of macros \(BUILD\)"):
            w.check_practice("b1", "PILOT 1 spec(s)")
        document = (ROOT / "vcl" / "examples" / "example5_document.vcl").read_text(encoding="utf-8")
        self.assertEqual(w.recipe("d1", document, "letter.vcl")["status"], "proven")
        with self.assertRaises(kw.WizardError) as caught:   # runs in ATHENA Offline only: no macro, no practice run
            w.check_practice("d1", "PILOT 1 spec(s)")
        self.assertEqual(str(caught.exception), engine.OFFLINE_SAVE)
        self.assertEqual(w.recipe("f1", EXAMPLE, "orders.vcl")["status"], "proven")   # a file's recipe has one
        with self.assertRaisesRegex(kw.WizardError, "^Paste column A of the sheet ForgePilot first.$"):
            w.check_practice("f1", "  \n")
        good = expected_lines([(engine.SPEC_NAME, w.runs["f1"].proven().proof.spec)], TODAY)
        self.assertTrue(w.check_practice("f1", "\n".join(good))["agrees"])


class Suggest(unittest.TestCase):   # Suggest for the corpus in ATHENA Offline (D183): ATHENA.exe's, as one file
    def setUp(self):
        self.data = Path(tempfile.mkdtemp(prefix="athena suggest "))
        self.addCleanup(shutil.rmtree, self.data, True)
        self.wizard = kw.Wizard(self.data / "browser", TODAY)

    def candidate(self, got):
        self.assertEqual(sorted(got), ["name", "request", "text"])
        candidate = json.loads(got["text"])
        self.assertEqual(got["name"], f"ATHENA candidate {candidate['run']}.json")
        self.assertTrue(got["text"].isascii() and got["text"].endswith("}\n"))
        return candidate

    def test_the_same_files_as_athena_exe(self):
        exe = engine.Run(REQUEST, FakeAI([QUESTION, reply(EXAMPLE)]), self.data / "exe", TODAY)
        exe.start()
        self.assertEqual(exe.answer("The sheet is Orders."), "proven")
        folder, problems = exe.suggest()
        self.assertEqual(problems, [])
        w = self.wizard
        w.ask("r1", REQUEST)
        w.paste("r1", QUESTION)
        w.answer("r1", "The sheet is Orders.")
        view = w.paste("r1", reply(EXAMPLE))
        self.assertTrue(view["can_suggest"])
        self.assertEqual(view["suggest_request"], f"{REQUEST}\nDetails: The sheet is Orders.")   # what goes in, shown first
        got = w.suggest("r1", True)
        candidate = self.candidate(got)
        files = candidate["files"]
        self.assertEqual(sorted(files), ["meta.json", "spec.vcl", "task.txt"])
        for name in ("task.txt", "spec.vcl"):   # what ATHENA.exe's corpus_candidates/<run>/ holds, byte for byte
            self.assertEqual(files[name], (folder / name).read_text(encoding="utf-8"), name)
        ours, theirs = json.loads(files["meta.json"]), json.loads((folder / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual((ours.pop("id"), ours.pop("source")), (candidate["run"], "an AI chat (copy and paste) via ATHENA"))
        self.assertEqual((theirs.pop("id"), theirs.pop("source")), (folder.name, "fake via ATHENA"))
        self.assertEqual(ours, theirs)
        self.assertEqual(got["request"], view["suggest_request"])
        self.assertEqual(candidate["mutation"], ours["mutation"])
        self.assertEqual(candidate["tests"], [{"checks": row["checks"], "passed": True}
                                              for row in engine.test_rows(exe.proven().proof)])
        self.assertIs(candidate["invented_data_only"], True)
        kept = self.data / "browser" / "corpus_candidates" / candidate["run"]   # in ATHENA's own data, never data/
        self.assertEqual(sorted(p.name for p in kept.iterdir()), ["meta.json", "spec.vcl", "task.txt"])
        self.assertEqual(w.suggest("r1", True), got)   # asking again gives the same file

    def test_only_with_the_tick_and_only_a_person_s_proven_request(self):
        w = self.wizard
        w.ask("r1", REQUEST)   # waiting for the AI
        w.recipe("f1", EXAMPLE, "a.vcl")   # proven, but from a file: no request of the person's
        w.ask("r2", REQUEST)
        for _ in range(3):
            view = w.paste("r2", reply(BROKEN))
        self.assertEqual(view["status"], "not_proven")
        for id, words in (("r1", "Only a PROVEN recipe"), ("f1", "has no request of yours"), ("r2", "Only a PROVEN recipe"),
                          ("nope", "start it again")):
            if id != "nope":
                self.assertEqual((w.view(id)["can_suggest"], w.view(id)["suggest_request"]), (False, ""))
            with self.subTest(id=id), self.assertRaises(kw.WizardError) as caught:
                w.suggest(id, True)
            self.assertIn(words, str(caught.exception))
        w.ask("r3", REQUEST)
        w.paste("r3", reply(EXAMPLE))
        for tick in (False, None, "true", 1, [True]):   # only a real True is the tick
            with self.subTest(tick=tick), self.assertRaises(kw.WizardError) as caught:
                w.suggest("r3", tick)
            self.assertEqual(str(caught.exception), kw.UNTICKED)
        self.assertFalse((self.data / "browser" / "corpus_candidates").exists(), "nothing is kept without the tick")
        self.assertFalse(any((ROOT / "data").glob("**/corpus_candidates")))

    def test_the_workbook_description_goes_in_as_the_ai_saw_it(self):
        book = "Sheet Orders: columns Order ID, Status, Order Date (invented rows)."
        w = self.wizard
        w.ask("r1", REQUEST, book)
        view = w.paste("r1", reply(EXAMPLE))
        self.assertEqual(view["suggest_request"], kw.request_text(REQUEST, book))
        self.assertIn(kw.BOOK_HEADING, view["suggest_request"])
        candidate = self.candidate(w.suggest("r1", True))
        self.assertEqual(candidate["files"]["task.txt"], kw.request_text(REQUEST, book) + "\n")

    def test_what_the_corpus_refuses_is_said_in_plain_words_and_nothing_is_kept(self):
        long_book = "Sheet Orders: " + ", ".join(f"Invented column {n}" for n in range(1, 120))   # over 1,500 characters
        refused = "Not suggested: the request must be 20 to 1500 characters of plain characters, no accents or symbols"
        w = self.wizard
        w.ask("r0", REQUEST)
        self.assertEqual(w.paste("r0", reply(EXAMPLE))["suggest_refused"], "")
        for id, book in (("r1", long_book), ("r2", "Sheet Commandes: Numéro, État (invented rows).")):
            w.ask(id, REQUEST, book)
            view = w.paste(id, reply(EXAMPLE))
            self.assertEqual((view["status"], view["can_suggest"]), ("proven", True))
            self.assertEqual(view["suggest_refused"], refused)   # said at once, beside the request it is about
            self.assertEqual(view["suggest_request"], kw.request_text(REQUEST, book))
            # the corpus's own rule, asked before the slow part: the tests' strength is never measured for it
            with self.subTest(id=id), mock.patch.object(engine, "make_candidate", side_effect=AssertionError("measured")):
                for tick in (True, False):
                    with self.assertRaises(kw.WizardError) as caught:
                        w.suggest(id, tick)
                    self.assertEqual(str(caught.exception), refused)
        self.assertFalse((self.data / "browser" / "corpus_candidates").exists())


class Bridge(unittest.TestCase):
    def test_suggest_through_the_bridge(self):   # D183: the page's call, and only a JSON true is the tick
        folder = Path(tempfile.mkdtemp(prefix="athena bridge "))
        self.addCleanup(shutil.rmtree, folder, True)
        athena_web.wizard_reset(str(folder), "2026-11-16")
        athena_web.wizard_call("ask", "r1", json.dumps([REQUEST, None]))
        view = json.loads(athena_web.wizard_call("paste", "r1", json.dumps([reply(EXAMPLE)])))["view"]
        self.assertEqual((view["can_suggest"], view["suggest_request"], view["suggest_refused"]), (True, REQUEST, ""))
        for args in ([], [False], ["true"], [1]):
            bad = json.loads(athena_web.wizard_call("suggest", "r1", json.dumps(args)))
            self.assertEqual((bad["ok"], bad["message"]), (False, kw.UNTICKED), args)
        got = json.loads(athena_web.wizard_call("suggest", "r1", json.dumps([True])))
        self.assertTrue(got["ok"])
        self.assertEqual(json.loads(got["suggestion"]["text"])["files"]["task.txt"], REQUEST + "\n")

    def test_the_page_gets_canonical_json_and_words(self):
        folder = Path(tempfile.mkdtemp(prefix="athena bridge "))
        self.addCleanup(shutil.rmtree, folder, True)
        athena_web.wizard_reset(str(folder), "2026-11-16")
        view = json.loads(athena_web.wizard_call("ask", "r1", json.dumps([REQUEST, None])))
        self.assertEqual((view["ok"], view["view"]["status"]), (True, "waiting"))
        text = json.loads(athena_web.wizard_call("message", "r1", json.dumps([True])))["text"]
        self.assertTrue(text.startswith(PROMPT.rstrip("\n")))
        bad = json.loads(athena_web.wizard_call("answer", "r1", json.dumps(["x"])))
        self.assertEqual((bad["ok"], bad["message"]), (False, "The AI hasn't asked a question."))
        view = json.loads(athena_web.wizard_call("paste", "r1", json.dumps([reply(EXAMPLE)])))["view"]
        self.assertEqual(view["status"], "proven")
        saved = json.loads(athena_web.wizard_call("save", "r1", json.dumps([{"ws": "Orders"}])))
        self.assertTrue(saved["ok"] and saved["saved"]["bas"].startswith("Attribute VB_Name"))
        text = json.loads(athena_web.wizard_call("meaning_message", "r1", json.dumps([])))["text"]   # D176
        self.assertTrue(text.startswith(engine.MEANING_PROMPT.read_text(encoding="utf-8").rstrip("\n")))
        view = json.loads(athena_web.wizard_call("meaning", "r1", json.dumps([MATCH])))["view"]
        self.assertEqual(view["meaning"]["verdict"], "MATCH")
        result = json.loads(athena_web.wizard_call("practice", "r1", json.dumps(["PILOT 1 spec(s)"])))["result"]   # D177
        self.assertEqual((result["agrees"], result["words"][:29]), (False, "That isn't a whole practice r"))
        bad = json.loads(athena_web.wizard_call("practice", "r1", json.dumps([""])))
        self.assertEqual((bad["ok"], bad["message"]), (False, "Paste column A of the sheet ForgePilot first."))
        words = json.loads(athena_web.words())
        self.assertIn("Calibration", words["example"])
        self.assertEqual(len(words["prompt_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
