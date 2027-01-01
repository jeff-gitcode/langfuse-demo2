# Core Application Runtime

The Core Application Runtime is the deterministic HR admin assistant target in `src/flywheel`. Its main entry point is `run_target` in `src/flywheel/app.py`, which executes a traceable four-stage pipeline:

`route -> slots -> retrieve -> generate`

The runtime is a Langfuse data flywheel POC: it is rule-based, deterministic, and designed so each turn produces a structured `TargetOutput` with trace steps that can be emitted to observability via `emit_turn`.

## Module boundary and exports

| File | Responsibility |
| --- | --- |
| `src/flywheel/__init__.py` | Public package exports: `run_target`, `TargetOutput`, `TraceStep` via `__all__`. |
| `src/flywheel/__main__.py` | Module entry point; calls `cli.main()` and exits with `SystemExit(main())`. |
| `src/flywheel/cli.py` | CLI wrapper around `run_target`, including multi-turn and JSON trace output. |
| `src/flywheel/app.py` | Runtime orchestration, answer generation helpers, trace construction, and observability handoff. |
| `src/flywheel/run_context.py` | Shared dataclasses for traces, target outputs, session state, and run records. |

## Runtime flow

```mermaid
flowchart TD
    CLI["__main__.py / cli.main"] --> RT["app.run_target"]
    RT --> CFG["validate_fault, get_settings, resolve_fixes"]
    RT --> ROUTE["router.classify"]
    ROUTE --> SLOTS["slots.extract_slots + merge_slots"]
    SLOTS --> RET["tools.retrieve + format_chunks"]
    RET --> GEN["generate branch: _bus_times / _proof_answer"]
    GEN --> STATE["SessionState update + TargetOutput"]
    STATE --> OBS["observability.emit_turn"]
    OBS --> FINAL["TargetOutput with optional trace_id"]
```

## Public entry point: `run_target`

```python
run_target(
    query: str,
    *,
    expected_tools: tuple[str, ...] | list[str] | None = None,
    expected_output: str | None = None,
    fault: str | None = None,
    mode: str | None = None,
    span_metrics: object | None = None,
    session: SessionState | None = None,
    variant: str | None = None,
) -> TargetOutput
```

`run_target` runs one assistant turn. It validates configuration and faults, resolves active fixes, executes the four pipeline stages, updates `SessionState`, builds a `TargetOutput`, and emits the trace through `emit_turn`.

### Parameters

| Parameter | Behavior |
| --- | --- |
| `query` | User utterance for the current turn. |
| `expected_tools` | Accepted by the signature but not read in the current implementation. |
| `expected_output` | Accepted by the signature but not read in the current implementation. |
| `fault` | Validated by `validate_fault(fault)` and passed to `resolve_fixes`. `fault="wrong_answer"` short-circuits with `TargetOutput(answer="Incorrect response.")`. |
| `mode` | Overrides `settings.mode` when truthy. Only `"deterministic"` is supported. |
| `span_metrics` | Accepted by the signature but not read in the current implementation. |
| `session` | Optional mutable `SessionState`. If omitted, a new `SessionState()` is created. |
| `variant` | Passed to `resolve_fixes` and to `emit_turn` metadata as `variant or settings.variant`. |

### Validation and short-circuits

1. `validate_fault(fault)` runs first.
2. `settings = get_settings()` loads runtime settings. Configuration flag resolution goes through `get_settings()` and its internal `_flag` path in `src/flywheel/config.py`.
3. `active_mode = mode or settings.mode`. If `active_mode != "deterministic"`, `run_target` raises:

   ```python
   ValueError(f"Unsupported mode {active_mode!r}; this POC implements deterministic mode only.")
   ```

4. If `fault == "wrong_answer"`, `run_target` returns `TargetOutput(answer="Incorrect response.")` before creating a trace or session state.
5. Otherwise, `fixes = resolve_fixes(settings, variant=variant, fault=fault)` determines which router, slot, retrieval, and prompt fixes are active.

