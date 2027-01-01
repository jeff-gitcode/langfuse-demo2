# Failure Attribution and Regression Management

## Purpose

This module covers two related workflows:

1. **Failure attribution**: given a `TargetOutput` and a `JudgeResult`, classify a failed trace with a root cause, evidence, and remediation text.
2. **Regression management**: validate observed bad cases, generate baseline/faulted/reverted run exports, and compare run exports to detect regressions.

The library code lives in `src/flywheel/attribution.py` and `src/flywheel/compare.py`. The CLI entrypoints live in `scripts/auto_add_regression.py`, `scripts/prepare_regression_demo.py`, and `scripts/compare_runs.py`.

## Architecture at a glance

```mermaid
flowchart LR
  A[auto_add_regression.py] --> B[_judge + _to_scenario]
  B --> C[make_case_for + judge_output]
  A --> D[all_scenarios]
  E[prepare_regression_demo.py] --> F[run_suite / _judge_suite]
  F --> C
  F --> G[baseline / faulted / reverted JSON]
  G --> H[compare_runs.py]
  H --> I[compare_records]
  C -. TargetOutput + JudgeResult .-> J[attribute_failure]
```

## Key components

### Root-cause attribution: `src/flywheel/attribution.py`

`attribute_failure` labels low-score or failed traces using `ROOT_CAUSES` and `REMEDIATION`.

```python
ROOT_CAUSES = (
    "routing_error",
    "retrieval_miss",
    "slot_stuck",
    "prompt_ambiguity",
    "answer_mismatch",
)
```

The module docstring refers to the article's four causes; the implementation also includes `answer_mismatch` as the fallback label when a judge failure does not match the more specific rules. Passing traces receive `root_cause="none"` and `is_bad_case=False`.

#### `Attribution`

`Attribution` is a frozen dataclass with:

- `root_cause: str`
- `evidence: str`
- `remediation: str`
- `is_bad_case: bool`

`Attribution.as_dict()` serializes those four fields into a plain dictionary.

#### `attribute_failure(...)`

```python
def attribute_failure(
    output: TargetOutput,
    judge: JudgeResult,
    *,
    expected_intent: str,
    expected_output: str,
    required_facts: Sequence[str] = (),
    forbidden_facts: Sequence[str] = (),
    expected_behavior: str = "answer",
    turns: Sequence[str] = (),
    purpose_words: Sequence[str] = ("签证", "贷款", "租房", "入职", "背调", "落户", "担保"),
) -> Attribution:
```

Inputs come from `flywheel.run_context.TargetOutput` and `flywheel.judge.JudgeResult`. `expected_output` is part of the signature but is not used by the current decision rules.

Helpers:

- `_step(output, name)` scans `output.trace` and returns the first step whose `step.name == name`, or `{}` if absent.
- `_purpose_provided(turns, purpose_words)` joins `turns` with newlines and checks whether any word in `purpose_words` appears as a substring.

The function reads these trace steps:

- `route`: uses `matched_rule` in evidence for routing errors.
- `slots`: reads `slots` dictionary, especially `slots.get("purpose")`.
- `retrieve`: reads `sources` in evidence for retrieval errors.
- `generate`: reads `branch`.

It also uses `output.intent`, `output.retrieval_context`, `judge.passed`, `judge.faithfulness.score`, and `judge.intent_accuracy.score`.

#### Decision order

Rules are evaluated in this order. The first matching rule wins.

