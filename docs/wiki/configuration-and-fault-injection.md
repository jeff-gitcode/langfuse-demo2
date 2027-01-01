# Configuration and Fault Injection

## Purpose

The Configuration and Fault Injection module centralizes environment-driven runtime settings and opt-in fault controls for the data flywheel POC.

It is split across two leaf modules:

- `src/flywheel/config.py`: loads `.env` and environment variables, exposes immutable `Settings` and `Fixes` objects, and resolves which remediations are active.
- `src/flywheel/faults.py`: defines the supported fault names, validates fault inputs, and maps article-bug faults to root-cause labels.

Within the codebase, these modules do not call other `flywheel` modules. They provide configuration and fault metadata consumed by `run_target`, judge functions, observability helpers, and tools.

## Architecture

```mermaid
flowchart LR
  ENV[".env / os.environ"] --> GS["get_settings()"]
  GS --> FLAG["_flag()"]
  GS --> SET["Settings (cached)"]
  SET --> RT["run_target()"]
  SET --> CONS["judge_llm / judge_output / judge_rubric<br/>_get_client / load_chunks"]
  RT --> RF["resolve_fixes()"]
  RF --> FLAG
  RF --> FIX["Fixes"]
  RT --> VF["validate_fault()"]
```

## Environment Loading and Settings Lifecycle

`config.py` computes `REPO_ROOT` as `Path(__file__).resolve().parents[2]` and calls:

```python
load_dotenv(REPO_ROOT / ".env", override=False)
```

at import time. Because `override=False`, existing process environment variables take precedence over values in `.env`.

`get_settings()` is decorated with `@lru_cache(maxsize=1)`, so the first call constructs a single frozen `Settings` instance and later calls reuse it. Use `clear_settings_cache()` after changing environment variables in tests or tooling:

```python
from flywheel.config import clear_settings_cache, get_settings

clear_settings_cache()
settings = get_settings()
```

`clear_settings_cache()` clears the `get_settings` cache only; it does not re-run `load_dotenv`.

### Boolean Flag Parsing

`_flag(name: str, default: bool) -> bool` reads `os.getenv(name)`:

- If the variable is absent, it returns `default`.
- If present, it strips whitespace, lowercases the value, and returns `True` only for `"1"`, `"true"`, `"yes"`, or `"on"`.
- Any other present value returns `False`.

`_flag` is used by `get_settings()` for `LANGFUSE_TRACING_ENABLED` and by `resolve_fixes()` for `FIX_ROUTER`, `FIX_RETRIEVAL`, `FIX_SLOTS`, and `FIX_PROMPT`.

## `Settings` Reference

`Settings` is a frozen dataclass returned by `get_settings()`.

| Field | Environment variable | Default | Notes |
| --- | --- | --- | --- |
| `mode` | `DEMO_MODE` | `"deterministic"` | Runtime mode string. |
| `results_dir` | `RESULTS_DIR` | `REPO_ROOT / "results"` | Uses `Path(results_env)` when non-empty. Relative env paths remain relative to the current working directory. |
| `knowledge_dir` | `KNOWLEDGE_DIR` | `REPO_ROOT / "data" / "knowledge"` | Uses `Path(knowledge_env)` when non-empty. |
| `archive_dir` | `POC_DATA` | `REPO_ROOT / "data" / "archive"` | Uses `Path(data_env)` whenever `POC_DATA` is set. Because the check is `data_env is None`, an empty `POC_DATA` becomes `Path("")`. |
| `variant` | `AGENT_VARIANT` | `"fixed"` | Stripped and lowercased. `resolve_fixes()` accepts only `"fixed"` or `"baseline"`. |
| `top_k` | `RETRIEVAL_TOP_K` | `5` | Converted with `int()`. |
| `thresholds` | — | `{"faithfulness": 4.0, "intent_accuracy": 4.0}` | Hardcoded in `get_settings()`. |
| `judge_mode` | `JUDGE_MODE` | `"rubric"` | Stripped and lowercased. |
| `judge_pass_threshold` | `JUDGE_PASS_THRESHOLD` | `4` | Converted with `int()`. |
| `trace_enabled` | `LANGFUSE_TRACING_ENABLED` | `False` | Parsed by `_flag()`. |
| `langfuse_public_key` | `LANGFUSE_PUBLIC_KEY` | `None` | Empty string becomes `None`. |
| `langfuse_secret_key` | `LANGFUSE_SECRET_KEY` | `None` | Empty string becomes `None`. |
| `langfuse_base_url` | `LANGFUSE_BASE_URL` | `"http://localhost:3000"` | Langfuse endpoint. |
| `opencode_api_key` | `OPENCODE_API_KEY` | `None` | Empty string becomes `None`. |
| `opencode_base_url` | `OPENCODE_BASE_URL` | `"https://opencode.ai/inference/go/openai/v1"` | OpenCode-compatible inference endpoint. |
| `opencode_model` | `OPENCODE_MODEL` | `"hy4-flash"` | Model name. |
| `opencode_session_id` | `OPENCODE_SESSION_ID` | `"langfuse-demo2"` | Session identifier. |

Malformed `RETRIEVAL_TOP_K` or `JUDGE_PASS_THRESHOLD` values raise `ValueError` from `int()` when `get_settings()` constructs `Settings`.

## Remediation Resolution

`Fixes` is a frozen dataclass with four boolean fields:

```python
@dataclass(frozen=True)
class Fixes:
    router: bool
    retrieval: bool
    slots: bool
    prompt: bool
```

These fields represent **active remediations**, not active bugs. `True` means the remediation is enabled.

