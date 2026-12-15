"""The work-ready check (D185): reader/ready_check.py and data/domain/ready_rules.json.

Every worker, name and number here is invented. The rules are Boss's of 15 Dec 2026: everyone needs a CV, Aadhaar,
bank details and a photo; a welder also a WPQ; a passport only for an overseas job; warn 30 days before expiry.
"""
import contextlib
import copy
import datetime as dt
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reader"))
sys.path.insert(0, str(ROOT / "compiler"))

import ready_check  # noqa: E402

AS_OF = dt.date(2026, 12, 15)
BASIC = ["CV", "Aadhaar", "Bank", "Photo"]


def person():
    return {"by": "BF OBS", "at": "2026-12-10T10:00:00Z", "changed": False}


def bf_cv(**changes):
    cv = {"candidateId": "", "trade": "Fitter", "personal": {"firstName": "Sample", "lastName": "Tester"},
          "ids": [{"type": "Aadhaar", "last4": "0124"}], "wpqs": [], "tradeTests": [], "ibrs": []}
    cv.update(changes)
    return cv


def worker(**changes):
    one = {"worker": "BFID-00-00042", "bfCv": bf_cv(), "documents": list(BASIC),
           "checked": {"personal.firstName": person(), "ids.Aadhaar.last4": person()}, "athenaChecked": [],
           "overseas": False}
    one.update(changes)
    return one


def passport(expiry, checked=True, filed=True, overseas=True, **changes):
    """A worker, overseas unless told, whose passport expires on `expiry` ("" for none on the BF CV)."""
    ids = [{"type": "Aadhaar", "last4": "0124"}, {"type": "Passport", "last4": "7781",
                                                   **({"expiryDate": expiry} if expiry else {})}]
    marks = {"personal.firstName": person(), "ids.Aadhaar.last4": person()}
    if checked:
        marks["ids.Passport.expiryDate"] = person()
    return worker(bfCv=bf_cv(ids=ids), documents=BASIC + (["Passport"] if filed else []), checked=marks,
                  overseas=overseas, **changes)


def wpq(number="WQ-1001", expiry="", process="GTAW", position="6G"):
    return {"number": number, "issuedBy": "", **({"expiryDate": expiry} if expiry else {}),
            "details": {"process": process, "position": position}}


