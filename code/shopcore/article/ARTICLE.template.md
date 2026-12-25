# We built the same shop three times to catch a distributed monolith in the act

*Viquar Khan, independent researcher (ORCID 0009-0008-3592-4162). A reproducible experiment for the
Fulcrum / RVx research. Every measured number and every calculation below is filled in from the run
data in this folder by `harness/write_article.py`. Structural counts in the prose (which features
touched which modules, how many deployables a build has) come from the patches and the code, and
section 3.0 says where each one is.*

**Read first:** the paper on [Zenodo](https://zenodo.org/records/23284522) ·
[project site](https://vaquarkhan.github.io/fulcrum-rxy/) ·
[RVx calculator](https://vaquarkhan.github.io/fulcrum-rxy/calculator.html) ·
[immersive lab](https://vaquarkhan.github.io/fulcrum-rxy/lab.html) ·
[code and reproduction](https://github.com/vaquarkhan/fulcrum-rxy) ·
[practitioner one-pager](https://github.com/vaquarkhan/fulcrum-rxy/blob/main/PRACTITIONER-GUIDANCE.md) ·
[Microservices Recipes, the free field guide since 2017](https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/) ([source on GitHub](https://github.com/vaquarkhan/microservices-recipes-a-free-gitbook))

## TL;DR

The Fulcrum paper defines a score, RVx, that says whether a service boundary earns its distributed
cost. Its formal properties are proved and its signals were benchmarked on an AWS estate built for
that purpose. The next step the paper calls for is a real application, built both ways and scored end
to end. This is that step: one order platform built as a
**monolith**, as a **distributed monolith** (one service per table, a shared database, a shared
entity library) and as **microservices** (one service per bounded context, each owning its data,
events through an outbox). Same features, same data, same load.

The distributed monolith's p95 checkout was **{{local.outcomes.distributed-monolith.p95_ms|,.0f}} ms**
against **{{local.outcomes.microservices.p95_ms|.0f}} ms** for microservices and
**{{local.outcomes.monolith.p95_ms|.0f}} ms** for the monolith. It used
**{{local.derived.cpu_dm_over_ms|x}}** the CPU per checkout and, averaged over the failure drills, lost
**{{local.outcomes.distributed-monolith.blast_radius|pct}}** of checkouts while one process was down.
The Fulcrum score ordered **{{robust.pairs.ordered}} of {{robust.pairs.total}}** boundary pairs correctly (rank AUC
**{{local.auc.deployment score|.2f}}**, bootstrap 95% interval {{robust.auc_ci.score.lo|.2f}} to {{robust.auc_ci.score.hi|.2f}})
and named the two seams where even the good design is weak. Three of my five pre-registered checks
passed. The two strict ones missed: the score misordered 2 of 105 pairs, and RVx misordered 6 and tied
24. One of my falsification checks was also triggered, and section 4.6 says what that means.

## Six things to take away

1. **The research gives you the instrument.** Three signals (E from traces, S from change history,
   L from code and team capacity) fused per boundary, with a law that says the weakest one decides.
2. **A distributed monolith is easy to build by accident.** Every shortcut in build 02 is common
   practice, and it passes the same journeys with zero failures.
3. **The calculations are simple and checkable.** Every score in this article is shown step by
   step with the run's own numbers, and `harness/worked_examples.py` recomputes and cross-checks them.
4. **Cutting by bounded context fixes most of it.** {{local.outcomes.distributed-monolith.remote_calls_per_checkout|.0f}}
   blocking calls became {{local.outcomes.microservices.remote_calls_per_checkout|.0f}}, compute fell
   {{local.derived.cost_saving_ms_vs_dm_pct|.0f}}%, and the monolith is still fastest and cheapest.
5. **Fulcrum reproduced the known split; most of the signal is the shared library.** It ordered
   {{robust.pairs.ordered}} of {{robust.pairs.total}} boundary pairs correctly (AUC {{local.auc.deployment score|.2f}}). With the shared-library rules
   switched off it no longer beat simply counting calls (section 4.6), so this experiment shows Fulcrum
   detecting a shared-model distributed monolith, and leaves open whether E and direct co-change add
   information beyond call counts.
6. **Every Khan-family contribution is run on real data.** Part 5 takes the law and D1 to D9 through
   the run data with the formula, the substituted numbers, their source, and the kind of evidence each
   gives. The agentic contributions (D10 to D13) run on an MCP tool server in Part 9.

## Run it yourself

```powershell
mvn package                          # 27 modules, with tests
python harness/run_experiment.py --requests 2000 --concurrency 16 --drill 40   # load + failure drills
python harness/analyze.py            # signals, scores, cost, checks -> results/RESULTS.md
python harness/worked_examples.py    # every step-by-step calculation -> results/worked.json
python harness/khan_family.py        # test each Khan-family contribution -> results/khan_family.json
python harness/deploy_cost.py        # single server, containers, serverless -> results/deploy_cost.json
python harness/robustness.py         # separation without the shared-library rules, AUC intervals, hop check
python tools/record_environment.py   # machine and software versions -> results/environment.json
python harness/charts.py --summary results/summary.json --tag local
python harness/write_article.py      # this article, from your own numbers
```

## Where the data lives

| What | File |
|---|---|
| raw timings, probes, drills per build | `results/raw/<build>-run1.json` |
| signals, scores, checks (loopback) | `results/summary.json`, `results/RESULTS.md` |
| worked calculations | `results/worked.json` |
| Khan-family tests | `results/khan_family.json` |
| deployment-model cost | `results/deploy_cost.json`, prices in `harness/pricing.json` |
| robustness checks | `results/robustness.json` |
| machine and versions | `results/environment.json` |
| the same with a modelled 1 ms network hop | `results/summary-hop1000.json`, `results/RESULTS-hop1000.md` |
| the seven feature changes | `changesets/*.patch`, one full project per change in `changes/F0x-*/` |
| graphs and diagrams | `article/img/` |

---

## Part 1. The research

### 1.1 The paper

*Fulcrum: Quantitative, Governed Granularity for Microservice Boundaries with the RVx Index*, Viquar
Khan, final review edition, 21 August 2026, 98 pages ([Zenodo](https://zenodo.org/records/23284522)).
It introduces the RVx Index, one bounded, diagnostic score per service boundary, and wraps it in
Fulcrum, a sense, decide, actuate, verify loop that runs as a pull-request advisory or a CI/CD
fitness gate. Its minimal claim is deliberately small: three established signals can be fused into
one bounded score whose weakest component names a remedy. Everything larger is labelled a
hypothesis with a written test.

### 1.2 The problem: the Granularity Paradox

![The granularity paradox](img/paper/figure1_granularity_paradox.png)

Splitting a system to reduce complexity often increases it. A boundary drawn in the wrong place
turns an in-process call into a network call without removing the coupling that made the call
necessary. The paper's Sec 3.3 gives the arithmetic: a transaction of *k* work units, split along a
boundary it crosses *m* times, costs *k* plus *m × o* (the per-crossing overhead) plus the tail
inflation of *m* remote latencies. The distributed monolith is the region where *m* is large and the
retained coupling means the promised independence never arrives.

### 1.3 Khan's Law of Service Granularity

> A separately deployed service boundary is worth its distributed cost only when it is efficient,
> evolutionarily independent, and cognitively ownable at the same time. Because these three combine
> as a weakest link and not as an average, distribution multiplies value where all three hold and
> multiplies cost, producing a distributed monolith, wherever any one of them fails. In short: a
> boundary is only as valuable as its weakest dimension.

The paper asks that the law be quoted with its enforcement caveat: the weakest-link collapse is
algebraic for E and S, which sit in the numerator, but not for L, a bounded denominator penalty. With
strong E and S the score floors at about 0.419 even at maximum L, so a failure of L alone is enforced by
the high-load gate of Sec 8.1. The law holds as an operational guarantee for all three dimensions and
as a score property for two.

### 1.4 The three signals and the score

| Signal | Paper definition | Measured from |
|---|---|---|
| **E**, Kinetic Efficiency | E = t_useful / t_total | distributed traces |
| **S**, Semantic Distinctness | S = 1 − co_change | version history |
| **L**, Cognitive Load | L = clamp(complexity / capacity, 0, 1) | static analysis and team capacity |

RVx_raw = (E^β × S) / (L^α + ε), RVx = RVx_raw / (1 + RVx_raw), with β = 1.2, α = 0.8, ε = 0.1.
Section 6 proves seven properties: it is bounded in [0, 0.909), monotone in the right directions,
collapses to 0 when E or S does (soft weakest link), has one redundant exponent, cannot be inflated by
a vanishing L, keeps its ranking under any squashing function, and becomes a structural metric when
team capacity is constant. The bands are below 0.4 distributed monolith, 0.4 to 0.7 at
risk, above 0.7 optimal, and the weakest signal names the remedy: low E means batch, make it an
event or merge; low S means re-cut along the change seam; high L means shrink the surface or re-own it.

The paper's default is the multiplicative RVx when all signals are trustworthy, and an additive
composite as the confidence-aware fallback when one signal is floor-bound (Sec 12.11). S is
floor-bound here: it comes from seven features, and it is 0 on most distributed-monolith boundaries.
So this experiment bands the additive **deployment score**, (E + S + 1 − L) / 3 with equal weights,
and reports RVx beside it. The paper's fallback goes further and down-weights the degenerate signal; I
kept equal weights so the score is easy to recompute by hand. The 0.4 and 0.7 bands are the paper's
illustrative defaults, not calibrated for ShopCore.

### 1.5 Cost, governance and scale

- **Distributed-Monolith Cost (Sec 18.5).** The measurable core is the wasted transaction-time
  W = N × t_total × (1 − E). It needs no price assumption; a dollar overlay is illustrative.
- **Fulcrum loop (Sec 8).** Sense the signals, decide against a calibrated band, actuate as an
  advisory or a safety-gated change, verify before trusting it.
- **Saga Complexity Score (Sec 9).** SCS = C × R × I with I = i / (i + 5): low favours choreography,
  high favours an orchestrator.
- **KM3 (Sec 10).** Five maturity levels from ad hoc to self-correcting (scoped), assessing
  organizational alignment, granularity health and data integrity across an estate.
- **RVx-A (Sec 11.5, proposed).** The same form for AI-agent tool surfaces. Not tested here.

![The Fulcrum loop](img/paper/figure4_fulcrum_loop.png)

### 1.6 What the evidence was before this experiment

The paper labels every claim: **proved** (the seven propositions), **demonstrated in simulation**
(Exp 3, 40 seeds: the composite's worst-case AUC is 0.749 ± 0.013 against 0.660 ± 0.014 for E alone),
**demonstrated on a real AWS benchmark** (a purpose-built, randomized 36-boundary Lambda estate whose
outcomes were designed to depend on each signal, 5 replications), and
**hypothesized** (RVx predicts cost and incidents on organically grown production systems). What
this experiment adds is one real application built both ways, with a recorded change history and
failure drills, scored end to end.

## Part 2. The system and the mistakes

### 2.1 ShopCore

An order platform with nine bounded contexts (customer, catalog, pricing, inventory, cart, ordering,
payment, fulfilment, notification) and real rules: promotions, coupons with atomic use counts,
loyalty tiers, regional tax and tax holidays, stock reservations with expiry, fraud rules, carrier
zones and fuel surcharge, an order state machine, cancellation and refund. Spring Boot 3.5, Java 21,
H2, 27 Maven modules, tests in every build. No Docker and no broker: messaging is a transactional
outbox with HTTP delivery and retries.

![Three builds](img/architecture.png)

### 2.2 Build 01, the monolith

![Monolith checkout](img/monolith-checkout.png)

One checkout is one local transaction. A declined payment rolls back the stock hold, the coupon use
and the order together; loyalty points and the email follow after commit.

### 2.3 Build 02, the distributed monolith

![Distributed monolith checkout](img/dm-checkout.png)

Seven design decisions made it a distributed monolith. Each looked reasonable at the time:

| Decision | Why it looked reasonable | What it did, measured |
|---|---|---|
| 1. One service per table (price, promotion, tax; payment and fraud) | small services, one owner each | per cart: price ×{{local.cuts.dm-checkout -> dm-price.calls_per_checkout}}, promotion ×{{local.cuts.dm-checkout -> dm-promotion.calls_per_checkout}}, tax ×{{local.cuts.dm-checkout -> dm-tax.calls_per_checkout}}; price E = {{calc.examples.dm-checkout -> dm-price.E|.2f}} |
| 2. Keep the monolith's call sequence, now over HTTP | no logic rewrite | {{local.outcomes.distributed-monolith.remote_calls_per_checkout|.1f}} blocking calls and {{calc.estate.distributed-monolith.dmc_ms|.0f}} ms wasted wait per checkout |
| 3. One shared database | no data migration | stopping dm-database failed 100% of checkouts |
| 4. One shared library with every entity, every DTO and some pricing and fulfilment rules | no duplicated classes | 3 of 7 features edited it, so all 14 deployables (13 services and the database process) rebuilt; S = 0 on {{calc.estate.distributed-monolith.s_zero}} of {{calc.estate.distributed-monolith.n}} boundaries |
| 5. Every step on the synchronous path | simple, read-your-writes | 11 of 12 stopped processes failed every checkout |
| 6. Compensation code instead of a transaction | no distributed transaction | refund and release steps that can themselves fail |
| 7. Read other services' tables | fast to build | dm-customer: 3 sync callers, 5 shared types, L = {{calc.examples.dm-checkout -> dm-customer.L|.2f}} |

### 2.4 Build 03, microservices, and what changed

![Microservices checkout](img/ms-checkout.png)

| Build 02 decision | Build 03 decision | Measured effect |
|---|---|---|
| service per table | service per bounded context; price, promotion and tax merged into pricing | one quote per cart, E {{calc.examples.dm-checkout -> dm-price.E|.2f}} became {{local.cuts.ms-ordering -> ms-pricing.E|.2f}} |
| per-line remote calls | the whole cart in one request | {{local.outcomes.distributed-monolith.remote_calls_per_checkout|.0f}} calls became {{local.outcomes.microservices.remote_calls_per_checkout|.0f}} |
| shared database | each service owns its H2; read-only replicas fed by events | catalog or customer down: 0% failed |
| shared entity library | each service owns its contracts | shared domain types per service: up to 5 became 0 |
| everything synchronous | OrderPlaced through a transactional outbox, retried, consumed idempotently | blast radius {{local.outcomes.distributed-monolith.blast_radius|pct}} became {{local.outcomes.microservices.blast_radius|pct}} |
| compensation code | order and event commit in one local transaction | no refund path after a failed follow-up step |
| reading others' tables | events carry the data the consumer needs | ordering to inventory: L = {{calc.examples.ms-ordering -> ms-inventory.L|.2f}} |

## Part 3. The calculations, with the run's own numbers

![How we measured](img/method.png)

### 3.0 Where every number comes from

Nothing in this article is typed by hand. Each number travels the same path: a probe or the load
driver measures it, the harness writes it to a JSON file, `harness/analyze.py` applies the formula,
and `harness/worked_examples.py` re-derives E, L, the score, RVx, wasted wait and USD from the stored
per-call values and stops if any of them disagrees. `harness/robustness.py` then recomputes the
separation with the shared-library rules switched off.

| Number | Measured by | Raw field | Formula applied in | Stored as |
|---|---|---|---|---|
| callee own work per call | `00-probe/.../ProbeFilter.java`: request time minus time blocked on its own outbound calls | `inbound[caller].selfNanos` | `analyze.py` line 204 | `cuts[].callee_self_ms_per_call` |
| caller wait per call | `00-probe/.../ProbeClients.java`: `System.nanoTime()` around each outbound call | `outbound[target].nanos`, `count` | `analyze.py` line 203 | `cuts[].caller_blocked_ms_per_call` |
| **E** | ratio of the two above | | `analyze.py` line 189: `E = clamp(self_ns / out["nanos"])` | `cuts[].E` |
| **S** | `changesets/F0x-*.patch`, the 7 recorded features | modules each patch touches | `analyze.py` line 91, `semantic_distinctness()`, with shared-library propagation at lines 81 to 84: `1 - co / touched` | `cuts[].S`, `S_co`, `S_touched` |
| **L** | the source code: `import dev.shopcore.platform.*` and the call graph | shared types, sync in/out, event links | `analyze.py` lines 196 and 197: `surface / 20`, capped at 1 | `cuts[].L`, `cuts[].surface` |
| score and RVx | E, S, L | | `harness/fulcrum_score.py` lines 15 and 20 | `cuts[].score`, `cuts[].rvx` |
| p50, p95, p99 | `harness/run_experiment.py`: wall-clock time of every checkout | `load.checkout_p95_ms` | `run_experiment.py` lines 171 and 212 | `outcomes.<build>.p95_ms` |
| checkouts per second at 16 closed-loop users | `run_experiment.py`: successful checkouts / wall time | `load.checkouts_per_s` | `run_experiment.py` line 211 | `outcomes.<build>.throughput_rps` |
| CPU per checkout | `ProbeRegistry.java` line 91: `getProcessCpuTime()` in every JVM | `cpuNanos` | `analyze.py` line 154: summed over all processes / checkouts | `outcomes.<build>.cpu_ms_per_checkout` |
| USD per million | CPU per checkout | | `analyze.py` lines 146 and 171, at USD 0.0425 per vCPU-hour | `outcomes.<build>.usd_per_million_checkouts` |
| wasted wait (DMC) | caller wait and callee work | | `analyze.py` line 160: `max(0, wait - callee handling time)` summed over sync calls | `outcomes.<build>.dmc_wasted_ms_per_checkout` |
| blast radius | `run_experiment.py` line 223: stop each process, send 40 journeys, count failures | `drills.<process>.failed_share` | `analyze.py` line 177: mean over processes | `outcomes.<build>.blast_radius` |
| AUC | every boundary's score and its build | | `fulcrum_score.py` line 38, `rank_auc()` | `auc` |
| worked steps | the stored values above | | `harness/worked_examples.py` | `results/worked.json` |
| Khan-family tests | the stored values above | | `harness/khan_family.py` | `results/khan_family.json` |

Counts written by hand in the prose, each with its source: which modules each feature touched
(`changesets/*.patch`, listed by `tools/make_change_folders.py`); 14 deployables in build 02 (13 services
and the database process, `02-distributed-monolith/`); 3 of 7 features editing the shared library
(`F01`, `F02`, `F03` patches); the KM3 level (section 3.9).

Raw files: `results/raw/<build>-run1.json` (loopback) and `results/raw/<build>-run1-hop1000.json`
(1 ms hop). Summaries: `results/summary.json` and `results/summary-hop1000.json`.

### 3.1 E from the probes

A probe in every JVM times each incoming request (the callee's own work) and each outgoing call (the
caller's wait). For an event hand-off the caller waits only for the outbox insert, so E = 1 by
construction; on synchronous boundaries alone E separates the builds with AUC {{robust.sync_only_E_auc|.3f}}.
Callee time includes CPU queueing on the shared machine, and in build 02 the JDBC time to the shared
database counts as callee work.

- **dm-checkout → dm-price:** E = {{calc.examples.dm-checkout -> dm-price.self|.3f}} / {{calc.examples.dm-checkout -> dm-price.blocked|.3f}} = **{{calc.examples.dm-checkout -> dm-price.E|.3f}}**, called {{calc.examples.dm-checkout -> dm-price.calls}} times per checkout (once per cart line). About half of every call is HTTP stack, serialization and scheduling on one machine.
- **ms-ordering → ms-inventory:** E = {{calc.examples.ms-ordering -> ms-inventory.self|.3f}} / {{calc.examples.ms-ordering -> ms-inventory.blocked|.3f}} = **{{calc.examples.ms-ordering -> ms-inventory.E|.3f}}**, called once per checkout for the whole cart.

Mean E over synchronous boundaries: **{{calc.estate.distributed-monolith.mean_E_sync|.2f}}** in the
distributed monolith, **{{calc.estate.microservices.mean_E_sync|.2f}}** in microservices.

### 3.2 S from seven real feature changes

Seven ordinary product changes were made in all three builds, each built, tested and recorded as a
patch. A change to a shared library counts against every service that depends on it.

| Feature | Distributed monolith edits | Microservices edits |
|---|---|---|
| F01 gift message | checkout-svc, order-svc, platform-common | ordering-svc |
| F02 tax holiday | platform-common, tax-svc | pricing-svc |
| F03 fuel surcharge | platform-common | fulfilment-svc, ordering-svc |
| F04 free shipping for GOLD | checkout-svc | ordering-svc |
| F05 high-value fraud review | fraud-svc | ordering-svc, payment-svc |
| F06 longer holds in slow regions | inventory-svc | inventory-svc |
| F07 tracking number | order-svc | ordering-svc |

- **dm-checkout → dm-customer:** {{calc.examples.dm-checkout -> dm-customer.S_touched}} features touched dm-customer (all through platform-common), {{calc.examples.dm-checkout -> dm-customer.S_co}} of them also touched another service: S = 1 − {{calc.examples.dm-checkout -> dm-customer.S_co}}/{{calc.examples.dm-checkout -> dm-customer.S_touched}} = **{{calc.examples.dm-checkout -> dm-customer.S|.2f}}**.
- **ms-ordering → ms-inventory:** {{calc.examples.ms-ordering -> ms-inventory.S_touched}} feature touched ms-inventory (F06) and nothing else: S = **{{calc.examples.ms-ordering -> ms-inventory.S|.2f}}**.

![Deployables per feature](img/local-changes.svg)

### 3.3 L from the coupling surface

L = min(1, (shared domain types + sync dependencies + sync callers + 0.5 × event links) / 20).

- **dm-checkout → dm-customer:** 5 shared domain types + 0 dependencies + 3 sync callers + 0 events = 8, so L = 8 / 20 = **{{calc.examples.dm-checkout -> dm-customer.L|.2f}}**.
- **ms-ordering → ms-customer (event):** 0 + 0 + 0 + 0.5 × 1 = 0.5, so L = **{{calc.examples.ms-ordering -> ms-customer (event).L|.3f}}**.

Team capacity is constant here, so by the paper's Proposition 7 this L is structural and is reported
as structural.

### 3.4 The score and RVx, step by step

**dm-checkout → dm-customer**

- score = ({{calc.examples.dm-checkout -> dm-customer.E|.3f}} + {{calc.examples.dm-checkout -> dm-customer.S|.3f}} + 1 − {{calc.examples.dm-checkout -> dm-customer.L|.3f}}) / 3 = **{{calc.examples.dm-checkout -> dm-customer.score|.3f}}**, banded {{calc.examples.dm-checkout -> dm-customer.band}}
- RVx_raw = {{calc.examples.dm-checkout -> dm-customer.E|.3f}}^1.2 × {{calc.examples.dm-checkout -> dm-customer.S|.3f}} / ({{calc.examples.dm-checkout -> dm-customer.L|.3f}}^0.8 + 0.1) = {{calc.examples.dm-checkout -> dm-customer.rvx_raw|.3f}}, so RVx = **{{calc.examples.dm-checkout -> dm-customer.rvx|.3f}}**. Weakest signal: {{calc.examples.dm-checkout -> dm-customer.weakest}}.

**ms-ordering → ms-inventory**

- score = ({{calc.examples.ms-ordering -> ms-inventory.E|.3f}} + {{calc.examples.ms-ordering -> ms-inventory.S|.3f}} + 1 − {{calc.examples.ms-ordering -> ms-inventory.L|.3f}}) / 3 = **{{calc.examples.ms-ordering -> ms-inventory.score|.3f}}**, banded {{calc.examples.ms-ordering -> ms-inventory.band}}
- RVx_raw = {{calc.examples.ms-ordering -> ms-inventory.rvx_num|.3f}} / {{calc.examples.ms-ordering -> ms-inventory.rvx_den|.3f}} = {{calc.examples.ms-ordering -> ms-inventory.rvx_raw|.3f}}, so RVx = **{{calc.examples.ms-ordering -> ms-inventory.rvx|.3f}}**. Weakest signal: {{calc.examples.ms-ordering -> ms-inventory.weakest}}.

### 3.5 Khan's Law on a measured boundary

Starting from ms-ordering → ms-inventory as measured, change exactly one signal:

| Case | Score | Band | RVx |
|---|---|---|---|
| as measured | {{calc.whatif.measured.score|.3f}} | {{calc.whatif.measured.band}} | {{calc.whatif.measured.rvx|.3f}} |
| E falls to 0.10 | {{calc.whatif.lowE.score|.3f}} | {{calc.whatif.lowE.band}} | {{calc.whatif.lowE.rvx|.3f}} |
| S falls to 0 | {{calc.whatif.noS.score|.3f}} | {{calc.whatif.noS.band}} | {{calc.whatif.noS.rvx|.3f}} |
| L rises to 1.0 | {{calc.whatif.highL.score|.3f}} | {{calc.whatif.highL.band}} | {{calc.whatif.highL.rvx|.3f}} |

RVx shows the paper's asymmetry: S failing collapses it to 0 and E failing cuts it by about
70%, while L failing only lowers it to the at-risk band. The equal-weight score keeps every single
failure in the at-risk band, which is why the weakest signal, not the total, names the fix.

### 3.6 Distributed-Monolith Cost

Summed over every synchronous boundary, wasted wait per checkout = Σ calls × (caller wait − callee
handling time), so time a callee spends waiting on its own downstream call is counted once, at that
downstream link = **{{calc.estate.distributed-monolith.dmc_ms|.1f}} ms** in the distributed monolith and
**{{calc.estate.microservices.dmc_ms|.1f}} ms** in microservices. At N = 10,000,000 checkouts a
month, W = N × t_total × (1 − E) comes to **{{calc.dmc.distributed-monolith.W_hours|,.0f}}** against
**{{calc.dmc.microservices.W_hours|,.0f}}** wasted request-hours, with no price assumption.

### 3.7 Cost

USD per million checkouts = CPU ms per checkout / 1000 × 1,000,000 / 3600 × USD 0.0425 per vCPU-hour:
monolith **${{calc.cost.monolith.usd_per_million|.2f}}**, distributed monolith
**${{calc.cost.distributed-monolith.usd_per_million|.2f}}**, microservices
**${{calc.cost.microservices.usd_per_million|.2f}}**. CPU is summed over every process, so the
distributed monolith pays for its 14 JVMs. Memory, instances, network and on-call time come on top.

### 3.8 Saga Complexity Score

I = i / (i + 5): **{{calc.scs.distributed-monolith.I|.3f}}** for the distributed monolith's
{{calc.scs.distributed-monolith.i|.1f}} interactions against **{{calc.scs.microservices.I|.3f}}** for
microservices' {{calc.scs.microservices.i|.0f}}. C and R are the same business transaction in both
builds, so only the interaction term differs.

### 3.9 KM3 estate reading

| Estate | Boundaries | DM band | At risk | Optimal | Mean score | Traffic-weighted | S = 0 |
|---|---|---|---|---|---|---|---|
| Distributed monolith | {{calc.estate.distributed-monolith.n}} | {{calc.estate.distributed-monolith.bands.distributed-monolith}} | {{calc.estate.distributed-monolith.bands.at-risk}} | {{calc.estate.distributed-monolith.bands.optimal}} | {{calc.estate.distributed-monolith.mean|.3f}} | {{calc.estate.distributed-monolith.traffic_weighted|.3f}} | {{calc.estate.distributed-monolith.s_zero}} |
| Microservices | {{calc.estate.microservices.n}} | {{calc.estate.microservices.bands.distributed-monolith}} | {{calc.estate.microservices.bands.at-risk}} | {{calc.estate.microservices.bands.optimal}} | {{calc.estate.microservices.mean|.3f}} | {{calc.estate.microservices.traffic_weighted|.3f}} | {{calc.estate.microservices.s_zero}} |

The distributed monolith's weakest signal is S on every boundary, so one estate-level remedy, stop
sharing the model, addresses all of them. This harness takes a team to KM3 Level 2 (instrumented).

### 3.10 The Fulcrum loop, run on ShopCore

1. **Sense:** probe timings, seven patches and the code's links on build 02; 15 boundaries scored.
2. **Decide:** {{calc.estate.distributed-monolith.bands.distributed-monolith}} in the monolith band, {{calc.estate.distributed-monolith.bands.at-risk}} at risk, none optimal; weakest signal S everywhere, low E on per-line calls.
3. **Actuate:** re-cut by bounded context, own the data, drop the shared library, batch the three calls that must stay synchronous, move the rest to an outbox.
4. **Verify:** build 03 re-measured, mean score {{calc.estate.distributed-monolith.mean|.3f}} → {{calc.estate.microservices.mean|.3f}}, {{calc.estate.microservices.bands.optimal}} of {{calc.estate.microservices.n}} optimal. Verify also flagged two seams the redesign did not fix: ordering to payment and ordering to fulfilment.

## Part 4. The proof

### 4.1 Pre-registered checks

Fixed before the measured run (2,000 seeded journeys at 16 concurrent users, then a failure drill per
process; repeated with 1,000 journeys and a modelled 1 ms hop on every remote call):

| Check | Claim | Result |
|---|---|---|
| H1 | every microservices boundary scores above every distributed-monolith boundary | **{{local.checks.H1.pass}}** (AUC {{local.auc.deployment score|.3f}}) |
| H2 | the diagnostic RVx agrees | **{{local.checks.H2.pass}}** (AUC {{local.auc.RVx (diagnostic)|.3f}}) |
| H3 | no distributed-monolith boundary banded optimal, no microservices boundary banded distributed monolith | **{{local.checks.H3.pass}}** |
| H4 | the distributed monolith is worse on p95, CPU, blast radius and wasted wait | **{{local.checks.H4.pass}}** |
| H5 | the score separates at least as well as counting calls | **{{local.checks.H5.pass}}** (calls alone: AUC {{local.auc.baseline: -calls per checkout|.3f}}) |

### 4.2 Outcomes

| | Monolith | Distributed monolith | Microservices |
|---|---|---|---|
| processes | {{local.outcomes.monolith.processes}} | {{local.outcomes.distributed-monolith.processes}} | {{local.outcomes.microservices.processes}} |
| checkout p50 / p95 (ms) | {{local.outcomes.monolith.p50_ms|.0f}} / {{local.outcomes.monolith.p95_ms|.0f}} | {{local.outcomes.distributed-monolith.p50_ms|.0f}} / {{local.outcomes.distributed-monolith.p95_ms|.0f}} | {{local.outcomes.microservices.p50_ms|.0f}} / {{local.outcomes.microservices.p95_ms|.0f}} |
| checkouts per second | {{local.outcomes.monolith.throughput_rps|.0f}} | {{local.outcomes.distributed-monolith.throughput_rps|.1f}} | {{local.outcomes.microservices.throughput_rps|.1f}} |
| CPU ms per checkout | {{local.outcomes.monolith.cpu_ms_per_checkout|.0f}} | {{local.outcomes.distributed-monolith.cpu_ms_per_checkout|.0f}} | {{local.outcomes.microservices.cpu_ms_per_checkout|.0f}} |
| sync calls per checkout | 0 | {{local.outcomes.distributed-monolith.remote_calls_per_checkout|.1f}} | {{local.outcomes.microservices.remote_calls_per_checkout|.0f}} |
| wasted wait per checkout (ms) | 0 | {{local.outcomes.distributed-monolith.dmc_wasted_ms_per_checkout|.1f}} | {{local.outcomes.microservices.dmc_wasted_ms_per_checkout|.1f}} |
| failed journeys under load | {{local.outcomes.monolith.failed}} | {{local.outcomes.distributed-monolith.failed}} | {{local.outcomes.microservices.failed}} |
| blast radius (mean failed share over the drilled processes: 12 in build 02, 7 in build 03) | n/a | {{local.outcomes.distributed-monolith.blast_radius|pct}} | {{local.outcomes.microservices.blast_radius|pct}} |

![Latency](img/local-latency.svg)
![CPU](img/local-cpu.svg)
![Calls](img/local-calls.svg)
![Wasted wait](img/local-wasted.svg)
![Blast radius](img/local-blast.svg)

**Resilience.** Stopping notification, customer or fulfilment did not fail a single microservices
checkout; their events waited in the outbox. Catalog is not called during a journey at all (ordering
serves reads from its replica), so stopping it cannot fail one. In the distributed monolith, stopping
any service except notification, or the shared database, failed every checkout.

**With a modelled network hop.** I asked the probe for {{robust.hop.requested_ms|.0f}} ms per remote call; on this
Windows machine each fast call actually gained a median of {{robust.hop.fast_call_median_added_ms|.1f}} ms
({{robust.hop.fast_call_min_added_ms|.1f}} to {{robust.hop.fast_call_max_added_ms|.1f}} ms), most likely from timer
resolution, so read this run as a heavy-network sensitivity check. Wasted wait per checkout rose to
**{{hop.outcomes.distributed-monolith.dmc_wasted_ms_per_checkout|.0f}} ms** in the distributed
monolith and **{{hop.outcomes.microservices.dmc_wasted_ms_per_checkout|.0f}} ms** in microservices,
and the distributed monolith still used **{{hop.derived.cpu_dm_over_ms|x}}** the CPU. The p95 ratio moved from
{{local.derived.p95_dm_over_ms|x}} to {{hop.derived.p95_dm_over_ms|x}} on half as many journeys, within what one run can
resolve. No cross-machine network was measured in either run.

### 4.3 What Fulcrum said

![Scores](img/local-scores.svg)

| Scorer | AUC (1.0 = perfect) |
|---|---|
| deployment score | {{local.auc.deployment score|.3f}} |
| RVx (diagnostic) | {{local.auc.RVx (diagnostic)|.3f}} |
| E only | {{local.auc.E only|.3f}} |
| S only | {{local.auc.S only|.3f}} |
| 1 − L only | {{local.auc.1-L only|.3f}} |
| baseline: −calls per checkout | {{local.auc.baseline: -calls per checkout|.3f}} |

**How much of the separation is built in.** 1 − L alone separated the builds perfectly, because L
counts imports from the shared library that only build 02 has, and S charges every shared-library edit
to all of build 02's deployables. `harness/robustness.py` switches those rules off:

| Variant | Score AUC | RVx AUC |
|---|---|---|
| as built | {{robust.as_built.score_auc|.3f}} | {{robust.as_built.rvx_auc|.3f}} |
| L without shared domain types | {{robust.no_shared_types_in_L.score_auc|.3f}} | {{robust.no_shared_types_in_L.rvx_auc|.3f}} |
| S from directly edited modules only | {{robust.direct_edits_only_S.score_auc|.3f}} | {{robust.direct_edits_only_S.rvx_auc|.3f}} |
| both rules off | {{robust.both_removed.score_auc|.3f}} | {{robust.both_removed.rvx_auc|.3f}} |

The shared library is part of what makes build 02 a distributed monolith, so counting it is the
point of the method. The table shows that the runtime signal and the direct co-change still separate
the builds without it, with less margin. Read {{local.auc.deployment score|.2f}} as the instrument reporting
the design I built.

### 4.4 Why H1 and H2 failed

ms-ordering → ms-payment scored **{{calc.examples.ms-ordering -> ms-payment.score|.3f}}**:
E = {{calc.examples.ms-ordering -> ms-payment.E|.3f}}, L = {{calc.examples.ms-ordering -> ms-payment.L|.3f}},
but S = {{calc.examples.ms-ordering -> ms-payment.S|.2f}} because feature F05 (fraud review for
high-value orders) had to change both ordering and payment. dm-checkout → dm-inventory scored
**{{calc.examples.dm-checkout -> dm-inventory.score|.3f}}**. So one good boundary sits below the best
bad ones. RVx multiplies by S and returns {{calc.examples.ms-ordering -> ms-payment.rvx|.3f}}: the
soft weakest-link collapse of Proposition 3, which also pulls good and bad boundaries together. It rests on
one feature (F05), so it is a seam to watch rather than an established weakness. I report both strict
checks as missed rather than changing them after the fact.

### 4.6 The falsification check, and how Fulcrum compares with established metrics

Before the run I wrote three ways this result could be wrong (see "How to falsify this"). Check 2 says
the claim fails if, with the shared-library rules removed from S and L, the score separates the builds
no better than counting calls. **That check was triggered:** with both rules off the score's AUC is
**{{robust.both_removed.score_auc|.3f}}** and RVx's is {{robust.both_removed.rvx_auc|.3f}}, against
{{local.auc.baseline: -calls per checkout|.3f}} for counting calls.

To put that in context, the same boundaries scored with established coupling metrics, using tie-aware
AUC (a tie counts one half) and DeLong 95% intervals (`harness/baselines.py`):

| Scorer | AUC | 95% interval | misordered pairs | tied pairs |
|---|---|---|---|---|
| Fulcrum deployment score, as built | {{base.Fulcrum deployment score (as built).auc|.3f}} | {{base.Fulcrum deployment score (as built).lo|.2f}} to {{base.Fulcrum deployment score (as built).hi|.2f}} | {{base.Fulcrum deployment score (as built).misordered}} | {{base.Fulcrum deployment score (as built).ties}} |
| Fulcrum RVx, as built | {{base.Fulcrum RVx (as built).auc|.3f}} | {{base.Fulcrum RVx (as built).lo|.2f}} to {{base.Fulcrum RVx (as built).hi|.2f}} | {{base.Fulcrum RVx (as built).misordered}} | {{base.Fulcrum RVx (as built).ties}} |
| Fulcrum score, shared-library rules off | {{base.Fulcrum score, shared-library rules off.auc|.3f}} | {{base.Fulcrum score, shared-library rules off.lo|.2f}} to {{base.Fulcrum score, shared-library rules off.hi|.2f}} | {{base.Fulcrum score, shared-library rules off.misordered}} | {{base.Fulcrum score, shared-library rules off.ties}} |
| fewer calls per checkout | {{base.baseline: fewer calls per checkout.auc|.3f}} | {{base.baseline: fewer calls per checkout.lo|.2f}} to {{base.baseline: fewer calls per checkout.hi|.2f}} | {{base.baseline: fewer calls per checkout.misordered}} | {{base.baseline: fewer calls per checkout.ties}} |
| lower synchronous fan-in + fan-out (structural coupling) | {{base.baseline: lower sync fan-in + fan-out.auc|.3f}} | {{base.baseline: lower sync fan-in + fan-out.lo|.2f}} to {{base.baseline: lower sync fan-in + fan-out.hi|.2f}} | {{base.baseline: lower sync fan-in + fan-out.misordered}} | {{base.baseline: lower sync fan-in + fan-out.ties}} |
| lower logical coupling (co-changes, direct edits) | {{base.baseline: lower logical coupling (co-changes).auc|.3f}} | {{base.baseline: lower logical coupling (co-changes).lo|.2f}} to {{base.baseline: lower logical coupling (co-changes).hi|.2f}} | {{base.baseline: lower logical coupling (co-changes).misordered}} | {{base.baseline: lower logical coupling (co-changes).ties}} |
| no shared-library dependency (shared-model smell) | {{base.baseline: no shared-library dependency.auc|.3f}} | {{base.baseline: no shared-library dependency.lo|.2f}} to {{base.baseline: no shared-library dependency.hi|.2f}} | {{base.baseline: no shared-library dependency.misordered}} | {{base.baseline: no shared-library dependency.ties}} |

**What this means.** In ShopCore the two builds differ above all in one design decision, the shared
model library, and a single smell check ("does the callee import the shared library?") separates them
perfectly. Fulcrum detects that decision through L and S, which is what it is designed to do, but this
experiment cannot show that E and direct co-change add information beyond call counts and structural
coupling: with only {{base._n.dm}} and {{base._n.ms}} boundaries, one design difference and seven features, the
intervals are wide and the groups are separated by construction. The honest claim is therefore:

- **Shown here:** the instrument is computable end to end on real code, its arithmetic and properties
  hold, and it flags a shared-model distributed monolith and names the remedy.
- **Not shown here:** that the composite beats simpler coupling metrics. That needs boundaries whose
  quality is labelled independently of the signals, from systems that differ in more than one decision,
  which is the organic-production study the paper designs (H2).

### 4.7 Open-loop load with repeats

A closed loop (16 users, each waiting for a reply before the next request) understates tail latency.
So I also ran each build {{open.builds.monolith.p95.n}} times with **open-loop** load: journeys arrive at a fixed
{{open.rate|.0f}} per second whatever happened to earlier ones, and latency is measured from each
journey's intended start, so waiting for a free worker counts (`--rate`, `harness/run_experiment.py`).

| Build | p95 checkout ms, mean (95% interval) | CPU ms per checkout, mean (95% interval) | failed journeys |
|---|---|---|---|
| Monolith | {{open.builds.monolith.p95.mean|.0f}} ({{open.builds.monolith.p95.lo|.0f}} to {{open.builds.monolith.p95.hi|.0f}}) | {{open.builds.monolith.cpu.mean|.0f}} ({{open.builds.monolith.cpu.lo|.0f}} to {{open.builds.monolith.cpu.hi|.0f}}) | {{open.builds.monolith.failed}} of {{open.builds.monolith.journeys}} |
| Distributed monolith | {{open.builds.distributed-monolith.p95.mean|.0f}} ({{open.builds.distributed-monolith.p95.lo|.0f}} to {{open.builds.distributed-monolith.p95.hi|.0f}}) | {{open.builds.distributed-monolith.cpu.mean|.0f}} ({{open.builds.distributed-monolith.cpu.lo|.0f}} to {{open.builds.distributed-monolith.cpu.hi|.0f}}) | {{open.builds.distributed-monolith.failed}} of {{open.builds.distributed-monolith.journeys}} |
| Microservices | {{open.builds.microservices.p95.mean|.0f}} ({{open.builds.microservices.p95.lo|.0f}} to {{open.builds.microservices.p95.hi|.0f}}) | {{open.builds.microservices.cpu.mean|.0f}} ({{open.builds.microservices.cpu.lo|.0f}} to {{open.builds.microservices.cpu.hi|.0f}}) | {{open.builds.microservices.failed}} of {{open.builds.microservices.journeys}} |
| **Distributed monolith ÷ microservices** | **{{open.ratios.p95_dm_over_ms.mean|.1f}}x** ({{open.ratios.p95_dm_over_ms.lo|.1f}} to {{open.ratios.p95_dm_over_ms.hi|.1f}}) | **{{open.ratios.cpu_dm_over_ms.mean|.1f}}x** ({{open.ratios.cpu_dm_over_ms.lo|.1f}} to {{open.ratios.cpu_dm_over_ms.hi|.1f}}) | |

At this arrival rate the distributed monolith fell behind: journeys queued and some timed out,
while the monolith and microservices kept up. In every repeat its p95 was at least
**{{open.ratios.p95_dm_over_ms.min|.0f}}x** the microservices' (range {{open.ratios.p95_dm_over_ms.min|.1f}}x to
{{open.ratios.p95_dm_over_ms.max|.1f}}x); with three repeats on a shared machine the interval on the mean is wide,
so the per-run range is the better summary. The CPU ratio is smaller than in the closed-loop run
because at a fixed arrival rate every build runs for the same time, so the idle CPU of 14 JVMs against
8 counts in both. A closed loop cannot show this, because it slows the
arrivals down to whatever the system can serve. These runs shared the machine with other workloads (CPU about 70% busy before the run), so absolute
latencies are higher than in the main run; each repeat ran the three builds back to back under the same
conditions, which is what the ratios compare. The load generator still ran on the same machine.

### 4.5 Questions a reviewer should ask

| Question | Answer |
|---|---|
| Is build 02 a strawman? | Every decision in 2.3 is common migration practice, and it passes the same journeys with zero failures. |
| Was the score tuned after seeing the data? | Definitions, weights, bands and H1 to H5 were written before the measured run and not changed; H1 and H2 missed and are reported. The record is in this folder, not externally timestamped; the next run's protocol will be deposited with a hash first. |
| Loopback hides network cost. | It does, which favours build 02; 14 JVMs on one machine add CPU contention, which penalizes it. Section "How this is validated on AWS" lists what each run can and cannot show. |
| One run only? | One full measured run per setting. `harness/run_experiment.py --repeats 5` and `harness/repeats_summary.py` add mean and 95% intervals; they need an otherwise idle machine. Next after that: open-loop load and a separate load-generator host. |
| Seven features is a short history. | Yes, and it is why ordering to payment hit S = 0. Real estates should use 6 to 12 months. |
| Is L really cognitive load? | No. Capacity is constant, so L is structural (Proposition 7). |
| Does this prove RVx predicts production outcomes? | No. It is a known-groups test; the paper's organic-production study (H2) is still to be run. |
| Does the composite beat simpler metrics? | Not in this experiment: with the shared-library rules off it is below counting calls (section 4.6). |

## Part 5. Every Khan-family contribution, tested on ShopCore

The paper's Appendix E names fifteen contributions. Below, each one gets its claim, the formula, the
numbers from this run substituted into it, where those numbers come from, and a verdict. The verdicts
are computed by `harness/khan_family.py`:

- **tested-held**: a claim that could have failed on this data, checked, and it held.
- **partly held** / **partly applied**: the direction held or the method ran, but only part of the claim
  could be checked (D1: crossing overhead explains a minority of the latency gap; D6: only the
  interaction term of SCS was measured).
- **mixed**: held as built, not with the shared-library rules switched off (D2).
- **verified**: a mathematical property, confirmed numerically on every measured boundary.
- **illustrated**: a what-if computed from a measured boundary.
- **computed**: the quantity computed from measured data.
- **applied**: the method run end to end on this system.
- **harness ready**: the agentic experiment is built and runs on Amazon Bedrock (Part 9).

| ID | Contribution | Paper | Verdict |
|---|---|---|---|
| Law | Khan's Law of Service Granularity | Sec 3 | {{khan.law.verdict}} |
| D1 | The Granularity Paradox | Sec 3 | {{khan.D1.verdict}} |
| D2 | The RVx Index | Sec 5 | {{khan.D2.verdict}} |
| D3 | Soft weakest-link scoring, Propositions 1 to 7 | Sec 6 | {{khan.D3.verdict}} |
| D4 | Operational definition of a microservice | Sec 5.8 | {{khan.D4.verdict}} |
| D5 | The Fulcrum loop | Sec 8 | {{khan.D5.verdict}} |
| D6 | Saga Complexity Score | Sec 9 | {{khan.D6.verdict}} |
| D7 | KM3 maturity model | Sec 10 | {{khan.D7.verdict}} |
| D8 | Distributed-Monolith Cost | Sec 18.5 | {{khan.D8.verdict}} |
| D9 | Khan Microservice Granularity Pattern | App E.1 | {{khan.D9.verdict}} |
| D10 | RVx-A | Sec 11.5 | {{khan.D10.verdict}} |
| D11 | Model-tool mirroring hypothesis | Sec 11.5 | {{khan.D11.verdict}} |
| D12 | Verified Agentic Action | Sec 11.6 | {{khan.D12.verdict}} |
| D13 | Adaptive Tool Surfacing | Sec 11.7 | {{khan.D13.verdict}} |
| Corollary | Khan's Mirroring Corollary | Sec 11.5 | {{khan.corollary.verdict}} |

### Law: Khan's Law of Service Granularity ({{khan.law.verdict}})

**Claim.** A boundary is only as valuable as its weakest dimension.

**Test.** Take a measured healthy boundary, ms-ordering → ms-inventory (E = {{calc.examples.ms-ordering -> ms-inventory.E|.3f}},
S = {{calc.examples.ms-ordering -> ms-inventory.S|.3f}}, L = {{calc.examples.ms-ordering -> ms-inventory.L|.3f}},
from `results/summary.json`, `cuts[]`), and break exactly one signal, keeping the other two as measured.

- As measured: score = ({{calc.examples.ms-ordering -> ms-inventory.E|.3f}} + {{calc.examples.ms-ordering -> ms-inventory.S|.3f}} + 1 − {{calc.examples.ms-ordering -> ms-inventory.L|.3f}}) / 3 = **{{khan.law.numbers.measured_score|.3f}}**, optimal; RVx {{khan.law.numbers.measured_rvx|.3f}}.
- E → 0.10: score = (0.100 + {{calc.examples.ms-ordering -> ms-inventory.S|.3f}} + 1 − {{calc.examples.ms-ordering -> ms-inventory.L|.3f}}) / 3 = **{{khan.law.numbers.lowE_score|.3f}}**, no longer optimal; RVx {{khan.law.numbers.lowE_rvx|.3f}}.
- S → 0: score = ({{calc.examples.ms-ordering -> ms-inventory.E|.3f}} + 0 + 1 − {{calc.examples.ms-ordering -> ms-inventory.L|.3f}}) / 3 = **{{khan.law.numbers.noS_score|.3f}}**; RVx = {{calc.examples.ms-ordering -> ms-inventory.E|.3f}}^1.2 × 0 / ({{calc.examples.ms-ordering -> ms-inventory.L|.3f}}^0.8 + 0.1) = **{{khan.law.numbers.noS_rvx|.3f}}**.
- L → 1: score = ({{calc.examples.ms-ordering -> ms-inventory.E|.3f}} + {{calc.examples.ms-ordering -> ms-inventory.S|.3f}} + 1 − 1) / 3 = **{{khan.law.numbers.highL_score|.3f}}**; RVx {{khan.law.numbers.highL_rvx|.3f}}.

Breaking any single dimension removed the boundary from the optimal band, and in the distributed
monolith the weakest signal of all {{khan.law.numbers.dm_n}} boundaries is S ({{khan.law.numbers.dm_weakest_S}} of
{{khan.law.numbers.dm_n}}): good E did not save them. RVx shows the paper's stated asymmetry. E or S failing
collapses it; L failing lowers it to the at-risk band without collapsing it (Proposition 3 remark).

### D1: The Granularity Paradox ({{khan.D1.verdict}})

**Claim (Sec 3.3).** Cost ≈ k + m × o: a split crossed *m* times per transaction with per-crossing
overhead *o* adds m × o, and if the coupling stays, no independence is bought.

**Numbers.** *m* = sync calls per checkout (`outcomes.<build>.remote_calls_per_checkout`); m × o =
wasted wait per checkout (`outcomes.<build>.dmc_wasted_ms_per_checkout`); o = (m × o) / m.

- Distributed monolith: m = {{khan.D1.numbers.m_dm}}, o = {{khan.D1.numbers.mo_dm|.1f}} / {{khan.D1.numbers.m_dm}} = {{khan.D1.numbers.o_dm|.2f}} ms, so m × o = **{{khan.D1.numbers.mo_dm|.1f}} ms** per checkout.
- Microservices: m = {{khan.D1.numbers.m_ms}}, o = {{khan.D1.numbers.o_ms|.2f}} ms, so m × o = **{{khan.D1.numbers.mo_ms|.1f}} ms**.
- Median checkout: monolith {{khan.D1.numbers.p50_mono|.0f}} ms, distributed monolith {{khan.D1.numbers.p50_dm|.0f}} ms, microservices {{khan.D1.numbers.p50_ms|.0f}} ms.
- Independence bought: none. S = 0 on {{khan.D1.numbers.s_zero_dm}} of {{khan.D1.numbers.n_dm}} distributed-monolith boundaries, and a shared-model feature redeployed {{khan.D1.numbers.deploys_shared_feature}} deployables.

The distributed monolith paid {{khan.D1.numbers.mo_dm|.0f}} ms of crossing overhead per checkout against {{khan.D1.numbers.mo_ms|.0f}} ms,
and kept the coupling. That overhead is {{khan.D1.numbers.share_dm|pct}} of its median gap to the monolith; the rest is
queueing and CPU contention among 14 JVMs, which the k + m × o arithmetic does not model.

### D2: The RVx Index ({{khan.D2.verdict}}, with a caveat)

**Claim.** One bounded composite separates healthy boundaries from distributed monoliths.

**Numbers** (`summary.json`, `auc`): deployment score AUC **{{khan.D2.numbers.auc_score|.3f}}**, RVx
{{khan.D2.numbers.auc_rvx|.3f}}, E alone {{khan.D2.numbers.auc_E|.3f}}, S alone {{khan.D2.numbers.auc_S|.3f}}, and the
trivial baseline "fewer calls is better" {{khan.D2.numbers.auc_calls|.3f}}. The additive deployment score beat the
baseline as built; RVx was level with it ({{local.auc.RVx (diagnostic)|.3f}} against {{local.auc.baseline: -calls per checkout|.3f}}). With the
shared-library rules switched off, the score fell to {{khan.D2.numbers.rules_off_score|.3f}}, below the baseline, so the
verdict is mixed (section 4.6). The stricter pre-registered claim, perfect
separation (H1 and H2), failed; section 4.4 shows the two boundaries responsible.

### D3: Soft weakest-link scoring and Propositions 1 to 7 ({{khan.D3.verdict}})

Checked numerically on all **{{khan.D3.numbers.n}}** measured boundaries, with β = 1.2, α = 0.8, ε = 0.1:

| Proposition | Check on the measured boundaries | Result |
|---|---|---|
| 1 Boundedness | every RVx in [0, 10/11 = {{khan.D3.numbers.ceiling|.3f}}); highest measured {{khan.D3.numbers.max_rvx|.3f}} | {{khan.D3.numbers.p1}} |
| 2 Monotonicity | raise E or S by 0.01, or lower L by 0.01, on each boundary: RVx rose in {{khan.D3.numbers.p2_ok}} of {{khan.D3.numbers.p2_checks}} cases | {{khan.D3.numbers.p2_ok}} / {{khan.D3.numbers.p2_checks}} |
| 3 Weakest-link collapse | all {{khan.D3.numbers.n_zero_S}} boundaries with S = 0 have RVx = 0, whatever their E and L | {{khan.D3.numbers.p3}} |
| 4 Exponent identifiability | doubling every exponent kept the order of {{khan.D3.numbers.p4_agree}} of {{khan.D3.numbers.p4_pairs}} pairs; exact only when ε is negligible, as the paper says | near-exact |
| 5 Ceiling from ε | perfect E and S at the lowest measured L ({{khan.D3.numbers.p5_minL|.3f}}) give {{khan.D3.numbers.p5_val|.3f}}; the L → 0 limit is the cap itself, {{khan.D3.numbers.p5_limit|.3f}} | held |
| 6 Normalizer invariance | ranking with x/(1+x) equals ranking with 1 − e^(−x) on every boundary pair | {{khan.D3.numbers.p6}} |
| 7 Degradation | team capacity is constant here, so L is structural and reported as such | applies |

(A monotonicity step is skipped when that signal is already at its limit, E or S = 1 or L = 0, and on
boundaries with E or S = 0, where RVx is 0 by Proposition 3.)

### D4: Operational definition of a microservice ({{khan.D4.verdict}})

**Claim.** A boundary earns the name microservice when its value clearly exceeds the distributed
complexity it adds; otherwise it is a distributed-monolith fragment in function.

**Numbers** (`cuts[].band`): build 02 has {{khan.D4.numbers.dm_services}} services plus the database process (14 deployables)
and {{khan.D4.numbers.dm_n}} boundaries: **{{khan.D4.numbers.dm_fragments}}** in the distributed-monolith band,
**{{khan.D4.numbers.dm_optimal}}** optimal. Build 03 has {{khan.D4.numbers.ms_services}} services and
{{khan.D4.numbers.ms_n}} boundaries: **{{khan.D4.numbers.ms_fragments}}** fragments, **{{khan.D4.numbers.ms_optimal}}** optimal.
By the paper's definition, no boundary in build 02 clearly earns the name: it has 14 deployables
(13 services and the database process), and
every one of its boundaries is either a fragment or at risk.

### D5: The Fulcrum loop ({{khan.D5.verdict}})

Run once on ShopCore (section 3.10): mean score {{khan.D5.numbers.before_mean|.3f}} before, {{khan.D5.numbers.after_mean|.3f}}
after; optimal boundaries {{khan.D5.numbers.before_optimal}} → {{khan.D5.numbers.after_optimal}} of {{khan.D5.numbers.after_n}};
sync calls {{khan.D5.numbers.calls_before}} → {{khan.D5.numbers.calls_after}}. Verify kept the change and flagged
{{khan.D5.numbers.after_s_zero}} remaining seams with S = 0.

### D6: Saga Complexity Score ({{khan.D6.verdict}})

I = i / (i + 5), with i = sync interactions per checkout (`outcomes.<build>.remote_calls_per_checkout`):
distributed monolith {{khan.D6.numbers.i_dm}} / ({{khan.D6.numbers.i_dm}} + 5) = **{{khan.D6.numbers.I_dm|.3f}}**,
microservices {{khan.D6.numbers.i_ms}} / ({{khan.D6.numbers.i_ms}} + 5) = **{{khan.D6.numbers.I_ms|.3f}}**. With C and R the same
business transaction in both builds, SCS(DM) / SCS(MS) = {{khan.D6.numbers.ratio|.2f}}. Build 02 runs a
high-SCS saga as a synchronous chain with hand-written compensation; build 03 keeps 3 steps under one
coordinator and uses choreography for the rest, which is the split SCS points to. I counts
synchronous calls; counting events or distinct interactions narrows the ratio, and C and R were not
scored, so this is the interaction term only.

### D7: KM3 ({{khan.D7.verdict}})

Estate roll-up, weighted by calls per checkout: distributed monolith mean {{khan.D7.numbers.dm_mean|.3f}},
traffic-weighted {{khan.D7.numbers.dm_tw|.3f}}; microservices {{khan.D7.numbers.ms_mean|.3f}} and {{khan.D7.numbers.ms_tw|.3f}}.
Fix first, ranked by {{khan.D7.numbers.priority_rule}}: {{khan.D7.numbers.dm_first}} ({{khan.D7.numbers.dm_first_score|.3f}}) in build 02, and
{{khan.D7.numbers.ms_first}} ({{khan.D7.numbers.ms_first_score|.3f}}) in build 03. The harness reaches KM3
Level {{khan.D7.numbers.level}} (instrumented); Level 3 would need the score gating pull requests on a calibrated profile.

### D8: Distributed-Monolith Cost ({{khan.D8.verdict}})

W = N × t_total × (1 − E), summed over sync boundaries, is N × Σ calls × (wait − work). Per checkout:
**{{khan.D8.numbers.dm_ms|.1f}} ms** (recomputed) against {{khan.D8.numbers.measured_dm|.1f}} ms (stored by `analyze.py`) in the
distributed monolith, and **{{khan.D8.numbers.ms_ms|.1f}} ms** against {{khan.D8.numbers.measured_ms|.1f}} ms in microservices. At
N = 10,000,000 checkouts: **{{khan.D8.numbers.dm_h|,.0f}}** against **{{khan.D8.numbers.ms_h|,.0f}}** wasted request-hours. The
illustrative dollar overlay (CPU only) is ${{khan.D8.numbers.usd_dm|.2f}} against ${{khan.D8.numbers.usd_ms|.2f}} a month. The
wasted-time core is demonstrated; the causal saving (the paper's H4) needs a before-and-after
intervention on one live system.

### D9: The Khan Microservice Granularity Pattern ({{khan.D9.verdict}})

The umbrella method. In this experiment D2, D3, D4, D5, D6, D7 and D8 were all run on one system with
one data set, which is what the pattern describes.

### D10 to D13 and the Mirroring Corollary ({{khan.D10.verdict}} and {{khan.D11.verdict}})

These are the agentic contributions. Part 9 builds the experiment for them: an MCP tool server and an
LLM agent on Amazon Bedrock. The structural part of RVx-A is computed; the model run is pending, so no
accuracy, token or latency results are reported yet.

## Part 6. The benefits

| Build 03 against build 02 | Measured |
|---|---|
| p95 checkout | {{local.derived.p95_dm_over_ms|x}} faster |
| checkouts per second at the same 16 users | {{local.derived.tput_ms_over_dm|x}} higher (follows from latency) |
| compute per checkout | {{local.derived.cost_saving_ms_vs_dm_pct|.0f}}% less |
| blocking calls per checkout | {{local.outcomes.distributed-monolith.remote_calls_per_checkout|.0f}} → {{local.outcomes.microservices.remote_calls_per_checkout|.0f}} |
| checkouts lost while one process is down | {{local.outcomes.distributed-monolith.blast_radius|pct}} → {{local.outcomes.microservices.blast_radius|pct}} |
| deployables per feature | F01 14 → 1, F02 14 → 1, F03 14 → 2, F04 1 → 1, F05 1 → 2, F06 1 → 1, F07 1 → 1 |

The monolith was still the fastest and cheapest. Microservices are worth it when you need independent
deployment, scaling or failure isolation, not by default.

**Real-world cases that match.**

- **Amazon Prime Video** moved a stream-monitoring tool from distributed components into a single
  process and reported an infrastructure cost reduction of over 90%
  ([Prime Video Tech blog, March 2023, archived](https://web.archive.org/web/20230323220106/https://www.primevideotech.com/video-streaming/scaling-up-the-prime-video-audio-video-monitoring-service-and-reducing-costs-by-90), on one Video Quality Analysis monitoring tool; covered by
  [DevClass](https://www.devclass.com/ci-cd/2023/05/05/reduce-costs-by-90-by-moving-from-microservices-to-monolith-amazon-internal-case-study-raises-eyebrows/1621790) in May 2023;
  [Werner Vogels](https://www.allthingsdistributed.com/2023/05/monoliths-are-not-dinosaurs.html)). It was
  one service, not all of Prime Video.
- **Segment** (now part of Twilio; engineering blog, July 2018) consolidated over 140 per-destination services into one after shared-library changes
  had to be deployed across dozens of services
  ([Goodbye Microservices](https://www.twilio.com/en-us/blog/developers/best-practices/goodbye-microservices)).
- **Istio** 1.5 (March 2020) merged Pilot, Galley, Citadel and the sidecar injector into istiod because they
  were released, run and scaled together ([Istio blog](https://istio.io/latest/blog/2020/istiod/)). Mixer was
  deprecated rather than merged, and the per-pod proxy stays outside istiod.
- **Google's Service Weaver** (HotOS 2023) prototype reports up to 9× lower cost and 15× lower latency than a
  typical microservices deployment ([HotOS 2023 paper](https://sigops.org/s/conferences/hotos/2023/papers/ghemawat.pdf)) when every
  component runs in one process; its default multi-process deployment gained about 2 to 3×. The project moved to
  maintenance mode in December 2024 and was archived in 2025 ([project status](https://github.com/ServiceWeaver/weaver)), so read it as a research result.

**Where a team uses Fulcrum.** Before a split (estimate S and L from the monolith, model E from the
planned calls); on every pull request (which boundary got worse, and which signal); in CI/CD (a gate
on a calibrated band); and across the portfolio with KM3 (fix the lowest scores with the most traffic
first).

## Part 7. What each build costs on a single server, on containers and on serverless

Section 3.7 priced CPU only. Teams choose a deployment model, so `harness/deploy_cost.py` prices each
build three ways from its **measured per-service profile** (`results/raw/<build>-run1.json`: CPU,
heap, requests received, handling time and own work per process). Prices are illustrative public list
prices in `harness/pricing.json`, with their source pages; no account or region is assumed, and every
figure scales linearly if you put in your own.

**Assumptions** (all are arguments): {{deploy.assumptions.checkouts_per_month|,.0f}} checkout journeys a
month, sized for a peak of {{deploy.assumptions.peak_per_s|.0f}} journeys per second at
{{deploy.assumptions.target_util|pct}} CPU utilization, {{deploy.assumptions.replicas}} copies of everything
for availability, {{deploy.assumptions.fn_memory_mb|.0f}} MB functions. Servers and tasks are provisioned for the peak
around the clock, while functions are billed per use at the monthly volume, so serverless is the
cheapest column partly by construction. The serverless column prices no database; build 02's shared
database would need a managed database on top.

| Build | Single server (2 VMs) | Containers (one task per process) | Serverless (one function per process) |
|---|---|---|---|
| Monolith | ${{deploy.summary.monolith.single_server|,.0f}} | ${{deploy.summary.monolith.containers|,.0f}} ({{deploy.builds.monolith.containers.task_count}} tasks) | ${{deploy.summary.monolith.serverless|,.0f}} |
| Distributed monolith | ${{deploy.summary.distributed-monolith.single_server|,.0f}} | ${{deploy.summary.distributed-monolith.containers|,.0f}} ({{deploy.builds.distributed-monolith.containers.task_count}} tasks) | ${{deploy.summary.distributed-monolith.serverless|,.0f}} |
| Microservices | ${{deploy.summary.microservices.single_server|,.0f}} | ${{deploy.summary.microservices.containers|,.0f}} ({{deploy.builds.microservices.containers.task_count}} tasks) | ${{deploy.summary.microservices.serverless|,.0f}} |
| **Distributed monolith ÷ microservices** | **{{deploy.ratios.single_server.dm_over_ms|x}}** | **{{deploy.ratios.containers.dm_over_ms|x}}** | **{{deploy.ratios.serverless.dm_over_ms|x}}** |

**How each column is computed.**

- **Single server:** vCPUs per VM = peak × CPU per journey ÷ utilization, at least 2. The distributed
  monolith needs {{deploy.builds.distributed-monolith.single_server.cpu_ms_per_journey|.0f}} ms of CPU per journey
  against {{deploy.builds.microservices.single_server.cpu_ms_per_journey|.0f}} ms, so {{deploy.builds.distributed-monolith.single_server.vcpu_per_vm}}
  vCPUs per VM against {{deploy.builds.microservices.single_server.vcpu_per_vm}}.
- **Containers:** each process gets a task at the next valid size above its own CPU share at peak,
  with memory for the 384 MB heap limit plus 256 MB overhead. Rounding every process up to a valid task
  size costs many small services more, and the distributed monolith runs
  {{deploy.builds.distributed-monolith.containers.task_count}} tasks.
- **Serverless:** every request a process receives is an invocation, billed for its whole handling
  time. Per checkout journey the distributed monolith makes
  **{{deploy.builds.distributed-monolith.serverless.invocations_per_journey|.1f}} invocations** billed for
  **{{deploy.builds.distributed-monolith.serverless.billed_ms_per_journey|,.0f}} ms**, of which
  **{{deploy.builds.distributed-monolith.serverless.billed_waiting_share|pct}} is a function waiting for another
  function**. Microservices: {{deploy.builds.microservices.serverless.invocations_per_journey|.1f}} invocations and
  {{deploy.builds.microservices.serverless.billed_ms_per_journey|,.0f}} ms. Monolith:
  {{deploy.builds.monolith.serverless.invocations_per_journey|.0f}} invocations and {{deploy.builds.monolith.serverless.billed_ms_per_journey|.0f}} ms.

**What this shows.**

1. **Serverless amplifies a distributed monolith the most in absolute waiting** ({{deploy.ratios.serverless.dm_over_ms|x}} the
   microservices bill, {{deploy.ratios.serverless.dm_over_mono|x}} the monolith's). Synchronous chains bill the
   caller and the callee for the same wall-clock time: {{deploy.builds.distributed-monolith.serverless.billed_waiting_ms_per_journey|,.0f}} ms of billed
   waiting per journey against {{deploy.builds.microservices.serverless.billed_waiting_ms_per_journey|,.0f}} ms for microservices. Prime Video's monitoring
   service met a related cost: per-step orchestration and data hand-offs between serverless components.
2. **Containers tax many processes.** Every process is rounded up to a valid task size and runs two
   copies, whether it is busy or not.
3. **On a single server the bill follows CPU**, so the gap is the CPU gap from section 4.2.
4. **The monolith is cheapest on every model.** Distribution must buy something (independent
   deployment, isolation, scaling) to be worth it.

**Limits of this model.** It prices a measured local profile; it was not run on those platforms. It
does not model cold starts, function CPU that scales with memory, container bin-packing, load
balancers, NAT or data transfer, or reserved and savings-plan discounts. Sizing for 50 journeys per
second extrapolates CPU linearly beyond the rate observed at 16 closed-loop users (capacity was not
measured). Run `python harness/deploy_cost.py --help` to change any assumption.

## Part 8. The Fulcrum pattern playbook: ten rules for anyone building microservices

Each rule comes from a measured difference between build 02 and build 03, names the Fulcrum signal that
catches its violation, and says what to do.

| # | Pattern | Violation looks like | Signal that catches it | Measured in ShopCore |
|---|---|---|---|---|
| 1 | **Score before you split.** Estimate S and L from the monolith's history and code, model E from the planned calls, before moving code. | splitting along tables or packages | S near 0 and high planned call count | build 02's cut: S = 0 on {{calc.estate.distributed-monolith.s_zero}} of {{calc.estate.distributed-monolith.n}} boundaries |
| 2 | **One service per bounded context, not per table.** | price, promotion and tax as three services | low E on many tiny calls | dm-price E = {{calc.examples.dm-checkout -> dm-price.E|.2f}}, ms-pricing E = {{local.cuts.ms-ordering -> ms-pricing.E|.2f}} |
| 3 | **Batch the aggregate.** Send the whole cart, not one call per line. | calls per request grow with the input size | calls per checkout, E | {{local.outcomes.distributed-monolith.remote_calls_per_checkout|.0f}} calls became {{local.outcomes.microservices.remote_calls_per_checkout|.0f}} |
| 4 | **Commit with an outbox.** Write the state change and its event in one local transaction. | compensation code and dual writes | blast radius, failure drills | {{local.outcomes.distributed-monolith.blast_radius|pct}} became {{local.outcomes.microservices.blast_radius|pct}} |
| 5 | **Replicate, don't call, for reference data.** Keep a read-only copy fed by events. | a remote read on every request | sync callers in L, drills | customer or catalog down: 0% of checkouts failed |
| 6 | **Own your contract.** No shared entity or DTO library. | one jar every service imports | S (shared-library changes), L (shared types) | a shared-model feature: 14 deployables became 1 |
| 7 | **Keep the critical path short and explicit.** Only steps that must succeed before the reply are synchronous. | everything on the request path | blast radius | 3 of 7 microservices can fail a checkout, by design |
| 8 | **Never chain synchronous functions on serverless.** | function A waits on B waits on C | E, wasted wait, billed waiting time | modelled: {{deploy.builds.distributed-monolith.serverless.billed_waiting_ms_per_journey|,.0f}} ms of billed waiting per journey against {{deploy.builds.microservices.serverless.billed_waiting_ms_per_journey|,.0f}} ms |
| 9 | **Gate the boundary in CI.** Fail or flag a pull request that lowers a boundary's score. | regressions found in production | the deployment score and its weakest signal | F01 editing the shared library would be flagged against 13 services |
| 10 | **Re-measure after every redesign and watch the seams it flags.** | celebrating a redesign without verifying | the Fulcrum loop's Verify step | ordering to payment and ordering to fulfilment still have S = 0 |

**Choosing a deployment model with the same signals.**

- Mostly in-process work and one team: a **monolith on a single server** is the cheapest and fastest
  option here.
- High E and high S boundaries with independent scaling needs: **containers**, with services sized so
  the per-task minimum does not dominate.
- Event-driven, high-E, independent units with spiky load: **serverless**, but only with batched calls
  and events between functions, never synchronous chains (rule 8).
- Low E or low S anywhere: fix the boundary first. On every model here the distributed monolith costs
  {{deploy.ratios.single_server.dm_over_ms|x}} to {{deploy.ratios.serverless.dm_over_ms|x}} what microservices cost for the same work.

## Part 9. Fulcrum for AI agents, LLMs and MCP

**Status: proposal with a working harness.** The surfaces and their structural RVx-A terms are measured.
The Bedrock run that measures accuracy, tokens and latency has not been run yet, so this part reports
no agent results.

The paper's agentic extension (Sec 11.4 to 11.7) says an agent with too many overlapping tools behaves
like a distributed monolith: extra round trips, confused tool choice, an overloaded context. The
`agentic/` folder tests that on ShopCore's own business. An LLM agent quotes and checks out carts
through a **Model Context Protocol** server (stdio transport, `tools/list` and `tools/call`; it uses the
2025-06-18 `initialize` lifecycle, which the 2026-07-28 revision replaces with sessionless discovery), and only
the tool surface changes, the way only the
service boundaries changed between builds 02 and 03.

### 9.1 The four tool surfaces

| Surface | Tools | Schema tokens | S_a (tool distinctness) | L_a (context load) | Mirrors |
|---|---|---|---|---|---|
| bounded | {{agent.surfaces.bounded.tools}} | {{agent.surfaces.bounded.schema_tokens_est}} | {{agent.surfaces.bounded.S_a|.2f}} | {{agent.surfaces.bounded.L_a_est|.2f}} | build 03: one batched tool per bounded context |
| sprawl | {{agent.surfaces.sprawl.tools}} | {{agent.surfaces.sprawl.schema_tokens_est}} | {{agent.surfaces.sprawl.S_a|.2f}} | {{agent.surfaces.sprawl.L_a_est|.2f}} | build 02: per-table tools with duplicates |
| noisy | {{agent.surfaces.noisy.tools}} | {{agent.surfaces.noisy.schema_tokens_est}} | {{agent.surfaces.noisy.S_a|.2f}} | {{agent.surfaces.noisy.L_a_est|.2f}} | a tool estate grown without governance |
| adaptive | {{agent.surfaces.adaptive.tools}} of {{agent.surfaces.noisy.tools}} | {{agent.surfaces.adaptive.schema_tokens_est}} | {{agent.surfaces.adaptive.S_a|.2f}} | {{agent.surfaces.adaptive.L_a_est|.2f}} | Adaptive Tool Surfacing (D13) |

S_a = 1 − share of visible tools with a functional duplicate (`get_price`, `lookup_price`,
`get_price_legacy` answer the same question; `get_promotion_v2` returns a stale feed). L_a = schema
tokens ÷ an attention budget of {{agent.budget_tokens|,.0f}} tokens. Both are measured from the
surfaces themselves (`agentic/analyze_agentic.py`). For the adaptive surface, S_a is computed on the 12
tools actually surfaced for a quote and a checkout task: retrieval picks the relevant tools, duplicates
included, so S_a falls even though L_a falls. Going from 4 to {{agent.surfaces.noisy.tools}} tools multiplies
the schema the model must carry in every turn by about ten, and Adaptive Tool Surfacing cuts it back
by three quarters before the model sees the task.

### 9.2 How each agentic contribution is run

| Contribution | Implementation in `agentic/` |
|---|---|
| D10 RVx-A | E_a from the model's own token counts and round trips, S_a and L_a from the surface; RVx-A = r ÷ (1 + r), r = E_a^1.2 × S_a ÷ (L_a^0.8 + 0.1) |
| D11 Model-tool mirroring | one model, the same 40 tasks, four surfaces; accuracy, tokens, latency and tool errors per surface |
| D12 Verified Agentic Action | the agent declares the order total; the MCP server compares it with the actual order, payment and reservations, and rolls the transaction back on any mismatch |
| D13 Adaptive Tool Surfacing | BM25-style retrieval keeps the {{agent.surfaces.adaptive.tools}} tools that best match each task |
| Mirroring Corollary | the agent's reliability compared across the four surface structures |

The correct answer for every task comes from an oracle over the same database, never from the model,
and every checkout is verified against the real rows it wrote.

### 9.3 Run it on Amazon Bedrock

```powershell
python agentic/agent.py --provider scripted --tasks 4        # offline self-test of the harness
python agentic/agent.py --provider bedrock --profile <your-profile> --region <your-region> --model <bedrock-model-id> --tasks 40
python agentic/analyze_agentic.py                             # RVx-A, accuracy, tokens, latency per surface
python harness/khan_family.py; python harness/write_article.py
```

The agent uses the Bedrock Converse API with tool use. The profile, region and model id are
arguments; none of them is stored in the repository. After the Bedrock run, `khan_family.py` marks
D10 to D13 as measured and this section fills in from `results/agentic/summary.json`.

### 9.4 The Fulcrum playbook for agents and MCP servers

1. **One tool per bounded context, batched.** `quote_cart` replaces seven per-table lookups, the way
   one pricing quote replaced price, promotion and tax calls in build 03.
2. **No duplicate tools.** Duplicates lower S_a and invite the model to pick a stale one.
3. **Budget the schema.** Keep L_a well below 1; every tool definition rides in every turn's prompt.
4. **Surface adaptively.** Retrieve the few relevant tools per task instead of exposing the whole estate.
5. **Verify before commit.** Have the agent declare the effect, compare it with the actual effect, and
   commit only on a match.
6. **Gate new tools in CI.** Score the server's RVx-A before a new tool ships, the same way a new service
   boundary is gated.
7. **Watch the estate (KM3-A).** Roll RVx-A up across every MCP server an agent fleet uses.

## Related work and how Fulcrum relates to it

Fulcrum combines signals that each have a literature of their own. These are the closest, and the
ones a comparison should use:

- **Structural coupling for microservices.** Panichella, Rahman and Taibi adapt structural coupling to
  microservices and validate it on 17 open-source projects
  ([CLOSER 2021](https://arxiv.org/abs/2103.04674)). The fan-in plus fan-out baseline in section 4.6 is the
  simplest form of this idea.
- **Logical (change) coupling.** Gall, Hajek and Jazayeri introduced coupling detected from release
  history ([ICSM 1998](https://ieeexplore.ieee.org/document/738508)). Fulcrum's S is a per-boundary form of it.
- **Decomposition quality.** Mono2Micro and later comparisons evaluate decompositions with Structural
  Modularity, Interface Number, Inter-partition Communication and Non-Extreme Distribution
  ([Mono2Micro](https://arxiv.org/abs/2107.09698); [a 2026 comparative evaluation](https://arxiv.org/abs/2601.23141)).
- **Microservice anti-patterns and smells.** Taibi, Lenarduzzi and Pahl's taxonomy of 20 anti-patterns
  includes wrong cuts and shared persistence ([Microservices Anti-patterns: A Taxonomy](https://arxiv.org/abs/1908.04101)).
  Arcan detects three microservice smells, including shared persistence
  ([TechDebt 2020](https://dl.acm.org/doi/10.1145/3387906.3388625)). The shared-library smell check in
  section 4.6 belongs to this family, and it separated ShopCore's builds on its own.
- **Validating a measure.** Kitchenham, Pfleeger and Fenton's framework for software measurement
  validation ([IEEE TSE 1995](https://ieeexplore.ieee.org/document/489070)) is the standard to hold RVx to; a
  known-groups test like this one is one strand of construct validity, not the whole of it.
- **Measuring latency.** Open and closed load models behave very differently
  ([Schroeder, Wierman and Harchol-Balter, NSDI 2006](https://www.usenix.org/conference/nsdi-06/open-versus-closed-cautionary-tale)),
  and a closed-loop generator hides the slowest periods (coordinated omission; see
  [wrk2](https://github.com/giltene/wrk2)). Section 4.7 adds an open-loop run measured from each request's
  intended start.

What Fulcrum adds to these is the combination at the unit of one boundary, the weakest-signal remedy,
and the governance loop. Whether the combination predicts outcomes better than any one of them is the
open question this experiment could not settle (section 4.6).

## Environment

| | |
|---|---|
| CPU | {{env.cpu}}, {{env.physical_cores}} cores, {{env.logical_cpus}} logical CPUs |
| Memory | {{env.ram_gb}} GB |
| OS | {{env.os}} |
| Java | {{env.java}}; {{env.jvm_flags}} |
| Spring Boot | {{env.spring_boot}} |
| Python | {{env.python}} |
| Database | {{env.database}} |
| Network | {{env.network}} |
| Load | {{env.load}} |
| Run recorded | {{env.run_date}} |

## How this is validated on AWS

ShopCore's numbers come from one machine. AWS evidence comes from two separate places, and it helps to
keep them apart.

**1. The paper's AWS benchmark (Sec 12.11), already run.** The paper deployed a purpose-built estate
of 36 boundaries as AWS Lambda functions with X-Ray tracing and least-privilege IAM. Local work, hop
count, memory, code size and coupling cluster were drawn at random, and the estate was designed so
that each signal drives its own outcome: synchronous hops drive tail latency, memory and code size
drive cost, and coupling drives errors. Over five replications E tracked p95 latency, L tracked cost
and S tracked the error rate, and a fused composite was the most robust scorer across domains. That
establishes that the three signals can be measured on real AWS infrastructure and point the right way.
Its change history was generated, so it is construct evidence, not organic-production evidence.

**2. The ShopCore AWS runner in `aws/`, ready to run.** Terraform starts one EC2 instance from the
latest Amazon Linux 2023 image, runs all three builds one after another with three repeats, uploads
the raw results to a private S3 bucket and terminates itself. It is built to run in a dev account
safely:

- **No inbound access.** The security group has no inbound rules and allows outbound HTTPS and HTTP
  only; there is no SSH key. IMDSv2 is required with hop limit 1.
- **Least privilege.** The instance role can read `bundle/*` and write `results/*` in one bucket, and
  nothing else.
- **Private, temporary storage.** The bucket blocks public access, enforces TLS, is encrypted and
  versioned, and expires objects after 7 days. The root volume is encrypted and deleted on termination.
- **Cost cannot run away.** A hard stop powers the instance off after `max_runtime_minutes`, and
  shutdown terminates it.
- **No environment data in the repository.** Region, instance type, profile and account id are
  required variables with placeholders in `terraform.tfvars.example`; `allowed_account_ids` makes
  Terraform refuse any other account. `tools/scan_cloud.py` and `tools/scan_secrets.py` check the
  repository for regions, instance types, ARNs, account ids and keys.

**What the runner adds:** three repeats on cloud hardware and Linux timers, so the AUC and the latency
ratios get run-to-run intervals, and a `host.json` record of the instance type, vCPU count and Java
version. **What it does not add:** a network between services (all processes still talk over
127.0.0.1 on one host), Lambda or container billing (Part 7 stays a model), multi-host failure
behaviour, a managed database, or organic change history. Measuring a real network needs one service
per instance or per task; that layout is the natural next step for the runner.

To run it: build with `mvn package`, run `python aws/make_bundle.py`, fill in every placeholder in
`aws/terraform/envs/dev/terraform.tfvars`, then `terraform init`, `terraform plan`, `terraform apply`,
fetch the results, analyze them with `python harness/analyze.py --raw results/aws/raw --out results/aws`,
and `terraform destroy`. `aws/README.md` has the exact commands.

## Threats to validity

- **Internal.** One author designed both builds and all seven features, and build 02's shared library
  holds some business rules, which made features F02 and F03 touch it. Each setting ran once, on one machine.
- **Construct.** L is structural (team capacity is constant) and counts the shared-library imports
  that define build 02. S comes from zero to four feature changes per service. E includes CPU
  queueing and, in build 02, database time. The modelled hop ran at about
  {{robust.hop.fast_call_median_added_ms|.0f}} ms per fast call, not {{robust.hop.requested_ms|.0f}} ms.
- **Conclusion.** {{robust.n.dm}} distributed-monolith and {{robust.n.ms}} microservices boundaries, some sharing a callee.
  Bootstrap 95% intervals: score AUC {{robust.auc_ci.score.lo|.2f}} to {{robust.auc_ci.score.hi|.2f}}, RVx AUC
  {{robust.auc_ci.rvx.lo|.2f}} to {{robust.auc_ci.rvx.hi|.2f}} (optimistic, because those boundaries are not independent).
- **Measurement.** CPU per checkout counts every process's CPU from the probe reset to the metrics read,
  including idle and background time over the run; a slower build runs longer, so it is charged more
  idle CPU. The ratios are therefore an upper estimate of the CPU gap.
- **External.** One Java and Spring domain, in-memory H2, loopback, closed-loop load (an open-loop
  check is in section 4.7).

## How to falsify this

The result should be considered wrong if any of these happens:

1. Over five repeats, the lower 95% bound of the deployment score's AUC falls below 0.8.
2. With the shared-library rules removed from S and L, the score separates no better than counting calls.
3. A distributed monolith built independently, without a shared library, scores at risk or better on
   most boundaries while showing the same p95, CPU and blast-radius penalties.

## Limits

- **Known-groups test.** I built both designs, so this shows the measurement and the score agree with
  a known answer, not that the score predicts outcomes on an organically grown system.
- **One machine, loopback network.** Loopback hides network cost, which favours the distributed
  monolith; 14 JVMs sharing one CPU add contention, which penalizes it.
- **Seven features** is a short history for S.
- **L is structural:** team capacity is held constant.

## Use it on your own system: a call for participants

1. **E:** from OpenTelemetry, Jaeger or X-Ray traces, divide the callee span's self time by the caller's client span time.
2. **S:** from 6 to 12 months of git history, count changes that also touched another service, and count shared-library changes against every dependant.
3. **L:** count shared-model imports, synchronous dependencies and callers; add team capacity if you have it.
4. **Score** with `harness/fulcrum_score.py` or the [calculator](https://vaquarkhan.github.io/fulcrum-rxy/calculator.html).
5. **Share** an anonymised table (boundary, E, S, L, plus p95, error rate, cost, deployment frequency if you have them). That is the organic-production evidence the paper's protocol asks for.

## IDE prompts to reproduce or extend

- *"Open `fulcrum/README.md`, build with `mvn package`, run `harness/run_experiment.py`, then `harness/analyze.py` and `harness/worked_examples.py`, and summarise `results/RESULTS.md`."*
- *"Using `tools/features.py` as a model, add an F08 feature to all three builds, record it with `tools/record.ps1 -Name F08-...`, and report how S changes."*
- *"Rerun with `--hop-delay-micros 2000` and compare the distributed monolith's wasted wait to the loopback run."*
- *"Read `03-microservices/ordering-svc/.../app/CheckoutService.java` and explain which three calls the checkout waits for, and why each cannot be an event."*

## Conclusion

The paper gave the instrument and the law; this experiment put both against real code. The
distributed monolith was not a strawman. It was the shortest path from a working monolith to a
diagram with many boxes, and it was slower, costlier and more fragile than both alternatives. The fix
came from boundaries drawn where the data and the change actually separate, with the remaining calls batched and everything else made asynchronous. Fulcrum's three
signals saw that from the outside, from timings, change history and coupling, and they also named
the two seams the good design still gets wrong. Every number here regenerates from this folder, so
check it yourself, or better, run it on your own system and tell me what you find.

## Further reading

- The paper: [Fulcrum: Quantitative, Governed Granularity for Microservice Boundaries with the RVx Index](https://zenodo.org/records/23284522)
- *Microservices Recipes: The Architect's Field Guide*, the free book where Fulcrum appears as the Adaptive
  Granularity Governance chapter: [read online](https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/),
  [source on GitHub](https://github.com/vaquarkhan/microservices-recipes-a-free-gitbook)
- Code, calculator and lab: [github.com/vaquarkhan/fulcrum-rxy](https://github.com/vaquarkhan/fulcrum-rxy),
  [calculator](https://vaquarkhan.github.io/fulcrum-rxy/calculator.html), [lab](https://vaquarkhan.github.io/fulcrum-rxy/lab.html)

## How to cite this work

If you use the paper, this experiment or the book, please cite it.

- **Paper:** Khan, V. (2026). Fulcrum: Quantitative, governed granularity for microservice boundaries with the RVx Index. Zenodo. https://zenodo.org/records/23284522
- **This experiment:** Khan, V. (2026). ShopCore: a reproducible test of the Fulcrum / RVx Index on one shop built three ways [Software and report]. https://vaquarkhan.github.io/fulcrum-rxy/shopcore/
- **Book:** Khan, V. (2026). Microservices recipes: The architect's field guide (Version 2.1). https://doi.org/10.5281/zenodo.22654421

```bibtex
@misc{khan2026fulcrum,
  author = {Khan, Viquar},
  title  = {Fulcrum: Quantitative, Governed Granularity for Microservice Boundaries with the RVx Index},
  year   = {2026},
  publisher = {Zenodo},
  url    = {https://zenodo.org/records/23284522}
}
@misc{khan2026shopcore,
  author = {Khan, Viquar},
  title  = {ShopCore: a reproducible test of the Fulcrum / RVx Index on one shop built three ways},
  year   = {2026},
  url    = {https://vaquarkhan.github.io/fulcrum-rxy/shopcore/}
}
@book{khan2026recipes,
  author = {Khan, Viquar},
  title  = {Microservices Recipes: The Architect's Field Guide},
  edition = {2}, version = {2.1}, year = {2026},
  doi    = {10.5281/zenodo.22654421},
  url    = {https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/}
}
```

## Learn more

Questions, collaboration, or data to share for the study: message me on
[LinkedIn](https://www.linkedin.com/in/vaquar-khan-b695577/). Mentorship sessions are on [ADPList](https://adplist.org/mentors/vaquar-khan); my research record is on
[ORCID](https://orcid.org/0009-0008-3592-4162).

[![Microservices Recipes: The Architect's Field Guide](img/book/cover.png)](https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/)

Book online: https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/ · source on GitHub: https://github.com/vaquarkhan/microservices-recipes-a-free-gitbook

*Microservices Recipes: The Architect's Field Guide*, free to read [online](https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/) with its
[source on GitHub](https://github.com/vaquarkhan/microservices-recipes-a-free-gitbook) (DOI 10.5281/zenodo.22654421).

## Disclaimer

- This is independent research by the author. The views are his own and do not represent his employer or any other organization; it is not affiliated with or endorsed by any vendor named here.
- Experiment numbers come from the author's own runs on one machine, as described; they are a known-groups test, not a prediction for any production system.
- Prices are illustrative public list prices used to compare architectures; check your own provider and region before making a decision.
- Real-world cases are summarized from their public sources, which are cited; all product names and trademarks belong to their owners.
- The material is provided as is, without warranty of any kind. Measure your own system before acting on any number here.

---

*© 2026 Viquar Khan. All rights reserved. US Copyright registration via the Electronic Copyright Office (ECO), service request 1-15279518201.*
