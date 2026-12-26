"""Write only the [ERROR] lines (deduplicated, first 60) of a Maven log to a file.
Usage: python tools/errors.py results/build-02-distributed-monolith.log results/errors.txt"""
import sys

seen, out = set(), []
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    if "[ERROR]" in line or "BUILD_EXIT" in line or "Tests run:" in line:
        key = line.strip()
        if key not in seen:
            seen.add(key)
            out.append(key)
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(out[:60]) + "\n")
