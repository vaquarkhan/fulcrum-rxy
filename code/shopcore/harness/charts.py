"""Draw the article's charts as self-contained SVG from results/summary.json (stdlib only).

Writes article/img/*.svg. Every number on a chart comes from summary.json, which harness/analyze.py
builds from the raw run data, so the pictures cannot drift from the measurements.
Usage: python harness/charts.py [--summary results/summary.json] [--out article/img] [--tag local]
"""
from __future__ import annotations

import argparse
import json
import os
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLORS = {"monolith": "#4C6A92", "distributed-monolith": "#B5452F", "microservices": "#2E7D5B"}
NAMES = {"monolith": "Monolith", "distributed-monolith": "Distributed monolith", "microservices": "Microservices"}
FONT = "font-family='Segoe UI, Helvetica, Arial, sans-serif'"


def svg(width: int, height: int, body: list[str], title: str) -> str:
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {width} {height}' width='{width}' height='{height}' {FONT}>"
            f"<title>{escape(title)}</title><rect width='100%' height='100%' fill='#ffffff'/>" + "".join(body) + "</svg>")


def bar_chart(title: str, unit: str, values: dict[str, float], note: str = "", fmt: str = "{:.2f}") -> str:
    """One bar per build, horizontal, value label at the bar end."""
    W, H, left, top, row = 760, 92 + 56 * len(values), 210, 64, 56
    vmax = max(values.values()) or 1.0
    span = W - left - 110
    body = [f"<text x='24' y='34' font-size='20' font-weight='600' fill='#1d2430'>{escape(title)}</text>",
            f"<text x='24' y='54' font-size='13' fill='#5b6472'>{escape(unit)}</text>"]
    for i, (k, v) in enumerate(values.items()):
        y = top + i * row
        w = max(2.0, span * v / vmax)
        body += [f"<text x='{left - 12}' y='{y + 25}' font-size='14' text-anchor='end' fill='#1d2430'>{escape(NAMES.get(k, k))}</text>",
                 f"<rect x='{left}' y='{y + 8}' width='{w:.1f}' height='28' rx='4' fill='{COLORS.get(k, '#777')}'/>",
                 f"<text x='{left + w + 8:.1f}' y='{y + 27}' font-size='14' font-weight='600' fill='#1d2430'>{escape(fmt.format(v))}</text>"]
    if note:
        body.append(f"<text x='24' y='{H - 14}' font-size='12' fill='#5b6472'>{escape(note)}</text>")
    return svg(W, H, body, title)


def grouped_latency(outcomes: dict) -> str:
    """p50 / p95 / p99 per build as grouped vertical bars."""
    W, H, left, bottom, top = 760, 380, 70, 320, 70
    keys = ["p50_ms", "p95_ms", "p99_ms"]
    vmax = max(outcomes[a][k] for a in outcomes for k in keys) * 1.15
    gw = (W - left - 30) / len(keys)
    bw = gw / (len(outcomes) + 1)
    body = ["<text x='24' y='34' font-size='20' font-weight='600' fill='#1d2430'>Checkout latency by percentile</text>",
            "<text x='24' y='54' font-size='13' fill='#5b6472'>milliseconds, lower is better, same seeded load on every build</text>",
            f"<line x1='{left}' y1='{bottom}' x2='{W - 20}' y2='{bottom}' stroke='#c9ced6'/>"]
    for t in range(5):
        v = vmax * t / 4
        y = bottom - (bottom - top) * t / 4
        body += [f"<line x1='{left}' y1='{y:.1f}' x2='{W - 20}' y2='{y:.1f}' stroke='#eef0f3'/>",
                 f"<text x='{left - 8}' y='{y + 4:.1f}' font-size='11' text-anchor='end' fill='#5b6472'>{v:.1f}</text>"]
    for gi, k in enumerate(keys):
        gx = left + gi * gw
        body.append(f"<text x='{gx + gw / 2:.1f}' y='{bottom + 22}' font-size='13' text-anchor='middle' fill='#1d2430'>{k.split('_')[0]}</text>")
        for ai, a in enumerate(outcomes):
            v = outcomes[a][k]
            h = (bottom - top) * v / vmax
            x = gx + bw * (ai + 0.5)
            body += [f"<rect x='{x:.1f}' y='{bottom - h:.1f}' width='{bw * 0.86:.1f}' height='{h:.1f}' rx='3' fill='{COLORS[a]}'/>",
                     f"<text x='{x + bw * 0.43:.1f}' y='{bottom - h - 6:.1f}' font-size='11' text-anchor='middle' fill='#1d2430'>{v:.1f}</text>"]
    lx = left
    for a in outcomes:
        body += [f"<rect x='{lx}' y='{H - 24}' width='12' height='12' rx='2' fill='{COLORS[a]}'/>",
                 f"<text x='{lx + 18}' y='{H - 14}' font-size='12' fill='#1d2430'>{NAMES[a]}</text>"]
        lx += 200
    return svg(W, H, body, "Checkout latency by percentile")


