# Flywheel Loop and Remediation Automation

The Flywheel Loop and Remediation Automation module turns scenario traces into judged failures, root-cause attributions, reviewable fix proposals, and regression gates. It is the POC’s mechanism for moving from `collect traces -> judge -> attribute -> fixed variant -> regression`.

The implementation is function/script driven; there are no dedicated classes in these files. The main state is passed as dictionaries and persisted as JSON/Markdown artifacts.

## Architecture at a glance

```mermaid
flowchart LR
  SC["all_scenarios()"] --> CASE["make_case_for(scenario, fault, variant)"]
  CASE --> JUDGE["judge_output() + attribute_failure()"]
  JUDGE --> REC["run_flywheel() record"]
  REC --> REPORT["scripts/run_flywheel.py<br/>baseline.json, fixed.json, report.md"]
  REPORT --> FIX["scripts/propose_fix.py<br/>fix_proposals.md, regression_candidates.json"]
  FIX --> REG["scripts/auto_add_regression.py / tests"]
```

## Purpose

The module provides three related capabilities:

1. **Evaluation loop**: `evals.flywheel.run_flywheel` runs every scenario from `evals.scenarios.all_scenarios()` against a target variant and optional fault, judges the output, attributes failures, and returns a structured run record.
2. **Baseline-to-fixed reporting**: `scripts/run_flywheel.py` runs `variant="baseline"` and `variant="fixed"`, writes `baseline.json` and `fixed.json`, and generates `report.md` with effect metrics, root-cause counts, and bad-case evidence.
3. **Remediation automation**: `scripts/propose_fix.py` consumes a flywheel report, groups failed cases by `attribution["root_cause"]`, emits concrete fix suggestions, and exports regression candidates for unknown bad cases.

`scripts/pipeline.py` orchestrates the broader end-to-end workflow: `suite -> flywheel -> fixes -> calibration -> regression`.

## Key components

| File | Entry point | Responsibility |
|---|---|---|
| `evals/flywheel.py` | `run_flywheel` | Core scenario loop: generate case/output, judge, attribute, aggregate metrics, optionally write JSON. |
| `scripts/run_flywheel.py` | `main`, `_write_report` | Runs baseline and fixed flywheel evaluations and writes `baseline.json`, `fixed.json`, and `report.md`. |
| `scripts/propose_fix.py` | `main`, `SUGGESTIONS` | Converts failed cases and attributions into `fix_proposals.md` and `regression_candidates.json`. |
| `scripts/pipeline.py` | `main`, `_run`, `STEPS` | Runs the full pipeline as subprocesses and writes `pipeline.json`. |
| `skills/data-flywheel/SKILL.md` | `data-flywheel-regression` | Repo-local contributor workflow for keeping the deterministic offline gate green and evidence honest. |
| `tests/test_flywheel.py` | `test_flywheel_improves_baseline_to_fixed`, `test_flywheel_fault_retrieval_miss_fails_bus_cases` | Locks in baseline/fixed behavior and fault-injection expectations. |

## Core execution flow

`evals.flywheel.run_flywheel` is the shared evaluation entry point. Its signature is keyword-only:

```python
def run_flywheel(
    *,
    variant: str,
    fault: str | None = None,
    judge_mode: str | None = None,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
```

Execution steps:

1. Load settings with `flywheel.config.get_settings()`.
2. Resolve the judge mode:

   ```python
   mode = (judge_mode or settings.judge_mode).strip().lower()
   ```

3. Iterate over `evals.scenarios.all_scenarios()`.
4. For each scenario, call `evals.adapter.make_case_for(scenario, fault=fault, variant=variant)` to obtain `case, output`. `run_flywheel` currently uses `output` plus the scenario expectations; `case` is not used directly in this function.
5. Judge the output with `flywheel.judge.judge_output`, passing:
   - `output`
   - `turns=scenario.turns`
   - `expected_intent=scenario.expected_intent`
   - `expected_output=scenario.expected_output`
   - `required_facts=scenario.required_facts`
   - `forbidden_facts=scenario.forbidden_facts`
   - `expected_behavior=scenario.expected_behavior`
   - `mode=mode`
