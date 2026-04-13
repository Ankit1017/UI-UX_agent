"""Stable artifact serialization."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _serialize(payload: Any) -> Any:
    if hasattr(payload, "to_dict"):
        return payload.to_dict()
    return payload


def stable_json_dumps(payload: Any) -> str:
    return json.dumps(_serialize(payload), ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_json(path: Path, payload: Any) -> None:
    write_text(path, stable_json_dumps(payload))
