"""Fulcrum scoring formulas, copied verbatim from fulcrum-rxy code/experiments/fulcrum_core.py
so this proof runs on its own. harness/test_harness.py checks this copy against fulcrum-rxy
when that repository sits next to this folder.
"""
from __future__ import annotations

BETA, ALPHA, GAMMA, EPSILON = 1.2, 0.8, 1.0, 0.1
BAND_EDGES = (0.4, 0.7)


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def rvx_multiplicative(E: float, S: float, L: float) -> float:
    raw = (E ** BETA) * (S ** GAMMA) / ((L ** ALPHA) + EPSILON)
    return raw / (1.0 + raw)


def deployment_score(E: float, S: float, L: float) -> float:
    return (E + S + (1.0 - L)) / 3.0


def band(score: float, edges: tuple[float, float] = BAND_EDGES) -> str:
    lo, hi = edges
    if score > hi:
        return "optimal"
    if score >= lo:
        return "at-risk"
    return "distributed-monolith"


def weakest(E: float, S: float, L: float) -> str:
    healthy = {"E": E, "S": S, "L": 1.0 - L}
    return min(healthy, key=healthy.get)


def rank_auc(scores_labels: list[tuple[float, int]]) -> float:
    """Rank-based ROC AUC (Mann-Whitney U) with average ranks for ties."""
    n_pos = sum(1 for _, y in scores_labels if y == 1)
    n_neg = sum(1 for _, y in scores_labels if y == 0)
    if not n_pos or not n_neg:
        return float("nan")
    combined = sorted(scores_labels, key=lambda t: t[0])
    n = len(combined)
    rank = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and combined[j + 1][0] == combined[i][0]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            rank[k] = avg
        i = j + 1
    rank_sum_pos = sum(rank[k] for k in range(n) if combined[k][1] == 1)
    u = rank_sum_pos - n_pos * (n_pos + 1) / 2.0
    return u / (n_pos * n_neg)
