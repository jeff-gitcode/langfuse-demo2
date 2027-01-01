# Current State Spec (as built, 2027-01-01)

## Implemented
- Deterministic HR admin assistant (`src/flywheel/app.py:44`) with `route → slots → retrieve → generate` trace steps and `fixed`/`baseline` variants plus five faults.
- 16 scenarios (S1–S16; S16 auto-ingested) in `evals/scenarios.py` + `data/auto_scenarios.json`; exact checks; run exports; regression compare.
- Judge: rubric (offline) + live OpenCode (`JUDGE_PROMPT_VERSION = "v3"`); dimensions faithfulness/intent_accuracy 1–5 with reasons; calibration fixture (10 synthetic samples) + labeling queue/template + `docs/calibration.md`.
- Attribution to four root causes with evidence + remediation; flywheel report; fix proposals; validated auto-regression intake.
- Optional live Langfuse: traces (4 spans), scores (`faithfulness`, `intent_accuracy`, `pass`), prompt `hr-admin-judge` v1, dataset `hr-admin-flywheel` (16 items), experiment 16/16.
- Tooling: gate (`scripts/run_evals.sh`), probe, suite, flywheel, fix proposals, calibration, regression demo, markdown check, live verify/sync/compare, pipeline entry (`scripts/pipeline.py`), 7 prompts, 2 slash commands, 1 local skill, training docs 01–11, UJ/AC/test-matrix, architecture doc, gap analysis, framework notes, lessons learned.

## Observed state
- Offline gate: `== all demo gates passed ==`; 109 tests; probe 4/4; markdown check 0 problems; suite 16/16; flywheel baseline 2/16 → fixed 16/16; regression faulted 10/16 (6 regressed, exit 1), reverted 16/16 (exit 0).
- Live: Langfuse 16/16 traces, experiment 16/16, calibration rubric 1.0 / live v3 1.0 (synthetic fixture), rubric vs live 32/32 exact.

## Known limitations
- Synthetic data only; real human calibration **NOT VERIFIED**; hosted CI **NOT VERIFIED** (no remote); production windows **NOT VERIFIED**; UI/E2E/video not in scope; live-LLM-driven regression **NOT VERIFIED**.
