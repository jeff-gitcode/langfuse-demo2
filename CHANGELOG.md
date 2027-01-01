# Changelog

## v0.4.0 (2027-01-01)

### Changed
- Full repository localization from Chinese to English: HR domain fixtures (`data/knowledge/`, `data/archive/`), agent rules/answers (`src/flywheel/`), 16 scenarios + auto-added S16, 30-sample calibration fixture, tests, scripts, docs, README, and evidence snapshots.
- English domain: "employment/income certificate", "R&D Park ↔ Headquarters shuttle", "household registration/guarantee" out-of-scope, "department manager approval / finance review / working days / copies" facts.
- Judge rubric fixes found during localization: policy-phrase claim normalization (space-stripped) and explicit clarify-expected rule (no `?` → intent 2); rubric calibration back to 1.0 on the 30-sample English fixture.
- Live evidence refreshed on the English domain: Langfuse traces 16/16; live judge calibration 0.8667 exact / 0.9 within-1 (0 errors; C12/C18/C26/C29 documented); rubric-vs-LLM baseline 87.5% exact / 100% within-1 / 100% pass, fixed 100%; prompt `hr-admin-judge` v2; experiment `fixed-rubric-20270101T124931Z` 16/16 passed; live-LLM regression baseline 16/16, faulted 10/16 (exit 1), reverted 16/16 (exit 0).
- GitNexus wiki regenerated in English: 10 module pages + overview + curated index under `docs/wiki/` (2 module pages translated from pre-localization pages after the English run failed them).

## v0.3.0 (2027-01-01)

### Added
- `scripts/run_batch_eval.py` — batch-evaluate a JSONL of real utterances with rubric/live judge, attribution, concurrency, and optional labeling-queue export; offline test with a 2-row fixture.
- `scripts/recurrence_report.py` — bad-case/recurrence report over exported snapshots (`--from-export`, `--since/--until`) with optional Langfuse public API mode (`--langfuse`); offline test with before/after snapshots. Sample output: `results/sample/recurrence_flywheel.json`.
- `scripts/opencode_proxy.py` — committed local proxy (session header, Authorization, stream→SSE, `max_tokens` floor/retries) used for GitNexus wiki generation.
- GitNexus wiki completion from a docs-free temp copy: all 11 module pages incl. observability + 13 Other pages + curated index under `docs/wiki/`; markdown 71 files / 0 problems.

## v0.2.0 (2027-01-01)

### Added
- Hosted GitHub repository and CI verification: `https://github.com/jeff-gitcode/langfuse-demo2`; hosted runs `53125467597` (`185c885`), `53126872624` (`252e41a`), `53129458947` (`c233280`), `53133867976` (`c651fa0`) passed (`offline` job: sync, offline tests, one-command gate).
- Opt-in live-LLM regression compare: `scripts/prepare_regression_demo.py --judge-mode rubric|llm [--workers N]`; `scripts/pipeline.py` passes `--judge-mode llm` through to flywheel, calibration, and regression. Offline gate remains exact/rubric.
- Live-judge regression evidence: baseline 16/16, faulted 10/16 (6 regressions → compare exit 1), reverted 16/16 (exit 0) using `JUDGE_MODE=llm`.
- Calibration fixture expanded from 10 to 30 synthetic labeled samples; label reviews fixed C28 (faithfulness 1), C26 (copies conflict), C29 (unknown-intent guard). Rubric agreement 1.0 on 30 samples; live judge 0.9667 (29/30, residual C12).
- `scripts/pipeline.py` single-entry pipeline (`== pipeline passed ==`); adopted `.claude/commands/` + `.opencode/commands/` and `skills/data-flywheel/SKILL.md`.
- Residual specs/probes: `docs/poc-plan.md`, `docs/current-state-spec.md`, `docs/target-state-spec.md`, `docs/implementation-prompt.md`, `docs/runtime-probe.md`, `docs/live-model-probe.md`.
- GitNexus index (783 nodes / 1,178 edges / 20 clusters / 28 flows); 18 generated wiki pages published under `docs/wiki/` with an index; observability page + generator index incomplete (full wiki **NOT VERIFIED**, see evidence §8).
- Markdown checker extended to `prompts/`, `skills/`, `.claude/commands/`, `.opencode/commands/`.
- Template pack updates (`codeflow-demo` `6c72872`, `poc-demo-new` `c68bef2`): pipeline entry, residual specs/commands hygiene, starter markdown checker skips verbatim `docs/pack/` copies.

### Changed
- `scripts/prepare_regression_demo.py` supports judge-driven regression exports with concurrency; default behavior unchanged.
- `docs/gap-analysis.md` statuses updated (G-12 hosted CI closed; live-LLM regression closed); `docs/evidence.md` / `docs/verification.md` / `docs/gate-report.md` refreshed.

## v0.1.0 (2027-01-01)

- Initial Langfuse data-flywheel POC from `poc-demo-new` starter: 16 scenarios, rubric/live judge, attribution, auto regression, prompt calibration, Langfuse traces/scores/prompt/dataset/experiment, gap closure P0–P2, 109 tests, offline gate green, live evidence recorded.
