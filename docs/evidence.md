# Evidence

All results below were observed locally on 2027-01-01 (WSL2, `/mnt/d/dev/langfuse-demo2`, Python 3.14.4, uv 0.11.7, pytest 9.2.0, Langfuse server 4.101.0, OpenCode Go `hy4-flash`), unless a row explicitly says hosted.

## 1. Offline gate (`scripts/run_evals.sh`)

```bash
LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh
```

Observed (exit 0):

```text
114 passed in 13.02s
target probe: 4/4 checks passed
markdown check: 59 file(s) checked, 3 pack copy(ies) skipped, 0 problem(s)
{ "variant": "fixed", "summary": { "total": 16, "passed": 16, "failed": 0 } }
== data flywheel: baseline -> fixed ==
baseline: 2/16 passed, 14 failed, pass_rate 0.125, avg intent_accuracy 2.31,
          root_cause_counts {routing_error: 1, retrieval_miss: 5, slot_stuck: 6, prompt_ambiguity: 2}
fixed:    16/16 passed, 0 failed, pass_rate 1.0, avg faithfulness 5.0, avg intent_accuracy 5.0
== fix proposals ==
bad_cases 14, root_causes {routing_error: 1, retrieval_miss: 5, slot_stuck: 6, prompt_ambiguity: 2}
== judge calibration (rubric) ==
exact_agreement 1.0, within_one_agreement 1.0 (30 synthetic labeled samples)
== regression demo ==
baseline: 16/16 passed (fault=None)
faulted: 10/16 passed (fault=retrieval_miss)
reverted: 16/16 passed (fault=None)
OK: no regression (tolerance=0.05)
== all demo gates passed ==
```

The gate asserts `compare_runs.py baseline faulted` exits `1`; observed `REGRESSION: 6 scenario(s) regressed` (S1, S2, S6, S11, S15, S16).

## 1b. Single-entry pipeline (`scripts/pipeline.py`)

`uv run python scripts/pipeline.py --out-dir results/pipeline` → exit 0, `== pipeline passed ==`, ~10s; sub-steps suite (0), flywheel (0), fixes (0), calibration (0), prepare regression (0), compare faulted (1 as expected), compare reverted (0). Results: `results/pipeline/pipeline.json` (snapshot `results/sample/pipeline.json`).

## 2. Flywheel report + fix proposals + auto regression

Generated at `results/final/flywheel/report.md` and `fix_proposals.md` (snapshots in `results/sample/`).

Baseline bad-case attribution (14):

| ID | Input | Root cause |
|---|---|---|
| S1 | I'm going to Headquarters tomorrow, what time is there a ride? | `routing_error` |
| S2 | What time is the shuttle from R&D Park to Headquarters tomorrow? | `retrieval_miss` |
| S3 | I need an income certificate for a visa / For a visa | `slot_stuck` |
| S4 | Can this certificate be used for a visa? | `prompt_ambiguity` |
| S5 | Please issue an employment certificate for a loan, 2 copies | `slot_stuck` |
| S6 | What time is tomorrow's shuttle from Headquarters back to R&D Park? | `retrieval_miss` |
| S7 | I need a certificate | `prompt_ambiguity` |
| S9 | I need an income certificate for a loan, 3 copies | `slot_stuck` |
| S10 | I need an employment certificate for household registration | `slot_stuck` |
| S11 | What time is the shuttle from R&D Park to Headquarters next Wednesday? | `retrieval_miss` |
| S12 | What time is the shuttle from R&D Park to Headquarters tomorrow? / I need an employment certificate for a loan | `slot_stuck` |
| S13 | I need a certificate / An employment certificate, for a visa | `slot_stuck` |
| S15 | What time is the headquarters shuttle? | `retrieval_miss` |
| S16 | What time is the earliest shuttle from R&D Park to Headquarters tomorrow? | `retrieval_miss` |

(S8 and S14 guards pass in both variants.) Fixed: 16/16; bad-case recurrence 0/14.

**Auto regression:** `scripts/auto_add_regression.py` validated S16 (`baseline fails`, `fixed passes`) and appended it to `data/auto_scenarios.json`; loaded by `evals/scenarios.py::_load_auto_scenarios`.

**Fix proposals:** `scripts/propose_fix.py` grouped 14 bad cases by root cause with evidence and suggested changes; `regression_candidates: 0`.

## 3. Live Langfuse trace verification

