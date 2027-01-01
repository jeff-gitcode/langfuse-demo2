# Application Entry Points and Runtime

The Application Entry Points and Runtime module is the executable boundary and turn-level orchestrator for the Langfuse data flywheel POC: a deterministic HR admin assistant with a traceable four-stage pipeline. It spans:

- `src/flywheel/__init__.py` — package-level public exports
- `src/flywheel/__main__.py` — `python -m flywheel` entry point
- `src/flywheel/cli.py` — CLI wrapper around `run_target`
- `src/flywheel/app.py` — `run_target` and the four-stage runtime pipeline
- `src/flywheel/run_context.py` — shared trace, output, session, and evaluation records

The core runtime function is `run_target(query, ...)` in `src/flywheel/app.py`. It runs one assistant turn through `route -> slots -> retrieve -> generate`, records each stage as a `TraceStep`, updates optional `SessionState`, and emits the turn through `emit_turn`.

```mermaid
flowchart TD
    A["__main__.py / cli.main"] --> B["app.run_target"]
    B --> C["validate_fault, get_settings, resolve_fixes"]
    C --> D["route: classify"]
    D --> E["slots: extract_slots + merge_slots"]
    E --> F["retrieve: retrieve + format_chunks"]
    F --> G["generate: _bus_times / _proof_answer"]
    G --> H["emit_turn -> TargetOutput"]
```

## Public Package Surface

`src/flywheel/__init__.py` exports a small public API:

```python
from flywheel import run_target, TargetOutput, TraceStep
```

`__all__` contains only:

- `run_target` — imported from `.app`
- `TargetOutput` — imported from `.run_context`
- `TraceStep` — imported from `.run_context`

`SessionState` and `RunRecord` live in `flywheel.run_context` and are imported directly when needed.

## Entry Points

### `python -m flywheel`

`src/flywheel/__main__.py` delegates to `cli.main`:

```python
from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
```

`main()` returns `0`, so the process exits normally after printing the selected output.

### `cli.main(argv: list[str] | None = None) -> int`

`src/flywheel/cli.py` provides the command-line wrapper. It parses:

| Argument | Behavior |
| --- | --- |
| `query` | Optional positional query text |
| `--turns` | Multiple turns separated by `||` for multi-turn demos |
| `--variant` | `fixed` or `baseline`; passed to `run_target` |
| `--fault` | Optional demo fault name; passed to `run_target` |
| `--json` | Prints the full trace as JSON |

Turn parsing:

```python
turns = [t.strip() for t in args.turns.split("||")] if args.turns else [args.query or ""]
```

The CLI creates one `SessionState()` and calls `run_target` once per turn with the same session:

```python
session = SessionState()
outputs = [run_target(turn, fault=args.fault, session=session, variant=args.variant) for turn in turns]
output = outputs[-1]
```

Only the last turn’s `TargetOutput` is printed, even when `--turns` runs multiple turns. Earlier turns still affect `session.slots`, `session.turn`, `session.history`, and clarification counters.

Default output JSON contains:

```json
{
  "answer": "...",
  "tools_called": ["route"],
  "run_id": "..."
}
```

With `--json`, output JSON contains:

- `answer`
- `intent`
- `slots`
- `tools_called`
- `run_id`
- `trace_id`
- `trace`, with each step’s `name`, `input`, `output`, and `metadata`

The full trace JSON does not include `TraceStep.latency_ms`.

Examples:

```bash
python -m flywheel "明天研发园到总部的班车几点"
python -m flywheel --turns "开个证明||签证||在职证明" --variant fixed --json
python -m flywheel "开个证明" --fault wrong_answer
```

## `run_target` Runtime

`run_target` is the main programmatic entry point:

```python
def run_target(
    query: str,
    *,
    expected_tools: tuple[str, ...] | list[str] | None = None,
    expected_output: str | None = None,
    fault: str | None = None,
    mode: str | None = None,
    span_metrics: object | None = None,
    session: SessionState | None = None,
    variant: str | None = None,
) -> TargetOutput:
```

`expected_tools`, `expected_output`, and `span_metrics` are accepted in the signature but are not read by the current deterministic implementation.

### Validation and Configuration

The runtime starts with:

1. `validate_fault(fault)` from `.faults`
2. `settings = get_settings()` from `.config`
3. `active_mode = mode or settings.mode`
4. A deterministic-mode check:

```python
if active_mode != "deterministic":
    raise ValueError(
        f"Unsupported mode {active_mode!r}; this POC implements deterministic mode only."
    )
```

