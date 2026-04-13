#!/usr/bin/env python3
"""Skill-local wrapper that calls the repo planner without installation."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> int:
    repo_override = os.environ.get("DETERMINISTIC_UIUX_REPO")
    repo_root = Path(repo_override) if repo_override else Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(repo_root / "src"))
    from deterministic_uiux.cli import main as cli_main

    return cli_main()


if __name__ == "__main__":
    raise SystemExit(main())
