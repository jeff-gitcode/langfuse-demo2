# LLM Judging and Human Calibration

`src/flywheel/judge.py` implements the evaluation layer for the flywheel: a deterministic **rubric judge** used as the offline gate, plus an optional **live LLM judge** backed by an OpenAI-compatible OpenCode endpoint. The surrounding calibration data and scripts in `data/` and `scripts/` provide a workflow for comparing automated scores against human labels and for building a real human-labeled calibration set.

The module consumes an already-produced `TargetOutput` from `flywheel.run_context`; it does not run the target agent or perform retrieval itself.

## Architecture and Execution Flow

```mermaid
flowchart LR
  Input["TargetOutput + expected fields"] --> Out["judge_output"]
  Out --> Rubric["judge_rubric"]
  Out --> LLM["judge_llm"]
  Rubric --> Faith["_faithfulness → _extract_claims"]
  Rubric --> Intent["_intent_accuracy → _durations / _copies / _similarity"]
  LLM --> Prompt["JUDGE_PROMPT + OpenAI client"]
  LLM --> Parse["_parse_judge_json"]
  Cal["calibrate_judge.py"] -->|"--mode rubric"| Rubric
  Cal -->|"--mode llm"| LLM
  Cmp["compare_judges.py"] --> Out
```

The central entry point is `judge_output`. It selects `judge_rubric` or `judge_llm` based on the explicit `mode` argument or `get_settings().judge_mode`.

## Core Data Types

### `DimensionScore`

```python
@dataclass(frozen=True)
class DimensionScore:
    score: int
    reason: str
```

Each judged dimension has a 1–5 score and a human-readable reason.

### `JudgeResult`

```python
@dataclass(frozen=True)
class JudgeResult:
    faithfulness: DimensionScore
    intent_accuracy: DimensionScore
    passed: bool
    mode: str = "rubric"
    prompt_version: str | None = None
```

`JudgeResult.as_dict()` serializes the result for reports:

```json
{
  "faithfulness": {"score": 5, "reason": "..."},
  "intent_accuracy": {"score": 5, "reason": "..."},
  "passed": true,
  "mode": "rubric",
  "prompt_version": null
}
```

Rubric results use `mode="rubric"` and `prompt_version=None`. Live LLM results use `mode="llm"` and `prompt_version=JUDGE_PROMPT_VERSION`, currently `"v3"`.

### `TargetOutput`

`judge_rubric`, `judge_llm`, and `judge_output` all accept a `TargetOutput` from `flywheel.run_context` with:

- `answer`: the agent’s actual answer text.
- `intent`: the agent’s routed intent, such as `"bus"`, `"proof"`, or `"unknown"`.
- `retrieval_context`: optional sequence of retrieved material used as evidence for faithfulness.

## Entry Point: `judge_output`

```python
judge_output(
    output,
    *,
    turns,
    expected_intent,
    expected_output,
    required_facts=(),
    forbidden_facts=(),
    expected_behavior="answer",
    mode=None,
) -> JudgeResult
```

`judge_output` resolves the active mode with:

```python
active = (mode or get_settings().judge_mode).strip().lower()
```

Supported values:

- `"rubric"` → calls `judge_rubric`.
- `"llm"` → calls `judge_llm`.
- Anything else → raises `ValueError("Unsupported judge mode ...; expected 'rubric' or 'llm'")`.

It forwards the same keyword arguments to either judge implementation. `tests/test_judge.py` covers the invalid-mode behavior in `test_invalid_judge_mode_raises`.

## Deterministic Rubric Judge

`judge_rubric` is the offline gate. It calls `_faithfulness` and `_intent_accuracy`, then computes:

```python
passed = faithfulness.score >= threshold and intent_accuracy.score >= threshold
```

`threshold` is `pass_threshold or get_settings().judge_pass_threshold`.

### Faithfulness: `_faithfulness`

Faithfulness asks whether factual claims in `output.answer` are supported by the user turns or `output.retrieval_context`.

`_faithfulness` first handles the unknown-intent capability notice:

```python
if (
    expected_intent == "unknown"
    and expected_output is not None
    and answer.strip() != expected_output.strip()
):
    return DimensionScore(1, "...")
```

For all other cases, it calls `_extract_claims(answer)` to find normalized claims from:

- Times matching `\d{1,2}:\d{2}`, e.g. `8:00`.
- Durations matching `\d+\s?(?:business\s+)?working\s+days?`, e.g. `3 working days`.
- Copies matching `\d+\s?cop(?:y|ies)`, e.g. `2 copies`.
- Policy phrases:
  - `"department manager approval"`
  - `"finance review"`
  - `"HR service desk"`
  - `"not available through self-service"`

