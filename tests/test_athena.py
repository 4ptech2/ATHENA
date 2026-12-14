"""Item 5 Phase 1 (D68 to D72): the ATHENA engine, its AI adapters, the starter macro and `vclc ask`,
all with a fake AI (nothing here needs Claude Code, a network or Excel)."""
import contextlib
import datetime
import io
import json
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "compiler"))
import athena_engine as K  # noqa: E402
from athena_ai import CLAUDE_COMMAND, CREATE_NO_WINDOW, AiError, ClaudeAI, FakeAI, render  # noqa: E402
from athena_ai import no_connection, read_stream  # noqa: E402
import re  # noqa: E402
from vba_lint import lint, public_helpers  # noqa: E402
from vcl_codegen import FORGELIB as FORGELIB_PATH  # noqa: E402
from vcl_parse import parse  # noqa: E402
from vcl_pilot import expected_lines  # noqa: E402
from vcl_codegen import CompileError, assemble, compile_text, starter_args, starter_sub  # noqa: E402

DAY = datetime.date(2026, 10, 21)
FORGELIB = FORGELIB_PATH.read_text(encoding="utf-8")
EXAMPLES = ROOT / "vcl" / "examples"
GOOD = (EXAMPLES / "example1_rev3.vcl").read_text(encoding="utf-8")    # RemoveCancelledAndSortByDate(ws)
FILES = (EXAMPLES / "example3_files.vcl").read_text(encoding="utf-8")   # FileJobReports(tracker, dump, jobs)
BUILD = (EXAMPLES / "example4_build.vcl").read_text(encoding="utf-8")   # NcrReview, modMain.Run
FAILING_TEST = 'COUNTIF(Orders![Status], "Cancelled") = 0 AND ERROR_COUNT = 0'
BROKEN_TEST = GOOD.replace(FAILING_TEST, 'COUNTIF(Orders![Status], "Cancelled") = 5 AND ERROR_COUNT = 0')
BROKEN_CHECK = GOOD.replace("OP       LET(removed, 0)\n", "OP       FROB(removed, 0)\n")
QUESTION = "```vcl\n# QUESTION: Which sheet holds the orders?\n```"
REQUEST = "In the Orders sheet, delete every cancelled order, then sort the rest by date, newest first."


def block(spec, before=""):
    return f"{before}\n```vcl\n{spec}```\n" if before else f"```vcl\n{spec}```\n"


class ReadReply(unittest.TestCase):
    def test_one_vcl_block_with_sentences_before_it(self):   # rule 13 allows two sentences before a reissue
        reply = K.read_reply(block(GOOD, "I fixed the date test. Here is the spec."))
        self.assertEqual((reply.kind, reply.text), ("spec", GOOD))
        self.assertEqual(reply.outside, "I fixed the date test. Here is the spec.")

    def test_the_tag_ignores_case_and_windows_line_endings(self):
        reply = K.read_reply(("```VCL\n" + GOOD + "```\n").replace("\n", "\r\n"))
        self.assertEqual((reply.kind, reply.text), ("spec", GOOD))

    def test_a_reply_without_a_block_that_starts_with_vcl(self):
        self.assertEqual(K.read_reply(GOOD), K.Reply("spec", GOOD, ""))

    def test_a_build_keeps_its_separator_lines(self):
        reply = K.read_reply(block(BUILD))
        self.assertEqual((reply.kind, reply.text), ("spec", BUILD))
        self.assertEqual(reply.text.count("\n---\n"), 4)

    def test_other_blocks_are_text_outside(self):
        reply = K.read_reply("```text\nnotes\n```\n" + block(GOOD))
        self.assertEqual((reply.kind, reply.text, reply.outside), ("spec", GOOD, "```text\nnotes\n```"))

    def test_a_question(self):
        self.assertEqual(K.read_reply(QUESTION), K.Reply("question", "Which sheet holds the orders?", ""))
        self.assertEqual(K.read_reply("# QUESTION: Which folder?").text, "Which folder?")

    def test_replies_that_cant_be_used(self):
        for text, code in [("Sure! I can help with that.", "K003"), (block(GOOD) + block(GOOD), "K001"),
                           ("```vcl\n\n```", "K002")]:
            reply = K.read_reply(text)
            self.assertEqual((reply.kind, reply.problem.code), ("none", code), text)


class Prove(unittest.TestCase):
    def test_a_good_task(self):
        proof = K.prove(GOOD, DAY)
        self.assertTrue(proof.ok)
        self.assertEqual((proof.kind, proof.name, len(proof.tests)), ("TASK", "RemoveCancelledAndSortByDate", 3))
        self.assertEqual(proof.canonical, GOOD)
        self.assertEqual(lint(proof.module), [])
        self.assertTrue(proof.module.startswith("' ATHENA module: RemoveCancelledAndSortByDate\n"))

    def test_a_check_error_stops_before_the_tests(self):
        proof = K.prove(BROKEN_CHECK, DAY)
        self.assertFalse(proof.ok)
        self.assertEqual(proof.tests, [])
        self.assertTrue(proof.errors and all(f.stage == "check" and f.code for f in proof.errors))
        self.assertTrue(K.feedback(proof)[0].startswith("spec.vcl:19: error: "))

    def test_a_failing_test_is_fed_back_with_its_code(self):
        proof = K.prove(BROKEN_TEST, DAY)
        self.assertEqual((proof.ok, len(proof.failing), proof.module), (False, 1, ""))
        lines = K.feedback(proof)
        self.assertIn("FAIL test   spec.vcl  (2/3 tests)", lines)
        self.assertTrue(any(line.strip().startswith("ASSERT: ") and line.endswith("[R051]") for line in lines))

    def test_a_question_is_not_proven(self):
        proof = K.prove("# QUESTION: Which sheet?\n", DAY)
        self.assertEqual([f.code for f in proof.errors], ["K004"])

    def test_a_build(self):
        proof = K.prove(BUILD, DAY)
        self.assertTrue(proof.ok)
        self.assertEqual((proof.kind, proof.name, len(proof.procedures)), ("BUILD", "NcrReview", 4))

    def test_test_strength(self):
        self.assertEqual(K.prove(GOOD, DAY).strength, None)
        caught, total = K.prove(GOOD, DAY, mutation=True).strength
        self.assertTrue(0 < caught <= total)


