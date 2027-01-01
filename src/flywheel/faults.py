"""Opt-in faults used as negative controls and in the regression demo."""

from __future__ import annotations

FAULTS = ("wrong_answer", "router_misroute", "retrieval_miss", "slot_stuck", "prompt_ambiguity")

FAULT_ROOT_CAUSE = {
    "router_misroute": "routing_error",
    "retrieval_miss": "retrieval_miss",
    "slot_stuck": "slot_stuck",
    "prompt_ambiguity": "prompt_ambiguity",
}


def validate_fault(fault: str | None) -> None:
    if fault is not None and fault not in FAULTS:
        raise ValueError(f"Unknown fault {fault!r}; expected one of {FAULTS}")
