"""Score each MCP tool surface with RVx-A -> results/agentic/summary.json.

Structural part (no model needed, measured from the surfaces themselves):
  tools           number of tools the agent sees
  schema_tokens   tokens the tool definitions occupy in the prompt (from the run file; estimated as
                  characters / 4 when no model run exists)
  S_a             tool distinctness = 1 - share of visible tools that have a functional duplicate on the
                  same surface (two tools that answer the same question)
  L_a             agent context load = clamp(schema_tokens / attention budget), budget a profile parameter
Run part (only from a real model run, provider "bedrock"):
  E_a             token-and-latency efficiency = (useful tool-result tokens + answer tokens) / total tokens,
                  approximated here as minimal round-trips / actual round-trips x (1 - schema share of input)
  accuracy, tokens and latency per task, wrong-commit rate with and without verification (D12)
RVx-A = r / (1 + r), r = E_a^1.2 x S_a / (L_a^0.8 + 0.1), the paper's form (Sec 11.5).
Usage: python agentic/analyze_agentic.py [--budget 4000]
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from surfaces import SURFACES, T, public  # noqa: E402

MIN_TRIPS = {"quote": 2, "checkout": 2}   # one tool call plus the answer turn, on the bounded surface


def rvx(E, S, L):
    r = E ** 1.2 * S / (L ** 0.8 + 0.1)
    return r / (1 + r)


def structural(name, budget):
    tools = SURFACES[name] if name != "adaptive" else None
    return tools


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=float, default=4000, help="attention budget in tokens for L_a")
    ap.add_argument("--adaptive-k", type=int, default=12)
    a = ap.parse_args()
    out = {"budget_tokens": a.budget, "surfaces": {}, "run": None}
    rd = os.path.join(ROOT, "results", "agentic")
    for s in ("bounded", "sprawl", "noisy", "adaptive"):
        names = SURFACES[s]
        groups = [T[n]["group"] for n in names if T[n]["group"]]
        dup = sum(1 for n in names if T[n]["group"] and groups.count(T[n]["group"]) > 1)
        est_tokens = sum(len(json.dumps(public(n))) for n in names) // 4
        visible = len(names)
        rec_sa = None
        if s == "adaptive":
            from agent import surface_for
            pool = [public(n) for n in names]
            picks = [surface_for(t, pool, a.adaptive_k) for t in ("Please quote cart 7.", "Please check out cart 7.")]
            sa, tok = [], []
            for pick in picks:
                pn = [t["name"] for t in pick]
                g = [T[n]["group"] for n in pn if T[n]["group"]]
                d = sum(1 for n in pn if T[n]["group"] and g.count(T[n]["group"]) > 1)
                sa.append(1 - d / len(pn))
                tok.append(sum(len(json.dumps(t)) for t in pick) // 4)
            visible, est_tokens, dup = a.adaptive_k, sum(tok) // len(tok), None
            rec_sa = sum(sa) / len(sa)
        rec = {"tools": visible, "schema_tokens_est": est_tokens, "duplicates": dup,
               "S_a": rec_sa if s == "adaptive" else 1 - dup / len(names)}
        rec["L_a_est"] = min(1.0, est_tokens / a.budget)
        out["surfaces"][s] = rec
    path = lambda p, s: os.path.join(rd, f"{p}-{s}.jsonl")
    if all(os.path.exists(path("bedrock", s)) for s in SURFACES):
        run = {}
        for s in SURFACES:
            rows = [json.loads(l) for l in open(path("bedrock", s), encoding="utf-8")]
            first = [r for r in rows if not r["verify"]]
            trips = [len(r["turns"]) for r in first]
            schema = statistics.mean(r["schema_tokens"] for r in first)
            tin = statistics.mean(r["tokens_in"] for r in first)
            E_a = statistics.mean(min(1.0, MIN_TRIPS[r["kind"]] / max(1, len(r["turns"]))) for r in first) * max(0.0, 1 - schema * statistics.mean(trips) / max(1, tin))
            S_a = out["surfaces"][s]["S_a"]
            L_a = min(1.0, schema / a.budget)
            co = [r for r in rows if r["kind"] == "checkout"]
            run[s] = {"model": rows[0]["model"], "tasks": len(first), "accuracy": statistics.mean(1.0 if r["correct"] else 0.0 for r in first),
                      "tokens_per_task": statistics.mean(r["tokens_in"] + r["tokens_out"] for r in first),
                      "latency_ms_per_task": statistics.mean(r["latency_ms"] for r in first), "round_trips": statistics.mean(trips),
                      "tool_errors": statistics.mean(sum(c["error"] for c in r["calls"]) for r in first),
                      "schema_tokens": schema, "E_a": E_a, "S_a": S_a, "L_a": L_a, "rvx_a": rvx(E_a, S_a, L_a),
                      "wrong_commits_unverified": sum(1 for r in co if not r["verify"] and r["committed"] and not r["verified"]),
                      "wrong_commits_verified": sum(1 for r in co if r["verify"] and r["committed"] and not r["verified"]),
                      "checkouts": sum(1 for r in co if not r["verify"])}
        out["run"] = run
    with open(os.path.join(rd, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for s, r in out["surfaces"].items():
        print(f"{s:9s} tools {r['tools']:3d}  schema ~{r['schema_tokens_est']:5d} tokens  S_a {r['S_a']:.2f}  L_a {r['L_a_est']:.2f}")
    print("model run:", "found" if out["run"] else "not yet (run agentic/agent.py --provider bedrock ...)")


if __name__ == "__main__":
    main()