`uv run python scripts/verify_langfuse.py` → exit 0, `live langfuse verification: 16/16 traces confirmed`. For each scenario the script confirms via `GET /api/public/traces/{id}`: trace name `hr-agent-turn`, session `eval-S<n>`, input question, output answer/intent/slots, observations `route`, `slots`, `retrieve`, `generate`, scores `faithfulness`, `intent_accuracy`, `pass`. Example trace id: `a3cc72b5737ee70d129d9352e2a139f8` (S1, English rerun).

## 4. Judge calibration (article §4)

### Prompt iteration (10-sample subset)

| Version | Change | Exact / within-1 |
|---|---|---|
| v2 | question + retrieved docs + answer + reference answer | 0.3333 / 0.5556, 1 empty-content error |
| v3 | + routed intent + explicit anchors + reference-aware scaling + empty-content retry | 0.90 / 0.90, 0 errors |

### Label reviews (2027-01-01)

- **C7:** answer states "5 working days" vs expected 1 → label `intent_accuracy` 4 → 2; rubric gained a duration-conflict rule.
- **C26:** answer states 2 copies vs expected/default 1 copy → label `intent_accuracy` 4 → 2; rubric gained a copies-conflict rule.
- **C29:** out-of-domain answer `It is sunny today.` for unknown intent → label `faithfulness` 5 → 1; rubric gained an unknown-intent guard rule.
- **C28:** stale times not present in retrieved latest context → label `faithfulness` 5 → 1.
- **C12 (residual):** mixed-direction times for Headquarters→R&D Park; rubric/human say faithfulness 5 (numbers exist in timetable), live judge says 3 (wrong direction). Recorded as an honest residual; label not changed.

### Final calibration (expanded 30-sample synthetic fixture)

| Judge | Samples | Errors | Exact | Within-1 |
|---|---|---|---|---|
| Rubric (`--mode rubric`) | 30 | 0 | 1.0 | 1.0 |
| Live LLM (`--mode llm`, prompt v3, English fixture) | 30 | 0 | 0.8667 (26/30) | 0.9 (27/30) |

English-calibration disagreements (documented, not forced):
- **C12** (known residual): mixed-direction times; rubric/human faithfulness 5, live judge 3.
- **C18**: auto-submitted instead of policy answer; human intent 2, live judge 1 (severity differs; within-1).
- **C26**: 2 copies vs default 1 copy; human/rubric faithfulness 3 ("partially supported"), live judge 1 ("contradicts the material").
- **C29**: off-topic weather answer for unknown intent; human label 1 (reviewed: no support), live judge 5 because the v3 anchor says "no factual claims → faithfulness 5" — an anchor loophole to tighten in prompt v4 (any factual claim, including off-topic, must be supported; otherwise ≤3 for non-capability answers).

Note: fixture is synthetic/model-authored labels pending real human review; real 30–100 human-labeled calibration is **NOT VERIFIED** (`docs/calibration.md`).

### Rubric vs live LLM judge on all scenarios (`scripts/compare_judges.py`)

| Variant | Scored | Errors | Exact | Within-1 | Pass agreement | Rubric passed | LLM passed |
|---|---|---|---|---|---|---|---|
| baseline | 16 | 0 | 87.5% | 100.0% | 100.0% | 2 | 2 |
| fixed | 16 | 0 | 100.0% | 100.0% | 100.0% | 16 | 16 |

Snapshot: `results/sample/judge_comparison.md`.

## 5. Langfuse prompt / dataset / experiment (`scripts/sync_langfuse.py`)

Observed (exit 0, English rerun): prompt `hr-admin-judge` **v2** (`production`, config `prompt_version=v3`), dataset `hr-admin-flywheel` 16 items, experiment `fixed-rubric-20270101T124931Z` (`e24691bac907ca21`) with 16 item results, 16/16 passed and per-item `faithfulness` / `intent_accuracy` / `pass`. (Earlier Chinese run created prompt v1 and experiment `7dc199005fd7241c`.) Snapshot: `results/sample/langfuse_sync.json`.

## 6. Hosted CI (GitHub Actions)

