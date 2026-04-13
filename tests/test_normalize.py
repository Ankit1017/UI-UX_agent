from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from deterministic_uiux.normalize import detect_page_type, normalize_inputs


class NormalizeTests(unittest.TestCase):
    def test_detects_dashboard_page_type(self) -> None:
        self.assertEqual(
            detect_page_type("Create an analytics dashboard with dense KPIs and alerts"),
            "dashboard",
        )

    def test_marks_redesign_when_url_or_screenshot_exists(self) -> None:
        normalized = normalize_inputs(
            {
                "brief": "Redesign our pricing page for a developer API product.",
                "url": "https://example.com/pricing",
                "screenshot_paths": ["fixtures/pricing-mobile.png"],
            }
        )
        self.assertEqual(normalized["page_type"], "pricing-page")
        self.assertEqual(normalized["source_mode"], "redesign")
        self.assertTrue(normalized["input_hash"])


if __name__ == "__main__":
    unittest.main()
