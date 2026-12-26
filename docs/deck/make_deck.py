"""Build the LinkedIn deck (1920x1080 pages) -> deck/fulcrum-deck.html; tools/print_deck.ps1 prints the PDF.

Order: 1 the research (paper first), 2 the system and the design mistakes, 3 the calculations with
real numbers, 4 the proof, 5 the benefits and the call to join.
Every experiment number comes from results/summary*.json and results/worked.json (run
harness/worked_examples.py first). Paper facts are quoted from the paper with its own status labels.
Usage: python deck/make_deck.py
"""
from __future__ import annotations

import base64
import html
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_change_folders import modules_by_build  # noqa: E402

IMG = os.path.join(ROOT, "article", "img")
OUT = os.path.join(ROOT, "deck", "fulcrum-deck.html")

PAPER = "https://zenodo.org/records/23284522"
SITE = "vaquarkhan.github.io/fulcrum-rxy"
CALC = SITE + "/calculator.html"
LAB = SITE + "/lab.html"
REPO = "github.com/vaquarkhan/fulcrum-rxy"
ONEPAGER = REPO + "/blob/main/PRACTITIONER-GUIDANCE.md"
BOOK = "vaquarkhan.github.io/microservices-recipes-a-free-gitbook"
BOOKGH = "github.com/vaquarkhan/microservices-recipes-a-free-gitbook"
COPYRIGHT = "&copy; 2026 Viquar Khan. All rights reserved. US Copyright registration via the Electronic Copyright Office (ECO), service request 1-15279518201."
PROOF = REPO  # where the ShopCore experiment code is published; update when its folder is live

C = {"research": "#0F766E", "system": "#6D28D9", "calc": "#1D4ED8", "proof": "#B91C1C", "money": "#B45309", "close": "#15803D"}


def load(name):
    with open(os.path.join(ROOT, "results", name), encoding="utf-8") as f:
        return json.load(f)


S = load("summary.json")
H = load("summary-hop1000.json")
Wk = load("worked.json")
KF = load("khan_family.json")
RB = load("robustness.json")
ENV = load("environment.json")
AG = load("agentic/summary.json")
BL = load("baselines.json")
_op = os.path.join(ROOT, "results", "openloop", "summary.json")
OPENLOOP = json.load(open(_op, encoding="utf-8")) if os.path.exists(_op) else None
DC = load("deploy_cost.json")
O, D = S["outcomes"], S["derived"]
mono, dm, ms = O["monolith"], O["distributed-monolith"], O["microservices"]
EX, EST = Wk["examples"], Wk["estate"]
CUT = {c["cut"]: c for c in S["cuts"]}
edm, ems = EST["distributed-monolith"], EST["microservices"]


def esc(s):
    return html.escape(str(s))


def img(name):
    p = os.path.join(IMG, name)
    if not os.path.exists(p):
        raise SystemExit(f"missing image {name}")
    mime = "image/svg+xml" if p.endswith(".svg") else "image/png"
    return f"<img src='data:{mime};base64,{base64.b64encode(open(p, 'rb').read()).decode()}' alt='{esc(name)}'>"


def f0(x):
    return f"{x:,.0f}"


def f1(x):
    return f"{x:,.1f}"


def f2(x):
    return f"{x:.2f}"


def f3(x):
    return f"{x:.3f}"


def pct(x):
    return f"{x:.0%}"


slides = []


def slide(section, kicker, title, body):
    slides.append((section, kicker, title, body))


def divider(section, num, title, sub):
    slides.append(("divider:" + section, num, title, sub))


def stat(value, label, color="#111827"):
    return f"<div class='stat'><div class='v' style='color:{color}'>{esc(value)}</div><div class='l'>{label}</div></div>"