class Runs(unittest.TestCase):
    def setUp(self):
        self.data = Path(tempfile.mkdtemp())

    def run_with(self, *replies):
        ai = FakeAI(replies)
        return K.Run(REQUEST, ai, self.data, DAY), ai

    def test_a_spec_first_time(self):
        run, ai = self.run_with(block(GOOD, "Here it is."))
        self.assertEqual(run.start(), "proven")
        self.assertEqual(ai.seen, [[{"role": "user", "text": REQUEST}]])
        self.assertRegex(run.name, r"^\d{4}-\d\d-\d\d_\d{6}_in-the-orders-sheet$")
        self.assertEqual(sorted(p.name for p in run.folder.iterdir()),
                         ["attempt_1.vcl", "conversation.jsonl", "report.json", "report.txt", "request.txt"])
        report = json.loads((run.folder / "report.json").read_text(encoding="utf-8"))
        self.assertEqual((report["status"], report["best"], report["attempts"][0]["proven"]), ("proven", 1, True))
        lines = (run.folder / "conversation.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual([json.loads(line)["kind"] for line in lines], ["request", "reply"])

    def test_a_question_and_the_answer(self):
        run, ai = self.run_with(QUESTION, block(GOOD))
        self.assertEqual(run.start(), "question")
        self.assertEqual(run.question, "Which sheet holds the orders?")
        self.assertIn("The AI asks: Which sheet holds the orders?", run.report_lines())
        self.assertEqual(run.answer("The sheet is called Orders."), "proven")
        self.assertEqual([m["role"] for m in ai.seen[1]], ["user", "assistant", "user"])
        self.assertEqual(ai.seen[1][-1]["text"], "The sheet is called Orders.")
        self.assertEqual(run.ai_tries, 1)   # a question is not a try

    def test_a_repair(self):
        run, ai = self.run_with(block(BROKEN_TEST), block(GOOD, "The test counted wrong; fixed."))
        self.assertEqual(run.start(), "proven")
        repair = ai.seen[1][-1]["text"]
        self.assertTrue(repair.startswith("The VBA Forge toolchain checked your spec and it did not pass."))
        self.assertIn("[R051]", repair)
        self.assertEqual((run.best().number, len(run.attempts)), (2, 2))

    def test_a_reply_without_a_spec_is_a_try(self):
        run, ai = self.run_with("I would loop over the rows.", block(GOOD))
        self.assertEqual(run.start(), "proven")
        self.assertIn("[K003]", ai.seen[1][-1]["text"])
        self.assertFalse((run.folder / "attempt_1.vcl").exists())

    def test_give_up_after_three_tries(self):
        run, ai = self.run_with(block(BROKEN_CHECK), block(BROKEN_TEST), block(BROKEN_CHECK), block(GOOD))
        self.assertEqual(run.start(), "not_proven")
        self.assertEqual(len(ai.seen), 3)   # the first spec and 2 more tries (D68)
        self.assertEqual(run.best().number, 2)   # one failing TEST beats a spec that doesn't check
        self.assertEqual(run.note, "no spec passed after 3 tries: attempt 2 came closest; edit it and Re-check")
        self.assertEqual(run.recheck(GOOD), "proven")   # the person edits the spec and presses Re-check
        self.assertEqual((run.best().number, run.best().source), (4, "person"))

    def test_the_ai_gives_no_reply_and_a_retry(self):
        run, ai = self.run_with(AiError("Claude Code gave no reply within 300 seconds"), block(GOOD))
        self.assertEqual(run.start(), "ai_error")
        self.assertEqual(run.note, "the AI gave no reply: Claude Code gave no reply within 300 seconds")
        self.assertEqual(run.retry(), "proven")
        self.assertEqual(ai.seen[1], [{"role": "user", "text": REQUEST}])

    def test_too_many_questions(self):
        run, ai = self.run_with(*[QUESTION] * 4)
        status = run.start()
        for n in range(3):
            self.assertEqual(status, "question")
            status = run.answer(f"answer {n}")
        self.assertEqual(status, "not_proven")
        self.assertIn("more than 3 questions", run.note)

    def test_wrong_order(self):
        run, ai = self.run_with(block(GOOD))
        with self.assertRaises(ValueError):
            run.answer("no question was asked")
        with self.assertRaises(ValueError):
            run.save_module({"ws": "Orders"})
        run.start()
        with self.assertRaises(ValueError):
            run.start()

    def test_the_data_folder_is_never_in_the_repo(self):   # D69
        with self.assertRaises(ValueError):
            K.Run(REQUEST, FakeAI([]), ROOT / "logs", DAY)

    def test_two_runs_in_the_same_second(self):
        now = datetime.datetime(2026, 10, 31, 9, 15, 0)
        first = K.Run(REQUEST, FakeAI([]), self.data, DAY, now=now)
        second = K.Run(REQUEST, FakeAI([]), self.data, DAY, now=now)
        self.assertEqual(second.name, first.name + "_2")


class Turns(unittest.TestCase):   # the window's engine hooks (D74, D75)
    def setUp(self):
        self.data = Path(tempfile.mkdtemp())

    def run_with(self, *replies, **kwargs):
        ai = FakeAI(replies)
        return K.Run(REQUEST, ai, self.data, DAY, **kwargs), ai

    def test_progress(self):
        heard = []
        run, ai = self.run_with(block(BROKEN_TEST), block(GOOD), progress=lambda kind, info: heard.append((kind, info)))
        run.start()
        self.assertEqual([k for k, i in heard], ["asking", "checking", "testing", "tried", "asking", "checking",
                                                 "testing", "building", "tried"])
        self.assertEqual(heard[0][1], {"try": 1, "of": 3})
        self.assertEqual(heard[3][1], {"try": 1, "result": "2 of 3 practice tests passed", "proven": False})
        self.assertEqual(run.calls, 2)

    def test_each_turn_has_its_own_tries(self):
        run, ai = self.run_with(block(BROKEN_CHECK), QUESTION, block(BROKEN_TEST), block(BROKEN_TEST), block(GOOD))
        self.assertEqual(run.start(), "question")   # try 1, then a question (not a try)
        self.assertEqual(run.answer("Orders"), "proven")   # a new turn: 3 tries again, proven on its third
        self.assertEqual((run.ai_tries, run.turn_tries, run.best().number), (4, 3, 4))

    def test_a_change(self):
        run, ai = self.run_with(block(GOOD), "Now newest last.\n" + block(GOOD))
        with self.assertRaises(ValueError):
            run.follow_up("too early")
        run.start()
        self.assertEqual(run.follow_up("Sort oldest first instead."), "proven")
        self.assertEqual(ai.seen[1][-1], {"role": "user", "text": "Sort oldest first instead."})
        self.assertEqual(run.best().number, 2)

    def test_a_change_that_fails_shows_its_own_turn(self):
        run, ai = self.run_with(block(GOOD), block(BROKEN_TEST), block(BROKEN_TEST), block(BROKEN_TEST))
        run.start()
        self.assertEqual(run.follow_up("Add a total row."), "not_proven")
        self.assertIsNone(run.proven())   # the earlier proven recipe is not the one shown now
        with self.assertRaises(ValueError):
            run.save_module({"ws": "Orders"})

    def test_fix(self):
        run, ai = self.run_with(block(GOOD), block(GOOD))
        run.start()
        self.assertEqual(run.fix(GOOD), "proven")   # proven as edited: no AI call
        self.assertEqual(len(ai.seen), 1)
        self.assertEqual(run.fix(BROKEN_TEST), "proven")   # not proven as edited: the AI fixes it
        sent = ai.seen[1][-1]["text"]
        self.assertTrue(sent.startswith("I edited your spec by hand."))
        self.assertIn("```vcl\nVCL 0.7\n", sent)
        self.assertIn("[R051]", sent)
        self.assertEqual([a.source for a in run.attempts], ["ai", "person", "person", "ai"])

    def test_cancel(self):
        run, ai = self.run_with(block(GOOD))
        run.cancel()   # before the call: nothing is asked
        self.assertEqual(run.start(), "cancelled")
        self.assertEqual(ai.seen, [])
        self.assertEqual(run.retry(), "cancelled")   # still cancelled until ready()
        run.ready()
        self.assertEqual(run.retry(), "proven")
        self.assertEqual(run.report()["status"], "proven")

    def test_save_where_the_person_chose(self):
        run, ai = self.run_with(block(GOOD))
        run.start()
        dest = Path(tempfile.mkdtemp()) / "macros" / "mine.bas"
        self.assertEqual(run.save_module({"ws": "Orders"}, dest=dest), dest)
        self.assertEqual(dest.read_bytes(), (run.folder / "modAthenaRemoveCancelledAndSort.bas").read_bytes())

    def test_the_report_says_what_it_does(self):
        run, ai = self.run_with(block(GOOD))
        run.start()
        lines = run.report_lines()
        self.assertIn("What it does: Delete every cancelled order from the Orders sheet, then sort the rest by "
                      "order date, newest first.", lines)
        self.assertIn('  - anything on the sheet called "ws" in the recipe (Orders in the practice tests)', lines)


class Candidate(unittest.TestCase):   # Suggest for the corpus (D78)
    def setUp(self):
        self.data = Path(tempfile.mkdtemp())

    def proven(self, *replies):
        run = K.Run(REQUEST, FakeAI(replies or [block(GOOD)]), self.data, DAY)
        run.start()
        return run

    def test_the_candidate_goes_through_the_corpus_gates_and_stays_out_of_the_repo(self):
        run = self.proven()
        folder, problems = run.suggest()
        self.assertEqual(problems, [])
        self.assertEqual(folder, self.data / "corpus_candidates" / run.name)
        self.assertNotIn(str(ROOT / "data"), str(folder))
        meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual((meta["id"], meta["source"], meta["registers"], meta["family"]),
                         (run.name, "fake via ATHENA", [], ""))   # classified when it is added to data/

    def test_a_candidate_can_be_added_to_the_corpus(self):   # the same gates, with the register and family chosen
        import vcl_corpus
        folder, problems = self.proven().suggest()
        self.assertEqual(problems, [])
        real = vcl_corpus.DATA
        vcl_corpus.DATA = Path(tempfile.mkdtemp())   # never the repo's data/
        try:
            found = vcl_corpus.add_item("c900", (folder / "task.txt").read_text(encoding="utf-8"),
                                        (folder / "spec.vcl").read_text(encoding="utf-8"), ["ncr"], "clean",
                                        source="claude via ATHENA")
            self.assertEqual(found, [])
            self.assertTrue((vcl_corpus.DATA / "verified" / "c900" / "spec.vcl").exists())
        finally:
            vcl_corpus.DATA = real

    def test_the_request_keeps_the_answers_and_changes(self):
        run = self.proven(QUESTION, "```vcl\n" + GOOD + "```", "Done.\n```vcl\n" + GOOD + "```")
        run.answer("It is called Orders.")
        run.follow_up("Keep the cancelled rows on a sheet.")
        self.assertEqual(run.candidate_request(),
                         REQUEST + "\nDetails: It is called Orders.\nDetails: Keep the cancelled rows on a sheet.")

    def test_an_edit_by_hand_is_marked(self):
        run = self.proven()
        run.recheck(GOOD)
        folder, problems = run.suggest()
        self.assertEqual(problems, [])
        self.assertEqual(json.loads((folder / "meta.json").read_text(encoding="utf-8"))["source"],
                         "fake via ATHENA, edited by hand")

    def test_not_proven_has_no_candidate(self):
        run = self.proven(block(BROKEN_TEST), block(BROKEN_TEST), block(BROKEN_TEST))
        with self.assertRaises(ValueError):
            run.suggest()

    def test_a_spec_whose_tests_are_too_weak_is_refused_and_nothing_is_kept(self):
        import vcl_corpus
        real = vcl_corpus.mutate_report
        vcl_corpus.mutate_report = lambda text, snapshot=False, today=None: (3, 10, [(29, "'>' -> '>='")])
        try:
            folder, problems = self.proven().suggest()
        finally:
            vcl_corpus.mutate_report = real
        self.assertTrue(any("under the 90% floor" in line for line in problems), problems)
        self.assertTrue(any("survives: line 29" in line for line in problems))
        self.assertFalse(folder.exists())   # nothing is kept


class Words(unittest.TestCase):
    def test_changes_in_words(self):
        self.assertEqual(K.change_words('$ncr["Status"]'), 'the Status column of the sheet called "ncr" in the recipe')
        self.assertEqual(K.change_words('$tracker["Remark", "Balance", "Issued"]'),
                         'the Remark, Balance and Issued columns of the sheet called "tracker" in the recipe')
        self.assertEqual(K.change_words("$ws fills"), 'the fill colours of the sheet called "ws" in the recipe')
        self.assertEqual(K.change_words("$jobs files"),
                         'files in the folder called "jobs" in the recipe: it only adds copies, never deletes or moves')
        self.assertEqual(K.change_words("$book sheets"),
                         'the sheets of the workbook called "book" in the recipe: it may add or copy sheets')

    def test_summary_of_a_build(self):
        words = K.summary(K.prove(BUILD, DAY))
        self.assertTrue(words["does"].startswith("Mark every Open NCR"))
        self.assertEqual(len(words["steps"]), 4)
        self.assertEqual(len(words["assumes"]), 3)

    def test_what_a_recipe_fills_in_words(self):   # D122
        doc = (ROOT / "tests" / "data" / "doc_estimate.vcl").read_text(encoding="utf-8")
        words = K.summary(K.prove(doc, DAY, offline=True))
        self.assertEqual(words["changes"], ["nothing in any workbook: it fills a copy of your Word template and leaves the "
                                            "template as it is"])
        self.assertEqual(words["fills"][:2], ["field Est_No", "field Date"])
        self.assertIn("rows of table 2", words["fills"])
        self.assertIn("section Assumption", words["fills"])
        self.assertIn("columns of table 3", words["fills"])
        cells = "VCL 0.7\nTASK\nOP SET_VALUE(RANGE($ws, \"c6\"), 1)\nOP FORMAT(RANGE($ws, \"A1:B2\"), fill=red)\n" \
                "OP SET_VALUE(RANGE($ws, \"C6\"), 2)\nOP SET_VALUE(CELL($ws, 1, 1), 3)\n"
        self.assertEqual(K.fills_of(cells, "TASK"), ["cells by address: C6, A1:B2"])   # a literal address, once
        self.assertEqual(K.fills_of("VCL 0.7\nTASK\nOP SET_VALUE(CELL($ws, 1, 1), 3)\n", "TASK"), [])
        many = "\n".join(f'OP SET_VALUE(RANGE($ws, "A{i}"), 1)' for i in range(1, 6))
        self.assertEqual(K.fills_of(many, "TASK"), ["cells by address: A1, A2, A3, A4, A5"])
        fields = "\n".join(f"FIELD F{i} = 1" for i in range(40))
        shown = K.fills_of(fields, "DOCUMENT")
        self.assertEqual((len(shown), shown[-1]), (31, "and 10 more"))   # a long list is cut with a count

    def test_sheet_hints(self):
        self.assertEqual(K.sheet_hints(GOOD), {"ws": "Orders"})
        self.assertEqual(K.sheet_hints(FILES), {"tracker": "Tracker"})
        self.assertEqual(K.sheet_hints(BUILD), {"ncr": "NCR", "out": "Summary"})   # modMain.RunHeadless's

    def test_plain_results(self):
        self.assertEqual(K.plain_result(K.Attempt(1, "ai", K.read_reply("hello"), None)),
                         "the reply had no recipe in it")
        self.assertEqual(K.plain_result(K.Attempt(1, "ai", None, K.prove(BROKEN_CHECK, DAY))),
                         "the recipe broke 1 rule of the checker")


class Module(unittest.TestCase):
    def setUp(self):
        self.data = Path(tempfile.mkdtemp())

    def proven(self, spec):
        run = K.Run(REQUEST, FakeAI([block(spec)]), self.data, DAY)
        self.assertEqual(run.start(), "proven")
        return run

    def test_a_task_with_its_starter_macro(self):
        run = self.proven(GOOD)
        self.assertEqual(run.starter_args(), [("ws", "Worksheet")])
        path = run.save_module({"ws": "Orders"})
        self.assertEqual(path.name, "modAthenaRemoveCancelledAndSort.bas")   # 31 characters at most
        raw = path.read_bytes()
        raw.decode("ascii")
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))   # Windows line endings only
        first, module = raw.decode("ascii").split("\r\n", 1)
        self.assertEqual(first, 'Attribute VB_Name = "modAthenaRemoveCancelledAndSort"')
        module = module.replace("\r\n", "\n")
        self.assertEqual(lint(module), [])
        self.assertIn("Public Sub RunRemoveCancelledAndSortByDate()", module)
        self.assertIn('RemoveCancelledAndSortByDate(ThisWorkbook.Worksheets("Orders"))', module)
        report = (run.folder / "report.txt").read_text(encoding="utf-8")
        self.assertIn("4. Close the VBA editor. Press Alt+F8, choose RunRemoveCancelledAndSortByDate and click Run.",
                      report)

    def test_a_missing_value(self):
        run = self.proven(GOOD)
        with self.assertRaisesRegex(ValueError, r"needs a value for \$ws \(Worksheet\)"):
            run.save_module({})
        path = run.save_module({}, starter=False)
        self.assertNotIn("Public Sub RunRemove", path.read_text(encoding="ascii"))
        self.assertIn("No starter macro", (run.folder / "report.txt").read_text(encoding="utf-8"))

    def test_a_build_starts_with_its_own_run(self):
        run = self.proven(BUILD)
        self.assertIsNone(run.starter_args())
        path = run.save_module()
        self.assertEqual(path.name, "modAthenaNcrReview.bas")
        self.assertEqual(run.macro, "Run")
        self.assertEqual(lint(path.read_text(encoding="ascii").split("\n", 1)[1].replace("\r\n", "\n")), [])


