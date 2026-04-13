"""Input normalization."""

from __future__ import annotations

import hashlib
import re
from typing import Any

from .constants import DEFAULT_STACK, STOP_WORDS
from .models import NormalizedBrief, ReferenceContext, UrlContext
from .rules import load_rule_pack


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return re.sub(r"-{2,}", "-", slug) or "ui-plan"


def keyword_tokens(text: str) -> list[str]:
    cleaned = re.sub(r"[^\w\s]", " ", text.lower())
    tokens = [token for token in cleaned.split() if len(token) > 2 and token not in STOP_WORDS]
    deduped: list[str] = []
    seen: set[str] = set()
    for token in tokens:
        if token not in seen:
            deduped.append(token)
            seen.add(token)
    return deduped


def detect_page_type(text: str, explicit_page_type: str | None = None) -> str:
    if explicit_page_type:
        return explicit_page_type

    page_blueprints = load_rule_pack("layout_blueprints")["page_types"]
    lowered = text.lower()
    best_page_type = "landing-page"
    best_score = -1

    for page_type, config in page_blueprints.items():
        score = 0
        for keyword, weight in config["keywords"].items():
            if keyword in lowered:
                score += weight
        if score > best_score:
            best_page_type = page_type
            best_score = score

    return best_page_type


def detect_tones(text: str) -> list[str]:
    tones = load_rule_pack("style_selection")["tone_keywords"]
    lowered = text.lower()
    matches: list[str] = []
    for tone, keywords in tones.items():
        if any(keyword in lowered for keyword in keywords):
            matches.append(tone)
    return matches or ["professional", "clear"]


def normalize_inputs(payload: dict[str, Any]) -> NormalizedBrief:
    brief = payload.get("brief", "").strip()
    if not brief:
        raise ValueError("A non-empty brief is required.")

    url = (payload.get("url") or "").strip()
    url_title = (payload.get("url_title") or "").strip()
    url_summary = (payload.get("url_summary") or "").strip()
    reference_notes = [note.strip() for note in payload.get("reference_notes", []) if note.strip()]
    screenshot_paths = [path.strip() for path in payload.get("screenshot_paths", []) if path.strip()]
    context_blocks = [brief, url_title, url_summary, *reference_notes]
    canonical_query = " ".join(block for block in context_blocks if block)
    page_type = detect_page_type(canonical_query, payload.get("page_type"))
    tones = detect_tones(canonical_query)
    keywords = keyword_tokens(canonical_query)
    source_mode = "redesign" if url or screenshot_paths else "new-design"
    product_name = (payload.get("product_name") or "").strip() or brief.split(".")[0][:60].strip()

    target_stack = payload.get("target_stack") or DEFAULT_STACK
    input_string = "\n".join(
        [
            brief,
            product_name,
            canonical_query,
            page_type,
            source_mode,
            target_stack,
            ",".join(keywords),
            ",".join(tones),
            url,
            url_title,
            url_summary,
            "|".join(reference_notes),
            "|".join(screenshot_paths),
        ]
    )
    input_hash = hashlib.sha256(input_string.encode("utf-8")).hexdigest()
    run_id = f"{page_type}-{input_hash[:12]}"
    slug = _slugify(product_name or page_type)
    return NormalizedBrief(
        brief=brief,
        product_name=product_name,
        canonical_query=canonical_query,
        page_type=page_type,
        source_mode=source_mode,
        target_stack=target_stack,
        keywords=keywords,
        tones=tones,
        url_context=UrlContext(url=url, title=url_title, summary=url_summary),
        references=ReferenceContext(notes=reference_notes, screenshots=screenshot_paths),
        input_hash=input_hash,
        run_id=run_id,
        slug=slug,
    )
