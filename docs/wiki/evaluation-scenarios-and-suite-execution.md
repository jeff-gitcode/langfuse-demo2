# Evaluation Scenarios and Suite Execution

`evals` is the deterministic evaluation layer for the HR admin assistant. It defines representative scenarios, adapts them into real target calls, evaluates the resulting outputs, and exports comparable run records. `evals/__init__.py` describes the package as the layer for “scenarios, adapter, deterministic checks, runner, flywheel.”

The primary execution path is:

- `evals/scenarios.py`: defines `Scenario`, `BASE_SCENARIOS`, auto-loaded regression scenarios, `all_scenarios()`, and `by_id()`.
- `evals/adapter.py`: converts a `Scenario` into an `EvaluationCase` by calling the real target through `flywheel.app.run_target`.
- `evals/runner.py`: runs every scenario, calls `evals.checks.evaluate_case`, builds a JSON-compatible run record, and optionally writes an export.
- `scripts/run_suite.py`: CLI entry point for running the suite and returning a process exit code.
- `scripts/probe_target.py`: small readiness probe for the deterministic target.
- `scripts/run_evals.sh`: full demo gate that runs tests, probe checks, the scenario suite, flywheel comparison, fix proposals, judge calibration, and regression demos.

## Execution Flow

```mermaid
flowchart LR
  CLI["scripts/run_suite.py main"] --> Runner["evals/runner.py run_suite"]
  Runner --> All["evals/scenarios.py all_scenarios"]
  Auto["data/auto_scenarios.json"] --> Scenarios["SCENARIOS = BASE_SCENARIOS + auto"]
  Scenarios --> All
  Runner --> Adapter["evals/adapter.py make_case_for"]
  Adapter --> ExpectedTools["expected_tools_for"]
  Adapter --> Target["flywheel.app run_target"]
  Runner --> Checks["evals/checks.py evaluate_case"]
  Runner --> Export["record / optional JSON export"]
```

The suite runner does not call the target directly. It iterates `all_scenarios()`, delegates target execution and case construction to `make_case_for()`, and delegates scoring to `evaluate_case()`.

## Scenario Model

`evals/scenarios.py` defines the frozen dataclass `Scenario`:

| Field | Type | Purpose |
| --- | --- | --- |
| `id` | `str` | Stable scenario identifier, e.g. `"S1"`. |
| `turns` | `tuple[str, ...]` | One or more user turns. Multi-turn scenarios replay these in order against one session. |
| `expected_output` | `str` | Expected assistant answer. |
| `expected_intent` | `str` | Expected routed intent, e.g. `"bus"`, `"proof"`, or `"unknown"`. |
| `expected_behavior` | `str` | `"answer"` by default; `"clarify"` for clarification scenarios. |
| `required_facts` | `tuple[str, ...]` | Facts expected in the answer. |
| `forbidden_facts` | `tuple[str, ...]` | Facts that must not appear in the answer. |
| `requirement_ids` | `tuple[str, ...]` | Requirement traceability IDs exported in run rows. |
| `metadata` | `dict[str, str]` | Extra descriptive metadata, commonly `article_failure` and `layer`. |

`Scenario.input` is a property returning `"\n".join(self.turns)`. It is used as the `input` field on `EvaluationCase` and in exported run rows.

### Base Scenario Coverage

`BASE_SCENARIOS` contains `S1` through `S15`, derived from representative HR admin assistant failures in the data-flywheel article.

| Group | IDs | Coverage |
| --- | --- | --- |
| Bus routing and retrieval | `S1`, `S2`, `S6`, `S11`, `S15` | Routing without the literal `班车` keyword, latest timetable, reverse direction, next-week date handling, and generic `总部班车` phrasing. |
| Proof slot handling | `S3`, `S5`, `S9`, `S10`, `S12`, `S13` | Proof type, purpose, copy count, multi-turn slot carry, and unsupported-purpose boundary handling. |
| Clarification | `S4`, `S7` | `expected_behavior="clarify"` when the user request is ambiguous. |
| Guard | `S8`, `S14` | Unknown or empty input with `expected_intent="unknown"`. |

`metadata["article_failure"]` records the article failure category, such as `"routing_error"`, `"retrieval_miss"`, `"slot_stuck"`, `"prompt_ambiguity"`, or `"none"`. `metadata["layer"]` records the evaluation layer, such as `"end-to-end"`, `"multi-turn"`, `"guard"`, or `"boundary"`.

### Auto-Loaded Regression Scenarios

`SCENARIOS` is built at import time:

```python
SCENARIOS: tuple[Scenario, ...] = BASE_SCENARIOS + _load_auto_scenarios()
```

`_load_auto_scenarios()` reads `data/auto_scenarios.json` relative to the repository root. If the file does not exist, it returns `()`. Each JSON item is converted into a `Scenario` using:

- Required keys: `id`, `turns`, `expected_output`, `expected_intent`
- Optional keys: `expected_behavior`, `required_facts`, `forbidden_facts`, `requirement_ids`, `metadata`

