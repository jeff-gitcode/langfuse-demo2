# 07 — Scenarios

16 deterministic scenarios in `evals/scenarios.py` plus auto-added S16 in `data/auto_scenarios.json`. Full mapping: [test-matrix/traceability.md](test-matrix/traceability.md).

| ID | Turns | Expected intent | Baseline | Fixed | Article root cause |
|---|---|---|---|---|---|
| S1 | 我明天去总部开会，几点有车 | bus | FAIL | PASS | routing_error |
| S2 | 明天研发园到总部的班车几点 | bus | FAIL | PASS | retrieval_miss |
| S3 | 开个收入证明，签证用 / 签证啊 | proof | FAIL | PASS | slot_stuck |
| S4 | 我这个证明能用来办签证吗 | proof (clarify) | FAIL | PASS | prompt_ambiguity |
| S5 | 帮我开个在职证明，贷款用，2份 | proof | FAIL | PASS | slot_stuck |
| S6 | 明天总部回研发园的班车几点 | bus | FAIL | PASS | retrieval_miss |
| S7 | 开个证明 | proof (clarify) | FAIL | PASS | prompt_ambiguity |
| S8 | 今天天气怎么样 | unknown | PASS | PASS | — |
| S9 | 开个收入证明，贷款用，3份 | proof | FAIL | PASS | slot_stuck |
| S10 | 开个在职证明，落户用 | proof | FAIL | PASS | slot_stuck |
| S11 | 下周三研发园到总部的班车几点 | bus | FAIL | PASS | retrieval_miss |
| S12 | 明天研发园到总部的班车几点 / 开个在职证明，贷款用 | proof | FAIL | PASS | slot_stuck |
| S13 | 开个证明 / 在职证明，签证用 | proof | FAIL | PASS | slot_stuck |
| S14 | (empty) | unknown | PASS | PASS | — |
| S15 | 总部班车几点 | bus | FAIL | PASS | retrieval_miss |
| S16 | 明天研发园到总部最早一班车几点 | bus | FAIL | PASS | retrieval_miss |

Observed totals: baseline 2/16 pass (14 bad: routing 1, retrieval 5, slot 6, prompt 2); fixed 16/16.
