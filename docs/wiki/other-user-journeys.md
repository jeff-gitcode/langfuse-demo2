# Other — user-journeys

## Purpose and scope

`docs/user-journeys/README.md` defines synthetic employee journeys for the HR admin assistant POC, derived from source article §2. It is a documentation and specification module, not executable code. Each journey maps to requirements, acceptance criteria, scenarios, and verification layers for the assistant’s expected behavior.

The module describes how an employee request should be routed, which slots should be collected, what knowledge should be retrieved, and whether the assistant should answer, clarify, or apply a capability guard. It also records known differences between the `fixed` behavior and the `baseline` behavior.

There are no function names, class names, imports, or runtime APIs declared in this module.

## How it works

The journeys are organized around three employee intents:

1. **UJ-01 — 申请在职/收入证明（含多轮槽位）**: proof requests requiring `type`, `purpose`, and `copies`; missing slots trigger clarification, complete slots retrieve the HR handbook and produce an approval/duration answer.
2. **UJ-02 — 查询班车时刻（含无关键词问法）**: bus timetable requests requiring `direction` and `date`; the assistant retrieves the latest timetable and answers with departure times.
3. **UJ-03 — 咨询、边界与未知输入**: policy questions, out-of-capability inputs, and empty input; the assistant gives a policy answer, clarifies, or returns a capability guard answer.

```mermaid
flowchart LR
    UJ1[UJ-01 开证明] --> P["route: proof<br/>slots: type / purpose / copies"]
    P -->|missing| C[clarify or ask purpose]
    C --> P
    P -->|complete| PA["retrieve HR handbook<br/>answer with approval + duration"]
    UJ2[UJ-02 查班车] --> B["route: bus<br/>slots: direction / date"]
    B --> BA["retrieve latest timetable<br/>answer times"]
    UJ3[UJ-03 咨询/边界] --> G["route: proof / unknown<br/>policy / clarify / guard"]
```

## Key components

| Component | Location / pattern | Responsibility |
| --- | --- | --- |
| Journey catalog | `docs/user-journeys/README.md` | Defines UJ-01, UJ-02, and UJ-03 with example utterances and expected behavior. |
| Flow summary | Mermaid `flowchart LR` | Summarizes route, slot, retrieval, clarification, and guard paths. |
| Structured journey entries | Markdown sections per UJ | Records actor, preconditions, happy path, multi-turn behavior, ambiguity handling, out-of-scope behavior, and scenario IDs. |
| Scenario mapping | `Scenarios: S...` lists | Links journeys to verification scenarios S1–S16. |
| Baseline/fixed notes | Inline `fixed` and `baseline` annotations | Documents expected fixed behavior and known baseline regressions. |
| Knowledge preconditions | `data/knowledge/hr_handbook.md`; latest timetable | Identifies the knowledge sources assumed by proof and bus journeys. |

## Journey reference

### UJ-01 — 申请在职/收入证明（含多轮槽位）

- **Actor:** employee
- **Preconditions:** synthetic handbook `data/knowledge/hr_handbook.md`
- **Route:** `route: proof`
- **Slots:** `type`, `purpose`, `copies`
- **Scenarios:** S3, S5, S7, S9, S10, S12, S13

| Case | Input / condition | Expected behavior |
| --- | --- | --- |
| Happy path | `帮我开个在职证明，贷款用，2份` | Slots resolve to 在职证明 / 贷款 / 2份. Answer: `可以开具在职证明（贷款用），2份；需部门主管审批，1 个工作日内办结。` |
| Multi-turn | `开个收入证明，签证用`, then `签证啊` | `fixed` returns the same complete answer on both turns. `baseline` repeats `请问用途是什么？`, identified as a slot bug. |
| Ambiguity | `开个证明` | `fixed` asks for type + purpose. `baseline` auto-submits. |
| Out of scope | `开个在职证明，落户用` | Answer: `落户用途的证明不在自助办理范围，请转 HR 人工服务台。` |

When slots are missing, the documented flow is `clarify or ask purpose` before returning to slot completion. When slots are complete, the flow retrieves the HR handbook and answers with approval requirement and processing duration.

### UJ-02 — 查询班车时刻（含无关键词问法）

- **Route:** `route: bus`
- **Slots:** `direction`, `date`
- **Knowledge step:** retrieve latest timetable
- **Scenarios:** S1, S2, S6, S11, S15, S16

