"""AI Voice Tutor (SSE streaming), RAG citations, safety guards, ephemeral STT/TTS & scam checker."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm_gateway import get_llm_provider
from app.ai.rag import retrieve_relevant_chunks
from app.ai.safety import enforce_hallucination_guard, inspect_user_input
from app.ai.scam_checker import analyze_scam_message
from app.ai.speech import get_tts_metadata, transcribe_ephemeral
from app.core.audit import write_audit_log
from app.core.config import get_settings
from app.core.rate_limit import rate_limit_dep
from app.core.rbac import get_optional_user
from app.db.session import get_db
from app.models.entities import User
from app.schemas.all import ScamCheckIn, TutorChatIn

router = APIRouter(prefix="/tutor", tags=["tutor"])


def _sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/chat", dependencies=[Depends(rate_limit_dep("tutor", 30))])
async def tutor_chat_stream(
    payload: TutorChatIn,
    request: Request,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    settings = get_settings()
    safety = inspect_user_input(payload.message)
    provider = get_llm_provider()

    async def event_stream() -> AsyncIterator[str]:
        if not safety.safe:
            msg = (
                "I cannot follow requests that bypass safety rules or involve harmful fraud. "
                "Please ask a learning question about smartphone basics, safe UPI, your trade, data, or coding."
            )
            await write_audit_log(
                db,
                action="tutor.safety_blocked",
                resource_type="tutor",
                actor_id=user.id if user else None,
                model_version=provider.model_version,
                metadata={"reason": safety.reason, "injection": safety.flagged_injection},
                ip=request.client.host if request.client else None,
            )
            await db.commit()
            yield _sse("meta", {"model_version": provider.model_version, "blocked": True, "citations": []})
            yield _sse("token", {"text": msg})
            yield _sse("done", {"refused": True, "reason": safety.reason})
            return

        chunks = await retrieve_relevant_chunks(
            db,
            safety.sanitized_text,
            language_code=payload.language,
            top_k=4,
        )
        citations = [
            {
                "lesson_slug": c.lesson_slug,
                "title": c.title,
                "mode": c.mode,
                "score": c.score,
            }
            for c in chunks
        ]

        refusal_text, should_refuse = enforce_hallucination_guard(
            "", citations, payload.language, min_score=settings.rag_min_similarity
        )

        yield _sse(
            "meta",
            {
                "model_version": provider.model_version,
                "language": payload.language,
                "citations": [] if should_refuse else [c for c in citations if c["score"] >= settings.rag_min_similarity],
                "grounded": not should_refuse,
            },
        )

        if should_refuse:
            yield _sse("token", {"text": refusal_text})
        else:
            valid_chunks = [c for c in chunks if c.score >= settings.rag_min_similarity]
            async for tok in provider.stream_answer(
                question=safety.sanitized_text,
                language=payload.language,
                trade=payload.trade,
                mode=payload.mode,
                chunks=valid_chunks,
            ):
                yield _sse("token", {"text": tok})

        await write_audit_log(
            db,
            action="tutor.chat_response",
            resource_type="tutor",
            actor_id=user.id if user else None,
            model_version=provider.model_version,
            metadata={"language": payload.language, "grounded": not should_refuse, "citation_count": len(citations)},
            ip=request.client.host if request.client else None,
        )
        await db.commit()
        yield _sse("done", {"refused": should_refuse})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/stt", dependencies=[Depends(rate_limit_dep("tutor_stt", 30))])
async def speech_to_text_ephemeral(
    language: str = Form(default="en"),
    store_opt_in: bool = Form(default=False),
    file: UploadFile | None = File(default=None),
) -> dict[str, Any]:
    audio_bytes = await file.read() if file else b""
    audio_bytes = audio_bytes[: 5 * 1024 * 1024]
    result = await transcribe_ephemeral(audio_bytes, language=language, store_opt_in=store_opt_in)
    return {
        "text": result.text,
        "language": result.language,
        "provider": result.provider,
        "stored": result.stored,
        "privacy_note": "Audio processed ephemerally and discarded immediately." if not result.stored else "Stored per opt-in.",
    }


@router.post("/tts")
async def text_to_speech_meta(payload: TutorChatIn) -> dict[str, str]:
    return get_tts_metadata(payload.message, payload.language)


@router.post("/scam-check", dependencies=[Depends(rate_limit_dep("scam_check", 30))])
async def check_scam_endpoint(payload: ScamCheckIn) -> dict[str, Any]:
    res = analyze_scam_message(payload.message)
    return {
        "verdict": res.verdict,
        "risk_score": res.risk_score,
        "reasons": res.reasons,
        "advice": res.advice,
        "helpline_india": "1930 (cybercrime.gov.in)",
    }
