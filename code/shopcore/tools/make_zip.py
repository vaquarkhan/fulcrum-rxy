"""Zip the whole project folder -> ../fulcrum-shopcore.zip (next to this folder).

Skips build output and scratch (target/, .terraform/, __pycache__/, _work/) and any local secrets file
(terraform.tfvars, backend.hcl, *.pem, *.key, .env). Files locked by another program are skipped and listed.
Usage: python tools/make_zip.py
"""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ROOT), "fulcrum-shopcore.zip")
SKIP_DIRS = {"target", ".terraform", "__pycache__", "_work"}
SKIP_FILES = {"terraform.tfvars", "backend.hcl", ".env"}
SKIP_EXT = {".pem", ".key", ".tfstate", ".tfplan"}
n, size, skipped = 0, 0, []
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for dp, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fn in files:
            if fn in SKIP_FILES or os.path.splitext(fn)[1] in SKIP_EXT or fn.startswith("~$") or ".tfstate" in fn:
                continue
            p = os.path.join(dp, fn)
            # only the current deck PDF goes in the zip; older or duplicate deck PDFs are left out
            if os.path.basename(dp) == "deck" and fn.lower().endswith(".pdf") and fn != "Fulcrum-RVx-Research-Proof-AI.pdf":
                continue
            arc = os.path.join("fulcrum", os.path.relpath(p, ROOT))
            try:
                with open(p, "rb") as f:
                    data = f.read()
            except OSError:
                skipped.append(os.path.relpath(p, ROOT))
                continue
            z.writestr(arc, data)
            n += 1
            size += len(data)
print(f"wrote {OUT}: {n} files, {size / 1e6:.1f} MB before compression, {os.path.getsize(OUT) / 1e6:.1f} MB zipped")
for s in skipped:
    print("  skipped (locked):", s)
