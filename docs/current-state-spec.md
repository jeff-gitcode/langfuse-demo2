# Current State Spec (as built, 2027-01-01)

## Implemented
- Deterministic HR admin assistant (`src/flywheel/app.py:44`) with `route → slots → retrieve → generate` trace steps and `fixed`/`baseline` variants plus five faults.
- 16 scenarios (S1–S16; S16 auto-ingested) in `evals/scenarios.py` + `data/auto_scenarios.json`; exact checks; run exports; regression compare.
- Judge: rubric (offline) + live OpenCode (`JUDGE_PROMPT_VERSION = "v3"`); dimensions faithfulness/intent_accuracy 1–5 with reasons; calibration fixture (30 synthetic samples; label reviews C7/C26/C28/C29) + labeling queue/template + `docs/calibration.md`.
- Attribution to four root causes with evidence + remediation; flywheel report; fix proposals; validated auto-regression intake.
- Optional live Langfuse: traces (4 spans), scores (`faithfulness`, `intent_accuracy`, `pass`), prompt `hr-admin-judge` v1, dataset `hr-admin-flywheel` (16 items), experiment 16/16.
- Tooling: gate (`scripts/run_evals.sh`), probe, suite, flywheel, fix proposals, calibration, regression demo, markdown check, live verify/sync/compare, pipeline entry (`scripts/pipeline.py`), 7 prompts, 2 slash commands, 1 local skill, training docs 01–11, UJ/AC/test-matrix, architecture doc, gap analysis, framework notes, lessons learned.

## Observed state
- Offline gate: `== all demo gates passed ==`; 109 tests; probe 4/4; markdown check 0 problems; suite 16/16; flywheel baseline 2/16 → fixed 16/16; regression faulted 10/16 (6 regressed, exit 1), reverted 16/16 (exit 0).
- Live: Langfuse 16/16 traces, prompt v2, experiment 16/16, calibration rubric 1.0 / live v3 0.8667 exact / 0.9 within-1 (30 synthetic English samples; residuals C12/C18/C26/C29), rubric vs live baseline 87.5% exact/100% pass, fixed 100%; live-LLM regression baseline 16/16 / faulted 10/16 (exit 1) / reverted 16/16 (exit 0).
- Hosted: public repo `jeff-gitcode/langfuse-demo2`; CI run `53125467597` on `185c885` success. GitNexus analyzed (1,301 nodes / 1,761 edges / 26 clusters / 31 flows); 11 module pages + 13 Other wiki pages published under `docs/wiki/` with curated index (observability page included). Batch-eval + recurrence report scripts implemented + offline-tested.

## Known limitations
- Synthetic data only; real human calibration **NOT VERIFIED**; production two-week windows **NOT VERIFIED**; `codegraph_explore` MCP exposure open (NV-5); UI/E2E/video not in scope.