## Pipeline stages

For a normal turn, `run_target` creates:

- `state = session if session is not None else SessionState()`
- `state.turn += 1`
- `run_id = uuid.uuid4().hex[:12]`
- `steps: list[TraceStep] = []`

A nested helper `timed(name, payload_in, payload_out, meta=None)` constructs a `TraceStep`, appends it to `steps`, and returns it. All normal turns emit four steps: `route`, `slots`, `retrieve`, and `generate`.

### Stage 1: `route`

```python
route = classify(query, fix_router=fixes.router)
intent = str(route["intent"])
```

The route step records:

- `input`: `{"query": query, "turn": state.turn}`
- `output`: `route`
- `metadata`: `{"fix_router": fixes.router}`

`classify` is owned by `src/flywheel/router.py`. `run_target` only consumes `route["intent"]`.

The elapsed time around `classify` is measured with `time.perf_counter()`. After all stages complete, `steps[0]` is replaced with a new `TraceStep` whose `latency_ms` is `round(route_ms, 3)`. Other steps keep the default `latency_ms=0.0`.

### Stage 2: `slots`

```python
extracted = extract_slots(intent, query, fix_slots=fixes.slots)
slots = merge_slots(state.slots, extracted, fix_slots=fixes.slots)
```

The slots step records:

- `input`: `{"query": query, "intent": intent, "previous_slots": dict(state.slots)}`
- `output`: `{"extracted": extracted, "slots": dict(slots)}`
- `metadata`: `{"fix_slots": fixes.slots}`

`extract_slots` and `merge_slots` are implemented in `src/flywheel/slots.py`. The merged `slots` dict is used by retrieval and generation, then written back to `state.slots`.

### Stage 3: `retrieve`

Retrieval is intent-dependent. The `retrieve` step is always emitted, even when no retrieval call is made.

The step records:

- `input`: `{"query": retrieval_query, "intent": intent, "top_k": used_top_k}`
- `output`:
  - `sources`: `[f"{c['source']}#{c['section']}" for c in chunks]`
  - `snippet_count`: `len(chunks)`
- `metadata`:
  - `fix_retrieval`: `fixes.retrieval`
  - `snippets`: `[c["text"][:160] for c in chunks]`

`chunks` is a list of dicts expected to contain `source`, `section`, and `text`.

#### Bus intent

```python
direction = str(slots.get("direction") or "R&D Park→Headquarters")
date = str(slots.get("date") or "")
retrieval_query = f"{direction} shuttle commuter departure times {date}".strip()
```

| Condition | `retrieve` arguments |
| --- | --- |
| `fixes.retrieval` is truthy | `top_k=settings.top_k`, `use_alias=True`, `include_archive=False`, `prefer_archive=False`, `prefer_text=direction.replace("→", " → ")`, `source_filter="bus_timetable.md"` |
| Baseline | `top_k=1`, `use_alias=False`, `include_archive=True`, `prefer_archive=True`, `prefer_text=direction.replace("→", " → ")`, `source_filter="bus_timetable.md"` |

The baseline path intentionally reproduces a stale-index bug where the archived v1 timetable is ranked first.

#### Proof intent

```python
proof_type = str(slots.get("proof_type") or "")
purpose = str(slots.get("purpose") or "")
retrieval_query = f"{proof_type} {purpose} certificate purpose approval copies processing time visa employment income"
used_top_k = max(settings.top_k, 5)
chunks = retrieve(
    retrieval_query,
    top_k=used_top_k,
    use_alias=True,
    include_archive=False,
    source_filter="hr_handbook.md",
)
```

#### Other intents

For any other intent, `retrieval_query` remains `""`, `chunks` remains `[]`, and `used_top_k` remains `0`. No `retrieve` call is made.

After retrieval:

```python
retrieval_context = format_chunks(chunks) if chunks else None
```

