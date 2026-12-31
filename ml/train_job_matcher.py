"""Train & evaluate the Skill-to-Job GBDT re-ranker on a reproducible synthetic Indian dataset.

Protected attributes (gender, region identity, language bias) are NEVER fed as model features.
Synthetic data limitation is explicitly documented in MODEL_CARD.md.
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
SEED = 2026


def build_synthetic_dataset(n: int = 3600) -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray]]:
    rng = np.random.default_rng(SEED)
    skill_overlap = rng.beta(2.2, 2.0, n)
    avg_mastery = np.clip(skill_overlap * rng.normal(1.0, 0.16, n), 0.0, 1.0)
    embedding_sim = np.clip(0.15 + 0.55 * skill_overlap + rng.normal(0.0, 0.15, n), 0.0, 1.0)
    city_match = rng.binomial(1, 0.32, n).astype(np.float32)
    state_or_remote = np.maximum(city_match, rng.binomial(1, 0.45, n).astype(np.float32))
    mode_gap = rng.choice([-2, -1, 0, 1, 2], size=n, p=[0.1, 0.2, 0.4, 0.2, 0.1]).astype(np.float32)
    verified_cred_ratio = np.clip(skill_overlap * rng.binomial(1, 0.55, n), 0.0, 1.0)

    X = np.column_stack([
        skill_overlap,
        avg_mastery,
        embedding_sim,
        city_match,
        state_or_remote,
        mode_gap,
        verified_cred_ratio,
    ]).astype(np.float32)

    # Underlying suitability score strictly independent of protected attributes
    logit = (
        -2.2
        + 2.8 * skill_overlap
        + 1.8 * avg_mastery
        + 1.0 * embedding_sim
        + 0.75 * city_match
        + 0.45 * state_or_remote
        + 0.85 * verified_cred_ratio
        - 0.65 * np.maximum(0.0, -mode_gap)
        + rng.normal(0.0, 0.45, n)
    )
    probs = 1.0 / (1.0 + np.exp(-logit))
    y = (probs >= 0.52).astype(int)

    # Separate protected attributes generated purely for fairness auditing (NEVER passed to model)
    meta = {
        "gender": rng.choice(["woman", "man", "nonbinary_or_undisclosed"], size=n, p=[0.46, 0.48, 0.06]),
        "language": rng.choice(["en", "hi", "ta", "te", "bn", "mr"], size=n),
        "region": rng.choice(["north", "south", "west", "east"], size=n),
    }
    return X, y, meta


def main() -> None:
    X, y, meta = build_synthetic_dataset()
    idx = np.arange(len(y))
    tr_idx, te_idx = train_test_split(idx, test_size=0.25, random_state=SEED, stratify=y)

    model = HistGradientBoostingClassifier(
        max_iter=120,
        max_depth=4,
        learning_rate=0.07,
        random_state=SEED,
    )
    model.fit(X[tr_idx], y[tr_idx])

    probs = model.predict_proba(X[te_idx])[:, 1]
    preds = (probs >= 0.5).astype(int)
    yt = y[te_idx]

    metrics = {
        "version": "gbdt-reranker-v1",
        "dataset": "synthetic_indian_local_work_v1 (n=3600, explicitly synthetic)",
        "features": [
            "skill_overlap",
            "avg_mastery_on_req",
            "embedding_sim",
            "city_match",
            "state_or_remote",
            "mode_gap",
            "verified_cred_ratio",
        ],
        "protected_attributes_excluded": True,
        "train_size": int(len(tr_idx)),
        "test_size": int(len(te_idx)),
        "roc_auc": round(float(roc_auc_score(yt, probs)), 4),
        "f1": round(float(f1_score(yt, preds)), 4),
        "precision": round(float(precision_score(yt, preds)), 4),
        "recall": round(float(recall_score(yt, preds)), 4),
    }

    artifacts_dir = ROOT / "ml" / "artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "version": "gbdt-reranker-v1", "features": metrics["features"]}, artifacts_dir / "job_matcher_gbdt.joblib")
    (artifacts_dir / "job_matcher_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    # Save test metadata for independent fairness audit
    np.savez(
        artifacts_dir / "job_matcher_eval_split.npz",
        y_true=yt,
        y_pred=preds,
        probs=probs,
        gender=meta["gender"][te_idx],
        language=meta["language"][te_idx],
        region=meta["region"][te_idx],
    )
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
