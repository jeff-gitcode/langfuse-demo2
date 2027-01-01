"""Intent router for the HR admin assistant (开证明 vs 查班车)."""

from __future__ import annotations

import re

BUS_STRONG = ("班车", "通勤车", "时刻表", "发车")
PROOF_WORDS = ("证明", "在职", "收入", "签证", "贷款", "租房", "背调", "落户", "担保")
LOCATION_WORDS = ("总部", "研发园")
TIME_OR_CAR = ("几点", "有车", "车", "发车", "时间", "怎么去", "来得及")
FALLBACK_PROOF_HINTS = ("总部", "研发园", "开会", "几点", "有车", "时间")

# Fixed router: the few-shot rule learned from the article's bad case.
# "我明天去总部开会，几点有车" has no "班车" keyword but still means bus lookup.
_BUS_PATTERN = re.compile(
    r"(去|到|回|从|前往).{0,8}(总部|研发园).{0,12}(几点|有车|车|发车|怎么去|来得及|时间)"
    r"|(总部|研发园).{0,8}(回|去|到).{0,8}(研发园|总部).{0,8}(几点|车|发车|时间)"
)


def classify(query: str, *, fix_router: bool) -> dict[str, object]:
    text = query.strip()
    if fix_router and _BUS_PATTERN.search(text):
        return {"intent": "bus", "confidence": 0.9, "matched_rule": "few_shot_location_time_rule"}
    if any(word in text for word in BUS_STRONG):
        return {"intent": "bus", "confidence": 0.95, "matched_rule": "bus_keyword"}
    if any(word in text for word in PROOF_WORDS):
        return {"intent": "proof", "confidence": 0.9, "matched_rule": "proof_keyword"}
    if not fix_router and any(word in text for word in FALLBACK_PROOF_HINTS):
        # Baseline bug: vague fallback routes location/time questions to 开证明.
        return {"intent": "proof", "confidence": 0.55, "matched_rule": "baseline_vague_fallback"}
    return {"intent": "unknown", "confidence": 0.2, "matched_rule": "no_match"}
