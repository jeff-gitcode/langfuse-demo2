# Regression Curation and Human Labeling

## Purpose

This module is a set of standalone CLI scripts under `scripts/` that support regression curation, human judge calibration, and regression demo exports:

- `scripts/auto_add_regression.py` validates observed bad cases and appends only confirmed regressions to the auto-generated regression scenario set.
- `scripts/export_labeling_queue.py` exports an unlabeled queue of scenario outputs for human scoring and judge calibration.
- `scripts/prepare_regression_demo.py` creates baseline, faulted, and reverted run exports for regression comparisons.

These scripts are entry points: the call graph shows no incoming internal Python callers. Each script resolves `ROOT = Path(__file__).resolve().parents[1]`, inserts `ROOT` and `ROOT / "src"` into `sys.path`, and then imports from `evals.*` and `flywheel.*`.

## High-level data flow

```mermaid
flowchart LR
  OBS["observed_bad_cases.json"] --> ADD["auto_add_regression.main<br/>(_to_scenario, _judge)"]
  ADD --> CASE["make_case_for<br/>(expected_tools_for)"]
  CASE --> JUDGE["judge_output<br/>(auto_add_regression._judge)"]
  JUDGE --> AUTO["auto_scenarios.json"]
  SCEN["all_scenarios()"] --> QUEUE["export_labeling_queue.main"]
  SCEN --> DEMO["prepare_regression_demo.main"]
  QUEUE --> CASE
  QUEUE --> EXPORTS["labeling_queue.json<br/>regression-demo/*.json"]
  DEMO --> RUN["run_suite → evaluate_case<br/>or _judge_suite → judge_output"]
  RUN --> EXPORTS
```

## Entry points

| Script | Default output | Primary purpose |
| --- | --- | --- |
| `scripts/auto_add_regression.py` | `data/auto_scenarios.json` | Validate observed bad cases with `baseline` and `fixed`, then append confirmed regressions. |
| `scripts/export_labeling_queue.py` | `results/human/labeling_queue.json` | Export scenario outputs with blank human scoring fields for calibration. |
| `scripts/prepare_regression_demo.py` | `results/regression-demo/` | Generate `baseline.json`, `faulted.json`, and `reverted.json` comparison exports. |

## `scripts/auto_add_regression.py`

### Behavior

`main()` reads observed bad cases from `--observed` and existing auto scenarios from `--out`. It builds two ID sets:

- `existing_ids` from the JSON list already present in `--out`, if the file exists.
- `known_ids` from `{scenario.id for scenario in all_scenarios()}`.

For each `raw` item in `observed`:

1. If `raw["id"]` is in `existing_ids` or `known_ids`, append it to `skipped` and continue.
2. Convert `raw` into a `Scenario` with `_to_scenario(raw)`.
3. Judge the scenario against both variants with `_judge(scenario, "baseline")` and `_judge(scenario, "fixed")`.
4. Accept the case only when `baseline_passes` is `False` and `fixed_passes` is `True`.
5. If rejected, append a diagnostic string to `rejected`:
   `f"{raw['id']} (baseline_passes={baseline_passes}, fixed_passes={fixed_passes})"`.
6. If accepted, append the original `raw` dict unchanged to `existing`, add its ID to `existing_ids`, and append its ID to `added`.

`main()` always writes `existing` back to `--out` using UTF-8 JSON with `ensure_ascii=False`, `indent=2`, and a trailing newline. It prints a JSON summary containing `added`, `skipped`, `rejected`, and `total_auto`, then returns `1 if rejected else 0`.

### `_to_scenario(item: dict) -> Scenario`

`_to_scenario` constructs a `Scenario` from an observed-case dict.

Required keys:

- `id`
- `turns`
- `expected_output`
- `expected_intent`

Optional keys and defaults:

| Key | Conversion / default |
| --- | --- |
| `expected_behavior` | `item.get("expected_behavior", "answer")` |
| `required_facts` | `tuple(item.get("required_facts", ()))` |
| `forbidden_facts` | `tuple(item.get("forbidden_facts", ()))` |
| `requirement_ids` | `tuple(item.get("requirement_ids", ()))` |
| `metadata` | `dict(item.get("metadata", {}))` |

`turns` is converted with `tuple(item["turns"])`.

The resulting `Scenario` is used only for judging. Accepted cases are written back as the original `raw` dict, not as the normalized `Scenario` object.

### `_judge(scenario: Scenario, variant: str) -> bool`

`_judge` calls:

```python
_, output = make_case_for(scenario, variant=variant)
```

It then calls `judge_output(...)` with:

