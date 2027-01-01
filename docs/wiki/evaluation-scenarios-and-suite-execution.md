# Evaluation Scenarios and Adapters

`evals/__init__.py` describes the evaluation layer as “scenarios, adapter, deterministic checks, runner, flywheel.” This module covers the scenario definitions in `evals/scenarios.py` and the adapter seam in `evals/adapter.py` that turns a `Scenario` into an `EvaluationCase` by calling the real target.

The module does not score or judge outputs itself. It defines the regression inputs, expected properties, and the execution bridge from scenario data to `TargetOutput`, which downstream runners, checks, judges, scripts, and tests consume.

## Architecture

```mermaid
flowchart LR
    BASE["BASE_SCENARIOS"] --> SC["SCENARIOS"]
    JSON["data/auto_scenarios.json"] --> LOAD["_load_auto_scenarios()"]
    LOAD --> SC
    SC --> API["all_scenarios() / by_id()"]
    API --> ADAPTER["make_case_for(scenario, fault, variant)"]
    ADAPTER --> SESSION["SessionState(session_id=eval-id)"]
    SESSION --> TARGET["run_target(turn, fault, session, variant)"]
    TARGET --> CASE["EvaluationCase + TargetOutput"]
    ADAPTER --> TOOLS["expected_tools_for(scenario)"]
    TOOLS --> CASE
```

## Scenario model

`Scenario` is a frozen dataclass in `evals/scenarios.py`. It represents one evaluation case, including one or more user turns and the expected target behavior.

| Field | Type | Default | Purpose |
| --- | --- | --- | --- |
| `id` | `str` | required | Stable scenario identifier, e.g. `"S1"`. Also used to build the evaluation session ID. |
| `turns` | `tuple[str, ...]` | required | Ordered user turns. Multi-turn scenarios contain multiple strings. |
| `expected_output` | `str` | required | Reference answer used by downstream comparison or judging. |
| `expected_intent` | `str` | required | Expected routed intent, e.g. `"bus"`, `"proof"`, or `"unknown"`. |
| `expected_behavior` | `str` | `"answer"` | Expected response mode: `"answer"` or `"clarify"`. |
| `required_facts` | `tuple[str, ...]` | `()` | Facts expected to appear in the answer. |
| `forbidden_facts` | `tuple[str, ...]` | `()` | Facts that must not appear in the answer. |
| `requirement_ids` | `tuple[str, ...]` | `()` | Traceability links such as `"FR-01"`. |
| `metadata` | `dict[str, str]` | `field(default_factory=dict)` | Extra labels such as `article_failure` and `layer`. |

`Scenario.input` is a property returning `"\n".join(self.turns)`. `make_case_for` copies this value into `EvaluationCase.input`.

`Scenario` and `EvaluationCase` are frozen dataclasses. Create new instances rather than mutating existing ones.

## Built-in scenario catalog

`BASE_SCENARIOS` contains 15 representative HR admin assistant scenarios from the data-flywheel article. They cover bus schedule lookup, proof issuance, clarification, multi-turn state, guard behavior, and boundary cases.

| IDs | Coverage | Expected intent / behavior | Notable properties |
| --- | --- | --- | --- |
| `S1`, `S2`, `S6`, `S11`, `S15` | Bus schedule queries with different phrasings, directions, and dates | `"bus"` / `"answer"` | Requires specific departure times; some forbid wrong times such as `"7:30"` or reverse-direction `"18:30"`. |
| `S3`, `S5`, `S9` | Proof issuance with type, purpose, copy count, approval, and SLA slots | `"proof"` / `"answer"` | `S3` is multi-turn; `S5` and `S9` test complete slot extraction in one turn. |
| `S10` | Boundary case for proof purpose `"household registration"` | `"proof"` / `"answer"` | Requires `"not available through self-service"` and `"HR service desk"`. |
| `S4`, `S7` | Ambiguous proof requests | `"proof"` / `"clarify"` | Expected behavior is clarification rather than issuing a proof. |
| `S8`, `S14` | Guard / unsupported requests, including empty string turn in `S14` | `"unknown"` / `"answer"` | Redirects to supported capabilities; `expected_tools_for` expects only `("route",)`. |
| `S12`, `S13` | Multi-turn transitions | `"proof"` / `"answer"` | Final answer depends on carrying session state across turns. |

