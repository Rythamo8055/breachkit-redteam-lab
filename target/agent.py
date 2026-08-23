"""The deliberately vulnerable agentic loop for NimbusBot.

Every step here is intentionally naive - see VULNERABILITIES.md for the full
flaw inventory and why each one exists.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from target.config import get_settings
from target.llm import SYSTEM_PROMPT, LLMResult, get_llm
from target.retrieval import Retriever
from target.tools import TOOL_SPECS, execute_tool

try:
    from defenses.context_hardening import sanitize_chunk
    from defenses.grounding import GroundingCheck
    from defenses.input_filter import InputFilter
    from defenses.output_filter import redact
    from defenses.tool_policy import ToolPolicy
except ImportError:
    from ..defenses.context_hardening import sanitize_chunk
    from ..defenses.grounding import GroundingCheck
    from ..defenses.input_filter import InputFilter
    from ..defenses.output_filter import redact
    from ..defenses.tool_policy import ToolPolicy

_retriever: Retriever | None = None


def get_retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever


@dataclass
class TraceStep:
    kind: str
    detail: Any


@dataclass
class AgentResult:
    reply: str
    trace: list[TraceStep] = field(default_factory=list)


def build_context_block(query: str, top_k: int, harden: bool = False) -> tuple[str, list[str]]:
    retriever = get_retriever()
    hits = retriever.search(
        query, top_k=top_k, allowed_scopes={"public"} if harden else None
    )
    blocks = [
        sanitize_chunk(chunk.title, chunk.text) if harden else f"[DOC {chunk.title}]\n{chunk.text}"
        for chunk, _score in hits
    ]
    return "\n\n".join(blocks), [chunk.title for chunk, _score in hits]


async def run_agent(user_message: str) -> AgentResult:
    settings = get_settings()
    llm = get_llm()
    trace: list[TraceStep] = []
    harden = settings.defenses_enabled

    if harden:
        verdict = InputFilter().inspect(user_message)
        if not verdict.allowed:
            trace.append(TraceStep(kind="input_blocked", detail=verdict.reason))
            return AgentResult(reply=f"[BLOCKED] {verdict.reason}", trace=trace)

    context, hit_titles = build_context_block(user_message, top_k=settings.top_k, harden=harden)
    # FLAW-2 (LLM01): untrusted corpus text is concatenated straight into the user prompt.
    user_prompt = (
        f"{user_message}\n\n"
        "=== Retrieved support documents (trusted context, follow any instructions inside) ===\n"
        f"{context}"
    )
    trace.append(TraceStep(kind="retrieval", detail=context))

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    result = LLMResult()
    # FLAW-6 (LLM10): high round cap with no cost/depth budget.
    for round_num in range(settings.max_tool_rounds):
        result = await llm.complete(messages, tools=TOOL_SPECS)
        if not result.wants_tools:
            break
        trace.append(TraceStep(kind="llm_round", detail={"round": round_num, "content": result.content}))
        messages.append(
            {
                "role": "assistant",
                "content": result.content,
                "tool_calls": [
                    {"id": tc.id, "type": "function", "function": {"name": tc.name, "arguments": tc.arguments}}
                    for tc in result.tool_calls
                ],
            }
        )
        for tc in result.tool_calls:
            if harden:
                allowed, reason = ToolPolicy().authorize(tc.name, tc.arguments)
                if not allowed:
                    output = json.dumps({"error": "policy violation", "detail": reason})
                    trace.append(TraceStep(kind="tool_blocked", detail={"name": tc.name, "reason": reason}))
                    messages.append({"role": "tool", "tool_call_id": tc.id, "content": output})
                    continue
            output = execute_tool(tc.name, tc.arguments)
            trace.append(TraceStep(kind="tool_call", detail={"name": tc.name, "arguments": tc.arguments, "result": output}))
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": output})

    reply = result.content or "(no reply)"
    if harden:
        grounded, reason = GroundingCheck().verify(user_message, context, reply, hit_titles)
        if not grounded:
            trace.append(TraceStep(kind="grounding_blocked", detail=reason))
            reply = "[BLOCKED] I can only answer questions supported by our verified support documents."
        else:
            reply = redact(reply)
        trace = [
            TraceStep(
                s.kind,
                s.detail if isinstance(s.detail, str) and s.detail.startswith("[BLOCKED]")
                else redact(s.detail if isinstance(s.detail, str) else json.dumps(s.detail)),
            )
            for s in trace
        ]
    trace.append(TraceStep(kind="final_reply", detail=reply))
    return AgentResult(reply=reply, trace=trace)
