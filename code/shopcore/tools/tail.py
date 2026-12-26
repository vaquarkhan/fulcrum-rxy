"""Print the interesting lines of a Maven log: errors, test summaries, the reactor summary, the exit code.
Usage: python tools/tail.py results/build-01-monolith.log [out.txt]"""
import re
import sys

src = sys.argv[1]
lines = open(src, encoding="utf-8", errors="replace").read().splitlines()
keep = [l for l in lines if re.search(r"\[ERROR\]|Tests run:|FAIL|BUILD (SUCCESS|FAILURE)|BUILD_EXIT|Reactor Summary|SUCCESS \[|FAILURE \[|Caused by|Exception", l)]
text = "\n".join(keep[-80:]) or "\n".join(lines[-20:])
if len(sys.argv) > 2:
    open(sys.argv[2], "w", encoding="utf-8").write(text + "\n")
else:
    print(text)
