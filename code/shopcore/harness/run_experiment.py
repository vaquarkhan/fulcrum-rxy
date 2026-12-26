"""Run the ShopCore experiment: start a build, drive shopper journeys, read the probes, drill failures.

For each build (monolith, distributed-monolith, microservices) and each repeat:
  1. start every process on 127.0.0.1 (each with in-memory H2; DM's services share one over TCP);
  2. warm up until checkouts succeed (MS replicas must be loaded), then reset all probe counters;
  3. drive N seeded journeys: open cart, add 3 lines, check out; time each checkout on the client;
  4. read /probe/metrics from every process (timings per boundary, CPU, heap);
  5. failure drill: stop each non-entry process in turn, run journeys, record the failed share, restart;
  6. write results/raw/<build>-run<k>.json.

Optional --hop-delay-micros adds a fixed wait to every remote call (models a real network hop on a
laptop, where loopback hides it). Standard library only.

Usage: python harness/run_experiment.py [--requests 2000] [--concurrency 16] [--repeats 1]
                                        [--hop-delay-micros 0] [--only microservices]
"""
from __future__ import annotations

import argparse
import http.client
import json
import os
import random
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from topology import ARCHS  # noqa: E402

JAVA = os.path.join(os.environ["JAVA_HOME"], "bin", "java") if os.environ.get("JAVA_HOME") else "java"
HEADERS = {"Content-Type": "application/json"}


def call(port, method, path, body=None, timeout=10.0, conn=None):
    own = conn is None
    c = conn or http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        c.request(method, path, body=json.dumps(body).encode() if body is not None else None, headers=HEADERS)
        r = c.getresponse()
        raw = r.read()
        data = json.loads(raw) if raw[:1] in (b"{", b"[") else None
        return r.status, data
    finally:
        if own:
            c.close()


class Fleet:
    def __init__(self, arch, logdir, hop_delay):
        self.spec = ARCHS[arch]
        self.logdir = logdir
        self.hop_delay = hop_delay
        self.procs = {}

    def port(self, name):
        return next(p for n, _, p in self.spec["services"] if n == name)

    def start(self, name):
        _, jar, port = next(s for s in self.spec["services"] if s[0] == name)
        path = os.path.join(ROOT, jar)
        if not os.path.exists(path):
            raise SystemExit(f"missing {path}; build first (mvn package)")
        env = dict(os.environ, PORT=str(port), SERVER_ADDRESS="127.0.0.1", PROBE_HOP_DELAY_MICROS=str(self.hop_delay))
        log = open(os.path.join(self.logdir, f"{name}.log"), "ab")
        # same JVM settings for every process in every build
        self.procs[name] = subprocess.Popen([JAVA, "-Xms128m", "-Xmx384m", "-XX:+UseSerialGC", "-jar", path],
                                            env=env, stdout=log, stderr=subprocess.STDOUT)
        deadline = time.time() + 180
        while time.time() < deadline:
            try:
                if call(port, "GET", "/probe/health", timeout=1)[0] == 200:
                    return
            except OSError:
                pass
            if self.procs[name].poll() is not None:
                raise SystemExit(f"{name} exited during start-up; see {self.logdir}/{name}.log")
            time.sleep(0.4)
        raise SystemExit(f"{name} did not start")

    def stop(self, name):
        p = self.procs.pop(name, None)
        if p:
            p.terminate()
            try:
                p.wait(20)
            except subprocess.TimeoutExpired:
                p.kill()

    def start_all(self):
        for name, _, _ in self.spec["services"]:
            self.start(name)

    def stop_all(self):
        for name in reversed(list(self.procs)):
            self.stop(name)

    def reset(self):
        for n in self.procs:
            call(self.port(n), "POST", "/probe/reset")

    def metrics(self):
        return {n: call(self.port(n), "GET", "/probe/metrics")[1] for n in self.procs}


def journeys(n, seed, decline_share=0.0):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        out.append({"customerId": rng.randint(1, 1000),
                    "lines": [{"variantId": v, "qty": rng.randint(1, 2)} for v in rng.sample(range(1, 901), 3)],
                    "coupon": "SAVE10" if rng.random() < 0.2 else None,
                    "card": "tok_decline_0001" if rng.random() < decline_share else "tok_visa_4242"})
    return out


