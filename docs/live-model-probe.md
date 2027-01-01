# Live Model Probe (OpenCode `hy4-flash`)

Observed 2027-01-01 against `OPENCODE_BASE_URL` (`https://opencode.ai/inference/go/openai/v1`), model `hy4-flash`, session `langfuse-demo2`.

## Connectivity / token budget
- Plain JSON prompt with `max_tokens=2000/4000` → `finish_reason=stop`, valid JSON content; reasoning tokens ≈ 100–154.
- Judge call at `max_tokens=800` → empty content with `finish_reason=length` (reasoning consumed budget). Raised to 3000; prompt v3 adds retry at 3500 then 6500 on empty content.

## Judge prompt iterations
- **v2**: 10-sample calibration exact 0.3333 / within-1 0.5556, 1 empty-content error.
- **v3** (routed intent + explicit anchors + reference answer + retry): on 10 samples exact 0.90 / within-1 0.90, 0 errors; after C7 label review: 10/10.
- **Expanded 30-sample fixture** (C11–C30, synthetic): live judge exact **0.9667** (29/30), 0 errors; rubric exact **1.0**. Disagreements: C26/C29 resolved by label review + rubric rules; residual C12 (mixed-direction times; live judge 3 vs rubric/human 5).

## Scenario comparison (`scripts/compare_judges.py`)
- 32 runs (16 baseline + 16 fixed), 0 errors, exact score agreement 100%, pass agreement 100% (baseline 2/2 passed, fixed 16/16).

## Langfuse live verification
- `scripts/verify_langfuse.py` → 16/16 traces confirmed (4 spans + 3 scores each).
- `scripts/sync_langfuse.py` → prompt `hr-admin-judge` v1, dataset `hr-admin-flywheel` 16 items, experiment `fixed-rubric-20270101T094137Z` 16/16 passed.

## Live-LLM regression compare
- `uv run python scripts/prepare_regression_demo.py --judge-mode llm --workers 4 --out-dir results/live/regression-llm`
- Observed: baseline 16/16, faulted 10/16 (S1, S2, S6, S11, S15, S16 fail), reverted 16/16; compare faulted exit 1, reverted exit 0.

## NOT VERIFIED
- Real human-labeled calibration (30–100 real utterances) not run; 30 labels are synthetic/model-authored.
- Provider cost accounting / cloud deployment not observed; GitNexus wiki generation blocked on reasoning-model streaming.
