"""Check every local href and src in a published folder resolves to a file. Usage: python tools/check_links.py <folder>"""
import os
import re
import sys
from urllib.parse import unquote

root = sys.argv[1]
bad = n = 0
for dp, _, files in os.walk(root):
    for fn in files:
        if not fn.endswith(".html"):
            continue
        p = os.path.join(dp, fn)
        text = open(p, encoding="utf-8", errors="ignore").read()
        for m in re.finditer(r"""(?:href|src)=['"]([^'"#]+)['"]""", text):
            u = m.group(1)
            if re.match(r"^(https?:|mailto:|data:|javascript:)", u):
                continue
            n += 1
            target = os.path.normpath(os.path.join(dp, unquote(u)))
            if not os.path.exists(target):
                bad += 1
                print(f"BROKEN {os.path.relpath(p, root)} -> {u}")
print(f"checked {n} local links, broken {bad}")
sys.exit(1 if bad else 0)