| Order | Root cause | Condition | Evidence focus |
| --- | --- | --- | --- |
| 1 | `none` | `judge.passed` is true | Judge passed; not a bad case. |
| 2 | `routing_error` | `output.intent != expected_intent` | Actual intent, expected intent, and `route.get("matched_rule")`. |
| 3 | `slot_stuck` | `branch in {"ask_purpose", "clarify_type"}` and `not slots.get("purpose")` and `_purpose_provided(turns, purpose_words)` | User turns already contain a purpose word, but `purpose` slot is still empty. |
| 4 | `retrieval_miss` | `expected_behavior == "answer"` and either `missing_required` or `stale_present` is non-empty | `context_text = "\n".join(output.retrieval_context or ())`; missing `required_facts`, stale `forbidden_facts`, and `_step(output, "retrieve").get("sources", [])`. |
| 5 | `prompt_ambiguity` | `expected_behavior == "clarify"` or `branch == "auto_submit"` | Intent/retrieval assumed correct, but generation branch submitted or answered without clarification. |
| 6 | `answer_mismatch` | Fallback for any failed judge result not matched above | Judge scores `faithfulness` and `intent_accuracy`. |

`missing_required` is computed as:

```python
[fact for fact in required_facts if fact not in context_text]
```

`stale_present` is computed as:

```python
[fact for fact in forbidden_facts if fact in context_text]
```

#### `REMEDIATION`

`REMEDIATION` maps each root cause to a Chinese remediation string returned in `Attribution.remediation`:

- `routing_error`: add routing rules / few-shot examples for keyword-less phrasings such as "去总部 + 几点".
- `retrieval_miss`: update the knowledge base, remove old archives, add alias mappings such as "总部班车=通勤车", and increase `top_k`.
- `slot_stuck`: write slot state back into session context so already-provided slots are not asked again.
- `prompt_ambiguity`: rewrite the system prompt to confirm type and purpose when information is incomplete; consultation questions should answer policy only, not submit applications.
- `answer_mismatch`: manually review the case, add it to the evaluation set, and inspect the generation template.

### Run-record regression comparison: `src/flywheel/compare.py`

`compare_records` compares two run export dictionaries and returns a list of regression records.

```python
def compare_records(
    baseline: dict[str, Any],
    candidate: dict[str, Any],
    *,
    tolerance: float = 0.05,
) -> list[dict[str, Any]]:
```

It indexes both exports by `scenario["id"]` from `baseline.get("scenarios", [])` and `candidate.get("scenarios", [])`, then iterates over baseline scenario IDs only. Candidate-only scenarios are ignored. IDs should be unique; the dictionary comprehensions use the last duplicate if IDs repeat.

Regression kinds:

| `kind` | Condition | Notes |
| --- | --- | --- |
| `missing_candidate_scenario` | Baseline ID is absent from candidate scenarios | `candidate_passed` and `candidate_score` are `None`. |
| `pass_to_fail` | `bool(base.get("passed"))` is true and `bool(cand.get("passed"))` is false | Takes precedence over `score_drop` for the same scenario. |
| `score_drop` | `base_score - cand_score > tolerance` | Uses `float(base.get("score") or 0.0)` and `float(cand.get("score") or 0.0)`, so missing scores are treated as `0.0`. The comparison is strict `> tolerance`. |

Each returned record includes `id`, `kind`, `baseline_passed`, `candidate_passed`, `baseline_score`, and `candidate_score`.

## CLI scripts

All three scripts insert the repository root and `ROOT / "src"` into `sys.path` before importing from `evals` and `flywheel`.

### `scripts/auto_add_regression.py`

Validates observed bad cases and appends accepted cases to the auto regression scenario set.

```bash
python scripts/auto_add_regression.py \
  --observed data/observed_bad_cases.json \
  --out data/auto_scenarios.json
```

Arguments:

- `--observed`, default `data/observed_bad_cases.json`: JSON list of observed bad case dictionaries.
- `--out`, default `data/auto_scenarios.json`: JSON list of already-stored auto scenarios. If missing, it starts from `[]`.

The script loads:

- `observed` from `--observed`
- `existing` from `--out`, if present
- `existing_ids = {item["id"] for item in existing}`
- `known_ids = {scenario.id for scenario in all_scenarios()}`

For each raw observed case:

