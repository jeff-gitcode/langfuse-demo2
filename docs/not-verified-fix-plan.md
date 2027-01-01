# Gap Fix Plan — Remaining NOT VERIFIED Items

- **Date:** 2027-01-01
- **Method:** `jeff-explore-code-skill` workflow via installed CLI fallbacks: `codegraph status/explore` (index: 45 files / 436 nodes / 912 edges), `gitnexus impact/context/query` (index at planning time: 783 nodes / 1,178 edges / 20 clusters / 28 flows; refreshed after English localization: 1,301 / 1,761 / 26 / 31), `git blame`, `gh pr list`, plus direct doc/source reads. **NOT VERIFIED at planning time:** `codegraph_explore` MCP tool exposure (see NV-5).
- **Inputs:** `docs/10-limits.md`, `docs/evidence.md` §10, `docs/checklist`, `docs/gap-analysis.md`, `docs/calibration.md`.
- **Goal:** convert each remaining **NOT VERIFIED** claim into either (a) observed evidence, (b) a reclassified verified-empty / not-applicable statement, or (c) an externally blocked item with a concrete intake + acceptance contract.

## 0. Verified while producing this plan (reclassification first)

| Former claim | Evidence observed now | New status |
|---|---|---|
| GitHub PR metadata NOT VERIFIED | `gh pr list -R jeff-gitcode/langfuse-demo2 --state all --json number,title` → `[]`, exit 0 | **Verified empty** (no PRs exist) |
| `git blame` NOT VERIFIED | `git blame -L 1,3 -- src/flywheel/judge.py` → `^7074328 (flywheel-poc 2027-01-01 …)` | **Verified available** |
| GitNexus graph evidence NOT VERIFIED | `gitnexus impact judge_output` → `impactedCount: 0, risk: UNKNOWN`; `gitnexus context run_target` → `found`, `src/flywheel/app.py:44-260`, `epistemic: exact`; `gitnexus query "judge calibration flywheel"` → processes list; `gitnexus list` → 6 indexed repos | **Verified per-repo**; "cross-repo query" is not a GitNexus command (repos are indexed/queried separately) → **not applicable** |
| `codegraph` CLI fallback NOT VERIFIED | `codegraph status .` up-to-date; `codegraph explore … -p .` returns call paths | **Verified CLI**; only the MCP tool exposure remains open (NV-5) |

## 1. Inventory of truly remaining NOT VERIFIED items

| ID | Item | Source evidence | Type | Owner | Effort | Priority |
|---|---|---|---|---|---|---|
| NV-1 | Real 30–100 human-labeled judge calibration | `docs/calibration.md:51`, `docs/evidence.md:150`, `README.md:153` | External data (labels) | user + agent | S–M after data | P0 (value) |
| NV-2 | 300 real-utterance evaluation (production definition) | `docs/input-requirements.md:50`, `docs/09-evidence.md:21` | **Tooling DONE (v0.3.0)** — `scripts/run_batch_eval.py` + offline test; awaits real utterances | user (data) | M | P1 |
| NV-3 | Production two-week windows / bad-case recurrence | `docs/evidence.md:151`, `README.md:153` | **Tooling DONE (v0.3.0)** — `scripts/recurrence_report.py` + offline test + sample; awaits deployed traffic | user (deploy) + agent | M + 2 weeks | P2 |
| NV-4 | Full GitNexus wiki run (observability module page + generator index) | `docs/wiki/README.md:6`, `docs/evidence.md:141`, `docs/gap-analysis.md:45` | Local tooling | agent | M (~15 min runtime) | P1 |
| NV-5 | `codegraph_explore` MCP tool not exposed in harness | `docs/system-architecture.md:3`, `docs/gap-analysis.md:7` | Environment/editor configuration | user (editor restart) / agent (config) | S | P1 |
| SC-* | Stale NOT VERIFIED claims in docs after P3 (listed §2) | `docs/10-limits.md:12`, `docs/11-quality-checklist.md:20-21`, `docs/build-contract.md:58`, `docs/system-architecture.md:112-119`, `docs/framework-notes.md:38` | Doc correction | agent | XS | P0 (applied now) |

## 2. Stale claim cleanups applied with this plan

