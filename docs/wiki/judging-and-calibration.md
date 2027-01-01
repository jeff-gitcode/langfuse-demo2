# Judging and Calibration

The **Judging and Calibration** module evaluates agent outputs on two 1–5 dimensions, `faithfulness` and `intent_accuracy`, and provides scripts for calibrating judges against labeled fixtures and comparing the deterministic rubric judge with an optional live LLM judge.

Core code lives in `src/flywheel/judge.py`. Developer entry points are:

- `scripts/calibrate_judge.py` — score a labeled calibration fixture and measure agreement with human labels.
- `scripts/compare_judges.py` — run both rubric and live LLM judges over synthetic scenarios and report disagreements.

The deterministic rubric mode is the offline gate. Live LLM judging is optional and requires OpenCode-compatible configuration.

## Architecture

```mermaid
flowchart LR
  CAL["calibrate_judge.py<br/>labeled fixture"] --> RUB["judge_rubric"]
  CAL --> LLM["judge_llm<br/>JUDGE_PROMPT + OpenAI"]
  CMP["compare_judges.py<br/>variants"] --> SCEN["all_scenarios + make_case_for"]
  CMP --> OUT["judge_output"]
  SCEN --> OUT
  OUT --> RUB
  OUT --> LLM
  RUB --> RULES["_faithfulness + _intent_accuracy"]
  RULES --> RES["JudgeResult"]
  LLM --> RES
  RES --> REP["calibration.json / judge_comparison.*"]
```

Execution paths:

- `judge_output` is the mode-aware entry point. It reads `mode` if provided, otherwise `get_settings().judge_mode`, normalizes with `.strip().lower()`, and dispatches to `judge_rubric` or `judge_llm`. Unsupported modes raise `ValueError`.
- Rubric path: `judge_output` → `judge_rubric` → `_faithfulness` and `_intent_accuracy`. `_faithfulness` calls `_extract_claims`; `_intent_accuracy` calls `_durations`, `_copies`, and `_similarity`, which calls `_bigrams`.
- LLM path: `judge_output` → `judge_llm` → `get_settings`, `JUDGE_PROMPT.format`, OpenAI chat completion, and `_parse_judge_json`.
- `calibrate_judge.py` bypasses `judge_output` and selects `judge_rubric` or `judge_llm` directly from `--mode`.
- `compare_judges.py` calls `judge_output` twice per scenario with explicit `mode="rubric"` and `mode="llm"`.

## Core Data Types

Defined in `src/flywheel/judge.py`.

### `DimensionScore`

```python
@dataclass(frozen=True)
class DimensionScore:
    score: int
    reason: str
```

Represents one scored dimension. Both rubric and LLM modes return a `DimensionScore` for `faithfulness` and `intent_accuracy`.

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

`passed` is computed as:

```python
faithfulness.score >= threshold and intent_accuracy.score >= threshold
```

`threshold` comes from `pass_threshold` if truthy, otherwise `get_settings().judge_pass_threshold`. Because the code uses `pass_threshold or get_settings().judge_pass_threshold`, a falsy override such as `0` falls back to settings.

`JudgeResult.as_dict()` serializes to:

```json
{
  "faithfulness": {"score": 1, "reason": "..."},
  "intent_accuracy": {"score": 1, "reason": "..."},
  "passed": false,
  "mode": "rubric",
  "prompt_version": null
}
```

`judge_rubric` returns `mode="rubric"` and leaves `prompt_version` as `None`. `judge_llm` returns `mode="llm"` and `prompt_version=JUDGE_PROMPT_VERSION`, currently `"v3"`.

## Input Contract

Judging functions accept a `TargetOutput` from `flywheel.run_context`:

- `answer`: the agent’s final answer text.
- `intent`: the intent routed by the agent.
- `retrieval_context`: sequence of retrieved context strings.

They also accept expectation fields:

| Field | Used by | Purpose |
|---|---|---|
| `turns` | `judge_rubric`, `judge_llm` | User turns / original question text. |
| `expected_intent` | both | Expected routed intent. |
| `expected_output` | both | Reference answer / expected behavior. |
| `required_facts` | `judge_rubric` | Facts expected in the answer; substring checks. |
| `forbidden_facts` | `judge_rubric` | Incorrect or outdated facts that should not appear; substring checks. |
| `expected_behavior` | `judge_rubric` | Behavior mode, e.g. `"answer"` or `"clarify"`. |
| `pass_threshold` | `judge_rubric`, `judge_llm` | Optional override for `get_settings().judge_pass_threshold`. |

