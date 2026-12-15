"""The CV reader (D149): reader/cv_text.py, cv_fields.py and cv_read.py.

Every person, number and company here is invented. The PDF tests need pypdfium2 (requirements-reader.txt), and the
scan test needs Tesseract too; a machine without them skips those tests.
"""
import base64
import contextlib
import datetime as dt
import io
import json
import os
import re
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reader"))

import cv_checks
import cv_fields
import cv_read
import cv_text
import doc_split
import ocr_rapid

try:
    import pypdfium2
except ImportError:
    pypdfium2 = None

CV = """CURRICULUM VITAE
Name: SAMPLE KUMAR TESTER
Father's Name: Invented Parent
Post Applied For: TIG + ARC Welder (6G)
Mobile No: +91 90000 12345
Email: sample@example.invalid
Permanent Address: Village - Demopur, PO - Mockgaon,
Dist - Testabad, Uttar Pradesh - 999001
Date of Birth: 05/03/1991
Gender: Male
Passport No: K1234567
Date of Expiry: 14-02-2031 ECNR
Aadhaar No: 2345 6789 0123
Welding processes: GTAW, SMAW. Positions 2G, 6G. Materials CS and SS pipe.
Work Experience
Invented Heavy Engineering Pvt Ltd, Welder, Jan 2019 to Mar 2022
Mock Fabricators LLC Dubai, TIG Welder, 04/2022 - Present
Declaration: all of the above is made up for a test.
"""


# An invented Aadhaar card and passport page. 2345 6789 0124 passes the Verhoeff check (CV's 0123 does not); the
# passport's machine-readable line has right check digits for K1234567, 05-03-1991 and 14-02-2031.
ID_CARD = """GOVERNMENT OF INDIA
Sample Kumar Tester
DOB: 05/03/1991
MALE
2345 6789 0124
Unique Identification Authority of India"""
PASSPORT = """REPUBLIC OF INDIA PASSPORT
P<INDTESTER<<SAMPLE<KUMAR<<<<<<<<<<<<<<<<<<<<
K1234567<6IND9103052M3102145<<<<<<<<<<<<<<00"""


def pages(text, source="text", confidence=100):
    return [{"text": cv_text.mask(text), "source": source, "confidence": confidence}]


def document(text, from_cv=True, source="text", confidence=100):
    """A page as read_file gives it: facts noted before masking, then its kind."""
    facts = cv_text.facts_of(text)
    masked = cv_text.mask(text)
    return {"text": masked, "source": source, "confidence": confidence, "facts": facts, "fromCv": from_cv,
            "kind": cv_text.page_kind(masked, facts)}


def pdf(objects):
    """A minimal PDF from its object bodies (1-based, the first is the catalog)."""
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


def stream(data, extra=b""):
    return b"<< /Length %d %s>>\nstream\n" % (len(data), extra) + data + b"\nendstream"