6. Attribute failures with `flywheel.attribution.attribute_failure`, passing the same scenario expectations plus `judge` and `turns`.
7. If `not judge.passed`, increment `root_causes[attribution.root_cause]`.
8. Append a row containing scenario inputs, actual trace fields, `judge.as_dict()`, and `attribution.as_dict()`.
9. Aggregate summary metrics and return the record. If `output_path` is provided, create its parent directory and write UTF-8 JSON with `indent=2`, `ensure_ascii=False`, and a trailing newline.

The main call path from `scripts/run_flywheel.py` is:

`main -> run_flywheel -> all_scenarios` and `main -> run_flywheel -> make_case_for -> expected_tools_for`.

`run_flywheel` is also called directly by `tests/test_flywheel.py`, `tests/test_attribution.py::_baseline_by_id`, `tests/test_attribution.py::test_fixed_variant_has_no_bad_cases`, and `tests/test_tooling.py::test_propose_fix_generates_markdown`.

## Run record contract

`run_flywheel` returns a dictionary with the following top-level fields:

| Field | Description |
|---|---|
| `flywheel_run_id` | `uuid.uuid4().hex[:12]`. |
| `timestamp` | UTC ISO timestamp from `datetime.now(timezone.utc).isoformat()`. |
| `variant` | Target variant passed to `run_flywheel`, e.g. `"baseline"` or `"fixed"`. |
| `fault` | Optional injected fault passed to `make_case_for`. |
| `judge_mode` | Resolved, stripped, lowercased judge mode. |
| `scenarios` | List of per-scenario rows. |
| `summary` | Aggregated metrics and root-cause counts. |

Each row in `scenarios` contains:

| Field | Source |
|---|---|
| `id` | `scenario.id` |
| `turns` | `list(scenario.turns)` |
| `expected_output` | `scenario.expected_output` |
| `actual_output` | `output.answer` |
| `intent` | `output.intent` |
| `expected_intent` | `scenario.expected_intent` |
| `tools_called` | `list(output.tools_called)` |
| `retrieval_context` | `list(output.retrieval_context or ())` |
| `trace_id` | `output.trace_id` |
| `judge` | `judge.as_dict()` |
| `attribution` | `attribution.as_dict()` |

`summary` contains:

| Field | Definition |
|---|---|
| `total` | `len(rows)` |
| `passed` | Count of rows where `row["judge"]["passed"]` is true. |
| `failed` | `total - passed` |
| `pass_rate` | `round(passed / total, 4)` |
| `avg_faithfulness` | Mean of `row["judge"]["faithfulness"]["score"]`, rounded to 2 decimals. |
| `avg_intent_accuracy` | Mean of `row["judge"]["intent_accuracy"]["score"]`, rounded to 2 decimals. |
| `root_cause_counts` | Counts of `attribution.root_cause` for failed cases only. |

The summary divides by `total`, so `all_scenarios()` is expected to be non-empty.

## Baseline-to-fixed report

`scripts/run_flywheel.py` runs two evaluations:

```python
baseline = run_flywheel(
    variant="baseline",
    judge_mode=args.judge_mode,
    output_path=out_dir / "baseline.json",
)
fixed = run_flywheel(
    variant="fixed",
    judge_mode=args.judge_mode,
    output_path=out_dir / "fixed.json",
)
```

`_write_report(out_dir, baseline, fixed)` writes `report.md` with:

- Judge mode from `baseline["judge_mode"]`.
- Scenario count and note that scenarios are synthetic, derived from the WeChat article, not 300 real utterances.
- Effect metrics table:
  - **Pass rate**: pass = `faithfulness>=4` and `intent_accuracy>=4` on the 1-5 rubric across all scenarios.
  - **Avg faithfulness**: mean judge faithfulness score.
  - **Avg intent accuracy**: mean judge intent accuracy score.
  - **Bad case count**: judge score below threshold.
  - **Bad case recurrence rate**: `0.0` if baseline bad cases are zero; otherwise `round(fixed_bad / baseline_bad, 4)`.
