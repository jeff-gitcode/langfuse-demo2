# Data Flywheel POC — Trace + LLM-as-Judge + Attribution + Regression on Langfuse

A deterministic, offline-first POC implementing the data flywheel described in the source article
[《数据飞轮：用 Trace 与 LLM-as-Judge，让 Agent 自己越转越准》](https://mp.weixin.qq.com/s/zsxOB8IerWKcSRH23w5XQg),
using a synthetic HR admin assistant ("行政小助手": 开证明 / 查班车) as the target and a real
local Langfuse instance for trace and score storage.

- **Source requirements:** [`docs/input-requirements.md`](docs/input-requirements.md)
- **Build contract:** [`docs/build-contract.md`](docs/build-contract.md)
- **Traceability:** [`docs/traceability.md`](docs/traceability.md)
- **Evidence:** [`docs/evidence.md`](docs/evidence.md) · [`docs/gate-report.md`](docs/gate-report.md) · [`docs/verification.md`](docs/verification.md)
- **Runbook:** [`docs/demo-runbook.md`](docs/demo-runbook.md)
- **Template pack (reference):** `docs/pack/rebuild-from-scratch.md`, `docs/pack/template-adoption-guide.md`, `docs/pack/poc-build-prompt.md`

## What this POC demonstrates

| Article stage | POC implementation |
|---|---|
| 采集 Trace | Every turn records `route` → `slots` → `retrieve` → `generate` steps (input/output/metadata); emitted as nested Langfuse spans when tracing is on. |
| LLM-as-Judge | `faithfulness` and `intent_accuracy` scored 1–5 with one-sentence reasons; deterministic rubric mode offline, optional live OpenCode judge (`JUDGE_MODE=llm`). |
| 根因归因 | Failing traces classified as `routing_error`, `retrieval_miss`, `slot_stuck`, or `prompt_ambiguity` with evidence and remediation. |
| 进化闭环 | `baseline` variant reproduces the article's four bugs; `fixed` variant applies all four remediations; regression compare proves no old case regressed. |
| 效果口径 | Flywheel report separates design parameters from effect metrics (pass rate, avg scores, bad-case recurrence) and lists unverified production metrics. |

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
uv run python -m flywheel "明天研发园到总部的班车几点"
LANGFUSE_TRACING_ENABLED=0 uv run pytest -q
LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh
```

Show the article's failures and the fixes:

```bash
# baseline: 13/15 scenarios fail the judge across four root causes
uv run python scripts/run_flywheel.py --out-dir results/flywheel
cat results/flywheel/report.md

# reproduce one article failure directly
uv run python -m flywheel "我明天去总部开会，几点有车" --variant baseline   # -> 已为您提交在职证明申请。
uv run python -m flywheel "我明天去总部开会，几点有车"                      # -> 8:00、9:00、13:30、18:30

# multi-turn slot bug vs fix
uv run python -m flywheel --turns "开个收入证明，签证用||签证啊" --variant baseline
uv run python -m flywheel --turns "开个收入证明，签证用||签证啊"
```

Live Langfuse verification (requires `.env` with working keys; server running):

```bash
uv run python scripts/verify_langfuse.py
uv run python scripts/calibrate_judge.py --mode llm --out results/live/calibration_llm.json
uv run python scripts/compare_judges.py --out-dir results/live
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
| `evals/` | 15 scenarios (S1–S15), adapter seam, deterministic checks, runner, flywheel |
| `tests/` | Offline unit tests (router, slots, tools, app, judge, attribution, flywheel, compare, config) |
| `scripts/` | One-command gate, probe, suite export, flywheel report, judge calibration, regression demo, live Langfuse verify |
| `data/knowledge/`, `data/archive/`, `data/judge_calibration.json` | Synthetic handbook, latest timetable, archived stale timetable, calibration fixture |
| `docs/` | Requirements, build contract, traceability, evidence, gate report, verification, runbook, pack docs |

## Observed local verification

Environment: Linux/WSL2, Python 3.14.4, uv 0.11.7, pytest 9.2.0, Langfuse server 4.101.0 at `http://localhost:3000`.

| Check | Observed result |
|---|---|
| `uv run pytest -q` | `100 passed`; exit 0 |
| `uv run python scripts/probe_target.py` | `target probe: 4/4 checks passed`; exit 0 |
| `RESULTS_DIR=results/final bash scripts/run_evals.sh` | exit 0; `== all demo gates passed ==`; suite `15/15` |
| Flywheel baseline → fixed | baseline `2/15` passed, 13 bad cases (routing 1, retrieval 4, slot 6, prompt 2); fixed `15/15` passed |
| Judge calibration (10 synthetic labeled samples) | exact agreement `1.0`, within-one `1.0` |
| Compare baseline vs faulted (`retrieval_miss`) | exit 1; `5 scenario(s) regressed` |
| Compare baseline vs reverted | exit 0; `OK: no regression` |
| Live Langfuse verify (`scripts/verify_langfuse.py`) | 15/15 traces confirmed (4 spans + 3 scores each) |
| Live LLM judge calibration (`scripts/calibrate_judge.py --mode llm`) | prompt v3: exact agreement 0.9, 0 errors (prompt v2: 0.33, 1 empty-content error) |
| Rubric vs live LLM judge (`scripts/compare_judges.py`) | 30/30 runs exact agreement, pass agreement 1.0 |

## Scope and limits

- Deterministic local POC; synthetic data only. The live LLM judge is optional and not part of the offline gate.
- Article's production 口径 (100 human-annotated judge samples, 300 real utterances, two-week windows) is **NOT VERIFIED** here; this POC uses 15 synthetic scenarios and 10 synthetic calibration samples.
- UI, browser E2E, report, video, and GIF layers are omitted and recorded as not applicable.
- GitHub Actions workflow is an authored skeleton; hosted execution is **NOT VERIFIED**.