class Practice(unittest.TestCase):   # the practice run beside the saved module (D81)
    def setUp(self):
        self.data = Path(tempfile.mkdtemp())

    def proven(self, spec):
        run = K.Run(REQUEST, FakeAI([block(spec)]), self.data, DAY)
        self.assertEqual(run.start(), "proven")
        return run

    def test_saved_beside_the_module(self):
        run = self.proven(GOOD)
        dest = self.data / "my macros" / "Orders tidy.bas"
        run.save_module({"ws": "Orders"}, dest=dest)
        self.assertEqual(run.practice_file, self.data / "my macros" / "Orders tidy_practice.bas")
        for path in (run.practice_file, run.folder / "modAthenaPractice.bas"):
            first, module = path.read_bytes().decode("ascii").split("\r\n", 1)
            self.assertEqual(first, 'Attribute VB_Name = "modAthenaPractice"')
            module = module.replace("\r\n", "\n")
            self.assertEqual(lint(module, public_helpers(FORGELIB)), [])
            self.assertEqual(re.findall(r"^Public (?:Sub|Function) (\w+)", module, re.M), ["TryOnPracticeData"])
            self.assertIn('If Not PilotBookIsSafe(Array("Orders")) Then', module)
            self.assertIn("RemoveCancelledAndSortByDate(ThisWorkbook.Worksheets(\"Orders\"))", module)
        report = (run.folder / "report.txt").read_text(encoding="utf-8")
        self.assertIn("Practice run: Orders tidy_practice.bas", report)
        self.assertIn("choose TryOnPracticeData and click Run", report)
        self.assertEqual(K.read_report(run.folder)["practice"], "Orders tidy_practice.bas")

    def test_not_wanted_or_not_possible(self):
        run = self.proven(GOOD)
        run.save_module({"ws": "Orders"}, practice=False)
        self.assertIsNone(run.practice_file)
        self.assertFalse((run.folder / "modAthenaPractice.bas").exists())
        build = self.proven(BUILD)
        build.save_module()
        self.assertIsNone(build.practice_file)
        self.assertIn("BUILD", build.practice_note)
        self.assertIn("No practice run: a set of macros (BUILD)", (build.folder / "report.txt").read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ValueError, "single macro"):
            build.check_practice("PILOT 1 spec(s)")

    def test_file_copies_get_a_sandbox(self):
        run = self.proven(FILES)
        run.save_module({"tracker": "Tracker", "dump": "C:\\Dump", "jobs": "C:\\Jobs"})
        module = run.practice_file.read_text(encoding="ascii")
        self.assertIn("root = ForgeSandbox_reports_01()", module)   # new folders below %TEMP%, as the pilot (D30)

    def test_every_proven_task_has_one_unless_it_is_given_a_workbook(self):
        """The committed specs and the verified and held-out corpus (all proven by their own tests): each TASK
        gets a lint-clean practice run, except those whose TESTs pass a whole workbook, which say why."""
        paths = sorted((ROOT / "specs").glob("*.vcl")) + sorted(
            (ROOT / "data").glob("v*/c*/spec.vcl")) + sorted((ROOT / "data").glob("eval/c*/spec.vcl"))
        self.assertGreaterEqual(len(paths), 60)
        built, declined = 0, {}
        for path in paths:
            text = path.read_text(encoding="utf-8")
            spec, problems = parse(text)
            self.assertEqual(problems, [], path)
            proof = types.SimpleNamespace(kind=spec["kind"], spec=text)
            module, why = K.practice_module(proof)
            if spec["kind"] != "TASK":
                self.assertIsNone(module)
                self.assertIn("BUILD", why)
            elif module is None:
                declined[path.parent.name] = why
            else:
                built += 1
                self.assertEqual(why, "")
                self.assertEqual(lint(module, public_helpers(FORGELIB)), [], path)
        templates = sorted(n for n, why in declined.items() if "look-alike KGC template" in why)   # D138: not built yet
        self.assertEqual(templates, sorted(path.parent.name for path in paths
                                           if re.search(r"^TASK$", path.read_text(encoding="utf-8"), re.M)
                                           and re.search(r"^FIXTURE\s+\S+\s+template=", path.read_text(encoding="utf-8"), re.M)))
        self.assertEqual(sorted(set(declined) - set(templates)), ["c028", "c048", "c128"])   # ADD_SHEET and COPY_SHEET take a Workbook argument
        for name, why in declined.items():
            if name not in templates:
                self.assertTrue(why.startswith("its practice tests give the macro a whole workbook"), why)
        self.assertGreaterEqual(built, 55)

    def test_an_odd_spec_never_stops_saving(self):
        """The practice run is an extra: if building it fails in any way, the macro is still saved."""
        run = self.proven(GOOD)
        with mock.patch.object(K, "pilot_module", side_effect=KeyError("boom")):
            run.save_module({"ws": "Orders"})
        self.assertIsNone(run.practice_file)
        self.assertIn("the practice run could not be built (KeyError: 'boom')", run.practice_note)
        self.assertTrue((run.folder / "modAthenaRemoveCancelledAndSort.bas").exists())
        self.assertIn("No practice run: the practice run could not be built",
                      (run.folder / "report.txt").read_text(encoding="utf-8"))

    def test_checking_what_excel_pasted(self):
        run = self.proven(GOOD)
        run.save_module({"ws": "Orders"})
        spec = run.proven().proof.spec
        good = expected_lines([(K.SPEC_NAME, spec)], datetime.date(2026, 11, 2))
        self.assertEqual(run.check_practice("\r\n".join(good) + "\r\n"), [])
        self.assertEqual(K.read_report(run.folder)["practice_check"],
                         {"agrees": True, "date": "2026-11-02", "differences": 0, "first": []})
        self.assertIn("Practice run in Excel (2026-11-02): Excel and ATHENA agree",
                      (run.folder / "report.txt").read_text(encoding="utf-8"))
        bad = [line.replace("ERRORS=0", "ERRORS=1", 1) if line.startswith("TEST 30 ") else line for line in good]
        found = run.check_practice("\n".join(bad))
        self.assertEqual(found, ["spec.vcl TEST line 30: Excel has 'TEST 30 RESULT=8 ERRORS=1', the interpreter "
                                 "'TEST 30 RESULT=8 ERRORS=0'"])
        self.assertIn("1 difference(s)", (run.folder / "report.txt").read_text(encoding="utf-8"))
        self.assertEqual((run.folder / "practice_paste.txt").read_text(encoding="utf-8").splitlines(), bad)
        self.assertIn("no DATE line", run.check_practice("")[-1])


