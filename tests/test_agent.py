from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from deterministic_uiux.agent import build_agent_context, build_agent_request, normalize_agent_response
from deterministic_uiux.models import AgentResponse, PlanSpec
from deterministic_uiux.planner import create_plan


class AgentTests(unittest.TestCase):
    def test_build_agent_context_includes_plan_snapshot_and_hash(self) -> None:
        plan = create_plan(
            {
                "brief": "Design a confident pricing page for a developer API platform with clearer plan comparison",
            }
        )
        request = build_agent_request(
            provider="codex",
            model="gpt-5.4",
            explain_depth="balanced",
            user_brief=plan["normalized_brief"]["brief"],
            system_prompt="",
        )

        context = build_agent_context(plan, request)

        self.assertEqual(context["provider"], "codex")
        self.assertEqual(context["deterministic_plan_input_hash"], plan["input_hash"])
        self.assertIn("deterministic_plan", context["prepared_prompt"])
        self.assertEqual(context["plan_snapshot"]["summary"]["page_type"], plan["summary"]["page_type"])
        self.assertEqual(context["messages"][0]["role"], "system")
        self.assertEqual(context["messages"][1]["role"], "user")

    def test_normalize_agent_response_parses_json_payload(self) -> None:
        plan = create_plan(
            {
                "brief": "Design a professional landing page for a B2B SaaS analytics platform",
            }
        )
        request = build_agent_request(
            provider="groq",
            model="llama-3.3-70b-versatile",
            explain_depth="deep",
            user_brief=plan["normalized_brief"]["brief"],
            system_prompt="",
        )
        response = normalize_agent_response(
            provider="groq",
            model="llama-3.3-70b-versatile",
            plan=plan,
            agent_request=request,
            raw_response="""
{
  "explanation_summary": "The plan uses a trust-first SaaS structure.",
  "recommended_resources": ["Existing pricing screenshots", "Current brand tokens"],
  "implementation_interpretation": ["Start with hero and proof sections first."],
  "cautions": ["Mobile table density may need simplification."],
  "next_actions": ["Confirm pricing tiers before implementation."]
}
            """.strip(),
            raw_response_metadata={"http_status": 200},
        )

        self.assertTrue(response["parsed_response_ok"])
        self.assertEqual(response["recommended_resources"][0], "Existing pricing screenshots")
        roundtrip = AgentResponse.from_dict(response.to_dict())
        self.assertEqual(roundtrip.to_dict(), response.to_dict())

    def test_normalize_agent_response_falls_back_to_plain_text(self) -> None:
        plan = create_plan(
            {
                "brief": "Create an analytics dashboard for finance operators with dense KPIs",
            }
        )
        request = build_agent_request(
            provider="codex",
            model="gpt-5.4",
            explain_depth="concise",
            user_brief=plan["normalized_brief"]["brief"],
            system_prompt="",
        )

        response = normalize_agent_response(
            provider="codex",
            model="gpt-5.4",
            plan=plan,
            agent_request=request,
            raw_response="This dashboard plan prioritizes at-a-glance operational monitoring.",
            raw_response_metadata={"stdout_length": 72},
        )

        self.assertFalse(response["parsed_response_ok"])
        self.assertIn("operational monitoring", response["explanation_summary"])
        self.assertEqual(response["recommended_resources"], [])

    def test_plan_from_dict_remains_backward_compatible_without_decision_trace(self) -> None:
        plan = create_plan(
            {
                "brief": "Design a professional landing page for a B2B SaaS analytics platform",
            }
        )
        plan_data = plan.to_dict()
        plan_data.pop("decision_trace")

        roundtrip = PlanSpec.from_dict(plan_data)

        self.assertEqual(roundtrip["decision_trace"]["product"]["selected_label"], "unknown")
        self.assertTrue(roundtrip["decision_trace"]["product"]["fallback_used"])


if __name__ == "__main__":
    unittest.main()
