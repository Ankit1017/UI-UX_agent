"""Rule-pack loading helpers."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from .constants import RULES_ROOT


@lru_cache(maxsize=None)
def load_rule_pack(name: str) -> dict[str, Any]:
    path = RULES_ROOT / f"{name}.json"
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)
