"""Pluggable multilingual embedding providers (384-dim vectors)."""

from __future__ import annotations

import hashlib
import math
import re
from abc import ABC, abstractmethod
from functools import lru_cache

from app.core.config import get_settings

EMBED_DIM = 384

# Cross-lingual keyword bridge mapping native Indic & English terms to canonical concepts
# so offline zero-weight RAG retrieves the right lesson across all 6 launch languages.
_CONCEPT_BRIDGES: dict[str, list[str]] = {
    "upi_safety": ["upi", "pin", "payment", "pay", "collect", "qr", "money", "यूपीआई", "पिन", "पैसा", "भुगतान", "பணம்", "கட்டணம்", "చెల్లింపు", "টাকা", "পেমেন্ট", "पैसे"],
    "scam_defense": ["scam", "fraud", "fake", "otp", "kyc", "lottery", "phishing", "link", "ठगी", "धोखा", "ओटीपी", "फ़र्ज़ी", "फर्जी", "மோசடி", "போலி", "మోసం", "నకిలీ", "প্রতারণা", "ভুয়ো", "फसवणूक", "खोटा"],
    "smartphone": ["phone", "smartphone", "settings", "battery", "wifi", "volume", "screen", "मोबाइल", "फ़ोन", "फोन", "सेटिंग", "ஸ்மார்ட்போன்", "போன்", "ఫోన్", "స్మార్ట్", "ফোন", "স্মার্টফোন", "स्मार्टफोन"],
    "forms_ai": ["form", "aadhaar", "document", "voice", "assistant", "first ai", "फ़ॉर्म", "फॉर्म", "आधार", "ஆதார்", "படிவம்", "ఫారమ్", "ফর্ম", "अर्ज"],
    "customer_reply": ["customer", "reply", "whatsapp", "message", "polite", "translate", "translation", "ग्राहक", "जवाब", "अनुवाद", "संदेश", "வாடிக்கையாளர்", "மொழிபெயர்ப்பு", "కస్టమర్", "అనువాదం", "ক্রেতা", "অনুবাদ", "ग्राहक", "भाषांतर"],
    "bookkeeping": ["bookkeeping", "ledger", "khata", "expense", "profit", "income", "budget", "shop", "हिसाब", "खर्च", "लाभ", "खाता", "दुकान", "கணக்கு", "வரவு", "లెక్క", "ఖర్చు", "হিসাব", "খরচ", "हिशोब", "दुकान"],
    "marketing": ["poster", "flyer", "social", "marketing", "catalog", "caption", "tailor", "farm", "farmer", "पोस्टर", "विज्ञापन", "दर्ज़ी", "किसान", "விளம்பரம்", "விவசாயம்", "ప్రచారం", "రైతు", "পোস্টার", "কৃষক", "जाहिरात", "शेतकरी"],
    "prompting": ["prompt", "automation", "workflow", "checklist", "role", "context", "ai", "प्रॉम्प्ट", "ऑटोमेशन", "ப்ராம்ப்ட்", "ప్రాంప్ట్", "প্রম্পট", "प्रॉम्प्ट"],
    "data_sheets": ["data", "excel", "spreadsheet", "sheet", "formula", "sum", "chart", "csv", "sales", "डेटा", "शीट", "बिक्री", "தரவு", "விற்பனை", "డేటా", "అమ్మకాలు", "ডেটা", "বিক্রয়", "डेटा", "विक्री"],
    "coding_freelance": ["code", "coding", "html", "css", "python", "website", "portfolio", "freelance", "interview", "resume", "cv", "कोडिंग", "वेबसाइट", "इंटरव्यू", "रिज्यूमे", "கோடிங்", "நேர்காணல்", "కోడింగ్", "ఇంటర్వ్యూ", "কোডিং", "ইন্টারভিউ", "कोडिंग", "मुलाखत"],
    "resume_career": ["job", "work", "gig", "apprentice", "salary", "apply", "career", "नौकरी", "काम", "रोज़गार", "வேலை", "ఉద్యోగం", "কাজ", "চাকরি", "नोकरी"],
}

_TOKEN_RE = re.compile(r"[\w\u0900-\u0DFF]+", re.UNICODE)


class EmbeddingProvider(ABC):
    """Interface for text embedding generators."""

    model_version: str

    @abstractmethod
    def embed(self, text: str) -> list[float]:
        ...

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self.embed(t) for t in texts]


class LocalMultilingualHashEmbedder(EmbeddingProvider):
    """Deterministic zero-weight 384-dim embedder with cross-lingual concept bridges."""

    model_version = "local-multilingual-hash-v1"

    def embed(self, text: str) -> list[float]:
        vec = [0.0] * EMBED_DIM
        if not text:
            return vec
        lowered = text.lower()
        tokens = _TOKEN_RE.findall(lowered)

        # 1. Word tokens + prefix/char 3-grams hashed via SHA-256 for stability across processes
        for tok in tokens:
            self._add_feature(vec, f"w:{tok}", 1.5)
            if len(tok) >= 4:
                for i in range(len(tok) - 2):
                    self._add_feature(vec, f"c:{tok[i:i+3]}", 0.35)

        # 2. Cross-lingual concept bridge boosting semantic alignment across 6 scripts
        for concept, terms in _CONCEPT_BRIDGES.items():
            for term in terms:
                if term in lowered:
                    self._add_feature(vec, f"concept:{concept}", 3.0)
                    self._add_feature(vec, f"concept2:{concept}", 2.2)
                    break

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [round(v / norm, 6) for v in vec]
        return vec

    @staticmethod
    def _add_feature(vec: list[float], feature: str, weight: float) -> None:
        digest = hashlib.sha256(feature.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:2], "big") % EMBED_DIM
        sign = 1.0 if digest[2] % 2 == 0 else -1.0
        vec[idx] += sign * weight


class SentenceTransformerEmbedder(EmbeddingProvider):
    """Optional HuggingFace multilingual-e5-small embedder behind EMBEDDING_PROVIDER flag."""

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self.model_version = f"st:{model_name}"
        self._model = SentenceTransformer(model_name)

    def embed(self, text: str) -> list[float]:
        arr = self._model.encode(f"passage: {text}", normalize_embeddings=True)
        vals = [float(x) for x in arr.tolist()]
        if len(vals) < EMBED_DIM:
            vals.extend([0.0] * (EMBED_DIM - len(vals)))
        return vals[:EMBED_DIM]


def cosine_similarity(a: list[float] | None, b: list[float] | None) -> float:
    if not a or not b:
        return 0.0
    n = min(len(a), len(b))
    dot = sum(a[i] * b[i] for i in range(n))
    na = math.sqrt(sum(a[i] * a[i] for i in range(n)))
    nb = math.sqrt(sum(b[i] * b[i] for i in range(n)))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


@lru_cache
def get_embedding_provider() -> EmbeddingProvider:
    settings = get_settings()
    if settings.embedding_provider == "sentence_transformers":
        try:
            return SentenceTransformerEmbedder(settings.embedding_model_name)
        except Exception:
            return LocalMultilingualHashEmbedder()
    return LocalMultilingualHashEmbedder()
