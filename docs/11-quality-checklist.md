# 11 — Quality Checklist

Status as of 2027-01-01 (observed local runs; details in [evidence.md](evidence.md), [verification.md](verification.md)).

- [x] Git baseline and clean commits (`7074328` → P1 commits); working tree clean.
- [x] `AGENTS.md` and `CLAUDE.md` present and repo-specific.
- [x] Step 0 docs: [input-requirements.md](input-requirements.md), [build-contract.md](build-contract.md), [traceability.md](traceability.md).
- [x] System architecture generated via `jeff-explore-code-skill` workflow (codegraph CLI): [system-architecture.md](system-architecture.md).
- [x] User journeys, acceptance criteria, test matrix: [user-journeys/README.md](user-journeys/README.md), [acceptance-criteria/README.md](acceptance-criteria/README.md), [test-matrix/traceability.md](test-matrix/traceability.md).
- [x] Every in-scope requirement FR-01…FR-22 maps to scenarios/tests/evidence.
- [x] Offline tests exit 0 (`108 passed`); probe 4/4; markdown check 0 problems.
- [x] One-command gate exits 0 with exact marker `== all demo gates passed ==`.
- [x] Regression compare exits 1 on faulted and 0 on reverted.
- [x] Judge calibration measured (rubric 1.0 / live v3 0.8667 exact, 0.9 within-1 on 30 synthetic English samples; residuals C12/C18/C26/C29); protocol + real-label template exist ([calibration.md](calibration.md)); real labels NOT VERIFIED.
- [x] Root-cause attribution + fix proposals + validated auto-regression intake exist.
- [x] Optional live evidence observed: Langfuse traces 16/16, prompt v2, dataset 16, experiment 16/16; rubric vs live judge baseline 87.5% exact / 100% within-1 / 100% pass, fixed 100%.
- [x] Evidence retention policy recorded; small snapshots committed under `results/sample/`, generated outputs ignored.
- [x] Prompts adopted (7 files under `prompts/`), pack copies under `docs/pack/`, links validated.
- [x] Training docs 01–11, framework notes, lessons learned, experience notes present.
- [x] GitNexus wiki regenerated in English (10 module pages + overview + curated index) under `docs/wiki/`; batch-eval + recurrence tooling implemented + tested.
- [x] Remote + hosted CI verified — `jeff-gitcode/langfuse-demo2`; runs `53125467597`, `53126872624`, `53129458947` success.
- [ ] Real human calibration / 300 real utterances — **NOT VERIFIED**.
- [ ] UI/E2E/Allure/video layers — recorded not applicable for this backend POC.
