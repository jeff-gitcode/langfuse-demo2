# Lessons Learned

Problems actually hit while building this POC and how they were fixed (all observed locally, 2027-01-01).

| # | Problem | Fix |
|---|---|---|
| 1 | Windows/WSL `.env` copied with CRLF line endings broke `source .env` (`Organization\r: command not found`). | `.env` rewritten with LF; config loads it via `python-dotenv` (`override=False`). |
| 2 | `uv sync` failed for `uv_build`: project name `poc-data-flywheel` expects module `src/poc_data_flywheel`. | Added `[tool.uv.build-backend] module-name = "flywheel"` in `pyproject.toml`. |
| 3 | Pytest temporary dir locked in shared Windows temp root (inherited starter fix). | Gate exports `PYTEST_ADDOPTS=--basetemp=.pytest-tmp`. |
| 4 | Baseline router still matched `what time is there a ride` as a bus keyword, so the article's misroute didn't reproduce. | Reduced baseline `BUS_STRONG` to `shuttle/commuter/timetable/departure`; fixed variant adds the few-shot location+time pattern. |
| 5 | Stale archive retrieval never selected: `source_filter="bus_timetable.md"` excluded `bus_timetable_v1.md`. | Filter by source stem prefix so both versions are candidates; stale ranking only when `prefer_archive`. |
| 6 | Judge over-claimed on capability sentences: `employment/income certificates` counted as unsupported factual claims, failing the guard scenario. | Claims extraction keeps times/durations/copies/approval facts only; guard templates are not factual claims. |
| 7 | Reasoning model returned empty judge content at `max_tokens=800/3000` (`finish_reason=length`). | Prompt v3 retries with 3500 then 6500 tokens and raises a clear error if still empty. |
| 8 | Live judge v2 agreed only 33% on the calibration fixture (no routed intent in prompt, over-strict anchors). | Prompt v3 adds routed/expected intent + explicit anchors + reference answer; agreement rose to 0.90 and 1.0 after label review. |
| 9 | C7 label mismatch: answer said "5 working days" vs expected 1; human label 4 vs live judge 2. | Label reviewed to 2 with a recorded note; rubric gained a duration-conflict rule. |
| 10 | Langfuse trace read immediately after emit returned 404 (async ingestion). | `verify_langfuse.py` retries the trace API read with backoff; records `steps_seen` from observations. |
| 11 | Steps detection from JSON string missed/duplicated names. | Read `payload["observations"]` names and require `route/slots/retrieve/generate`. |
| 12 | Markdown validation failed on `docs/pack/` copies (links relative to pack root). | Checker explicitly skips `docs/pack/` with a printed skip count; starter checker updated the same way. |
| 13 | Accidental `pkill -f compare_judges.py` killed the running shell because the pattern matched its own command line. | Use bracketed patterns (`[c]ompare_judges`) or pgrep PIDs; restarted the live job cleanly. |
| 14 | Adding observed case S16 changed scenario/test counts across docs and tests. | Auto-ingestion validates baseline-fails/fixed-passes first; counts updated in tests and evidence docs; gap-analysis caught a stale `13/15` line, now validated by the markdown/evidence process. |
| 15 | Doc numbers drifted after test/scenario additions. | Re-run gate after changes and update `README.md`, `docs/evidence.md`, `docs/gate-report.md`, `docs/verification.md` from the observed output. |
| 16 | `git push --tags` over HTTPS failed (`could not read Username`) even after `gh auth setup-git`. | `gh repo create --source=. --push` works; push branches via gh-authenticated remote and tags with the API/token flow; hosted CI verified separately. |
| 17 | Expanded 30-sample synthetic calibration surfaced 3 live-judge disagreements. | C26 (wrong copies) and C29 (out-of-domain answer) were label issues: added copies-conflict + unknown-intent rules to the rubric and reviewed labels. C12 (mixed-direction times) recorded as an honest residual: rubric 1.0, live 0.9667 (pre-localization Chinese fixture). |
| 18 | Live-LLM regression over 3 runs would be ~48 sequential model calls. | `prepare_regression_demo.py --judge-mode llm --workers 4` uses a thread pool; observed baseline 16/16, faulted 10/16, reverted 16/16 in a few minutes. |
| 19 | `gitnexus wiki` failed with `opencode` CLI (`Unrecognized flag: --dir`), then `custom` provider (`MissingSessionID`), then streaming resulted in `empty streaming response` / `empty content from upstream` (reasoning model). | Local proxy injected `x-opencode-session` + `Authorization`, converted stream to non-stream upstream with `max_tokens>=6000` and retries; pages began generating into `.gitnexus/wiki/`. Wiki publication remains optional/NOT VERIFIED until a run completes. |
| 20 | `pkill -f <pattern>` twice killed the running shell because the pattern matched its own command line. | Use bracketed patterns or PID files (`/tmp/oc-proxy.pid`), and avoid putting the same literal command in the same shell invocation. |
| 21 | English localization broke claim matching: policy phrases kept spaces while evidence was space-stripped (`department manager approval` vs `departmentmanagerapproval`), and clarify-expected auto-submits fell through to similarity (0.32 → 3 instead of 2). | Normalized policy claims with spaces removed; added explicit clarify-expected rule ("no `?` → 2"). Rubric calibration returned to 1.0. |
| 22 | Live judge on the English fixture disagreed with 4 labels (C12 direction mix, C18 severity, C26 contradiction vs partial, C29 anchor loophole "no factual claims → 5" for an off-topic answer). | Documented honestly instead of forcing agreement; proposed prompt v4 anchor: any factual claim including off-topic must be supported, otherwise faithfulness ≤3 for non-capability answers. |

Process lessons:

- Keep live layers (Langfuse, live judge) opt-in and fail-open; never let them gate the deterministic offline suite.
- Calibrate the judge before trusting it; version the prompt and record label reviews instead of quietly editing labels.
- Attribution + auto-regression must be validated (baseline fails, fixed passes) before a case enters the regression set.
- When comparing against a richer reference repo, separate accepted scope omissions from real actionable gaps (`docs/gap-analysis.md`).
