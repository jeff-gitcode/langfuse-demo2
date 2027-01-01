# Flywheel Orchestration and Fix Proposals

## Purpose

The **Flywheel Orchestration and Fix Proposals** module turns evaluation traces into actionable fixes and regression inputs. It runs scenarios against a target variant, judges the outputs, attributes failures to root causes, compares baseline and fixed variants, and generates reviewable fix proposals.

The main entry points are:

- `evals/flywheel.py::run_flywheel` — core per-scenario evaluation loop and JSON record builder.
- `scripts/run_flywheel.py::main` — baseline vs fixed runner and Markdown report generator.
- `scripts/propose_fix.py::main` — converts bad cases and attribution into fix proposals plus regression candidates.
- `scripts/pipeline.py::main` — single-entry orchestration for `suite -> flywheel -> fixes -> calibration -> regression`.

The flywheel follows the pattern described in `evals/flywheel.py`:

> collect traces -> judge -> attribute -> fixed variant -> regression

## Architecture

```mermaid
flowchart LR
  P["scripts/pipeline.py main"] --> R["scripts/run_flywheel.py main"]
  P --> X["scripts/propose_fix.py main"]
  R --> F["evals.flywheel.run_flywheel"]
  R --> W["_write_report()"]
  F --> S["all_scenarios()"]
  F --> A["make_case_for()"]
  F --> J["judge_output()"]
  F --> T["attribute_failure()"]
  X --> S
```

`scripts/pipeline.py` also invokes `scripts/run_suite.py`, `scripts/calibrate_judge.py`, `scripts/prepare_regression_demo.py`, and `scripts/compare_runs.py` as separate subprocess steps.

## Core evaluation loop: `evals.flywheel.run_flywheel`

```python
def run_flywheel(
    *,
    variant: str,
    fault: str | None = None,
    judge_mode: str | None = None,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
```

`run_flywheel` is the canonical data-collection and scoring function used by the CLI scripts and tests.

### Execution flow

1. Load settings with `flywheel.config.get_settings()`.
2. Resolve the judge mode:

   ```python
   mode = (judge_mode or settings.judge_mode).strip().lower()
   ```

3. Iterate over `evals.scenarios.all_scenarios()`.
4. For each `scenario`:

   ```python
   case, output = make_case_for(scenario, fault=fault, variant=variant)
   ```

   - `case` is unpacked but not serialized into the final row.
   - `output` is the evaluated trace/result object.
   - `fault` allows tests to inject a specific failure mode through `make_case_for`.
   - `variant` selects the implementation variant, typically `"baseline"` or `"fixed"`.

5. Judge the output with `flywheel.judge.judge_output`, passing:

   - `output`
   - `turns=scenario.turns`
   - `expected_intent=scenario.expected_intent`
   - `expected_output=scenario.expected_output`
   - `required_facts=scenario.required_facts`
   - `forbidden_facts=scenario.forbidden_facts`
   - `expected_behavior=scenario.expected_behavior`
   - `mode=mode`

6. Attribute failures with `flywheel.attribution.attribute_failure`, passing the same scenario expectations and `turns`.
7. If `not judge.passed`, increment `root_causes[attribution.root_cause]`.
8. Append a row containing the scenario input, actual output, trace metadata, `judge.as_dict()`, and `attribution.as_dict()`.
9. Compute aggregate metrics and return a JSON-serializable `record`.
10. If `output_path` is provided, create its parent directory and write the record as UTF-8 JSON with `indent=2`, `ensure_ascii=False`, and a trailing newline.

### Returned record schema

Top-level fields:

| Field | Description |
|---|---|
| `flywheel_run_id` | `uuid.uuid4().hex[:12]` |
| `timestamp` | UTC ISO timestamp from `datetime.now(timezone.utc).isoformat()` |
| `variant` | Variant passed to `run_flywheel` |
| `fault` | Optional injected fault |
| `judge_mode` | Normalized judge mode |
| `scenarios` | List of per-scenario rows |
| `summary` | Aggregate metrics |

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
| `passed` | Count of rows where `row["judge"]["passed"]` is truthy |
| `failed` | `total - passed` |
| `pass_rate` | `round(passed / total, 4)` |
| `avg_faithfulness` | Mean `row["judge"]["faithfulness"]["score"]`, rounded to 2 decimals |
| `avg_intent_accuracy` | Mean `row["judge"]["intent_accuracy"]["score"]`, rounded to 2 decimals |
| `root_cause_counts` | Counts of `attribution.root_cause` for failed cases only |

