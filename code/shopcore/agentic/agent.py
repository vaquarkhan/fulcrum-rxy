"""Agentic experiment: an LLM agent does ShopCore tasks through an MCP tool server, on four tool surfaces.

Each task is a quote ("what does cart N cost?") or a checkout ("check out cart N"). The agent sees only
the tools the surface exposes. Per task the harness records every model turn (input and output tokens
from the model's own usage report, latency), every tool call (name, error or not), the answer, and the
verified effect in the shop. Correct answers come from shopdata.oracle_total, never from the model.

Providers:
  bedrock   Amazon Bedrock Converse API (boto3). Credentials and region come from your AWS CLI profile
            or environment, never from this repository: --profile, --region and --model are required.
  scripted  a deterministic reference policy that walks the right tools. It exists ONLY to self-test this
            harness offline; its results are written with provider "scripted" and are never reported as
            findings.

Usage:
  python agentic/agent.py --provider bedrock --profile <your-profile> --region <your-region> --model <model-id> [--tasks 40]
  python agentic/agent.py --provider scripted --tasks 8          # offline self-test
Results: results/agentic/<provider>-<surface>.jsonl, one line per task.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import re
import sqlite3
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import shopdata  # noqa: E402
from surfaces import SURFACES, T  # noqa: E402

SYSTEM = ("You are a shop operations agent. Use only the tools you are given. Money is in integer cents. "
          "A line costs list price x qty, minus the category promotion percent, minus the customer's loyalty-tier "
          "percent, then plus sales tax on that discounted amount; round each line to the nearest cent and add the lines. "
          "When you are done, reply with one line of JSON and nothing else: "
          '{"total_cents": <int>} for a quote, or {"order_id": <int>, "total_cents": <int>} for a checkout.')
MAX_TURNS = 30


class Mcp:
    """Minimal MCP client over stdio (newline-delimited JSON-RPC 2.0)."""

    def __init__(self, surface, db):
        self.p = subprocess.Popen([sys.executable, os.path.join(HERE, "mcp_server.py"), "--surface", surface, "--db", db],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.n = 0
        self.call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "fulcrum-agent", "version": "1"}})
        self.tools = self.call("tools/list", {})["tools"]

    def call(self, method, params):
        self.n += 1
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}) + "\n")
        self.p.stdin.flush()
        msg = json.loads(self.p.stdout.readline())
        if "error" in msg:
            raise RuntimeError(msg["error"]["message"])
        return msg["result"]

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=10)


def words(s):
    return set(re.findall(r"[a-z]+", s.lower().replace("_", " ")))


def surface_for(task_text, tools, k):
    """Adaptive Tool Surfacing: keep the k tools whose name and description best match the task (BM25-style)."""
    docs = [words(t["name"] + " " + t["description"]) for t in tools]
    n = len(docs)
    q = words(task_text) | {"price", "promotion", "tax", "discount", "tier", "customer", "variant", "cart"}
    scores = []
    for d, t in zip(docs, tools):
        s = sum(math.log(1 + n / (1 + sum(1 for x in docs if w in x))) for w in q if w in d)
        scores.append((s, t["name"]))
    keep = {name for _, name in sorted(scores, reverse=True)[:k]}
    return [t for t in tools if t["name"] in keep]


# ------------------------------------------------------------------ providers
class Bedrock:
    def __init__(self, a):
        import boto3
        from botocore.config import Config
        self.c = boto3.Session(profile_name=a.profile, region_name=a.region).client(
            "bedrock-runtime", config=Config(retries={"max_attempts": 8, "mode": "adaptive"}, read_timeout=120))
        self.model = a.model

    def turn(self, messages, tools):
        cfg = {"tools": [{"toolSpec": {"name": t["name"], "description": t["description"], "inputSchema": {"json": t["inputSchema"]}}}
                         for t in tools]} if tools else None
        kw = {"modelId": self.model, "system": [{"text": SYSTEM}], "messages": messages,
              "inferenceConfig": {"maxTokens": 1024, "temperature": 0}}
        if cfg:
            kw["toolConfig"] = cfg
        t0 = time.perf_counter()
        r = self.c.converse(**kw)
        ms = (time.perf_counter() - t0) * 1000
        u = r["usage"]
        return r["output"]["message"], r["stopReason"], u["inputTokens"], u["outputTokens"], ms


class Scripted:
    """Reference policy for the offline self-test only. Token counts are character estimates."""

    def __init__(self, a):
        self.plan = []

    def turn(self, messages, tools):
        names = {t["name"] for t in tools}
        last = messages[-1]["content"]
        text = json.dumps(messages)
        tin = len(text) // 4 + sum(len(json.dumps(t)) for t in tools) // 4
        results = [c["toolResult"] for c in last if "toolResult" in c]
        if not results:
            task = re.search(r"(quote|check out) cart (\d+)", last[0]["text"])
            self.kind, self.cart = task.group(1), int(task.group(2))
            self.state = {}
            if "checkout_cart" in names and self.kind == "check out":
                return self._call("checkout_cart", {"cart_id": self.cart}), "tool_use", tin, 20, 1.0
            if "quote_cart" in names:
                return self._call("quote_cart", {"cart_id": self.cart}), "tool_use", tin, 20, 1.0
            return self._call("get_cart", {"cart_id": self.cart}), "tool_use", tin, 20, 1.0
        data = json.loads(results[0]["content"][0]["text"])
        if "order_id" in data and "total_cents" in data:
            return self._say({"order_id": data["order_id"], "total_cents": data["total_cents"]}), "end_turn", tin, 20, 1.0
        if "total_cents" in data and self.kind == "quote":
            return self._say({"total_cents": data["total_cents"]}), "end_turn", tin, 20, 1.0
        return self._say({"total_cents": -1}), "end_turn", tin, 20, 1.0   # per-table walk not scripted

    @staticmethod
    def _call(name, args):
        return {"role": "assistant", "content": [{"toolUse": {"toolUseId": "t" + str(random.randrange(10 ** 9)), "name": name, "input": args}}]}

    @staticmethod
    def _say(obj):
        return {"role": "assistant", "content": [{"text": json.dumps(obj)}]}


def schema_tokens(provider, tools):
    """Measure the tokens the tool surface itself occupies: one prompt with the tools minus the same prompt without."""
    probe = [{"role": "user", "content": [{"text": "Reply with OK."}]}]
    if isinstance(provider, Scripted):
        return sum(len(json.dumps(t)) for t in tools) // 4
    with_tools = provider.turn(probe, tools)[2]
    without = provider.turn(probe, [])[2]
    return max(0, with_tools - without)


def run_task(provider, mcp, task, tools, verify):
    mcp.call("fulcrum/begin", {"task": task})
    msgs = [{"role": "user", "content": [{"text": task["text"]}]}]
    turns, calls, answer, t_in, t_out, ms_total = [], [], None, 0, 0, 0.0
    for _ in range(MAX_TURNS):
        msg, stop, ti, to, ms = provider.turn(msgs, tools)
        t_in, t_out, ms_total = t_in + ti, t_out + to, ms_total + ms
        msgs.append(msg)
        uses = [c["toolUse"] for c in msg["content"] if "toolUse" in c]
        turn_calls = []
        if not uses:
            txt = " ".join(c.get("text", "") for c in msg["content"])
            m = re.search(r"\{[^{}]*\}", txt)
            try:
                answer = json.loads(m.group(0)) if m else None
            except ValueError:
                answer = None
            turns.append({"in": ti, "out": to, "ms": ms, "calls": []})
            break
        results = []
        for u in uses:
            r = mcp.call("tools/call", {"name": u["name"], "arguments": u["input"]})
            turn_calls.append({"name": u["name"], "error": r["isError"]})
            results.append({"toolResult": {"toolUseId": u["toolUseId"], "content": [{"text": r["content"][0]["text"]}],
                                           "status": "error" if r["isError"] else "success"}})
        calls += turn_calls
        turns.append({"in": ti, "out": to, "ms": ms, "calls": turn_calls})
        msgs.append({"role": "user", "content": results})
    declared = answer or {}
    fin = mcp.call("fulcrum/finish", {"declared": declared, "verify": verify})
    return {"turns": turns, "calls": calls, "answer": answer, "tokens_in": t_in, "tokens_out": t_out, "latency_ms": ms_total,
            "effect": fin["effect"], "verified": fin["verified"], "committed": fin["committed"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=["bedrock", "scripted"], required=True)
    ap.add_argument("--profile")
    ap.add_argument("--region")
    ap.add_argument("--model")
    ap.add_argument("--tasks", type=int, default=40, help="tasks per surface (half quotes, half checkouts)")
    ap.add_argument("--surfaces", default="bounded,sprawl,noisy,adaptive")
    ap.add_argument("--adaptive-k", type=int, default=12)
    ap.add_argument("--seed", type=int, default=3)
    a = ap.parse_args()
    if a.provider == "bedrock" and not (a.profile and a.region and a.model):
        ap.error("--profile, --region and --model are required for bedrock (nothing is stored in the repo)")
    out_dir = os.path.join(ROOT, "results", "agentic")
    os.makedirs(out_dir, exist_ok=True)
    work = os.path.join(ROOT, "_work", "agentic")
    os.makedirs(work, exist_ok=True)
    provider = Bedrock(a) if a.provider == "bedrock" else Scripted(a)
    rng = random.Random(a.seed)
    carts = rng.sample(range(1, 401), a.tasks)
    for surface in a.surfaces.split(","):
        db = os.path.join(work, f"shop-{a.provider}-{surface}.db")
        shopdata.build(db)
        oracle = sqlite3.connect(db)
        mcp = Mcp(surface, db)
        all_tools = mcp.tools
        schema_all = schema_tokens(provider, all_tools)
        schema_cache = {}
        path = os.path.join(out_dir, f"{a.provider}-{surface}.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            for i, cart in enumerate(carts):
                kind = "quote" if i % 2 == 0 else "checkout"
                text = f"Please quote cart {cart}." if kind == "quote" else f"Please check out cart {cart}."
                tools = surface_for(text, all_tools, a.adaptive_k) if surface == "adaptive" else all_tools
                key = tuple(t["name"] for t in tools)
                if key not in schema_cache:
                    schema_cache[key] = schema_all if surface != "adaptive" else schema_tokens(provider, tools)
                schema = schema_cache[key]
                for verify in ([False, True] if kind == "checkout" else [False]):
                    task = {"kind": kind, "cart_id": cart, "text": text}
                    r = run_task(provider, mcp, task, tools, verify)
                    truth = shopdata.oracle_total(oracle, cart)
                    ans = r["answer"] or {}
                    correct = ans.get("total_cents") == truth and (kind == "quote" or r["verified"])
                    rec = {"provider": a.provider, "model": a.model if a.provider == "bedrock" else "scripted", "surface": surface,
                           "tools_visible": len(tools), "schema_tokens": schema, "kind": kind, "cart_id": cart, "verify": verify,
                           "truth_cents": truth, "correct": correct, **r}
                    f.write(json.dumps(rec) + "\n")
                print(f"[{surface}] task {i + 1}/{len(carts)} {kind} cart {cart}: {'ok' if correct else 'wrong'}", flush=True)
        mcp.close()
        oracle.close()
    print("done")


if __name__ == "__main__":
    main()