Observed bad cases accepted by `scripts/auto_add_regression.py` join the regression set through this file. Because `SCENARIOS` is computed at import time, changes to `data/auto_scenarios.json` require a new Python process to take effect.

`all_scenarios()` returns `list(SCENARIOS)`. `by_id(scenario_id)` performs a linear lookup over `SCENARIOS` and raises `KeyError(scenario_id)` when no scenario matches.

## Adapter Seam

`evals/adapter.py` is the boundary between declarative scenarios and the real target implementation.

### `EvaluationCase`

`EvaluationCase` is a frozen dataclass containing the data needed by deterministic checks:

| Field | Source |
| --- | --- |
| `scenario_id` | `scenario.id` |
| `input` | `scenario.input` |
| `turns` | `scenario.turns` |
| `actual_output` | `output.answer` from the final `TargetOutput` |
| `expected_output` | `scenario.expected_output` |
| `expected_intent` | `scenario.expected_intent` |
| `expected_behavior` | `scenario.expected_behavior` |
| `required_facts` | `scenario.required_facts` |
| `forbidden_facts` | `scenario.forbidden_facts` |
| `tools_called` | `output.tools_called` |
| `expected_tools` | `expected_tools_for(scenario)` |
| `retrieval_context` | `output.retrieval_context` |
| `context` | `output.context` |
| `output` | Final `TargetOutput`, stored with `repr=False` |

### `expected_tools_for(scenario)`

`expected_tools_for()` derives expected tool calls from `scenario.expected_intent`:

```python
if scenario.expected_intent == "unknown":
    return ("route",)
return ("route", "retrieve_knowledge")
```

Unknown-intent guard scenarios expect only routing. Bus and proof scenarios expect routing followed by knowledge retrieval.

### `make_case_for(scenario, *, fault=None, variant=None)`

`make_case_for()` returns `tuple[EvaluationCase, TargetOutput]`:

1. Creates `SessionState(session_id=f"eval-{scenario.id}")`.
2. Loops over `scenario.turns`, calling:

   ```python
   output = run_target(turn, fault=fault, session=session, variant=variant)
   ```

3. Asserts `output is not None`.
4. Builds an `EvaluationCase` from the final `TargetOutput` and the scenario expectations.
5. Returns `(case, output)`.

For multi-turn scenarios such as `S3`, `S12`, and `S13`, the same `SessionState` is reused across turns. The `EvaluationCase` records the final turn’s `TargetOutput`; session state is what allows earlier turns to affect the final answer.

`fault` and `variant` are pass-through controls for regression and flywheel experiments. They are forwarded unchanged to `flywheel.app.run_target`.

## Suite Execution

`evals/runner.py` defines `run_suite(*, fault=None, variant=None, output_path=None) -> dict[str, Any]`.

For each scenario from `all_scenarios()`, `run_suite()`:

1. Calls `make_case_for(scenario, fault=fault, variant=variant)`.
2. Calls `evaluate_case(case)` from `evals/checks.py`.
3. Appends a row containing:

| Key | Value |
| --- | --- |
| `id` | `scenario.id` |
| `input` | `scenario.input` |
| `expected_output` | `scenario.expected_output` |
| `actual_output` | `case.actual_output` |
| `intent` | `output.intent` |
| `expected_intent` | `scenario.expected_intent` |
| `expected_tools` | `list(case.expected_tools)` |
| `tools_called` | `list(case.tools_called)` |
| `passed` | `result.passed` |
| `score` | `result.score` |
| `reason` | `result.reason` |
| `requirement_ids` | `list(scenario.requirement_ids)` |

The returned record has:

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

If `output_path` is provided, `run_suite()` creates the parent directory with `path.parent.mkdir(parents=True, exist_ok=True)` and writes UTF-8 JSON using `json.dumps(record, indent=2, ensure_ascii=False) + "\n"`. This preserves Chinese scenario text in exports.

`run_suite()` returns the record even when scenarios fail. Exit-code handling belongs to the CLI.

## CLI Entry Point

`scripts/run_suite.py` bootstraps `sys.path` with the repository root and `ROOT / "src"`, then calls `run_suite()` from `evals.runner`.

Arguments:

| Argument | Behavior |
| --- | --- |
| `--export` | Optional path for the JSON run export. |
| `--variant` | Choices: `"fixed"`, `"baseline"`; default `None`. |
| `--fault` | Optional demo fault name; defaults to `os.getenv("DEMO_FAULT") or None`. |

`main()` prints a compact JSON summary containing `variant`, `fault`, `summary`, and `export`, then returns `0` when `record["summary"]["failed"] == 0` and `1` otherwise.

Typical invocation from `scripts/run_evals.sh`:

```bash
uv run python scripts/run_suite.py --variant fixed --export "$RESULTS_DIR/run_export.json"
```

## Readiness Probe

`scripts/probe_target.py` is a focused readiness check for the deterministic target. It defines `CHECKS`, a tuple of four cases:

