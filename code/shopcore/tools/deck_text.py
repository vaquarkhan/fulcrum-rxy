"""Extract the text of each deck page from deck/fulcrum-deck.html -> _work/deck-text.txt (for review)."""
import html
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
doc = open(os.path.join(ROOT, "deck", "fulcrum-deck.html"), encoding="utf-8").read()
doc = re.sub(r"<img[^>]*alt='([^']*)'[^>]*>", r"[image: \1]", doc)
doc = re.sub(r"<style>.*?</style>|<script>.*?</script>", "", doc, flags=re.S)
pages = re.findall(r"<section class='page[^']*'.*?</section>", doc, flags=re.S)
out = []
for i, p in enumerate(pages, 1):
    t = re.sub(r"</(div|p|li|tr|h1|table|ul)>|<br>", "\n", p)
    t = re.sub(r"</t[dh]>", " | ", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    t = "\n".join(ln.strip() for ln in t.splitlines() if ln.strip())
    out.append(f"===== PAGE {i} =====\n{t}\n")
os.makedirs(os.path.join(ROOT, "_work"), exist_ok=True)
open(os.path.join(ROOT, "_work", "deck-text.txt"), "w", encoding="utf-8").write("\n".join(out))
print(len(pages), "pages")
