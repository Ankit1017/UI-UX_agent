# Deterministic UI/UX Skill Creator

This project gives you a deterministic UI/UX planning workflow with optional LLM-assisted explanation on top.

It is built around one rule:

- the deterministic planner is the source of truth
- LLM providers help explain, interpret, and suggest next actions
- LLM providers do not replace the baseline plan

You can use it from:

- the repo CLI: [scripts/deterministic_uiux.py](/d:/projects/start_up/skill_creator/scripts/deterministic_uiux.py)
- the skill wrapper: [run_planner.py](/d:/projects/start_up/skill_creator/skills/deterministic-uiux-planner/scripts/run_planner.py)

## What It Can Do

Today the project supports six commands:

- `plan`: generate a deterministic UI/UX plan
- `agent-codex`: generate the deterministic plan, then ask Codex to explain it
- `agent-groq`: generate the deterministic plan, then ask Groq to explain it
- `execute`: derive an implementation pack from `plan.json`
- `verify`: score implementation evidence against the plan
- `doctor`: validate provider setup

## Project Model

The workflow is:

1. `plan`
2. optional `agent-codex` or `agent-groq`
3. `execute`
4. `verify`

The important boundary is:

- `plan.json` stays deterministic
- `agent-response.json` is an explanation layer
- `execute-pack.json` is an implementation contract
- `verify-report.json` is a deterministic score/result

## Setup

### 1. Run from the repo

From the repo root:

```bash
python scripts/deterministic_uiux.py --help
```

Or through the skill wrapper:

```bash
python skills/deterministic-uiux-planner/scripts/run_planner.py --help
```

The skill wrapper is useful when Codex should call the tool using the stable skill path.

### 2. Configure providers

Local non-secret defaults live in [deterministic-uiux.config.json](/d:/projects/start_up/skill_creator/deterministic-uiux.config.json).

Config resolution order is:

1. CLI flags
2. environment variables
3. `deterministic-uiux.config.json`

#### Codex provider

Set the Codex executable path with either:

- CLI flag: `--codex-path`
- env var: `DETERMINISTIC_UIUX_CODEX_PATH`
- config file: `providers.codex.path`

Optional Codex settings:

- `DETERMINISTIC_UIUX_CODEX_MODEL`
- `DETERMINISTIC_UIUX_CODEX_TIMEOUT`

Example PowerShell setup:

```powershell
$env:DETERMINISTIC_UIUX_CODEX_PATH="C:\path\to\codex.exe"
$env:DETERMINISTIC_UIUX_CODEX_MODEL="gpt-5.4"
```

#### Groq provider

Set the Groq API key:

```powershell
$env:GROQ_API_KEY="your-key"
```

Optional Groq settings:

- `DETERMINISTIC_UIUX_GROQ_MODEL`
- `DETERMINISTIC_UIUX_GROQ_TIMEOUT`
- `DETERMINISTIC_UIUX_GROQ_BASE_URL`

### 3. Validate setup

Run:

```bash
python scripts/deterministic_uiux.py doctor
```

If no provider is configured, `doctor` prints a JSON status report and exits with code `1`.

## End-to-End Usage

### Flow A: Deterministic planning only

Use this when you want a stable UI/UX plan without any LLM step.

```bash
python scripts/deterministic_uiux.py plan ^
  --brief "Design a professional landing page for a B2B SaaS analytics platform with clear CTAs and trust signals" ^
  --output-dir runs
```

Output:

- `runs/<run-id>/plan.json`
- `runs/<run-id>/plan.md`

Use `plan.json` as the authoritative artifact.

### Flow B: Deterministic plan plus Codex explanation

Use this when you want Codex to explain why the plan fits, suggest better resources, and propose next steps.

```bash
python scripts/deterministic_uiux.py agent-codex ^
  --brief "Design a pricing page for a developer API platform with clearer plan comparisons and FAQs" ^
  --output-dir runs
```

Optional flags:

- `--model`
- `--system-prompt-file`
- `--explain-depth concise|balanced|deep`
- `--timeout`
- `--config`
- `--codex-path`

Output:

- `plan.json`
- `plan.md`
- `agent-context.json`
- `provider-run.json`
- `agent-response.json`
- `agent-response.md`

### Flow C: Deterministic plan plus Groq explanation

Use this when you want the same deterministic planning flow but with Groq as the explainer.

```bash
python scripts/deterministic_uiux.py agent-groq ^
  --brief "Redesign the pricing page for our developer API platform with clearer tiers and FAQs" ^
  --output-dir runs
```

Optional flags:

- `--model`
- `--system-prompt-file`
- `--explain-depth concise|balanced|deep`
- `--timeout`
- `--config`
- `--groq-base-url`