def run_journey(spec, j, conns):
    """Open cart, add lines, check out. Returns (checkout_ms, journey_ms, status)."""
    t0 = time.perf_counter()
    st, cart = call(spec["cart"], "POST", "/carts", {"customerId": j["customerId"]}, conn=conns["cart"])
    if st != 201:
        return None, (time.perf_counter() - t0) * 1000, st
    for line in j["lines"]:
        st, _ = call(spec["cart"], "POST", f"/carts/{cart['id']}/lines", line, conn=conns["cart"])
        if st != 200:
            return None, (time.perf_counter() - t0) * 1000, st
    body = {"cartId": cart["id"], "cardToken": j["card"]}
    if j["coupon"]:
        body["couponCode"] = j["coupon"]
    t1 = time.perf_counter()
    st, _ = call(spec["checkout"], "POST", "/checkout", body, conn=conns["checkout"])
    t2 = time.perf_counter()
    return (t2 - t1) * 1000, (t2 - t0) * 1000, st


def drive(spec, js, concurrency):
    results = [None] * len(js)
    nxt = [0]
    lock = threading.Lock()

    def worker():
        conns = {"cart": http.client.HTTPConnection("127.0.0.1", spec["cart"], timeout=15),
                 "checkout": http.client.HTTPConnection("127.0.0.1", spec["checkout"], timeout=15)}
        while True:
            with lock:
                i = nxt[0]
                nxt[0] += 1
            if i >= len(js):
                break
            try:
                results[i] = run_journey(spec, js[i], conns)
            except (OSError, http.client.HTTPException):
                results[i] = (None, 0.0, 599)
                for k in conns:
                    conns[k].close()
                    conns[k] = http.client.HTTPConnection("127.0.0.1", spec[k], timeout=15)
        for c in conns.values():
            c.close()

    threads = [threading.Thread(target=worker) for _ in range(concurrency)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def drive_open(spec, js, rate, max_workers=64):
    """Open-loop load: journey i is due at start + i / rate, whatever happened to earlier ones.
    Latency is measured from the due time, so time a journey waits for a free worker counts
    (no coordinated omission). Returns (checkout_ms_from_due, journey_ms_from_due, status, late_ms)."""
    results = [None] * len(js)
    nxt = [0]
    lock = threading.Lock()
    start = time.perf_counter() + 0.2

    def worker():
        conns = {"cart": http.client.HTTPConnection("127.0.0.1", spec["cart"], timeout=30),
                 "checkout": http.client.HTTPConnection("127.0.0.1", spec["checkout"], timeout=30)}
        while True:
            with lock:
                i = nxt[0]
                nxt[0] += 1
            if i >= len(js):
                break
            due = start + i / rate
            now = time.perf_counter()
            if due > now:
                time.sleep(due - now)
            late = max(0.0, time.perf_counter() - due) * 1000
            try:
                co, jo, st = run_journey(spec, js[i], conns)
                results[i] = (None if co is None else co + late, jo + late, st, late)
            except (OSError, http.client.HTTPException):
                results[i] = (None, 0.0, 599, late)
                for k in conns:
                    conns[k].close()
                    conns[k] = http.client.HTTPConnection("127.0.0.1", spec[k], timeout=30)
        for c in conns.values():
            c.close()

    threads = [threading.Thread(target=worker) for _ in range(max_workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))] if v else 0.0


def warm_up(spec, seed):
    deadline = time.time() + 240
    while time.time() < deadline:
        r = drive(spec, journeys(20, seed), 4)
        if sum(1 for x in r if x[2] == 201) >= 18:
            drive(spec, journeys(400, seed + 1), 8)
            return
        time.sleep(2)
    raise SystemExit("build never became ready (checkouts keep failing)")