The same `retrieval_context` value is assigned to both `TargetOutput.retrieval_context` and `TargetOutput.context`.

### Stage 4: `generate`

The generate step records:

- `input`: `{"intent": intent, "slots": dict(slots), "chunk_count": len(chunks)}`
- `output`: `{"answer": answer, "branch": branch}`
- `metadata`: `{"fix_prompt": fixes.prompt, "clarification": clarification}`

The default branch is `unknown` with `UNKNOWN_ANSWER`:

```python
UNKNOWN_ANSWER = "I can help with employment/income certificates or shuttle schedules. Please tell me what you need."
```

#### Bus generation

For `intent == "bus"`:

- `direction = str(slots.get("direction") or "R&D Park→Headquarters")`
- `date = str(slots.get("date") or "")`
- `times = _bus_times(chunks, direction)`

`_bus_times(chunks, direction)` normalizes the direction with `direction.replace("→", " → ")`, sorts chunks so sections containing that normalized direction come first, and searches each `chunk["text"]` with:

```python
re.search(r"departure times:\s*([^\n.]+)", chunk["text"])
```

If a match is found, `_bus_times` returns `match.group(1).strip()`. Otherwise it returns `None`.

| Condition | Branch | Answer |
| --- | --- | --- |
| `times` found | `bus_answer` | `f"{direction} shuttle {day} departure times: {times}."`, where `day = date or "weekday"` |
| No `times` | `fallback` | `FALLBACK_ANSWER` |

#### Proof generation

For `intent == "proof"`, generation uses `proof_type`, `purpose`, `copies`, and `is_question` from `slots`.

| Condition | Branch | Clarification | Answer |
| --- | --- | --- | --- |
| `fixes.prompt and is_question and not proof_type` | `clarify_policy` | `True` | `POLICY_QUESTION_ANSWER` |
| `purpose in OUT_OF_SCOPE_PURPOSES` | `out_of_scope` | `False` | `f"Certificates for {purpose} are not available through self-service; please contact the HR service desk."` |
| `not proof_type` and `fixes.prompt` | `clarify_type` | `True` | `ASK_TYPE_ANSWER` |
| `not proof_type` and not `fixes.prompt` | `auto_submit` | `False` | `AUTO_SUBMIT_ANSWER` |
| `not purpose` | `ask_purpose` | `True` | `ASK_PURPOSE_ANSWER` |
| Otherwise | `proof_answer` | `False` | `_proof_answer(str(proof_type), str(purpose), copies if isinstance(copies, int) else None)` |

`OUT_OF_SCOPE_PURPOSES = ("household registration", "guarantee")`.

`_proof_answer(proof_type, purpose, copies)` uses `count = copies or 1`:

- For `"income certificate"`:

  ```python
  f"An income certificate (purpose: {purpose}) can be issued, {count} copies; it requires finance review and is completed within 3 working days."
  ```

- For other proof types, including `"employment certificate"`:

  ```python
  f"An employment certificate (purpose: {purpose}) can be issued, {count} copies; it requires department manager approval and is completed within 1 working day."
  ```

Relevant constants in `src/flywheel/app.py`:

| Constant | Value |
| --- | --- |
| `ASK_PURPOSE_ANSWER` | `"What is the purpose? (for example: visa, loan, rental)"` |
| `ASK_TYPE_ANSWER` | `"Which certificate do you need (employment certificate or income certificate), and what is the purpose?"` |
| `POLICY_QUESTION_ANSWER` | `"Both employment and income certificates can be used for a visa application; tell me which certificate you need and its purpose, and I will start the application."` |
| `AUTO_SUBMIT_ANSWER` | `"Your employment certificate application has been submitted."` |
| `FALLBACK_ANSWER` | `"No shuttle times found for that route; please confirm with HR."` |

## State and output finalization

When `clarification` is `True`:

- If `state.last_question == answer`, `state.repeat_questions += 1`.
- `state.last_question = answer`.
- `state.clarification_count += 1`.