class Check(unittest.TestCase):
    rules = None

    @classmethod
    def setUpClass(cls):
        cls.rules = ready_check.load_rules()

    def check(self, one):
        return ready_check.check(one, self.rules, AS_OF)

    def item(self, result, name):
        found = [i for i in result["items"] if i["item"] == name]
        self.assertEqual(len(found), 1, f"{name} should be listed once")
        return found[0]

    def statuses(self, result):
        return {i["item"]: i["status"] for i in result["items"]}

    def test_a_fitter_with_the_basic_set_filed_and_checked_is_ready(self):
        result = self.check(worker())
        self.assertTrue(result["ready"])
        self.assertEqual(self.statuses(result), {"CV": "ok", "Aadhaar": "ok", "Bank": "ok", "Photo": "ok"})
        self.assertEqual(result["counts"], {"ok": 4, "missing": 0, "expired": 0, "expiring": 0, "toCheck": 0})
        self.assertEqual((result["worker"], result["name"], result["trade"], result["overseas"]),
                         ("BFID-00-00042", "Sample Tester", "Fitter", False))

    def test_a_document_never_filed_is_missing_and_the_worker_is_not_ready(self):
        result = self.check(worker(documents=["CV", "Aadhaar", "Photo"]))
        self.assertFalse(result["ready"])
        self.assertEqual(self.item(result, "Bank")["status"], "missing")
        self.assertEqual(result["counts"], {"ok": 3, "missing": 1, "expired": 0, "expiring": 0, "toCheck": 0})

    def test_a_bf_cv_nobody_checked_is_to_check(self):
        result = self.check(worker(checked={}))
        self.assertEqual(self.item(result, "CV")["status"], "to-check")
        self.assertEqual(self.item(result, "Aadhaar")["status"], "to-check")
        self.assertFalse(result["ready"])

    def test_athena_s_own_check_counts_for_the_aadhaar_last_4(self):
        result = self.check(worker(checked={"personal.firstName": person()}, athenaChecked=["ids.Aadhaar.last4"]))
        aadhaar = self.item(result, "Aadhaar")
        self.assertEqual((aadhaar["status"], aadhaar["checkedBy"]), ("ok", "ATHENA"))
        self.assertTrue(result["ready"])

    def test_athena_s_check_does_not_count_for_a_pan(self):
        one = worker(bfCv=bf_cv(ids=[{"type": "Aadhaar", "last4": "0124"}, {"type": "PAN", "last4": "123F"}]),
                     documents=BASIC + ["PAN"], athenaChecked=["ids.PAN.last4"])
        self.assertEqual(self.item(self.check(one), "PAN")["status"], "to-check")

    def test_a_person_s_check_is_named_as_such(self):
        self.assertEqual(self.item(self.check(worker()), "Aadhaar")["checkedBy"], "person")

    def test_athena_s_check_does_not_count_for_a_passport(self):
        one = passport("2028-05-01", checked=False, athenaChecked=["ids.Passport.expiryDate"])
        self.assertEqual(self.item(self.check(one), "Passport")["status"], "to-check")

    def test_a_check_signed_by_athena_in_checked_is_not_a_person_s(self):
        marks = {"personal.firstName": person(), "ids.Aadhaar.last4": {**person(), "by": "ATHENA"}}
        self.assertEqual(self.item(self.check(worker(checked=marks)), "Aadhaar")["status"], "to-check")

    def test_aadhaar_filed_without_its_last_4_on_the_bf_cv_is_to_check(self):
        self.assertEqual(self.item(self.check(worker(bfCv=bf_cv(ids=[]))), "Aadhaar")["status"], "to-check")

    def test_a_welder_needs_a_wpq(self):
        result = self.check(worker(bfCv=bf_cv(trade="TIG Welder")))
        self.assertEqual(self.item(result, "WPQ")["status"], "missing")
        self.assertTrue(self.item(result, "WPQ")["required"])
        self.assertFalse(result["ready"])

    def test_a_welder_with_a_checked_wpq_is_ready(self):
        one = worker(bfCv=bf_cv(trade="Welder", wpqs=[wpq()]),
                     checked={**worker()["checked"], "wpqs.0.number": person()})
        result = self.check(one)
        self.assertEqual(self.item(result, "WPQ")["status"], "ok")
        self.assertTrue(result["ready"])

    def test_a_wpq_nobody_checked_is_to_check(self):
        result = self.check(worker(bfCv=bf_cv(trade="Welder", wpqs=[wpq()])))
        self.assertEqual(self.item(result, "WPQ")["status"], "to-check")

    def test_a_wpq_without_a_number_is_not_a_wpq(self):
        result = self.check(worker(bfCv=bf_cv(trade="Welder", wpqs=[wpq(number="")])))
        self.assertEqual(self.item(result, "WPQ")["status"], "missing")

    def test_a_trade_s_word_is_found_anywhere_in_the_trade(self):
        for trade, needs_wpq in (("Pipewelder", True), ("Pipe welder", True), ("WELDER-FITTER", True),
                                 ("Welding Helper", False), ("Fitter", False)):
            with self.subTest(trade):
                result = self.check(worker(bfCv=bf_cv(trade=trade)))
                self.assertEqual("WPQ" in self.statuses(result), needs_wpq)
                self.assertEqual(result["ready"], not needs_wpq)

    def test_a_trade_of_several_words_matches_however_it_is_spaced(self):
        rules = {**self.rules, "trades": {"pipe fitter": ["Trade test"]}}
        for trade, needs in (("Pipe Fitter", True), ("pipefitter", True), ("Pipe-fitter", True), ("Fitter", False)):
            with self.subTest(trade):
                result = ready_check.check(worker(bfCv=bf_cv(trade=trade)), rules, AS_OF)
                self.assertEqual("Trade test" in self.statuses(result), needs)

    def test_the_request_s_trade_comes_before_the_bf_cv_s(self):
        result = self.check(worker(trade="Welder", bfCv=bf_cv(trade="Helper")))
        self.assertEqual((result["trade"], self.item(result, "WPQ")["status"]), ("Welder", "missing"))

    def test_a_fitter_s_wpq_is_shown_but_never_required(self):
        one = worker(bfCv=bf_cv(wpqs=[wpq(expiry="2026-12-01")]),
                     checked={**worker()["checked"], "wpqs.0.number": person()})
        result = self.check(one)
        item = self.item(result, "WPQ")
        self.assertEqual((item["status"], item["required"]), ("expired", False))
        self.assertTrue(result["ready"])
        self.assertEqual(result["counts"]["expired"], 0)

    def test_expiry_boundaries(self):
        for expiry, status, days in (("2026-12-14", "expired", -1), ("2026-12-15", "expiring", 0),
                                     ("2027-01-14", "expiring", 30), ("2027-01-15", "ok", 31)):
            with self.subTest(expiry):
                item = self.item(self.check(passport(expiry)), "Passport")
                self.assertEqual((item["status"], item["date"], item["days"]), (status, expiry, days))

    def test_a_needed_document_that_expires_soon_keeps_the_worker_from_ready(self):
        result = self.check(passport("2027-01-05"))
        self.assertEqual(self.item(result, "Passport")["status"], "expiring")
        self.assertFalse(result["ready"])
        self.assertEqual(result["counts"], {"ok": 4, "missing": 0, "expired": 0, "expiring": 1, "toCheck": 0})

    def test_missing_comes_before_an_expiry_date(self):
        item = self.item(self.check(passport("2026-12-01", filed=False)), "Passport")
        self.assertEqual(item["status"], "missing")

    def test_expired_comes_before_to_check(self):
        item = self.item(self.check(passport("2026-12-01", checked=False)), "Passport")
        self.assertEqual(item["status"], "expired")
        self.assertEqual(item["why"], "Expired on 2026-12-01, 14 days ago. Not checked yet.")

    def test_expiring_comes_before_to_check(self):
        self.assertEqual(self.item(self.check(passport("2027-01-05", checked=False)), "Passport")["status"],
                         "expiring")

    def test_a_valid_date_nobody_checked_is_to_check(self):
        self.assertEqual(self.item(self.check(passport("2028-05-01", checked=False)), "Passport")["status"],
                         "to-check")

    def test_a_passport_filed_without_its_expiry_date_is_to_check(self):
        self.assertEqual(self.item(self.check(passport("")), "Passport")["status"], "to-check")

    def test_a_date_that_can_t_be_read_is_to_check(self):
        for text in ("2027-02-30", "05/01/2027", "soon", "1899-12-31"):
            with self.subTest(text):
                item = self.item(self.check(passport(text)), "Passport")
                self.assertEqual((item["status"], item["date"], item["days"]), ("to-check", None, None))
                self.assertEqual(item["why"], "Its expiry date on the BF CV can't be read.")

    def test_an_overseas_job_needs_a_passport(self):
        result = self.check(worker(overseas=True))
        self.assertEqual(self.item(result, "Passport")["status"], "missing")
        self.assertFalse(result["ready"])

    def test_a_job_at_home_lists_no_passport_unless_one_is_filed(self):
        self.assertNotIn("Passport", self.statuses(self.check(worker())))
        result = self.check(passport("2026-12-20", overseas=False))
        item = self.item(result, "Passport")
        self.assertEqual((item["status"], item["required"]), ("expiring", False))
        self.assertTrue(result["ready"])

    def test_the_best_of_several_wpqs_decides(self):
        cases = ((["2026-11-01", "2028-01-01"], {"wpqs.0.number", "wpqs.1.number"}, "ok"),
                 (["2026-11-01", "2028-01-01"], {"wpqs.0.number"}, "to-check"),
                 (["2026-11-01", "2027-01-01"], {"wpqs.0.number", "wpqs.1.number"}, "expiring"),
                 (["2026-11-01", "2026-12-01"], {"wpqs.0.number", "wpqs.1.number"}, "expired"),
                 (["2027-01-01", "2028-01-01"], {"wpqs.0.number"}, "to-check"))
        for expiries, marked, status in cases:
            with self.subTest(expiries=expiries, marked=marked):
                marks = {**worker()["checked"], **{path: person() for path in marked}}
                one = worker(bfCv=bf_cv(trade="Welder", wpqs=[wpq(f"WQ-{n}", e) for n, e in enumerate(expiries)]),
                             checked=marks)
                self.assertEqual(self.item(self.check(one), "WPQ")["status"], status)

    def test_of_two_good_wpqs_the_one_that_runs_longest_decides(self):
        marks = {**worker()["checked"], "wpqs.0.number": person(), "wpqs.1.number": person()}
        one = worker(bfCv=bf_cv(trade="Welder", wpqs=[wpq("WQ-1", "2027-06-01", "SMAW", "3G"),
                                                       wpq("WQ-2", "2028-01-01", "GTAW", "6G")]), checked=marks)
        item = self.item(self.check(one), "WPQ")
        self.assertEqual((item["status"], item["date"], item["detail"]), ("ok", "2028-01-01", "GTAW 6G"))

    def test_the_deciding_wpq_names_its_process_and_position(self):
        one = worker(bfCv=bf_cv(trade="Welder", wpqs=[wpq(expiry="2027-01-05")]),
                     checked={**worker()["checked"], "wpqs.0.number": person()})
        item = self.item(self.check(one), "WPQ")
        self.assertEqual((item["detail"], item["date"], item["days"]), ("GTAW 6G", "2027-01-05", 21))

    def test_optional_items_are_listed_only_when_present(self):
        bare = self.check(worker())
        self.assertEqual([i["item"] for i in bare["items"]], ["CV", "Aadhaar", "Bank", "Photo"])
        cv = bf_cv(ids=[{"type": "Aadhaar", "last4": "0124"}, {"type": "PAN", "last4": "123F"}],
                   tradeTests=[{"number": "TT-55", "trade": "Fitter", "expiryDate": "2026-12-31"}],
                   ibrs=[{"number": "IBR-9", "expiryDate": "2026-12-01"}])
        result = self.check(worker(bfCv=cv, documents=BASIC + ["PAN"]))
        self.assertEqual([i["item"] for i in result["items"]],
                         ["CV", "Aadhaar", "Bank", "Photo", "PAN", "Trade test", "IBR"])
        self.assertEqual({i["item"]: (i["status"], i["required"]) for i in result["items"][4:]},
                         {"PAN": ("to-check", False), "Trade test": ("expiring", False), "IBR": ("expired", False)})
        self.assertEqual([i["detail"] for i in result["items"][4:]], [None, "Fitter", None])
        self.assertTrue(result["ready"])

    def test_the_words_for_each_date(self):
        for expiry, why in (("2026-12-14", "Expired on 2026-12-14, 1 day ago."), ("2026-12-15", "Expires today."),
                            ("2026-12-16", "Expires on 2026-12-16, in 1 day."),
                            ("2027-01-05", "Expires on 2027-01-05, in 21 days."), ("2028-05-01", "Valid until 2028-05-01."),
                            ("", "Filed; its expiry date is not on the BF CV.")):
            with self.subTest(expiry):
                self.assertEqual(self.item(self.check(passport(expiry)), "Passport")["why"], why)

    def test_the_words_for_each_document(self):
        ready = self.check(worker())
        self.assertEqual({i["item"]: (i["why"], i["checkedBy"]) for i in ready["items"]},
                         {"CV": ("Filed, and a person checked the BF CV.", "person"),
                          "Aadhaar": ("Filed, and a person checked its last 4 digits.", "person"),
                          "Bank": ("Filed.", None), "Photo": ("Filed.", None)})
        not_yet = self.check(worker(documents=["CV", "Aadhaar"], checked={}, athenaChecked=["ids.Aadhaar.last4"]))
        self.assertEqual({i["item"]: i["why"] for i in not_yet["items"]},
                         {"CV": "Filed; nobody has checked the BF CV yet.",
                          "Aadhaar": "Filed, and ATHENA checked its last 4 digits.",
                          "Bank": "No bank details filed.", "Photo": "No photo filed."})
        self.assertEqual(self.item(self.check(worker(checked={})), "Aadhaar")["why"],
                         "Filed; nobody has checked its last 4 digits yet.")
        self.assertEqual(self.item(self.check(worker(bfCv=bf_cv(ids=[]))), "Aadhaar")["why"],
                         "Filed; its last 4 digits are not on the BF CV.")
        welder = self.check(worker(trade="Welder", overseas=True))
        self.assertEqual((self.item(welder, "WPQ")["why"], self.item(welder, "Passport")["why"]),
                         ("No WPQ on the BF CV.", "No passport filed."))

    def test_an_odd_bf_cv_never_breaks_the_check(self):
        odd = {"trade": 5, "personal": [], "ids": "none", "wpqs": [5, None, {"number": 7}, {"number": " "}],
               "tradeTests": {"number": "TT-1"}, "ibrs": [{"number": "IBR-1", "expiryDate": 20270101}]}
        result = self.check(worker(trade="Welder", bfCv=odd))
        self.assertEqual(self.statuses(result), {"CV": "ok", "Aadhaar": "to-check", "Bank": "ok", "Photo": "ok",
                                                 "WPQ": "missing", "IBR": "to-check"})
        self.assertEqual((result["name"], self.item(result, "IBR")["date"]), ("", None))
        self.assertEqual(self.check(worker(bfCv={}))["trade"], "")

    def test_no_identity_number_is_in_the_answer(self):
        cv = bf_cv(ids=[{"type": "Aadhaar", "last4": "0124"}, {"type": "PAN", "last4": "123F"},
                        {"type": "Passport", "last4": "7781", "expiryDate": "2027-01-05"}])
        text = json.dumps(self.check(worker(bfCv=cv, documents=BASIC + ["PAN", "Passport"], overseas=True)))
        for number in ("0124", "123F", "7781"):
            self.assertNotIn(number, text)

    def test_the_passport_example_of_the_plan(self):
        item = self.item(self.check(passport("2027-03-01")), "Passport")
        self.assertEqual((item["status"], item["days"]), ("ok", 76))
        self.assertIn("2027-03-01", item["why"])


