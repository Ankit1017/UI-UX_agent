# Planner Contract

## Core artifacts

- `plan.json`: deterministic source of truth for planning decisions
- `plan.md`: concise summary of the plan
- `agent-context.json`: exact provider prompt payload prepared from the deterministic plan
- `provider-run.json`: provider execution metadata, configuration mode, timing, and error details
- `agent-response.json`: normalized provider response when an agent run succeeds
- `agent-response.md`: human-readable explanation and next actions from the provider layer
- `execute-pack.json`: implementation-oriented derivative of `plan.json`
- `execute-pack.md`: concise execution summary
- `execution-manifest.template.json`: contract for execution evidence
- `browser-evidence.template.json`: contract for browser evidence
- `verify-report.json`: deterministic verification result
- `verify-report.md`: concise verification summary

## Stage expectations

### Plan

The planner must produce:

- normalized brief
- target page metadata
- design system recommendation
- layout blueprint
- component inventory
- token recommendations
- motion rules
- accessibility targets
- responsiveness targets
- verification plan
- decision trace

### Agent Explain

Agentic commands must:

- run deterministic planning first
- preserve `plan.json` unchanged as the planning source of truth
- build `agent-context.json` from the deterministic plan
- store provider execution details in `provider-run.json`
- write normalized explanation artifacts beside the plan

Provider responsibilities are limited to:

- explaining why the deterministic plan fits
- suggesting useful resources or clarifying inputs
- translating the plan into clearer implementation guidance
- surfacing cautions and next actions

Provider output must not mutate the deterministic planning baseline.

### Execute

The executor should consume `plan.json` and map it to code or implementation artifacts without changing the planning schema.

### Verify

Verification should read:

- `plan.json`
- an execution manifest populated from the template
- optional browser evidence populated from the template

Critical checks currently include:

- `color_contrast`
- `keyboard_navigation`
- `focus_visible`
- `reduced_motion`
- `no_horizontal_scroll`

## Wrapper

Use the skill wrapper:

```bash
python skills/deterministic-uiux-planner/scripts/run_planner.py <subcommand> ...
```

The wrapper inserts the repo `src/` directory into `sys.path`, so the package does not need to be installed first.

Supported subcommands:

- `plan`
- `agent-codex`
- `agent-groq`
- `execute`
- `verify`
- `doctor`
