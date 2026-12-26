"""Hand-placed detail diagrams (4px grid, orthogonal edges, no icons: nothing here runs on AWS).

Numbers on the edges and the "if down" sublabels come from results/summary.json, so the pictures
always match the measured run.
  article/img/monolith-checkout.svg   build 01: one transaction, in-process calls
  article/img/dm-checkout.svg         build 02: the checkout fan-out over one shared schema
  article/img/ms-checkout.svg         build 03: three batched calls, everything else as events
  article/img/method.svg              how E, S and L were measured and combined
Run: python tools/draw_detail_diagrams.py
"""
from __future__ import annotations

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "article", "img")
INK, MUTED, PAPER, BORDER, RED, GREEN = "#232F3E", "#5F6B7A", "#FFFFFF", "#7D8998", "#B5452F", "#2E7D5B"
W, H = 1280, 720
S = json.load(open(os.path.join(ROOT, "results", "summary.json"), encoding="utf-8"))
CUTS = {c["cut"]: c for c in S["cuts"]}
DRILLS = {**S["outcomes"]["distributed-monolith"]["drills"], **S["outcomes"]["microservices"]["drills"]}


class Svg:
    def __init__(self, title, desc):
        self.title, self.desc, self.o = title, desc, []

    def rect(self, x, y, w, h, dash=None, stroke=INK, sw=1):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def text(self, x, y, s, cls, anchor=None, fill=None):
        a = f' text-anchor="{anchor}"' if anchor else ""
        f = f' fill="{fill}"' if fill else ""
        self.o.append(f'<text class="{cls}" x="{x}" y="{y}"{a}{f}>{s}</text>')

    def node(self, x, y, w, h, name, sub=None, subfill=None):
        self.rect(x, y, w, h)
        cx = x + w // 2
        if sub:
            self.text(cx, y + h // 2 - 2, name, "name")
            self.text(cx, y + h // 2 + 12, sub, "sub", fill=subfill)
        else:
            self.text(cx, y + h // 2 + 4, name, "name")

    def edge(self, d, dashed=False, arrow=True):
        c = "edge" + (" async" if dashed else "") + ("" if arrow else " noarrow")
        self.o.append(f'<path class="{c}" d="{d}"/>')

    def label(self, x, y, s, w=None):
        w = w or (len(s) * 6 + 8)
        w += w % 4 and 4 - w % 4
        self.o.append(f'<rect x="{x - w // 2}" y="{y - 12}" width="{w}" height="16" fill="{PAPER}"/>')
        self.text(x, y, s, "elabel")

    def legend(self, items, note=""):
        x = 40
        for words, dashed in items:
            self.edge(f"M{x} 684 H{x + 32}", dashed)
            self.text(x + 40, 688, words, "legend")
            x += 48 + len(words) * 6 + 32
        if note:
            self.text(1240, 688, note, "legend", anchor="end")

    def write(self, name):
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 {W} {H}" width="{W}" height="{H}"
     font-family="system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif">
  <title>{self.title}</title>
  <desc>{self.desc}</desc>
  <defs>
    <marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
      <path d="M1 1 L7 4 L1 7" fill="none" stroke="{INK}" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
    <style>
      .title {{ font-size: 20px; font-weight: 600; fill: {INK}; }}
      .eyebrow {{ font-size: 10px; letter-spacing: 0.08em; fill: {MUTED}; }}
      .name {{ font-size: 12px; font-weight: 600; fill: {INK}; text-anchor: middle; }}
      .sub, .elabel {{ font-size: 10px; fill: {MUTED}; text-anchor: middle; }}
      .group {{ font-size: 12px; font-weight: 600; fill: {INK}; }}
      .legend {{ font-size: 10px; fill: {MUTED}; }}
      .edge {{ fill: none; stroke: {INK}; stroke-width: 1.2; marker-end: url(#arrow); }}
      .noarrow {{ marker-end: none; }}
      .async {{ stroke-dasharray: 5 4; }}
    </style>
  </defs>
  <rect width="{W}" height="{H}" fill="{PAPER}"/>
''' + "\n".join("  " + x for x in self.o) + "\n</svg>\n"
        for fn in (name + ".src.svg", name + ".svg"):
            with open(os.path.join(IMG, fn), "w", encoding="utf-8", newline="\n") as f:
                f.write(svg)
        print("wrote", name)


def fanout(g, sx, sy, trunk_x, tx, tw, th, rows, top, dashed=False):
    """Edge from a source's right side (sx, sy) to a trunk, then one branch per target row.
    rows: list of (name, sub, edge_label, subfill). Returns the y centre of each target."""
    pitch = th + 8
    ys = [top + i * pitch + th // 2 for i in range(len(rows))]
    g.edge(f"M{sx} {sy} H{trunk_x}", dashed, arrow=False)
    g.edge(f"M{trunk_x} {ys[0]} V{ys[-1]}", dashed, arrow=False)
    for (name, sub, lab, fill), y in zip(rows, ys):
        g.edge(f"M{trunk_x} {y} H{tx - 4}", dashed)
        if lab:
            g.label(trunk_x + 4 + (len(lab) * 6 + 8) // 2, y - 4, lab)
        g.node(tx, y - th // 2, tw, th, name, sub, fill)
    return ys


def down(svc):
    d = DRILLS.get(svc)
    if not d:
        return None, None
    share = d["failed_share"]
    return f"if down: {share:.0%} checkouts fail", RED if share > 0 else GREEN


# ------------------------------------------------------------------ build 01
g = Svg("Build 01: the monolith checkout",
        "The shopper calls one process. CheckoutService calls eight modules as plain method calls inside one "
        "database transaction, writes the order to one schema, and loyalty points and the email follow after commit.")
g.text(40, 44, "Build 01, monolith: one checkout is one local transaction", "title")
g.text(40, 64, "EVERY STEP IS A METHOD CALL; A DECLINED PAYMENT ROLLS BACK STOCK, COUPON AND ORDER TOGETHER", "eyebrow")
g.node(40, 336, 96, 48, "Shopper", "POST /checkout")
g.rect(184, 96, 728, 552, dash="6 4", stroke=BORDER)
g.text(200, 120, "shopcore-monolith (1 JVM, 1 transaction)", "group")
g.edge("M140 360 H244")
g.node(248, 332, 160, 56, "CheckoutService", "@Transactional")
mods = [("cart", "read the cart"), ("customer", "tier, address, lock points"), ("catalog", "sellable variants"),
        ("pricing", "quote: promo, coupon, tax"), ("inventory", "reserve stock rows"), ("fulfilment", "carrier quote, parcels"),
        ("payment", "authorize, fraud rules"), ("ordering", "save order, close cart")]
fanout(g, 408, 360, 480, 544, 200, 44, [(m, s, "call", None) for m, s in mods], 144)
g.node(976, 312, 224, 96, "H2 database", "one schema, local transactions")
g.edge("M744 360 H972")
g.label(856, 356, "one commit")
g.text(976, 448, "After commit (same process):", "legend")
g.text(976, 464, "loyalty points, coupon count, email", "legend")
g.legend([("method call", False)], "0 network calls per checkout")
g.write("monolith-checkout")

# ------------------------------------------------------------------ build 02
dm_rows = []
for svc, extra in [("dm-cart", "dm-catalog"), ("dm-customer", None), ("dm-catalog", None), ("dm-price", None),
                   ("dm-promotion", None), ("dm-tax", None), ("dm-inventory", None), ("dm-shipping", None),
                   ("dm-payment", None), ("dm-order", None), ("dm-notification", None)]:
    c = CUTS[f"dm-checkout -> {svc}"]
    sub, fill = down(svc)
    dm_rows.append((svc, sub, f"x{c['calls_per_checkout']:g} wait", fill))
total = S["outcomes"]["distributed-monolith"]["remote_calls_per_checkout"]
g = Svg("Build 02: the distributed-monolith checkout",
        f"dm-checkout calls eleven services one after another, about {total:.0f} blocking HTTP calls per checkout, "
        "and every one of the 13 services reads and writes the same shared schema through one shared library.")
g.text(40, 44, f"Build 02, distributed monolith: one checkout makes {total:.0f} blocking calls", "title")
g.text(40, 64, "SPLIT BY TABLE, SAME CALL SEQUENCE AS THE MONOLITH, NOW OVER HTTP, ONE SHARED SCHEMA", "eyebrow")
g.node(40, 336, 96, 48, "Shopper", "POST /checkout")
g.edge("M140 360 H180")
g.node(184, 332, 152, 56, "dm-checkout", "orchestrates in order")
ys = fanout(g, 336, 360, 400, 480, 176, 40, dm_rows, 88)
g.rect(468, 76, 396, 568, dash="6 4", stroke=BORDER)
# second-level calls
pay_y = ys[8]
g.edge(f"M656 {pay_y} H700")
g.label(680, pay_y - 4, "x1")
fs, ff = down("dm-fraud")
g.node(704, pay_y - 20, 136, 40, "dm-fraud", fs, ff)
g.text(664, ys[0] + 4, "also calls catalog x3, customer x1", "legend")
g.text(664, ys[10] + 4, "also calls dm-customer x1", "legend")
g.edge("M868 360 H932", arrow=True)
g.label(900, 344, "SQL")
dbs, dbf = down("dm-database")
g.node(936, 312, 264, 96, "dm-database (H2 TCP)", "one schema for all 13 services")
g.text(1068, 392, dbs, "sub", anchor=None, fill=dbf)
g.node(936, 472, 264, 64, "platform-common.jar", "every entity and DTO, in every service")
g.text(936, 584, "A field added here rebuilds and", "legend")
g.text(936, 600, "redeploys all 13 services.", "legend")
g.legend([("blocking HTTP call (count per checkout)", False)], "x = calls per checkout, measured; 'if down' = failure drill")
g.write("dm-checkout")

# ------------------------------------------------------------------ build 03
g = Svg("Build 03: the microservices checkout",
        "ms-ordering waits for three batched calls: one price quote, one stock reservation and one payment "
        "authorization. It writes the order and an OrderPlaced event in one local transaction; the outbox "
        "delivers it to customer, pricing, fulfilment and notification, which may be down without failing a checkout.")
g.text(40, 44, "Build 03, microservices: three batched calls, everything else is an event", "title")
g.text(40, 64, "EACH SERVICE OWNS ITS DATA; THE ORDER AND ITS EVENT COMMIT TOGETHER (TRANSACTIONAL OUTBOX)", "eyebrow")
g.node(40, 168, 96, 48, "Shopper", "POST /checkout")
g.edge("M140 192 H228")
g.node(232, 160, 176, 64, "ms-ordering", "cart, checkout, orders")
sync = []
for svc, verb in [("ms-pricing", "1 quote"), ("ms-inventory", "1 reserve"), ("ms-payment", "1 authorize")]:
    sub, fill = down(svc)
    sync.append((svc, sub, verb, fill))
fanout(g, 408, 192, 456, 560, 200, 48, sync, 104)
g.text(780, 116, "Batched: the whole cart in one request.", "legend")
g.text(780, 132, "A slow or failed call fails the checkout", "legend")
g.text(780, 148, "fast, and stock is released by an event.", "legend")
g.node(232, 296, 176, 48, "own H2: orders + outbox", "replicas: customer, variant, rates")
g.edge("M320 228 V292")
g.label(320, 264, "same tx")
events = []
for svc, what in [("ms-customer", "loyalty points"), ("ms-pricing", "coupon use count"),
                  ("ms-fulfilment", "open shipments"), ("ms-notification", "confirmation email")]:
    sub, fill = down(svc)
    if svc == "ms-pricing":   # its drill result comes from the synchronous quote, not from this event
        sub, fill = "same service as the quote above", None
    events.append((svc, f"{what}; {sub}", None, fill))
g.edge("M320 348 V420", True, arrow=False)
ys = fanout(g, 320, 420, 456, 560, 240, 48, events, 396, dashed=True)
g.label(388, 416, "OrderPlaced")
g.rect(880, 396, 320, 120)
g.text(1040, 428, "Read-only replicas in ms-ordering", "name")
g.text(1040, 448, "kept current by events from the owners:", "sub")
g.text(1040, 468, "CustomerUpserted, VariantUpserted,", "sub")
g.text(1040, 484, "RateCardPublished", "sub")
g.legend([("synchronous call", False), ("event via outbox, delivered with retries", True)],
         "'if down' = failure drill on the measured run")
g.write("ms-checkout")

# ------------------------------------------------------------------ method
g = Svg("How the Fulcrum signals were measured",
        "Probe timings give E, the seven recorded feature patches give S, and the code's shared types and call "
        "graph give L. They combine into the deployment score and RVx, the score is banded, and the weakest "
        "signal names the fix.")
g.text(40, 44, "How we measured: three data planes, one score per boundary", "title")
g.text(40, 64, "THE SAME PIPELINE RUNS ON ALL THREE BUILDS; IT IS NEVER TOLD WHICH BUILD IS WHICH", "eyebrow")
cols = [40, 344, 648, 952]
for x, h in zip(cols, ["DATA WE COLLECTED", "SIGNAL (0 TO 1)", "COMPOSITE", "DECISION"]):
    g.text(x, 112, h, "eyebrow")
rows = [(160, "Probe in every JVM", "request + outbound call timings", "E  kinetic efficiency", "callee self time / caller wait"),
        (300, "7 feature patches", "recorded in all 3 builds", "S  semantic distinctness", "1 - co-change share"),
        (440, "Source code", "shared types, sync and event links", "L  cognitive load", "surface / 20, capped at 1")]
for y, a, asub, b, bsub in rows:
    g.node(cols[0], y, 240, 64, a, asub)
    g.edge(f"M280 {y + 32} H340")
    g.node(cols[1], y, 240, 64, b, bsub)
g.node(cols[2], 300, 240, 64, "Deployment score", "(E + S + 1 - L) / 3, banded")
g.node(cols[2], 440, 240, 64, "RVx (diagnostic)", "E^1.2 x S / (L^0.8 + 0.1)")
g.edge("M584 192 H604 Q612 192 612 200 V324 Q612 332 620 332 H644")
g.edge("M584 332 H644")
g.edge("M584 472 H604 Q612 472 612 464 V348 Q612 340 620 340 H644", arrow=False)
g.edge("M612 472 H644")
g.node(cols[3], 248, 288, 64, "Band", "below 0.4 DM, 0.4 to 0.7 at risk, above 0.7 ok")
g.node(cols[3], 352, 288, 64, "Weakest signal names the fix", "E: batch or event  S: re-cut  L: own the model")
g.edge("M888 320 H908 Q916 320 916 312 V288 Q916 280 924 280 H948")
g.edge("M888 340 H908 Q916 340 916 348 V376 Q916 384 924 384 H948")
g.node(cols[3], 480, 288, 64, "Checked against outcomes", "p95, CPU, blast radius, wasted wait")
g.text(40, 584, "Outcomes are measured separately (load test and failure drills) and never fed into the score.", "legend")
g.text(40, 600, "Shared-library changes count against every service that depends on the library.", "legend")
g.legend([("data flow", False)], "definitions fixed before the measured run")
g.write("method")
