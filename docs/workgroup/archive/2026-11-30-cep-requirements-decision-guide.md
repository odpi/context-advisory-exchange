<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the LF AI & Data Context Intelligence Workgroup. -->

# Context Exchange Protocol (CEP) — Requirements, Characteristics & Workgroup Decision Guide

**Status:** Draft v0.1 — Prepared for Context Intelligence Work Group (CIWG) Review & Consensus  
**Date:** 2026-11-30  
**Companion Mind Map:** `Context Protocol v2 - Requirements & WG Decisions.xmind` *(same Drive folder)*  
**Grounded In:** `Context Protocol.xmind`, `AI Context Exchange & Governance Protocols`, `OSSIE & Egeria`, `CI_Response_Context_Engineering_v7`, and Egeria-Trellis `Context-as-a-Product` / `Context Spec` requirements.

---

## 1\. Executive Framing: Why a Context Exchange Protocol?

Modern agentic protocols like **MCP** and **A2A** solve operational transport, tool invocation, and agent-to-agent RPC. They do **not** establish:

- **Semantic Grounding** (agreed meaning, canonical ontology, dialect-portable metrics)  
- **Trust, Provenance & Sovereignty** (who vouches for this context, how current it is, tamper-evidence, W3C ODRL entitlements/restrictions/obligations, bilateral dataspace contracts)  
- **Honesty & Auditability** (what was excluded and why, point-in-time `as_of` replay, forward-only recall when policies or facts change)  
- **The Return Path** (recording what an AI application actually selected, at what fidelity, and whether it improved task success)

### Two Layers, One Closed Loop

- **Context Intelligence Plane** *(durable, cross-application, organizational — e.g., ODPi Egeria, Apache Ossie, IDSA/DSP):* Holds what the organization knows about its information, its meaning, its quality, its terms, and its lineage. Delete every AI application tomorrow; this plane remains.  
- **Context Engineering Runtime** *(per-request, per-application — compilers, packers, RAG pipelines, agents):* Assembles a bounded context window for one task under a strict token/row budget.  
- **The Bridge:** The **Context Exchange Protocol (CEP)** defines the portable, self-describing **Context Envelope** and interaction verbs between them — doing **two jobs with one specification**: (1) synchronizing governed context from the plane into compilers/consumers, and (2) carrying governed provenance, terms, and consumption traces into and back from the AI runtime.

---

## 2\. Core Characteristics & Normative Requirements (v0.1 Draft)

### Normative Characteristics (Invariants)

1. **Transport-Agnostic Core:** Canonical Envelope \+ Facet \+ Verb contract, independent of wire RPC, with thin bindings over **A2A**, **MCP**, **HTTP/DSP**, and **Event Streams**.  
2. **Determinism Over Materialized State:** Given `(spec_id, version, as_of, candidate_versions, hub_as_of, consumer_identity, shape)`, two compiles produce identical, audit-replayable outputs.  
3. **Honesty (Zero Silent Omission):** Every included item carries provenance & fidelity rung; missing or excluded items carry explicit epistemic state words (`measured`, `not_established`, `not_published`, `nothing_found`, `dropped_by_budget`, `excluded_by_policy`) subject to zone disclosure policy.  
4. **Permission-Before-Ranking:** Entitlement and governance-zone checks filter candidates *before* ranking or assembly — never post-hoc.  
5. **Forward-Only Versioning & Recall:** Context packs never silently mutate in place. Policy, zone, or factual restatements emit version `vN+1` explicitly naming withdrawn or superseded items, plus push invalidation to subscribed consumers.  
6. **Extensible Facets (OpenLineage Pattern):** Lean core envelope \+ versioned standard facets \+ namespaced custom facets (`egeria_*`, `ossie_*`, `cae_*`, `pharma_qbd_*`) that survive round-trips unchanged.  
7. **Standards Reuse Over Invention:** Maps onto **PROV-O** (provenance), **DCAT** (catalogs), **W3C ODRL** (terms/obligations), **Apache Ossie** (semantic models & metrics), **OpenLineage** (pipeline lineage), **IDSA/Gaia-X DSP** (cross-org sovereignty), and **OpenTelemetry GenAI** (runtime traces).

### Explicit Non-Goals (Scope Guardrails)

- **Not** an LLM runtime, prompt template engine, or neural reranker.  
- **Not** a bulk data/blob transfer plane (object stores, lakehouses, and vector DBs hold raw bytes; CEP governs addressing, meaning, slices, and policy).  
- **Not** a replacement for MCP tool-calling or A2A agent orchestration.  
- **Not** a synchronous hot-path network call inside a millisecond token-packing loop.

