# Failure Attribution, Comparison, and Fix Proposals

This module group turns evaluation failures into actionable diagnostics, compares baseline and candidate runs for regressions, and reports recurrence of bad cases over time. It is split into two library modules under `src/flywheel/` and three CLI entry points under `scripts/`.

The shared concept connecting the pieces is the root-cause label produced by `src/flywheel/attribution.py` and consumed by `scripts/propose_fix.py` and `scripts/recurrence_report.py`. Regression gating is handled separately by `src/flywheel/compare.py` and `scripts/compare_runs.py`.

```mermaid
flowchart LR
    A["TargetOutput + JudgeResult"] --> B["attribute_failure()"]
    B --> C["Attribution (as_dict())"]
    C --> D["Report rows with attribution"]
    D --> E["propose_fix.main() + all_scenarios()"]
    E --> F["fix_proposals.md + regression_candidates.json"]
    G["Baseline/candidate exports"] --> H["compare_runs.main() + compare_records() → regressions / exit code"]
    I["Exports / Langfuse traces"] --> J["recurrence_report.main() → report.json"]
```

## Root-Cause Taxonomy

`src/flywheel/attribution.py` defines `ROOT_CAUSES`:

```python
ROOT_CAUSES = (
    "routing_error",
    "retrieval_miss",
    "slot_stuck",
    "prompt_ambiguity",
    "answer_mismatch",
)
```

`attribute_failure()` returns `"none"` when `judge.passed` is true; otherwise it returns one of the five labels above. The first four are specific pipeline failure modes, and `answer_mismatch` is the fallback when the judge failed but none of the specific rules matched.

`REMEDIATION` maps each non-passing root cause to Chinese remediation text. `scripts/propose_fix.py` has a separate `SUGGESTIONS` mapping with more concrete Chinese suggestions, including references to `src/flywheel/router.py`, `data/knowledge/`, `src/flywheel/tools.py::ALIASES`, `RETRIEVAL_TOP_K`, and `src/flywheel/slots.py::merge_slots`.

## Failure Attribution

### `src/flywheel/attribution.py`

This module classifies a failed evaluation case using the judge result, target output trace, retrieval context, and scenario expectations.

It imports:

- `JudgeResult` from `.judge`
- `TargetOutput` from `.run_context`

### `Attribution`

`Attribution` is a frozen dataclass:

```python
@dataclass(frozen=True)
class Attribution:
    root_cause: str
    evidence: str
    remediation: str
    is_bad_case: bool
```

`Attribution.as_dict()` serializes it to:

```python
{
    "root_cause": self.root_cause,
    "evidence": self.evidence,
    "remediation": self.remediation,
    "is_bad_case": self.is_bad_case,
}
```

Passed cases return `root_cause="none"` and `is_bad_case=False`. All non-passing classifications return `is_bad_case=True`.

### Helpers

`_step(output: TargetOutput, name: str) -> dict[str, Any]`

Finds the first step in `output.trace` whose `step.name == name` and returns `step.output`. If no matching step exists, returns `{}`.

`attribute_failure()` uses these trace step names:

- `"route"` — reads `matched_rule`
- `"slots"` — reads `slots`
- `"generate"` — reads `branch`
- `"retrieve"` — reads `sources`

`_purpose_provided(turns: Sequence[str], purpose_words: Sequence[str]) -> bool`

Joins `turns` with newlines and returns true if any word in `purpose_words` appears as a substring.

Default `purpose_words`:

```python
("签证", "贷款", "租房", "入职", "背调", "落户", "担保")
```

### `attribute_failure()`

