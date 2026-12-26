"""grep for a regex in a file, write up to N matching lines (deduplicated) to out.
Usage: python tools/grep.py <file> <regex> <out> [N]"""
import re
import sys

pat = re.compile(sys.argv[2])
n = int(sys.argv[4]) if len(sys.argv) > 4 else 40
seen, out = set(), []
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    if pat.search(line):
        k = line.strip()[:400]
        if k not in seen:
            seen.add(k)
            out.append(k)
            if len(out) >= n:
                break
open(sys.argv[3], "w", encoding="utf-8").write("\n".join(out) + "\n")
