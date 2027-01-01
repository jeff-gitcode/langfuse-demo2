# Live Model Probe (OpenCode `hy4-flash`)

Observed 2027-01-01 against `OPENCODE_BASE_URL` (`https://opencode.ai/inference/go/openai/v1`), model `hy4-flash`, session `langfuse-demo2`.

## Connectivity / token budget
- Plain JSON prompt with `max_tokens=2000/4000` → `finish_reason=stop`, valid JSON content; reasoning tokens ≈ 100–154.
- Judge call at `max_tokens=800` → empty content with `finish_reason=length` (reasoning consumed budget). Raised to 3000; prompt v3 adds retry at 3500 then 6500 on empty content.

## Judge prompt iterations
- **v2**: 10-sample calibration exact 0.3333 / within-1 0.5556, 1 empty-content error.
- **v3** (routed intent + explicit anchors + reference answer + retry): exact 0.90 / within-1 0.90, 0 errors.
- After C7 label review + rubric duration rule: live judge exact **1.0**, rubric **1.0** (10 synthetic samples).

## Scenario comparison (`scripts/compare_judges.py`)
- 32 runs (16 baseline + 16 fixed), 0 errors, exact score agreement 100%, pass agreement 100% (baseline 2/2 passed, fixed 16/16).

## Langfuse live verification
- `scripts/verify_langfuse.py` → 16/16 traces confirmed (4 spans + 3 scores each).
- `scripts/sync_langfuse.py` → prompt `hr-admin-judge` v1, dataset `hr-admin-flywheel` 16 items, experiment `fixed-rubric-20270101T094137Z` 16/16 passed.

## NOT VERIFIED
- Full live-judge regression compare (`prepare_regression_demo --judge-mode llm`) not implemented/run.
- Real human-labeled calibration (30–100 real utterances) not run.
- Hosted CI / provider cost accounting / cloud deployment not observed.
