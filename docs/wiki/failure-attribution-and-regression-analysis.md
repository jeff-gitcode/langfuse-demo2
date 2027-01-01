# Failure Attribution and Regression Analysis

## Purpose

This module turns failed evaluations into actionable diagnostics and tracks whether those failures recur or regress across runs. It has two core responsibilities:

1. **Root-cause attribution** (`src/flywheel/attribution.py`): classify a failed `TargetOutput` / `JudgeResult` pair into a known failure cause, attach evidence, and provide remediation guidance.
2. **Regression and recurrence analysis** (`src/flywheel/compare.py` and `scripts/*.py`): compare baseline and candidate run exports, generate demo run exports, promote validated observed bad cases into regression scenarios, and report bad-case recurrence over time.

The attribution rules target the article’s four failure classes — `routing_error`, `retrieval_miss`, `slot_stuck`, and `prompt_ambiguity` — plus `answer_mismatch` as the fallback when the judge fails but none of the specific rules match. Passing cases receive `root_cause="none"` and `is_bad_case=False`.

## Architecture and data flow

```mermaid
flowchart LR
  A["Observed bad cases"] --> B["auto_add_regression.py"]
  B --> C["make_case_for + judge_output"]
  C --> D["auto_scenarios.json"]
  E["Run exports"] --> F["compare_runs.py / compare_records"]
  G["Exports or Langfuse"] --> H["recurrence_report.py / report.json"]
  I["TargetOutput + JudgeResult"] --> J["attribute_failure / Attribution"]
```

The main integration points are:

