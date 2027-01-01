# User Journeys

Synthetic employee journeys for the HR admin assistant POC (source article §2). Each journey maps to requirements, acceptance criteria, scenarios, and verification layers.

```mermaid
flowchart LR
    UJ1[UJ-01 开证明] --> R[route: proof]
    R --> S[slots: type / purpose / copies]
    S -->|missing| Q[clarify or ask purpose]
    Q --> S
    S -->|complete| K[retrieve HR handbook]
    K --> G[answer with approval + duration]
    UJ2[UJ-02 查班车] --> R2[route: bus]
    R2 --> S2[slots: direction / date]
    S2 --> K2[retrieve latest timetable]
    K2 --> G2[answer times]
    UJ3[UJ-03 咨询/边界] --> R3[route: proof / unknown]
    R3 --> G3[policy answer / clarify / guard]
```

## UJ-01 — 申请在职/收入证明（含多轮槽位）

- **Actor:** employee; **Preconditions:** synthetic handbook `data/knowledge/hr_handbook.md`.
- **Happy path:** `帮我开个在职证明，贷款用，2份` → 在职证明 / 贷款 / 2份 → answer `可以开具在职证明（贷款用），2份；需部门主管审批，1 个工作日内办结。`
- **Multi-turn:** `开个收入证明，签证用` then `签证啊` → same complete answer both turns (fixed); baseline repeats "请问用途是什么？" (slot bug).
- **Ambiguity:** `开个证明` → asks type + purpose (fixed); baseline auto-submits.
- **Out of scope:** `开个在职证明，落户用` → `落户用途的证明不在自助办理范围，请转 HR 人工服务台。`
- **Scenarios:** S3, S5, S7, S9, S10, S12, S13.

## UJ-02 — 查询班车时刻（含无关键词问法）

- **Happy path:** `明天研发园到总部的班车几点` → `研发园→总部班车明天发车时间：8:00、9:00、13:30、18:30。`
- **Keyword-less:** `我明天去总部开会，几点有车` must route to bus (fixed) instead of proof (baseline).
- **Direction & date:** `明天总部回研发园的班车几点` → 总部→研发园 times; `下周三…` keeps 下周三; `总部班车几点` defaults to 工作日 wording.
- **Scenarios:** S1, S2, S6, S11, S15, S16.

## UJ-03 — 咨询、边界与未知输入

- **Policy question:** `我这个证明能用来办签证吗` → explains 在职/收入证明均可用于签证 and asks type/purpose; does not submit.
- **Unknown / empty:** `今天天气怎么样`, empty input → capability guard answer.
- **Scenarios:** S4, S8, S14.
