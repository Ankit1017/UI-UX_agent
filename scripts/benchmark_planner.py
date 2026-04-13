#!/usr/bin/env python3
"""Simple local benchmark for repeated planner runs."""

from __future__ import annotations

import statistics
import sys
import time
from pathlib import Path


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(repo_root / "src"))

    from deterministic_uiux.datasets import get_search_registry, reset_search_registry
    from deterministic_uiux.planner import create_plan

    payload = {
        "brief": "Design a professional landing page for a B2B SaaS analytics platform with clear CTAs and trust signals",
    }

    reset_search_registry()
    samples: list[float] = []
    for _ in range(10):
        start = time.perf_counter()
        create_plan(payload)
        samples.append(time.perf_counter() - start)

    registry = get_search_registry()
    stats = registry.stats()

    print(f"runs={len(samples)}")
    print(f"min_ms={min(samples) * 1000:.2f}")
    print(f"avg_ms={statistics.mean(samples) * 1000:.2f}")
    print(f"max_ms={max(samples) * 1000:.2f}")
    print(f"row_loads={stats['row_loads']}")
    print(f"index_builds={stats['index_builds']}")
    print(f"query_hits={stats['query_hits']}")
    print(f"query_misses={stats['query_misses']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
