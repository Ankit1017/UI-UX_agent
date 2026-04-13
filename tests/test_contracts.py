from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from deterministic_uiux.execute import create_execution_pack
from deterministic_uiux.models import AgentResponse, PlanSpec
from deterministic_uiux.planner import create_plan


class ContractTests(unittest.TestCase):
    def test_plan_contract_top_level_keys_are_stable(self) -> None:
        plan = create_plan(
            {
                "brief": "Design a professional landing page for a B2B SaaS analytics platform with clear CTAs and trust signals",
            }
        )
        self.assertEqual(
            set(plan.keys()),
            {
                "accessibility_targets",
                "component_inventory",
                "dataset_version",
                "decision_trace",
                "design_system_recommendation",
                "execution_contract",
                "input_hash",
                "layout_blueprint",
                "motion_rules",
                "normalized_brief",
                "package_version",
                "responsiveness_targets",
                "rubric_version",
                "rules_version",
                "run_id",
                "schema_version",
                "stage",
                "summary",
                "target_page",
                "token_recommendations",
                "verification_plan",
            },
        )

        roundtrip = PlanSpec.from_dict(plan.to_dict())
        self.assertEqual(roundtrip.to_dict(), plan.to_dict())

    def test_execute_pack_contract_keys_are_stable(self) -> None:
        plan = create_plan(
            {
                "brief": "Design a professional landing page for a B2B SaaS analytics platform with clear CTAs and trust signals",
            }
        )
        pack = create_execution_pack(plan)
        self.assertEqual(
            set(pack.keys()),
            {
                "browser_evidence_template",
                "component_mapping",
                "css_variable_block",
                "execution_manifest_template",
                "file_layout",
                "implementation_order",
                "plan_input_hash",
                "schema_version",
                "section_guidance",
                "stack_guidance",
                "stage",
                "target_stack",
            },
        )

    def test_agent_response_contract_keys_are_stable(self) -> None:
        response = AgentResponse(
            schema_version="1.0.0",
            stage="agent-response",
            provider="codex",
            model="gpt-5.4",
            deterministic_plan_input_hash="abc123",
            prompt_inputs={"user_brief": "brief"},
            explanation_summary="summary",
            recommended_resources=["resource"],
            implementation_interpretation=["interpretation"],
            cautions=["caution"],
            next_actions=["next"],
            raw_response="{}",
            raw_response_metadata={"stdout_length": 2},
            parsed_response_ok=True,
        )

        self.assertEqual(
            set(response.keys()),
            {
                "cautions",
                "deterministic_plan_input_hash",
                "explanation_summary",
                "implementation_interpretation",
                "model",
                "next_actions",
                "parsed_response_ok",
                "prompt_inputs",
                "provider",
                "raw_response",
                "raw_response_metadata",
                "recommended_resources",
                "schema_version",
                "stage",
            },
        )


if __name__ == "__main__":
    unittest.main()
