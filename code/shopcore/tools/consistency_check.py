"""Final consistency check of the deck and article text against the data. Exit 1 on any problem.

Checks every error class raised in the review rounds: stale numbers, wrong counts, overclaims,
outdated citation wording, dashes, and unresolved tokens.
Usage: python tools/consistency_check.py
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda p: json.load(open(os.path.join(ROOT, "results", p), encoding="utf-8"))
S, RB, BL = R("summary.json"), R("robustness.json"), R("baselines.json")
deck = open(os.path.join(ROOT, "deck", "fulcrum-deck.html"), encoding="utf-8").read()
deck = re.sub(r"<img[^>]*>|<style>.*?</style>|<script>.*?</script>", "", deck, flags=re.S)
deck = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", deck)).split())
art = " ".join(open(os.path.join(ROOT, "article", "ARTICLE.md"), encoding="utf-8").read().split())
problems = []


def must_not(text, name, patterns):
    for pat, why in patterns:
        for m in re.finditer(pat, text):
            problems.append(f"{name}: '{text[max(0, m.start() - 50): m.end() + 50]}' :: {why}")


def must(text, name, needles):
    for n in needles:
        if n not in text:
            problems.append(f"{name}: missing '{n}'")


dmc = f"{S['outcomes']['distributed-monolith']['dmc_wasted_ms_per_checkout']:.1f}"
bad = [
    (r"187\.4", "stale double-counted wasted wait (now " + dmc + " ms)"),
    (r"72\.6%", "CPU saving is 72.7%"),
    (r"\b13 deployables|13 separately deployed", "build 02 has 14 deployables"),
    (r"H1 and H2 missed by 2|RVx[^.;]{0,40}missed by 2 of 105", "RVx misordered 6 and tied 24; only the score missed by 2"),
    (r"Twilio Segment", "the post was Segment's own (now part of Twilio)"),
    (r"DevClass, May 2023", "Prime Video post is March 2023"),
    (r"through a real MCP server", "agentic run has not happened"),
    (r"\bprove[sd]? that\b|\bproven\b", "overclaim"),
    (r"not tested here|not-tested", "agentic items are 'harness ready' now"),
    (r"[\u2013\u2014]", "em or en dash"),
    (r"\(pending\)|\{\{", "unresolved token"),
    (r"(?<![\w.])\d{12}(?![\w.])", "possible account id"),
]
must_not(deck, "deck", bad)
must_not(art, "article", bad)
for name, text in (("deck", deck.lower()), ("article", art.lower())):
    must(text, name, [f"{RB['both_removed']['score_auc']:.3f}", f"{S['auc']['baseline: -calls per checkout']:.3f}",
                      "1-15279518201", "microservices-recipes-a-free-gitbook", "linkedin.com/in/vaquar-khan-b695577",
                      "disclaimer", "cite this"])
if "misordered 6" not in deck and f"{BL['Fulcrum RVx (as built)']['misordered']} misordered" not in deck:
    problems.append("deck: RVx pair counts not stated")
print("\n".join(problems) if problems else "no problems found")
print(f"problems: {len(problems)}")
sys.exit(1 if problems else 0)
