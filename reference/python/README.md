# Reference provider (Python)

A small, file-backed CXP provider. It is here to show what the specification asks of a
provider, in code you can read in one sitting. It is not tied to any metadata product:
any catalog, semantic layer or lineage store can sit behind the same interface.

| Module | What it shows |
| :--- | :--- |
| `store.py` | A provider's data: entities with optional version history, and relationships. |
| `policy.py` | The caller (`Caller`, from transport auth) and a pluggable policy hook. |
| `provider.py` | Envelope compilation: permission before ranking, hop-bounded traversal, continuation markers at the hop limit and at the edge of the provider's authority, honest request handling, disclosure modes, as-of answers, and a cache keyed by the caller's rights. |
| `mcp_server.py` | The MCP binding (`cxp_get_context_subgraph`, `cxp_continue_subgraph`, `cxp://capabilities`). Identity comes from MCP authorization over HTTP, or from the launching process over stdio. |
| `consumer.py` | A federating consumer: routes an anchor to the provider that is authoritative for it, follows cross-provider markers and assembles one graph. |

## How a request becomes an envelope

```mermaid
flowchart TD
    T["Transport authenticates caller<br/>(OAuth 2.1 / Agent Card / stdio env)"] --> REQ["Request: anchor, perspective, maxHops,<br/>asOfTime, question, scope, budget, disclosure"]
    REQ --> H["Check each hint against supportedRequestHints<br/>record applied / not_supported"]
    H --> ROOT{"Anchor exists at asOf<br/>and caller may see it?"}
    ROOT -- no --> NF["NotFound (same for both cases)"]
    ROOT -- yes --> W["Walk relationships hop by hop"]
    W --> X{"Other end owned<br/>by this provider?"}
    X -- no --> MK1["Continuation marker:<br/>external_authority"]
    X -- yes --> S{"In scope?"}
    S -- no --> SKIP["Leave out"]
    S -- yes --> P{"Policy allows?"}
    P -- no --> EXC["Excluded: excluded_by_policy"]
    P -- yes --> HOP{"Within maxHops?"}
    HOP -- no --> MK2["Continuation marker:<br/>hop_budget_exceeded"]
    HOP -- yes --> INC["Include at hopDistance"]
    INC --> PR["Project for perspective<br/>(redact for BusinessConsumer)"]
    PR --> B["Apply token budget<br/>(dropped_by_budget)"]
    B --> D["Apply disclosure mode to exclusions"]
    D --> E["Envelope: compiledFor, requestHandling,<br/>manifest, subGraph; validated, cached"]
```

## Try it

```bash
pip install pydantic jsonschema pytest "mcp>=2,<3"
python3 demo/retail/run_demo.py                     # the five demo scenes
python3 -m pytest -q reference/python/tests         # the same scenes as tests

# Serve a demo provider over MCP (stdio) as Ana, a US finance analyst
cd reference/python
CXP_PRINCIPAL=user:ana PYTHONPATH=.:../../sdk/python python3 -m cxp_reference.mcp_server semantic
```

To add it to an MCP host, point the host at that command, with `CXP_PRINCIPAL` set in the
server's environment.

## Where help is welcome

The reference is deliberately small. Good next contributions:

* **Streamable HTTP with OAuth 2.1**, so identity comes from a verified token (the hook
  is in `caller_from_transport`).
* **An A2A binding**: serve envelopes as task artifacts behind an Agent Card.
* **Store adapters** for real sources: dbt manifests, OpenLineage events, ODCS contracts,
  Ossie metric files, open-source catalogs.
* **A real policy engine** behind `PolicyHook` (OPA, Cedar or an ODRL evaluator).
* **Question-aware ranking**, so `question.text` and `intent` shape what is returned.
* **A Go or TypeScript provider** built against the same conformance tests.
