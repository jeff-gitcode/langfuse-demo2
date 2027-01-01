# Data flywheel report

- Judge mode: `rubric`
- Scenarios: 16 (synthetic, derived from the WeChat article; not 300 real utterances)

## Effect metrics (with definitions)

| Metric | Definition | Baseline | Fixed |
|---|---|---|---|
| Pass rate | pass = faithfulness>=4 and intent_accuracy>=4 (1-5 rubric) on all 16 scenarios | 2/16 (12.5%) | 16/16 (100.0%) |
| Avg faithfulness | mean judge faithfulness score | 5.0 | 5.0 |
| Avg intent accuracy | mean judge intent_accuracy score | 2.31 | 5.0 |
| Bad case count | judge score below threshold | 14 | 0 |
| Bad case recurrence rate | bad cases still failing after fix / baseline bad cases | - | 0.0% |

## Root-cause attribution (baseline bad cases)

- `prompt_ambiguity`: 2
- `retrieval_miss`: 5
- `routing_error`: 1
- `slot_stuck`: 6

## Baseline bad cases and attribution

| ID | Input | Actual answer | Root cause | Remediation |
|---|---|---|---|---|
| S1 | I'm going to Headquarters tomorrow, what time is there a ride? | Your employment certificate application has been submitted. | `routing_error` | Add router rules / few-shot examples (e.g. route 'to Headquarters + what time' questions without keywords to shuttle lookup). |
| S2 | What time is the shuttle from R&D Park to Headquarters tomorrow? | R&D Park→Headquarters shuttle tomorrow departure times: 7:30, 9:00, 13:00, 18:00. | `retrieval_miss` | Update the knowledge base to the latest version, exclude stale archives, add alias mapping (headquarters shuttle = commuter shuttle) and increase top_k. |
| S3 | I need an income certificate for a visa / For a visa | What is the purpose? (for example: visa, loan, rental) | `slot_stuck` | Write provided slots back into the session state so the agent stops re-asking slots the user already supplied. |
| S4 | Can this certificate be used for a visa? | Your employment certificate application has been submitted. | `prompt_ambiguity` | Tighten the system prompt: confirm type and purpose before applying; policy questions get a policy answer without submitting an application. |
| S5 | Please issue an employment certificate for a loan, 2 copies | What is the purpose? (for example: visa, loan, rental) | `slot_stuck` | Write provided slots back into the session state so the agent stops re-asking slots the user already supplied. |
| S6 | What time is tomorrow's shuttle from Headquarters back to R&D Park? | Headquarters→R&D Park shuttle tomorrow departure times: 8:00, 10:00, 14:00, 18:30. | `retrieval_miss` | Update the knowledge base to the latest version, exclude stale archives, add alias mapping (headquarters shuttle = commuter shuttle) and increase top_k. |
| S7 | I need a certificate | Your employment certificate application has been submitted. | `prompt_ambiguity` | Tighten the system prompt: confirm type and purpose before applying; policy questions get a policy answer without submitting an application. |
| S9 | I need an income certificate for a loan, 3 copies | What is the purpose? (for example: visa, loan, rental) | `slot_stuck` | Write provided slots back into the session state so the agent stops re-asking slots the user already supplied. |
| S10 | I need an employment certificate for household registration | What is the purpose? (for example: visa, loan, rental) | `slot_stuck` | Write provided slots back into the session state so the agent stops re-asking slots the user already supplied. |
| S11 | What time is the shuttle from R&D Park to Headquarters next Wednesday? | R&D Park→Headquarters shuttle next Wednesday departure times: 7:30, 9:00, 13:00, 18:00. | `retrieval_miss` | Update the knowledge base to the latest version, exclude stale archives, add alias mapping (headquarters shuttle = commuter shuttle) and increase top_k. |
| S12 | What time is the shuttle from R&D Park to Headquarters tomorrow? / I need an employment certificate for a loan | What is the purpose? (for example: visa, loan, rental) | `slot_stuck` | Write provided slots back into the session state so the agent stops re-asking slots the user already supplied. |
| S13 | I need a certificate / An employment certificate, for a visa | What is the purpose? (for example: visa, loan, rental) | `slot_stuck` | Write provided slots back into the session state so the agent stops re-asking slots the user already supplied. |
| S15 | What time is the headquarters shuttle? | R&D Park→Headquarters shuttle weekday departure times: 7:30, 9:00, 13:00, 18:00. | `retrieval_miss` | Update the knowledge base to the latest version, exclude stale archives, add alias mapping (headquarters shuttle = commuter shuttle) and increase top_k. |
| S16 | What time is the earliest shuttle from R&D Park to Headquarters tomorrow? | R&D Park→Headquarters shuttle tomorrow departure times: 7:30, 9:00, 13:00, 18:00. | `retrieval_miss` | Update the knowledge base to the latest version, exclude stale archives, add alias mapping (headquarters shuttle = commuter shuttle) and increase top_k. |

## Design parameters (not effect metrics)

- Trace steps per turn: route -> slots -> retrieve -> generate
- Judge dimensions: faithfulness, intent_accuracy (1-5 with reason)
- Scenario count: 16; retrieval top_k fixed variant: 5

## Not verified in this POC

- 100-sample human-annotated judge calibration and 300 real utterances (the article's production definition): NOT VERIFIED; this POC uses synthetic fixtures.
- Live LLM judge (`JUDGE_MODE=llm`) and hosted CI: see docs/evidence.md and docs/verification.md for observed status.

