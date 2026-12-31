"""Fairness & bias audit of the job-matching model across gender, language, and region."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def group_metrics(y_true: np.ndarray, y_pred: np.ndarray, groups: np.ndarray) -> dict:
    out = {}
    sel_rates = []
    tprs = []
    for g in sorted(set(groups.tolist())):
        mask = groups == g
        n = int(mask.sum())
        if n == 0:
            continue
        sr = float(y_pred[mask].mean())
        pos = mask & (y_true == 1)
        tpr = float(y_pred[pos].mean()) if pos.sum() > 0 else 0.0
        sel_rates.append(sr)
        tprs.append(tpr)
        out[str(g)] = {
            "count": n,
            "selection_rate": round(sr, 4),
            "true_positive_rate": round(tpr, 4),
        }
    di = round(min(sel_rates) / max(max(sel_rates), 1e-6), 4) if sel_rates else 1.0
    eo_gap = round(max(tprs) - min(tprs), 4) if tprs else 0.0
    return {
        "groups": out,
        "disparate_impact_ratio": di,
        "equal_opportunity_gap": eo_gap,
        "fairness_pass_80pct_rule": di >= 0.80,
    }


def main() -> None:
    split_path = ROOT / "ml" / "artifacts" / "job_matcher_eval_split.npz"
    if not split_path.exists():
        raise FileNotFoundError("Run ml/train_job_matcher.py first.")
    data = np.load(split_path, allow_pickle=True)
    y_true = data["y_true"]
    y_pred = data["y_pred"]

    audit = {
        "model_version": "gbdt-reranker-v1",
        "data_note": "Evaluated on synthetic holdout split (n=900). Re-run on anonymized production logs before live scaling.",
        "gender": group_metrics(y_true, y_pred, data["gender"]),
        "language": group_metrics(y_true, y_pred, data["language"]),
        "region": group_metrics(y_true, y_pred, data["region"]),
    }
    out = ROOT / "ml" / "artifacts" / "bias_audit.json"
    out.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
