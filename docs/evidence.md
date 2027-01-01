# Evidence

All results below were observed locally on 2027-01-01 (WSL2, `/mnt/d/dev/langfuse-demo2`, Python 3.14.4, uv 0.11.7, pytest 9.2.0, Langfuse server 4.101.0).

## 1. Offline gate (`scripts/run_evals.sh`)

Command:

```bash
LANGFUSE_TRACING_ENABLED=0 RESULTS_DIR=results/final bash scripts/run_evals.sh
```

Observed (exit 0):

```text
........................................................................ [ 88%]
.........                                                                [100%]
81 passed in 1.82s
target probe: 4/4 checks passed
== deterministic scenario suite ==
{ "variant": "fixed", "summary": { "total": 9, "passed": 9, "failed": 0 } }
== data flywheel: baseline -> fixed ==
baseline: 1/9 passed, 8 failed, pass_rate 0.1111, avg intent_accuracy 2.22,
          root_cause_counts {routing_error: 1, retrieval_miss: 2, slot_stuck: 3, prompt_ambiguity: 2}
fixed:    9/9 passed, 0 failed, pass_rate 1.0, avg faithfulness 5.0, avg intent_accuracy 5.0,
          root_cause_counts {}
== judge calibration ==
{ "samples": 10, "exact_agreement": 1.0, "within_one_agreement": 1.0 }
== regression demo ==
baseline: 9/9 passed (fault=None)
faulted: 6/9 passed (fault=retrieval_miss)
reverted: 9/9 passed (fault=None)
OK: no regression (tolerance=0.05)
== all demo gates passed ==
```

The gate also asserts that `compare_runs.py baseline faulted` exits `1`; observed: `REGRESSION: 3 scenario(s) regressed` (S1, S2, S6).

## 2. Flywheel report

Generated at `results/final/flywheel/report.md` (snapshot: `results/sample/flywheel_report.md`).

Observed baseline bad-case attribution:

| ID | Input | Root cause |
|---|---|---|
| S1 | 我明天去总部开会，几点有车 | `routing_error` |
| S2 | 明天研发园到总部的班车几点 | `retrieval_miss` |
| S3 | 开个收入证明，签证用 / 签证啊 | `slot_stuck` |
| S4 | 我这个证明能用来办签证吗 | `prompt_ambiguity` |
| S5 | 帮我开个在职证明，贷款用，2份 | `slot_stuck` |
| S6 | 明天总部回研发园的班车几点 | `retrieval_miss` |
| S7 | 开个证明 | `prompt_ambiguity` |
| S9 | 开个收入证明，贷款用，3份 | `slot_stuck` |

Fixed variant: 9/9 pass; bad-case recurrence rate 0/8 = 0.0%.

## 3. Live Langfuse verification

Command:

```bash
uv run python scripts/verify_langfuse.py --out results/live/langfuse_verify.json
```

Observed (exit 0):

```text
S1: trace_id=... api=200 steps=['route', 'slots', 'retrieve', 'generate'] scores=True ok=True
...
S9: trace_id=b08f1f602490dd4f01ce3340b3fb5523 api=200 steps=['route', 'slots', 'retrieve', 'generate'] scores=True ok=True
live langfuse verification: 9/9 traces confirmed
```

For each of the 9 scenarios the script confirmed via `GET /api/public/traces/{id}`:
- trace name `hr-agent-turn`, session id `eval-S<n>`, input question, output answer/intent/slots
- observations `route`, `slots`, `retrieve`, `generate` (all SPAN)
- scores `faithfulness`, `intent_accuracy`, `pass` (NUMERIC, with reasons)

Instance: `http://localhost:3000`, project returned by the configured keys (`crewai-demo`). Example trace id: `835a081358066a563f6a5020f087b957` (S1 probe).

## 4. Optional live LLM judge smoke test

Command: 2 cases through `judge_output(..., mode="llm")` against OpenCode Go `hy4-flash`.

Observed: valid JSON returned for both cases after raising `max_tokens` to 3000 (the model is a reasoning model; `max_tokens=800` returned empty content with `finish_reason=length`).

| Case | Variant | Live judge (faithfulness / intent_accuracy) | Rubric |
|---|---|---|---|
| S1 | fixed | 3 / 3 — penalised "明天" vs 工作日 assumption and missing OA reservation reminder | 5 / 5 |
| S2 | baseline | 3 / 3 — noted stale-time answer but did not compare against golden 8:00 | not passed (rubric 5 / 2) |

Conclusion: the live judge is wired and callable, but its scores are stricter and differ from the deterministic rubric; it is not used by the offline gate, and a full-suite live-judge run with human calibration is **NOT VERIFIED**.

## 5. Not verified

- 100-sample human-annotated judge calibration and 300 real utterances (article's production 口径) — **NOT VERIFIED**; POC uses 10 synthetic calibration samples and 9 synthetic scenarios.
- Full 9-scenario live LLM judge run and regression compare using LLM judge — **NOT VERIFIED**.
- GitHub Actions hosted execution (`ci.yml` skeleton only) — **NOT VERIFIED**.
- Real two-week production windows / bad-case recurrence in production — **NOT VERIFIED**.