class Starter(unittest.TestCase):   # the compiler's starter macro (D68, D72)
    def module(self, spec, values, body=GOOD):
        return assemble([compile_text(body), starter_sub(spec, values)], "test")

    def test_sheets_and_text_values(self):
        values = {"tracker": "Job Tracker", "dump": 'C:\\Dump "new"', "jobs": "C:\\Jobs"}
        module = assemble([compile_text(FILES), starter_sub(FILES, values)], "test")
        self.assertEqual(lint(module), [])
        self.assertIn('FileJobReports(ThisWorkbook.Worksheets("Job Tracker"), "C:\\Dump ""new""", "C:\\Jobs")', module)

    def test_a_sub_with_arguments(self):
        sub = GOOD.replace("KIND     Function", "KIND     Sub").replace("RET      Long\n", "")
        text = starter_sub(sub, {"ws": "Orders"})
        self.assertIn('Call RemoveCancelledAndSortByDate(ThisWorkbook.Worksheets("Orders"))', text)
        self.assertEqual(lint(assemble([compile_text(GOOD), text], "test")), [])

    def test_no_starter_for_a_sub_without_arguments(self):
        sub = GOOD.replace("KIND     Function", "KIND     Sub").replace("RET      Long\n", "") \
            .replace("ARGS     ws As Worksheet\n", "")
        self.assertIsNone(starter_args(sub))
        self.assertIsNone(starter_sub(sub, {}))

    def test_values_by_type(self):
        spec = GOOD.replace("ARGS     ws As Worksheet",
                            "ARGS     ws As Worksheet, n As Long, x As Double, ok As Boolean")
        text = starter_sub(spec, {"ws": "Orders", "n": "-5", "x": "1.5", "ok": "yes"})
        self.assertIn('ThisWorkbook.Worksheets("Orders"), -5, 1.5, True)', text)

    def test_values_that_are_refused(self):
        spec = GOOD.replace("ARGS     ws As Worksheet", "ARGS     ws As Worksheet, n As Long")
        for values, words in [({"ws": "Orders/2026", "n": "1"}, "a sheet name Excel allows"),
                              ({"ws": "Bestellungen \u00fcber", "n": "1"}, "plain ASCII text"),
                              ({"ws": "Orders", "n": "1\u0662"}, "a whole number"),
                              ({"ws": "Orders", "n": "99999999999"}, "a whole number"),
                              ({"ws": "Orders"}, r"needs a value for \$n")]:
            with self.assertRaisesRegex(CompileError, words, msg=values):
                starter_sub(spec, values)

    def test_types_the_starter_cant_pass(self):
        with self.assertRaisesRegex(CompileError, r"can't pass \$ws \(Range\)"):
            starter_sub(GOOD.replace("ws As Worksheet", "ws As Range"), {"ws": "A1"})
        with self.assertRaisesRegex(CompileError, "can't show a Range result"):
            starter_sub(GOOD.replace("RET      Long", "RET      Range"), {"ws": "Orders"})
        with self.assertRaisesRegex(CompileError, "BUILD starts with its modMain.Run"):
            starter_sub(BUILD, {})


