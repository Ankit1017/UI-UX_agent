"""Execution-pack generation."""

from __future__ import annotations

from typing import Any

from .constants import SCHEMA_VERSION
from .models import (
    BrowserEvidence,
    ComponentSpec,
    ExecutePack,
    ExecutionManifest,
    FileLayoutItem,
    PlanSpec,
    SectionGuidance,
    ViewportEvidence,
    VisualDiff,
)


def create_execution_pack(plan: PlanSpec | dict[str, Any]) -> ExecutePack:
    if isinstance(plan, dict):
        plan = PlanSpec.from_dict(plan)

    manifest_template = ExecutionManifest(
        schema_version=SCHEMA_VERSION,
        stage="execute-manifest",
        plan_input_hash=plan.input_hash,
        target_stack=plan.target_page.target_stack,
        implemented_sections=[
            {"id": section.id, "status": "pending", "file": "", "notes": ""}
            for section in plan.layout_blueprint.sections
        ],
        implemented_components=[
            {"id": component.id, "status": "pending", "file": "", "notes": ""}
            for component in plan.component_inventory
        ],
        token_adoption={
            "colors": False,
            "typography": False,
            "spacing": False,
            "radius_shadow": False,
            "motion": False,
        },
        accessibility_checks={
            "color_contrast": False,
            "keyboard_navigation": False,
            "focus_visible": False,
            "labeled_inputs": False,
            "reduced_motion": False,
        },
        interaction_checks={
            "hover_feedback": False,
            "tap_targets_safe": False,
            "primary_action_prominent": False,
        },
        browser_evidence_file="browser-evidence.json",
        notes=[],
    )

    browser_template = BrowserEvidence(
        schema_version=SCHEMA_VERSION,
        stage="browser-evidence",
        plan_input_hash=plan.input_hash,
        captured_viewports={
            viewport.id: ViewportEvidence(
                width=viewport.width,
                height=viewport.height,
                screenshot="",
                checks={check: False for check in plan.verification_plan.browser_checks},
            )
            for viewport in plan.verification_plan.required_viewports
        },
        visual_diff=VisualDiff(
            baseline_label="",
            mismatches=[],
        ),
    )

    return ExecutePack(
        schema_version=SCHEMA_VERSION,
        stage="execute-pack",
        plan_input_hash=plan.input_hash,
        target_stack=plan.target_page.target_stack,
        file_layout=[
            FileLayoutItem(path="src/app/page.tsx", responsibility="Page composition and section ordering"),
            FileLayoutItem(path="src/components/ui-tokens.css", responsibility="CSS custom properties from the plan"),
            FileLayoutItem(path="src/components/sections/", responsibility="Section-level components in plan order"),
        ],
        css_variable_block={
            "selector": ":root",
            "variables": dict(plan.token_recommendations.css_variables),
        },
        implementation_order=list(plan.execution_contract.implementation_order),
        section_guidance=[
            SectionGuidance(
                id=section.id,
                title=section.title,
                goal=section.goal,
                components=list(section.components),
            )
            for section in plan.layout_blueprint.sections
        ],
        component_mapping=[ComponentSpec.from_dict(component.to_dict()) for component in plan.component_inventory],
        stack_guidance=list(plan.execution_contract.stack_guidance),
        execution_manifest_template=ExecutionManifest.from_dict(manifest_template.to_dict()),
        browser_evidence_template=BrowserEvidence.from_dict(browser_template.to_dict()),
    )


def render_execution_markdown(pack: ExecutePack | dict[str, Any]) -> str:
    if isinstance(pack, dict):
        pack = ExecutePack(
            schema_version=pack["schema_version"],
            stage=pack["stage"],
            plan_input_hash=pack["plan_input_hash"],
            target_stack=pack["target_stack"],
            file_layout=[FileLayoutItem(**item) for item in pack["file_layout"]],
            css_variable_block=dict(pack["css_variable_block"]),
            implementation_order=list(pack["implementation_order"]),
            section_guidance=[SectionGuidance(**item) for item in pack["section_guidance"]],
            component_mapping=[ComponentSpec.from_dict(item) for item in pack["component_mapping"]],
            stack_guidance=list(pack["stack_guidance"]),
            execution_manifest_template=ExecutionManifest.from_dict(pack["execution_manifest_template"]),
            browser_evidence_template=BrowserEvidence.from_dict(pack["browser_evidence_template"]),
        )

    file_lines = [f"- `{item.path}`: {item.responsibility}" for item in pack.file_layout]
    section_lines = [f"- `{item.id}`: {item.goal}" for item in pack.section_guidance]
    variable_lines = [f"- `{key}`: `{value}`" for key, value in pack.css_variable_block["variables"].items()]
    return "\n".join(
        [
            "# Execution Pack",
            "",
            "## File Layout",
            *file_lines,
            "",
            "## Implementation Order",
            *[f"- `{item}`" for item in pack.implementation_order],
            "",
            "## Section Guidance",
            *section_lines,
            "",
            "## CSS Variables",
            *variable_lines,
            "",
        ]
    )
