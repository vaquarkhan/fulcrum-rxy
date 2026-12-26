"""Record the machine and software the run used -> results/environment.json (no user, host or account names)."""
import json
import os
import platform
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ps(cmd):
    try:
        return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception:
        return ""


java_home = os.environ.get("JAVA_HOME", r"C:\Program Files\Amazon Corretto\jdk21.0.12_12")
jv = subprocess.run([os.path.join(java_home, "bin", "java"), "-version"], capture_output=True, text=True).stderr
jv = next((ln for ln in jv.splitlines() if "version" in ln), "")
pom = open(os.path.join(ROOT, "pom.xml"), encoding="utf-8").read()
boot = re.search(r"spring-boot-starter-parent</artifactId>\s*<version>([^<]+)", pom)
raw = json.load(open(os.path.join(ROOT, "results", "raw", "monolith-run1.json"), encoding="utf-8"))
env = {
    "cpu": ps("(Get-CimInstance Win32_Processor | Select-Object -First 1).Name"),
    "physical_cores": ps("(Get-CimInstance Win32_Processor | Measure-Object NumberOfCores -Sum).Sum"),
    "logical_cpus": os.cpu_count(),
    "ram_gb": ps("[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,1)"),
    "os": platform.system() + " " + platform.release() + " (" + ps("(Get-CimInstance Win32_OperatingSystem).Caption") + ")",
    "java": jv.strip(),
    "jvm_flags": "-Xms128m -Xmx384m -XX:+UseSerialGC (every process)",
    "spring_boot": boot.group(1) if boot else "",
    "python": sys.version.split()[0],
    "database": "H2 in memory (one per process in build 03; one shared TCP server in build 02)",
    "network": "loopback 127.0.0.1 on one machine",
    "load": "closed loop, 16 concurrent users, no think time; 2,000 journeys, then 40 per failure drill",
    "run_date": raw.get("recorded_at", ""),
}
json.dump(env, open(os.path.join(ROOT, "results", "environment.json"), "w", encoding="utf-8"), indent=1)
print(json.dumps(env, indent=1))