When `clarification` is `False`, `state.last_question = None`.

After generation, `run_target` writes back to the session:

```python
state.intent = intent
state.slots = slots
state.history.append(query)
```

It then computes:

```python
tools_called = ("route", "retrieve_knowledge") if chunks else ("route",)
```

and constructs `TargetOutput` with:

- `answer`
- `tools_called`
- `retrieval_context`
- `context=retrieval_context`
- `plan=tuple(step.name for step in steps)`
- `run_id`
- `trace=tuple(steps)`
- `intent`
- `slots=dict(slots)`

For normal turns, `plan` is `("route", "slots", "retrieve", "generate")`.

Finally, `run_target` calls:

```python
trace_id = emit_turn(
    steps=output.trace,
    query=query,
    output=output,
    session_id=state.session_id,
    metadata={"run_id": run_id, "turn": state.turn, "variant": variant or settings.variant},
)
```

If `emit_turn` returns a truthy `trace_id`, `run_target` rebuilds the frozen `TargetOutput` with `trace_id=trace_id` and returns it.

## Shared data contracts

Defined in `src/flywheel/run_context.py`.

### `TraceStep`

Frozen dataclass representing one observable pipeline step.

| Field | Type | Default |
| --- | --- | --- |
| `name` | `str` | required |
| `input` | `dict[str, Any]` | `{}` |
| `output` | `dict[str, Any]` | `{}` |
| `latency_ms` | `float` | `0.0` |
| `metadata` | `dict[str, Any]` | `{}` |

### `TargetOutput`

Frozen dataclass returned by `run_target`.

| Field | Type | Default |
| --- | --- | --- |
| `answer` | `str` | required |
| `tools_called` | `tuple[str, ...]` | `()` |
| `retrieval_context` | `tuple[str, ...] \| None` | `None` |
| `context` | `tuple[str, ...] \| None` | `None` |
| `plan` | `tuple[str, ...] \| None` | `None` |
| `run_id` | `str \| None` | `None` |
| `trace_id` | `str \| None` | `None` |
| `trace` | `tuple[TraceStep, ...]` | `()` |
| `intent` | `str \| None` | `None` |
| `slots` | `dict[str, Any]` | `{}` |

### `SessionState`

Mutable dataclass for multi-turn conversation state.

| Field | Type | Default |
| --- | --- | --- |
| `session_id` | `str` | `"default"` |
| `turn` | `int` | `0` |
| `intent` | `str \| None` | `None` |
| `slots` | `dict[str, Any]` | `{}` |
| `history` | `list[str]` | `[]` |
| `last_question` | `str \| None` | `None` |
| `repeat_questions` | `int` | `0` |
| `clarification_count` | `int` | `0` |

`state.session_id` is passed to `emit_turn`. `state.slots` is both read as `previous_slots` and overwritten with the merged slots from each turn.

### `RunRecord`

Mutable dataclass shared by app, adapter, judge, and runner records. It is not constructed by `run_target`.

| Field | Type | Default |
| --- | --- | --- |
| `scenario_id` | `str` | required |
| `input` | `str` | required |
| `output` | `TargetOutput` | required |
| `passed` | `bool \| None` | `None` |
| `score` | `float \| None` | `None` |
| `reason` | `str` | `""` |
| `metadata` | `dict[str, str]` | `{}` |

## CLI behavior

`src/flywheel/cli.py` exposes `main(argv: list[str] | None = None) -> int`. `src/flywheel/__main__.py` calls it via `raise SystemExit(main())`, so the package can be invoked as `python -m flywheel`.

Arguments:

| Argument | Behavior |
| --- | --- |
| `query` | Optional positional query text; defaults to `""`. |
| `--turns` | Multiple turns separated by `"||"` for multi-turn demos. |
| `--variant` | Choices: `"fixed"`, `"baseline"`; default `None`. |
| `--fault` | Optional demo fault name passed to `run_target`. |
| `--json` | Prints the full trace as JSON. |