def run_build(arch, args, rep):
    spec = ARCHS[arch]
    logdir = os.path.join(ROOT, "results", "logs", f"{arch}-run{rep}")
    os.makedirs(logdir, exist_ok=True)
    fleet = Fleet(arch, logdir, args.hop_delay_micros)
    print(f"[{arch} run {rep}] starting {len(spec['services'])} process(es)", flush=True)
    t_start = time.time()
    try:
        fleet.start_all()
        startup_s = round(time.time() - t_start, 1)
        warm_up(spec, args.seed + 100 * rep)
        time.sleep(1.5)
        fleet.reset()
        t0 = time.perf_counter()
        if args.rate > 0:
            print(f"[{arch} run {rep}] measuring {args.requests} journeys open loop at {args.rate}/s", flush=True)
            res = drive_open(spec, journeys(args.requests, args.seed + rep), args.rate)
        else:
            print(f"[{arch} run {rep}] measuring {args.requests} journeys at concurrency {args.concurrency}", flush=True)
            res = drive(spec, journeys(args.requests, args.seed + rep), args.concurrency)
        wall = time.perf_counter() - t0
        time.sleep(2.0)            # background deliveries finish before counters are read
        metrics = fleet.metrics()
        ok = [r for r in res if r[2] == 201]
        co = [r[0] for r in ok]
        jo = [r[1] for r in ok]
        load = {"journeys": len(res), "ok": len(ok), "failed": len(res) - len(ok),
                "status_counts": {str(s): sum(1 for r in res if r[2] == s) for s in {r[2] for r in res}},
                "wall_s": round(wall, 3), "checkouts_per_s": round(len(ok) / wall, 1),
                "checkout_p50_ms": round(pct(co, .5), 3), "checkout_p95_ms": round(pct(co, .95), 3),
                "checkout_p99_ms": round(pct(co, .99), 3), "checkout_mean_ms": round(sum(co) / max(1, len(co)), 3),
                "journey_p50_ms": round(pct(jo, .5), 3), "journey_p95_ms": round(pct(jo, .95), 3),
                "mode": "open" if args.rate > 0 else "closed", "rate_per_s": args.rate if args.rate > 0 else None,
                "late_p95_ms": round(pct([r[3] for r in res if len(r) > 3], .95), 3) if args.rate > 0 else None}
        drills = {}
        for name, _, _ in spec["services"]:
            if args.drill <= 0:   # latency-only repeats: no failure drills
                break
            if name == spec["entry"] or (name == "dm-cart" and arch == "distributed-monolith"):
                continue
            fleet.stop(name)
            time.sleep(0.5)
            dres = drive(spec, journeys(args.drill, args.seed + 7), 4)
            failed = sum(1 for r in dres if r[2] != 201)
            drills[name] = {"journeys": args.drill, "failed": failed, "failed_share": round(failed / args.drill, 4)}
            print(f"[{arch} run {rep}]   drill stop {name}: {failed}/{args.drill} failed", flush=True)
            fleet.start(name)
            if arch == "microservices":
                warm_up(spec, args.seed + 999)
        return {"arch": arch, "run": rep, "hop_delay_micros": args.hop_delay_micros, "startup_s": startup_s,
                "load": load, "metrics": metrics, "drills": drills,
                "services": [{"name": n, "jar": j, "port": p} for n, j, p in spec["services"]],
                "entry": spec["entry"], "infra": spec["infra"], "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    finally:
        fleet.stop_all()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--requests", type=int, default=2000)
    ap.add_argument("--concurrency", type=int, default=16)
    ap.add_argument("--drill", type=int, default=60)
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--rate", type=float, default=0.0,
                    help="open-loop arrival rate in journeys per second (0 = closed loop with --concurrency)")
    ap.add_argument("--hop-delay-micros", type=int, default=0)
    ap.add_argument("--seed", type=int, default=20261224)
    ap.add_argument("--only", choices=list(ARCHS))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "raw"))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for rep in range(1, args.repeats + 1):
        for arch in ([args.only] if args.only else list(ARCHS)):
            out = run_build(arch, args, rep)
            name = f"{arch}-run{rep}" + (f"-hop{args.hop_delay_micros}" if args.hop_delay_micros else "") + ".json"
            with open(os.path.join(args.out, name), "w", encoding="utf-8") as f:
                json.dump(out, f, indent=2)
            L = out["load"]
            print(f"[{arch} run {rep}] checkout p95 {L['checkout_p95_ms']} ms, {L['checkouts_per_s']}/s, "
                  f"failed {L['failed']}; wrote {name}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