Claims are lowercased, whitespace-normalized, and deduplicated. Evidence is built from `turns` plus `output.retrieval_context`, lowercased with whitespace removed.

Scoring:

| Condition | Score |
|---|---:|
| No extracted factual claims | `5` |
| All extracted claims appear in evidence | `5` |
| At least 50% of claims appear in evidence | `3` |
| Less than 50% of claims appear in evidence | `1` |
| `expected_intent == "unknown"` and answer is not the exact stripped `expected_output` | `1` |

Important behavior:

- If the answer makes no factual claims about times, durations, copies, or approval, faithfulness is `5`; whether the agent should submit or clarify is judged by `intent_accuracy`.
- Evidence includes both user turns and retrieved material. A claim present in the user’s own turn is considered supported.
- Stale facts can still be faithful if they appear in the provided retrieval context. `C2` in `data/judge_calibration.json` demonstrates this: the answer uses obsolete timetable data that is present in the retrieved obsolete document, so `human_faithfulness` is `5`, while `human_intent_accuracy` is `2`.

### Intent Accuracy: `_intent_accuracy`

`_intent_accuracy` checks whether the output solves the user’s real question and matches expected behavior.

Evaluation order:

1. **Wrong routed intent** → `1`.

   ```python
   if output.intent != expected_intent:
       return DimensionScore(1, ...)
   ```

   `C10` demonstrates this: the answer text is correct, but `actual_intent` is `"proof"` instead of `"bus"`, so `human_intent_accuracy` is `1`.

2. **Exact expected output match** → `5`.

3. **Forbidden fact present** → `2`.

   `forbidden_facts` are checked with substring membership:

   ```python
   if fact in output.answer:
       return DimensionScore(2, ...)
   ```

4. **Conflicting processing duration** → `2`.

   `_durations(expected_output)` and `_durations(output.answer)` extract normalized duration strings. If both sets are non-empty and differ, the answer receives `2`.

   `C7` and `C20` cover wrong processing time (`5 working days` vs `1 working day`).

5. **Conflicting copies** → `2`.

   `_copies(expected_output)` and `_copies(output.answer)` extract normalized copy counts. If both sets are non-empty and differ, the answer receives `2`.

   `C26` covers wrong copies (`2 copies` vs `1 copy`), also asserted in `test_rubric_penalises_conflicting_copies`.

6. **All required facts present** → `4`.

   `required_facts` are checked with substring membership:

   ```python
   if required_facts and all(fact in output.answer for fact in required_facts):
       return DimensionScore(4, ...)
   ```

7. **Clarification behavior** when `expected_behavior == "clarify"`:
   - Contains `"?"` → `4`.
   - Does not contain `"?"` → `2`.

8. **Bigram similarity fallback** via `_similarity(output.answer, expected_output)`:
   - `similarity >= 0.6` → `4`.
   - `similarity >= 0.3` → `3`.
   - Otherwise → `2`.

`_similarity` uses `_bigrams`, which removes whitespace, lowercases text, and computes Jaccard similarity over character bigrams.

## Live LLM Judge

`judge_llm` is optional and intended for live comparison, not the deterministic offline gate. Its docstring states: “Optional live judge call (OpenCode Go, OpenAI-compatible). NOT used by offline tests.”

Configuration comes from `get_settings()`:

- `opencode_api_key`: required; otherwise `judge_llm` raises `RuntimeError("OPENCODE_API_KEY is required for JUDGE_MODE=llm")`.
- `opencode_base_url`
- `opencode_session_id`
- `opencode_model`
- `judge_pass_threshold`

It constructs an `OpenAI` client:

```python
client = OpenAI(
    api_key=settings.opencode_api_key,
    base_url=settings.opencode_base_url,
    default_headers={"x-opencode-session": settings.opencode_session_id},
)
```

The prompt is built from `JUDGE_PROMPT.format(...)` with:

- `question="\n".join(turns)`
- `context="\n".join(output.retrieval_context or ())`
- `intent=output.intent or "unknown"`
- `expected_intent=expected_intent`
- `answer=output.answer`
- `expected=expected_output`

`JUDGE_PROMPT_VERSION` is `"v3"`. The prompt instructs the model to act as a strict grader, judge only from provided material and expected behavior, score `faithfulness` and `intent_accuracy` from 1–5, give one-sentence reasons, and output JSON only.

The live call uses `temperature=0` and retries once with a larger token budget because the OpenCode reasoning model can consume the whole budget and return empty content:

```python
for max_tokens in (3500, 6500):
    ...
```