1. If `raw["id"]` is in `existing_ids` or `known_ids`, append to `skipped` and continue.
2. Convert the raw dictionary with `_to_scenario(raw)`.
3. Run `_judge(scenario, "baseline")` and `_judge(scenario, "fixed")`.
4. Accept only when `baseline_passes` is `False` and `fixed_passes` is `True`.
5. Otherwise append `"{raw['id']} (baseline_passes={baseline_passes}, fixed_passes={fixed_passes})"` to `rejected`.
6. On acceptance, append the original `raw` dictionary to `existing` and add its ID to `existing_ids`.

`_to_scenario(item)` constructs an `evals.scenarios.Scenario` with:

- Required keys: `id`, `turns`, `expected_output`, `expected_intent`
- Optional keys with defaults:
  - `expected_behavior`: `"answer"`
  - `required_facts`: `()`
  - `forbidden_facts`: `()`
  - `requirement_ids`: `()`
  - `metadata`: `{}`

`turns`, `required_facts`, `forbidden_facts`, and `requirement_ids` are converted to tuples; `metadata` is copied with `dict(...)`.

`_judge(scenario, variant)` calls:

```python
_, output = make_case_for(scenario, variant=variant)
result = judge_output(
    output,
    turns=scenario.turns,
    expected_intent=scenario.expected_intent,
    expected_output=scenario.expected_output,
    required_facts=scenario.required_facts,
    forbidden_facts=scenario.forbidden_facts,
    expected_behavior=scenario.expected_behavior,
    mode="rubric",
)
return result.passed
```

The script always writes `existing` back to `--out` with `ensure_ascii=False`, `indent=2`, and a trailing newline. It prints a JSON summary with keys `added`, `skipped`, `rejected`, and `total_auto`.

Exit code:

- `0` if no cases were rejected
- `1` if any case was rejected

Skipped duplicate IDs do not cause a non-zero exit.

### `scripts/prepare_regression_demo.py`

Creates baseline, faulted, and reverted run exports for regression demos.

```bash
python scripts/prepare_regression_demo.py --out-dir results/regression-demo
```

Arguments:

- `--out-dir`, default `results/regression-demo`
- `--judge-mode`, choices `rubric` or `llm`, default `None`
- `--workers`, default `4`, used for judge-mode concurrency

The generated candidates are:

```python
(
    ("baseline", None),
    ("faulted", "retrieval_miss"),
    ("reverted", None),
)
```

For each candidate, the target file is `out_dir / f"{name}.json"`.

Default mode (`--judge-mode` omitted) uses exact deterministic checks through `run_suite`:

```python
record = run_suite(fault=fault, variant="fixed", output_path=target)
```

This is the offline gate path. In the call graph, `run_suite` connects to `all_scenarios`, `make_case_for` → `expected_tools_for`, and `evaluate_case`.

When `--judge-mode rubric|llm` is supplied, `_judge_suite` builds the record instead:

- Calls `all_scenarios()`.
- Uses `ThreadPoolExecutor(max_workers=max(1, workers))` and `pool.map(score, scenarios)`.
- The nested `score(scenario)` calls `make_case_for(scenario, fault=fault, variant="fixed")` and `judge_output(..., mode=judge_mode)`.
- Each row contains:
  - `id`: `scenario.id`
  - `input`: `scenario.input`
  - `actual_output`: `output.answer`
  - `passed`: `judge.passed`
  - `score`: `round((judge.faithfulness.score + judge.intent_accuracy.score) / 10, 2)`
  - `reason`: `f"faithfulness={judge.faithfulness.score}; intent_accuracy={judge.intent_accuracy.score}"`
  - `judge`: `judge.as_dict()`
- The record contains `run_id`, `timestamp`, `mode="deterministic"`, `variant="fixed"`, `fault`, `judge_mode`, `scenarios`, and `summary` with `total`, `passed`, and `failed`.