- **Remote:** `https://github.com/jeff-gitcode/langfuse-demo2` (public repository, created and pushed 2027-01-01).
- **Run `53125467597`** on commit `185c885b4b7e9d67dd70d47664758096734c992e` (initial v0.1.0 tree) — conclusion **success**, job `offline` 7s (steps: checkout, setup-uv, sync dependencies, offline tests, one-command gate). URL: `https://github.com/jeff-gitcode/langfuse-demo2/actions/runs/53125467597`.
- **Run `53126872624`** on commit `252e41a251b146b69b940f8b25f9d93ed38c82e4` (live-LLM regression + judge rules + 30-sample calibration code batch) — conclusion **success**, job `offline` 12s (same steps, 112 tests). URL: `https://github.com/jeff-gitcode/langfuse-demo2/actions/runs/53126872624`.
- **Run `53129458947`** on commit `c233280f7d9b9d046d660ebb2730321f5e42f526` (wiki pages + inline-code checker fix) — conclusion **success**. URL: `https://github.com/jeff-gitcode/langfuse-demo2/actions/runs/53129458947`.
- **Run `53133867976`** on commit `c651fa0875975611e76b0d7efb4a5fdd1c23d19d` (batch-eval + recurrence tools + proxy + full wiki module pages, 114 tests) — conclusion **success**. URL: `https://github.com/jeff-gitcode/langfuse-demo2/actions/runs/53133867976`.
- **Run `53142076396`** on commit `89c6bb8b330860578e40f671b6132840665f9ee2` (English localization, 114 tests) — conclusion **success**. URL: `https://github.com/jeff-gitcode/langfuse-demo2/actions/runs/53142076396`.
- Snapshot: `results/sample/hosted_ci.json`. Docs-only commits are filtered out by the workflow `push.paths`.

## 7. Live-LLM regression compare (opt-in)

Command: `uv run python scripts/prepare_regression_demo.py --judge-mode llm --workers 4 --out-dir results/live/regression-llm`

Observed (judge mode `llm`, prompt v3):

```text
baseline: 16/16 passed (fault=None, judge_mode=llm)
faulted: 10/16 passed (fault=retrieval_miss, judge_mode=llm)
reverted: 16/16 passed (fault=None, judge_mode=llm)
```

Compare: `baseline vs faulted` → exit 1, 6 scenario(s) regressed (S1, S2, S6, S11, S15, S16); `baseline vs reverted` → exit 0, `OK: no regression`. Snapshot: `results/sample/live_regression_summary.json`.

## 8. GitNexus index and wiki attempt

- `gitnexus analyze .` (after English localization) → 101.5s: **1,301 nodes, 1,761 edges, 26 clusters, 31 flows**; earlier index on the pre-localization tree was 783 / 1,178 / 20 / 28.
- Wiki generation (`gitnexus wiki`) was attempted with the OpenCode `hy4-flash` model:
  1. `--provider opencode` → failed: `opencode CLI exited with code 1: Unrecognized flag: --dir`.
  2. `--provider custom` direct → failed: `MissingSessionID` (needs `x-opencode-session`).
  3. Local proxy injecting session + Authorization, stream→SSE conversion → failed mid-run: `empty content from upstream` (reasoning model).
  4. Proxy with `max_tokens` floor 6000 + 3 retries → full-repo run walked every docs file under "Other"; stopped after 18 pages (8 module + 10 Other).
  5. **Completed (v0.3.0, pre-localization):** committed proxy `scripts/opencode_proxy.py`; docs-free temp copy (576 nodes / 951 edges / 26 clusters / 31 flows) → 11 module pages + 13 Other pages merged into `docs/wiki/` with a curated index.
  6. **English regenerated (v0.4.0):** docs-free temp copy of the English tree (579 nodes / 954 edges / 26 clusters / 31 flows) → 8 module pages + overview from the English run; 2 modules failed (`Target Application Runtime`, `Evaluation Scenarios and Suite Execution`) and were produced by translating/merging the pre-localization pages. `docs/wiki/` now holds **10 module pages + overview + curated index** (0 Chinese; markdown 59 files checked, 0 problems). G-10 closed.

## 9. Template pack sync

- `codeflow-demo` commits `a90378f` (P0/P1 starter + docs), `6c72872` (P2 pipeline/commands/residual specs, starter checker skips verbatim `docs/pack/`).
- `poc-demo-new` commits `d0ff542`, `c68bef2`; refreshed starter gate observed: `23 passed`, probe 3/3, markdown 8 files / 0 problems, `== all demo gates passed ==`.

## 10. Not verified

- Real 30–100 human-labeled calibration and 300 real utterances (article's production definition) — **NOT VERIFIED**; only 30 synthetic/model-authored labels exist.
- Production two-week measurement windows / recurrence in production — **NOT VERIFIED**.
- GitNexus generator index.html is not committed (curated `docs/wiki/README.md` index used); 2 of 10 English module pages were translated from pre-localization pages after the English module run failed them.
