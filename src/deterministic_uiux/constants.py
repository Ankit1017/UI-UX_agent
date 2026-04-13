"""Package constants."""

from pathlib import Path

PACKAGE_VERSION = "0.1.0"
SCHEMA_VERSION = "1.0.0"
DATASET_VERSION = "uiux-pro-max-2026-04-13"
RULES_VERSION = "v1"
RUBRIC_VERSION = "v1"
DEFAULT_STACK = "react-tailwind"
DEFAULT_OUTPUT_DIRNAME = "runs"

PACKAGE_ROOT = Path(__file__).resolve().parent
DATA_ROOT = PACKAGE_ROOT / "data"
RULES_ROOT = DATA_ROOT / "rules" / RULES_VERSION
DATASET_ROOT = DATA_ROOT / "datasets" / DATASET_VERSION

VIEWPORTS = {
    "mobile-375": {"width": 375, "height": 812, "label": "Mobile 375"},
    "tablet-768": {"width": 768, "height": 1024, "label": "Tablet 768"},
    "desktop-1440": {"width": 1440, "height": 1024, "label": "Desktop 1440"},
}

STOP_WORDS = {
    "a",
    "an",
    "and",
    "app",
    "build",
    "create",
    "design",
    "for",
    "from",
    "in",
    "into",
    "it",
    "make",
    "of",
    "on",
    "page",
    "screen",
    "site",
    "that",
    "the",
    "this",
    "to",
    "ui",
    "ux",
    "web",
    "with",
}
