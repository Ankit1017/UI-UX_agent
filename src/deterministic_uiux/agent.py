"""Agentic plan-plus-explain flow."""

from __future__ import annotations

import json
from typing import Any

from .constants import SCHEMA_VERSION
from .models import AgentContext, AgentRequest, AgentResponse, PlanSpec, ProviderConfig
from .providers import get_provider

DEFAULT_SYSTEM_PROMPT = (
    "You are a UI/UX planning explainer working from deterministic planning artifacts. "
    "Do not rewrite or override the deterministic baseline. Explain why it fits, surface tradeoffs, "
    "suggest useful resources, and propose the next best actions. Return strict JSON."
)


def build_agent_request(
    *,
    provider: str,
    model: str,
    explain_depth: str,
    user_brief: str,
    system_prompt: str,
) -> AgentRequest:
    return AgentRequest(
        provider=provider,
        model=model,
        explain_depth=explain_depth,
        system_prompt=system_prompt or DEFAULT_SYSTEM_PROMPT,
        user_brief=user_brief,
        prompt_goal="Explain and enrich the deterministic plan without mutating it.",
    )


def _plan_snapshot(plan: PlanSpec) -> dict[str, Any]:
    return {
        "summary": plan.summary.to_dict(),
        "target_page": plan.target_page.to_dict(),
        "design_system": {
            "style": plan.design_system_recommendation.style,
            "colors": plan.design_system_recommendation.colors,
            "typography": plan.design_system_recommendation.typography,
        },
        "layout_blueprint": plan.layout_blueprint.to_dict(),
        "component_inventory": [item.to_dict() for item in plan.component_inventory],
        "token_recommendations": plan.token_recommendations.to_dict(),
        "motion_rules": plan.motion_rules.to_dict(),
        "accessibility_targets": plan.accessibility_targets.to_dict(),
        "verification_plan": plan.verification_plan.to_dict(),
        "decision_trace": plan.decision_trace.to_dict(),
    }


def build_agent_context(plan: PlanSpec, agent_request: AgentRequest) -> AgentContext:
    instructions = {
        "task": "Explain the deterministic UI/UX plan and improve understanding around it without changing baseline decisions.",
        "required_output": {
            "explanation_summary": "short summary of why the plan fits the brief",
            "recommended_resources": ["3 to 6 concrete resources, references, or follow-up inputs"],
            "implementation_interpretation": ["practical implementation guidance derived from the plan"],
            "cautions": ["risks, assumptions, or where deterministic plan may need more context"],
            "next_actions": ["ordered next steps for user or downstream agent"],
        },
        "rules": [
            "Do not modify the deterministic decisions.",
            "Do not invent unsupported product requirements.",
            "Keep recommendations specific to the provided plan.",
            "Return strict JSON only.",
        ],
        "explain_depth": agent_request.explain_depth,
    }
    snapshot = _plan_snapshot(plan)
    user_payload = {
        "brief": agent_request.user_brief,
        "instructions": instructions,
        "deterministic_plan": snapshot,
    }
    prepared_prompt = json.dumps(user_payload, ensure_ascii=False, indent=2)
    messages = [
        {"role": "system", "content": agent_request.system_prompt},
        {"role": "user", "content": prepared_prompt},
    ]
    return AgentContext(
        schema_version=SCHEMA_VERSION,
        stage="agent-context",
        provider=agent_request.provider,
        model=agent_request.model,
        deterministic_plan_input_hash=plan.input_hash,
        explain_depth=agent_request.explain_depth,
        prompt_inputs={
            "system_prompt": agent_request.system_prompt,
            "user_brief": agent_request.user_brief,
            "prompt_goal": agent_request.prompt_goal,
        },
        messages=messages,
        prepared_prompt=prepared_prompt,
        plan_snapshot=snapshot,
    )


def _parse_json_response(raw_response: str) -> tuple[dict[str, Any], bool]:
    try:
        return json.loads(raw_response), True
    except json.JSONDecodeError:
        start = raw_response.find("{")
        end = raw_response.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(raw_response[start : end + 1]), True
            except json.JSONDecodeError:
                pass
    return {}, False


def normalize_agent_response(
    *,
    provider: str,
    model: str,
    plan: PlanSpec,
    agent_request: AgentRequest,
    raw_response: str,
    raw_response_metadata: dict[str, Any],
) -> AgentResponse:
    parsed, ok = _parse_json_response(raw_response)
    if not ok:
        parsed = {
            "explanation_summary": raw_response.strip(),
            "recommended_resources": [],
            "implementation_interpretation": [],
            "cautions": [],
            "next_actions": [],
        }

    return AgentResponse(
        schema_version=SCHEMA_VERSION,
        stage="agent-response",
        provider=provider,
        model=model,
        deterministic_plan_input_hash=plan.input_hash,
        prompt_inputs={
            "system_prompt": agent_request.system_prompt,
            "user_brief": agent_request.user_brief,
            "explain_depth": agent_request.explain_depth,
        },
        explanation_summary=str(parsed.get("explanation_summary", "")).strip(),
        recommended_resources=[str(item).strip() for item in parsed.get("recommended_resources", []) if str(item).strip()],
        implementation_interpretation=[str(item).strip() for item in parsed.get("implementation_interpretation", []) if str(item).strip()],
        cautions=[str(item).strip() for item in parsed.get("cautions", []) if str(item).strip()],
        next_actions=[str(item).strip() for item in parsed.get("next_actions", []) if str(item).strip()],
        raw_response=raw_response,
        raw_response_metadata=dict(raw_response_metadata),
        parsed_response_ok=ok,
    )


def run_agent(plan: PlanSpec, agent_request: AgentRequest, provider_config: ProviderConfig) -> tuple[AgentContext, AgentResponse, Any]:
    context = build_agent_context(plan, agent_request)
    provider = get_provider(provider_config)
    raw_response, raw_metadata, execution = provider.generate(context)
    response = normalize_agent_response(
        provider=provider_config.provider,
        model=provider_config.model,
        plan=plan,
        agent_request=agent_request,
        raw_response=raw_response,
        raw_response_metadata=raw_metadata,
    )
    return context, response, execution


def render_agent_markdown(response: AgentResponse) -> str:
    resource_lines = [f"- {item}" for item in response.recommended_resources] or ["- none"]
    implementation_lines = [f"- {item}" for item in response.implementation_interpretation] or ["- none"]
    caution_lines = [f"- {item}" for item in response.cautions] or ["- none"]
    next_lines = [f"- {item}" for item in response.next_actions] or ["- none"]
    return "\n".join(
        [
            "# Agent Response",
            "",
            f"- Provider: `{response.provider}`",
            f"- Model: `{response.model}`",
            "",
            "## Summary",
            response.explanation_summary or "No explanation returned.",
            "",
            "## Recommended Resources",
            *resource_lines,
            "",
            "## Implementation Interpretation",
            *implementation_lines,
            "",
            "## Cautions",
            *caution_lines,
            "",
            "## Next Actions",
            *next_lines,
            "",
        ]
    )
