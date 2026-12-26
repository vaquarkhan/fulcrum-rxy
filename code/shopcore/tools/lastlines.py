"""Print the last N lines of each log in a folder (reads raw bytes; safe on files still being written).

Usage: python tools/lastlines.py <folder> [n] [out.txt]
"""
import os
import sys

folder = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 3
out = open(sys.argv[3], "w", encoding="utf-8") if len(sys.argv) > 3 else sys.stdout
for name in sorted(os.listdir(folder)):
    p = os.path.join(folder, name)
    with open(p, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(0, size - 4000))
        lines = f.read().decode("utf-8", "replace").splitlines()[-n:]
    print(f"== {name} ({size} bytes)", file=out)
    for ln in lines:
        print("   ", ln[:220], file=out)
