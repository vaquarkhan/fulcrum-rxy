"""Give every change its own folder under changes/, each a complete Maven + Spring Boot project.

  changes/00-base/                       the three builds before any feature
  changes/F01-discount-code/ ... F07-*/  the three builds right after that feature

Each folder holds:
  project/     full sources (pom.xml, 00-probe, 01-monolith, 02-distributed-monolith, 03-microservices);
               cd project && mvn package builds all three; or cd project/02-distributed-monolith && mvn package
  change.patch the exact diff for that feature (not in 00-base)
  README.md    the story, which modules each build had to touch, and how to build and run it

Usage: python tools/make_change_folders.py      (re-creates changes/ from changesets/*.patch)
"""
from __future__ import annotations

import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import changeset  # noqa: E402
from features import FEATURES  # noqa: E402

ROOT = changeset.ROOT
OUTDIR = os.path.join(ROOT, "changes")
STORIES = {k: v["story"] for k, v in FEATURES.items()}
BUILD_TITLE = {"01-monolith": "Monolith", "02-distributed-monolith": "Distributed monolith",
               "03-microservices": "Microservices"}


def modules_by_build(patch_path: str) -> dict[str, list[str]]:
    out: dict[str, set[str]] = {b: set() for b in changeset.BUILDS}
    with open(patch_path, encoding="utf-8") as f:
        for ln in f:
            if ln.startswith("diff --git "):
                path = ln.split(" b/", 1)[1].strip()
                parts = path.split("/")
                out[parts[0]].add(parts[1])
    return {b: sorted(v) for b, v in out.items()}


def readme(name: str, story: str, mods: dict[str, list[str]] | None) -> str:
    L = [f"# {name}\n", f"**Change:** {story}\n" if mods is not None else
         "**State:** the three builds before any feature was added.\n"]
    if mods is not None:
        L += ["## Modules each build had to touch\n", "| Build | Modules changed | Count |", "|---|---|---|"]
        for b in changeset.BUILDS:
            L.append(f"| {BUILD_TITLE[b]} | {', '.join(mods[b]) or '-'} | {len(mods[b])} |")
        L += ["", "A feature that touches more than one module of the same build is a co-change; that is what lowers "
              "Semantic Distinctness (S). See `change.patch` for the exact diff.\n"]
    L += ["## Build and run this exact state\n", "```powershell",
          "cd project", "mvn package                       # all three builds, with tests",
          "cd 02-distributed-monolith; mvn package   # or one build on its own", "```", "",
          "Run a build's jars with `java -jar <module>/target/<artifact>.jar`; ports are in each module's "
          "`application.properties`. The measured experiment runs from the top folder with "
          "`python harness/run_experiment.py`.\n"]
    return "\n".join(L)


def main() -> int:
    patches = sorted(p[:-6] for p in os.listdir(changeset.OUT) if p.endswith(".patch"))
    if os.path.exists(OUTDIR):
        shutil.rmtree(OUTDIR)
    os.makedirs(OUTDIR)
    for name in ["base"] + patches:
        folder = os.path.join(OUTDIR, "00-base" if name == "base" else name)
        os.makedirs(folder)
        rc = changeset.materialize(name, os.path.join(folder, "project"))
        if rc != 0:
            return rc
        mods = None
        if name != "base":
            shutil.copy2(os.path.join(changeset.OUT, name + ".patch"), os.path.join(folder, "change.patch"))
            mods = modules_by_build(os.path.join(folder, "change.patch"))
        with open(os.path.join(folder, "README.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(readme("00-base" if name == "base" else name, STORIES.get(name, ""), mods))
    # last change folder must equal the live tree
    last = os.path.join(OUTDIR, patches[-1], "project")
    diffs = []
    for b in changeset.BUILDS:
        diffs += changeset.tree_equal(os.path.join(last, b), os.path.join(ROOT, b))
    print("latest change folder matches the live sources:", not diffs)
    for d in diffs:
        print("  differs:", d)
    return 0 if not diffs else 1


if __name__ == "__main__":
    raise SystemExit(main())