### Functional Requirements Summary (R1–R12)

| ID | Category | Requirement |
| :---- | :---- | :---- |
| **R1** | **Directory & Federation** | Support local Context Directories (discovering packs, specs, domains, shapes, SLAs, ODRL terms) and federated **Directories of Directories** (DCAT/DSP cross-org catalog discovery) reporting `materialized` vs. `schedulable` availability. |
| **R2** | **Consumer Request Contract** | Standardize what the consumer supplies: (a) **Identity & Credentials** (principal/agent, role, OIDC or DID/VC), (b) **Declared Intent** (`Perspective`, governed `Question`, target `Outcome`), (c) **Constraints** (`Scope`, `as_of`, `Granularity`/budget ceiling, `Shape(s)`, `Trust Floor`, symmetric comparison group), and (d) **Session/Terms Acceptance**. |
| **R3** | **Envelope Header** | Carry structured Header facets: `Constraints` (applied scope, rung, budget, content \+ hub `as_of`), `Trust` (internal & external), `Terms & Conditions` (ODRL entitlements/restrictions/obligations), `Intent`, `Visibility & Governance`, `Responsible AI`, and `Manifest`. |
| **R4** | **Dual Trust Model** | Distinguish **Internal Trust** (steward attribution, curation status, fit-by-dimension, currency SLA, provenance, lineage) from **External Trust** (tamper-evident SHA-256/Merkle fingerprints, cryptographic signatures, DIDs/VCs, regulatory certifications). |
| **R5** | **Multi-Shape Payload** | Render multiple consumer shapes from **one governed record slice** without altering truth: Apache Ossie semantic models, RAG documents (with precomputed compression ladders), Tabular feature sets, JSON-LD graphs, and live MCP resource/tool handles. |
| **R6** | **Evidence & Citations** | Distinguish **confirmed facts** from **raw measurements** and attach span-anchored internal citations (`guid`, `version`, `as_of`, section) and external citations (`CitedDocument`, `ExternalStandard`, DOI/URL). |
| **R7** | **Procedural Skills** | Support an optional first-class **Skills** facet (reusable procedural capabilities, tool contracts, and domain guardrails) governed by the same ODRL terms and tamper-evident fingerprints. |
| **R8** | **Policy-Safe Honesty** | Provide full negative explainability (*"why did I not see X?"*) while supporting configurable **Exclusion Disclosure Modes** (`verbose`, `count_only`, `opaque_filtered`) so fail-closed restricted zones never leak item existence. |
| **R9** | **Four Protocol Verbs** | Support `Discover`, `Acquire` (Static Pre-Load \+ Delta Sync OR Dynamic Ad-Hoc), `Recall / Restate` (forward-only invalidation), and `Report` (return path). |
| **R10** | **Temporal `as_of` Consistency** | Address both content and governance-hub state by `as_of`, backed by event-driven restatement/recall subscriptions (`DigitalSubscription` / Context Events), restricting TTL caching to explicitly marked unmanaged long-tail sources. |
| **R11** | **Return Path & Feedback** | Standardize a lightweight **Consumption Manifest & Feedback** message paired with **OpenTelemetry GenAI** context-selection spans (candidates, scores, rungs, drops, user corrections) to close the expected-utility loop. |
| **R12** | **Tiered Conformance** | Define **Profile 1 (Intra-Enterprise)** (OIDC/Zones \+ SHA-256 fingerprints \+ ODRL tags) and **Profile 2 (Cross-Boundary Sovereign)** (+ DIDs/VCs, signed envelopes, bilateral DSP contract negotiation) over the exact same envelope schema. |

---

## 3\. Conceptual Envelope Sketch (Illustrative JSON)

