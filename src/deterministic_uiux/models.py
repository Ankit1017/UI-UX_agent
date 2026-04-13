"""Typed artifact models with stable dict serialization."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(slots=True)
class ArtifactModel(Mapping[str, Any]):
    """Mapping-like dataclass base for stable JSON serialization."""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def __getitem__(self, key: str) -> Any:
        return self.to_dict()[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self.to_dict())

    def __len__(self) -> int:
        return len(self.to_dict())

    def keys(self) -> Any:
        return self.to_dict().keys()


@dataclass(slots=True)
class UrlContext(ArtifactModel):
    url: str
    title: str
    summary: str


@dataclass(slots=True)
class ReferenceContext(ArtifactModel):
    notes: list[str]
    screenshots: list[str]


@dataclass(slots=True)
class NormalizedBrief(ArtifactModel):
    brief: str
    product_name: str
    canonical_query: str
    page_type: str
    source_mode: str
    target_stack: str
    keywords: list[str]
    tones: list[str]
    url_context: UrlContext
    references: ReferenceContext
    input_hash: str
    run_id: str
    slug: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "NormalizedBrief":
        return cls(
            brief=data["brief"],
            product_name=data["product_name"],
            canonical_query=data["canonical_query"],
            page_type=data["page_type"],
            source_mode=data["source_mode"],
            target_stack=data["target_stack"],
            keywords=list(data["keywords"]),
            tones=list(data["tones"]),
            url_context=UrlContext(**data["url_context"]),
            references=ReferenceContext(**data["references"]),
            input_hash=data["input_hash"],
            run_id=data["run_id"],
            slug=data["slug"],
        )


@dataclass(slots=True)
class SummarySpec(ArtifactModel):
    product_name: str
    page_type: str
    source_mode: str
    primary_style: str
    primary_pattern: str


@dataclass(slots=True)
class TargetPage(ArtifactModel):
    page_type: str
    source_mode: str
    target_stack: str
    product_type: str
    product_considerations: str


@dataclass(slots=True)
class DesignSystemRecommendation(ArtifactModel):
    product_match: dict[str, Any]
    reasoning_rule: dict[str, Any]
    style: dict[str, Any]
    colors: dict[str, Any]
    typography: dict[str, Any]


@dataclass(slots=True)
class SectionSpec(ArtifactModel):
    id: str
    title: str
    goal: str
    components: list[str]


@dataclass(slots=True)
class LayoutBlueprint(ArtifactModel):
    page_type: str
    label: str
    narrative: str
    sections: list[SectionSpec]
    success_signals: list[str]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LayoutBlueprint":
        return cls(
            page_type=data["page_type"],
            label=data["label"],
            narrative=data["narrative"],
            sections=[SectionSpec(**item) for item in data["sections"]],
            success_signals=list(data["success_signals"]),
        )


@dataclass(slots=True)
class ComponentSpec(ArtifactModel):
    id: str
    label: str
    priority: str
    sections: list[str]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ComponentSpec":
        return cls(
            id=data["id"],
            label=data["label"],
            priority=data["priority"],
            sections=list(data["sections"]),
        )


@dataclass(slots=True)
class TokenRecommendations(ArtifactModel):
    css_variables: dict[str, str]
    spacing_scale: list[str]
    density: str
    notes: str


@dataclass(slots=True)
class MotionRules(ArtifactModel):
    style_family: str
    primitives: list[str]
    duration_ms: int
    easing: str
    reduced_motion_policy: str


@dataclass(slots=True)
class AccessibilityTargets(ArtifactModel):
    critical_checks: list[str]
    targets: list[str]
    page_specific_browser_checks: list[str]


@dataclass(slots=True)
class ViewportSpec(ArtifactModel):
    id: str
    width: int
    height: int
    label: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ViewportSpec":
        return cls(
            id=data["id"],
            width=int(data["width"]),
            height=int(data["height"]),
            label=data.get("label"),
        )


@dataclass(slots=True)
class ResponsivenessTargets(ArtifactModel):
    viewports: list[ViewportSpec]
    requirements: list[str]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ResponsivenessTargets":
        return cls(
            viewports=[ViewportSpec.from_dict(item) for item in data["viewports"]],
            requirements=list(data["requirements"]),
        )


@dataclass(slots=True)
class VerificationChecklistItem(ArtifactModel):
    id: str
    label: str
    type: str


@dataclass(slots=True)
class VerificationPlan(ArtifactModel):
    rubric_version: str
    thresholds: dict[str, Any]
    weights: dict[str, Any]
    critical_checks: list[str]
    browser_checks: list[str]
    checklist: list[VerificationChecklistItem]
    required_viewports: list[ViewportSpec]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "VerificationPlan":
        return cls(
            rubric_version=data["rubric_version"],
            thresholds=dict(data["thresholds"]),
            weights=dict(data["weights"]),
            critical_checks=list(data["critical_checks"]),
            browser_checks=list(data["browser_checks"]),
            checklist=[VerificationChecklistItem(**item) for item in data["checklist"]],
            required_viewports=[ViewportSpec.from_dict(item) for item in data["required_viewports"]],
        )


@dataclass(slots=True)
class ExecutionContract(ArtifactModel):
    artifacts: list[str]
    stack_guidance: list[dict[str, Any]]
    implementation_order: list[str]


@dataclass(slots=True)
class SearchDecision(ArtifactModel):
    query: str
    selected_label: str
    selected_score: float | None
    fallback_used: bool
    candidates: list[dict[str, Any]]


@dataclass(slots=True)
class DecisionTrace(ArtifactModel):
    product: SearchDecision
    style: SearchDecision
    color: SearchDecision
    typography: SearchDecision

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DecisionTrace":
        return cls(
            product=SearchDecision(**data["product"]),
            style=SearchDecision(**data["style"]),
            color=SearchDecision(**data["color"]),
            typography=SearchDecision(**data["typography"]),
        )

    @classmethod
    def empty(cls) -> "DecisionTrace":
        empty_decision = SearchDecision(
            query="",
            selected_label="unknown",
            selected_score=None,
            fallback_used=True,
            candidates=[],
        )
        return cls(
            product=empty_decision,
            style=empty_decision,
            color=empty_decision,
            typography=empty_decision,
        )


@dataclass(slots=True)
class PlanSpec(ArtifactModel):
    schema_version: str
    package_version: str
    dataset_version: str
    rules_version: str
    rubric_version: str
    stage: str
    input_hash: str
    run_id: str
    summary: SummarySpec
    normalized_brief: NormalizedBrief
    target_page: TargetPage
    design_system_recommendation: DesignSystemRecommendation
    layout_blueprint: LayoutBlueprint
    component_inventory: list[ComponentSpec]
    token_recommendations: TokenRecommendations
    motion_rules: MotionRules
    accessibility_targets: AccessibilityTargets
    responsiveness_targets: ResponsivenessTargets
    execution_contract: ExecutionContract
    verification_plan: VerificationPlan
    decision_trace: DecisionTrace

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PlanSpec":
        return cls(
            schema_version=data["schema_version"],
            package_version=data["package_version"],
            dataset_version=data["dataset_version"],
            rules_version=data["rules_version"],
            rubric_version=data["rubric_version"],
            stage=data["stage"],
            input_hash=data["input_hash"],
            run_id=data["run_id"],
            summary=SummarySpec(**data["summary"]),
            normalized_brief=NormalizedBrief.from_dict(data["normalized_brief"]),
            target_page=TargetPage(**data["target_page"]),
            design_system_recommendation=DesignSystemRecommendation(**data["design_system_recommendation"]),
            layout_blueprint=LayoutBlueprint.from_dict(data["layout_blueprint"]),
            component_inventory=[ComponentSpec.from_dict(item) for item in data["component_inventory"]],
            token_recommendations=TokenRecommendations(**data["token_recommendations"]),
            motion_rules=MotionRules(**data["motion_rules"]),
            accessibility_targets=AccessibilityTargets(**data["accessibility_targets"]),
            responsiveness_targets=ResponsivenessTargets.from_dict(data["responsiveness_targets"]),
            execution_contract=ExecutionContract(**data["execution_contract"]),
            verification_plan=VerificationPlan.from_dict(data["verification_plan"]),
            decision_trace=DecisionTrace.from_dict(data["decision_trace"]) if "decision_trace" in data else DecisionTrace.empty(),
        )


@dataclass(slots=True)
class FileLayoutItem(ArtifactModel):
    path: str
    responsibility: str


@dataclass(slots=True)
class SectionGuidance(ArtifactModel):
    id: str
    title: str
    goal: str
    components: list[str]


@dataclass(slots=True)
class ImplementationStatusItem(ArtifactModel):
    id: str
    status: str
    file: str
    notes: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ImplementationStatusItem":
        return cls(
            id=data["id"],
            status=data["status"],
            file=data["file"],
            notes=data["notes"],
        )


@dataclass(slots=True)
class ExecutionManifest(ArtifactModel):
    schema_version: str
    stage: str
    plan_input_hash: str
    target_stack: str
    implemented_sections: list[ImplementationStatusItem]
    implemented_components: list[ImplementationStatusItem]
    token_adoption: dict[str, bool]
    accessibility_checks: dict[str, bool]
    interaction_checks: dict[str, bool]
    browser_evidence_file: str
    notes: list[str]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ExecutionManifest":
        return cls(
            schema_version=data["schema_version"],
            stage=data["stage"],
            plan_input_hash=data["plan_input_hash"],
            target_stack=data["target_stack"],
            implemented_sections=[ImplementationStatusItem.from_dict(item) for item in data["implemented_sections"]],
            implemented_components=[ImplementationStatusItem.from_dict(item) for item in data["implemented_components"]],
            token_adoption=dict(data["token_adoption"]),
            accessibility_checks=dict(data["accessibility_checks"]),
            interaction_checks=dict(data["interaction_checks"]),
            browser_evidence_file=data["browser_evidence_file"],
            notes=list(data["notes"]),
        )


@dataclass(slots=True)
class VisualDiff(ArtifactModel):
    baseline_label: str
    mismatches: list[dict[str, Any]]


@dataclass(slots=True)
class ViewportEvidence(ArtifactModel):
    width: int
    height: int
    screenshot: str
    checks: dict[str, bool]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ViewportEvidence":
        return cls(
            width=int(data["width"]),
            height=int(data["height"]),
            screenshot=data["screenshot"],
            checks=dict(data["checks"]),
        )


@dataclass(slots=True)
class BrowserEvidence(ArtifactModel):
    schema_version: str
    stage: str
    plan_input_hash: str
    captured_viewports: dict[str, ViewportEvidence]
    visual_diff: VisualDiff

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BrowserEvidence":
        return cls(
            schema_version=data["schema_version"],
            stage=data["stage"],
            plan_input_hash=data["plan_input_hash"],
            captured_viewports={
                key: ViewportEvidence.from_dict(value)
                for key, value in data["captured_viewports"].items()
            },
            visual_diff=VisualDiff(**data["visual_diff"]),
        )


@dataclass(slots=True)
class ExecutePack(ArtifactModel):
    schema_version: str
    stage: str
    plan_input_hash: str
    target_stack: str
    file_layout: list[FileLayoutItem]
    css_variable_block: dict[str, Any]
    implementation_order: list[str]
    section_guidance: list[SectionGuidance]
    component_mapping: list[ComponentSpec]
    stack_guidance: list[dict[str, Any]]
    execution_manifest_template: ExecutionManifest
    browser_evidence_template: BrowserEvidence


@dataclass(slots=True)
class VerifyReport(ArtifactModel):
    schema_version: str
    stage: str
    plan_input_hash: str
    status: str
    total_score: float
    thresholds: dict[str, Any]
    weighted_scores: dict[str, float]
    coverage_ratio: float
    token_ratio: float
    accessibility_ratio: float
    interaction_ratio: float
    responsive_ratio: float
    browser_ratio: float
    missing_viewports: list[str]
    critical_failures: list[str]
    required_browser_checks: list[str]


@dataclass(slots=True)
class ProviderConfig(ArtifactModel):
    provider: str
    model: str
    timeout_seconds: int
    config_path: str
    executable_path: str
    command_args: list[str]
    api_base_url: str
    api_key_env: str


@dataclass(slots=True)
class AgentRequest(ArtifactModel):
    provider: str
    model: str
    explain_depth: str
    system_prompt: str
    user_brief: str
    prompt_goal: str


@dataclass(slots=True)
class AgentContext(ArtifactModel):
    schema_version: str
    stage: str
    provider: str
    model: str
    deterministic_plan_input_hash: str
    explain_depth: str
    prompt_inputs: dict[str, Any]
    messages: list[dict[str, str]]
    prepared_prompt: str
    plan_snapshot: dict[str, Any]


@dataclass(slots=True)
class ProviderExecution(ArtifactModel):
    schema_version: str
    stage: str
    provider: str
    model: str
    mode: str
    executable_path: str
    api_base_url: str
    timeout_seconds: int
    command: list[str]
    started_at: str
    finished_at: str
    duration_ms: int
    success: bool
    exit_code: int | None
    http_status: int | None
    error: str
    stderr: str


@dataclass(slots=True)
class AgentResponse(ArtifactModel):
    schema_version: str
    stage: str
    provider: str
    model: str
    deterministic_plan_input_hash: str
    prompt_inputs: dict[str, Any]
    explanation_summary: str
    recommended_resources: list[str]
    implementation_interpretation: list[str]
    cautions: list[str]
    next_actions: list[str]
    raw_response: str
    raw_response_metadata: dict[str, Any]
    parsed_response_ok: bool

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AgentResponse":
        return cls(
            schema_version=data["schema_version"],
            stage=data["stage"],
            provider=data["provider"],
            model=data["model"],
            deterministic_plan_input_hash=data["deterministic_plan_input_hash"],
            prompt_inputs=dict(data["prompt_inputs"]),
            explanation_summary=data["explanation_summary"],
            recommended_resources=list(data["recommended_resources"]),
            implementation_interpretation=list(data["implementation_interpretation"]),
            cautions=list(data["cautions"]),
            next_actions=list(data["next_actions"]),
            raw_response=data["raw_response"],
            raw_response_metadata=dict(data["raw_response_metadata"]),
            parsed_response_ok=bool(data["parsed_response_ok"]),
        )