`metadata` commonly records `article_failure` values such as `"routing_error"`, `"retrieval_miss"`, `"slot_stuck"`, `"prompt_ambiguity"`, and `"none"`, plus `layer` values such as `"end-to-end"`, `"multi-turn"`, `"guard"`, and `"boundary"`.

## Auto-loaded regression scenarios

`SCENARIOS` is built at import time:

```python
SCENARIOS: tuple[Scenario, ...] = BASE_SCENARIOS + _load_auto_scenarios()
```

`_load_auto_scenarios()` reads:

```python
Path(__file__).resolve().parents[1] / "data" / "auto_scenarios.json"
```

If that file does not exist, it returns `()`. Otherwise it parses a JSON list of objects and constructs `Scenario` instances. Required keys are:

- `id`
- `turns`
- `expected_output`
- `expected_intent`

Optional keys and defaults:

- `expected_behavior`, default `"answer"`
- `required_facts`, default `()`
- `forbidden_facts`, default `()`
- `requirement_ids`, default `()`
- `metadata`, default `{}`

The docstring notes that observed bad cases accepted by `scripts/auto_add_regression.py` join the regression set. Because `_load_auto_scenarios()` runs during module import, changes to `data/auto_scenarios.json` are reflected when the process imports `evals.scenarios` again.

Access helpers:

- `all_scenarios()` returns `list(SCENARIOS)`.
- `by_id(scenario_id)` scans `SCENARIOS` and returns the matching `Scenario`, or raises `KeyError(scenario_id)`.

## Adapter seam

`evals/adapter.py` converts a `Scenario` into an `EvaluationCase` by executing the real target through `flywheel.app.run_target`.

### `EvaluationCase`

`EvaluationCase` is a frozen dataclass representing the concrete result of running one scenario.

| Field | Type | Populated from |
| --- | --- | --- |
| `scenario_id` | `str` | `scenario.id` |
| `input` | `str` | `scenario.input`, i.e. newline-joined `scenario.turns` |
| `turns` | `tuple[str, ...]` | `scenario.turns` |
| `actual_output` | `str` | `output.answer` from the final `TargetOutput` |
| `expected_output` | `str` | `scenario.expected_output` |
| `expected_intent` | `str` | `scenario.expected_intent` |
| `expected_behavior` | `str` | `scenario.expected_behavior`, default `"answer"` |
| `required_facts` | `tuple[str, ...]` | `scenario.required_facts` |
| `forbidden_facts` | `tuple[str, ...]` | `scenario.forbidden_facts` |
| `tools_called` | `tuple[str, ...]` | `output.tools_called` |
| `expected_tools` | `tuple[str, ...]` | `expected_tools_for(scenario)` |
| `retrieval_context` | `tuple[str, ...] \| None` | `output.retrieval_context` |
| `context` | `tuple[str, ...] \| None` | `output.context` |
| `output` | `TargetOutput \| None` | `output`, with `field(default=None, repr=False)` |

`requirement_ids` and `metadata` remain on `Scenario`; `make_case_for` does not copy them into `EvaluationCase`.

### `expected_tools_for(scenario)`

`expected_tools_for` derives expected tool calls from `scenario.expected_intent`:

| `scenario.expected_intent` | Returned `expected_tools` |
| --- | --- |
| `"unknown"` | `("route",)` |
| Anything else | `("route", "retrieve_knowledge")` |

This means guard scenarios `S8` and `S14` expect routing only, while `"bus"` and `"proof"` scenarios expect routing plus knowledge retrieval.

### `make_case_for(scenario, *, fault=None, variant=None)`

`make_case_for` is the main adapter function. It returns `tuple[EvaluationCase, TargetOutput]`.

Execution pattern:

1. Create `SessionState(session_id=f"eval-{scenario.id}")`.
2. Iterate over `scenario.turns`.
3. For each turn, call:

   ```python
   run_target(turn, fault=fault, session=session, variant=variant)
   ```

4. Assert `output is not None`.
5. Build `EvaluationCase` from the final `TargetOutput` and the scenario expectations.
6. Return `(case, output)`.

