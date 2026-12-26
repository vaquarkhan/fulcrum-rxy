"""Publish the ShopCore article as a readable GitHub Pages page.

  python tools/publish_article.py --site ../../docs
"""
from __future__ import annotations

import argparse
import html
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def md_to_html(md_path: str) -> str:
    text = open(md_path, encoding="utf-8").read()
    # Pages serves article images from docs/shopcore/img
    text = text.replace("](img/", "](shopcore/img/")
    result = subprocess.run(
        ["pandoc", "--from", "gfm", "--to", "html5", "--no-highlight", "--wrap=none"],
        input=text,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if result.returncode != 0:
        raise SystemExit(result.stderr)
    body = result.stdout
    body = body.replace('src="img/', 'src="shopcore/img/')
    return body


def toc_from(body: str) -> str:
    items = []
    for match in re.finditer(r'<h2 id="([^"]+)">(.*?)</h2>', body, flags=re.S):
        hid, title = match.group(1), match.group(2)
        title = re.sub(r"<[^>]+>", "", title)
        items.append(f'<a class="toc-h2" href="#{html.escape(hid)}">{title}</a>')
    return "\n".join(items)


CSS = r"""
:root{--blue:#33518a;--blue2:#4364a8;--green:#2f6b2f;--bg:#f4f6fb;--card:#fff;--ink:#1c2333;--muted:#5b6472;--line:#e2e8f2;--soft:#eef2f9}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;font-family:Georgia,"Times New Roman",serif;background:var(--bg);color:var(--ink);line-height:1.7}
a{color:var(--blue2)}
.sans,nav, .hero, .toc, .stats, footer, .kicker, .byline, .actions{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif}
.wrap{width:100%;max-width:1180px;margin:0 auto;padding:0 22px}
.layout>*{min-width:0}
nav{position:sticky;top:0;z-index:50;background:rgba(255,255,255,.94);backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
nav .wrap{display:flex;align-items:center;justify-content:space-between;min-height:60px;flex-wrap:wrap;gap:8px;padding:8px 22px}
.brand{font-weight:800;font-size:18px;color:var(--blue);text-decoration:none}
.brand span{color:var(--ink)}
.navlinks{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px}
.navlinks a{font-size:14px;font-weight:600;color:var(--muted);text-decoration:none;white-space:nowrap}
.navlinks a:hover,.navlinks a.active{color:var(--blue)}
.navlinks .cta{background:var(--blue);color:#fff;padding:8px 14px;border-radius:8px}
.progress{position:fixed;top:0;left:0;height:3px;background:#7fd1a6;width:0;z-index:60}
.hero{background:linear-gradient(135deg,#243c68 0%,#33518a 55%,#3f68b0 100%);color:#fff;padding:46px 0 38px}
.kicker{display:inline-block;background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.24);padding:5px 12px;border-radius:999px;font-size:12px;font-weight:700;letter-spacing:.04em;text-transform:uppercase}
.hero h1{font-family:Georgia,"Times New Roman",serif;font-size:40px;line-height:1.18;margin:14px 0 10px;max-width:860px}
.byline{opacity:.9;margin:0 0 18px}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:8px}
.stat{background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.18);border-radius:12px;padding:12px 14px}
.stat b{display:block;font-size:24px;line-height:1.1}
.stat span{display:block;font-size:13px;opacity:.86;margin-top:4px}
.actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:18px}
.actions a{display:inline-block;padding:9px 14px;border-radius:8px;font-weight:700;text-decoration:none}
.actions .btn{background:#fff;color:var(--blue)}
.actions .ghost{border:1px solid rgba(255,255,255,.55);color:#fff}
.layout{display:grid;grid-template-columns:250px minmax(0,1fr);gap:28px;padding:28px 0 60px}
.toc{position:sticky;top:76px;align-self:start;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;max-height:calc(100vh - 96px);overflow:auto;min-width:0}
.toc strong{display:block;margin-bottom:10px;color:var(--blue);font-size:13px;letter-spacing:.06em;text-transform:uppercase}
.toc a{display:block;color:var(--muted);text-decoration:none;padding:5px 0;font-size:13px;line-height:1.35}
.toc a:hover{color:var(--blue)}
.toc .toc-h3{padding-left:12px;font-size:12.5px}
article{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:34px 40px 48px;box-shadow:0 10px 30px rgba(30,45,80,.06);min-width:0;max-width:100%;overflow-wrap:anywhere}
article h1{display:none}
article h2{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:var(--blue);font-size:26px;line-height:1.25;margin:2.1em 0 .6em;padding-bottom:8px;border-bottom:2px solid var(--line)}
article h3{font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:var(--ink);font-size:19px;margin:1.5em 0 .45em}
article p, article li{font-size:18px}
article img{display:block;width:100%;max-width:100%;height:auto;border:1px solid var(--line);border-radius:12px;background:#fff;margin:16px 0}
article pre,article table{max-width:100%}
article table{border-collapse:collapse;width:100%;margin:16px 0;font-size:14.5px;font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;display:block;overflow-x:auto}
article th{background:var(--soft);text-align:left}
article th, article td{border:1px solid var(--line);padding:8px 10px;vertical-align:top}
article code{font-family:ui-monospace,Consolas,monospace;background:var(--soft);padding:1px 5px;border-radius:4px;font-size:.9em}
article pre{background:#1c2333;color:#e6e9ef;padding:14px 16px;border-radius:10px;overflow-x:auto}
article pre code{background:none;color:inherit;padding:0}
article blockquote{border-left:5px solid var(--blue);margin:16px 0;padding:8px 16px;background:var(--soft);color:#2b3446}
.related{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:28px}
.related a{display:block;background:var(--soft);border:1px solid var(--line);border-radius:12px;padding:14px;text-decoration:none;color:var(--ink);font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif}
.related b{display:block;color:var(--blue);margin-bottom:4px}
footer{border-top:1px solid var(--line);padding:24px 0;color:var(--muted);font-size:13px;background:#fff}
@media(max-width:920px){
  .layout{grid-template-columns:1fr}
  .toc{position:static;max-height:240px}
  .stats,.related{grid-template-columns:1fr 1fr}
  .hero h1{font-size:30px}
  article{padding:22px 18px 32px}
  article p, article li{font-size:16.5px}
}
@media(max-width:620px){.stats,.related{grid-template-columns:1fr}}
"""

JS = r"""
const bar=document.getElementById('progress');
const links=[...document.querySelectorAll('.toc a')];
const heads=links.map(a=>document.querySelector(a.getAttribute('href'))).filter(Boolean);
function onScroll(){
  const h=document.documentElement;
  const max=h.scrollHeight-h.clientHeight;
  bar.style.width=(max>0?(h.scrollTop/max)*100:0)+'%';
  let current=heads[0];
  for(const el of heads){ if(el.getBoundingClientRect().top<120) current=el; }
  links.forEach(a=>a.style.color='');
  if(current){
    const active=document.querySelector('.toc a[href="#'+current.id+'"]');
    if(active) active.style.color='#33518a';
  }
}
document.addEventListener('scroll', onScroll, {passive:true});
onScroll();
"""


def page(body: str, toc: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ShopCore article: we built the same shop three times</title>
<meta name="description" content="The ShopCore article: one order platform built as a monolith, a distributed monolith, and microservices, then scored with Fulcrum and the RVx Index.">
<link rel="canonical" href="https://vaquarkhan.github.io/fulcrum-rxy/article.html">
<style>{CSS}</style>
</head>
<body>
<div class="progress" id="progress"></div>
<nav><div class="wrap">
  <a class="brand" href="index.html">Fulcrum <span> -  RVx</span></a>
  <div class="navlinks">
    <a href="index.html">Home</a>
    <a class="active" href="article.html">Article</a>
    <a href="tutorials.html">Tutorials</a>
    <a href="deck.html">Deck</a>
    <a href="shopcore/">ShopCore</a>
    <a href="lab.html">Lab</a>
    <a href="https://github.com/vaquarkhan/fulcrum-rxy" target="_blank" rel="noopener noreferrer">GitHub</a>
    <a class="cta" href="calculator.html">Open calculator</a>
  </div>
</div></nav>
<header class="hero"><div class="wrap">
  <div class="kicker">ShopCore article</div>
  <h1>We built the same shop three times to catch a distributed monolith in the act</h1>
  <p class="byline">Viquar Khan · ORCID 0009-0008-3592-4162 · measured ShopCore proof for Fulcrum / RVx</p>
  <div class="stats">
    <div class="stat"><b>1,840 ms</b><span>distributed monolith p95 checkout</span></div>
    <div class="stat"><b>475 ms</b><span>microservices p95 checkout</span></div>
    <div class="stat"><b>33 → 3</b><span>blocking calls per checkout</span></div>
    <div class="stat"><b>0.98</b><span>rank AUC of the Fulcrum score</span></div>
  </div>
  <div class="actions">
    <a class="btn" href="#tldr">Start reading</a>
    <a class="ghost" href="calculator.html">Score a boundary</a>
    <a class="ghost" href="deck.html">Open the deck</a>
  </div>
</div></header>
<div class="wrap layout">
  <aside class="toc"><strong>Contents</strong>{toc}</aside>
  <div>
    <article>{body}</article>
    <div class="related">
      <a href="calculator.html"><b>Calculator</b>Score your own E, S and L.</a>
      <a href="lab.html"><b>Lab</b>Watch a healthy cut and a chatty cut.</a>
      <a href="https://zenodo.org/records/23284522" target="_blank" rel="noopener noreferrer"><b>Paper</b>Read the Fulcrum research on Zenodo.</a>
    </div>
  </div>
</div>
<footer><div class="wrap">
  <b>Copyright &copy; 2026 Viquar Khan.</b> All rights reserved.
  ORCID <a href="https://orcid.org/0009-0008-3592-4162" target="_blank" rel="noopener noreferrer">0009-0008-3592-4162</a>.
</div></footer>
<script>{JS}</script>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True)
    args = ap.parse_args()
    body = md_to_html(os.path.join(ROOT, "article", "ARTICLE.md"))
    out = os.path.join(args.site, "article.html")
    open(out, "w", encoding="utf-8").write(page(body, toc_from(body)))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
