"""Turn raw ShopCore runs into Fulcrum signals, scores, cost and pass/fail checks.

Inputs (all produced by code in this folder; nothing typed by hand):
  results/raw/<build>-run<k>[-hop<us>].json   from harness/run_experiment.py
  changesets/*.patch                           real feature changes, one per feature (source of S)
  the Java sources                             for the static coupling surface (part of L)

Pre-registered definitions (fixed before the measured runs; see README "Pre-registered design"):
  E  cut caller->callee = callee self time for that caller's requests / time the caller was blocked
     on them, capped at 1. An event hand-off (outbox insert) blocks only for the insert.
  S  callee module      = 1 - (feature change sets that touched the callee AND another module of the
     same build) / (change sets that touched the callee). Untouched modules: S = 1 (no evidence of co-change).
  L  callee module      = min(1, coupling surface / 20), surface = shared DOMAIN types imported from a
     shared library + distinct synchronous dependencies (out) + distinct synchronous callers (in)
     + 0.5 x distinct event links (in or out). Team capacity held constant (structural L).
  DMC wasted wait       = per checkout, sum over synchronous cuts of calls x (caller blocked - callee handling time);
                        a callee's own downstream waits are counted once, at that downstream link.
  Cost                  = CPU-seconds per checkout x price per vCPU-second (default: c6i on-demand,
     an illustrative on-demand compute price, USD 0.085 per hour for 2 vCPU; pass --vcpu-hour-usd to use yours).

Usage: python harness/analyze.py [--run 1] [--hop 0] [--vcpu-hour-usd 0.0425]
       writes results/summary.json and results/RESULTS.md
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from fulcrum_score import band, clamp, deployment_score, rank_auc, rvx_multiplicative, weakest  # noqa: E402

ARCHS = ["monolith", "distributed-monolith", "microservices"]
LABEL = {"distributed-monolith": 0, "microservices": 1}
L_CAP = 20.0
SHARED_DOMAIN = re.compile(r"^import\s+dev\.shopcore\.platform\.(?!shared\.(?:Remote|PlatformConfig|Topology)\b)([\w.]+);", re.M)


def module_of(jar_or_path: str) -> str:
    parts = jar_or_path.replace("\\", "/").split("/")
    return "/".join(parts[:2])


RAW_DIR = os.path.join(ROOT, "results", "raw")


def load_runs(run: int, hop: int) -> dict:
    out = {}
    suffix = f"-hop{hop}" if hop else ""
    for a in ARCHS:
        p = os.path.join(RAW_DIR, f"{a}-run{run}{suffix}.json")
        if not os.path.exists(p):
            raise SystemExit(f"missing {p}; run harness/run_experiment.py first")
        with open(p, encoding="utf-8") as f:
            out[a] = json.load(f)
    return out


# Shared libraries are not deployed on their own: a change to one is a change to every service that
# depends on it (they must be rebuilt and released together). Pre-registered before any feature run.
LIBRARIES = {"02-distributed-monolith/platform-common": "02-distributed-monolith",
             "03-microservices/messaging": "03-microservices"}


def services_of(build: str) -> list[str]:
    folder = os.path.join(ROOT, build)
    return sorted(f"{build}/{d}" for d in os.listdir(folder)
                  if os.path.isdir(os.path.join(folder, d, "src")) and f"{build}/{d}" not in LIBRARIES)


def changesets() -> list[dict]:
    sets = []
    for path in sorted(glob.glob(os.path.join(ROOT, "changesets", "*.patch"))):
        with open(path, encoding="utf-8") as f:
            files = sorted({ln.split(" b/", 1)[1].strip() for ln in f if ln.startswith("diff --git ")})
        direct = sorted({module_of(x) for x in files})
        deployed = set(m for m in direct if m not in LIBRARIES)
        for lib, build in LIBRARIES.items():
            if lib in direct:
                deployed |= set(services_of(build))
        sets.append({"name": os.path.basename(path)[:-6], "files": files, "modules_changed": direct,
                     "modules": sorted(deployed)})
    return sets


def semantic_distinctness(module: str, sets: list[dict]):
    build = module.split("/")[0]
    touched = co = 0
    for cs in sets:
        mods = [m for m in cs["modules"] if m.startswith(build + "/")]
        if module in mods:
            touched += 1
            co += len(mods) > 1
    return (None if touched == 0 else 1.0 - co / touched), touched, co


def shared_domain_types(module: str) -> list[str]:
    found = set()
    for dp, _, files in os.walk(os.path.join(ROOT, module, "src", "main", "java")):
        for fn in files:
            if fn.endswith(".java"):
                with open(os.path.join(dp, fn), encoding="utf-8") as f:
                    found |= set(SHARED_DOMAIN.findall(f.read()))
    return sorted(found)


def code_lines(module: str) -> int:
    n = 0
    for dp, _, files in os.walk(os.path.join(ROOT, module, "src", "main", "java")):
        for fn in files:
            if fn.endswith(".java"):
                with open(os.path.join(dp, fn), encoding="utf-8") as f:
                    n += sum(1 for ln in f if ln.strip() and not ln.strip().startswith(("//", "*", "/*", "import ", "package ")))
    return n


def links(metrics: dict):
    """Sync and event edges between services, from the callers' outbound counters.
    Event hand-offs are recorded as "<target>~event" (and arrive at the target as "<caller>~event");
    "<target>#delivery" is background delivery time and is not a request-path cost."""
    sync, asyn = set(), set()
    for caller, m in metrics.items():
        for key, c in m["outbound"].items():
            if "#" in key or c["count"] == 0:
                continue
            target = key.split("~")[0]
            if target not in metrics:
                continue
            (asyn if key.endswith("~event") or c.get("async") else sync).add((caller, target))
    return sync, asyn


def out_key(caller: str, target: str, is_event: bool) -> tuple[str, str]:
    """(outbound key at the caller, inbound key at the callee) for one cut."""
    return (f"{target}~event", f"{caller}~event") if is_event else (target, caller)


def analyze(run: int, hop: int, vcpu_hour_usd: float) -> dict:
    raw = load_runs(run, hop)
    sets = changesets()
    usd_per_cpu_ms = vcpu_hour_usd / 3600.0 / 1000.0
    s = {"run": run, "hop_delay_micros": hop, "vcpu_hour_usd": vcpu_hour_usd, "outcomes": {}, "cuts": [],
         "changesets": sets, "s_available": bool(sets)}

    for a in ARCHS:
        r = raw[a]
        m = r["metrics"]
        ok = max(1, r["load"]["ok"])
        cpu_ms = sum(v["cpuNanos"] for v in m.values()) / 1e6
        sync, asyn = links(m)
        wasted_ns = 0
        for caller, target in sync:
            out = m[caller]["outbound"][target]
            handled_ns = m[target]["inbound"].get(caller, {}).get("nanos", 0)
            wasted_ns += max(0, out["nanos"] - handled_ns)   # nested downstream waits counted at their own link
        sync_calls = sum(m[c]["outbound"][t]["count"] for c, t in sync)
        async_msgs = sum(m[c]["outbound"][f"{t}~event"]["count"] for c, t in asyn if f"{t}~event" in m[c]["outbound"])
        drills = r.get("drills", {})
        s["outcomes"][a] = {
            "label": {"monolith": "Monolith", "distributed-monolith": "Distributed monolith", "microservices": "Microservices"}[a],
            "processes": len(r["services"]),
            "p50_ms": r["load"]["checkout_p50_ms"], "p95_ms": r["load"]["checkout_p95_ms"], "p99_ms": r["load"]["checkout_p99_ms"],
            "journey_p95_ms": r["load"]["journey_p95_ms"], "throughput_rps": r["load"]["checkouts_per_s"],
            "failed": r["load"]["failed"], "journeys": r["load"]["journeys"],
            "cpu_ms_per_checkout": round(cpu_ms / ok, 3),
            "usd_per_million_checkouts": round(cpu_ms / ok * usd_per_cpu_ms * 1e6, 2),
            "heap_mb": round(sum(v.get("heapUsedBytes", 0) for v in m.values()) / 2**20, 1),
            "remote_calls_per_checkout": round(sync_calls / ok, 2),
            "events_per_checkout": round(async_msgs / ok, 2),
            "sync_links": len(sync), "event_links": len(asyn),
            "dmc_wasted_ms_per_checkout": round(wasted_ns / 1e6 / ok, 3),
            "blast_radius": round(sum(d["failed_share"] for d in drills.values()) / len(drills), 3) if drills else 0.0,
            "drills": drills,
        }
        if a not in LABEL:
            continue
        module = {x["name"]: module_of(x["jar"]) for x in r["services"]}
        cuts = [(c, t, False) for c, t in sync] + [(c, t, True) for c, t in asyn]
        for caller, target, is_event in sorted(cuts):
            okey, ikey = out_key(caller, target, is_event)
            out = m[caller]["outbound"][okey]
            inbound = m[target]["inbound"].get(ikey, {})
            self_ns = inbound.get("selfNanos", 0)
            E = clamp(self_ns / out["nanos"]) if out["nanos"] > 0 else 1.0
            mod = module[target]
            S, touched, co = semantic_distinctness(mod, sets)
            types = shared_domain_types(mod)
            s_out = sorted({t for (c, t) in sync if c == target})
            s_in = sorted({c for (c, t) in sync if t == target})
            ev = sorted({x for (c, t) in asyn for x in ((t,) if c == target else (c,) if t == target else ())})
            surface = len(types) + len(s_out) + len(s_in) + 0.5 * len(ev)
            L = clamp(surface / L_CAP)
            s_val = 1.0 if S is None else S
            score = deployment_score(E, s_val, L)
            s["cuts"].append({
                "arch": a, "label": LABEL[a], "cut": f"{caller} -> {target}" + (" (event)" if is_event else ""),
                "callee_module": mod, "async": is_event, "calls_per_checkout": round(out["count"] / ok, 2),
                "caller_blocked_ms_per_call": round(out["nanos"] / max(1, out["count"]) / 1e6, 4),
                "callee_self_ms_per_call": round(self_ns / max(1, inbound.get("count", 1)) / 1e6, 4),
                "callee_handling_ms_per_call": round(inbound.get("nanos", 0) / max(1, inbound.get("count", 1)) / 1e6, 4),
                "E": round(E, 4), "S": None if S is None else round(S, 4), "S_touched": touched, "S_co": co,
                "L": round(L, 4), "surface": {"shared_domain_types": types, "sync_out": s_out, "sync_in": s_in, "event_links": ev},
                "loc": code_lines(mod), "score": round(score, 4), "band": band(score),
                "rvx": round(rvx_multiplicative(E, s_val, L), 4), "weakest": weakest(E, s_val, L)})

    cuts = s["cuts"]

    def auc(key, sign=1.0):
        return rank_auc([(sign * (c[key] if c[key] is not None else 1.0), c["label"]) for c in cuts])

    s["auc"] = {"deployment score": auc("score"), "RVx (diagnostic)": auc("rvx"), "E only": auc("E"),
                "S only": auc("S"), "1-L only": auc("L", -1.0),
                "baseline: -calls per checkout": auc("calls_per_checkout", -1.0)}
    o = s["outcomes"]
    dm = [c for c in cuts if c["label"] == 0]
    ms = [c for c in cuts if c["label"] == 1]
    worse = ("p95_ms", "cpu_ms_per_checkout", "blast_radius", "dmc_wasted_ms_per_checkout")
    s["checks"] = [
        {"id": "H1", "claim": "deployment score ranks every microservices boundary above every distributed-monolith boundary (AUC = 1.0)",
         "value": s["auc"]["deployment score"], "pass": s["auc"]["deployment score"] == 1.0},
        {"id": "H2", "claim": "diagnostic RVx does the same (AUC = 1.0)",
         "value": s["auc"]["RVx (diagnostic)"], "pass": s["auc"]["RVx (diagnostic)"] == 1.0},
        {"id": "H3", "claim": "no distributed-monolith boundary is banded optimal; no microservices boundary is banded distributed-monolith",
         "value": {"dm_bands": sorted({c["band"] for c in dm}), "ms_bands": sorted({c["band"] for c in ms})},
         "pass": all(c["band"] != "optimal" for c in dm) and all(c["band"] != "distributed-monolith" for c in ms)},
        {"id": "H4", "claim": "the distributed monolith is worse than the microservices on p95, CPU per checkout, blast radius and wasted wait",
         "value": {k: [o["distributed-monolith"][k], o["microservices"][k]] for k in worse},
         "pass": all(o["distributed-monolith"][k] > o["microservices"][k] for k in worse)},
        {"id": "H5", "claim": "the deployment score separates the groups at least as well as counting calls per checkout",
         "value": [s["auc"]["deployment score"], s["auc"]["baseline: -calls per checkout"]],
         "pass": s["auc"]["deployment score"] >= s["auc"]["baseline: -calls per checkout"]},
    ]

    def ratio(a, b, k):
        return round(o[a][k] / o[b][k], 2) if o[b][k] else None

    s["derived"] = {
        "p95_dm_over_ms": ratio("distributed-monolith", "microservices", "p95_ms"),
        "p95_dm_over_mono": ratio("distributed-monolith", "monolith", "p95_ms"),
        "p95_ms_over_mono": ratio("microservices", "monolith", "p95_ms"),
        "cpu_dm_over_ms": ratio("distributed-monolith", "microservices", "cpu_ms_per_checkout"),
        "cpu_dm_over_mono": ratio("distributed-monolith", "monolith", "cpu_ms_per_checkout"),
        "tput_ms_over_dm": ratio("microservices", "distributed-monolith", "throughput_rps"),
        "tput_mono_over_dm": ratio("monolith", "distributed-monolith", "throughput_rps"),
        "cost_saving_ms_vs_dm_pct": round(100 * (1 - o["microservices"]["cpu_ms_per_checkout"]
                                                 / o["distributed-monolith"]["cpu_ms_per_checkout"]), 1)
        if o["distributed-monolith"]["usd_per_million_checkouts"] else None,
        "dm_cuts": len(dm), "ms_cuts": len(ms),
        "dm_score_max": max((c["score"] for c in dm), default=None),
        "ms_score_min": min((c["score"] for c in ms), default=None),
    }
    return s


def fmt(x):
    return "n/a" if x is None else (f"{x:.3f}" if isinstance(x, float) else str(x))


def write_md(s: dict) -> str:
    hop = s["hop_delay_micros"]
    L = [f"# ShopCore results: run {s['run']}" + (f", {hop} us modelled network hop" if hop else ", loopback (no added hop delay)") + "\n",
         "Generated by `python harness/analyze.py` from `results/raw/*.json` and `changesets/*.patch`. Do not edit by hand.\n"]
    if not s["s_available"]:
        L.append("> S is not available yet (no feature change sets recorded), so S = 1 for every boundary in this file.\n")
    L += ["## 1. Pre-registered checks\n", "| ID | Claim | Value | Result |", "|---|---|---|---|"]
    for c in s["checks"]:
        L.append(f"| {c['id']} | {c['claim']} | `{json.dumps(c['value'])}` | **{'PASS' if c['pass'] else 'FAIL'}** |")
    L += ["\n## 2. Outcomes on the running systems\n",
          "| Build | Processes | Checkout p50 ms | p95 ms | p99 ms | Checkouts/s | CPU ms/checkout | USD per 1M checkouts | Heap MB | Sync calls/checkout | Events/checkout | Wasted wait ms/checkout | Blast radius |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for o in s["outcomes"].values():
        L.append(f"| {o['label']} | {o['processes']} | {o['p50_ms']} | {o['p95_ms']} | {o['p99_ms']} | {o['throughput_rps']} | "
                 f"{o['cpu_ms_per_checkout']} | {o['usd_per_million_checkouts']} | {o['heap_mb']} | {o['remote_calls_per_checkout']} | "
                 f"{o['events_per_checkout']} | {o['dmc_wasted_ms_per_checkout']} | {o['blast_radius']} |")
    L += [f"\nCost uses USD {s['vcpu_hour_usd']} per vCPU-hour (illustrative on-demand price; set --vcpu-hour-usd). Blast radius = average share of "
          "journeys that fail while one non-entry process is stopped.\n", "### Failure drills\n",
          "| Build | Stopped | Failed journeys |", "|---|---|---|"]
    for o in s["outcomes"].values():
        for svc, d in o["drills"].items():
            L.append(f"| {o['label']} | {svc} | {d['failed']}/{d['journeys']} ({d['failed_share']:.0%}) |")
    L += ["\n## 3. Fulcrum signals per boundary\n",
          "| Build | Boundary | Kind | Calls/checkout | Caller blocked ms/call | Callee self ms/call | E | S (co/touched) | L | Score | Band | RVx | Weakest |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in s["cuts"]:
        L.append(f"| {c['arch']} | {c['cut']} | {'event' if c['async'] else 'sync'} | {c['calls_per_checkout']} | "
                 f"{c['caller_blocked_ms_per_call']} | {c['callee_self_ms_per_call']} | {fmt(c['E'])} | {fmt(c['S'])} "
                 f"({c['S_co']}/{c['S_touched']}) | {fmt(c['L'])} | **{fmt(c['score'])}** | {c['band']} | {fmt(c['rvx'])} | {c['weakest']} |")
    L += ["\n### L detail\n", "| Build | Callee | Shared domain types | Sync out | Sync in | Event links | Code lines |", "|---|---|---|---|---|---|---|"]
    seen = set()
    for c in s["cuts"]:
        if (c["arch"], c["callee_module"]) in seen:
            continue
        seen.add((c["arch"], c["callee_module"]))
        sf = c["surface"]
        L.append(f"| {c['arch']} | {c['callee_module']} | {len(sf['shared_domain_types'])} | {', '.join(sf['sync_out']) or '-'} | "
                 f"{', '.join(sf['sync_in']) or '-'} | {', '.join(sf['event_links']) or '-'} | {c['loc']} |")
    L += ["\n## 4. Separation of the two groups (rank AUC, 1.0 = perfect)\n", "| Scorer | AUC |", "|---|---|"]
    for k, v in s["auc"].items():
        L.append(f"| {k} | {fmt(v)} |")
    if s["changesets"]:
        L += ["\n## 5. Feature change sets used for S\n",
              "A change to a shared library counts against every service that depends on it, because they must be rebuilt "
              "and released together.\n",
              "| Change set | Modules edited | Services that must redeploy |", "|---|---|---|"]
        for cs in s["changesets"]:
            L.append(f"| {cs['name']} | {', '.join(cs['modules_changed'])} | {len(cs['modules'])}: {', '.join(m.split('/')[1] for m in cs['modules'])} |")
    return "\n".join(L) + "\n"


def main() -> int:
    global RAW_DIR
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=int, default=1)
    ap.add_argument("--hop", type=int, default=0)
    ap.add_argument("--vcpu-hour-usd", type=float, default=0.0425)
    ap.add_argument("--out", default=os.path.join(ROOT, "results"))
    ap.add_argument("--raw", default=RAW_DIR, help="folder holding the raw run files")
    args = ap.parse_args()
    RAW_DIR = args.raw
    s = analyze(args.run, args.hop, args.vcpu_hour_usd)
    tag = "" if not args.hop else f"-hop{args.hop}"
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, f"summary{tag}.json"), "w", encoding="utf-8") as f:
        json.dump(s, f, indent=2)
    with open(os.path.join(args.out, f"RESULTS{tag}.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(write_md(s))
    for c in s["checks"]:
        print(f"{c['id']} {'PASS' if c['pass'] else 'FAIL'}  {c['claim']}  value={json.dumps(c['value'])}")
    print(f"wrote {os.path.join(args.out, 'summary' + tag + '.json')} and RESULTS{tag}.md")
    return 0 if all(c["pass"] for c in s["checks"]) else 1


if __name__ == "__main__":
    sys.exit(main())
