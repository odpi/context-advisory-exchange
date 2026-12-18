<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Context Advisory Exchange: governed context for AI agents

*A white paper from the Context Intelligence Workgroup — draft, December 2026*

> **Status.** This paper describes CAX 0.2.0 as it stands in this repository. Where a direction has been agreed but not yet specified, the paper says so. The project was called the Context Exchange Protocol (CXP) until December 2026.

## Summary

Agents are getting better at acting, and that raises the stakes on what they act *on*. An agent that answers a question about revenue, or decides which data set to train on, relies on context about the organization's data: what a metric means, which version is current, where a number came from, who may see what. Today that context arrives in whatever shape each tool happens to return, with no way for the agent to know what was left out, which version it got, or whether the same question tomorrow would get the same answer.

The Context Advisory Exchange (CAX) is an open protocol for that context. An agent, or the consumer acting for it, asks a **context provider** about one item. The provider sends back a bounded, governed **sub-graph** around it. The answer comes in an **envelope** that is honest about the answer:
- whom it was compiled for;
- what was included and what was withheld;
- how each part of the request was honored;
- which point in time it reflects;
- where the graph continues at other providers.

CAX travels over MCP and A2A. It carries existing standards (Apache Ossie, ODCS, OpenLineage) rather than inventing new ones. It doesn't require any particular metadata product.

This paper sets out the problem, how CAX works, what it asks of a provider, and what remains open. The specification, SDKs, a reference implementation and a conformance suite are all in this repository under Apache-2.0.

## 1. The problem: agents act on context they can't judge

We learned in earlier eras – data warehousing, BI, Big Data – that Garbage In leads to Garbage Out. With agents the lesson has a sharper edge. Garbage In now leads to confident, plausible, and potentially wrong *action*.

Most of what an agent needs to act well is not data but context about data:

- **Meaning.** What "Net Revenue" means here, which formula is authoritative, and whether it changed last quarter.
- **Provenance.** Which pipeline produced a table, and whether the declared lineage matches what actually ran.
- **Policy.** Who may see an item, for what purpose, and under which regulation.
- **Time.** Whether the answer reflects today, or what we knew when last quarter's report was produced.

This context already exists. It lives in catalogs, semantic layers, contract registries, lineage systems and policy engines. The trouble is how it reaches an agent. MCP gives agents a standard way to call tools and read resources – the plumbing – but it says nothing about what a *good answer* about an organization's data looks like. Each source returns its own shape. None of them tells the agent which version it used, what it hid from this caller, or whether a replay months later would match.

The results are familiar:
- agents grounded on stale definitions;
- answers that quietly over-share or under-share;
- no reliable way for an auditor to reconstruct what an agent was told when it acted.

## 2. What CAX is – and what it isn't

CAX is a protocol for **context**. A provider tells an agent about data and the rules that govern it. It does not hand over the data itself. It isn't a query language, a data access layer or a catalog. It is the contract for *how* a catalog, a semantic layer or a lineage system answers an agent, so that every answer can be judged in the same way.

Three ideas shape it.

- **Sub-graphs, not documents.** Context is about relationships as much as objects: a metric is computed from a data set, owned by a steward, governed by a policy. CAX answers with a small graph of typed entities and relationships around one anchor, bounded by hops and budget, rather than a flat blob of text.
- **Honesty as part of the payload.** An answer says what it left out and why, how it treated each request hint, who it was compiled for, and which point in time it reflects. It also carries a fingerprint, so the same request can be shown to give the same answer.
- **Federation without a center.** Context lives in many systems. Each provider is authoritative for its own items and applies its own policy. Sub-graphs link across providers through continuation markers, so no central hub is needed.

## 3. How it works

### Roles

Provider and consumer are roles, not kinds of system.

- A **provider** answers requests about the items it is authoritative for.
- A **consumer** asks: usually an agent, or a component acting for one.
- An **aggregator** consumes several providers and serves what it assembles as a provider in its own right. It is one more peer, not a hub everything must pass through.

