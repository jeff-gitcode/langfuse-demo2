# Observability and Langfuse Integration

## Purpose

This module provides best-effort Langfuse telemetry for HR agent turns, plus operational scripts for syncing prompts/datasets, running experiments, verifying live traces and scores, and proxying local OpenCode requests.

The core runtime contract is defined in `src/flywheel/observability.py`:

> Telemetry failures must never change the answer contract.

All public functions in `observability.py` are defensive: if Langfuse is disabled, misconfigured, unavailable, or raises during emission, they return `None` or `False` instead of propagating exceptions into the answer path.

The operational scripts are stricter: `scripts/sync_langfuse.py`, `scripts/verify_langfuse.py`, and `scripts/opencode_proxy.py` are developer tools and return non-zero exit codes when their required configuration or verification checks fail.

## Architecture

```mermaid
flowchart LR
  Settings["get_settings / _flag"] --> Client["_get_client (cached)"]
  RunTarget["run_target"] --> Emit["emit_turn"]
  Emit --> Client
  Client --> LF["Langfuse traces + scores"]
  Verify["verify_langfuse.main"] --> Scores["create_scores"]
  Scores --> Client
  Verify --> API["REST trace read"]
  API --> LF
  Sync["sync_langfuse.main"] --> SyncOps["push_prompt / push_dataset / run_experiment"]
  SyncOps --> LF
```

`scripts/opencode_proxy.py` is not shown in the diagram because it has no direct calls into `observability.py`; it is a local upstream compatibility proxy.

## Runtime observability API

Source: `src/flywheel/observability.py`

### Client lifecycle

#### `_get_client() -> Any | None`

Cached with `@lru_cache(maxsize=1)`. It calls `get_settings()` from `src/flywheel/config.py`, which resolves feature flags through `_flag`.

A Langfuse client is created only when all of the following are truthy:

- `settings.trace_enabled`
- `settings.langfuse_public_key`
- `settings.langfuse_secret_key`

When configured, it lazily imports `Langfuse` from `langfuse` and constructs:

```python
Langfuse(
    public_key=settings.langfuse_public_key,
    secret_key=settings.langfuse_secret_key,
    base_url=settings.langfuse_base_url,
    tracing_enabled=True,
)
```

Any import or construction failure is swallowed and `_get_client()` returns `None`.

#### `reset_client() -> None`

Clears the `_get_client` cache via `_get_client.cache_clear()`. Use this after changing settings in a long-lived process.

#### `tracing_configured() -> bool`

Returns `_get_client() is not None`.

### Trace emission

#### `emit_turn(...) -> str | None`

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

`run_target` in `src/flywheel/app.py` calls `emit_turn` during a turn. If `_get_client()` returns `None`, `emit_turn` returns `None` immediately.

When tracing is configured, `emit_turn` imports `propagate_attributes` from `langfuse` and creates a root observation:

```python
with propagate_attributes(
    session_id=session_id,
    trace_name="hr-agent-turn",
    metadata=metadata or {},
), client.start_as_current_observation(
    name="hr-agent-turn",
    as_type="span",
    input={"question": query},
    metadata=metadata or {},
) as root:
```

For each `TraceStep` in `steps`, it emits a nested child span:

```python
with client.start_as_current_observation(
    name=step.name,
    as_type="span",
    input=step.input,
    output=step.output,
    metadata=step.metadata or None,
):
    pass
```

The root span is then updated with the final answer contract fields:

```python
root.update(
    output={
        "answer": output.answer,
        "intent": output.intent,
        "slots": dict(output.slots),
    }
)
```

Finally, it returns `str(client.get_current_trace_id())` if a trace ID is available, otherwise `None`.

Any exception during trace construction is caught and returns `None`, preserving the answer contract.

### Scores, flushing, and trace reads

#### `create_scores(trace_id: str, scores: dict[str, tuple[float, str]]) -> bool`

Writes numeric scores to Langfuse and flushes the client.

For each `name, (value, comment)` pair:

```python
client.create_score(
    trace_id=trace_id,
    name=name,
    value=value,
    data_type="NUMERIC",
    comment=comment,
)
```

Then calls `client.flush()` and returns `True`. If the client is unavailable or any SDK call fails, returns `False`.

Typical score names used by the verification and experiment scripts are:

- `faithfulness`
- `intent_accuracy`
- `pass`

#### `flush() -> None`

Calls `client.flush()` if a client exists. Exceptions are swallowed.

#### `fetch_trace(trace_id: str) -> dict[str, Any] | None`

Fetches a trace through the SDK:

