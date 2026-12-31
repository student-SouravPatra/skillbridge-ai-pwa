"""ML Evaluation: Bayesian Knowledge Tracing (BKT) sanity & convergence checks."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from app.ai.bkt import bkt_update, sm2_schedule, suggest_mode_transition  # noqa: E402


def main() -> None:
    p = 0.20
    correct_curve = [p]
    for _ in range(8):
        p = bkt_update(p, True)
        correct_curve.append(p)

    # Assertions: non-decreasing up to 0.995 cap, strictly increasing through step 5, reaches >=0.80 by step 4
    assert all(correct_curve[i] <= correct_curve[i + 1] for i in range(len(correct_curve) - 1))
    assert all(correct_curve[i] < correct_curve[i + 1] for i in range(4))
    assert correct_curve[4] >= 0.80, f"Expected >=0.80 after 4 correct, got {correct_curve[4]}"

    # Slip resilience: one wrong answer after mastery drops mildly, never collapses to 0
    after_slip = bkt_update(correct_curve[-1], False)
    assert 0.50 < after_slip < correct_curve[-1]

    # Mode transition sanity
    assert suggest_mode_transition("beginner", [("beginner", 0.86, 3), ("beginner", 0.82, 2)]) == "intermediate"
    assert suggest_mode_transition("intermediate", [("intermediate", 0.20, 6)]) == "beginner"
    assert suggest_mode_transition("pro", [("pro", 0.95, 5), ("pro", 0.95, 5)]) is None

    # SM-2 interval expansion
    ef, iv, _ = sm2_schedule(True, 2.5, 1)
    assert iv == 3
    _, iv2, _ = sm2_schedule(True, ef, iv)
    assert iv2 > iv

    report = {
        "status": "PASS",
        "model": "Bayesian Knowledge Tracing (BKT v1)",
        "correct_curve": correct_curve,
        "after_single_slip": after_slip,
        "mastery_step_4": correct_curve[4],
    }
    out = ROOT / "ml" / "artifacts" / "bkt_eval.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