def stream(reply, is_error=False):
    """What `claude -p --output-format stream-json --verbose` prints for one reply (Claude Code 2.1.337, D147)."""
    lines = [{"type": "system", "subtype": "init", "session_id": "s1", "tools": [], "model": "claude"}]
    if reply is not None:
        if not is_error:
            lines.append({"type": "assistant", "message": {"role": "assistant",
                                                           "content": [{"type": "text", "text": reply}]}})
        lines.append({"type": "result", "subtype": "success", "is_error": is_error, "result": reply,
                      "num_turns": 1, "session_id": "s1"})
    return "".join(json.dumps(line) + "\n" for line in lines).encode("utf-8")


RETRY_OFFLINE = (b'{"type":"system","subtype":"api_retry","attempt":1,"max_retries":10,"retry_delay_ms":600,'
                 b'"error_status":null,"error":"unknown","session_id":"s1"}\n')   # no connection at all (2.1.337)
RETRY_BUSY = (b'{"type":"system","subtype":"api_retry","attempt":1,"max_retries":10,"retry_delay_ms":600,'
              b'"error_status":529,"error":"overloaded","session_id":"s1"}\n')   # the servers answered: busy


class FakeProc:
    """One running Claude Code, as Recorder starts it: stdin keeps what ATHENA sent, stdout and stderr are what
    Claude Code prints. The first poll() is Claude Code running (`during` is called then); the next one finishes
    it, unless it hangs until it is stopped."""

    def __init__(self, recorder, args, returncode, stdout, stderr, hang, during, instant=False):
        self.recorder, self.args, self.pid = recorder, args, 4242
        self.code, self.hang, self.during = returncode, hang, during
        self.stdin = self
        self.stdout, self.stderr = io.BytesIO(stdout), io.BytesIO(stderr)
        self.polls, self.returncode = 0, None
        if instant:   # `claude auth status` answers at once
            self.returncode = returncode

    def write(self, data):   # stdin
        self.recorder.input = data

    def close(self):
        pass

    def poll(self):
        self.polls += 1
        if self.returncode is not None:
            return self.returncode
        if self.polls == 1:
            if self.during:
                self.during()
            return None
        if self.hang:
            return None
        self.returncode = self.code
        return self.code

    def kill(self):
        self.recorder.killed += 1
        self.returncode = -9

    def wait(self, timeout=None):
        return self.returncode


