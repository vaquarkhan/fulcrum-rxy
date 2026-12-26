"""Summarize repeated latency runs -> results/repeats/summary.json: mean and 95% t-interval per build and
for the distributed-monolith / microservices ratios, so a single run is no longer the only evidence.

Inputs: results/repeats/<build>-run<n>.json (python harness/run_experiment.py --repeats N --drill 0 --out results/repeats)
Usage: python harness/repeats_summary.py [folder under results, default repeats]
"""
from __future__ import annotations

import glob
import json
import math
import os
import statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys
DIR = os.path.join(ROOT, "results", sys.argv[1] if len(sys.argv) > 1 else "repeats")
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262}


def ci(xs):
    m = statistics.mean(xs)
    if len(xs) < 2:
        return {"mean": m, "lo": None, "hi": None, "n": len(xs)}
    h = T95.get(len(xs) - 1, 1.96) * statistics.stdev(xs) / math.sqrt(len(xs))
    # every summarized quantity is non-negative, so the interval is clamped at 0
    return {"mean": m, "lo": max(0.0, m - h), "hi": m + h, "n": len(xs), "values": xs, "min": min(xs), "max": max(xs)}


runs = {}
for f in sorted(glob.glob(os.path.join(DIR, "*-run*.json"))):
    name = os.path.basename(f)
    if "hop" in name:
        continue
    r = json.load(open(f, encoding="utf-8"))
    ok = max(1, r["load"]["ok"])
    cpu = sum(v["cpuNanos"] for v in r["metrics"].values()) / 1e6 / ok
    rate = r["load"].get("rate_per_s")
    runs.setdefault(r["arch"], []).append({"run": r["run"], "p50": r["load"]["checkout_p50_ms"], "p95": r["load"]["checkout_p95_ms"],
                                           "tput": r["load"]["checkouts_per_s"], "cpu": cpu, "failed": r["load"]["failed"],
                                           "journeys": r["load"]["journeys"]})
out = {"builds": {}, "ratios": {}, "rate": rate, "mode": "open" if rate else "closed"}
for a, rs in runs.items():
    out["builds"][a] = {k: ci([x[k] for x in rs]) for k in ("p50", "p95", "tput", "cpu")}
    out["builds"][a]["failed"] = sum(x["failed"] for x in rs)
    out["builds"][a]["journeys"] = sum(x["journeys"] for x in rs)
if "distributed-monolith" in runs and "microservices" in runs:
    d = {x["run"]: x for x in runs["distributed-monolith"]}
    m = {x["run"]: x for x in runs["microservices"]}
    common = sorted(set(d) & set(m))
    out["ratios"] = {"p95_dm_over_ms": ci([d[i]["p95"] / m[i]["p95"] for i in common]),
                     "cpu_dm_over_ms": ci([d[i]["cpu"] / m[i]["cpu"] for i in common]),
                     "tput_ms_over_dm": ci([m[i]["tput"] / d[i]["tput"] for i in common])}
json.dump(out, open(os.path.join(DIR, "summary.json"), "w", encoding="utf-8"), indent=1)
for name, blk in out["builds"].items():
    parts = [f"{k} {blk[k]['mean']:.1f}" for k in ("p95", "cpu", "tput")]
    print(name, ", ".join(parts), f"failed {blk['failed']} of {blk['journeys']}")
for k, v in out["ratios"].items():
    print(k, f"{v['mean']:.2f}", "" if v["lo"] is None else f"({v['lo']:.2f} to {v['hi']:.2f})")
