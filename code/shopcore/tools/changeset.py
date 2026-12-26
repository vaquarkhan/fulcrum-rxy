"""Record each feature change as a real patch, so Semantic Distinctness (S) is measured from
actual code changes rather than a formula.

  python tools/changeset.py snapshot              # copy the current sources to _work/base
  python tools/changeset.py record F01-discount   # diff _work/base vs current -> changesets/F01-discount.patch,
                                                  # then move the snapshot forward
  python tools/changeset.py verify                # reverse-apply every patch (newest first) to a copy,
                                                  # then forward-apply again and check it matches the tree
  python tools/changeset.py materialize F03-delivery-estimate C:\tmp\at-F03
                                                  # full Maven project as it was right after F03 ('base' = before F01)

One patch per feature covers all three builds; harness/analyze.py splits it by build and module.
Standard library + the git CLI (used only as a diff/apply tool, no commits, no repository needed).
"""
from __future__ import annotations

import filecmp
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILDS = ["01-monolith", "02-distributed-monolith", "03-microservices"]
WORK = os.path.join(ROOT, "_work", "base")
OUT = os.path.join(ROOT, "changesets")
SKIP = {"target", ".idea", "__pycache__"}
# git apply must not convert line endings (a global core.autocrlf=true would write CRLF)
GIT_APPLY = ["git", "-c", "core.autocrlf=false", "apply", "--whitespace=nowarn"]


def copy_sources(src_root: str, dst_root: str) -> None:
    for b in BUILDS:
        src = os.path.join(src_root, b)
        dst = os.path.join(dst_root, b)
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=lambda d, names: [n for n in names if n in SKIP])


def snapshot() -> None:
    os.makedirs(WORK, exist_ok=True)
    copy_sources(ROOT, WORK)
    print(f"snapshot of {', '.join(BUILDS)} -> {os.path.relpath(WORK, ROOT)}")


def strip_build_output(patch: str) -> str:
    """Drop any file section under a build-output folder (target/ etc.)."""
    out, keep = [], True
    for line in patch.splitlines(keepends=True):
        if line.startswith("diff --git "):
            keep = not any(f"/{d}/" in line for d in SKIP)
        if keep:
            out.append(line)
    return "".join(out)


def record(name: str) -> None:
    os.makedirs(OUT, exist_ok=True)
    current = os.path.join(ROOT, "_work", "current")
    copy_sources(ROOT, current)            # source-only copy, same filter as the base snapshot
    chunks = []
    for b in BUILDS:
        # run from ROOT with relative paths; headers come out as a/_work/base/<b>/... b/_work/current/<b>/...
        r = subprocess.run(["git", "diff", "--no-index", "--no-color", "--",
                            f"_work/base/{b}", f"_work/current/{b}"],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        if r.returncode not in (0, 1):
            raise SystemExit(r.stderr)
        chunks.append(r.stdout.replace("_work/base/", "").replace("_work/current/", ""))
    patch = strip_build_output("".join(chunks))
    if not patch.strip():
        raise SystemExit("no changes since the last snapshot")
    path = os.path.join(OUT, f"{name}.patch")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(patch)
    files = sorted({line.split(" b/", 1)[1] for line in patch.splitlines() if line.startswith("diff --git ")})
    print(f"wrote {os.path.relpath(path, ROOT)} touching {len(files)} file(s):")
    for f_ in files:
        print("   ", f_)
    snapshot()


def same_text(a: str, b: str) -> bool:
    """Byte-equal after normalizing CRLF to LF."""
    with open(a, "rb") as fa, open(b, "rb") as fb:
        return fa.read().replace(b"\r\n", b"\n") == fb.read().replace(b"\r\n", b"\n")


def tree_equal(a: str, b: str) -> list[str]:
    diffs = []
    cmp = filecmp.dircmp(a, b, ignore=list(SKIP))
    stack = [cmp]
    while stack:
        c = stack.pop()
        diffs += [os.path.join(c.left, x) for x in c.left_only + c.right_only]
        for x in c.diff_files + c.funny_files:
            if not same_text(os.path.join(c.left, x), os.path.join(c.right, x)):
                diffs.append(os.path.join(c.left, x))
        stack += list(c.subdirs.values())
    return diffs


def verify() -> int:
    patches = sorted(p for p in os.listdir(OUT) if p.endswith(".patch"))
    tmp = tempfile.mkdtemp(prefix="fulcrum-cs-")
    try:
        copy_sources(ROOT, tmp)
        for p in reversed(patches):
            r = subprocess.run([*GIT_APPLY, "-R", os.path.join(OUT, p)],
                               cwd=tmp, capture_output=True, text=True)
            if r.returncode != 0:
                print(f"FAIL reverse-apply {p}: {r.stderr.strip()}")
                return 1
            print(f"ok   reverse-apply {p}")
        base_copy = os.path.join(tmp, "_base_reconstructed")
        os.makedirs(base_copy)
        for b in BUILDS:
            shutil.copytree(os.path.join(tmp, b), os.path.join(base_copy, b))
        for p in patches:
            r = subprocess.run([*GIT_APPLY, os.path.join(OUT, p)],
                               cwd=tmp, capture_output=True, text=True)
            if r.returncode != 0:
                print(f"FAIL forward-apply {p}: {r.stderr.strip()}")
                return 1
            print(f"ok   forward-apply {p}")
        bad = []
        for b in BUILDS:
            bad += tree_equal(os.path.join(tmp, b), os.path.join(ROOT, b))
        if bad:
            print("FAIL tree differs after replay:", *bad, sep="\n  ")
            return 1
        print(f"PASS: {len(patches)} change sets replay exactly from the reconstructed base to the current tree")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def materialize(upto: str, dest: str) -> int:
    """Write the complete project as it was right after change set <upto> (or 'base') into dest.

    The result is a normal Maven project: cd dest && mvn package.
    """
    patches = sorted(p for p in os.listdir(OUT) if p.endswith(".patch"))
    names = [p[:-6] for p in patches]
    if upto != "base" and upto not in names:
        print(f"unknown change set {upto}; known: base, {', '.join(names)}")
        return 2
    if os.path.exists(dest):
        print(f"{dest} already exists; choose a new folder")
        return 2
    keep = [] if upto == "base" else names[: names.index(upto) + 1]
    tmp = tempfile.mkdtemp(prefix="fulcrum-mat-")
    try:
        copy_sources(ROOT, tmp)
        for p in reversed(patches):           # back to base
            subprocess.run([*GIT_APPLY, "-R", os.path.join(OUT, p)], cwd=tmp, check=True)
        for n in keep:                        # forward to the requested change
            subprocess.run([*GIT_APPLY, os.path.join(OUT, n + ".patch")], cwd=tmp, check=True)
        os.makedirs(dest)
        for b in BUILDS:
            shutil.copytree(os.path.join(tmp, b), os.path.join(dest, b))
        shutil.copytree(os.path.join(ROOT, "00-probe"), os.path.join(dest, "00-probe"),
                        ignore=lambda d, n: [x for x in n if x in SKIP])
        shutil.copy2(os.path.join(ROOT, "pom.xml"), os.path.join(dest, "pom.xml"))
        print(f"materialized '{upto}' ({len(keep)} change set(s) applied) -> {dest}")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "snapshot":
        snapshot()
    elif cmd == "record" and len(sys.argv) == 3:
        record(sys.argv[2])
    elif cmd == "verify":
        sys.exit(verify())
    elif cmd == "materialize" and len(sys.argv) == 4:
        sys.exit(materialize(sys.argv[2], sys.argv[3]))
    else:
        print(__doc__)
        sys.exit(2)