```json
{
  "cepVersion": "0.1.0",
  "envelopeId": "urn:uuid:7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "header": {
    "asOf": "2026-11-29T12:00:00Z",
    "hubAsOf": "2026-11-29T12:00:00Z",
    "version": "v3",
    "supersedes": "v2",
    "intent": {
      "perspective": "QbD-QA-Reviewer",
      "questionRef": "GlossaryTerm::CocoPharma::Question::CompactionCappingBoundary",
      "outcome": "regulatory_audit_review"
    },
    "constraints": {
      "scope": ["CocoPharma::ParametricSweep::Bucharest-2026-11-qbd-v1"],
      "shape": "ossie+rag_ladder",
      "budgetCeilingTokens": 12000,
      "budgetUsedTokens": 8420,
      "disclosureMode": "count_only"
    },
    "trust": {
      "profile": "intra-enterprise",
      "fingerprint": "sha256:9f86d081884c7d659a2feaa0c55ad015...",
      "currencyWithinSla": true,
      "odrlTerms": {
        "permissions": ["read", "infer", "summarize"],
        "prohibitions": ["no-model-training", "no-external-redistribution"],
        "duties": ["cite-provenance", "emit-consumption-manifest"]
      }
    },
    "responsibleAI": {
      "limitations": ["1 of 25 design points abandoned due to mesh distortion"],
      "regulatoryAnchors": ["FDA-21-CFR-Part-11", "ICH-Q8-R2"]
    },
    "manifest": {
      "included": [
        {"id": "guid-101", "version": 4, "state": "measured", "rung": "full"},
        {"id": "guid-102", "version": 2, "state": "confirmed_fact", "rung": "summary"}
      ],
      "excluded": [
        {"reason": "excluded_by_policy", "disclosure": "count_only", "count": 1},
        {"id": "guid-209", "reason": "not_published", "actionHint": "Curate and publish in Resource Explorer"}
      ]
    }
  },
  "payload": {
    "semanticModel": {"profile": "apache-ossie/0.3", "ref": "..."},
    "content": {"shape": "rag_documents", "items": ["..."]},
    "evidence": {"internalCitations": ["..."], "externalCitations": ["ISO-10303-209"]},
    "skills": [{"ref": "urn:coco:skill:qbd-capping-check:1.0", "fingerprint": "sha256:..."}]
  },
  "customFacets": {
    "egeria_governance": {"zones": ["Bucharest-Solid-Dosage", "Enterprise-QbD-Regulatory"]}
  }
}
```

---

## 4\. Decision Choices for CIWG Consensus (Options, Pros/Cons & Initial Recommendations)

Use this matrix alongside **Sheet 2 of `Context Protocol v2 - Requirements & WG Decisions.xmind`** during tomorrow's workgroup meeting to reach consensus on each architectural fork.

### D1. Protocol Layering & Transport Binding

| Option | Pros | Cons |
| :---- | :---- | :---- |
| **A. Transport-Agnostic Core Envelope \+ Thin Bindings (A2A, MCP, HTTP/DSP, Events)** *(Recommended)* | One spec serves both hub-to-compiler sync and agent delivery; proven OpenLineage/CloudEvents model; insulated from RPC churn. | Requires maintaining small per-transport binding specs. |
| **B. Normative Extension of A2A Only** | Single session/RPC model; reuses A2A Agent Cards. | Poor fit for static training/RAG packs & non-agent compilers; coupled to A2A spec churn. |
| **C. MCP Resource/Tool Convention Only** | Immediate IDE/agent familiarity; easy live gated reads. | Weak native support for bilateral ODRL contract negotiation, DIDs/VCs, and push recall. |

- **Initial Recommendation:** **Option A** — Transport-agnostic core Envelope \+ Facets; prioritize **HTTP/Static \+ MCP** (or **A2A \+ MCP**) as the first two bindings in v0.1.  
- **Consensus Prompt:** *Do we agree the core is transport-agnostic, and which two bindings should ship first in v0.1?*

---

### D2. Exchange Mode: Static Pre-Load vs. Dynamic Ad-Hoc

| Option | Pros | Cons |
| :---- | :---- | :---- |
| **A. Hybrid Two-Speed Model (Static Pre-Load \+ Delta Sync AND Dynamic Ad-Hoc)** *(Recommended)* | Fast deterministic local packing (ms) via static packs; dynamic checks available for exploration and fail-closed entitlements; matches cacheability tiers. | Requires defining watermark delta sync alongside dynamic request/session semantics. |
| **B. Dynamic Request/Response Only** | Simple mental model; no local cache. | Fails latency/availability targets for deterministic packers; couples runtime tightly to governance plane. |
| **C. Static Offline Bundles Only** | Trivial file/object distribution and offline audit. | Cannot support interactive discovery, fail-closed revocation, or live recall. |

- **Initial Recommendation:** **Option A** — Standardize **Static Pack \+ Watermark Delta** first (aligned with Context-as-a-Product) and **Dynamic Session** as v0.2.  
- **Consensus Prompt:** *Should v0.1 prioritize Static Pack \+ Delta Sync before Dynamic Sessions?*

---

### D3. Trust & Sovereignty Profiles (Internal vs. Cross-Boundary)

