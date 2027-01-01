# 03 — Architecture

High-level view; full component/call-path detail is in [system-architecture.md](system-architecture.md).

```mermaid
flowchart LR
    Q[Employee turn(s)] --> A[run_target<br/>src/flywheel/app.py]
    A --> R[route] --> S[slots] --> K[retrieve] --> G[generate]
    K --> D[(data/knowledge)]
    A --> T[TraceStep x4]
    T -->|LANGFUSE_TRACING_ENABLED=1| LF[(Langfuse<br/>traces + scores)]
    T --> F[evals/flywheel.py]
    F --> J[judge.py<br/>rubric / live]
    J --> AT[attribution.py]
    AT --> FX[propose_fix.py]
    AT --> RG[regression set<br/>S1-S16]
    J --> CAL[calibrate_judge.py]
    LF --> EXP[(dataset + experiment<br/>sync_langfuse.py)]
```

## Layers

| Layer | Code | Notes |
|---|---|---|
| Target | `src/flywheel/app.py`, `router.py`, `slots.py`, `tools.py` | deterministic, no network |
| Contracts | `src/flywheel/run_context.py`, `config.py`, `faults.py` | `TargetOutput`, `TraceStep`, `SessionState`, `Fixes` |
| Evaluation seam | `evals/adapter.py`, `evals/checks.py`, `evals/runner.py` | `make_case_for`, exact checks, run export |
| Flywheel | `evals/flywheel.py`, `src/flywheel/judge.py`, `attribution.py` | judge + attribution + counters |
| Observability | `src/flywheel/observability.py` | Langfuse spans/scores, fail-open |
| Regression | `src/flywheel/compare.py`, scripts | faulted exit 1 / reverted exit 0 |
| Live tooling | `scripts/verify_langfuse.py`, `sync_langfuse.py`, `compare_judges.py`, `calibrate_judge.py` | opt-in evidence |