- `turns=scenario.turns`
- `expected_intent=scenario.expected_intent`
- `expected_output=scenario.expected_output`
- `required_facts=scenario.required_facts`
- `forbidden_facts=scenario.forbidden_facts`
- `expected_behavior=scenario.expected_behavior`
- `mode="rubric"`

It returns `result.passed`.

`requirement_ids` and `metadata` are preserved on the `Scenario` by `_to_scenario`, but `_judge` does not pass them to `judge_output`.

### CLI

```bash
python scripts/auto_add_regression.py \
  --observed data/observed_bad_cases.json \
  --out data/auto_scenarios.json
```

`--out` is read if it exists, but its parent directory is not created automatically. Ensure the parent directory exists before running with a custom path.

## `scripts/export_labeling_queue.py`

### Behavior

`main()` exports an unlabeled queue for human judge calibration. Although the module docstring mentions real utterances or scenarios, the current implementation builds rows from `all_scenarios()` only.

For each `variant` in `--variants` and each `scenario` in `all_scenarios()`, it calls:

```python
_, output = make_case_for(scenario, variant=variant)
```

Each row contains:

| Field | Source |
| --- | --- |
| `sample_id` | `f"{variant}-{scenario.id}"` |
| `turns` | `list(scenario.turns)` |
| `expected_intent` | `scenario.expected_intent` |
| `expected_output` | `scenario.expected_output` |
| `expected_behavior` | `scenario.expected_behavior` |
| `required_facts` | `list(scenario.required_facts)` |
| `forbidden_facts` | `list(scenario.forbidden_facts)` |
| `actual_intent` | `output.intent` |
| `actual_output` | `output.answer` |
| `retrieval_context` | `list(output.retrieval_context or ())` |
| `human_faithfulness` | `None` |
| `human_intent_accuracy` | `None` |
| `labeler` | `""` |
| `labeled_at` | `""` |
| `notes` | `""` |

`out_path.parent.mkdir(parents=True, exist_ok=True)` is called before writing. The file is written as UTF-8 JSON with `ensure_ascii=False`, `indent=2`, and a trailing newline.

`main()` prints a JSON summary with `rows`, `out`, and a `note` instructing:

> Fill `human_*` 1-5 scores, then pass this file to `calibrate_judge.py --fixture`.

`main()` returns `0`.

### CLI

```bash
python scripts/export_labeling_queue.py \
  --variants fixed baseline \
  --out results/human/labeling_queue.json
```

`--variants` uses `nargs="*"` and defaults to `["fixed", "baseline"]`.

## `scripts/prepare_regression_demo.py`

### Behavior

`main()` creates `--out-dir` and generates three exports:

| Export name | `fault` passed to runner / judge |
| --- | --- |
| `baseline.json` | `None` |
| `faulted.json` | `"retrieval_miss"` |
| `reverted.json` | `None` |

The `candidates` tuple is:

```python
(
    ("baseline", None),
    ("faulted", "retrieval_miss"),
    ("reverted", None),
)
```

For each candidate, `target = out_dir / f"{name}.json"`.

### Default exact mode: offline gate

When `--judge-mode` is omitted, `main()` calls:

```python
record = run_suite(fault=fault, variant="fixed", output_path=target)
```

This path uses exact deterministic checks through `evals.runner.run_suite`, which reaches `evaluate_case` in `evals/checks.py`. It is the offline gate path.

Note that the `baseline` and `reverted` candidates both use `variant="fixed"` and `fault=None`; they are separate exports with the same run parameters. The `faulted` candidate uses `fault="retrieval_miss"`.

### Judge mode: `_judge_suite`

When `--judge-mode rubric` or `--judge-mode llm` is supplied, `main()` calls `_judge_suite(fault=fault, judge_mode=args.judge_mode, workers=args.workers)` and writes the returned record to `target`.

`_judge_suite` loads `scenarios = all_scenarios()` and defines a nested `score(scenario)` function:

1. Calls `make_case_for(scenario, fault=fault, variant="fixed")`.
2. Calls `judge_output(...)` with `mode=judge_mode` and the scenario fields:
   - `turns`
   - `expected_intent`
   - `expected_output`
   - `required_facts`
   - `forbidden_facts`
   - `expected_behavior`
3. Computes:
   ```python
   average = round((judge.faithfulness.score + judge.intent_accuracy.score) / 10, 2)
   ```
