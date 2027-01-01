# Intent Routing and Slot Extraction

## Purpose and scope

This module implements the deterministic, rule-based intent router and slot extractor for the HR admin assistant flows: **开证明** (`proof`) and **查班车** (`bus`). It lives in two files:

- `src/flywheel/router.py`: classifies a user query into `bus`, `proof`, or `unknown`.
- `src/flywheel/slots.py`: extracts intent-specific slots and merges them into session slot state.

The module supports baseline and fixed behavior through keyword-only flags:

- `fix_router` controls `classify`.
- `fix_slots` controls `extract_slots` and `merge_slots`.

The baseline behavior intentionally reproduces two known bugs:

1. Vague location/time questions without the word `班车` are routed to `proof`.
2. The `purpose` slot is not persisted across turns, causing the assistant to repeatedly ask `请问用途是什么？`.

The fixed variants add a few-shot bus routing rule and persist/clear slots correctly. There are no classes, no external service calls, and no dependencies beyond Python’s standard `re` module.

## Architecture and execution flow

`main` in `src/flywheel/cli.py` starts the flow by calling `run_target` in `src/flywheel/app.py`. `run_target` calls `classify`, then `extract_slots` with the chosen intent, then `merge_slots` with the previous session state and newly extracted slots. `extract_slots` delegates to private helper functions in `src/flywheel/slots.py`.

```mermaid
flowchart TD
    main["main (src/flywheel/cli.py)"] --> run["run_target (src/flywheel/app.py)"]
    run --> classify["classify (src/flywheel/router.py)"]
    run --> extract["extract_slots (src/flywheel/slots.py)"]
    extract --> helpers["_extract_type / _extract_purpose / _extract_copies / _extract_direction / _extract_date"]
    run --> merge["merge_slots (src/flywheel/slots.py)"]
    classify --> intent["intent + confidence + matched_rule"]
    extract --> slots["proof or bus slots"]
    slots --> merge
```

The router and slot modules have no outgoing calls. They operate on strings and dictionaries and return new dictionaries; `merge_slots` does not mutate the top-level `previous` dictionary.

## Public API

| Function | Signature | Purpose |
| --- | --- | --- |
| `classify` | `classify(query: str, *, fix_router: bool) -> dict[str, object]` | Returns `intent`, `confidence`, and `matched_rule`. |
| `extract_slots` | `extract_slots(intent: str, query: str, *, fix_slots: bool) -> dict[str, object]` | Extracts slots for `proof` or `bus`; returns `{}` for other intents. |
| `merge_slots` | `merge_slots(previous: dict[str, object], extracted: dict[str, object], *, fix_slots: bool) -> dict[str, object]` | Merges extracted slots into session state. |

`fix_router` and `fix_slots` are independent. Enabling `fix_router` does not change slot extraction, and enabling `fix_slots` does not change classification.

## Intent classification (`src/flywheel/router.py`)

`classify` strips leading/trailing whitespace with `query.strip()` and applies rules in a fixed precedence order. Confidence values are static rule scores, not calibrated probabilities. `matched_rule` identifies which branch fired and is useful for debugging and evaluation.

### Rule precedence

| Order | Condition | Result | `matched_rule` |
| --- | --- | --- | --- |
| 1 | `fix_router=True` and `_BUS_PATTERN.search(text)` | `bus`, `0.9` | `few_shot_location_time_rule` |
| 2 | Any `BUS_STRONG` word in `text` | `bus`, `0.95` | `bus_keyword` |
| 3 | Any `PROOF_WORDS` word in `text` | `proof`, `0.9` | `proof_keyword` |
| 4 | `fix_router=False` and any `FALLBACK_PROOF_HINTS` word in `text` | `proof`, `0.55` | `baseline_vague_fallback` |
| 5 | No match | `unknown`, `0.2` | `no_match` |

Because of this order:

- The fixed few-shot bus rule runs before strong bus keywords.
- Strong bus keywords run before proof keywords.
- Proof keywords run before the baseline vague fallback.
- The baseline vague fallback only runs when `fix_router=False`.

### Keyword sets

```python
BUS_STRONG = ("班车", "通勤车", "时刻表", "发车")
PROOF_WORDS = ("证明", "在职", "收入", "签证", "贷款", "租房", "背调", "落户", "担保")
LOCATION_WORDS = ("总部", "研发园")
TIME_OR_CAR = ("几点", "有车", "车", "发车", "时间", "怎么去", "来得及")
FALLBACK_PROOF_HINTS = ("总部", "研发园", "开会", "几点", "有车", "时间")
```