| ID | File:line | Old claim | Correct status |
|---|---|---|---|
| SC-1 | `docs/10-limits.md:12` | live-judge regression NOT VERIFIED | Verified via opt-in `--judge-mode llm` (baseline 16/16, faulted 10/16, reverted 16/16; compare exits 1/0) |
| SC-2 | `docs/11-quality-checklist.md:20` | remote + hosted CI NOT VERIFIED | Verified: `jeff-gitcode/langfuse-demo2`, runs `53125467597`, `53126872624`, `53129458947` success |
| SC-3 | `docs/build-contract.md:58` | Hosted CI skeleton only | Verified hosted workflow with observed runs |
| SC-4 | `docs/system-architecture.md:112-119` | CI/git context stale ("no remote; hosted NOT VERIFIED") | Remote + hosted runs recorded; commits updated |
| SC-5 | `docs/framework-notes.md:38`, `docs/gap-analysis.md:7` | gitnexus/PR/blame NOT VERIFIED | PR empty verified, blame verified, GitNexus per-repo verified; wiki partial (NV-4), MCP open (NV-5) |

## 3. Fix plans

### NV-1 — Real human-labeled judge calibration (30–100 samples)

**Blocked by:** access to real employee utterances and a human labeler; no code blocker.
**Acceptance (definition of done):**
- A fixture file `data/human_labeled_real.json` in `data/human_labeling_template.json` shape, ≥30 labeled rows with `labeler`/`labeled_at`/`notes`.
- `uv run python scripts/calibrate_judge.py --mode rubric --fixture data/human_labeled_real.json --out results/human/calibration_rubric.json` and `--mode llm --out results/human/calibration_llm.json` exit 0.
- Report exact and within-1 agreement, sample source, definition, window, boundary in `docs/evidence.md` and `docs/calibration.md`; update `docs/gap-analysis.md` / `docs/10-limits.md`.
**Steps:**
1. Collect 30–100 anonymized real queries (HR ticket/IM export or observed demo sessions). Store only synthetic/redacted text; no PII.
2. Run them through the fixed agent and export a queue (existing helper works for scenario runs; for ad-hoc utterances write `data/human_utterances.json` then use `scripts/export_labeling_queue.py` after adding an `--input` path, or fill template rows directly with `actual_intent`/`actual_output`/`retrieval_context`).
3. Two independent humans label `faithfulness` and `intent_accuracy` 1–5 using `docs/calibration.md` anchors, blind to judge output.
4. Compare labels, resolve disagreements with a recorded note (never silently edit labels).
5. Run both calibration modes. Threshold for acceptance: exact ≥ 0.80 (initial) and within-1 ≥ 0.90; report exact value honestly even if below.
6. If agreement is low: revise anchors and bump `JUDGE_PROMPT_VERSION` (`src/flywheel/judge.py:13`, currently `v3` → `v4`), push prompt via `scripts/sync_langfuse.py`, re-measure. Keep `data/judge_calibration.json` (synthetic) as regression fixture.
**Risks:** class imbalance (mostly bus/proof happy paths); include boundary/refusal utterances; label drift.

### NV-2 — 300 real-utterance evaluation (production definition)

**Blocked by:** the 300 real utterances (can overlap NV-1) + a batch runner script.
**Acceptance:**
- New `scripts/run_batch_eval.py --input <jsonl> --variant fixed --judge-mode rubric|llm --workers 4 --out results/batch/eval.json` (offline-testable with a fixture, concurrency like `prepare_regression_demo.py --judge-mode llm`).
- Report states sample range (N real utterances), metric definition (exact/within-1, pass rate, avg scores), before/after or baseline/fixed where applicable, statistical window, boundary (e.g. "excluding household registration/guarantee consultations" if excluded).
**Steps:**
1. [DONE v0.3.0] Added `scripts/run_batch_eval.py` + offline fixture test (`tests/test_tooling.py::test_run_batch_eval_rubric`).
2. Run on 300 real utterances (or the subset available, e.g. 50, labelled as partial) with rubric and optionally live judge.
3. Add result summary to `docs/evidence.md` and refresh `README.md` production-definition line.
**Effort:** M; script built and tested; only data remains.

### NV-3 — Production two-week windows / bad-case recurrence

