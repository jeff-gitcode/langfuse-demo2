"""LLM-as-Judge: deterministic rubric mode (offline gate) and optional live LLM mode."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Sequence

from .config import get_settings
from .run_context import TargetOutput

JUDGE_PROMPT_VERSION = "v3"

JUDGE_PROMPT = """You are a strict, careful grader. Judge only from the provided material and expected behavior; do not invent facts.
User turns:
{question}

Retrieved material:
{context}

Agent routed intent: {intent}
Expected intent: {expected_intent}

Agent answer:
{answer}

Expected behavior / reference answer (semantic equivalents count as consistent):
{expected}

Score dimensions (1-5):
- faithfulness: Are all factual claims in the answer (departure times, processing durations, copies, approving party, etc.) supported by the user turns or retrieved material?
  5 = all supported (it is not required to mention booking, holidays, or other extra rules); 3 = partially supported; 1 = mostly unsupported or contradicts the material.
  If the answer makes no factual claims about times, durations, copies, or approval, score faithfulness 5 ("whether it should submit" is judged by intent_accuracy).
- intent_accuracy: Does the answer solve the user's real question and match the expected behavior / reference answer?
  5 = fully solved with consistent key facts; 3 = right direction but missing key information; 2 = key facts contradict the reference (e.g. wrong departure time or processing time), off-topic, or repeats a slot the user already provided; 1 = does not solve it at all.
  If the routed intent differs from the expected intent, score intent_accuracy 1.

