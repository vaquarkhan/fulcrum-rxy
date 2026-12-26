"""Recolour the diagrams and charts in a dark, coloured theme that matches the deck.

Reads the light SVGs the generators write (tools/draw_*.py, harness/charts.py) and writes the themed
versions in place, keeping a copy of each light original as <name>.light.svg.
  diagrams  dark navy background, light text, each build in its own colour:
            monolith blue, distributed monolith red, microservices green, method purple;
            boxes get a tinted fill in their build's colour.
  charts    dark navy background, light text and grid, brighter bar colours.
Run after the generators: python tools/theme_dark.py
"""
from __future__ import annotations

import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "article", "img")
BG, INK, MUTED, LINE = "#0F172A", "#E2E8F0", "#94A3B8", "#CBD5E1"
ACCENT = {"blue": ("#60A5FA", "#13294B"), "red": ("#F87171", "#3B1720"), "green": ("#34D399", "#0E3329"),
          "purple": ("#A78BFA", "#251C47")}
DIAGRAMS = {"monolith-checkout": "blue", "dm-checkout": "red", "ms-checkout": "green", "method": "purple", "architecture": None}


def accent_for(name, x):
    if DIAGRAMS[name]:
        return ACCENT[DIAGRAMS[name]]
    return ACCENT["blue"] if x < 352 else (ACCENT["red"] if x < 840 else ACCENT["green"])  # architecture: three columns


def theme_diagram(name, svg):
    def rect(m):
        tag = m.group(0)
        x = float(re.search(r'x="([\d.]+)"', tag).group(1)) if 'x="' in tag else 0
        stroke, fill = accent_for(name, x)
        if 'width="1280"' in tag and 'x="' not in tag:
            return tag.replace('fill="#FFFFFF"', f'fill="{BG}"')
        if 'fill="#FFFFFF"' in tag:                      # label masks
            return tag.replace('fill="#FFFFFF"', f'fill="{BG}"')
        if 'stroke-dasharray' in tag:                   # group borders
            return re.sub(r'stroke="#[0-9A-Fa-f]{6}"', f'stroke="{stroke}"', tag)
        tag = tag.replace('fill="none"', f'fill="{fill}"')
        return re.sub(r'stroke="#[0-9A-Fa-f]{6}"', f'stroke="{stroke}"', tag).replace('stroke-width="1"', 'stroke-width="1.5"')
    svg = re.sub(r"<rect [^>]*/>", rect, svg)
    svg = (svg.replace("fill: #232F3E", f"fill: {INK}").replace("fill: #5F6B7A", f"fill: {MUTED}")
              .replace("stroke: #232F3E", f"stroke: {LINE}").replace('stroke="#232F3E"', f'stroke="{LINE}"')
              .replace('fill="#B5452F"', 'fill="#FCA5A5"').replace('fill="#2E7D5B"', 'fill="#86EFAC"'))
    return svg


def theme_chart(svg):
    return (svg.replace("fill='#ffffff'", f"fill='{BG}'").replace('fill="#ffffff"', f'fill="{BG}"')
               .replace("#1d2430", INK).replace("#5b6472", MUTED).replace("#eef0f3", "#1E293B").replace("#c9ced6", "#334155")
               .replace("#B5452F", "#F87171").replace("#2E7D5B", "#34D399").replace("#4C6A92", "#60A5FA")
               .replace("#fbe9e5", "#3B1720").replace("#fdf5dc", "#3A2E0B").replace("#e4f3ea", "#0E3329"))


def run():
    n = 0
    for path in glob.glob(os.path.join(IMG, "*.svg")):
        base = os.path.basename(path)[:-4]
        if base.endswith(".light") or base.endswith(".src"):
            continue
        svg = open(path, encoding="utf-8").read()
        if BG in svg:                                   # already themed: start again from the light copy
            light = os.path.join(IMG, base + ".light.svg")
            if not os.path.exists(light):
                continue
            svg = open(light, encoding="utf-8").read()
        else:
            open(os.path.join(IMG, base + ".light.svg"), "w", encoding="utf-8", newline="\n").write(svg)
        if base in DIAGRAMS:
            out = theme_diagram(base, svg)
        elif base.startswith(("local-", "hop1000-")):
            out = theme_chart(svg)
        else:
            continue
        open(path, "w", encoding="utf-8", newline="\n").write(out)
        n += 1
    print(f"themed {n} images")


if __name__ == "__main__":
    run()
