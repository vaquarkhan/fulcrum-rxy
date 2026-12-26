"""Price each build on three deployment models from its MEASURED per-service profile -> results/deploy_cost.json.

What is measured (results/raw/<build>-run1.json, per process): CPU nanoseconds, heap in use, number of
requests received, total handling time per request (including time blocked on its own synchronous
downstream calls), and own work (handling time minus that blocked time). Everything is divided by
successful checkout journeys (open cart, add 3 items, check out).

What is modelled (assumptions are arguments, defaults below; prices come from harness/pricing.json):
  single server  every process of the build on one VM (the measured layout). vCPUs = peak journeys/s x CPU
                 per journey / target utilization, at least 2; x2 VMs for availability.
  containers     one container task per process, at the next valid task size above its own CPU share at
                 peak, with memory for the JVM heap limit (-Xmx384m) plus overhead; N tasks per process.
  serverless     one function per process. Every received request is an invocation, billed for its whole
                 handling time, so a synchronous caller is billed while it waits for the callee.
                 Function memory is a parameter; CPU scaling with memory and cold starts are NOT modelled.
Servers and tasks are provisioned for the peak around the clock; functions are billed per use at the
monthly volume. That difference, not only the architecture, is why serverless is the cheapest column.
The serverless column prices no database: the distributed monolith's shared database process has no
inbound HTTP calls and would need its own managed database on top.
This is a model priced from a measured local profile, not a measurement on those platforms.
Usage: python harness/deploy_cost.py [--checkouts-per-month 10000000] [--peak-per-s 50] [--fn-memory-mb 1024]
"""
from __future__ import annotations

import argparse
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHS = ["monolith", "distributed-monolith", "microservices"]
HOURS = 730.0


def profile(arch, hop=0):
    suffix = f"-hop{hop}" if hop else ""
    r = json.load(open(os.path.join(ROOT, "results", "raw", f"{arch}-run1{suffix}.json"), encoding="utf-8"))
    ok = r["load"]["ok"]
    procs = []
    for name, m in r["metrics"].items():
        inv = sum(v["count"] for v in m["inbound"].values())
        total = sum(v["nanos"] for v in m["inbound"].values())
        own = sum(v.get("selfNanos", 0) for v in m["inbound"].values())
        procs.append({"name": name, "cpu_ms": m["cpuNanos"] / 1e6 / ok, "heap_mb": m["heapUsedBytes"] / 2 ** 20,
                      "invocations": inv / ok, "handler_ms": total / 1e6 / ok, "own_ms": own / 1e6 / ok})
    return {"ok": ok, "procs": sorted(procs, key=lambda p: -p["cpu_ms"])}


def single_server(pf, P, a):
    cpu = sum(p["cpu_ms"] for p in pf["procs"])
    vcpu = max(2, math.ceil(a.peak_per_s * cpu / 1000 / a.target_util))
    vms = a.replicas
    return {"vcpu_per_vm": vcpu, "vms": vms, "usd_month": vms * vcpu * P["vm_usd_per_vcpu_hour"]["value"] * HOURS,
            "cpu_ms_per_journey": cpu}


# Valid serverless-container task sizes: vCPU -> minimum memory in GB (Fargate-style; confirm on the pricing page).
TASK_SIZES = [(0.25, 0.5), (0.5, 1.0), (1.0, 2.0), (2.0, 4.0), (4.0, 8.0), (8.0, 16.0), (16.0, 32.0)]


def containers(pf, P, a):
    tasks, usd = [], 0.0
    for p in pf["procs"]:
        need = a.peak_per_s * p["cpu_ms"] / 1000 / a.target_util
        v, min_gb = next((c, m) for c, m in TASK_SIZES if c >= need) if need <= 16 else (16.0, 32.0)
        heap_gb = max(p["heap_mb"], a.jvm_heap_limit_mb) / 1024
        gb = max(min_gb, math.ceil((heap_gb + a.jvm_overhead_mb / 1024) * 2) / 2)
        c = a.replicas * (v * P["container_usd_per_vcpu_hour"]["value"] + gb * P["container_usd_per_gb_hour"]["value"]) * HOURS
        tasks.append({"name": p["name"], "vcpu": v, "gb": gb, "usd_month": c})
        usd += c
    return {"tasks": tasks, "task_count": a.replicas * len(tasks), "usd_month": usd,
            "vcpu_total": a.replicas * sum(t["vcpu"] for t in tasks), "gb_total": a.replicas * sum(t["gb"] for t in tasks)}


