# Experience Notes — Session Retrospective (2027-01-01)

- **Scope:** one extended build session starting from the `poc-demo-new` starter and ending at `v0.4.0` (English-localized Langfuse data-flywheel POC).
- **Observed final state:** offline gate green — 114 tests, probe 4/4, markdown 58 files / 0 problems, suite 16/16, flywheel baseline 2/16 → fixed 16/16, rubric calibration 1.0, regression faulted exit 1 / reverted exit 0; live Langfuse 16/16 traces, prompt `hr-admin-judge` v2, dataset 16 items, experiment 16/16; live judge calibration 0.8667 exact / 0.9 within-1 (English fixture); live-LLM regression 16/16 / 10/16 / 16/16; hosted CI runs green (`53142076396` on `89c6bb8` etc.).
- **Version path:** `v0.1.0` initial flywheel POC → `v0.2.0` hosted CI + live-LLM regression + 30-sample calibration → `v0.3.0` batch-eval/recurrence tooling + complete wiki → `v0.4.0` full English localization.

## What went well

- The starter contract (adapter seam, scenarios/checks/runner, one-command gate, regression compare, evidence docs) carried through every extension without rewrites.
- Separating deterministic offline rubric/judge from opt-in live Langfuse/OpenCode layers kept the gate fast and reliable while still producing real platform evidence.
- The article's four root causes mapped cleanly to baseline/fixed variants and faults, making attribution, fix proposals, and auto-regression concrete rather than theoretical.
- Codegraph/GitNexus CLI fallbacks worked when the `jeff-explore-code-skill` MCP was unavailable, and hosted CI verification closed the publication loop.

## Lessons learned

1. **Scaffolding is not contract-complete.** Copying the starter and building the domain is only Phase 2–4; the pack's later artifacts (architecture via `jeff-explore-code-skill`, UJ/AC/test matrix, training docs 01–11, prompt adoption, AGENTS/CLAUDE depth, markdown validation) were initially missing and only surfaced by a `/gap` comparison against the reference repo. Run the `/gap` + `/plan` pass early, not at the end.
2. **Fix improvements upstream in the pack, not in the materialized starter.** `poc-demo-new` is a copy of `codeflow-demo/template/starter`; direct edits drift. Edit the canonical pack, run `scripts/sync_plugin_template.py`, then refresh `poc-demo-new`.
3. **Process order matters.** The build prompt asks for a git baseline commit before implementation; committing only after the first working version left history/evidence drift. Initialize git and commit the scaffold first.
4. **Judge calibration is an iterative loop, not a config value.** Prompt v2 scored 0.33, v3 reached 0.90; label reviews (C7 duration, C26 copies, C28 stale facts, C29 unknown-intent guard) and rubric rules brought the Chinese fixture to 1.0. Never force labels to match the judge — record label reviews and prompt versions. After English localization the live judge dropped to 0.8667 and exposed a remaining anchor loophole (C29 off-topic answer scores 5 under "no factual claims → 5") → next prompt v4 should require any factual claim, including off-topic, to be supported.
5. **Keep synthetic labels clearly distinct from real human labels.** The 30-sample fixture is model-authored; real 30–100 human-labeled calibration and 300 real utterances remain **NOT VERIFIED** and need external data. Tooling (`export_labeling_queue.py`, `run_batch_eval.py`, `recurrence_report.py`) is ready so data intake is the only blocker.
6. **Auto-regression needs a validation gate.** Accepting observed bad cases only when baseline fails and fixed passes (`auto_add_regression.py`) prevents test-set pollution; S16 was added this way.
7. **Live-LLM regression is feasible but must stay opt-in.** `prepare_regression_demo.py --judge-mode llm --workers 4` ran ~48 model calls for baseline/faulted/reverted and reproduced the same 6 regressions; the offline gate remains exact/rubric based.
8. **Distinguish unavailable tools from empty results.** `gh pr list` → `[]` meant "no PRs exist" (verified empty), `git blame` worked locally, GitNexus `impact/context/query` worked per repo; only `codegraph_explore` MCP exposure was truly unavailable (needs `codegraph install` + harness restart). Record each category differently in evidence.
9. **GitNexus wiki needs operational workarounds.** It requires a git repo (temp copies need `git init`), the reasoning model needs a proxy for `x-opencode-session` + Authorization + non-stream→SSE + `max_tokens` floor/retries, and the "Other" module walks every docs file (use a docs-free temp copy for module pages). Failed modules are not retried automatically by re-running ("already up to date"); fallback is translating/merging prior pages, and the generator `index.html` is separate from a curated index.
10. **Localization is a code change, not just a text swap.** English phrases broke claim normalization (spaces stripped from evidence but not policy phrases) and clarify-expected scoring (auto-submit similarity 0.32 → score 3 instead of 2); the domain grammar required rethinking keyword/regex rules, all scenarios, calibration labels, tests, docs, wiki, and evidence snapshots. Always re-run calibration and the full gate after localization.
11. **Evidence snapshots must be regenerated with the code.** Offline reports, live traces/scores, Langfuse prompt/experiment, and wiki all changed after English localization; stale snapshots or stale “NOT VERIFIED” claims (hosted CI, live regression) are worse than no snapshot. Maintain a NOT VERIFIED fix plan with owners, acceptance criteria, and evidence links.
12. **GitHub plumbing details.** `gh repo create --source=. --push` works, but `git push origin --tags` failed without a credential helper — use a token URL for pushes/tags. Docs-only commits are filtered out by the workflow `push.paths`, so CI run IDs can be recorded in docs without triggering new runs; record the run ID for the last code-bearing commit.
13. **Markdown hygiene catches real drift.** A stale `13/15` count survived several edits until a link/counter review; the checker should ignore inline-code spans and explicitly skip verbatim `docs/pack/` copies. Run it inside the gate.
14. **Shell/process hygiene matters in long sessions.** `pkill -f <pattern>` twice killed the agent shell because the pattern matched its own command line; use PID files (`/tmp/oc-proxy.pid`) or bracketed patterns. Long model/wiki jobs dominate wall time — run them in the background with logs and poll rather than blocking.
15. **Report only observed results.** Every claim in docs carries a command, count, exit code, or is marked **NOT VERIFIED**; hosted CI, live LLM runs, and wiki generation are recorded with observed run IDs and honest residual disagreements.

## Open items / next actions

- Real 30–100 human-labeled calibration and 300 real utterances (**NOT VERIFIED**, needs user data).
- Production two-week recurrence window (**NOT VERIFIED**, needs deployment/traffic + `recurrence_report.py`).
- `codegraph_explore` MCP exposure (**NOT VERIFIED**, needs `codegraph install` + restart).
- Judge prompt v4 candidate: tighten the "no factual claims → 5" anchor so off-topic answers are penalised (C29 finding).
- GitNexus generator `index.html` not committed (curated `docs/wiki/README.md` used); 2 of 10 English module pages were translated from pre-localization pages after the English module run failed them.
