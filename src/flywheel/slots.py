"""Slot extraction for certificate requests and shuttle queries."""

from __future__ import annotations

import re

PURPOSE_WORDS = (
    "visa",
    "loan",
    "rental",
    "onboarding",
    "background check",
    "household registration",
    "guarantee",
)
_NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "a": 1, "an": 1}


def _extract_purpose(text: str, *, fix_slots: bool) -> str | None:
    match = re.search(r"purpose(?:\s+is)?\s*[:=]?\s*([a-z][a-z ]{1,24})", text, re.IGNORECASE)
    if match:
        return match.group(1).strip().lower()
    if fix_slots:
        lower = text.lower()
        for word in PURPOSE_WORDS:
            if word in lower:
                return word
    return None


def _extract_copies(text: str) -> int | None:
    match = re.search(r"(\d+)\s*cop(?:y|ies)", text, re.IGNORECASE)
    if match:
        return int(match.group(1))
    match = re.search(r"\b(one|two|three|four|five|a|an)\s+copy\b", text, re.IGNORECASE)
    if match:
        return _NUMBER_WORDS[match.group(1).lower()]
    return None


def _extract_type(text: str) -> str | None:
    lower = text.lower()
    if "income" in lower:
        return "income certificate"
    if "employment" in lower:
        return "employment certificate"
    return None


def _extract_direction(text: str) -> str | None:
    lower = text.lower()
    hq = lower.find("headquarters") if "headquarters" in lower else lower.find("hq")
    park = lower.find("r&d park")
    if hq == -1 and park == -1:
        return None
    if hq != -1 and park != -1:
        return "Headquarters→R&D Park" if hq < park else "R&D Park→Headquarters"
    if hq != -1:
        if any(token in lower for token in ("back to r&d park", "from headquarters", "headquarters to r&d")):
            return "Headquarters→R&D Park"
        return "R&D Park→Headquarters"
    return "R&D Park→Headquarters"


def _extract_date(text: str) -> str | None:
    lower = text.lower()
    for word in ("day after tomorrow", "tomorrow", "today"):
        if word in lower:
            return word
    match = re.search(
        r"\b((?:this|next)\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday))\b",
        text,
        re.IGNORECASE,
    )
    if match:
        return match.group(1)
    match = re.search(
        r"\b((?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2})\b"
        r"|\b(\d{4}-\d{2}-\d{2})\b",
        text,
        re.IGNORECASE,
    )
    if match:
        return match.group(1) or match.group(2)
    return None


def extract_slots(intent: str, query: str, *, fix_slots: bool) -> dict[str, object]:
    text = query.strip()
    if intent == "proof":
        lower = text.lower()
        is_question = bool(re.search(r"\?|\b(can|could|is|does|may|should|would)\b", lower))
        return {
            "proof_type": _extract_type(text),
            "purpose": _extract_purpose(text, fix_slots=fix_slots),
            "copies": _extract_copies(text),
            "is_question": is_question,
        }
    if intent == "bus":
        return {
            "direction": _extract_direction(text),
            "date": _extract_date(text),
        }
    return {}


def merge_slots(previous: dict[str, object], extracted: dict[str, object], *, fix_slots: bool) -> dict[str, object]:
    """Fixed variant writes provided slots back into the session (slot state)."""
    if not fix_slots:
        # Baseline bug: the purpose slot is not persisted across turns, so the
        # agent keeps asking "What is the purpose?" even after the employee answers.
        kept = {k: v for k, v in previous.items() if k != "purpose"}
        merged = {**kept, **{k: v for k, v in extracted.items() if v is not None and k != "purpose"}}
        merged.pop("purpose", None)
        return merged
    merged = dict(previous)
    for key, value in extracted.items():
        if value is not None and value is not False:
            merged[key] = value
        elif key not in merged:
            merged[key] = value
    # A new intent resets slots that belong to the other flow.
    if extracted.get("direction") is not None:
        for key in ("proof_type", "purpose", "copies", "is_question"):
            merged.pop(key, None)
    if extracted.get("proof_type") is not None or extracted.get("purpose") is not None:
        for key in ("direction", "date"):
            merged.pop(key, None)
    return merged
