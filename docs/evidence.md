# Evidence

All results below were observed locally on 2027-01-01 (WSL2, `/mnt/d/dev/langfuse-demo2`, Python 3.14.4, uv 0.11.7, pytest 9.2.0, Langfuse server 4.101.0, OpenCode Go `hy4-flash`).

## 1. Offline gate (`scripts/run_evals.sh`)

Command:

```bash
LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh
```

Observed (exit 0):

```text
109 passed in 3.43s
target probe: 4/4 checks passed
markdown check: 27 file(s) checked, 3 pack copy(ies) skipped, 0 problem(s)
{ "variant": "fixed", "summary": { "total": 16, "passed": 16, "failed": 0 } }
== data flywheel: baseline -> fixed ==
baseline: 2/16 passed, 14 failed, pass_rate 0.125, avg intent_accuracy 2.31,
          root_cause_counts {routing_error: 1, retrieval_miss: 5, slot_stuck: 6, prompt_ambiguity: 2}
fixed:    16/16 passed, 0 failed, pass_rate 1.0, avg faithfulness 5.0, avg intent_accuracy 5.0
== fix proposals ==
bad_cases 14, root_causes {routing_error: 1, retrieval_miss: 5, slot_stuck: 6, prompt_ambiguity: 2}
== judge calibration (rubric) ==
exact_agreement 1.0, within_one_agreement 1.0 (10 synthetic labeled samples)
== regression demo ==
baseline: 16/16 passed (fault=None)
faulted: 10/16 passed (fault=retrieval_miss)
reverted: 16/16 passed (fault=None)
OK: no regression (tolerance=0.05)
== all demo gates passed ==
```

The gate asserts `compare_runs.py baseline faulted` exits `1`; observed `REGRESSION: 6 scenario(s) regressed` (S1, S2, S6, S11, S15, S16).

## 1b. Single-entry pipeline (`scripts/pipeline.py`)

Command: `uv run python scripts/pipeline.py --out-dir results/pipeline`

Observed (exit 0, ~10s): `== pipeline passed ==`; sub-steps `run_suite.py (0)`, `run_flywheel.py (0)`, `propose_fix.py (0)`, `calibrate_judge.py (0)`, `prepare_regression_demo.py (0)`, `compare_runs.py faulted (1 as expected)`, `compare_runs.py reverted (0)`. Result JSON: `results/pipeline/pipeline.json`.

## 2. Flywheel report + fix proposals + auto regression

Generated at `results/final/flywheel/report.md` and `results/final/flywheel/fix_proposals.md` (snapshots in `results/sample/`).

Baseline bad-case attribution (14):

| ID | Input | Root cause |
|---|---|---|
| S1 | 我明天去总部开会，几点有车 | `routing_error` |
| S2 | 明天研发园到总部的班车几点 | `retrieval_miss` |
| S3 | 开个收入证明，签证用 / 签证啊 | `slot_stuck` |
| S4 | 我这个证明能用来办签证吗 | `prompt_ambiguity` |
| S5 | 帮我开个在职证明，贷款用，2份 | `slot_stuck` |
| S6 | 明天总部回研发园的班车几点 | `retrieval_miss` |
| S7 | 开个证明 | `prompt_ambiguity` |
| S9 | 开个收入证明，贷款用，3份 | `slot_stuck` |
| S10 | 开个在职证明，落户用 | `slot_stuck` |
| S11 | 下周三研发园到总部的班车几点 | `retrieval_miss` |
| S12 | 明天研发园到总部的班车几点 / 开个在职证明，贷款用 | `slot_stuck` |
| S13 | 开个证明 / 在职证明，签证用 | `slot_stuck` |
| S15 | 总部班车几点 | `retrieval_miss` |
| S16 | 明天研发园到总部最早一班车几点 | `retrieval_miss` |

(S8 and S14 guards pass in both variants.) Fixed variant: 16/16 pass; bad-case recurrence 0/14 = 0.0%.

**Auto regression:** `scripts/auto_add_regression.py` validated `data/observed_bad_cases.json` (S16) by confirming baseline fails and fixed passes, then appended it to `data/auto_scenarios.json`; `evals/scenarios.py::_load_auto_scenarios` loads it. Observed: `added: ["S16"]`.

