from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path


class SkillWrapperTests(unittest.TestCase):
    def test_skill_wrapper_generates_plan_artifacts(self) -> None:
        root = Path(__file__).resolve().parents[1]
        wrapper = root / "skills" / "deterministic-uiux-planner" / "scripts" / "run_planner.py"
        with tempfile.TemporaryDirectory() as temp_dir:
            result = subprocess.run(
                [
                    sys.executable,
                    str(wrapper),
                    "plan",
                    "--brief",
                    "Design a professional landing page for a B2B SaaS analytics platform with clear CTAs and trust signals",
                    "--output-dir",
                    temp_dir,
                ],
                cwd=root,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("Created plan artifacts", result.stdout)
            plan_files = list(Path(temp_dir).rglob("plan.json"))
            self.assertEqual(len(plan_files), 1)

    def test_skill_wrapper_supports_agent_codex_with_fake_cli(self) -> None:
        root = Path(__file__).resolve().parents[1]
        wrapper = root / "skills" / "deterministic-uiux-planner" / "scripts" / "run_planner.py"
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
                        "explanation_summary": "Codex explained the deterministic plan from the skill wrapper.",
                        "recommended_resources": ["Current screenshots"],
                        "implementation_interpretation": ["Implement the hero and comparison sections first."],
                        "cautions": ["Watch mobile spacing in pricing tables."],
                        "next_actions": ["Confirm tier naming before coding."]
                    }))
                    """
                ).strip(),
                encoding="utf-8",
            )
            config_path = temp_path / "deterministic-uiux.config.json"
            config_path.write_text(
                (
                    "{\n"
                    '  "providers": {\n'
                    '    "codex": {\n'
                    f'      "path": {json.dumps(sys.executable)},\n'
                    '      "args": [\n'
                    f'        {json.dumps(str(helper))},\n'
                    '        "--model",\n'
                    '        "{model}"\n'
                    "      ]\n"
                    "    }\n"
                    "  }\n"
                    "}\n"
                ),
                encoding="utf-8",
            )

            result = subprocess.run(
                [
                    sys.executable,
                    str(wrapper),
                    "agent-codex",
                    "--brief",
                    "Design a professional pricing page for a developer tools platform",
                    "--output-dir",
                    temp_dir,
                    "--config",
                    str(config_path),
                ],
                cwd=root,
                capture_output=True,
                text=True,
                check=True,
            )

            self.assertIn("Created agent artifacts", result.stdout)
            agent_response_files = list(Path(temp_dir).rglob("agent-response.json"))
            self.assertEqual(len(agent_response_files), 1)


if __name__ == "__main__":
    unittest.main()