class Rules(unittest.TestCase):
    def write(self, rules):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "rules.json"
        path.write_text(rules if isinstance(rules, str) else json.dumps(rules), encoding="utf-8")
        return path

    def good(self):
        return {"version": 1, "warnDays": 30, "everyone": ["CV"], "trades": {"welder": ["WPQ"]},
                "overseas": ["Passport"]}

    def test_the_shipped_rules_are_boss_s(self):
        rules = ready_check.load_rules()
        self.assertEqual((rules["warnDays"], rules["everyone"], rules["trades"], rules["overseas"]),
                         (30, ["CV", "Aadhaar", "Bank", "Photo"], {"welder": ["WPQ"]}, ["Passport"]))

    def test_a_good_file_loads(self):
        self.assertEqual(ready_check.load_rules(self.write(self.good()))["warnDays"], 30)

    def test_the_warning_window_comes_from_the_file(self):
        rules = ready_check.load_rules(self.write({**self.good(), "warnDays": 60}))
        item = ready_check.check(passport("2027-02-10"), rules, AS_OF)["items"][-1]
        self.assertEqual((item["item"], item["status"], item["days"]), ("Passport", "expiring", 57))

    def test_bad_files_are_refused_in_plain_words(self):
        good = self.good()
        for name, rules in (("not JSON", "{"), ("a list", "[]"), ("version 2", {**good, "version": 2}),
                            ("no version", {k: v for k, v in good.items() if k != "version"}),
                            ("warnDays 0", {**good, "warnDays": 0}), ("warnDays 366", {**good, "warnDays": 366}),
                            ("warnDays true", {**good, "warnDays": True}), ("warnDays text", {**good, "warnDays": "30"}),
                            ("an unknown item", {**good, "everyone": ["CV", "Visa"]}),
                            ("an item twice", {**good, "everyone": ["CV", "CV"]}),
                            ("an unknown entry", {**good, "colour": "blue"}),
                            ("trades not an object", {**good, "trades": ["welder"]}),
                            ("a trade's items not a list", {**good, "trades": {"welder": "WPQ"}}),
                            ("a trade word with digits", {**good, "trades": {"welder2": ["WPQ"]}}),
                            ("overseas not a list", {**good, "overseas": "Passport"})):
            with self.subTest(name):
                with self.assertRaises(ready_check.ReadyError):
                    ready_check.load_rules(self.write(rules))

    def test_a_missing_file_is_refused_in_plain_words(self):
        with self.assertRaises(ready_check.ReadyError):
            ready_check.load_rules(Path(tempfile.gettempdir()) / "no-such-ready-rules.json")


