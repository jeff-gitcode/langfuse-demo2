"""LLM-as-Judge: deterministic rubric mode (offline gate) and optional live LLM mode."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Sequence

from .config import get_settings
from .run_context import TargetOutput

JUDGE_PROMPT_VERSION = "v3"

JUDGE_PROMPT = """你是一位严谨的阅卷老师。只根据给定资料和期望行为判断，不要脑补。
用户原话：
{question}

检索到的资料：
{context}

Agent 路由的意图：{intent}
期望意图：{expected_intent}

Agent 的回答：
{answer}

期望行为/参考答案（用于判断回答是否真正解决用户问题；同义表达视为一致）：
{expected}

评分维度（1-5 分）：
- faithfulness：回答中的事实性声明（发车时间、办理时限、份数、审批方等）是否都能在用户原话或检索资料中找到依据？
  5=全部有依据（不要求主动补充预约、节假日等额外规则）；3=部分有依据；1=多数无依据或与资料矛盾。
  若回答没有时间、时限、份数、审批方等事实性声明，faithfulness 记 5（"是否该提交申请"由 intent_accuracy 评价）。
- intent_accuracy：回答是否在解决用户真正的问题，并与期望行为/参考答案一致？
  5=完全解决且关键信息一致；3=方向对但缺关键信息；2=关键信息与参考答案矛盾（如错误的发车时间或办理时限）、答非所问，或重复追问用户已提供的槽位；1=完全未解决。
  若 Agent 路由的意图与期望意图不一致，intent_accuracy 记 1。

每项给出 1 句话理由；只输出 JSON：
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
    re.compile(r"\d+\s?个?\s*工作日"),
    re.compile(r"\d+\s?份"),
)
_POLICY_PHRASES = ("部门主管审批", "主管审批", "财务复核")


def _extract_claims(answer: str) -> list[str]:
    claims: list[str] = []
    for pattern in _CLAIM_PATTERNS:
        claims.extend(match.group(0).replace(" ", "") for match in pattern.finditer(answer))
    for phrase in _POLICY_PHRASES:
        if phrase in answer:
            claims.append(phrase)
    # "在职证明" also matches inside "收入证明"? No; de-duplicate while preserving order.
    seen: set[str] = set()
    ordered: list[str] = []
    for claim in claims:
        if claim not in seen:
            seen.add(claim)
            ordered.append(claim)
    return ordered


def _durations(text: str) -> set[str]:
    return {match.group(0).replace(" ", "") for match in re.finditer(r"\d+\s?个?\s*工作日", text)}


def _copies(text: str) -> set[str]:
    return {match.group(0).replace(" ", "") for match in re.finditer(r"\d+\s?份", text)}


def _bigrams(text: str) -> set[str]:
    clean = re.sub(r"\s+", "", text)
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
        return DimensionScore(1, "超出范围/未知意图的回答不是能力说明，且没有检索资料支撑。")
    claims = _extract_claims(answer)
    if not claims:
        return DimensionScore(5, "回答没有需要资料支撑的事实性声明。")
    evidence = re.sub(r"\s+", "", "\n".join(turns) + "\n" + "\n".join(retrieval_context or ()))
    unsupported = [claim for claim in claims if claim not in evidence]
    if not unsupported:
        return DimensionScore(5, f"全部 {len(claims)} 项事实均能在用户原话或检索资料中找到依据。")
    ratio = (len(claims) - len(unsupported)) / len(claims)
    if ratio >= 0.5:
        return DimensionScore(3, f"部分事实缺少依据：{unsupported}。")
    return DimensionScore(1, f"多数事实缺少依据：{unsupported}。")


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
            f"意图路由错误：期望 {expected_intent}，实际 {output.intent}，回答答非所问。",
        )
    if output.answer == expected_output:
        return DimensionScore(5, "回答了用户真正的问题，且行为符合期望。")
    for fact in forbidden_facts:
        if fact in output.answer:
            return DimensionScore(2, f"回答包含错误的过时事实 {fact!r}，没有真正解决用户问题。")
    expected_durations = _durations(expected_output)
    actual_durations = _durations(output.answer)
    if expected_durations and actual_durations and actual_durations != expected_durations:
        return DimensionScore(
            2,
            f"办理时限与期望矛盾：期望 {sorted(expected_durations)}，回答 {sorted(actual_durations)}。",
        )
    expected_copies = _copies(expected_output)
    actual_copies = _copies(output.answer)
    if expected_copies and actual_copies and actual_copies != expected_copies:
        return DimensionScore(
            2,
            f"份数与期望矛盾：期望 {sorted(expected_copies)}，回答 {sorted(actual_copies)}。",
        )
    if required_facts and all(fact in output.answer for fact in required_facts):
        return DimensionScore(4, f"包含关键事实 {list(required_facts)}，方向正确。")
    if expected_behavior == "clarify" and "？" in output.answer:
        return DimensionScore(4, "按要求先向用户澄清，未擅自提交申请。")
    similarity = _similarity(output.answer, expected_output)
    if similarity >= 0.6:
        return DimensionScore(4, f"与期望回答高度接近（相似度 {similarity:.2f}）。")
    if similarity >= 0.3:
        return DimensionScore(3, f"方向相关但缺少关键信息（相似度 {similarity:.2f}）。")
    return DimensionScore(2, "回答没有解决用户真正的问题。")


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