class Recorder:
    """Stands in for subprocess.Popen: keeps each call (`calls`; the `claude auth status` calls apart in `status`),
    what went to stdin, and how often Claude Code was stopped. Its stdout is `stdout` and then the stream-json of
    `reply` (`is_error` makes it an error reply). `raises` is an OSError Popen itself raises; `hang` is a Claude Code
    that never finishes; `status` is what `claude auth status` answers (signed in by default)."""

    SIGNED_IN = (0, b'{\n  "loggedIn": true,\n  "authMethod": "claude.ai",\n  "apiProvider": "firstParty",\n'
                    b'  "subscriptionType": "pro"\n}\n', b"")
    SIGNED_OUT = (1, b'{\n  "loggedIn": false,\n  "authMethod": "none",\n  "apiProvider": "firstParty"\n}\n', b"")

    def __init__(self, reply="```vcl\n# QUESTION: Which sheet?\n```", returncode=0, stderr=b"", stdout=b"",
                 raises=None, during=None, hang=False, status=SIGNED_IN, is_error=False):
        self.reply, self.returncode, self.stderr, self.stdout, self.raises = reply, returncode, stderr, stdout, raises
        self.during, self.hang, self.status_reply, self.is_error = during, hang, status, is_error
        self.calls, self.status, self.input, self.killed = [], [], None, 0

    def __call__(self, args, **kwargs):
        if isinstance(self.raises, OSError):
            raise self.raises
        if args[1:3] == ["auth", "status"]:
            self.status.append((args, kwargs))
            code, out, err = self.status_reply
            return FakeProc(self, args, code, out, err, False, None, instant=True)
        self.calls.append((args, kwargs))
        out = self.stdout + (stream(self.reply, self.is_error) if "-p" in args else b"")
        return FakeProc(self, args, self.returncode, out, self.stderr, self.hang, self.during)


class Clock:
    """Stands in for time.monotonic: every look is `step` seconds after the last, so a time limit passes at once."""

    def __init__(self, step=1000):
        self.now, self.step = 0, step

    def __call__(self):
        self.now += self.step
        return self.now