`run_flywheel` assumes `all_scenarios()` returns at least one scenario because `total` is used as a divisor.

## Baseline and fixed runner: `scripts/run_flywheel.py`

`scripts/run_flywheel.py::main` runs the flywheel twice:

1. `variant="baseline"` -> `out_dir / "baseline.json"`
2. `variant="fixed"` -> `out_dir / "fixed.json"`

It then calls `_write_report(out_dir, baseline, fixed)` to generate `out_dir / "report.md"`.

### CLI

```bash
python scripts/run_flywheel.py \
  --out-dir results/flywheel \
  --judge-mode rubric
```

Arguments:

| Argument | Default | Description |
|---|---|---|
| `--out-dir` | `results/flywheel` | Output directory for `baseline.json`, `fixed.json`, and `report.md` |
| `--judge-mode` | `None` | `rubric` or `llm`; when omitted, `run_flywheel` falls back to `settings.judge_mode` |

The script inserts both `ROOT` and `ROOT / "src"` into `sys.path`, where `ROOT = Path(__file__).resolve().parents[1]`.

### Report generated by `_write_report`

`_write_report` writes a Markdown report with:

- Judge mode and scenario count.
- Effect metrics table with definitions:
  - Pass rate: `pass = faithfulness>=4 and intent_accuracy>=4 (1-5 rubric)` on all scenarios.
  - Avg faithfulness.
  - Avg intent accuracy.
  - Bad case count.
  - Bad case recurrence rate:

    ```python
    recurrence = 0.0 if b_bad == 0 else round(f_bad / b_bad, 4)
    ```

    where `b_bad = baseline["summary"]["failed"]` and `f_bad = fixed["summary"]["failed"]`.

- Root-cause attribution for baseline bad cases and remaining root causes after the fixed variant.
- Baseline bad cases table with columns: `ID`, `Input`, `Actual answer`, `Root cause`, `Remediation`.
- Design parameters explicitly labeled as not effect metrics:
  - Trace steps per turn: `route -> slots -> retrieve -> generate`
  - Judge dimensions: `faithfulness`, `intent_accuracy` with 1-5 scores and reasons
  - Scenario count and fixed-variant retrieval `top_k`: `5`
- Verification caveats:
  - 100-sample human-annotated judge calibration and 300 real utterances are not verified; this POC uses synthetic fixtures derived from the WeChat article.
  - Live LLM judge (`JUDGE_MODE=llm`) and hosted CI status are documented in `docs/evidence.md` and `docs/verification.md`.

### Output and exit code

`main` prints JSON containing:

```json
{
  "baseline": { "...": "baseline summary" },
  "fixed": { "...": "fixed summary" },
  "report": "path/to/report.md"
}
```

Exit code:

- `0` if `fixed["summary"]["failed"] == 0`
- `1` otherwise

## Fix proposal generator: `scripts/propose_fix.py`

`scripts/propose_fix.py::main` reads a flywheel report JSON file and turns failed cases into concrete, reviewable fix proposals and regression candidates.

### CLI

```bash
python scripts/propose_fix.py \
  --report results/flywheel/baseline.json \
  --out results/flywheel/fix_proposals.md \
  --candidates-out results/flywheel/regression_candidates.json
```

Arguments:

| Argument | Default | Description |
|---|---|---|
| `--report` | `results/final/flywheel/baseline.json` | Flywheel report JSON to analyze |
| `--out` | `results/final/flywheel/fix_proposals.md` | Markdown fix proposal output |
| `--candidates-out` | `results/final/flywheel/regression_candidates.json` | JSON list of new regression candidates |

Like `scripts/run_flywheel.py`, this script inserts `ROOT` and `ROOT / "src"` into `sys.path`.

### Grouping and root causes

The script loads `report["scenarios"]`, skips rows where `row["judge"]["passed"]` is truthy, and groups failed rows by:

```python
cause = row["attribution"]["root_cause"]
grouped[cause].append(row)
```

The Markdown sections are emitted in this fixed order:

