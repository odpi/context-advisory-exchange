<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Worked Examples & Reference Clients (`/examples`)

This directory contains schema-validated CAX v0.2.0 payloads and runnable client examples demonstrating how perspectives, verification states, and continuation markers work in practice.

## Contents
* **`metric_trust_arr_audit.json`** — Worked `BusinessConsumer` sub-graph answering *"Why does Finance Q3 ARR differ from Sales Bookings?"*. Links an Apache Ossie metric anchor (`urn:cax:metric:fin:arr`) to a Snowflake physical column (an ODCS property, `odcs.property.v3`), an Airflow/OpenLineage job (`openlineage.job.v2` with its latest run in `openlineage.run.v2`), a Financial Steward, an `unverifiedException` alert flagging a rogue SQL bypass, and a `ProxyContinuationMarker` for upstream CRM data.
* **`arr_aggregated_finance_crm.json`** — What an aggregator returns (RFC 0005) when the finance semantic layer and the CRM both hold an ARR metric under different ids. The governed metric survives, with the CRM's id in `alternateIds` and a `sameAs` link asserted by a matching rule. Its `overlaps` show the formula resolved by authority, the classification resolved by "most restrictive wins", and the display name left as a conflict. `sources` cite both provider envelopes. The Wolfpack demo's scene 6 produces another one, kept as [`conformance/fixtures/valid/ct17_identity_and_overlap.json`](../conformance/fixtures/valid/ct17_identity_and_overlap.json).
* **[`go-client/`](go-client/README.md)** — Runnable Go CLI example implementing `cax.ContextClient` to load, validate, filter, and inspect CAX envelopes.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