class Validate(unittest.TestCase):
    def body(self, **changes):
        return {"workers": [worker(**changes)]}

    def test_a_good_body_gives_the_date_and_the_workers(self):
        as_of, workers = ready_check.validate({"asOf": "2026-12-15", "workers": [worker()]})
        self.assertEqual((as_of, [w["worker"] for w in workers]), (AS_OF, ["BFID-00-00042"]))

    def test_without_as_of_the_day_is_today(self):
        as_of, _ = ready_check.validate(self.body(), today=dt.date(2027, 1, 2))
        self.assertEqual(as_of, dt.date(2027, 1, 2))

    def test_optional_parts_may_be_left_out(self):
        one = worker()
        for key in ("checked", "athenaChecked", "overseas"):
            del one[key]
        _, (only,) = ready_check.validate({"workers": [one]})
        self.assertEqual(ready_check.check(only, ready_check.load_rules(), AS_OF)["items"][0]["status"], "to-check")

    def test_bad_bodies_are_refused_in_plain_words(self):
        many = [worker(worker=f"w{n}") for n in range(ready_check.MAX_WORKERS + 1)]
        for name, body in (("not an object", []), ("no workers", {}), ("no worker in the list", {"workers": []}),
                           ("too many workers", {"workers": many}),
                           ("a date in another form", {"asOf": "15-12-2026", "workers": [worker()]}),
                           ("a date that does not exist", {"asOf": "2026-02-30", "workers": [worker()]}),
                           ("a worker that is not an object", {"workers": ["BFID-00-00042"]}),
                           ("a worker id with a space", self.body(worker="BFID 01")),
                           ("a worker id too long", self.body(worker="x" * 65)),
                           ("no BF CV", {"workers": [{k: v for k, v in worker().items() if k != "bfCv"}]}),
                           ("a BF CV that is not an object", self.body(bfCv="cv")),
                           ("no documents", {"workers": [{k: v for k, v in worker().items() if k != "documents"}]}),
                           ("documents not a list", self.body(documents="CV")),
                           ("too many documents", self.body(documents=["Other"] * 201)),
                           ("an unknown kind", self.body(documents=["CV", "Pasport"])),
                           ("checked not an object", self.body(checked=["ids.Aadhaar.last4"])),
                           ("checked too big", self.body(checked={f"p{n}": person() for n in range(501)})),
                           ("a checked path too long", self.body(checked={"p" * 121: person()})),
                           ("a check without changed", self.body(checked={"ids.Aadhaar.last4": {"by": "BF OBS",
                                                                                                "at": "x"}})),
                           ("a check with no reviewer", self.body(checked={"ids.Aadhaar.last4": {**person(), "by": " "}})),
                           ("a check signed by ATHENA", self.body(checked={"ids.Aadhaar.last4": {**person(),
                                                                                                "by": "ATHENA"}})),
                           ("changed not true or false", self.body(checked={"ids.Aadhaar.last4": {**person(),
                                                                                                  "changed": "no"}})),
                           ("athenaChecked not a list", self.body(athenaChecked="ids.Aadhaar.last4")),
                           ("athenaChecked with a number", self.body(athenaChecked=[4])),
                           ("overseas not true or false", self.body(overseas="yes")),
                           ("a trade that is not text", self.body(trade=7)),
                           ("a trade too long", self.body(trade="w" * 61))):
            with self.subTest(name):
                with self.assertRaises(ready_check.ReadyError):
                    ready_check.validate(body)

    def test_the_kinds_are_ds_4_s(self):
        try:
            import doc_files
        except ImportError as missing:   # doc_files needs openpyxl and pypdfium2 (requirements-reader.txt)
            self.skipTest(f"doc_files needs {missing.name}")
        self.assertEqual(set(ready_check.KINDS), {names[0] for names in doc_files.KINDS.values()})