`resolve_fixes(settings, *, variant=None, fault=None) -> Fixes` determines the active remediations using the following precedence:

1. Choose the active variant from `variant or settings.variant`, stripped and lowercased.
2. Reject anything other than `"fixed"` or `"baseline"` with `ValueError`.
3. Initialize all four flags to `True` for `"fixed"` or `False` for `"baseline"`.
4. If **both** `variant is None` and `fault is None`, apply environment overrides via `_flag()`:
   - `FIX_ROUTER`
   - `FIX_RETRIEVAL`
   - `FIX_SLOTS`
   - `FIX_PROMPT`
5. If `fault` is a key in `FAULT_TO_FIX`, disable the corresponding remediation by setting that flag to `False`.

Important consequences:

- Passing an explicit `variant` or `fault` bypasses all `FIX_*` environment overrides.
- An explicit `fault` is applied last and therefore wins over the selected variant.
- `resolve_fixes()` does not call `validate_fault()`. Unknown fault names passed directly to `resolve_fixes()` are ignored unless they appear in `FAULT_TO_FIX`. Callers handling user-provided fault names should call `validate_fault()` first.

Examples:

```python
from flywheel.config import get_settings, resolve_fixes

settings = get_settings()

# Uses AGENT_VARIANT plus any FIX_* environment overrides.
fixes = resolve_fixes(settings)

# Forces fixed behavior, then disables the retrieval remediation.
fixes = resolve_fixes(settings, variant="fixed", fault="retrieval_miss")
# Fixes(router=True, retrieval=False, slots=True, prompt=True)

# Forces baseline behavior; FIX_* environment overrides are ignored.
fixes = resolve_fixes(settings, variant="baseline")
# Fixes(router=False, retrieval=False, slots=False, prompt=False)
```

`FAULT_TO_FIX` in `config.py` maps fault names to `Fixes` field names:

```python
FAULT_TO_FIX = {
    "router_misroute": "router",
    "retrieval_miss": "retrieval",
    "slot_stuck": "slots",
    "prompt_ambiguity": "prompt",
}
```

## Fault Catalog

`faults.py` defines the opt-in faults used as negative controls and in the regression demo:

```python
FAULTS = (
    "wrong_answer",
    "router_misroute",
    "retrieval_miss",
    "slot_stuck",
    "prompt_ambiguity",
)
```

`validate_fault(fault: str | None) -> None` accepts `None` or any value in `FAULTS`; otherwise it raises `ValueError`.

`FAULT_ROOT_CAUSE` maps four article-bug faults to root-cause labels:

| Fault | `FAULT_TO_FIX` target | `FAULT_ROOT_CAUSE` | Effect when passed to `resolve_fixes()` |
| --- | --- | --- | --- |
| `wrong_answer` | none | none | No `Fixes` field is changed. |
| `router_misroute` | `"router"` | `"routing_error"` | Sets `router=False`. |
| `retrieval_miss` | `"retrieval"` | `"retrieval_miss"` | Sets `retrieval=False`. |
| `slot_stuck` | `"slots"` | `"slot_stuck"` | Sets `slots=False`. |
| `prompt_ambiguity` | `"prompt"` | `"prompt_ambiguity"` | Sets `prompt=False`. |

`FAULT_ROOT_CAUSE` is metadata for root-cause labeling; `resolve_fixes()` uses `FAULT_TO_FIX` only. `wrong_answer` is accepted by `validate_fault()` but has no entry in either mapping.

## Integration with the Rest of the Codebase

### Target Execution

`run_target()` in `src/flywheel/app.py` is the main consumer of both modules. It calls:

- `get_settings()` for runtime configuration.
- `validate_fault()` to reject unknown fault names.
- `resolve_fixes()` to compute the active `Fixes` flags.

This is where fault injection and remediation selection affect the target pipeline.

### Judges

`judge_llm()`, `judge_output()`, and `judge_rubric()` in `src/flywheel/judge.py` call `get_settings()`. In particular, `judge_output()` reaches `_flag()` through:

```text
judge_output -> judge_llm -> get_settings -> _flag
```

Judge code uses `Settings` values such as `judge_mode`, `judge_pass_threshold`, and OpenCode-related configuration exposed by `get_settings()`.

### Observability

`_get_client()` in `src/flywheel/observability.py` calls `get_settings()`. Observability entry points such as `create_scores()`, `emit_turn()`, `fetch_trace()`, and `flush()` reach `_flag()` through `_get_client() -> get_settings() -> _flag()`.

The Langfuse fields on `Settings` (`trace_enabled`, `langfuse_public_key`, `langfuse_secret_key`, `langfuse_base_url`) are the configuration surface for tracing setup.

### Tools

`load_chunks()` in `src/flywheel/tools.py` calls `get_settings()`, consuming the configured paths and retrieval-related settings exposed by `Settings`.

## Operational Notes

- Prefer `get_settings()` over reading environment variables directly so all consumers share the same cached `Settings` instance.
- In tests, call `clear_settings_cache()` after modifying `os.environ`.
- Use `resolve_fixes(settings)` to honor `AGENT_VARIANT` and `FIX_*` environment overrides.
- Use `resolve_fixes(settings, variant=..., fault=...)` when a caller needs to force a specific variant or fault and ignore `FIX_*` overrides.
- Validate external fault inputs with `validate_fault()` before passing them into execution paths.
- When adding a new fault, keep `FAULTS`, `FAULT_TO_FIX`, `FAULT_ROOT_CAUSE`, and `Fixes` aligned with the intended behavior.