1. `"bus route without 班车 keyword"` — `S1`-style routing without the literal `班车` keyword.
2. `"bus timetable latest version"` — `S2`-style latest timetable retrieval.
3. `"proof answer with slots"` — `S5`-style proof answer with type, purpose, and copy count.
4. `"unknown intent guard"` — `S8`-style unknown-intent guard.

`main()` calls `run_target(query)` with default arguments and checks both exact `output.answer` equality and exact `tuple(output.tools_called)` equality against the expected tool tuple. It prints `target probe: <passed>/<total> checks passed`, prints each failure as `FAIL ...`, and returns `1` if any check failed.

Unlike `run_suite()`, the probe does not use `Scenario`, `EvaluationCase`, or `evaluate_case()`. It is a fast exact-match check on representative target behavior.

## Full Demo Gate

`scripts/run_evals.sh` orchestrates the full offline demo. It sets:

- `RESULTS_DIR="${RESULTS_DIR:-results/final}"`
- `DEMO_MODE="${DEMO_MODE:-deterministic}"`
- `LANGFUSE_TRACING_ENABLED="${LANGFUSE_TRACING_ENABLED:-0}"`
- `PYTEST_ADDOPTS` with `--basetemp=.pytest-tmp`
- `unset DEMO_FAULT` so the deterministic suite is not accidentally fault-injected

It then runs, in order:

1. `uv run pytest -q`
2. `uv run python scripts/probe_target.py`
3. `uv run python scripts/check_markdown.py`
4. `uv run python scripts/run_suite.py --variant fixed --export "$RESULTS_DIR/run_export.json"`
5. `uv run python scripts/run_flywheel.py --out-dir "$RESULTS_DIR/flywheel"`
6. `uv run python scripts/propose_fix.py ...`
7. `uv run python scripts/calibrate_judge.py --out "$RESULTS_DIR/calibration.json"`
8. `uv run python scripts/prepare_regression_demo.py --out-dir "$RESULTS_DIR/regression-demo"`
9. `uv run python scripts/compare_runs.py` checks that the faulted regression exits `1` and the reverted regression exits `0`

The script ends with `== all demo gates passed ==` only if every gate succeeds.

## Connections to the Rest of the Codebase

The evaluation layer is a shared seam used by tests, tooling, flywheel analysis, and regression demos.

- **Target execution**: `make_case_for()` calls `flywheel.app.run_target` with `SessionState` and `TargetOutput` from `flywheel.run_context`.
- **Deterministic scoring**: `run_suite()` calls `evals.checks.evaluate_case(case)` and exports `result.passed`, `result.score`, and `result.reason`.
- **Flywheel comparison**: `evals/flywheel.py` `run_flywheel()` uses `all_scenarios()` and `make_case_for()` to compare baseline and fixed behavior. `scripts/run_flywheel.py` invokes it from `scripts/run_evals.sh`.
- **Regression demos**: `scripts/prepare_regression_demo.py` uses `run_suite()`, `all_scenarios()`, and `make_case_for()`; `scripts/compare_runs.py` checks expected pass/fail transitions.
- **Auto regression**: `scripts/auto_add_regression.py` uses `all_scenarios()` and `make_case_for()` in `_judge()`. Accepted bad cases become part of `data/auto_scenarios.json` and are loaded by `_load_auto_scenarios()`.
- **Tests and judge tooling**: `evals/test_e2e.py`, `tests/test_judge.py`, and `tests/test_tooling.py` use `all_scenarios()`, `by_id()`, and `make_case_for()` to verify baseline article failures, negative controls, judge behavior, and auto-scenario loading.
- **Labeling and Langfuse tooling**: `scripts/export_labeling_queue.py`, `scripts/sync_langfuse.py`, and `scripts/verify_langfuse.py` consume scenarios and cases through `all_scenarios()`, `by_id()`, and `make_case_for()`.
- **Fix proposals and judge comparison**: `scripts/propose_fix.py` and `scripts/compare_judges.py` use the same scenario/case seam to generate reports and compare judgments.

## Contributing Notes

- Add new base cases to `BASE_SCENARIOS` with a unique `id`, explicit `turns`, `expected_output`, `expected_intent`, and any `required_facts`, `forbidden_facts`, `requirement_ids`, and `metadata` needed by checks.
- Use `expected_behavior="clarify"` for scenarios where the correct response asks for missing information instead of completing a request.
- If a new `expected_intent` is introduced, update `expected_tools_for()`; otherwise it will default to `("route", "retrieve_knowledge")` for every non-`"unknown"` intent.
- For auto-added regressions, ensure `data/auto_scenarios.json` entries match the keys consumed by `_load_auto_scenarios()`. Restart the process after editing the file because `SCENARIOS` is built at import time.
- Use `make_case_for()` when you need the full `EvaluationCase` or `TargetOutput`, including `retrieval_context`, `context`, and `output`. `run_suite()` exports a smaller row-oriented record.
- Use `scripts/run_suite.py` for focused suite runs and `scripts/run_evals.sh` for the full demo gate.
- `probe_target.py` uses exact answer and tool-sequence equality; update `CHECKS` intentionally when target wording or tool behavior changes.
