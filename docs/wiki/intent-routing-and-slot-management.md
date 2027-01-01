# Intent Routing and Slot Management

`src/flywheel/router.py` and `src/flywheel/slots.py` implement deterministic, rule-based intent classification and slot management for the HR admin assistant. The module supports two primary flows:

- **Proof / certificate requests**: e.g. income or employment certificates, purpose, copies, question detection.
- **Bus / shuttle queries**: e.g. direction and date for headquarters/R&D Park shuttle questions.

There are no classes or external service calls in this module. All behavior is exposed through module-level functions and constants using Python’s standard `re` library.

The `fix_router` and `fix_slots` keyword-only flags select fixed behavior versus baseline behavior. They are independent: enabling one does not enable the other.

## Architecture and Integration

The main execution flow is:

`main (src/flywheel/cli.py)` → `run_target (src/flywheel/app.py)` → `classify (src/flywheel/router.py)`

`run_target` is also the integration point that calls `extract_slots` and `merge_slots` from `src/flywheel/slots.py`. The router and slot modules have no outgoing calls to other modules.

```mermaid
flowchart LR
    main["main<br/>src/flywheel/cli.py"] --> run_target["run_target<br/>src/flywheel/app.py"]
    run_target --> classify["classify<br/>src/flywheel/router.py"]
    run_target --> extract_slots["extract_slots<br/>src/flywheel/slots.py"]
    run_target --> merge_slots["merge_slots<br/>src/flywheel/slots.py"]
    classify -. "intent" .-> extract_slots
    extract_slots -. "extracted slots" .-> merge_slots
```

Solid arrows show direct calls from the call graph. Dashed arrows show the intent and slot data passed between steps by the caller.

`merge_slots` does not mutate `previous`; it returns a new dictionary. The caller is responsible for storing the returned session state.

## Baseline vs Fixed Behavior

| Flag | Baseline (`False`) | Fixed (`True`) |
| --- | --- | --- |
| `fix_router` | Ignores `_BUS_PATTERN`; vague location/time hints can fall through to `baseline_vague_fallback` and route to `proof`. | Enables `_BUS_PATTERN` for keyword-less shuttle questions and disables the vague proof fallback. |
| `fix_slots` | `_extract_purpose` only recognizes explicit `purpose ...` syntax; `merge_slots` drops `purpose` from session state. | `_extract_purpose` also scans `PURPOSE_WORDS`; `merge_slots` persists `purpose` and resets slots when intent changes. |

These flags intentionally preserve the baseline bugs so tests can compare the old and fixed behavior.

## Intent Routing

### `classify(query: str, *, fix_router: bool) -> dict[str, object]`

`classify` strips and lowercases the query, then applies rules in order. The first matching rule wins. The returned dictionary contains:

- `intent`: `"bus"`, `"proof"`, or `"unknown"`
- `confidence`: a fixed score associated with the matched rule
- `matched_rule`: the rule identifier

| Order | Condition | Result | `matched_rule` |
| --- | --- | --- | --- |
| 1 | `fix_router=True` and `_BUS_PATTERN.search(lower)` | `bus`, `0.9` | `few_shot_location_time_rule` |
| 2 | Any word in `BUS_STRONG` appears in `lower` | `bus`, `0.95` | `bus_keyword` |
| 3 | Any word in `PROOF_WORDS` appears in `lower` | `proof`, `0.9` | `proof_keyword` |
| 4 | `fix_router=False` and any word in `FALLBACK_PROOF_HINTS` appears in `lower` | `proof`, `0.55` | `baseline_vague_fallback` |
| 5 | No match | `unknown`, `0.2` | `no_match` |

Because `BUS_STRONG` is checked before `PROOF_WORDS`, a query containing both a strong bus keyword and a proof keyword routes to `bus`.

### Few-Shot Location/Time Rule

`_BUS_PATTERN` is the fixed-router rule for the article’s keyword-less shuttle bad case:

> `"I'm going to Headquarters tomorrow, what time is there a ride?"`

The query has no `"shuttle"` keyword, so `BUS_STRONG` does not match. With `fix_router=False`, `FALLBACK_PROOF_HINTS` matches `"headquarters"`, `"what time"`, and `"ride"`, causing the baseline bug: the query routes to `proof` with `baseline_vague_fallback`.

With `fix_router=True`, `_BUS_PATTERN` matches location-plus-time/ride phrasing and returns:

```python
{"intent": "bus", "confidence": 0.9, "matched_rule": "few_shot_location_time_rule"}
```

The regex covers two broad shapes, case-insensitively:

1. A preposition such as `to`, `from`, `at`, `back to`, `toward`, or `towards`, followed by `headquarters`, `hq`, or `r&d park`, followed within 40 characters by a time/ride cue such as `what time`, `when`, `ride`, `leave`, `depart`, or `run`.
2. A location (`headquarters`, `hq`, `r&d park`) followed within 40 characters by a time/ride cue such as `what time`, `when`, `is there a ride`, `a ride`, `leave`, `depart`, or `time`.

