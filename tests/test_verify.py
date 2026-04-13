from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from deterministic_uiux.verify import verify_plan


class VerifyTests(unittest.TestCase):
    def setUp(self) -> None:
        fixtures = Path(__file__).resolve().parents[1] / "fixtures"
        self.plan = json.loads((fixtures / "plans" / "landing-plan.golden.json").read_text(encoding="utf-8"))
        self.execution_pass = json.loads((fixtures / "verify" / "execution-manifest.pass.json").read_text(encoding="utf-8"))
        self.browser_pass = json.loads((fixtures / "verify" / "browser-evidence.pass.json").read_text(encoding="utf-8"))
        self.execution_fail = json.loads((fixtures / "verify" / "execution-manifest.fail.json").read_text(encoding="utf-8"))
        self.browser_fail = json.loads((fixtures / "verify" / "browser-evidence.fail.json").read_text(encoding="utf-8"))

    def test_pass_fixture_scores_as_pass(self) -> None:
        report = verify_plan(self.plan, self.execution_pass, self.browser_pass)
        self.assertEqual(report["status"], "pass")
        self.assertGreaterEqual(report["total_score"], 85)
        self.assertEqual(report["critical_failures"], [])

    def test_fail_fixture_scores_as_fail(self) -> None:
        report = verify_plan(self.plan, self.execution_fail, self.browser_fail)
        self.assertEqual(report["status"], "fail")
        self.assertIn("color_contrast", report["critical_failures"])


if __name__ == "__main__":
    unittest.main()