def cut_scores(cuts: list[dict]) -> str:
    """Each boundary's deployment score against the bands, coloured by build."""
    W, row, left, top = 760, 34, 260, 76
    H = top + row * len(cuts) + 60
    span = W - left - 60
    x = lambda v: left + span * v
    body = ["<text x='24' y='34' font-size='20' font-weight='600' fill='#1d2430'>Fulcrum score per boundary</text>",
            "<text x='24' y='54' font-size='13' fill='#5b6472'>deployment score (E + S + 1 - L) / 3 with the default bands</text>",
            f"<rect x='{x(0):.1f}' y='{top - 8}' width='{x(0.4) - x(0):.1f}' height='{row * len(cuts) + 8}' fill='#fbe9e5'/>",
            f"<rect x='{x(0.4):.1f}' y='{top - 8}' width='{x(0.7) - x(0.4):.1f}' height='{row * len(cuts) + 8}' fill='#fdf5dc'/>",
            f"<rect x='{x(0.7):.1f}' y='{top - 8}' width='{x(1.0) - x(0.7):.1f}' height='{row * len(cuts) + 8}' fill='#e4f3ea'/>"]
    for i, c in enumerate(sorted(cuts, key=lambda c: c["score"])):
        y = top + i * row
        body += [f"<text x='{left - 10}' y='{y + 16}' font-size='12.5' text-anchor='end' fill='#1d2430'>{escape(c['cut'])}</text>",
                 f"<rect x='{left}' y='{y + 4}' width='{x(c['score']) - left:.1f}' height='16' rx='3' fill='{COLORS[c['arch']]}'/>",
                 f"<text x='{x(c['score']) + 6:.1f}' y='{y + 17}' font-size='12' font-weight='600' fill='#1d2430'>{c['score']:.2f}</text>"]
    yb = top + row * len(cuts) + 18
    for v, lab in ((0.2, "distributed monolith"), (0.55, "at risk"), (0.85, "optimal")):
        body.append(f"<text x='{x(v):.1f}' y='{yb}' font-size='12' text-anchor='middle' fill='#5b6472'>{lab}</text>")
    for v in (0, 0.4, 0.7, 1.0):
        body.append(f"<text x='{x(v):.1f}' y='{yb + 18}' font-size='11' text-anchor='middle' fill='#5b6472'>{v:g}</text>")
    return svg(W, H, body, "Fulcrum score per boundary")


def signals(cuts: list[dict]) -> str:
    """E, S, 1-L side by side per boundary (the weakest bar names the fix)."""
    W, row, left, top = 760, 40, 260, 86
    H = top + row * len(cuts) + 40
    cw = (W - left - 40) / 3
    body = ["<text x='24' y='34' font-size='20' font-weight='600' fill='#1d2430'>The three signals per boundary</text>",
            "<text x='24' y='54' font-size='13' fill='#5b6472'>E efficiency, S change independence, 1 - L low coupling load; each 0 to 1</text>"]
    for j, lab in enumerate(("E", "S", "1 - L")):
        body.append(f"<text x='{left + cw * j + 4:.1f}' y='{top - 12}' font-size='13' font-weight='600' fill='#1d2430'>{lab}</text>")
    for i, c in enumerate(cuts):
        y = top + i * row
        vals = (c["E"], 1.0 if c["S"] is None else c["S"], 1.0 - c["L"])
        body.append(f"<text x='{left - 10}' y='{y + 18}' font-size='12.5' text-anchor='end' fill='#1d2430'>{escape(c['cut'])}</text>")
        for j, v in enumerate(vals):
            bx = left + cw * j
            body += [f"<rect x='{bx:.1f}' y='{y + 6}' width='{cw - 16:.1f}' height='18' rx='3' fill='#eef0f3'/>",
                     f"<rect x='{bx:.1f}' y='{y + 6}' width='{max(1.5, (cw - 16) * v):.1f}' height='18' rx='3' fill='{COLORS[c['arch']]}'/>",
                     f"<text x='{bx + cw - 12:.1f}' y='{y + 20}' font-size='11' text-anchor='end' fill='#1d2430'>{v:.2f}</text>"]
    return svg(W, H, body, "The three signals per boundary")