`LOCATION_WORDS` and `TIME_OR_CAR` are defined but not directly referenced by `classify`; `_BUS_PATTERN` encodes the location/time relationship used by the fixed router.

### Fixed few-shot bus rule

`_BUS_PATTERN` is enabled only when `fix_router=True`. It was added for the bad case:

```text
我明天去总部开会，几点有车
```

That query has no `班车` keyword but still means bus lookup. The pattern has two alternatives:

1. Action verb (`去|到|回|从|前往`) + location (`总部|研发园`) + time/car phrase (`几点|有车|车|发车|怎么去|来得及|时间`).
2. Location + direction verb (`回|去|到`) + other location + time/car phrase (`几点|车|发车|时间`).

Bounded wildcards such as `.{0,8}` and `.{0,12}` allow intervening words like `开会` while limiting how far apart the signals can be.

When `fix_router=False`, `_BUS_PATTERN` is ignored and the same query falls through to `baseline_vague_fallback`, returning `proof` with confidence `0.55`.

## Slot extraction (`src/flywheel/slots.py`)

`extract_slots(intent, query, *, fix_slots)` strips the query and dispatches on the exact `intent` string.

### Return shapes

For `intent == "proof"`:

```python
{
    "proof_type": _extract_type(text),
    "purpose": _extract_purpose(text, fix_slots=fix_slots),
    "copies": _extract_copies(text),
    "is_question": any(token in text for token in ("吗", "能否", "能不能", "是否", "可以吗")),
}
```

For `intent == "bus"`:

```python
{
    "direction": _extract_direction(text),
    "date": _extract_date(text),
}
```

For any other intent, `extract_slots` returns `{}`.

Missing slots are represented as `None` for proof type, purpose, copies, direction, and date. `is_question` is always a boolean for the `proof` flow.

### Private helpers

| Helper | Returns | Behavior |
| --- | --- | --- |
| `_extract_type` | `"收入证明"`, `"在职证明"`, or `None` | Checks `"收入"` before `"在职"`, so a query containing both returns `"收入证明"`. |
| `_extract_purpose` | `str` or `None` | First matches `用途(?:是\|为\|[:：])\s*([\u4e00-\u9fff]{2,6})`. If no explicit marker matches and `fix_slots=True`, falls back to `PURPOSE_WORDS`. |
| `_extract_copies` | `int` or `None` | Matches Arabic digits before Chinese numerals: `(\d+)\s*份`, then `([一两二三四五])\s*份`. |
| `_extract_direction` | `"总部→研发园"`, `"研发园→总部"`, or `None` | Uses location order and single-location directional heuristics. |
| `_extract_date` | `str` or `None` | Checks relative words in order `("明天", "今天", "后天")`, then matches `M月D日`, `YYYY-MM-DD`, `下周[一二三四五六日天]`, or `本周[一二三四五六日天]`. |

### Purpose extraction and `fix_slots`

`PURPOSE_WORDS` is:

```python
PURPOSE_WORDS = ("签证", "贷款", "租房", "入职", "背调", "落户", "担保")
```

The explicit `用途...` regex works in both baseline and fixed modes. However, when `fix_slots=False`, `merge_slots` drops `purpose` even if `_extract_purpose` found it. When `fix_slots=True`, `_extract_purpose` also recognizes standalone purpose keywords from `PURPOSE_WORDS`, and `merge_slots` persists the result.

### Direction extraction

`_extract_direction` returns canonical arrow strings:

- If both `总部` and `研发园` appear, it compares their first positions with `text.index(...)`:
  - `总部` before `研发园` → `"总部→研发园"`
  - `研发园` before `总部` → `"研发园→总部"`
- If only `总部` appears:
  - Contains `回研发园`, `总部回`, or `从总部` → `"总部→研发园"`
  - Otherwise → `"研发园→总部"`
- If only `研发园` appears → `"研发园→总部"`
- Otherwise → `None`

This is order-sensitive and based on first occurrence, so repeated location mentions can affect the result.

### Date extraction

`_extract_date` checks relative words before the regex date patterns, in this fixed order:

1. `明天`
2. `今天`
3. `后天`
4. `(\d{1,2}月\d{1,2}日|\d{4}-\d{2}-\d{2}|下周[一二三四五六日天]|本周[一二三四五六日天])`

The returned value is the raw matched substring, not normalized to a standard date format.

## Slot merging and session state (`merge_slots`)

`merge_slots(previous, extracted, *, fix_slots)` combines extracted slots with existing session state. It returns a new dictionary and does not mutate the top-level `previous` dictionary.

### Baseline behavior (`fix_slots=False`)

Baseline merging intentionally drops `purpose`:

```python
kept = {k: v for k, v in previous.items() if k != "purpose"}
merged = {**kept, **{k: v for k, v in extracted.items() if v is not None and k != "purpose"}}
merged.pop("purpose", None)
return merged
```

Consequences:

- Previous `purpose` is removed.
- Extracted `purpose` is ignored.
- Other non-`None` extracted slots overwrite previous values.
- `None` and `False` extracted values are not written.
- No cross-intent slot reset is performed.

This models the baseline bug where the assistant keeps asking for purpose after the employee has already answered.

### Fixed behavior (`fix_slots=True`)

Fixed merging starts from `dict(previous)` and applies extracted values with this rule:

```python
if value is not None and value is not False:
    merged[key] = value
elif key not in merged:
    merged[key] = value
```

Consequences:

- Non-`None`, non-`False` extracted values overwrite existing slots.
- `None` or `False` is inserted only when the key is absent.
- Previously collected slots are preserved when the current turn does not provide a new value.
- `is_question=False` does not overwrite an existing `is_question=True`.

The fixed variant also clears slots that belong to the other flow:

- If `extracted.get("direction") is not None`, it removes `proof_type`, `purpose`, `copies`, and `is_question`.
- If `extracted.get("proof_type") is not None` or `extracted.get("purpose") is not None`, it removes `direction` and `date`.

Reset triggers are specific. A bus turn with only `date` does not clear proof slots, and a proof turn with only `copies` or `is_question` does not clear bus slots.

## Examples

Fixed routing for the few-shot bad case:

```python
classify("我明天去总部开会，几点有车", fix_router=True)
# {'intent': 'bus', 'confidence': 0.9, 'matched_rule': 'few_shot_location_time_rule'}

classify("我明天去总部开会，几点有车", fix_router=False)
# {'intent': 'proof', 'confidence': 0.55, 'matched_rule': 'baseline_vague_fallback'}
```

Proof slot extraction and baseline purpose loss:

```python
extracted = extract_slots("proof", "我要开收入证明，用途是签证，两份吗", fix_slots=True)
# {'proof_type': '收入证明', 'purpose': '签证', 'copies': 2, 'is_question': True}

merge_slots({}, extracted, fix_slots=False)
# {'proof_type': '收入证明', 'copies': 2, 'is_question': True}

merge_slots({}, extracted, fix_slots=True)
# {'proof_type': '收入证明', 'purpose': '签证', 'copies': 2, 'is_question': True}
```

Bus slot extraction:

```python
extract_slots("bus", "明天从总部回研发园有车吗", fix_slots=True)
# {'direction': '总部→研发园', 'date': '明天'}
```

## Contributor notes and limitations

- Rule order is significant. Adding terms to `BUS_STRONG` can cause bus classification to win over `PROOF_WORDS`; adding terms to `PROOF_WORDS` can win over the baseline vague fallback.
- Matching is substring-based and case-insensitive only where Chinese text has no case distinction. There is no tokenization or normalization.
- `_BUS_PATTERN` uses bounded wildcards and has slightly different final phrase sets in its two alternatives. Check both alternatives when adding new bus phrasing.
- `_extract_purpose` captures 2–6 Chinese characters after an explicit `用途` marker; without a marker, fixed mode only recognizes exact `PURPOSE_WORDS` substrings.
- `_extract_copies` supports Arabic digits and Chinese numerals `一`, `两`, `二`, `三`, `四`, `五` only.
- `_extract_direction` uses first occurrence order and simple heuristics for single-location queries.
- `_extract_date` prioritizes `明天`, `今天`, `后天` over regex date patterns regardless of where they appear in the query.
- When adding a new slot key, update `extract_slots` and the reset key lists in `merge_slots` so cross-intent state does not become stale.
- When testing changes, assert both `matched_rule` and the returned slot dictionary under both `fix_router`/`fix_slots` settings.