- `flywheel.attribution.attribute_failure` consumes `TargetOutput` from `flywheel.run_context` and `JudgeResult` from `flywheel.judge`.
- `scripts/auto_add_regression.py` builds scenarios with `evals.scenarios.Scenario`, generates outputs with `evals.adapter.make_case_for`, and scores them with `flywheel.judge.judge_output`.
- `scripts/prepare_regression_demo.py` uses `evals.runner.run_suite` in exact deterministic mode, or `all_scenarios`, `make_case_for`, and `judge_output` in judge mode. `make_case_for` calls `expected_tools_for` downstream; `run_suite` calls `evaluate_case` from `evals.checks`.
- `scripts/recurrence_report.py` reads exported JSON snapshots or Langfuse traces. Langfuse mode uses `flywheel.config.get_settings` for `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `langfuse_base_url`.
- `tests/test_attribution.py` uses `evals.flywheel.run_flywheel(variant=..., judge_mode="rubric")` to verify attribution labels in generated flywheel records.

## Root-cause attribution

### Data structures

`src/flywheel/attribution.py` defines:

- `ROOT_CAUSES`: `("routing_error", "retrieval_miss", "slot_stuck", "prompt_ambiguity", "answer_mismatch")`.
- `REMEDIATION`: mapping from each root cause to remediation text.
- `Attribution`: frozen dataclass with fields:
  - `root_cause: str`
  - `evidence: str`
  - `remediation: str`
  - `is_bad_case: bool`
  - `as_dict() -> dict[str, Any]` for serialization into run records.

### `attribute_failure`

```python
attribute_failure(
    output: TargetOutput,
    judge: JudgeResult,
    *,
    expected_intent: str,
    expected_output: str,
    required_facts: Sequence[str] = (),
    forbidden_facts: Sequence[str] = (),
    expected_behavior: str = "answer",
    turns: Sequence[str] = (),
    purpose_words: Sequence[str] = (...),
) -> Attribution
```

`expected_output` is accepted in the signature but is not read by the current classification rules. The judge receives `expected_output` upstream in scripts such as `scripts/auto_add_regression.py` and `scripts/prepare_regression_demo.py`.

`attribute_failure` first checks `judge.passed`. If the judge passed, it returns:

```python
Attribution("none", "Judge passed; not a bad case.", "No action needed.", False)
```

For failed cases, it extracts trace step outputs with `_step(output, name)`:

- `route`: used for `matched_rule` in routing evidence.
- `generate`: used for `branch`.
- `slots`: used for `slots` dictionary, especially `purpose`.
- `retrieve`: used for `sources` in retrieval evidence.

It also builds `context_text` from `output.retrieval_context` and checks user-provided purpose phrases with `_purpose_provided(turns, purpose_words)`. `_purpose_provided` lowercases and joins `turns`, then checks substring presence for each word in `purpose_words`. The default `purpose_words` are `"visa"`, `"loan"`, `"rental"`, `"onboarding"`, `"background check"`, `"household registration"`, and `"guarantee"`.

### Classification order

The first matching rule wins. Order matters because multiple conditions can be true for the same failed trace.

| Order | `root_cause` | Trigger | Evidence / notes |
| --- | --- | --- | --- |
| 1 | `none` | `judge.passed` is true | `is_bad_case=False`; no remediation. |
| 2 | `routing_error` | `output.intent != expected_intent` | Includes actual intent, expected intent, and `route.get("matched_rule")`. |
| 3 | `slot_stuck` | `branch in {"ask_purpose", "clarify_type"}` and `not slots.get("purpose")` and `_purpose_provided(turns, purpose_words)` | User already stated a purpose, but the `purpose` slot is still empty and generation keeps asking. |
| 4 | `retrieval_miss` | `expected_behavior == "answer"` and either `missing_required` or `stale_present` | `missing_required` comes from `required_facts` absent from `context_text`; `stale_present` comes from `forbidden_facts` found in `context_text`. Evidence includes `_step(output, "retrieve").get("sources", [])`. |
| 5 | `prompt_ambiguity` | `expected_behavior == "clarify"` or `branch == "auto_submit"` | Intent and retrieval are assumed correct at this point; generation submitted or answered directly when clarification was required. |
| 6 | `answer_mismatch` | Fallback for failed judge with no four-class match | Evidence includes `judge.faithfulness.score` and `judge.intent_accuracy.score`. |

### Remediation mapping

`REMEDIATION` supplies the `remediation` field for each non-`none` attribution:

- `routing_error`: add router rules or few-shot examples for cases without obvious keywords.
- `retrieval_miss`: update the knowledge base, exclude stale archives, add alias mapping, and increase `top_k`.
- `slot_stuck`: write provided slots back into session state so the agent stops re-asking for supplied information.
- `prompt_ambiguity`: tighten the system prompt to confirm type and purpose before applying; policy questions should receive policy answers without submitting applications.
- `answer_mismatch`: manually review the case, add it to the evaluation set, and inspect the generation template.

## Regression comparison

### `compare_records`

`src/flywheel/compare.py` exposes:

```python
compare_records(
    baseline: dict[str, Any],
    candidate: dict[str, Any],
    *,
    tolerance: float = 0.05,
) -> list[dict[str, Any]]
```

Both inputs are run-export dictionaries containing a `"scenarios"` list. Each scenario is indexed by `s["id"]`. The function iterates over baseline scenario IDs only; candidate-only scenarios are ignored. Duplicate IDs are collapsed by dict comprehension, keeping the last occurrence.

For each baseline scenario, `compare_records` reports one of three regression kinds:

| `kind` | Condition | Reported fields |
| --- | --- | --- |
| `missing_candidate_scenario` | Baseline `id` is absent from candidate scenarios | `id`, `baseline_passed`, `candidate_passed=None`, `baseline_score`, `candidate_score=None` |
| `pass_to_fail` | `bool(base.get("passed"))` is true and `bool(cand.get("passed"))` is false | `id`, `baseline_passed`, `candidate_passed`, `baseline_score`, `candidate_score` |
| `score_drop` | `float(base.get("score") or 0.0) - float(cand.get("score") or 0.0) > tolerance` | `id`, `baseline_passed`, `candidate_passed`, `baseline_score`, `candidate_score` |

Important semantics:

- `pass_to_fail` takes precedence over `score_drop`; the function `continue`s after recording it.
- The score-drop comparison is strict (`>`), so a drop exactly equal to `tolerance` is not reported.
- Missing `score` values are treated as `0.0`.
- A baseline failure that becomes a candidate pass is not a regression.

### `scripts/compare_runs.py`

`compare_runs.py` is the CLI wrapper around `compare_records`:

```bash
python scripts/compare_runs.py baseline.json candidate.json --tolerance 0.05
```

It loads both JSON files, calls `compare_records`, and:

- prints `REGRESSION: N scenario(s) regressed (tolerance=...)` plus one sorted JSON object per regression, returning `1`;
- otherwise prints `OK: no regression (tolerance=...)` and returns `0`.

## Regression demo generation

`scripts/prepare_regression_demo.py` creates three run exports in `--out-dir` (default `results/regression-demo`):

| File | `fault` passed to generation |
| --- | --- |
| `baseline.json` | `None` |
| `faulted.json` | `"retrieval_miss"` |
| `reverted.json` | `None` |

Default mode uses exact deterministic checks through `run_suite(fault=fault, variant="fixed", output_path=target)`. This is the offline gate path.

With `--judge-mode rubric` or `--judge-mode llm`, `main` calls `_judge_suite` instead. `_judge_suite` loads `all_scenarios()`, runs `make_case_for(scenario, fault=fault, variant="fixed")` in a `ThreadPoolExecutor`, and scores each output with `judge_output(..., mode=judge_mode)`. Each row includes:

- `id`, `input`, `actual_output`
- `passed`
- `score`: `round((judge.faithfulness.score + judge.intent_accuracy.score) / 10, 2)`
- `reason`: `faithfulness=...; intent_accuracy=...`
- `judge`: `judge.as_dict()`

The generated record includes `run_id`, `timestamp`, `mode`, `variant`, `fault`, `judge_mode`, `scenarios`, and `summary`. In `_judge_suite`, `mode` is set to `"deterministic"` while `judge_mode` records the selected judge mode.

`--judge-mode llm` is opt-in and calls the live OpenCode model; it is never part of the offline gate. `--workers` controls judge-mode concurrency.

## Observed bad-case promotion

`scripts/auto_add_regression.py` validates observed bad cases before appending them to the regression scenario set.

Default paths:

- `--observed data/observed_bad_cases.json`
- `--out data/auto_scenarios.json`

`_to_scenario(item)` converts a raw observed case into `Scenario`, mapping `turns`, `expected_output`, `expected_intent`, `expected_behavior`, `required_facts`, `forbidden_facts`, `requirement_ids`, and `metadata`.

`_judge(scenario, variant)` calls `make_case_for(scenario, variant=variant)` and `judge_output(..., mode="rubric")`, returning `result.passed`.

For each observed item, `main`:

1. Skips IDs already present in `existing_ids` from `--out` or `known_ids` from `all_scenarios()`.
2. Runs `_judge(scenario, "baseline")` and `_judge(scenario, "fixed")`.
3. Accepts the case only when `baseline_passes` is false and `fixed_passes` is true.
4. Rejects and reports cases where the baseline passes or the fixed variant still fails.
5. Appends accepted raw items unchanged to the output JSON.
6. Prints a JSON summary with `added`, `skipped`, `rejected`, and `total_auto`.

`main` returns `1` if any cases were rejected, otherwise `0`. Rejected cases are not written, but the existing output file is still written with any accepted additions.

`data/observed_bad_cases.json` currently contains `S16`, an end-to-end `retrieval_miss` case expecting intent `"bus"`, required fact `"8:00"`, and forbidden stale fact `"7:30"`.

## Recurrence reporting

`scripts/recurrence_report.py` builds a bad-case and recurrence report from exported snapshots and/or Langfuse traces.

At least one of `--from-export` or `--langfuse` is required. `--since` and `--until` are inclusive `YYYY-MM-DD` date filters. Default output is `results/recurrence/report.json`.

### Export mode

`_load_export(path, since, until)` reads a run-export JSON file and extracts one row per scenario:

- `id`: `item.get("id")`
- `passed`: `item.get("passed")` if present, otherwise `judge.get("passed")`
- `root_cause`: `attribution.get("root_cause")` if `attribution` exists, otherwise `item.get("root_cause")`; `"none"` and `None` are normalized to `None`

The export timestamp comes from `data.get("timestamp")` or the current UTC time. `_in_window` uses `_parse_ts` to compare the timestamp date against `--since` and `--until`. If the timestamp cannot be parsed, the snapshot is included only when no date window is specified.

### Langfuse mode

`_load_langfuse(since, until)` requires `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY`, plus both `--since` and `--until`. It calls the Langfuse public traces API with Basic auth, paging up to 50 pages of 100 traces.

For each trace:

- `scores` is built as `{score["name"]: score["value"]}`.
- `passed` comes from `scores.get("pass")`; if absent, it falls back to `faithfulness >= 4 and intent_accuracy >= 4`.
- `root_cause` comes from `trace["metadata"]["root_cause"]` when metadata is a dict.
- `"none"` and `None` root causes are normalized to `None`.

### Metrics

`_snapshot_metrics(snapshot)` computes:

- `total`, `passed`, `failed`
- `bad_case_rate`: `round(failed / total, 4)` when `total` is non-zero, otherwise `None`
- `root_cause_counts`: counts of non-empty `root_cause` values among failed rows

`main` sorts snapshots by timestamp and computes aggregate `totals` plus `recurrence_rate`. Recurrence requires at least two snapshots. When available, it compares the first and last snapshots by root-cause overlap:

```python
recurring = sum(
    min(count, last["root_cause_counts"].get(cause, 0))
    for cause, count in first_causes.items()
)
recurrence = round(recurring / first_failed, 4) if first_failed else 0.0
```

With fewer than two snapshots, `recurrence_rate` is `None` and the note is `"needs at least two snapshots (before/after fix)"`. This is a root-cause overlap metric, not per-case identity tracking.

The report includes `generated_at`, `window`, `definitions`, `totals`, `recurrence_rate`, and `snapshots`.

## Tests

`tests/test_attribution.py` verifies attribution against `run_flywheel(..., judge_mode="rubric")`:

- `test_article_four_failures_are_attributed` asserts baseline root causes:
  - `S1`: `routing_error`
  - `S2`, `S11`, `S15`, `S16`: `retrieval_miss`
  - `S3`, `S10`, `S12`, `S13`: `slot_stuck`
  - `S4`, `S7`: `prompt_ambiguity`
- `test_passing_case_has_no_attribution` asserts `S8` and `S14` have `root_cause="none"` and `is_bad_case=False`.
- `test_fixed_variant_has_no_bad_cases` asserts `run_flywheel(variant="fixed", judge_mode="rubric")` has `summary["failed"] == 0` and `summary["root_cause_counts"] == {}`.

`tests/test_compare.py` covers `compare_records` semantics:

- no regression;
- `pass_to_fail`;
- `score_drop` when the drop exceeds tolerance;
- no `score_drop` when the drop is within tolerance;
- `missing_candidate_scenario`.

## Contributor notes

- Attribution rule order is behavior-defining. Moving `retrieval_miss`, `slot_stuck`, or `prompt_ambiguity` checks can change labels for the same trace.
- When adding a root cause, update `ROOT_CAUSES`, `REMEDIATION`, `attribute_failure`, and `tests/test_attribution.py`.
- When changing regression semantics, update `compare_records` and `tests/test_compare.py`.
- Run exports consumed by `compare_records` must include scenario `id`; `passed` and `score` are read with `.get()` defaults.
- Recurrence reports read `attribution.root_cause` or top-level `root_cause` from exports, and `metadata.root_cause` from Langfuse traces.
- Keep `--judge-mode llm` out of offline gates; default deterministic mode is the offline comparison path.
