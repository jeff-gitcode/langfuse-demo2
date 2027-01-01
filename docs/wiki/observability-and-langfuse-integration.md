# Observability and Langfuse Integration

## Purpose

The observability and Langfuse integration provides two related capabilities:

1. **Runtime trace emission** from the target application into Langfuse through `src/flywheel/observability.py`.
2. **Operational scripts** for syncing the versioned judge prompt and scenario dataset to Langfuse, running a Langfuse experiment, and verifying live trace/score ingestion:
   - `scripts/sync_langfuse.py`
   - `scripts/verify_langfuse.py`

Runtime telemetry is intentionally non-blocking and non-fatal: `src/flywheel/observability.py` is designed so telemetry failures never change the answer contract. The CLI scripts are stricter because they are used to validate that Langfuse is configured and receiving data.

## Architecture at a Glance

```mermaid
flowchart LR
  RT["flywheel.app.run_target"] --> OT["observability.emit_turn"]
  OT --> GC["observability._get_client"]
  GC --> GS["config.get_settings / _flag"]
  GC --> LF["Langfuse SDK"]
  VER["scripts/verify_langfuse.py"] --> CS["observability.create_scores"]
  CS --> GC
  VER --> API["GET /api/public/traces/{trace_id}"]
  SYNC["scripts/sync_langfuse.py"] --> OPS["push_prompt / push_dataset / run_experiment"]
  OPS -->|"via _client()"| LF
```

## Configuration and Client Lifecycle

Runtime tracing is controlled by settings from `flywheel.config.get_settings`:

- `settings.trace_enabled`
- `settings.langfuse_public_key`
- `settings.langfuse_secret_key`
- `settings.langfuse_base_url`

`get_settings` resolves feature flags through `_flag` in `flywheel.config`. Both CLI scripts call `clear_settings_cache()` before reading settings so environment changes are picked up.

Both scripts also set:

```python
os.environ["LANGFUSE_TRACING_ENABLED"] = "1"
```

before importing project modules, and insert `ROOT` and `ROOT / "src"` into `sys.path` so `flywheel` and `evals` can be imported directly.

### Runtime client: `observability._get_client`

`src/flywheel/observability.py` uses a lazily constructed, cached Langfuse client:

```python
@lru_cache(maxsize=1)
def _get_client() -> Any | None:
```

Behavior:

- Returns `None` unless `settings.trace_enabled`, `settings.langfuse_public_key`, and `settings.langfuse_secret_key` are all truthy.
- Lazily imports `from langfuse import Langfuse`.
- Constructs `Langfuse(public_key=..., secret_key=..., base_url=..., tracing_enabled=True)`.
- Catches all initialization exceptions and returns `None`, because telemetry is optional.

Related helpers:

- `reset_client()` clears the `_get_client` cache. `scripts/verify_langfuse.py` calls this after `clear_settings_cache()`.
- `tracing_configured()` returns `_get_client() is not None`.
- `flush()` calls `client.flush()` if a client exists and swallows exceptions.

### Script client: `sync_langfuse._client`

`scripts/sync_langfuse.py` has its own `_client()` function. Unlike `observability._get_client()`, it fails fast:

```python
if not settings.langfuse_public_key or not settings.langfuse_secret_key:
    raise RuntimeError("LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY are required")
```

It returns a `Langfuse` client configured with `tracing_enabled=True`.

## Runtime Trace Emission

`flywheel.app.run_target` calls `observability.emit_turn`.

Signature:

```python
def emit_turn(
    *,
    steps: tuple[TraceStep, ...],
    query: str,
    output: TargetOutput,
    session_id: str,
    metadata: dict[str, Any] | None = None,
) -> str | None:
```

`emit_turn` emits one Langfuse trace per target turn:

1. Gets the cached client via `_get_client()`. If `None`, returns `None`.
2. Uses `langfuse.propagate_attributes` with:
   - `session_id=session_id`
   - `trace_name="hr-agent-turn"`
   - `metadata=metadata or {}`
