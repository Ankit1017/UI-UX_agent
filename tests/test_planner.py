from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from deterministic_uiux.normalize import normalize_inputs
from deterministic_uiux.planner import _boosted_style_candidates, create_plan


class PlannerTests(unittest.TestCase):
    def test_dashboard_style_ranking_prefers_dark_mode(self) -> None:
        normalized = normalize_inputs(
            {
                "brief": "Create an analytics dashboard for finance operators with dense KPIs, trends, and alerts",
            }
        )
        _, candidates = _boosted_style_candidates(normalized)
        self.assertEqual(candidates[0]["Style Category"], "Dark Mode (OLED)")

    def test_plan_contains_required_sections(self) -> None:
        plan = create_plan(
            {
                "brief": "Design a professional landing page for a B2B SaaS analytics platform with clear CTAs and trust signals",
            }
        )
        self.assertIn("design_system_recommendation", plan)
        self.assertIn("layout_blueprint", plan)
        self.assertIn("component_inventory", plan)
        self.assertIn("verification_plan", plan)


if __name__ == "__main__":
    unittest.main()
