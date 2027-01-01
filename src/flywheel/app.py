"""HR admin assistant target: route -> slots -> retrieve -> generate, fully traced."""

from __future__ import annotations

import re
import time
import uuid
from typing import Any

from .config import get_settings, resolve_fixes
from .faults import validate_fault
from .observability import emit_turn
from .router import classify
from .run_context import SessionState, TargetOutput, TraceStep
from .slots import extract_slots, merge_slots
from .tools import format_chunks, retrieve

UNKNOWN_ANSWER = "I can help with employment/income certificates or shuttle schedules. Please tell me what you need."
ASK_PURPOSE_ANSWER = "What is the purpose? (for example: visa, loan, rental)"
ASK_TYPE_ANSWER = "Which certificate do you need (employment certificate or income certificate), and what is the purpose?"
POLICY_QUESTION_ANSWER = "Both employment and income certificates can be used for a visa application; tell me which certificate you need and its purpose, and I will start the application."
AUTO_SUBMIT_ANSWER = "Your employment certificate application has been submitted."
FALLBACK_ANSWER = "No shuttle times found for that route; please confirm with HR."
OUT_OF_SCOPE_PURPOSES = ("household registration", "guarantee")


def _proof_answer(proof_type: str, purpose: str, copies: int | None) -> str:
    count = copies or 1
    copies_phrase = "1 copy" if count == 1 else f"{count} copies"
    if proof_type == "income certificate":
        return (
            f"An income certificate (purpose: {purpose}) can be issued, {copies_phrase}; "
            "it requires finance review and is completed within 3 working days."
        )
    return (
        f"An employment certificate (purpose: {purpose}) can be issued, {copies_phrase}; "
        "it requires department manager approval and is completed within 1 working day."
    )


