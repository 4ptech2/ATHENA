"""docs/athena-component.md (D178): ATHENA inside BlueForce. The calls the contract marks as built are the calls the
service serves, no more and no fewer, and each is answered by a method the service's reader has."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reader"))

import cv_service  # noqa: E402

CONTRACT = ROOT / "docs" / "athena-component.md"
ROW = re.compile(r"^\| `(GET|POST) (/[a-z/-]*)` \| [^|]+ \| ([^|]+) \|")


def contract_calls():
    """{"GET /health": "built", "POST /macro": "planned, KB-3", ...} from the contract's table of calls."""
    calls = {}
    for line in CONTRACT.read_text(encoding="utf-8").splitlines():
        m = ROW.match(line)
        if m:
            calls[f"{m[1]} {m[2]}"] = m[3].strip()
    return calls


class Contract(unittest.TestCase):
    def test_the_built_calls_are_exactly_the_served_calls(self):
        calls = contract_calls()
        built = {call for call, state in calls.items() if state == "built"}
        served = {f"GET {path}" for path in cv_service.GET_ROUTES} | {f"POST {path}" for path in cv_service.POST_ROUTES}
        self.assertEqual(built, served)

    def test_every_other_call_names_the_step_that_builds_it(self):
        for call, state in contract_calls().items():
            if state != "built":
                with self.subTest(call):
                    self.assertRegex(state, r"^planned, KB-[0-7]$")

    def test_every_served_call_has_its_answer(self):
        for name in {**cv_service.GET_ROUTES, **cv_service.POST_ROUTES}.values():
            with self.subTest(name):
                self.assertTrue(callable(getattr(cv_service.Reader, name, None)))

    def test_the_contract_names_the_api_the_service_speaks(self):
        self.assertIn(f"API version {cv_service.API}", CONTRACT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