The CLI creates one `SessionState()` and calls `run_target(turn, fault=args.fault, session=session, variant=args.variant)` for each turn. It prints only `outputs[-1]`.

With `--json`, it prints:

```json
{
  "answer": "...",
  "intent": "...",
  "slots": {},
  "tools_called": [],
  "run_id": "...",
  "trace_id": null,
  "trace": [
    {"name": "...", "input": {}, "output": {}, "metadata": {}}
  ]
}
```

The CLI trace entries include `name`, `input`, `output`, and `metadata`; they do not include `latency_ms`.

Without `--json`, it prints only `answer`, `tools_called`, and `run_id`.

`main` returns `0`.

## Baseline vs fixed behavior

`resolve_fixes(settings, variant=variant, fault=fault)` controls which fixes are active. `run_target` consumes `fixes.router`, `fixes.slots`, `fixes.retrieval`, and `fixes.prompt`.

| Area | Baseline behavior in `app.py` | Fixed behavior in `app.py` |
| --- | --- | --- |
| Bus retrieval | `top_k=1`, `include_archive=True`, `prefer_archive=True`, `use_alias=False`; stale archived timetable ranks first. | `top_k=settings.top_k`, `include_archive=False`, `prefer_archive=False`, `use_alias=True`. |
| Proof prompt | Ambiguous `"I need a certificate"` with no `proof_type` returns `AUTO_SUBMIT_ANSWER` with branch `auto_submit`. | Missing `proof_type` returns `ASK_TYPE_ANSWER` with branch `clarify_type`; policy questions without `proof_type` return `POLICY_QUESTION_ANSWER` with branch `clarify_policy`. |
| Router and slots | `classify(..., fix_router=fixes.router)`, `extract_slots(..., fix_slots=fixes.slots)`, and `merge_slots(..., fix_slots=fixes.slots)` delegate behavior to `router.py` and `slots.py`. | Same call pattern with active fix flags supplied by `resolve_fixes`. |

## Integration with the rest of the codebase

- `src/flywheel/config.py`: `get_settings()` supplies `mode`, `top_k`, and `variant`; `resolve_fixes()` supplies `fixes.router`, `fixes.slots`, `fixes.retrieval`, and `fixes.prompt`.
- `src/flywheel/faults.py`: `validate_fault()` validates the `fault` argument before runtime execution.
- `src/flywheel/router.py`: `classify()` produces the route dict containing `intent`.
- `src/flywheel/slots.py`: `extract_slots()` and `merge_slots()` produce per-turn and merged slot dictionaries.
- `src/flywheel/tools.py`: `retrieve()` returns knowledge chunks; `format_chunks()` builds `retrieval_context` / `context`.
- `src/flywheel/observability.py`: `emit_turn()` receives `output.trace`, the query, the `TargetOutput`, `state.session_id`, and metadata containing `run_id`, `turn`, and `variant`.
- `src/flywheel/cli.py` and `src/flywheel/__main__.py`: provide the command-line entry point into `run_target`.
- `src/flywheel/run_context.py`: defines the shared records used by the runtime and other evaluation/observability layers.

## Contributor notes

- Preserve the `TargetOutput` and `TraceStep` contracts when changing stage logic; `emit_turn` consumes `output.trace`, and the CLI serializes step `name`, `input`, `output`, and `metadata`.
- `TargetOutput` and `TraceStep` are frozen dataclasses. `run_target` rebuilds `TargetOutput` when adding `trace_id` after `emit_turn`.
- To add a new intent, update `classify`, slot extraction/merging, the retrieval branch in `run_target`, and the generation branch while keeping the four `timed` steps consistent.
- To add a new fault, register it with `validate_fault` and handle its behavior through `resolve_fixes` or an explicit short-circuit in `run_target`.
- To support a new mode, relax the `active_mode != "deterministic"` guard and implement mode-specific behavior without breaking trace emission.