def text_pdf(lines, size=14):
    drawn = b"BT /F1 %d Tf %d TL 50 780 Td " % (size, size + 8)
    drawn += b"".join(b"(%s) Tj T* " % line.replace("(", r"\(").replace(")", r"\)").encode("latin-1") for line in lines)
    return pdf([b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
                b"/Resources << /Font << /F1 5 0 R >> >> >>",
                stream(drawn + b"ET"), b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"])


def scanned_pdf(source_pdf, rotation=0):
    """The same page as a picture only, as a scanner makes it; turned by `rotation` degrees when fed in sideways."""
    document = pypdfium2.PdfDocument(source_pdf)
    bitmap = document[0].render(scale=3, grayscale=True, rotation=rotation)
    width, height, stride = bitmap.width, bitmap.height, bitmap.stride
    raw = bytes(bitmap.buffer)
    grey = b"".join(raw[y * stride:y * stride + width] for y in range(height))
    document.close()
    image = stream(zlib.compress(grey), b"/Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceGray "
                   b"/BitsPerComponent 8 /Filter /FlateDecode " % (width, height))
    w, h = (595, 842) if rotation in (0, 180) else (842, 595)
    return pdf([b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Contents 4 0 R "
                b"/Resources << /XObject << /I 5 0 R >> >> >>" % (w, h), stream(b"q %d 0 0 %d 0 0 cm /I Do Q" % (w, h)),
                image])


class Masking(unittest.TestCase):
    def test_identity_numbers_keep_only_four_characters(self):
        for written, kept in (("Aadhaar 2345 6789 0123", "Aadhaar XXXX XXXX 0123"),
                              ("234567890123", "XXXX XXXX 0123"),
                              ("2345-6789-0123", "XXXX XXXX 0123"),
                              ("A/c 123456789012345", "A/c XXXX XXXX 2345"),
                              ("PAN ABCDE1234F", "PAN XXXXXX234F"),
                              ("Passport K1234567", "Passport XXXX4567")):
            self.assertEqual(cv_text.mask(written), kept, written)

    def test_numbers_ocr_glued_or_dotted_are_masked_too(self):
        # Invented numbers, written the ways scans came out: touching a word, split by dots or wide gaps.
        for written in ("No123456789012", "123456789012Male", "1234.56789012", "1234 .5678. 9012",
                        "1234   5678   9012"):
            out = cv_text.mask(written)
            self.assertIn("XXXX XXXX 9012", out, written)
            self.assertNotIn("5678", out, written)

    def test_a_number_split_oddly_is_masked_when_it_passes_the_aadhaar_check(self):
        # 2345 6789 0124 passes the Verhoeff check; 2345 6789 0123 does not.
        self.assertEqual(cv_text.mask("No 23 - 456 - 7890124"), "No XXXX XXXX 0124")
        self.assertEqual(cv_text.mask("23.45.67 89.01.23"), "23.45.67 89.01.23")

    def test_long_runs_are_masked_in_one_go(self):
        for written in ("1234567890123456789012345", "1234.5678.9012 34567", "1234 5678 9012 3456 7890 1234 5678"):
            out = cv_text.mask(written)
            self.assertEqual(cv_text.mask(out), out, written)
            self.assertNotRegex(out, r"\d{5}|\d{4}[ .]\d{4}", written)

    def test_phones_dates_and_years_stay(self):
        for kept in ("9000012345", "+91 90000 12345", "Mob: 919000012345", "09000012345", "05/03/1991",
                     "01-04-2019 - 31-03-2021", "PIN 999001", "2019 2020 2021"):
            self.assertEqual(cv_text.mask(kept), kept)


class Fields(unittest.TestCase):
    def setUp(self):
        self.result = cv_fields.extract(pages(CV))
        self.cv = self.result["bfCv"]
        self.sure = self.result["fields"]

    def test_personal_details(self):
        p = self.cv["personal"]
        self.assertEqual((p["firstName"], p["lastName"], p["dateOfBirth"], p["gender"]),
                         ("Sample Kumar", "Tester", "1991-03-05", "Male"))
        a = p["permanentAddress"]
        self.assertEqual((a["locality"], a["postOffice"], a["district"], a["state"], a["pincode"]),
                         ("Demopur", "Mockgaon", "Testabad", "Uttar Pradesh", "999001"))
        # D150: a CV alone is never sure of who the person is; an ID document that agrees makes it sure.
        self.assertEqual(self.sure["personal.firstName"], "low")
        self.assertEqual(self.result["mobile"], "9000012345")

    def test_ids_keep_four_characters_only(self):
        ids = {i["type"]: i for i in self.cv["ids"]}
        self.assertEqual(ids["Aadhaar"]["last4"], "0123")
        self.assertEqual((ids["Passport"]["last4"], ids["Passport"]["expiryDate"], ids["Passport"]["emigration"]),
                         ("4567", "2031-02-14", "ECNR"))
        self.assertNotIn("234567890123", json.dumps(self.result).replace(" ", ""))

    def test_trade_and_skills(self):
        self.assertEqual(self.cv["trade"], "Welder")
        self.assertEqual(self.cv["skills"]["processes"]["picked"], ["GTAW", "SMAW"])
        self.assertEqual(self.cv["skills"]["positions"]["picked"], ["2G", "6G"])
        self.assertEqual(self.cv["skills"]["materials"]["picked"], ["Carbon steel", "Stainless steel"])
        self.assertIn("Pipe", self.cv["skills"]["platePipe"]["picked"])

    def test_jobs_are_marked_unsure(self):
        jobs = self.cv["experience"]["jobs"]
        self.assertEqual([(j["start"], j.get("end"), j["country"]) for j in jobs],
                         [("2019-01-01", "2022-03-01", ""), ("2022-04-01", None, "UAE")])
        self.assertTrue(jobs[0]["company"].startswith("Invented Heavy Engineering"))
        self.assertEqual(self.sure["experience.jobs.0.company"], "low")

    def test_a_poor_scan_is_never_marked_sure(self):
        result = cv_fields.extract(pages(CV, "ocr", 60))
        self.assertNotIn("high", result["fields"].values())

    def test_what_is_not_there_is_missing_not_guessed(self):
        result = cv_fields.extract(pages("Father's Name: Invented Parent\n" + "I like welding pipes. " * 12))
        self.assertEqual(result["bfCv"]["personal"]["firstName"], "")
        for path in ("personal.firstName", "personal.dateOfBirth", "mobile"):
            self.assertEqual(result["fields"][path], "missing")

    def test_the_name_the_file_repeats_wins_over_another_label(self):
        text = ("Name: Invented Examiner\nTRADE CERTIFICATE\nName: SAMPLE TESTER\n"
                "This certifies that Sample Tester passed a made-up welding test.\n" + "Filler words here. " * 10)
        result = cv_fields.extract(pages(text, "ocr", 95))
        self.assertEqual(result["bfCv"]["personal"]["lastName"], "Tester")
        self.assertEqual(result["fields"]["personal.firstName"], "low")   # no ID document agrees (D150)

    def test_a_name_seen_once_on_a_scan_is_not_sure(self):
        result = cv_fields.extract(pages("Name: Sample Tester\n" + "Filler words here. " * 12, "ocr", 95))
        self.assertEqual(result["fields"]["personal.firstName"], "low")

    def test_a_birth_date_below_its_label_or_without_separators(self):
        for written in ("Date of Birth\n:\n05/03/1991", "DOB : 05 03 1991"):
            result = cv_fields.extract(pages(written + "\n" + "Filler words here. " * 12))
            self.assertEqual(result["bfCv"]["personal"].get("dateOfBirth"), "1991-03-05", written)

    def test_a_page_with_next_to_nothing_is_unreadable(self):
        self.assertTrue(cv_fields.extract(pages("~ . 4"))["unreadable"])

    def test_a_birth_date_beside_its_label_on_a_scan(self):
        page = {"text": "Name : Sample Tester\nDate of Birth\nFather's Name : Invented Parent\nMobile : 9000012345\n"
                        "05/03/1991\n" + "Filler words here. " * 12,
                "source": "ocr", "confidence": 90,
                "boxes": [[100, 100, 600, 130], [100, 200, 400, 230], [100, 300, 700, 330], [100, 400, 600, 430],
                          [900, 205, 1100, 228], [100, 900, 1500, 930]]}
        result = cv_fields.extract([page])
        self.assertEqual((result["bfCv"]["personal"]["dateOfBirth"], result["fields"]["personal.dateOfBirth"]),
                         ("1991-03-05", "low"))


class PageLabels(unittest.TestCase):
    def label(self, text):
        return cv_text.page_label(cv_text.mask(text), cv_text.facts_of(text))

    def test_structured_signals_and_explanations(self):
        for text, kind, reason in (
                (ID_CARD, "aadhaar", "aadhaar-check-digit"),
                (PASSPORT, "passport", "checked-passport-lines"),
                ("Income Tax Department\nABCPE1234F", "pan", "pan-with-tax-heading"),
                ("IFSC TEST0AB1234", "bank", "ifsc-code"),
                ("State Bank of India\nPassbook", "bank", "named-bank-passbook")):
            with self.subTest(kind=kind, reason=reason):
                label = self.label(text)
                self.assertEqual((label["kind"], label["confidence"]), (kind, "high"))
                self.assertIn(reason, label["reasons"])
                self.assertNotIn("1234", str(label["reasons"]))

    def test_new_kinds_and_certificate_subtypes(self):
        for text, kind in (("Driving Licence", "driving_licence"), ("Voter ID", "voter_id"),
                           ("Employees State Insurance", "esic"), ("Universal Account Number", "uan_pf"),
                           ("Statement of Marks", "marksheet"), ("Passport size photograph", "photo"),
                           ("  \n", "blank"), ("Invented page", "other")):
            with self.subTest(kind=kind):
                self.assertEqual(self.label(text)["kind"], kind)
        for text, subtype in (("IBR certificate", "ibr"), ("WPQ certificate", "wpq"),
                              ("Trade Test certificate", "trade_test"), ("ITI certificate", "iti"),
                              ("Certificate", "other")):
            self.assertEqual(self.label(text)["subtype"], subtype)
        back = self.label("Address\n1947\nhelp@uidai.gov.in")
        self.assertEqual((back["kind"], back["side"]), ("aadhaar", "back"))

    def test_weak_signals_and_reader_precedence(self):
        self.assertEqual(self.label("Government of India")["kind"], "other")
        ambiguous = self.label("Driving Licence\nVoter ID")
        self.assertEqual(ambiguous["confidence"], "low")
        self.assertIn("competing-label", ambiguous["reasons"])
        self.assertGreater(ambiguous["score"], 0)
        self.assertEqual(self.label("Bank\nGovernment of India")["confidence"], "low")
        self.assertEqual(self.label("Bank\nGovernment of India")["reasons"], ["bank-word"])
        self.assertEqual(cv_text.page_kind("Government of India\nDriving Licence", []), "other")
        self.assertEqual(cv_text.page_kind("Curriculum Vitae\n" + ID_CARD, cv_text.facts_of(ID_CARD)), "cv")

    @unittest.skipUnless(pypdfium2, "PDF reader unavailable")
    def test_all_pages_and_separate_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / "invented.pdf"
            source = pypdfium2.PdfDocument(text_pdf(["Statement of marks for an invented examination record",
                                                     "Sample subjects with fictional examination results"]))
            combined = pypdfium2.PdfDocument.new()
            try:
                for _ in range(13):
                    combined.import_pages(source)
                combined.new_page(300, 400).close()
                combined.save(str(path))
            finally:
                combined.close()
                source.close()
            limited = cv_read.cached_text(path, folder, None, "eng", 12)
            all_pages = cv_read.cached_text(path, folder, None, "eng", None)
            self.assertEqual(len(limited["pages"]), 12)
            self.assertNotIn("label", limited["pages"][0])
            self.assertEqual(len(all_pages["pages"]), 14)
            self.assertEqual(all_pages["pages"][12]["label"]["kind"], "marksheet")
            self.assertEqual(all_pages["pages"][13]["label"]["kind"], "blank")
            self.assertEqual(len(list(folder.glob("*.json"))), 2)
            self.assertEqual(cv_read.cached_text(path, folder, None, "eng", 12), limited)


class DocSplit(unittest.TestCase):
    @staticmethod
    def groups(pages, source="invented.pdf"):
        return doc_split.propose(pages, source)

    @staticmethod
    def summary(result):
        return [(d["kind"], d["pages"]) for d in result["documents"]]

    def test_neighbours_doubt_and_aadhaar_limit(self):
        bank = document("State Bank of India\nPassbook")
        card = document(ID_CARD)
        unsure = document("Unclassified fragment")
        group = self.groups([bank, unsure, bank, card, card, card, unsure, bank])
        self.assertEqual(self.summary(group), [("bank", [1, 2, 3]), ("aadhaar", [4, 5]), ("aadhaar", [6]),
                                               ("other", [7]), ("bank", [8])])
        self.assertIn("matching-neighbours", group["documents"][0]["reasons"])
        self.assertEqual(group["documents"][0]["confidence"], "low")
        self.assertEqual(group["dropped"], [])
        self.assertEqual(self.groups([]), {"documents": [], "dropped": []})

    def test_recorded_kind_fills_only_a_one_page_other(self):
        unsure, card, empty = document("Unclassified fragment"), document(ID_CARD), document("", source="ocr")
        one = doc_split.propose([unsure], "scan.jpeg", "Bank")["documents"][0]
        self.assertEqual((one["kind"], one["confidence"]), ("bank", "medium"))
        self.assertIn("recorded-kind", one["reasons"])
        cert = doc_split.propose([unsure], "scan.jpeg", "Certificate")["documents"][0]
        self.assertEqual((cert["kind"], cert["subtype"]), ("certificate", "other"))
        photo = doc_split.propose([empty], "face.jpeg", "Photo")
        self.assertEqual(self.summary(photo), [("photo", [1])])
        # "Other" and unknown kinds are no hint; neither is a recorded kind on a file of several pages.
        for recorded in ("Other", "Spaceship", None):
            self.assertEqual(doc_split.propose([unsure], "scan.jpeg", recorded)["documents"][0]["kind"], "other")
        many = doc_split.propose([unsure, card], "bundle.pdf", "Bank")
        self.assertEqual(self.summary(many), [("other", [1]), ("aadhaar", [2])])
        self.assertNotIn("recorded-kind", str(many))
        # What the page itself proves stands; the row says the record disagrees.
        sure = doc_split.propose([card], "card.jpeg", "PAN")["documents"][0]
        self.assertEqual((sure["kind"], sure["confidence"]), ("aadhaar", "high"))
        self.assertIn("recorded-kind-differs", sure["reasons"])
        agrees = doc_split.propose([card], "card.jpeg", "Aadhaar")["documents"][0]
        self.assertNotIn("recorded-kind-differs", agrees["reasons"])

    def test_certificates_need_continuation_evidence(self):
        pages = [document(text) for text in ("WPQ Certificate No. WX-101", "Page 2 of 2",
                                             "WPQ Certificate No. WX-102", "WPQ Certificate No. WX-102",
                                             "WPQ Certificate No. WX-103", "Signature",
                                             "IBR Certificate No. IB-201", "IBR Certificate No. IB-202")]
        result = self.groups(pages)
        self.assertEqual([d["pages"] for d in result["documents"]], [[1, 2], [3, 4], [5, 6], [7], [8]])
        self.assertEqual([d["subtype"] for d in result["documents"]], ["wpq", "wpq", "wpq", "ibr", "ibr"])
        self.assertNotIn("WX-101", str(result))
        self.assertIn("matching-certificate-number", result["documents"][1]["reasons"])
        numbered = self.groups([document("Certificate No. AB-123"), document("Certificate No. AB-124")])
        self.assertEqual(self.summary(numbered), [("certificate", [1]), ("certificate", [2])])
        self.assertEqual(numbered["documents"][0]["confidence"], "low")

    def test_only_confirmed_blanks_drop_and_filename_is_a_hint(self):
        blank = document("")
        unread = dict(blank, source="ocr")
        result = self.groups([blank, unread, blank])
        self.assertEqual(result["dropped"], [1, 3])
        self.assertEqual(self.summary(result), [("other", [2])])
        for source in ("pan.png", "pan.docx"):
            with self.subTest(source=source):
                result = self.groups([document("State Bank of India\nPassbook")], source)
                self.assertEqual(self.summary(result), [("bank", [1])])
                self.assertEqual(result["documents"][0]["filename_hint"], "pan")

    @unittest.skipUnless(pypdfium2, "PDF reader unavailable")
    def test_invented_pdf_groups_cv_and_lists_blank(self):
        cv = text_pdf(CV.strip().split("\n"))
        attachment = text_pdf(["Education", "Fictional Institute and course taken",
                               "Certificate of completion awarded after fictional studies"])
        bank = text_pdf(["State Bank of India", "Passbook", "Invented text for a document grouping test",
                         "All account details are intentionally fictional"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bundle.pdf"
            packet = pypdfium2.PdfDocument.new()
            try:
                for data in (cv, attachment, bank):
                    one = pypdfium2.PdfDocument(data)
                    try:
                        packet.import_pages(one)
                    finally:
                        one.close()
                packet.new_page(300, 400).close()
                packet.save(str(path))
            finally:
                packet.close()
            result = self.groups(cv_text.read_file(path, max_pages=None)["pages"], path)
        self.assertEqual(self.summary(result), [("cv", [1, 2]), ("bank", [3])])
        self.assertEqual(result["dropped"], [4])
        self.assertNotIn("Sample", str(result))

    @unittest.skipUnless(pypdfium2 and cv_text.find_tesseract(), "PDF reader or OCR unavailable")
    def test_scanned_invented_cv(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scan.pdf"
            path.write_bytes(scanned_pdf(text_pdf(CV.strip().split("\n"))))
            pages = cv_text.read_file(path, cv_text.find_tesseract(), "eng", max_pages=None)["pages"]
            self.assertEqual(pages[0]["source"], "ocr")
            self.assertEqual(self.summary(self.groups(pages, path)), [("cv", [1])])


class Documents(unittest.TestCase):
    """D150: the worker's other documents check the CV; checked numbers and passport lines make a field sure."""

    def test_name_proof_requires_each_component(self):
        for name, first, last in (("Sample Kumar", True, False), ("Sample Kumar Tester", True, True),
                                  ("Sample Tester", False, True)):
            with self.subTest(name=name):
                card = document(ID_CARD.replace("Sample Kumar Tester", name), from_cv=False)
                result = cv_fields.extract([document(CV), card])
                for key, proved in (("personal.firstName", first), ("personal.lastName", last)):
                    self.assertEqual(result["fields"][key], "high")
                    self.assertEqual(result["proof"].get(key), cv_fields.AGREE if proved else None)

    def test_pan_proof_requires_distinct_documents(self):
        cv = CV + "\nPAN: ABCPE1234F"
        card = "INCOME TAX DEPARTMENT\nPermanent Account Number\nABCPE1234F"
        for pages_in, proved in (([document(cv + "\nABCPE1234F")], False),
                                 ([dict(document(cv), document=0), dict(document(card, False), document=0)], False),
                                 ([dict(document(cv), document=0), dict(document(card, False), document=1)], True)):
            result = cv_fields.extract(pages_in)
            self.assertEqual(result["fields"]["ids.PAN.last4"], "high" if proved else "low")
            self.assertEqual(result["proof"].get("ids.PAN.last4"), cv_fields.AGREE if proved else None)

    def test_conflicting_checked_passports(self):
        first = document(PASSPORT, from_cv=False)
        for key, changed, path in (("dateOfBirth", "1988-07-01", "personal.dateOfBirth"),
                                   ("last4", "9999", "ids.Passport.last4"),
                                   ("expiryDate", "2032-08-06", "ids.Passport.expiryDate")):
            other = dict(first, facts=[dict(first["facts"][0], **{key: changed})])
            for pair in ((first, other), (other, first)):
                with self.subTest(key=key, first=pair[0]["facts"][0][key]):
                    cv = document(CV.replace("05/03/1991", "06/03/1991"))
                    result = cv_fields.extract([cv, *pair])
                    self.assertEqual(result["fields"][path], "low")
                    self.assertNotIn(path, result["proof"])
                    for proved in {"personal.dateOfBirth", "ids.Passport.last4", "ids.Passport.expiryDate"} - {path}:
                        self.assertEqual(result["proof"][proved], cv_fields.PASSPORT_LINES)
                    if key == "dateOfBirth":
                        self.assertEqual(result["bfCv"]["personal"]["dateOfBirth"], "1991-03-06")

    def test_checksums(self):
        self.assertTrue(cv_text.verhoeff_ok("234567890124"))
        self.assertFalse(cv_text.verhoeff_ok("234567890123"))
        self.assertFalse(cv_text.verhoeff_ok("234567890142"))   # two digits swapped
        self.assertTrue(cv_text.mrz_check("K1234567<", "6"))
        self.assertFalse(cv_text.mrz_check("K1234561<", "6"))

    def test_facts_keep_only_four_digits(self):
        facts = cv_text.facts_of(ID_CARD + "\n" + PASSPORT + "\nVID : 9123 4567 8901 2345\nPAN ABCPE1234F")
        self.assertEqual([f["kind"] for f in facts], ["aadhaar", "passport", "pan"])
        self.assertEqual(facts[0], {"kind": "aadhaar", "last4": "0124", "checked": True})
        passport = facts[1]
        self.assertEqual((passport["last4"], passport["checked"], passport["dateOfBirth"], passport["expiryDate"],
                          passport["sex"], passport["surname"], passport["given"]),
                         ("4567", True, "1991-03-05", "2031-02-14", "Male", "Tester", "Sample Kumar"))
        self.assertNotIn("23456789", json.dumps(facts))
        self.assertNotIn("1234567", json.dumps(facts))

    def test_page_kinds(self):
        self.assertEqual(document(CV)["kind"], "cv")
        self.assertEqual(document(ID_CARD)["kind"], "aadhaar")
        self.assertEqual(document(PASSPORT)["kind"], "passport")
        self.assertEqual(document("INCOME TAX DEPARTMENT\nPermanent Account Number\nABCPE1234F")["kind"], "pan")
        self.assertEqual(document("This is to certify that Sample Tester passed the trade test")["kind"],
                         "certificate")
        self.assertEqual(document("A made-up note")["kind"], "other")

    def test_the_id_card_makes_the_cv_sure_and_corrects_the_number(self):
        result = cv_fields.extract([document(CV), document(ID_CARD, from_cv=False)])
        sure = result["fields"]
        self.assertEqual([sure[p] for p in ("personal.firstName", "personal.dateOfBirth", "personal.gender",
                                            "ids.Aadhaar.last4")], ["high"] * 4)
        ids = {i["type"]: i["last4"] for i in result["bfCv"]["ids"]}
        self.assertEqual(ids["Aadhaar"], "0124")   # the CV's 0123 fails the check; the card's number passes

    def test_the_passport_line_proves_birth_date_and_number(self):
        cv = CV.replace("Date of Birth: 05/03/1991", "Date of Birth: 06/03/1991")
        result = cv_fields.extract([document(cv), document(PASSPORT, from_cv=False)])
        self.assertEqual(result["bfCv"]["personal"]["dateOfBirth"], "1991-03-05")
        self.assertEqual(result["fields"]["personal.dateOfBirth"], "high")
        self.assertEqual(result["fields"]["ids.Passport.last4"], "high")

    def test_what_makes_a_field_strong_proof_is_recorded(self):
        """D157: a sure field says what it rests on (two documents agree, a check digit, the passport's lines); a value
        only the CV labels is sure but has no proof."""
        alone = cv_fields.extract([document(CV)])
        self.assertEqual(alone["fields"]["mobile"], "high")
        self.assertEqual(alone["proof"], {})
        card = cv_fields.extract([document(CV), document(ID_CARD, from_cv=False)])
        self.assertEqual(card["proof"], {"personal.firstName": cv_fields.AGREE, "personal.lastName": cv_fields.AGREE,
                                         "personal.dateOfBirth": cv_fields.AGREE, "personal.gender": cv_fields.AGREE,
                                         "ids.Aadhaar.last4": cv_fields.CHECK_DIGIT})
        self.assertEqual(card["fields"]["mobile"], "high")   # still sure, still without proof
        self.assertNotIn("mobile", card["proof"])
        passport = cv_fields.extract([document(CV), document(PASSPORT, from_cv=False)])
        self.assertEqual({p: k for p, k in passport["proof"].items() if p.startswith(("personal.dateOfBirth", "ids."))},
                         {"personal.dateOfBirth": cv_fields.PASSPORT_LINES, "ids.Passport.last4": cv_fields.PASSPORT_LINES,
                          "ids.Passport.expiryDate": cv_fields.PASSPORT_LINES})

    def test_proof_goes_with_the_sureness_it_explains(self):
        """Every field with a proof is "high", and a field made unsure loses its proof, in every combination."""
        for found in ([document(CV)], [document(CV), document(ID_CARD, from_cv=False)],
                      [document(CV), document(PASSPORT, from_cv=False)],
                      [document(CV), document(ID_CARD, from_cv=False), document(PASSPORT, from_cv=False)],
                      [document(ID_CARD, from_cv=False), document(PASSPORT, from_cv=False)]):
            result = cv_fields.extract(found)
            for path in result["proof"]:
                self.assertEqual(result["fields"][path], "high", path)
        draft = cv_fields.Draft()
        draft.note("trade", cv_fields.HIGH, cv_fields.AGREE)
        draft.note("trade", cv_fields.LOW)
        draft.note("mobile", cv_fields.LOW, cv_fields.AGREE)
        self.assertEqual(draft.proof, {})

    def test_other_documents_never_give_the_cv_fields(self):
        other = document("Name: Invented Examiner\nMobile: 9111111111\nPost applied for: Fitter\n" + "Filler. " * 30,
                         from_cv=False)
        result = cv_fields.extract([document(CV), other])
        self.assertEqual((result["bfCv"]["personal"]["lastName"], result["mobile"], result["bfCv"]["trade"]),
                         ("Tester", "9000012345", "Welder"))

    def test_certificates_are_read_and_always_to_look_at(self):
        wpq = ("WELDER PERFORMANCE QUALIFICATION CERTIFICATE\nCertificate No: MOCK-WPQ/0042\nProcess: GTAW + SMAW\n"
               "Position: 6G Pipe\nDate of Test: 12/01/2024\nValid till: 11/01/2026")
        ibr = "Certificate under the Indian Boiler Regulations\nRegistration No. TB-7788\nDate of issue: 03-02-2023"
        result = cv_fields.extract([document(CV), document(wpq, from_cv=False), document(ibr, from_cv=False)])
        cv, sure = result["bfCv"], result["fields"]
        self.assertEqual((cv["wpqs"][0]["number"], cv["wpqs"][0]["issueDate"], cv["wpqs"][0]["expiryDate"]),
                         ("MOCK-WPQ/0042", "2024-01-12", "2026-01-11"))
        self.assertEqual((cv["wpqs"][0]["details"]["process"], cv["wpqs"][0]["details"]["position"]), ("GTAW", "6G"))
        self.assertEqual((cv["ibrs"][0]["number"], cv["ibrs"][0]["issueDate"]), ("TB-7788", "2023-02-03"))
        self.assertEqual({v for p, v in sure.items() if p.startswith(("wpqs.", "ibrs."))}, {"low"})

    def test_a_card_alone_fills_but_is_not_sure(self):
        cv = "CURRICULUM VITAE\nWelding processes: GTAW, SMAW.\n" + "Filler words here. " * 12
        result = cv_fields.extract([document(cv), document(ID_CARD, from_cv=False)])
        p = result["bfCv"]["personal"]
        self.assertEqual((p["firstName"], p["lastName"], p["dateOfBirth"]), ("Sample Kumar", "Tester", "1991-03-05"))
        self.assertEqual((result["fields"]["personal.firstName"], result["fields"]["personal.dateOfBirth"]),
                         ("low", "low"))


class Files(unittest.TestCase):
    def test_a_word_file(self):
        cell = "<w:tc><w:p><w:r><w:t>%s</w:t></w:r></w:p></w:tc>"
        body = ('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                "<w:p><w:r><w:t>BIO DATA</w:t></w:r></w:p><w:tbl><w:tr>" + cell % "Name" + cell % "Sample Tester" +
                "</w:tr><w:tr>" + cell % "Aadhaar" + cell % "2345 6789 0123" + "</w:tr></w:tbl></w:body></w:document>")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "cv.docx"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("word/document.xml", body)
            text = cv_text.read_file(path)["pages"][0]["text"]
        self.assertEqual(text, "BIO DATA\nName : Sample Tester\nAadhaar : XXXX XXXX 0123")

    def test_other_files_are_refused(self):
        with self.assertRaises(cv_text.ReadError):
            cv_text.read_file("cv.exe")

    def test_an_empty_file_is_refused_before_it_is_read(self):
        # A received archive held a 0-byte photo (14 Dec 2026): pdfium gave it the size 0 x 0, the reader enlarged it
        # 2,400 times, and docs-plan ran out of memory. An empty file of any kind is refused at once.
        with tempfile.TemporaryDirectory() as folder:
            for name in ("photo.jpg", "scan.jpeg", "cv.pdf", "cv.docx", "notes.txt", "card.png"):
                path = Path(folder) / name
                path.write_bytes(b"")
                with self.subTest(name), self.assertRaises(cv_text.ReadError):
                    cv_text.read_file(path)

    @unittest.skipUnless(pypdfium2, "pypdfium2 is not installed")
    def test_a_photo_pdfium_cannot_measure_is_never_drawn(self):
        # Bytes that are not a JPEG also come out 0 x 0: the photo is not drawn (the reader then hands the file to
        # Tesseract as it is) instead of being enlarged without limit.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "photo.jpg"
            path.write_bytes(b"not a jpeg at all")
            with self.assertRaises(ValueError):
                cv_text._jpeg_render(path, pypdfium2)

    @unittest.skipUnless(pypdfium2, "pypdfium2 is not installed")
    def test_a_pdf_with_its_own_text(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "cv.pdf"
            path.write_bytes(text_pdf(CV.strip().split("\n")))
            read = cv_text.read_file(path)
        self.assertEqual((read["pageCount"], read["pages"][0]["source"]), (1, "text"))
        self.assertNotIn("2345 6789 0123", read["pages"][0]["text"])
        self.assertEqual(cv_fields.extract(read["pages"])["bfCv"]["personal"]["lastName"], "Tester")

    @unittest.skipUnless(pypdfium2 and cv_text.find_tesseract(), "pypdfium2 or Tesseract is not installed")
    def test_a_scanned_pdf_is_read_by_tesseract(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scan.pdf"
            path.write_bytes(scanned_pdf(text_pdf(CV.strip().split("\n"))))
            read = cv_text.read_file(path, cv_text.find_tesseract(), "eng")
        self.assertEqual(read["pages"][0]["source"], "ocr")
        result = cv_fields.extract(read["pages"])
        self.assertEqual(result["bfCv"]["personal"]["dateOfBirth"], "1991-03-05")
        self.assertEqual(result["mobile"], "9000012345")
        self.assertIn("6G", result["bfCv"]["skills"]["positions"]["picked"])
        self.assertEqual((read["pages"][0]["kind"], read["pages"][0]["turned"]), ("cv", 0))
        self.assertEqual(len(read["pages"][0]["boxes"]), read["pages"][0]["text"].count("\n") + 1)

    @unittest.skipUnless(pypdfium2 and cv_text.find_tesseract(), "pypdfium2 or Tesseract is not installed")
    def test_a_page_scanned_sideways_is_turned_upright(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scan.pdf"
            path.write_bytes(scanned_pdf(text_pdf(CV.strip().split("\n")), rotation=90))
            read = cv_text.read_file(path, cv_text.find_tesseract(), "eng+hin")
        self.assertEqual((read["pages"][0]["turned"], read["pages"][0]["script"]), (270, "Latin"))
        self.assertEqual(cv_fields.extract(read["pages"])["mobile"], "9000012345")


class SecondEngine(unittest.TestCase):
    """RapidOCR beside Tesseract (D150): it fills only what the first reading left empty, never as sure."""

    def test_it_fills_only_what_the_first_left_empty_and_never_as_sure(self):
        read = cv_fields.extract(pages(CV))
        first, second = json.loads(json.dumps(read)), json.loads(json.dumps(read))
        first["mobile"], first["fields"]["mobile"] = "", cv_fields.MISSING
        del first["bfCv"]["personal"]["dateOfBirth"]
        first["fields"]["personal.dateOfBirth"] = cv_fields.MISSING
        second["fields"]["mobile"] = cv_fields.HIGH
        second["bfCv"]["personal"]["dateOfBirth"] = "1991-03-06"
        second["bfCv"]["trade"] = "Made Up Trade"
        merged = cv_fields.combine(first, second)
        self.assertEqual((merged["mobile"], merged["fields"]["mobile"]), ("9000012345", cv_fields.LOW))
        self.assertEqual(merged["bfCv"]["personal"]["dateOfBirth"], "1991-03-06")
        self.assertEqual(merged["fields"]["personal.dateOfBirth"], cv_fields.LOW)
        self.assertEqual(merged["bfCv"]["trade"], read["bfCv"]["trade"])
        self.assertEqual(merged["fields"]["trade"], read["fields"]["trade"])
        self.assertEqual(first["mobile"], "")   # the first reading itself is unchanged

    def test_a_second_reading_never_adds_proof(self):
        """D157: two engines reading the same page are not two documents agreeing, so proof comes from the first
        reading only, and goes when an unreadable first reading gives way to the second, which is never sure."""
        proved = cv_fields.extract([document(CV), document(ID_CARD, from_cv=False)])
        merged = cv_fields.combine(proved, cv_fields.extract(pages(CV)))
        self.assertEqual(merged["proof"], proved["proof"])
        unreadable = {"bfCv": None, "mobile": "", "fields": {}, "unreadable": True}
        merged = cv_fields.combine(unreadable, proved)
        self.assertEqual(merged["proof"], {})
        self.assertNotIn(cv_fields.HIGH, merged["fields"].values())

    def test_an_unreadable_first_reading_gives_way_unsure(self):
        unreadable = {"bfCv": None, "mobile": "", "fields": {}, "unreadable": True}
        merged = cv_fields.combine(unreadable, cv_fields.extract(pages(CV)))
        self.assertFalse(merged["unreadable"])
        self.assertEqual(merged["mobile"], "9000012345")
        self.assertNotIn(cv_fields.HIGH, merged["fields"].values())
        self.assertEqual(cv_fields.combine(cv_fields.extract(pages(CV)), unreadable), cv_fields.extract(pages(CV)))

    def test_pieces_on_one_row_make_one_line(self):
        def piece(left, top, right, bottom, text, score=0.9):
            return [[[left, top], [right, top], [right, bottom], [left, bottom]], text, score]

        text, confidence, boxes = ocr_rapid._rows([
            piece(140, 12, 260, 30, "05/03/1991"), piece(10, 10, 100, 30, "Date of Birth"),
            piece(10, 50, 90, 70, "Mobile"), piece(900, 52, 1000, 70, "Far column")])
        self.assertEqual(text.split("\n"), ["Date of Birth 05/03/1991", "Mobile", "Far column"])
        self.assertEqual(len(boxes), 3)
        self.assertEqual(boxes[0], [10, 10, 260, 30])
        self.assertEqual(confidence, 90)

    def test_a_check_digit_either_engine_read_is_kept_by_both(self):
        tesseract, rapid = [document(ID_CARD.replace("2345 6789 0124", "2345 6789 O124"))], [document(ID_CARD)]
        self.assertEqual(tesseract[0]["facts"], [])
        cv_read._share_facts(tesseract, rapid)
        self.assertEqual([f["last4"] for f in tesseract[0]["facts"]], ["0124"])

    @unittest.skipUnless(pypdfium2 and cv_text.find_tesseract(), "pypdfium2 or Tesseract is not installed")
    def test_rapidocr_reads_a_scan_and_masks_it(self):
        if not ocr_rapid.engine():
            self.skipTest(f"RapidOCR is not used here: {ocr_rapid.why_not()}")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "scan.pdf"
            path.write_bytes(scanned_pdf(text_pdf(CV.strip().split("\n")), rotation=90))
            read = cv_text.read_file(path, cv_text.find_tesseract(), "eng", rapid=ocr_rapid.read)
        page = read["pages"][0]
        self.assertEqual(page["turned"], 270)
        self.assertNotIn("2345 6789 0123", page["text"])
        self.assertEqual(len(page["boxes"]), page["text"].count("\n") + 1)
        self.assertEqual(cv_fields.extract(read["pages"])["mobile"], "9000012345")


class CommandLine(unittest.TestCase):
    def run_main(self, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            return cv_read.main([str(a) for a in args])

    def test_it_never_writes_inside_the_repo(self):
        with self.assertRaises(SystemExit):
            self.run_main("read", "nothing.txt", "--out", ROOT / "reader" / "out")
        self.assertFalse((ROOT / "reader" / "out").exists())

    def test_read_then_score(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "one.txt").write_text(CV, encoding="utf-8")
            (folder / "cvs.json").write_text(json.dumps({"w1": [str(folder / "one.txt")]}), encoding="utf-8")
            out = folder / "out"
            self.assertEqual(self.run_main("read", "--manifest", folder / "cvs.json", "--out", out), 0)
            drafts = json.loads((out / "drafts.json").read_text(encoding="utf-8"))
            self.assertEqual(drafts["w1"]["extraction"]["engine"], "ATHENA CV reader")
            kept = "".join(p.read_text(encoding="utf-8") for p in (out / "text").iterdir())
            self.assertNotIn("2345 6789 0123", kept)
            key = {"w1": {"name": "Tester Sample Kumar", "dateOfBirth": "1991-03-06", "mobile": "9000012345",
                          "processes": ["SMAW", "GTAW"], "aadhaarLast4": "0123"}}
            rows = {r[1]: r[4] for r in cv_read.score_rows(drafts, key)}
            # D150: name, birth date and ID numbers are sure only when another document or a check digit agrees.
            self.assertEqual(rows, {"name": "right, marked unsure", "dateOfBirth": "wrong, marked unsure",
                                    "mobile": "right", "processes": "right", "aadhaarLast4": "right, marked unsure"})

    def checked_case(self):
        """A draft of CV, and the BF CV a checker saved from it: birth date fixed, a job added, nationality kept."""
        result = cv_fields.extract(pages(CV))
        draft = {"bfCv": result["bfCv"], "mobile": result["mobile"],
                 "extraction": {"fields": result["fields"], "engine": "ATHENA CV reader"}}
        saved = json.loads(json.dumps(result["bfCv"]))
        saved["personal"]["dateOfBirth"] = "1991-03-06"
        saved["personal"]["nationality"] = "Indian"
        saved["trade"] = "Fitter"
        saved["experience"]["jobs"].append({"company": "Made Up Works", "role": "Welder", "city": "",
                                            "country": "India", "start": "2015-01-01", "end": "2018-12-01",
                                            "serviceCertificate": False})
        return draft, {"saved": saved, "mobile": "+91 90000 12345"}

    def test_checked_answers_score_every_field(self):
        draft, record = self.checked_case()
        rows = {r[1]: r[4] for r in cv_read.checked_rows({"w1": draft}, {"w1": record})}
        self.assertEqual(rows["personal.dateOfBirth"], "wrong, marked unsure")
        self.assertEqual(rows["trade"], "WRONG, marked sure")
        self.assertEqual(rows["mobile"], "right")
        self.assertEqual(rows["ids.Aadhaar.last4"], "right, marked unsure")
        self.assertEqual(rows["skills.processes"], "right")
        self.assertNotIn("personal.nationality", rows)
        added = len(record["saved"]["experience"]["jobs"]) - 1
        self.assertEqual(rows[f"experience.jobs.{added}.company"], "missing")
        self.assertEqual(cv_read.group_of("experience.jobs.0.company"), "Jobs")
        self.assertEqual(cv_read.group_of("ids.Passport.last4"), "ID proof")
        self.assertNotIn(None, (cv_read.value_at(record["saved"], p) for p in cv_read.field_paths(record["saved"])))

    def test_a_field_athena_checked_is_no_known_answer(self):
        """D158: nobody looked at a field ATHENA checked, so a checked CV saved with it is not an answer to score."""
        draft, record = self.checked_case()
        paths = {r[1] for r in cv_read.checked_rows({"w1": draft}, {"w1": record})}
        self.assertIn("personal.dateOfBirth", paths)
        by_athena = {**record, "athenaChecked": ["personal.dateOfBirth"]}
        paths = {r[1] for r in cv_read.checked_rows({"w1": draft}, {"w1": by_athena})}
        self.assertNotIn("personal.dateOfBirth", paths)
        self.assertIn("mobile", paths)

    def test_a_record_kept_before_the_rename_still_leaves_athena_s_checks_out(self):
        """D179: a record kept while ATHENA was called KRONOS lists its own checks as kronosChecked; still no answers."""
        draft, record = self.checked_case()
        old = {**record, "kronosChecked": ["personal.dateOfBirth"]}
        paths = {r[1] for r in cv_read.checked_rows({"w1": draft}, {"w1": old})}
        self.assertNotIn("personal.dateOfBirth", paths)
        self.assertIn("mobile", paths)

    def test_halves_are_kept_and_new_workers_are_held_out(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            drafts = folder / "drafts.json"
            drafts.write_text(json.dumps({f"w{n}": {} for n in range(10)}), encoding="utf-8")
            self.assertEqual(self.run_main("split", drafts, "--out", folder / "split.json"), 0)
            first = json.loads((folder / "split.json").read_text(encoding="utf-8"))
            self.assertEqual(sorted(first.values()).count("tune"), 5)
            drafts.write_text(json.dumps({f"w{n}": {} for n in range(14)}), encoding="utf-8")
            self.run_main("split", drafts, "--out", folder / "split.json")
            second = json.loads((folder / "split.json").read_text(encoding="utf-8"))
            self.assertEqual({w: second[w] for w in first}, first)
            self.assertEqual({second[f"w{n}"] for n in range(10, 14)}, {"held"})

    def test_score_with_checked_answers_and_a_half(self):
        draft, record = self.checked_case()
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "drafts.json").write_text(json.dumps({"w1": draft, "w2": draft}), encoding="utf-8")
            (folder / "checked").mkdir()
            for worker in ("w1", "w2"):
                (folder / "checked" / f"{worker}.json").write_text(json.dumps({"id": worker, **record}),
                                                                    encoding="utf-8")
            (folder / "split.json").write_text(json.dumps({"w1": "tune", "w2": "held"}), encoding="utf-8")
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                code = cv_read.main(["score", str(folder / "drafts.json"), "--checked", str(folder / "checked"),
                                     "--split", str(folder / "split.json"), "--half", "tune",
                                     "--xlsx", str(folder / "scores.xlsx")])
            self.assertEqual(code, 0)
            self.assertIn("(tune half): 1 CVs", printed.getvalue())
            self.assertIn("1 WRONG, marked sure", printed.getvalue())
            self.assertTrue((folder / "scores.xlsx").exists())
            with self.assertRaises(SystemExit):
                self.run_main("score", folder / "drafts.json", "--xlsx", folder / "none.xlsx")

    def test_a_file_that_cannot_be_read_gives_exit_1(self):
        with tempfile.TemporaryDirectory() as folder:
            bad = Path(folder) / "cv.docx"
            bad.write_text("not a Word file", encoding="utf-8")
            self.assertEqual(self.run_main("read", bad, "--out", Path(folder) / "out"), 1)


class ReadsMore(unittest.TestCase):
    """D155: jobs inside a work-experience section, certificates and schooling written in the CV, documents alone."""

    FILLER = "\n" + "Filler words here. " * 12

    def jobs(self, text, *others):
        found = cv_fields.extract([document(text + self.FILLER)] + [document(o, from_cv=False) for o in others])
        return found["bfCv"]["experience"]["jobs"]

    def test_a_job_in_the_experience_section_needs_no_company_word(self):
        job, = self.jobs("WORK EXPERIENCE\nCompany Name: Mockline Yard\nFrom: 02/2015\nTo: 04/2017\n"
                         "Worked as a Pipe Fitter at Hazira, Gujarat")
        self.assertEqual((job["company"], job["start"], job["end"], job["role"], job["city"]),
                         ("Mockline Yard", "2015-02-01", "2017-04-01", "Pipe Fitter", "Hazira"))
        # Outside such a section, dates without a company word are not a job.
        self.assertEqual(self.jobs("Mockline Yard\nFrom: 02/2015\nTo: 04/2017"), [])

    def test_since_and_onwards_are_the_job_they_are_in_now(self):
        for written in ("Working since March 2021 as a TIG welder", "03/2021 onwards, TIG welder"):
            job, = self.jobs("EXPERIENCE\nMock Fabricators Pvt Ltd, Doha\n" + written)
            self.assertEqual((job["start"], job.get("end"), job["city"], job["country"], job["role"]),
                             ("2021-03-01", None, "Doha", "Qatar", "Welder"), written)

    def test_two_dates_in_table_columns(self):
        job, = self.jobs("Experience Details\nInvented Infra Projects 01/01/2012 31/12/2014 Welder")
        self.assertEqual((job["start"], job["end"], job["company"]),
                         ("2012-01-01", "2014-12-31", "Invented Infra Projects"))

    def test_a_job_whose_company_is_not_found_says_so(self):
        result = cv_fields.extract(pages("WORK EXPERIENCE\n2016 to 2018 as a rigger" + self.FILLER))
        job, = result["bfCv"]["experience"]["jobs"]
        self.assertEqual((job["company"], job["role"], result["fields"]["experience.jobs.0.company"]),
                         ("", "Rigger", "missing"))

    def test_schooling_years_are_not_jobs(self):
        self.assertEqual(self.jobs("EDUCATION\nMock Industries Training Centre\n2010 - 2012"), [])

    def test_a_service_certificate_is_a_letter_naming_the_company(self):
        cv = "WORK EXPERIENCE\nMockline Fabricators Pvt Ltd, 2015 to 2017, Welder"
        self.assertFalse(self.jobs(cv)[0]["serviceCertificate"])
        letter = "EXPERIENCE CERTIFICATE\nSample Tester worked with Mockline Fabricators Pvt Ltd as a welder."
        self.assertTrue(self.jobs(cv, letter)[0]["serviceCertificate"])
        other = "EXPERIENCE CERTIFICATE\nSample Tester worked with Othername Fabricators Pvt Ltd as a welder."
        self.assertFalse(self.jobs(cv, other)[0]["serviceCertificate"])

    def test_certificates_written_in_the_cv_and_the_page_wins(self):
        cv = ("Certificates\nIBR welder certificate No: TB-9911 valid till 02/05/2027\n"
              "Trade test certificate no. TT/55 dated 03/04/2020 as fitter")
        result = cv_fields.extract(pages(cv + self.FILLER))
        read = result["bfCv"]
        self.assertEqual((read["ibrs"][0]["number"], read["ibrs"][0]["expiryDate"]), ("TB-9911", "2027-05-02"))
        self.assertEqual((read["tradeTests"][0]["number"], read["tradeTests"][0]["trade"]), ("TT/55", "Fitter"))
        self.assertEqual(result["fields"]["ibrs.0.number"], "low")
        page = "Certificate under the Indian Boiler Regulations\nCertificate No. TB-9911\nDate of issue: 03-02-2023"
        both = cv_fields.extract([document(cv + self.FILLER), document(page, from_cv=False)])["bfCv"]
        self.assertEqual([(c["number"], c.get("issueDate")) for c in both["ibrs"]], [("TB-9911", "2023-02-03")])

    def test_schooling(self):
        text = ("EDUCATIONAL QUALIFICATION\n10th passed from Mock Board, 2008\n"
                "ITI (Welder), Government Training Institute Demopur, 2010\nDECLARATION\nI am a graduate of nothing.")
        result = cv_fields.extract(pages(text + self.FILLER))
        rows = [(e["qualification"], e.get("yearPassed"), e.get("institute")) for e in result["bfCv"]["education"]]
        self.assertEqual(rows, [("10th", "2008", "Mock Board"),
                                ("ITI", "2010", "Government Training Institute Demopur")])
        self.assertEqual(len({e["id"] for e in result["bfCv"]["education"]}), 2)
        self.assertEqual(result["fields"]["education.1.yearPassed"], "low")
        self.assertIn("education.0.qualification", cv_read.field_paths(result["bfCv"]))
        self.assertNotIn("education.0.id", cv_read.field_paths(result["bfCv"]))
        self.assertEqual(cv_fields.extract(pages("I will be a good worker. " * 12))["bfCv"].get("education", []), [])

    def test_a_wpq_detail_not_written_stays_empty(self):
        wpq = "WELDER PERFORMANCE QUALIFICATION\nCertificate No: MOCK-9\nProcess: SMAW"
        details = cv_fields.extract([document(CV), document(wpq, from_cv=False)])["bfCv"]["wpqs"][0]["details"]
        self.assertEqual((details["mode"], details["platePipe"], details["progression"]), ("", "", ""))
        wpq += "\nManual, Pipe, Uphill"
        details = cv_fields.extract([document(CV), document(wpq, from_cv=False)])["bfCv"]["wpqs"][0]["details"]
        self.assertEqual((details["mode"], details["platePipe"], details["progression"]), ("Manual", "Pipe", "Uphill"))

    def test_documents_without_a_cv_give_ids_and_certificates_only(self):
        wpq = ("WELDER PERFORMANCE QUALIFICATION\nCertificate No: MOCK-9\nName: Invented Examiner\n"
               "Mobile: 9111111111\nPost applied for: Fitter\nMock Fabricators Pvt Ltd 2015 to 2017")
        result = cv_fields.extract([document(ID_CARD, from_cv=False), document(wpq, from_cv=False)])
        read = result["bfCv"]
        self.assertEqual(result["source"], "documents")
        self.assertEqual((read["wpqs"][0]["number"], read.get("trade"), result["mobile"], read["experience"]["jobs"]),
                         ("MOCK-9", None, "", []))
        self.assertEqual(read["personal"]["lastName"], "Tester")
        self.assertEqual(result["fields"]["personal.firstName"], "low")
        self.assertNotIn("source", cv_fields.extract(pages(CV)))


class Measuring(unittest.TestCase):
    """D155: totals that say how much is read, with no value from any file."""

    def test_years_of_jobs_count_an_overlap_once(self):
        today = dt.date(2026, 1, 1)
        jobs = [{"start": "2020-01-01", "end": "2022-01-01"}, {"start": "2021-01-01", "end": "2023-01-01"},
                {"start": "2025-01-01"}, {"start": ""}]
        self.assertEqual(cv_read.years_of(jobs, today), 4.0)
        self.assertTrue(cv_read.same("experienceYears", 5, 4.0))
        self.assertFalse(cv_read.same("experienceYears", 5, 3.5))

    def test_totals_and_coverage_print_counts_only(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "one.txt").write_text(CV, encoding="utf-8")
            (folder / "cvs.json").write_text(json.dumps({"w1": [str(folder / "one.txt")]}), encoding="utf-8")
            (folder / "key.json").write_text(json.dumps({"w1": {"mobile": "9000012345", "ibr": "No",
                                                                "experienceYears": 7}}), encoding="utf-8")
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                cv_read.main(["read", "--manifest", str(folder / "cvs.json"), "--out", str(folder / "out"),
                              "--cache", str(folder / "kept")])
                cv_read.main(["score", str(folder / "out" / "drafts.json"), "--key", str(folder / "key.json"),
                              "--totals"])
                cv_read.main(["coverage", str(folder / "out" / "drafts.json")])
            shown = printed.getvalue()
            self.assertTrue(any((folder / "kept").iterdir()))
            self.assertFalse((folder / "out" / "text").exists())
            self.assertIn("mobile: 1 answers: 1 right", shown)
            self.assertNotIn("ibr:", shown)        # none claimed, none held
            self.assertIn("experience: 1\nexperience rows: 2\n", shown)
            for value in ("9000012345", "Sample", "Invented"):
                self.assertNotIn(value, shown)

    @staticmethod
    def invented_draft(name, trade, mobile, fields, proof=None, aadhaar="0124"):
        first, last = name.split()
        cv = {"personal": {"firstName": first, "lastName": last, "dateOfBirth": "1991-03-05"},
              "ids": [{"type": "Aadhaar", "last4": aadhaar}], "trade": trade, "skills": {"processes": {"picked": []}},
              "experience": {"jobs": []}, "ibrs": []}
        return {"bfCv": cv, "mobile": mobile,
                "extraction": {"fields": fields, **({"proof": proof} if proof is not None else {})}}

    def test_the_sure_report_counts_by_proof_and_prints_no_value(self):
        """D157: how many answers the reader marked sure, right and wrong, and on what proof behind them."""
        high, low = cv_fields.HIGH, cv_fields.LOW
        drafts = {
            "w1": self.invented_draft(
                "Sample Tester", "Welder", "9000012345",
                {"personal.firstName": high, "personal.dateOfBirth": high, "mobile": high, "trade": low,
                 "ids.Aadhaar.last4": high},
                {"personal.firstName": cv_fields.AGREE, "personal.dateOfBirth": cv_fields.PASSPORT_LINES,
                 "ids.Aadhaar.last4": cv_fields.CHECK_DIGIT}),
            "w2": self.invented_draft(
                "Wrong Person", "Welder", "9111111111",
                {"personal.firstName": high, "trade": high, "mobile": low},
                {"personal.firstName": cv_fields.AGREE})}
        key = {"w1": {"name": "Tester Sample", "dateOfBirth": "1991-03-05", "mobile": "9000012345", "trade": "Welder",
                      "aadhaarLast4": "0124"},
               "w2": {"name": "Other Person", "trade": "Fitter", "mobile": "9111111111"}}
        report = cv_read.sure_report(drafts, key)
        self.assertEqual(report, [
            "Sure answers: 2 CVs, proof recorded in 2 of them",
            "  name: 2 sure: 1 right, 1 WRONG; by proof: documents-agree 2 sure: 1 right, 1 WRONG",
            "  dateOfBirth: 1 sure: 1 right, 0 WRONG; by proof: passport-lines 1 sure: 1 right, 0 WRONG",
            "  mobile: 1 sure: 1 right, 0 WRONG; by proof: label only 1 sure: 1 right, 0 WRONG",
            "  trade: 1 sure: 0 right, 1 WRONG; by proof: label only 1 sure: 0 right, 1 WRONG",
            "  processes: 0 sure: 0 right, 0 WRONG",
            "  aadhaarLast4: 1 sure: 1 right, 0 WRONG; by proof: check-digit 1 sure: 1 right, 0 WRONG",
            "  passportLast4: 0 sure: 0 right, 0 WRONG",
            "  All: 6 sure: 4 right, 2 WRONG; by proof: check-digit 1 sure: 1 right, 0 WRONG, "
            "documents-agree 2 sure: 1 right, 1 WRONG, label only 2 sure: 1 right, 1 WRONG, "
            "passport-lines 1 sure: 1 right, 0 WRONG"])
        # a draft read before the proof was recorded has none: everything sure in it is "label only"
        old = cv_read.sure_report({"w1": {**drafts["w1"], "extraction": {"fields": drafts["w1"]["extraction"]["fields"]}}},
                                  {"w1": key["w1"]}, " (held half)")
        self.assertEqual(old[0], "Sure answers (held half): 1 CVs, proof recorded in 0 of them")
        self.assertIn("by proof: label only 4 sure: 4 right, 0 WRONG", old[-1])
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "drafts.json").write_text(json.dumps(drafts), encoding="utf-8")
            (folder / "key.json").write_text(json.dumps(key), encoding="utf-8")
            (folder / "split.json").write_text(json.dumps({"w1": "tune", "w2": "held"}), encoding="utf-8")
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                cv_read.main(["score", str(folder / "drafts.json"), "--key", str(folder / "key.json"),
                              "--split", str(folder / "split.json"), "--half", "tune", "--sure"])
            shown = printed.getvalue()
            self.assertIn("Sure answers (tune half): 1 CVs, proof recorded in 1 of them", shown)
            self.assertIn("  All: 4 sure: 4 right, 0 WRONG", shown)
            for value in ("Sample", "Tester", "9000012345", "0124"):
                self.assertNotIn(value, shown)
            with self.assertRaises(SystemExit):   # --sure needs the known answers
                cv_read.main(["score", str(folder / "drafts.json"), "--sure"])

    def test_a_read_draft_carries_its_proof(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "cv.txt").write_text(CV, encoding="utf-8")
            (folder / "card.txt").write_text(ID_CARD, encoding="utf-8")
            (folder / "cvs.json").write_text(json.dumps({"w1": {"cv": [str(folder / "cv.txt")],
                                                                 "other": [str(folder / "card.txt")]}}),
                                             encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                cv_read.main(["read", "--manifest", str(folder / "cvs.json"), "--out", str(folder / "out")])
            drafts = json.loads((folder / "out" / "drafts.json").read_text(encoding="utf-8"))
            extraction = drafts["w1"]["extraction"]
            self.assertEqual(extraction["proof"]["ids.Aadhaar.last4"], cv_fields.CHECK_DIGIT)
            self.assertEqual(extraction["proof"]["personal.firstName"], cv_fields.AGREE)
            self.assertTrue(all(extraction["fields"][path] == "high" for path in extraction["proof"]))


class AthenaChecks(unittest.TestCase):
    """D158: the fields ATHENA may mark as checked by itself, and the gate that says which kinds qualify."""

    @staticmethod
    def draft_of(*documents):
        result = cv_fields.extract(list(documents))
        return {"bfCv": result["bfCv"], "mobile": result["mobile"],
                "extraction": {"fields": result["fields"], "proof": result["proof"]}}

    def test_strong_proof_and_the_master_list_decide(self):
        both = self.draft_of(document(CV), document(ID_CARD, from_cv=False))
        self.assertEqual(cv_checks.athena_checks(both, None), {})   # nobody said what the master list holds
        silent = cv_checks.athena_checks(both, {})
        self.assertEqual(silent, {
            "personal.dateOfBirth": {"by": "ATHENA", "proof": cv_fields.AGREE, "master": "silent"},
            "ids.Aadhaar.last4": {"by": "ATHENA", "proof": cv_fields.CHECK_DIGIT, "master": "silent"}})
        agrees = cv_checks.athena_checks(both, {"dateOfBirth": "1991-03-05", "aadhaarLast4": "XXXX XXXX 0124"})
        self.assertEqual({p: c["master"] for p, c in agrees.items()},
                         {"personal.dateOfBirth": "agrees", "ids.Aadhaar.last4": "agrees"})
        # the master list says otherwise: that kind is left to a person, the other is still checked
        self.assertEqual(list(cv_checks.athena_checks(both, {"dateOfBirth": "1991-03-06"})), ["ids.Aadhaar.last4"])
        self.assertEqual(list(cv_checks.athena_checks(both, {"aadhaarLast4": "0123"})), ["personal.dateOfBirth"])
        self.assertEqual(cv_checks.athena_checks(both, {"dateOfBirth": "05/03/1991", "aadhaarLast4": "9999"}), {})
        self.assertNotIn("1991", json.dumps(silent) + json.dumps(agrees))   # a path and a proof, never a value
        self.assertNotIn("0124", json.dumps(silent) + json.dumps(agrees))

    def test_a_label_alone_a_name_and_a_kind_not_cleared_are_never_checked(self):
        self.assertEqual(cv_checks.athena_checks(self.draft_of(document(CV)), {}), {})   # the CV alone proves nothing
        both = self.draft_of(document(CV), document(ID_CARD, from_cv=False))
        self.assertEqual(both["extraction"]["fields"]["personal.firstName"], "high")
        self.assertIn("personal.firstName", both["extraction"]["proof"])   # two documents agree on the name ...
        self.assertNotIn("personal.firstName", cv_checks.athena_checks(both, {}))   # ... but names are not cleared
        passport = self.draft_of(document(CV), document(PASSPORT, from_cv=False))
        checked = cv_checks.athena_checks(passport, {})
        self.assertEqual(checked["personal.dateOfBirth"]["proof"], cv_fields.PASSPORT_LINES)
        self.assertNotIn("ids.Passport.last4", checked)   # too few answers measured: not cleared (D158)
        weak = json.loads(json.dumps(both))
        weak["extraction"]["fields"]["personal.dateOfBirth"] = "low"   # a proof on a field no longer sure counts for nothing
        self.assertNotIn("personal.dateOfBirth", cv_checks.athena_checks(weak, {}))
        self.assertEqual(cv_checks.athena_checks({"bfCv": None, "extraction": {}}, {}), {})
        self.assertTrue(set(cv_checks.AUTO_KINDS) <= set(cv_checks.PATHS))

    def test_split_labels_and_unlisted_workers(self):
        key = {"sample": {"dateOfBirth": "1991-03-05"}}
        draft = self.draft_of(document(CV), document(ID_CARD, from_cv=False))
        with tempfile.TemporaryDirectory() as folder:
            drafts, answers, split = (Path(folder) / name for name in ("drafts", "key", "split"))
            drafts.write_text(json.dumps({"sample": draft}), encoding="utf-8")
            answers.write_text(json.dumps(key), encoding="utf-8")
            flags = [str(drafts), "--key", str(answers), "--split", str(split)]
            for args in (["gate", *flags], ["score", *flags, "--half", "held", "--sure"]):
                split.write_text('{"private-id":"typo"}', encoding="utf-8")
                with self.assertRaises(SystemExit) as error:
                    cv_read.main(args)
                self.assertEqual(str(error.exception), "Invalid split labels: 1. Expected tune or held.")
                split.write_text("{}", encoding="utf-8")
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    cv_read.main(args)
                self.assertIn("held 1 sure" if args[0] == "gate" else "(held half): 1 CVs", output.getvalue())

    def test_proof_must_match_the_field(self):
        draft = self.draft_of(document(CV), document(ID_CARD, from_cv=False))
        path = "personal.dateOfBirth"
        for label in ("unknown", cv_fields.CHECK_DIGIT):
            with self.subTest(label=label):
                draft["extraction"]["proof"][path] = label
                counts = cv_read.gate_counts({"w": draft}, {"w": {"dateOfBirth": "1991-03-05"}}, {})
                self.assertEqual(counts["dateOfBirth"]["held"], (0, 0))
                self.assertNotIn(path, cv_checks.athena_checks(draft, {}))

    def test_master_id_formats(self):
        for value in ("0124", "XXXX XXXX 0124", "xxxx-xxxx-0124", "****0124"):
            self.assertTrue(cv_checks._same("aadhaarLast4", value, "0124"))
        for value in ("zzz0124", "124", "X0124", "123450124"):
            self.assertFalse(cv_checks._same("aadhaarLast4", value, "0124"))
        self.assertTrue(cv_checks._same("passportLast4", "****-a123", "A123"))
        self.assertFalse(cv_checks._same("passportLast4", "prefix-a123", "A123"))
        self.assertFalse(cv_checks._same("dateOfBirth", "03/05/1991", "03/05/1991"))

    def test_the_gate_names_the_kinds_that_qualify_and_fails_when_one_does_not(self):
        high, key, halves, drafts = cv_fields.HIGH, {}, {}, {}
        for n in range(1, 7):
            worker = f"w{n}"
            drafts[worker] = Measuring.invented_draft(
                "Sample Tester", "Welder", "9000012345", {"personal.dateOfBirth": high, "ids.Aadhaar.last4": high},
                {"personal.dateOfBirth": cv_fields.AGREE, "ids.Aadhaar.last4": cv_fields.CHECK_DIGIT})
            key[worker] = {"dateOfBirth": "1991-03-05", "aadhaarLast4": "0124", "mobile": "9000012345"}
            halves[worker] = "tune" if n <= 3 else "held"

        def run(drafts, key, halves):
            with tempfile.TemporaryDirectory() as folder:
                for name, value in (("drafts", drafts), ("key", key), ("split", halves)):
                    (Path(folder) / f"{name}.json").write_text(json.dumps(value), encoding="utf-8")
                printed = io.StringIO()
                with contextlib.redirect_stdout(printed):
                    code = cv_read.main(["gate", str(Path(folder) / "drafts.json"), "--key", str(Path(folder) / "key.json"),
                                         "--split", str(Path(folder) / "split.json")])
            return code, printed.getvalue()

        code, shown = run(drafts, key, halves)
        self.assertEqual(code, 0, shown)
        self.assertIn("dateOfBirth: tune 3 sure, 0 wrong; held 3 sure, 0 wrong: QUALIFIES (checked by ATHENA today)", shown)
        self.assertIn("aadhaarLast4: tune 3 sure, 0 wrong; held 3 sure, 0 wrong: QUALIFIES (checked by ATHENA today)", shown)
        self.assertIn("mobile: tune 0 sure, 0 wrong; held 0 sure, 0 wrong: no, too few", shown)   # sure on a label alone
        self.assertIn("passportLast4: tune 0 sure, 0 wrong; held 0 sure, 0 wrong: no, too few", shown)
        self.assertIn("All of them still qualify.", shown)
        for value in ("Sample", "Tester", "9000012345", "1991", "0124"):
            self.assertNotIn(value, shown)
        # one wrong answer on the held half: that kind no longer qualifies and the gate says so with exit 1
        wrong = json.loads(json.dumps(drafts))
        wrong["w5"]["bfCv"]["personal"]["dateOfBirth"] = "1991-03-06"
        code, shown = run(wrong, key, halves)
        self.assertEqual(code, 1)
        self.assertIn("dateOfBirth: tune 3 sure, 0 wrong; held 3 sure, 1 wrong: no, wrong answers", shown)
        self.assertIn("NO LONGER QUALIFY: dateOfBirth", shown)
        # too few on a half: also not cleared
        code, shown = run({w: d for w, d in drafts.items() if w != "w6"}, key, halves)
        self.assertEqual(code, 1)
        self.assertIn("held 2 sure, 0 wrong: no, too few (needs 3 on each half)", shown)


class Service(unittest.TestCase):
    """reader/cv_service.py (D153): the reader over HTTP on 127.0.0.1, as BlueForce calls it."""

    ORIGIN = "http://localhost:5182"

    def setUp(self):
        import cv_service
        self.cv_service = cv_service
        self.folder = Path(tempfile.mkdtemp())
        self.root = self.folder / "files"
        (self.root / "w1").mkdir(parents=True)
        (self.root / "w1" / "cv.txt").write_text(CV, encoding="utf-8")
        (self.folder / "outside.txt").write_text(CV, encoding="utf-8")
        self.token = None
        self.start()

    def start(self, token=None, **options):
        import threading
        self.reader = self.cv_service.Reader(self.folder / "data", [self.root], **options)
        self.server = self.cv_service.serve(self.reader, 0, [self.ORIGIN], token, log=False)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        import shutil
        shutil.rmtree(self.folder, ignore_errors=True)

    def call(self, method, path, body=None, headers=None, raw=None):
        """(status, the JSON answer, the answer's headers)."""
        import http.client
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        data = raw if raw is not None else None if body is None else json.dumps(body).encode()
        sent = {"Content-Type": "application/json"} if data is not None else {}
        connection.request(method, path, body=data, headers={**sent, **(headers or {})})
        answer = connection.getresponse()
        text = answer.read()
        connection.close()
        return answer.status, (json.loads(text) if text else None), dict(answer.getheaders())

    def test_health(self):
        status, answer, _ = self.call("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual((answer["ok"], answer["api"], answer["engine"], answer["fill"]),
                         (True, 4, "ATHENA CV reader", ["xlsx", "docx"]))
        # D182: what this ATHENA is, so BlueForce shows only what it can do and stops only the process ATHENA names
        self.assertEqual((answer["abilities"], answer["pid"]), (["cv-reading", "copies", "ready-check"], os.getpid()))
        self.assertTrue(answer["commit"] is None or re.fullmatch(r"[0-9a-f]{40}([0-9a-f]{24})?", answer["commit"]))

    def test_health_names_the_commit_of_a_checkout(self):   # D182
        import subprocess
        if cv_text.runtime_folder(cv_read.REPO.parent):
            self.skipTest("run from ATHENA's private runtime: test_health_takes_the_runtime_s_commit covers it")
        try:
            done = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--show-toplevel", "HEAD"], capture_output=True,
                                  text=True, timeout=30)
        except OSError:
            self.skipTest("git is not installed")
        lines = done.stdout.split()
        if done.returncode or len(lines) != 2 or not os.path.samefile(lines[0], ROOT):
            self.skipTest("this copy of the repo is not a git checkout of its own")
        self.assertEqual(self.call("GET", "/health")[1]["commit"], lines[1])

    def test_health_takes_the_runtime_s_commit(self):   # D182: athena\MANIFEST.json, written by KB-1's builder
        from unittest.mock import patch
        athena = self.folder / "athena"
        (athena / "app").mkdir(parents=True)
        made = "0123456789abcdef" * 2 + "01234567"
        for value, expected in ((made, made), (made.upper(), None), (made[:39], None), ("C:\\a\\folder", None),
                                (None, None), (40, None)):
            (athena / "MANIFEST.json").write_text(json.dumps({"component": "ATHENA", "commit": value}), encoding="utf-8")
            with patch.object(cv_read, "REPO", athena / "app"):
                self.assertEqual(self.cv_service.Reader(self.folder / "data").health()["commit"], expected, value)

    def test_health_answers_when_git_cannot_say(self):   # D182: the commit never fails /health
        import subprocess
        from unittest.mock import patch
        checkout = self.folder / "checkout"
        checkout.mkdir()
        made = "fedcba9876543210" * 4
        with patch.object(cv_read, "REPO", checkout):
            for failure in (FileNotFoundError("git"), PermissionError("git"), subprocess.TimeoutExpired("git", 2),
                            subprocess.CompletedProcess([], 128, "", "fatal: not a git repository"),
                            subprocess.CompletedProcess([], 0, f"{self.folder}\n{made}\n", ""),   # another work tree's
                            subprocess.CompletedProcess([], 0, f"{checkout}\nHEAD\n", "")):   # no commit yet
                run = patch.object(self.cv_service.subprocess, "run",
                                   **({"side_effect": failure} if isinstance(failure, Exception) else {"return_value": failure}))
                with run:
                    self.assertIsNone(self.cv_service.commit(), failure)
            with patch.object(self.cv_service.subprocess, "run",
                              return_value=subprocess.CompletedProcess([], 0, f"{checkout}\n{made}\n", "")):
                self.assertEqual(self.cv_service.commit(), made)
            self.server.shutdown()
            self.server.server_close()
            with patch.object(self.cv_service.subprocess, "run", side_effect=FileNotFoundError("git")):
                self.start()
        status, answer, _ = self.call("GET", "/health")
        self.assertEqual((status, answer["commit"], answer["api"]), (200, None, 4))

    def test_read_a_file_by_path_gives_blueforce_s_shape(self):
        status, answer, _ = self.call("POST", "/read", {"worker": "w1", "files": [{"path": "w1/cv.txt"}]})
        self.assertEqual(status, 200, answer)
        self.assertEqual(answer["worker"], "w1")
        self.assertEqual(answer["mobile"], "9000012345")
        self.assertEqual(answer["files"], ["cv.txt"])
        extraction = answer["extraction"]
        self.assertEqual(extraction["engine"], "ATHENA CV reader")
        self.assertEqual(extraction["pagesRead"], 1)
        self.assertLessEqual(set(extraction["fields"].values()), {"high", "low", "missing"})
        self.assertEqual(extraction["fields"]["mobile"], "high")
        self.assertIn("ids.Aadhaar.last4", extraction["fields"])
        self.assertNotIn("unreadable", extraction)
        self.assertEqual({i["type"]: i["last4"] for i in answer["bfCv"]["ids"]}.get("Aadhaar"), "0123")
        self.assertNotIn("2345 6789 0123", json.dumps(answer))
        kept = "".join(p.read_text(encoding="utf-8") for p in (self.folder / "data" / "text").iterdir())
        self.assertIn("XXXX XXXX 0123", kept)
        self.assertNotIn("2345 6789 0123", kept)

    def test_a_sent_file_is_read_then_deleted(self):
        data = base64_of(CV)
        status, answer, _ = self.call("POST", "/read", {"files": [{"name": "Resume.TXT", "data": data, "kind": "cv"}]})
        self.assertEqual(status, 200, answer)
        self.assertEqual(answer["files"], ["Resume.TXT"])
        self.assertEqual(answer["mobile"], "9000012345")
        self.assertEqual(list((self.folder / "data" / "uploads").iterdir()), [])

    def test_only_files_under_a_root(self):
        for path in ("../outside.txt", str(self.folder / "outside.txt")):
            status, answer, _ = self.call("POST", "/read", {"files": [{"path": path}]})
            self.assertEqual(status, 403, answer)
        status, _, _ = self.call("POST", "/read", {"files": [{"path": "w1/none.txt"}]})
        self.assertEqual(status, 404)
        status, _, _ = self.call("POST", "/read", {"files": [{"name": "run.exe", "data": base64_of("x")}]})
        self.assertEqual(status, 415)
        self.assertEqual(list((self.folder / "data" / "uploads").iterdir()), [])

    def test_bad_requests(self):
        self.assertEqual(self.call("POST", "/read", {"files": []})[0], 400)
        self.assertEqual(self.call("POST", "/read", {"worker": "../w1", "files": [{"path": "w1/cv.txt"}]})[0], 400)
        self.assertEqual(self.call("POST", "/read", {"files": [{"path": "w1/cv.txt", "kind": "photo"}]})[0], 400)
        self.assertEqual(self.call("POST", "/read", raw=b"not json")[0], 400)
        plain = self.call("POST", "/read", raw=b"{}", headers={"Content-Type": "text/plain"})
        self.assertEqual(plain[0], 415)
        self.assertEqual(self.call("GET", "/read")[0], 404)
        self.assertEqual(self.call("POST", "/nothing", {})[0], 404)

    def test_only_this_pc_and_allowed_pages(self):
        self.assertEqual(self.call("GET", "/health", headers={"Host": "reader.example.invalid"})[0], 400)
        status, _, _ = self.call("POST", "/read", {"files": [{"path": "w1/cv.txt"}]},
                                 headers={"Origin": "http://elsewhere.invalid"})
        self.assertEqual(status, 403)
        status, _, headers = self.call("OPTIONS", "/read", headers={"Origin": self.ORIGIN,
                                                                     "Access-Control-Request-Method": "POST"})
        self.assertEqual(status, 204)
        self.assertEqual(headers["Access-Control-Allow-Origin"], self.ORIGIN)
        self.assertEqual(self.call("OPTIONS", "/read", headers={"Origin": "http://elsewhere.invalid"})[0], 403)
        status, _, headers = self.call("GET", "/health", headers={"Origin": self.ORIGIN})
        self.assertEqual((status, headers["Access-Control-Allow-Origin"]), (200, self.ORIGIN))

    def test_refused_post_delivers_response_with_large_body(self):
        payload = b" " * (300 * 1024)
        for attempt in range(30):
            with self.subTest(attempt=attempt):
                status, answer, headers = self.call("POST", "/read", raw=payload,
                                                    headers={"Origin": "http://elsewhere.invalid"})
                self.assertEqual(status, 403)
                self.assertIn("error", answer)
                self.assertEqual(headers["Connection"], "close")

    def test_a_token_when_one_is_set(self):
        self.server.shutdown()
        self.server.server_close()
        self.start(token="an-invented-token-0123456789")
        self.assertEqual(self.call("GET", "/health")[0], 401)
        self.assertEqual(self.call("GET", "/health", headers={"X-Reader-Token": "wrong"})[0], 401)
        self.assertEqual(self.call("GET", "/health", headers={"X-Reader-Token": "an-invented-token-0123456789"})[0], 200)

    def test_checked_answers_are_kept_masked_for_scoring(self):
        result = cv_fields.extract(pages(CV))
        saved = json.loads(json.dumps(result["bfCv"]))
        saved["personal"]["firstName"] = "Sample 2345 6789 0124"   # a number typed where it never belongs
        body = {"worker": "w1", "saved": saved, "mobile": "+91 90000 12345", "checked": {"mobile": {
            "by": "BF OBS", "at": "2026-12-08T10:00:00Z", "changed": False}}, "ignored": "x"}
        status, answer, _ = self.call("POST", "/checked", body)
        self.assertEqual((status, answer), (200, {"kept": "w1.json"}))
        record = json.loads((self.folder / "data" / "checked" / "w1.json").read_text(encoding="utf-8"))
        self.assertEqual(record["id"], "w1")
        self.assertNotIn("ignored", record)
        self.assertNotIn("2345 6789 0124", json.dumps(record))
        self.assertEqual(record["mobile"], "+91 90000 12345")
        draft = {"bfCv": result["bfCv"], "mobile": result["mobile"], "extraction": {"fields": result["fields"]}}
        rows = {r[1]: r[4] for r in cv_read.checked_rows({"w1": draft}, {"w1": record})}
        self.assertEqual(rows["mobile"], "right")
        self.assertEqual(self.call("POST", "/checked", {"worker": "w1"})[0], 400)
        self.assertEqual(self.call("POST", "/checked", {"worker": "a/b", "saved": {}})[0], 400)

    def test_athena_checks_only_when_told_what_the_master_list_holds(self):
        """D158: /read answers `extraction.checkedBy`; with no "known" it is empty, and nothing is stored."""
        (self.root / "w2").mkdir()
        (self.root / "w2" / "cv.txt").write_text(CV, encoding="utf-8")
        (self.root / "w2" / "card.txt").write_text(ID_CARD, encoding="utf-8")
        files = [{"path": "w2/cv.txt", "kind": "cv"}, {"path": "w2/card.txt", "kind": "other"}]

        def asked(**extra):
            status, answer, _ = self.call("POST", "/read", {"worker": "w2", "files": files, **extra})
            return status, answer

        status, answer = asked()
        self.assertEqual((status, answer["extraction"]["checkedBy"]), (200, {}))
        self.assertEqual(answer["extraction"]["proof"]["ids.Aadhaar.last4"], "check-digit")
        status, answer = asked(known={"dateOfBirth": "1991-03-05", "aadhaarLast4": "0124", "other": "ignored"})
        self.assertEqual(status, 200, answer)
        self.assertEqual({p: c["master"] for p, c in answer["extraction"]["checkedBy"].items()},
                         {"personal.dateOfBirth": "agrees", "ids.Aadhaar.last4": "agrees"})
        status, answer = asked(known={"dateOfBirth": "1991-03-06", "aadhaarLast4": None})
        self.assertEqual({p: c["master"] for p, c in answer["extraction"]["checkedBy"].items()},
                         {"ids.Aadhaar.last4": "silent"})
        for bad in ([], "1991-03-05", {"dateOfBirth": 19910305}, {"dateOfBirth": "x" * 41},
                    {f"k{n}": "" for n in range(11)}):
            self.assertEqual(asked(known=bad)[0], 400, bad)
        self.assertFalse(any("known" in p.read_text(encoding="utf-8") for p in (self.folder / "data").rglob("*.json")))

    def test_checked_schema(self):
        entry = {"by": "Sample Reviewer", "at": "2026-12-11", "changed": False}
        validate = self.cv_service._validate_checked
        validate({"mobile": entry})
        for invalid in (None, [], dict.fromkeys(range(501), entry), {"x" * 121: entry}, {1: entry},
                        {"mobile": []}, {"mobile": {"by": "Sample Reviewer"}},
                        {"mobile": dict(entry, extra=True)}, {"mobile": dict(entry, by=42)},
                        {"mobile": dict(entry, by="  ")}, {"mobile": dict(entry, by="x" * 81)},
                        {"mobile": dict(entry, at=None)}, {"mobile": dict(entry, changed=1)}):
            with self.assertRaises(self.cv_service.Refused):
                validate(invalid)
        for reviewer in ("athena ", "Athena-AI", "(ATHENA)", "kronos ", "Kronos-AI", "(KRONOS)"):   # KRONOS: before D179
            with self.assertRaises(self.cv_service.Refused):
                validate({"mobile": dict(entry, by=reviewer)})

    def test_checked_never_takes_athena_s_own_checks(self):
        """D158: /checked keeps what a person approved; ATHENA's checks are refused there and, listed apart in
        `athenaChecked`, are kept only so scoring can leave them out."""
        saved = json.loads(json.dumps(cv_fields.extract(pages(CV))["bfCv"]))
        theirs = {"personal.dateOfBirth": {"by": "Athena", "at": "2026-12-11T10:00:00Z", "changed": False}}
        status, answer, _ = self.call("POST", "/checked", {"worker": "w1", "saved": saved, "checked": theirs})
        self.assertEqual(status, 400, answer)
        self.assertIn("ATHENA", answer["error"])
        self.assertFalse((self.folder / "data" / "checked" / "w1.json").exists())
        person = {"mobile": {"by": "BF OBS", "at": "2026-12-11T10:00:00Z", "changed": False}}
        for bad in ("personal.dateOfBirth", [5], ["x" * 121]):
            self.assertEqual(self.call("POST", "/checked", {"worker": "w1", "saved": saved, "checked": person,
                                                            "athenaChecked": bad})[0], 400)
        status, answer, _ = self.call("POST", "/checked", {"worker": "w1", "saved": saved, "checked": person,
                                                           "athenaChecked": ["personal.dateOfBirth"]})
        self.assertEqual((status, answer), (200, {"kept": "w1.json"}))
        record = json.loads((self.folder / "data" / "checked" / "w1.json").read_text(encoding="utf-8"))
        self.assertEqual((list(record["checked"]), record["athenaChecked"]), (["mobile"], ["personal.dateOfBirth"]))

    def test_checked_still_reads_the_name_before_the_rename(self):
        """D179: a BlueForce page from before the rename sends kronosChecked; it is kept as athenaChecked, never as a
        person's check, and a request with both names is refused."""
        saved = json.loads(json.dumps(cv_fields.extract(pages(CV))["bfCv"]))
        person = {"mobile": {"by": "BF OBS", "at": "2026-12-11T10:00:00Z", "changed": False}}
        self.assertEqual(self.call("POST", "/checked", {"worker": "w1", "saved": saved, "checked": person,
                                                        "kronosChecked": "personal.dateOfBirth"})[0], 400)
        both = {"worker": "w1", "saved": saved, "checked": person, "athenaChecked": [], "kronosChecked": []}
        self.assertEqual(self.call("POST", "/checked", both)[0], 400)
        self.assertFalse((self.folder / "data" / "checked" / "w1.json").exists())
        status, answer, _ = self.call("POST", "/checked", {"worker": "w1", "saved": saved, "checked": person,
                                                           "kronosChecked": ["personal.dateOfBirth"]})
        self.assertEqual((status, answer), (200, {"kept": "w1.json"}))
        record = json.loads((self.folder / "data" / "checked" / "w1.json").read_text(encoding="utf-8"))
        self.assertEqual((record["athenaChecked"], "kronosChecked" in record), (["personal.dateOfBirth"], False))

    def test_excel_and_word_copies_are_made_and_nothing_is_kept(self):
        def kept():
            return sorted(p.relative_to(self.folder).as_posix() for p in (self.folder / "data").rglob("*"))

        before = kept()
        sheet = {"sheets": [{"name": "Workers", "columns": ["Name"], "rows": [["=1+1"]]}]}
        status, answer, _ = self.call("POST", "/fill/xlsx", sheet)
        self.assertEqual(status, 200, answer)
        self.assertEqual(base64.b64decode(answer["data"])[:2], b"PK")
        status, answer, _ = self.call("POST", "/fill/docx", bf_cv_spec())
        self.assertEqual(status, 200, answer)
        self.assertEqual(base64.b64decode(answer["data"])[:2], b"PK")
        status, answer, _ = self.call("POST", "/fill/docx", {"template": "../../CLAUDE.md"})
        self.assertEqual((status, list(answer)), (400, ["error"]))
        self.assertEqual(self.call("POST", "/fill/xlsx", {"sheets": []})[0], 400)
        self.assertEqual(self.call("POST", "/fill/xlsx", sheet, headers={"Origin": "http://elsewhere.invalid"})[0], 403)
        self.assertEqual(self.call("POST", "/fill/xlsx", sheet, headers={"Host": "elsewhere.invalid"})[0], 400)
        self.assertEqual(kept(), before)

    @staticmethod
    def ready_body():   # D185: an invented welder, as BlueForce sends one
        return {"asOf": "2026-12-15", "workers": [{
            "worker": "BFID-00-00042", "documents": ["CV", "Aadhaar", "Bank", "Photo"],
            "bfCv": {"trade": "Welder", "personal": {"firstName": "Sample", "lastName": "Tester"},
                     "ids": [{"type": "Aadhaar", "last4": "0124"}],
                     "wpqs": [{"number": "WQ-1001", "issuedBy": "", "expiryDate": "2027-01-05",
                               "details": {"process": "GTAW", "position": "6G"}}]},
            "checked": {"personal.firstName": {"by": "BF OBS", "at": "2026-12-10T10:00:00Z", "changed": False}},
            "athenaChecked": ["ids.Aadhaar.last4"]}]}

    def test_the_work_ready_check(self):   # D185: what a worker lacks, and the Excel list; nothing is kept
        def kept():
            return sorted(p.relative_to(self.folder).as_posix() for p in (self.folder / "data").rglob("*"))

        before = kept()
        status, answer, _ = self.call("POST", "/ready", self.ready_body())
        self.assertEqual(status, 200, answer)
        (result,) = answer["results"]
        self.assertEqual((answer["asOf"], result["worker"], result["ready"]), ("2026-12-15", "BFID-00-00042", False))
        self.assertEqual(result["counts"], {"ok": 4, "missing": 0, "expired": 0, "expiring": 1, "toCheck": 0})
        self.assertEqual({item["item"]: item["status"] for item in result["items"]},
                         {"CV": "ok", "Aadhaar": "ok", "Bank": "ok", "Photo": "ok", "WPQ": "expiring"})
        self.assertNotIn("0124", json.dumps(answer))
        status, answer, _ = self.call("POST", "/ready/xlsx", self.ready_body())
        self.assertEqual(status, 200, answer)
        import openpyxl
        book = openpyxl.load_workbook(io.BytesIO(base64.b64decode(answer["data"])))
        self.assertEqual((answer["asOf"], book.sheetnames), ("2026-12-15", ["Ready list", "Expiry dates", "Summary"]))
        self.assertEqual([book["Ready list"][cell].value for cell in ("A2", "B2", "D2", "G2")],
                         ["BFID-00-00042", "Sample Tester", "No", "WPQ"])
        self.assertEqual(book["Expiry dates"]["C2"].value, "WPQ GTAW 6G")
        for path in ("/ready", "/ready/xlsx"):
            status, answer, _ = self.call("POST", path, {"workers": [{"worker": "BFID-00-00042"}]})
            self.assertEqual((status, list(answer)), (400, ["error"]))
            self.assertEqual(self.call("POST", path, self.ready_body(), headers={"Origin": "http://elsewhere.invalid"})[0],
                             403)
        self.assertEqual(kept(), before)

    def test_the_work_ready_check_needs_the_key(self):   # D185, as every call does
        self.server.shutdown()
        self.server.server_close()
        self.start(token="an-invented-token-0123456789")
        self.assertEqual(self.call("POST", "/ready", self.ready_body())[0], 401)
        self.assertEqual(self.call("POST", "/ready", self.ready_body(),
                                   headers={"X-Reader-Token": "an-invented-token-0123456789"})[0], 200)

    def test_without_its_rules_the_work_ready_check_is_off(self):   # D185
        self.server.shutdown()
        self.server.server_close()
        self.start(rules=self.folder / "no-such-rules.json")
        self.assertNotIn("ready-check", self.call("GET", "/health")[1]["abilities"])
        for path in ("/ready", "/ready/xlsx"):
            status, answer, _ = self.call("POST", path, self.ready_body())
            self.assertEqual(status, 501)
            self.assertIn("rules", answer["error"])

    def test_the_ready_list_needs_the_copies_and_the_check_does_not(self):   # D185
        saved, self.cv_service.athena_fill = self.cv_service.athena_fill, None
        try:
            self.assertEqual(self.call("POST", "/ready/xlsx", self.ready_body())[0], 501)
            self.assertEqual(self.call("POST", "/ready", self.ready_body())[0], 200)
            self.assertEqual(self.call("GET", "/health")[1]["abilities"], ["cv-reading", "ready-check"])
        finally:
            self.cv_service.athena_fill = saved

    def test_it_never_keeps_data_inside_the_repo(self):
        with self.assertRaises(SystemExit):
            self.cv_service.Reader(ROOT / "reader" / "service-data")
        self.assertFalse((ROOT / "reader" / "service-data").exists())


def free_port():
    import socket
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def ended(pid):
    """True once process `pid` has ended; one that ended and waits for its parent to collect it counts as ended."""
    if sys.platform == "win32":
        import ctypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.argtypes = (ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong)
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
        kernel32.WaitForSingleObject.restype = ctypes.c_ulong
        kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
        handle = kernel32.OpenProcess(0x00100000, False, pid)   # SYNCHRONIZE
        if not handle:
            return True
        try:
            return kernel32.WaitForSingleObject(handle, 0) == 0
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] == "Z"
    except (OSError, IndexError):
        return False


class StopsWithItsLauncher(unittest.TestCase):
    """D182: started with --parent-pid, the service stops by itself once the program that started it has ended, even when
    that program was killed outright and ran no exit handler (BlueForce's launcher, KB-2)."""

    SERVICE = ROOT / "reader" / "cv_service.py"

    def setUp(self):
        import shutil
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, True)

    @staticmethod
    def health(port):
        import http.client
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", "/health")
            answer = connection.getresponse()
            return answer.status, json.loads(answer.read())
        finally:
            connection.close()

    @staticmethod
    def stop(pid):   # only after a failure: the service a test started must not outlive it
        import signal
        if not ended(pid):
            with contextlib.suppress(OSError):
                os.kill(pid, signal.SIGTERM)   # on Windows: TerminateProcess

    def test_it_stops_when_its_launcher_is_killed(self):
        import subprocess
        import time
        port, log = free_port(), self.folder / "service.log"
        launcher = self.folder / "launcher.py"   # starts the service as BlueForce's launcher does, then waits
        launcher.write_text("import os, subprocess, sys, time\n"
                            "with open(sys.argv[2], 'ab') as log:\n"
                            "    subprocess.Popen([sys.executable, '-I', '-B', sys.argv[1], '--data', sys.argv[3],\n"
                            "                      '--port', sys.argv[4], '--parent-pid', str(os.getpid())],\n"
                            "                     stdout=log, stderr=log)\n"
                            "time.sleep(600)\n", encoding="utf-8")
        running = subprocess.Popen([sys.executable, "-I", "-B", str(launcher), str(self.SERVICE), str(log),
                                    str(self.folder / "data"), str(port)],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(running.wait)
        self.addCleanup(running.kill)
        pid, deadline = None, time.monotonic() + 60
        while pid is None and time.monotonic() < deadline:
            try:
                pid = self.health(port)[1]["pid"]
            except (OSError, ValueError, KeyError):
                time.sleep(0.2)
        self.assertIsNotNone(pid, "the service did not answer")
        self.addCleanup(self.stop, pid)
        self.assertFalse(ended(pid))
        running.kill()   # killed outright: none of its exit handlers runs
        running.wait()
        deadline = time.monotonic() + 30
        while not ended(pid) and time.monotonic() < deadline:
            time.sleep(0.2)
        self.assertTrue(ended(pid), "the service outlived the program that started it")
        with self.assertRaises(OSError):
            self.health(port)
        self.assertIn("has ended, so the CV reader stops", log.read_text(encoding="utf-8", errors="replace"))

    def test_it_does_not_start_when_its_launcher_has_already_ended(self):
        import subprocess
        gone = subprocess.Popen([sys.executable, "-c", "pass"])
        gone.wait()
        log = self.folder / "service.log"
        with log.open("wb") as out:
            done = subprocess.run([sys.executable, "-I", "-B", str(self.SERVICE), "--data", str(self.folder / "data"),
                                   "--port", str(free_port()), "--parent-pid", str(gone.pid)],
                                  stdout=out, stderr=out, timeout=60)
        self.assertEqual(done.returncode, 1, log.read_text(encoding="utf-8", errors="replace"))
        self.assertIn("has already ended, so it does not start", log.read_text(encoding="utf-8", errors="replace"))
        self.assertFalse((self.folder / "data").exists())   # stopped before it made anything

    def test_a_process_number_is_above_0(self):
        import cv_service
        for wrong in ("0", "-5", "x"):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                cv_service.main(["--data", str(self.folder / "data"), "--parent-pid", wrong])
        self.assertFalse((self.folder / "data").exists())


def bf_cv_spec():
    """An invented worker's BF CV for compiler/athena_fill.py."""
    return {"template": "bf-cv",
            "fields": {"Kind": "Welder BF CV", "Bfid": "BFID-00-00001", "Name": "Sample Tester", "Headline": "Welder",
                       "ExperienceNote": "Total 2 years", "WpqNote": "", "TtNote": "None on record.",
                       "IbrNote": "None on record.", "IdNote": "None on record.", "Foot": "Made for a test."},
            "tables": {"personal": [["Gender", "Male"], ["Nationality", "Indian"]],
                       "skills": [["Processes", "GTAW"]],
                       "experience": [["Mockline Yard", "Welder", "Hazira, India", "01-02-2015", "Present"]],
                       "wpqs": [["MOCK-9", "GTAW", "6G · Pipe", "", "", "No expiry"]]},
            "keeps": {"Ibr": False}}


def base64_of(text):
    import base64
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


@unittest.skipUnless(pypdfium2, "needs pypdfium2")
class DocsPlan(unittest.TestCase):
    def test_all_pages_missing_source_and_absent_name(self):
        import openpyxl
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "bundle.pdf"
            with pypdfium2.PdfDocument.new() as packet, pypdfium2.PdfDocument(text_pdf(CV.splitlines())) as one:
                for _ in range(13):
                    packet.import_pages(one)
                packet.new_page(300, 400).close()
                packet.save(str(path))
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"BFID-01-99999": [str(path), str(root / "missing.pdf")]}))
            cache = root / "cache"
            cache.mkdir()
            cv_read.cached_text(path, cache, None, "eng", 12)
            with patch.object(cv_read, "engines", return_value=(None, "eng", False)):
                rc = cv_read.main(["docs-plan", "--manifest", str(manifest), "--out", str(root), "--cache", str(cache)])
            self.assertEqual(rc, 1)
            self.assertEqual(len(list(cache.glob("*.json"))), 2)
            workbook, = root.glob("*.xlsx")
            book = openpyxl.load_workbook(workbook)
            self.addCleanup(book.close)
            docs, pages, summary = book.worksheets
            self.assertEqual(docs.max_row, 2)
            self.assertIsNone(docs["B2"].value)
            self.assertEqual(docs["D2"].value, ", ".join(str(i) for i in range(1, 14)))
            self.assertEqual([r[1] for r in list(pages.values)[1:]], list(range(1, 15)))
            self.assertEqual(pages["C15"].value, "blank")
            totals = dict(list(summary.values)[1:])
            self.assertEqual((totals["Sources"], totals["Unreadable sources"], totals["Dropped blank pages"]), (2, 1, 1))

    def test_an_empty_photo_is_an_unreadable_source_and_the_sheet_is_still_written(self):
        import openpyxl
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cv, photo = root / "cv.pdf", root / "photo.jpg"
            cv.write_bytes(text_pdf(CV.splitlines()))
            photo.write_bytes(b"")
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"BFID-01-99999": [str(cv), str(photo)]}))
            with patch.object(cv_read, "engines", return_value=(None, "eng", False)):
                rc = cv_read.main(["docs-plan", "--manifest", str(manifest), "--out", str(root / "out"),
                                   "--cache", str(root / "cache")])
            self.assertEqual(rc, 1)
            workbook, = (root / "out").glob("*.xlsx")
            book = openpyxl.load_workbook(workbook)
            self.addCleanup(book.close)
            totals = dict(list(book.worksheets[2].values)[1:])
            self.assertEqual((totals["Sources"], totals["Unreadable sources"]), (2, 1))

    def test_workbook_from_both_manifest_shapes(self):
        import openpyxl
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            files = [root / n for n in ("record.pdf", "ABCDE1234F.pdf", "fragment.pdf")]
            for file, lines in zip(files, (ID_CARD.splitlines(), ["Driving licence", "K1234567"],
                                           ["Loose fragment 887766554433", "998877665544"])):
                file.write_bytes(text_pdf([*lines, 'Invented text layer for this page of the fictional test packet only.']))
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"r-1098765": {"cv": [str(files[0])],
                                                        "other": [str(files[0]), str(files[1])]},
                                            "998877665544": [str(files[2])]}))
            names = root / "names.json"
            names.write_text(json.dumps({"r-1098765": "Invented Worker", "998877665544": "ABCDE1234F"}))
            cache, out = root / "cache", root / "review"
            args = ["docs-plan", "--manifest", str(manifest), "--names", str(names), "--cache", str(cache), "--out", str(out)]
            with patch.object(cv_read, "engines", return_value=(None, "eng", False)):
                self.assertEqual(cv_read.main(args), 0)
                with self.assertRaises(SystemExit):
                    cv_read.main(args)
            self.assertEqual(len(list(cache.glob("*.all.json"))), 3)
            workbook, = out.glob("*.xlsx")
            book = openpyxl.load_workbook(workbook)
            self.addCleanup(book.close)
            self.assertEqual(book.sheetnames, ["Documents", "Pages", "Summary"])
            docs, pages, summary = book.worksheets
            self.assertEqual(list(next(docs.values)), ["BF ID", "Name", "Source", "Pages", "Kind", "Subtype",
                             "How sure", "Why", "Your kind", "Your pages", "Skip", "New file name"])
            self.assertEqual(list(next(pages.values)), ["Source", "Page", "Kind", "How sure", "Reasons"])
            self.assertEqual([row[6] for row in list(docs.values)[1:]], ["High", "Medium", "Low"])
            self.assertEqual(list(docs.values)[1][:2], ("r-1098765", "Invented Worker"))
            self.assertEqual(list(docs.values)[3][:2], (None, None))
            for number, fill in ((2, None), (3, "solid"), (4, "solid")):
                self.assertTrue(all(cell.fill.patternType == fill for cell in docs[number]))
                self.assertTrue(all(cell.value is None for cell in docs[number][8:]))
            self.assertNotEqual(docs["A3"].fill.fgColor.rgb, docs["A4"].fill.fgColor.rgb)
            self.assertEqual([row[0] for row in list(pages.values)[1:]],
                             [row[2] for row in list(docs.values)[1:]])
            totals = dict(list(summary.values)[1:])
            self.assertEqual((totals["Documents"], totals["Pages"], totals["Low"]), (3, 3, 1))
            self.assertTrue(all(type(n) is int for n in totals.values()))
            cells = str([row for sheet in book for row in sheet.values])
            for hidden in ("2345 6789 0124", "0124", "ABCDE1234F", "K1234567", "887766554433", "998877665544"):
                self.assertNotIn(hidden, cells)

    def test_recorded_kinds_reach_the_sheet(self):
        import openpyxl
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            file = root / "fragment.pdf"
            file.write_bytes(text_pdf(["Loose fragment", "Invented text layer for this page of the fictional test packet only."]))
            manifest, kinds = root / "manifest.json", root / "kinds.json"
            manifest.write_text(json.dumps({"r-1098765": [str(file)]}))
            kinds.write_text(json.dumps({str(file): "UAN / PF"}))
            args = ["docs-plan", "--manifest", str(manifest), "--kinds", str(kinds), "--cache", str(root / "cache"),
                    "--out", str(root / "review")]
            with patch.object(cv_read, "engines", return_value=(None, "eng", False)):
                self.assertEqual(cv_read.main(args), 0)
            workbook, = (root / "review").glob("*.xlsx")
            book = openpyxl.load_workbook(workbook)
            self.addCleanup(book.close)
            row = list(book["Documents"].values)[1]
            self.assertEqual((row[4], row[6]), ("uan_pf", "Medium"))
            self.assertIn("recorded-kind", row[7])
            sources = json.loads(workbook.with_suffix(".sources.json").read_text(encoding="utf-8"))["sources"]
            self.assertEqual(sources["Source 1"]["documents"][0]["kind"], "uan_pf")
            kinds.write_text(json.dumps({str(file): 3}))
            with patch.object(cv_read, "engines", return_value=(None, "eng", False)), \
                    contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                cv_read.main(args)


