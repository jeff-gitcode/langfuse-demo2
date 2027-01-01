# Other — knowledge

## Purpose

The **Other — knowledge** module is a static, Chinese-language knowledge module under `data/knowledge/`. It contains POC synthetic policy content used as source material for employee-facing answers about:

- Company shuttle bus schedules and riding rules.
- HR certificate/proof issuance rules, approvals, and service boundaries.

This module does **not** implement runtime behavior. It has no functions, classes, imports, APIs, or execution flow. Its value is the accuracy, structure, and wording of the Markdown knowledge files.

> The content is explicitly labeled **POC 合成数据**. Treat it as synthetic demonstration data, not authoritative production policy.

## How it works

The module works by storing policy facts as Markdown documents:

- Headings define topics and sections.
- Bullet lists define rules, allowed uses, approvals, and boundaries.
- Exact Chinese terminology is part of the effective data contract.

There is no parsing layer, validation layer, scheduler, OA integration, or application submission logic in this module. Any consumer of this knowledge must read the Markdown files directly or through logic implemented elsewhere in the codebase.

## Code-level surface

There are no function names, class names, or executable code patterns in this module.

Call graph and execution flow status:

- Internal calls: none.
- Outgoing calls: none.
- Incoming calls: none.
- Execution flows: no execution flows detected.

Because the call graph has no edges, this module has no direct runtime dependency on other modules, and no other module is shown as directly calling it.

## Key components

| File | Scope | Version / effective date | Main content |
| --- | --- | --- | --- |
| `data/knowledge/bus_timetable.md` | Shuttle bus timetable and riding rules | `v2`, effective `2026-11-01` | Routes, working-day departure times, holiday suspension, OA reservation rule, route alias |
| `data/knowledge/hr_handbook.md` | HR handbook, Chapter 3 proof issuance | POC synthetic data; no explicit version or effective date | Proof types, allowed purposes, approvals, turnaround times, copy defaults, application boundaries |

## Bus timetable reference

Source: `data/knowledge/bus_timetable.md`

### Routes and working-day departures

| Route | Working-day departure times |
| --- | --- |
| 研发园 → 总部 | `8:00`, `9:00`, `13:30`, `18:30` |
| 总部 → 研发园 | `8:30`, `10:00`, `14:00`, `19:00` |

### Riding rules

- **Holiday suspension**: 节假日停运. No bus service on holidays.
- **Reservation**: 乘车需提前 1 个工作日在 OA 预约. Employees must reserve in OA at least one working day in advance.
- **Route alias**: 总部班车即通勤车，两种叫法指同一线路. “总部班车” and “通勤车” refer to the same shuttle route and should be treated as equivalent terms.

### Decision rules encoded in prose

| Condition | Encoded rule |
| --- | --- |
| Date is a holiday | No shuttle service. |
| Employee asks about “总部班车” or “通勤车” | Treat both as the same shuttle route. |
| Reservation is not made at least 1 working day in advance in OA | Does not satisfy the stated reservation rule. |
| Route direction is needed | Use the direction-specific working-day departure list above. |

The file does not include a holiday calendar, OA workflow details, route duration, boarding locations, or handling for special exceptions.

## HR handbook reference

Source: `data/knowledge/hr_handbook.md`

The HR content is organized under **第 3 章 证明开具**.

### 3.1 可开具的证明类型

| Proof type | Meaning |
| --- | --- |
| 在职证明 | Proves the employee’s current employment status and position information. |
| 收入证明 | Proves the employee’s pre-tax income over the recent 12 months. |
| 其他用途（如落户、担保） | Not in self-service scope; route to HR 人工服务台. |

### 3.2 用途与审批

| Proof type | Required information | Approval / review | Turnaround |
| --- | --- | --- | --- |
| 在职证明 | Purpose, e.g. 签证、贷款、租房、入职背调等 | 部门主管审批 | 1 个工作日内办结 |
| 收入证明 | Purpose, e.g. 签证、贷款、租房等 | 财务复核 | 3 个工作日内办结 |

Copy count:

- Default: `1` copy.
- Employees may specify the required number of copies when applying.

### 3.3 办理边界

| Scenario | Required behavior |
| --- | --- |
| Visa purpose | Both 在职证明 and 收入证明 may be used for visa applications. |
| Before submitting an application | Must confirm proof type, purpose, and copy count. |
| Missing proof type, purpose, or copy count | Ask the employee to confirm first; do not directly submit the application. |
| Employee only asks whether a proof can be used for a purpose | Answer the policy question and confirm needs; do not submit an application. |
| Other purposes such as 落户 or 担保 | Outside self-service scope; direct to HR 人工服务台. |

The file does not define proof templates, a submission API, an approval workflow implementation, a maximum copy count, or an effective date for the HR policy.

## Connections to the rest of the codebase

This module is a passive knowledge source. Based on the provided call graph and execution flow data:

- It does not call other modules.
- It is not called by other modules.
- It has no detected execution flows.
- It defines no API or programmatic interface.

Any integration with this module must therefore be implemented outside these Markdown files by reading and interpreting the content. No such integration is present in this module.

## Data contract and contributor guidance

The de facto schema is the Markdown structure itself. When editing these files:

1. **Preserve exact Chinese policy terms** such as `在职证明`, `收入证明`, `部门主管审批`, `财务复核`, `HR 人工服务台`, `总部班车`, and `通勤车`.
2. **Keep section headings stable** where possible, especially `## 线路`, `## 乘车规则`, and the HR sections `### 3.1`, `### 3.2`, and `### 3.3`.
3. **Update effective dates and version labels** when policy values change. `bus_timetable.md` currently declares `v2 生效日期 2026-11-01`; a timetable change should bump the version and effective date.
4. **Update related HR sections together.** Adding or changing a proof type requires checking `3.1 可开具的证明类型`, `3.2 用途与审批`, and `3.3 办理边界` for consistency.
5. **Do not encode executable behavior here.** This module contains policy text only; workflow, scheduling, and OA integration belong elsewhere if implemented.
6. **Keep the POC synthetic data label** unless the content is reviewed and promoted to production policy.

## Useful indexing terms

Maintain these terms for search, retrieval, or manual lookup:

- Bus: `班车`, `通勤车`, `总部班车`, `研发园`, `总部`, `工作日`, `节假日停运`, `OA 预约`, `提前 1 个工作日`.
- HR proofs: `证明开具`, `在职证明`, `收入证明`, `签证`, `贷款`, `租房`, `入职背调`, `落户`, `担保`, `部门主管审批`, `财务复核`, `HR 人工服务台`, `份数`.
- Behavioral constraints: `信息不全`, `先向员工确认`, `不得直接提交申请`, `只解答政策并确认需求`, `不提交申请`.

## Known boundaries

- No holiday calendar is provided for interpreting `节假日停运` or working-day calculations.
- No OA API, reservation implementation, or confirmation workflow is defined.
- No HR application submission, approval routing, or document generation is implemented.
- No production policy metadata is provided for `hr_handbook.md`.
- No route duration, boarding point, capacity, or exception policy is provided for shuttle buses.
- No maximum copy count or document template is provided for HR proofs.
