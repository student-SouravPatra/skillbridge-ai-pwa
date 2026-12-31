# ADR-004: Bayesian Knowledge Tracing (BKT) First, With DKT Upgrade Path

- **Status**: Accepted
- **Date**: 2026-12-31

## Context
We need transparent adaptive difficulty and gentle Beginner/Intermediate/Pro mode promotion suggestions without requiring a GPU cluster or large historical dataset at launch.

## Decision
Implement 4-parameter **Bayesian Knowledge Tracing** (`p_init=0.20`, `p_learn=0.18`, `p_guess=0.25`, `p_slip=0.10`) paired with simplified **SM-2 spaced repetition** for quiz reviews (`apps/api/app/ai/bkt.py`). Always keep manual mode override available to the learner (`POST /api/v1/mastery/mode`).

## Upgrade Path
Once ~50,000 consented, anonymized interaction steps are collected, train a lightweight PyTorch GRU/Transformer Deep Knowledge Tracing (DKT) model behind the exact same `(p_known, skill_id, is_correct)` contract.

## Consequences
- **Positive**: Interpretable mastery percentages (`0–100%`), instant CPU execution, resilient to accidental single-tap slips, cold-start safe.
- **Negative**: Assumes independent skills rather than modeling full cross-skill transfer captured by DKT.
