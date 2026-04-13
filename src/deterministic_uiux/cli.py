"""CLI entrypoint."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .agent import build_agent_context, build_agent_request, normalize_agent_response, render_agent_markdown
from .artifacts import write_json, write_text
from .config import resolve_provider_config, validate_provider_config
from .constants import DEFAULT_OUTPUT_DIRNAME
from .execute import create_execution_pack, render_execution_markdown
from .models import AgentResponse
from .planner import create_plan, render_plan_markdown
from .providers import ProviderError, get_provider
from .verify import render_verify_markdown, verify_plan


def _read_json(path: str | None) -> dict[str, Any] | None:
    if not path:
        return None
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _resolve_brief(args: argparse.Namespace) -> str:
    if args.brief:
        return args.brief
    if args.brief_file:
        return Path(args.brief_file).read_text(encoding="utf-8").strip()
    raise ValueError("Provide --brief or --brief-file.")


def _resolve_notes(notes: list[str], notes_file: str | None) -> list[str]:
    values = list(notes)
    if notes_file:
        file_lines = [line.strip() for line in Path(notes_file).read_text(encoding="utf-8").splitlines() if line.strip()]
        values.extend(file_lines)
    return values


def _plan_payload_from_args(args: argparse.Namespace) -> dict[str, Any]:
    return {
        "brief": _resolve_brief(args),
        "product_name": getattr(args, "product_name", None),
        "page_type": getattr(args, "page_type", None),
        "target_stack": getattr(args, "target_stack", None),
        "url": getattr(args, "url", None),
        "url_title": getattr(args, "url_title", None),
        "url_summary": getattr(args, "url_summary", None),
        "reference_notes": _resolve_notes(getattr(args, "reference_note", []), getattr(args, "reference_notes_file", None)),
        "screenshot_paths": getattr(args, "screenshot", []),
    }


def _write_plan_artifacts(output_root: Path, plan: Any) -> Path:
    run_dir = output_root / plan["run_id"]
    write_json(run_dir / "plan.json", plan)
    write_text(run_dir / "plan.md", render_plan_markdown(plan))
    return run_dir


def _read_system_prompt(system_prompt_file: str | None) -> str:
    if not system_prompt_file:
        return ""
    return Path(system_prompt_file).read_text(encoding="utf-8").strip()


def _plan_command(args: argparse.Namespace) -> int:
    plan = create_plan(_plan_payload_from_args(args))
    output_root = Path(args.output_dir or DEFAULT_OUTPUT_DIRNAME)
    run_dir = _write_plan_artifacts(output_root, plan)
    print(f"Created plan artifacts in {run_dir}")
    return 0


def _execute_command(args: argparse.Namespace) -> int:
    plan = _read_json(args.plan)
    assert plan is not None
    pack = create_execution_pack(plan)
    output_dir = Path(args.output_dir) if args.output_dir else Path(args.plan).resolve().parent
    write_json(output_dir / "execute-pack.json", pack)
    write_text(output_dir / "execute-pack.md", render_execution_markdown(pack))
    write_json(output_dir / "execution-manifest.template.json", pack["execution_manifest_template"])
    write_json(output_dir / "browser-evidence.template.json", pack["browser_evidence_template"])
    print(f"Created execution artifacts in {output_dir}")
    return 0


def _verify_command(args: argparse.Namespace) -> int:
    plan = _read_json(args.plan)
    execution_manifest = _read_json(args.execution_manifest)
    browser_evidence = _read_json(args.browser_evidence)
    assert plan is not None
    report = verify_plan(plan, execution_manifest, browser_evidence)
    output_dir = Path(args.output_dir) if args.output_dir else Path(args.plan).resolve().parent
    write_json(output_dir / "verify-report.json", report)
    write_text(output_dir / "verify-report.md", render_verify_markdown(report))
    print(f"Created verification artifacts in {output_dir}")
    return 0


def _agent_command(args: argparse.Namespace, provider: str) -> int:
    plan = create_plan(_plan_payload_from_args(args))
    output_root = Path(args.output_dir or DEFAULT_OUTPUT_DIRNAME)
    run_dir = _write_plan_artifacts(output_root, plan)

    provider_config = resolve_provider_config(provider, args)
    agent_request = build_agent_request(
        provider=provider,
        model=provider_config.model,
        explain_depth=args.explain_depth,
        user_brief=plan["normalized_brief"]["brief"],
        system_prompt=_read_system_prompt(args.system_prompt_file),
    )
    context = build_agent_context(plan, agent_request)
    write_json(run_dir / "agent-context.json", context)

    try:
        raw_response, raw_metadata, execution = get_provider(provider_config).generate(context)
        response = normalize_agent_response(
            provider=provider_config.provider,
            model=provider_config.model,
            plan=plan,
            agent_request=agent_request,
            raw_response=raw_response,
            raw_response_metadata=raw_metadata,
        )
        write_json(run_dir / "provider-run.json", execution)
        write_json(run_dir / "agent-response.json", response)
        write_text(run_dir / "agent-response.md", render_agent_markdown(response))
        print(f"Created agent artifacts in {run_dir}")
        return 0
    except ProviderError as exc:
        failure_response = AgentResponse(
            schema_version=context["schema_version"],
            stage="agent-response",
            provider=provider_config.provider,
            model=provider_config.model,
            deterministic_plan_input_hash=plan["input_hash"],
            prompt_inputs={
                "system_prompt": agent_request["system_prompt"],
                "user_brief": agent_request["user_brief"],
                "explain_depth": agent_request["explain_depth"],
            },
            explanation_summary=f"Provider error: {str(exc)}",
            recommended_resources=[],
            implementation_interpretation=[],
            cautions=["The deterministic plan is valid, but the configured provider did not return an explanation."],
            next_actions=["Fix provider configuration and rerun the same agent command."],
            raw_response="",
            raw_response_metadata={"provider_error": str(exc)},
            parsed_response_ok=False,
        )
        if exc.execution is not None:
            write_json(run_dir / "provider-run.json", exc.execution)
        write_json(run_dir / "agent-response.json", failure_response)
        write_text(run_dir / "agent-response.md", render_agent_markdown(failure_response))
        print(f"Created plan artifacts in {run_dir}")
        print(f"Provider error: {str(exc)}")
        return 1


def _agent_codex_command(args: argparse.Namespace) -> int:
    return _agent_command(args, "codex")


def _agent_groq_command(args: argparse.Namespace) -> int:
    return _agent_command(args, "groq")


def _doctor_command(args: argparse.Namespace) -> int:
    codex = validate_provider_config(resolve_provider_config("codex", args))
    groq = validate_provider_config(resolve_provider_config("groq", args))
    print(json.dumps({"codex": codex, "groq": groq}, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if codex["available"] or groq["available"] else 1


def _add_plan_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--brief")
    parser.add_argument("--brief-file")
    parser.add_argument("--product-name")
    parser.add_argument("--page-type")
    parser.add_argument("--target-stack", default="react-tailwind")
    parser.add_argument("--url")
    parser.add_argument("--url-title")
    parser.add_argument("--url-summary")
    parser.add_argument("--reference-note", action="append", default=[])
    parser.add_argument("--reference-notes-file")
    parser.add_argument("--screenshot", action="append", default=[])
    parser.add_argument("--output-dir")


def _add_agent_args(parser: argparse.ArgumentParser) -> None:
    _add_plan_args(parser)
    parser.add_argument("--model")
    parser.add_argument("--system-prompt-file")
    parser.add_argument("--explain-depth", choices=["concise", "balanced", "deep"], default="balanced")
    parser.add_argument("--timeout", type=int)
    parser.add_argument("--config")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Deterministic UI/UX planner")
    subparsers = parser.add_subparsers(dest="command", required=True)

    plan_parser = subparsers.add_parser("plan", help="Generate a deterministic plan.json and plan.md")
    _add_plan_args(plan_parser)
    plan_parser.set_defaults(func=_plan_command)

    execute_parser = subparsers.add_parser("execute", help="Generate execution pack artifacts from plan.json")
    execute_parser.add_argument("--plan", required=True)
    execute_parser.add_argument("--output-dir")
    execute_parser.set_defaults(func=_execute_command)

    verify_parser = subparsers.add_parser("verify", help="Score execution evidence against the plan rubric")
    verify_parser.add_argument("--plan", required=True)
    verify_parser.add_argument("--execution-manifest")
    verify_parser.add_argument("--browser-evidence")
    verify_parser.add_argument("--output-dir")
    verify_parser.set_defaults(func=_verify_command)

    agent_codex_parser = subparsers.add_parser("agent-codex", help="Run deterministic planning and explain it through the configured Codex CLI")
    _add_agent_args(agent_codex_parser)
    agent_codex_parser.add_argument("--codex-path")
    agent_codex_parser.set_defaults(func=_agent_codex_command)

    agent_groq_parser = subparsers.add_parser("agent-groq", help="Run deterministic planning and explain it through Groq")
    _add_agent_args(agent_groq_parser)
    agent_groq_parser.add_argument("--groq-base-url")
    agent_groq_parser.set_defaults(func=_agent_groq_command)

    doctor_parser = subparsers.add_parser("doctor", help="Validate provider configuration and availability")
    doctor_parser.add_argument("--config")
    doctor_parser.add_argument("--model")
    doctor_parser.add_argument("--timeout", type=int)
    doctor_parser.add_argument("--codex-path")
    doctor_parser.add_argument("--groq-base-url")
    doctor_parser.set_defaults(func=_doctor_command)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