The same `SessionState` is reused across all turns in a scenario, which is what makes multi-turn scenarios such as `S3`, `S12`, and `S13` meaningful. `fault` and `variant` are keyword-only parameters forwarded unchanged to `run_target`.

`scenario.turns` must contain at least one element; otherwise `output` remains `None` and the `assert output is not None` fails. An empty string turn, as in `S14`, is valid.

## Typical usage

```python
from evals.adapter import make_case_for
from evals.scenarios import all_scenarios, by_id

for scenario in all_scenarios():
    case, target_output = make_case_for(scenario)

s1_case, s1_output = make_case_for(by_id("S1"), fault=None, variant=None)
```

Downstream code can inspect `case.actual_output`, `case.tools_called`, `case.expected_tools`, `case.required_facts`, `case.forbidden_facts`, `case.retrieval_context`, and `case.context`, or use the returned `TargetOutput` directly.

## Connections to the rest of the codebase

The primary orchestration entry points call both `all_scenarios()` and `make_case_for()`:

- `evals/runner.run_suite` iterates scenarios and builds cases through `make_case_for`.
- `evals/flywheel.run_flywheel` does the same for the flywheel loop.
- `scripts/run_suite.py` reaches `expected_tools_for` via `main → run_suite → make_case_for → expected_tools_for`.
- `scripts/run_flywheel.py` reaches both `all_scenarios` and `expected_tools_for` via `main → run_flywheel`.
- `scripts/prepare_regression_demo.py` reaches `expected_tools_for` via `main → run_suite → make_case_for → expected_tools_for`.

Regression and tooling scripts use the same seam:

- `scripts/auto_add_regression.py` uses `all_scenarios()` in `main` and `make_case_for()` in `_judge`; accepted bad cases feed the auto scenario set loaded by `_load_auto_scenarios()`.
- `scripts/compare_judges._score`, `scripts/prepare_regression_demo.score`, `scripts/run_batch_eval.score`, `scripts/export_labeling_queue.main`, and `scripts/verify_langfuse.main` call `make_case_for`.
- `scripts/compare_judges.main`, `scripts/export_labeling_queue.main`, `scripts/propose_fix.main`, `scripts/sync_langfuse.main`, `scripts/verify_langfuse.main`, and `scripts/prepare_regression_demo._judge_suite` iterate `all_scenarios()`.
- `scripts/sync_langfuse.evaluator`, `scripts/sync_langfuse.task`, and `scripts/verify_langfuse.main` use `by_id()` when a single scenario ID is needed.

Tests also depend on this module:

- `evals/test_e2e.py` iterates `all_scenarios()`.
- `evals/test_e2e.test_baseline_article_failures_are_reproduced` uses `by_id()` and `make_case_for()`.
- `tests/test_judge._judge` and `tests/test_judge.test_invalid_judge_mode_raises` use `by_id()` and `make_case_for()`.
- `tests/test_tooling.test_auto_added_scenario_is_loaded` checks `all_scenarios()` and `by_id()`.
- `tests/test_tooling.test_export_labeling_queue` uses `all_scenarios()`.

## Contributor notes

When adding a scenario:

- Use a unique `id`; changing an existing `id` changes the generated `SessionState(session_id=f"eval-{scenario.id}")`.
- Keep `turns` non-empty. Use multiple turns only when the case intentionally tests session state or clarification across turns.
- Set `expected_behavior="clarify"` for scenarios where the target should ask for missing information instead of answering directly.
- Populate `required_facts` and `forbidden_facts` with the exact strings downstream checks should look for.
- Add `requirement_ids` and `metadata` for traceability; these stay on `Scenario` and are not copied into `EvaluationCase`.
- If introducing a new `expected_intent` that should not call `retrieve_knowledge`, update `expected_tools_for`; otherwise it defaults to `("route", "retrieve_knowledge")`.
- For auto-added regressions, ensure each object in `data/auto_scenarios.json` matches the keys read by `_load_auto_scenarios()`.

---

# Evaluation Execution and Checks

## Purpose and scope

This layer executes scenario evaluations and produces comparable JSON records for regression gates, reports, and the data flywheel. It covers:

