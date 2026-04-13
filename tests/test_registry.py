from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from deterministic_uiux.datasets import get_search_registry, reset_search_registry, search_dataset
from deterministic_uiux.planner import create_plan


class RegistryTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_search_registry()

    def test_reuses_index_and_query_cache_for_repeated_searches(self) -> None:
        search_dataset("b2b saas analytics", "product", max_results=3, include_scores=True)
        first_stats = get_search_registry().stats()
        search_dataset("b2b saas analytics", "product", max_results=1, include_scores=False)
        second_stats = get_search_registry().stats()

        self.assertEqual(first_stats["row_loads"], 1)
        self.assertEqual(first_stats["index_builds"], 1)
        self.assertEqual(first_stats["query_misses"], 1)
        self.assertEqual(second_stats["row_loads"], 1)
        self.assertEqual(second_stats["index_builds"], 1)
        self.assertEqual(second_stats["query_hits"], 1)

    def test_second_plan_run_reuses_built_indexes(self) -> None:
        create_plan(
            {
                "brief": "Design a professional landing page for a B2B SaaS analytics platform with clear CTAs and trust signals",
            }
        )
        first_stats = get_search_registry().stats()
        create_plan(
            {
                "brief": "Design a professional landing page for a B2B SaaS analytics platform with clear CTAs and trust signals",
            }
        )
        second_stats = get_search_registry().stats()

        self.assertEqual(first_stats["index_builds"], second_stats["index_builds"])
        self.assertGreater(second_stats["query_hits"], first_stats["query_hits"])


if __name__ == "__main__":
    unittest.main()
