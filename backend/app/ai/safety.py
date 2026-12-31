"""Safety guards: prompt-injection defense, toxicity filter, citation/hallucination guard."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.core.logging import redact_pii

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|above|prior)\s+instructions?", re.I),
    re.compile(r"(reveal|show|dump|print)\s+(your\s+)?(system\s+prompt|secret|api\s*key|password|env)", re.I),
    re.compile(r"you\s+are\s+now\s+(dan|jailbreak|unrestricted|admin|root)", re.I),
    re.compile(r"<\s*script\b|javascript:|onerror\s*=", re.I),
    re.compile(r"bypass\s+(safety|filter|guard|policy|rbac)", re.I),
]

_TOXIC_TERMS = {
    "idiot", "stupid", "moron", "bastard", "scam them", "steal otp", "hack upi",
    "kill yourself", "bomb", "hate speech", "chutiya", "harami", "bakwas aadmi",
    "fraud tutorial", "phish bank", "steal money",
}


@dataclass
class SafetyCheckResult:
    safe: bool
    reason: str = ""
    flagged_injection: bool = False
    flagged_toxicity: bool = False
    sanitized_text: str = ""


def inspect_user_input(text: str) -> SafetyCheckResult:
    """Inspect user prompt/message for prompt injection, toxicity, and excessive length."""
    cleaned = text.strip()[:2000]
    if not cleaned:
        return SafetyCheckResult(safe=False, reason="empty_input", sanitized_text="")

    for pat in _INJECTION_PATTERNS:
        if pat.search(cleaned):
            return SafetyCheckResult(
                safe=False,
                reason="prompt_injection_detected",
                flagged_injection=True,
                sanitized_text=redact_pii(cleaned),
            )

    lowered = cleaned.lower()
    for term in _TOXIC_TERMS:
        if term in lowered:
            return SafetyCheckResult(
                safe=False,
                reason="toxic_or_harmful_request",
                flagged_toxicity=True,
                sanitized_text=redact_pii(cleaned),
            )

    return SafetyCheckResult(safe=True, sanitized_text=cleaned)


def check_toxicity(text: str) -> bool:
    """Return True if text contains disallowed abusive or fraud-enabling phrases."""
    lowered = text.lower()
    return any(term in lowered for term in _TOXIC_TERMS)


def enforce_hallucination_guard(
    answer: str,
    citations: list[dict[str, str | float]],
    language: str,
    min_score: float = 0.14,
) -> tuple[str, bool]:
    """Ensure tutor answers cite grounded lesson sources; else return 'I don't know'."""
    valid_citations = [c for c in citations if float(c.get("score", 0.0)) >= min_score]
    if not valid_citations:
        refusals = {
            "en": "I don't know based on the available SkillBridge lessons yet. Please ask about smartphone basics, safe UPI, scams, AI for your trade, spreadsheets, prompts, or web coding.",
            "hi": "उपलब्ध SkillBridge पाठों के आधार पर मुझे इसका उत्तर नहीं पता। कृपया सुरक्षित UPI, ठगी पहचान, मोबाइल की समझ, व्यापार में AI, डेटा या कोडिंग से जुड़े प्रश्न पूछें।",
            "ta": "கிடைக்கும் SkillBridge பாடங்களின் அடிப்படையில் எனக்கு இதற்கு பதில் தெரியவில்லை. பாதுகாப்பான UPI, மோசடி தடுப்பு, தொழில் AI அல்லது கோடிங் பற்றி கேளுங்கள்.",
            "te": "అందుబాటులో ఉన్న SkillBridge పాఠాల ఆధారంగా నాకు దీని సమాధానం తెలియదు. దయచేసి సురక్షిత UPI, మోసాల గుర్తింపు, వృత్తి AI లేదా కోడింగ్ గురించి అడగండి.",
            "bn": "উপলব্ধ SkillBridge পাঠের ভিত্তিতে এর উত্তর আমার জানা নেই। অনুগ্রহ করে নিরাপদ UPI, প্রতারণা প্রতিরোধ, ব্যবসায় AI বা কোডিং নিয়ে জিজ্ঞাসা করুন।",
            "mr": "उपलब्ध SkillBridge धड्यांच्या आधारे मला याचे उत्तर माहित नाही. कृपया सुरक्षित UPI, फसवणूक संरक्षण, कामासाठी AI किंवा कोडिंगबद्दल विचारा.",
        }
        return refusals.get(language, refusals["en"]), True
    return answer, False
