<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Wire Transport & Agent Protocol Bindings (`/bindings`)

CAX is a **semantic and governance payload protocol**, not a competing RPC transport. This directory defines how CAX sub-graph envelopes are advertised, requested, and carried across existing agent and dataspace transports.

## Subdirectories
* **[`mcp/`](mcp/README.md)** — Model Context Protocol (MCP) Resource URI templates (`cax://subgraph/...`) and tool schemas (`cax_get_context_subgraph`, `cax_continue_subgraph`).
* **[`a2a/`](a2a/README.md)** — Google Agent-to-Agent (A2A) `AgentCard` capability extensions and `Task Artifact` wrappers (`application/vnd.cax.subgraph+json`).

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
