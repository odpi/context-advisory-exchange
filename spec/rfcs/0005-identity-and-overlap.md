<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# RFC 0005: Identity correlation, deduplication and overlaps

* **Status:** Proposed (CAX 0.2.x; additive)
* **Depends on:** RFC 0001, RFC 0003, RFC 0004

## Problem

Federation (scene 4 of the demo) works when each item lives in exactly one provider and
providers point to each other with continuation markers. Real estates are messier: the
*same* thing is often held by several systems under different ids. A metric is defined
in a semantic layer and copied into a BI tool; a customer is a CRM record and an ERP
account; a dataset is a catalog entry and a warehouse table. The copies drift.

Without help from the protocol, a consumer that assembles context from several providers:

1. **Cannot tell that two items are the same thing**, so it shows both, or guesses.
2. **Cannot tell who decided they are the same**, or how, so a wrong link cannot be
   challenged or traced.
3. **Cannot see where the copies disagree**, or which value won and why. An agent ends
   up quoting the stale copy, with no hint that a governed one exists.
4. **Cannot cite what an aggregate was built from**, so an aggregated answer cannot be
   audited or replayed against its sources.

Identity resolution, deduplication and survivorship are mature practices in master data
management and metadata hubs. CAX should carry their *outcome* in a standard shape. It
should not specify how matching is done.

## Proposal

```mermaid
flowchart LR
    A[Agent] -->|"cax_get_context_subgraph<br/>(caller's identity)"| H[Aggregator]
    H -->|same caller| S[Provider A<br/>system of record]
    H -->|same caller| B[Provider B<br/>holds a copy]
    M[(Identity map<br/>steward / matcher / MDM)] -.->|correlations| H
    R[(Survivorship rules)] -.-> H
    H -->|"one survivor + alternateIds<br/>sameAs with assertion<br/>overlaps + sources"| A
```

### 1. Alternate ids

`AnchorNode` and `GraphEntity` gain optional `alternateIds`:

```json
"alternateIds": [
  { "system": "cax://bi.wolfpack.example", "id": "urn:wolfpack:bi:metric:net_rev", "name": "Net Rev" }
]
```