class Claude(unittest.TestCase):   # the Claude Code adapter (D147, after D72, D77 and D80 for Codex)
    CONVERSATION = [{"role": "user", "text": REQUEST}]
    PROGRAM = "/opt/claude/bin/claude"

    def claude(self, runner, windows=False, which=lambda name: Claude.PROGRAM, **kwargs):
        self.work = Path(tempfile.mkdtemp()) / "claude"
        return ClaudeAI(self.work, "THE PROMPT", popen=runner, which=which, windows=windows, **kwargs)

    def test_a_call(self):
        runner = Recorder()
        self.assertEqual(self.claude(runner).ask(self.CONVERSATION), "```vcl\n# QUESTION: Which sheet?\n```")
        (args, kwargs), = runner.calls
        self.assertEqual(args, [self.PROGRAM] + CLAUDE_COMMAND[1:])
        self.assertEqual(args[args.index("--tools") + 1], "")   # no tools: it can't run commands or read files
        for flag in ("-p", "--no-session-persistence", "--safe-mode", "--strict-mcp-config",
                     "--disable-slash-commands"):
            self.assertIn(flag, args)
        self.assertEqual(args[args.index("--permission-prompts") + 1], "none")
        self.assertEqual((kwargs["cwd"], kwargs["stdin"], kwargs["stdout"], kwargs["stderr"]),
                         (str(self.work), subprocess.PIPE, subprocess.PIPE, subprocess.PIPE))
        self.assertTrue(self.work.is_dir())   # an empty folder of its own, never the repo or the run folder
        self.assertNotIn("creationflags", kwargs)
        sent = runner.input.decode("utf-8")   # the whole prompt goes on stdin, never on the command line (D72)
        self.assertTrue(sent.startswith("THE PROMPT\n\nCONVERSATION\n"))
        self.assertTrue(sent.endswith(f"===== USER =====\n{REQUEST}\n"))

    def test_the_reply_is_read_from_the_stream(self):
        claude = self.claude(Recorder(reply="  the answer\n"))
        self.assertEqual(claude.ask(self.CONVERSATION), "the answer")
        text_only = stream("from the text block").replace(b'"type": "result"', b'"type": "other"')
        self.assertEqual(self.claude(Recorder(reply=None, stdout=b"not json\n" + text_only)).ask(self.CONVERSATION),
                         "from the text block")   # no result line: the assistant's text blocks

    def test_signed_in_is_asked_once(self):   # `claude auth status` before the first call (D80, D147)
        runner = Recorder()
        claude = self.claude(runner)
        claude.ask(self.CONVERSATION)
        claude.ask(self.CONVERSATION)
        self.assertEqual([args for args, kwargs in runner.status], [[self.PROGRAM, "auth", "status"]])
        self.assertEqual(len(runner.calls), 2)
        self.assertEqual(claude.signed_in(), (True, "signed in (claude.ai, pro)"))

    def test_signed_out_stops_before_claude_runs(self):
        runner = Recorder(status=Recorder.SIGNED_OUT)
        claude = self.claude(runner)
        with self.assertRaisesRegex(AiError, r"^Claude Code is not signed in \(`claude auth status` says: "
                                             r"loggedIn: false\)$"):
            claude.ask(self.CONVERSATION)
        with self.assertRaisesRegex(AiError, "not signed in"):
            claude.ping()
        self.assertEqual((runner.calls, len(runner.status)), ([], 2))   # asked again: they may have signed in since
        runner.status_reply = Recorder.SIGNED_IN
        self.assertTrue(claude.ask(self.CONVERSATION).startswith("```vcl"))

    def test_signed_in_answers(self):
        cases = [(Recorder.SIGNED_IN, (True, "signed in (claude.ai, pro)")),
                 ((0, b'{"loggedIn": true, "authMethod": "api_key"}', b""), (True, "signed in (api_key)")),
                 ((0, b'{"loggedIn": true}', b""), (True, "signed in")),
                 (Recorder.SIGNED_OUT, (False, "loggedIn: false")),
                 ((1, b"", b"error: unknown command 'auth'\n"), (None, "error: unknown command 'auth'")),
                 ((0, b'{"loggedIn": "maybe"}', b""), (None, '{"loggedIn": "maybe"}')),
                 ((2, b"", b""), (None, "exit code 2"))]
        for status, expected in cases:
            self.assertEqual(self.claude(Recorder(status=status)).signed_in(), expected)
        runner = Recorder(status=(1, b"", b"error: unknown command 'auth'\n"))   # can't say: carry on
        self.assertTrue(self.claude(runner).ask(self.CONVERSATION).startswith("```vcl"))

    def test_a_reply_that_says_signed_out(self):   # signed out after the first look (2.1.337's words)
        runner = Recorder(reply="Not logged in · Please run /login", is_error=True, returncode=1)
        claude = self.claude(runner)
        with self.assertRaisesRegex(AiError, r"^Claude Code is not signed in \(it says: Not logged in · Please run "
                                             r"/login\); run `claude auth login`$"):
            claude.ask(self.CONVERSATION)
        with self.assertRaises(AiError):
            claude.ask(self.CONVERSATION)
        self.assertEqual(len(runner.status), 2)   # looked again before the next call

    def test_an_error_reply(self):
        runner = Recorder(reply="API Error: 500 Internal server error", is_error=True, returncode=1)
        with self.assertRaisesRegex(AiError, r"^Claude Code stopped with an error: API Error: 500 Internal server "
                                             r"error$"):
            self.claude(runner).ask(self.CONVERSATION)

    def test_windows_opens_no_console(self):
        runner = Recorder()
        self.claude(runner, windows=True).ask(self.CONVERSATION)
        self.assertEqual(runner.calls[0][1]["creationflags"], CREATE_NO_WINDOW)
        self.assertEqual(runner.status[0][1]["creationflags"], CREATE_NO_WINDOW)

    def test_failures(self):
        cases = [(Recorder(), lambda name: None, "was not found: install it, run `claude auth login`"),
                 (Recorder(hang=True), None, "no reply within 300 seconds"),
                 (Recorder(raises=PermissionError("denied")), None, "could not start"),
                 (Recorder(reply=None, returncode=1, stderr=b"progress\nerror: boom\n"), None,
                  "exit code 1: progress | error: boom (is it signed in? run `claude auth login`)"),
                 (Recorder(reply=None), None, "finished without a reply"),
                 (Recorder(reply="  \n"), None, "finished without a reply")]
        for runner, which, words in cases:
            slow = {"clock": Clock()} if runner.hang else {}   # a time limit that passes at once
            claude = self.claude(runner, **slow, **({"which": which} if which else {}))
            with self.assertRaisesRegex(AiError, re.escape(words)):
                claude.ask(self.CONVERSATION)

    def test_ping_is_one_cheap_call(self):   # Test Claude (D77)
        runner = Recorder(reply="OK")
        self.assertEqual(self.claude(runner).ping(), "OK")
        (args, kwargs), = runner.calls
        self.assertEqual(args, [self.PROGRAM] + CLAUDE_COMMAND[1:])
        sent = runner.input.decode("utf-8")
        self.assertEqual(sent, "Reply with the single word OK. Do nothing else.")   # no Orchestrator prompt
        self.assertNotIn("THE PROMPT", sent)

    def test_ping_failures_are_the_same_errors(self):
        with self.assertRaisesRegex(AiError, "exit code 1"):
            self.claude(Recorder(reply=None, returncode=1, stderr=b"error: boom")).ping()
        with self.assertRaisesRegex(AiError, "finished without a reply"):
            self.claude(Recorder(reply="")).ping()
        self.assertEqual(FakeAI([]).ping(), "OK")

    def test_a_slow_claude_is_stopped(self):
        runner = Recorder(hang=True)
        with self.assertRaisesRegex(AiError, "^Claude Code gave no reply within 300 seconds$"):
            self.claude(runner, clock=Clock()).ask(self.CONVERSATION)
        self.assertEqual(runner.killed, 1)

    def test_the_help_check_has_a_short_limit(self):   # `claude --help` answers at once (D77)
        runner = Recorder(hang=True)
        found = self.claude(runner, clock=Clock(step=29)).check()   # 29 s is in time, 58 s is not
        self.assertEqual(found, ["Claude Code gave no reply within 30 seconds"])

    def test_offline_claude_is_stopped_at_once(self):   # it would retry for minutes with no connection (D147)
        runner = Recorder(hang=True, reply=None, stdout=stream(None) + RETRY_OFFLINE)
        with self.assertRaisesRegex(AiError, r"^Claude Code can't reach Anthropic's servers: it is retrying with no "
                                             r"connection$"):
            self.claude(runner).ask(self.CONVERSATION)   # the real clock: stopped long before 300 seconds
        self.assertEqual(runner.killed, 1)
        runner = Recorder(hang=True, reply=None, stdout=RETRY_OFFLINE, stderr=b"one\ntwo\nthree\nfour\n")
        with self.assertRaisesRegex(AiError, r"connection: two \| three \| four$"):
            self.claude(runner).ask(self.CONVERSATION)

    def test_a_retry_the_servers_answered_is_not_offline(self):   # busy servers: Claude Code retries, then replies
        runner = Recorder(stdout=RETRY_BUSY)
        self.assertTrue(self.claude(runner).ask(self.CONVERSATION).startswith("```vcl"))
        self.assertEqual(runner.killed, 0)

    def test_offline_lines_only_count_from_a_call(self):   # the help check is not watched: it answers at once
        runner = Recorder(stdout=" ".join(CLAUDE_COMMAND).encode() + b"\n" + RETRY_OFFLINE)
        self.assertEqual(self.claude(runner).check(), [])

    def test_the_stream_helpers(self):
        self.assertTrue(no_connection(RETRY_OFFLINE))
        for line in (RETRY_BUSY, b'{"type":"system","subtype":"init"}\n', b"api_retry error_status null\n",
                     b'{"api_retry": [}\n'):
            self.assertFalse(no_connection(line), line)
        result, texts = read_stream(b"junk\n[1, 2]\n" + stream("hello"))
        self.assertEqual((result["result"], texts), ("hello", ["hello"]))
        self.assertEqual(read_stream(b""), (None, []))

    def test_cancel(self):   # the window's Cancel, from another thread (D74)
        claude = None
        runner = Recorder(during=lambda: claude.cancel(), hang=True)
        claude = self.claude(runner)
        with self.assertRaisesRegex(AiError, "^cancelled$"):
            claude.ask(self.CONVERSATION)
        self.assertEqual(runner.killed, 1)
        with self.assertRaisesRegex(AiError, "^cancelled$"):   # until reset, nothing more starts
            claude.ask(self.CONVERSATION)
        self.assertEqual(len(runner.calls), 1)
        claude.reset()
        claude.popen = Recorder()
        self.assertTrue(claude.ask(self.CONVERSATION).startswith("```vcl"))

    def test_windows_stops_the_whole_tree(self):   # claude.cmd -> claude.exe (D80, D147)
        killed = []
        claude = None
        runner = Recorder(during=lambda: claude.cancel(), hang=True)
        claude = self.claude(runner, windows=True, kill_tree=killed.append)
        with self.assertRaisesRegex(AiError, "^cancelled$"):
            claude.ask(self.CONVERSATION)
        self.assertEqual((killed, runner.killed), ([4242], 1))   # taskkill /T by its PID, then the first process
        killed.clear()
        with self.assertRaises(AiError):
            self.claude(Recorder(hang=True), windows=False, kill_tree=killed.append, clock=Clock()).ping()
        self.assertEqual(killed, [])   # elsewhere one process is all there is

    def test_check_the_flags(self):
        full = " ".join(CLAUDE_COMMAND).encode()
        self.assertEqual(self.claude(Recorder(stdout=full)).check(), [])
        short = " ".join(f for f in CLAUDE_COMMAND if f != "--permission-prompts").encode()
        self.assertEqual(self.claude(Recorder(stdout=short)).check(),
                         ["`claude --help` doesn't list --permission-prompts: update the Claude Code command line in "
                          "settings.json"])
        self.assertEqual(self.claude(Recorder(stdout=full, returncode=1)).check(),
                         ["`claude --help` stopped with exit code 1"])
        self.assertIn("was not found", self.claude(Recorder(), which=lambda name: None).check()[0])

    def test_the_real_claude_help_lists_every_flag(self):   # from `claude --help`, Claude Code 2.1.337 (D147)
        help_lines = ["  --disable-slash-commands              Disable all skills and commands",
                      "  --no-session-persistence              Don't save sessions to disk; they can't",
                      "  --output-format <format>              Output format (only works with --print):",
                      "  --permission-prompts <target>         Who answers permission prompts with",
                      "  -p, --print                           Print response and exit (useful for",
                      "  --safe-mode                           Start with all customizations",
                      "  --strict-mcp-config                   Only use MCP servers from --mcp-config,",
                      '  --tools <tools...>                    Built-in tools to make available: "" for',
                      "                                        none, \"default\" for the default set, or",
                      "  --verbose                             Override the verbose setting"]
        runner = Recorder(stdout="\n".join(help_lines).encode())
        self.assertEqual(self.claude(runner).check(), [])

    def test_the_conversation(self):
        text = render("P", [{"role": "user", "text": "a"}, {"role": "assistant", "text": "b"},
                            {"role": "user", "text": "c"}])
        self.assertEqual(text.split("\n")[-9:], ["===== USER =====", "a", "", "===== YOUR EARLIER REPLY =====", "b",
                                                 "", "===== USER =====", "c", ""])


