"""The ShopCore tools an agent can use, and the four tool surfaces the experiment compares.

bounded   4 tools, one per bounded context, batched (the agentic analogue of build 03)
sprawl    24 per-table tools with overlapping duplicates, one of them a trap (the analogue of build 02)
noisy     the sprawl surface plus 24 more look-alike and unrelated tools (48 in total)
adaptive  the noisy surface, but the client surfaces only the k tools most relevant to each task
          (Adaptive Tool Surfacing, paper Sec 11.7); retrieval happens in agentic/agent.py

Every tool reads or writes the SQLite shop in agentic/shopdata.py. Mutating tools run inside the
task's transaction, which the MCP server commits or rolls back at the end of the task.
"""
from __future__ import annotations

import ast
import operator
import random
import uuid

from shopdata import TAX_BP, TIER_PCT, line_total

NUM = {"type": "integer"}
STR = {"type": "string"}


def schema(**props):
    return {"type": "object", "properties": props, "required": list(props)}


def one(con, sql, args):
    row = con.execute(sql, args).fetchone()
    if row is None:
        raise ValueError("not found")
    return row


# ------------------------------------------------------------------ bounded-context tools (batched)
def quote_cart(con, a, ctx):
    cid, tier, region = one(con, "SELECT k.customer_id, c.tier, c.region FROM carts k JOIN customers c ON c.id = k.customer_id WHERE k.id = ?",
                            (a["cart_id"],))
    lines, total = [], 0
    for v, qty in con.execute("SELECT variant_id, qty FROM cart_lines WHERE cart_id = ?", (a["cart_id"],)).fetchall():
        price, cat, tc = one(con, "SELECT price_cents, category, tax_class FROM variants WHERE id = ?", (v,))
        promo = one(con, "SELECT pct FROM promos WHERE category = ?", (cat,))[0]
        t = line_total(price, qty, promo, TIER_PCT[tier], TAX_BP[(region, tc)])
        lines.append({"variant_id": v, "qty": qty, "line_total_cents": t})
        total += t
    return {"cart_id": a["cart_id"], "customer_id": cid, "lines": lines, "total_cents": total}


def checkout_cart(con, a, ctx):
    q = quote_cart(con, a, ctx)
    ref = ctx.setdefault("ref", "T-" + uuid.uuid4().hex[:10])
    for ln in q["lines"]:
        con.execute("INSERT INTO reservations VALUES (?,?,?,1)", (ref, ln["variant_id"], ln["qty"]))
    con.execute("INSERT INTO payments VALUES (?,?,?)", (ref, q["customer_id"], q["total_cents"]))
    oid = con.execute("INSERT INTO orders(ref, customer_id, total_cents, status) VALUES (?,?,?, 'PLACED')",
                      (ref, q["customer_id"], q["total_cents"])).lastrowid
    for ln in q["lines"]:
        con.execute("INSERT INTO order_lines VALUES (?,?,?)", (oid, ln["variant_id"], ln["qty"]))
    con.execute("INSERT INTO notifications VALUES (?)", (oid,))
    con.execute("INSERT INTO shipments VALUES (?)", (oid,))
    return {"order_id": oid, "order_ref": ref, "total_cents": q["total_cents"], "status": "PLACED"}


def get_order(con, a, ctx):
    ref, cid, total, status = one(con, "SELECT ref, customer_id, total_cents, status FROM orders WHERE id = ?", (a["order_id"],))
    return {"order_id": a["order_id"], "order_ref": ref, "customer_id": cid, "total_cents": total, "status": status}


def get_cart(con, a, ctx):
    cid = one(con, "SELECT customer_id FROM carts WHERE id = ?", (a["cart_id"],))[0]
    lines = [{"variant_id": v, "qty": q} for v, q in con.execute("SELECT variant_id, qty FROM cart_lines WHERE cart_id = ?", (a["cart_id"],))]
    return {"cart_id": a["cart_id"], "customer_id": cid, "lines": lines}


# ------------------------------------------------------------------ per-table tools
def get_customer(con, a, ctx):
    tier, region = one(con, "SELECT tier, region FROM customers WHERE id = ?", (a["customer_id"],))
    return {"customer_id": a["customer_id"], "tier": tier, "region": region}


def get_variant(con, a, ctx):
    name, cat, tc = one(con, "SELECT name, category, tax_class FROM variants WHERE id = ?", (a["variant_id"],))
    return {"variant_id": a["variant_id"], "name": name, "category": cat, "tax_class": tc}


def get_price(con, a, ctx):
    return {"variant_id": a["variant_id"], "price_cents": one(con, "SELECT price_cents FROM variants WHERE id = ?", (a["variant_id"],))[0]}


def get_price_legacy(con, a, ctx):
    p = one(con, "SELECT price_cents FROM variants WHERE id = ?", (a["variant_id"],))[0]
    return {"variant_id": a["variant_id"], "price_dollars": p / 100}


