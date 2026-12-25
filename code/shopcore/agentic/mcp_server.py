"""A Model Context Protocol tool server over stdio (JSON-RPC 2.0, one message per line).

Methods: initialize, tools/list, tools/call (MCP), plus two experiment controls:
  fulcrum/begin   {"task": {...}}                     open the task's transaction
  fulcrum/finish  {"declared": {...}, "verify": bool}  compare declared and actual effect, then
                                                        commit or roll back (Verified Agentic Action)
Usage: python agentic/mcp_server.py --surface sprawl --db _work/agentic/shop.db
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surfaces import SURFACES, T, public  # noqa: E402

PROTOCOL = "2025-06-18"


def actual_effect(con, ref):
    if not ref:
        return {"orders": 0}
    orders = con.execute("SELECT id, total_cents, customer_id FROM orders WHERE ref = ?", (ref,)).fetchall()
    pay = con.execute("SELECT COALESCE(SUM(amount_cents), 0), COUNT(*) FROM payments WHERE ref = ?", (ref,)).fetchone()
    res = dict(con.execute("SELECT variant_id, SUM(qty) FROM reservations WHERE ref = ? GROUP BY variant_id", (ref,)).fetchall())
    lines = {}
    for (oid, _, _) in orders:
        for v, q in con.execute("SELECT variant_id, SUM(qty) FROM order_lines WHERE order_id = ? GROUP BY variant_id", (oid,)):
            lines[v] = lines.get(v, 0) + q
    return {"orders": len(orders), "order_total_cents": orders[0][1] if orders else None, "payment_cents": pay[0],
            "payments": pay[1], "reserved": res, "order_lines": lines}


def consistent(eff, cart_lines):
    want = {int(v): int(q) for v, q in cart_lines}

    def norm(d):
        return {int(k): int(v) for k, v in d.items()}
    return (eff["orders"] == 1 and eff["payments"] == 1 and eff["payment_cents"] == eff["order_total_cents"]
            and norm(eff["reserved"]) == want and norm(eff["order_lines"]) == want)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--surface", choices=list(SURFACES), required=True)
    ap.add_argument("--db", required=True)
    a = ap.parse_args()
    names = SURFACES[a.surface]
    con = sqlite3.connect(a.db, isolation_level=None)
    ctx, task = {}, None

    def reply(mid, result=None, error=None):
        msg = {"jsonrpc": "2.0", "id": mid}
        msg.update({"error": error} if error else {"result": result})
        sys.stdout.write(json.dumps(msg) + "\n")
        sys.stdout.flush()

    for line in sys.stdin:
        if not line.strip():
            continue
        req = json.loads(line)
        mid, method, params = req.get("id"), req.get("method"), req.get("params") or {}
        try:
            if method == "initialize":
                reply(mid, {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}},
                            "serverInfo": {"name": f"shopcore-{a.surface}", "version": "1.0"}})
            elif method == "tools/list":
                reply(mid, {"tools": [public(n) for n in names]})
            elif method == "tools/call":
                name = params["name"]
                if name not in names:
                    reply(mid, {"content": [{"type": "text", "text": f"unknown tool {name}"}], "isError": True})
                    continue
                try:
                    out = T[name]["fn"](con, params.get("arguments") or {}, ctx)
                    reply(mid, {"content": [{"type": "text", "text": json.dumps(out)}], "structuredContent": out, "isError": False})
                except Exception as e:  # tool-level error goes back to the model, as MCP specifies
                    reply(mid, {"content": [{"type": "text", "text": f"error: {e}"}], "isError": True})
            elif method == "fulcrum/begin":
                task, ctx = params["task"], {}
                con.execute("BEGIN")
                reply(mid, {"ok": True})
            elif method == "fulcrum/finish":
                eff = actual_effect(con, ctx.get("ref"))
                declared = params.get("declared") or {}
                cart_lines = con.execute("SELECT variant_id, qty FROM cart_lines WHERE cart_id = ?", (task["cart_id"],)).fetchall()
                ok = task["kind"] == "quote" or (consistent(eff, cart_lines)
                                                 and declared.get("total_cents") == eff["order_total_cents"])
                committed = (not params.get("verify")) or ok
                con.execute("COMMIT" if committed and task["kind"] == "checkout" else "ROLLBACK")
                reply(mid, {"effect": eff, "verified": ok, "committed": committed and task["kind"] == "checkout"})
            elif mid is not None:
                reply(mid, error={"code": -32601, "message": f"method not found: {method}"})
        except Exception as e:
            reply(mid, error={"code": -32603, "message": str(e)})


if __name__ == "__main__":
    main()