If `fault == "wrong_answer"`, `run_target` short-circuits after validation and mode checking:

```python
return TargetOutput(answer="Incorrect response.")
```

This short-circuit returns before `resolve_fixes`, pipeline tracing, state updates, and `emit_turn`.

For all other turns, `run_target` calls:

```python
fixes = resolve_fixes(settings, variant=variant, fault=fault)
```

`fixes` controls stage-specific behavior through fields used as `fixes.router`, `fixes.slots`, `fixes.retrieval`, and `fixes.prompt`.

### Session and Run Identity

If no session is supplied, `run_target` creates a new `SessionState()`. If a session is supplied, it is mutated in place.

Per-turn setup:

```python
state.turn += 1
run_id = uuid.uuid4().hex[:12]
steps: list[TraceStep] = []
```

The local `timed(...)` helper appends a `TraceStep` to `steps`:

```python
def timed(name, payload_in, payload_out, meta=None) -> TraceStep:
    step = TraceStep(name=name, input=payload_in, output=payload_out, metadata=meta or {})
    steps.append(step)
    return step
```

`TraceStep.latency_ms` defaults to `0.0`. Only the `route` step receives a measured latency later.

## Four-Stage Pipeline

### 1. `route`

`run_target` calls `classify(query, fix_router=fixes.router)` from `.router` and reads `route["intent"]`.

Recorded step:

| Field | Value |
| --- | --- |
| `name` | `"route"` |
| `input` | `{"query": query, "turn": state.turn}` |
| `output` | `route` |
| `metadata` | `{"fix_router": fixes.router}` |

The elapsed time around the route stage is measured with `time.perf_counter()` and written back to `steps[0]` after generation:

```python
steps[0] = TraceStep(
    name=steps[0].name,
    input=steps[0].input,
    output=steps[0].output,
    latency_ms=round(route_ms, 3),
    metadata=steps[0].metadata,
)
```

All other steps keep `latency_ms=0.0`.

### 2. `slots`

`run_target` calls:

```python
extracted = extract_slots(intent, query, fix_slots=fixes.slots)
slots = merge_slots(state.slots, extracted, fix_slots=fixes.slots)
```

Both functions come from `.slots`. `merge_slots` combines previously stored slots with newly extracted slots, enabling multi-turn slot carry-over.

Recorded step:

| Field | Value |
| --- | --- |
| `name` | `"slots"` |
| `input` | `{"query": query, "intent": intent, "previous_slots": dict(state.slots)}` |
| `output` | `{"extracted": extracted, "slots": dict(slots)}` |
| `metadata` | `{"fix_slots": fixes.slots}` |

### 3. `retrieve`

Retrieval depends on `intent`.

#### `intent == "bus"`

Default direction is `"研发园→总部"` when `slots["direction"]` is absent. The retrieval query is:

```python
f"{direction} 班车 通勤车 发车时间 {date}".strip()
```

`prefer_text` uses the spaced arrow form:

```python
direction.replace("→", " → ")
```

When `fixes.retrieval` is enabled:

```python
retrieve(
    retrieval_query,
    top_k=settings.top_k,
    use_alias=True,
    include_archive=False,
    prefer_archive=False,
    prefer_text=direction.replace("→", " → "),
    source_filter="bus_timetable.md",
)
```

When `fixes.retrieval` is disabled, the baseline bug intentionally uses the stale archived timetable first:

```python
retrieve(
    retrieval_query,
    top_k=1,
    use_alias=False,
    include_archive=True,
    prefer_archive=True,
    prefer_text=direction.replace("→", " → "),
    source_filter="bus_timetable.md",
)
```

#### `intent == "proof"`

Proof retrieval is not gated by `fixes.retrieval`. It uses:

```python
retrieval_query = f"{proof_type} {purpose} 证明 用途 审批 份数 办理 时限 签证 在职 收入"
used_top_k = max(settings.top_k, 5)
retrieve(
    retrieval_query,
    top_k=used_top_k,
    use_alias=True,
    include_archive=False,
    source_filter="hr_handbook.md",
)
```

#### Other intents

For other intents, `retrieval_query` remains `""`, `chunks` remains `[]`, and `used_top_k` remains `0`.

After retrieval:

```python
retrieval_context = format_chunks(chunks) if chunks else None
```

Recorded step:

| Field | Value |
| --- | --- |
| `name` | `"retrieve"` |
| `input` | `{"query": retrieval_query, "intent": intent, "top_k": used_top_k}` |
| `output` | `{"sources": [f"{c['source']}#{c['section']}" for c in chunks], "snippet_count": len(chunks)}` |
| `metadata` | `{"fix_retrieval": fixes.retrieval, "snippets": [c["text"][:160] for c in chunks]}` |

### 4. `generate`

Generation starts with:

```python
branch = "unknown"
answer = UNKNOWN_ANSWER
clarification = False
```

#### Bus branch

For `intent == "bus"`, `_bus_times(chunks, direction)` searches retrieved chunks for a `发车时间[：:]` pattern, prioritizing chunks whose `section` contains the spaced arrow direction.

If times are found:

```python
day = date or "工作日"
answer = f"{direction}班车{day}发车时间：{times}。"
branch = "bus_answer"
```

Otherwise:

```python
answer = FALLBACK_ANSWER
branch = "fallback"
```

#### Proof branch

For `intent == "proof"`, generation checks conditions in this order:

| Condition | Branch | Clarification |
| --- | --- | --- |
| `fixes.prompt and is_question and not proof_type` | `clarify_policy` | `True` |
| `purpose in OUT_OF_SCOPE_PURPOSES` | `out_of_scope` | `False` |
| `not proof_type` and `fixes.prompt` | `clarify_type` | `True` |
| `not proof_type` and not `fixes.prompt` | `auto_submit` | `False` |
| `not purpose` | `ask_purpose` | `True` |
| Otherwise | `proof_answer` | `False` |

`OUT_OF_SCOPE_PURPOSES = ("落户", "担保")`.

The baseline prompt bug is the `auto_submit` branch: an ambiguous request such as “开个证明” is auto-submitted with `AUTO_SUBMIT_ANSWER` when `fixes.prompt` is false.

When all required proof slots are present, `_proof_answer(proof_type, purpose, copies)` builds the final answer. `copies` defaults to `1` when absent or falsy. `"收入证明"` uses the finance-review wording; other proof types use the department-supervisor approval wording.

#### Clarification tracking

When `clarification` is true:

```python
if state.last_question == answer:
    state.repeat_questions += 1
state.last_question = answer
state.clarification_count += 1
```

When false:

```python
state.last_question = None
```

Recorded step:

| Field | Value |
| --- | --- |
| `name` | `"generate"` |
| `input` | `{"intent": intent, "slots": dict(slots), "chunk_count": len(chunks)}` |
| `output` | `{"answer": answer, "branch": branch}` |
| `metadata` | `{"fix_prompt": fixes.prompt, "clarification": clarification}` |

## State Write-Back and Output Construction

After generation, `run_target` updates the mutable session:

```python
state.intent = intent
state.slots = slots
state.history.append(query)
```

It then computes `tools_called`:

```python
tools_called = ("route", "retrieve_knowledge") if chunks else ("route",)
```

`tools_called` is a logical tool label list, not the same as `plan`. `plan` is always the tuple of recorded stage names for a non-short-circuited turn:

```python
("route", "slots", "retrieve", "generate")
```

The initial `TargetOutput` is:

```python
output = TargetOutput(
    answer=answer,
    tools_called=tools_called,
    retrieval_context=retrieval_context,
    context=retrieval_context,
    plan=tuple(step.name for step in steps),
    run_id=run_id,
    trace=tuple(steps),
    intent=intent,
    slots=dict(slots),
)
```

`retrieval_context` and `context` are both set to the same value.

Finally, `run_target` calls `emit_turn` from `.observability`:

```python
trace_id = emit_turn(
    steps=output.trace,
    query=query,
    output=output,
    session_id=state.session_id,
    metadata={"run_id": run_id, "turn": state.turn, "variant": variant or settings.variant},
)
```

If `emit_turn` returns a truthy `trace_id`, `run_target` constructs a new `TargetOutput` with `trace_id=trace_id`. This rebuild is necessary because `TargetOutput` is a frozen dataclass.

## Shared Records in `run_context.py`

`src/flywheel/run_context.py` defines the records shared by the app, adapter, judge, and runner.

### `TraceStep`

Frozen dataclass representing one observable pipeline step:

```python
@dataclass(frozen=True)
class TraceStep:
    name: str
    input: dict[str, Any] = field(default_factory=dict)
    output: dict[str, Any] = field(default_factory=dict)
    latency_ms: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
```

### `TargetOutput`

Frozen dataclass representing the result of one `run_target` turn:

