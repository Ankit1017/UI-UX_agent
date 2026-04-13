"""Deterministic planning engine."""

from __future__ import annotations

from typing import Any

from .constants import DATASET_VERSION, PACKAGE_VERSION, RUBRIC_VERSION, RULES_VERSION, SCHEMA_VERSION, VIEWPORTS
from .datasets import load_reasoning_rules, search_dataset, search_stack
from .models import (
    AccessibilityTargets,
    ComponentSpec,
    DecisionTrace,
    DesignSystemRecommendation,
    ExecutionContract,
    LayoutBlueprint,
    MotionRules,
    NormalizedBrief,
    PlanSpec,
    ResponsivenessTargets,
    SearchDecision,
    SectionSpec,
    SummarySpec,
    TargetPage,
    TokenRecommendations,
    VerificationChecklistItem,
    VerificationPlan,
    ViewportSpec,
)
from .normalize import normalize_inputs
from .rules import load_rule_pack


def _reasoning_rule_for(product_type: str) -> dict[str, str]:
    lowered = product_type.lower()
    for rule in load_reasoning_rules():
        category = rule.get("UI_Category", "").lower()
        if category == lowered or category in lowered or lowered in category:
            return rule
    return {}


def _first_result(results: list[dict[str, Any]], fallback: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    if results:
        return results[0], False
    return fallback, True


def _candidate_label(candidate: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = candidate.get(key)
        if value:
            return str(value)
    return "unknown"


def _search_decision(
    *,
    query: str,
    selected: dict[str, Any],
    candidates: list[dict[str, Any]],
    fallback_used: bool,
    label_keys: tuple[str, ...],
) -> SearchDecision:
    score = selected.get("_boosted_score", selected.get("_score"))
    selected_score = float(score) if score is not None else None
    return SearchDecision(
        query=query,
        selected_label=_candidate_label(selected, *label_keys),
        selected_score=selected_score,
        fallback_used=fallback_used,
        candidates=candidates,
    )


def _boosted_style_candidates(normalized: NormalizedBrief) -> tuple[str, list[dict[str, Any]]]:
    config = load_rule_pack("style_selection")
    page_preferences = config["page_type_boosts"].get(normalized.page_type, {})
    preferred = page_preferences.get("preferred_styles", [])
    avoided = page_preferences.get("avoid_styles", [])

    query = f"{normalized.canonical_query} {' '.join(normalized.tones)} {' '.join(preferred)}"
    candidates = search_dataset(query, "style", max_results=8, include_scores=True)
    scored: list[dict[str, Any]] = []

    for candidate in candidates:
        score = float(candidate.get("_score", 0))
        style_name = candidate.get("Style Category", "")
        if any(preference.lower() in style_name.lower() for preference in preferred):
            score += 4.0
        if any(avoid.lower() in style_name.lower() for avoid in avoided):
            score -= 3.0
        if "AAA" in candidate.get("Accessibility", ""):
            score += 1.0
        item = dict(candidate)
        item["_boosted_score"] = round(score, 6)
        scored.append(item)

    return query, sorted(scored, key=lambda item: item["_boosted_score"], reverse=True)


def _select_design_system(normalized: NormalizedBrief) -> tuple[DesignSystemRecommendation, DecisionTrace]:
    product_query = normalized.canonical_query
    product_candidates = search_dataset(product_query, "product", max_results=3, include_scores=True)
    product_match, product_fallback = _first_result(
        product_candidates,
        {
            "Product Type": "SaaS (General)",
            "Primary Style Recommendation": "Minimalism & Swiss Style",
            "Secondary Styles": "Glassmorphism",
            "Landing Page Pattern": "Hero + Features + CTA",
            "Dashboard Style (if applicable)": "Operational Dashboard",
            "Color Palette Focus": "Trust blue + accent contrast",
            "Key Considerations": "Balance modern feel with clarity. Focus on obvious actions.",
            "_score": 0,
        },
    )

    reasoning = _reasoning_rule_for(product_match.get("Product Type", "General"))

    style_query, style_candidates = _boosted_style_candidates(normalized)
    style_choice, style_fallback = _first_result(
        style_candidates,
        {
            "Style Category": "Minimalism & Swiss Style",
            "Type": "General",
            "Keywords": "clean, simple, high contrast, grid-based",
            "Primary Colors": "Monochromatic",
            "Effects & Animation": "Subtle hover, clear type hierarchy",
            "Best For": "Professional web products",
            "Performance": "Excellent",
            "Accessibility": "WCAG AAA",
            "Complexity": "Low",
            "Implementation Checklist": "Use clear spacing and visible hierarchy",
            "Design System Variables": "--space-unit: 0.5rem",
            "_score": 0,
            "_boosted_score": 0,
        },
    )

    color_query = f"{product_match.get('Product Type', '')} {normalized.canonical_query}"
    color_candidates = search_dataset(color_query, "color", max_results=3, include_scores=True)
    color_choice, color_fallback = _first_result(
        color_candidates,
        {
            "Product Type": "Default",
            "Primary (Hex)": "#2563EB",
            "Secondary (Hex)": "#3B82F6",
            "CTA (Hex)": "#F97316",
            "Background (Hex)": "#F8FAFC",
            "Text (Hex)": "#1E293B",
            "Notes": "Default neutral SaaS palette",
            "_score": 0,
        },
    )

    typography_query = f"{normalized.canonical_query} {product_match.get('Product Type', '')} {' '.join(normalized.tones)}"
    typography_candidates = search_dataset(typography_query, "typography", max_results=3, include_scores=True)
    typography_choice, typography_fallback = _first_result(
        typography_candidates,
        {
            "Font Pairing Name": "System Sans",
            "Category": "Sans + Sans",
            "Heading Font": "Plus Jakarta Sans",
            "Body Font": "Plus Jakarta Sans",
            "Mood/Style Keywords": "modern, clean, professional",
            "Best For": "Web interfaces",
            "Google Fonts URL": "",
            "CSS Import": "",
            "Notes": "Fallback sans pairing",
            "_score": 0,
        },
    )

    recommendation = DesignSystemRecommendation(
        product_match=product_match,
        reasoning_rule={
            "recommended_pattern": reasoning.get("Recommended_Pattern", ""),
            "style_priority": reasoning.get("Style_Priority", ""),
            "color_mood": reasoning.get("Color_Mood", ""),
            "typography_mood": reasoning.get("Typography_Mood", ""),
            "key_effects": reasoning.get("Key_Effects", ""),
            "anti_patterns": reasoning.get("Anti_Patterns", ""),
            "severity": reasoning.get("Severity", "MEDIUM"),
        },
        style=style_choice,
        colors=color_choice,
        typography=typography_choice,
    )
    trace = DecisionTrace(
        product=_search_decision(
            query=product_query,
            selected=product_match,
            candidates=product_candidates,
            fallback_used=product_fallback,
            label_keys=("Product Type",),
        ),
        style=_search_decision(
            query=style_query,
            selected=style_choice,
            candidates=style_candidates,
            fallback_used=style_fallback,
            label_keys=("Style Category",),
        ),
        color=_search_decision(
            query=color_query,
            selected=color_choice,
            candidates=color_candidates,
            fallback_used=color_fallback,
            label_keys=("Product Type",),
        ),
        typography=_search_decision(
            query=typography_query,
            selected=typography_choice,
            candidates=typography_candidates,
            fallback_used=typography_fallback,
            label_keys=("Font Pairing Name", "Heading Font"),
        ),
    )
    return recommendation, trace


def _build_layout(page_type: str) -> LayoutBlueprint:
    blueprint = load_rule_pack("layout_blueprints")["page_types"][page_type]
    return LayoutBlueprint(
        page_type=page_type,
        label=blueprint["label"],
        narrative=blueprint["narrative"],
        sections=[SectionSpec(**section) for section in blueprint["sections"]],
        success_signals=list(blueprint["success_signals"]),
    )


def _build_component_inventory(page_type: str) -> list[ComponentSpec]:
    components = load_rule_pack("component_patterns")["page_types"][page_type]["components"]
    return sorted((ComponentSpec.from_dict(item) for item in components), key=lambda item: (item.priority, item.id))


def _style_family(style_name: str) -> str:
    lowered = style_name.lower()
    if "glass" in lowered:
        return "glassmorphism"
    if "dark mode" in lowered:
        return "dark-mode"
    if "accessible" in lowered:
        return "accessible"
    if "brutal" in lowered:
        return "brutalism"
    if "vibrant" in lowered:
        return "vibrant"
    return "minimal"


def _build_tokens(design_system: DesignSystemRecommendation) -> TokenRecommendations:
    family = _style_family(design_system.style["Style Category"])
    token_rules = load_rule_pack("token_rules")["style_families"][family]
    colors = design_system.colors
    typography = design_system.typography

    return TokenRecommendations(
        css_variables={
            "--color-primary": colors.get("Primary (Hex)", "#2563EB"),
            "--color-secondary": colors.get("Secondary (Hex)", "#3B82F6"),
            "--color-accent": colors.get("CTA (Hex)", "#F97316"),
            "--color-surface": colors.get("Background (Hex)", "#FFFFFF"),
            "--color-text": colors.get("Text (Hex)", "#0F172A"),
            "--font-heading": typography.get("Heading Font", "Inter"),
            "--font-body": typography.get("Body Font", "Inter"),
            "--radius-base": token_rules["radius"],
            "--shadow-base": token_rules["shadow"],
            "--space-unit": token_rules["space_unit"],
        },
        spacing_scale=list(token_rules["spacing_scale"]),
        density=token_rules["density"],
        notes=token_rules["notes"],
    )


def _build_motion(design_system: DesignSystemRecommendation, page_type: str) -> MotionRules:
    family = _style_family(design_system.style["Style Category"])
    motion_rules = load_rule_pack("token_rules")["motion_profiles"][family]
    page_adjustments = load_rule_pack("style_selection")["page_type_boosts"][page_type]["motion_bias"]
    primitives = motion_rules["primitives"] + page_adjustments
    deduped: list[str] = []
    for primitive in primitives:
        if primitive not in deduped:
            deduped.append(primitive)

    return MotionRules(
        style_family=family,
        primitives=deduped,
        duration_ms=motion_rules["duration_ms"],
        easing=motion_rules["easing"],
        reduced_motion_policy="Replace transforms with opacity changes and disable scroll-linked motion.",
    )


def _build_accessibility_targets(page_type: str) -> AccessibilityTargets:
    rubric = load_rule_pack("verification_rubric")
    return AccessibilityTargets(
        critical_checks=list(rubric["critical_checks"]),
        targets=[
            "Minimum 4.5:1 text contrast for normal text",
            "Visible keyboard focus on all interactive elements",
            "44x44px minimum touch targets for primary actions",
            "Labels or equivalent accessible names for inputs and controls",
            "Motion respects prefers-reduced-motion",
        ],
        page_specific_browser_checks=list(rubric["page_type_browser_checks"].get(page_type, [])),
    )


def _build_responsiveness_targets() -> ResponsivenessTargets:
    return ResponsivenessTargets(
        viewports=[
            ViewportSpec(id=viewport_id, **viewport)
            for viewport_id, viewport in VIEWPORTS.items()
        ],
        requirements=[
            "No horizontal scroll at required viewports",
            "Primary action remains visible above the fold for marketing surfaces",
            "Navigation remains operable on touch and keyboard",
            "Content density stays readable without overlap",
        ],
    )


def _build_verification_plan(page_type: str, layout: LayoutBlueprint, components: list[ComponentSpec]) -> VerificationPlan:
    rubric = load_rule_pack("verification_rubric")
    browser_checks = rubric["browser_checks"]["default"] + rubric["page_type_browser_checks"].get(page_type, [])
    checklist = [
        VerificationChecklistItem(
            id=f"section-{section.id}",
            label=f"Implement section: {section.title}",
            type="coverage",
        )
        for section in layout.sections
    ]
    checklist.extend(
        VerificationChecklistItem(
            id=f"component-{component.id}",
            label=f"Ship component: {component.label}",
            type="coverage",
        )
        for component in components
    )
    checklist.extend(
        VerificationChecklistItem(
            id=check,
            label=check.replace("_", " ").title(),
            type="browser",
        )
        for check in browser_checks
    )

    return VerificationPlan(
        rubric_version=RUBRIC_VERSION,
        thresholds=dict(rubric["thresholds"]),
        weights=dict(rubric["weights"]),
        critical_checks=list(rubric["critical_checks"]),
        browser_checks=list(browser_checks),
        checklist=checklist,
        required_viewports=[ViewportSpec.from_dict(item) for item in rubric["viewports"]],
    )


def _build_stack_guidance(normalized: NormalizedBrief) -> list[dict[str, str]]:
    if normalized.target_stack == "react-tailwind":
        react = search_stack(normalized.canonical_query, "react", max_results=2)
        tailwind = search_stack(normalized.canonical_query, "html-tailwind", max_results=2)
        return react + tailwind
    return search_stack(normalized.canonical_query, "react", max_results=3)


def create_plan(payload: dict[str, Any]) -> PlanSpec:
    normalized = normalize_inputs(payload)
    design_system, decision_trace = _select_design_system(normalized)
    layout = _build_layout(normalized.page_type)
    components = _build_component_inventory(normalized.page_type)
    tokens = _build_tokens(design_system)
    motion = _build_motion(design_system, normalized.page_type)
    accessibility = _build_accessibility_targets(normalized.page_type)
    responsiveness = _build_responsiveness_targets()
    verification = _build_verification_plan(normalized.page_type, layout, components)
    stack_guidance = _build_stack_guidance(normalized)

    return PlanSpec(
        schema_version=SCHEMA_VERSION,
        package_version=PACKAGE_VERSION,
        dataset_version=DATASET_VERSION,
        rules_version=RULES_VERSION,
        rubric_version=RUBRIC_VERSION,
        stage="plan",
        input_hash=normalized.input_hash,
        run_id=normalized.run_id,
        summary=SummarySpec(
            product_name=normalized.product_name,
            page_type=normalized.page_type,
            source_mode=normalized.source_mode,
            primary_style=design_system.style["Style Category"],
            primary_pattern=layout.label,
        ),
        normalized_brief=normalized,
        target_page=TargetPage(
            page_type=normalized.page_type,
            source_mode=normalized.source_mode,
            target_stack=normalized.target_stack,
            product_type=design_system.product_match.get("Product Type", "General"),
            product_considerations=design_system.product_match.get("Key Considerations", ""),
        ),
        design_system_recommendation=design_system,
        layout_blueprint=layout,
        component_inventory=components,
        token_recommendations=tokens,
        motion_rules=motion,
        accessibility_targets=accessibility,
        responsiveness_targets=responsiveness,
        execution_contract=ExecutionContract(
            artifacts=[
                "execute-pack.json",
                "execute-pack.md",
                "execution-manifest.template.json",
                "browser-evidence.template.json",
            ],
            stack_guidance=stack_guidance,
            implementation_order=[section.id for section in layout.sections],
        ),
        verification_plan=verification,
        decision_trace=decision_trace,
    )


def render_plan_markdown(plan: PlanSpec | dict[str, Any]) -> str:
    if isinstance(plan, dict):
        plan = PlanSpec.from_dict(plan)

    viewport_lines = [
        f"- `{viewport.id}`: {viewport.width}x{viewport.height}"
        for viewport in plan.responsiveness_targets.viewports
    ]
    component_lines = [
        f"- `{component.id}`: {component.label} ({component.priority})"
        for component in plan.component_inventory
    ]
    section_lines = [
        f"- `{section.id}`: {section.title} - {section.goal}"
        for section in plan.layout_blueprint.sections
    ]
    token_lines = [
        f"- `{name}`: `{value}`"
        for name, value in plan.token_recommendations.css_variables.items()
    ]
    browser_lines = [f"- `{name}`" for name in plan.verification_plan.browser_checks]

    return "\n".join(
        [
            f"# {plan.summary.product_name} UI/UX Plan",
            "",
            "## Summary",
            f"- Page type: `{plan.summary.page_type}`",
            f"- Source mode: `{plan.summary.source_mode}`",
            f"- Product type: `{plan.target_page.product_type}`",
            f"- Style: `{plan.summary.primary_style}`",
            "",
            "## Layout Blueprint",
            *section_lines,
            "",
            "## Components",
            *component_lines,
            "",
            "## Tokens",
            *token_lines,
            "",
            "## Motion",
            *[f"- {item}" for item in plan.motion_rules.primitives],
            "",
            "## Verification",
            *browser_lines,
            "",
            "## Required Viewports",
            *viewport_lines,
            "",
        ]
    )
