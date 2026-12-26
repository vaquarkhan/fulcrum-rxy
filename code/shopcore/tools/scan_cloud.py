"""List every environment-specific cloud value in the project: regions, AMI ids, ARNs, account-like numbers,
profile names, bucket names, CIDRs, instance types, hostnames. Exit 1 if any hard-coded value is found
outside an allowed placeholder or example file.

Usage: python tools/scan_cloud.py [--all]   (--all also prints allowed hits)
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {"target", ".terraform", "_work", "_archive", "results", "__pycache__", "changes", "img", "paper"}
SKIP_EXT = {".png", ".jar", ".pdf", ".zip", ".class", ".svg", ".lock", ".hcl.lock"}
SKIP_FILES = {".terraform.lock.hcl", "scan_cloud.py", "scan_secrets.py", "fulcrum-deck.html"}
# example and doc files may show placeholders; real values are still reported
PATTERNS = {
    "region": re.compile(r"\b(us|eu|ap|sa|ca|me|af|il)-(east|west|north|south|central|northeast|southeast|northwest|southwest)-\d\b"),
    "ami id": re.compile(r"\bami-[0-9a-f]{8,17}\b"),
    "arn": re.compile(r"\barn:aws[a-z-]*:[^\s\"']+"),
    "12-digit number": re.compile(r"(?<![\w.])\d{12}(?![\w.])"),
    "aws profile": re.compile(r"(?i)--profile\s+\S+|AWS_PROFILE\s*[=:]\s*\S+|profile\s*=\s*\"[^\"<]+\""),
    "s3 bucket": re.compile(r"\bs3://[a-z0-9.-]+"),
    "cidr": re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}/\d{1,2}\b"),
    "instance type": re.compile(r"\b(c|m|t|r)[5-8][a-z]{0,2}\.(nano|micro|small|medium|large|\d*xlarge)\b"),
    "aws hostname": re.compile(r"\b[a-z0-9.-]+\.amazonaws\.com\b"),
}
ALLOWED_VALUE = re.compile(r"<[A-Za-z0-9_ -]+>|\$\{|var\.|REPLACE_ME|example|0\.0\.0\.0/0")
# Fixed AWS service principals are not environment data.
SERVICE_PRINCIPAL = re.compile(r'identifiers\s*=\s*\["[a-z0-9-]+\.amazonaws\.com"\]')
# Files that quote the third-party fulcrum-rxy repository verbatim (its own reports name its region).
QUOTED_THIRD_PARTY = {os.path.join("docs", "fulcrum-rxy-fixes.patch"), os.path.join("docs", "FULCRUM-RXY-FIXES.md")}
hits = bad = 0
for dp, dirs, files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    for fn in files:
        if fn in SKIP_FILES or os.path.splitext(fn)[1].lower() in SKIP_EXT:
            continue
        p = os.path.join(dp, fn)
        rel = os.path.relpath(p, ROOT)
        try:
            lines = open(p, encoding="utf-8", errors="ignore").read().splitlines()
        except OSError:
            continue
        for i, ln in enumerate(lines, 1):
            for name, rx in PATTERNS.items():
                for m in rx.finditer(ln):
                    hits += 1
                    allowed = (bool(ALLOWED_VALUE.search(ln)) and name in ("aws profile", "cidr", "s3 bucket")) \
                        or (name == "aws hostname" and bool(SERVICE_PRINCIPAL.search(ln))) or rel in QUOTED_THIRD_PARTY
                    if not allowed:
                        bad += 1
                    if not allowed or "--all" in sys.argv:
                        print(f"{'ok  ' if allowed else 'HIT '}{rel}:{i}: {name}: {ln.strip()[:150]}")
print(f"hits: {hits}, hard-coded: {bad}")
sys.exit(1 if bad else 0)
