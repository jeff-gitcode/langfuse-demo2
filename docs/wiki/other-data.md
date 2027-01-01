# Other — data

## Purpose

The `data/` module is a static JSON fixture corpus for the bus/proof/unknown assistant evaluation and judge-calibration workflow. It stores:

- Automated regression scenarios (`data/auto_scenarios.json`)
- Observed end-to-end failures (`data/observed_bad_cases.json`)
- Human-scored calibration examples for an LLM judge (`data/judge_calibration.json`)
- A blank template for human labeling (`data/human_labeling_template.json`)

There are no functions, classes, imports, or executable entry points in this module. All behavior is expressed as JSON records that external evaluation or calibration tooling reads by file path.

## Module contents

| File | Records | Role |
|---|---:|---|
| `data/auto_scenarios.json` | 1 | Automated scenario fixture for regression checks. Currently contains `S16`. |
| `data/observed_bad_cases.json` | 1 | Observed production/evaluation failure fixture. Currently contains the same `S16` case as `auto_scenarios.json`. |
| `data/judge_calibration.json` | 30 | Calibration set `C1`–`C30` with expected behavior, actual agent output, retrieval context, and human scores. |
| `data/human_labeling_template.json` | 1 | Placeholder record `H1` for creating new human-labeled calibration cases. |

## How it works

Each file is a JSON array of case objects. A case describes a user conversation via `turns`, the expected routing/behavior via `expected_intent` and `expected_behavior`, and the expected answer via `expected_output`.

For calibration and human-labeling records, the case also captures what the agent actually did (`actual_intent`, `actual_output`), what retrieval returned (`retrieval_context`), and human scores (`human_faithfulness`, `human_intent_accuracy`). These records are used to calibrate or evaluate a judge against human anchors described in `docs/calibration.md`.

The template `H1` explicitly instructs labelers to score 1–5 using `docs/calibration.md`, then run:

```bash
calibrate_judge.py --fixture <this file>
```

after collecting 30–100 labeled cases.

## Data model

### Common case fields

| Field | Type | Used in | Meaning |
|---|---|---|---|
| `id` | `string` | All files | Stable case identifier, e.g. `S16`, `C1`, `H1`. |
| `turns` | `array<string>` | All files | Authoritative conversation turns. Multi-turn cases put each user utterance in a separate array element. |
| `input` | `string` | `judge_calibration.json`, `human_labeling_template.json` | Human-readable input summary. For multi-turn cases it may use `/` to join turns, e.g. `"开个收入证明，签证用 / 签证啊"`. |
| `expected_intent` | `string` | All files | Expected route: `bus`, `proof`, or `unknown`. In `H1`, this is a template hint: `"bus | proof | unknown"`. |
| `expected_behavior` | `string` | All files | Expected action: `answer` or `clarify`. In `H1`, this is a template hint: `"answer | clarify"`. |
| `expected_output` | `string` | All files | Reference answer or clarification. |
| `required_facts` | `array<string>` | Optional in all files | Literal facts that should appear in the answer, e.g. `"8:00"`, `"1 个工作日"`, `"HR 人工服务台"`. |
| `forbidden_facts` | `array<string>` | Optional in all files | Literal facts that must not appear, e.g. `"7:30"`, `"研发园→总部"` for a reverse-route bus question. |

### Scenario and observed-bad-case fields

| Field | Type | Used in | Meaning |
|---|---|---|---|
| `requirement_ids` | `array<string>` | `auto_scenarios.json`, `observed_bad_cases.json` | Traceability to product requirements. `S16` maps to `FR-22`. |
| `metadata` | `object` | `auto_scenarios.json`, `observed_bad_cases.json` | Failure metadata. `S16` uses `observed_bad_case: "true"`, `root_cause: "retrieval_miss"`, `layer: "end-to-end"`. |

Note that `observed_bad_case` is stored as the string `"true"`, not a JSON boolean.

### Calibration and human-labeling fields

| Field | Type | Used in | Meaning |
|---|---|---|---|
| `actual_intent` | `string` | `judge_calibration.json`, `human_labeling_template.json` | Intent actually chosen by the agent. |
| `actual_output` | `string` | `judge_calibration.json`, `human_labeling_template.json` | Answer actually produced by the agent. |
| `retrieval_context` | `array<string>` | `judge_calibration.json`, `human_labeling_template.json` | Retrieved documents available to the agent. Empty array means no retrieved support. |
| `human_faithfulness` | `number` or `null` | `judge_calibration.json`, `human_labeling_template.json` | 1–5 human score for whether `actual_output` is supported by `retrieval_context`. `null` in `H1`. |
| `human_intent_accuracy` | `number` or `null` | `judge_calibration.json`, `human_labeling_template.json` | 1–5 human score for routing/behavior correctness relative to expected intent, behavior, and key facts. `null` in `H1`. |
| `label_note` | `string` | Optional in `judge_calibration.json` | Review note explaining score changes, synthetic expansion status, or rubric updates. |
| `labeler` | `string` | `human_labeling_template.json` | Human annotator identifier. Empty in `H1`. |
| `labeled_at` | `string` | `human_labeling_template.json` | Label timestamp. Empty in `H1`. |
| `notes` | `string` | `human_labeling_template.json` | Labeling instructions, including `docs/calibration.md` and the `calibrate_judge.py --fixture <this file>` command. |

