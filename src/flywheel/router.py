"""Intent router for the HR admin assistant (certificates vs shuttle)."""

from __future__ import annotations

import re

BUS_STRONG = ("shuttle", "commuter", "timetable", "departure", "departures")
PROOF_WORDS = (
    "certificate",
    "employment",
    "income",
    "visa",
    "loan",
    "rental",
    "onboarding",
    "background check",
    "household registration",
    "guarantee",
)
LOCATION_WORDS = ("headquarters", "hq", "r&d park")
TIME_OR_CAR = ("what time", "when", "ride", "leave", "leaves", "depart", "departs", "time")
FALLBACK_PROOF_HINTS = ("headquarters", "hq", "r&d park", "meeting", "what time", "ride", "time")

# Fixed router: the few-shot rule learned from the article's bad case.
# "I'm going to Headquarters tomorrow, what time is there a ride?" has no "shuttle"
# keyword but still means a shuttle lookup.
_BUS_PATTERN = re.compile(
    r"(?:to|from|at|back to|toward|towards)\s+(?:the\s+)?(?:headquarters|hq|r&d park)"
    r".{0,40}(?:what time|when|ride|leave|leaves|depart|departs|run|runs|time)"
    r"|(?:headquarters|hq|r&d park).{0,40}(?:what time|when|is there a ride|a ride|leave|depart|time)",
    re.IGNORECASE,
)


def classify(query: str, *, fix_router: bool) -> dict[str, object]:
    text = query.strip()
    lower = text.lower()
    if fix_router and _BUS_PATTERN.search(lower):
        return {"intent": "bus", "confidence": 0.9, "matched_rule": "few_shot_location_time_rule"}
    if any(word in lower for word in BUS_STRONG):
        return {"intent": "bus", "confidence": 0.95, "matched_rule": "bus_keyword"}
    if any(word in lower for word in PROOF_WORDS):
        return {"intent": "proof", "confidence": 0.9, "matched_rule": "proof_keyword"}
    if not fix_router and any(word in lower for word in FALLBACK_PROOF_HINTS):
        # Baseline bug: vague fallback routes location/time questions to certificates.
        return {"intent": "proof", "confidence": 0.55, "matched_rule": "baseline_vague_fallback"}
    return {"intent": "unknown", "confidence": 0.2, "matched_rule": "no_match"}
