"""Verification scoring."""

from __future__ import annotations

from typing import Any

from .constants import SCHEMA_VERSION
from .models import BrowserEvidence, ExecutionManifest, PlanSpec, VerifyReport
from .rules import load_rule_pack


def _ratio_from_status(items: list[dict[str, Any]]) -> float:
    if not items:
        return 0.0
    complete = sum(1 for item in items if item.get("status") == "complete")
    return complete / len(items)


def _bool_ratio(values: dict[str, bool], required_keys: list[str]) -> float:
    if not required_keys:
        return 0.0
    passed = sum(1 for key in required_keys if values.get(key) is True)
    return passed / len(required_keys)


def _browser_ratio(
    browser_evidence: BrowserEvidence | None,
    required_viewports: list[dict[str, Any]],
    browser_checks: list[str],
) -> tuple[float, list[str]]:
    missing: list[str] = []
    scores: list[float] = []

    captured = browser_evidence.captured_viewports if browser_evidence else {}
    for viewport in required_viewports:
        viewport_id = viewport["id"]
        record = captured.get(viewport_id)
        if not record:
            missing.append(viewport_id)
            scores.append(0.0)
            continue
        passes = sum(1 for check in browser_checks if record.checks.get(check) is True)
        scores.append(passes / len(browser_checks) if browser_checks else 0.0)

    return (sum(scores) / len(scores) if scores else 0.0, missing)


def verify_plan(
    plan: PlanSpec | dict[str, Any],
    execution_manifest: ExecutionManifest | dict[str, Any] | None,
    browser_evidence: BrowserEvidence | dict[str, Any] | None,
) -> VerifyReport:
    if isinstance(plan, dict):
        plan = PlanSpec.from_dict(plan)
    if isinstance(execution_manifest, dict):
        execution_manifest = ExecutionManifest.from_dict(execution_manifest)
    if isinstance(browser_evidence, dict):
        browser_evidence = BrowserEvidence.from_dict(browser_evidence)

    rubric = load_rule_pack("verification_rubric")
    thresholds = dict(rubric["thresholds"])
    weights = dict(rubric["weights"])
    required_viewports = rubric["viewports"]
    browser_checks = rubric["browser_checks"]["default"] + rubric["page_type_browser_checks"].get(plan.target_page.page_type, [])

    if execution_manifest is None:
        execution_manifest = ExecutionManifest(
            schema_version=SCHEMA_VERSION,
            stage="execute-manifest",
            plan_input_hash=plan.input_hash,
            target_stack=plan.target_page.target_stack,
            implemented_sections=[],
            implemented_components=[],
            token_adoption={},
            accessibility_checks={},
            interaction_checks={},
            browser_evidence_file="",
            notes=[],
        )

    section_ratio = _ratio_from_status(execution_manifest.to_dict().get("implemented_sections", []))
    component_ratio = _ratio_from_status(execution_manifest.to_dict().get("implemented_components", []))
    coverage_ratio = (section_ratio + component_ratio) / 2
    token_ratio = _bool_ratio(execution_manifest.token_adoption, rubric["token_keys"])
    accessibility_ratio = _bool_ratio(execution_manifest.accessibility_checks, rubric["accessibility_keys"])
    interaction_ratio = _bool_ratio(execution_manifest.interaction_checks, rubric["interaction_keys"])
    browser_ratio, missing_viewports = _browser_ratio(browser_evidence, required_viewports, browser_checks)
    responsive_ratio = 1.0 - (len(missing_viewports) / len(required_viewports)) if required_viewports else 0.0

    raw_scores = {
        "coverage": coverage_ratio,
        "tokens": token_ratio,
        "accessibility": accessibility_ratio,
        "interaction": interaction_ratio,
        "responsive": responsive_ratio,
        "browser_evidence": browser_ratio,
    }
    weighted_scores = {key: round(raw_scores[key] * weights[key], 2) for key in weights}
    total_score = round(sum(weighted_scores.values()), 2)

    critical_failures: list[str] = []
    for check in rubric["critical_checks"]:
        if check == "no_horizontal_scroll":
            captured = browser_evidence.captured_viewports if browser_evidence else {}
            for viewport in required_viewports:
                viewport_id = viewport["id"]
                viewport_checks = captured.get(viewport_id)
                if not viewport_checks or viewport_checks.checks.get("no_horizontal_scroll") is not True:
                    critical_failures.append(f"no_horizontal_scroll:{viewport_id}")
        elif execution_manifest.accessibility_checks.get(check) is not True:
            critical_failures.append(check)

    if critical_failures:
        status = "fail"
    elif total_score >= thresholds["pass"]:
        status = "pass"
    elif total_score >= thresholds["warn"]:
        status = "warn"
    else:
        status = "fail"

    return VerifyReport(
        schema_version=SCHEMA_VERSION,
        stage="verify-report",
        plan_input_hash=plan.input_hash,
        status=status,
        total_score=total_score,
        thresholds=thresholds,
        weighted_scores=weighted_scores,
        coverage_ratio=round(coverage_ratio, 4),
        token_ratio=round(token_ratio, 4),
        accessibility_ratio=round(accessibility_ratio, 4),
        interaction_ratio=round(interaction_ratio, 4),
        responsive_ratio=round(responsive_ratio, 4),
        browser_ratio=round(browser_ratio, 4),
        missing_viewports=missing_viewports,
        critical_failures=sorted(set(critical_failures)),
        required_browser_checks=browser_checks,
    )


def render_verify_markdown(report: VerifyReport | dict[str, Any]) -> str:
    if isinstance(report, dict):
        report = VerifyReport(**report)

    score_lines = [f"- `{key}`: {value}" for key, value in report.weighted_scores.items()]
    failure_lines = [f"- `{item}`" for item in report.critical_failures] or ["- none"]
    missing_lines = [f"- `{item}`" for item in report.missing_viewports] or ["- none"]
    return "\n".join(
        [
            "# Verification Report",
            "",
            f"- Status: `{report.status}`",
            f"- Total score: `{report.total_score}`",
            "",
            "## Weighted Scores",
            *score_lines,
            "",
            "## Critical Failures",
            *failure_lines,
            "",
            "## Missing Viewports",
            *missing_lines,
            "",
        ]
    )
