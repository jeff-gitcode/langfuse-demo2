# 09 — Evidence

Observed results live in [evidence.md](evidence.md), [gate-report.md](gate-report.md), and [verification.md](verification.md); small artifacts are committed under `results/sample/`.

## Latest observed offline gate (2027-01-01)

- `108 passed`; probe 4/4; markdown check 27 files / 3 pack copies skipped / 0 problems.
- Scenario suite: 16/16 (fixed). Flywheel: baseline 2/16 → fixed 16/16; 14 bad cases across 4 root causes; recurrence 0%.
- Fix proposals: 14 cases grouped by root cause; 0 new regression candidates.
- Calibration (rubric): exact 1.0, within-1 1.0 on 30 synthetic labeled samples.
- Regression demo: baseline 16/16, faulted 10/16 (6 regressed → exit 1), reverted 16/16 (exit 0).

## Optional live evidence (separate runs)

- Langfuse traces: 16/16 confirmed (4 spans + 3 scores each).
- Langfuse prompt/dataset/experiment: prompt `hr-admin-judge` v1; dataset 16 items; experiment `fixed-rubric-…` 16/16 passed.
- Judge calibration: live prompt v3 exact 0.9667 (29/30; residual C12); rubric vs live judge 32/32 exact, pass agreement 1.0.
- Live-LLM regression: baseline 16/16, faulted 10/16 (6 regressed, compare exit 1), reverted 16/16 (exit 0).
- Hosted CI: GitHub Actions run `53125467597` on `185c885` success (`offline` job).

Metric 口径: judge pass = both dimensions ≥ 4 (1–5); samples are 16 synthetic scenarios / 30 synthetic calibration samples (labels model-authored pending human review). Production metrics remain **NOT VERIFIED**.
