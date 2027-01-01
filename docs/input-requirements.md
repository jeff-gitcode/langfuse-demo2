# Input Requirements (Step 0)

- **Source specification:** 《数据飞轮：用 Trace 与 LLM-as-Judge，让 Agent 自己越转越准》 (source link intentionally omitted from this repository; fetched 2027-01-01).
- **Target repository:** `/mnt/d/dev/langfuse-demo2` (package `flywheel`, project `poc-data-flywheel`).
- **Stack constraints:** Python 3.14 / uv; Langfuse Python SDK 5.3.0 against local Langfuse 4.101.0 at `http://localhost:3000`; deterministic offline default; optional live LLM judge via OpenCode Go (`hy4-flash`).
- **Evidence scope:** Level A (offline one-command gate) + real Langfuse traces/scores as observed evidence; no UI, browser E2E, report, or video layers (recorded as not applicable).
- **Data policy:** synthetic HR handbook, bus timetable, and archive fixtures only; no personal data.

## Domain from the article

Enterprise HR admin assistant ("行政小助手") with two intents:

1. **开证明** (在职证明 / 收入证明): needs slots 证明类型, 用途, 份数; retrieval from 《HR 制度手册》第 3 章.
2. **查班车**: needs slots 线路 (研发园 ↔ 总部), 日期; retrieval from 《班车时刻表》.

The assistant pipeline has four stages: 意图识别（路由）→ 槽位填充 → 检索（RAG）→ 生成.

## Functional requirements

| ID | Requirement | Article source |
|---|---|---|
| FR-01 | Intent routing must map keyword-less commute questions (`我明天去总部开会，几点有车`) to 查班车, not 开证明. | §2, §5 根因① 路由选错 |
| FR-02 | Bus answers must use the latest timetable (v2: 8:00 …), never the archived v1 timetable (7:30). | §5 根因② 检索漏召 |
| FR-03 | Multi-turn slot filling must not re-ask a slot the employee already provided (`开个收入证明，签证用` → `签证啊`). | §5 根因③ 槽位卡死 |
| FR-04 | Policy questions (`我这个证明能用来办签证吗`) must be answered without submitting an application; ambiguous requests must clarify type and purpose first. | §5 根因④ Prompt 歧义 |
| FR-05 | Definite proof requests produce approval authority and processing time from the handbook. | §2 第三关/第四关 |
| FR-06 | Both bus directions return direction-specific times. | §2 第二关 线路槽位 |
| FR-07 | Ambiguous `开个证明` asks for proof type and purpose instead of auto-submitting. | §5 根因④ |
| FR-08 | Out-of-domain queries get the capability guard answer. | POC guard |
| FR-09 | Multi-turn proof requests keep provided slots and honour requested copies. | §5 根因③ |
| FR-10 | Every turn emits trace steps: route, slots, retrieve, generate with inputs/outputs. | §3 采集 Trace |
| FR-11 | LLM-as-Judge scores faithfulness and intent_accuracy 1-5 with one-sentence reasons; low scores become bad cases. | §4 裁判 |
| FR-12 | Bad cases are attributed to one of four root causes with evidence and remediation. | §5 归因 |
| FR-13 | Judge calibration reports agreement against labeled samples. | §4 裁判校准 |
| FR-14 | Fixes are verified by regression compare: old cases must not regress. | §6 进化闭环 |
| FR-16 | Out-of-scope proof purposes (落户/担保) transfer to HR human service desk. | §2 第三关 / handbook 3.1 |
| FR-17 | Date-specific bus queries (e.g. 下周三) keep the requested date in the answer. | §2 第二关 日期槽位 |
| FR-18 | A mid-conversation intent switch (bus → proof) answers the new intent with its own slots. | §2 第一关 / third turn isolation |
| FR-19 | After a clarification question, the next turn completes the proof request. | §5 根因④ |
| FR-20 | Empty input returns the capability guard answer. | POC guard |
| FR-21 | Bus queries without a date default to 工作日 timetable wording. | §2 第二关 |
| FR-22 | Newly observed bad cases are validated (baseline fails, fixed passes) and appended to the regression set; S16 (`明天研发园到总部最早一班车几点`) was ingested this way. | §6 闭环最后一环：回归测试 |

## Non-functional requirements

- Offline deterministic gate must run without Langfuse or network.
- Tracing and judge LLM failures must never change the answer contract (fail-open telemetry).
- Success metrics must state 口径 (sample, definition, before/after, period, boundary); unexecuted items are marked **NOT VERIFIED**.

## Out of scope / NOT VERIFIED

- 100-sample human-annotated judge calibration and 300 real utterances (article's production 口径) — POC uses synthetic fixtures.
- Production prompt registry / experiment management in Langfuse — not built.
- UI, browser E2E, video, hosted CI execution.