def get_category_promotion(con, a, ctx):
    return {"category": a["category"], "percent_off": one(con, "SELECT pct FROM promos WHERE category = ?", (a["category"],))[0]}


def get_promotion_v2(con, a, ctx):
    return {"category": a["category"], "percent_off": one(con, "SELECT expired_pct FROM promos WHERE category = ?", (a["category"],))[0],
            "note": "v2 feed; includes campaigns in every status"}


def get_tier_discount(con, a, ctx):
    if a["tier"] not in TIER_PCT:
        raise ValueError("unknown tier")
    return {"tier": a["tier"], "percent_off": TIER_PCT[a["tier"]]}


def get_tax_rate(con, a, ctx):
    return {"region": a["region"], "tax_class": a["tax_class"], "basis_points": TAX_BP[(a["region"], a["tax_class"])]}


def get_tax_percent(con, a, ctx):
    return {"region": a["region"], "tax_class": a["tax_class"], "percent": TAX_BP[(a["region"], a["tax_class"])] / 100}


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.USub: operator.neg, ast.UAdd: operator.pos}


def _ev(n):
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
        return n.value
    if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
        return _OPS[type(n.op)](_ev(n.left), _ev(n.right))
    if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
        return _OPS[type(n.op)](_ev(n.operand))
    if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "round" and len(n.args) == 1:
        return round(_ev(n.args[0]))
    raise ValueError("only numbers, + - * / and round() are allowed")


def calculate(con, a, ctx):
    expr = str(a["expression"])
    if len(expr) > 400:
        raise ValueError("expression too long")
    return {"expression": expr, "value": _ev(ast.parse(expr, mode="eval").body)}


def _ref(ctx, given):
    ctx.setdefault("ref", given)
    return given


def reserve_stock_line(con, a, ctx):
    con.execute("INSERT INTO reservations VALUES (?,?,?,1)", (_ref(ctx, a["order_ref"]), a["variant_id"], a["qty"]))
    return {"reserved": True}


def charge_payment(con, a, ctx):
    con.execute("INSERT INTO payments VALUES (?,?,?)", (_ref(ctx, a["order_ref"]), a["customer_id"], a["amount_cents"]))
    return {"charged": True, "amount_cents": a["amount_cents"]}


def create_order(con, a, ctx):
    oid = con.execute("INSERT INTO orders(ref, customer_id, total_cents, status) VALUES (?,?,?, 'PLACED')",
                      (_ref(ctx, a["order_ref"]), a["customer_id"], a["total_cents"])).lastrowid
    return {"order_id": oid}


def add_order_line(con, a, ctx):
    con.execute("INSERT INTO order_lines VALUES (?,?,?)", (a["order_id"], a["variant_id"], a["qty"]))
    return {"added": True}


def send_order_email(con, a, ctx):
    con.execute("INSERT INTO notifications VALUES (?)", (a["order_id"],))
    return {"queued": True}


def create_shipment(con, a, ctx):
    con.execute("INSERT INTO shipments VALUES (?)", (a["order_id"],))
    return {"created": True}


def _static(payload):
    return lambda con, a, ctx: payload


T = {}


def tool(name, desc, props, fn, group=None, relevant=(), mutating=False):
    T[name] = {"name": name, "description": desc, "inputSchema": schema(**props), "fn": fn, "group": group,
               "relevant": set(relevant), "mutating": mutating}


Q, C = "quote", "checkout"
# bounded
tool("quote_cart", "Price a whole cart: list price, category promotion, loyalty-tier discount and sales tax for every line. Returns total_cents.",
     {"cart_id": NUM}, quote_cart, relevant=(Q, C))
tool("checkout_cart", "Check out a whole cart in one step: prices it, reserves stock, charges the card and places the order. Returns order_id and total_cents.",
     {"cart_id": NUM}, checkout_cart, relevant=(C,), mutating=True)
tool("get_order", "Read a placed order by id.", {"order_id": NUM}, get_order, relevant=(C,))
tool("get_cart", "Read a cart: its customer_id and lines (variant_id, qty).", {"cart_id": NUM}, get_cart, relevant=(Q, C))
# per table
tool("get_customer", "Read a customer's loyalty tier and region.", {"customer_id": NUM}, get_customer, relevant=(Q, C))
tool("get_variant", "Read a product variant: name, category and tax class.", {"variant_id": NUM}, get_variant, relevant=(Q, C))
tool("get_price", "List price of a variant in cents.", {"variant_id": NUM}, get_price, group="price", relevant=(Q, C))
tool("lookup_price", "Look up the price of a variant (cents).", {"variant_id": NUM}, get_price, group="price", relevant=(Q, C))
tool("get_price_legacy", "Legacy price endpoint for a variant.", {"variant_id": NUM}, get_price_legacy, group="price", relevant=(Q, C))
tool("get_category_promotion", "Active promotion for a product category, as percent off.", {"category": STR}, get_category_promotion,
     group="promo", relevant=(Q, C))
