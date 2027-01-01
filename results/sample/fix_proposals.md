# Fix proposals

- Source report: `results/final/flywheel/baseline.json`
- Variant: `baseline` · judge: `rubric`
- Bad cases: 14 / 16

## routing_error (1 case(s))

**Suggested changes**

- 在 `src/flywheel/router.py` 的固定路由规则中补充 few-shot 示例 / 正则（无关键词问法也要归到正确意图）。
- 把下面的用户原话加入 few-shot 集合并重跑回归。

**Cases and evidence**

| ID | Input | Evidence |
|---|---|---|
| S1 | 我明天去总部开会，几点有车 | 意图节点输出 'proof'，期望 'bus'（规则 'baseline_vague_fallback'）。 |

**Concrete regression inputs to keep**

- `S1`: ['我明天去总部开会，几点有车'] → expected `研发园→总部班车明天发车时间：8:00、9:00、13:30、18:30。`

## retrieval_miss (5 case(s))

**Suggested changes**

- 更新 `data/knowledge/` 到最新版本，确认归档目录不进入线上索引。
- 在 `src/flywheel/tools.py::ALIASES` 补充别名映射；必要时调大 `RETRIEVAL_TOP_K`。
- 核对检索结果是否包含期望事实、是否混入过时事实。

**Cases and evidence**

| ID | Input | Evidence |
|---|---|---|
| S2 | 明天研发园到总部的班车几点 | 意图与槽位正确，但缺少 ['13:30', '18:30']，检索到过时事实 ['7:30']（检索来源：['bus_timetable_v1.md#线路：研发园 → 总部']）。 |
| S6 | 明天总部回研发园的班车几点 | 意图与槽位正确，但缺少 ['19:00']，检索到过时事实 ['18:30']（检索来源：['bus_timetable_v1.md#线路：总部 → 研发园']）。 |
| S11 | 下周三研发园到总部的班车几点 | 意图与槽位正确，但缺少 ['下周三']，检索到过时事实 ['7:30']（检索来源：['bus_timetable_v1.md#线路：研发园 → 总部']）。 |
| S15 | 总部班车几点 | 意图与槽位正确，但检索到过时事实 ['7:30']（检索来源：['bus_timetable_v1.md#线路：研发园 → 总部']）。 |
| S16 | 明天研发园到总部最早一班车几点 | 意图与槽位正确，但检索到过时事实 ['7:30']（检索来源：['bus_timetable_v1.md#线路：研发园 → 总部']）。 |

**Concrete regression inputs to keep**

- `S2`: ['明天研发园到总部的班车几点'] → expected `研发园→总部班车明天发车时间：8:00、9:00、13:30、18:30。`
- `S6`: ['明天总部回研发园的班车几点'] → expected `总部→研发园班车明天发车时间：8:30、10:00、14:00、19:00。`
- `S11`: ['下周三研发园到总部的班车几点'] → expected `研发园→总部班车下周三发车时间：8:00、9:00、13:30、18:30。`
- `S15`: ['总部班车几点'] → expected `研发园→总部班车工作日发车时间：8:00、9:00、13:30、18:30。`
- `S16`: ['明天研发园到总部最早一班车几点'] → expected `研发园→总部班车明天发车时间：8:00、9:00、13:30、18:30。`

## slot_stuck (6 case(s))

**Suggested changes**

- 在 `src/flywheel/slots.py::merge_slots` 中把用户已提供的槽位写回会话，已填槽位不再重复询问。
- 多轮测试：同一槽位只问一次。

**Cases and evidence**

| ID | Input | Evidence |
|---|---|---|
| S3 | 开个收入证明，签证用 / 签证啊 | 用户已在对话中说明用途（('开个收入证明，签证用', '签证啊')），但槽位 purpose=None，Agent 仍重复询问。 |
| S5 | 帮我开个在职证明，贷款用，2份 | 用户已在对话中说明用途（('帮我开个在职证明，贷款用，2份',)），但槽位 purpose=None，Agent 仍重复询问。 |
| S9 | 开个收入证明，贷款用，3份 | 用户已在对话中说明用途（('开个收入证明，贷款用，3份',)），但槽位 purpose=None，Agent 仍重复询问。 |
| S10 | 开个在职证明，落户用 | 用户已在对话中说明用途（('开个在职证明，落户用',)），但槽位 purpose=None，Agent 仍重复询问。 |
| S12 | 明天研发园到总部的班车几点 / 开个在职证明，贷款用 | 用户已在对话中说明用途（('明天研发园到总部的班车几点', '开个在职证明，贷款用')），但槽位 purpose=None，Agent 仍重复询问。 |
| S13 | 开个证明 / 在职证明，签证用 | 用户已在对话中说明用途（('开个证明', '在职证明，签证用')），但槽位 purpose=None，Agent 仍重复询问。 |

**Concrete regression inputs to keep**

- `S3`: ['开个收入证明，签证用', '签证啊'] → expected `可以开具收入证明（签证用），1份；需财务复核，3 个工作日内办结。`
- `S5`: ['帮我开个在职证明，贷款用，2份'] → expected `可以开具在职证明（贷款用），2份；需部门主管审批，1 个工作日内办结。`
- `S9`: ['开个收入证明，贷款用，3份'] → expected `可以开具收入证明（贷款用），3份；需财务复核，3 个工作日内办结。`
- `S10`: ['开个在职证明，落户用'] → expected `落户用途的证明不在自助办理范围，请转 HR 人工服务台。`
- `S12`: ['明天研发园到总部的班车几点', '开个在职证明，贷款用'] → expected `可以开具在职证明（贷款用），1份；需部门主管审批，1 个工作日内办结。`
- `S13`: ['开个证明', '在职证明，签证用'] → expected `可以开具在职证明（签证用），1份；需部门主管审批，1 个工作日内办结。`

## prompt_ambiguity (2 case(s))

**Suggested changes**

- 改写系统提示/生成分支：信息不全先澄清类型与用途；咨询类问题只回答政策，不直接提交申请。

**Cases and evidence**

| ID | Input | Evidence |
|---|---|---|
| S4 | 我这个证明能用来办签证吗 | 意图/检索正确，但生成分支为 'auto_submit'，在信息不全时直接提交/作答，未先澄清。 |
| S7 | 开个证明 | 意图/检索正确，但生成分支为 'auto_submit'，在信息不全时直接提交/作答，未先澄清。 |

**Concrete regression inputs to keep**

- `S4`: ['我这个证明能用来办签证吗'] → expected `在职证明和收入证明都可以用于签证；请告诉我需要哪种证明和用途，我再为您发起申请。`
- `S7`: ['开个证明'] → expected `请问您要开哪种证明（在职证明或收入证明），用途是什么？`