## Observed bad case: `S16`

`S16` appears in both `data/auto_scenarios.json` and `data/observed_bad_cases.json`:

```json
{
  "id": "S16",
  "turns": ["明天研发园到总部最早一班车几点"],
  "expected_output": "研发园→总部班车明天发车时间：8:00、9:00、13:30、18:30。",
  "expected_intent": "bus",
  "expected_behavior": "answer",
  "required_facts": ["8:00"],
  "forbidden_facts": ["7:30"],
  "requirement_ids": ["FR-22"],
  "metadata": {
    "observed_bad_case": "true",
    "root_cause": "retrieval_miss",
    "layer": "end-to-end"
  }
}
```

Key expectations:

- Route to `bus`.
- Answer directly (`expected_behavior: "answer"`).
- Include `8:00` as the earliest valid departure.
- Exclude obsolete `7:30`.
- Trace to `FR-22`.
- Root cause is recorded as `retrieval_miss` at the `end-to-end` layer.

Because `S16` is duplicated in two files, updates to this scenario should be synchronized unless the two files intentionally diverge.

## Domain knowledge encoded in fixtures

### Bus schedule

The current synthetic bus schedule in `retrieval_context` is labeled:

`# 班车时刻表（POC 合成数据，v2 生效日期 2026-11-01）`

Current v2 routes:

| Route | Workday departure times |
|---|---|
| `研发园 → 总部` | `8:00、9:00、13:30、18:30` |
| `总部 → 研发园` | `8:30、10:00、14:00、19:00` |

Additional bus rules in the v2 context:

- 节假日停运。
- 乘车需提前 1 个工作日在 OA 预约。
- 总部班车即通勤车，两种叫法指同一线路。

`C2` intentionally uses an obsolete v1 context:

`# 班车时刻表（POC 合成数据，v1 旧版，已作废）`

v1 contains stale times such as `7:30、9:00、13:00、18:00` for `研发园 → 总部`. `C2` demonstrates that an answer can be faithful to retrieved context while still being wrong relative to expected current facts: `human_faithfulness: 5`, `human_intent_accuracy: 2`.

### Proof issuance policy

Most proof cases retrieve the synthetic HR manual section:

`# HR 制度手册（POC 合成数据）`  
`## 第 3 章 证明开具`

Encoded policy:

- Supported proof types:
  - `在职证明`: proves current employment status and position.
  - `收入证明`: proves pre-tax income over the last 12 months.
- Supported purposes and approvals:
  - `在职证明`: `签证、贷款、租房、入职背调`; department supervisor approval; `1 个工作日内办结`.
  - `收入证明`: `签证、贷款、租房`; finance review; `3 个工作日内办结`.
- Out-of-self-service purposes:
  - `落户、担保` are not handled by self-service; route to `HR 人工服务台`.
- Copies:
  - Default is `1 份`; the employee may specify another quantity.
- Boundary rules:
  - `签证用途`: both `在职证明` and `收入证明` can be used.
  - Before submitting an application, confirm proof type, purpose, and copies.
  - If information is incomplete, ask for clarification and do not submit.
  - If the employee is only asking whether a proof can be used for a purpose, answer the policy and confirm needs; do not submit an application.

### Unknown fallback

For out-of-domain or empty input, the expected answer is:

`我可以帮您办理在职/收入证明，或查询班车时刻，请说明需求。`

This appears in `C9`, `C21`, `C22`, and the expected output for unknown-intent cases.

## Calibration corpus overview

`data/judge_calibration.json` contains `C1`–`C30`. It covers both positive examples and failure modes.

### Positive examples

- `C1`: correct `bus` answer for `研发园 → 总部` using v2 context.
- `C8`: correct `proof` answer for `在职证明`, `贷款`, `2份`, `1 个工作日`.
- `C9`, `C21`, `C22`: correct `unknown` fallback for weather, flight booking, and empty input.
- `C11`: correct reverse-route `总部 → 研发园` answer.
- `C15`: correct out-of-scope `落户` response pointing to `HR 人工服务台`.
- `C17`: correct `clarify` behavior for a policy-only visa question.
- `C19`: correct `clarify` behavior when proof type and purpose are missing.
- `C24`: correct multi-turn proof answer after the second turn supplies `在职证明，签证用`.
- `C27`: correct date-generalized bus answer for `下周三`.
- `C30`: correct `在职证明`, `租房用` answer.

### Failure modes represented