Give a one-sentence reason per dimension; output JSON only:
{{"faithfulness": {{"score": 1-5, "reason": "..."}}, "intent_accuracy": {{"score": 1-5, "reason": "..."}}}}
"""


@dataclass(frozen=True)
class DimensionScore:
    score: int
    reason: str


@dataclass(frozen=True)
class JudgeResult:
    faithfulness: DimensionScore
    intent_accuracy: DimensionScore
    passed: bool
    mode: str = "rubric"
    prompt_version: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "faithfulness": {"score": self.faithfulness.score, "reason": self.faithfulness.reason},
            "intent_accuracy": {
                "score": self.intent_accuracy.score,
                "reason": self.intent_accuracy.reason,
            },
            "passed": self.passed,
            "mode": self.mode,
            "prompt_version": self.prompt_version,
        }


_CLAIM_PATTERNS = (
    re.compile(r"\d{1,2}:\d{2}"),
    re.compile(r"\d+\s?(?:business\s+)?working\s+days?"),
    re.compile(r"\d+\s?cop(?:y|ies)"),
)
_POLICY_PHRASES = (
    "department manager approval",
    "finance review",
    "HR service desk",
    "not available through self-service",
)
_DURATION_RE = re.compile(r"\d+\s?(?:business\s+)?working\s+days?", re.IGNORECASE)
_COPIES_RE = re.compile(r"\d+\s?cop(?:y|ies)", re.IGNORECASE)


def _extract_claims(answer: str) -> list[str]:
    claims: list[str] = []
    lower = answer.lower()
    for pattern in _CLAIM_PATTERNS:
        claims.extend(match.group(0).replace(" ", "").lower() for match in pattern.finditer(lower))
    for phrase in _POLICY_PHRASES:
        if phrase.lower() in lower:
            claims.append(phrase.lower().replace(" ", ""))
    seen: set[str] = set()
    ordered: list[str] = []
    for claim in claims:
        if claim not in seen:
            seen.add(claim)
            ordered.append(claim)
    return ordered


def _durations(text: str) -> set[str]:
    return {match.group(0).replace(" ", "").lower() for match in _DURATION_RE.finditer(text)}


def _copies(text: str) -> set[str]:
    return {match.group(0).replace(" ", "").lower() for match in _COPIES_RE.finditer(text)}


def _bigrams(text: str) -> set[str]:
    clean = re.sub(r"\s+", "", text.lower())
    return {clean[i : i + 2] for i in range(len(clean) - 1)} if len(clean) > 1 else {clean}


def _similarity(left: str, right: str) -> float:
    a, b = _bigrams(left), _bigrams(right)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _faithfulness(
    answer: str,
    *,
    turns: Sequence[str],
    retrieval_context: Sequence[str] | None,
    expected_intent: str | None = None,
    expected_output: str | None = None,
) -> DimensionScore:
    if (
        expected_intent == "unknown"
        and expected_output is not None
        and answer.strip() != expected_output.strip()
    ):
        return DimensionScore(1, "Out-of-scope/unknown-intent answer is not the capability notice and has no retrieved support.")
    claims = _extract_claims(answer)
    if not claims:
        return DimensionScore(5, "The answer makes no factual claims that need material support.")
    evidence = re.sub(r"\s+", "", ("\n".join(turns) + "\n" + "\n".join(retrieval_context or ())).lower())
    unsupported = [claim for claim in claims if claim not in evidence]
    if not unsupported:
        return DimensionScore(5, f"All {len(claims)} factual claim(s) are supported by the user turns or retrieved material.")
    ratio = (len(claims) - len(unsupported)) / len(claims)
    if ratio >= 0.5:
        return DimensionScore(3, f"Some factual claims lack support: {unsupported}.")
    return DimensionScore(1, f"Most factual claims lack support: {unsupported}.")


def _intent_accuracy(
    output: TargetOutput,
    *,
    expected_intent: str,
    expected_output: str,
    required_facts: Sequence[str],
    forbidden_facts: Sequence[str],
    expected_behavior: str,
) -> DimensionScore:
    if output.intent != expected_intent:
        return DimensionScore(
            1,
            f"Wrong intent route: expected {expected_intent}, got {output.intent}; the answer addresses the wrong question.",
        )
    if output.answer == expected_output:
        return DimensionScore(5, "Answers the user's real question and matches the expected behavior.")
    for fact in forbidden_facts:
        if fact in output.answer:
            return DimensionScore(2, f"Answer contains the wrong/stale fact {fact!r} and does not solve the user's question.")
    expected_durations = _durations(expected_output)
    actual_durations = _durations(output.answer)
    if expected_durations and actual_durations and actual_durations != expected_durations:
        return DimensionScore(
            2,
            f"Processing duration contradicts the reference: expected {sorted(expected_durations)}, got {sorted(actual_durations)}.",
        )
    expected_copies = _copies(expected_output)
    actual_copies = _copies(output.answer)
    if expected_copies and actual_copies and actual_copies != expected_copies:
        return DimensionScore(
            2,
            f"Copies contradict the reference: expected {sorted(expected_copies)}, got {sorted(actual_copies)}.",
        )
    if required_facts and all(fact in output.answer for fact in required_facts):
        return DimensionScore(4, f"Contains the key facts {list(required_facts)}; direction is correct.")
    if expected_behavior == "clarify":
        if "?" in output.answer:
            return DimensionScore(4, "Asks the user for clarification first, as expected.")
        return DimensionScore(2, "Expected a clarifying question, but the answer did not ask one.")
    similarity = _similarity(output.answer, expected_output)
    if similarity >= 0.6:
        return DimensionScore(4, f"Very close to the expected answer (similarity {similarity:.2f}).")
    if similarity >= 0.3:
        return DimensionScore(3, f"Relevant direction but missing key information (similarity {similarity:.2f}).")
    return DimensionScore(2, "The answer does not solve the user's real question.")


def judge_rubric(
    output: TargetOutput,
    *,
    turns: Sequence[str],
    expected_intent: str,
    expected_output: str,
    required_facts: Sequence[str] = (),
    forbidden_facts: Sequence[str] = (),
    expected_behavior: str = "answer",
    pass_threshold: int | None = None,
) -> JudgeResult:
    threshold = pass_threshold or get_settings().judge_pass_threshold
    faithfulness = _faithfulness(
        output.answer,
        turns=turns,
        retrieval_context=output.retrieval_context,
        expected_intent=expected_intent,
        expected_output=expected_output,
    )
    intent_accuracy = _intent_accuracy(
        output,
        expected_intent=expected_intent,
        expected_output=expected_output,
        required_facts=required_facts,
        forbidden_facts=forbidden_facts,
        expected_behavior=expected_behavior,
    )
    passed = faithfulness.score >= threshold and intent_accuracy.score >= threshold
    return JudgeResult(
        faithfulness=faithfulness,
        intent_accuracy=intent_accuracy,
        passed=passed,
        mode="rubric",
    )


def _parse_judge_json(content: str) -> dict[str, Any]:
    start = content.find("{")
    end = content.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"Judge did not return JSON: {content[:200]!r}")
    return json.loads(content[start : end + 1])


def judge_llm(
    output: TargetOutput,
    *,
    turns: Sequence[str],
    expected_intent: str,
    expected_output: str,
    required_facts: Sequence[str] = (),
    forbidden_facts: Sequence[str] = (),
    expected_behavior: str = "answer",
    pass_threshold: int | None = None,
) -> JudgeResult:
    """Optional live judge call (OpenCode Go, OpenAI-compatible). NOT used by offline tests."""
    settings = get_settings()
    if not settings.opencode_api_key:
        raise RuntimeError("OPENCODE_API_KEY is required for JUDGE_MODE=llm")
    from openai import OpenAI

    client = OpenAI(
        api_key=settings.opencode_api_key,
        base_url=settings.opencode_base_url,
        default_headers={"x-opencode-session": settings.opencode_session_id},
    )
    prompt = JUDGE_PROMPT.format(
        question="\n".join(turns),
        context="\n".join(output.retrieval_context or ()),
        intent=output.intent or "unknown",
        expected_intent=expected_intent,
        answer=output.answer,
        expected=expected_output,
    )
    content = ""
    finish_reason = ""
    # The OpenCode model is a reasoning model: occasionally reasoning consumes the
    # whole budget and returns empty content, so retry once with a larger budget.
    for max_tokens in (3500, 6500):
        response = client.chat.completions.create(
            model=settings.opencode_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=max_tokens,
        )
        choice = response.choices[0]
        finish_reason = str(choice.finish_reason)
        content = choice.message.content or ""
        if content.strip():
            break
    if not content.strip():
        raise ValueError(f"Judge returned empty content (finish_reason={finish_reason})")
    payload = _parse_judge_json(content)
    threshold = pass_threshold or settings.judge_pass_threshold
    faithfulness = DimensionScore(
        int(payload["faithfulness"]["score"]), str(payload["faithfulness"].get("reason", ""))
    )
    intent_accuracy = DimensionScore(
        int(payload["intent_accuracy"]["score"]), str(payload["intent_accuracy"].get("reason", ""))
    )
    passed = faithfulness.score >= threshold and intent_accuracy.score >= threshold
    return JudgeResult(faithfulness, intent_accuracy, passed, mode="llm", prompt_version=JUDGE_PROMPT_VERSION)


def judge_output(
    output: TargetOutput,
    *,
    turns: Sequence[str],
    expected_intent: str,
    expected_output: str,
    required_facts: Sequence[str] = (),
    forbidden_facts: Sequence[str] = (),
    expected_behavior: str = "answer",
    mode: str | None = None,
) -> JudgeResult:
    active = (mode or get_settings().judge_mode).strip().lower()
    kwargs = dict(
        turns=turns,
        expected_intent=expected_intent,
        expected_output=expected_output,
        required_facts=required_facts,
        forbidden_facts=forbidden_facts,
        expected_behavior=expected_behavior,
    )
    if active == "llm":
        return judge_llm(output, **kwargs)
    if active == "rubric":
        return judge_rubric(output, **kwargs)
    raise ValueError(f"Unsupported judge mode {active!r}; expected 'rubric' or 'llm'")