### Router Vocabulary Constants

| Constant | Used by | Contents / Notes |
| --- | --- | --- |
| `BUS_STRONG` | `classify` | `"shuttle"`, `"commuter"`, `"timetable"`, `"departure"`, `"departures"` |
| `PROOF_WORDS` | `classify` | `"certificate"`, `"employment"`, `"income"`, `"visa"`, `"loan"`, `"rental"`, `"onboarding"`, `"background check"`, `"household registration"`, `"guarantee"` |
| `FALLBACK_PROOF_HINTS` | `classify` baseline fallback | `"headquarters"`, `"hq"`, `"r&d park"`, `"meeting"`, `"what time"`, `"ride"`, `"time"` |
| `LOCATION_WORDS` | Declared in `router.py` | `"headquarters"`, `"hq"`, `"r&d park"`; not used directly by current `classify` logic |
| `TIME_OR_CAR` | Declared in `router.py` | `"what time"`, `"when"`, `"ride"`, `"leave"`, `"leaves"`, `"depart"`, `"departs"`, `"time"`; not used directly by current `classify` logic |

`LOCATION_WORDS` and `TIME_OR_CAR` are available as vocabulary constants, but the current location/time relationship is encoded in `_BUS_PATTERN`.

### Routing Examples

| Query | `fix_router` | `intent` | `matched_rule` |
| --- | --- | --- | --- |
| `"What time is the shuttle from R&D Park to Headquarters tomorrow?"` | `False` | `bus` | `bus_keyword` |
| `"I'm going to Headquarters tomorrow, what time is there a ride?"` | `False` | `proof` | `baseline_vague_fallback` |
| `"I'm going to Headquarters tomorrow, what time is there a ride?"` | `True` | `bus` | `few_shot_location_time_rule` |
| `"I need an income certificate for a visa"` | `True` | `proof` | `proof_keyword` |
| `"What's the weather like today?"` | `True` | `unknown` | `no_match` |

## Slot Extraction

### `extract_slots(intent: str, query: str, *, fix_slots: bool) -> dict[str, object]`

`extract_slots` strips the query and dispatches on `intent`.

| `intent` | Returned keys | Helper functions |
| --- | --- | --- |
| `"proof"` | `proof_type`, `purpose`, `copies`, `is_question` | `_extract_type`, `_extract_purpose`, `_extract_copies`, inline question regex |
| `"bus"` | `direction`, `date` | `_extract_direction`, `_extract_date` |
| Anything else | `{}` | None |

### Proof Slots

#### `proof_type`

`_extract_type(text: str) -> str | None` lowercases the text and checks for certificate type keywords:

- `"income"` → `"income certificate"`
- `"employment"` → `"employment certificate"`

If both appear, `"income"` wins because it is checked first. Otherwise returns `None`.

#### `purpose`

`_extract_purpose(text: str, *, fix_slots: bool) -> str | None` first checks an explicit purpose pattern:

```python
r"purpose(?:\s+is)?\s*[:=]?\s*([a-z][a-z ]{1,24})"
```

The match is lowercased and stripped. This works in both baseline and fixed modes.

When `fix_slots=True` and no explicit purpose phrase is found, `_extract_purpose` scans `PURPOSE_WORDS` in order and returns the first match:

```python
PURPOSE_WORDS = (
    "visa",
    "loan",
    "rental",
    "onboarding",
    "background check",
    "household registration",
    "guarantee",
)
```

When `fix_slots=False`, implicit purpose phrases such as `"for a visa"` are not extracted; only explicit `purpose ...` syntax is recognized.

#### `copies`

`_extract_copies(text: str) -> int | None` supports two patterns:

- Digits followed by `copy` or `copies`: `r"(\d+)\s*cop(?:y|ies)"`
- A word number followed by singular `copy`: `r"\b(one|two|three|four|five|a|an)\s+copy\b"`

Word numbers are mapped through `_NUMBER_WORDS`:

```python
_NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "a": 1, "an": 1}
```

Examples: `"2 copies"` → `2`, `"one copy"` → `1`, `"a copy"` → `1`.

#### `is_question`

For `intent == "proof"`, `extract_slots` computes `is_question` with:

```python
r"\?|\b(can|could|is|does|may|should|would)\b"
```

The regex is applied to the lowercased text, so it is case-insensitive.

### Bus Slots

#### `direction`

`_extract_direction(text: str) -> str | None` returns one of two canonical strings:

- `"Headquarters→R&D Park"`
- `"R&D Park→Headquarters"`

Behavior:

- If neither `headquarters`/`hq` nor `r&d park` appears, returns `None`.
- If both locations appear, the order of mention determines direction:
  - `headquarters` before `r&d park` → `"Headquarters→R&D Park"`
  - `r&d park` before `headquarters` → `"R&D Park→Headquarters"`
