"""Scan the project for things that must not ship: AWS account IDs, access keys, private keys, tokens.

Usage: python tools/scan_secrets.py   (exit 1 on any hit)
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {"target", ".terraform", "_work", "_archive", "results", "__pycache__", "node_modules", "changes"}
SKIP_EXT = {".png", ".jar", ".pdf", ".zip", ".class"}
PATTERNS = {
    "aws account id in arn": re.compile(r"arn:aws[a-z-]*:[a-z0-9-]*:[a-z0-9-]*:\d{12}:"),
    "12-digit number": re.compile(r"(?<![\d.])\d{12}(?![\d.])"),
    "aws access key": re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "github token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    "secret assignment": re.compile(r"(?i)(aws_secret_access_key|secret_key|password)\s*[=:]\s*['\"][^'\"]{8,}['\"]"),
}
hits = 0
for dp, dirs, files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    for fn in files:
        # provider lock files hold checksums, which look like long numbers but are not identifiers
        if fn == ".terraform.lock.hcl" or os.path.splitext(fn)[1].lower() in SKIP_EXT:
            continue
        p = os.path.join(dp, fn)
        try:
            text = open(p, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        for name, rx in PATTERNS.items():
            for m in rx.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                print(f"{os.path.relpath(p, ROOT)}:{line}: {name}: {m.group(0)[:40]}")
                hits += 1
print("hits:", hits)
sys.exit(1 if hits else 0)
