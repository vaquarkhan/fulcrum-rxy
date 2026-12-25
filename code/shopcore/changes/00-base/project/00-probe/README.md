# 00-probe: the measurement library

Linked unchanged into every process of every build, so all three are measured the same way. It is
measurement only and not part of any architecture under test.

| Class | What it does |
|---|---|
| `ProbeFilter` | times every incoming request; records total time and self time (total minus time blocked on synchronous downstream calls), per caller (`X-Caller` header) |
| `ProbeClients` | builds the RestClients used for cross-service calls; times each call and adds it to the caller's blocked time when it is synchronous |
| `ProbeRegistry` | the counters, plus process CPU time and heap |
| `ProbeController` | `GET /probe/metrics`, `POST /probe/reset`, `GET /probe/health` |

From these counters the harness computes, for every boundary `caller -> callee`:

```
E = callee.inbound[caller].selfNanos / caller.outbound[callee].nanos      (capped at 1)
wasted wait per call = caller blocked - callee self
```

`PROBE_HOP_DELAY_MICROS` (default 0) adds a fixed wait to every remote call. Use it to model a real
network hop on a laptop, where loopback hides the cost. It is always reported with the results, and
it is 0 on AWS.
