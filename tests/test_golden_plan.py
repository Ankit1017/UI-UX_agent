from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from deterministic_uiux.artifacts import stable_json_dumps
from deterministic_uiux.planner import create_plan


class GoldenPlanTests(unittest.TestCase):
    def test_landing_plan_matches_golden_fixture(self) -> None:
        plan = create_plan(
            {
                "brief": "Design a professional landing page for a B2B SaaS analytics platform with clear CTAs and trust signals",
            }
        )
        golden_path = Path(__file__).resolve().parents[1] / "fixtures" / "plans" / "landing-plan.golden.json"
        self.assertEqual(stable_json_dumps(plan), golden_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
