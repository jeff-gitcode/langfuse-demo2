# Build Contract

## Stack and mapping

| Template element | This POC |
|---|---|
| Target app (`src/<package>/app.py`) | `src/flywheel/app.py` — rule-based deterministic HR admin assistant, `run_target(query, session=..., variant=..., fault=...)` |
| Config | `src/flywheel/config.py` — env settings, fix flags (`fixed` / `baseline`), Langfuse/OpenCode settings |
| Domain logic | `router.py` (intent), `slots.py` (slot fill/merge), `tools.py` (deterministic retrieval + alias map), `faults.py` |
| Evaluation seam | `evals/adapter.py::make_case_for` → `run_target` per turn → `EvaluationCase` |
| Scenarios | `evals/scenarios.py` — 16 scenarios, IDs S1–S16 (S16 auto-added), requirement IDs FR-01…FR-14 and FR-16…FR-22 |
| Deterministic checks | `evals/checks.py` — exact answer + expected tool sequence |
| Judge | `src/flywheel/judge.py` — rubric mode (offline) and optional live LLM mode (`JUDGE_MODE=llm`) |
| Attribution | `src/flywheel/attribution.py` — four root causes + evidence + remediation |
| Flywheel runner | `evals/flywheel.py`, `scripts/run_flywheel.py`, `scripts/calibrate_judge.py` |
| Observability | `src/flywheel/observability.py` — Langfuse traces + scores when `LANGFUSE_TRACING_ENABLED=1` |
| Regression | `src/flywheel/compare.py`, `scripts/prepare_regression_demo.py`, `scripts/compare_runs.py` |
| Gate | `scripts/run_evals.sh` |
| Fix proposals | `scripts/propose_fix.py` → `fix_proposals.md` + `regression_candidates.json` |
| Auto regression | `scripts/auto_add_regression.py` (validates baseline fail / fixed pass) → `data/auto_scenarios.json` |
| Judge calibration | `docs/calibration.md`, `scripts/export_labeling_queue.py`, `scripts/calibrate_judge.py --mode rubric\|llm` |
| Langfuse dataset/experiment | `scripts/sync_langfuse.py` → prompt `hr-admin-judge`, dataset `hr-admin-flywheel`, experiment run |

## Adapter contract

`evals/adapter.py::make_case_for(scenario, fault=None, variant=None)` creates a fresh `SessionState`, calls `run_target` for each scenario turn, and returns `(EvaluationCase, TargetOutput)` where `TargetOutput` carries `answer`, `intent`, `slots`, `retrieval_context`, `tools_called`, `trace`, `trace_id`.

## Target contracts

- `TargetOutput`: `answer`, `tools_called`, `retrieval_context`, `context`, `plan`, `run_id`, `trace_id`, `trace`, `intent`, `slots`.
- Trace steps per turn: `route` → `slots` → `retrieve` → `generate`; each records input/output/metadata.
- `SessionState`: `turn`, `intent`, `slots`, `history`, `last_question`, `repeat_questions`, `clarification_count`.

## Variants, faults, and how they map to the article

| Variant / fault | Effect |
|---|---|
| `variant=fixed` (default) | All four remediations on: router few-shot rule, latest-kb retrieval + alias + top_k=5, slot write-back, prompt boundaries. |
| `variant=baseline` | All four article bugs reproduced; 14/16 scenarios fail the judge. |
| `fault=router_misroute` | Disables router fix only. |
| `fault=retrieval_miss` | Disables retrieval fix only (stale archive top_k=1, no alias); 6 scenarios regress. |
| `fault=slot_stuck` | Disables slot write-back only. |
| `fault=prompt_ambiguity` | Disables prompt boundary only. |
| `fault=wrong_answer` | Returns a canned wrong answer (negative control). |

## Evidence artifact retention

Committed: source, tests, fixtures, docs, CI skeleton. Generated under `results/` (gitignored): run exports, flywheel reports, calibration, live verification JSON. Small snapshots documented in `docs/evidence.md`.

## Layer selection (adoption guide §1)

| Layer | Decision |
|---|---|
| Unit / scenario / checks / judge / attribution / regression | Included — supported by the deterministic target. |
| Real Langfuse traces + scores | Included as optional live layer, verified locally. |
| Live LLM judge | Implemented (`JUDGE_MODE=llm`), single-call verification recorded in evidence. |
| UI / browser E2E / report / video / GIF | Not applicable — backend-only POC; recorded as omitted. |
| Hosted CI execution | Verified: `jeff-gitcode/langfuse-demo2` runs `53125467597`, `53126872624`, `53129458947` success. |