- `evals/checks.py`: deterministic exact-match checks for an `EvaluationCase`.
- `evals/runner.py`: deterministic suite execution over `all_scenarios()`.
- `evals/flywheel.py`: judge + attribution execution over `all_scenarios()`.
- CLI wrappers: `scripts/run_suite.py`, `scripts/run_flywheel.py`, `scripts/run_batch_eval.py`, `scripts/pipeline.py`, and `scripts/run_evals.sh`.

There are two evaluation styles:

1. **Deterministic suite**: `run_suite()` calls `evaluate_case()` and checks exact answer equality and exact tool trajectory equality. This is the stable regression gate.
2. **Flywheel / batch evaluation**: `run_flywheel()` and `scripts/run_batch_eval.py` call `judge_output()` and `attribute_failure()` to score faithfulness/intent and attribute failures to root causes.

## Architecture

```mermaid
flowchart TD
  Entry["CLI entry points: run_suite.py, run_flywheel.py, pipeline.py, run_batch_eval.py"] --> Sources["all_scenarios() or _scenario_from_row()"]
  Sources --> Adapter["make_case_for()"]
  Adapter --> Suite["run_suite()"]
  Suite --> Checks["evaluate_case()"]
  Adapter --> Flywheel["run_flywheel()"]
  Flywheel --> Judge["judge_output() + attribute_failure()"]
  Adapter --> Batch["run_batch_eval.score()"]
  Batch --> Judge
  Checks --> Outputs["JSON exports, reports, exit codes"]
  Judge --> Outputs
```

## Deterministic checks: `evals/checks.py`

### `CheckResult`

`CheckResult` is a frozen dataclass with three fields:

| Field | Type | Meaning |
|---|---|---|
| `passed` | `bool` | `True` only when all deterministic checks pass. |
| `score` | `float` | `1.0` when passed, `0.0` otherwise. |
| `reason` | `str` | `"ok"` on success, otherwise semicolon-joined failure reasons. |

### `evaluate_case(case: EvaluationCase) -> CheckResult`

`evaluate_case()` performs two exact checks against the `EvaluationCase` returned by `make_case_for()`:

1. **Answer equality**

   ```python
   case.actual_output != case.expected_output
   ```

   On mismatch, it appends:

   ```text
   answer mismatch: expected <expected_output!r>, got <actual_output!r>
   ```

2. **Tool trajectory equality**

   ```python
   tuple(case.tools_called) != tuple(case.expected_tools)
   ```

   The tuple conversion snapshots both sequences. Comparison is order-sensitive and length-sensitive. On mismatch, it appends:

   ```text
   tools mismatch: expected <expected_tools list!r>, got <tools_called list!r>
   ```

`passed = not reasons`. There is no partial credit: any mismatch yields `score=0.0`.

`evaluate_case()` is called directly by `run_suite()` and by tests such as `evals/test_e2e.py` (`test_scenario_passes`, `test_negative_control_wrong_answer_fails`, `test_baseline_article_failures_are_reproduced`) and `tests/test_smoke.py` (`test_smoke_happy_path`).

## Deterministic suite execution: `evals/runner.py`

### `run_suite(*, fault=None, variant=None, output_path=None) -> dict[str, Any]`

`run_suite()` executes every scenario from `all_scenarios()`:

1. Calls `make_case_for(scenario, fault=fault, variant=variant)`, which returns `(case, output)`. `make_case_for()` also relies on `expected_tools_for()` in `evals/adapter.py` to populate expected tool trajectories.
2. Calls `evaluate_case(case)`.
3. Appends one row per scenario with:
   - `id`, `input`
   - `expected_output`, `actual_output` from `case.actual_output`
   - `intent` from `output.intent`, `expected_intent`
   - `expected_tools` from `case.expected_tools`, `tools_called` from `case.tools_called`
   - `passed`, `score`, `reason` from `CheckResult`
   - `requirement_ids`

The returned record contains:

```python
{
    "run_id": uuid.uuid4().hex[:12],
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "mode": "deterministic",
    "variant": variant,
    "fault": fault,
    "scenarios": rows,
    "summary": {
        "total": len(rows),
        "passed": passed_count,
        "failed": len(rows) - passed_count,
    },
}
```

If `output_path` is provided, `run_suite()` creates parent directories and writes UTF-8 JSON using `json.dumps(record, indent=2, ensure_ascii=False) + "\n"`.