def serverless(pf, P, a):
    inv = sum(p["invocations"] for p in pf["procs"])
    billed_ms = sum(p["handler_ms"] for p in pf["procs"])
    own_ms = sum(p["own_ms"] for p in pf["procs"])
    gb = a.fn_memory_mb / 1024
    per_journey = inv / 1e6 * P["function_usd_per_million_requests"]["value"] + billed_ms / 1000 * gb * P["function_usd_per_gb_second"]["value"]
    return {"invocations_per_journey": inv, "billed_ms_per_journey": billed_ms, "own_ms_per_journey": own_ms,
            "billed_waiting_share": 1 - own_ms / billed_ms if billed_ms else 0.0, "functions": len(pf["procs"]),
            "billed_waiting_ms_per_journey": billed_ms - own_ms,
            "usd_per_million_journeys": per_journey * 1e6, "usd_month": per_journey * a.checkouts_per_month}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkouts-per-month", type=float, default=10_000_000)
    ap.add_argument("--peak-per-s", type=float, default=50.0, help="peak checkout journeys per second to size for")
    ap.add_argument("--target-util", type=float, default=0.6, help="CPU utilization to size servers and tasks for")
    ap.add_argument("--replicas", type=int, default=2, help="VMs or tasks per process, for availability")
    ap.add_argument("--jvm-overhead-mb", type=float, default=256)
    ap.add_argument("--jvm-heap-limit-mb", type=float, default=384, help="the -Xmx every JVM ran with")
    ap.add_argument("--fn-memory-mb", type=float, default=1024)
    ap.add_argument("--hop", type=int, default=0)
    a = ap.parse_args()
    P = json.load(open(os.path.join(ROOT, "harness", "pricing.json"), encoding="utf-8"))
    out = {"assumptions": {k: v for k, v in vars(a).items()}, "prices": {k: v for k, v in P.items() if not k.startswith("_")},
           "builds": {}}
    for arch in ARCHS:
        pf = profile(arch, a.hop)
        out["builds"][arch] = {"processes": len(pf["procs"]), "profile": pf["procs"],
                               "single_server": single_server(pf, P, a), "containers": containers(pf, P, a),
                               "serverless": serverless(pf, P, a)}
    b = out["builds"]
    out["summary"] = {arch: {m: b[arch][m]["usd_month"] for m in ("single_server", "containers", "serverless")} for arch in ARCHS}
    out["ratios"] = {m: {"dm_over_ms": b["distributed-monolith"][m]["usd_month"] / b["microservices"][m]["usd_month"],
                         "dm_over_mono": b["distributed-monolith"][m]["usd_month"] / b["monolith"][m]["usd_month"],
                         "ms_over_mono": b["microservices"][m]["usd_month"] / b["monolith"][m]["usd_month"]}
                     for m in ("single_server", "containers", "serverless")}
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results", "deploy_cost.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print("USD per month at", f"{a.checkouts_per_month:,.0f}", "journeys, peak", a.peak_per_s, "/s")
    for arch in ARCHS:
        s = out["summary"][arch]
        sv = b[arch]["serverless"]
        print(f"  {arch:22s} single server {s['single_server']:9.2f}   containers {s['containers']:9.2f} "
              f"({b[arch]['containers']['task_count']} tasks)   serverless {s['serverless']:9.2f} "
              f"({sv['invocations_per_journey']:.1f} invocations, {sv['billed_ms_per_journey']:.0f} ms billed, "
              f"{sv['billed_waiting_share']:.0%} waiting)")
    for m, r in out["ratios"].items():
        print(f"  {m:14s} DM/MS {r['dm_over_ms']:.1f}x   DM/mono {r['dm_over_mono']:.1f}x   MS/mono {r['ms_over_mono']:.1f}x")


if __name__ == "__main__":
    main()