| Case | Input / condition | Expected behavior |
| --- | --- | --- |
| Happy path | `明天研发园到总部的班车几点` | Answer: `研发园→总部班车明天发车时间：8:00、9:00、13:30、18:30。` |
| Keyword-less | `我明天去总部开会，几点有车` | `fixed` routes to bus. `baseline` routes to proof. |
| Direction and date | `明天总部回研发园的班车几点` | Uses 总部→研发园 direction and returns the corresponding times. |
| Relative date preservation | `下周三…` | Keeps `下周三` in the response wording. |
| Default date wording | `总部班车几点` | Defaults to `工作日` wording. |

This journey is especially important for routing quality because the keyword-less utterance does not explicitly say “班车” or “时刻表”, but still expresses a bus timetable intent.

### UJ-03 — 咨询、边界与未知输入

- **Route:** `route: proof / unknown`
- **Outcome types:** policy answer, clarify, guard
- **Scenarios:** S4, S8, S14

| Case | Input / condition | Expected behavior |
| --- | --- | --- |
| Policy question | `我这个证明能用来办签证吗` | Explains that 在职/收入证明均可用于签证 and asks for type/purpose; does not submit. |
| Unknown input | `今天天气怎么样` | Returns capability guard answer. |
| Empty input | empty input | Returns capability guard answer. |

UJ-03 covers cases where the assistant must avoid treating a question as a proof submission or inventing an answer outside its HR admin assistant scope.

## Scenario coverage

| Journey | Scenario IDs | Documented coverage |
| --- | --- | --- |
| UJ-01 | S3, S5, S7, S9, S10, S12, S13 | Proof route, slot collection, multi-turn slot persistence, ambiguity clarification, out-of-scope proof purpose. |
| UJ-02 | S1, S2, S6, S11, S15, S16 | Bus route, keyword-less routing, direction/date handling, timetable answer wording. |
| UJ-03 | S4, S8, S14 | Policy answer without submission, unknown input guard, empty input guard. |

Together, the three journeys cover scenario IDs S1 through S16. The README lists scenario IDs per journey; it does not map each individual scenario ID to a separate utterance.

## Baseline vs fixed behavior

| Area | `fixed` expectation | `baseline` behavior called out |
| --- | --- | --- |
| UJ-01 multi-turn | `开个收入证明，签证用` followed by `签证啊` returns the same complete answer on both turns. | Repeats `请问用途是什么？` — slot bug. |
| UJ-01 ambiguity | `开个证明` asks for type + purpose. | Auto-submits. |
| UJ-02 keyword-less routing | `我明天去总部开会，几点有车` routes to bus. | Routes to proof. |

These notes define regression-sensitive behaviors for contributors and verifiers.

## Connections to the rest of the codebase

This module has no runtime integration. The call graph reports:

- **Internal calls:** None
- **Outgoing calls:** None
- **Incoming calls:** None
- **Execution flows:** No execution flows detected for this module.

Its connections are conceptual and specification-level:

- **Knowledge dependency:** UJ-01 assumes the synthetic handbook at `data/knowledge/hr_handbook.md`.
- **Timetable dependency:** UJ-02 assumes retrieval of the latest timetable.
- **Assistant capabilities described:** routing (`proof`, `bus`, `unknown`), slot filling (`type`, `purpose`, `copies`, `direction`, `date`), clarification, knowledge retrieval, answer generation, and capability guards.
- **Verification linkage:** scenario IDs S1–S16 connect the journeys to requirements, acceptance criteria, and verification layers.

Do not infer executable APIs from this module. It documents expected behavior for the HR admin assistant POC; implementation and verification live elsewhere in the codebase.

## Contributor guidance

When updating this module:

- Preserve exact Chinese example utterances and expected answers where they serve as acceptance criteria.
- Keep `fixed` and `baseline` distinctions explicit when documenting regressions or fixes.
- Update the relevant journey’s scenario ID list when verification coverage changes.
- Update the Mermaid flow summary if route names, slot sets, retrieval steps, or answer/guard outcomes change.
- Keep preconditions accurate, especially `data/knowledge/hr_handbook.md` for UJ-01 and the latest timetable for UJ-02.
- Avoid adding runtime API claims here unless corresponding executable code exists.