1. `routing_error`
2. `retrieval_miss`
3. `slot_stuck`
4. `prompt_ambiguity`
5. `answer_mismatch`

`SUGGESTIONS` maps each root cause to reviewable remediation bullets:

| Root cause | Suggested changes reference |
|---|---|
| `routing_error` | Add few-shot examples or regex rules in `src/flywheel/router.py`; add the user utterances to the few-shot set and rerun regression. |
| `retrieval_miss` | Update `data/knowledge/`, ensure archived directories are not in the online index, add aliases in `src/flywheel/tools.py::ALIASES`, optionally tune `RETRIEVAL_TOP_K`, and verify expected/forbidden facts in retrieval results. |
| `slot_stuck` | Update `src/flywheel/slots.py::merge_slots` so provided slots are written back to the session and already-filled slots are not asked again; add multi-turn coverage. |
| `prompt_ambiguity` | Rewrite the system prompt or generation branch to clarify missing type/use information and answer policy questions without directly submitting applications. |
| `answer_mismatch` | Manually review the case, add it to the evaluation set, and inspect the generation template. |

For each non-empty root-cause group, the Markdown includes:

- `## <cause> (<n> case(s))`
- `**Suggested changes**` from `SUGGESTIONS[cause]`
- `**Cases and evidence**` table with `ID`, `Input`, and `Evidence` from `row["attribution"]["evidence"]`
- `**Concrete regression inputs to keep**` bullets with `row["id"]`, `row["turns"]`, and `row["expected_output"]`

The header includes:

- Source report path
- `report.get('variant')`
- `report.get('judge_mode')`
- Bad case count over `report['summary']['total']`

### Regression candidates

`propose_fix.py` builds `known_ids = {scenario.id for scenario in all_scenarios()}`.

For each failed row whose `row["id"]` is not in `known_ids`, it appends a candidate:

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

This prevents duplicating existing `all_scenarios()` fixtures while preserving new bad cases as regression candidates.

`out_path.parent.mkdir(parents=True, exist_ok=True)` is called for `--out`. `--candidates-out` is written directly with `Path(args.candidates_out).write_text(...)`, so when invoking `propose_fix.py` directly, ensure its parent directory exists.

### Output and exit code

`main` prints JSON:

```json
{
  "bad_cases": 0,
  "root_causes": {},
  "proposals": "path/to/fix_proposals.md",
  "regression_candidates": 0
}
```

`main` returns `0`.

## End-to-end pipeline: `scripts/pipeline.py`

`scripts/pipeline.py::main` is the single-entry orchestration script for the full data-flywheel workflow.

```python
STEPS = ("suite", "flywheel", "fixes", "calibration", "regression")
```

### CLI

```bash
python scripts/pipeline.py \
  --out-dir results/pipeline \
  --steps suite,flywheel,fixes,calibration,regression \
  --judge-mode rubric \
  --workers 4
```

Arguments:

| Argument | Default | Description |
|---|---|---|
| `--out-dir` | `results/pipeline` | Output root; relative paths are resolved against `ROOT` |
| `--steps` | Comma-separated `STEPS` | Subset of `suite,flywheel,fixes,calibration,regression` |
| `--judge-mode` | `rubric` | `rubric` or `llm` |
| `--workers` | `4` | Passed to regression demo preparation when `--judge-mode llm` |

Unknown steps produce:

```text
unknown step(s): [...]; expected subset of ('suite', 'flywheel', 'fixes', 'calibration', 'regression')
```

and `main` returns `2`.

### Subprocess execution

`_run(script, args, *, expect=0)` runs child scripts with:

```python
[sys.executable, script, *args]
```

using:

- `cwd=ROOT`
- `env` copied from `os.environ`
- `DEMO_MODE="deterministic"`
- `LANGFUSE_TRACING_ENABLED` defaulting to `"0"` if not already set
- `capture_output=True`, `text=True`

If the child exit code differs from `expect`, `_run` records `stdout_tail` and `stderr_tail` using the last 600 characters.

### Step behavior

Execution order is fixed by the `if` blocks in `main`; `--steps` controls inclusion, not order.