3. Starts a root span with `client.start_as_current_observation`:
   - `name="hr-agent-turn"`
   - `as_type="span"`
   - `input={"question": query}`
   - `metadata=metadata or {}`
4. For each `TraceStep` in `steps`, emits a child span:
   - `name=step.name`
   - `as_type="span"`
   - `input=step.input`
   - `output=step.output`
   - `metadata=step.metadata or None`
5. Updates the root span output with:
   - `answer`
   - `intent`
   - `slots` as `dict(output.slots)`
6. Returns `str(client.get_current_trace_id())` if available, otherwise `None`.

All Langfuse exceptions inside `emit_turn` are caught and return `None`. This is the core guarantee that telemetry cannot alter the target answer contract.

`scripts/verify_langfuse.py` expects child observations named `route`, `slots`, `retrieve`, and `generate` when checking a live trace.

## Scores and Trace Reads

### `create_scores`

```python
def create_scores(trace_id: str, scores: dict[str, tuple[float, str]]) -> bool:
```

`create_scores` writes numeric scores to Langfuse:

- Calls `_get_client()`; returns `False` if no client is configured.
- For each `name, (value, comment)` in `scores`, calls:

```python
client.create_score(
    trace_id=trace_id,
    name=name,
    value=value,
    data_type="NUMERIC",
    comment=comment,
)
```

- Calls `client.flush()`.
- Returns `True` on success, `False` on any exception.

`scripts/verify_langfuse.py` uses this with scores named `faithfulness`, `intent_accuracy`, and `pass`.

### `fetch_trace`

```python
def fetch_trace(trace_id: str) -> dict[str, Any] | None:
```

`fetch_trace` reads a trace through the Langfuse SDK:

- Calls `_get_client()`; returns `None` if no client is configured.
- Calls `client.api.trace.get(trace_id)`.
- Returns `trace.model_dump()` if available, otherwise `dict(trace)`.
- Returns `None` on any exception.

`scripts/verify_langfuse.py` does not use `observability.fetch_trace`; it uses its own `_fetch_trace()` helper to poll the public REST API because Langfuse ingestion is asynchronous.

## Langfuse Sync and Experiment Workflow

`scripts/sync_langfuse.py` pushes the versioned judge prompt and scenario dataset to Langfuse, then optionally runs an experiment.

Constants:

```python
DATASET_NAME = "hr-admin-flywheel"
PROMPT_NAME = "hr-admin-judge"
```

### `push_prompt`

```python
def push_prompt(client: Langfuse) -> dict:
```

Creates the judge prompt with `client.create_prompt`:

- `name=PROMPT_NAME`
- `prompt=JUDGE_PROMPT`
- `labels=["production"]`
- `type="text"`
- `config`:
  - `prompt_version`: `JUDGE_PROMPT_VERSION`
  - `dimensions`: `["faithfulness", "intent_accuracy"]`
  - `scale`: `"1-5"`
  - `judge_mode`: `"llm"`
- `commit_message="v3: routed intent + explicit anchors + reference-aware scaling"`

Returns:

```python
{"name": prompt.name, "version": prompt.version, "labels": ["production"]}
```

### `push_dataset`

```python
def push_dataset(client: Langfuse, scenarios) -> int:
```

Creates the dataset and one dataset item per scenario from `evals.scenarios.all_scenarios()`.

Dataset creation:

- `name=DATASET_NAME`
- `description="Synthetic HR admin assistant scenarios from the data flywheel article"`
- `metadata={"source": "wechat article", "scenario_count": len(scenarios)}`

Each `client.create_dataset_item` call uses:

- `dataset_name=DATASET_NAME`
- `id=scenario.id`
- `input={"turns": list(scenario.turns), "expected_intent": scenario.expected_intent}`
- `expected_output=scenario.expected_output`
- `metadata`:
  - `scenario_id`
  - `expected_behavior`
  - `required_facts`
  - `forbidden_facts`
  - `requirement_ids`

Finally calls `client.get_dataset(DATASET_NAME)` and returns `len(dataset.items)`.