| Option | Pros | Cons |
| :---- | :---- | :---- |
| **A. Two Tiered Conformance Profiles (Intra-Enterprise \+ Cross-Boundary Sovereign)** *(Recommended)* | Low friction internally (OIDC/Zones \+ SHA-256 \+ ODRL tags) while remaining 100% upgradeable to IDSA/Gaia-X DSP \+ DIDs/VCs \+ signed envelopes externally. | Implementers must declare and enforce required profile level per session. |
| **B. Mandate Full IDSA / DSP / DID / VC Everywhere** | Maximum cryptographic/legal rigor on every hop. | Heavy infrastructure overhead blocks adoption by internal apps (RE, EA, developer tools). |
| **C. Enterprise IAM / Zones Only (Defer Sovereignty)** | Fastest single-org prototype. | Breaks cross-org OEM/CRO/EU dataspace exchanges. |

- **Initial Recommendation:** **Option A** — Two Conformance Profiles sharing one ODRL \+ Fingerprint header schema.  
- **Consensus Prompt:** *Does the two-tier conformance split strike the right balance between adoption speed and EU/Dataspace readiness?*

---

### D4. Semantic Grounding & Multi-Shape Payload Strategy

| Option | Pros | Cons |
| :---- | :---- | :---- |
| **A. Single Governed Record Slice \+ Pluggable Payload Profiles (Apache Ossie as Primary Semantic Profile)** *(Recommended)* | Decouples governance envelope from rendering format; reuses Apache Ossie \+ `nonportable_extensions` instead of reinventing semantics; supports RAG, Tabular, Graph, MCP. | Requires a lightweight payload profile registry. |
| **B. Invent a New Unified CEP Semantic Language** | Tailored syntax combining semantics and governance. | Reinvents Ossie/PROV-O/DCAT and fragments the LF/Apache ecosystem. |
| **C. Raw Text / RAG Chunks Only** | Minimal schema. | Fails metric consistency, structured ML features, and graph/deterministic reasoning. |

- **Initial Recommendation:** **Option A** — Pluggable Payload Profiles with Apache Ossie as first-class semantic profile.  
- **Consensus Prompt:** *Do we formally endorse Apache Ossie as the canonical semantic-model payload profile?*

---

### D5. Honesty Manifest vs. Fail-Closed Security (Exclusion Disclosure)

| Option | Pros | Cons |
| :---- | :---- | :---- |
| **A. Policy-Configurable Disclosure Mode (`verbose` \| `count_only` \| `opaque_filtered`)** *(Recommended)* | Full negative explainability for authorized stewards; zero existence leakage on restricted/ITAR/PII zones. | Consumers must handle redacted exclusion summaries cleanly. |
| **B. Always List Excluded Item IDs & Reasons** | Simplest debugging and maximum transparency. | Creates an existence-oracle vulnerability on sensitive/restricted zones. |
| **C. Silently Omit All Excluded Items** | Zero existence leakage. | Breaks the honesty invariant — agents confuse hidden/unpublished data with "none/zero". |

- **Initial Recommendation:** **Option A** — Configurable per Governance Zone (`opaque_filtered` default for restricted external calls; `verbose` for stewards/auditors).  
- **Consensus Prompt:** *Are `verbose`, `count_only`, and `opaque_filtered` the right three disclosure levels?*

---

### D6. Return Path & Observability (Closing the Utility Loop)

| Option | Pros | Cons |
| :---- | :---- | :---- |
| **A. Extend OpenTelemetry GenAI Semantic Conventions \+ Lightweight Consumption Manifest** *(Recommended)* | Aligns with OTel/Monocle adoption; feeds candidates/rungs/drops/feedback back to the plane to measure expected utility. | Requires lightweight coordination with OTel GenAI SIG. |
| **B. Bespoke CEP Trace Protocol** | Complete control over schema. | Duplicates OTel/Monocle and hurts enterprise adoption. |
| **C. One-Way Protocol (No Return Path)** | Smaller v0.1 spec. | Leaves expected utility and stale-context feedback unsolved. |

- **Initial Recommendation:** **Option A** — Extend OTel GenAI spans \+ standardize a lightweight Consumption Manifest return message.  
- **Consensus Prompt:** *Should the Return Path be a required v0.1 pillar or an optional conformance module?*

---

### D7. Temporal Truth, Determinism & Cache Invalidation

| Option | Pros | Cons |
| :---- | :---- | :---- |
| **A. Mandatory `as_of` (Content \+ Governance Hub) \+ Event-Driven Restatement/Recall Invalidation** *(Recommended)* | Guarantees audit-correct replay (*"was this permitted THEN?"*); eliminates stale restated/revoked values; TTL allowed only for explicitly flagged unmanaged long-tail sources. | Simpler catalogs without bi-temporal history must declare `current_only` / `mixed` in the manifest. |
| **B. TTL-Based Caching Only** | Trivial Redis/HTTP implementation. | Silently serves revoked or restated values until TTL expiry; fails regulated audits. |

