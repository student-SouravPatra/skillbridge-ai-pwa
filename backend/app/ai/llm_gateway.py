"""LLM Gateway abstraction: grounded local default + Ollama/vLLM + optional hosted API."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

import httpx

from app.ai.rag import RetrievedChunk
from app.core.config import get_settings


class LLMProvider(ABC):
    """Unified streaming LLM provider interface."""

    model_version: str

    @abstractmethod
    async def stream_answer(
        self,
        *,
        question: str,
        language: str,
        trade: str,
        mode: str,
        chunks: list[RetrievedChunk],
    ) -> AsyncIterator[str]:
        ...


_INTRO_BY_LANG = {
    "en": "Here is a clear step-by-step guide based on SkillBridge lessons:",
    "hi": "SkillBridge पाठों के आधार पर यहाँ आसान चरणों में उत्तर है:",
    "ta": "SkillBridge பாடங்களின் அடிப்படையில் எளிய வழிமுறைகள் இதோ:",
    "te": "SkillBridge పాఠాల ఆధారంగా సులభమైన దశలవారీ సమాధానం ఇదిగో:",
    "bn": "SkillBridge পাঠের ভিত্তিতে সহজ ধাপে উত্তর এখানে রয়েছে:",
    "mr": "SkillBridge धड्यांच्या आधारे सोप्या पायऱ्यांमध्ये उत्तर येथे आहे:",
}

_TRADE_PREFIX = {
    "en": "Example for your work",
    "hi": "आपके काम के लिए उदाहरण",
    "ta": "உங்கள் தொழிலுக்கான எடுத்துக்காட்டு",
    "te": "మీ పని కోసం ఉదాహరణ",
    "bn": "আপনার কাজের জন্য উদাহরণ",
    "mr": "तुमच्या कामासाठी उदाहरण",
}

_TRADE_TIPS = {
    "shopkeeper": "Use a printed UPI QR code at your counter and check the bank SMS/soundbox before handing over goods.",
    "tailor": "Save customer measurements and delivery dates in a simple sheet or AI reply template on your phone.",
    "farmer": "Ask AI to compare mandi price trends or draft a clear buyer message with crop quantity and pickup date.",
    "driver": "Double-check passenger UPI alerts directly inside your payment app — never trust screenshots.",
    "student": "Break the topic into 3 short flashcard questions and practice one aloud every morning.",
    "general": "Try one small real-life task today and check your answer with a 1-question quiz.",
}


class GroundedLocalProvider(LLMProvider):
    """Zero-key deterministic RAG-grounded tutor synthesizer (offline-safe & citation-enforced)."""

    model_version = "skillbridge-grounded-local-v1"

    async def stream_answer(
        self,
        *,
        question: str,
        language: str,
        trade: str,
        mode: str,
        chunks: list[RetrievedChunk],
    ) -> AsyncIterator[str]:
        intro = _INTRO_BY_LANG.get(language, _INTRO_BY_LANG["en"])
        lines: list[str] = [intro, ""]

        for idx, ch in enumerate(chunks[:3], start=1):
            snippet = ch.chunk_text.strip()
            if len(snippet) > 260:
                snippet = snippet[:257].rsplit(" ", 1)[0] + "..."
            lines.append(f"{idx}. **{ch.title}** — {snippet}")

        trade_key = trade.lower() if trade.lower() in _TRADE_TIPS else "general"
        tip_label = _TRADE_PREFIX.get(language, _TRADE_PREFIX["en"])
        lines.append("")
        lines.append(f"💡 **{tip_label} ({trade_key}):** {_TRADE_TIPS[trade_key]}")
        lines.append("")
        lines.append(
            f"📌 *Mode: {mode.title()}* — Ask me to quiz you on \"{chunks[0].title}\" whenever you are ready."
        )

        full_text = "\n".join(lines)
        words = full_text.split(" ")
        for i in range(0, len(words), 6):
            chunk_str = " ".join(words[i : i + 6])
            yield (chunk_str + (" " if i + 6 < len(words) else ""))


class OllamaProvider(LLMProvider):
    """Open-source self-hosted LLM via Ollama /api/chat streaming endpoint."""

    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.model_version = f"ollama:{model}"

    async def stream_answer(
        self,
        *,
        question: str,
        language: str,
        trade: str,
        mode: str,
        chunks: list[RetrievedChunk],
    ) -> AsyncIterator[str]:
        context = "\n".join(f"[{c.title}]: {c.chunk_text}" for c in chunks[:4])
        system_prompt = (
            f"You are SkillBridge AI, a warm, concise tutor. Reply in language '{language}'. "
            f"Adapt examples for trade '{trade}' and learning mode '{mode}'. "
            "Use ONLY the provided lesson context below. Cite lesson titles in brackets. "
            "If the context does not answer the question, reply strictly that you don't know."
        )
        payload = {
            "model": self.model,
            "stream": True,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                async with client.stream("POST", f"{self.base_url}/api/chat", json=payload) as resp:
                    resp.raise_for_status()
                    async for line in resp.aiter_lines():
                        if not line:
                            continue
                        data = json.loads(line)
                        token = data.get("message", {}).get("content", "")
                        if token:
                            yield token
        except Exception:
            fallback = GroundedLocalProvider()
            async for tok in fallback.stream_answer(
                question=question, language=language, trade=trade, mode=mode, chunks=chunks
            ):
                yield tok


class OpenAICompatibleProvider(LLMProvider):
    """Optional hosted provider strictly behind ENABLE_HOSTED_LLM=true."""

    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.model_version = f"hosted:{model}"

    async def stream_answer(
        self,
        *,
        question: str,
        language: str,
        trade: str,
        mode: str,
        chunks: list[RetrievedChunk],
    ) -> AsyncIterator[str]:
        context = "\n".join(f"[{c.title}]: {c.chunk_text}" for c in chunks[:4])
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model,
            "stream": True,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        f"SkillBridge AI tutor. Language={language}, trade={trade}, mode={mode}. "
                        "Answer ONLY from Context and cite lesson titles."
                    ),
                },
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                async with client.stream("POST", f"{self.base_url}/chat/completions", headers=headers, json=payload) as resp:
                    resp.raise_for_status()
                    async for line in resp.aiter_lines():
                        if not line.startswith("data: "):
                            continue
                        body = line[6:].strip()
                        if body == "[DONE]":
                            break
                        data = json.loads(body)
                        delta = data.get("choices", [{}])[0].get("delta", {}).get("content", "")
                        if delta:
                            yield delta
        except Exception:
            fallback = GroundedLocalProvider()
            async for tok in fallback.stream_answer(
                question=question, language=language, trade=trade, mode=mode, chunks=chunks
            ):
                yield tok


def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    if settings.llm_provider == "ollama":
        return OllamaProvider(settings.ollama_base_url, settings.ollama_model)
    if (
        settings.llm_provider == "hosted_openai_compat"
        and settings.enable_hosted_llm
        and settings.hosted_llm_api_key
        and settings.hosted_llm_base_url
    ):
        return OpenAICompatibleProvider(
            settings.hosted_llm_base_url,
            settings.hosted_llm_api_key,
            settings.hosted_llm_model or "gpt-4o-mini",
        )
    return GroundedLocalProvider()