```mermaid
flowchart LR
    Agent["AI agent"] --> Consumer["CAX consumer"]
    Consumer -- "1. read cax://capabilities" --> P1["Provider A<br/>(semantic layer)"]
    Consumer -- "2. cax_get_context_subgraph" --> P1
    P1 -- "envelope: sub-graph + manifest<br/>+ continuation marker" --> Consumer
    Consumer -- "3. follow the marker" --> P2["Provider B<br/>(data platform)"]
    P2 -- "envelope" --> Consumer
    Agg["Aggregator<br/>(a provider too)"] -. "asks as the caller" .-> P1
    Agg -. "asks as the caller" .-> P2
```

### Discovery: the capability document

Each provider publishes a **capability document**. Over MCP it is the resource `cax://capabilities`; over A2A it rides in an Agent Card extension. The document doesn't list items one by one. It declares which identifier prefixes the provider is authoritative for, such as `urn:wolfpack:sem:`, along with:
- which perspectives it supports;
- which request hints it honors;
- which payload profiles it can return;
- how complete its history is (`bi_temporal`, `as_of_content_only` or `current_only`).

A consumer reads these documents to route a request to the right provider. Every name in a capability document or an envelope is either defined in the CAX vocabulary (`spec/cax-v0.2-vocabulary.json`) or starts with `x_`. A provider explains its `x_` names in its own dictionary, published at `cax://vocabulary`. Either way, a participant meeting an unfamiliar name can look it up instead of guessing.

### The request

A consumer calls `cax_get_context_subgraph` with an anchor and, optionally:

- a **perspective**: `BusinessConsumer`, `TechnicalBuilder`, `GovernanceAuditor`, or one the provider defines;
- a **question** (free text, a registered question, or focus entities) and a **scope** (locations, organizations, regulatory regimes, time window);
- **maxHops**, a **budget** in tokens, characters or bytes, and an **asOfTime** for answering as of an earlier moment;
- a **disclosureMode** for exclusions: `verbose`, `count_only` or `opaque_filtered`.

What the request never carries is identity. Who is asking comes from the transport's own authentication – OAuth 2.1 for MCP, the Agent Card security scheme for A2A – and never from tool arguments, where it could simply be made up.

### The envelope

The answer is an envelope, defined by a JSON Schema (`spec/cax-v0.2-envelope.schema.json`). Its parts are:

| Field | What it tells the agent |
|-------|-------------------------|
| `subGraph` | The root anchor, the entities within the hop budget, typed relationships with a verification state (`verifiedByLineage`, `declaredDependency`, `unverifiedException`, `promised`), and continuation markers where the graph goes on. |
| `compiledFor` | The principal (and acting agent) the answer was built for, as the transport established them. It never holds a token. |
| `manifest` | What was included, at which version, and what was excluded and why (`excluded_by_policy`, `dropped_by_budget`, `not_published`). Exclusions appear in the disclosure mode that policy allows. |
| `requestHandling` | For every hint in the request: `applied`, `partially_applied`, `not_supported` or `overridden_by_policy`. Nothing is dropped silently. |
| `asOfTime`, `hubAsOf` | The point in time the answer reflects, and the latest recorded change it contains. |
| `fingerprint` | SHA-256 over the canonical (RFC 8785) form of the sub-graph and manifest, so a replay can be compared. |
| `sources`, `overlaps` | For aggregated answers: the source envelopes it was built from, and where they disagreed and how that was resolved. |

Entities carry **facets** in existing formats: an Apache Ossie metric definition, an ODCS data contract, an OpenLineage job or run. The profile registry (`profiles/registry.json`) binds each facet key to its upstream schema. Vendors register schemas for their own extensions, and the conformance suite checks facets against all of them. CAX carries these standards rather than replacing them.

### Federation and continuation

When a sub-graph reaches the edge of what a provider owns, it doesn't guess. It returns a **continuation marker**, which names:
- the edge it was following;
- the item on the other side;
- a resolution URI at the provider that owns that item;
- why it stopped (`external_authority`, `hop_budget_exceeded`, `policy_boundary` and others).

