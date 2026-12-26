# Fulcrum &middot; The RVx Index

Full paper: [https://zenodo.org/records/23284522](https://zenodo.org/records/23284522)

**A quantitative, governed fitness function for microservice boundary granularity.**

This repository holds the **code, the interactive calculator, the ShopCore proof, and the GitHub Pages site**.
The research paper is published separately on **Zenodo** (link above); this repo is code and tooling.

Fulcrum fuses three signals normally analyzed in isolation into one bounded, diagnostic, per-boundary
score, the **RVx Index**, that tells you whether a service boundary adds value or is a distributed
monolith:

- **Kinetic Efficiency (E)** - runtime overhead from distributed traces (useful time / total time).
- **Semantic Distinctness (S)** - evolutionary independence from version-control co-change.
- **Cognitive Load (L)** - maintenance complexity normalized against team capacity (Conway's Law made measurable).

```
RVx_raw = (E^beta * S) / (L^alpha + epsilon)      RVx = RVx_raw / (1 + RVx_raw)
```

A low score does not just flag a problem; its weakest component names the remedy (merge, re-cut, make
asynchronous, or reassign ownership). Fulcrum wraps RVx in a sense-decide-actuate-verify loop that can
run as a pull-request advisory or a CI/CD fitness gate.

## Paper

The full paper (definitions, formal properties, evaluation protocol, and results) is on Zenodo:

> **Zenodo:** [https://zenodo.org/records/23284522](https://zenodo.org/records/23284522)
> **Viquar Khan.** *Fulcrum: Quantitative, Governed Granularity for Microservice Boundaries with the RVx Index.* 2026. ORCID [0009-0008-3592-4162](https://orcid.org/0009-0008-3592-4162).

**Provenance.** This is the rigorous research treatment of ideas developed openly since 2017 in the
free field guide [Microservices Recipes - The Architect's Field Guide](https://github.com/vaquarkhan/microservices-recipes-a-free-gitbook),
where Fulcrum appears as the Adaptive Granularity Governance chapter.

## Try it

**Live site:** [https://vaquarkhan.github.io/fulcrum-rxy/](https://vaquarkhan.github.io/fulcrum-rxy/)
(overview), [article](https://vaquarkhan.github.io/fulcrum-rxy/article.html),
[tutorials](https://vaquarkhan.github.io/fulcrum-rxy/tutorials.html),
[deck](https://vaquarkhan.github.io/fulcrum-rxy/deck.html),
[ShopCore proof](https://vaquarkhan.github.io/fulcrum-rxy/shopcore/),
[calculator](https://vaquarkhan.github.io/fulcrum-rxy/calculator.html), and
[lab](https://vaquarkhan.github.io/fulcrum-rxy/lab.html).

**Paper:** [https://zenodo.org/records/23284522](https://zenodo.org/records/23284522)

The overview top bar links the free field guide, this repo, and the Zenodo paper. GitHub Pages
publishes `main` from `/docs` only.

Or open **[`docs/calculator.html`](docs/calculator.html)** directly in a browser. Score a boundary,
score an AI agent's tool surface (RVx-A), pick a saga topology (SCS), or paste `name,E,S,L` rows to
rank your real services. Do not paste account IDs or credentials into the calculator.

Local preview of the Pages site:

```bash
python -m http.server 8765 --directory docs
```

Then open [http://127.0.0.1:8765/](http://127.0.0.1:8765/).

## What's here

| Path | Contents |
|------|----------|
| `docs/index.html` | Pages overview, with calculator, lab, article, tutorials, deck, and ShopCore links |
| `docs/calculator.html` / `fulcrum-calculator.html` | Interactive RVx / RVx-A / SCS calculator |
| `docs/article.html` | ShopCore article, the measured write-up with graphs |
| `docs/tutorials.html` / `docs/deck.html` / `docs/shopcore/` | Tutorials hub, deck viewer, and ShopCore Pages |
| `code/experiments/` | Controlled experiments (exp1-3) + reference scorer `fulcrum_core.py` |
| `code/testbed/` | Local real-HTTP testbed that measures E on a running system |
| `code/aws-prod-validation/` | Real-AWS validation harness + `VALIDATION-REPORT.md` + data |
| `code/aws-pipeline-validation/` | CloudFormation + RVx CI/CD gate (CodeCommit/CodePipeline) |
| `code/shopcore/` | ShopCore proof: same order platform as monolith, distributed monolith, and microservices |
| `code/shopcore/article/ARTICLE.md` | Article source; `tools/publish_article.py` writes `docs/article.html` |
| `code/shopcore/deck/` | Research deck (HTML slides and PDF) |
| `code/shopcore/tools/` | Publish Pages, regenerate results, and related harness scripts |
| `figures/` | Figures, including the real-AWS validation (Figure 10) |
| `PRACTITIONER-GUIDANCE.md` | One-page "how to cut microservices" checklist |

## Reproduce

Dependency-free Python (matplotlib only for figures; boto3 for the AWS scripts). From `code/experiments/`:

```bash
python exp1_discrimination.py     # ablation: fusion beats single signals
python exp2_agentic.py            # RVx-A reproduces the tool-selection collapse
python exp3_simulation.py         # non-circular robustness simulation
```

Real-AWS validation (creates and deletes AWS Lambda resources; use a dev account, least-privilege creds):

```bash
cd code/aws-prod-validation
python gen_git_history.py
python deploy_population.py
python replicate_study.py --reps 5
python teardown_all.py            # removes every resource
```

Full numbers: `code/aws-prod-validation/VALIDATION-REPORT.md`.

ShopCore proof (local Java builds; AWS steps use your own account and stay out of git):

```bash
cd code/shopcore
# see README.md in that folder for the three builds, harness, and Terraform
python tools/publish_article.py
python tools/publish_pages.py
```

The AWS ShopCore run records your own 12-digit account id in a local, gitignored file. Never commit
credentials, account IDs, or Terraform `.tfvars` / init caches.

## Contributing

The highest-impact contribution is data: run the harness on a real, labeled estate and submit an
anonymized feature table (see `CONTRIBUTING.md`). Never commit credentials, account IDs, or customer data.

## License

Code under Apache-2.0 (`LICENSE`). Documentation and figures under CC BY 4.0 (`LICENSE-docs`).
Cite via `CITATION.cff`.

---

*Author: Viquar Khan (ORCID [0009-0008-3592-4162](https://orcid.org/0009-0008-3592-4162)). Copyright 2026 Viquar Khan.*
