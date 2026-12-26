"""Publish the ShopCore tutorials and the deck into a GitHub Pages folder as static HTML.

  python tools/publish_pages.py --site <path-to>/fulcrum-rxy/docs [--folder shopcore]

Writes <site>/<folder>/:
  index.html                 landing page: what the proof is, links to everything below
  tutorial.html              the full article (article/ARTICLE.md, rendered by pandoc)
  ai-agents.html             the AI agents, LLM and MCP tutorial (agentic/README.md)
  aws.html                   running the proof on AWS (aws/README.md)
  deck.html                  the deck, viewable in the browser (deck/fulcrum-deck.html)
  Fulcrum-RVx-Research-Proof-AI.pdf   the deck as a PDF
  img/                       every image the pages use
Re-run it after regenerating the article or deck. Nothing is committed or pushed.
"""
from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "https://github.com/vaquarkhan/fulcrum-rxy"
COPY = ("&copy; 2026 Viquar Khan. All rights reserved. US Copyright registration via the Electronic Copyright Office (ECO), "
        "service request 1-15279518201.")
CSS = """
:root{--blue:#33518a;--blue2:#4364a8;--green:#2f6b2f;--amber:#b8860b;--red:#96393a;
--bg:#f5f7fb;--card:#ffffff;--ink:#1c2333;--muted:#5b6472;--line:#e2e8f2}
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;background:var(--bg);color:var(--ink);line-height:1.6}
nav{background:var(--card);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:5}
nav .wrap{display:flex;justify-content:space-between;align-items:center;max-width:1100px;margin:0 auto;padding:12px 20px;flex-wrap:wrap;gap:8px}
.brand{font-weight:800;color:var(--blue)} .brand span{color:var(--muted);font-weight:600}
.navlinks{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px}
.navlinks a{color:var(--ink);text-decoration:none;font-weight:600;font-size:15px;white-space:nowrap}
.navlinks a.cta{background:var(--blue);color:#fff;padding:7px 14px;border-radius:8px}
main{max-width:1000px;margin:0 auto;padding:28px 20px 60px}
article{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:28px 34px}
h1{color:var(--blue);line-height:1.2} h2{color:var(--blue);border-bottom:2px solid var(--line);padding-bottom:6px;margin-top:2.2em}
h3{color:var(--ink);margin-top:1.6em}
a{color:var(--blue2)} img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:10px;background:#fff;margin:10px 0}
table{border-collapse:collapse;width:100%;margin:14px 0;font-size:15px;display:block;overflow-x:auto}
th{background:#eef2f8;text-align:left} th,td{border:1px solid var(--line);padding:7px 10px;vertical-align:top}
code{background:#eef2f8;padding:1px 5px;border-radius:4px;font-size:.92em}
pre{background:#1c2333;color:#e6e9ef;padding:14px 16px;border-radius:10px;overflow-x:auto} pre code{background:none;color:inherit;padding:0}
blockquote{border-left:5px solid var(--blue);margin:14px 0;padding:6px 16px;background:#f3f6fb;color:#2b3446}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px;margin:20px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}
.card h3{margin-top:0;color:var(--blue)} .card a.btn{display:inline-block;margin-top:8px;background:var(--blue);color:#fff;padding:8px 14px;border-radius:8px;text-decoration:none;font-weight:700}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:18px 0}
.stat{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px}
.stat b{display:block;font-size:28px;color:var(--blue)} .stat span{color:var(--muted);font-size:14px}
.deckframe{width:100%;aspect-ratio:16/9;border:1px solid var(--line);border-radius:12px;background:#fff}
footer{max-width:1000px;margin:0 auto;padding:0 20px 40px;color:var(--muted);font-size:13px}
"""


def page(title, body, active=""):
    links = [("index.html", "Overview"), ("../article.html", "Article"), ("tutorial.html", "Tutorial"),
             ("ai-agents.html", "AI agents and MCP"), ("aws.html", "AWS"), ("deck.html", "Deck"),
             ("../index.html", "Fulcrum home")]
    nav = "".join(f'<a href="{h}">{t}</a>' for h, t in links)
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{html.escape(title)}</title><meta name='description' content='Fulcrum and the RVx Index: a reproducible proof on one shop built three ways.'>"
            f"<style>{CSS}</style></head><body><nav><div class='wrap'><div class='brand'>Fulcrum <span>- ShopCore proof</span></div>"
            f"<div class='navlinks'>{nav}<a class='cta' href='../calculator.html'>Open calculator</a></div></div></nav>"
            f"<main>{body}</main><footer>{COPY}</footer></body></html>")