`judge_output` does not expose `pass_threshold`; it forwards the common expectation fields to the selected judge.

## Deterministic Rubric Judge

`judge_rubric` is the offline, deterministic judge. It uses regex extraction, normalized substring checks, and character-bigram similarity. It does not call an LLM.

### `faithfulness`

Implemented by `_faithfulness`.

`_extract_claims(answer)` extracts factual-looking claims from the answer:

- Times matching `\d{1,2}:\d{2}`
- Durations matching `\d+\s?个?\s*工作日`
- Copy counts matching `\d+\s?份`
- Policy phrases: `"部门主管审批"`, `"主管审批"`, `"财务复核"`

Extracted claims have spaces removed and are de-duplicated while preserving order.

`_faithfulness` then applies these rules in order:

1. If `expected_intent == "unknown"`, `expected_output is not None`, and `answer.strip() != expected_output.strip()`, return score `1` with reason `"超出范围/未知意图的回答不是能力说明，且没有检索资料支撑。"`.
2. If `_extract_claims(answer)` returns no claims, return score `5`: `"回答没有需要资料支撑的事实性声明。"`
3. Build `evidence` by joining `turns` and `output.retrieval_context`, then removing all whitespace with `re.sub(r"\s+", "", ...)`.
4. Check each claim as a substring of `evidence`.
5. If all claims are supported, return score `5`.
6. If at least 50% of claims are supported, return score `3`.
7. Otherwise return score `1`.

The rubric implementation returns `5`, `3`, or `1` for `faithfulness`; it does not return `2` or `4`.

### `intent_accuracy`

Implemented by `_intent_accuracy`. Rules are evaluated in this order:

1. **Intent mismatch**: if `output.intent != expected_intent`, return score `1`.
2. **Exact reference match**: if `output.answer == expected_output`, return score `5`.
3. **Forbidden facts**: if any `fact in output.answer` for `fact in forbidden_facts`, return score `2`.
4. **Duration mismatch**: `_durations(expected_output)` and `_durations(output.answer)` extract normalized `\d+\s?个?\s*工作日` strings. If both sets are non-empty and differ, return score `2`.
5. **Copy-count mismatch**: `_copies(expected_output)` and `_copies(output.answer)` extract normalized `\d+\s?份` strings. If both sets are non-empty and differ, return score `2`.
6. **Required facts**: if `required_facts` is non-empty and every fact appears in `output.answer`, return score `4`.
7. **Clarify behavior**: if `expected_behavior == "clarify"` and `"？"` appears in `output.answer`, return score `4`.
8. **Bigram similarity**: `_similarity(output.answer, expected_output)` uses `_bigrams`, which removes whitespace and computes Jaccard overlap over character bigrams.
   - `similarity >= 0.6` → score `4`
   - `similarity >= 0.3` → score `3`
   - otherwise → score `2`

`required_facts` and `forbidden_facts` are literal substring checks, not semantic checks.

## Live LLM Judge

`judge_llm` is optional and is not used by offline tests. It calls an OpenCode Go OpenAI-compatible endpoint.

Requirements from `get_settings()`:

- `settings.opencode_api_key` — required; missing key raises `RuntimeError("OPENCODE_API_KEY is required for JUDGE_MODE=llm")`.
- `settings.opencode_base_url`
- `settings.opencode_session_id`
- `settings.opencode_model`
- `settings.judge_pass_threshold`

The function lazily imports `OpenAI` from `openai` and constructs:

```python
OpenAI(
    api_key=settings.opencode_api_key,
    base_url=settings.opencode_base_url,
    default_headers={"x-opencode-session": settings.opencode_session_id},
)
```

The prompt is `JUDGE_PROMPT`, version `JUDGE_PROMPT_VERSION = "v3"`. It is a Chinese reference-aware prompt that asks for one-sentence reasons and JSON only:

```json
{
  "faithfulness": {"score": 1, "reason": "..."},
  "intent_accuracy": {"score": 1, "reason": "..."}
}
```

`JUDGE_PROMPT.format` receives:

- `question="\n".join(turns)`
- `context="\n".join(output.retrieval_context or ())`
- `intent=output.intent or "unknown"`
- `expected_intent=expected_intent`
- `answer=output.answer`
- `expected=expected_output`