**Blocked by:** production deployment with tracing enabled over ≥2 weeks.
**Acceptance:**
- New `scripts/recurrence_report.py --since <date> --until <date> --langfuse` (or `--from-export`) computing: traces total, bad-case rate (judge score < threshold), root-cause counts, recurrence rate for fixed case types across the window, using Langfuse public API (`/api/public/traces` + scores) or exported JSON.
- Two-week report with definitions in `docs/evidence.md`; windows and traffic source recorded; NOT VERIFIED remains until real traffic exists.
**Steps:**
1. [DONE v0.3.0] Built `scripts/recurrence_report.py` (`--from-export` + `--langfuse`) with offline fixture test; sample `results/sample/recurrence_flywheel.json`.
2. Deploy/turn on `LANGFUSE_TRACING_ENABLED=1` for the POC target (or a staging shadow); ensure sessions/user IDs pseudonymized.
3. Collect two weeks; run report; update `docs/evidence.md` §10 and `docs/10-limits.md`.
**Effort:** script done; 2-week data window remains.

### NV-4 — Finish GitNexus wiki (observability page + generator index)

**Root cause (observed):** `gitnexus wiki` walks every docs markdown file under the "Other" module (repo has 54 `docs/*.md` + 19 wiki pages → ~40 "Other" pages at 1–2 min each with `hy4-flash` reasoning model). The 8 core module pages rendered; `observability-and-langfuse-integration.md` and the index were not reached before the run was stopped. Proxy requirements discovered: `x-opencode-session` + `Authorization`, and stream→non-stream with `max_tokens >= 6000`.
**Acceptance:**
- `docs/wiki/` contains all 10 module pages (incl. `observability-and-langfuse-integration.md`) plus a generator index (or our index explicitly linked from `docs/wiki/README.md`); `scripts/check_markdown.py` → 0 problems; `docs/gap-analysis.md` G-10 → CLOSED; evidence §8 updated.
**Steps:**
1. [DONE v0.3.0] Committed proxy as `scripts/opencode_proxy.py`.
2. [DONE] Generated module pages from a docs-free git-initialised temp copy (`/tmp/wiki-repo`, `gitnexus analyze` + `gitnexus wiki --concurrency 4`).
3. [DONE] Copied new module page(s) into `docs/wiki/` and refreshed `docs/wiki/README.md` (10 module pages + index + 10 existing Other pages); markdown check validated.
4. [DONE] G-10 closed; evidence updated.
**Fallback:** if the temp-copy run fails, keep current 18 pages and mark G-10 partial/NOT VERIFIED with the observed reason.

### NV-5 — Expose `codegraph_explore` MCP tool

**Root cause:** `codegraph` CLI is installed and indexed, but no MCP server entry exists for the agent harness. `codegraph install --print-config claude` returns the snippet (`command: codegraph`, `args: ["serve","--mcp"]`, `alwaysLoad: true`) for `/home/jeffl/.claude.json`.
**Acceptance:** `codegraph_explore` appears as an MCP tool in the harness and a query is recorded in `docs/system-architecture.md`; if the harness cannot load MCP, keep CLI fallback and mark the MCP line NOT VERIFIED with that reason.
**Steps:**
1. Run `codegraph install -t claude,opencode --location global -y` (or `--print-config <agent>` and add manually); confirm config file content.
2. Restart the editor/harness; verify tool listing; run one `codegraph_explore` query and record output summary.
3. Update `docs/system-architecture.md:3-4`, `docs/gap-analysis.md:7`, `docs/framework-notes.md` accordingly.
**Note:** this changes user-level editor config — requires user confirmation/restart.

## 4. Sequencing and exit criteria

| Order | Items | Exit gate |
|---|---|---|
| 0 (now) | SC-1…SC-5 doc corrections | Markdown check 0 problems; no stale NOT VERIFIED claims for verified work |
| 1 | NV-4 (wiki), NV-5 (MCP config — user action) | G-10 closed or fallback recorded; MCP query observed or environment limitation recorded |
| 2 | NV-2 batch runner script + offline test (can be built before data) | `run_batch_eval.py` tested on fixture; 300-utterance run waits on data |
| 3 | NV-1 real labels (needs data) | Calibration report with real labels + updated prompt version if needed |
| 4 | NV-3 production windows (needs deployment + 2 weeks) | Recurrence report over two weeks with definitions; update limits |

**External blockers(need user):** real utterances for NV-1/NV-2 (with redaction), production deployment/traffic and 2-week window for NV-3, editor restart / MCP allow for NV-5.

**NOT VERIFIED at plan time:** `codegraph_explore` MCP availability, all NV-1/NV-2/NV-3 data-dependent outcomes, and full wiki run (NV-4).
