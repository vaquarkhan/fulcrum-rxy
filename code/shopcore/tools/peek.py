"""Print the load block and drills of a raw run file. Usage: python tools/peek.py results/smoke/monolith-run1.json out.txt"""
import json
import sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
lines = [json.dumps(d["load"], indent=1), json.dumps(d.get("drills", {}), indent=1)]
for svc, m in d["metrics"].items():
    lines.append(f"{svc}: in={ {k: v['count'] for k, v in m['inbound'].items()} } out={ {k: (v['count'], v.get('async')) for k, v in m['outbound'].items()} }")
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(lines))