| Step | Command | Expected exit |
|---|---|---|
| `suite` | `scripts/run_suite.py --variant fixed --export <out_dir>/run_export.json` | `0` |
| `flywheel` | `scripts/run_flywheel.py --out-dir <out_dir>/flywheel`, plus `--judge-mode llm` when selected | `0` |
| `fixes` | `scripts/propose_fix.py --report <out_dir>/flywheel/baseline.json --out <out_dir>/flywheel/fix_proposals.md --candidates-out <out_dir>/flywheel/regression_candidates.json` | `0` |
| `calibration` | `scripts/calibrate_judge.py --out <out_dir>/calibration.json`, plus `--mode llm` when selected | `0` |
| `regression` | `scripts/prepare_regression_demo.py --out-dir <out_dir>/regression-demo`, plus `--judge-mode llm --workers <workers>` when selected | `0` |
| `regression` | `scripts/compare_runs.py <baseline.json> <faulted.json>` | `1` |
| `regression` | `scripts/compare_runs.py <baseline.json> <reverted.json>` | `0` |

The regression step expects `baseline.json`, `faulted.json`, and `reverted.json` under `<out_dir>/regression-demo`.

### Pipeline summary

`main` writes `<out_dir>/pipeline.json` and prints the same JSON summary:

```json
{
  "out_dir": "...",
  "steps": ["suite", "flywheel", "fixes", "calibration", "regression"],
  "judge_mode": "rubric",
  "results": [],
  "ok": true
}
```

`ok = all(item["ok"] for item in results)`.

Exit code:

- `0` if all selected steps succeeded, printing `== pipeline passed ==`
- `1` otherwise, printing `== pipeline failed ==`

## Connections to the rest of the codebase

| Component | Relationship |
|---|---|
| `evals.scenarios.all_scenarios` | Supplies scenario fixtures with `id`, `turns`, `expected_intent`, `expected_output`, `required_facts`, `forbidden_facts`, and `expected_behavior`. Called by `run_flywheel` and `propose_fix.main`. |
| `evals.adapter.make_case_for` | Builds the case and output for a scenario, `variant`, and optional `fault`. In the `cross_community` execution flow, `make_case_for` calls `expected_tools_for`. |
| `flywheel.config.get_settings` | Provides the default `judge_mode` when `run_flywheel` is called without an explicit mode. |
| `flywheel.judge.judge_output` | Produces the `judge` object serialized via `judge.as_dict()`. |
| `flywheel.attribution.attribute_failure` | Produces the `attribution` object serialized via `attribution.as_dict()`, including `root_cause`, `evidence`, and `remediation`. |
| `scripts/run_suite.py` | Invoked by `scripts/pipeline.py` for the `suite` step. |
| `scripts/calibrate_judge.py` | Invoked by `scripts/pipeline.py` for the `calibration` step. |
| `scripts/prepare_regression_demo.py` | Invoked by `scripts/pipeline.py` for the `regression` step. |
| `scripts/compare_runs.py` | Invoked twice by `scripts/pipeline.py` to verify that faulted runs fail and reverted runs pass. |
| `tests/test_attribution.py` | `_baseline_by_id` and `test_fixed_variant_has_no_bad_cases` call `run_flywheel`. |
| `tests/test_flywheel.py` | `test_flywheel_fault_retrieval_miss_fails_bus_cases` and `test_flywheel_improves_baseline_to_fixed` call `run_flywheel`. |
| `tests/test_tooling.py` | `test_propose_fix_generates_markdown` calls `run_flywheel` to produce report data for tooling checks. |

## Contributor notes

- To add a new root cause, update `flywheel.attribution.attribute_failure`, add remediation text to `SUGGESTIONS` in `scripts/propose_fix.py`, and include the new cause in the fixed rendering order in `propose_fix.main`.
- `run_flywheel` is the shared fixture generator for both CLI workflows and tests. Changes to its row schema affect `scripts/run_flywheel.py`, `scripts/propose_fix.py`, and the test suite.
- `scripts/run_flywheel.py` returns a nonzero exit code whenever the fixed variant still has failed cases; `scripts/pipeline.py` treats that as a failed `flywheel` step.
- `scripts/pipeline.py` forces `DEMO_MODE="deterministic"` for child processes, making pipeline runs reproducible unless child scripts override that behavior internally.
- The report explicitly distinguishes effect metrics from design parameters and notes that the POC uses synthetic fixtures rather than 300 real utterations or a 100-sample human-annotated calibration set.
