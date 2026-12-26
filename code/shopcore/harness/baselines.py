"""Compare the Fulcrum score with established coupling baselines, with tie-aware AUC and DeLong intervals
-> results/baselines.json.

Baselines (each scored so that a higher value means a healthier boundary):
  calls per checkout          fewer synchronous calls is better (runtime fan-out)
  sync fan-in + fan-out       afferent plus efferent synchronous coupling of the callee (structural coupling)
  logical coupling            co-change count of the callee across the 7 features, direct edits only (Gall et al.)
  shared-library dependency   1 if the callee imports the shared domain library, else 0 (Shared Persistency /
                              shared-model smell)
  shared domain types         number of shared domain types the callee imports
Fulcrum scorers: the deployment score and RVx, as built and with the shared-library rules switched off.
AUC is tie-aware (a tie counts 0.5). The 95% interval is DeLong's, which accounts for the pairwise structure;
with 15 and 7 boundaries it is wide, and it treats boundaries as independent, which they are not quite.
Usage: python harness/baselines.py
"""
from __future__ import annotations

import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "harness"))
from fulcrum_score import deployment_score, rvx_multiplicative  # noqa: E402

S = json.load(open(os.path.join(ROOT, "results", "summary.json"), encoding="utf-8"))
cuts = S["cuts"]


def direct_co(c):
    mod = c["callee_module"]
    build = mod.split("/")[0]
    touched = co = 0
    for cs in S["changesets"]:
        mods = {f.split("/")[0] + "/" + f.split("/")[1] for f in cs["files"] if f.startswith(build + "/")}
        if mod in mods:
            touched += 1
            co += len(mods) > 1
    return touched, co


def off_rules(c):
    sf = c["surface"]
    L = min(1.0, (len(sf["sync_out"]) + len(sf["sync_in"]) + 0.5 * len(sf["event_links"])) / 20)
    t, co = direct_co(c)
    Sv = 1.0 if t == 0 else 1 - co / t
    return deployment_score(c["E"], Sv, L), rvx_multiplicative(c["E"], Sv, L)


def delong(pos, neg):
    """AUC = P(pos > neg) + 0.5 P(tie), with DeLong's variance."""
    m, n = len(pos), len(neg)
    psi = lambda x, y: 1.0 if x > y else (0.5 if x == y else 0.0)
    v10 = [sum(psi(x, y) for y in neg) / n for x in pos]
    v01 = [sum(psi(x, y) for x in pos) / m for y in neg]
    auc = sum(v10) / m
    s10 = sum((v - auc) ** 2 for v in v10) / (m - 1)
    s01 = sum((v - auc) ** 2 for v in v01) / (n - 1)
    se = math.sqrt(s10 / m + s01 / n)
    return {"auc": auc, "se": se, "lo": max(0.0, auc - 1.96 * se), "hi": min(1.0, auc + 1.96 * se)}


scorers = {
    "Fulcrum deployment score (as built)": lambda c: c["score"],
    "Fulcrum RVx (as built)": lambda c: c["rvx"],
    "Fulcrum score, shared-library rules off": lambda c: off_rules(c)[0],
    "Fulcrum RVx, shared-library rules off": lambda c: off_rules(c)[1],
    "baseline: fewer calls per checkout": lambda c: -c["calls_per_checkout"],
    "baseline: lower sync fan-in + fan-out": lambda c: -(len(c["surface"]["sync_in"]) + len(c["surface"]["sync_out"])),
    "baseline: lower logical coupling (co-changes)": lambda c: -direct_co(c)[1],
    "baseline: no shared-library dependency": lambda c: -(1 if c["surface"]["shared_domain_types"] else 0),
    "baseline: fewer shared domain types": lambda c: -len(c["surface"]["shared_domain_types"]),
}
out = {}
for name, f in scorers.items():
    pos = [f(c) for c in cuts if c["label"] == 1]
    neg = [f(c) for c in cuts if c["label"] == 0]
    out[name] = delong(pos, neg)
    out[name]["ties"] = sum(1 for x in pos for y in neg if x == y)
    out[name]["misordered"] = sum(1 for x in pos for y in neg if x < y)
out["_n"] = {"ms": sum(1 for c in cuts if c["label"] == 1), "dm": sum(1 for c in cuts if c["label"] == 0)}
json.dump(out, open(os.path.join(ROOT, "results", "baselines.json"), "w", encoding="utf-8"), indent=1)
for k, v in out.items():
    if not k.startswith("_"):
        print(f"{k:48s} AUC {v['auc']:.3f}  95% [{v['lo']:.2f}, {v['hi']:.2f}]  misordered {v['misordered']:3d}  ties {v['ties']:3d}")
