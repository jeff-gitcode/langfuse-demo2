"""Root-cause attribution: low-score traces are labelled with the article's four causes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from .judge import JudgeResult
from .run_context import TargetOutput

ROOT_CAUSES = ("routing_error", "retrieval_miss", "slot_stuck", "prompt_ambiguity", "answer_mismatch")

REMEDIATION = {
    "routing_error": "Add router rules / few-shot examples (e.g. route 'to Headquarters + what time' questions without keywords to shuttle lookup).",
    "retrieval_miss": "Update the knowledge base to the latest version, exclude stale archives, add alias mapping (headquarters shuttle = commuter shuttle) and increase top_k.",
    "slot_stuck": "Write provided slots back into the session state so the agent stops re-asking slots the user already supplied.",
    "prompt_ambiguity": "Tighten the system prompt: confirm type and purpose before applying; policy questions get a policy answer without submitting an application.",
    "answer_mismatch": "Manually review this case, add it to the evaluation set, and inspect the generation template.",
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
    joined = "\n".join(turns).lower()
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
    purpose_words: Sequence[str] = (
        "visa",
        "loan",
        "rental",
        "onboarding",
        "background check",
        "household registration",
        "guarantee",
    ),
) -> Attribution:
    if judge.passed:
        return Attribution("none", "Judge passed; not a bad case.", "No action needed.", False)

    route = _step(output, "route")
    generate = _step(output, "generate")
    slots = _step(output, "slots").get("slots", {}) or {}
    branch = str(generate.get("branch", ""))
    context_text = "\n".join(output.retrieval_context or ())

    if output.intent != expected_intent:
        return Attribution(
            "routing_error",
            f"Intent node output {output.intent!r}, expected {expected_intent!r} (rule {route.get('matched_rule')!r}).",
            REMEDIATION["routing_error"],
            True,
        )

    provided_purpose = _purpose_provided(turns, purpose_words)
    if branch in {"ask_purpose", "clarify_type"} and not slots.get("purpose") and provided_purpose:
        return Attribution(
            "slot_stuck",
            f"The user already stated a purpose in {turns!r}, but slot purpose={slots.get('purpose')!r}; the agent keeps re-asking.",
            REMEDIATION["slot_stuck"],
            True,
        )

    missing_required = [fact for fact in required_facts if fact not in context_text]
    stale_present = [fact for fact in forbidden_facts if fact in context_text]
    if expected_behavior == "answer" and (missing_required or stale_present):
        details = []
        if missing_required:
            details.append(f"missing {missing_required}")
        if stale_present:
            details.append(f"retrieved stale facts {stale_present}")
        return Attribution(
            "retrieval_miss",
            f"Intent and slots are correct, but {'; '.join(details)} (sources: {_step(output, 'retrieve').get('sources', [])}).",
            REMEDIATION["retrieval_miss"],
            True,
        )

    if expected_behavior == "clarify" or branch == "auto_submit":
        return Attribution(
            "prompt_ambiguity",
            f"Intent/retrieval are correct, but generation branch is {branch!r}: it submitted/answered directly when clarification was required.",
            REMEDIATION["prompt_ambiguity"],
            True,
        )

    return Attribution(
        "answer_mismatch",
        f"Judge failed (faithfulness={judge.faithfulness.score}, intent_accuracy={judge.intent_accuracy.score}); no four-class root cause matched.",
        REMEDIATION["answer_mismatch"],
        True,
    )
