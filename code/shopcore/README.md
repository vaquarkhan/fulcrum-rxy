# Fulcrum proof: ShopCore built three ways

One real order platform (9 bounded contexts, about 6,000 lines of Java) built as a **monolith**, as a
**distributed monolith** and as **microservices**. Each build is the same shopper API, cut three ways,
so the Fulcrum signals (E, S, L) can score every service boundary.

- **Article with graphs:** `article/ARTICLE.md`
- **The research:** Viquar Khan, *Fulcrum: Quantitative, Governed Granularity for Microservice
  Boundaries with the RVx Index* (https://zenodo.org/records/23284522)

This drop contains the three Java builds, probe library, agentic scripts, article images, and
Terraform. It does **not** include `harness/`, `tools/`, `results/`, `changesets/`, or `_archive/`.
Those paths are named in older notes; they are not in this folder.

## The three builds

| Build | Folder | Processes | How it is cut | Checkout makes |
|---|---|---|---|---|
| Monolith | `01-monolith` | 1 | 9 packages, 1 database, 1 transaction | 0 network calls |
| Distributed monolith | `02-distributed-monolith` | 13 + shared DB | one service per table, shared database, shared entity library | about 30 synchronous calls |
| Microservices | `03-microservices` | 8 | one service per bounded context, own databases, events through an outbox | 3 batched synchronous calls + events |

Spring Boot 3.5.9, Java 21 and in-memory H2 everywhere. Every build exposes the same shopper API
(`/carts`, `/checkout`, `/orders`). Each build folder has a README explaining why it is what it is.

## Build the three services

You need Java 21 and Maven 3.9. Docker and a database are not needed. Each process binds to
`127.0.0.1` and uses in-memory H2 with an empty password.

```powershell
mvn package
```

The AWS run in `aws/` uses Terraform. Copy `aws/terraform/envs/dev/terraform.tfvars.example` to
`terraform.tfvars`, then put **your** CLI profile, **your** 12-digit account id, **your** region,
and **your** instance type in that local file. Never commit `terraform.tfvars`, `backend.hcl`,
`.terraform/`, or `*.tfstate`. The lock file `.terraform.lock.hcl` stays in git; it pins provider
checksums and holds no account data.

## Folder map

| Path | What it is |
|---|---|
| `00-probe/` | timing library linked into every process (measures E) |
| `01-monolith/`, `02-distributed-monolith/`, `03-microservices/` | the three builds |
| `changes/00-base/` | baseline snapshot used by the change history |
| `agentic/` | optional Bedrock/scripted agent harness (profile and region come from the CLI) |
| `aws/` | Terraform modules and environment for the AWS run |
| `article/` | the article and its images |

## How the split was made

1. `01-monolith` was written first, with its tests.
2. The distributed monolith copies shared entities into one library every service imports.
3. The microservices copy each context's model into only the service that owns it.
4. The services' application code was then written for each architecture.

## Pre-registered design (fixed before the measured runs)

- **E** for a cut caller to callee = the callee's self time for that caller ÷ the time the caller
  was blocked, capped at 1. An event hand-off blocks only for the outbox insert.
- **S** for a service = 1 − the share of feature change sets touching it that also touched another
  service of the same build. A change to a shared library counts against every service that must
  redeploy because of it.
- **L** for a service = min(1, surface ÷ 20). The surface is the shared domain types it imports,
  plus its distinct synchronous dependencies and callers, plus 0.5 × its event links. Team capacity
  is held constant.
- **Deployment score** = (E + S + 1 − L) ÷ 3, with bands at 0.4 and 0.7. **RVx** = r ÷ (1 + r),
  where r = E^1.2 × S ÷ (L^0.8 + 0.1).
- **DMC wasted wait** = the sum over synchronous cuts of (caller blocked − callee self) per checkout.
- **Cost** = CPU-seconds per checkout × USD 0.0425 per vCPU-hour (an illustrative on-demand price; pass `--vcpu-hour-usd` to use yours).
- **Checks H1 to H5** are defined in the article and in the paper's measurement protocol.

## What this proves and what it does not

This is a known-groups test. We built both the distributed monolith and the microservices, so we
know which is which, and the question is whether measurement and score agree. It does not prove
that the score predicts outcomes on an organically grown company system. That needs real teams,
real history and real traffic. See the article's limits section.

## Safety

- Every process binds to `127.0.0.1`. There are no credentials, account IDs or secrets in any file.
- The AWS run uses an instance with no inbound ports, a private bucket, a least-privilege role,
  IMDSv2, an allowed-account guard and a hard stop.
- Terraform reads your account id from local `terraform.tfvars`. This repository stores placeholders only.

## Further reading

- Paper: [Fulcrum: Quantitative, Governed Granularity for Microservice Boundaries with the RVx Index](https://zenodo.org/records/23284522)
- Free book, *Microservices Recipes: The Architect's Field Guide*: [read online](https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/), [source on GitHub](https://github.com/vaquarkhan/microservices-recipes-a-free-gitbook)
- Code, calculator and lab: [fulcrum-rxy](https://github.com/vaquarkhan/fulcrum-rxy), [calculator](https://vaquarkhan.github.io/fulcrum-rxy/calculator.html), [lab](https://vaquarkhan.github.io/fulcrum-rxy/lab.html)

---

*© 2026 Viquar Khan. All rights reserved. US Copyright registration via the Electronic Copyright Office (ECO), service request 1-15279518201.*
