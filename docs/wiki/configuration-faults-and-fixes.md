# Configuration, Faults, and Fixes

This module provides the environment-driven configuration and the opt-in fault/fix controls for the data flywheel POC. It is split across two leaf modules:

- `src/flywheel/config.py`: loads `.env`/environment variables, builds the cached `Settings` object, and resolves active remediations into `Fixes`.
- `src/flywheel/faults.py`: defines the supported fault names, validates fault inputs, and maps article faults to root-cause labels.

The core idea is that `Settings` describes how the system runs, `validate_fault()` rejects unsupported fault names, and `resolve_fixes()` decides which of the four article-bug remediations are enabled.

```mermaid
flowchart LR
    ENV["Process env + .env<br/>(override=False)"] --> GS["get_settings() + _flag()"]
    GS --> SET["Settings"]
    SET --> OBS["observability._get_client()"]
    SET --> JUDGE["judge_llm / judge_output / judge_rubric"]
    SET --> TOOLS["tools.load_chunks()"]
    SET --> APP["app.run_target()"]
    ENV --> RF["resolve_fixes() + _flag()"]
    APP --> RF
    RF --> FIX["Fixes"]
    APP --> VF["faults.validate_fault()"]
```

## Environment loading and `Settings`

`config.py` computes:

```python
REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPO_ROOT / ".env", override=False)
```

`.env` is loaded from the repository root at import time. Because `override=False`, existing process environment variables take precedence over values in `.env`.

`get_settings()` is decorated with `@lru_cache(maxsize=1)` and returns a frozen `Settings` dataclass. All consumers share the same `Settings` snapshot until `clear_settings_cache()` calls `get_settings.cache_clear()`.

### Boolean flag parsing

`_flag(name: str, default: bool) -> bool` is used for `LANGFUSE_TRACING_ENABLED` and the `FIX_*` overrides.

- If the environment variable is unset, `_flag()` returns `default`.
- Otherwise, it strips whitespace, lowercases the value, and returns `True` only for `"1"`, `"true"`, `"yes"`, or `"on"`.
- Any other non-`None` value, including an empty string, returns `False`.

### `Settings` fields

| Field | Environment source | Default / behavior |
| --- | --- | --- |
| `mode` | `DEMO_MODE` | `"deterministic"` |
| `results_dir` | `RESULTS_DIR` | `REPO_ROOT / "results"`; empty value falls back to default |
| `knowledge_dir` | `KNOWLEDGE_DIR` | `REPO_ROOT / "data" / "knowledge"`; empty value falls back to default |
| `archive_dir` | `POC_DATA` | `REPO_ROOT / "data" / "archive"` only when `POC_DATA` is unset; otherwise `Path(POC_DATA)` |
| `variant` | `AGENT_VARIANT` | `"fixed"`, stripped and lowercased |
| `top_k` | `RETRIEVAL_TOP_K` | `int("5")` |
| `thresholds` | none | `{"faithfulness": 4.0, "intent_accuracy": 4.0}` |
| `judge_mode` | `JUDGE_MODE` | `"rubric"`, stripped and lowercased |
| `judge_pass_threshold` | `JUDGE_PASS_THRESHOLD` | `int("4")` |
| `trace_enabled` | `LANGFUSE_TRACING_ENABLED` | `False`, parsed with `_flag()` |
| `langfuse_public_key` | `LANGFUSE_PUBLIC_KEY` | `os.getenv(...) or None` |
| `langfuse_secret_key` | `LANGFUSE_SECRET_KEY` | `os.getenv(...) or None` |
| `langfuse_base_url` | `LANGFUSE_BASE_URL` | `"http://localhost:3000"` |
| `opencode_api_key` | `OPENCODE_API_KEY` | `os.getenv(...) or None` |
| `opencode_base_url` | `OPENCODE_BASE_URL` | `"https://opencode.ai/inference/go/openai/v1"` |
| `opencode_model` | `OPENCODE_MODEL` | `"hy4-flash"` |
| `opencode_session_id` | `OPENCODE_SESSION_ID` | `"langfuse-demo2"` |

Defaults generally apply when a variable is unset, not when it is set to an empty string. Exceptions include `RESULTS_DIR` and `KNOWLEDGE_DIR`, where an empty value falls back to the default, and optional API keys, where an empty value becomes `None`. `POC_DATA=""` becomes `Path("")`, not the default archive directory.

Invalid integer values for `RETRIEVAL_TOP_K` or `JUDGE_PASS_THRESHOLD` raise `ValueError` when `get_settings()` first builds the settings object.

## Faults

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

`validate_fault(fault: str | None) -> None` accepts `None` or any value in `FAULTS`. Any other value raises:

```python
ValueError(f"Unknown fault {fault!r}; expected one of {FAULTS}")
```

`FAULT_ROOT_CAUSE` maps the four article faults to root-cause labels:

| Fault | Root cause |
| --- | --- |
| `router_misroute` | `routing_error` |
| `retrieval_miss` | `retrieval_miss` |
| `slot_stuck` | `slot_stuck` |
| `prompt_ambiguity` | `prompt_ambiguity` |

`wrong_answer` is a valid fault in `FAULTS`, but it has no entry in `FAULT_ROOT_CAUSE` and no mapped fix toggle.

## Fixes

`Fixes` is a frozen dataclass with four boolean fields:

```python
@dataclass(frozen=True)
class Fixes:
    router: bool
    retrieval: bool
    slots: bool
    prompt: bool
```

The baseline disables all four article bugs; `fixed` enables all four by default.

`FAULT_TO_FIX` in `config.py` maps fault names to the fix flag they disable:

| Fault | Disabled fix |
| --- | --- |
| `router_misroute` | `router` |
| `retrieval_miss` | `retrieval` |
| `slot_stuck` | `slots` |
| `prompt_ambiguity` | `prompt` |

### `resolve_fixes()`

```python
resolve_fixes(
    settings: Settings,
    *,
    variant: str | None = None,
    fault: str | None = None,
) -> Fixes
```

Resolution order:

1. Choose the active variant from `variant or settings.variant`, stripped and lowercased.
2. Accept only `"fixed"` or `"baseline"`; otherwise raise `ValueError`.
3. Initialize all four fix flags to `True` for `"fixed"` or `False` for `"baseline"`.
4. If both `variant is None` and `fault is None`, apply environment overrides via `_flag()` for `FIX_ROUTER`, `FIX_RETRIEVAL`, `FIX_SLOTS`, and `FIX_PROMPT`.
5. If `fault` is in `FAULT_TO_FIX`, set the corresponding fix flag to `False`.

Important precedence rules:

- Passing `variant` explicitly suppresses `FIX_*` environment overrides.
- Passing `fault` explicitly also suppresses `FIX_*` environment overrides.
- An explicit mapped `fault` wins over the variant default and disables only its corresponding fix.
- `fault="wrong_answer"` or `fault=None` leaves all fix flags unchanged.
- `resolve_fixes()` does not validate unknown fault names; callers such as `app.run_target()` call `validate_fault()` separately.

Examples with `settings.variant == "fixed"` and no `FIX_*` environment overrides:

| Call | Result |
| --- | --- |
| `resolve_fixes(settings)` | `router=True`, `retrieval=True`, `slots=True`, `prompt=True` |
| `resolve_fixes(settings, fault="router_misroute")` | `router=False`, other fixes `True` |
| `resolve_fixes(settings, variant="baseline")` | all fixes `False` |
| `resolve_fixes(settings, fault="wrong_answer")` | all fixes `True` |

With `settings.variant == "baseline"`, `resolve_fixes(settings)` returns all fixes `False`; `FIX_ROUTER=true` can still enable `router` when neither `variant` nor `fault` is passed explicitly.

## Integration with the rest of the codebase

`config.py` and `faults.py` are leaf modules: they do not call other `flywheel` modules. Other modules call into them.

- `app.run_target()` is the main orchestration consumer. It calls `get_settings()`, `resolve_fixes()`, and `validate_fault()`.
- `tools.load_chunks()` calls `get_settings()` for retrieval configuration.
- `judge.judge_llm()`, `judge.judge_output()`, and `judge.judge_rubric()` call `get_settings()`. The observed judge flow `judge_output() -> judge_llm() -> get_settings() -> _flag()` shows how boolean configuration is read through the cached settings object.
- `observability._get_client()` calls `get_settings()`, which calls `_flag()` for `LANGFUSE_TRACING_ENABLED`. `create_scores()`, `emit_turn()`, `fetch_trace()`, and `flush()` reach `_get_client()` and therefore share the same cached settings snapshot.

Because `get_settings()` is cached, changing environment variables at runtime does not affect consumers until `clear_settings_cache()` is called.

## Testing and operational notes

```python
from flywheel.config import clear_settings_cache, get_settings, resolve_fixes
from flywheel.faults import validate_fault

clear_settings_cache()
settings = get_settings()

validate_fault("retrieval_miss")
fixes = resolve_fixes(settings, fault="retrieval_miss")
assert fixes.retrieval is False
```

When writing tests that monkeypatch environment variables:

- Call `clear_settings_cache()` before reading settings and after restoring the environment.
- Remember that `.env` is loaded at import time with `override=False`.
- Use `validate_fault()` for user-supplied fault strings before relying on `resolve_fixes()` to reject them; `resolve_fixes()` only raises for unsupported variants, not unsupported faults.
- Use `FIX_ROUTER`, `FIX_RETRIEVAL`, `FIX_SLOTS`, and `FIX_PROMPT` only when you want environment-level fix overrides without passing explicit `variant` or `fault` arguments.
