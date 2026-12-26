"""Robustness of the separation result -> results/robustness.json.

1. How much of the separation comes from the shared-library rules? Recompute the score with
   (a) L without shared domain types, (b) S from directly edited modules only, (c) both.
2. Bootstrap 95% interval for the AUC (resampling boundaries within each group; optimistic,
   because boundaries that share a callee are not independent).
3. The hop delay actually observed: per-call caller wait in the hop run minus the loopback run.
Usage: python harness/robustness.py
"""
from __future__ import annotations

import json
import os
import random
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "harness"))
from fulcrum_score import deployment_score, rank_auc, rvx_multiplicative  # noqa: E402

S = json.load(open(os.path.join(ROOT, "results", "summary.json"), encoding="utf-8"))
H = json.load(open(os.path.join(ROOT, "results", "summary-hop1000.json"), encoding="utf-8"))
cuts = S["cuts"]


def direct_S(c):
    """S counting only modules a feature edited directly (no shared-library propagation)."""
    mod = c["callee_module"]
    build = mod.split("/")[0]
    touched = co = 0
    for cs in S["changesets"]:
        mods = sorted({f.split("/")[0] + "/" + f.split("/")[1] for f in cs["files"] if f.startswith(build + "/")})
        if mod in mods:
            touched += 1
            co += len(mods) > 1
    return 1.0 if touched == 0 else 1 - co / touched


def variant(no_types=False, direct=False):
    rows = []
    for c in cuts:
        sf = c["surface"]
        surface = (0 if no_types else len(sf["shared_domain_types"])) + len(sf["sync_out"]) + len(sf["sync_in"]) + 0.5 * len(sf["event_links"])
        L = min(1.0, surface / 20)
        Sv = direct_S(c) if direct else (1.0 if c["S"] is None else c["S"])
        rows.append((deployment_score(c["E"], Sv, L), rvx_multiplicative(c["E"], Sv, L), c["label"]))
    return {"score_auc": rank_auc([(r[0], r[2]) for r in rows]), "rvx_auc": rank_auc([(r[1], r[2]) for r in rows])}


def boot(key, n=5000, seed=7):
    rng = random.Random(seed)
    g0 = [c for c in cuts if c["label"] == 0]
    g1 = [c for c in cuts if c["label"] == 1]
    vals = []
    for _ in range(n):
        smp = [rng.choice(g0) for _ in g0] + [rng.choice(g1) for _ in g1]
        vals.append(rank_auc([(c[key], c["label"]) for c in smp]))
    vals.sort()
    return {"lo": vals[int(0.025 * n)], "hi": vals[int(0.975 * n) - 1]}


hop_delta = []
hc = {c["cut"]: c for c in H["cuts"]}
for c in cuts:
    if not c["async"] and c["cut"] in hc:
        hop_delta.append({"cut": c["cut"], "base_ms": c["caller_blocked_ms_per_call"],
                          "hop_ms": hc[c["cut"]]["caller_blocked_ms_per_call"],
                          "delta_ms": hc[c["cut"]]["caller_blocked_ms_per_call"] - c["caller_blocked_ms_per_call"]})
fast = [d["delta_ms"] for d in hop_delta if d["base_ms"] < 15]
out = {
    "as_built": variant(), "no_shared_types_in_L": variant(no_types=True), "direct_edits_only_S": variant(direct=True),
    "both_removed": variant(no_types=True, direct=True),
    "auc_ci": {"score": boot("score"), "rvx": boot("rvx")},
    "sync_only_E_auc": rank_auc([(c["E"], c["label"]) for c in cuts if not c["async"]]),
    "pairs": {"total": sum(1 for a in cuts if a["label"] == 0) * sum(1 for b in cuts if b["label"] == 1),
              "ordered": sum(1 for a in cuts if a["label"] == 0 for b in cuts if b["label"] == 1 if b["score"] > a["score"])},
    "n": {"dm": sum(1 for c in cuts if c["label"] == 0), "ms": sum(1 for c in cuts if c["label"] == 1)},
    "hop": {"requested_ms": H["hop_delay_micros"] / 1000, "fast_call_median_added_ms": statistics.median(fast) if fast else None,
            "fast_call_min_added_ms": min(fast) if fast else None, "fast_call_max_added_ms": max(fast) if fast else None,
            "per_cut": hop_delta},
}
with open(os.path.join(ROOT, "results", "robustness.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
for k in ("as_built", "no_shared_types_in_L", "direct_edits_only_S", "both_removed"):
    print(f"{k:22s} score AUC {out[k]['score_auc']:.3f}  RVx AUC {out[k]['rvx_auc']:.3f}")
print("AUC 95% bootstrap:", {k: (round(v['lo'], 3), round(v['hi'], 3)) for k, v in out["auc_ci"].items()})
print("hop requested", out["hop"]["requested_ms"], "ms; fast calls gained median",
      round(out["hop"]["fast_call_median_added_ms"], 2), "ms (", round(out["hop"]["fast_call_min_added_ms"], 2), "to",
      round(out["hop"]["fast_call_max_added_ms"], 2), ")")