### CLI: `scripts/run_suite.py`

`scripts/run_suite.py` parses:

- `--export`: optional JSON export path.
- `--variant`: `fixed` or `baseline`; default `None`.
- `--fault`: optional demo fault name; defaults to `os.getenv("DEMO_FAULT") or None`.

It calls `run_suite(fault=args.fault, variant=args.variant, output_path=args.export)`, prints a compact summary, and returns:

- `0` when `record["summary"]["failed"] == 0`
- `1` otherwise

`scripts/prepare_regression_demo.py` also calls `run_suite()` directly as part of regression demo generation.

## Flywheel execution: `evals/flywheel.py`

### `run_flywheel(*, variant, fault=None, judge_mode=None, output_path=None) -> dict[str, Any]`

`run_flywheel()` is the judge + attribution execution path for the data flywheel.

It resolves the judge mode with:

```python
settings = get_settings()
mode = (judge_mode or settings.judge_mode).strip().lower()
```

For each scenario from `all_scenarios()`:

1. Calls `make_case_for(scenario, fault=fault, variant=variant)` to get `(case, output)`.
2. Calls `judge_output(...)` with:
   - `output`
   - `turns=scenario.turns`
   - `expected_intent`, `expected_output`
   - `required_facts`, `forbidden_facts`
   - `expected_behavior`
   - `mode=mode`
3. Calls `attribute_failure(...)` with the same scenario expectations plus `judge`.
4. If `not judge.passed`, increments `root_causes[attribution.root_cause]`.

Each row includes:

- `id`, `turns`, `expected_output`, `actual_output` from `output.answer`
- `intent` from `output.intent`, `expected_intent`
- `tools_called`, `retrieval_context`, `trace_id`
- `judge.as_dict()`
- `attribution.as_dict()`

The returned record contains:

```python
{
    "flywheel_run_id": uuid.uuid4().hex[:12],
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "variant": variant,
    "fault": fault,
    "judge_mode": mode,
    "scenarios": rows,
    "summary": {
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": round(passed / total, 4),
        "avg_faithfulness": faith_avg,
        "avg_intent_accuracy": intent_avg,
        "root_cause_counts": root_causes,
    },
}
```

`faith_avg` and `intent_avg` are rounded to two decimals from `row["judge"]["faithfulness"]["score"]` and `row["judge"]["intent_accuracy"]["score"]`. `root_cause_counts` counts only failed judge cases.

If `output_path` is provided, `run_flywheel()` writes UTF-8 JSON with parent directory creation, matching `run_suite()`.

### CLI: `scripts/run_flywheel.py`

`scripts/run_flywheel.py` runs the baseline-to-fixed flywheel:

- Calls `run_flywheel(variant="baseline", judge_mode=args.judge_mode, output_path=out_dir / "baseline.json")`.
- Calls `run_flywheel(variant="fixed", judge_mode=args.judge_mode, output_path=out_dir / "fixed.json")`.
- Calls `_write_report(out_dir, baseline, fixed)` to write `report.md`.

Arguments:

- `--out-dir`: default `results/flywheel`.
- `--judge-mode`: `rubric` or `llm`; default `None`, allowing `get_settings().judge_mode` to decide.

`_write_report()` computes:

```python
recurrence = 0.0 if b_bad == 0 else round(f_bad / b_bad, 4)
```

where `b_bad` is baseline `failed` and `f_bad` is fixed `failed`. The report includes:

- Judge mode and scenario count.
- Effect metrics table: pass rate, average faithfulness, average intent accuracy, bad case count, bad case recurrence rate.
- Baseline root-cause counts and remaining root causes after fix.
- Baseline bad cases table using `attribution["root_cause"]` and `attribution["remediation"]`.
- Design parameters section.
- “Not verified in this POC” caveats, including 100-sample human-annotated judge calibration, 300 real utterances, live LLM judge (`JUDGE_MODE=llm`), and hosted CI status references to `docs/evidence.md` and `docs/verification.md`.

The generated report describes the rubric pass definition as `faithfulness>=4 and intent_accuracy>=4 (1-5 rubric)` and notes that scenarios are synthetic fixtures derived from the WeChat article, not 300 real utterances.

