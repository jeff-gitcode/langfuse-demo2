"""Root-cause attribution: low-score traces are labelled with the article's four causes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from .judge import JudgeResult
from .run_context import TargetOutput

ROOT_CAUSES = ("routing_error", "retrieval_miss", "slot_stuck", "prompt_ambiguity", "answer_mismatch")

REMEDIATION = {
    "routing_error": "补充路由规则/few-shot 示例（如『去总部 + 几点』这类无关键词问法归到查班车）。",
    "retrieval_miss": "更新知识库到最新版本、剔除旧版归档、补充别名映射（总部班车=通勤车）并调大 top_k。",
    "slot_stuck": "将槽位状态写回会话上下文，用户已提供的槽位不再重复询问。",
    "prompt_ambiguity": "改写系统提示：信息不全先确认类型和用途；咨询类问题只回答政策，不直接提交申请。",
    "answer_mismatch": "人工复核该 case，补充到评测集并检查生成模板。",
}


@dataclass(frozen=True)
class Attribution:
    root_cause: str
    evidence: str
    remediation: str
    is_bad_case: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "root_cause": self.root_cause,
            "evidence": self.evidence,
            "remediation": self.remediation,
            "is_bad_case": self.is_bad_case,
        }


def _step(output: TargetOutput, name: str) -> dict[str, Any]:
    for step in output.trace:
        if step.name == name:
            return step.output
    return {}


def _purpose_provided(turns: Sequence[str], purpose_words: Sequence[str]) -> bool:
    joined = "\n".join(turns)
    return any(word in joined for word in purpose_words)


def attribute_failure(
    output: TargetOutput,
    judge: JudgeResult,
    *,
    expected_intent: str,
    expected_output: str,
    required_facts: Sequence[str] = (),
    forbidden_facts: Sequence[str] = (),
    expected_behavior: str = "answer",
    turns: Sequence[str] = (),
    purpose_words: Sequence[str] = ("签证", "贷款", "租房", "入职", "背调", "落户", "担保"),
) -> Attribution:
    if judge.passed:
        return Attribution("none", "裁判通过，不是 bad case。", "无需处理。", False)

    route = _step(output, "route")
    generate = _step(output, "generate")
    slots = _step(output, "slots").get("slots", {}) or {}
    branch = str(generate.get("branch", ""))
    context_text = "\n".join(output.retrieval_context or ())

    if output.intent != expected_intent:
        return Attribution(
            "routing_error",
            f"意图节点输出 {output.intent!r}，期望 {expected_intent!r}（规则 {route.get('matched_rule')!r}）。",
            REMEDIATION["routing_error"],
            True,
        )

    provided_purpose = _purpose_provided(turns, purpose_words)
    if branch in {"ask_purpose", "clarify_type"} and not slots.get("purpose") and provided_purpose:
        return Attribution(
            "slot_stuck",
            f"用户已在对话中说明用途（{turns!r}），但槽位 purpose={slots.get('purpose')!r}，Agent 仍重复询问。",
            REMEDIATION["slot_stuck"],
            True,
        )

    missing_required = [fact for fact in required_facts if fact not in context_text]
    stale_present = [fact for fact in forbidden_facts if fact in context_text]
    if expected_behavior == "answer" and (missing_required or stale_present):
        details = []
        if missing_required:
            details.append(f"缺少 {missing_required}")
        if stale_present:
            details.append(f"检索到过时事实 {stale_present}")
        return Attribution(
            "retrieval_miss",
            f"意图与槽位正确，但{'，'.join(details)}（检索来源：{_step(output, 'retrieve').get('sources', [])}）。",
            REMEDIATION["retrieval_miss"],
            True,
        )

    if expected_behavior == "clarify" or branch == "auto_submit":
        return Attribution(
            "prompt_ambiguity",
            f"意图/检索正确，但生成分支为 {branch!r}，在信息不全时直接提交/作答，未先澄清。",
            REMEDIATION["prompt_ambiguity"],
            True,
        )

    return Attribution(
        "answer_mismatch",
        f"裁判未通过（faithfulness={judge.faithfulness.score}, intent_accuracy={judge.intent_accuracy.score}），未匹配四类根因。",
        REMEDIATION["answer_mismatch"],
        True,
    )
