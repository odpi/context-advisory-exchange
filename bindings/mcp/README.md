<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Model Context Protocol (MCP) Binding (`/bindings/mcp`)

This binding enables MCP hosts (such as Claude Desktop, Cursor, or custom agent runtimes) to fetch a complete, perspective-filtered context sub-graph in a single round trip instead of stitching together dozens of fragmented catalog tool calls.

## Contents
* **`mcp-binding.json`** — Normative MCP Resource URI template and tool input schemas.

## Primitives
0. **Resource `cax://capabilities`:** The provider's capability document ([schema](../../spec/cax-v0.2-capabilities.schema.json), names defined in the [vocabulary](../../spec/VOCABULARY.md)). A consumer reads it first to learn the provider's authority, perspectives, supported request hints, profiles and temporal completeness. See [RFC 0003](../../spec/rfcs/0003-capability-document.md).
1. **Resource Template:** `cax://subgraph/{anchorId}?perspective={perspective}&maxHops={maxHops}&asOf={asOfTime}` (MIME type: `application/vnd.cax.subgraph+json`).
2. **Tool `cax_get_context_subgraph`:** Fetches a bounded sub-graph around `anchorId` projected for a perspective (well-known: `BusinessConsumer`, `TechnicalBuilder`, `GovernanceAuditor`), optionally shaped by a `question` and a `scope`.
3. **Tool `cax_continue_subgraph`:** Resolves a `ProxyContinuationMarker.resolutionUri` when an agent's reasoning path needs deeper upstream or downstream lineage.

## Identity
Callers authenticate through MCP authorization (OAuth 2.1, audience-bound tokens). Tool arguments never carry credentials, and a provider never passes the caller's token through to another provider. The identity the provider used appears in the envelope's `compiledFor`.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