- **Initial Recommendation:** **Option A** — Mandatory `as_of` \+ `hubAsOf` in every Envelope Header, paired with push Recall/Restatement events.  
- **Consensus Prompt:** *Do we make `as_of` mandatory on every Envelope Header (defaulting to request time when omitted)?*

---

### D8. Procedural `Skills` in the Context Envelope

| Option | Pros | Cons |
| :---- | :---- | :---- |
| **A. First-Class Optional Facet (Reference-or-Inline) Under Same ODRL & Fingerprint Header** *(Recommended)* | Lets governed domain procedures & guardrails travel alongside facts; fingerprinted and auditable; zero overhead for pure data packs. | Requires clear separation between delivering a skill and trusting/sandboxing its execution. |
| **B. Exclude Skills from CEP Scope** | Strictly data-only specification. | Leaves procedural enterprise knowledge ungoverned and detached from data contracts. |

- **Initial Recommendation:** **Option A** — Optional governed `Skills` facet (reference-by-URI \+ SHA-256 preferred; inline permitted under trust policy).  
- **Consensus Prompt:** *Should Skills be included as an optional v0.1 facet or deferred to v0.2?*

---

### D9. LF AI & Data Governance & Joint Ownership

| Option | Pros | Cons |
| :---- | :---- | :---- |
| **A. Two Complementary WGs Co-Owning the Context Envelope Spec (OpenLineage \+ Marquez Model)** *(Recommended)* | CIWG owns envelope trust/semantics/governance/recall; Context Engineering WG owns assembly/manifests/traces/evals; avoids bloated mega-group or competing specs. | Needs lightweight joint editorial governance & shared release cadence. |
| **B. CIWG Develops CEP Independently First** | Faster early drafting without cross-WG scheduling. | High risk of friction with compiler/runtime requirements (retrieval refs, rungs, OTel spans). |

- **Initial Recommendation:** **Option A** — Align on v0.1 Requirements & Decision choices in CIWG tomorrow, then invite the Context Engineering group to co-own the normative Context Envelope using Coco Pharmaceuticals as the shared reference scenario.  
- **Consensus Prompt:** *What exact package should CIWG bring to the Context Engineering group next?*

---

### D10. Standards Composition Strategy (Reuse vs. Impedance Mismatches)

| Option | Pros | Cons |
| :---- | :---- | :---- |
| **A. Three-Tier Pragmatic Composition (Plain-JSON Core \+ Optional Sovereign Bridge \+ Pattern-Only Inspiration)** *(Recommended)* | Composes only genuinely compatible plain-JSON standards in Core (DSSE, CloudEvents, OTel, RFC 8693, AuthZEN, OCI, Ossie/ODCS, JSON-profiled ODRL/PROV-O/DCAT); isolates heavy cross-org prereqs (IDSA DSP/EDC, DIDs/VCs, SD-JWT) in Profile 2; borrows idioms from TAXII, C2PA & FHIR without forcing incompatible wire formats. | Requires strict discipline to profile W3C RDF/JSON-LD vocabularies into a deterministic plain-JSON subset. |
| **B. "Everything-In" Direct Composition (Mandate DSP \+ ODRL/RDF \+ C2PA \+ TAXII Together)** | Maximizes standards citations on paper. | Severe architectural clashes (RDF canonicalization vs. plain JSON, binary media JUMBF boxes, heavy EDC/DID infra, CTI-bound TAXII wire types) — risks an unimplementable spec. |
| **C. Greenfield Clean-Sheet Specification** | Zero internal impedance mismatches. | Reinvents signing, eventing, auth delegation & tracing; high adoption barrier across LF/enterprise tooling. |

- **Initial Recommendation:** **Option A** — Follow the three-tier composability boundary detailed in Section 6 below.  
- **Consensus Prompt:** *Do we agree on the Tier A / Tier B / Tier C reuse boundaries before drafting v0.1 schemas?*

---

## 5\. Worked Reference Scenarios (Coco Pharmaceuticals)

To ground every requirement in concrete enterprise evidence rather than abstract theory, we propose validating v0.1 across three complementary Coco Pharmaceuticals scenarios:

