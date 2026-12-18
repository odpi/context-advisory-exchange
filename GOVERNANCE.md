<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Governance Charter — Context Advisory Exchange (CAX)

## 1. Mission & Neutrality
The **Context Advisory Exchange (CAX)** is an independent open source project, released under the **Apache License, Version 2.0**. Its repository is currently hosted in the ODPi GitHub organization (`odpi/context-advisory-exchange`), a Linux Foundation property. The maintainers intend to propose CAX to a neutral foundation; until then, the project is governed by its maintainers as described below.

CAX is strictly a **vendor-neutral, runtime-agnostic wire and graph specification**. It is intentionally decoupled from any single metadata repository, catalog product, or agent runtime so that semantic layer vendors, data contract engines, catalog providers, and AI agent frameworks can adopt and co-develop the specification on equal footing.

## 2. Multi-Ecosystem Interoperability Principles
1. **Transport Agnosticism:** CAX does not compete with MCP, Google A2A, or Dataspace Protocol (DSP); it defines structured sub-graph payloads carried within them.
2. **Domain Profile Reuse:** CAX embeds existing open standards (`ossie.metric.v1`, `odcs.contract.v3`, `openlineage.job.v2`, `odrl.policy.v2` and others in `profiles/registry.json`) rather than reinventing domain schemas.
3. **Zero Runtime Lock-In:** Core schemas and SDKs must never require a specific backend catalog or database engine.

## 3. Roles & Decision Making
* **Technical Steering Committee (TSC) / Maintainers:** Listed in [MAINTAINERS.md](MAINTAINERS.md). Responsible for specification coherence, schema versioning, and release approvals. The project aims for maintainers representing diverse ecosystems across metadata federation, semantic modeling, data contracts, and agent frameworks, from multiple organizations.
* **Consensus & RFC Process:**
  * Non-breaking documentation, examples, and SDK bug fixes require **1 maintainer approval**.
  * Schema changes, new domain profiles, or wire binding updates require a lightweight **RFC pull request** open for at least **5 business days**, unless every maintainer approves sooner, and **lazy consensus** (minimum 2 maintainer approvals, no unresolved blocking objections). We expect to drop the early-approval exception as contributors from other organizations join.

## 4. Versioning Policy
* **v0.x (MVP / Incubation):** Minor version bumps (`0.1.0` -> `0.2.0`) may introduce additive or breaking refinements based on early adopter feedback.
* **v1.0+:** Strict Semantic Versioning (`MAJOR.MINOR.PATCH`). Breaking changes to `cax-envelope.schema.json` require a `MAJOR` version increment.

## 5. Contributions & IP Hygiene
All contributions are licensed under **Apache 2.0** and require a **Developer Certificate of Origin (DCO)** sign-off (`git commit -s`).

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