- Root-cause attribution for baseline bad cases and remaining root causes after the fixed variant.
- Baseline bad-case table with `ID`, `Input`, `Actual answer`, `Root cause`, and `Remediation`.
- Design parameters, explicitly separated from effect metrics:
  - Trace steps per turn: `route -> slots -> retrieve -> generate`.
  - Judge dimensions: `faithfulness`, `intent_accuracy` (1-5 with reason).
  - Scenario count and fixed-variant retrieval `top_k`: `5`.
- Explicit POC limitations:
  - 100-sample human-annotated judge calibration and 300 real utterances are **NOT VERIFIED**; this POC uses synthetic fixtures.
  - Live LLM judge (`JUDGE_MODE=llm`) and hosted CI status are documented in `docs/evidence.md` and `docs/verification.md`.

`scripts/run_flywheel.py::main` prints JSON containing `baseline["summary"]`, `fixed["summary"]`, and the report path. It returns `0` when `fixed["summary"]["failed"] == 0`, otherwise `1`.

## Remediation automation

`scripts/propose_fix.py` reads a flywheel report such as `results/flywheel/baseline.json`, skips rows where `row["judge"]["passed"]` is true, and groups failed rows by `row["attribution"]["root_cause"]`.

It writes two artifacts:

1. `fix_proposals.md`: grouped Markdown report with suggested changes, evidence tables, and concrete regression inputs to keep.
2. `regression_candidates.json`: candidate scenario objects for failed rows whose `id` is not already in `known_ids = {scenario.id for scenario in all_scenarios()}`.

Each emitted regression candidate has:

```python
{
    "id": row["id"],
    "turns": row["turns"],
    "expected_output": row["expected_output"],
    "expected_intent": row["expected_intent"],
    "required_facts": [],
    "forbidden_facts": [],
    "expected_behavior": "answer",
    "requirement_ids": [],
    "metadata": {"source": "regression_candidate", "root_cause": cause},
}
```

The Markdown sections are emitted in this fixed order when present:

| Root cause | `SUGGESTIONS` remediation summary |
|---|---|
| `routing_error` | Add few-shot examples / regex rules to the fixed router in `src/flywheel/router.py` so keyword-less questions route to the right intent; add user utterances to the few-shot set and rerun regression. |
| `retrieval_miss` | Update `data/knowledge/` to the latest version and keep archived files out of the live index; add alias mappings in `src/flywheel/tools.py::ALIASES`; raise `RETRIEVAL_TOP_K` if needed; check retrieved chunks for expected facts and no stale facts. |
| `slot_stuck` | Write user-provided slots back into the session in `src/flywheel/slots.py::merge_slots`; never re-ask filled slots; multi-turn test that each slot is asked at most once. |
| `prompt_ambiguity` | Tighten the system prompt / generation branch: clarify type and purpose when information is incomplete; policy questions get a policy answer without submitting an application. |
| `answer_mismatch` | Manually review the case, add it to the evaluation set, and inspect the generation template. |

`scripts/propose_fix.py::main` prints JSON with `bad_cases`, `root_causes`, `proposals`, and `regression_candidates` count, then returns `0`.

## Pipeline orchestration

`scripts/pipeline.py` is the single-entry pipeline. It defines:

```python
STEPS = ("suite", "flywheel", "fixes", "calibration", "regression")
```

`main` parses:

| Argument | Default | Meaning |
|---|---|---|
| `--out-dir` | `results/pipeline` | Output directory; relative paths are resolved against `ROOT = Path(__file__).resolve().parents[1]`. |
| `--steps` | All `STEPS` | Comma-separated subset of pipeline steps. |
| `--judge-mode` | `rubric` | Choices: `rubric`, `llm`. |
| `--workers` | `4` | Passed to regression demo when `--judge-mode llm`. |

Unknown steps produce `unknown step(s): ...; expected subset of ...` and return `2`.

`_run(script, args, *, expect=0)` runs each child with `sys.executable`, `cwd=ROOT`, and an environment that sets `LANGFUSE_TRACING_ENABLED` to its existing value or `"0"` and `DEMO_MODE="deterministic"`. It captures stdout/stderr and stores `stdout_tail` / `stderr_tail` only when the exit code differs from `expect`.