def multi_pdf(*pages_lines):
    """An invented PDF with one text page per list of lines; None makes an empty page."""
    with pypdfium2.PdfDocument.new() as packet:
        for lines in pages_lines:
            if lines is None:
                packet.new_page(300, 400).close()
                continue
            with pypdfium2.PdfDocument(text_pdf(lines)) as one:
                packet.import_pages(one)
        out = io.BytesIO()
        packet.save(out)
    return out.getvalue()


@unittest.skipIf(pypdfium2 is None, "pypdfium2 is not installed")
class SplitFiles(unittest.TestCase):
    """DS-4: docs-apply files a reviewed workbook's sources into worker folders (D166). Invented files only."""

    def setUp(self):
        import doc_files
        self.doc_files = doc_files
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / "received"
        self.src.mkdir()
        self.out = self.root / "workers"

    def source(self, name, data, worker="r-1098765", who="Invented Worker", documents=(), dropped=(), pages=None):
        path = self.src / name
        path.write_bytes(data)
        if pages is None:
            with pypdfium2.PdfDocument(data) as doc:
                pages = len(doc)
        import hashlib
        return {"path": str(path), "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "worker": worker,
                "bfId": worker, "name": who, "pageCount": pages, "dropped": list(dropped),
                "documents": [dict({"reasons": ["invented"], "confidence": "high"}, **d) for d in documents]}

    def review(self, sources, edits=None, added=()):
        """Write a review pair as docs-plan does; `edits` maps (source number, row in it) to the four editable cells."""
        import openpyxl
        import uuid
        book = openpyxl.Workbook()
        book.properties.identifier = uuid.uuid4().hex
        sheet = book.active
        sheet.title = "Documents"
        sheet.append(list(self.doc_files.HEADERS))
        mapping = {}
        for s, info in enumerate(sources, 1):
            key = f"Source {s}"
            mapping[key] = info
            for r, doc in enumerate(info["documents"]):
                mine = (edits or {}).get((s, r), (None, None, None, None))
                sheet.append([info["bfId"], info["name"], f"{key} - {Path(info['path']).name}",
                              ", ".join(map(str, doc["pages"])), doc["kind"], doc.get("subtype"),
                              doc["confidence"].title(), "invented", *mine])
        for s, cells in added:
            sheet.append([None, None, f"Source {s}", None, None, None, None, None, *cells])
        book.create_sheet("Pages")
        book.create_sheet("Summary")
        workbook = self.root / "docs-review.xlsx"
        book.save(workbook)
        workbook.with_suffix(".sources.json").write_text(
            json.dumps({"review": book.properties.identifier, "sources": mapping}), encoding="utf-8")
        return workbook

    def apply(self, workbook, *extra, out=None):
        err, std = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(std):
            rc = cv_read.main(["docs-apply", str(workbook), "--out", str(out or self.out), *extra])
        return rc, std.getvalue(), err.getvalue()

    def tree(self):
        return sorted(p.relative_to(self.out).as_posix() for p in self.out.rglob("*") if p.is_file()
                      and not p.name.startswith("."))

    def test_splits_pdf_into_kind_folders_and_rerun_writes_nothing(self):
        info = self.source("bundle.pdf", multi_pdf(CV.splitlines(), CV.splitlines(), ID_CARD.splitlines(), None,
                                                   ["Certificate of welder qualification"]),
                           documents=[{"kind": "cv", "pages": [1, 2]}, {"kind": "aadhaar", "pages": [3]},
                                      {"kind": "certificate", "subtype": "wpq", "pages": [5]}], dropped=[4])
        workbook = self.review([info])
        rc, out, err = self.apply(workbook, "--accept-high")
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("1 sources filed (3 files, 4 pages written, 1 skipped)", out)
        folder = "BFID-01-98765 Invented Worker"
        self.assertEqual(self.tree(), [f"{folder}/1 CV/CV.pdf", f"{folder}/2 ID/Aadhaar.pdf",
                                       f"{folder}/3 Certificates/Certificate - WPQ.pdf",
                                       "documents-log.json", "documents.json"])
        with pypdfium2.PdfDocument(str(self.out / folder / "1 CV" / "CV.pdf")) as cv:
            self.assertEqual(len(cv), 2)
        index = json.loads((self.out / "documents.json").read_text(encoding="utf-8"))
        worker = index["workers"]["r-1098765"]
        self.assertEqual((worker["folders"], worker["left"]), ([folder], False))
        self.assertEqual([(f["kind"], f["source"]["pages"]) for f in worker["files"]],
                         [("CV", [1, 2]), ("Aadhaar", [3]), ("Certificate", [5])])
        self.assertTrue(all(f["source"]["path"] == info["path"] and f["viewable"] for f in worker["files"]))
        before = {p: p.stat().st_mtime_ns for p in self.out.rglob("*") if p.is_file()}
        rc, out, err = self.apply(workbook, "--accept-high")
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("0 sources filed", out)
        self.assertIn("1 already filed", out)
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in self.out.rglob("*") if p.is_file()})

    def test_untouched_rows_wait_unless_high_rows_are_accepted(self):
        high = self.source("a.pdf", multi_pdf(ID_CARD.splitlines()), documents=[{"kind": "aadhaar", "pages": [1]}])
        low = self.source("b.pdf", multi_pdf(["Loose fragment"]),
                          documents=[{"kind": "other", "pages": [1], "confidence": "low"}])
        workbook = self.review([high, low])
        rc, out, _ = self.apply(workbook)
        self.assertEqual(rc, 0)
        self.assertIn("0 sources filed", out)
        self.assertIn("2 waiting for review", out)
        self.assertFalse(self.out.exists())
        rc, out, _ = self.apply(workbook, "--accept-high")
        self.assertIn("1 sources filed", out)
        self.assertIn("1 waiting for review", out)
        workbook.unlink()
        workbook.with_suffix(".sources.json").unlink()
        workbook = self.review([high, low], edits={(2, 0): ("Bank", None, None, "Passbook front")})
        rc, out, err = self.apply(workbook, "--accept-high")
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("1 sources filed", out)
        self.assertIn("1 already filed", out)
        self.assertIn("BFID-01-98765 Invented Worker/4 Bank/Passbook front.pdf", self.tree())

    def test_each_refusal_names_the_row_and_writes_nothing(self):
        info = self.source("two.pdf", multi_pdf(ID_CARD.splitlines(), ["Bank passbook IFSC"]),
                           documents=[{"kind": "aadhaar", "pages": [1]}, {"kind": "bank", "pages": [2]}])
        cases = {
            "outside this source": {(1, 0): ("Aadhaar", "3", None, None)},
            "more than once": {(1, 0): ("Aadhaar", "1-2", None, None), (1, 1): ("Bank", None, None, None)},
            "recognised document kind": {(1, 0): ("Spaceship", None, None, None), (1, 1): ("Bank", None, None, None)},
            "Skip with Yes": {(1, 0): ("Aadhaar", None, None, None), (1, 1): (None, None, "maybe", None)},
            "safe Windows name": {(1, 0): ("Aadhaar", None, None, "CON"), (1, 1): ("Bank", None, None, None)},
        }
        for words, edits in cases.items():
            with self.subTest(words):
                workbook = self.review([info], edits=edits)
                rc, out, err = self.apply(workbook)
                self.assertEqual(rc, 1)
                self.assertIn(words, err)
                self.assertRegex(err, r"Source 1, row [23]:")
                self.assertIn("1 refused", out)
                self.assertFalse(self.out.exists())
                workbook.unlink()
                workbook.with_suffix(".sources.json").unlink()
        workbook = self.review([info], edits={(1, 0): ("Aadhaar", None, None, None), (1, 1): ("Bank", "", "", None)})
        self.assertEqual(self.apply(workbook)[0], 0)
        # an empty Your pages means the proposal's own pages, and an empty Skip is no skip
        self.assertIn("BFID-01-98765 Invented Worker/4 Bank/Bank passbook.pdf", self.tree())
        workbook.unlink()
        workbook.with_suffix(".sources.json").unlink()
        three = self.source("three.pdf", multi_pdf(ID_CARD.splitlines(), ["Bank passbook IFSC"], ["more"]),
                            documents=[{"kind": "aadhaar", "pages": [1]}, {"kind": "bank", "pages": [2, 3]}])
        workbook = self.review([three], edits={(1, 0): ("Aadhaar", None, None, None), (1, 1): ("Bank", "2", None, None)})
        rc, _, err = self.apply(workbook)
        self.assertEqual(rc, 1)
        self.assertIn("A page is neither used nor skipped.", err)

    def test_an_added_row_splits_one_proposal_in_two(self):
        info = self.source("joined.pdf", multi_pdf(CV.splitlines(), ["Trade test certificate"]),
                           documents=[{"kind": "cv", "pages": [1, 2], "confidence": "medium"}])
        workbook = self.review([info], edits={(1, 0): ("CV", "1", None, None)},
                               added=[(1, ("Certificate", "2", None, "Certificate - trade test"))])
        rc, out, err = self.apply(workbook)
        self.assertEqual((rc, err), (0, ""))
        folder = "BFID-01-98765 Invented Worker"
        self.assertEqual(self.tree()[:2], [f"{folder}/1 CV/CV.pdf", f"{folder}/3 Certificates/Certificate - trade test.pdf"])
        workbook.unlink()
        workbook.with_suffix(".sources.json").unlink()
        for cells in (("Certificate", None, None, None), (None, "2", None, None), ("Certificate", "2", "Yes", None)):
            workbook = self.review([info], edits={(1, 0): ("CV", "1", None, None)}, added=[(1, cells)])
            rc, _, err = self.apply(workbook, out=self.root / "other")
            self.assertEqual(rc, 1)
            self.assertIn("An added row needs Your kind and Your pages, and no Skip.", err)
            workbook.unlink()
            workbook.with_suffix(".sources.json").unlink()

    def test_pictures_word_and_text_are_copied_byte_for_byte_and_numbered(self):
        front, back = b"\xff\xd8 invented front", b"\xff\xd8 invented back"
        sources = [self.source("front.jpeg", front, pages=1, documents=[{"kind": "aadhaar", "pages": [1]}]),
                   self.source("back.jpeg", back, pages=1, documents=[{"kind": "aadhaar", "pages": [1]}]),
                   self.source("uan.txt", b"UAN invented", pages=1, documents=[{"kind": "uan_pf", "pages": [1]}]),
                   self.source("cv.docx", b"PK invented", pages=1, documents=[{"kind": "cv", "pages": [1]}])]
        rc, out, err = self.apply(self.review(sources), "--accept-high")
        self.assertEqual((rc, err), (0, ""))
        folder = self.out / "BFID-01-98765 Invented Worker"
        self.assertEqual((folder / "2 ID" / "Aadhaar 1.jpeg").read_bytes(), front)
        self.assertEqual((folder / "2 ID" / "Aadhaar 2.jpeg").read_bytes(), back)
        self.assertEqual((folder / "5 Other" / "UAN - PF.txt").read_bytes(), b"UAN invented")
        self.assertEqual((folder / "1 CV" / "CV.docx").read_bytes(), b"PK invented")
        index = json.loads((self.out / "documents.json").read_text(encoding="utf-8"))
        viewable = {f["name"]: f["viewable"] for f in index["workers"]["r-1098765"]["files"]}
        self.assertEqual((viewable["CV.docx"], viewable["Aadhaar 1.jpeg"]), (False, True))

    def test_hand_added_files_survive_and_a_changed_review_is_refused(self):
        one = self.source("one.pdf", multi_pdf(ID_CARD.splitlines()), documents=[{"kind": "aadhaar", "pages": [1]}])
        workbook = self.review([one])
        self.assertEqual(self.apply(workbook, "--accept-high")[0], 0)
        folder = self.out / "BFID-01-98765 Invented Worker" / "2 ID"
        (folder / "Boss note.pdf").write_bytes(b"by hand")
        filed = (folder / "Aadhaar.pdf").read_bytes()
        workbook.unlink()
        workbook.with_suffix(".sources.json").unlink()
        two = self.source("two.pdf", multi_pdf(ID_CARD.splitlines()), documents=[{"kind": "aadhaar", "pages": [1]}],
                          who="Invented Worker")
        workbook = self.review([one, two], edits={(1, 0): ("PAN", None, None, None)})
        rc, out, err = self.apply(workbook, "--accept-high")
        self.assertEqual(rc, 1)
        self.assertIn("Source 1: Already filed with other choices.", err)
        self.assertIn("1 sources filed", out)
        self.assertEqual((folder / "Boss note.pdf").read_bytes(), b"by hand")
        self.assertEqual((folder / "Aadhaar.pdf").read_bytes(), filed)
        self.assertTrue((folder / "Aadhaar 2.pdf").is_file())
        self.assertFalse((self.out / "BFID-01-98765 Invented Worker" / "2 ID" / "PAN.pdf").exists())

    def test_left_workers_get_their_mark(self):
        info = self.source("a.pdf", multi_pdf(ID_CARD.splitlines()), worker="r-1200001",
                           documents=[{"kind": "aadhaar", "pages": [1]}])
        left = self.root / "left.json"
        left.write_text(json.dumps(["r-1200001"]))
        rc, _, err = self.apply(self.review([info]), "--accept-high", "--left", str(left))
        self.assertEqual((rc, err), (0, ""))
        self.assertTrue((self.out / "BFID-01-90001 Invented Worker (Left)" / "2 ID" / "Aadhaar.pdf").is_file())
        index = json.loads((self.out / "documents.json").read_text(encoding="utf-8"))
        self.assertTrue(index["workers"]["r-1200001"]["left"])

    def test_outputs_stay_out_of_repositories_and_sources(self):
        info = self.source("a.pdf", multi_pdf(ID_CARD.splitlines()), documents=[{"kind": "aadhaar", "pages": [1]}])
        workbook = self.review([info])
        for out in (ROOT / "build-should-not-exist", self.src / "split", self.root / "rar" / "out"):
            rc, _, err = self.apply(workbook, "--accept-high", out=out)
            self.assertEqual(rc, 1)
            self.assertIn("outside repositories, archives and source folders", err)
            self.assertFalse(out.exists())
        import shutil
        import subprocess
        if not shutil.which("git"):
            self.skipTest("git is not installed")
        tree = self.root / "private"
        tree.mkdir()
        subprocess.run(["git", "init", "-q", str(tree)], check=True)
        (tree / ".gitignore").write_text("data/\n")
        rc, _, err = self.apply(workbook, "--accept-high", out=tree / "workers")
        self.assertEqual(rc, 1)
        self.assertIn("outside repositories", err)
        rc, _, err = self.apply(workbook, "--accept-high", out=tree / "data" / "workers")
        self.assertEqual((rc, err), (0, ""))

    def test_outputs_stay_out_of_athenas_own_folder(self):   # D181: an update replaces athena\ (KB-1, D180)
        from unittest.mock import patch
        info = self.source("a.pdf", multi_pdf(ID_CARD.splitlines()), documents=[{"kind": "aadhaar", "pages": [1]}])
        workbook = self.review([info])
        athena = self.root / "BlueForce" / "athena"
        (athena / "app").mkdir(parents=True)
        manifest = athena / "MANIFEST.json"
        manifest.write_text(json.dumps({"component": "ATHENA"}), encoding="utf-8")
        with patch.object(self.doc_files, "REPO", athena / "app"):   # as if this code ran from athena\app
            for out in (athena / "workers", athena, athena / "app" / "workers", athena / "python" / "workers"):
                rc, _, err = self.apply(workbook, "--accept-high", out=out)
                self.assertEqual(rc, 1, out)
                self.assertIn("outside ATHENA's own folder, which an update replaces", err)
                self.assertNotIn(str(self.root), err)   # the filer's messages name no folder
            self.assertFalse((athena / "workers").exists() or (athena / "app" / "workers").exists()
                             or (athena / "python").exists())
            rc, _, err = self.apply(workbook, "--accept-high", out=self.out)   # beside athena\: allowed
            self.assertEqual((rc, err), (0, ""))
            self.assertTrue((self.out / "documents.json").is_file())
            manifest.unlink()   # without its manifest the folder is not ATHENA's runtime: allowed
            rc, _, err = self.apply(workbook, "--accept-high", out=athena / "workers")
            self.assertEqual((rc, err), (0, ""))
            self.assertTrue((athena / "workers" / "documents.json").is_file())

    def test_a_run_stopped_midway_is_finished_by_the_next(self):
        info = self.source("a.pdf", multi_pdf(ID_CARD.splitlines(), ["Bank passbook IFSC"]),
                           documents=[{"kind": "aadhaar", "pages": [1]}, {"kind": "bank", "pages": [2]}])
        workbook = self.review([info])
        from unittest.mock import patch
        real, calls = self.doc_files.publish, []

        def flaky(temp, final):
            calls.append(final)
            if len(calls) == 2:
                raise OSError("invented power cut")
            real(temp, final)

        with patch.object(self.doc_files, "publish", flaky):
            self.assertEqual(self.apply(workbook, "--accept-high")[0], 1)
        log = json.loads((self.out / "documents-log.json").read_text(encoding="utf-8"))
        self.assertIn("pending", log)
        rc, out, err = self.apply(workbook, "--accept-high")
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("1 already filed", out)
        folder = "BFID-01-98765 Invented Worker"
        self.assertEqual(self.tree(), [f"{folder}/2 ID/Aadhaar.pdf", f"{folder}/4 Bank/Bank passbook.pdf",
                                       "documents-log.json", "documents.json"])
        self.assertNotIn("pending", json.loads((self.out / "documents-log.json").read_text(encoding="utf-8")))

    def test_the_workbook_and_its_sources_file_must_match(self):
        info = self.source("a.pdf", multi_pdf(ID_CARD.splitlines()), documents=[{"kind": "aadhaar", "pages": [1]}])
        workbook = self.review([info])
        sidecar = workbook.with_suffix(".sources.json")
        data = json.loads(sidecar.read_text(encoding="utf-8"))
        sidecar.write_text(json.dumps(dict(data, review="another")), encoding="utf-8")
        rc, _, err = self.apply(workbook, "--accept-high")
        self.assertEqual(rc, 1)
        self.assertIn("do not match", err)
        sidecar.unlink()
        rc, _, err = self.apply(workbook, "--accept-high")
        self.assertIn("matching sources file", err)
        Path(info["path"]).write_bytes(multi_pdf(["changed"]))
        sidecar.write_text(json.dumps(data), encoding="utf-8")
        rc, _, err = self.apply(workbook, "--accept-high")
        self.assertEqual(rc, 1)
        self.assertIn("changed after review", err)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