```python
@dataclass(frozen=True)
class TargetOutput:
    answer: str
    tools_called: tuple[str, ...] = ()
    retrieval_context: tuple[str, ...] | None = None
    context: tuple[str, ...] | None = None
    plan: tuple[str, ...] | None = None
    run_id: str | None = None
    trace_id: str | None = None
    trace: tuple[TraceStep, ...] = ()
    intent: str | None = None
    slots: dict[str, Any] = field(default_factory=dict)
```

### `SessionState`

Mutable dataclass for multi-turn conversation state:

```python
@dataclass
class SessionState:
    session_id: str = "default"
    turn: int = 0
    intent: str | None = None
    slots: dict[str, Any] = field(default_factory=dict)
    history: list[str] = field(default_factory=list)
    last_question: str | None = None
    repeat_questions: int = 0
    clarification_count: int = 0
```

`session_id` is passed to `emit_turn`. `slots` are merged each turn and written back after generation. `last_question`, `repeat_questions`, and `clarification_count` track clarification behavior across turns.

### `RunRecord`

Mutable dataclass for scenario-level evaluation records:

```python
@dataclass
class RunRecord:
    scenario_id: str
    input: str
    output: TargetOutput
    passed: bool | None = None
    score: float | None = None
    reason: str = ""
    metadata: dict[str, str] = field(default_factory=dict)
```

`RunRecord` is not constructed by `cli.main` or `run_target`; it is the shared record type for evaluation layers.

## Answer Constants and Helpers

`src/flywheel/app.py` defines fixed answer strings used by the deterministic generator:

| Constant | Used by |
| --- | --- |
| `UNKNOWN_ANSWER` | Default `unknown` branch |
| `ASK_PURPOSE_ANSWER` | `ask_purpose` branch |
| `ASK_TYPE_ANSWER` | `clarify_type` branch |
| `POLICY_QUESTION_ANSWER` | `clarify_policy` branch |
| `AUTO_SUBMIT_ANSWER` | Baseline `auto_submit` branch |
| `FALLBACK_ANSWER` | Bus branch when `_bus_times` returns `None` |
| `OUT_OF_SCOPE_PURPOSES` | Proof branch check for `"落户"` and `"担保"` |

Helper functions:

- `_proof_answer(proof_type: str, purpose: str, copies: int | None) -> str` formats proof answers and chooses approval wording based on `proof_type`.
- `_bus_times(chunks: list[dict[str, Any]], direction: str) -> str | None` prioritizes chunks matching the spaced arrow direction and extracts the first `发车时间[：:]` value.

## Connections to the Rest of the Codebase

| Module | Runtime usage |
| --- | --- |
| `.config` | `get_settings()` supplies `mode`, `top_k`, and `variant`; `resolve_fixes(settings, variant=variant, fault=fault)` supplies stage fixes |
| `.faults` | `validate_fault(fault)` validates demo fault names before execution |
| `.router` | `classify(query, fix_router=fixes.router)` produces `route["intent"]` |
| `.slots` | `extract_slots(...)` and `merge_slots(...)` produce the turn’s `slots` |
| `.tools` | `retrieve(...)` fetches chunks; `format_chunks(chunks)` builds `retrieval_context` |
| `.observability` | `emit_turn(...)` emits the trace and may return `trace_id` |
| `.run_context` | Provides `TraceStep`, `TargetOutput`, `SessionState`, and `RunRecord` |

The CLI path is `__main__.py -> cli.main -> app.run_target`. Programmatic callers can import `run_target` directly from `flywheel` and pass a `SessionState` to preserve context across turns.

## Developer Notes

- Only `deterministic` mode is implemented; any other `mode` or `settings.mode` raises `ValueError`.
- `fault == "wrong_answer"` returns `TargetOutput(answer="Incorrect response.")` without a trace, `run_id`, `plan`, or observability emission.
- `fixes.retrieval` affects bus retrieval only; proof retrieval always uses the non-archived handbook path.
- `fixes.prompt` affects proof generation only, specifically policy-question clarification and missing proof-type clarification.
- `TraceStep.latency_ms` is measured only for `route`; `slots`, `retrieve`, and `generate` remain `0.0`.
- `tools_called` contains `"route"` and, when chunks are retrieved, `"retrieve_knowledge"`. It does not list `"slots"` or `"generate"`.
- `run_target` is the intended seam for replacing the rule-based stages with a real target while preserving the `TargetOutput` and `TraceStep` contract.
