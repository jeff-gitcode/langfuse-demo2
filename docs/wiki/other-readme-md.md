# Other — README.md

`README.md` is the top-level documentation entrypoint for the **Data Flywheel POC — Trace + LLM-as-Judge + Attribution + Regression on Langfuse**. It is a static Markdown module: it defines no classes, functions, imports, or runtime entrypoints. Its role is to orient developers, document the POC’s architecture and commands, link the supporting documentation set, and record observed verification evidence.

The POC itself is a deterministic, offline-first implementation of the data flywheel described in [《数据飞轮：用 Trace 与 LLM-as-Judge，让 Agent 自己越转越准》](https://mp.weixin.qq.com/s/zsxOB8IerWKcSRH23w5XQg). It uses a synthetic HR admin assistant (“行政小助手”: 开证明 / 查班车) and a real local Langfuse instance for trace and score storage.

Repository: [github.com/jeff-gitcode/langfuse-demo2](https://github.com/jeff-gitcode/langfuse-demo2).

## Purpose

`README.md` serves five developer-facing purposes:

1. **Project identity and navigation** — links the repository, changelog, requirements, build contract, traceability, evidence, runbook, calibration notes, training docs, prompts, specs, probes, and test matrix.
2. **Article-to-implementation mapping** — explains how each article stage is implemented in this POC.
3. **Executable quick start and recipes** — provides exact `uv`, `pytest`, `bash`, and `python` commands for running the assistant, reproducing failures, verifying Langfuse, running the pipeline, and generating fixes/regressions.
4. **Configuration contract** — documents environment variables and CLI arguments such as `AGENT_VARIANT`, `--variant`, `--fault`, `DEMO_FAULT`, `JUDGE_MODE`, `LANGFUSE_TRACING_ENABLED`, and `RETRIEVAL_TOP_K`.
5. **Verification ledger and scope boundary** — records observed local and hosted CI results, and explicitly separates synthetic POC evidence from unverified production metrics.

There are no internal calls, outgoing calls, incoming calls, or detected execution flows for `README.md`. All relationships to the rest of the codebase are documentation references and command recipes, not Python imports or runtime calls.

## How it works

As a documentation module, `README.md` works by describing the POC’s runtime flow and pointing developers to the concrete code, data, scripts, and docs that implement it.

The runtime architecture described by the README is:

- Scenario turns enter the HR assistant pipeline in `src/flywheel/app.py` via `run_target`, following `route → slots → retrieve → generate`.
- Each turn records `route`, `slots`, `retrieve`, and `generate` steps with input/output/metadata. The README labels this trace stage `TraceCollector`; when `LANGFUSE_TRACING_ENABLED=1`, nested Langfuse spans and scores are emitted to Langfuse 4.101.0.
- `src/flywheel/judge.py` implements LLM-as-Judge scoring for `faithfulness` and `intent_accuracy` on a 1–5 scale with one-sentence reasons. Offline mode uses a deterministic rubric (`JUDGE_MODE=rubric`); optional live judging uses OpenCode (`JUDGE_MODE=llm`).
- `src/flywheel/attribution.py` classifies failing traces into `routing_error`, `retrieval_miss`, `slot_stuck`, or `prompt_ambiguity`, with evidence and remediation.
- The `baseline` variant reproduces the article’s four bugs; the `fixed` variant applies all four remediations.
- `src/flywheel/compare.py` performs regression comparison to prove no old case regressed.
- `scripts/pipeline.py` chains suite → flywheel → fixes → calibration → regression and prints `== pipeline passed ==`.

## Article-to-POC mapping

| Article stage | POC implementation documented in README |
|---|---|
| 采集 Trace | Every turn records `route` → `slots` → `retrieve` → `generate` steps with input/output/metadata; emitted as nested Langfuse spans when tracing is on. |
| LLM-as-Judge | `faithfulness` and `intent_accuracy` scored 1–5 with one-sentence reasons; deterministic rubric mode offline, optional live OpenCode judge (`JUDGE_MODE=llm`). |
| 根因归因 | Failing traces classified as `routing_error`, `retrieval_miss`, `slot_stuck`, or `prompt_ambiguity` with evidence and remediation. |
| 进化闭环 | `baseline` variant reproduces the article’s four bugs; `fixed` variant applies all four remediations; regression compare proves no old case regressed. |
| 效果口径 | Flywheel report separates design parameters from effect metrics (pass rate, avg scores, bad-case recurrence) and lists unverified production metrics. |
| Langfuse dataset/experiment | Scenarios pushed as dataset `hr-admin-flywheel`; fixed variant run as a Langfuse experiment with per-item evaluations; judge prompt stored as `hr-admin-judge`. |
| Auto regression | `scripts/auto_add_regression.py` validates an observed bad case (baseline fails, fixed passes) and appends it to `data/auto_scenarios.json` (S16 added this way). |
| Fix proposals | `scripts/propose_fix.py` turns baseline bad cases + attribution into `fix_proposals.md` and regression candidates. |

## Documentation map

`README.md` is the hub for the repository’s documentation set.

| Area | README pointers | Role |
|---|---|---|
| Core governance | `CHANGELOG.md`, `docs/input-requirements.md`, `docs/build-contract.md`, `docs/traceability.md` | Change history, source requirements, build contract, and requirement traceability. |
| Evidence and verification | `docs/evidence.md`, `docs/gate-report.md`, `docs/verification.md`, `docs/demo-runbook.md` | Evidence index, gate report, verification notes, and demo runbook. |
| Judge and comparison | `docs/calibration.md`, `docs/gap-analysis.md`, `docs/framework-notes.md`, `docs/lessons-learned.md` | Judge calibration, comparison against `ai-playwright-demo`, framework notes, and lessons learned. |
| Training docs | `docs/01-overview.md` through `docs/11-quality-checklist.md` | Structured 01–11 training sequence: Overview, Prerequisites, Architecture, Installation, Quick Start, How It Works, Scenarios, Configuration, Evidence, Limits, Quality Checklist. |
| Reusable prompts | `prompts/` | 7 adopted prompt files: `build-poc-from-scratch.md`, `generate-docs.md`, `generate-system-architecture.md`, `generate-user-journey-e2e-plan.md`, `implement-user-journey-e2e-playwright.md`, `record-user-journey-video-evidence.md`, `reuse-poc-template.md`. |
| Architecture and specs | `docs/system-architecture.md`, `docs/poc-plan.md`, `docs/current-state-spec.md`, `docs/target-state-spec.md` | System architecture, POC plan, current-state spec, and target-state spec. |
| Probes and implementation | `docs/runtime-probe.md`, `docs/live-model-probe.md`, `docs/implementation-prompt.md` | Runtime probe notes, live-model probe notes, and implementation prompt. |
| Acceptance and test matrix | `docs/user-journeys/README.md`, `docs/acceptance-criteria/README.md`, `docs/test-matrix/traceability.md` | User journeys, acceptance criteria, and test matrix traceability. |
| Template pack reference | `docs/pack/rebuild-from-scratch.md`, `docs/pack/template-adoption-guide.md`, `docs/pack/poc-build-prompt.md` | Upstream pack copies kept for reference. |

## Connections to the rest of the codebase

The README does not execute code. It connects to the codebase by naming the paths, commands, environment variables, and observed outputs that developers use to operate and extend the POC.

```mermaid
flowchart LR
    R[README.md] --> D[docs/]
    R --> S[scripts/]
    R --> C[src/flywheel/]
    R --> E[evals/]
    R --> T[tests/]
    R --> DA[data/]
    R --> P[prompts/]
    S --> C
    S --> E
```

This is a documentation-reference map, not a runtime call graph.

### Code and data paths referenced by README

| Path | Purpose |
|---|---|
| `src/flywheel/app.py` | Target pipeline `run_target` (`route → slots → retrieve → generate`) + trace. |
| `src/flywheel/router.py` / `slots.py` / `tools.py` | Intent router, slot filling + state, deterministic retrieval + alias map. |
| `src/flywheel/judge.py` / `attribution.py` | LLM-as-Judge (rubric + live) and four-class root-cause attribution. |
| `src/flywheel/observability.py` | Langfuse span/score emission and trace fetch. |
| `src/flywheel/config.py` / `faults.py` / `compare.py` | Settings/fixes, fault registry, regression compare. |
| `evals/` | 16 scenarios (S1–S16 incl. auto-added S16), adapter seam, deterministic checks, runner, flywheel. |
| `tests/` | Offline unit tests (router, slots, tools, app, judge, attribution, flywheel, compare, config). |
| `scripts/` | One-command gate, probe, suite export, flywheel report, fix proposals, judge calibration, labeling queue, auto regression, regression demo, Langfuse verify/sync/experiment. |
| `data/knowledge/`, `data/archive/`, `data/judge_calibration.json` | Synthetic handbook, latest timetable, archived stale timetable, calibration fixture. |
| `data/observed_bad_cases.json`, `data/auto_scenarios.json`, `data/human_labeling_template.json` | Observed bad-case intake, validated auto-added regression cases (S16), real-label fixture template. |
| `docs/` | Requirements, build contract, traceability, system architecture, UJ/AC/test matrix, calibration, evidence, gate report, verification, runbook, gap analysis, framework notes, lessons learned, training docs 01–11, upstream pack copies. |
| `prompts/` | 7 reusable prompts adopted from the pack, with external pack paths annotated. |
| `.claude/commands/`, `.opencode/commands/` | Adopted slash commands (`build-poc-from-scratch.md`, `reuse-poc-template.md`) adapted to pack location. |
| `skills/data-flywheel/` | Repo-local skill for extending the target/flywheel/judge/regression workflow. |
| `scripts/pipeline.py` | Single-entry pipeline: suite → flywheel → fixes → calibration → regression; prints `== pipeline passed ==`. |

## Command recipes

The README’s command recipes are the practical bridge from documentation to executable modules. They invoke CLI entrypoints and scripts; they are not Python API calls from `README.md`.

### Quick start

```bash
uv sync
uv run python -m flywheel "明天研发园到总部的班车几点"
LANGFUSE_TRACING_ENABLED=0 uv run pytest -q
LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh
```

### Reproduce article failures and fixes

```bash
# baseline: 14/16 scenarios fail the judge across four root causes
uv run python scripts/run_flywheel.py --out-dir results/flywheel
cat results/flywheel/report.md

# reproduce one article failure directly
uv run python -m flywheel "我明天去总部开会，几点有车" --variant baseline   # -> 已为您提交在职证明申请。
uv run python -m flywheel "我明天去总部开会，几点有车"                      # -> 8:00、9:00、13:30、18:30

# multi-turn slot bug vs fix
uv run python -m flywheel --turns "开个收入证明，签证用||签证啊" --variant baseline
uv run python -m flywheel --turns "开个收入证明，签证用||签证啊"
```

### Live Langfuse verification

Requires `.env` with working keys and a running Langfuse server:

```bash
uv run python scripts/verify_langfuse.py
uv run python scripts/calibrate_judge.py --mode llm --out results/live/calibration_llm.json
uv run python scripts/compare_judges.py --out-dir results/live
uv run python scripts/sync_langfuse.py --out results/live/langfuse_sync.json   # prompt + dataset + experiment
```

### Single-entry pipeline

```bash
uv run python scripts/pipeline.py --out-dir results/pipeline   # observed: == pipeline passed == (7 sub-steps, ~10s)
```

### Fix proposals and auto-regression

```bash
uv run python scripts/propose_fix.py --report results/final/flywheel/baseline.json
uv run python scripts/auto_add_regression.py     # validates observed bad cases before appending
```

### Probe and gate

```bash
uv run python scripts/probe_target.py
RESULTS_DIR=results/final bash scripts/run_evals.sh
```

## Configuration contract

| Env / arg | Values | Effect |
|---|---|---|
| `AGENT_VARIANT` / `--variant` | `fixed` (default), `baseline` | `baseline` reproduces the four article failures. |
| `fault` (`run_target(..., fault=...)`, `--fault`, `DEMO_FAULT`) | `router_misroute`, `retrieval_miss`, `slot_stuck`, `prompt_ambiguity`, `wrong_answer` | Reintroduce one specific root cause / negative control. |
| `JUDGE_MODE` | `rubric` (default), `llm` | Deterministic rubric vs live OpenCode judge. |
| `LANGFUSE_TRACING_ENABLED` | `0` (default), `1` | Emit real traces/scores; offline gate forces `0`. |
| `RETRIEVAL_TOP_K` | default `5` | Fixed-variant retrieval depth. |

`RESULTS_DIR` is used in the README’s gate command to select the output directory, for example `RESULTS_DIR=results/final bash scripts/run_evals.sh`.

## Observed verification ledger

Environment recorded in README: Linux/WSL2, Python 3.14.4, uv 0.11.7, pytest 9.2.0, Langfuse server 4.101.0 at `http://localhost:3000`.

| Check | Observed result |
|---|---|
| `uv run pytest -q` | `112 passed`; exit 0. |
| `uv run python scripts/probe_target.py` | `target probe: 4/4 checks passed`; exit 0. |
| `RESULTS_DIR=results/final bash scripts/run_evals.sh` | exit 0; `== all demo gates passed ==`; suite `16/16`. |
| Flywheel baseline → fixed | baseline `2/16` passed, 14 bad cases (routing 1, retrieval 5, slot 6, prompt 2); fixed `16/16` passed. |
| Judge calibration (30 synthetic labeled samples) | rubric: exact `1.0`; live judge v3: exact `0.9667` (29/30), 0 errors. |
| Compare baseline vs faulted (`retrieval_miss`) | exit 1; `6 scenario(s) regressed`. |
| Compare baseline vs reverted | exit 0; `OK: no regression`. |
| Live Langfuse verify (`scripts/verify_langfuse.py`) | 16/16 traces confirmed (4 spans + 3 scores each). |
| Langfuse prompt/dataset/experiment (`scripts/sync_langfuse.py`) | prompt `hr-admin-judge` v1, dataset `hr-admin-flywheel` 16 items, experiment 16/16 passed. |
| Pipeline (`scripts/pipeline.py`) | `== pipeline passed ==`; suite/flywheel/fixes/calibration/regression all ok. |
| Markdown check (`scripts/check_markdown.py`) | 45 files checked, 3 `docs/pack/` copies skipped, 0 problems. |
| Hosted CI (GitHub Actions) | run `53126872624` on `252e41a`: success (`offline` job: sync, 112-test gate, probe, markdown); earlier `53125467597` on `185c885`. |
| Live-LLM regression compare (`--judge-mode llm`) | baseline 16/16, faulted 10/16 (6 regressed, compare exit 1), reverted 16/16 (exit 0). |
| Live LLM judge calibration (`scripts/calibrate_judge.py --mode llm`) | prompt v3 + label reviews (C7/C26/C29): exact 0.9667 (29/30), 0 errors; residual C12 documented. |
| Rubric vs live LLM judge (`scripts/compare_judges.py`) | 32/32 runs exact agreement; baseline 2 vs 2 passed, fixed 16 vs 16. |

## Scope and limits declared by README

- Deterministic local POC; synthetic data only. The live LLM judge is optional and not part of the offline gate.
- The article’s production 口径 — 100 human-annotated judge samples, 300 real utterances, two-week windows — is **NOT VERIFIED** here. This POC uses 16 synthetic scenarios (one auto-ingested observed case) and 30 synthetic calibration samples (model-authored labels pending human review); a labeling queue/template is provided for real labels.
- UI, browser E2E, report, video, and GIF layers are omitted and recorded as not applicable.
- Hosted GitHub Actions CI is verified on `jeff-gitcode/langfuse-demo2` (runs `53126872624` on `252e41a`, `53125467597` on `185c885`).

## Maintenance notes

- Keep the README’s observed results tied to exact commands and environment details. Do not promote synthetic POC metrics to production metrics.
- When adding scripts, docs, prompts, or data fixtures, update the relevant link group and the **Structure** table.
- When adding a fault or variant, update the **Keywords, variants, faults** table and the corresponding references in `src/flywheel/faults.py` and `src/flywheel/config.py`.
- When changing Langfuse prompt, dataset, or experiment names, update `scripts/sync_langfuse.py` references and the README sections that cite `hr-admin-judge` and `hr-admin-flywheel`.
- When adding auto-regression cases, preserve the validation rule documented for `scripts/auto_add_regression.py`: baseline must fail and fixed must pass before appending to `data/auto_scenarios.json`.
- When changing judge rubric or live judge prompts, update calibration docs and `data/judge_calibration.json`, then refresh the calibration and comparison rows in the verification ledger.
- Validate Markdown changes with `scripts/check_markdown.py` and the offline gate (`LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh`).
