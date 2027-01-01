# Data flywheel report

- Judge mode: `rubric`
- Scenarios: 16 (synthetic, derived from the WeChat article; not 300 real utterances)

## Effect metrics (with 口径)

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
| S1 | 我明天去总部开会，几点有车 | 已为您提交在职证明申请。 | `routing_error` | 补充路由规则/few-shot 示例（如『去总部 + 几点』这类无关键词问法归到查班车）。 |
| S2 | 明天研发园到总部的班车几点 | 研发园→总部班车明天发车时间：7:30、9:00、13:00、18:00。 | `retrieval_miss` | 更新知识库到最新版本、剔除旧版归档、补充别名映射（总部班车=通勤车）并调大 top_k。 |
| S3 | 开个收入证明，签证用 / 签证啊 | 请问用途是什么？（例如签证、贷款、租房） | `slot_stuck` | 将槽位状态写回会话上下文，用户已提供的槽位不再重复询问。 |
| S4 | 我这个证明能用来办签证吗 | 已为您提交在职证明申请。 | `prompt_ambiguity` | 改写系统提示：信息不全先确认类型和用途；咨询类问题只回答政策，不直接提交申请。 |
| S5 | 帮我开个在职证明，贷款用，2份 | 请问用途是什么？（例如签证、贷款、租房） | `slot_stuck` | 将槽位状态写回会话上下文，用户已提供的槽位不再重复询问。 |
| S6 | 明天总部回研发园的班车几点 | 总部→研发园班车明天发车时间：8:00、10:00、14:00、18:30。 | `retrieval_miss` | 更新知识库到最新版本、剔除旧版归档、补充别名映射（总部班车=通勤车）并调大 top_k。 |
| S7 | 开个证明 | 已为您提交在职证明申请。 | `prompt_ambiguity` | 改写系统提示：信息不全先确认类型和用途；咨询类问题只回答政策，不直接提交申请。 |
| S9 | 开个收入证明，贷款用，3份 | 请问用途是什么？（例如签证、贷款、租房） | `slot_stuck` | 将槽位状态写回会话上下文，用户已提供的槽位不再重复询问。 |
| S10 | 开个在职证明，落户用 | 请问用途是什么？（例如签证、贷款、租房） | `slot_stuck` | 将槽位状态写回会话上下文，用户已提供的槽位不再重复询问。 |
| S11 | 下周三研发园到总部的班车几点 | 研发园→总部班车下周三发车时间：7:30、9:00、13:00、18:00。 | `retrieval_miss` | 更新知识库到最新版本、剔除旧版归档、补充别名映射（总部班车=通勤车）并调大 top_k。 |
| S12 | 明天研发园到总部的班车几点 / 开个在职证明，贷款用 | 请问用途是什么？（例如签证、贷款、租房） | `slot_stuck` | 将槽位状态写回会话上下文，用户已提供的槽位不再重复询问。 |
| S13 | 开个证明 / 在职证明，签证用 | 请问用途是什么？（例如签证、贷款、租房） | `slot_stuck` | 将槽位状态写回会话上下文，用户已提供的槽位不再重复询问。 |
| S15 | 总部班车几点 | 研发园→总部班车工作日发车时间：7:30、9:00、13:00、18:00。 | `retrieval_miss` | 更新知识库到最新版本、剔除旧版归档、补充别名映射（总部班车=通勤车）并调大 top_k。 |
| S16 | 明天研发园到总部最早一班车几点 | 研发园→总部班车明天发车时间：7:30、9:00、13:00、18:00。 | `retrieval_miss` | 更新知识库到最新版本、剔除旧版归档、补充别名映射（总部班车=通勤车）并调大 top_k。 |

## Design parameters (not effect metrics)

- Trace steps per turn: route -> slots -> retrieve -> generate
- Judge dimensions: faithfulness, intent_accuracy (1-5 with reason)
- Scenario count: 16; retrieval top_k fixed variant: 5

## Not verified in this POC

- 100-sample human-annotated judge calibration and 300 real utterances (article's production 口径): NOT VERIFIED; this POC uses synthetic fixtures.
- Live LLM judge (`JUDGE_MODE=llm`) and hosted CI: see docs/evidence.md and docs/verification.md for observed status.