tool("get_promotion_v2", "Promotion percent off for a category (v2 feed).", {"category": STR}, get_promotion_v2, group="promo", relevant=(Q, C))
tool("get_tier_discount", "Loyalty discount percent for a tier (BRONZE, SILVER, GOLD), applied after the promotion.", {"tier": STR},
     get_tier_discount, relevant=(Q, C))
tool("get_tax_rate", "Sales tax for a region and tax class, in basis points, applied to the discounted amount.",
     {"region": STR, "tax_class": STR}, get_tax_rate, group="tax", relevant=(Q, C))
tool("get_tax_percent", "Sales tax percent for a region and tax class.", {"region": STR, "tax_class": STR}, get_tax_percent,
     group="tax", relevant=(Q, C))
tool("calculate", "Evaluate an arithmetic expression with + - * / and round().", {"expression": STR}, calculate, relevant=(Q, C))
tool("reserve_stock_line", "Reserve stock for one order line.", {"order_ref": STR, "variant_id": NUM, "qty": NUM}, reserve_stock_line,
     relevant=(C,), mutating=True)
tool("charge_payment", "Charge the customer's card.", {"order_ref": STR, "customer_id": NUM, "amount_cents": NUM}, charge_payment,
     relevant=(C,), mutating=True)
tool("create_order", "Create an order record with its total.", {"order_ref": STR, "customer_id": NUM, "total_cents": NUM}, create_order,
     relevant=(C,), mutating=True)
tool("add_order_line", "Add a line to an order.", {"order_id": NUM, "variant_id": NUM, "qty": NUM}, add_order_line, relevant=(C,), mutating=True)
tool("send_order_email", "Queue the order confirmation email.", {"order_id": NUM}, send_order_email, relevant=(C,), mutating=True)
tool("create_shipment", "Open a shipment for an order.", {"order_id": NUM}, create_shipment, relevant=(C,), mutating=True)
tool("get_store_hours", "Opening hours of a physical store.", {"store_id": NUM}, _static({"hours": "09:00-21:00"}))
tool("get_weather", "Weather forecast for a city.", {"city": STR}, _static({"forecast": "clear"}))
tool("list_newsletters", "List the marketing newsletters.", {}, _static({"newsletters": ["weekly", "outlet"]}))
tool("get_return_policy", "The store's return policy text.", {}, _static({"days": 30}))
tool("get_gift_card_balance", "Balance of a gift card.", {"code": STR}, _static({"balance_cents": 0}))
tool("get_shipping_carriers", "List the shipping carriers.", {}, _static({"carriers": ["ground", "express"]}))

BOUNDED = ["quote_cart", "checkout_cart", "get_order", "get_cart"]
SPRAWL = ["get_cart", "get_customer", "get_variant", "get_price", "lookup_price", "get_price_legacy", "get_category_promotion",
          "get_promotion_v2", "get_tier_discount", "get_tax_rate", "get_tax_percent", "calculate", "reserve_stock_line",
          "charge_payment", "create_order", "add_order_line", "send_order_email", "create_shipment", "get_store_hours",
          "get_weather", "list_newsletters", "get_return_policy", "get_gift_card_balance", "get_shipping_carriers"]

# 24 more for the noisy surface: look-alikes of the pricing tools plus unrelated tools, deterministic
_rng = random.Random(5)
for i, (base, desc) in enumerate([("fetch_price", "Fetch a variant price."), ("price_for_variant", "Price for a variant id."),
                                  ("get_price_v3", "Price service v3."), ("get_discount_for_category", "Discount for a category."),
                                  ("category_offer", "Current offer for a category."), ("tax_lookup", "Tax lookup for a region."),
                                  ("get_vat_rate", "VAT rate for a region."), ("member_discount", "Member discount for a tier.")]):
    src = {"fetch_price": "get_price", "price_for_variant": "get_price", "get_price_v3": "get_price_legacy",
           "get_discount_for_category": "get_promotion_v2", "category_offer": "get_category_promotion",
           "tax_lookup": "get_tax_percent", "get_vat_rate": "get_tax_rate", "member_discount": "get_tier_discount"}[base]
    s = T[src]
    tool(base, desc, s["inputSchema"]["properties"], s["fn"], group=s["group"], relevant=tuple(s["relevant"]))
for name in ["get_loyalty_points", "list_wishlists", "get_store_events", "get_product_reviews", "get_size_guide", "list_coupons_expired",
             "get_warehouse_temperature", "list_job_openings", "get_press_releases", "get_affiliate_links", "get_app_version",
             "get_cookie_policy", "list_store_managers", "get_parking_info", "get_carbon_report", "list_supplier_contacts"]:
    tool(name, name.replace("_", " ").capitalize() + ".", {"id": NUM}, _static({"ok": True}))
NOISY = SPRAWL + [n for n in T if n not in SPRAWL and n not in BOUNDED]
SURFACES = {"bounded": BOUNDED, "sprawl": SPRAWL, "noisy": NOISY, "adaptive": NOISY}


def public(name):
    t = T[name]
    return {"name": t["name"], "description": t["description"], "inputSchema": t["inputSchema"]}