```python
trace = client.api.trace.get(trace_id)
return trace.model_dump() if hasattr(trace, "model_dump") else dict(trace)
```

Returns `None` if the client is unavailable or the fetch fails.

`scripts/verify_langfuse.py` does not use this helper; it uses its own `_fetch_trace` REST helper so it can retry until async ingestion makes the trace visible and capture the HTTP status.

## Configuration

Runtime tracing depends on settings from `src/flywheel/config.py`:

- `settings.trace_enabled`
- `settings.langfuse_public_key`
- `settings.langfuse_secret_key`
- `settings.langfuse_base_url`

The operational scripts set `os.environ["LANGFUSE_TRACING_ENABLED"] = "1"` before importing `flywheel` modules and insert both the repository root and `src` onto `sys.path`.

`scripts/sync_langfuse.py` and `scripts/verify_langfuse.py` call `clear_settings_cache()` before reading settings. `scripts/verify_langfuse.py` also calls `reset_client()` to ensure the cached Langfuse client is rebuilt after the settings cache is cleared.

## Langfuse sync and experiment workflow

Source: `scripts/sync_langfuse.py`

This script pushes the versioned judge prompt and scenario dataset to Langfuse, then optionally runs an experiment.

Constants:

```python
DATASET_NAME = "hr-admin-flywheel"
PROMPT_NAME = "hr-admin-judge"
```

### `_client() -> Langfuse`

Reads settings via `get_settings()` and requires `langfuse_public_key` and `langfuse_secret_key`. Unlike `observability._get_client()`, this helper raises `RuntimeError("LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY are required")` when credentials are missing. It constructs a `Langfuse` client with `tracing_enabled=True`.

### `push_prompt(client: Langfuse) -> dict`

Creates the `hr-admin-judge` prompt using `JUDGE_PROMPT` and `JUDGE_PROMPT_VERSION` from `flywheel.judge`.

Prompt configuration:

```python
{
    "prompt_version": JUDGE_PROMPT_VERSION,
    "dimensions": ["faithfulness", "intent_accuracy"],
    "scale": "1-5",
    "judge_mode": "llm",
}
```

It labels the prompt `production` and uses the commit message:

```text
v3: routed intent + explicit anchors + reference-aware scaling
```

Returns:

```python
{"name": prompt.name, "version": prompt.version, "labels": ["production"]}
```

### `push_dataset(client: Langfuse, scenarios) -> int`

Creates dataset `hr-admin-flywheel` with metadata:

```python
{"source": "wechat article", "scenario_count": len(scenarios)}
```

For each scenario from `evals.scenarios.all_scenarios()`, it calls `client.create_dataset_item` with:

- `id=scenario.id`
- `input={"turns": list(scenario.turns), "expected_intent": scenario.expected_intent}`
- `expected_output=scenario.expected_output`
- metadata containing:
  - `scenario_id`
  - `expected_behavior`
  - `required_facts`
  - `forbidden_facts`
  - `requirement_ids`

It then calls `client.get_dataset(DATASET_NAME)` and returns `len(dataset.items)`.

### `run_experiment(client: Langfuse) -> dict`

Loads `client.get_dataset(DATASET_NAME)` and defines two callbacks.

#### `task(*, item, **kwargs)`

Resolves the scenario from `item.metadata["scenario_id"]` using `by_id` from `evals.scenarios`. It supports `item` as either a `dict` or an object with `.input` / `.metadata` attributes, but the scenario replay itself is driven by `scenario.turns`.

It creates:

```python
session = SessionState(session_id=f"dataset-{scenario.id}")
```

Then replays every turn sequentially:

```python
for turn in scenario.turns:
    output = run_target(turn, variant="fixed", session=session)
```

It returns a dictionary containing:

- `scenario_id`
- `answer`
- `intent`
- `slots`
- `retrieval_context`

#### `evaluator(*, input, output, expected_output=None, metadata=None, **kwargs)`

Resolves the scenario with `by_id(output["scenario_id"])`, constructs a `TargetOutput` with `answer`, `intent`, and `retrieval_context`, and calls `judge_rubric` from `flywheel.judge`.

It returns three `Evaluation` objects from `langfuse.experiment`:

- `faithfulness`: `result.faithfulness.score` with `result.faithfulness.reason`
- `intent_accuracy`: `result.intent_accuracy.score` with `result.intent_accuracy.reason`
- `pass`: `1` if `result.passed` else `0`, comment `"rubric pass flag"`

All evaluations use `data_type="NUMERIC"`.

The experiment run name is:

```python
f"fixed-rubric-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
```

`client.run_experiment` is called with metadata:

```python
{"variant": "fixed", "judge": "rubric", "prompt_version": JUDGE_PROMPT_VERSION}
```

The returned summary includes `run_name`, plus `experiment_id`, `run_id`, `success`, and `total_items` when present on the SDK result. If `item_results` is present, it also reports `item_results` and `items_passed`, where `items_passed` counts item evaluations named `pass` with value `1.0`.

### `main() -> int`

CLI:

```bash
python scripts/sync_langfuse.py [--out results/live/langfuse_sync.json] [--skip-experiment]
```

Execution order:

1. `clear_settings_cache()`
2. `_client()`
3. `all_scenarios()`
4. `push_prompt(client)`
5. `push_dataset(client, scenarios)`
6. `run_experiment(client)` unless `--skip-experiment`
7. `client.flush()`
8. Write JSON payload to `--out` and print it

Exit status is `0` only when `item_count == len(scenarios)` and either `--skip-experiment` is set or `experiment_info.get("items_passed") == len(scenarios)`.

## Live Langfuse verification workflow

Source: `scripts/verify_langfuse.py`

This script emits real traces, attaches judge scores, and confirms the traces through the Langfuse REST API.

CLI:

```bash
python scripts/verify_langfuse.py [--scenarios ID ...] [--out results/live/langfuse_verify.json]
```

### `_fetch_trace(...) -> tuple[int, dict | None]`

Signature:

```python
def _fetch_trace(
    base_url: str,
    public_key: str,
    secret_key: str,
    trace_id: str,
    *,
    attempts: int = 8
) -> tuple[int, dict | None]:
```

Langfuse ingestion is asynchronous, so this helper retries `GET {base_url}/api/public/traces/{trace_id}` up to `attempts` times with a 2-second sleep between failures. It uses HTTP Basic auth built from `public_key:secret_key`.

On success it returns `(response.status, json_payload)`. On repeated failure it returns `(0, {"error": ..., "attempt": ...})` from the last attempt.

### `main() -> int`

Execution order:

1. `clear_settings_cache()`
2. `reset_client()`
3. `settings = get_settings()`
4. Fail with exit code `1` if `trace_enabled`, `langfuse_public_key`, or `langfuse_secret_key` is missing
5. Select scenarios using `by_id` for `--scenarios`, otherwise `all_scenarios()`
6. For each scenario:
   - `case, output = make_case_for(scenario, variant="fixed")` from `evals.adapter`
   - `judge = judge_rubric(output, ...)`
   - `trace_id = output.trace_id`
   - If `trace_id` exists, call `create_scores` with:
     - `faithfulness`
     - `intent_accuracy`
     - `pass`
   - Fetch the trace with `_fetch_trace`
   - Extract observation names from `payload.get("observations", [])`
   - Compute `steps_seen` from `("route", "slots", "retrieve", "generate")`
   - Mark the scenario `ok` only when:
     - `trace_id` is truthy
     - `status == 200`
     - `scores_ok` is `True`
     - `len(steps_seen) == 4`
7. Write a JSON report containing `base_url`, per-scenario `rows`, and `summary.total` / `summary.failed`
8. Return `0` if `failures == 0`, otherwise `1`

The verification checks that the four expected step spans were observed: `route`, `slots`, `retrieve`, and `generate`.

## OpenCode proxy

Source: `scripts/opencode_proxy.py`

This is a local HTTP proxy for GitNexus wiki against OpenCode Go. It has no direct calls into `observability.py`, but it is included in the Langfuse tooling environment.

CLI:

```bash
python scripts/opencode_proxy.py [--port 8787]
```

It listens on `127.0.0.1` using `ThreadingHTTPServer` and `ProxyHandler`.

### `_load_env() -> dict[str, str]`

Reads `ROOT / ".env"` for non-comment lines containing `=`, then overrides values from `os.environ` for:

- `OPENCODE_BASE_URL`
- `OPENCODE_API_KEY`
- `OPENCODE_MODEL`
- `OPENCODE_SESSION_ID`

`OPENCODE_MODEL` is loaded but not referenced by `ProxyHandler`.

### `ProxyHandler`

`ProxyHandler.env` is populated in `main()`. `log_message` is overridden to suppress request logging.

#### `_forward(payload: bytes) -> tuple[int, bytes, dict]`

Builds an upstream POST request:

- Base URL: `self.env["OPENCODE_BASE_URL"].rstrip("/")`
- Path: `self.path[3:]` if it starts with `/v1`, otherwise `self.path`
- Timeout: `600`

It copies incoming headers except:

- `host`
- `content-length`
- `connection`
- `accept-encoding`
- `authorization`

It then injects:

```python
x-opencode-session: self.env.get("OPENCODE_SESSION_ID", "langfuse-demo2")
Authorization: Bearer {self.env["OPENCODE_API_KEY"]}
```

#### `_reply(status, body, content_type="application/json") -> None`

Sends the HTTP status, `Content-Type`, `Content-Length`, and body bytes.

#### `do_POST() -> None`

Reads the request body and attempts `json.loads`.

For non-streaming requests, it forwards the original body with `_forward(body)` and returns the upstream status, body, and `Content-Type` defaulting to `application/json`.

For streaming requests (`payload.get("stream")` is truthy), it converts the request to a non-streaming upstream call because reasoning models return empty streaming chunks:

```python
payload["stream"] = False
payload["max_tokens"] = max(int(payload.get("max_tokens") or 0), 6000)
```

It retries up to 3 times until `parsed["choices"][0]["message"].get("content")` has non-whitespace content. If all attempts return empty content, it replies `502` with `b"empty content from upstream"`.

On success, it synthesizes an SSE response with:

1. A `chat.completion.chunk` containing the content delta
2. A final `chat.completion.chunk` with `finish_reason: "stop"`
3. `data: [DONE]`

The response uses `Content-Type: text/event-stream`.

All unexpected exceptions in `do_POST` are converted to `502` responses containing `f"{type(exc).__name__}: {exc}"`.

### `main() -> int`

Requires `OPENCODE_BASE_URL` and `OPENCODE_API_KEY`. If either is missing, prints:

```text
missing env: [...] (check .env)
```

and returns `1`. Otherwise it assigns `ProxyHandler.env = env` and serves forever.

## Connection to the rest of the codebase

- `src/flywheel/app.py` → `emit_turn`: runtime turns emit Langfuse traces through `observability.py`.
- `observability.py` → `get_settings` → `_flag`: tracing is gated by settings and feature flags.
- `src/flywheel/run_context.py`: provides `TraceStep` and `TargetOutput`, which define the step span fields and final answer fields emitted by `emit_turn`.
- `src/flywheel/judge.py`: provides `JUDGE_PROMPT`, `JUDGE_PROMPT_VERSION`, and `judge_rubric`, used by both sync experiments and live verification.
- `evals/scenarios.py`: provides `all_scenarios` and `by_id`, used to push datasets and replay scenarios.
- `evals/adapter.py`: provides `make_case_for`, used by `verify_langfuse.py` to generate a real target output and trace ID.
- `scripts/sync_langfuse.py` → `run_target`: experiment tasks replay scenario turns through the fixed target variant.
- `scripts/verify_langfuse.py` → `create_scores`: attaches rubric scores to emitted traces and confirms them through the Langfuse REST API.

## Failure behavior

| Component | Failure behavior |
| --- | --- |
| `_get_client` | Returns `None` when disabled, missing credentials, or SDK import/construction fails |
| `emit_turn` | Returns `None`; never raises into `run_target` |
| `flush` | Swallows SDK exceptions |
| `create_scores` | Returns `False` on unavailable client or SDK failure |
| `fetch_trace` | Returns `None` on unavailable client or SDK failure |
| `tracing_configured` | Returns `False` when `_get_client()` is `None` |
| `sync_langfuse._client` | Raises `RuntimeError` when Langfuse keys are missing |
| `sync_langfuse.main` | Returns `1` if dataset item count mismatches or not all scenarios pass, unless `--skip-experiment` |
| `verify_langfuse.main` | Returns `1` if tracing is not configured or any scenario fails trace/score verification |
| `opencode_proxy.main` | Returns `1` if `OPENCODE_BASE_URL` or `OPENCODE_API_KEY` is missing |
| `ProxyHandler.do_POST` | Returns `502` on upstream, parsing, or empty-content failures |

## Contributor notes

- Preserve the broad exception handling in `src/flywheel/observability.py`; telemetry must not alter the answer contract.
- When changing settings in a running process, call `clear_settings_cache()` and `reset_client()` before expecting a new Langfuse client.
- `emit_turn` emits child spans from the `steps` tuple. `verify_langfuse.py` expects the observation names `route`, `slots`, `retrieve`, and `generate`.
- `create_scores` always writes `data_type="NUMERIC"` with a comment. Keep score names aligned with `verify_langfuse.py` and the `evaluator` in `sync_langfuse.py`.
- `sync_langfuse.run_experiment` uses the offline `judge_rubric`, even though `push_prompt` publishes the versioned `hr-admin-judge` prompt to Langfuse.