### `run_experiment`

```python
def run_experiment(client: Langfuse) -> dict:
```

Runs the fixed target variant against the Langfuse dataset and evaluates it with the offline rubric judge.

The nested `task(*, item, **kwargs)`:

- Accepts either dict-like or object-like Langfuse dataset items by checking `item.get(...)` versus `item.input` / `item.metadata`.
- Resolves the scenario with `by_id(meta["scenario_id"])` from `evals.scenarios`.
- Creates `SessionState(session_id=f"dataset-{scenario.id}")`.
- Iterates over `scenario.turns`, calling:

```python
run_target(turn, variant="fixed", session=session)
```

- Returns a dict containing:
  - `scenario_id`
  - `answer`
  - `intent`
  - `slots`
  - `retrieval_context`

The nested `evaluator(*, input, output, expected_output=None, metadata=None, **kwargs)`:

- Resolves the scenario with `by_id(output["scenario_id"])`.
- Reconstructs a `TargetOutput` with `answer`, `intent`, and `retrieval_context`.
- Calls `judge_rubric` with scenario fields:
  - `turns`
  - `expected_intent`
  - `expected_output`
  - `required_facts`
  - `forbidden_facts`
  - `expected_behavior`
- Returns three `langfuse.experiment.Evaluation` objects:
  - `faithfulness`: `result.faithfulness.score`, comment `result.faithfulness.reason`
  - `intent_accuracy`: `result.intent_accuracy.score`, comment `result.intent_accuracy.reason`
  - `pass`: `1` if `result.passed` else `0`, comment `"rubric pass flag"`

All evaluations use `data_type="NUMERIC"`.

The experiment is started with:

```python
client.run_experiment(
    name=DATASET_NAME,
    run_name=run_name,
    description="Fixed variant evaluated on the Langfuse dataset with the offline rubric judge",
    data=dataset.items,
    task=task,
    evaluators=[evaluator],
    metadata={"variant": "fixed", "judge": "rubric", "prompt_version": JUDGE_PROMPT_VERSION},
)
```

`run_name` has the form:

```python
f"fixed-rubric-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
```

`run_experiment` collects scalar result attributes when present (`experiment_id`, `run_id`, `success`, `total_items`). If `result.item_results` exists, it also reports `item_results` and `items_passed`, where `items_passed` counts item evaluations named `pass` with value `1.0`.

### `sync_langfuse.main`

CLI options:

- `--out`, default `results/live/langfuse_sync.json`
- `--skip-experiment`

Execution flow:

1. `clear_settings_cache()`
2. `client = _client()`
3. `scenarios = all_scenarios()`
4. `prompt_info = push_prompt(client)`
5. `item_count = push_dataset(client, scenarios)`
6. `experiment_info = {} if args.skip_experiment else run_experiment(client)`
7. `client.flush()`
8. Write and print JSON payload with `prompt`, `dataset`, `experiment`, and `scenario_count`.

Exit code is `0` when:

```python
item_count == len(scenarios) and (
    args.skip_experiment or experiment_info.get("items_passed") == len(scenarios)
)
```

Otherwise it returns `1`.

## Live Langfuse Verification Workflow

`scripts/verify_langfuse.py` emits real traces, writes judge scores, and confirms the trace is visible through the Langfuse public API.

CLI options:

- `--scenarios`, optional list of scenario IDs; defaults to all scenarios
- `--out`, default `results/live/langfuse_verify.json`

### `_fetch_trace`

```python
def _fetch_trace(
    base_url: str, public_key: str, secret_key: str, trace_id: str, *, attempts: int = 8
) -> tuple[int, dict | None]:
```

Because Langfuse ingestion is asynchronous, `_fetch_trace` retries the read:

- Builds a Basic auth token from `public_key:secret_key`.
- Requests:

```python
f"{base_url.rstrip('/')}/api/public/traces/{trace_id}"
```