class Settings(unittest.TestCase):
    def test_defaults_and_overrides(self):
        data = Path(tempfile.mkdtemp())
        self.assertEqual(K.load_settings(data), {"ai": "claude", "claude_command": CLAUDE_COMMAND,
                                                 "claude_timeout": 300, "show_recipe": False,
                                                 "measure_strength": False, "data_controls_confirmed": False,
                                                 "practice_confirmed": False, "macro_folder": ""})
        (data / "settings.json").write_text('{"claude_timeout": 600}', encoding="utf-8")
        self.assertEqual(K.load_settings(data)["claude_timeout"], 600)
        self.assertIsInstance(K.make_ai(K.load_settings(data), data), ClaudeAI)
        settings = K.load_settings(data)
        settings["show_recipe"] = True
        K.save_settings(data, settings)
        self.assertEqual(K.load_settings(data), settings)
        for text, words in [('{"model": "x"}', "unknown settings model"), ('{"ai": "gpt"}', "claude or fake"),
                            ('{"claude_command": "claude -p"}', "a list of strings"),
                            ('{"claude_timeout": "300"}', "whole number of seconds"),
                            ('{"claude_timeout": 5}', "from 10 to 3600"),
                            ('{"show_recipe": "yes"}', "show_recipe must be true or false")]:
            (data / "settings.json").write_text(text, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, words):
                K.load_settings(data)
        with self.assertRaisesRegex(ValueError, "needs its replies"):
            K.make_ai({"ai": "fake"}, data)

    def test_settings_saved_with_codex_move_to_claude(self):   # D147
        data = Path(tempfile.mkdtemp())
        old = {"ai": "codex", "codex_command": ["codex", "exec", "--output-last-message", "{out}", "-"],
               "codex_timeout": 600, "show_recipe": True, "data_controls_confirmed": True,
               "practice_confirmed": True, "macro_folder": "D:\\Macros"}
        (data / "settings.json").write_text(json.dumps(old), encoding="utf-8")
        settings = K.load_settings(data)
        self.assertEqual(settings, {"ai": "claude", "claude_command": CLAUDE_COMMAND, "claude_timeout": 600,
                                    "show_recipe": True, "measure_strength": False,
                                    "data_controls_confirmed": False,   # asked again: it was ChatGPT's setting
                                    "practice_confirmed": True, "macro_folder": "D:\\Macros"})
        self.assertIsInstance(K.make_ai(settings, data), ClaudeAI)
        (data / "settings.json").write_text('{"codex_timeout": 120, "claude_timeout": 900}', encoding="utf-8")
        self.assertEqual(K.load_settings(data)["claude_timeout"], 900)   # a Claude setting wins
        (data / "settings.json").write_text('{"ai": "fake", "data_controls_confirmed": true}', encoding="utf-8")
        self.assertTrue(K.load_settings(data)["data_controls_confirmed"])   # nothing of Codex's: unchanged


class Ask(unittest.TestCase):   # python compiler/vclc.py ask
    def ask(self, *args, replies=()):
        import vclc
        data = Path(tempfile.mkdtemp())
        path = data / "replies.json"
        path.write_text(json.dumps(list(replies)), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), mock.patch.object(K, "ask_person", return_value=None):
            code = vclc.main(["vclc.py", "ask", REQUEST, "--ai", "fake", "--replies", str(path), "--data",
                              str(data / "ATHENA"), "--today", "2026-10-21", *args])
        runs = list((data / "ATHENA" / "runs").iterdir()) if (data / "ATHENA" / "runs").exists() else []
        return code, out.getvalue(), runs

    def test_a_proven_module(self):
        code, out, (run,) = self.ask("--arg", "ws=Orders", replies=[block(GOOD)])
        self.assertEqual(code, 0)
        self.assertIn("Status: PROVEN: the spec passed every check and every TEST", out)
        self.assertTrue((run / "modAthenaRemoveCancelledAndSort.bas").exists())
        self.assertIn(f"Run folder: {run}", out)

    def test_a_question_answered_on_the_command_line(self):
        code, out, _ = self.ask("--answer", "Orders", "--arg", "$ws=Orders", replies=[QUESTION, block(GOOD)])
        self.assertEqual(code, 0)
        self.assertIn("The AI asks: Which sheet holds the orders?", out)

    def test_an_unanswered_question(self):
        code, out, _ = self.ask(replies=[QUESTION])
        self.assertEqual(code, 1)
        self.assertIn('No answer given: run it again with --answer "..."', out)

    def test_no_starter_without_the_sheet_names(self):
        code, out, _ = self.ask(replies=[block(GOOD)])
        self.assertEqual(code, 0)
        self.assertIn("No starter macro", out)

    def test_not_proven(self):
        code, out, _ = self.ask(replies=[block(BROKEN_TEST)] * 3)
        self.assertEqual(code, 1)
        self.assertIn("Status: NOT PROVEN (no spec passed after 3 tries", out)

    def test_bad_options(self):
        self.assertEqual(self.ask("--arg", "ws")[0], 1)
        import vclc
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(vclc.main(["vclc.py", "ask", REQUEST, "--data", str(ROOT / "logs")]), 1)
        self.assertIn("inside the repo", out.getvalue())


class Packaging(unittest.TestCase):
    def test_the_engine_needs_nothing_from_tests(self):   # ATHENA.exe won't have tests/ (docs/athena-app.md)
        code = ("import sys; sys.path.insert(0, 'compiler'); sys.path.insert(0, 'app'); import athena_engine; "
                "import athena_controller; "
                "print(sorted(m for m in sys.modules\n"
                "             if m.startswith(('test', 'conformance', 'vcl_selftest', 'vclc'))))")
        done = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True)
        self.assertEqual(done.stdout.strip(), "[]")


if __name__ == "__main__":
    unittest.main()
