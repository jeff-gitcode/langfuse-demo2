# 10 — Limits and NOT VERIFIED items

## Scope limits
- Backend/CLI POC only: no UI/dashboard, no Playwright E2E, Allure, report, video, or GIF (recorded not applicable in [build-contract.md](build-contract.md)).
- Synthetic data only (HR handbook, timetable, archive, calibration samples); no real employee or PII data.
- Deterministic rule-based target and retrieval (no embeddings, no network in the offline gate).
- Single-turn or scripted multi-turn sessions; no persistent conversation store.

## Live-layer limits
- Langfuse tracing/scores/dataset/experiment and the live judge are opt-in and fail-open; the offline gate uses the rubric judge only.
- The live judge is stricter on edge wording and reasoning-model outputs can occasionally exhaust token budget (mitigated by retries).
- Live-judge regression is verified via the opt-in `--judge-mode llm` path (baseline 16/16, faulted 10/16 → exit 1, reverted 16/16 → exit 0); the offline gate stays rubric/exact.

## NOT VERIFIED
- Real 30–100 human-labeled judge calibration and 300 real utterances (article's production definition); 30 synthetic/model-authored labels exist and four calibration disagreements (C12/C18/C26/C29) remain documented.
- Production two-week measurement windows / bad-case recurrence in production.
- GitNexus generator index.html for the wiki (10 English module pages + overview published with a curated index; 2 module pages were translated from pre-localization pages after the English module run failed them); `codegraph_explore` MCP tool exposure (NV-5).
- UI, browser E2E, Allure, report, video, GIF layers.

Gap status vs the reference repo: [gap-analysis.md](gap-analysis.md).
