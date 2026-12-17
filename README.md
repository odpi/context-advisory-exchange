<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Context Advisory Exchange (CAX)

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Docs License](https://img.shields.io/badge/Docs-CC_BY_4.0-lightgrey.svg)](LICENSE-docs)
[![Spec Version](https://img.shields.io/badge/Spec-v0.2.0--draft-emerald.svg)](spec/cax-v0.2-envelope.schema.json)

**An open, vendor-neutral specification and SDK suite for exchanging bounded, policy-governed semantic context sub-graphs between context providers (catalogs, semantic layers, data contract and lineage systems) and AI agents (MCP, A2A).**

> **Naming.** This project was called the Context Exchange Protocol (CXP) until December 2026. It was renamed because "CXP" is an existing trademark in software services. The repository moved from `odpi/context-exchange-protocol` to `odpi/context-advisory-exchange`; GitHub redirects the old URLs. Every identifier changed with it: `cax://` URIs, `caxVersion`, the `cax-v0.2-*` schema files, the `cax_sdk` and `cax_reference` packages, and the Go module path.

New to CAX? Start with the [white paper](docs/whitepaper.md), or the [documentation index](docs/README.md).

---

## Why CAX?

Modern agent protocols such as the **Model Context Protocol (MCP)** and **Google Agent-to-Agent (A2A)** solve *transport and remote execution* (how agents invoke tools and hand off tasks). However, when context payloads are passed as flat text blobs or untyped JSON, agents lose:

1. **Semantic Grounding:** Canonical metric definitions and business rules (e.g., Apache Ossie models) that prevent metric drift.
2. **Multi-Layered Provenance:** Column-level execution lineage (OpenLineage) and whether declared dependencies match runtime reality (`verifiedByLineage` vs. `unverifiedException`).
3. **Policy & Sovereignty Bounds:** Usage restrictions (W3C ODRL, Bitol ODCS/ODPS) and PII redaction enforced *before* context enters an LLM prompt window.
4. **Graph Bounds & Perspective Lenses:** Extracting a minimum sufficient sub-graph tailored to the caller's perspective (well-known: `BusinessConsumer`, `TechnicalBuilder`, `GovernanceAuditor`; providers may add their own), question and scope, with hop budgets and lazy `ProxyContinuationMarker` pointers instead of dumping entire enterprise graphs.

CAX sits as the **semantic & governance payload layer** carried inside MCP Resources/Tools, A2A Task Artifacts, and Dataspace transfers.

---

## Repository Structure

```text
context-advisory-exchange/
├── docs/                               # White paper, docs index, workgroup history and archive
├── spec/
│   ├── cax-v0.2-envelope.schema.json   # Normative JSON Schema (Draft 2020-12)
│   ├── cax-v0.2-capabilities.schema.json  # What a provider publishes for discovery
│   ├── cax-v0.2-vocabulary.json        # Meaning of every hint, perspective, domain, predicate (VOCABULARY.md)
│   ├── cax-v0.2-vocabulary-extension.schema.json  # A provider's own dictionary and glossary pointer
│   └── rfcs/                           # Accepted and proposed spec changes
├── profiles/
│   ├── registry.json                   # Facet key → upstream standard and schema (Ossie bound)
│   └── schemas/                        # Vendored upstream schemas
├── bindings/
│   ├── mcp/mcp-binding.json            # MCP Resource URI template & tool definitions
│   └── a2a/a2a-agent-card.json         # A2A AgentCard extension & Artifact wrapper
├── sdk/
│   ├── python/cax_sdk/                 # Pydantic v2 models, validator & perspective filter
│   └── go/cax/                         # Go structs, ContextClient interface & invariant checks
├── reference/python/                   # Reference provider, MCP server and federating consumer
├── demo/                               # Retail demo and guide to the six proofs of concept
├── conformance/                        # CT-01..CT-17 fixtures and the conformance harness
├── examples/                           # Worked envelopes and a Go client example
├── GOVERNANCE.md · MAINTAINERS.md · CONTRIBUTING.md · CODE_OF_CONDUCT.md · SECURITY.md
└── LICENSE · NOTICE
```

---

## Quickstart

The Python parts of the repository (SDK, reference provider, demo, conformance) form one
[uv](https://docs.astral.sh/uv/) workspace:

```bash
uv sync                                          # create .venv with everything
uv run pytest                                    # all Python tests
uv run python conformance/cli/cax_conform.py     # conformance suite
uv run python demo/retail/run_demo.py            # the six proofs of concept (see demo/)
```

To read the demo with its code and diagrams side by side, open the
[walkthrough notebook](demo/notebook/wolfpack_walkthrough.ipynb).

### Using the Python SDK

```python
import json
from cax_sdk.models import CaxEnvelope, apply_perspective_filter

with open("examples/metric_trust_arr_audit.json") as f:
    raw = json.load(f)

envelope = CaxEnvelope.model_validate(raw)
filtered = apply_perspective_filter(envelope)
print(filtered.model_dump_json(indent=2))
```

---

## Adjacent Standards

* **Transport Carriers:** Model Context Protocol (MCP), Agent2Agent (A2A)
* **Domain Profiles:** Apache Ossie (ASF Incubating), Bitol ODCS/ODPS, OpenLineage, W3C ODRL

CAX itself is dependency-free: any catalog, semantic layer, data contract engine, or agent framework can implement it.

---

## Implementations

| Implementation | Role | Status |
|---|---|---|
| [Reference provider](reference/python/) (this repo) | File-backed Python provider, MCP server, federating consumer and aggregator used by the [demo](demo/) | Working, v0.2 |
| [ODPi Egeria](https://github.com/odpi/egeria) | Federated metadata engine serving CAX sub-graphs | Reference implementation, in progress |

Building a CAX provider or consumer? Open a pull request to add it here.

---

## Origins

CAX grew out of discussions in the LF AI & Data Context Intelligence Workgroup about how governed context (meaning, provenance, policy and time) can travel with the information that AI agents consume. It was started by maintainers of the ODPi Egeria project and is developed as an independent, vendor-neutral specification. See [GOVERNANCE.md](GOVERNANCE.md).

---

## Contributing

We welcome contributions of every kind. Start with [CONTRIBUTING.md](CONTRIBUTING.md); all participants follow the [Code of Conduct](CODE_OF_CONDUCT.md). Report security issues as described in [SECURITY.md](SECURITY.md).

## License

Code, schemas and configuration are licensed under the [Apache License 2.0](LICENSE). Documentation, including the specification text and RFCs, is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE-docs). See also [NOTICE](NOTICE).

Every file says which license it is under, in the style of other Linux Foundation projects: code files start with `SPDX-License-Identifier: Apache-2.0`, and Markdown files start with `SPDX-License-Identifier: CC-BY-4.0` and end with a CC BY 4.0 license line. Both carry `Copyright Contributors to the Context Advisory Exchange (CAX) project.` The historical workgroup papers in [docs/workgroup/archive/](docs/workgroup/archive/) are kept as they were written; they are CC BY 4.0, Copyright Contributors to the LF AI & Data Context Intelligence Workgroup, as that folder's README says.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
