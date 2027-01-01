# 01 — Overview

`poc-data-flywheel` is a deterministic Python POC implementing the data flywheel from the source article: **Trace → LLM-as-Judge → root-cause attribution → fix → regression** on an HR admin assistant (certificates / shuttle lookup), with optional real Langfuse traces, scores, dataset, and experiment runs.

- **What it proves:** a small target can be fully traced, judged with calibrated 1–5 dimensions, attributed to four root causes, fixed, and regression-tested automatically; baseline reproduces the article's four failures, fixed clears them all.
- **Stack:** Python 3.12+ (observed 3.14.4) / uv / pytest; Langfuse Python SDK 5.3.0 against local Langfuse 4.101.0; optional OpenCode Go (`hy4-flash`) live judge.
- **Status (observed):** offline gate green — 108 tests, 16 scenarios (baseline 2/16 → fixed 16/16), regression faulted exits 1 / reverted exits 0; live Langfuse 16/16 traces + prompt v1 + dataset 16 items + experiment 16/16.

Read next: [02-prerequisites.md](02-prerequisites.md) · [03-architecture.md](03-architecture.md) · [06-how-it-works.md](06-how-it-works.md) · [README](../README.md).
