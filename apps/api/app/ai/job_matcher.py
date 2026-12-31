"""Explainable skill-to-job matching using embeddings + GBDT re-ranker.

Protected attributes (gender, region identity, language bias) are strictly excluded
from scoring features; fairness is audited independently in ml/eval_bias.py.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from app.ai.embeddings import cosine_similarity, get_embedding_provider

MODE_RANK = {"beginner": 0, "intermediate": 1, "pro": 2}
MODEL_PATH = Path(
    os.getenv("JOB_MATCHER_MODEL_PATH")
    or str(Path(__file__).resolve().parents[4] / "ml" / "artifacts" / "job_matcher_gbdt.joblib")
)
_cached_model: Any = None
_model_version = "calibrated-linear-fallback-v1"


def warm_job_matcher() -> str:
    """Pre-load the GBDT artifact at app startup to eliminate cold-start tail latency."""
    _load_gbdt()
    return _model_version


def _load_gbdt():
    global _cached_model, _model_version
    if _cached_model is not None:
        return _cached_model
    if MODEL_PATH.exists():
        try:
            import joblib

            bundle = joblib.load(MODEL_PATH)
            _cached_model = bundle.get("model")
            _model_version = bundle.get("version", "gbdt-reranker-v1")
            return _cached_model
        except Exception:  # noqa: S110
            pass
    _cached_model = False
    return None


@dataclass
class MatchFeatures:
    skill_overlap: float
    avg_mastery_on_req: float
    embedding_sim: float
    city_match: float
    state_or_remote: float
    mode_gap: float
    verified_cred_ratio: float

    def to_array(self) -> np.ndarray:
        return np.array(
            [[
                self.skill_overlap,
                self.avg_mastery_on_req,
                self.embedding_sim,
                self.city_match,
                self.state_or_remote,
                self.mode_gap,
                self.verified_cred_ratio,
            ]],
            dtype=np.float32,
        )


@dataclass
class JobMatchResult:
    score: float
    explanation: str
    matched_skill_names: list[str]
    model_version: str


def extract_features(
    *,
    user_skill_mastery: dict[str, float],
    verified_skill_ids: set[str],
    user_city: str,
    user_state: str,
    user_mode: str,
    user_profile_vec: list[float],
    job_required_skill_ids: list[str],
    job_city: str,
    job_state: str,
    job_remote: bool,
    job_mode: str,
    job_vec: list[float],
) -> MatchFeatures:
    req = list(dict.fromkeys(job_required_skill_ids))
    if req:
        mastered_hits = [user_skill_mastery.get(sid, 0.0) for sid in req]
        skill_overlap = sum(1 for v in mastered_hits if v >= 0.45) / len(req)
        avg_mastery = sum(mastered_hits) / len(req)
        verified_ratio = sum(1 for sid in req if sid in verified_skill_ids) / len(req)
    else:
        skill_overlap = 0.5
        avg_mastery = 0.5
        verified_ratio = 0.0

    embed_sim = max(0.0, cosine_similarity(user_profile_vec, job_vec))
    c_match = 1.0 if user_city and job_city and user_city.strip().lower() == job_city.strip().lower() else 0.0
    sr_match = 1.0 if job_remote or c_match or (user_state and job_state and user_state.strip().lower() == job_state.strip().lower()) else 0.0
    mode_gap = float(MODE_RANK.get(user_mode, 0) - MODE_RANK.get(job_mode, 0))
    return MatchFeatures(
        skill_overlap=round(skill_overlap, 4),
        avg_mastery_on_req=round(avg_mastery, 4),
        embedding_sim=round(embed_sim, 4),
        city_match=c_match,
        state_or_remote=sr_match,
        mode_gap=mode_gap,
        verified_cred_ratio=round(verified_ratio, 4),
    )


def score_job_match(
    *,
    user_skill_mastery: dict[str, float],
    verified_skill_ids: set[str],
    skill_titles_by_id: dict[str, str],
    user_city: str,
    user_state: str,
    user_mode: str,
    user_trade: str,
    job_required_skill_ids: list[str],
    job_city: str,
    job_state: str,
    job_remote: bool,
    job_mode: str,
    job_title: str,
    job_description: str,
    job_embedding: list[float] | None,
) -> JobMatchResult:
    embedder = get_embedding_provider()
    completed_titles = [
        skill_titles_by_id[sid]
        for sid, p in user_skill_mastery.items()
        if p >= 0.45 and sid in skill_titles_by_id
    ]
    profile_text = f"{user_mode} {user_trade} " + " ".join(completed_titles)
    user_vec = embedder.embed(profile_text)
    j_vec = job_embedding or embedder.embed(f"{job_title} {job_description}")

    feats = extract_features(
        user_skill_mastery=user_skill_mastery,
        verified_skill_ids=verified_skill_ids,
        user_city=user_city,
        user_state=user_state,
        user_mode=user_mode,
        user_profile_vec=user_vec,
        job_required_skill_ids=job_required_skill_ids,
        job_city=job_city,
        job_state=job_state,
        job_remote=job_remote,
        job_mode=job_mode,
        job_vec=j_vec,
    )

    model = _load_gbdt()
    if model is not None:
        raw_prob = float(model.predict_proba(feats.to_array())[0][1])
        score = round(min(max(raw_prob, 0.05), 0.99), 4)
        ver = _model_version
    else:
        linear = (
            0.34 * feats.skill_overlap
            + 0.22 * feats.avg_mastery_on_req
            + 0.14 * feats.embedding_sim
            + 0.14 * feats.city_match
            + 0.08 * feats.state_or_remote
            + 0.08 * feats.verified_cred_ratio
        )
        score = round(min(max(0.18 + linear * 0.8, 0.05), 0.98), 4)
        ver = "calibrated-linear-fallback-v1"

    matched_names = [
        skill_titles_by_id[sid]
        for sid in job_required_skill_ids
        if user_skill_mastery.get(sid, 0.0) >= 0.45 and sid in skill_titles_by_id
    ]
    reasons: list[str] = []
    if matched_names:
        reasons.append(f"you practiced {', '.join(matched_names[:2])}")
    if any(sid in verified_skill_ids for sid in job_required_skill_ids):
        reasons.append("you hold a verified Skill Passport credential")
    if feats.city_match:
        reasons.append(f"you live in {job_city}")
    elif job_remote:
        reasons.append("it allows remote work")
    elif feats.state_or_remote:
        reasons.append(f"it is in your state ({job_state})")

    if reasons:
        explanation = "Matched because " + " and ".join(reasons) + "."
    else:
        explanation = f"Shown as an exploration role for {job_mode} level — complete the required skill lessons to boost your match."

    return JobMatchResult(
        score=score,
        explanation=explanation,
        matched_skill_names=matched_names,
        model_version=ver,
    )