If content is still empty, `judge_llm` raises `ValueError` including `finish_reason`. `_parse_judge_json` extracts the substring from the first `{` to the last `}` and calls `json.loads`; if no braces are found, it raises `ValueError("Judge did not return JSON: ...")`.

The parsed payload must contain:

```json
{
  "faithfulness": {"score": 1, "reason": "..."},
  "intent_accuracy": {"score": 1, "reason": "..."}
}
```

`judge_llm` accepts `required_facts`, `forbidden_facts`, and `expected_behavior` for signature compatibility with `judge_output`, but `JUDGE_PROMPT` does not inject those fields. The live prompt is reference-aware through `expected_output` and `expected_intent`.

## Calibration Data

### `data/judge_calibration.json`

This fixture contains labeled samples `C1`–`C30`. Each sample includes:

| Field | Purpose |
|---|---|
| `id` | Sample identifier used in calibration reports. |
| `label_note` | Provenance or label-review note. |
| `input` | Original user utterance. |
| `turns` | Full conversation turns. |
| `expected_intent` | Expected routed intent. |
| `expected_output` | Reference answer or expected behavior. |
| `required_facts` | Substrings expected in the answer. |
| `forbidden_facts` | Substrings that should not appear. |
| `expected_behavior` | `"answer"` or `"clarify"`. |
| `actual_intent` | Agent’s routed intent. |
| `actual_output` | Agent’s actual answer. |
| `retrieval_context` | Retrieved material supplied to the agent. |
| `human_faithfulness` | Human 1–5 faithfulness label. |
| `human_intent_accuracy` | Human 1–5 intent accuracy label. |

Several entries are explicitly synthetic. Some `label_note` values say “model-authored labels, pending real human review.” `scripts/calibrate_judge.py` also emits a summary note: real 100-sample human annotation is **NOT VERIFIED** unless the fixture is real human-labeled data.

Useful calibration examples:

- `C1`: correct latest shuttle times → `5 / 5`.
- `C2`: stale timetable facts supported by obsolete retrieved context → `5 / 2`.
- `C3`, `C10`, `C13`: wrong routed intent → `intent_accuracy = 1`.
- `C4`, `C14`, `C16`, `C25`: clarification or key-info failures → `intent_accuracy = 2`.
- `C6`, `C28`, `C29`: unsupported claims or out-of-domain answers → `faithfulness = 1`.
- `C7`, `C20`, `C26`: label-reviewed substantive conflicts in duration or copies → `intent_accuracy = 2`.

### `data/human_labeling_template.json`

Template row `H1` provides the shape for real human annotation. It includes `labeler`, `labeled_at`, and `notes` in addition to the calibration fields. Its `notes` field instructs labelers to score 1–5 using the anchors in `docs/calibration.md`, label 30–100 samples, then run `calibrate_judge.py --fixture <this file>`.

## Calibration Scripts

All scripts insert the repository root and `ROOT / "src"` into `sys.path` before importing `flywheel.*` and `evals.*`.

### `scripts/export_labeling_queue.py`

Exports an unlabeled queue from scenario outputs.

```bash
python scripts/export_labeling_queue.py \
  --variants fixed baseline \
  --out results/human/labeling_queue.json
```

Defaults:

- `--variants`: `["fixed", "baseline"]`
- `--out`: `results/human/labeling_queue.json`

For each `(variant, scenario)` pair, it calls `make_case_for(scenario, variant=variant)` from `evals.adapter` and `all_scenarios()` from `evals.scenarios`. Each row includes `sample_id=f"{variant}-{scenario.id}"`, turns, expected fields, actual intent/output, retrieval context, empty `human_faithfulness` and `human_intent_accuracy`, and empty `labeler`, `labeled_at`, and `notes`.

Integration caveat: `export_labeling_queue.py` emits `sample_id`, while `calibrate_judge.py` reads `sample["id"]` when building report rows. Normalize or add an `id` field before passing an exported queue to `calibrate_judge.py`.

### `scripts/calibrate_judge.py`

Calibrates the rubric or live LLM judge against labeled samples.

```bash
python scripts/calibrate_judge.py \
  --fixture data/judge_calibration.json \
  --out results/flywheel/calibration.json \
  --mode rubric
```

Defaults:

- `--fixture`: `data/judge_calibration.json`
- `--out`: `results/flywheel/calibration.json`
- `--mode`: `"rubric"`; choices are `"rubric"` and `"llm"`
- `--workers`: `4`

It filters to rows where both `human_faithfulness` and `human_intent_accuracy` are not `None`. For each labeled sample, `score_one` constructs:

```python
TargetOutput(
    answer=sample["actual_output"],
    intent=sample["actual_intent"],
    retrieval_context=tuple(sample.get("retrieval_context", ())),
)
```