A consumer follows the markers it cares about, asking each provider as the same caller, and joins the answers into one graph.

The same item is often held under different identifiers in different systems. An aggregator merges such items into one surviving entity and records the merge:
- `alternateIds` list the other identifiers;
- `sameAs` links say who asserted the match and how;
- `overlaps` show where the copies disagreed, and either name the value that survived and the rule that chose it, or report the conflict and leave the value out.

The matching itself happens outside CAX, whether by a steward, a matching service or a master-data system. CAX carries the outcome.

## 4. A worked example

The repository's demo follows Wolfpack Outfitters, a fictional outdoor retailer. Its context is spread across three providers that share no database:
- a metrics and glossary provider, which keeps version history;
- a data platform provider for data sets, jobs and policies, which holds current state only;
- a BI provider for dashboards, which names metrics its own way.

Take one question: *what does Net Revenue mean, and what was it when we closed Q3?*

- **Today's answer.** Asking the metrics provider about `urn:wolfpack:sem:metric:net_revenue` returns version 2 of the definition, which excludes gift-card breakage after the Q3 restatement. It also returns its steward, its glossary term, and a continuation marker to the data set it is computed from at the data platform provider.
- **The answer as of 30 September.** The same request with that `asOfTime` returns version 1, the definition the Q3 report actually used. The envelope says `asOfTime` was applied and contains nothing recorded after that date.
- **Asking the data platform as of 30 September.** That provider holds current state only, so it can't replay. It says so: `requestHandling.asOfTime` is `not_supported`, and the answer reflects now.
- **Different callers, different answers.** Ana, a US finance analyst, never sees the EU customer lifetime value metric. Her envelope reports the exclusion in the form policy allows. For an anchor she may not see at all, she gets the same answer as for an anchor that doesn't exist, so the error itself reveals nothing.
- **Two names for one metric.** Through the aggregator, the BI tool's "Net Rev" and the governed "Net Revenue" become one entity. The disagreement over the formula is resolved in favor of the system of record, and the envelope cites both source envelopes by fingerprint.

The walkthrough notebook (`demo/notebook/wolfpack_walkthrough.ipynb`) shows all six scenes with their requests, envelopes and a diagram of each sub-graph.

## 5. What a provider owes its callers

A protocol that promises honest answers has to say what honesty requires of the provider. The workgroup has agreed on ten duties, to be written into the specification as one normative section:

| # | A provider must | How it is checked today |
|---|-----------------|-------------------------|
| 1 | Take the caller's identity from the transport, never from arguments, and record it in `compiledFor` without credentials. | CT-12; live LV-02 |
| 2 | Decide access item by item before anything enters the sub-graph, and fail closed on a policy it doesn't recognize. | Live LV-03, LV-04 |
| 3 | Report every exclusion, in the disclosure mode the caller asked for or a stricter one. | CT-06; live LV-03 |
| 4 | Answer a protected anchor exactly as it answers a missing one. | Live LV-05 |
| 5 | Report how it handled every request hint, and never claim one it didn't honor. | CT-11; live LV-09 |
| 6 | Never answer for items outside its authority; stop at the boundary with a continuation marker. | CT-08; live LV-06, LV-07 |
| 7 | Never serve a cached answer to a caller whose rights differ. | Live LV-08 |
| 8 | State its temporal completeness honestly, and say when it can't answer as of a past time. | CT-03, CT-09; live LV-10 |
| 9 | When it aggregates, ask each provider as the caller and cite their envelopes in `sources`. | CT-17; live LV-13 |
| 10 | Carry the obligations that come with the context. | Awaits RFC 0006 |

Conformance comes in two parts:
- The **document suite** (`conformance/cli/cax_conform.py`, CT-01 to CT-17) checks envelopes and capability documents a provider has already produced.
- The **live harness** (`conformance/live/`) calls a running provider over MCP as a privileged and a restricted caller. It checks the duties that only show up across calls, such as whether two callers with different rights really get different answers.

Both run in CI against the reference implementation, and either can be pointed at a third-party provider.

## 6. Context, not data: obligations that travel

