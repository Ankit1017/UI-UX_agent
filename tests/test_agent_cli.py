from __future__ import annotations

import json
import os
import sys
import tempfile
import textwrap
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from deterministic_uiux.cli import main
from deterministic_uiux.config import DEFAULT_GROQ_API_BASE_URL, resolve_provider_config, validate_provider_config


class _FakeHttpResponse:
    def __init__(self, payload: dict[str, object], status: int = 200) -> None:
        self._payload = json.dumps(payload).encode("utf-8")
        self._status = status

    def __enter__(self) -> "_FakeHttpResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def read(self) -> bytes:
        return self._payload

    def getcode(self) -> int:
        return self._status


class AgentCliTests(unittest.TestCase):
    def test_config_resolution_prefers_cli_over_env_and_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "deterministic-uiux.config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "providers": {
                            "codex": {
                                "path": "C:/from-config/codex.exe",
                                "model": "config-model",
                                "timeout_seconds": 42,
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )

            args = Namespace(
                config=str(config_path),
                codex_path="C:/from-cli/codex.exe",
                model="cli-model",
                timeout=7,
            )
            with patch.dict(
                os.environ,
                {
                    "DETERMINISTIC_UIUX_CODEX_PATH": "C:/from-env/codex.exe",
                    "DETERMINISTIC_UIUX_CODEX_MODEL": "env-model",
                    "DETERMINISTIC_UIUX_CODEX_TIMEOUT": "19",
                },
                clear=False,
            ):
                resolved = resolve_provider_config("codex", args)

        self.assertEqual(resolved["executable_path"], "C:/from-cli/codex.exe")
        self.assertEqual(resolved["model"], "cli-model")
        self.assertEqual(resolved["timeout_seconds"], 7)

    def test_doctor_reports_availability_from_resolved_config(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "deterministic-uiux.config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "providers": {
                            "codex": {
                                "path": sys.executable,
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            args = Namespace(config=str(config_path), codex_path=None, groq_base_url=None, model=None, timeout=None)

            codex = validate_provider_config(resolve_provider_config("codex", args))
            groq = validate_provider_config(resolve_provider_config("groq", args))

        self.assertTrue(codex["available"])
        self.assertEqual(groq["details"]["api_base_url"], DEFAULT_GROQ_API_BASE_URL)
        self.assertFalse(groq["available"])

    def test_agent_codex_cli_generates_agent_artifacts_with_fake_executable(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            helper = temp_path / "fake_codex.py"
            helper.write_text(
                textwrap.dedent(
                    """
                    import json
                    import sys

                    _ = sys.stdin.read()
                    print(json.dumps({
                        "explanation_summary": "Codex explained the deterministic plan.",
                        "recommended_resources": ["Existing brand site", "Analytics KPI glossary"],
                        "implementation_interpretation": ["Build the hero and proof sections first."],
                        "cautions": ["Keep dashboard density readable on tablet."],
                        "next_actions": ["Confirm brand voice before coding."]
                    }))
                    """
                ).strip(),
                encoding="utf-8",
            )
            config_path = temp_path / "deterministic-uiux.config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "providers": {
                            "codex": {
                                "path": sys.executable,
                                "args": [str(helper), "--model", "{model}"],
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            output_dir = temp_path / "runs"

            exit_code = main(
                [
                    "agent-codex",
                    "--brief",
                    "Design a confident landing page for an analytics SaaS product with clear trust signals",
                    "--output-dir",
                    str(output_dir),
                    "--config",
                    str(config_path),
                ]
            )

            self.assertEqual(exit_code, 0)
            plan_path = next(output_dir.rglob("plan.json"))
            run_dir = plan_path.parent
            provider_run = json.loads((run_dir / "provider-run.json").read_text(encoding="utf-8"))
            agent_response = json.loads((run_dir / "agent-response.json").read_text(encoding="utf-8"))
            agent_context = json.loads((run_dir / "agent-context.json").read_text(encoding="utf-8"))

            self.assertTrue(provider_run["success"])
            self.assertEqual(provider_run["provider"], "codex")
            self.assertIn("Analytics KPI glossary", agent_response["recommended_resources"])
            self.assertEqual(agent_context["provider"], "codex")

    def test_agent_groq_cli_generates_agent_artifacts_with_mocked_http(self) -> None:
        payload: dict[str, object] = {}

        def fake_urlopen(req, timeout):
            nonlocal payload
            payload = json.loads(req.data.decode("utf-8"))
            return _FakeHttpResponse(
                {
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(
                                    {
                                        "explanation_summary": "Groq explained the deterministic plan.",
                                        "recommended_resources": ["Mobile usage analytics", "Current marketing copy"],
                                        "implementation_interpretation": ["Translate the sections into React routes and blocks."],
                                        "cautions": ["Pricing comparisons may need progressive disclosure on mobile."],
                                        "next_actions": ["Validate stakeholder priorities before implementation."],
                                    }
                                )
                            }
                        }
                    ],
                    "usage": {"total_tokens": 123},
                }
            )

        with tempfile.TemporaryDirectory() as temp_dir, patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}, clear=False):
            output_dir = Path(temp_dir) / "runs"
            with patch("deterministic_uiux.providers.request.urlopen", side_effect=fake_urlopen):
                exit_code = main(
                    [
                        "agent-groq",
                        "--brief",
                        "Redesign the pricing page for our developer API platform with clearer tiers and FAQs",
                        "--output-dir",
                        str(output_dir),
                    ]
                )

            self.assertEqual(exit_code, 0)
            plan_path = next(output_dir.rglob("plan.json"))
            run_dir = plan_path.parent
            provider_run = json.loads((run_dir / "provider-run.json").read_text(encoding="utf-8"))
            agent_response = json.loads((run_dir / "agent-response.json").read_text(encoding="utf-8"))

            self.assertEqual(payload["model"], "llama-3.3-70b-versatile")
            self.assertEqual(payload["response_format"]["type"], "json_object")
            self.assertEqual(provider_run["provider"], "groq")
            self.assertEqual(provider_run["http_status"], 200)
            self.assertEqual(agent_response["raw_response_metadata"]["usage"]["total_tokens"], 123)

    def test_provider_choice_changes_agent_artifacts_but_not_deterministic_plan(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir, patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}, clear=False):
            temp_path = Path(temp_dir)
            helper = temp_path / "fake_codex.py"
            helper.write_text(
                "import json, sys\n_ = sys.stdin.read()\nprint(json.dumps({'explanation_summary': 'Codex plan', 'recommended_resources': ['A'], 'implementation_interpretation': ['B'], 'cautions': ['C'], 'next_actions': ['D']}))\n",
                encoding="utf-8",
            )
            config_path = temp_path / "deterministic-uiux.config.json"
            config_path.write_text(
                json.dumps(
                    {
                        "providers": {
                            "codex": {
                                "path": sys.executable,
                                "args": [str(helper), "--model", "{model}"],
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )

            codex_output = temp_path / "codex-runs"
            groq_output = temp_path / "groq-runs"

            codex_code = main(
                [
                    "agent-codex",
                    "--brief",
                    "Design a professional landing page for a B2B SaaS analytics platform with clear CTAs and trust signals",
                    "--output-dir",
                    str(codex_output),
                    "--config",
                    str(config_path),
                ]
            )

            def fake_urlopen(req, timeout):
                return _FakeHttpResponse(
                    {
                        "choices": [
                            {
                                "message": {
                                    "content": json.dumps(
                                        {
                                            "explanation_summary": "Groq plan",
                                            "recommended_resources": ["X"],
                                            "implementation_interpretation": ["Y"],
                                            "cautions": ["Z"],
                                            "next_actions": ["Next"],
                                        }
                                    )
                                }
                            }
                        ],
                        "usage": {"total_tokens": 33},
                    }
                )

            with patch("deterministic_uiux.providers.request.urlopen", side_effect=fake_urlopen):
                groq_code = main(
                    [
                        "agent-groq",
                        "--brief",
                        "Design a professional landing page for a B2B SaaS analytics platform with clear CTAs and trust signals",
                        "--output-dir",
                        str(groq_output),
                    ]
                )

            self.assertEqual(codex_code, 0)
            self.assertEqual(groq_code, 0)

            codex_plan = json.loads(next(codex_output.rglob("plan.json")).read_text(encoding="utf-8"))
            groq_plan = json.loads(next(groq_output.rglob("plan.json")).read_text(encoding="utf-8"))
            codex_agent = json.loads(next(codex_output.rglob("agent-response.json")).read_text(encoding="utf-8"))
            groq_agent = json.loads(next(groq_output.rglob("agent-response.json")).read_text(encoding="utf-8"))

            self.assertEqual(codex_plan, groq_plan)
            self.assertNotEqual(codex_agent["provider"], groq_agent["provider"])
            self.assertNotEqual(codex_agent["explanation_summary"], groq_agent["explanation_summary"])

    def test_agent_failure_still_writes_structured_failure_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / "runs"

            exit_code = main(
                [
                    "agent-codex",
                    "--brief",
                    "Design a modern dashboard for an operations team",
                    "--output-dir",
                    str(output_dir),
                ]
            )

            self.assertEqual(exit_code, 1)
            plan_path = next(output_dir.rglob("plan.json"))
            run_dir = plan_path.parent
            provider_run = json.loads((run_dir / "provider-run.json").read_text(encoding="utf-8"))
            agent_response = json.loads((run_dir / "agent-response.json").read_text(encoding="utf-8"))

            self.assertFalse(provider_run["success"])
            self.assertEqual(provider_run["provider"], "codex")
            self.assertIn("Provider error:", agent_response["explanation_summary"])
            self.assertFalse(agent_response["parsed_response_ok"])


if __name__ == "__main__":
    unittest.main()