`--judge-mode llm` is opt-in and calls the live OpenCode model; it is never part of the offline gate.

For each generated file, the script prints:

```text
{name}: {summary['passed']}/{summary['total']} passed (fault={fault}, judge_mode={args.judge_mode or 'exact'})
```

`main()` returns `0`.

### `scripts/compare_runs.py`

Compares two run exports and exits non-zero when regressions are detected.

```bash
python scripts/compare_runs.py \
  results/regression-demo/baseline.json \
  results/regression-demo/faulted.json
```

Arguments:

- `baseline`: path to baseline run export JSON
- `candidate`: path to candidate run export JSON
- `--tolerance`, default `0.05`

The script loads both JSON files, calls:

```python
regressions = compare_records(baseline, candidate, tolerance=args.tolerance)
```

If regressions exist, it prints:

```text
REGRESSION: {len(regressions)} scenario(s) regressed (tolerance={args.tolerance})
```

followed by one `json.dumps(regression, sort_keys=True, ensure_ascii=False)` line per regression, and returns `1`.

Otherwise it prints:

```text
OK: no regression (tolerance={args.tolerance})
```

and returns `0`.

## Data contracts

### Observed bad case JSON

Used by `scripts/auto_add_regression.py --observed`. It is a JSON list of dictionaries compatible with `_to_scenario` and `Scenario`:

```json
[
  {
    "id": "case-id",
    "turns": ["user turn 1", "user turn 2"],
    "expected_output": "expected answer",
    "expected_intent": "expected intent label",
    "expected_behavior": "answer",
    "required_facts": ["fact that must be in retrieval context"],
    "forbidden_facts": ["stale fact that must not be in retrieval context"],
    "requirement_ids": [],
    "metadata": {}
  }
]
```

Only `id`, `turns`, `expected_output`, and `expected_intent` are required by `_to_scenario`. The remaining fields default as described above.

### Run export JSON

Used by `scripts/compare_runs.py` and produced by `scripts/prepare_regression_demo.py`. `compare_records` only requires a top-level `scenarios` list where each item has `id`, `passed`, and `score`:

```json
{
  "scenarios": [
    {
      "id": "scenario-id",
      "passed": true,
      "score": 1.0
    }
  ]
}
```

Judge-mode exports from `_judge_suite` additionally include `run_id`, `timestamp`, `mode`, `variant`, `fault`, `judge_mode`, `summary`, and richer per-scenario fields such as `input`, `actual_output`, `reason`, and `judge`.

## Connections to the rest of the codebase

- `evals.scenarios.Scenario` and `all_scenarios()` define the scenario set. `auto_add_regression.py` uses `all_scenarios()` to avoid duplicating built-in scenario IDs; `prepare_regression_demo.py` uses `all_scenarios()` both through `run_suite` and directly in `_judge_suite`.
- `evals.adapter.make_case_for` builds the target output for a scenario. In `auto_add_regression.py`, `_judge` calls `make_case_for(scenario, variant=variant)`. In `_judge_suite`, the nested `score` calls `make_case_for(scenario, fault=fault, variant="fixed")`. The call graph shows `make_case_for` connecting onward to `expected_tools_for`.
- `evals.runner.run_suite` is used by the default deterministic path in `prepare_regression_demo.py`. Its execution flow includes `all_scenarios`, `make_case_for` → `expected_tools_for`, and `evaluate_case`.
- `flywheel.judge.judge_output` produces the `JudgeResult` used by `_judge`, `_judge_suite`, and `attribute_failure`. Relevant fields are `passed`, `faithfulness.score`, `intent_accuracy.score`, and `as_dict()`.
- `flywheel.run_context.TargetOutput` supplies `intent`, `trace`, `retrieval_context`, and `answer` to attribution and judge-mode exports.
- `attribute_failure` consumes `TargetOutput` and `JudgeResult`; it calls `_step` and `_purpose_provided` internally. In the current call graph, no
