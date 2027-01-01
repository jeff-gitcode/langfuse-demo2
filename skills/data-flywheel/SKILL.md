---
name: data-flywheel-regression
description: Use when changing this POC's HR assistant target, adding or editing scenarios, calibrating the LLM-as-Judge, attributing low-score traces, ingesting observed bad cases into regression, or syncing the Langfuse dataset/experiment. Keeps the deterministic offline gate green and evidence honest.
---

# Data Flywheel Regression Skill (repo-local)

Workflow for extending `poc-data-flywheel` without breaking the offline contract.

## 1. Before editing
- Read `docs/build-contract.md`, `docs/test-matrix/traceability.md`, `docs/calibration.md`, and `docs/gap-analysis.md` (open gaps).
- Run the offline gate baseline: `LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh` (expects `== all demo gates passed ==`, 109 tests).
- Keep live layers off: `LANGFUSE_TRACING_ENABLED=0`, `JUDGE_MODE=rubric`; `.env` stays gitignored.

## 2. Change the target or scenarios
- Target pipeline: `src/flywheel/app.py` (`run_target`) — keep `route → slots → retrieve → generate` trace steps.
- Variants/faults: `src/flywheel/config.py::resolve_fixes`, `src/flywheel/faults.py`.
- New scenario: add to `SCENARIOS` in `evals/scenarios.py` (or observed bad case → `scripts/auto_add_regression.py`). Update `docs/traceability.md`, `docs/test-matrix/traceability.md`, and counts in tests:
  - `tests/test_flywheel.py` (baseline failed count, root-cause counts, faulted ids)
  - `tests/test_judge.py` (baseline fail list)
  - `tests/test_attribution.py` (expected root cause)
- Do not leave sample/target-inappropriate strings; keep data synthetic.

## 3. Judge and attribution changes
- Rubric rules: `src/flywheel/judge.py::_faithfulness/_intent_accuracy`. Live judge: `JUDGE_PROMPT` + `JUDGE_PROMPT_VERSION`; bump version when anchors change and push via `scripts/sync_langfuse.py`.
- Calibrate before trusting: update `data/judge_calibration.json` (or a real-label fixture from `data/human_labeling_template.json`); run `scripts/calibrate_judge.py --mode rubric` and `--mode llm`; only change labels with a recorded review note (`docs/calibration.md`).
- Attribution: `src/flywheel/attribution.py::attribute_failure` — evidence + remediation per root cause.

## 4. Flywheel and regression
- Pipeline: `uv run python scripts/pipeline.py --out-dir results/pipeline` (suite → flywheel → fixes → calibration → regression; prints `== pipeline passed ==`).
- Auto intake: `scripts/auto_add_regression.py` accepts a case only when baseline fails and fixed passes; never bypass validation.
- Regression: `baseline`/`faulted`/`reverted` semantics must keep faulted exit 1, reverted exit 0.

## 5. Live evidence (opt-in)
- `LANGFUSE_TRACING_ENABLED=1` + keys: `scripts/verify_langfuse.py` (16/16 traces), `scripts/sync_langfuse.py` (prompt + dataset + experiment), `scripts/compare_judges.py` (rubric vs live).
- Fail-open rule: telemetry/judge errors must not change answers; offline gate must stay green with tracing disabled.

## 6. Finish
- Re-run offline gate; update observed numbers in `README.md`, `docs/evidence.md`, `docs/gate-report.md`, `docs/verification.md`; run `scripts/check_markdown.py`; report only observed results and mark unrun items **NOT VERIFIED**.
