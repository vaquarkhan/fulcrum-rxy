"""Zip what the EC2 runner needs: the built service jars, the harness, the change sets and the
build sources (analyze.py reads sources for the coupling surface). Run after "mvn package".
Usage: python aws/make_bundle.py [results/aws/fulcrum-proof.zip]"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "harness"))
from topology import ARCHS  # noqa: E402

INCLUDE = ["harness", "changesets", "00-probe", "01-monolith", "02-distributed-monolith", "03-microservices", "pom.xml"]
SKIP = {"__pycache__", "target", "_work"}


def main(dest: str) -> int:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    jars = [j for a in ARCHS.values() for _, j, _ in a["services"]]
    missing = [j for j in jars if not os.path.exists(os.path.join(ROOT, j))]
    if missing:
        print("build first, missing:", *missing, sep="\n  ")
        return 1
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for top in INCLUDE:
            path = os.path.join(ROOT, top)
            if os.path.isfile(path):
                z.write(path, top)
                continue
            if not os.path.exists(path):
                continue
            for dp, dns, files in os.walk(path):
                dns[:] = [d for d in dns if d not in SKIP]
                for fn in files:
                    full = os.path.join(dp, fn)
                    z.write(full, os.path.relpath(full, ROOT).replace("\\", "/"))
        for j in jars:
            z.write(os.path.join(ROOT, j), j)
    print(f"bundle {dest}: {len(jars)} service jars, {os.path.getsize(dest) // (1024 * 1024)} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "results", "aws", "fulcrum-proof.zip")))
