# Fulcrum for AI agents: RVx-A on MCP tool surfaces

This folder applies the paper's agentic extension (Sec 11.4 to 11.7) to ShopCore. An LLM agent does
the same two jobs a shopper's request does in ShopCore, quoting a cart and checking it out, through a
real Model Context Protocol (MCP) tool server. Only the tool surface changes, exactly as only the
service boundaries changed between builds 02 and 03.

| Surface | Tools | What it mirrors |
|---|---|---|
| `bounded` | 4 batched tools, one per bounded context | build 03 microservices |
| `sprawl` | 24 per-table tools with overlapping duplicates | build 02 distributed monolith |
| `noisy` | the sprawl surface plus 24 look-alike and unrelated tools | a tool estate that grew without governance |
| `adaptive` | the noisy surface, with only the 12 most relevant tools surfaced per task | Adaptive Tool Surfacing (D13) |

## What each Khan-family agentic contribution maps to

| Contribution | How it is measured here |
|---|---|
| D10 RVx-A | E_a from tokens and round trips, S_a from duplicate tools, L_a from schema tokens against an attention budget |
| D11 mirroring hypothesis | accuracy and cost follow the tool surface's structure, with the model and tasks held fixed |
| D12 Verified Agentic Action | the server compares the agent's declared total with the actual order, payment and reservations, and rolls back on mismatch |
| D13 Adaptive Tool Surfacing | `adaptive` surface: BM25-style retrieval keeps the k tools that match the task |
| Mirroring Corollary | reliability tracks surface structure: compare accuracy across the four surfaces |

## Files

- `shopdata.py`: the seeded shop (SQLite) and the oracle that computes the correct total.
- `surfaces.py`: the tools and the four surfaces.
- `mcp_server.py`: an MCP server over stdio (JSON-RPC 2.0: `initialize`, `tools/list`, `tools/call`), plus
  `fulcrum/begin` and `fulcrum/finish` for the per-task transaction and verification.
- `agent.py`: the agent loop on Amazon Bedrock's Converse API, recording tokens, latency, every tool call and
  the verified effect.
- `analyze_agentic.py`: the RVx-A score per surface.

## Run it

```powershell
# offline self-test of the harness (a scripted reference policy; never reported as a finding)
python agentic/agent.py --provider scripted --tasks 4

# the experiment on Amazon Bedrock (credentials and region come from your AWS CLI profile)
python agentic/agent.py --provider bedrock --profile <your-profile> --region <your-region> --model <bedrock-model-id> --tasks 40
python agentic/analyze_agentic.py
```

The model must support tool use in the Converse API. Nothing about your account, region or model is
stored in this repository. Results go to `results/agentic/`.

## Further reading

- Paper: [Fulcrum: Quantitative, Governed Granularity for Microservice Boundaries with the RVx Index](https://zenodo.org/records/23284522)
- Free book, *Microservices Recipes: The Architect's Field Guide*: [read online](https://vaquarkhan.github.io/microservices-recipes-a-free-gitbook/), [source on GitHub](https://github.com/vaquarkhan/microservices-recipes-a-free-gitbook)
- Code, calculator and lab: [fulcrum-rxy](https://github.com/vaquarkhan/fulcrum-rxy), [calculator](https://vaquarkhan.github.io/fulcrum-rxy/calculator.html), [lab](https://vaquarkhan.github.io/fulcrum-rxy/lab.html)

---

*© 2026 Viquar Khan. All rights reserved. US Copyright registration via the Electronic Copyright Office (ECO), service request 1-15279518201.*
