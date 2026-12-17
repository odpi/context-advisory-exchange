<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# CAX Conformance Test Suite (`CT-01` – `CT-17`)

Checks CAX v0.2 envelopes and capability documents against the normative JSON Schema (Draft 2020-12) and the protocol's behavioral rules.

This suite reads **documents**: an envelope or a capability document that a provider has already produced. Some rules can only be tested by calling a running provider: whether two callers with different rights get different answers, whether an unknown item and a forbidden item look the same, and whether the provider stops at the edge of its authority. The table below says, for each test, what a document can show and what it can't.

```mermaid
flowchart LR
    F["fixtures/valid<br/>fixtures/invalid<br/>fixtures/capabilities"] --> R["cli/cax_conform.py"]
    S["scenarios/ct_suite.json<br/>(which fixture exercises which CT)"] --> R
    R --> SC["JSON Schema<br/>(spec/cax-v0.2-*.schema.json)"]
    R --> IV["Behavioral checks<br/>CT-01 … CT-17"]
    R --> PR["Profile facets<br/>(profiles/registry.json)"]
    IV --> OUT{"valid fixture passes?<br/>invalid fixture rejected<br/>for the CT it is listed under?"}
    SC --> OUT
    PR --> OUT
```

An invalid fixture only counts if it fails for the right reason. Each one is listed under a CT in `scenarios/ct_suite.json`, and the runner checks that at least one error cites that CT. A fixture that fails for some other reason is reported as a failure.

## What each test checks

| CT | Name | What the runner checks in a document | Not checkable from a document |
|----|------|--------------------------------------|-------------------------------|
| CT-01 | Envelope schema and 0-hop composition | The envelope matches the schema. Node ids are unique. Every relationship starts and ends at a node in the sub-graph or at a continuation marker's `targetStubId`. | |
| CT-02 | Deterministic replay | `caxVersion` is the version under test. | That the same request returns the same envelope. |
| CT-03 | Source capability adaptation | A `Tier1_File` source does not claim `bi_temporal` completeness. | |
| CT-04 | Perspective projection | Every entity's `hopDistance` is within `constraints.maxHops`. | That the projection really differs by perspective. |
| CT-05 | Permission before ranking | An item the manifest reports as excluded is not in the sub-graph. | That policy ran before ranking and budget, and that it fails closed on an unknown policy. |
| CT-06 | Policy-safe honesty | `count_only` exclusions carry no ids; `opaque_filtered` lists none. | That a not-found and a forbidden item look the same to the caller. |
| CT-07 | Edge verification | Every relationship has a defined `verificationState`. | |
| CT-08 | Hop budgeting and continuation | Each continuation marker starts from a node in the sub-graph, points at something not already returned, and appears once. A marker cut by `hop_budget_exceeded` sits at the hop limit. | That the provider stops at the edge of its authority. |
| CT-09 | Bi-temporal `asOf` and forward-only recall | `asOfTime` and `hubAsOf` are not later than `timestamp`. A `current_only` source does not claim to have applied `asOfTime`. When `asOfTime` was applied, nothing recorded after it is in the answer (`hubAsOf` ≤ `asOfTime`). A version that supersedes another names itself. | That replaying an earlier `asOfTime` returns the earlier answer. |
| CT-10 | Transport and return-path parity | Covered by the SDK round-trip tests (`sdk/python/tests`, `sdk/go/cax`), which load and re-emit every valid fixture and example. | That MCP and A2A return the same envelope. |
| CT-11 | Honest request handling | Every echoed hint is reported in `requestHandling`; nothing is reported applied that the source does not support. | That a hint reported as applied changed the answer. |
| CT-12 | Identity without credentials | `compiledFor` carries only identity fields, and `principal` and `actor` do not look like tokens or keys. | That identity came from the transport, not the request. |
| CT-13 | Profile facets | Each bound facet matches its upstream schema; registered vendor extension data matches the vendor's schema. | |
| CT-14 | Capability document and vocabulary | Capability documents match their schema; hint names, profiles and predicates are in the vocabulary or start with `x_`. | |
| CT-15 | Fingerprint | The fingerprint is SHA-256 over the JCS form of what it covers. | |
| CT-16 | Budget | A budget reported as applied is met in its unit, and exact usage can be re-measured. | |
| CT-17 | Identity correlation, overlaps and aggregation | Every `sameAs` link says who asserted it and how. Every overlap is resolved to a real candidate or left out as a conflict. Each cited source envelope was compiled for the caller, is cited once, and covers every overlap candidate's provider. A capability document's `aggregates` names each provider once, not itself, and goes with an aggregator `sourceTier`. | That the aggregator asked each provider as the caller. |

The rules in the right-hand column are the provider duties that need a live call. The live harness in [`live/`](live/README.md) covers them: it calls a running provider over MCP as two personas and runs this suite on every envelope it gets back.

## Conformance levels

- **Level 1 (core):** every test except `CT-09`. Achievable by a lightweight Tier 1 adapter over files or a dbt project.
- **Level 2 (temporal):** Level 1 plus `CT-09`, for providers that can answer as of an earlier time.

The level only changes which valid fixtures run: `--level 1` skips the `CT-09` replay fixture. The invalid fixtures run at both levels, because no provider may overclaim temporal support.

## Running the suite

```bash
uv run python conformance/cli/cax_conform.py --level 2
uv run python conformance/cli/cax_conform.py --file path/to/your_envelope.json
uv run python conformance/cli/cax_conform.py --capabilities path/to/your_capability_document.json
```

`--vendor-registry` adds a vendor extension registry (same shape as `vendorExtensions` in `profiles/registry.json`) so that `CT-13` checks your vendor's extension data too.

## Adding a test fixture

1. Put the file in `fixtures/valid`, `fixtures/invalid` or `fixtures/capabilities/{valid,invalid}`.
2. List it in `scenarios/ct_suite.json` under the CT it exercises: `fixture` or `fixtures` for a valid one, `negativeFixtures` for an invalid one.
3. If the fixture has a `fingerprint`, recompute it after editing: `cax_sdk.fingerprint.fingerprint(envelope, covers)`.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