1. **Sales Forecasting (Tabular \+ Structured Analytics):** Finding training data under PII/zone filters, enforcing ODRL `no-redistribution`, and serving canonical Ossie revenue/forecast metrics.  
2. **Sustainability / ESG Reporting (Ontology \+ Regulatory Audit):** Governed ESG glossary terms, temporal formula changes (`ContextEvent`), and auditable provenance citations.  
3. **CAE / SPDM Digital Thread (`egeria-cae-testbed`):** Multi-file compound assets (OpenFOAM, HDF5/XDMF, Zarr, RO-Crate), restricted fail-closed zone (`Austin-Device-R&D` testing D5 `opaque_filtered`), Bitol ODCS Run \#7 unit-drift quarantine (`t1`) → partial-DAG restatement & recall (`t2`), and `as_of` 21 CFR Part 11 audit replay (testing D7\!).

---

## 6\. Adjacent Standards Landscape: Popularity, Practice, Incompatibilities & Composability

> **Companion View:** See **Sheet 3 (`3. Standards Landscape & Composability`)** in `Context Protocol v2 - Requirements & WG Decisions.xmind`.

### 6.1 Four Architectural Clash Zones (Why You Cannot Blindly Snap Standards Together)

1. **Data Model & Canonicalization Clash:**  
   - *Plain JSON / JSON Schema* (`CloudEvents`, `DSSE/in-toto`, `OpenLineage`, `MCP`, `A2A`, `Ossie`, `Bitol ODCS`, `OTel`, `AuthZEN`) composes cleanly and signs deterministically over raw JSON bytes.  
   - *RDF / JSON-LD* (`W3C ODRL`, `PROV-O`, `DCAT`, `IDSA DSP`, `RO-Crate`) assumes graph semantics and RDF Dataset Canonicalization — mixing raw RDF directly into plain-JSON pipelines causes signing/parsing friction unless profiled down to a **fixed plain-JSON subset**.  
   - *Binary Media Containers* (`C2PA` embeds JUMBF boxes inside JPEG/MP4/PDF) are incompatible as a general JSON context envelope.  
2. **Trust & Identity Prerequisite Clash:**  
   - *Enterprise OIDC \+ RFC 8693 \+ AuthZEN* assumes an existing corporate IdP (Okta, Entra, Keycloak) and centralized PDP — low friction, ubiquitous.  
   - *IDSA DSP \+ DIDs/VCs* assumes federated dataspace infrastructure (Eclipse Dataspace Connector \[EDC\], DID resolvers, clearing houses) — strong in EU industrial dataspaces, heavy prerequisite elsewhere.  
   - *DSSE / Sigstore* bridges cleanly because it signs with **either** enterprise KMS/X.509 keys **or** OIDC keyless certificates (no DIDs required).  
3. **Static Immutable Artifact vs. Dynamic Per-Caller Context:**  
   - *OCI Artifacts \+ Referrers (ORAS)* and *Delta Sharing* require pre-materialized, immutable, content-addressed bundles — ideal for **Static Context Packs**, incompatible with per-turn dynamic filtering/packing.  
   - *SD-JWT* works cleanly on compact claim sets (Headers/Manifests), **not** on multi-MB RAG chunks.  
4. **Declarative Policy vs. Runtime Enforcement:**  
   - *ODRL* and *IETF `aipref`* express rights/restrictions declaratively — neither enforces `no-training` or `zero-retention` without a trusted consumer runtime/PDP or legal contract.  
   - *TAXII 2.1* hardcodes STIX Cyber Threat Intelligence media types — borrow its REST idioms, do **not** tunnel CEP inside TAXII.

### 6.2 Per-Standard Evaluation Matrix

#### Tier A — Cleanly Composable Modular Core (Plain JSON, Compatible Prerequisites)

