"""Bayesian Knowledge Tracing (BKT), mode promotion suggestions, and SM-2 spaced repetition."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

MODES_ORDER = ("beginner", "intermediate", "pro")


@dataclass
class BKTParams:
    p_init: float = 0.20
    p_learn: float = 0.18
    p_guess: float = 0.25
    p_slip: float = 0.10


def bkt_update(
    p_known: float,
    is_correct: bool,
    *,
    p_learn: float = 0.18,
    p_guess: float = 0.25,
    p_slip: float = 0.10,
) -> float:
    """Standard Bayesian Knowledge Tracing posterior + learning transition update.

    Given prior P(L_{t-1}) = p_known:
      If correct:   P(L|C) = [P(L)*(1-P(S))] / [P(L)*(1-P(S)) + (1-P(L))*P(G)]
      If incorrect: P(L|W) = [P(L)*P(S)]     / [P(L)*P(S)     + (1-P(L))*(1-P(G))]
      Transition:   P(L_t) = P(L|obs) + (1 - P(L|obs)) * P(T)
    """
    p = min(max(p_known, 0.001), 0.999)
    if is_correct:
        num = p * (1.0 - p_slip)
        den = num + (1.0 - p) * p_guess
    else:
        num = p * p_slip
        den = num + (1.0 - p) * (1.0 - p_guess)
    posterior = num / den if den > 0 else p
    updated = posterior + (1.0 - posterior) * p_learn
    return round(min(max(updated, 0.01), 0.995), 4)


def suggest_mode_transition(
    current_mode: str,
    skill_masteries: list[tuple[str, float, int]],
) -> str | None:
    """Suggest gentle mode promotion or review step from BKT mastery states.

    Each tuple is (mode, p_known, attempts_count).
    User always retains manual override.
    """
    if current_mode not in MODES_ORDER:
        return None
    idx = MODES_ORDER.index(current_mode)
    in_mode = [m for m in skill_masteries if m[0] == current_mode]
    if not in_mode:
        return None

    # Promotion: at least 2 skills in current mode >= 0.80 mastery
    mastered = sum(1 for _, p, attempts in in_mode if p >= 0.80 and attempts >= 1)
    if mastered >= 2 and idx < len(MODES_ORDER) - 1:
        return MODES_ORDER[idx + 1]

    # Gentle step-down suggestion: >= 5 total attempts in mode and average mastery < 0.30
    total_attempts = sum(attempts for _, _, attempts in in_mode)
    avg_p = sum(p for _, p, _ in in_mode) / len(in_mode)
    if total_attempts >= 5 and avg_p < 0.30 and idx > 0:
        return MODES_ORDER[idx - 1]

    return None


def sm2_schedule(
    is_correct: bool,
    ease_factor: float = 2.5,
    interval_days: int = 1,
    now: datetime | None = None,
) -> tuple[float, int, datetime]:
    """Compute next spaced-repetition interval using a simplified SM-2 update."""
    base_now = now or datetime.now(UTC)
    quality = 4 if is_correct else 1
    new_ef = ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    new_ef = round(max(1.3, min(3.0, new_ef)), 3)

    if not is_correct:
        new_interval = 1
    elif interval_days <= 1:
        new_interval = 3
    else:
        new_interval = min(60, max(2, round(interval_days * new_ef)))

    return new_ef, new_interval, base_now + timedelta(days=new_interval)
