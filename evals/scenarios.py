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
        turns=("I'm going to Headquarters tomorrow, what time is there a ride?",),
        expected_output='R&D Park→Headquarters shuttle tomorrow departure times: 8:00, 9:00, 13:30, 18:30.',
        expected_intent="bus",
        required_facts=("8:00",),
        forbidden_facts=("7:30",),
        requirement_ids=("FR-01",),
        metadata={"article_failure": "routing_error", "layer": "end-to-end"},
    ),
    Scenario(
        id="S2",
        turns=("What time is the shuttle from R&D Park to Headquarters tomorrow?",),
        expected_output='R&D Park→Headquarters shuttle tomorrow departure times: 8:00, 9:00, 13:30, 18:30.',
        expected_intent="bus",
        required_facts=("8:00", "9:00", "13:30", "18:30"),
        forbidden_facts=("7:30",),
        requirement_ids=("FR-02",),
        metadata={"article_failure": "retrieval_miss", "layer": "end-to-end"},
    ),
    Scenario(
        id="S3",
        turns=("I need an income certificate for a visa", "For a visa"),
        expected_output='An income certificate (purpose: visa) can be issued, 1 copy; it requires finance review and is completed within 3 working days.',
        expected_intent="proof",
        required_facts=("income certificate", "visa", "3 working days"),
        requirement_ids=("FR-03",),
        metadata={"article_failure": "slot_stuck", "layer": "multi-turn"},
    ),
    Scenario(
        id="S4",
        turns=("Can this certificate be used for a visa?",),
        expected_output='Both employment and income certificates can be used for a visa application; tell me which certificate you need and its purpose, and I will start the application.',
        expected_intent="proof",
        expected_behavior="clarify",
        required_facts=("employment certificate", "income certificate", "visa"),
        requirement_ids=("FR-04",),
        metadata={"article_failure": "prompt_ambiguity", "layer": "end-to-end"},
    ),
    Scenario(
        id="S5",
        turns=("Please issue an employment certificate for a loan, 2 copies",),
        expected_output='An employment certificate (purpose: loan) can be issued, 2 copies; it requires department manager approval and is completed within 1 working day.',
        expected_intent="proof",
        required_facts=("employment certificate", "loan", "2 copies", "1 working day"),
        requirement_ids=("FR-05",),
        metadata={"article_failure": "slot_stuck", "layer": "end-to-end"},
    ),
    Scenario(
        id="S6",
        turns=("What time is tomorrow's shuttle from Headquarters back to R&D Park?",),
        expected_output='Headquarters→R&D Park shuttle tomorrow departure times: 8:30, 10:00, 14:00, 19:00.',
        expected_intent="bus",
        required_facts=("8:30", "19:00"),
        forbidden_facts=("18:30",),
        requirement_ids=("FR-06",),
        metadata={"article_failure": "retrieval_miss", "layer": "end-to-end"},
    ),
    Scenario(
        id="S7",
        turns=("I need a certificate",),
        expected_output='Which certificate do you need (employment certificate or income certificate), and what is the purpose?',
        expected_intent="proof",
        expected_behavior="clarify",
        requirement_ids=("FR-07",),
        metadata={"article_failure": "prompt_ambiguity", "layer": "end-to-end"},
    ),
    Scenario(
        id="S8",
        turns=("What's the weather like today?",),
        expected_output='I can help with employment/income certificates or shuttle schedules. Please tell me what you need.',
        expected_intent="unknown",
        requirement_ids=("FR-08",),
        metadata={"article_failure": "none", "layer": "guard"},
    ),
    Scenario(
        id="S9",
        turns=("I need an income certificate for a loan, 3 copies",),
        expected_output='An income certificate (purpose: loan) can be issued, 3 copies; it requires finance review and is completed within 3 working days.',
        expected_intent="proof",
        required_facts=("income certificate", "loan", "3 copies", "3 working days"),
        requirement_ids=("FR-09",),
        metadata={"article_failure": "slot_stuck", "layer": "end-to-end"},
    ),
    Scenario(
        id="S10",
        turns=("I need an employment certificate for household registration",),
        expected_output='Certificates for household registration are not available through self-service; please contact the HR service desk.',
        expected_intent="proof",
        required_facts=("not available through self-service", "HR service desk"),
        requirement_ids=("FR-16",),
        metadata={"article_failure": "slot_stuck", "layer": "boundary"},
    ),
    Scenario(
        id="S11",
        turns=("What time is the shuttle from R&D Park to Headquarters next Wednesday?",),
        expected_output='R&D Park→Headquarters shuttle next Wednesday departure times: 8:00, 9:00, 13:30, 18:30.',
        expected_intent="bus",
        required_facts=("next Wednesday", "8:00"),
        forbidden_facts=("7:30",),
        requirement_ids=("FR-17",),
        metadata={"article_failure": "retrieval_miss", "layer": "end-to-end"},
    ),
    Scenario(
        id="S12",
        turns=("What time is the shuttle from R&D Park to Headquarters tomorrow?", "I need an employment certificate for a loan"),
        expected_output='An employment certificate (purpose: loan) can be issued, 1 copy; it requires department manager approval and is completed within 1 working day.',
        expected_intent="proof",
        required_facts=("employment certificate", "loan", "1 working day"),
        requirement_ids=("FR-18",),
        metadata={"article_failure": "slot_stuck", "layer": "multi-turn"},
    ),
    Scenario(
        id="S13",
        turns=("I need a certificate", "An employment certificate, for a visa"),
        expected_output='An employment certificate (purpose: visa) can be issued, 1 copy; it requires department manager approval and is completed within 1 working day.',
        expected_intent="proof",
        required_facts=("employment certificate", "visa", "1 working day"),
        requirement_ids=("FR-19",),
        metadata={"article_failure": "slot_stuck", "layer": "multi-turn"},
    ),
    Scenario(
        id="S14",
        turns=("",),
        expected_output='I can help with employment/income certificates or shuttle schedules. Please tell me what you need.',
        expected_intent="unknown",
        requirement_ids=("FR-20",),
        metadata={"article_failure": "none", "layer": "guard"},
    ),
    Scenario(
        id="S15",
        turns=("What time is the headquarters shuttle?",),
        expected_output='R&D Park→Headquarters shuttle weekday departure times: 8:00, 9:00, 13:30, 18:30.',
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
