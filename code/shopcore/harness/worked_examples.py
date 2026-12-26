"""Recompute every number the deck and article show as a worked calculation -> results/worked.json.

Everything is derived from results/summary.json (and summary-hop1000.json) with the paper's
formulas, step by step, and cross-checked against the values analyze.py stored. A mismatch stops
the script, so a worked example can never disagree with the measured run.
Usage: python harness/worked_examples.py
"""
from __future__ import annotations

import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
S = json.load(open(os.path.join(RES, "summary.json"), encoding="utf-8"))
HOPF = os.path.join(RES, "summary-hop1000.json")
H = json.load(open(HOPF, encoding="utf-8")) if os.path.exists(HOPF) else None
BETA, ALPHA, EPS, L_CAP, KAPPA = 1.2, 0.8, 0.1, 20.0, 5.0
USD = S["vcpu_hour_usd"]
CUTS = {c["cut"]: c for c in S["cuts"]}
O = S["outcomes"]
problems = []


def check(name, mine, stored, tol=0.002):
    if stored is not None and abs(mine - stored) > tol:
        problems.append(f"{name}: computed {mine} vs stored {stored}")


def band(x):
    return "optimal" if x > 0.7 else ("at-risk" if x >= 0.4 else "distributed-monolith")


def rvx_parts(E, S_, L):
    num = E ** BETA * S_
    den = L ** ALPHA + EPS
    raw = num / den
    return num, den, raw, raw / (1 + raw)


def boundary(cut):
    c = CUTS[cut]
    sf = c["surface"]
    E = 1.0 if c["async"] else min(1.0, c["callee_self_ms_per_call"] / c["caller_blocked_ms_per_call"])
    S_ = 1.0 if c["S"] is None else 1 - c["S_co"] / c["S_touched"]
    n_types, n_out, n_in, n_ev = len(sf["shared_domain_types"]), len(sf["sync_out"]), len(sf["sync_in"]), len(sf["event_links"])
    surface = n_types + n_out + n_in + 0.5 * n_ev
    L = min(1.0, surface / L_CAP)
    score = (E + S_ + 1 - L) / 3
    num, den, raw, rvx = rvx_parts(E, S_, L)
    check(cut + " E", E, c["E"])
    check(cut + " L", L, c["L"])
    check(cut + " score", score, c["score"])
    check(cut + " rvx", rvx, c["rvx"])
    healthy = {"E": E, "S": S_, "L": 1 - L}
    return {"cut": cut, "async": c["async"], "calls": c["calls_per_checkout"],
            "blocked": c["caller_blocked_ms_per_call"], "self": c["callee_self_ms_per_call"], "E": E,
            "S_co": c["S_co"], "S_touched": c["S_touched"], "S_na": c["S"] is None, "S": S_,
            "types": sf["shared_domain_types"], "sync_out": sf["sync_out"], "sync_in": sf["sync_in"],
            "events": sf["event_links"], "surface": surface, "L": L, "score": score, "band": band(score),
            "rvx_num": num, "rvx_den": den, "rvx_raw": raw, "rvx": rvx, "weakest": min(healthy, key=healthy.get),
            "handling": c["callee_handling_ms_per_call"],
            "wasted_per_call": 0.0 if c["async"] else max(0.0, c["caller_blocked_ms_per_call"] - c["callee_handling_ms_per_call"])}


def estate(arch):
    cs = [boundary(c["cut"]) for c in S["cuts"] if c["arch"] == arch]
    w = sum(c["calls"] for c in cs)
    bands = {b: sum(1 for c in cs if c["band"] == b) for b in ("distributed-monolith", "at-risk", "optimal")}
    return {"n": len(cs), "bands": bands, "mean": sum(c["score"] for c in cs) / len(cs),
            "traffic_weighted": sum(c["score"] * c["calls"] for c in cs) / w,
            "min": min(c["score"] for c in cs), "max": max(c["score"] for c in cs),
            "s_zero": sum(1 for c in cs if not c["S_na"] and c["S"] == 0),
            "weakest_counts": {k: sum(1 for c in cs if c["weakest"] == k) for k in "ESL"},
            "mean_E_sync": (lambda xs: sum(xs) / len(xs))([c["E"] for c in cs if not c["async"]]),
            "dmc_ms": sum(c["calls"] * c["wasted_per_call"] for c in cs),
            "worst": sorted(cs, key=lambda c: -(1 - c["score"]) * c["calls"])[:3]}