class Sheets(unittest.TestCase):
    def results(self):
        rules = ready_check.load_rules()
        ready = worker(worker="BFID-00-00001", bfCv=bf_cv(personal={"firstName": "Asha", "lastName": "Sample"}))
        welder = worker(worker="BFID-00-00002", trade="Welder", overseas=True, documents=["CV", "Aadhaar", "Passport"],
                        bfCv=bf_cv(personal={"firstName": "Bala", "lastName": "Sample"},
                                   ids=[{"type": "Aadhaar", "last4": "0124"},
                                        {"type": "Passport", "last4": "7781", "expiryDate": "2027-01-05"}],
                                   wpqs=[wpq(expiry="2026-12-01")]))
        helper = worker(worker="BFID-00-00003", checked={}, bfCv=bf_cv(trade="",
                        personal={"firstName": "Chandra", "lastName": ""}, ibrs=[{"number": "IBR-9",
                                                                                 "expiryDate": "2027-06-30"}]))
        return [ready_check.check(one, rules, AS_OF) for one in (ready, welder, helper)]

    def test_the_three_sheets(self):
        spec = ready_check.sheets(self.results())
        self.assertEqual([s["name"] for s in spec["sheets"]], ["Ready list", "Expiry dates", "Summary"])
        ready_list, expiry, summary = spec["sheets"]
        self.assertEqual(ready_list["columns"],
                         ["BF ID", "Name", "Trade", "Ready", "Missing", "Expired", "Expiring", "To check"])
        self.assertEqual(ready_list["rows"], [
            ["BFID-00-00001", "Asha Sample", "Fitter", "Yes", "", "", "", ""],
            ["BFID-00-00002", "Bala Sample", "Welder", "No", "Bank, Photo", "WPQ", "Passport", ""],
            ["BFID-00-00003", "Chandra", "", "No", "", "", "", "CV, Aadhaar"]])
        self.assertEqual(expiry["columns"], ["BF ID", "Name", "Document", "Needed", "Expires", "Days left", "Status"])
        self.assertEqual(expiry["rows"], [
            ["BFID-00-00002", "Bala Sample", "WPQ GTAW 6G", "Yes", {"date": "2026-12-01"}, -14, "Expired"],
            ["BFID-00-00002", "Bala Sample", "Passport", "Yes", {"date": "2027-01-05"}, 21, "Expiring"],
            ["BFID-00-00003", "Chandra", "IBR", "No", {"date": "2027-06-30"}, 197, "To check"]])
        self.assertEqual(summary["columns"], ["Trade", "Workers", "Ready", "Not ready"])
        self.assertEqual(summary["rows"], [["Fitter", 1, 1, 0], ["Welder", 1, 0, 1], ["No trade", 1, 0, 1],
                                           ["All workers", 3, 1, 2]])

    def test_the_summary_counts_a_trade_however_it_is_written(self):
        rules = ready_check.load_rules()
        results = [ready_check.check(worker(worker=f"BFID-00-0001{n}", bfCv=bf_cv(trade=trade)), rules, AS_OF)
                   for n, trade in enumerate(("fitter", "Fitter ", "Rigger"))]
        self.assertEqual(ready_check.sheets(results)["sheets"][2]["rows"],
                         [["fitter", 2, 2, 0], ["Rigger", 1, 1, 0], ["All workers", 3, 3, 0]])

    def test_the_list_makes_a_workbook(self):
        try:
            import athena_fill
            import openpyxl
        except ImportError as missing:
            self.skipTest(f"the Excel list needs {missing.name}")
        import io
        book = openpyxl.load_workbook(io.BytesIO(athena_fill.workbook(ready_check.sheets(self.results()))))
        self.assertEqual(book.sheetnames, ["Ready list", "Expiry dates", "Summary"])
        self.assertEqual(book["Expiry dates"]["E2"].value.date(), dt.date(2026, 12, 1))
        self.assertEqual(book["Summary"]["A5"].value, "All workers")