Step behavior:

| Step | Command pattern |
|---|---|
| `suite` | `scripts/run_suite.py --variant fixed --export <out_dir>/run_export.json` |
| `flywheel` | `scripts/run_flywheel.py --out-dir <out_dir>/flywheel`, plus `--judge-mode llm` when selected. |
| `fixes` | `scripts/propose_fix.py --report <out_dir>/flywheel/baseline.json --out <out_dir>/flywheel/fix_proposals.md --candidates-out <out_dir>/flywheel/regression_candidates.json` |
| `calibration` | `scripts/calibrate_judge.py --out <out_dir>/calibration.json`, plus `--mode llm` when selected. |
| `regression` | `scripts/prepare_regression_demo.py --out-dir <out_dir>/regression-demo`, plus `--judge-mode llm --workers <workers>` when selected; then `scripts/compare_runs.py baseline.json faulted.json` with `expect=1` and `scripts/compare_runs.py baseline.json reverted.json` with `expect=0`. |

`main` writes `<out_dir>/pipeline.json` with `out_dir`, `steps`, `judge_mode`, `results`, and `ok`, prints the same JSON, and returns `0` if all `_run` results are `ok`, otherwise `1`.

## CLI usage

Run the full pipeline:

```bash
uv run python scripts/pipeline.py --out-dir results/pipeline
```

Run only the flywheel and fix-proposal steps:

```bash
uv run python scripts/pipeline.py --steps flywheel,fixes --out-dir results/pipeline
```

Run baseline-to-fixed flywheel directly:

```bash
python scripts/run_flywheel.py --out-dir results/flywheel --judge-mode rubric
```

Generate fix proposals from an existing baseline report:

```bash
python scripts/propose_fix.py \
  --report results/flywheel/baseline.json \
  --out results/flywheel/fix_proposals.md \
  --candidates-out results/flywheel/regression_candidates.json
```

Run the offline gate baseline described in `skills/data-flywheel/SKILL.md`:

```bash
LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh
```

Expected output: `== all demo gates passed ==`, 109 tests.

## Testing and invariants

`tests/test_flywheel.py` locks in the current deterministic behavior:

- `test_flywheel_improves_baseline_to_fixed`:
  - `run_flywheel(variant="baseline", judge_mode="rubric")` has `summary["failed"] == 14`.
  - `run_flywheel(variant="fixed", judge_mode="rubric")` has `summary["failed"] == 0` and `summary["pass_rate"] == 1.0`.
  - Baseline root-cause keys are exactly `{"routing_error", "retrieval_miss", "slot_stuck", "prompt_ambiguity"}`.
  - `fixed["summary"]["avg_faithfulness"] >= baseline["summary"]["avg_faithfulness"]`.
- `test_flywheel_fault_retrieval_miss_fails_bus_cases`:
  - `run_flywheel(variant="fixed", fault="retrieval_miss", judge_mode="rubric")` fails IDs `{"S1", "S2", "S6", "S11", "S15", "S16"}`.
  - `summary["root_cause_counts"] == {"retrieval_miss": 6}`.

Regression semantics must preserve `faulted` exit `1` and `reverted` exit `0` in `scripts/compare_runs.py` comparisons. `scripts/auto_add_regression.py` accepts a case only when baseline fails and fixed passes; validation must not be bypassed.

## Connections to the rest of the codebase

