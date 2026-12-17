<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Google Agent-to-Agent (A2A) Binding (`/bindings/a2a`)

When an orchestrator agent delegates a task to a specialized domain agent over Google A2A, CAX provides a structured, policy-checked context payload so the receiving agent does not start from scratch or ingest an unfiltered data dump.

## Contents
* **`a2a-agent-card.json`** — Example `AgentCard` that declares the CAX extension in `capabilities.extensions`. The extension's `params` is the provider's [capability document](../../spec/cax-v0.2-capabilities.schema.json), the same object an MCP provider serves at `cax://capabilities`, with every name defined in the [vocabulary](../../spec/VOCABULARY.md). The card also has an OAuth 2 security scheme. Callers authenticate with the card's `securitySchemes`; credentials never travel inside CAX payloads.

## Task Artifact Exchange
CAX sub-graphs are transmitted inside A2A `Artifact` blocks using:
* **`mimeType`:** `application/vnd.cax.subgraph+json`
* **`schema`:** `https://specs.odpi.org/cax/v0.2/cax-envelope.schema.json`

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