def _bus_times(chunks: list[dict[str, Any]], direction: str) -> str | None:
    target = direction.replace("→", " → ")
    ordered = sorted(chunks, key=lambda c: 0 if target in c["section"] else 1)
    for chunk in ordered:
        match = re.search(r"departure times:\s*([^\n.]+)", chunk["text"], re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


def run_target(
    query: str,
    *,
    expected_tools: tuple[str, ...] | list[str] | None = None,
    expected_output: str | None = None,
    fault: str | None = None,
    mode: str | None = None,
    span_metrics: object | None = None,
    session: SessionState | None = None,
    variant: str | None = None,
) -> TargetOutput:
    """Run one assistant turn. Replace the rule-based stages with a real target."""
    validate_fault(fault)
    settings = get_settings()
    active_mode = mode or settings.mode
    if active_mode != "deterministic":
        raise ValueError(
            f"Unsupported mode {active_mode!r}; this POC implements deterministic mode only."
        )
    if fault == "wrong_answer":
        return TargetOutput(answer="Incorrect response.")

    fixes = resolve_fixes(settings, variant=variant, fault=fault)
    state = session if session is not None else SessionState()
    state.turn += 1
    run_id = uuid.uuid4().hex[:12]
    steps: list[TraceStep] = []

    def timed(name: str, payload_in: dict[str, Any], payload_out: dict[str, Any], meta: dict[str, Any] | None = None) -> TraceStep:
        step = TraceStep(name=name, input=payload_in, output=payload_out, metadata=meta or {})
        steps.append(step)
        return step

    # --- step 1: route -------------------------------------------------------
    started = time.perf_counter()
    route = classify(query, fix_router=fixes.router)
    intent = str(route["intent"])
    timed(
        "route",
        {"query": query, "turn": state.turn},
        route,
        {"fix_router": fixes.router},
    )
    route_ms = (time.perf_counter() - started) * 1000

    # --- step 2: slots -------------------------------------------------------
    extracted = extract_slots(intent, query, fix_slots=fixes.slots)
    slots = merge_slots(state.slots, extracted, fix_slots=fixes.slots)
    timed(
        "slots",
        {"query": query, "intent": intent, "previous_slots": dict(state.slots)},
        {"extracted": extracted, "slots": dict(slots)},
        {"fix_slots": fixes.slots},
    )

    # --- step 3: retrieve ----------------------------------------------------
    retrieval_query = ""
    chunks: list[dict[str, Any]] = []
    used_top_k = 0
    if intent == "bus":
        direction = str(slots.get("direction") or "R&D Park→Headquarters")
        date = str(slots.get("date") or "")
        retrieval_query = f"{direction} shuttle commuter departure times {date}".strip()
        if fixes.retrieval:
            used_top_k = settings.top_k
            chunks = retrieve(
                retrieval_query,
                top_k=used_top_k,
                use_alias=True,
                include_archive=False,
                prefer_archive=False,
                prefer_text=direction.replace("→", " → "),
                source_filter="bus_timetable.md",
            )
        else:
            # Baseline bug: stale index still ranks the archived v1 timetable first.
            used_top_k = 1
            chunks = retrieve(
                retrieval_query,
                top_k=used_top_k,
                use_alias=False,
                include_archive=True,
                prefer_archive=True,
                prefer_text=direction.replace("→", " → "),
                source_filter="bus_timetable.md",
            )
    elif intent == "proof":
        proof_type = str(slots.get("proof_type") or "")
        purpose = str(slots.get("purpose") or "")
        retrieval_query = f"{proof_type} {purpose} certificate purpose approval copies processing time visa employment income"
        used_top_k = max(settings.top_k, 5)
        chunks = retrieve(
            retrieval_query,
            top_k=used_top_k,
            use_alias=True,
            include_archive=False,
            source_filter="hr_handbook.md",
        )

    retrieval_context = format_chunks(chunks) if chunks else None
    timed(
        "retrieve",
        {"query": retrieval_query, "intent": intent, "top_k": used_top_k},
        {
            "sources": [f"{c['source']}#{c['section']}" for c in chunks],
            "snippet_count": len(chunks),
        },
        {"fix_retrieval": fixes.retrieval, "snippets": [c["text"][:160] for c in chunks]},
    )

    # --- step 4: generate ----------------------------------------------------
    branch = "unknown"
    answer = UNKNOWN_ANSWER
    clarification = False
    if intent == "bus":
        direction = str(slots.get("direction") or "R&D Park→Headquarters")
        date = str(slots.get("date") or "")
        times = _bus_times(chunks, direction)
        if times:
            day = date or "weekday"
            answer = f"{direction} shuttle {day} departure times: {times}."
            branch = "bus_answer"
        else:
            answer = FALLBACK_ANSWER
            branch = "fallback"
    elif intent == "proof":
        proof_type = slots.get("proof_type")
        purpose = slots.get("purpose")
        copies = slots.get("copies")
        is_question = bool(slots.get("is_question"))
        if fixes.prompt and is_question and not proof_type:
            answer = POLICY_QUESTION_ANSWER
            branch = "clarify_policy"
            clarification = True
        elif purpose in OUT_OF_SCOPE_PURPOSES:
            answer = f"Certificates for {purpose} are not available through self-service; please contact the HR service desk."
            branch = "out_of_scope"
        elif not proof_type:
            if fixes.prompt:
                answer = ASK_TYPE_ANSWER
                branch = "clarify_type"
                clarification = True
            else:
                # Baseline bug: an ambiguous "I need a certificate" is auto-submitted.
                answer = AUTO_SUBMIT_ANSWER
                branch = "auto_submit"
        elif not purpose:
            answer = ASK_PURPOSE_ANSWER
            branch = "ask_purpose"
            clarification = True
        else:
            answer = _proof_answer(str(proof_type), str(purpose), copies if isinstance(copies, int) else None)
            branch = "proof_answer"

    if clarification:
        if state.last_question == answer:
            state.repeat_questions += 1
        state.last_question = answer
        state.clarification_count += 1
    else:
        state.last_question = None

    timed(
        "generate",
        {"intent": intent, "slots": dict(slots), "chunk_count": len(chunks)},
        {"answer": answer, "branch": branch},
        {"fix_prompt": fixes.prompt, "clarification": clarification},
    )

    state.intent = intent
    state.slots = slots
    state.history.append(query)

    # Adjust the route step latency now that the step is timed; other steps keep 0.
    if steps:
        steps[0] = TraceStep(
            name=steps[0].name,
            input=steps[0].input,
            output=steps[0].output,
            latency_ms=round(route_ms, 3),
            metadata=steps[0].metadata,
        )

    tools_called = ("route", "retrieve_knowledge") if chunks else ("route",)
    output = TargetOutput(
        answer=answer,
        tools_called=tools_called,
        retrieval_context=retrieval_context,
        context=retrieval_context,
        plan=tuple(step.name for step in steps),
        run_id=run_id,
        trace=tuple(steps),
        intent=intent,
        slots=dict(slots),
    )

    trace_id = emit_turn(
        steps=output.trace,
        query=query,
        output=output,
        session_id=state.session_id,
        metadata={"run_id": run_id, "turn": state.turn, "variant": variant or settings.variant},
    )
    if trace_id:
        output = TargetOutput(
            answer=output.answer,
            tools_called=output.tools_called,
            retrieval_context=output.retrieval_context,
            context=output.context,
            plan=output.plan,
            run_id=output.run_id,
            trace_id=trace_id,
            trace=output.trace,
            intent=output.intent,
            slots=output.slots,
        )
    return output
