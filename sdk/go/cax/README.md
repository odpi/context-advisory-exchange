<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# CAX Go SDK & Client Interface (`sdk/go/cax`)

Idiomatic Go types, validation logic, and the `ContextClient` interface for building CAX-compatible agents, MCP bridges, A2A workers, and metadata gateways.

## Core Interface
```go
type ContextClient interface {
    GetContextSubGraph(ctx context.Context, req SubGraphRequest) (*Envelope, error)
    ContinueSubGraph(ctx context.Context, req ContinuationRequest) (*Envelope, error)
}
```

## Key Features
* **Transport-Agnostic Interface:** Implement `ContextClient` over HTTP/REST, MCP stdio/SSE, Google A2A artifacts, or an any catalog service that serves CAX sub-graphs.
* **Built-In Invariant Validation:** `UnmarshalAndValidate` checks `caxVersion`, `perspective`, hop bounds (`1..8`), and edge `verificationState` values.
* **Pre-Serialization Redaction:** `ApplyPerspectiveFilter` strips sensitive technical connection strings when projecting for `BusinessConsumer` callers.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