`system` names the system that issued the id (a provider endpoint, or a name the
provider's dictionary defines). A consumer can then match an id it already holds to the
entity in front of it, without another round trip.

### 2. `sameAs`, with an assertion

The vocabulary gains the predicate `sameAs`: the source and target are the same
real-world thing. Every relationship may now carry an `assertion`; on `sameAs` it is
**required**:

```json
{
  "sourceId": "urn:wolfpack:sem:metric:net_revenue",
  "targetId": "urn:wolfpack:bi:metric:net_rev",
  "predicate": "sameAs",
  "verificationState": "declaredDependency",
  "assertion": {
    "assertedBy": "urn:wolfpack:sem:steward:finance_controller",
    "method": "steward_decision",
    "rule": "Data-quality decision DQ-142",
    "assertedAt": "2026-11-02T10:00:00Z"
  }
}
```

`method` comes from the new vocabulary section `assertionMethods` (`exact_key`,
`matching_rule`, `steward_decision`, `model_inference`) or is an `x_` extension.
A consumer can weigh a steward's decision differently from a model's guess.

### 3. Overlaps and survivorship

When correlated items disagree on an attribute, the envelope reports it in a top-level
`overlaps` list, one entry per entity and attribute:

```json
{
  "entityId": "urn:wolfpack:sem:metric:net_revenue",
  "attribute": "/facets/ossie.metric.v1/expression/sql",
  "candidates": [
    { "from": "urn:wolfpack:sem:metric:net_revenue", "provider": "cax://semantic.wolfpack.example",
      "value": "SUM(gross_sales) - SUM(returns) - SUM(discounts)" },
    { "from": "urn:wolfpack:bi:metric:net_rev", "provider": "cax://bi.wolfpack.example",
      "value": "SUM(gross_sales) - SUM(returns) - SUM(discounts) + SUM(giftcard_breakage)" }
  ],
  "resolution": {
    "status": "resolved",
    "survivorFrom": "urn:wolfpack:sem:metric:net_revenue",
    "rule": "Formulas come from Metrics & Glossary, the system of record for metrics"
  }
}
```

* `attribute` is a JSON Pointer (RFC 6901) into the entity.
* `status` comes from the vocabulary section `overlapStatuses`:
  * `resolved`: a survivorship rule chose a candidate. The entity carries that value.
  * `conflict`: no rule could choose. The entity **leaves the attribute out**, and the
    consumer must not assume any candidate. Guessing silently is what this RFC prevents.
* Only attributes the aggregator compares are reported. Which ones it compares, and its
  rules, are its own configuration (a later RFC may let a capability document publish
  per-attribute authority).

### 4. Sources

A derived or aggregated envelope lists the envelopes it was built from:

```json
"sources": [
  { "provider": "cax://semantic.wolfpack.example", "envelopeId": "urn:uuid:…",
    "fingerprint": "502887…", "compiledFor": "user:ana" }
]
```

Each source is cited by its RFC 0004 fingerprint, so an auditor can fetch or replay the
source and check it said what the aggregate claims. This is also the first step toward
consumers that produce context: anything derived can cite its inputs the same way.

### 5. Rules for aggregators

* An aggregator calls each provider **with the caller's identity**. Each provider applies
  its own policy, and anything a provider hides from the caller stays hidden in the
  aggregate. An aggregator never widens access.
* The response for any member id returns the same survivor, so the answer does not
  depend on which id the agent happened to hold.
* The aggregator reports `sourceTier: Tier3_Aggregator`.
* The fingerprint `covers` list may now include `overlaps` and `sources`. An aggregator
  that reports overlaps should cover them, so two aggregates only match when they
  resolved the same disagreements the same way.

### 6. Advertising an aggregator

An aggregator publishes a capability document (RFC 0003) like any provider, with one
optional addition, `aggregates`, listing the providers it assembles answers from:

```json
"authority":  { "idPrefixes": ["urn:wolfpack:sem:", "urn:wolfpack:lin:", "urn:wolfpack:bi:"] },
"aggregates": [ { "endpoint": "cax://semantic.wolfpack.example", "name": "Wolfpack Metrics & Glossary" } ],
"sourceTier": "Tier3_Aggregator"
```

* When `aggregates` is present, `authority.idPrefixes` names the ids the aggregator can
  answer for, not ids it owns. The providers in `aggregates` stay authoritative, so a
  consumer that sees the same prefix from both may ask either: the aggregator for the
  merged view, the source for its own.
* An aggregator promises no more than its sources do: its `temporalCompleteness` is the
  weakest of theirs, and it lists only the request hints every source honours.
* It needs no `cax_continue_subgraph`. The continuation markers it returns point at the
  providers that own the next items.

### 7. Conformance

**CT-17** (Level 1, applies when the fields are present):

* a `sameAs` relationship carries an `assertion` whose `method` is in the vocabulary or
  starts with `x_`;
* an overlap's `entityId` is in the sub-graph, and its candidates really disagree;
* a `resolved` overlap names a `survivorFrom` that is one of its candidates, and the
  entity carries that candidate's value at `attribute`;
* a `conflict` names no survivor, and the entity leaves the attribute out.

Fixtures: `valid/ct17_identity_and_overlap.json`, and
`invalid/invalid_sameas_without_assertion.json`,
`invalid/invalid_overlap_wrong_survivor.json`,
`invalid/invalid_overlap_conflict_still_present.json`.

### 8. Reference implementation

* `cax_reference.aggregator.Aggregator` reads an identity map and survivorship rules
  (`demo/retail/aggregator.json`), asks each provider for its own view, and merges them:
  one survivor with `alternateIds`, the other item kept as a hop-1 entity linked by
  `sameAs`, overlaps resolved or reported, and sources cited.
* The demo gains a third provider, **Wolfpack Dashboards (BI)**, whose `Net Rev` is a
  copy of Net Revenue that still uses the formula from before the Q3 restatement.
  Scene 6 asks the aggregator about `Net Rev` and gets the governed definition, with the stale
  formula shown as an overlap that lost, and the display name as an open conflict.
* `cax-reference-mcp aggregator` serves the aggregator over MCP, with its capability
  document at `cax://capabilities`.
* The Python and Go SDKs gain `AlternateId`, `Assertion`, `SourceEnvelope`,
  `Overlap`, `OverlapCandidate` and `OverlapResolution`.

## Compatibility

Additive. Every new field is optional, and old envelopes stay valid. A consumer that does
not understand `overlaps` still sees the survivor's values; it misses only the
explanation.

## Not in this RFC

* **How matching is done.** Matching rules, scores and steward workflows stay in the
  aggregator or identity-resolution service.
* **Per-attribute authority in capability documents**, so a consumer can learn which
  provider is the system of record for which attribute.
* **Writing back.** A consumer that discovers a correlation or a correction cannot yet
  send it to a provider or aggregator. That belongs with the feedback work.
* **Confidence scores** on `model_inference` assertions.
* **Splitting** a wrongly merged entity, and telling consumers that cached the merge.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
