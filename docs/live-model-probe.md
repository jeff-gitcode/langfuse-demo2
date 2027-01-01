# Live Model Probe (OpenCode `hy4-flash`)

Observed 2027-01-01 against `OPENCODE_BASE_URL` (`https://opencode.ai/inference/go/openai/v1`), model `hy4-flash`, session `langfuse-demo2`.

## Connectivity / token budget
- Plain JSON prompt with `max_tokens=2000/4000` → `finish_reason=stop`, valid JSON content; reasoning tokens ≈ 100–154.
- Judge call at `max_tokens=800` → empty content with `finish_reason=length` (reasoning consumed budget). Raised to 3000; prompt v3 adds retry at 3500 then 6500 on empty content.

## Judge prompt iterations
- **v2**: 10-sample calibration exact 0.3333 / within-1 0.5556, 1 empty-content error.
- **v3** (routed intent + explicit anchors + reference answer + retry): on 10 samples exact 0.90 / within-1 0.90, 0 errors; after C7 label review: 10/10.
- **Expanded 30-sample fixture** (C11–C30, synthetic, English): live judge exact **0.8667** (26/30), within-1 0.9, 0 errors; rubric exact **1.0**. Disagreements documented: C12 (mixed-direction times 3 vs 5), C18 (severity 1 vs 2), C26 (contradiction vs partial 1 vs 3), C29 (off-topic claim anchor loophole 5 vs 1).

## Scenario comparison (`scripts/compare_judges.py`)
- 32 runs (16 baseline + 16 fixed), 0 errors: baseline exact 87.5% / within-1 100% / pass 100% (2 vs 2); fixed exact 100% / within-1 100% / pass 100% (16 vs 16).

## Langfuse live verification
- `scripts/verify_langfuse.py` → 16/16 traces confirmed (4 spans + 3 scores each).
- `scripts/sync_langfuse.py` → prompt `hr-admin-judge` **v2**, dataset `hr-admin-flywheel` 16 items, experiment `fixed-rubric-20270101T124931Z` (`e24691bac907ca21`) 16/16 passed.

## Live-LLM regression compare
- `uv run python scripts/prepare_regression_demo.py --judge-mode llm --workers 4 --out-dir results/live/regression-llm`
- Observed: baseline 16/16, faulted 10/16 (S1, S2, S6, S11, S15, S16 fail), reverted 16/16; compare faulted exit 1, reverted exit 0.

## NOT VERIFIED
- Real human-labeled calibration (30–100 real utterances) not run; 30 labels are synthetic/model-authored.
- Provider cost accounting / cloud deployment not observed; GitNexus wiki generation blocked on reasoning-model streaming.
