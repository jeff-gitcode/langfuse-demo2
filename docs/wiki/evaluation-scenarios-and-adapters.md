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
| `S10` | Boundary case for proof purpose `"落户"` | `"proof"` / `"answer"` | Requires `"不在自助办理范围"` and `"HR 人工服务台"`. |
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
