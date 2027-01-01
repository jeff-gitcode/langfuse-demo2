"""Slot extraction for proof requests and bus queries."""

from __future__ import annotations

import re

PURPOSE_WORDS = ("签证", "贷款", "租房", "入职", "背调", "落户", "担保")
_CN_NUMBERS = {"一": 1, "两": 2, "二": 2, "三": 3, "四": 4, "五": 5}


def _extract_purpose(text: str, *, fix_slots: bool) -> str | None:
    match = re.search(r"用途(?:是|为|[:：])\s*([\u4e00-\u9fff]{2,6})", text)
    if match:
        return match.group(1)
    if fix_slots:
        for word in PURPOSE_WORDS:
            if word in text:
                return word
    return None


def _extract_copies(text: str) -> int | None:
    match = re.search(r"(\d+)\s*份", text)
    if match:
        return int(match.group(1))
    match = re.search(r"([一两二三四五])\s*份", text)
    if match:
        return _CN_NUMBERS[match.group(1)]
    return None


def _extract_type(text: str) -> str | None:
    if "收入" in text:
        return "收入证明"
    if "在职" in text:
        return "在职证明"
    return None


def _extract_direction(text: str) -> str | None:
    if "总部" in text and "研发园" in text:
        if text.index("总部") < text.index("研发园"):
            return "总部→研发园"
        return "研发园→总部"
    if "总部" in text:
        if any(token in text for token in ("回研发园", "总部回", "从总部")):
            return "总部→研发园"
        return "研发园→总部"
    if "研发园" in text:
        return "研发园→总部"
    return None


def _extract_date(text: str) -> str | None:
    for word in ("明天", "今天", "后天"):
        if word in text:
            return word
    match = re.search(r"(\d{1,2}月\d{1,2}日|\d{4}-\d{2}-\d{2}|下周[一二三四五六日天]|本周[一二三四五六日天])", text)
    return match.group(1) if match else None


def extract_slots(intent: str, query: str, *, fix_slots: bool) -> dict[str, object]:
    text = query.strip()
    if intent == "proof":
        return {
            "proof_type": _extract_type(text),
            "purpose": _extract_purpose(text, fix_slots=fix_slots),
            "copies": _extract_copies(text),
            "is_question": any(token in text for token in ("吗", "能否", "能不能", "是否", "可以吗")),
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
        # agent keeps asking "请问用途是什么？" even after the employee answers.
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