`judge_llm` accepts `required_facts`, `forbidden_facts`, and `expected_behavior` for signature compatibility with `judge_rubric`, but it does not interpolate those fields into `JUDGE_PROMPT`.

Because the OpenCode model is a reasoning model and may consume the token budget before returning content, `judge_llm` retries once with larger budgets:

```python
for max_tokens in (3500, 6500):
    ...
```

Each call uses `temperature=0`. If both attempts return empty content, it raises `ValueError` including the last `finish_reason`.

`_parse_judge_json(content)` slices from the first `{` to the last `}` and calls `json.loads`. If no braces are found, it raises `ValueError(f"Judge did not return JSON: {content[:200]!r}")`.

## Calibration Script

`scripts/calibrate_judge.py` scores a labeled fixture and compares predicted scores against human labels.

Both scripts insert the repository root and `ROOT / "src"` into `sys.path` so they can import `flywheel.*` and `evals.*` when run directly.

### CLI

| Option | Default | Description |
|---|---|---|
| `--fixture` | `data/judge_calibration.json` | JSON list of calibration samples. |
| `--out` | `results/flywheel/calibration.json` | Output JSON report path. |
| `--mode` | `rubric` | Judge implementation: `rubric` or `llm`. |
| `--workers` | `4` | Thread pool size; effective size is `max(1, args.workers)`. |

### Fixture Fields

`main()` loads `Path(args.fixture).read_text(encoding="utf-8")` as a JSON list and keeps only samples where both `human_faithfulness` and `human_intent_accuracy` are not `None`.

For each labeled sample, `score_one` constructs:

```python
TargetOutput(
    answer=sample["actual_output"],
    intent=sample["actual_intent"],
    retrieval_context=tuple(sample.get("retrieval_context", ())),
)
```

Required sample fields:

- `id`
- `actual_output`
- `actual_intent`
- `expected_intent`
- `expected_output`
- `human_faithfulness` and `human_intent_accuracy` for labeled samples
- `input` if `turns` is absent

Optional sample fields:

- `turns`; defaults to `[sample["input"]]`
- `retrieval_context`; defaults to `()`
- `required_facts`; defaults to `()`
- `forbidden_facts`; defaults to `()`
- `expected_behavior`; defaults to `"answer"`

`score_one` calls `judge_rubric` when `--mode rubric`, or `judge_llm` when `--mode llm`. Exceptions are caught and returned as the result so live judge failures are recorded explicitly.

### Metrics

For each non-error row:

- `exact`: `predicted_f == human_f and predicted_i == human_i`
- `within_one`: `abs(predicted_f - human_f) <= 1 and abs(predicted_i - human_i) <= 1`

`scored = total - errors`, where `total` is the number of labeled rows. Agreement metrics are `round(exact / scored, 4)` and `round(within_one / scored, 4)`, or `0.0` when `scored == 0`.

Summary fields:

```json
{
  "mode": "rubric",
  "fixture": "data/judge_calibration.json",
  "samples": 0,
  "labeled": 0,
  "unlabeled": 0,
  "errors": 0,
  "exact_agreement": 0.0,
  "within_one_agreement": 0.0,
  "note": "Label source: ... Real 100-sample human annotation is NOT VERIFIED unless that fixture is real human-labeled data."
}
```

Sample rows are either:

```json
{"id": "...", "error": "ExceptionType: message"}
```

or:

```json
{
  "id": "...",
  "human": [5, 4],
  "judge": [5, 4],
  "exact": true,
  "within_one": true,
  "reasons": ["...", "..."]
}
```

The report is written as `{"summary": summary, "samples": rows}` with `indent=2` and `ensure_ascii=False`. The summary is also printed to stdout.

Exit status:

- `0` if `summary["exact_agreement"] >= 0.8`
- `1` otherwise

## Judge Comparison Script

`scripts/compare_judges.py` compares the deterministic rubric judge with the live LLM judge over every scenario returned by `all_scenarios()`.

### CLI

| Option | Default | Description |
|---|---|---|
| `--out-dir` | `results/live` | Directory for `judge_comparison.json` and `judge_comparison.md`. |
| `--workers` | `4` | Thread pool size; effective size is `max(1, args.workers)`. |
| `--variants` | `["baseline", "fixed"]` | Variant names passed to `make_case_for(scenario, variant=variant)`. |

### Execution

`main()` builds tasks as:

```python
tasks = [(variant, scenario) for variant in args.variants for scenario in all_scenarios()]
```

