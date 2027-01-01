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
- Judge calibration (English fixture): live prompt v3 exact 0.8667 (26/30), within-1 0.9, 0 errors (residuals C12/C18/C26/C29); rubric vs live judge: baseline exact 87.5% / within-1 100% / pass 100%, fixed exact 100%.
- Live-LLM regression: baseline 16/16, faulted 10/16 (6 regressed, compare exit 1), reverted 16/16 (exit 0).
- Hosted CI: GitHub Actions runs `53133867976` (`651fa0`/`c651fa0`), `53129458947`, `53126872624`, `53125467597` success.

Metric definitions: judge pass = both dimensions ≥ 4 (1–5); samples are 16 synthetic scenarios / 30 synthetic calibration samples (labels model-authored pending human review). Production metrics remain **NOT VERIFIED**.