### Flow D: Generate implementation scaffolding

After planning, generate the execution pack:

```bash
python scripts/deterministic_uiux.py execute --plan runs/<run-id>/plan.json
```

Output:

- `execute-pack.json`
- `execute-pack.md`
- `execution-manifest.template.json`
- `browser-evidence.template.json`

This stage does not generate app code yet. It generates the implementation contract and templates for the next step.

### Flow E: Verify implementation evidence

After implementation, populate the execution manifest and optional browser evidence, then run:

```bash
python scripts/deterministic_uiux.py verify ^
  --plan runs/<run-id>/plan.json ^
  --execution-manifest runs/<run-id>/execution-manifest.json ^
  --browser-evidence runs/<run-id>/browser-evidence.json
```

Output:

- `verify-report.json`
- `verify-report.md`

## Supported Inputs

Planning and agent commands support:

- `--brief`
- `--brief-file`
- `--product-name`
- `--page-type`
- `--target-stack`
- `--url`
- `--url-title`
- `--url-summary`
- repeated `--reference-note`
- `--reference-notes-file`
- repeated `--screenshot`
- `--output-dir`

Example with richer inputs:

```bash
python scripts/deterministic_uiux.py plan ^
  --brief "Redesign the pricing page for our developer API platform" ^
  --url "https://example.com/pricing" ^
  --url-title "Pricing" ^
  --reference-note "Current plan cards feel crowded on mobile" ^
  --reference-note "The FAQ section is buried too low" ^
  --screenshot fixtures/dashboard-reference.png ^
  --output-dir runs
```

## Artifact Guide

### `plan.json`

Contains the deterministic planning baseline, including:

- normalized brief
- page type
- design system recommendation
- layout blueprint
- component inventory
- token recommendations
- motion rules
- accessibility targets
- responsiveness targets
- verification plan
- decision trace

### `agent-context.json`

Contains the exact prompt payload that was prepared for the provider. This makes the agent run inspectable and reproducible.

### `provider-run.json`

Contains provider execution metadata, such as:

- provider
- model
- timeout
- command or API mode
- success or failure
- timestamps
- error details

### `agent-response.json`

Contains normalized provider output:

- explanation summary
- recommended resources
- implementation interpretation
- cautions
- next actions

### `execute-pack.json`

Contains the implementation-facing interpretation of the deterministic plan.

### `verify-report.json`

Contains the deterministic verification result and score breakdown.

## Using It With Codex

If you want Codex itself to drive the workflow, use the skill wrapper path:

```bash
python skills/deterministic-uiux-planner/scripts/run_planner.py agent-codex --brief "Design a dashboard for operations leaders" --output-dir runs
```

That path is stable and intentionally designed so Codex can call it directly from the skill.

## Recommended Real-World Workflow

For best results:

1. Run `doctor`
2. Run `plan` first on the raw brief
3. Review `plan.md` and `plan.json`
4. If you want an explanation layer, run `agent-codex` or `agent-groq`
5. Use `execute` to create implementation scaffolding
6. Build the UI
7. Fill in execution evidence
8. Run `verify`

## Troubleshooting

### `doctor` says Codex is unavailable

Most likely:

- `DETERMINISTIC_UIUX_CODEX_PATH` is not set
- config file does not contain a valid `providers.codex.path`
- the configured path does not point to a real executable

### `doctor` says Groq is unavailable

Most likely:

- `GROQ_API_KEY` is missing
- the base URL is empty or overridden incorrectly

### Agent command failed but plan artifacts still exist

That is expected behavior. The deterministic plan is written first, then the provider is called.

If the provider fails, you should still see:

- `plan.json`
- `plan.md`
- `agent-context.json`
- `provider-run.json`
- `agent-response.json`
- `agent-response.md`

Use `provider-run.json` to see the exact failure.

### I want deterministic planning only

Use `plan` and ignore `agent-codex` and `agent-groq`.

### I want a fully autonomous execute and verify agent

That is not fully implemented yet. The current agentic layer is focused on `plan + explain`. `execute` and `verify` remain contract-driven and deterministic.

## Key References

- Skill instructions: [SKILL.md](/d:/projects/start_up/skill_creator/skills/deterministic-uiux-planner/SKILL.md)
- Artifact contract: [planner-contract.md](/d:/projects/start_up/skill_creator/skills/deterministic-uiux-planner/references/planner-contract.md)
- Repo wrapper: [deterministic_uiux.py](/d:/projects/start_up/skill_creator/scripts/deterministic_uiux.py)
- Skill wrapper: [run_planner.py](/d:/projects/start_up/skill_creator/skills/deterministic-uiux-planner/scripts/run_planner.py)