| Standard (Body) | What It Provides | Popularity & Maturity | How Implemented in Practice | Key Prereqs / Clash Risk | CEP Role |
| :---- | :---- | :---- | :---- | :---- | :---- |
| **in-toto Attestation \+ DSSE** *(CNCF / LF)* | Signed Envelope → Statement (`subject` SHA-256 digests \+ `predicateType` URI \+ extensible `predicate`). | **High / Production standard** (SLSA, Sigstore, GitHub Attestations, SPDX, CycloneDX). | Tiny JSON wrapper \+ Go/Python/Java SDKs; KMS, X.509, or keyless OIDC signing via Sigstore Fulcio. | Signs raw payload bytes — pair with plain-JSON CEP envelopes, not uncanonicalized RDF. | **Leverage directly** for tamper-evident envelope signing. |
| **CloudEvents** *(CNCF)* | Transport-agnostic event envelope (`id`, `source`, `type`, `time`, extensions) across Kafka, HTTP, NATS, AMQP. | **Very high / Ubiquitous** (Knative, EventBridge, Event Grid, Kafka). | JSON schema \+ SDKs in every language; binary HTTP headers or JSON body. | Async events only; no built-in auth/policy negotiation. | **Leverage directly** for `Recall / Restatement` & `Report` events. |
| **OpenTelemetry GenAI** *(CNCF)* | Standard distributed traces & metrics for LLM/agent calls, tokens, tools & latency. | **Very high / De facto standard** (Monocle, Phoenix, Arize, Datadog, Grafana). | OTLP gRPC/HTTP collectors \+ drop-in Python/Java SDKs. | Telemetry only (not a governance store); pair with CEP Consumption Manifest. | **Extend directly** for context-selection spans (D6). |
| **OAuth 2.0 RFC 8693 \+ WIMSE** *(IETF)* | Delegated On-Behalf-Of tokens (`sub` \= human principal, `act` \= acting agent/workload). | **RFC 8693: Mature & widely supported** (Keycloak, Okta, Entra); **WIMSE: active emerging draft**. | Token-exchange endpoint issuing scoped JWTs with chained `sub` \+ `act` claims. | Assumes enterprise OAuth/OIDC IdP; does not replace cross-org DIDs/VCs. | **Leverage directly** for Profile 1 Consumer Request identity. |
| **OpenID AuthZEN 1.0** *(OpenID Foundation)* | Real-time JSON REST PDP/PEP API (`subject`, `resource`, `action`, `context`). | **Emerging 1.0** with strong IAM vendor momentum (Okta, Ping, Cerbos, OPA, Permit.io). | Simple JSON `POST /access/v1/evaluation` (and batch endpoints) to external PDP. | Synchronous network hop — use for live fail-closed entitlements & batch candidate filters, not inner packing loops. | **Leverage directly** for Permission-Before-Ranking checks. |
| **OCI Artifacts \+ Referrers (ORAS)** *(OCI / CNCF)* | Immutable, versioned, SHA-256 bundles \+ Referrers API attaching signatures, policies & recall attestations without mutating packs. | **Ubiquitous infrastructure** (Harbor, GHCR, ECR, ACR, GAR, Artifactory). | `oras` CLI/SDK pushing JSON/tar/Parquet/RO-Crate blobs with Cosign/DSSE referrers. | Static immutable artifacts only — cannot serve dynamic per-caller tailored context. | **Leverage directly** for Static Context Pack distribution & recall. |
| **W3C PROV-O, DCAT, ODRL \+ IETF `aipref`** *(W3C / IETF)* | Vocabularies for provenance, catalogs, rights/obligations & lightweight AI use flags (`train-ai`, `genai`, `inference`). | **PROV-O/DCAT: mature & widespread**; **ODRL: standard in dataspaces**; **`aipref`: active 2025–26 IETF WG draft**. | Usually implemented as a constrained JSON schema / fixed JSON-LD `@context` rather than full RDF triple stores. | Full RDF reasoning is heavy; declarative-only (needs runtime/contract enforcement). | **Profile to plain JSON** for Header vocabulary & ODRL/aipref terms. |
| **LF AAIF (`MCP`, `A2A`, `Agent Skills`, `AGNTCY`)** *(Linux Foundation)* | Tool/resource RPC (`MCP`), agent-to-agent RPC (`A2A`), reusable procedural packages (`Skills`), DNS/DID agent discovery (`AGNTCY`). | **MCP: ubiquitous**; **A2A: strong vendor momentum**; **Skills & AGNTCY: rapidly emerging under AAIF**. | JSON-RPC over stdio/HTTP (`MCP`), Agent Cards \+ HTTP/SSE (`A2A`), Markdown+YAML folders (`Skills`). | Execution/transport focused; lacks governance zones, `as_of`, ODRL & recall. | **Bind as transports & optional Skills facet** (not the envelope core). |

#### Tier B — Optional Profile 2 / Specialized Bridges (Heavy Prereqs — Keep Modular)

