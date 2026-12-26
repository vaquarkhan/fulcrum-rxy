"""Write article/img/architecture.src.svg: the three ShopCore builds side by side.

Hand-placed on a 4px grid (no auto layout, no icons: nothing here runs on AWS).
Run: python tools/draw_architecture.py
"""
from pathlib import Path

W, H = 1280, 720
INK, MUTED, PAPER, BORDER = "#232F3E", "#5F6B7A", "#FFFFFF", "#7D8998"
out = []


def rect(x, y, w, h, dash=None, stroke=INK, sw=1):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def text(x, y, s, cls, anchor=None):
    a = f' text-anchor="{anchor}"' if anchor else ""
    out.append(f'<text class="{cls}" x="{x}" y="{y}"{a}>{s}</text>')


def node(x, y, w, h, name, sub=None):
    rect(x, y, w, h)
    cx = x + w // 2
    if sub:
        text(cx, y + h // 2 - 2, name, "name")
        text(cx, y + h // 2 + 12, sub, "sub")
    else:
        text(cx, y + h // 2 + 4, name, "name")


def edge(d, async_=False, cls="edge"):
    c = cls + (" async" if async_ else "")
    out.append(f'<path class="{c}" d="{d}"/>')


def label(x, y, s, w):
    out.append(f'<rect x="{x - w // 2}" y="{y - 12}" width="{w}" height="16" fill="{PAPER}"/>')
    text(x, y, s, "elabel")


# ---- title block (top 72px)
text(40, 44, "ShopCore built three ways: same features, same data, different boundaries", "title")
text(40, 64, "ONE CHECKOUT JOURNEY, MEASURED WITH FULCRUM E / S / L", "eyebrow")

GY, GH = 96, 552  # group top and height (ends at 648, legend strip below)

# ---- 1. monolith
gx, gw = 40, 296
rect(gx, GY, gw, GH, dash="6 4", stroke=BORDER)
text(gx + 16, GY + 24, "1. Monolith", "group")
text(gx + 16, GY + 40, "one process, one schema", "legend")
mods = ["customer", "catalog", "pricing", "inventory", "cart",
        "ordering", "payment", "fulfilment", "notification", "checkout"]
px, py, pw = gx + 24, GY + 64, gw - 48
ph = 16 + 2 * 0 + 5 * 44 + 32
rect(px, py, pw, ph)
text(px + pw // 2, py + 24, "shopcore-monolith (1 JVM)", "name")
for i, m in enumerate(mods):
    cx = px + 16 + (i % 2) * 112
    cy = py + 40 + (i // 2) * 44
    rect(cx, cy, 104, 32, dash="3 3", stroke=MUTED)
    text(cx + 52, cy + 20, m, "sub")
db1y = py + ph + 64
edge(f"M{px + pw // 2} {py + ph + 4} V{db1y - 4}")
label(px + pw // 2, py + ph + 36, "in-process calls", 96)
node(px, db1y, pw, 48, "H2 database", "one schema, local transactions")
text(px, db1y + 88, "Calls between modules: method calls", "legend")
text(px, db1y + 104, "Deploy unit: 1", "legend")

# ---- 2. distributed monolith
gx, gw = 368, 456
rect(gx, GY, gw, GH, dash="6 4", stroke=BORDER)
text(gx + 16, GY + 24, "2. Distributed monolith", "group")
text(gx + 16, GY + 40, "13 services split by table, one shared schema", "legend")
dm = ["checkout", "cart", "customer", "catalog", "price", "promotion", "tax",
      "inventory", "shipping", "fraud", "payment", "order", "notification"]
cw, ch, cgx, cgy = 128, 32, 12, 12
bx, by = gx + 24, GY + 64
for i, s in enumerate(dm):
    cx = bx + (i % 3) * (cw + cgx)
    cy = by + (i // 3) * (ch + cgy)
    node(cx, cy, cw, ch, f"{s}-svc")
blk_bottom = by + 5 * (ch + cgy) - cgy  # 5 rows
lib_y = blk_bottom + 48
node(bx, lib_y, 3 * cw + 2 * cgx, 40, "platform-common.jar", "shared entities in every service")
db_y = lib_y + 40 + 56
edge(f"M{bx + (3 * cw + 2 * cgx) // 2} {lib_y + 44} V{db_y - 4}")
label(bx + (3 * cw + 2 * cgx) // 2, lib_y + 76, "all 13 read and write", 124)
node(bx, db_y, 3 * cw + 2 * cgx, 48, "dm-database (H2 TCP)", "one schema shared by all")
text(bx, db_y + 88, "Checkout: about 33 blocking HTTP calls", "legend")
text(bx, db_y + 104, "Deploy units: 14, but they change together", "legend")

# ---- 3. microservices
gx, gw = 856, 384
rect(gx, GY, gw, GH, dash="6 4", stroke=BORDER)
text(gx + 16, GY + 24, "3. Microservices", "group")
text(gx + 16, GY + 40, "8 bounded contexts, each owns its data", "legend")
ms = ["ordering", "pricing", "catalog", "inventory",
      "customer", "payment", "fulfilment", "notification"]
cw2, ch2 = 144, 48
mx, my = gx + 24, GY + 64
for i, s in enumerate(ms):
    cx = mx + (i % 2) * (cw2 + 48)
    cy = my + (i // 2) * (ch2 + 16)
    node(cx, cy, cw2, ch2, f"{s}-svc", "own H2")
ms_bottom = my + 4 * (ch2 + 16) - 16
# 3 batched sync calls from ordering (top-left) to pricing, inventory, payment
ox = mx + cw2
tx = ox + 24
out.append(f'<path d="M{ox + 4} {my + 24} H{tx} V{my + 2 * 64 + 16} Q{tx} {my + 2 * 64 + 24} {tx + 8} {my + 2 * 64 + 24}" fill="none" stroke="{INK}" stroke-width="1.2"/>')
edge(f"M{tx} {my + 24} H{ox + 44}")
edge(f"M{tx} {my + 64 + 24} H{ox + 44}")
edge(f"M{tx + 8} {my + 2 * 64 + 24} H{ox + 44}")

bus_y = ms_bottom + 48
node(mx, bus_y, 2 * cw2 + 48, 40, "outbox + HTTP event delivery", "retries, inbox dedup")
for i in range(2):
    ex = mx + cw2 // 2 + i * (cw2 + 48)
    edge(f"M{ex} {ms_bottom + 4} V{bus_y - 4}", async_=True)
label(mx + (2 * cw2 + 48) // 2, ms_bottom + 28, "events", 48)
text(mx, bus_y + 104 - 16 + 40, "Checkout: 3 batched sync calls", "legend")
text(mx, bus_y + 120 - 16 + 40, "Everything else: events", "legend")

# ---- legend strip
edge("M40 684 H72")
text(80, 688, "synchronous call", "legend")
edge("M200 684 H232", async_=True)
text(240, 688, "event (async)", "legend")
text(1240, 688, "Same 10 domain modules, same seed data, same checkout in all three builds", "legend", anchor="end")

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 {W} {H}" width="{W}" height="{H}"
     font-family="system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif">
  <title>ShopCore: monolith, distributed monolith and microservices</title>
  <desc>The same shop is built three ways. The monolith runs ten modules in one JVM on one schema. The distributed monolith splits it into 13 services by table that share one library and one database and make about 33 blocking calls per checkout. The microservices build has 8 services that each own their data, make 3 batched sync calls per checkout and exchange everything else as events.</desc>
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
      .async {{ stroke-dasharray: 5 4; }}
    </style>
  </defs>
  <rect width="{W}" height="{H}" fill="{PAPER}"/>
  {chr(10).join("  " + o for o in out)}
</svg>
'''
root = Path(__file__).resolve().parents[1] / "article" / "img"
root.mkdir(parents=True, exist_ok=True)
(root / "architecture.src.svg").write_text(svg, encoding="utf-8")
(root / "architecture.svg").write_text(svg, encoding="utf-8")
print("wrote", root / "architecture.svg")