- Uses `urllib.request.urlopen(request, timeout=20)`.
- On success returns `(response.status, json.loads(...))`.
- On exception records `{"error": str(exc), "attempt": attempt + 1}` and sleeps `2` seconds.
- Defaults to `attempts=8`.

### `verify_langfuse.main`

Execution flow:

1. `clear_settings_cache()`
2. `reset_client()`
3. `settings = get_settings()`
4. Fails with return code `1` if `settings.trace_enabled`, `settings.langfuse_public_key`, or `settings.langfuse_secret_key` is missing:

```text
FAIL: Langfuse tracing is not configured (LANGFUSE_* keys missing)
```

5. Resolves scenarios using `by_id(sid)` for `--scenarios`, or `all_scenarios()` by default.
6. For each scenario:
   - Calls `make_case_for(scenario, variant="fixed")` from `evals.adapter` and uses the returned `output`.
   - Calls `judge_rubric(output, ...)` with the scenario fields.
   - Reads `trace_id = output.trace_id`.
   - If `trace_id` exists, calls `create_scores` with:
     - `faithfulness`: `(judge.faithfulness.score, judge.faithfulness.reason)`
     - `intent_accuracy`: `(judge.intent_accuracy.score, judge.intent_accuracy.reason)`
     - `pass`: `(1.0 if judge.passed else 0.0, "judge pass flag")`
   - Calls `_fetch_trace(...)` if `trace_id` exists.
   - Extracts observation names from `payload.get("observations", [])` and computes:

```python
steps_seen = [
    name for name in ("route", "slots", "retrieve", "generate")
    if name in names
]
```

   - Marks the scenario `ok` only when:

```python
bool(trace_id) and status == 200 and scores_ok and len(steps_seen) == 4
```

7. Writes JSON containing `base_url`, per-scenario `rows`, and `summary` with `total` and `failed`.

Each row includes:

- `scenario`
- `trace_id`
- `trace_api_status`
- `steps_seen`
- `scores_ok`
- `judge`: `judge.as_dict()`
- `ok`

Exit code is `0` if `failures == 0`, otherwise `1`.

## Connection to the Rest of the Codebase

| Component | Relationship |
| --- | --- |
| `flywheel.app.run_target` | Calls `observability.emit_turn` for each target turn. |
| `flywheel.config.get_settings` / `clear_settings_cache` / `_flag` | Supplies tracing flags and Langfuse credentials; `_flag` is part of the settings resolution path. |
| `flywheel.run_context` | Provides `TraceStep`, `TargetOutput`, and `SessionState` used by trace emission and experiment tasks. |
| `flywheel.judge` | Provides `JUDGE_PROMPT`, `JUDGE_PROMPT_VERSION`, and `judge_rubric` for prompt sync and scoring. |
| `evals.scenarios` | Provides `all_scenarios()` and `by_id()` for dataset sync, experiment tasks/evaluators, and verification. |
| `evals.adapter.make_case_for` | Used by `verify_langfuse.py` to produce the `output` whose `trace_id` is verified. |
| `langfuse.experiment.Evaluation` | Used by `run_experiment` to return numeric judge evaluations to Langfuse. |

## Operational Notes

- Runtime tracing is optional. If Langfuse is disabled, misconfigured, or unavailable, `emit_turn` returns `None`, `create_scores` returns `False`, `fetch_trace` returns `None`, and `flush` returns without raising.
- The CLI scripts are validation-oriented and fail when Langfuse credentials or traces are missing.
- `sync_langfuse.py` uses its own `_client()` and calls `client.flush()` after syncing and running the experiment.
- `verify_langfuse.py` calls both `clear_settings_cache()` and `reset_client()` to avoid stale settings or cached Langfuse clients.
- Langfuse ingestion is asynchronous; `_fetch_trace` retries up to 8 times with a 2-second delay.
- Verification requires all four expected step observations: `route`, `slots`, `retrieve`, and `generate`.
- When changing judge scores or prompt metadata, update both `run_experiment` in `scripts/sync_langfuse.py` and the score dictionary in `scripts/verify_langfuse.py` so experiment evaluations and live verification stay aligned.