| Standard (Body) | What It Provides | Popularity & Maturity | How Implemented in Practice | Key Prereqs / Clash Risk | CEP Role |
| :---- | :---- | :---- | :---- | :---- | :---- |
| **IDSA / Gaia-X DSP \+ W3C DIDs/VCs** *(Eclipse / IDSA / W3C)* | Cross-org catalog discovery, bilateral ODRL contract negotiation, verifiable credentials & sovereign transfer control. | **Strong in EU industrial dataspaces** (Catena-X, Gaia-X); **low in US internal enterprise AI**. | Eclipse Dataspace Connector (EDC) Java runtime \+ JSON-LD HTTP \+ DID/DCP identity hub. | Heavy operational stack (EDC, clearing houses, DIDs, JSON-LD) — would stall internal adoption if mandatory. | **Optional Profile 2 (Sovereign)** cross-org bridge. |
| **IETF SD-JWT** *(IETF)* | Cryptographic selective disclosure of individual JSON claims while preserving issuer signature. | **Finalized IETF spec**, growing rapidly in EU EUDI identity wallets & VCs. | Compact JWT \+ tilde-delimited disclosure list; lightweight SDKs. | Only practical for compact JSON headers/manifests — not multi-MB RAG payloads. | **Optional Profile 2** mechanism for verifiable redacted manifests (D5). |
| **Delta Sharing & RO-Crate** *(LF / Research Object)* | `Delta Sharing`: cross-org read-only table snapshots (`as_of`); `RO-Crate`: JSON-LD multi-file research packages. | **Delta Sharing: strong lakehouse adoption** (Databricks, Unity Catalog); **RO-Crate: standard in EU scientific R\&D**. | REST → pre-signed Parquet URLs (`Delta Sharing`); `ro-crate-metadata.json` over folders/ZIP (`RO-Crate`). | Format-specific (tables-only vs. static file bundles). | **Optional payload/distribution bindings** for Tabular & multi-file packs. |

#### Tier C — Pattern Inspiration & Asset Interop Only (Do NOT Force-Fit as Protocol Modules)

| Standard (Body) | What It Provides | Popularity & Maturity | How Implemented in Practice | Why NOT a Direct CEP Module | What to Borrow / Interop |
| :---- | :---- | :---- | :---- | :---- | :---- |
| **OASIS TAXII 2.1 \+ STIX 2.1** *(OASIS)* | Cross-org intelligence exchange: Discovery, Collections, `/manifest/` pre-fetch, `added_after` delta cursors, TLP sensitivity markings, `revoked` flags & `Sightings` return path. | **Mature & dominant globally** across cybersecurity SOCs & ISACs (MISP, OpenCTI, Sentinel, Splunk). | REST JSON over HTTPS carrying STIX 2.1 CTI bundles with cursor polling. | Wire media types & object schemas are hardcoded to Cyber Threat Intelligence. | **Borrow REST patterns** (`/manifest/`, delta cursor, TLP disclosure, `Sightings` return path). |
| **C2PA** *(C2PA / JDF)* | Cryptographic Manifest Stores, Ingredient chains, AI training opt-outs & transparent Redaction Assertions. | **High & fast-growing** across cameras, Adobe, Google, Microsoft, OpenAI & media. | `c2pa-rs` Rust SDK embedding JUMBF binary boxes in JPEG/MP4/PDF with X.509 TSA certs. | Binary media-container binding & X.509 CA trust lists don't generalize to enterprise JSON context. | **Borrow Redaction/Ingredient model** & preserve C2PA assertions when media enters a pack. |
| **HL7 FHIR** *(HL7)* | Clean separation of domain `Resource`, `Provenance`, `Consent` (purpose-of-use), `Bundle`, history & `Subscription`. | **Dominant global healthcare standard** (ONC/CMS, EU EHDS). | RESTful JSON/XML servers (HAPI FHIR, cloud healthcare APIs) with clinical profiles. | Clinical-domain schema & heavy profiling rules. | **Borrow architectural separation** of Payload vs. Provenance vs. Consent vs. Subscriptions. |

### 6.3 Bottom-Line Takeaway for CIWG

You **can** assemble CEP cleanly out of existing standards **only if you enforce strict layering**:

- **Core (Tier A):** Keep the Context Envelope **plain JSON Schema** with OpenLineage-style facets, optional **DSSE** signing, **CloudEvents** \+ **OTel GenAI** for async recall/return path, **RFC 8693** \+ **AuthZEN** for enterprise identity/entitlements, **OCI Artifacts/Referrers** for static packs, **Apache Ossie / Bitol ODCS / JSON-profiled ODRL & PROV-O** for meaning and terms, and thin **MCP / A2A** bindings.  
- **Sovereign Extension (Tier B):** Plug in **IDSA DSP / EDC**, **DIDs/VCs**, and **SD-JWT** cleanly as **Profile 2** without forcing every internal enterprise app to run a dataspace connector.  
- **Pattern Precedents (Tier C):** Study and cite **TAXII/STIX**, **C2PA**, and **FHIR** for battle-tested interaction patterns and redaction semantics without inheriting incompatible wire formats.