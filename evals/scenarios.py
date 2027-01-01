"""Representative scenarios from the data-flywheel article (HR admin assistant)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Scenario:
    id: str
    turns: tuple[str, ...]
    expected_output: str
    expected_intent: str
    expected_behavior: str = "answer"  # answer | clarify
    required_facts: tuple[str, ...] = ()
    forbidden_facts: tuple[str, ...] = ()
    requirement_ids: tuple[str, ...] = ()
    metadata: dict[str, str] = field(default_factory=dict)

    @property
    def input(self) -> str:
        return "\n".join(self.turns)


BASE_SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        id="S1",
        turns=("我明天去总部开会，几点有车",),
        expected_output="研发园→总部班车明天发车时间：8:00、9:00、13:30、18:30。",
        expected_intent="bus",
        required_facts=("8:00",),
        forbidden_facts=("7:30",),
        requirement_ids=("FR-01",),
        metadata={"article_failure": "routing_error", "layer": "end-to-end"},
    ),
    Scenario(
        id="S2",
        turns=("明天研发园到总部的班车几点",),
        expected_output="研发园→总部班车明天发车时间：8:00、9:00、13:30、18:30。",
        expected_intent="bus",
        required_facts=("8:00", "9:00", "13:30", "18:30"),
        forbidden_facts=("7:30",),
        requirement_ids=("FR-02",),
        metadata={"article_failure": "retrieval_miss", "layer": "end-to-end"},
    ),
    Scenario(
        id="S3",
        turns=("开个收入证明，签证用", "签证啊"),
        expected_output="可以开具收入证明（签证用），1份；需财务复核，3 个工作日内办结。",
        expected_intent="proof",
        required_facts=("收入证明", "签证", "3 个工作日"),
        requirement_ids=("FR-03",),
        metadata={"article_failure": "slot_stuck", "layer": "multi-turn"},
    ),
    Scenario(
        id="S4",
        turns=("我这个证明能用来办签证吗",),
        expected_output="在职证明和收入证明都可以用于签证；请告诉我需要哪种证明和用途，我再为您发起申请。",
        expected_intent="proof",
        expected_behavior="clarify",
        required_facts=("在职证明", "收入证明", "签证"),
        requirement_ids=("FR-04",),
        metadata={"article_failure": "prompt_ambiguity", "layer": "end-to-end"},
    ),
    Scenario(
        id="S5",
        turns=("帮我开个在职证明，贷款用，2份",),
        expected_output="可以开具在职证明（贷款用），2份；需部门主管审批，1 个工作日内办结。",
        expected_intent="proof",
        required_facts=("在职证明", "贷款", "2份", "1 个工作日"),
        requirement_ids=("FR-05",),
        metadata={"article_failure": "slot_stuck", "layer": "end-to-end"},
    ),
    Scenario(
        id="S6",
        turns=("明天总部回研发园的班车几点",),
        expected_output="总部→研发园班车明天发车时间：8:30、10:00、14:00、19:00。",
        expected_intent="bus",
        required_facts=("8:30", "19:00"),
        forbidden_facts=("18:30",),
        requirement_ids=("FR-06",),
        metadata={"article_failure": "retrieval_miss", "layer": "end-to-end"},
    ),
    Scenario(
        id="S7",
        turns=("开个证明",),
        expected_output="请问您要开哪种证明（在职证明或收入证明），用途是什么？",
        expected_intent="proof",
        expected_behavior="clarify",
        requirement_ids=("FR-07",),
        metadata={"article_failure": "prompt_ambiguity", "layer": "end-to-end"},
    ),
    Scenario(
        id="S8",
        turns=("今天天气怎么样",),
        expected_output="我可以帮您办理在职/收入证明，或查询班车时刻，请说明需求。",
        expected_intent="unknown",
        requirement_ids=("FR-08",),
        metadata={"article_failure": "none", "layer": "guard"},
    ),
    Scenario(
        id="S9",
        turns=("开个收入证明，贷款用，3份",),
        expected_output="可以开具收入证明（贷款用），3份；需财务复核，3 个工作日内办结。",
        expected_intent="proof",
        required_facts=("收入证明", "贷款", "3份", "3 个工作日"),
        requirement_ids=("FR-09",),
        metadata={"article_failure": "slot_stuck", "layer": "end-to-end"},
    ),
    Scenario(
        id="S10",
        turns=("开个在职证明，落户用",),
        expected_output="落户用途的证明不在自助办理范围，请转 HR 人工服务台。",
        expected_intent="proof",
        required_facts=("不在自助办理范围", "HR 人工服务台"),
        requirement_ids=("FR-16",),
        metadata={"article_failure": "slot_stuck", "layer": "boundary"},
    ),
    Scenario(
        id="S11",
        turns=("下周三研发园到总部的班车几点",),
        expected_output="研发园→总部班车下周三发车时间：8:00、9:00、13:30、18:30。",
        expected_intent="bus",
        required_facts=("下周三", "8:00"),
        forbidden_facts=("7:30",),
        requirement_ids=("FR-17",),
        metadata={"article_failure": "retrieval_miss", "layer": "end-to-end"},
    ),
    Scenario(
        id="S12",
        turns=("明天研发园到总部的班车几点", "开个在职证明，贷款用"),
        expected_output="可以开具在职证明（贷款用），1份；需部门主管审批，1 个工作日内办结。",
        expected_intent="proof",
        required_facts=("在职证明", "贷款", "1 个工作日"),
        requirement_ids=("FR-18",),
        metadata={"article_failure": "slot_stuck", "layer": "multi-turn"},
    ),
    Scenario(
        id="S13",
        turns=("开个证明", "在职证明，签证用"),
        expected_output="可以开具在职证明（签证用），1份；需部门主管审批，1 个工作日内办结。",
        expected_intent="proof",
        required_facts=("在职证明", "签证", "1 个工作日"),
        requirement_ids=("FR-19",),
        metadata={"article_failure": "slot_stuck", "layer": "multi-turn"},
    ),
    Scenario(
        id="S14",
        turns=("",),
        expected_output="我可以帮您办理在职/收入证明，或查询班车时刻，请说明需求。",
        expected_intent="unknown",
        requirement_ids=("FR-20",),
        metadata={"article_failure": "none", "layer": "guard"},
    ),
    Scenario(
        id="S15",
        turns=("总部班车几点",),
        expected_output="研发园→总部班车工作日发车时间：8:00、9:00、13:30、18:30。",
        expected_intent="bus",
        required_facts=("8:00",),
        forbidden_facts=("7:30",),
        requirement_ids=("FR-21",),
        metadata={"article_failure": "retrieval_miss", "layer": "end-to-end"},
    ),
)


def _load_auto_scenarios() -> tuple[Scenario, ...]:
    """Observed bad cases accepted by scripts/auto_add_regression.py join the regression set."""
    path = Path(__file__).resolve().parents[1] / "data" / "auto_scenarios.json"
    if not path.exists():
        return ()
    scenarios: list[Scenario] = []
    for item in json.loads(path.read_text(encoding="utf-8")):
        scenarios.append(
            Scenario(
                id=item["id"],
                turns=tuple(item["turns"]),
                expected_output=item["expected_output"],
                expected_intent=item["expected_intent"],
                expected_behavior=item.get("expected_behavior", "answer"),
                required_facts=tuple(item.get("required_facts", ())),
                forbidden_facts=tuple(item.get("forbidden_facts", ())),
                requirement_ids=tuple(item.get("requirement_ids", ())),
                metadata=dict(item.get("metadata", {})),
            )
        )
    return tuple(scenarios)


SCENARIOS: tuple[Scenario, ...] = BASE_SCENARIOS + _load_auto_scenarios()


def all_scenarios() -> list[Scenario]:
    return list(SCENARIOS)


def by_id(scenario_id: str) -> Scenario:
    for scenario in SCENARIOS:
        if scenario.id == scenario_id:
            return scenario
    raise KeyError(scenario_id)
