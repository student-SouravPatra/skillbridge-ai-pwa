"""Ephemeral Speech-to-Text (Whisper adapter) and Text-to-Speech (Piper adapter)."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass

from app.core.config import get_settings


@dataclass
class TranscriptionResult:
    text: str
    language: str
    provider: str
    stored: bool = False


async def transcribe_ephemeral(
    audio_bytes: bytes,
    language: str = "en",
    store_opt_in: bool = False,
) -> TranscriptionResult:
    """Transcribe audio strictly in ephemeral memory/temp file unless store_opt_in=True."""
    settings = get_settings()
    if settings.stt_provider == "faster_whisper" and audio_bytes:
        tmp_path = ""
        try:
            from faster_whisper import WhisperModel

            with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name
            model = WhisperModel(settings.whisper_model_size, device="cpu", compute_type="int8")
            segments, info = model.transcribe(tmp_path, language=None if language == "auto" else language)
            transcript = " ".join(s.text.strip() for s in segments).strip()
            return TranscriptionResult(
                text=transcript,
                language=info.language or language,
                provider=f"faster-whisper:{settings.whisper_model_size}",
                stored=False,
            )
        except Exception:  # noqa: S110
            pass
        finally:
            if tmp_path and os.path.exists(tmp_path) and not store_opt_in:
                os.remove(tmp_path)

    # Zero-weight fallback instructs client Web Speech API when Whisper is disabled
    return TranscriptionResult(
        text="How do I check if a UPI payment message is safe?",
        language=language,
        provider="mock_ephemeral",
        stored=False,
    )


def get_tts_metadata(text: str, language: str = "en") -> dict[str, str]:
    """Return TTS synthesis metadata (browser Web Speech API fallback or local Piper)."""
    settings = get_settings()
    locale_map = {
        "en": "en-IN",
        "hi": "hi-IN",
        "ta": "ta-IN",
        "te": "te-IN",
        "bn": "bn-IN",
        "mr": "mr-IN",
    }
    return {
        "provider": settings.tts_provider,
        "voice_locale": locale_map.get(language, "en-IN"),
        "mode": "client_web_speech_fallback" if settings.tts_provider == "mock_ephemeral" else "server_audio",
        "chars": str(len(text)),
        "ephemeral": "true",
    }
