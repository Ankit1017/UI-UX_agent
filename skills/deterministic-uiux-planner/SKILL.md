---
name: deterministic-uiux-planner
description: Deterministic web UI/UX planning skill for turning a product brief, optional URL context, and optional screenshot/reference notes into a structured `plan.json` plus `plan.md`. Use when Codex needs a reproducible UI/UX plan for landing pages, dashboards, pricing pages, or portfolios, and when the design system, layout blueprint, component inventory, tokens, and verification checklist should come from local scripts rather than improvised reasoning.
---

# Deterministic UI/UX Planner

Use the repo planner first. Do not manually invent the design system, page blueprint, component list, or verification checklist when the planner can produce them. When the user wants LLM-assisted reasoning, the deterministic plan still comes first and the provider response must remain an explanation layer on top of it.

## Workflow

1. Collect the user brief and any optional context:
   - brief text
   - optional URL, title, or page summary
   - optional screenshot paths
   - optional reference notes
2. Run the wrapper script from this skill for deterministic planning:

```bash
python skills/deterministic-uiux-planner/scripts/run_planner.py plan --brief "Design a professional landing page for a B2B SaaS analytics platform" --output-dir runs
```

3. Read the generated artifacts in `runs/<run-id>/`:
   - `plan.json` is the source of truth
   - `plan.md` is the human-readable summary
4. If the user wants Codex reasoning layered on top of the deterministic plan, use:

```bash
python skills/deterministic-uiux-planner/scripts/run_planner.py agent-codex --brief "Design a professional landing page for a B2B SaaS analytics platform" --output-dir runs
```

This writes:
- `plan.json`
- `plan.md`
- `agent-context.json`
- `provider-run.json`
- `agent-response.json` when the provider succeeds
- `agent-response.md`

5. If the user wants Groq reasoning layered on top of the deterministic plan, use:

```bash
python skills/deterministic-uiux-planner/scripts/run_planner.py agent-groq --brief "Design a professional landing page for a B2B SaaS analytics platform" --output-dir runs
```

6. If the user wants implementation guidance, generate the execution pack:

```bash
python skills/deterministic-uiux-planner/scripts/run_planner.py execute --plan runs/<run-id>/plan.json
```

7. If the user has implementation evidence and wants scoring, run verification:

```bash
python skills/deterministic-uiux-planner/scripts/run_planner.py verify --plan runs/<run-id>/plan.json --execution-manifest runs/<run-id>/execution-manifest.json --browser-evidence runs/<run-id>/browser-evidence.json
```

8. If the user wants to validate provider setup first, run:

```bash
python skills/deterministic-uiux-planner/scripts/run_planner.py doctor
```

## Rules

- Treat `plan.json` as authoritative and deterministic.
- Prefer passing user context into the planner over paraphrasing it manually.
- Keep the repo-local dataset and rule packs as the decision source.
- Only explain or refine the generated plan after reading the artifacts.
- `agent-codex` and `agent-groq` must not overwrite deterministic planning fields.
- Use provider output to explain tradeoffs, suggest resources, and propose next actions, not to replace the baseline plan.
- When the user asks for execution or verification help, use the existing contracts rather than inventing new file shapes.

## Inputs

Supported planning inputs:

- `--brief` or `--brief-file`
- `--product-name`
- `--page-type`
- `--url`, `--url-title`, `--url-summary`
- repeated `--reference-note`
- repeated `--screenshot`

Agent-specific options:

- `--model`
- `--system-prompt-file`
- `--explain-depth`
- `--timeout`
- `--config`
- `--codex-path` for `agent-codex`
- `--groq-base-url` for `agent-groq`

## References

- Read the repo-level end-to-end guide in [README.md](/d:/projects/start_up/skill_creator/README.md) for setup, provider config, workflows, artifacts, and troubleshooting.
- Read `references/planner-contract.md` for artifact formats and stage handoffs.