4. Returns a row with:
   - `id`: `scenario.id`
   - `input`: `scenario.input`
   - `actual_output`: `output.answer`
   - `passed`: `judge.passed`
   - `score`: `average`
   - `reason`: `f"faithfulness={judge.faithfulness.score}; intent_accuracy={judge.intent_accuracy.score}"`
   - `judge`: `judge.as_dict()`

Rows are computed with `ThreadPoolExecutor(max_workers=max(1, workers))` and `pool.map(score, scenarios)`.

The returned record contains:

| Field | Value |
| --- | --- |
| `run_id` | `uuid.uuid4().hex[:12]` |
| `timestamp` | `datetime.now(timezone.utc).isoformat()` |
| `mode` | `"deterministic"` |
| `variant` | `"fixed"` |
| `fault` | `fault` |
| `judge_mode` | `judge_mode` |
| `scenarios` | scored rows |
| `summary` | `{"total": len(rows), "passed": passed, "failed": len(rows) - passed}` |

`mode` is set to `"deterministic"` even in judge mode; the selected judge mode is recorded in `judge_mode`.

`--judge-mode llm` is opt-in and calls the live OpenCode model. It is never part of the offline gate.

`main()` prints one line per candidate:

```text
{name}: {summary['passed']}/{summary['total']} passed (fault={fault}, judge_mode={args.judge_mode or 'exact'})
```

`main()` returns `0`.

### CLI

```bash
# Offline gate / exact deterministic checks
python scripts/prepare_regression_demo.py --out-dir results/regression-demo

# Rubric judge comparison
python scripts/prepare_regression_demo.py \
  --judge-mode rubric \
  --workers 4

# Opt-in live LLM judge comparison
python scripts/prepare_regression_demo.py \
  --judge-mode llm \
  --workers 4
```

## Connections to the rest of the codebase

| External component | Used by | Role |
| --- | --- | --- |
| `evals.scenarios.all_scenarios()` | `auto_add_regression.main`, `export_labeling_queue.main`, `prepare_regression_demo.main`, `_judge_suite` | Supplies the known `Scenario` set. Also used by `auto_add_regression.main` to build `known_ids` and avoid duplicate IDs. |
| `evals.scenarios.Scenario` | `_to_scenario` | Normalizes observed bad-case dicts for judging. |
| `evals.adapter.make_case_for()` | `_judge`, `export_labeling_queue.main`, `_judge_suite.score` | Produces the output for a scenario, variant, and optional fault. The call path reaches `expected_tools_for` in `evals/adapter.py`. |
| `evals.runner.run_suite()` | `prepare_regression_demo.main` | Runs exact deterministic suite checks in default demo mode and writes the target JSON. The call path reaches `evaluate_case` in `evals/checks.py`. |
| `flywheel.judge.judge_output()` | `_judge`, `_judge_suite.score` | Scores outputs with `mode="rubric"` or `mode=judge_mode`; returns `passed`, `faithfulness.score`, `intent_accuracy.score`, and `as_dict()`. |
| `calibrate_judge.py --fixture` | Mentioned by `export_labeling_queue.main` output note | Downstream calibration step for the completed human-labeled queue. |

## Operational notes

- `auto_add_regression.py` accepts a case only when the `baseline` variant fails the rubric judge and the `fixed` variant passes it. Rejected cases are reported in the JSON summary and are not appended.
- `auto_add_regression.py` returns exit code `1` when any observed case is rejected, even if other cases are accepted and written.
- Duplicate IDs are skipped, not rejected. IDs already present in `--out` or in `all_scenarios()` are skipped.
- Accepted observed cases are appended as raw dicts. Keep them compatible with `_to_scenario` so future runs can judge them.
- `export_labeling_queue.py` creates its output parent directory. `prepare_regression_demo.py` creates `--out-dir`. `auto_add_regression.py` does not create the parent directory for `--out`.
- All JSON files are written with UTF-8 encoding, `ensure_ascii=False`, `indent=2`, and a trailing newline.
- Use `prepare_regression_demo.py` without `--judge-mode` for the offline gate. Use `--judge-mode llm` only when a live OpenCode model call is intended.

## Contributor guidance

- When changing the observed-case schema, update `_to_scenario` and ensure existing `data/auto_scenarios.json` entries remain loadable.
- When changing judge criteria for regression acceptance, update `_judge` in `scripts/auto_add_regression.py`; it currently hard-codes `mode="rubric"`.
- When changing demo comparison behavior, check both paths in `prepare_regression_demo.main`: exact mode through `run_suite`, and judge mode through `_judge_suite`.
- When adding fields to the human labeling queue, update the row construction in `export_labeling_queue.main` and keep the printed `calibrate_judge.py --fixture` workflow in mind.