| Component | Relationship |
|---|---|
| `evals/scenarios.py::all_scenarios`, `SCENARIOS` | Supplies scenario fixtures and expected fields for the flywheel loop. |
| `evals/adapter.py::make_case_for`, `expected_tools_for` | Adapts a scenario plus `variant`/`fault` into an output/trace; `make_case_for` calls `expected_tools_for`. |
| `flywheel/config.py::get_settings`, `resolve_fixes` | `get_settings` supplies default judge mode; `resolve_fixes` is part of variant/fault behavior. |
| `flywheel/judge.py::judge_output`, `_faithfulness`, `_intent_accuracy`, `JUDGE_PROMPT`, `JUDGE_PROMPT_VERSION` | Scores outputs; rubric rules live in `_faithfulness` and `_intent_accuracy`; live judge prompt version must be bumped when anchors change. |
| `flywheel/attribution.py::attribute_failure` | Maps failed traces to `root_cause`, `evidence`, and `remediation`. |
| `src/flywheel/app.py::run_target` | Target pipeline that should keep `route -> slots -> retrieve -> generate` trace steps. |
| `src/flywheel/router.py`, `src/flywheel/tools.py::ALIASES`, `RETRIEVAL_TOP_K`, `src/flywheel/slots.py::merge_slots` | Concrete remediation targets referenced by `SUGGESTIONS`. |
| `scripts/run_suite.py`, `scripts/calibrate_judge.py`, `scripts/prepare_regression_demo.py`, `scripts/compare_runs.py` | Child scripts invoked by `scripts/pipeline.py`. |
| `scripts/auto_add_regression.py` | Intake path for observed bad cases into regression. |
| `scripts/verify_langfuse.py`, `scripts/sync_langfuse.py`, `scripts/compare_judges.py` | Opt-in live evidence and Langfuse sync tooling. |

## Contributor workflow

The repo-local skill `skills/data-flywheel/SKILL.md` (`data-flywheel-regression`) defines the workflow for changing the target, scenarios, judge, attribution, or regression set.

Before editing:

- Read `docs/build-contract.md`, `docs/test-matrix/traceability.md`, `docs/calibration.md`, and `docs/gap-analysis.md`.
- Run the offline gate baseline with `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh`.
- Keep live layers off: `LANGFUSE_TRACING_ENABLED=0`, `JUDGE_MODE=rubric`; `.env` stays gitignored.

When changing target behavior or scenarios:

- Keep `src/flywheel/app.py::run_target` trace steps as `route -> slots -> retrieve -> generate`.
- Manage variants/faults through `src/flywheel/config.py::resolve_fixes` and `src/flywheel/faults.py`.
- Add new scenarios to `SCENARIOS` in `evals/scenarios.py`, or ingest observed bad cases through `scripts/auto_add_regression.py`.
- Update `docs/traceability.md`, `docs/test-matrix/traceability.md`, and counts in:
  - `tests/test_flywheel.py` (baseline failed count, root-cause counts, faulted IDs)
  - `tests/test_judge.py` (baseline fail list)
  - `tests/test_attribution.py` (expected root cause)
- Do not leave sample/target-inappropriate strings; keep data synthetic.

When changing judge or attribution:

- Rubric rules: `src/flywheel/judge.py::_faithfulness` and `_intent_accuracy`.
- Live judge: `JUDGE_PROMPT` and `JUDGE_PROMPT_VERSION`; bump the version when anchors change and push via `scripts/sync_langfuse.py`.
- Calibrate before trusting: update `data/judge_calibration.json` or use a real-label fixture from `data/human_labeling_template.json`; run `scripts/calibrate_judge.py --mode rubric` and `--mode llm`; only change labels with a recorded review note in `docs/calibration.md`.
- Attribution evidence and remediation live in `src/flywheel/attribution.py::attribute_failure`.

Before finishing:

- Re-run the offline gate.
- Update observed numbers in `README.md`, `docs/evidence.md`, `docs/gate-report.md`, and `docs/verification.md`.
- Run `scripts/check_markdown.py`.
- Report only observed results and mark unrun items **NOT VERIFIED**.

## Operational and evidence constraints

- The deterministic offline gate is the default contract. `scripts/pipeline.py::_run` forces `DEMO_MODE="deterministic"` and defaults `LANGFUSE_TRACING_ENABLED` to `"0"`.
- Fail-open rule: telemetry/judge errors must not change answers; the offline gate must stay green with tracing disabled.
- Live evidence is opt-in with `LANGFUSE_TRACING_ENABLED=1` and keys:
  - `scripts/verify_langfuse.py` (16/16 traces)
  - `scripts/sync_langfuse.py` (prompt + dataset + experiment)
  - `scripts/compare_judges.py` (rubric vs live)
- The POC does not verify 100-sample human-annotated judge calibration, 300 real utterances, live LLM judge reliability, or hosted CI unless explicitly run and recorded in the evidence docs.
