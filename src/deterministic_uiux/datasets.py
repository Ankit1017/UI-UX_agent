"""Dataset access and cached search helpers."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from .bm25 import BM25
from .constants import DATASET_ROOT

SEARCH_CONFIG = {
    "style": {
        "file": "styles.csv",
        "search_cols": ["Style Category", "Keywords", "Best For", "Type", "AI Prompt Keywords"],
        "output_cols": [
            "Style Category",
            "Type",
            "Keywords",
            "Primary Colors",
            "Effects & Animation",
            "Best For",
            "Performance",
            "Accessibility",
            "Complexity",
            "Implementation Checklist",
            "Design System Variables",
        ],
    },
    "color": {
        "file": "colors.csv",
        "search_cols": ["Product Type", "Notes"],
        "output_cols": [
            "Product Type",
            "Primary (Hex)",
            "Secondary (Hex)",
            "CTA (Hex)",
            "Background (Hex)",
            "Text (Hex)",
            "Notes",
        ],
    },
    "landing": {
        "file": "landing.csv",
        "search_cols": ["Pattern Name", "Keywords", "Conversion Optimization", "Section Order"],
        "output_cols": [
            "Pattern Name",
            "Keywords",
            "Section Order",
            "Primary CTA Placement",
            "Color Strategy",
            "Recommended Effects",
            "Conversion Optimization",
        ],
    },
    "product": {
        "file": "products.csv",
        "search_cols": ["Product Type", "Keywords", "Primary Style Recommendation", "Key Considerations"],
        "output_cols": [
            "Product Type",
            "Keywords",
            "Primary Style Recommendation",
            "Secondary Styles",
            "Landing Page Pattern",
            "Dashboard Style (if applicable)",
            "Color Palette Focus",
            "Key Considerations",
        ],
    },
    "typography": {
        "file": "typography.csv",
        "search_cols": ["Font Pairing Name", "Category", "Mood/Style Keywords", "Best For", "Heading Font", "Body Font"],
        "output_cols": [
            "Font Pairing Name",
            "Category",
            "Heading Font",
            "Body Font",
            "Mood/Style Keywords",
            "Best For",
            "Google Fonts URL",
            "CSS Import",
            "Notes",
        ],
    },
    "ux": {
        "file": "ux-guidelines.csv",
        "search_cols": ["Category", "Issue", "Description", "Platform"],
        "output_cols": [
            "Category",
            "Issue",
            "Platform",
            "Description",
            "Do",
            "Don't",
            "Severity",
        ],
    },
    "web": {
        "file": "web-interface.csv",
        "search_cols": ["Category", "Issue", "Keywords", "Description"],
        "output_cols": [
            "Category",
            "Issue",
            "Platform",
            "Description",
            "Do",
            "Don't",
            "Severity",
        ],
    },
}

STACK_CONFIG = {
    "react": "stacks/react.csv",
    "html-tailwind": "stacks/html-tailwind.csv",
    "shadcn": "stacks/shadcn.csv",
}

STACK_COLS = {
    "search_cols": ["Category", "Guideline", "Description", "Do", "Don't"],
    "output_cols": ["Category", "Guideline", "Description", "Do", "Don't", "Severity", "Docs URL"],
}


@dataclass(slots=True)
class SearchIndex:
    rows: list[dict[str, str]]
    output_cols: list[str]
    bm25: BM25


class SearchRegistry:
    """Load rows and build indexes once per process."""

    def __init__(self) -> None:
        self._row_cache: dict[Path, list[dict[str, str]]] = {}
        self._domain_indexes: dict[str, SearchIndex] = {}
        self._stack_indexes: dict[str, SearchIndex] = {}
        self._query_cache: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
        self._stats = {
            "row_loads": 0,
            "index_builds": 0,
            "query_hits": 0,
            "query_misses": 0,
        }

    def _load_csv(self, path: Path) -> list[dict[str, str]]:
        cached = self._row_cache.get(path)
        if cached is not None:
            return cached
        with path.open("r", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self._row_cache[path] = rows
        self._stats["row_loads"] += 1
        return rows

    def _build_index(self, path: Path, search_cols: list[str], output_cols: list[str]) -> SearchIndex:
        rows = self._load_csv(path)
        documents = [" ".join(str(row.get(column, "")) for column in search_cols) for row in rows]
        bm25 = BM25()
        bm25.fit(documents)
        self._stats["index_builds"] += 1
        return SearchIndex(rows=rows, output_cols=output_cols, bm25=bm25)

    def _domain_index(self, domain: str) -> SearchIndex:
        cached = self._domain_indexes.get(domain)
        if cached is not None:
            return cached
        config = SEARCH_CONFIG[domain]
        index = self._build_index(
            DATASET_ROOT / config["file"],
            config["search_cols"],
            config["output_cols"],
        )
        self._domain_indexes[domain] = index
        return index

    def _stack_index(self, stack: str) -> SearchIndex:
        cached = self._stack_indexes.get(stack)
        if cached is not None:
            return cached
        index = self._build_index(
            DATASET_ROOT / STACK_CONFIG[stack],
            STACK_COLS["search_cols"],
            STACK_COLS["output_cols"],
        )
        self._stack_indexes[stack] = index
        return index

    def search_dataset(
        self,
        query: str,
        domain: str,
        *,
        max_results: int = 3,
        include_scores: bool = False,
    ) -> list[dict[str, Any]]:
        cache_key = ("domain", domain, query)
        results = self._query_cache.get(cache_key)
        if results is None:
            index = self._domain_index(domain)
            ranked = index.bm25.score(query)
            results = []
            for item_index, score in ranked:
                if score <= 0:
                    continue
                row = index.rows[item_index]
                result = {column: row.get(column, "") for column in index.output_cols if column in row}
                result["_score"] = round(score, 6)
                results.append(result)
            self._query_cache[cache_key] = results
            self._stats["query_misses"] += 1
        else:
            self._stats["query_hits"] += 1

        sliced = results[:max_results]
        if include_scores:
            return [dict(item) for item in sliced]
        return [{key: value for key, value in item.items() if key != "_score"} for item in sliced]

    def search_stack(self, query: str, stack: str, *, max_results: int = 3) -> list[dict[str, str]]:
        cache_key = ("stack", stack, query)
        results = self._query_cache.get(cache_key)
        if results is None:
            index = self._stack_index(stack)
            ranked = index.bm25.score(query)
            results = []
            for item_index, score in ranked:
                if score <= 0:
                    continue
                row = index.rows[item_index]
                result = {column: row.get(column, "") for column in index.output_cols if column in row}
                results.append(result)
            self._query_cache[cache_key] = results
            self._stats["query_misses"] += 1
        else:
            self._stats["query_hits"] += 1

        return [dict(item) for item in results[:max_results]]

    def stats(self) -> dict[str, int]:
        return dict(self._stats)

    def reset(self) -> None:
        self._row_cache.clear()
        self._domain_indexes.clear()
        self._stack_indexes.clear()
        self._query_cache.clear()
        for key in self._stats:
            self._stats[key] = 0


@lru_cache(maxsize=1)
def get_search_registry() -> SearchRegistry:
    return SearchRegistry()


def reset_search_registry() -> None:
    registry = get_search_registry()
    registry.reset()
    load_reasoning_rules.cache_clear()


@lru_cache(maxsize=1)
def load_reasoning_rules() -> list[dict[str, str]]:
    registry = get_search_registry()
    return registry._load_csv(DATASET_ROOT / "ui-reasoning.csv")


def search_dataset(
    query: str,
    domain: str,
    *,
    max_results: int = 3,
    include_scores: bool = False,
) -> list[dict[str, Any]]:
    return get_search_registry().search_dataset(
        query,
        domain,
        max_results=max_results,
        include_scores=include_scores,
    )


def search_stack(query: str, stack: str, *, max_results: int = 3) -> list[dict[str, str]]:
    return get_search_registry().search_stack(query, stack, max_results=max_results)
