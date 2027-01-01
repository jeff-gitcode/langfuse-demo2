# 10 — Limits and NOT VERIFIED items

## Scope limits
- Backend/CLI POC only: no UI/dashboard, no Playwright E2E, Allure, report, video, or GIF (recorded not applicable in [build-contract.md](build-contract.md)).
- Synthetic data only (HR handbook, timetable, archive, calibration samples); no real employee or PII data.
- Deterministic rule-based target and retrieval (no embeddings, no network in the offline gate).
- Single-turn or scripted multi-turn sessions; no persistent conversation store.

## Live-layer limits
- Langfuse tracing/scores/dataset/experiment and the live judge are opt-in and fail-open; the offline gate uses the rubric judge only.
- The live judge is stricter on edge wording and reasoning-model outputs can occasionally exhaust token budget (mitigated by retries).
- Regression gate is driven by the rubric judge, not the live judge (**NOT VERIFIED** for live-judge regression).

## NOT VERIFIED
- Real 30–100 human-labeled judge calibration and 300 real utterances (article's production 口径); 30 synthetic/model-authored labels exist and one residual disagreement (C12) remains.
- Production two-week measurement windows / bad-case recurrence in production.
- GitNexus wiki publication (index computed; wiki generation attempts documented in `docs/evidence.md` §8); `codegraph_explore` MCP tool.
- UI, browser E2E, Allure, report, video, GIF layers.

Gap status vs the reference repo: [gap-analysis.md](gap-analysis.md).