CAX tells an agent *about* data. Sooner or later the agent queries that data through some other tool. What keeps policy in force then?

The workgroup considered three answers:

1. The data service enforces policy by its own means, and CAX stays silent.
2. The envelope also carries machine-readable **obligations** for the next hop.
3. The CAX provider mediates the data too.

We chose the second. CAX stays a context protocol – which is what makes it easy to adopt beside the data tools people already run – but it stops being silent about the next hop. The direction is:
- an `obligations` block in the envelope listing the duties that come with using the context for this caller: row filters, prohibited purposes, retention and attribution;
- obligations expressed in ODRL terms rather than a new policy language;
- a statement in the specification that a CAX provider never grants data access, and that a consumer acting on context must honor its obligations or say that it cannot.

This is the subject of RFC 0006, which is not yet written. A provider that also offers data access is free to do so beside its CAX tools; it just isn't part of the protocol.

## 7. Where CAX fits

| Neighbor | Relationship |
|----------|--------------|
| **Model Context Protocol (MCP)** | CAX's primary binding. A provider is an MCP server with the tools `cax_get_context_subgraph` and `cax_continue_subgraph`, and the resources `cax://capabilities` and `cax://vocabulary`. Identity comes from MCP authorization. |
| **Agent2Agent (A2A)** | The second binding. A provider advertises CAX as an Agent Card extension, whose parameters carry the capability document. |
| **Apache Ossie, ODCS, OpenLineage** | Carried as profiles: their documents travel as facets and are validated against their own schemas. |
| **W3C ODRL** | The intended language for policies and obligations. It is named today, and validation is still to come. |
| **Catalogs and metadata platforms** | Candidate providers. Egeria, where most of the current team works, is one, but CAX doesn't require it and the reference implementation doesn't use it. |

## 8. What is still open

We would rather name the open questions than paper over them. These are the ones the workgroup is working through:

- **Request granularity.** CAX answers one anchor at a time today, bounded by hops, scope and budget. Multi-anchor and question-driven requests are untested.
- **Choosing a resource, not just describing one.** Often the harder question is which data set or document collection to use at all – for a RAG pipeline, say. We are looking at how CAX could:
  - say how well a resource fits the requested scope (exact, narrower, broader or overlapping);
  - carry an access point;
  - refer to a named, reusable lens, after the Data Lens idea.
- **Data products.** A curated data product is a natural anchor. Binding the Open Data Product Standard beside ODCS looks like a small step.
- **Trust in the envelope.** A fingerprint shows that an envelope hasn't changed; it doesn't show who produced it. A party that acts on obligations needs envelope signing, which CAX doesn't yet define.
- **Discovery at scale.** CAX defines what a provider publishes, not how consumers find providers. We expect to lean on MCP server registries and A2A Agent Cards rather than build a CAX registry.
- **Context produced by consumers.** Agents and aggregators create new context – summaries, decisions, corrections. Sharing it needs provenance and re-sharing terms that never widen access.
- **Evolution.** A vocabulary, the `x_` rule and a profile registry exist. Version negotiation, resolvable schema identifiers and a deprecation policy don't yet.

## 9. Origins and how to take part

CAX grew out of the Context Intelligence Workgroup, an open workgroup originally sponsored by LF AI & Data. The work began in the LF AI & Data MLOps working group in 2025. The Context Intelligence Workgroup was chartered in February 2026. In September 2026 it responded to the foundation's position paper on context engineering, and in November 2026 it wrote a requirements and decision guide for what was then called the Context Exchange Protocol. The repository followed in December 2026. The history and the workgroup's papers are collected under [`docs/workgroup/`](workgroup/README.md).

The project is preparing a proposal to the Agentic AI Foundation, where it would sit beside MCP and A2A.

We are at an early stage, and we would like that to be an advantage. If you build catalogs, semantic layers, lineage or policy tools, or agents that need governed context, there are three ways in:
- run the conformance suites against your own provider;
- try the demo;
- open an issue or an RFC.

The questions in section 8 are where a fresh perspective would help most.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