- If only `headquarters` or `hq` appears:
  - If any of `"back to r&d park"`, `"from headquarters"`, or `"headquarters to r&d"` appears → `"Headquarters→R&D Park"`
  - Otherwise → `"R&D Park→Headquarters"`
- If only `r&d park` appears → `"R&D Park→Headquarters"`

`_extract_direction` checks `"headquarters"` before `"hq"`. If both tokens appear, the index of `"headquarters"` is used.

#### `date`

`_extract_date(text: str) -> str | None` checks date expressions in this order:

1. Relative phrases: `"day after tomorrow"`, `"tomorrow"`, `"today"`.  
   `"day after tomorrow"` is checked before `"tomorrow"` so it is not shortened.
2. Weekday phrases with `this` or `next`, e.g. `"this Friday"`, `"next Monday"`.
3. Full month plus day, e.g. `"March 5"`, or ISO date, e.g. `"2026-06-24"`.

Regex matches for weekdays, month/day, and ISO dates preserve the original casing from the query. Relative phrases return their lowercase literal.

## Session Write-Back

### `merge_slots(previous: dict[str, object], extracted: dict[str, object], *, fix_slots: bool) -> dict[str, object]`

`merge_slots` combines existing session slots with newly extracted slots and returns a new dictionary.

Typical usage pattern, as asserted in `tests/test_slots.py`:

```python
extracted = extract_slots(intent, query, fix_slots=fix_slots)
state = merge_slots(state, extracted, fix_slots=fix_slots)
```

### Baseline Merge (`fix_slots=False`)

Baseline merge reproduces the purpose-persistence bug:

- `purpose` is removed from `previous`.
- `purpose` is excluded from `extracted`.
- Other non-`None` extracted values overwrite previous values.
- There is no cross-intent slot reset.

As a result, after an employee answers `"For a visa"`, `state.get("purpose")` remains `None`, causing the agent to keep asking for the purpose.

### Fixed Merge (`fix_slots=True`)

Fixed merge writes provided slots back into session state:

- Values where `value is not None and value is not False` overwrite existing keys.
- `None` and `False` are inserted only when the key is absent; they do not erase an existing value.
- The `value is not False` check is identity-based, so integer copy counts such as `0` are treated as provided values.

Fixed merge also resets slots belonging to the other flow:

| Extracted trigger | Keys removed |
| --- | --- |
| `extracted.get("direction") is not None` | `proof_type`, `purpose`, `copies`, `is_question` |
| `extracted.get("proof_type") is not None` or `extracted.get("purpose") is not None` | `direction`, `date` |

The reset triggers are narrow: a bus extraction with only `date` does not clear proof slots, and a proof extraction with only `copies` or `is_question` does not clear bus slots.

## Tests

### `tests/test_router.py`

| Test | Coverage |
| --- | --- |
| `test_bus_keyword_routes_bus` | Strong bus keyword routes to `bus` even with `fix_router=False`. |
| `test_location_time_without_bus_keyword_needs_few_shot_rule` | Baseline misroutes the keyword-less Headquarters/ride question to `proof`; fixed router returns `bus` with `few_shot_location_time_rule`. |
| `test_proof_routes_proof` | `"I need an income certificate for a visa"` routes to `proof`. |
| `test_unknown_intent` | Unrelated weather query routes to `unknown`. |

### `tests/test_slots.py`

| Test | Coverage |
| --- | --- |
| `test_fixed_extracts_type_purpose_and_copies` | Fixed extraction returns `employment certificate`, `loan`, and `2`. |
| `test_baseline_misses_purpose` | Baseline extracts `income certificate` but leaves `purpose` as `None`. |
| `test_fixed_purpose_write_back` | Fixed merge persists `proof_type` and `purpose` across turns. |
| `test_baseline_purpose_not_persisted` | Baseline merge drops `purpose` while retaining `proof_type`. |
| `test_bus_slots` | Bus extraction returns `{"direction": "Headquarters→R&D Park", "date": "tomorrow"}`. |

## Contributor Notes

- To add strong shuttle vocabulary, update `BUS_STRONG`. To handle new keyword-less location/time phrasing, update `_BUS_PATTERN`.
- To add proof vocabulary, update `PROOF_WORDS`. If the word should also be extractable as a `purpose` slot, update `PURPOSE_WORDS`.
- To support a new certificate type, update `_extract_type`.
- To support new shuttle directions or date formats, update `_extract_direction` or `_extract_date`.
- Preserve `fix_router=False` and `fix_slots=False` behavior unless the tests are intentionally updated; several tests assert the baseline bugs.
- `matched_rule` values such as `few_shot_location_time_rule` and `baseline_vague_fallback` are part of the test contract.
- Current regex limitations: explicit `purpose` capture accepts a short lowercase alphabetic/space span, word-number copy extraction only matches singular `copy`, direction detection relies on location order and a small set of HQ-only phrases, and date detection supports only the listed relative, weekday, month/day, and ISO formats.