class Command(unittest.TestCase):
    """`cv_read.py ready` (D185): the list on Boss's PC from the service's kept records, the reader's drafts and
    docs-apply's documents.json. Every record here is invented."""

    @classmethod
    def setUpClass(cls):
        try:
            import openpyxl  # noqa: F401
        except ImportError as missing:
            raise unittest.SkipTest(f"the Excel list needs {missing.name}")
        import cv_read
        cls.cv_read = cv_read

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        kept = self.folder / "checked"
        kept.mkdir()
        # a person checked the BF CV; ATHENA checked the Aadhaar's last 4 in a record kept before D179 ("kronosChecked")
        (kept / "BFID-00-00001.json").write_text(json.dumps({
            "id": "BFID-00-00001", "at": "2026-12-10T10:00:00",
            "saved": bf_cv(personal={"firstName": "Asha", "lastName": "Sample"}),
            "checked": {"personal.firstName": person()}, "kronosChecked": ["ids.Aadhaar.last4"]}), encoding="utf-8")
        draft = {"mobile": "", "files": [], "pageCount": 1, "problems": [], "extraction": {"fields": {}}}
        athena = {"ids.Aadhaar.last4": {"by": "ATHENA", "proof": "two documents agree", "master": "agrees"}}
        (self.folder / "drafts.json").write_text(json.dumps({
            "BFID-00-00001": {**draft, "bfCv": bf_cv(personal={"firstName": "Draft", "lastName": "Only"})},
            "BFID-00-00002": {**draft, "extraction": {"fields": {}, "checkedBy": athena}, "bfCv": bf_cv(
                trade="Welder", personal={"firstName": "Bala", "lastName": "Sample"},
                ids=[{"type": "Aadhaar", "last4": "0124"},
                     {"type": "Passport", "last4": "7781", "expiryDate": "2027-01-05"}])},
            "BFID-00-00003": {**draft, "bfCv": bf_cv(personal={"firstName": "Chandra", "lastName": "Sample"})},
            "BFID-00-00004": {**draft, "bfCv": bf_cv(personal={"firstName": "Devi", "lastName": "Sample"})}}),
            encoding="utf-8")

        def filed(*kinds, left=False):
            return {"folders": ["invented"], "left": left,
                    "files": [{"path": f"invented/{n}.pdf", "name": f"{n}.pdf", "kind": kind}
                              for n, kind in enumerate(kinds)]}
        (self.folder / "documents.json").write_text(json.dumps({"workers": {
            "BFID-00-00001": filed("CV", "Aadhaar", "Bank", "Photo"),
            "BFID-00-00002": filed("CV", "Aadhaar", "Passport"),
            "BFID-00-00003": filed("CV", left=True),
            # "Selfie": a kind the check does not know, which is left out
            "BFID-00-00005": filed("CV", "Photo", "Photo", "Selfie")}}), encoding="utf-8")
        self.out = self.folder / "lists"

    def run_ready(self, *extra, sources=("checked", "drafts", "documents")):
        args = ["ready", "--as-of", "2026-12-15", "--out", str(self.out), *extra]
        for source in sources:
            args += [f"--{source}", str(self.folder / ("checked" if source == "checked" else f"{source}.json"))]
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = self.cv_read.main(args)
        return code, printed.getvalue().splitlines()

    def rows(self, path, sheet):
        import openpyxl
        book = openpyxl.load_workbook(path)
        return [[("" if cell is None else cell) for cell in row] for row in book[sheet].iter_rows(min_row=2,
                                                                                               values_only=True)]

    def test_the_counts_and_the_list(self):
        code, lines = self.run_ready()
        self.assertEqual(code, 0)
        target = self.out / "ready-2026-12-15.xlsx"
        self.assertEqual(lines, [
            "Workers: 4 (1 ready, 3 not ready)",
            "Needed items not OK: 9 missing, 0 expired, 0 expiring, 2 to check",
            "Dated documents: 1 expiring within 30 days, 0 expired",
            "Workers with no entry in documents.json: 1",
            "Workers in documents.json with no BF CV: 1",
            "Workers marked Left, not listed: 1",
            f"The list: {target}"])
        self.assertEqual(self.rows(target, "Ready list"), [
            ["BFID-00-00001", "Asha Sample", "Fitter", "Yes", "", "", "", ""],
            ["BFID-00-00002", "Bala Sample", "Welder", "No", "Bank, Photo, WPQ", "", "", "CV"],
            ["BFID-00-00004", "Devi Sample", "Fitter", "No", "CV, Aadhaar, Bank, Photo", "", "", ""],
            ["BFID-00-00005", "", "", "No", "Aadhaar, Bank", "", "", "CV"]])
        expiry = self.rows(target, "Expiry dates")
        self.assertEqual(len(expiry), 1)
        self.assertEqual(expiry[0][:4] + expiry[0][5:], ["BFID-00-00002", "Bala Sample", "Passport", "No", 21,
                                                          "Expiring"])

    def test_only_counts_are_printed(self):
        _, lines = self.run_ready()
        for word in ("BFID", "Asha", "Bala", "Devi", "Chandra", "0124", "7781"):
            self.assertNotIn(word, "\n".join(lines[:-1]))

    def test_a_kept_record_wins_over_the_draft(self):
        self.run_ready()
        first = self.rows(self.out / "ready-2026-12-15.xlsx", "Ready list")[0]
        self.assertEqual(first[:4], ["BFID-00-00001", "Asha Sample", "Fitter", "Yes"])

    def test_a_second_list_never_replaces_the_first(self):
        self.run_ready()
        first = (self.out / "ready-2026-12-15.xlsx").read_bytes()
        code, lines = self.run_ready("--overseas")
        self.assertEqual(code, 0)
        self.assertEqual(lines[-1], f"The list: {self.out / 'ready-2026-12-15-2.xlsx'}")
        self.assertEqual((self.out / "ready-2026-12-15.xlsx").read_bytes(), first)

    def test_an_overseas_job_needs_the_passport(self):
        self.run_ready("--overseas")
        rows = self.rows(self.out / "ready-2026-12-15.xlsx", "Ready list")
        self.assertEqual(rows[0][3:6], ["No", "Passport", ""])
        self.assertEqual(rows[1][4:7], ["Bank, Photo, WPQ", "", "Passport"])

    def test_without_documents_json_nothing_counts_as_filed(self):
        code, lines = self.run_ready(sources=("checked", "drafts"))
        self.assertEqual(code, 0)
        self.assertIn("No documents.json was given, so no document counts as filed.", lines)
        rows = self.rows(self.out / "ready-2026-12-15.xlsx", "Ready list")
        self.assertEqual([row[0] for row in rows], [f"BFID-00-0000{n}" for n in (1, 2, 3, 4)])
        self.assertEqual(rows[0][3:5], ["No", "CV, Aadhaar, Bank, Photo"])

    def test_a_record_that_can_t_be_read_is_counted_and_the_rest_are_listed(self):
        (self.folder / "checked" / "BFID-00-00009.json").write_text("not a record", encoding="utf-8")
        (self.folder / "checked" / "BFID-00-00008.json").write_text(json.dumps(
            {"id": "BFID-00-00008", "saved": {}, "checked": {"personal.firstName": {"by": "BF OBS"}}}),
            encoding="utf-8")
        (self.folder / "checked" / "BFID-00-00007.json").write_text(json.dumps({"id": "BFID-00-00007"}),
                                                                    encoding="utf-8")
        code, lines = self.run_ready()
        self.assertEqual(code, 1)
        self.assertIn("Records that could not be read, left out: 3", lines)
        self.assertEqual(len(self.rows(self.out / "ready-2026-12-15.xlsx", "Ready list")), 4)

    def test_either_source_alone_is_enough(self):
        for sources, workers in ((("drafts", "documents"), (1, 2, 4, 5)), (("checked", "documents"), (1, 2, 5))):
            with self.subTest(sources=sources):
                self.out = self.folder / "-".join(sources)
                code, _ = self.run_ready(sources=sources)
                self.assertEqual(code, 0)
                rows = self.rows(self.out / "ready-2026-12-15.xlsx", "Ready list")
                self.assertEqual([row[0] for row in rows], [f"BFID-00-0000{n}" for n in workers])

    def test_the_list_is_never_written_inside_the_repo(self):
        self.out = ROOT / "data" / "ready-lists-never"
        with self.assertRaises(SystemExit) as stop:
            self.run_ready()
        self.assertIn("inside the repo", str(stop.exception.code))
        self.assertFalse(self.out.exists())

    def test_kept_records_or_drafts_are_needed(self):
        with self.assertRaises(SystemExit) as stop:
            self.run_ready(sources=("documents",))
        self.assertIn("--checked", str(stop.exception.code))
        self.assertFalse(self.out.exists())

    def test_a_day_that_can_t_be_read_is_refused(self):
        for day in ("2026-13-01", "15/12/2026", "1899-12-31"):
            with self.subTest(day=day), self.assertRaises(SystemExit) as stop:
                self.run_ready("--as-of", day)
            self.assertIn("YYYY-MM-DD", str(stop.exception.code))
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