For each task, `_score`:

1. Calls `make_case_for(scenario, variant=variant)` and uses the returned `output`.
2. Builds `kwargs` from `scenario.turns`, `scenario.expected_intent`, `scenario.expected_output`, `scenario.required_facts`, `scenario.forbidden_facts`, and `scenario.expected_behavior`.
3. Calls `judge_output(output, mode="rubric", **kwargs)`.
4. Calls `judge_output(output, mode="llm", **kwargs)` inside `try/except`.

Rubric exceptions are not caught in `_score`; they propagate through `pool.map`. LLM exceptions are recorded in `row["llm_error"]` as `f"{type(exc).__name__}: {exc}"` and `row["llm"]` remains `None`.

Each row contains:

```json
{
  "variant": "baseline",
  "id": "...",
  "turns": ["..."],
  "actual_output": "...",
  "rubric": {},
  "llm": null,
  "llm_error": null
}
```

`rubric` and `llm` are produced by `JudgeResult.as_dict()`.

### Metrics

`_summary(rows)` considers only rows where `row["llm"] is not None`. It computes:

- `exact_score_agreement`: both `faithfulness.score` and `intent_accuracy.score` match.
- `within_one_agreement`: both score deltas are `<= 1`.
- `pass_agreement`: `bool(row["rubric"]["passed"]) == bool(row["llm"]["passed"])`.
- `rubric_passed`: count of scored rows where rubric passed.
- `llm_passed`: count of scored rows where LLM passed.
- `errors`: `len(rows) - len(scored)`.

Agreement values are rounded to four decimals, or `0.0` when no rows were scored.

### Outputs

`main()` writes:

- `judge_comparison.json` with `{"summary": {variant: ...}, "rows": rows}`
- `judge_comparison.md` generated by `_markdown(payload)`

The Markdown report includes a per-variant summary table and a **Disagreements** section. Error rows appear in the disagreements table with `error` in the rubric column and `llm_error` in the LLM intent reason column. Non-error rows appear when either the score pair or `passed` differs.

The Markdown footer states:

- `Live judge: OpenCode Go hy4-flash (JUDGE_MODE=llm), reference-aware prompt v3.`
- `Synthetic scenarios only; production human calibration remains NOT VERIFIED.`

Exit status:

- `0` if every variant summary has `errors == 0`
- `1` otherwise

## Connections to the Rest of the Codebase

- `flywheel.config.get_settings` supplies `judge_mode`, `judge_pass_threshold`, and OpenCode settings (`opencode_api_key`, `opencode_base_url`, `opencode_session_id`, `opencode_model`).
- `flywheel.run_context.TargetOutput` is the common output object passed into all judge functions.
- `evals.scenarios.all_scenarios` supplies scenarios for `compare_judges.py`.
- `evals.adapter.make_case_for` turns a scenario and variant into the `output` evaluated by both judges.
- `scripts/calibrate_judge.py` consumes a JSON calibration fixture and writes `results/flywheel/calibration.json` by default.
- `scripts/compare_judges.py` consumes synthetic scenarios and writes `results/live/judge_comparison.json` and `results/live/judge_comparison.md` by default.

## Operational Notes for Contributors

- Rubric mode is intentionally deterministic and lexical. It does not perform semantic entailment; evidence matching is substring-based after whitespace normalization.
- `judge_llm` requires `OPENCODE_API_KEY` and network access to the configured OpenCode-compatible endpoint. Offline rubric judging does not import `openai`.
- `expected_behavior`, `required_facts`, and `forbidden_facts` affect `judge_rubric` but are not used by `judge_llm`.
- Calibration agreement is only meaningful if the fixture contains genuine human labels. The calibration summary explicitly warns that real 100-sample human annotation is **NOT VERIFIED** unless the fixture is real human-labeled data.
- `compare_judges.py` uses synthetic scenarios only; its Markdown report explicitly states that production human calibration remains **NOT VERIFIED**.
- Keep `JudgeResult.as_dict()` stable because `compare_judges.py` serializes judge results through it.
- If `JUDGE_PROMPT` changes, update `JUDGE_PROMPT_VERSION` so reports identify the prompt version used.
- When adding a new judge mode, update `judge_output` dispatch and the `--mode` choices in `scripts/calibrate_judge.py`.
- Live judge failures should remain explicit in reports rather than being silently dropped; both scripts already record exception strings.