**Fix proposals:** `scripts/propose_fix.py` groups the 14 bad cases by root cause with evidence and concrete suggested changes; observed `regression_candidates: 0` (all baseline cases already in the scenario set).

## 3. Live Langfuse trace verification

```bash
uv run python scripts/verify_langfuse.py --out results/live/langfuse_verify.json
```

Observed (exit 0): `live langfuse verification: 16/16 traces confirmed`. For every scenario the script confirmed via `GET /api/public/traces/{id}`:
- trace name `hr-agent-turn`, session `eval-S<n>`, input question, output answer/intent/slots
- observations `route`, `slots`, `retrieve`, `generate`
- scores `faithfulness`, `intent_accuracy`, `pass` (NUMERIC, with reasons)

Example trace id: `643102c66ea30bda83069f52890ce3ed` (S1).

## 4. Judge calibration (article §4)

### Prompt iteration

| Version | Change | 10-sample fixture (exact / within-1) |
|---|---|---|
| v2 | question + retrieved docs + answer + reference answer | 0.3333 / 0.5556, 1 empty-content error |
| v3 | + routed intent + explicit anchors + reference-aware scaling + empty-content retry | 0.90 / 0.90, 0 errors |

### Label review 2027-01-01 — C7

C7 answer states "5 个工作日内办结" vs handbook "1 个工作日". Initial label `intent_accuracy=4`; review decision: substantive error → label 2. Rubric gained an explicit duration-conflict rule (differing 工作日 duration vs expected → intent 2). Live judge v3 already scored 2.

### Final calibration (after label review)

| Judge | Samples | Errors | Exact | Within-1 |
|---|---|---|---|---|
| Rubric (`--mode rubric`) | 10 | 0 | 1.0 | 1.0 |
| Live LLM (`--mode llm`, prompt v3) | 10 | 0 | 1.0 | 1.0 |

Note: fixture is synthetic (10 samples). Real 30–100 human-labeled calibration is **NOT VERIFIED**; protocol/queue/template in `docs/calibration.md`.

### Rubric vs live LLM judge on all scenarios (`scripts/compare_judges.py`)

| Variant | Scored | Errors | Exact score agreement | Within-1 | Pass agreement | Rubric passed | LLM passed |
|---|---|---|---|---|---|---|---|
| baseline | 16 | 0 | 100.0% | 100.0% | 100.0% | 2 | 2 |
| fixed | 16 | 0 | 100.0% | 100.0% | 100.0% | 16 | 16 |

Snapshot: `results/sample/judge_comparison.md`.

## 5. Langfuse prompt / dataset / experiment (`scripts/sync_langfuse.py`)

Observed (exit 0):

```json
{
  "prompt": {"name": "hr-admin-judge", "version": 1, "labels": ["production"]},
  "dataset": {"name": "hr-admin-flywheel", "items": 16},
  "experiment": {
    "run_name": "fixed-rubric-20270101T094137Z",
    "experiment_id": "7dc199005fd7241c",
    "item_results": 16,
    "items_passed": 16
  },
  "scenario_count": 16
}
```

Evidence: Langfuse now holds prompt `hr-admin-judge` (v1, labels `production`, config with `prompt_version=v3`), dataset `hr-admin-flywheel` (16 items with expected outputs + metadata), and experiment run `fixed-rubric-20270101T094137Z` with 16 item results and per-item `faithfulness` / `intent_accuracy` / `pass` evaluations. Snapshot: `results/sample/langfuse_sync.json`.

## 6. Not verified

- Real 30–100 human-labeled calibration and 300 real utterances (article's production 口径) — **NOT VERIFIED**; only the 10 synthetic calibration samples exist here.
- Regression compare driven by the live LLM judge — **NOT VERIFIED** (rubric drives the gate; both judges were compared once on all 32 runs).
- GitHub Actions hosted execution — **NOT VERIFIED**.
- Production two-week measurement windows / recurrence in production — **NOT VERIFIED**.