def bullets(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def table(head, rows, cls="t"):
    h = "".join(f"<th>{esc(x)}</th>" for x in head)
    r = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f"<table class='{cls}'><tr>{h}</tr>{r}</table>"


def two(a, b, cls="two"):
    return f"<div class='{cls}'><div>{a}</div><div>{b}</div></div>"


def fig(name, cls="fig"):
    return f"<div class='{cls}'>{img(name)}</div>"


def calc(lines):
    return "<div class='calc'>" + "<br>".join(lines) + "</div>"


def lab(n, title):
    return f"<span class='lab'>Lab lesson {n}: {esc(title)}</span>"


def short(cut):
    return esc(cut.replace(" (event)", " (event)"))


# =================================================================== cover
slides.append(("cover", "", "", ""))

# =================================================================== 1 the research
divider("research", "PART 1", "The research", "Fulcrum and the RVx Index: what the paper defines, proves and leaves open")

slide("research", "THE PAPER", "Fulcrum: Quantitative, Governed Granularity for Microservice Boundaries with the RVx Index",
      two("<p class='lead'>A 98-page research edition by Viquar Khan, independent researcher "
          "(ORCID 0009-0008-3592-4162), final review edition, 21 August 2026.</p>" + bullets([
              "Introduces the <b>RVx Index</b>: one bounded, diagnostic score per service boundary that says whether the "
              "boundary adds value or only adds distributed complexity.",
              "Wraps it in <b>Fulcrum</b>, a sense, decide, actuate, verify loop that runs as a pull-request advisory or a CI/CD fitness gate.",
              "Its minimal claim: three established signals can be fused into one bounded score whose weakest component names a remedy. "
              "Everything larger is a hypothesis with a written test."]),
          "<div class='box links'>"
          f"<b>Paper (Zenodo)</b><br>{esc(PAPER)}<br><br><b>Project site</b><br>{esc(SITE)}<br><br>"
          f"<b>Calculator</b><br>{esc(CALC)}<br><br><b>Immersive lab</b><br>{esc(LAB)}<br><br>"
          f"<b>Code and reproduction</b><br>{esc(REPO)}<br><br><b>Practitioner one-pager</b><br>{esc(ONEPAGER)}<br><br>"
          f"<b>Microservices Recipes, the free book (since 2017)</b><br>{esc(BOOK)}<br>{esc(BOOKGH)}</div>"))

slide("research", "THE PROBLEM, PAPER SECTION 3", "The Granularity Paradox",
      two(fig("paper/figure1_granularity_paradox.png"),
          "<p class='lead'>Splitting a system to reduce complexity often increases it.</p>" + bullets([
              "A boundary drawn in the wrong place turns an in-process call into a network call <b>without removing the coupling</b> that made the call necessary.",
              "Paper Sec 3.3: a transaction of <b>k</b> work units, split along a boundary it crosses <b>m</b> times, costs k + m &times; o "
              "(o = per-crossing overhead) plus tail inflation from m remote latencies.",
              "The distributed monolith is exactly the region where m is large and the retained coupling means the promised independence never arrives.",
              "It looks fine on any single metric, so no single layer sees it."]) + lab(5, "Granularity Paradox")))

slide("research", "THE LAW, PAPER SECTION 3 AND APPENDIX E.0", "Khan's Law of Service Granularity",
      "<div class='quote'>A separately deployed service boundary is worth its distributed cost only when it is efficient, "
      "evolutionarily independent, and cognitively ownable at the same time. Because these three combine as a weakest link and "
      "not as an average, distribution multiplies value where all three hold and multiplies cost, producing a distributed "
      "monolith, wherever any one of them fails.<span>In short: a boundary is only as valuable as its weakest dimension.</span></div>" +
      bullets(["The paper's own caveat: the RVx form collapses for low E or low S, but high L only floors the score in the at-risk band; "
               "the high-load gate in the Decide stage enforces the law for L.",
               "So the law holds as an operational guarantee for all three dimensions, and as a property of the score for two of them."]) +
      lab(4, "Khan's Law"))

slide("research", "THE SIGNALS, PAPER SECTION 5.2", "Three signals from three data planes",
      "<div class='cards3'>"
      "<div class='card sig'><div class='big'>E</div><b>Kinetic Efficiency</b><div class='calc s'>E = t_useful / t_total</div>"
      "<p>Useful domain work over end-to-end time, including network, serialization and waiting. Low E = chatty, network-bound boundary.</p><small>from distributed traces</small></div>"
      "<div class='card sig'><div class='big'>S</div><b>Semantic Distinctness</b><div class='calc s'>S = 1 - co_change</div>"
      "<p>co_change = share of change sets that touch the service and another service across the boundary. Low S = hidden coupling.</p><small>from version history</small></div>"
      "<div class='card sig'><div class='big'>L</div><b>Cognitive Load</b><div class='calc s'>L = clamp(complexity / capacity, 0, 1)</div>"
      "<p>Static complexity against the owning team's capacity: Conway's Law made measurable. High L = the team cannot hold it.</p><small>from code and team capacity</small></div></div>"
      "<p class='note'>A boundary is the unit: b = (s, N(s), I(s)), a service, its neighbours across the cut, and the interface between them. "
      "RVx scores edges, not nodes (paper Sec 4.1).</p>")

slide("research", "THE SCORE, PAPER SECTIONS 5.3 AND 6", "The RVx Index and its seven proved properties",
      "<div class='formula'>RVx_raw = (E^&beta; &times; S) / (L^&alpha; + &epsilon;) &nbsp;&nbsp; RVx = RVx_raw / (1 + RVx_raw) "
      "&nbsp;&nbsp; defaults &beta; = 1.2, &alpha; = 0.8, &epsilon; = 0.1</div>" +
      table(["Proposition", "What it guarantees"], [
          ["1 Boundedness", "RVx is in [0, 0.909): 0 only when E = 0 or S = 0, and never reaches 1 (10/11 with &epsilon; = 0.1)"],
          ["2 Monotonicity", "rises with E and S, falls with L: improving a real dimension never lowers the score"],
          ["3 Soft weakest-link collapse", "E or S going to 0 drives RVx to 0, whatever the other two are"],
          ["4 Exponent identifiability", "only the exponent ratios affect ranking, so the S exponent is fixed at 1"],
          ["5 Ceiling from &epsilon;", "a vanishing L cannot push a boundary to the top of the scale"],
          ["6 Normalizer invariance", "any increasing squashing function gives the same ranking; only the band edges move"],
          ["7 Degradation", "with team capacity held constant, L becomes a structural term and must be reported as such"]], "t small") +
      lab(2, "The RVx score"))

slide("research", "THE BANDS, PAPER TABLE 2 AND SECTION 12.11", "From a number to a decision",
      "<div class='bands big'><span class='b g'>above 0.7: optimal, keep</span><span class='b a'>0.4 to 0.7: at risk, review the weakest signal</span>"
      "<span class='b r'>below 0.4: distributed monolith, merge, re-cut, or make it asynchronous</span></div>" +
      table(["Weakest signal", "What it means", "Remedy the paper prescribes"], [
          ["E", "the boundary is mostly network and waiting", "batch the calls, make the interaction an event, or merge the services"],
          ["S", "the two sides keep changing together", "re-cut along the seam the change history reveals"],
          ["L", "the owning team cannot carry it", "shrink the surface, stop sharing the model, or re-own it"]]) +
      "<p class='note'>The cut points are informed priors, calibrated per profile. On the paper's AWS benchmark an additive composite "
      "(E + S + 1 - L) / 3 was more robust where one signal was floor-bound, so the paper keeps it as the confidence-aware fallback. "
      "This experiment bands that additive deployment score and reports RVx beside it.</p>")

slide("research", "THE COST MODEL, PAPER SECTION 18.5", "Distributed-Monolith Cost (DMC)",
      two("<div class='formula big'>W = N &times; t_total &times; (1 - E)</div>" + bullets([
          "<b>W</b> is the wasted transaction-time per period: time requests spend crossing the boundary instead of doing work.",
          "It is an identity over measured E, so it needs no price assumption and no extra instrumentation.",
          "DMC = tax_compute + tax_coord + tax_reliability turns it into money; that dollar overlay is illustrative.",
          "Paper status: the wasted-time core is demonstrated; the causal cost saving (H4) is designed, not yet run."]) + lab(6, "Cost of chatty cuts (DMC)"),
          fig("paper/figure9_dmc.png")))

slide("research", "THE GOVERNANCE, PAPER SECTION 8", "Fulcrum: sense, decide, actuate, verify",
      two(fig("paper/figure4_fulcrum_loop.png"), fig("paper/figure2_rvx_pipeline.png")) +
      "<p class='note'>Sense the three signals per boundary; decide against a calibrated band; actuate as an advisory or a safety-gated "
      "change; verify the effect before it is trusted. It runs as a fitness function in CI/CD.</p>" + lab(3, "Fulcrum governance loop"))

slide("research", "THE KHAN FAMILY, PAPER APPENDIX E", "Every named contribution",
      table(["ID", "Contribution", "What it is", "Where"], [
          ["Law", "Khan's Law of Service Granularity", "a boundary is only as valuable as its weakest dimension", "Sec 3"],
          ["D1", "The Granularity Paradox", "decomposition that adds network hops without removing coupling", "Sec 3"],
          ["D2", "The RVx Index", "bounded, diagnostic composite of E, S and L", "Sec 5"],
          ["D3", "Soft weakest-link scoring", "a near-zero E or S collapses the score; proved", "Sec 6"],
          ["D4", "Operational definition of a microservice", "value exceeds the distributed complexity it adds", "Sec 5.8"],
          ["D5", "The Fulcrum loop", "sense, decide, actuate, verify governance", "Sec 8"],
          ["D6", "Saga Complexity Score (SCS)", "choreography or orchestration, as a score", "Sec 9"],
          ["D7", "KM3 maturity model", "RVx at portfolio scale", "Sec 10"],
          ["D8", "Distributed-Monolith Cost", "wasted-time core plus dollar overlay", "Sec 18.5"],
          ["D9", "Khan Microservice Granularity Pattern", "the umbrella method (Fulcrum)", "App E.1"],
          ["D10 to D13", "RVx-A, mirroring, verified action, tool surfacing", "the same form for AI-agent tool boundaries (proposed)", "Sec 11.5 to 11.7"]], "t small"))

slide("research", "AT PORTFOLIO AND SAGA SCALE, PAPER SECTIONS 9 AND 10", "KM3 and the Saga Complexity Score",
      two("<b class='h'>KM3: Khan Microservice Maturity Model</b>" + table(["Level", "Meaning"], [
          ["1 Ad hoc", "boundaries chosen by intuition; nothing measured"],
          ["2 Instrumented", "E, S, L measured and dashboarded; no gate"],
          ["3 Governed", "RVx gates pull requests with a calibrated profile"],
          ["4 Portfolio-managed", "scores rolled up, refactoring prioritized by score and traffic"],
          ["5 Self-correcting (scoped)", "safety-gated config-level remediation; humans own structure"]], "t small") + lab(8, "Estate maturity (KM3)"),
          "<b class='h'>SCS: Saga Complexity Score</b><div class='formula'>I = i / (i + &kappa;), &kappa; = 5<br>SCS = C &times; R &times; I</div>" +
          bullets(["C = transaction complexity, R = business risk, i = cross-service interactions.",
                   "Low SCS favours choreography (events); high SCS favours an orchestrator.",
                   "A split that turns one risky transaction into many synchronous calls shows both low RVx and high SCS."]) + lab(7, "Saga style (SCS)")))

slide("research", "THE EVIDENCE SO FAR, PAPER CLAIM LEDGER", "Proved, demonstrated, hypothesized",
      two(table(["Tier", "Evidence in the paper"], [
          ["Proved", "Propositions 1 to 7: boundedness, monotonicity, weakest-link collapse, identifiability, ceiling"],
          ["Demonstrated (simulation)", "Exp 3, 40 seeds: the composite has the best worst-case AUC, 0.749 &plusmn; 0.013 against 0.660 &plusmn; 0.014 for E alone"],
          ["Demonstrated (real AWS)", "36-boundary Lambda estate, 5 replications: each signal tracked its own outcome (E with latency, L with cost, S with errors)"],
          ["Hypothesized", "RVx predicts latency, cost and incidents on organically grown production systems (H2); DMC intervention (H4)"]], "t small") +
          "<p class='note'><b>The gap this experiment fills:</b> no real application code base had been built both ways and scored end to end, "
          "with real change history and failure drills.</p>",
          fig("paper/figure10_aws_validation.png")))

# =================================================================== 2 the system
divider("system", "PART 2", "The system and the mistakes", "One real shop built three ways, and the design decisions that turned build 02 into a distributed monolith")

slide("system", "THE EXPERIMENT", "ShopCore: one order platform, built three ways",
      two(bullets([
          "<b>9 bounded contexts</b>: customer, catalog, pricing, inventory, cart, ordering, payment, fulfilment, notification.",
          "<b>Real rules</b>: promotions, coupons with atomic use counts, loyalty tiers, regional tax and tax holidays, warehouse "
          "reservations with expiry, fraud rules, carrier zones and fuel surcharge, an order state machine, cancellation and refund.",
          "<b>Spring Boot 3.5, Java 21, H2</b>. 27 Maven modules; every build has tests and they pass.",
          "Same API, same seeded data (1,000 customers, 900 variants, 2,572 stock rows), same load in all three builds.",
          "No Docker and no external broker: messaging is a transactional outbox with HTTP delivery and retries."]),
          fig("architecture.png")))

slide("system", "BUILD 01", "The monolith: one checkout, one local transaction", fig("monolith-checkout.png", "fig full"))
slide("system", "BUILD 02", f"The distributed monolith: {dm['remote_calls_per_checkout']:.0f} blocking calls per checkout", fig("dm-checkout.png", "fig full"))

price, cust = EX["dm-checkout -> dm-price"], EX["dm-checkout -> dm-customer"]
slide("system", "WHAT WENT WRONG IN BUILD 02", "Seven design decisions that made it a distributed monolith",
      table(["Decision", "Why it looked reasonable", "What it did, measured"], [
          ["1 One service per table (price, promotion, tax; payment and fraud)", "small services, one owner each",
           f"per cart: price x{CUT['dm-checkout -> dm-price']['calls_per_checkout']:g}, promotion x{CUT['dm-checkout -> dm-promotion']['calls_per_checkout']:g}, "
           f"tax x{CUT['dm-checkout -> dm-tax']['calls_per_checkout']:g}; price E = {f2(price['E'])}, tax E = {f2(CUT['dm-checkout -> dm-tax']['E'])}"],
          ["2 Keep the monolith's call sequence, now over HTTP", "no logic rewrite, low migration risk",
           f"{dm['remote_calls_per_checkout']:.1f} blocking calls and {f0(edm['dmc_ms'])} ms wasted wait per checkout"],
          ["3 One shared database for all services", "no data migration, joins still work",
           "stopping dm-database failed 100% of checkouts; fraud reads payments, shipping reads orders"],
          ["4 One shared entity and DTO library (platform-common)", "no duplicated classes",
           "3 of 7 features edited it, forcing all 14 deployables to rebuild; S = 0 on 12 of 15 boundaries"],
          ["5 Every step on the synchronous critical path", "simple, read-your-writes",
           f"11 of 12 stopped processes failed every checkout; blast radius {pct(dm['blast_radius'])}"],
          ["6 Compensation code instead of a transaction", "no distributed transaction needed",
           "refund and release steps that can themselves fail (logged in the checkout service)"],
          ["7 Read other services' tables instead of owning data", "fast to build",
           f"dm-customer has {len(cust['sync_in'])} sync callers and {len(cust['types'])} shared types: L = {f2(cust['L'])}"]], "t small"))

slide("system", "BUILD 03", f"Proper microservices: {ms['remote_calls_per_checkout']:.0f} batched calls, everything else is an event",
      fig("ms-checkout.png", "fig full"))

inv = EX["ms-ordering -> ms-inventory"]
slide("system", "WHAT WE CHANGED AND WHY", "Each mistake, its fix, and the measured effect",
      table(["Build 02 decision", "Build 03 decision", "Measured effect"], [
          ["service per table", "service per bounded context: price, promotion, tax merged into pricing", f"one quote per cart: E {f2(price['E'])} (dm-price) became {f2(CUT['ms-ordering -> ms-pricing']['E'])} (ms-pricing)"],
          ["per-line remote calls", "batched calls: whole cart in one request", f"{dm['remote_calls_per_checkout']:.0f} calls became {ms['remote_calls_per_checkout']:.0f}"],
          ["shared database", "each service owns its H2; read-only replicas fed by events", "no shared failure point; catalog and customer down: 0% failed"],
          ["shared entity library", "no shared domain library; each service owns its contracts", "shared domain types per service: up to 5 became 0; S = 0 on 12 of 15 boundaries became 2 of 7"],
          ["everything synchronous", "OrderPlaced via a transactional outbox, delivered with retries, consumed idempotently", f"blast radius {pct(dm['blast_radius'])} became {pct(ms['blast_radius'])}"],
          ["compensation code", "order and event commit in one local transaction; cancellation is an event", "no refund path after a failed follow-up step"],
          ["reading others' tables", "events carry the data the consumer needs", f"ms-ordering to ms-inventory: L = {f2(inv['L'])}"]], "t small") +
      lab(1, "Healthy vs chatty"))

# =================================================================== 3 the calculations
divider("calc", "PART 3", "The calculations", "How every number was measured and computed, with the run's own values")
slide("calc", "THE PIPELINE", "How we measured: three data planes, one score per boundary", fig("method.png", "fig full"))

slide("calc", "WHERE EVERY NUMBER COMES FROM", "Measured by, raw field, formula applied in, stored as",
      table(["Number", "Measured by", "Formula applied in", "Stored as"], [
          ["callee own work", "ProbeFilter.java: request time minus its own blocked time", "analyze.py line 204", "cuts[].callee_self_ms_per_call"],
          ["caller wait", "ProbeClients.java: nanoTime around each outbound call", "analyze.py line 203", "cuts[].caller_blocked_ms_per_call"],
          ["E", "the two above", "analyze.py line 189: clamp(self / wait)", "cuts[].E"],
          ["S", "changesets/F0x-*.patch (7 features)", "analyze.py line 91: 1 - co / touched", "cuts[].S"],
          ["L", "imports and call graph in the source", "analyze.py lines 196 and 197: surface / 20", "cuts[].L"],
          ["score, RVx", "E, S, L", "fulcrum_score.py lines 15 and 20", "cuts[].score, rvx"],
          ["p50, p95", "run_experiment.py: wall time per checkout", "run_experiment.py lines 171 and 212", "outcomes.*.p95_ms"],
          ["CPU per checkout", "ProbeRegistry.java line 91: getProcessCpuTime()", "analyze.py line 154: sum / checkouts", "outcomes.*.cpu_ms_per_checkout"],
          ["wasted wait", "caller wait, callee work", "analyze.py line 160: max(0, wait - callee handling)", "outcomes.*.dmc_wasted_ms_per_checkout"],
          ["blast radius", "run_experiment.py line 223: stop each process, 40 journeys", "analyze.py line 177", "outcomes.*.blast_radius"],
          ["worked steps, Khan tests", "the stored values", "worked_examples.py, khan_family.py (stop on mismatch)", "worked.json, khan_family.json"]], "t compact"))

slide("calc", "SIGNAL E, MEASURED", "Kinetic Efficiency from the probes",
      two(calc([f"<b>{short(price['cut'])}</b> (distributed monolith)",
                f"caller blocked per call &nbsp; t_total &nbsp;= {f3(price['blocked'])} ms",
                f"callee own work per call t_useful = {f3(price['self'])} ms",
                f"E = {f3(price['self'])} / {f3(price['blocked'])} = <b>{f3(price['E'])}</b>",
                f"calls per checkout = {price['calls']:g} (one per cart line)",
                "about half of every call is HTTP stack and scheduling"]),
          calc([f"<b>{short(inv['cut'])}</b> (microservices)",
                f"caller blocked per call &nbsp; t_total &nbsp;= {f3(inv['blocked'])} ms",
                f"callee own work per call t_useful = {f3(inv['self'])} ms",
                f"E = {f3(inv['self'])} / {f3(inv['blocked'])} = <b>{f3(inv['E'])}</b>",
                f"calls per checkout = {inv['calls']:g} (whole cart, batched)",
                "the call does real work: reserve every line"])) +
      bullets(["A probe in every JVM times each incoming request (self time) and each outgoing call (caller wait). No sampling.",
               "For an event hand-off the caller waits only for the outbox insert, so E = 1 by definition; the work happens later.",
               f"Mean E over synchronous boundaries: distributed monolith <b>{f2(edm['mean_E_sync'])}</b>, microservices <b>{f2(ems['mean_E_sync'])}</b>."]))

rows = []
for cs in Wk["changesets"]:
    m = modules_by_build(os.path.join(ROOT, "changesets", cs["name"] + ".patch"))
    dmm = m["02-distributed-monolith"]
    dm_deploy = 14 if "platform-common" in dmm else len(dmm)
    rows.append([esc(cs["name"]), str(len(m["01-monolith"])), ", ".join(dmm), f"<b>{dm_deploy}</b>",
                 ", ".join(m["03-microservices"]), f"<b>{len(m['03-microservices'])}</b>"])
slide("calc", "SIGNAL S, MEASURED", "Semantic Distinctness from seven real feature changes",
      table(["Feature", "Monolith deploys", "Distributed monolith edits", "DM deploys", "Microservices edits", "MS deploys"], rows, "t small") +
      two(calc([f"<b>{short(cust['cut'])}</b>",
                f"features touching dm-customer: {cust['S_touched']} (all via platform-common)",
                f"of those, also touching another service: {cust['S_co']}",
                f"S = 1 - {cust['S_co']}/{cust['S_touched']} = <b>{f2(cust['S'])}</b>"]),
          calc([f"<b>{short(inv['cut'])}</b>",
                f"features touching ms-inventory: {inv['S_touched']} (F06)",
                f"of those, also touching another service: {inv['S_co']}",
                f"S = 1 - {inv['S_co']}/{inv['S_touched']} = <b>{f2(inv['S'])}</b>"])) +
      "<p class='note'>Rule fixed in advance: a change to a shared library counts against every service that depends on it, because they must be rebuilt and released together.</p>")

ev = EX["ms-ordering -> ms-customer (event)"]
slide("calc", "SIGNAL L, MEASURED", "Cognitive Load from the coupling surface",
      "<div class='formula'>L = min(1, (shared domain types + sync dependencies + sync callers + 0.5 &times; event links) / 20)</div>" +
      two(calc([f"<b>{short(cust['cut'])}</b>",
                f"shared domain types: {len(cust['types'])} ({esc(', '.join(cust['types']))})",
                f"sync callers: {len(cust['sync_in'])} ({esc(', '.join(cust['sync_in']))})",
                f"sync dependencies: {len(cust['sync_out'])}, event links: {len(cust['events'])}",
                f"L = ({len(cust['types'])} + {len(cust['sync_out'])} + {len(cust['sync_in'])} + 0.5 x {len(cust['events'])}) / 20 = <b>{f2(cust['L'])}</b>"]),
          calc([f"<b>{short(ev['cut'])}</b>",
                "shared domain types: 0 (owns its contracts)",
                "sync callers: 0, sync dependencies: 0",
                f"event links: {len(ev['events'])} ({esc(', '.join(ev['events']))})",
                f"L = (0 + 0 + 0 + 0.5 x {len(ev['events'])}) / 20 = <b>{f3(ev['L'])}</b>"])) +
      "<p class='note'>Team capacity is held constant here, so by the paper's Proposition 7 this L is structural and is reported as structural.</p>")


def steps(b):
    return calc([f"<b>{short(b['cut'])}</b> &nbsp; E = {f3(b['E'])}, S = {f3(b['S'])}, L = {f3(b['L'])}",
                 f"score = ({f3(b['E'])} + {f3(b['S'])} + 1 - {f3(b['L'])}) / 3 = <b>{f3(b['score'])}</b> &rarr; {b['band']}",
                 f"RVx numerator = {f3(b['E'])}^1.2 x {f3(b['S'])} = {f3(b['rvx_num'])}",
                 f"RVx denominator = {f3(b['L'])}^0.8 + 0.1 = {f3(b['rvx_den'])}",
                 f"RVx_raw = {f3(b['rvx_raw'])} &nbsp; RVx = raw / (1 + raw) = <b>{f3(b['rvx'])}</b>",
                 f"weakest signal: <b>{b['weakest']}</b>"])


slide("calc", "THE SCORE, COMPUTED", "Deployment score and RVx, step by step", two(steps(cust), steps(inv)) + lab(2, "The RVx score"))

pay, dinv = EX["ms-ordering -> ms-payment"], EX["dm-checkout -> dm-inventory"]
slide("calc", "WHERE THE STRICT CHECK FAILED", "One good boundary scored below one bad one", two(steps(pay), steps(dinv)) +
      "<p class='note'>Feature F05 (fraud review for high-value orders) had to change both ordering and payment, so with only seven features "
      "that microservices boundary's S fell to 0 and its score to 0.62, below the best distributed-monolith boundaries (0.64). "
      "RVx multiplies by S, so it returns 0: Proposition 3 in action. This is a real weak spot in the good design, and it is why we report H1 and H2 as failed.</p>")

wrows = [[esc(w["case"]), f2(w["E"]), f2(w["S"]), f2(w["L"]), f"<b>{f3(w['score'])}</b>", w["band"], f3(w["rvx"])] for w in Wk["whatif"]]
slide("calc", "KHAN'S LAW ON A MEASURED BOUNDARY", f"Break one dimension of {inv['cut']}, keep the other two",
      table(["Case", "E", "S", "L", "Score", "Band", "RVx"], wrows) +
      bullets(["Starting point is the measured boundary; each row changes exactly one signal.",
               "RVx shows the paper's asymmetry: S failing collapses it to 0, E failing cuts it by about 70%, L failing only lowers it (Proposition 3 remark).",
               "The additive score drops by the same third whichever signal fails, which is why the weakest signal, not the total, names the fix."]) +
      lab(4, "Khan's Law"))

dm_waste = sorted([c for c in S["cuts"] if c["arch"] == "distributed-monolith" and not c["async"]],
                  key=lambda c: -c["calls_per_checkout"] * max(0, c["caller_blocked_ms_per_call"] - c["callee_handling_ms_per_call"]))
wr = [[esc(c["cut"]), f"{c['calls_per_checkout']:g}", f2(c["caller_blocked_ms_per_call"]), f2(c["callee_handling_ms_per_call"]),
       f"<b>{f1(c['calls_per_checkout'] * max(0, c['caller_blocked_ms_per_call'] - c['callee_handling_ms_per_call']))}</b>"] for c in dm_waste[:6]]
dd, dmx = Wk["dmc"]["distributed-monolith"], Wk["dmc"]["microservices"]
slide("calc", "DMC, COMPUTED", "Wasted wait per checkout, call by call",
      two(table(["Distributed-monolith boundary", "Calls", "Wait ms", "Callee handling ms", "Wasted ms"], wr, "t small") +
          f"<p class='note'>Sum over all 15 boundaries = <b>{f1(dd['per_checkout_ms'])} ms</b> per checkout. Microservices: <b>{f1(dmx['per_checkout_ms'])} ms</b>. "
          "A callee's own downstream waits are counted once, at their own link.</p>",
          calc(["W = N x t_total x (1 - E), summed over boundaries",
                "&nbsp;&nbsp;= N x &Sigma; calls x (wait - work)",
                f"N = {dd['N']:,} checkouts per month",
                f"distributed monolith: {dd['N']:,} x {f1(dd['per_checkout_ms'])} ms",
                f"&nbsp;&nbsp;= <b>{f0(dd['W_hours'])} request-hours wasted</b>",
                f"microservices: {dd['N']:,} x {f1(dmx['per_checkout_ms'])} ms",
                f"&nbsp;&nbsp;= <b>{f0(dmx['W_hours'])} request-hours wasted</b>",
                "no price assumption needed for this number"]) + lab(6, "Cost of chatty cuts (DMC)")))

co = Wk["cost"]
slide("calc", "COST, COMPUTED", "From CPU per checkout to dollars",
      calc([f"price used: USD {Wk['params']['usd_vcpu_hour']} per vCPU-hour (illustrative on-demand price; set --vcpu-hour-usd)",
            "USD per million checkouts = CPU ms per checkout / 1000 x 1,000,000 / 3600 x price"] +
           [f"{lab_}: {f2(co[a]['cpu_ms'])} ms &rarr; <b>${f2(co[a]['usd_per_million'])}</b> per million &rarr; ${f2(co[a]['usd_10m_month'])} for 10M checkouts"
            for a, lab_ in [("monolith", "monolith"), ("distributed-monolith", "distributed monolith"), ("microservices", "microservices")]]) +
      bullets([f"CPU is summed over every process of the build, so the distributed monolith pays for its 14 JVMs: {f0(co['distributed-monolith']['cpu_ms'])} ms "
               f"against {f0(co['microservices']['cpu_ms'])} ms for 8 JVMs.",
               f"Saving of microservices over the distributed monolith: <b>{D['cost_saving_ms_vs_dm_pct']:.1f}%</b> of compute.",
               "This is CPU only. Memory, more instances, network, deployments and on-call time come on top, so it understates the gap."]))

sc = Wk["scs"]
slide("calc", "SCS, COMPUTED", "The checkout saga's interaction term",
      two(calc(["I = i / (i + 5)",
                f"distributed monolith: i = {f1(sc['distributed-monolith']['i'])} &rarr; I = <b>{f3(sc['distributed-monolith']['I'])}</b>",
                f"microservices: i = {f1(sc['microservices']['i'])} &rarr; I = <b>{f3(sc['microservices']['I'])}</b>",
                "C and R are the same business transaction in both builds,",
                f"so SCS(DM) / SCS(MS) = {f3(sc['distributed-monolith']['I'])} / {f3(sc['microservices']['I'])} = "
                f"<b>{sc['distributed-monolith']['I'] / sc['microservices']['I']:.1f}x</b>"]),
          bullets(["Build 02 runs a high-interaction saga as a chain of synchronous calls with hand-written compensation: the worst corner of the paper's Table 5.",
                   "Build 03 keeps three synchronous steps under one coordinator (ordering) and moves everything after payment to choreography (events).",
                   "We report only the interaction term because C and R are inputs a team sets; they do not change between the builds."]) + lab(7, "Saga style (SCS)")))

kr = []
for name, e in [("Distributed monolith", edm), ("Microservices", ems)]:
    kr.append([name, str(e["n"]), str(e["bands"]["distributed-monolith"]), str(e["bands"]["at-risk"]), str(e["bands"]["optimal"]),
               f3(e["mean"]), f3(e["traffic_weighted"]), str(e["s_zero"]), f"E {e['weakest_counts']['E']}, S {e['weakest_counts']['S']}, L {e['weakest_counts']['L']}"])
slide("calc", "KM3 ESTATE READING, COMPUTED", "Govern the estate, not one boundary",
      table(["Estate", "Boundaries", "DM band", "At risk", "Optimal", "Mean score", "Traffic-weighted", "S = 0", "Weakest signal"], kr, "t small") +
      bullets(["Traffic weight = calls per checkout, so chatty boundaries count more, as the paper's granularity-health dimension asks.",
               f"The distributed monolith's weakest signal is S on all {edm['weakest_counts']['S']} boundaries: the shared library and database tie every service together. "
               "One estate-level remedy (stop sharing the model) addresses all of them.",
               "This harness takes a team to KM3 Level 2 (instrumented). Level 3 needs the score gating pull requests on a calibrated profile."]) +
      lab(8, "Estate maturity (KM3)"))

slide("calc", "THE FULCRUM LOOP, RUN ON SHOPCORE", "Sense, decide, actuate, verify with real numbers",
      "<div class='loop4'>"
      f"<div><b>1 Sense</b><p>Probe timings, 7 feature patches, imports and links on build 02: 15 boundaries scored.</p></div>"
      f"<div><b>2 Decide</b><p>{edm['bands']['distributed-monolith']} in the monolith band, {edm['bands']['at-risk']} at risk, 0 optimal. Weakest signal S on all 15, low E on per-line calls.</p></div>"
      f"<div><b>3 Actuate</b><p>Re-cut by bounded context, own the data, drop the shared library, batch the 3 calls that must be synchronous, move the rest to an outbox.</p></div>"
      f"<div><b>4 Verify</b><p>Build 03 re-measured: mean score {f3(edm['mean'])} &rarr; {f3(ems['mean'])}, {ems['bands']['optimal']} of {ems['n']} optimal, calls {dm['remote_calls_per_checkout']:.0f} &rarr; {ms['remote_calls_per_checkout']:.0f}.</p></div></div>"
      "<p class='note'>Verify also found what the redesign did not fix: two microservices boundaries (ordering to payment, ordering to fulfilment) have S = 0 "
      "because F03 and F05 crossed them. The loop says: watch those seams next.</p>" + lab(3, "Fulcrum governance loop"))

divider("calc", "AI, LLMs AND MCP", "Fulcrum for AI agents", "The same three signals, applied to the tools an LLM agent can call")
ag = AG["surfaces"]
slide("calc", "THE IDEA, PAPER SECTIONS 11.4 TO 11.7", "An over-tooled agent is a distributed monolith of tools",
      two(table(["Microservices", "AI agent with MCP tools"], [
          ["service boundary", "tool or tool group on an MCP server"],
          ["E: useful work / caller wait", "E_a: useful tool work / total tokens and round trips"],
          ["S: changes independently", "S_a: tools not redundant or always co-invoked"],
          ["L: complexity / team capacity", "L_a: tool schema tokens / model attention budget"],
          ["distributed monolith", "tool sprawl: wrong picks, extra round trips, overloaded context"],
          ["batch the aggregate", "one tool per bounded context, batched"],
          ["outbox and verify", "Verified Agentic Action: declare, check, then commit"]]),
          "<div class='formula'>RVx-A = r / (1 + r)<br>r = E_a^1.2 &times; S_a / (L_a^0.8 + 0.1)</div>" + bullets([
              "Same functional form and the same proved properties as RVx.",
              "Measured from agent traces and the model's own token accounting.",
              "Status: a proposal with a working harness; agent results are pending a Bedrock run."])))
slide("calc", "THE EXPERIMENT (HARNESS BUILT, MODEL RUN PENDING)", "ShopCore's own business, through an MCP tool server",
      two(bullets([
          "An LLM agent quotes and checks out ShopCore carts through a <b>Model Context Protocol</b> server over stdio: tools/list and tools/call, with the 2025-06-18 initialize lifecycle (the 2026-07-28 revision replaces it with sessionless discovery).",
          "Same model, same 40 tasks, four tool surfaces; only the surface changes, as only the boundaries changed between builds 02 and 03.",
          "The correct total comes from an oracle over the same database, never from the model.",
          "Every checkout is verified against the order, payment and reservation rows it actually wrote.",
          "Built for Amazon Bedrock (Converse API with tool use). <b>Not yet run:</b> no accuracy, token or latency results are reported; only the structural terms on the next slide are measured."]),
          "<div class='code'>python agentic/agent.py --provider bedrock \\<br>&nbsp;&nbsp;--profile &lt;profile&gt; --region &lt;region&gt; \\<br>"
          "&nbsp;&nbsp;--model &lt;bedrock-model-id&gt; --tasks 40<br>python agentic/analyze_agentic.py</div>"))
slide("calc", "THE FOUR TOOL SURFACES, MEASURED", "From 4 batched tools to 48: what the model has to carry",
      table(["Surface", "Tools", "Schema tokens", "S_a", "L_a", "Mirrors"], [
          ["bounded", str(ag["bounded"]["tools"]), f0(ag["bounded"]["schema_tokens_est"]), f2(ag["bounded"]["S_a"]), f2(ag["bounded"]["L_a_est"]), "build 03: one batched tool per bounded context"],
          ["sprawl", str(ag["sprawl"]["tools"]), f0(ag["sprawl"]["schema_tokens_est"]), f2(ag["sprawl"]["S_a"]), f2(ag["sprawl"]["L_a_est"]), "build 02: per-table tools with duplicates"],
          ["noisy", str(ag["noisy"]["tools"]), f0(ag["noisy"]["schema_tokens_est"]), f2(ag["noisy"]["S_a"]), f2(ag["noisy"]["L_a_est"]), "tool estate grown without governance"],
          ["adaptive", f"{ag['adaptive']['tools']} of {ag['noisy']['tools']}", f0(ag["adaptive"]["schema_tokens_est"]), f2(ag["adaptive"]["S_a"]), f2(ag["adaptive"]["L_a_est"]), "Adaptive Tool Surfacing (D13)"]]) +
      bullets([f"4 to {ag['noisy']['tools']} tools multiplies the schema carried in every turn by about {ag['noisy']['schema_tokens_est'] / ag['bounded']['schema_tokens_est']:.0f}x.",
               f"Adaptive surfacing cuts it to {f0(ag['adaptive']['schema_tokens_est'])} tokens before the model sees the task.",
               f"S_a = 1 - share of tools with a functional duplicate; L_a = schema tokens / {f0(AG['budget_tokens'])}-token attention budget."]))
slide("calc", "EACH AGENTIC CONTRIBUTION, IMPLEMENTED", "D10 to D13 and the Mirroring Corollary in agentic/",
      table(["Contribution", "How it runs"], [
          ["D10 RVx-A", "E_a from token counts and round trips, S_a and L_a from the surface"],
          ["D11 Model-tool mirroring", "one model, same tasks, four surfaces: accuracy, tokens, latency, tool errors"],
          ["D12 Verified Agentic Action", "the agent declares the total; the server checks order, payment and stock, and rolls back on mismatch"],
          ["D13 Adaptive Tool Surfacing", "BM25-style retrieval keeps the 12 tools that best match each task"],
          ["Mirroring Corollary", "agent reliability compared across the four surface structures"]]))
slide("calc", "HOW TO IMPLEMENT IT: LLM AND MCP ARCHITECTURE", "Where Fulcrum sits in an agent platform",
      "<div class='loop4'>"
      "<div><b>1 Sense</b><p>MCP gateway or client logs every tools/call; the model reports input and output tokens; schemas are counted per server.</p></div>"
      "<div><b>2 Decide</b><p>Score RVx-A per server and per tool group; flag duplicates (low S_a) and schema bloat (high L_a).</p></div>"
      "<div><b>3 Actuate</b><p>Merge per-table tools into batched bounded-context tools; surface the relevant subset per task.</p></div>"
      "<div><b>4 Verify</b><p>Declared effect against actual effect before commit; re-score the server after every change.</p></div></div>" +
      bullets(["Put the scorer in the MCP gateway or the agent client, where every call and token count already passes.",
               "Gate a new tool in CI: if it lowers the server's RVx-A below the band, it does not ship.",
               "Roll RVx-A up across every MCP server a fleet uses (KM3-A) and fix the worst first."]))
slide("calc", "THE PLAYBOOK FOR AGENTS AND MCP SERVERS", "Seven rules, each the agentic twin of a microservice rule",
      table(["Rule for agents and MCP", "Microservice twin"], [
          ["1 One tool per bounded context, batched", "one service per bounded context; batch the aggregate"],
          ["2 No duplicate tools", "own your contract; no shared model"],
          ["3 Budget the schema: keep L_a well below 1", "keep L within what the team can own"],
          ["4 Surface tools adaptively per task", "keep the critical path short and explicit"],
          ["5 Verify the declared effect before commit", "commit with an outbox"],
          ["6 Gate new tools on RVx-A in CI", "gate the boundary in CI"],
          ["7 Watch the whole tool estate (KM3-A)", "govern the estate, not one boundary"]]))

# =================================================================== 4 the proof
divider("proof", "PART 4", "The proof", "Pre-registered checks, outcomes, and what a reviewer should ask")

slide("proof", "PRE-REGISTERED BEFORE THE MEASURED RUN", "Five checks, reported as they came out",
      table(["Check", "Claim", "Value", "Result"],
            [[c["id"], esc(c["claim"]), (f"{c['value']:.3f}" if isinstance(c["value"], float) else "all four worse (Part 4)" if c["id"] == "H4" else (f"{c['value'][0]:.3f} vs {c['value'][1]:.3f}" if c["id"] == "H5" else "DM: at-risk, DM; MS: at-risk, optimal")),
              (f"<b class='pass'>PASS</b>" if c['pass'] else (f"<b class='fail'>missed: {BL['Fulcrum deployment score (as built)']['misordered']} of 105 pairs misordered</b>" if c['id'] == 'H1'
       else f"<b class='fail'>missed: {BL['Fulcrum RVx (as built)']['misordered']} misordered, {BL['Fulcrum RVx (as built)']['ties']} tied</b>"))] for c in S["checks"]], "t small") +
      bullets(["Load: 2,000 seeded journeys at 16 concurrent users (open cart, add 3 items, check out), then a failure drill per process.",
               "Repeat: 1,000 journeys with a modelled 1 ms delay added to every remote call.",
               "H1 missed by 2 of 105 pairs; H2 (RVx) misordered 6 and tied 24, because every S = 0 boundary scores RVx 0. The checks were not changed after the run."]))

slide("proof", "RESULT 1: LATENCY", f"The distributed monolith was {D['p95_dm_over_ms']:.1f}x slower at p95 than microservices",
      fig("local-latency.svg", "fig wide") +
      f"<div class='row'>{stat(f0(mono['p95_ms']) + ' ms', 'monolith p95', '#4C6A92')}{stat(f0(dm['p95_ms']) + ' ms', 'distributed monolith p95', '#B5452F')}"
      f"{stat(f0(ms['p95_ms']) + ' ms', 'microservices p95', '#2E7D5B')}</div>")
slide("proof", "RESULT 2: THROUGHPUT AND CPU", f"{D['tput_ms_over_dm']:.1f}x the throughput, {D['cpu_dm_over_ms']:.1f}x less CPU per checkout",
      "<div class='stack'>" + fig("local-throughput.svg") + fig("local-cpu.svg") + "</div>")
slide("proof", "RESULT 3: WHERE THE TIME GOES", f"{dm['remote_calls_per_checkout']:.0f} calls and {f0(dm['dmc_wasted_ms_per_checkout'])} ms of wasted wait per checkout",
      "<div class='stack'>" + fig("local-calls.svg") + fig("local-wasted.svg") + "</div>")
slide("proof", "RESULT 4: RESILIENCE", f"Blast radius {pct(dm['blast_radius'])} vs {pct(ms['blast_radius'])}",
      two(fig("local-blast.svg"), table(["Stopped process", "Failed checkouts"],
          [[esc(k), f"{v['failed']}/{v['journeys']}"] for k, v in list(dm["drills"].items()) + list(ms["drills"].items())], "t tiny")))
ho = H["outcomes"]
slide("proof", "RESULT 5: ADD A NETWORK HOP", "A modelled 1 ms hop on every remote call",
      table(["Measure", "Distributed monolith", "Microservices", "Ratio"], [
          ["p95 checkout ms (loopback / 1 ms hop)", f"{f0(dm['p95_ms'])} / {f0(ho['distributed-monolith']['p95_ms'])}", f"{f0(ms['p95_ms'])} / {f0(ho['microservices']['p95_ms'])}", f"{H['derived']['p95_dm_over_ms']:.1f}x with hop"],
          ["wasted wait ms per checkout", f"{f0(dm['dmc_wasted_ms_per_checkout'])} / {f0(ho['distributed-monolith']['dmc_wasted_ms_per_checkout'])}", f"{f0(ms['dmc_wasted_ms_per_checkout'])} / {f0(ho['microservices']['dmc_wasted_ms_per_checkout'])}", ""],
          ["CPU ms per checkout", f"{f0(dm['cpu_ms_per_checkout'])} / {f0(ho['distributed-monolith']['cpu_ms_per_checkout'])}", f"{f0(ms['cpu_ms_per_checkout'])} / {f0(ho['microservices']['cpu_ms_per_checkout'])}", f"{H['derived']['cpu_dm_over_ms']:.1f}x with hop"],
          ["score AUC", f3(S['auc']['deployment score']), "", f"{f3(H['auc']['deployment score'])} with hop"]]) +
      "<p class='note'>Wasted wait grew most where the calls are: the distributed monolith pays the hop about 33 times per checkout, the microservices 3 times. "
      f"The probe was asked for {RB['hop']['requested_ms']:.0f} ms; each fast call actually gained a median {RB['hop']['fast_call_median_added_ms']:.1f} ms on this Windows machine (timer resolution), so this is a heavy-network sensitivity check. No cross-machine network was measured.</p>")
slide("proof", "RESULT 6: MAINTENANCE", "Deployables that had to change, per feature",
      two(fig("local-changes.svg"), bullets([
          "Three features (F01 gift message, F02 tax holiday, F03 fuel surcharge) touched platform-common in build 02, so all 14 deployables had to be rebuilt and released.",
          "In build 03 five of seven features stayed inside one service.",
          "F03 and F05 honestly crossed a boundary, and those two boundaries are exactly the ones Fulcrum's S flags."])))
slide("proof", "RESULT 7: WHAT FULCRUM SAID", f"The score separated the two designs with AUC {S['auc']['deployment score']:.2f}",
      two(fig("local-scores.svg"), table(["Scorer", "AUC (1.0 = perfect)"], [[esc(k), f3(v)] for k, v in S["auc"].items()], "t small") +
          f"<p class='note'>{RB['pairs']['ordered']} of {RB['pairs']['total']} pairs ordered correctly; bootstrap 95% interval "
          f"{RB['auc_ci']['score']['lo']:.2f} to {RB['auc_ci']['score']['hi']:.2f}.</p>"))
rv = RB
slide("proof", "HOW MUCH OF THE SEPARATION IS BUILT IN", "Switch the shared-library rules off and score again",
      two(table(["Variant", "Score AUC", "RVx AUC"], [
          ["as built", f3(rv["as_built"]["score_auc"]), f3(rv["as_built"]["rvx_auc"])],
          ["L without shared domain types", f3(rv["no_shared_types_in_L"]["score_auc"]), f3(rv["no_shared_types_in_L"]["rvx_auc"])],
          ["S from directly edited modules only", f3(rv["direct_edits_only_S"]["score_auc"]), f3(rv["direct_edits_only_S"]["rvx_auc"])],
          ["both rules off", f3(rv["both_removed"]["score_auc"]), f3(rv["both_removed"]["rvx_auc"])]]),
          bullets(["L counts imports from the shared library, and S charges every shared-library edit to all of build 02's deployables.",
                   "The shared library is part of what makes build 02 a distributed monolith, so counting it is the point of the method.",
                   f"With both rules off the score is {f3(rv['both_removed']['score_auc'])}, below counting calls ({f3(S['auc']['baseline: -calls per checkout'])}): falsification check 2 is triggered.",
                   f"E on synchronous boundaries alone: AUC {f3(rv['sync_only_E_auc'])} (event hand-offs are E = 1 by construction)."])) +
      "<p class='note'>Computed by harness/robustness.py from the same stored run.</p>")

bl = BL
blrows = [(k, k) for k in ["Fulcrum deployment score (as built)", "Fulcrum RVx (as built)", "Fulcrum score, shared-library rules off",
                           "baseline: fewer calls per checkout", "baseline: lower sync fan-in + fan-out",
                           "baseline: lower logical coupling (co-changes)", "baseline: no shared-library dependency"]]
slide("proof", "THE FALSIFICATION CHECK, AND ESTABLISHED METRICS", "With the shared-library rules off, Fulcrum does not beat counting calls",
      two(table(["Scorer", "AUC", "DeLong 95%", "misordered", "tied"],
                [[esc(lbl.replace("baseline: ", "")), f3(bl[k]["auc"]), f"{bl[k]['lo']:.2f} to {bl[k]['hi']:.2f}", str(bl[k]["misordered"]), str(bl[k]["ties"])]
                 for k, lbl in blrows], "t compact"),
          bullets(["Check 2, written before the run: the claim fails if, without the shared-library rules, the score is no better than counting calls. It is triggered.",
                   "One smell check, 'does the callee import the shared library?', separates the builds perfectly: the builds differ above all in that one decision.",
                   "<b>Shown:</b> Fulcrum is computable end to end on real code, its math holds, and it flags a shared-model distributed monolith and names the fix.",
                   "<b>Not shown:</b> that the composite beats simpler coupling metrics. That needs independently labelled boundaries from systems that differ in more than one decision (the paper's H2 study)."])) +
      f"<p class='note'>Tie-aware AUC with DeLong intervals, harness/baselines.py. {bl['_n']['dm']} + {bl['_n']['ms']} boundaries, so intervals are wide.</p>")
if OPENLOOP and OPENLOOP.get("ratios"):
    ob, orr = OPENLOOP["builds"], OPENLOOP["ratios"]

    def mci(x, fmt="{:.0f}"):
        return fmt.format(x["mean"]) + ("" if x["lo"] is None else f" ({fmt.format(x['lo'])} to {fmt.format(x['hi'])})")
    slide("proof", "OPEN-LOOP LOAD WITH REPEATS", f"{OPENLOOP['rate']:.0f} journeys per second arriving on schedule, {ob['monolith']['p95']['n']} repeats",
          table(["Build", "p95 checkout ms, mean (95% interval)", "CPU ms per checkout, mean (95% interval)", "failed journeys"], [
              ["Monolith", mci(ob["monolith"]["p95"]), mci(ob["monolith"]["cpu"]), f"{ob['monolith']['failed']} of {ob['monolith']['journeys']}"],
              ["Distributed monolith", mci(ob["distributed-monolith"]["p95"]), mci(ob["distributed-monolith"]["cpu"]), f"{ob['distributed-monolith']['failed']} of {ob['distributed-monolith']['journeys']}"],
              ["Microservices", mci(ob["microservices"]["p95"]), mci(ob["microservices"]["cpu"]), f"{ob['microservices']['failed']} of {ob['microservices']['journeys']}"],
              ["<b>DM / microservices</b>", f"<b>{orr['p95_dm_over_ms']['min']:.0f}x to {orr['p95_dm_over_ms']['max']:.0f}x per run</b>", "<b>" + mci(orr["cpu_dm_over_ms"], "{:.1f}") + "x</b>", ""]], "t compact") +
          bullets(["Open loop: arrivals do not wait for replies, and latency counts from each journey's intended start, so queueing is not hidden.",
                   f"At this rate the distributed monolith fell behind and some journeys timed out; in every repeat its p95 was {orr['p95_dm_over_ms']['min']:.0f}x to {orr['p95_dm_over_ms']['max']:.0f}x the microservices'. A closed loop hides this by slowing arrivals down.",
                   "The CPU ratio is smaller than closed loop: at a fixed rate every build runs equally long, so idle CPU of 14 vs 8 JVMs counts.",
                   "Shared machine and same-host load generator: absolute latency is higher than the main run; builds ran back to back in each repeat."]))
slide("research", "RELATED WORK", "Where Fulcrum sits among established metrics",
      table(["Line of work", "Reference", "Relation to Fulcrum"], [
          ["Structural coupling for microservices", "Panichella, Rahman, Taibi, CLOSER 2021 (17 projects)", "fan-in + fan-out baseline; part of L"],
          ["Logical (change) coupling", "Gall, Hajek, Jazayeri, ICSM 1998", "S is a per-boundary form of it"],
          ["Decomposition quality", "Mono2Micro (SM, IFN, ICP, NED); 2026 comparative evaluation", "the comparison set for split quality"],
          ["Anti-patterns and smells", "Taibi et al. taxonomy of 20; Arcan (shared persistence, cyclic deps)", "the shared-library smell check separated ShopCore alone"],
          ["Validating a measure", "Kitchenham, Pfleeger, Fenton, IEEE TSE 1995", "known groups is one strand of construct validity"],
          ["Measuring latency", "Schroeder et al., NSDI 2006; coordinated omission (wrk2)", "open-loop run measured from intended start"]], "t compact") +
      "<p class='note'>Fulcrum's contribution is the combination at one boundary, the weakest-signal remedy and the governance loop; "
      "whether the combination beats each of these alone is the open question.</p>")
slide("proof", "HOW THIS IS VALIDATED ON AWS", "Two pieces of AWS evidence, kept apart",
      two("<b class='h'>1. The paper's AWS benchmark (Sec 12.11), already run</b>" + bullets([
          "36 purpose-built boundaries as AWS Lambda functions, X-Ray tracing, least-privilege IAM, 5 replications.",
          "Designed so each signal drives its own outcome: E tracked p95 latency, L tracked cost, S tracked errors.",
          "A fused composite was the most robust scorer across domains.",
          "Shows the three signals are measurable on real AWS infrastructure and point the right way."]),
          "<b class='h'>2. The ShopCore runner in aws/, ready to run</b>" + bullets([
          "Terraform: one EC2 instance, latest Amazon Linux 2023, all three builds with 3 repeats, results to a private S3 bucket, then it terminates.",
          "No inbound rules, no SSH key, IMDSv2 only; the role reads bundle/* and writes results/* in one bucket.",
          "Encrypted, TLS-only, 7-day bucket; encrypted root volume; hard stop caps the cost.",
          "Region, instance type, profile and account id are placeholders; allowed_account_ids refuses any other account.",
          "Adds run-to-run intervals on cloud hardware. A real network between services needs one service per host, the next layout to add."])))
slide("proof", "ENVIRONMENT AND THREATS TO VALIDITY", "What the run used, and what could bias it",
      two(table(["", ""], [["CPU", esc(f"{ENV['cpu']}, {ENV['physical_cores']} cores, {ENV['logical_cpus']} logical")], ["Memory", f"{ENV['ram_gb']} GB"],
                           ["OS", esc(ENV['os'])], ["Java", esc(ENV['java'])], ["JVM flags", esc(ENV['jvm_flags'])],
                           ["Spring Boot", ENV['spring_boot']], ["Python", ENV['python']], ["Database", esc(ENV['database'])],
                           ["Network", esc(ENV['network'])], ["Load", esc(ENV['load'])]], "t compact"),
          bullets(["<b>Internal:</b> one author built both designs and all 7 features; one run per setting.",
                   "<b>Construct:</b> L is structural; S rests on 0 to 4 changes per service; E includes CPU queueing.",
                   f"<b>Conclusion:</b> {RB['n']['dm']} + {RB['n']['ms']} boundaries; AUC interval {RB['auc_ci']['score']['lo']:.2f} to {RB['auc_ci']['score']['hi']:.2f}.",
                   "<b>External:</b> one Java domain, in-memory H2, loopback, closed-loop load.",
                   "<b>Falsified if:</b> over 5 repeats the AUC's lower bound falls below 0.8, or with the shared-library rules off the score is no better than counting calls."])))
slide("proof", "THINK LIKE A REVIEWER", "The questions we would ask, answered",
      table(["Question", "Answer"], [
          ["Is build 02 a strawman?", "Every decision is common migration practice (Part 2). It passes the same journeys with 0 failures."],
          ["Did you tune the score after seeing data?", "Definitions, weights, bands and H1 to H5 were written before the run and not changed; the two strict checks missed and are reported. Next run: protocol deposited with a hash first."],
          ["Loopback hides network cost.", "It favours build 02; 14 JVMs on one CPU penalize it. The AWS slide lists what each run can show."],
          ["One run only?", f"One run per setting; bootstrap AUC interval {RB['auc_ci']['score']['lo']:.2f} to {RB['auc_ci']['score']['hi']:.2f}. Repeats with intervals need an idle machine; the AWS runner does 3."],
          ["Seven features is a short history.", "Yes; it is why ordering to payment hit S = 0. Real estates should use 6 to 12 months."],
          ["Is L really cognitive load?", "No: capacity is constant, so L is structural (paper Proposition 7)."],
          ["Does this prove RVx predicts production outcomes?", "No. It is a known-groups test. The paper's organic-production study (H2) is still to be run."],
          ["Does the composite beat simpler metrics?", "Not here: with the shared-library rules off it is below counting calls (falsification slide)."]], "t small"))

divider("research", "PART 5", "The Khan family, tested", "Every named contribution, its formula, the run's numbers, and a verdict")
vlab = {"tested-held": "<b class='pass'>tested, held</b>", "tested-failed": "<b class='fail'>tested, failed</b>",
        "verified": "<b class='pass'>verified</b>", "illustrated": "<b>illustrated</b>", "computed": "<b>computed</b>",
        "applied": "<b>applied</b>", "measured": "<b class='pass'>measured</b>", "harness ready": "<b>harness ready</b>", "mixed": "<b class='fail'>mixed</b>", "partly held": "<b>partly held</b>", "partly applied": "<b>partly applied</b>"}
order = ["law", "D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "D10", "D11", "D12", "D13", "corollary"]
kn = {k: KF[k].get("numbers", {}) for k in KF}
evid = {
    "law": f"break one signal of a measured optimal boundary: score {f3(kn['law']['measured_score'])} becomes {f3(kn['law']['lowE_score'])}, {f3(kn['law']['noS_score'])}, {f3(kn['law']['highL_score'])}",
    "D1": f"m x o = {f1(kn['D1']['m_dm'])} x {f2(kn['D1']['o_dm'])} = {f1(kn['D1']['mo_dm'])} ms vs {f1(kn['D1']['mo_ms'])} ms; S = 0 on {kn['D1']['s_zero_dm']} of {kn['D1']['n_dm']}",
    "D2": f"score AUC {f3(kn['D2']['auc_score'])} vs calls baseline {f3(kn['D2']['auc_calls'])}; {RB['pairs']['ordered']} of {RB['pairs']['total']} pairs",
    "D3": f"22 boundaries: bounded (max {f3(kn['D3']['max_rvx'])}), monotone {kn['D3']['p2_ok']}/{kn['D3']['p2_checks']}, all {kn['D3']['n_zero_S']} S = 0 give RVx 0",
    "D4": f"build 02: {kn['D4']['dm_fragments']} fragments, {kn['D4']['dm_optimal']} optimal; build 03: {kn['D4']['ms_fragments']} fragments, {kn['D4']['ms_optimal']} optimal",
    "D5": f"mean score {f3(kn['D5']['before_mean'])} to {f3(kn['D5']['after_mean'])}; {kn['D5']['after_s_zero']} seams flagged",
    "D6": f"I = {f3(kn['D6']['I_dm'])} vs {f3(kn['D6']['I_ms'])}",
    "D7": f"traffic-weighted {f3(kn['D7']['dm_tw'])} vs {f3(kn['D7']['ms_tw'])}; Level {kn['D7']['level']}",
    "D8": f"W per checkout {f1(kn['D8']['dm_ms'])} vs {f1(kn['D8']['ms_ms'])} ms; {f0(kn['D8']['dm_h'])} vs {f0(kn['D8']['ms_h'])} request-hours per 10M",
    "D9": "D2 to D8 run on one system with one data set",
}
slide("research", "VERDICTS, FROM harness/khan_family.py", "Fifteen named contributions, checked against the run",
      table(["ID", "Contribution", "Evidence from this run", "Verdict"],
            [[k if k not in ("law", "corollary") else k.title(), esc(KF[k]["name"]),
              evid.get(k, esc(KF[k].get("how", ""))), vlab[KF[k]["verdict"]]] for k in order], "t tiny"))
d3 = kn["D3"]
slide("research", "D3, PROPOSITIONS 1 TO 7 ON MEASURED DATA", "The paper's proofs, checked numerically on 22 boundaries",
      table(["Proposition", "Check", "Result"], [
          ["1 Boundedness", f"every RVx in [0, {f3(d3['ceiling'])}); highest measured {f3(d3['max_rvx'])}", "held"],
          ["2 Monotonicity", "raise E or S by 0.01, or lower L by 0.01: RVx rose", f"{d3['p2_ok']} of {d3['p2_checks']}"],
          ["3 Weakest-link collapse", f"all {d3['n_zero_S']} boundaries with S = 0 have RVx = 0", "held"],
          ["4 Exponent identifiability", f"doubling every exponent kept the order of {d3['p4_agree']} of {d3['p4_pairs']} pairs (exact only as epsilon vanishes)", "near-exact, as stated"],
          ["5 Ceiling from epsilon", f"perfect E and S at the lowest measured L ({f3(d3['p5_minL'])}) give {f3(d3['p5_val'])}; the L to 0 limit is {f3(d3['p5_limit'])}", "held"],
          ["6 Normalizer invariance", "x/(1+x) and 1 - e^(-x) give the same ranking", "held"],
          ["7 Degradation", "capacity is constant, so L is reported as structural", "applies"]]) +
      "<p class='note'>D10 to D13 and the Mirroring Corollary run on an MCP tool server in the AI section.</p>")

# =================================================================== 5 benefits
divider("money", "PART 6", "The benefits", "What the right boundaries bought, and what Fulcrum gives a team")
slide("money", "WHAT THE RIGHT BOUNDARIES BOUGHT", "Same features, same data, same load: build 03 against build 02",
      "<div class='grid3'>" +
      stat(f"{D['p95_dm_over_ms']:.1f}x", "faster p95 checkout", "#2E7D5B") +
      stat(f"{D['tput_ms_over_dm']:.1f}x", "more checkouts per second at the same 16 users", "#2E7D5B") +
      stat(f"{D['cost_saving_ms_vs_dm_pct']:.0f}%", "less compute per checkout", "#B45309") +
      stat(f"{dm['remote_calls_per_checkout']:.0f} → {ms['remote_calls_per_checkout']:.0f}", "blocking calls per checkout", "#1D4ED8") +
      stat(f"{pct(dm['blast_radius'])} → {pct(ms['blast_radius'])}", "checkouts lost while one process is down", "#B91C1C") +
      stat("14 → 1", "deployables for a shared-model feature (F01, F02)", "#6D28D9") + "</div>" +
      f"<p class='note'>And the monolith was still fastest ({f0(mono['p95_ms'])} ms p95) and cheapest: microservices are worth it for independent "
      "deployment, scaling and failure isolation, not by default. That is the point of measuring.</p>")

slide("money", "COST AT SCALE (ILLUSTRATIVE)", "10 million checkouts a month, CPU only",
      table(["Build", "CPU ms / checkout", "USD / month", "Wasted request-hours / month"], [
          ["Monolith", f1(co["monolith"]["cpu_ms"]), f"${f2(co['monolith']['usd_10m_month'])}", "0"],
          ["Distributed monolith", f1(co["distributed-monolith"]["cpu_ms"]), f"${f2(co['distributed-monolith']['usd_10m_month'])}", f0(dd["W_hours"])],
          ["Microservices", f1(co["microservices"]["cpu_ms"]), f"${f2(co['microservices']['usd_10m_month'])}", f0(dmx["W_hours"])]]) +
      "<p class='note'>The dollar figures are small because this measures CPU seconds on tiny H2 services at on-demand price. The ratio is what "
      "transfers: a real estate with heavier services, more replicas, memory and on-call cost pays the same multiple on a much larger base.</p>")

db, dsum, drat, das = DC["builds"], DC["summary"], DC["ratios"], DC["assumptions"]
slide("money", "DEPLOYMENT MODELS, PRICED FROM THE MEASURED PROFILE", "Single server, containers, serverless: what each build costs",
      table(["Build", "Single server (2 VMs)", "Containers", "Serverless"], [
          [lbl, f"${f0(dsum[a]['single_server'])}", f"${f0(dsum[a]['containers'])} ({db[a]['containers']['task_count']} tasks)", f"${f0(dsum[a]['serverless'])}"]
          for a, lbl in [("monolith", "Monolith"), ("distributed-monolith", "Distributed monolith"), ("microservices", "Microservices")]] +
          [["<b>DM / microservices</b>", f"<b>{drat['single_server']['dm_over_ms']:.1f}x</b>", f"<b>{drat['containers']['dm_over_ms']:.1f}x</b>", f"<b>{drat['serverless']['dm_over_ms']:.1f}x</b>"]]) +
      f"<p class='note'>Servers and tasks run provisioned for the peak around the clock; functions bill per use, and the serverless column "
      "prices no database. USD per month for {das['checkouts_per_month']:,.0f} checkout journeys, sized for {das['peak_per_s']:.0f} journeys/s at "
      f"{das['target_util']:.0%} CPU, {das['replicas']} copies of everything, {das['fn_memory_mb']:.0f} MB functions. Illustrative list prices from "
      "harness/pricing.json with their source pages; no account or region assumed. A model priced from the measured local profile, "
      "not a run on those platforms: no cold starts, discounts, load balancers or data transfer.</p>")
sd, sm, so = db["distributed-monolith"]["serverless"], db["microservices"]["serverless"], db["monolith"]["serverless"]
slide("money", "WHY SERVERLESS PUNISHES A DISTRIBUTED MONOLITH MOST", f"{pct(sd['billed_waiting_share'])} of its billed function time is waiting",
      two(calc(["billed = &Sigma; over functions of handling time, incl. waiting on callees",
                f"monolith: {so['invocations_per_journey']:.0f} invocations, {f0(so['billed_ms_per_journey'])} ms billed",
                f"distributed monolith: {sd['invocations_per_journey']:.1f} invocations, <b>{f0(sd['billed_ms_per_journey'])} ms</b> billed",
                f"&nbsp;&nbsp;of which waiting: <b>{pct(sd['billed_waiting_share'])}</b>",
                f"microservices: {sm['invocations_per_journey']:.1f} invocations, {f0(sm['billed_ms_per_journey'])} ms billed",
                f"cost per million journeys: ${f2(so['usd_per_million_journeys'])} / ${f2(sd['usd_per_million_journeys'])} / ${f2(sm['usd_per_million_journeys'])}"]),
          bullets(["A synchronous chain bills the caller and the callee for the same wall-clock time, so low E becomes duplicated billed seconds.",
                   f"DM ÷ microservices: {drat['serverless']['dm_over_ms']:.1f}x on serverless against {drat['single_server']['dm_over_ms']:.1f}x on a single server.",
                   f"Billed waiting per journey: {f0(sd['billed_waiting_ms_per_journey'])} ms against {f0(sm['billed_waiting_ms_per_journey'])} ms for microservices.",
                   "Prime Video's monitoring service met a related cost: per-step orchestration and data hand-offs between serverless components.",
                   "Containers tax the other way: 28 tasks, each rounded up to a valid size and run twice, busy or not."])))
pb = [
    ["1 Score before you split", "S near 0, many planned calls", f"build 02 cut: S = 0 on {edm['s_zero']} of {edm['n']}"],
    ["2 One service per bounded context, not per table", "low E on tiny calls", f"price E {f2(price['E'])} became {f2(CUT['ms-ordering -> ms-pricing']['E'])}"],
    ["3 Batch the aggregate", "calls grow with input size", f"{dm['remote_calls_per_checkout']:.0f} calls became {ms['remote_calls_per_checkout']:.0f}"],
    ["4 Commit with an outbox", "compensation code, dual writes", f"blast radius {pct(dm['blast_radius'])} became {pct(ms['blast_radius'])}"],
    ["5 Replicate, don't call, for reference data", "remote read on every request", "customer or catalog down: 0% failed"],
    ["6 Own your contract", "a shared entity library", "shared-model feature: 14 deployables became 1"],
    ["7 Keep the critical path short and explicit", "everything synchronous", "3 of 7 services can fail a checkout, by design"],
    ["8 Never chain synchronous functions on serverless", "A waits on B waits on C", f"modelled: {f0(sd['billed_waiting_ms_per_journey'])} vs {f0(sm['billed_waiting_ms_per_journey'])} ms billed waiting"],
    ["9 Gate the boundary in CI", "regressions found in production", "F01 would be flagged against 13 services"],
    ["10 Re-measure and watch the flagged seams", "redesign without Verify", "ordering to payment still has S = 0"]]
slide("money", "THE FULCRUM PATTERN PLAYBOOK", "Ten rules for anyone building microservices, each measured",
      table(["Pattern", "Violation looks like", "Measured in ShopCore"], pb, "t compact"))
slide("money", "CHOOSING A DEPLOYMENT MODEL WITH THE SAME SIGNALS", "Fix the boundary first, then pick where it runs",
      table(["If your boundaries look like", "Run it as", "Why, from this run"], [
          ["mostly in-process work, one team", "a monolith on a single server", f"cheapest on every model: ${f0(dsum['monolith']['single_server'])} a month here"],
          ["high E and high S, independent scaling needs", "containers, right-sized", f"microservices ${f0(dsum['microservices']['containers'])} with {db['microservices']['containers']['task_count']} tasks"],
          ["event-driven, high E, spiky load", "serverless, batched calls and events only", f"microservices ${f0(dsum['microservices']['serverless'])} on functions"],
          ["low E or low S anywhere", "fix the boundary first", f"the distributed monolith costs {drat['serverless']['dm_over_ms']:.1f}x on serverless and {drat['containers']['dm_over_ms']:.1f}x on containers"]]))

slide("money", "REAL WORLD", "This is not hypothetical",
      "<div class='cards4'>"
      "<div class='card'><div class='big'>90%</div><b>Amazon Prime Video</b><p>Moved one Video Quality Analysis monitoring tool from distributed components into one process: "
      "infrastructure cost down by over 90%.</p><small>Prime Video Tech blog, March 2023 (archived): "
      "<a href='https://web.archive.org/web/20230323220106/https://www.primevideotech.com/video-streaming/scaling-up-the-prime-video-audio-video-monitoring-service-and-reducing-costs-by-90'>web.archive.org/…/reducing-costs-by-90</a><br>Werner Vogels: <a href='https://www.allthingsdistributed.com/2023/05/monoliths-are-not-dinosaurs.html'>allthingsdistributed.com/2023/05/monoliths-are-not-dinosaurs</a></small></div>"
      "<div class='card'><div class='big'>140 to 1</div><b>Segment</b><p>Consolidated 140+ per-destination services into one after shared-library changes had to be "
      "deployed across dozens of services.</p><small>Segment engineering blog, July 2018 (now Twilio): "
      "<a href='https://www.twilio.com/en-us/blog/developers/best-practices/goodbye-microservices'>twilio.com/en-us/blog/…/goodbye-microservices</a></small></div>"
      "<div class='card'><div class='big'>4 to 1</div><b>Istio</b><p>1.5 merged Pilot, Galley, Citadel and the injector into istiod: released together, "
      "scaled together, run by one team. Mixer was deprecated, not merged.</p><small>Istio blog, March 2020: "
      "<a href='https://istio.io/latest/blog/2020/istiod/'>istio.io/latest/blog/2020/istiod</a></small></div>"
      "<div class='card'><div class='big'>9x / 15x</div><b>Google Service Weaver</b><p>Up to 9x lower cost and 15x lower latency with every component in one "
      "process; about 2 to 3x in its default deployment. A 2023 research result; maintenance mode since December 2024.</p><small>HotOS 2023 paper: "
      "<a href='https://sigops.org/s/conferences/hotos/2023/papers/ghemawat.pdf'>sigops.org/…/hotos/2023/papers/ghemawat.pdf</a><br>Status: <a href='https://github.com/ServiceWeaver/weaver'>github.com/ServiceWeaver/weaver</a></small></div></div>"
      "<p class='note'>Each is the same lesson ShopCore measures: a boundary that does little work per call, or shares a library that changes, is expensive. "
      "Prime Video was one service, not all of Prime Video.</p>")

slide("money", "WHAT A TEAM GETS FROM FULCRUM", "Four places to use it",
      table(["When", "What Fulcrum does", "In ShopCore terms"], [
          ["Before a split", "estimate S and L from the monolith's history and code; model E from the planned calls", "build 02's per-table cut would have shown S near 0 and 33 calls before any code moved"],
          ["On every pull request", "advisory: which boundary got worse, and which signal", "F01 editing platform-common would be flagged against 13 services"],
          ["In CI/CD", "fitness gate on a calibrated band", "block a new chatty synchronous call into checkout"],
          ["Across the portfolio (KM3)", "rank boundaries by score and traffic, freeze during incidents", "fix ordering to payment and ordering to fulfilment next"]], "t small"))

slide("money", "LAB LESSON 9, PROPOSED EXTENSION", "The same failure in AI-agent tool surfaces (RVx-A)",
      two("<div class='formula'>RVx-A = r / (1 + r), r = E_a^1.2 &times; S_a / (L_a^0.8 + 0.1)</div>" + bullets([
          "<b>E_a</b>: token-and-latency efficiency, useful tool work over total interaction cost.",
          "<b>S_a</b>: tool distinctness, 1 minus how often a tool is co-invoked with or redundant against another.",
          "<b>L_a</b>: agent context load, the tool surface against the model's attention budget.",
          "An over-tooled agent is a distributed monolith of tools."]),
          "<div class='box warn'><b>Status: proposed, not validated.</b><br><br>ShopCore does not test RVx-A; we include it because the lab and the paper do, "
          "and because the same harness pattern (probe, change history, surface count) is how it would be measured.</div>"))

# =================================================================== the lab lessons, with ShopCore numbers
slide("close", "THE IMMERSIVE LAB, WITH REAL NUMBERS", f"All nine lessons of {esc(LAB)}, measured on ShopCore",
      table(["Lesson", "The lab's idea", "ShopCore's measured number"], [
          ["1 Healthy vs chatty", "short path vs many hops", f"{ms['remote_calls_per_checkout']:.0f} vs {dm['remote_calls_per_checkout']:.0f} blocking calls per checkout"],
          ["2 The RVx score", "one health score per boundary", f"deployment score {f3(cust['score'])} (at risk) vs {f3(inv['score'])} (optimal); RVx {f3(cust['rvx'])} vs {f3(inv['rvx'])}"],
          ["3 Fulcrum loop", "measure, decide, change, verify", f"mean score {f3(edm['mean'])} &rarr; {f3(ems['mean'])} after the redesign"],
          ["4 Khan's Law", "weakest dimension wins", f"S to 0 on a healthy boundary: RVx {f3(Wk['whatif'][0]['rvx'])} &rarr; {f3(Wk['whatif'][2]['rvx'])}"],
          ["5 Granularity Paradox", "hops without decoupling", f"{dm['remote_calls_per_checkout']:.0f} crossings x {f1(Wk['paradox']['o_dm'])} ms overhead; S = 0 on {edm['s_zero']} of {edm['n']}"],
          ["6 DMC", "W = N x t x (1 - E)", f"{f0(dd['W_hours'])} vs {f0(dmx['W_hours'])} wasted request-hours per 10M checkouts"],
          ["7 SCS", "C x R x i/(i+5)", f"interaction term {f3(sc['distributed-monolith']['I'])} vs {f3(sc['microservices']['I'])}"],
          ["8 KM3", "govern the estate", f"{edm['bands']['optimal']} of {edm['n']} vs {ems['bands']['optimal']} of {ems['n']} boundaries optimal"],
          ["9 RVx-A", "tool sprawl = service sprawl", "proposed; not measured in this experiment"]], "t small"))

slide("close", "RUN IT YOURSELF", "Reproduce the whole experiment in under an hour",
      "<div class='code'>mvn package &nbsp;&nbsp;# 27 modules, with tests<br>python harness/run_experiment.py --requests 2000 --concurrency 16 --drill 40<br>"
      "python harness/analyze.py<br>python harness/worked_examples.py &nbsp;&nbsp;# every calculation in this deck<br>python harness/khan_family.py &nbsp;&nbsp;# every Khan-family verdict<br>python harness/deploy_cost.py &nbsp;&nbsp;# single server, containers, serverless<br>"
      "python harness/charts.py --summary results/summary.json --tag local</div>" + bullets([
          "Needs Java 21, Maven and Python. No Docker, no database server.",
          "Read results/RESULTS.md (checks, per-boundary E, S, L, drills) and results/worked.json (the step-by-step numbers).",
          "Optional: run on AWS with the Terraform in aws/ (no credentials in code, no inbound ports).",
          f"Score your own CSV in the calculator: {esc(CALC)}"]))

slide("close", "MEASURE YOUR OWN SYSTEM", "Four steps, data you already have",
      table(["Step", "Data", "Compute"], [
          ["1 E", "OpenTelemetry, Jaeger or X-Ray traces", "callee span self time / caller client span time, per caller and callee"],
          ["2 S", "6 to 12 months of git history", "1 - (changes touching this service and another) / (changes touching it); count shared-library changes against all dependants"],
          ["3 L", "imports, dependencies, CODEOWNERS", "(shared model types + sync deps + sync callers + 0.5 x event links) / 20, or complexity / team capacity"],
          ["4 Score", "the three numbers", "(E + S + 1 - L) / 3 banded, RVx beside it; read the weakest signal"]]))

slide("close", "JOIN THE STUDY", "Help turn a strong hypothesis into evidence",
      two(bullets([
          "Run the measurement on your services and share an <b>anonymised</b> table: boundary, E, S, L.",
          "Add outcomes if you have them: p95, error rate, cost, deployment frequency, incidents.",
          "That is the organic-production evidence the paper's protocol (Sec 12, hypothesis H2) asks for.",
          "Every contribution is credited in the next edition of the study."]),
          f"<div class='box links'><b>Paper</b><br>{esc(PAPER)}<br><br><b>Site, calculator and lab</b><br>{esc(SITE)}<br><br>"
          f"<b>Code and proof</b><br>{esc(PROOF)}<br><br><b>Microservices Recipes (free book)</b><br>{esc(BOOK)}<br>{esc(BOOKGH)}<br><br>"
          "<b>Comment \"FULCRUM\"</b> or message me for the data template.</div>"))

slides.append(("end", "", "", ""))
slide("close", "THE BOOK", "Microservices Recipes: The Architect's Field Guide",
      two("<div class='fig'>" + img("book/cover.png") + "</div><p class='note'>Read: vaquarkhan.github.io/microservices-recipes-a-free-gitbook<br>Source: github.com/vaquarkhan/microservices-recipes-a-free-gitbook</p>", bullets([
          "The free book this research grew from, kept in public since 2019; Fulcrum is its Adaptive Granularity Governance chapter.",
          "Part X, The science behind the metric, covers pricing the waste and keeping the measurement honest.",
          "Read online: vaquarkhan.github.io/microservices-recipes-a-free-gitbook/",
          "Source: github.com/vaquarkhan/microservices-recipes-a-free-gitbook",
          "DOI 10.5281/zenodo.22654421"])))
slide("close", "HOW TO CITE THIS WORK", "If you use the paper, the experiment or the book, please cite it",
      "<table class='t compact'><tr><td><b>Paper (APA)</b></td><td>Khan, V. (2026). Fulcrum: Quantitative, governed granularity for microservice boundaries with the RVx Index. Zenodo. https://zenodo.org/records/23284522</td></tr><tr><td><b>This experiment (APA)</b></td><td>Khan, V. (2026). ShopCore: a reproducible test of the Fulcrum / RVx Index on one shop built three ways [Software and report]. https://vaquarkhan.github.io/fulcrum-rxy/shopcore/</td></tr><tr><td><b>Book (APA)</b></td><td>Khan, V. (2026). Microservices recipes: The architect&#x27;s field guide (Version 2.1). https://doi.org/10.5281/zenodo.22654421</td></tr></table>"
      "<div class='code' style='font-size:17px;line-height:1.35'>@misc{khan2026fulcrum,<br>&nbsp;&nbsp;author = {Khan, Viquar},<br>&nbsp;&nbsp;title&nbsp;&nbsp;= {Fulcrum: Quantitative, Governed Granularity for Microservice Boundaries with the RVx Index},<br>&nbsp;&nbsp;year&nbsp;&nbsp; = {2026},<br>&nbsp;&nbsp;publisher = {Zenodo},<br>&nbsp;&nbsp;url&nbsp;&nbsp;&nbsp;&nbsp;= {https://zenodo.org/records/23284522}<br>}<br>@misc{khan2026shopcore,<br>&nbsp;&nbsp;author = {Khan, Viquar},<br>&nbsp;&nbsp;title&nbsp;&nbsp;= {ShopCore: a reproducible test of the Fulcrum / RVx Index on one shop built three ways},<br>&nbsp;&nbsp;year&nbsp;&nbsp; = {2026},<br>&nbsp;&nbsp;url&nbsp;&nbsp;&nbsp;&nbsp;= {https://vaquarkhan.github.io/fulcrum-rxy/shopcore/}<br>}<br>@book{khan2026recipes,<br>&nbsp;&nbsp;author = {Khan, Viquar},<br>&nbsp;&nbsp;title&nbsp;&nbsp;= {Microservices Recipes: The Architect&#x27;s Field Guide},<br>&nbsp;&nbsp;edition = {2}, version = {2.1}, year = {2026},<br>&nbsp;&nbsp;doi&nbsp;&nbsp;&nbsp;&nbsp;= {10.5281/zenodo.22654421},<br>&nbsp;&nbsp;url&nbsp;&nbsp;&nbsp;&nbsp;= {https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/}<br>}</div>")
slide("close", "LEARN MORE", "Questions, collaboration or data to share? Get in touch",
      two(bullets([
          "LinkedIn: www.linkedin.com/in/vaquar-khan-b695577/",
          "Mentorship: adplist.org/mentors/vaquar-khan",
          "ORCID: orcid.org/0009-0008-3592-4162",
          "Paper: zenodo.org/records/23284522",
          "Code, calculator and lab: github.com/vaquarkhan/fulcrum-rxy",
          "This experiment online: vaquarkhan.github.io/fulcrum-rxy/shopcore/"]),
          "<div class='box'><b>Join the study.</b><br><br>Run the measurement on your own services and share an anonymised table of boundary, E, S and L, "
          "with outcomes if you have them. Message me on LinkedIn for the data template; every contribution is credited.</div>"))
slide("close", "DISCLAIMER", "Read before you quote or reuse",
      "<ul><li>This is independent research by the author. The views are his own and do not represent his employer or any other organization; it is not affiliated with or endorsed by any vendor named here.</li><li>Experiment numbers come from the author&#x27;s own runs on one machine, as described; they are a known-groups test, not a prediction for any production system.</li><li>Prices are illustrative public list prices used to compare architectures; check your own provider and region before making a decision.</li><li>Real-world cases are summarized from their public sources, which are cited; all product names and trademarks belong to their owners.</li><li>The material is provided as is, without warranty of any kind. Measure your own system before acting on any number here.</li></ul><p class='note'>{COPYRIGHT}</p>".replace("{COPYRIGHT}", COPYRIGHT))


# =================================================================== render
CSS = """
@page { size: 1920px 1080px; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: 'Segoe UI', Helvetica, Arial, sans-serif; color: #111827; }
.page { width: 1920px; height: 1080px; display: flex; flex-direction: column; padding: 64px 96px 48px; position: relative;
        page-break-after: always; overflow: hidden; background: #ffffff; }
.bar { position: absolute; left: 0; top: 0; bottom: 0; width: 18px; }
.kicker { font-size: 24px; letter-spacing: .16em; font-weight: 700; }
h1 { font-size: 56px; line-height: 1.12; margin: 12px 0 28px; font-weight: 750; }
.content { flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column; gap: 24px; font-size: 32px; line-height: 1.38; }
.footer { display: flex; justify-content: space-between; font-size: 20px; color: #6B7280; border-top: 2px solid #E5E7EB; padding-top: 12px; }
ul { margin: 0; padding-left: 34px; } li { margin: 0 0 12px; }
.two { display: flex; gap: 48px; flex: 1 1 auto; min-height: 0; } .two > div { flex: 1 1 0; min-width: 0; min-height: 0; display: flex; flex-direction: column; gap: 18px; }
.fig { flex: 1 1 auto; min-height: 0; display: flex; align-items: center; justify-content: center; background: #0F172A;
       border: 2px solid #1E293B; border-radius: 18px; padding: 14px; }
.fig img { width: 100%; height: 100%; object-fit: contain; }
.fig.full { padding: 6px; } .fig.wide { max-height: 640px; }
.stack { display: flex; flex-direction: column; gap: 22px; flex: 1 1 auto; min-height: 0; } .stack > .fig { flex: 1 1 0; padding: 8px; }
.row { display: flex; gap: 28px; } .grid3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 28px; }
.stat { flex: 1; background: #F3F4F6; border-radius: 16px; padding: 22px 28px; }
.stat .v { font-size: 64px; font-weight: 800; } .stat .l { font-size: 26px; color: #4B5563; }
.cards3, .cards4 { display: flex; gap: 26px; } .card { flex: 1; border: 2px solid #E5E7EB; border-radius: 18px; padding: 26px; font-size: 27px; }
.card .big { font-size: 60px; font-weight: 800; color: #111827; } .card b { font-size: 28px; } .card p { margin: 10px 0; } .card small { color: #6B7280; font-size: 17px; word-break: break-all; } .card small a { color: #1D4ED8; }
.sig .big { color: #0F766E; }
.formula { font-size: 32px; background: #F0FDFA; border: 2px solid #99F6E4; border-radius: 16px; padding: 18px 26px; font-family: Consolas, monospace; }
.formula.big { font-size: 50px; text-align: center; white-space: nowrap; }
.calc { font-family: Consolas, monospace; font-size: 28px; line-height: 1.55; background: #F8FAFC; border: 2px solid #CBD5E1; border-left: 10px solid #1D4ED8;
        border-radius: 14px; padding: 18px 24px; }
.calc.s { font-size: 22px; padding: 10px 14px; margin: 10px 0; border-left-width: 6px; }
.bands { display: flex; gap: 18px; flex-wrap: wrap; } .b { padding: 10px 22px; border-radius: 40px; color: #fff; font-weight: 700; font-size: 24px; }
.bands.big .b { font-size: 28px; padding: 14px 26px; }
.b.r { background: #B91C1C; } .b.a { background: #B45309; } .b.g { background: #15803D; }
.quote { font-size: 36px; font-style: italic; border-left: 10px solid #0F766E; padding: 8px 0 8px 32px; color: #1F2937; line-height: 1.4; }
.quote span { display: block; font-size: 32px; font-style: normal; font-weight: 700; color: #0F766E; margin-top: 16px; }
.box { background: #EFF6FF; border: 2px solid #BFDBFE; border-radius: 18px; padding: 26px; font-size: 26px; }
.box.links { font-size: 22px; line-height: 1.25; padding: 20px 24px; word-break: break-all; }
.box.warn { background: #FEF2F2; border-color: #FECACA; } .box.ok { background: #F0FDF4; border-color: #BBF7D0; }
.lead { font-size: 34px; font-weight: 600; margin: 0; } b.h { font-size: 30px; }
.lab { align-self: flex-start; font-size: 23px; font-weight: 700; color: #6D28D9; background: #F5F3FF; border: 2px solid #DDD6FE; border-radius: 30px; padding: 6px 18px; }
.loop4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 22px; } .loop4 div { background: #F5F3FF; border: 2px solid #DDD6FE; border-radius: 16px; padding: 24px; font-size: 29px; }
.loop4 b { font-size: 32px; color: #6D28D9; }
table.t { border-collapse: collapse; width: 100%; font-size: 29px; } table.t th { text-align: left; background: #F3F4F6; padding: 12px 16px; }
table.t td { border-top: 2px solid #E5E7EB; padding: 12px 16px; vertical-align: top; }
table.small { font-size: 24px; } table.small td, table.small th { padding: 10px 14px; }
table.compact { font-size: 21px; } table.compact td, table.compact th { padding: 6px 12px; }
table.tiny { font-size: 20px; } table.tiny td, table.tiny th { padding: 4px 10px; }
b.pass { color: #15803D; } b.fail { color: #B91C1C; }
.note { font-size: 26px; color: #4B5563; margin: 0; }
.code { font-family: Consolas, monospace; font-size: 26px; background: #111827; color: #E5E7EB; border-radius: 16px; padding: 24px 30px; line-height: 1.6; }
.cover { justify-content: center; background: linear-gradient(135deg, #0B1220 0%, #12263F 60%, #0F766E 100%); color: #fff; }
.cover h1 { font-size: 86px; margin: 20px 0; } .cover .sub { font-size: 36px; color: #CBD5E1; max-width: 1600px; line-height: 1.4; }
.coverhome { flex-direction: row; align-items: center; gap: 72px; }
.coverbook { flex: 0 0 470px; width: 470px; }
.coverbook img { width: 100%; max-height: 720px; object-fit: contain; border-radius: 12px; box-shadow: 0 20px 60px rgba(0,0,0,.45); display: block; }
.covertext { flex: 1 1 auto; min-width: 0; }
.bookurl { margin-top: 14px; font-size: 17px; line-height: 1.45; color: #CBD5E1; word-break: break-all; }
.covertext h1 { font-size: 70px; } .covertext .sub { font-size: 30px; } .covertext .by { font-size: 24px; margin-top: 36px; }
.cover .by { margin-top: 50px; font-size: 28px; color: #E2E8F0; line-height: 1.5; } .cover .tag { font-size: 28px; letter-spacing: .2em; color: #5EEAD4; font-weight: 700; }
.divider { justify-content: center; color: #fff; } .divider .num { font-size: 34px; letter-spacing: .25em; font-weight: 700; opacity: .85; }
#overflow { display: none; }
.divider h1 { font-size: 120px; margin: 18px 0; } .divider .sub { font-size: 40px; max-width: 1500px; opacity: .92; }
"""

pages = []
total = len(slides)
for i, (section, kicker, title, body) in enumerate(slides, 1):
    if section == "cover":
        pages.append(
            "<section class='page cover coverhome'><div class='coverbook'>" + img("book/cover.png") + "<div class='bookurl'>Free book: vaquarkhan.github.io/microservices-recipes-a-free-gitbook<br>Source: github.com/vaquarkhan/microservices-recipes-a-free-gitbook</div></div>"
            "<div class='covertext'><div class='tag'>FULCRUM &middot; THE RVx INDEX &middot; A REPRODUCIBLE PROOF</div>"
            "<h1>Is your microservice a distributed monolith?<br>We built one, and measured it.</h1>"
            f"<div class='sub'>The research first, then the math, then the proof. One shop built three ways under the same load: the distributed "
            f"monolith was {D['p95_dm_over_ms']:.1f}x slower at p95, used {D['cpu_dm_over_ms']:.1f}x the CPU, and lost {pct(dm['blast_radius'])} "
            f"of checkouts on average while one process was down. Fulcrum ordered {RB['pairs']['ordered']} of {RB['pairs']['total']} boundary pairs correctly "
            f"(AUC {S['auc']['deployment score']:.2f}), named the two seams where even the good design is weak, and showed where the evidence stops.</div>"
            "<div class='by'>Viquar Khan &middot; Independent Researcher &middot; ORCID 0009-0008-3592-4162<br>"
            f"Paper: {esc(PAPER)} &middot; Site: {esc(SITE)}<br>Book: {esc(BOOK)}<br>LinkedIn: linkedin.com/in/vaquar-khan-b695577<br>{COPYRIGHT}</div></div></section>")
        continue
    if section == "end":
        pages.append(
            "<section class='page cover'><div class='tag'>READ &middot; RUN &middot; CITE</div>"
            "<h1>Stop guessing where to cut.<br>Start measuring.</h1>"
            f"<div class='sub'>Paper: {esc(PAPER)}<br>Site and lab: {esc(LAB)}<br>Calculator: {esc(CALC)}<br>Code: {esc(REPO)}</div>"
            f"<div class='sub'>Book: {esc(BOOK)}<br>Book source: {esc(BOOKGH)}</div>"
            "<div class='by'>Viquar Khan &middot; ORCID 0009-0008-3592-4162<br>"
            "Experiment numbers are from this experiment's own runs; paper facts are quoted with the paper's status labels; real-world cases are cited to their sources.<br>"
            f"{COPYRIGHT}</div></section>")
        continue
    if section.startswith("divider:"):
        col = C[section.split(":")[1]]
        pages.append(f"<section class='page divider' style='background:{col}'><div class='num'>{esc(kicker)}</div><h1>{esc(title)}</h1>"
                     f"<div class='sub'>{esc(body)}</div></section>")
        continue
    col = C[section]
    pages.append(
        f"<section class='page'><div class='bar' style='background:{col}'></div>"
        f"<div class='kicker' style='color:{col}'>{esc(kicker)}</div><h1>{esc(title)}</h1>"
        f"<div class='content'>{body}</div>"
        f"<div class='footer'><span>{COPYRIGHT}</span><span>{i} / {total}</span></div></section>")

doc = (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>Fulcrum RVx: research, calculations and the ShopCore proof</title>"
       f"<style>{CSS}</style></head><body>{''.join(pages)}<div id='overflow'></div><script>"
       "var bad=[];document.querySelectorAll('.page').forEach(function(p,i){var c=p.querySelector('.content');"
       "if(c&&c.scrollHeight>c.clientHeight+2)bad.push(i+1);});"
       "document.getElementById('overflow').setAttribute('data-pages',bad.join(',')||'none');</script></body></html>")
for bad in ("\u2014", "\u2013"):
    assert bad not in doc, "em/en dash found"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(doc)
print(f"wrote {OUT} with {total} pages")
