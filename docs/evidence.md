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
100 passed in 4.17s
target probe: 4/4 checks passed
== deterministic scenario suite ==
{ "variant": "fixed", "summary": { "total": 15, "passed": 15, "failed": 0 } }
== data flywheel: baseline -> fixed ==
baseline: 2/15 passed, 13 failed, pass_rate 0.1333, avg intent_accuracy 2.33,
          root_cause_counts {routing_error: 1, retrieval_miss: 4, slot_stuck: 6, prompt_ambiguity: 2}
fixed:    15/15 passed, 0 failed, pass_rate 1.0, avg faithfulness 5.0, avg intent_accuracy 5.0,
          root_cause_counts {}
== judge calibration ==
{ "samples": 10, "exact_agreement": 1.0, "within_one_agreement": 1.0 }
== regression demo ==
baseline: 15/15 passed (fault=None)
faulted: 10/15 passed (fault=retrieval_miss)
reverted: 15/15 passed (fault=None)
OK: no regression (tolerance=0.05)
== all demo gates passed ==
```

The gate also asserts that `compare_runs.py baseline faulted` exits `1`; observed: `REGRESSION: 5 scenario(s) regressed` (S1, S2, S6, S11, S15).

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
| S10 | 开个在职证明，落户用 | `slot_stuck` |
| S11 | 下周三研发园到总部的班车几点 | `retrieval_miss` |
| S12 | 明天研发园到总部的班车几点 / 开个在职证明，贷款用 | `slot_stuck` |
| S13 | 开个证明 / 在职证明，签证用 | `slot_stuck` |
| S15 | 总部班车几点 | `retrieval_miss` |

(S8 and S14 pass in both variants.)

Fixed variant: 15/15 pass; bad-case recurrence rate 0/13 = 0.0%.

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
live langfuse verification: 15/15 traces confirmed
```

For each of the 15 scenarios the script confirmed via `GET /api/public/traces/{id}`:
- trace name `hr-agent-turn`, session id `eval-S<n>`, input question, output answer/intent/slots
- observations `route`, `slots`, `retrieve`, `generate` (all SPAN)
- scores `faithfulness`, `intent_accuracy`, `pass` (NUMERIC, with reasons)

Instance: `http://localhost:3000`, project returned by the configured keys (`crewai-demo`). Example trace id: `835a081358066a563f6a5020f087b957` (S1 probe).

## 4. Live LLM judge calibration and rubric comparison

The live judge is OpenCode Go `hy4-flash` (`JUDGE_MODE=llm`).

### Calibration iteration (article §4: "裁判本身也要被评测")

| Prompt version | Samples | Errors | Exact agreement | Within-1 agreement |
|---|---|---|---|---|
| v2 (question + retrieved docs + answer + reference) | 10 | 1 (empty content) | 0.3333 | 0.5556 |
| v3 (+ routed intent + explicit anchors + empty-content retry) | 10 | 0 | **0.90** | **0.90** |

v2 disagreements diagnosed:
- the judge was not told the Agent's routed intent, so routing errors with a correct-looking answer (calibration C10) scored 5/5;
- "can help with 在职/收入证明" capability sentences were counted as unsupported claims for faithfulness (C3, C9);
- one response returned empty content because the reasoning model consumed the token budget (`max_tokens=3000`).

v3 changes: added `Agent 路由的意图 / 期望意图` to the prompt, anchored faithfulness ("no time/duration/copies/approval facts → 5"), anchored intent (wrong processing time/times or repeated-ask → 2, mismatched route → 1), retry with larger token budget on empty content.

Remaining v3 disagreement (1/10): C7 — the answer states "5 个工作日内办结" instead of "1 个工作日". Human label `intent_accuracy=4` vs LLM `2`; the LLM is stricter and arguably right. Recorded as an open label-review item; no label was changed.

### Rubric vs live LLM judge on all scenarios (`scripts/compare_judges.py`)

Observed (exit 0, 4 workers):

| Variant | Scored | Errors | Exact score agreement | Within-1 | Pass agreement | Rubric passed | LLM passed |
|---|---|---|---|---|---|---|---|
| baseline | 15 | 0 | 100.0% | 100.0% | 100.0% | 2 | 2 |
| fixed | 15 | 0 | 100.0% | 100.0% | 100.0% | 15 | 15 |

Full table: `results/live/judge_comparison.md` (snapshot: `results/sample/judge_comparison.md`).

## 5. Not verified

- 100-sample human-annotated judge calibration and 300 real utterances (article's production 口径) — **NOT VERIFIED**; POC uses 10 synthetic calibration samples and 15 synthetic scenarios.
- Regression compare driven by the live LLM judge (the comparison ran both variants once; regression demo uses the offline rubric) — **NOT VERIFIED**.
- GitHub Actions hosted execution (`ci.yml` skeleton only) — **NOT VERIFIED**.
- Real two-week production windows / bad-case recurrence in production — **NOT VERIFIED**.
