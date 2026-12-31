"""Live 'Is this message a scam?' analyzer for Indian digital literacy & UPI safety (P2)."""

from __future__ import annotations

import re
from dataclasses import dataclass

_SCAM_SIGNALS: list[tuple[re.Pattern[str], int, str]] = [
    (re.compile(r"(enter|share|put|type).{0,24}(upi\s*pin|pin|mpin).{0,32}(receive|get|claim|refund|cashback)", re.I), 45, "UPI PIN is NEVER needed to receive money, refunds, or cashback."),
    (re.compile(r"(share|tell|send|forward).{0,20}\botp\b|ओटीपी.{0,16}(बताएं|भेजें)", re.I), 40, "Asks you to share a one-time password (OTP)."),
    (re.compile(r"\b(kyc|pan|aadhaar|account|sim)\b.{0,30}(blocked|suspend|expire|deactivat|band|बंद)", re.I), 30, "Creates fake fear that your KYC, SIM, or bank account will be blocked."),
    (re.compile(r"(anydesk|teamviewer|quicksupport|rustdesk|screen\s*share|\.apk\b)", re.I), 45, "Asks you to install remote-control or unknown APK apps."),
    (re.compile(r"(won|winner|lottery|lucky\s*draw|prize|jackpot|crore|लाख\s*जीते|இலவச|లాటరీ)", re.I), 35, "Promises unexpected prize/lottery winnings."),
    (re.compile(r"(urgent|immediately|within\s*\d+\s*(min|hour)|act\s*now|last\s*chance|तुरंत)", re.I), 20, "Uses high urgency to stop you from thinking or verifying."),
    (re.compile(r"(bit\.ly|tinyurl\.com|cutt\.ly|t\.me/|wa\.me/|http://\d+\.\d+\.\d+\.\d+)", re.I), 25, "Contains a shortened or suspicious raw link."),
    (re.compile(r"(electricity\s*bill|bijli|power\s*cut).{0,30}(tonight|disconnect|9:?30|call)", re.I), 35, "Matches the common fake electricity-bill disconnection scam."),
    (re.compile(r"(part[\s-]*time\s*job|earn\s*₹?\s*\d{4,5}\s*daily|like\s*youtube|telegram\s*task)", re.I), 30, "Matches the prepaid Telegram/task job scam pattern."),
]


@dataclass
class ScamCheckResult:
    verdict: str  # safe | caution | likely_scam
    risk_score: int
    reasons: list[str]
    advice: str


def analyze_scam_message(message: str) -> ScamCheckResult:
    text = message.strip()
    score = 0
    reasons: list[str] = []

    for pattern, weight, reason in _SCAM_SIGNALS:
        if pattern.search(text):
            score += weight
            reasons.append(reason)

    score = min(100, score)
    if score >= 50:
        verdict = "likely_scam"
        advice = "Do NOT click links, install apps, or enter your UPI PIN/OTP. Block the sender and verify directly inside your official bank app or call 1930 (India Cyber Crime Helpline)."
    elif score >= 20:
        verdict = "caution"
        advice = "Pause before acting. Verify with the official app, bank branch, or a trusted family member. Never share OTP or UPI PIN."
    else:
        verdict = "safe"
        advice = "No obvious scam patterns matched — still stay careful with links and never share your OTP or UPI PIN to receive money."

    return ScamCheckResult(
        verdict=verdict,
        risk_score=score,
        reasons=reasons or ["No known high-risk phishing or UPI-fraud signals detected."],
        advice=advice,
    )
