"""Print N lines of context after each line matching a regex. Usage: python tools/ctx.py file regex after out [max]"""
import re
import sys

f, rx, after, out = sys.argv[1], re.compile(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
mx = int(sys.argv[5]) if len(sys.argv) > 5 else 20
L = open(f, encoding="utf-8", errors="replace").read().splitlines()
with open(out, "w", encoding="utf-8") as o:
    n = 0
    for i, ln in enumerate(L):
        if rx.search(ln):
            o.write(f"===== line {i + 1}\n" + "\n".join(L[max(0, i - 2): i + after]) + "\n")
            n += 1
            if n >= mx:
                break
