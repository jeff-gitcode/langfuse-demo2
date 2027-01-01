# Other — evals

## Purpose

The `evals` test module is a pytest-based validation harness for the HR assistant POC evaluation pipeline. It does not implement scenarios, adapters, or checks itself; instead, it verifies that the existing evaluation components work together deterministically.

It covers two layers:

- **Fast smoke coverage** in `evals/test_smoke.py`: confirms the happy path for scenario `S1`.
- **End-to-end deterministic scenario coverage** in `evals/test_e2e.py`: verifies all registered scenarios pass, reproduces known baseline failures, and checks a negative control for wrong answers.

There are no internal helper functions or classes in these files. Each test function directly orchestrates the same core pattern:

```python
case, _ = make_case_for(...)
result = evaluate_case(case)
assert ...
```

## Shared execution pattern

All tests consume the same three collaborators:

- `evals.scenarios.all_scenarios()` / `evals.scenarios.by_id(...)` select scenario definitions.
- `evals.adapter.make_case_for(...)` converts a scenario into an evaluation case.
- `evals.checks.evaluate_case(case)` evaluates the case and returns a result object with `passed`, `score`, and `reason`.

`make_case_for(...)` returns a tuple; these tests use the first element as `case` and discard the second with `_`.

```mermaid
flowchart LR
  pytest["pytest"] --> smoke["test_smoke_happy_path"]
  pytest --> e2e["test_e2e.py tests"]
  smoke --> scenarios["evals.scenarios: all_scenarios() / by_id(...node[")"]"]
  e2e --> scenarios
  scenarios --> adapter["evals.adapter.make_case_for(...node[")"]"]
  adapter --> checks["evals.checks.evaluate_case(case)"]
  checks --> assertions["assert result.passed / score / reason"]
```

## Test components

| File | Function | Behavior |
| --- | --- | --- |
| `evals/test_smoke.py` | `test_smoke_happy_path` | Resolves `S1` with `by_id("S1")`, builds a default case with `make_case_for(by_id("S1"))`, and asserts `evaluate_case(case).passed`. This is the fast happy-path check for the HR assistant POC. |
| `evals/test_e2e.py` | `test_scenario_passes` | Parametrized with `@pytest.mark.parametrize("scenario", all_scenarios(), ids=lambda scenario: scenario.id)`. For every scenario returned by `all_scenarios()`, builds a default case with `make_case_for(scenario)` and asserts both `result.passed` and `result.score == 1.0`. Failure messages include `scenario.id` and `result.reason`. |
| `evals/test_e2e.py` | `test_baseline_article_failures_are_reproduced` | Parametrized over `["S1", "S2", "S3", "S4"]`. Resolves each ID with `by_id(scenario_id)`, builds a baseline case with `make_case_for(..., variant="baseline")`, and asserts `evaluate_case(case).passed is False`. This preserves regression coverage for known baseline article failures. |
| `evals/test_e2e.py` | `test_negative_control_wrong_answer_fails` | Resolves `S1` with `by_id("S1")`, injects `fault="wrong_answer"` through `make_case_for(...)`, and asserts `result.passed is False`, `result.score == 0.0`, and `"answer mismatch" in result.reason`. This verifies that the evaluator rejects an incorrect answer and reports the expected reason. |

## Behavioral contracts

The module enforces these contracts across `evals.scenarios`, `evals.adapter`, and `evals.checks`:

1. **Default scenarios pass.** Every scenario returned by `all_scenarios()` must produce a case via `make_case_for(scenario)` that evaluates with `result.passed` and `result.score == 1.0`.
2. **S1 happy path is fast and stable.** `test_smoke_happy_path` provides a minimal check that `by_id("S1")` → `make_case_for(...)` → `evaluate_case(...)` succeeds.
3. **Baseline failures remain reproducible.** For `S1`, `S2`, `S3`, and `S4`, `variant="baseline"` must still fail evaluation.
4. **Wrong answers are detected.** For `S1`, `fault="wrong_answer"` must fail with score `0.0` and a `result.reason` containing `"answer mismatch"`.

## Connection to the rest of the codebase

This module is a terminal consumer of the evaluation pipeline:

- `evals.scenarios` supplies scenario objects. `all_scenarios()` drives dynamic pytest parametrization in `test_scenario_passes`; `by_id(...)` is used for targeted scenarios in smoke, baseline, and negative-control tests.
- `evals.adapter` translates scenario definitions, optional `variant`, and optional `fault` into evaluation cases through `make_case_for(...)`.
- `evals.checks` evaluates those cases through `evaluate_case(...)` and returns the result object inspected by assertions.
- `pytest` is the only entry point. No application code imports or calls these test modules, and the test functions do not call each other.

## Running

Use the smoke test for quick feedback:

```bash
pytest evals/test_smoke.py
```

Use the end-to-end deterministic suite for full scenario coverage, baseline regression checks, and the negative control:

```bash
pytest evals/test_e2e.py
```

## Contributor notes

- Adding a scenario to `all_scenarios()` automatically adds it to `test_scenario_passes`; the new scenario must pass with `result.score == 1.0` under the default `make_case_for(scenario)` path.
- Changing baseline behavior for `S1`–`S4` requires an intentional update to `test_baseline_article_failures_are_reproduced`.
- Changing evaluator reason text may affect `test_negative_control_wrong_answer_fails`, which specifically checks for `"answer mismatch"`.
- Keep scenario construction and evaluation deterministic so these tests remain reliable regression checks.