and calls `judge_rubric` or `judge_llm` with `turns=sample.get("turns", [sample["input"]])` plus expected fields. Exceptions are caught and recorded as `{"id": ..., "error": "..."}`.

The output JSON contains `summary` and `samples`. Summary fields include:

- `mode`
- `fixture`
- `samples`: total rows in fixture
- `labeled`: rows with both human scores
- `unlabeled`
- `errors`
- `exact_agreement`: both dimensions exactly equal to human labels
- `within_one_agreement`: both dimensions within ±1 of human labels
- `note`: label-source warning

Exit code is `0` if `exact_agreement >= 0.8`, otherwise `1`.

### `scripts/compare_judges.py`

Compares deterministic rubric scores with live LLM scores across scenarios.

```bash
python scripts/compare_judges.py \
  --out-dir results/live \
  --workers 4 \
  --variants baseline fixed
```

Defaults:

- `--out-dir`: `results/live`
- `--workers`: `4`
- `--variants`: `["baseline", "fixed"]`

For each `(variant, scenario)`, `_score` calls `make_case_for(scenario, variant=variant)`, then calls `judge_output(..., mode="rubric")` and `judge_output(..., mode="llm")`. Live judge failures are recorded in `llm_error` rather than aborting the run.

Outputs:

- `results/live/judge_comparison.json`
- `results/live/judge_comparison.md`

`_summary` computes `exact_score_agreement`, `within_one_agreement`, `pass_agreement`, `rubric_passed`, `llm_passed`, and `errors`. `_markdown` renders a per-variant summary table and a disagreements table including the LLM intent reason. The generated markdown notes that the scenarios are synthetic and production human calibration remains **NOT VERIFIED**.

Exit code is `0` only when all variant summaries have `errors == 0`.

## Tests

`tests/test_judge.py` is the main regression suite for the judging layer.

Key coverage:

- `test_fixed_variant_passes_judge`: for every scenario in `all_scenarios()`, the `"fixed"` variant passes and scores at least `4` on both dimensions.
- `test_baseline_variant_fails_judge`: selected baseline scenarios fail.
- `test_guard_scenario_passes_both_variants`: `S8` passes for both `"baseline"` and `"fixed"`.
- `test_faithfulness_flags_unsupported_claims`: unsupported shuttle time, approval, and copy claims produce `faithfulness.score == 1`.
- `test_calibration_fixture_agrees`: exact agreement with `data/judge_calibration.json` must be at least `0.9`.
- `test_invalid_judge_mode_raises`: `mode="magic"` raises `ValueError`.
- `test_rubric_penalises_conflicting_copies`: wrong copy count produces `intent_accuracy.score == 2`.
- `test_rubric_flags_out_of_domain_answer_for_unknown_intent`: `"It is sunny today."` for an unknown-intent weather question produces `faithfulness.score == 1` and `passed is False`.

The helper `_judge(scenario_id, variant)` uses `by_id` and `make_case_for` from `evals`, then calls `judge_output` with the scenario’s expected fields.

## Connections to the Rest of the Codebase

- `flywheel.config.get_settings` supplies `judge_mode`, `judge_pass_threshold`, and OpenCode credentials/endpoint/model settings.
- `flywheel.run_context.TargetOutput` is the input contract for all judge functions.
- `evals.scenarios.all_scenarios` and `evals.scenarios.by_id` provide scenario definitions used by tests and scripts.
- `evals.adapter.make_case_for` produces `TargetOutput` instances for scenario variants such as `"baseline"` and `"fixed"`.
- `scripts/calibrate_judge.py`, `scripts/compare_judges.py`, and `scripts/export_labeling_queue.py` are the calibration and comparison entry points.
- `tests/test_judge.py` enforces rubric behavior and calibration agreement.

## Operational Notes

- Use `mode="rubric"` or `JUDGE_MODE=rubric` for deterministic offline gating.
- Use `mode="llm"` or `JUDGE_MODE=llm` only when OpenCode credentials are configured and live network calls are intended.
- `required_facts` and `forbidden_facts` are case-sensitive substring checks in `_intent_accuracy`.
- `_faithfulness` normalizes case and whitespace before checking claims against evidence.
- `pass_threshold or get_settings().judge_pass_threshold` means an explicit `pass_threshold=0` falls back to settings; use a positive threshold when overriding.
- Synthetic calibration results are useful for regression testing but do not constitute verified production human calibration. For production calibration, create a real human-labeled fixture from `data/human_labeling_template.json` or an exported queue, then run `scripts/calibrate_judge.py --fixture <labeled file>`.