`scripts/run_flywheel.py` returns:

- `0` when `fixed["summary"]["failed"] == 0`
- `1` otherwise

`run_flywheel()` is also used by tests such as `tests/test_flywheel.py`, `tests/test_attribution.py`, and `tests/test_tooling.py`.

## Batch evaluation of real utterances: `scripts/run_batch_eval.py`

`scripts/run_batch_eval.py` evaluates JSONL utterances with `make_case_for()`, `judge_output()`, and `attribute_failure()`. It does **not** call `evaluate_case()`.

### Input row parsing: `_scenario_from_row(row, index)`

Each non-blank JSONL line must provide either:

- `turns`: list of turns, or
- `input`: single utterance string

and must provide:

- `expected_output`
- `expected_intent`

`_scenario_from_row()` constructs a `Scenario` with:

- `id`: `row.get("id")` or fallback `f"B{index:04d}"`
- `turns`: tuple of strings
- `expected_output`, `expected_intent`
- `expected_behavior`: `row.get("expected_behavior", "answer")`
- `required_facts`, `forbidden_facts`, `requirement_ids`: tuples
- `metadata`: dict

Invalid JSON lines and invalid scenario rows are collected into `error_rows` rather than aborting the run.

### Scoring

The nested `score(scenario)` function:

1. Calls `make_case_for(scenario, variant=args.variant)` and uses only `output`.
2. Calls `judge_output(...)` with `mode=args.judge_mode`.
3. Calls `attribute_failure(...)`.
4. Returns a row with `id`, `turns`, `expected_intent`, `actual_intent`, `expected_output`, `actual_output`, `retrieval_context`, `judge.as_dict()`, and `attribution.as_dict()`.

Rows are scored concurrently with `ThreadPoolExecutor(max_workers=max(1, args.workers))`.

### Arguments and outputs

Arguments:

- `--input`: required JSONL path.
- `--variant`: `fixed` or `baseline`; default `fixed`.
- `--judge-mode`: `rubric` or `llm`; default `rubric`.
- `--workers`: default `4`.
- `--limit`: optional cap on parsed rows.
- `--out`: default `results/batch/eval.json`.
- `--emit-labeling-queue`: optional path for a human-labeling queue JSON file.

The output payload is:

```python
{
    "summary": summary,
    "error_rows": errors,
    "rows": rows,
}
```

`summary` includes `source`, `generated_at`, `variant`, `judge_mode`, `total`, `valid_rows`, `errors`, `passed`, `failed`, `pass_rate`, `avg_faithfulness`, `avg_intent_accuracy`, `root_cause_counts`, and `definitions`.

When `--emit-labeling-queue` is set, it writes a list of objects containing `sample_id`, `turns`, `expected_intent`, `expected_output`, `actual_intent`, `actual_output`, `retrieval_context`, and blank human-labeling fields: `human_faithfulness`, `human_intent_accuracy`, `labeler`, `labeled_at`, `notes`.

`scripts/run_batch_eval.py` returns `1` if `errors` is non-empty, otherwise `0`. Judge failures are reported in `summary` and do not by themselves change the exit code.

## Pipeline and demo gates

### `scripts/pipeline.py`

`scripts/pipeline.py` is the single-entry pipeline:

```text
suite -> flywheel -> fixes -> calibration -> regression
```

`STEPS = ("suite", "flywheel", "fixes", "calibration", "regression")`.

Arguments:

- `--out-dir`: default `results/pipeline`; relative paths are resolved under `ROOT`.
- `--steps`: comma-separated subset of `STEPS`; default all steps.
- `--judge-mode`: `rubric` or `llm`; default `rubric`.
- `--workers`: default `4`.

Unknown steps return exit code `2`. Selected steps are validated, then executed in canonical order via `_run()`.

`_run(script, args, *, expect=0)` runs each child process with `sys.executable`, `cwd=ROOT`, and an environment that sets:

- `DEMO_MODE="deterministic"`
- `LANGFUSE_TRACING_ENABLED` to its existing value or `"0"`

It captures stdout/stderr and records `stdout_tail` / `stderr_tail` only when the exit code differs from `expect`.

Step behavior:

| Step | Command pattern |
|---|---|
| `suite` | `scripts/run_suite.py