def md_to_html(md_path, img_prefix_from, img_prefix_to, repo_prefix):
    text = open(md_path, encoding="utf-8").read()
    # image paths relative to the published folder
    if img_prefix_from:
        text = text.replace(f"]({img_prefix_from}", f"]({img_prefix_to}")
    # links to repository files become links to the source on GitHub
    text = re.sub(r"\]\((?!https?://|#|img/|mailto:)([^)\s]+)\)", lambda m: f"]({repo_prefix}{m.group(1)})", text)
    r = subprocess.run(["pandoc", "--from", "gfm", "--to", "html5", "--no-highlight", "--wrap=none"],
                       input=text, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise SystemExit(r.stderr)
    return r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True, help="the GitHub Pages folder, e.g. fulcrum-rxy/docs")
    ap.add_argument("--folder", default="shopcore")
    a = ap.parse_args()
    out = os.path.join(a.site, a.folder)
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "img"))
    # images: article figures + diagrams + paper figures
    src_img = os.path.join(ROOT, "article", "img")
    for dp, _, files in os.walk(src_img):
        for fn in files:
            if fn.endswith(".src.svg"):
                continue
            rel = os.path.relpath(os.path.join(dp, fn), src_img)
            dst = os.path.join(out, "img", rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(dp, fn), dst)
    src_tree = REPO + "/tree/main/code/shopcore/"
    tut = md_to_html(os.path.join(ROOT, "article", "ARTICLE.md"), None, None, src_tree)
    open(os.path.join(out, "tutorial.html"), "w", encoding="utf-8").write(page("ShopCore tutorial: Fulcrum on one shop built three ways", f"<article>{tut}</article>"))
    ai = md_to_html(os.path.join(ROOT, "agentic", "README.md"), None, None, src_tree + "agentic/")
    open(os.path.join(out, "ai-agents.html"), "w", encoding="utf-8").write(page("Fulcrum for AI agents, LLMs and MCP", f"<article>{ai}</article>"))
    aw = md_to_html(os.path.join(ROOT, "aws", "README.md"), None, None, src_tree + "aws/")
    open(os.path.join(out, "aws.html"), "w", encoding="utf-8").write(page("Running the ShopCore proof on AWS", f"<article>{aw}</article>"))
    # deck
    shutil.copy2(os.path.join(ROOT, "deck", "fulcrum-deck.html"), os.path.join(out, "deck-slides.html"))
    pdf = os.path.join(ROOT, "deck", "Fulcrum-RVx-Research-Proof-AI.pdf")
    shutil.copy2(pdf, os.path.join(out, os.path.basename(pdf)))
    npages = open(os.path.join(ROOT, "deck", "fulcrum-deck.html"), encoding="utf-8").read().count("<section class='page")
    deck = (f"<h1>The deck</h1><p>{npages} pages: the research, the system and its design mistakes, every calculation, the proof, "
            f"the benefits, and Fulcrum for AI agents.</p><p><a class='btn' href='{os.path.basename(pdf)}'>Download the PDF</a> &nbsp; "
            f"<a href='deck-slides.html'>Open the slides full screen</a></p>"
            f"<iframe class='deckframe' src='{os.path.basename(pdf)}' title='Fulcrum RVx deck'></iframe>")
    open(os.path.join(out, "deck.html"), "w", encoding="utf-8").write(page("Fulcrum RVx deck", deck.replace("class='btn'", "class='btn' style='background:var(--blue);color:#fff;padding:8px 14px;border-radius:8px;text-decoration:none;font-weight:700'")))
    # landing page from the measured summary
    import json
    S = json.load(open(os.path.join(ROOT, "results", "summary.json"), encoding="utf-8"))
    D, O = S["derived"], S["outcomes"]
    stats = [(f"{D['p95_dm_over_ms']:.1f}x", "faster p95 checkout, microservices vs distributed monolith"),
             (f"{D['cpu_dm_over_ms']:.1f}x", "less CPU per checkout"),
             (f"{O['distributed-monolith']['remote_calls_per_checkout']:.0f} &rarr; {O['microservices']['remote_calls_per_checkout']:.0f}", "blocking calls per checkout"),
             (f"{O['distributed-monolith']['blast_radius']:.0%} &rarr; {O['microservices']['blast_radius']:.0%}", "checkouts lost while one process is down"),
             (f"{S['auc']['deployment score']:.2f}", "rank AUC of the Fulcrum score as built; below counting calls with the shared-library rules off")]
    st = "".join(f"<div class='stat'><b>{v}</b><span>{l}</span></div>" for v, l in stats)
    cards = [("Tutorial", "The full write-up: the research first, then the system and its design mistakes, every calculation with the run's own numbers, the proof, costs on a single server, containers and serverless, and the pattern playbook.", "tutorial.html", "Read the tutorial"),
             ("AI agents, LLMs and MCP", "RVx-A on four MCP tool surfaces: a working harness for an LLM agent on Amazon Bedrock, with verified commits and adaptive tool surfacing. Structural terms measured; model run pending.", "ai-agents.html", "Read the AI tutorial"),
             ("Run it on AWS", "Terraform for one short-lived runner: no inbound access, least privilege, encrypted and temporary storage, a hard stop on cost.", "aws.html", "AWS guide"),
             ("The deck", "The full deck for sharing: the research, the math, the proof and the benefits.", "deck.html", "Open the deck"),
             ("Score your own system", "Measure E, S and L from your traces, history and code, then score them in the calculator.", "../calculator.html", "Open the calculator"),
             ("Learn the ideas", "The immersive lab teaches the RVx score, Khan's Law, the Fulcrum loop and more.", "../lab.html", "Enter the lab")]
    cd = "".join(f"<div class='card'><h3>{t}</h3><p>{d}</p><a class='btn' href='{h}'>{b}</a></div>" for t, d, h, b in cards)
    landing = (f"<h1>Is your microservice a distributed monolith? We built one, and measured it.</h1>"
               f"<p>One order platform, ShopCore, built three ways with the same features, data and load: a monolith, a distributed monolith and "
               f"microservices. Fulcrum's three signals score every service boundary from traces, change history and code.</p>"
               f"<div class='stats'>{st}</div><div class='cards'>{cd}</div>"
               f"<h2>Read more</h2><ul><li>The paper: <a href='https://zenodo.org/records/23284522'>Fulcrum: Quantitative, Governed Granularity for Microservice Boundaries with the RVx Index</a></li>"
               f"<li>The free book, <i>Microservices Recipes</i>: <a href='https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/'>read online</a>, "
               f"<a href='https://github.com/vaquarkhan/microservices-recipes-a-free-gitbook'>source on GitHub</a></li>"
               f"<li>Code: <a href='{REPO}'>github.com/vaquarkhan/fulcrum-rxy</a></li></ul>"
               "<h2>The book</h2><div class='cards'><div class='card'><a href='https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/'><img src='img/book/cover.png' alt='Microservices Recipes cover' style='max-height:420px'></a><p><a href='https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/'>Read the book online</a><br><a href='https://github.com/vaquarkhan/microservices-recipes-a-free-gitbook'>Book source on GitHub</a></p></div>"
               "<div class='card'><h3>Microservices Recipes: The Architect's Field Guide</h3><p>The free book this research grew from. "
               "Fulcrum is its Adaptive Granularity Governance chapter.</p><a class='btn' href='https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/'>Read the book</a></div></div>"
               "<h2>Learn more</h2><p>Questions, collaboration or data to share? Message me on <a href='https://www.linkedin.com/in/vaquar-khan-b695577/'>LinkedIn</a>. "
               "Mentorship: <a href='https://adplist.org/mentors/vaquar-khan'>ADPList</a>. Research record: <a href='https://orcid.org/0009-0008-3592-4162'>ORCID</a>.</p>"
               "<p>To cite this work, see the end of the <a href='tutorial.html#how-to-cite-this-work'>tutorial</a>.</p>")
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page("Fulcrum ShopCore proof", landing))
    n = sum(len(f) for _, _, f in os.walk(out))
    size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(out) for f in fs)
    print(f"published {n} files ({size / 1e6:.1f} MB) to {out}")


if __name__ == "__main__":
    main()
