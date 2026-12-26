"""Write a README.md into every service module, generated from its code so it cannot drift:
what it owns, its port, its HTTP endpoints, the services it calls synchronously, the events it
publishes and consumes, its packages, and why it is classified the way it is.

Run after recording features (README files are not part of the feature change sets).
Usage: python tools/gen_module_readmes.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPPING = re.compile(r'@(Get|Post|Put|Patch|Delete)Mapping\("([^"]+)"\)')
CLASS_MAPPING = re.compile(r'@RequestMapping\("([^"]+)"\)')
DM_CALL = re.compile(r'remote\.(?:get|post|postNoBody)\("(dm-[a-z]+)"')
MS_CALL = re.compile(r'clients\.(?:get|post|delete)\("(ms-[a-z]+)"')
PUBLISH = re.compile(r'events\.publish\("([A-Za-z]+)"')
CONSUME = re.compile(r'return "([A-Z][A-Za-z]+)";')
SHARED = re.compile(r"^import dev\.shopcore\.platform\.([\w.]+);", re.M)

WHY = {
    "02-distributed-monolith": (
        "**Why this is part of a distributed monolith:** it was split around a table, not a business "
        "capability. It reads and writes the one shared database through `platform-common`, compiles "
        "against the shared entity and DTO library, and is on the synchronous path of the checkout. "
        "A schema or DTO change anywhere forces it to be rebuilt and redeployed."),
    "03-microservices": (
        "**Why this is a proper microservice:** it owns one bounded context and its own database, "
        "defines its own request and event shapes (no shared domain library), and talks to other "
        "services through at most a few batched calls plus events delivered by a transactional outbox."),
}


def read_java(module):
    out = []
    for dp, _, files in os.walk(os.path.join(ROOT, module, "src", "main", "java")):
        for fn in sorted(files):
            if fn.endswith(".java"):
                with open(os.path.join(dp, fn), encoding="utf-8") as f:
                    out.append((os.path.relpath(os.path.join(dp, fn), os.path.join(ROOT, module)), f.read()))
    return out


def props(module):
    p = os.path.join(ROOT, module, "src", "main", "resources", "application.properties")
    d = {}
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            if "=" in line and not line.startswith("#"):
                k, v = line.strip().split("=", 1)
                d[k] = v
    return d


def pom_name(module):
    s = open(os.path.join(ROOT, module, "pom.xml"), encoding="utf-8").read()
    m = re.search(r"<name>(.*?)</name>", s)
    return m.group(1) if m else module


def main():
    n = 0
    for build in ("02-distributed-monolith", "03-microservices"):
        for d in sorted(os.listdir(os.path.join(ROOT, build))):
            module = f"{build}/{d}"
            if not os.path.isdir(os.path.join(ROOT, module, "src")):
                continue
            files = read_java(module)
            text = "\n".join(t for _, t in files)
            pr = props(module)
            app = pr.get("spring.application.name", d)
            port = re.sub(r"\$\{PORT:(\d+)\}", r"\1", pr.get("server.port", "-"))
            endpoints = []
            for rel, t in files:
                base = CLASS_MAPPING.search(t)
                prefix = base.group(1) if base else ""
                endpoints += [f"`{m[0].upper()} {prefix}{m[1]}`" for m in MAPPING.findall(t)]
            calls = sorted(set(DM_CALL.findall(text)) | set(MS_CALL.findall(text)))
            pubs = sorted(set(PUBLISH.findall(text)))
            subs_cfg = {k.split(".")[-1]: v for k, v in pr.items() if k.startswith("messaging.subscribers.")}
            consumes = sorted(set(CONSUME.findall(text)) - {"OPEN"}) if "EventInbox.Handler" in text else []
            shared = sorted(set(SHARED.findall(text)))
            packages = sorted({os.path.dirname(r).replace("src\\main\\java\\", "").replace("src/main/java/", "")
                               .replace("\\", ".").replace("/", ".") for r, _ in files})
            loc = sum(1 for _, t in files for ln in t.splitlines()
                      if ln.strip() and not ln.strip().startswith(("//", "*", "/*", "import ", "package ")))
            L = [f"# {app}\n", f"{pom_name(module)}\n", f"- **Module:** `{module}`",
                 f"- **Port:** `{port}` (bound to `127.0.0.1` unless `SERVER_ADDRESS` is set)" if port != "-" else "- **Library** (not deployed on its own)",
                 f"- **Code size:** {loc} lines of Java (no blanks, comments, imports)\n"]
            if build in WHY and port != "-":
                L.append(WHY[build] + "\n")
            if endpoints:
                L += ["## HTTP endpoints\n", ", ".join(sorted(set(endpoints))) + "\n"]
            if calls:
                L += ["## Synchronous calls it makes\n", ", ".join(f"`{c}`" for c in calls) + "\n"]
            if pubs or subs_cfg:
                L += ["## Events it publishes\n"] + [f"- `{t}` -> {subs_cfg.get(t, '(see application.properties)')}" for t in pubs] + [""]
            if consumes:
                L += ["## Events it consumes\n", ", ".join(f"`{c}`" for c in consumes) + "\n"]
            if shared:
                L += [f"## Shared-library types it uses ({len(shared)})\n", ", ".join(f"`{s}`" for s in shared) + "\n"]
            L += ["## Packages\n"] + [f"- `{p}`" for p in packages] + [""]
            L += ["## Build and run\n", "```powershell", f"cd {build}", "mvn package", f"java -jar {d}/target/{app}.jar", "```", "",
                  "Measured by the probe in `00-probe`; see the build README for how its Fulcrum signals are computed.\n"]
            with open(os.path.join(ROOT, module, "README.md"), "w", encoding="utf-8", newline="\n") as f:
                f.write("\n".join(L))
            n += 1
    print(f"wrote {n} module READMEs")


if __name__ == "__main__":
    main()
