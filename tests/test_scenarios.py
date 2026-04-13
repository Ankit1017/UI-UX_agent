from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from deterministic_uiux.planner import create_plan


class ScenarioTests(unittest.TestCase):
    def test_landing_page_from_brief_only(self) -> None:
        plan = create_plan(
            {
                "brief": "Design a professional landing page for a B2B SaaS analytics platform with clear CTAs and trust signals",
            }
        )
        self.assertEqual(plan["target_page"]["page_type"], "landing-page")
        self.assertEqual(plan["target_page"]["source_mode"], "new-design")

    def test_dashboard_from_brief_plus_screenshot(self) -> None:
        plan = create_plan(
            {
                "brief": "Create an analytics dashboard for finance operators with dense KPIs, trends, and alerts",
                "screenshot_paths": ["fixtures/dashboard-reference.png"],
            }
        )
        self.assertEqual(plan["target_page"]["page_type"], "dashboard")
        self.assertEqual(plan["target_page"]["source_mode"], "redesign")
        self.assertEqual(plan["layout_blueprint"]["sections"][0]["id"], "topbar")

    def test_redesign_existing_pricing_page_from_url_plus_notes(self) -> None:
        plan = create_plan(
            {
                "brief": "Redesign the pricing page for our developer API platform with clearer plan comparisons and FAQs",
                "url": "https://example.com/pricing",
                "reference_notes": ["Current plan cards feel crowded on mobile"],
            }
        )
        self.assertEqual(plan["target_page"]["page_type"], "pricing-page")
        self.assertEqual(plan["target_page"]["source_mode"], "redesign")
        self.assertEqual(plan["layout_blueprint"]["sections"][1]["id"], "plan-grid")


if __name__ == "__main__":
    unittest.main()