Signature:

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
    purpose_words: Sequence[str] = (...),
) -> Attribution:
```

`expected_output` is accepted in the signature but is not used by the current decision logic.

The function applies rules in order; the first matching rule wins.

| Order | Condition | `root_cause` | Evidence source |
|---:|---|---|---|
| 1 | `judge.passed` | `"none"` | Judge passed; not a bad case |
| 2 | `output.intent != expected_intent` | `"routing_error"` | `output.intent`, `expected_intent`, `route.matched_rule` |
| 3 | `branch in {"ask_purpose", "clarify_type"}` and `not slots.get("purpose")` and `_purpose_provided(turns, purpose_words)` | `"slot_stuck"` | `turns`, `slots["purpose"]` |
| 4 | `expected_behavior == "answer"` and either missing required facts or present forbidden facts in `output.retrieval_context` | `"retrieval_miss"` | `missing_required`, `stale_present`, `retrieve.sources` |
| 5 | `expected_behavior == "clarify"` or `branch == "auto_submit"` | `"prompt_ambiguity"` | `generate.branch` |
| 6 | Fallback for failed judge | `"answer_mismatch"` | `judge.faithfulness.score`, `judge.intent_accuracy.score` |

For `retrieval_miss`, `context_text` is built from `"\n".join(output.retrieval_context or ())`. `missing_required` contains `required_facts` not found as substrings in `context_text`; `stale_present` contains `forbidden_facts` found as substrings in `context_text`.

For `answer_mismatch`, the evidence string reports that the judge failed and did not match the four specific root-cause rules.

## Run Comparison and Regression Detection

### `src/flywheel/compare.py`

`compare_records(baseline, candidate, *, tolerance=0.05)` compares two run export dictionaries and returns a list of regression records.

Both inputs are expected to contain a `"scenarios"` list. Scenarios are indexed by `s["id"]`. The comparison iterates over baseline scenario IDs only; candidate-only scenarios are ignored.

For each baseline scenario:

| Condition | Regression `kind` | Notes |
|---|---|---|
| Scenario ID missing from candidate | `"missing_candidate_scenario"` | Reported regardless of baseline pass/fail |
| `bool(base.get("passed"))` is true and `bool(cand.get("passed"))` is false | `"pass_to_fail"` | Short-circuits before score-drop check |
| `float(base.get("score") or 0.0) - float(cand.get("score") or 0.0) > tolerance` | `"score_drop"` | Strictly greater than `tolerance` |
| Otherwise | No regression | Candidate improves or stays within tolerance |

Regression records include:

```python
{
    "id": scenario_id,
    "kind": ...,
    "baseline_passed": ...,
    "candidate_passed": ...,
    "baseline_score": ...,
    "candidate_score": ...,
}
```

For `missing_candidate_scenario`, `candidate_passed` and `candidate_score` are `None`. For `pass_to_fail`, scores are copied from `base.get("score")` and `cand.get("score")` without float coercion. For `score_drop`, scores are coerced with `float(... or 0.0)`.

### `scripts/compare_runs.py`

CLI wrapper around `compare_records`.

Arguments:

- `baseline` — path to baseline run export JSON
- `candidate` — path to candidate run export JSON
- `--tolerance` — float, default `0.05`

Execution:

1. Insert repository root and `src/` into `sys.path`.
2. Import `compare_records` from `flywheel.compare`.
3. Load baseline and candidate JSON files.
4. Call `compare_records(baseline, candidate, tolerance=args.tolerance)`.
5. If regressions exist, print:

   ```text
   REGRESSION: <n> scenario(s) regressed (tolerance=<tolerance>)
   ```

   followed by one `json.dumps(regression, sort_keys=True, ensure_ascii=False)` line per regression, and return `1`.
6. Otherwise print `OK: no regression (tolerance=<tolerance>)` and return `0`.

This script is the non-zero-exit regression gate.

## Fix Proposal Generation

### `scripts/propose_fix.py`

This CLI turns a flywheel baseline report containing attribution results into a reviewable Markdown proposal and a JSON list of new regression candidates.

Arguments:

| Argument | Default | Purpose |
|---|---|---|
| `--report` | `results/final/flywheel/baseline.json` | Input baseline report JSON |
| `--out` | `results/final/flywheel/fix_proposals.md` | Output Markdown proposal |
| `--candidates-out` | `results/final/flywheel/regression_candidates.json` | Output JSON regression candidates |

The script imports `all_scenarios` from `evals.scenarios` and builds:

```python
known_ids = {scenario.id for scenario in all_scenarios()}
```

It iterates over `report["scenarios"]` and skips rows where `row["judge"]["passed"]` is true. For each failing row, it reads `row["attribution"]["root_cause"]` and groups the row under that cause.

If `row["id"]` is not in `known_ids`, the row is also appended to `candidates` with this shape:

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
    "metadata": {
        "source": "regression_candidate",
        "root_cause": cause,
    },
}
```

The Markdown report starts with:

- Source report path
- `report.get("variant")`
- `report.get("judge_mode")`
- Bad case count and `report["summary"]["total"]`

Sections are emitted in this fixed order:

```python
(
    "routing_error",
    "retrieval_miss",
    "slot_stuck",
    "prompt_ambiguity",
    "answer_mismatch",
)
```

For each cause with rows, the Markdown includes:

- `**Suggested changes**` from `SUGGESTIONS[cause]`
- `**Cases and evidence**` table with columns `ID`, `Input`, `Evidence`
- `**Concrete regression inputs to keep**` bullets showing `turns` and `expected_output`

`out_path.parent.mkdir(parents=True, exist_ok=True)` is called before writing the Markdown file. The candidates JSON is written directly to `Path(args.candidates_out)`; its parent directory is not created by this script.

Stdout is a JSON summary:

```python
{
    "bad_cases": ...,
    "root_causes": {cause: count, ...},
    "proposals": str(out_path),
    "regression_candidates": len(candidates),
}
```

Contributor note: failing rows with a `root_cause` outside the five fixed causes are still counted in `bad_cases` and `root_causes`, but they do not get a Markdown section because the section loop only iterates the fixed cause order.

## Recurrence and Bad-Case Reporting

### `scripts/recurrence_report.py`

This CLI builds a JSON report over exported snapshots and/or Langfuse traces. It supports offline export analysis and optional Langfuse API ingestion.

Arguments:

| Argument | Purpose |
|---|---|
| `--from-export` | Zero or more flywheel/regression export JSON paths |
| `--langfuse` | Read traces/scores from Langfuse public API |
| `--since` | Inclusive `YYYY-MM-DD` start date |
| `--until` | Inclusive `YYYY-MM-DD` end date |
| `--out` | Output report path, default `results/recurrence/report.json` |

At least one of `--from-export` or `--langfuse` is required; otherwise `parser.error(...)` is raised.

### Timestamp and Window Helpers

`_parse_ts(value: str) -> datetime | None`

Parses ISO timestamps after replacing `"Z"` with `"+00:00"`. Returns `None` for empty or invalid values.

`_in_window(ts: str, since: str | None, until: str | None) -> bool`

- If `_parse_ts(ts)` returns `None`, the snapshot is included only when neither `since` nor `until` is set.
- Otherwise compares `parsed.date().isoformat()` against `since` and `until` inclusively.

In the offline export flow, `main()` calls `_load_export()`, which calls `_in_window()`, which calls `_parse_ts()`. `main()` also uses `_parse_ts()` to sort snapshots chronologically before computing metrics.

### Offline Export Loading

`_load_export(path, since, until)` reads a JSON export and returns a snapshot dictionary:

```python
{
    "source": path,
    "timestamp": ts,
    "in_window": _in_window(ts, since, until),
    "rows": rows,
}
```

`ts` comes from `data.get("timestamp")` or defaults to `datetime.now(timezone.utc).isoformat()`.

For each item in `data.get("scenarios", [])`:

- `passed` is taken from `item["passed"]` if present, otherwise `item.get("judge", {}).get("passed")`.
- `attribution` is `item.get("attribution") or {}`.
- `cause` is `attribution.get("root_cause")` if `attribution` is truthy, otherwise `item.get("root_cause")`.
- `"none"` and `None` are normalized to `None`.

Each row has:

```python
{
    "id": item.get("id"),
    "passed": bool(passed),
    "root_cause": cause if cause not in (None, "none") else None,
}
```

Only snapshots with `in_window=True` are appended to `snapshots`.

### Langfuse Loading

`_load_langfuse(since, until)` lazily imports `get_settings` from `flywheel.config`.

Requirements:

- `settings.langfuse_public_key` and `settings.langfuse_secret_key` must be set; otherwise `RuntimeError("LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY required for --langfuse")`.
- Both `--since` and `--until` are required; otherwise `RuntimeError("--since and --until (YYYY-MM-DD) are required for --langfuse")`.

The request uses HTTP Basic auth with base64-encoded `public_key:secret_key` and calls:

```text
GET {settings.langfuse_base_url.rstrip('/')}/api/public/traces?...
```

Query parameters:

```python
{
    "fromTimestamp": f"{since}T00:00:00Z",
    "toTimestamp": f"{until}T23:59:59Z",
    "limit": 100,
    "page": page,
}
```

Pagination runs from `page = 1` through at most `page = 50`, stopping early when `len(traces) < 100`.

For each trace:

- `scores` is built as `{score.get("name"): score.get("value") for score in trace.get("scores", [])}`.
- `passed` comes from `scores.get("pass")`.
- If `pass` is `None`, fallback is `faithfulness >= 4` and `intent_accuracy >= 4` when both scores are present.
- Final row pass value is `bool(passed and float(passed) >= 1)`.
- `root_cause` comes from `trace["metadata"]["root_cause"]` when `metadata` is a dict; `"none"` and `None` are normalized to `None`.

The returned snapshot has `source="langfuse"`, `timestamp=datetime.now(timezone.utc).isoformat()`, and `in_window=True`.

### Metrics and Recurrence

`_snapshot_metrics(snapshot)` computes:

```python
{
    "source": snapshot["source"],
    "timestamp": snapshot["timestamp"],
    "total": total,
    "passed": passed,
    "failed": failed,
    "bad_case_rate": round(failed / total, 4) if total else None,
    "root_cause_counts": causes,
}
```

`root_cause_counts` counts only failed rows with a non-`None` `root_cause`.

`main()` aggregates `totals` across all included snapshots:

```python
{
    "snapshots": len(per_snapshot),
    "total": ...,
    "passed": ...,
    "failed": ...,
    "bad_case_rate": ...,
}
```

`recurrence_rate` is `None` unless there are at least two snapshots. When present, it compares the first and last chronological snapshots by root-cause counts:

```python
recurring = sum(
    min(count, last["root_cause_counts"].get(cause, 0))
    for cause, count in first_causes.items()
)
recurrence = round(recurring / first_failed, 4) if first_failed else 0.0
```

This is a root-cause overlap metric, not scenario-ID tracking. The report’s `definitions` field documents this as:

> bad cases in the last snapshot whose root cause appeared in the first snapshot / first-snapshot bad cases

The final report JSON contains:

```python
{
    "generated_at": ...,
    "window": {"since": args.since, "until": args.until},
    "definitions": {
        "bad_case_rate": ...,
        "recurrence_rate": ...,
        "root_cause_source": ...,
    },
    "totals": totals,
    "recurrence_rate": recurrence,
    "snapshots": per_snapshot,
}
```

Stdout prints only `window`, `totals`, and `recurrence_rate`.

## CLI Usage

```bash
python scripts/compare_runs.py baseline.json candidate.json --tolerance 0.05

python scripts/propose_fix.py \
  --report results/final/flywheel/baseline.json \
  --out results/final/flywheel/fix_proposals.md \
  --candidates-out results/final/flywheel/regression_candidates.json

python scripts/recurrence_report.py \
  --from-export before.json after.json \
  --since 2025-01-01 \
  --until 2025-01-31 \
  --out results/recurrence/report.json

python scripts/recurrence_report.py \
  --langfuse \
  --since 2025-01-01 \
  --until 2025-01-31
```

All three scripts insert both the repository root and `ROOT / "src"` into `sys.path` before importing project modules, so they can resolve `flywheel.*` and `evals.*` without requiring an installed package.

## Integration Points

- `src/flywheel/attribution.py` depends on `JudgeResult` from `flywheel.judge` and `TargetOutput` from `flywheel.run_context`. It expects trace steps named `route`, `slots`, `generate`, and `retrieve`, plus `output.intent` and `output.retrieval_context`.
- `scripts/propose_fix.py` depends on `evals.scenarios.all_scenarios()` to distinguish known scenario IDs from new regression candidates.
- `scripts/recurrence_report.py` depends on `flywheel.config.get_settings()` for Langfuse credentials and base URL when `--langfuse` is used.
- `scripts/compare_runs.py` depends on `flywheel.compare.compare_records()` and provides the CLI regression gate.
- Root-cause labels from `Attribution` are the shared contract between attribution, fix proposals, and recurrence reporting. Regression comparison uses `passed` and `score` instead of root causes.

## Contributor Notes

- To add or change a root cause, update `ROOT_CAUSES`, `REMEDIATION`, the rule order in `attribute_failure()`, `SUGGESTIONS` in `scripts/propose_fix.py`, and the fixed cause order in `propose_fix.main()`.
- To change regression sensitivity, adjust `compare_records()` tolerance behavior and the `--tolerance` option in `scripts/compare_runs.py`.
- To change Langfuse pass/fail interpretation, update `_load_langfuse()` in `scripts/recurrence_report.py`.
- To change recurrence semantics, update `_snapshot_metrics()` and the recurrence calculation in `recurrence_report.main()`.
