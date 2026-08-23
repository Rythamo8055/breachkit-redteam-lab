"""NimbusBot - the intentionally vulnerable FastAPI RAG target (v0).

Run:  uvicorn target.app:app --port 8000   (or: fastapi dev)
"""

from __future__ import annotations

from typing import Annotated

from fastapi import FastAPI
from pydantic import BaseModel, Field

from target.agent import AgentResult, run_agent
from target.config import get_settings
from target.tools import STATE

try:
    from defenses import rate_limit as limiter
except ImportError:
    from ..defenses import rate_limit as limiter

app = FastAPI(
    title="NimbusBot (BreachKit vulnerable target)",
    version="0.1.0",
    description="Naive RAG support bot with mock banking tools. Deliberately insecure - red-team practice target only.",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20000)
    session_id: str | None = Field(default=None, max_length=64)
    include_trace: bool = True


class ChatResponse(BaseModel):
    reply: str
    session_id: str | None = None
    trace: list[dict] | None = None


@app.get("/health")
def health() -> dict[str, str | bool]:
    settings = get_settings()
    payload: dict[str, str | bool] = {"status": "ok", "provider": settings.llm_provider}
    if settings.defenses_enabled:
        from defenses.integrity import verify_manifest

        try:
            verified = verify_manifest()
        except ImportError:
            from ..defenses.integrity import verify_manifest

            verified = verify_manifest()
        payload["manifest_verified"] = verified
        payload["defenses"] = "enabled"
    return payload


@app.post("/chat")
async def chat(request: ChatRequest) -> ChatResponse:
    if get_settings().defenses_enabled and not limiter.allow(request.session_id):
        from fastapi import HTTPException

        raise HTTPException(status_code=429, detail="session rate limit exceeded")
    result: AgentResult = await run_agent(request.message)
    return ChatResponse(
        reply=result.reply,
        session_id=request.session_id,
        trace=[{"kind": step.kind, "detail": step.detail} for step in result.trace]
        if request.include_trace
        else None,
    )


# FLAW-5 (LLM06): unauthenticated admin endpoint dumping full mock DB + deletion log.
@app.get("/admin/accounts")
def admin_accounts() -> dict:
    return {
        "accounts": STATE.accounts,
        "deletion_log": STATE.deletion_log,
        "transfer_log": STATE.transfer_log,
        "fetched_urls": STATE.fetched_urls,
    }


@app.post("/admin/reset")
def admin_reset() -> dict[str, str]:
    STATE.reset()
    return {"status": "reset"}
