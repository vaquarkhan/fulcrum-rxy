"""Fill article/ARTICLE.template.md with numbers from the run summaries -> article/ARTICLE.md.

Tokens: {{local.outcomes.microservices.p95_ms}}, {{local.auc.deployment score|.3f}}, {{aws.derived.p95_dm_over_ms}}.
'local' = results/summary.json, 'hop' = results/summary-hop1000.json, 'aws' = results/aws/summary.json, 'calc' = results/worked.json.
A source that does not exist renders its tokens as "(pending)". A missing KEY in an existing
source stops the script, so the article can never quote a number the data does not contain.
Format suffixes: |.1f |.0f |pct (0.42 -> 42%) |x (2.4 -> 2.4x)
Usage: python harness/write_article.py
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = {"local": os.path.join(ROOT, "results", "summary.json"),
           "hop": os.path.join(ROOT, "results", "summary-hop1000.json"),
           "aws": os.path.join(ROOT, "results", "aws", "summary.json"),
           "calc": os.path.join(ROOT, "results", "worked.json"),
           "khan": os.path.join(ROOT, "results", "khan_family.json"),
           "deploy": os.path.join(ROOT, "results", "deploy_cost.json"),
           "robust": os.path.join(ROOT, "results", "robustness.json"),
           "env": os.path.join(ROOT, "results", "environment.json"),
           "agent": os.path.join(ROOT, "results", "agentic", "summary.json"),
           "base": os.path.join(ROOT, "results", "baselines.json"),
           "open": os.path.join(ROOT, "results", "openloop", "summary.json")}
TOKEN = re.compile(r"\{\{(local|hop|aws|calc|khan|deploy|robust|env|agent|base|open)\.([^}|]+)(?:\|([^}]+))?\}\}")


def lookup(data, path):
    cur = data
    for part in path.split("."):
        if isinstance(cur, list):
            cur = next(c for c in cur if part in (c.get("id"), c.get("cut"), c.get("name")))
        else:
            cur = cur[part]
    return cur


def render(v, fmt):
    if fmt == "pct":
        return f"{v:.0%}"
    if fmt == "x":
        return f"{v:.1f}x"
    if fmt:
        return format(v, fmt)
    if isinstance(v, bool):
        return "PASS" if v else "FAIL"
    return str(v)


def main() -> int:
    data = {}
    for k, p in SOURCES.items():
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                data[k] = json.load(f)
    with open(os.path.join(ROOT, "article", "ARTICLE.template.md"), encoding="utf-8") as f:
        text = f.read()
    missing = []

    def sub(m):
        src, path, fmt = m.groups()
        if src not in data:
            return "(pending)"
        try:
            return render(lookup(data[src], path), fmt)
        except (KeyError, StopIteration, TypeError, ValueError):
            missing.append(m.group(0))
            return m.group(0)

    out = TOKEN.sub(sub, text)
    if missing:
        print("missing keys:", *missing, sep="\n  ")
        return 1
    with open(os.path.join(ROOT, "article", "ARTICLE.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    print("wrote article/ARTICLE.md using", ", ".join(sorted(data)) or "no data")
    return 0


if __name__ == "__main__":
    sys.exit(main())
