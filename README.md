# Data Flywheel POC — Trace + LLM-as-Judge + Attribution + Regression on Langfuse

A deterministic, offline-first POC implementing the data flywheel described in the source article
Data Flywheel: Using Trace and LLM-as-Judge to Make Agents More Accurate (source link intentionally omitted),
using a synthetic HR admin assistant (certificates / shuttle lookup) as the target and a real
local Langfuse instance for trace and score storage.

- **Repository:** [github.com/jeff-gitcode/langfuse-demo2](https://github.com/jeff-gitcode/langfuse-demo2) — hosted CI verified (runs `53142076396` on `89c6bb8` (English), `53133867976` on `c651fa0`, `53129458947`, `53126872624`, `53125467597`).
- **Changelog:** [`CHANGELOG.md`](CHANGELOG.md) · **Generated wiki:** [`docs/wiki/README.md`](docs/wiki/README.md)
- **Source requirements:** [`docs/input-requirements.md`](docs/input-requirements.md)
- **Build contract:** [`docs/build-contract.md`](docs/build-contract.md)
- **Traceability:** [`docs/traceability.md`](docs/traceability.md)
- **Evidence:** [`docs/evidence.md`](docs/evidence.md) · [`docs/gate-report.md`](docs/gate-report.md) · [`docs/verification.md`](docs/verification.md)
- **Runbook:** [`docs/demo-runbook.md`](docs/demo-runbook.md)
- **Judge calibration:** [`docs/calibration.md`](docs/calibration.md)
- **Gap analysis vs `ai-playwright-demo`:** [`docs/gap-analysis.md`](docs/gap-analysis.md) · **NOT VERIFIED fix plan:** [`docs/not-verified-fix-plan.md`](docs/not-verified-fix-plan.md) · **Framework notes:** [`docs/framework-notes.md`](docs/framework-notes.md) · **Lessons learned:** [`docs/lessons-learned.md`](docs/lessons-learned.md) · **Experience notes:** [`docs/experience.md`](docs/experience.md)
- **Training docs:** [01 Overview](docs/01-overview.md) · [02 Prerequisites](docs/02-prerequisites.md) · [03 Architecture](docs/03-architecture.md) · [04 Installation](docs/04-installation.md) · [05 Quick Start](docs/05-quick-start.md) · [06 How It Works](docs/06-how-it-works.md) · [07 Scenarios](docs/07-scenarios.md) · [08 Configuration](docs/08-configuration.md) · [09 Evidence](docs/09-evidence.md) · [10 Limits](docs/10-limits.md) · [11 Quality Checklist](docs/11-quality-checklist.md)
- **Reusable prompts (adopted from pack, 7 files):** [`prompts/`](prompts/) — `build-poc-from-scratch.md`, `generate-docs.md`, `generate-system-architecture.md`, `generate-user-journey-e2e-plan.md`, `implement-user-journey-e2e-playwright.md`, `record-user-journey-video-evidence.md`, `reuse-poc-template.md`
- **System architecture:** [`docs/system-architecture.md`](docs/system-architecture.md) · **Plan:** [`docs/poc-plan.md`](docs/poc-plan.md) · **Specs:** [`docs/current-state-spec.md`](docs/current-state-spec.md) · [`docs/target-state-spec.md`](docs/target-state-spec.md)
- **Probes:** [`docs/runtime-probe.md`](docs/runtime-probe.md) · [`docs/live-model-probe.md`](docs/live-model-probe.md) · **Implementation prompt:** [`docs/implementation-prompt.md`](docs/implementation-prompt.md)
- **User journeys / acceptance criteria / test matrix:** [`docs/user-journeys/README.md`](docs/user-journeys/README.md) · [`docs/acceptance-criteria/README.md`](docs/acceptance-criteria/README.md) · [`docs/test-matrix/traceability.md`](docs/test-matrix/traceability.md)
- **Template pack (reference):** `docs/pack/rebuild-from-scratch.md`, `docs/pack/template-adoption-guide.md`, `docs/pack/poc-build-prompt.md`

## What this POC demonstrates

| Article stage | POC implementation |
|---|---|
| Collect Trace | Every turn records `route` → `slots` → `retrieve` → `generate` steps (input/output/metadata); emitted as nested Langfuse spans when tracing is on. |
| LLM-as-Judge | `faithfulness` and `intent_accuracy` scored 1–5 with one-sentence reasons; deterministic rubric mode offline, optional live OpenCode judge (`JUDGE_MODE=llm`). |
| Root-cause attribution | Failing traces classified as `routing_error`, `retrieval_miss`, `slot_stuck`, or `prompt_ambiguity` with evidence and remediation. |
| Evolution loop | `baseline` variant reproduces the article's four bugs; `fixed` variant applies all four remediations; regression compare proves no old case regressed. |
| Effect definitions | Flywheel report separates design parameters from effect metrics (pass rate, avg scores, bad-case recurrence) and lists unverified production metrics. |
| Langfuse dataset/experiment | Scenarios pushed as dataset `hr-admin-flywheel`; fixed variant run as a Langfuse experiment with per-item evaluations; judge prompt stored as `hr-admin-judge`. |
| Auto regression | `scripts/auto_add_regression.py` validates an observed bad case (baseline fails, fixed passes) and appends it to `data/auto_scenarios.json` (S16 added this way). |
| Fix proposals | `scripts/propose_fix.py` turns baseline bad cases + attribution into `fix_proposals.md` and regression candidates. |

## Architecture

```mermaid
flowchart LR
    S[Scenario turns] --> A[HR assistant<br/>route -> slots -> retrieve -> generate]
    A --> T[TraceCollector]
    T -->|LANGFUSE_TRACING_ENABLED=1| LF[(Langfuse 4.101.0<br/>traces + scores)]
    A --> J[LLM-as-Judge<br/>faithfulness / intent_accuracy]
    J --> AT[Root-cause attribution]
    AT --> F[Fixed variant]
    F --> R[Regression compare]
    R --> G[One-command gate]
```

## Quick start

```bash
uv sync
uv run python -m flywheel "What time is the shuttle from R&D Park to Headquarters tomorrow?"
LANGFUSE_TRACING_ENABLED=0 uv run pytest -q
LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh
```

Show the article's failures and the fixes:

```bash
# baseline: 14/16 scenarios fail the judge across four root causes
uv run python scripts/run_flywheel.py --out-dir results/flywheel
cat results/flywheel/report.md

# reproduce one article failure directly
uv run python -m flywheel "I'm going to Headquarters tomorrow, what time is there a ride?" --variant baseline   # -> Your employment certificate application has been submitted.
uv run python -m flywheel "I'm going to Headquarters tomorrow, what time is there a ride?"                      # -> 8:00、9:00、13:30、18:30

# multi-turn slot bug vs fix
uv run python -m flywheel --turns "I need an income certificate for a visa||For a visa" --variant baseline
uv run python -m flywheel --turns "I need an income certificate for a visa||For a visa"
```

Live Langfuse verification (requires `.env` with working keys; server running):

```bash
uv run python scripts/verify_langfuse.py
uv run python scripts/calibrate_judge.py --mode llm --out results/live/calibration_llm.json
uv run python scripts/compare_judges.py --out-dir results/live
uv run python scripts/sync_langfuse.py --out results/live/langfuse_sync.json   # prompt + dataset + experiment
```

Single-entry pipeline:

```bash
uv run python scripts/pipeline.py --out-dir results/pipeline   # observed: == pipeline passed == (7 sub-steps, ~10s)
```

Batch evaluation and recurrence report (NV-2 / NV-3 tooling):

```bash
uv run python scripts/run_batch_eval.py --input data/utterances.jsonl --judge-mode rubric --workers 4 --out results/batch/eval.json
uv run python scripts/recurrence_report.py --from-export results/final/flywheel/baseline.json results/final/flywheel/fixed.json --out results/recurrence/report.json
```

Fix proposals and auto-regression:

```bash
uv run python scripts/propose_fix.py --report results/final/flywheel/baseline.json
uv run python scripts/auto_add_regression.py     # validates observed bad cases before appending
```

## Keywords, variants, faults

| Env / arg | Values | Effect |
|---|---|---|
| `AGENT_VARIANT` / `--variant` | `fixed` (default), `baseline` | `baseline` reproduces the four article failures |
| `fault` (`run_target(..., fault=...)`, `--fault`, `DEMO_FAULT`) | `router_misroute`, `retrieval_miss`, `slot_stuck`, `prompt_ambiguity`, `wrong_answer` | Reintroduce one specific root cause / negative control |
| `JUDGE_MODE` | `rubric` (default), `llm` | Deterministic rubric vs live OpenCode judge |
| `LANGFUSE_TRACING_ENABLED` | `0` (default), `1` | Emit real traces/scores; offline gate forces `0` |
| `RETRIEVAL_TOP_K` | default `5` | Fixed-variant retrieval depth |

## Structure

| Path | Purpose |
|---|---|
| `src/flywheel/app.py` | Target pipeline `run_target` (route → slots → retrieve → generate) + trace |
| `src/flywheel/router.py` / `slots.py` / `tools.py` | Intent router, slot filling + state, deterministic retrieval + alias map |
| `src/flywheel/judge.py` / `attribution.py` | LLM-as-Judge (rubric + live) and four-class root-cause attribution |
| `src/flywheel/observability.py` | Langfuse span/score emission and trace fetch |
| `src/flywheel/config.py` / `faults.py` / `compare.py` | Settings/fixes, fault registry, regression compare |
| `evals/` | 16 scenarios (S1–S16 incl. auto-added S16), adapter seam, deterministic checks, runner, flywheel |
| `tests/` | Offline unit tests (router, slots, tools, app, judge, attribution, flywheel, compare, config) |
| `scripts/` | One-command gate, probe, suite export, flywheel report, fix proposals, judge calibration, labeling queue, auto regression, regression demo, Langfuse verify/sync/experiment |
| `data/knowledge/`, `data/archive/`, `data/judge_calibration.json` | Synthetic handbook, latest timetable, archived stale timetable, calibration fixture |
| `data/observed_bad_cases.json`, `data/auto_scenarios.json`, `data/human_labeling_template.json` | Observed bad-case intake, validated auto-added regression cases (S16), real-label fixture template |
| `docs/` | Requirements, build contract, traceability, system architecture, UJ/AC/test matrix, calibration, evidence, gate report, verification, runbook, gap analysis, framework notes, lessons learned, training docs 01–11, upstream pack copies |
| `prompts/` | 7 reusable prompts adopted from the pack (external pack paths annotated) |
| `.claude/commands/`, `.opencode/commands/` | Adopted slash commands (`build-poc-from-scratch.md`, `reuse-poc-template.md`) adapted to pack location |
| `skills/data-flywheel/` | Repo-local skill for extending the target/flywheel/judge/regression workflow |
| `scripts/pipeline.py` | Single-entry pipeline: suite → flywheel → fixes → calibration → regression, prints `== pipeline passed ==` |
| `scripts/run_batch_eval.py` | Batch-evaluate real utterances JSONL with judge + attribution (`--judge-mode rubric\|llm`, `--workers`, optional `--emit-labeling-queue`) |
| `scripts/recurrence_report.py` | Bad-case/recurrence report over exported snapshots (`--from-export`) or Langfuse traces (`--langfuse --since --until`) |
| `scripts/opencode_proxy.py` | Local session/SSE proxy used by GitNexus wiki against OpenCode |

## Observed local verification

Environment: Linux/WSL2, Python 3.14.4, uv 0.11.7, pytest 9.2.0, Langfuse server 4.101.0 at `http://localhost:3000`.

| Check | Observed result |
|---|---|
| `uv run pytest -q` | `114 passed`; exit 0 |
| `uv run python scripts/probe_target.py` | `target probe: 4/4 checks passed`; exit 0 |
| `RESULTS_DIR=results/final bash scripts/run_evals.sh` | exit 0; `== all demo gates passed ==`; suite `16/16` |
| Flywheel baseline → fixed | baseline `2/16` passed, 14 bad cases (routing 1, retrieval 5, slot 6, prompt 2); fixed `16/16` passed |
| Judge calibration (30 synthetic labeled samples) | rubric: exact `1.0`; live judge v3: exact `0.8667` (26/30), within-1 `0.9`, 0 errors |
| Compare baseline vs faulted (`retrieval_miss`) | exit 1; `6 scenario(s) regressed` |
| Compare baseline vs reverted | exit 0; `OK: no regression` |
| Live Langfuse verify (`scripts/verify_langfuse.py`) | 16/16 traces confirmed (4 spans + 3 scores each) |
| Langfuse prompt/dataset/experiment (`scripts/sync_langfuse.py`) | prompt `hr-admin-judge` v2, dataset `hr-admin-flywheel` 16 items, experiment `fixed-rubric-20270101T124931Z` 16/16 passed |
| Pipeline (`scripts/pipeline.py`) | `== pipeline passed ==`; suite/flywheel/fixes/calibration/regression all ok |
| Markdown check (`scripts/check_markdown.py`) | 58 files checked, 3 `docs/pack/` copies skipped, 0 problems |
| Hosted CI (GitHub Actions) | runs `53142076396` on `89c6bb8` (English localization, 114-test gate), `53133867976`, `53129458947`, `53126872624`, `53125467597`: success |
| Live-LLM regression compare (`--judge-mode llm`) | baseline 16/16, faulted 10/16 (6 regressed, compare exit 1), reverted 16/16 (exit 0) |
| Live LLM judge calibration (`scripts/calibrate_judge.py --mode llm`) | prompt v3 + label reviews (C7/C26/C28/C29): English fixture exact 0.8667 (26/30), within-1 0.9, 0 errors; residuals C12/C18/C26/C29 documented |
| Rubric vs live LLM judge (`scripts/compare_judges.py`) | baseline: exact 87.5% / within-1 100% / pass agreement 100% (2 vs 2); fixed: exact 100% (16 vs 16) |

## Scope and limits

- Deterministic local POC; synthetic data only. The live LLM judge is optional and not part of the offline gate.
- Article's production definition (100 human-annotated judge samples, 300 real utterances, two-week windows) is **NOT VERIFIED** here; this POC uses 16 synthetic scenarios (one auto-ingested observed case) and 30 synthetic calibration samples (model-authored labels pending human review); a labeling queue/template is provided for real labels.
- UI, browser E2E, report, video, and GIF layers are omitted and recorded as not applicable.
- Hosted GitHub Actions CI is verified on `jeff-gitcode/langfuse-demo2` (runs `53142076396` on `89c6bb8`, `53133867976`, `53129458947`, `53126872624`, `53125467597`).