def usd_per_million(cpu_ms):
    return cpu_ms / 1000 * 1e6 / 3600 * USD


ex = {k: boundary(k) for k in ["dm-checkout -> dm-price", "dm-checkout -> dm-customer", "dm-checkout -> dm-inventory",
                               "ms-ordering -> ms-inventory", "ms-ordering -> ms-payment", "ms-ordering -> ms-customer (event)"]}
est = {a: estate(a) for a in ("distributed-monolith", "microservices")}
for a in est:
    check(a + " DMC", est[a]["dmc_ms"], O[a]["dmc_wasted_ms_per_checkout"], tol=1.0)

# Khan's Law what-if on one measured healthy boundary: break one dimension at a time
base = ex["ms-ordering -> ms-inventory"]
whatif = []
for wid, label, E, S_, L in [("measured", "as measured", base["E"], base["S"], base["L"]),
                             ("lowE", "E falls to 0.10 (chatty)", 0.10, base["S"], base["L"]),
                             ("noS", "S falls to 0 (always co-changes)", base["E"], 0.0, base["L"]),
                             ("highL", "L rises to 1.0 (overloaded team)", base["E"], base["S"], 1.0)]:
    sc = (E + S_ + 1 - L) / 3
    whatif.append({"id": wid, "case": label, "E": E, "S": S_, "L": L, "score": sc, "band": band(sc), "rvx": rvx_parts(E, S_, L)[3]})

# Granularity paradox in the paper's terms: k work units + m crossings x overhead o
dm, ms, mono = O["distributed-monolith"], O["microservices"], O["monolith"]
paradox = {"m_dm": dm["remote_calls_per_checkout"], "m_ms": ms["remote_calls_per_checkout"],
           "o_dm": est["distributed-monolith"]["dmc_ms"] / dm["remote_calls_per_checkout"],
           "o_ms": est["microservices"]["dmc_ms"] / ms["remote_calls_per_checkout"],
           "p50": {a: O[a]["p50_ms"] for a in O}, "p95": {a: O[a]["p95_ms"] for a in O}}

# DMC at scale: W = N x t_total x (1 - E), summed over sync boundaries == N x wasted ms per checkout
N = 10_000_000
dmc = {a: {"per_checkout_ms": est[a]["dmc_ms"], "N": N, "W_hours": N * est[a]["dmc_ms"] / 1000 / 3600}
       for a in est}
cost = {a: {"cpu_ms": O[a]["cpu_ms_per_checkout"], "usd_per_million": usd_per_million(O[a]["cpu_ms_per_checkout"]),
            "usd_10m_month": 10 * usd_per_million(O[a]["cpu_ms_per_checkout"])} for a in O}
for a in O:
    check(a + " usd", cost[a]["usd_per_million"], O[a]["usd_per_million_checkouts"], tol=0.01)

# SCS for the checkout saga: C and R are the same business transaction in both builds, so only I differs
scs = {a: {"i": O[a]["remote_calls_per_checkout"], "I": O[a]["remote_calls_per_checkout"] / (O[a]["remote_calls_per_checkout"] + KAPPA)}
       for a in ("distributed-monolith", "microservices")}

# maintenance: services that had to be rebuilt and redeployed per feature, per build
deploy = []
for c in S["changesets"]:
    deploy.append({"name": c["name"], "modules_redeploy": c["modules"], "files": c["files"]})

out = {"params": {"beta": BETA, "alpha": ALPHA, "epsilon": EPS, "L_cap": L_CAP, "kappa": KAPPA, "usd_vcpu_hour": USD},
       "examples": ex, "estate": est, "whatif": whatif, "paradox": paradox, "dmc": dmc, "cost": cost, "scs": scs,
       "changesets": deploy, "auc": S["auc"], "checks": S["checks"]}
if H:
    out["hop"] = {"estate_dmc": {a: H["outcomes"][a]["dmc_wasted_ms_per_checkout"] for a in ("distributed-monolith", "microservices")},
                  "p95": {a: H["outcomes"][a]["p95_ms"] for a in H["outcomes"]}, "cpu": {a: H["outcomes"][a]["cpu_ms_per_checkout"] for a in H["outcomes"]},
                  "auc": H["auc"]["deployment score"]}
if problems:
    print("MISMATCH with stored values:", *problems, sep="\n  ")
    sys.exit(1)
with open(os.path.join(RES, "worked.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
print("wrote results/worked.json; all worked values match the stored run")
for a in est:
    print(a, {k: v for k, v in est[a].items() if k != "worst"})