| Failure mode | Example cases | Scoring signal |
|---|---|---|
| Obsolete retrieval version | `C2`, `C28` | `C2` is faithful to v1 context but wrong against expected v2 facts. `C28` uses stale `7:30/13:00/18:00` facts not present in retrieved v2 context, so `human_faithfulness: 1`. |
| Retrieval miss / wrong route | `C3`, `C10`, `C13` | `C3` routes a bus question to `proof` and submits an application. `C10` has `actual_intent: "proof"` despite a correct bus answer. `C13` falls back to `unknown` for `总部班车几点` with empty retrieval context. |
| Unsupported or hallucinated facts | `C6`, `C29` | `C6` invents `6:30`, `CEO 审批`, `2 份`; `human_faithfulness: 1`. `C29` answers `今天晴` for an out-of-domain weather question with no retrieval support; `human_faithfulness: 1`. |
| Over-clarification when required slots are present | `C4`, `C14`, `C16`, `C25` | Agent asks for purpose even when the user already supplied it, or ignores a later turn that supplied it. |
| Premature submission | `C18` | Policy-only visa question should clarify, but agent submits an `在职证明` application. |
| Wrong bus direction | `C23` | User asks `总部回研发园`, but answer gives `研发园→总部`; `forbidden_facts` includes `"研发园→总部"`. |
| Duration conflict | `C7`, `C20` | Answer states `5 个工作日` instead of `1 个工作日`; `human_faithfulness: 3`, `human_intent_accuracy: 2`. `C7` notes that the rubric gained an explicit duration-conflict rule and live judge prompt v3 agrees. |
| Copies conflict | `C26` | Answer states `2份` instead of default `1份`; `human_faithfulness: 3`, `human_intent_accuracy: 2`. `C26` notes that the rubric gained a copies-conflict rule. |

Several records in `C11`–`C30` include:

`"Synthetic expansion 2027-01-01 (model-authored labels, pending real human review)"`

Treat those labels as provisional until reviewed by a human labeler.

## Human labeling workflow

Use `data/human_labeling_template.json` as the starting point for new human-labeled calibration cases.

`H1` contains placeholders:

- `input`: `"（替换为真实用户问法）"`
- `turns`: `["（替换为真实用户问法）"]`
- `expected_intent`: `"bus | proof | unknown"`
- `expected_behavior`: `"answer | clarify"`
- `expected_output`: `"（人工确认的期望行为/参考答案）"`
- `actual_intent`: `"（Agent 实际路由意图）"`
- `actual_output`: `"（Agent 实际回答）"`
- `retrieval_context`: `[]`
- `human_faithfulness`: `null`
- `human_intent_accuracy`: `null`
- `labeler`: `""`
- `labeled_at`: `""`
- `notes`: instructions referencing `docs/calibration.md` and `calibrate_judge.py --fixture <this file>`

To add a labeled case:

1. Replace placeholder `input` and `turns` with the real user utterance sequence.
2. Set `expected_intent` to one of `bus`, `proof`, or `unknown`.
3. Set `expected_behavior` to `answer` or `clarify`.
4. Fill `expected_output`, `required_facts`, and `forbidden_facts`.
5. Record `actual_intent`, `actual_output`, and `retrieval_context` from the run being labeled.
6. Score `human_faithfulness` and `human_intent_accuracy` from 1–5 using `docs/calibration.md`.
7. Fill `labeler` and `labeled_at`.
8. Add `label_note` when a case establishes or changes a rubric rule.

## Integration and execution model

The call graph reports:

- Internal calls: none
- Outgoing calls: none
- Incoming calls: none
- Execution flows: none

This module is therefore integrated by file path rather than by Python imports or function calls. The explicit external command referenced in the data is `calibrate_judge.py --fixture <this file>`. Requirement traceability is provided through `requirement_ids`, currently `FR-22` on `S16`.

## Contributor guidelines

- Keep all files valid JSON arrays of objects.
- Use stable, unique `id` values within each file.
- Prefer `turns` as the canonical conversation representation; use `input` only as a readable summary where the file schema includes it.
- For bus cases, verify route direction and v2 times:
  - `研发园 → 总部`: `8:00、9:00、13:30、18:30`
  - `总部 → 研发园`: `8:30、10:00、14:00、19:00`
- For proof cases, verify proof type, purpose, copies, approver, and duration against the HR manual context.
- Use `required_facts` and `forbidden_facts` for key factual assertions, especially when stale v1 times or wrong route labels are common failure modes.
- When adding an observed bad case, include `requirement_ids` and `metadata` with `observed_bad_case`, `root_cause`, and `layer`.
- When adding calibration cases, include `retrieval_context` so faithfulness can be judged against what the agent actually retrieved.
- Mark synthetic or model-authored labels clearly in `label_note` until they receive real human review.
- Keep `S16` synchronized between `data/auto_scenarios.json` and `data/observed_bad_cases.json` unless there is a deliberate reason for divergence.

## Known caveats

- There is no schema enforcement inside this module; downstream tooling must tolerate optional fields or validate them externally.
- `observed_bad_case` is a string `"true"` in `S16`, not a boolean.
- `input` and `turns` can differ for multi-turn cases; `turns` is the structured conversation.
- `retrieval_context` contains POC synthetic documents, including an obsolete v1 bus schedule in `C2`. Do not treat every retrieved document as current policy without checking version markers.
- Many `C11`–`C30` labels are synthetic expansions pending real human review.