def change_spread(sets: list[dict]) -> str:
    """Modules each feature had to touch, per build (the raw material of S)."""
    W, H, left, bottom, top = 760, 380, 60, 300, 80
    prefix = {"monolith": "01-", "distributed-monolith": "02-", "microservices": "03-"}
    counts = {a: [sum(1 for m in cs["modules"] if m.startswith(p)) for cs in sets] for a, p in prefix.items()}
    vmax = max(max(v) for v in counts.values()) or 1
    gw = (W - left - 30) / max(1, len(sets))
    bw = gw / 4
    body = ["<text x='24' y='34' font-size='20' font-weight='600' fill='#1d2430'>Deployables that change per feature</text>",
            "<text x='24' y='54' font-size='13' fill='#5b6472'>same seven features in every build; a shared-library change redeploys every service that uses it</text>",
            f"<line x1='{left}' y1='{bottom}' x2='{W - 20}' y2='{bottom}' stroke='#c9ced6'/>"]
    for t in range(vmax + 1):
        y = bottom - (bottom - top) * t / vmax
        body += [f"<line x1='{left}' y1='{y:.1f}' x2='{W - 20}' y2='{y:.1f}' stroke='#eef0f3'/>",
                 f"<text x='{left - 8}' y='{y + 4:.1f}' font-size='11' text-anchor='end' fill='#5b6472'>{t}</text>"]
    for i, cs in enumerate(sets):
        gx = left + i * gw
        body.append(f"<text x='{gx + gw / 2:.1f}' y='{bottom + 18}' font-size='11' text-anchor='middle' fill='#1d2430'>{escape(cs['name'][:3])}</text>")
        for j, a in enumerate(prefix):
            v = counts[a][i]
            h = (bottom - top) * v / vmax
            x = gx + bw * (j + 0.5)
            body.append(f"<rect x='{x:.1f}' y='{bottom - h:.1f}' width='{bw * 0.86:.1f}' height='{h:.1f}' rx='2' fill='{COLORS[a]}'/>")
    lx = left
    for a in prefix:
        body += [f"<rect x='{lx}' y='{H - 30}' width='12' height='12' rx='2' fill='{COLORS[a]}'/>",
                 f"<text x='{lx + 18}' y='{H - 20}' font-size='12' fill='#1d2430'>{NAMES[a]}</text>"]
        lx += 200
    return svg(W, H, body, "Modules touched per feature")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", default=os.path.join(ROOT, "results", "summary.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "article", "img"))
    ap.add_argument("--tag", default="local")
    args = ap.parse_args()
    with open(args.summary, encoding="utf-8") as f:
        s = json.load(f)
    os.makedirs(args.out, exist_ok=True)
    o = s["outcomes"]
    charts = {
        "latency": grouped_latency(o),
        "throughput": bar_chart("Throughput", "checkouts per second, higher is better",
                                {a: o[a]["throughput_rps"] for a in o}, fmt="{:.0f}"),
        "cpu": bar_chart("CPU per checkout", "milliseconds of CPU across all processes, lower is better",
                         {a: o[a]["cpu_ms_per_checkout"] for a in o}),
        "calls": bar_chart("Remote calls per checkout", "network calls one checkout needs, lower is better",
                           {a: o[a]["remote_calls_per_checkout"] for a in o}, fmt="{:.0f}"),
        "blast": bar_chart("Blast radius", "share of checkouts that fail while one service is down, lower is better",
                           {a: o[a]["blast_radius"] for a in o}, fmt="{:.0%}",
                           note="Monolith has no separate service to stop, so its value is 0 by definition."),
        "cost": bar_chart("Compute cost per million checkouts", "USD of CPU time across all processes (c6i on-demand rate), lower is better",
                          {a: o[a]["usd_per_million_checkouts"] for a in o}, fmt="${:.2f}"),
        "wasted": bar_chart("Distributed-monolith cost: wasted wait", "ms per checkout spent waiting on network beyond the callee's work",
                            {a: o[a]["dmc_wasted_ms_per_checkout"] for a in o}, fmt="{:.1f} ms"),
        "scores": cut_scores(s["cuts"]),
        "signals": signals(s["cuts"]),
        "changes": change_spread(s["changesets"]),
    }
    for name, text in charts.items():
        path = os.path.join(args.out, f"{args.tag}-{name}.svg")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        print("wrote", os.path.relpath(path, ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
