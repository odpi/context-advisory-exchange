<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# RFC 0002: Profiles bind facets to upstream schemas

* **Status:** Proposed (CAX 0.2.x; additive)
* **Depends on:** RFC 0001

## Problem

CAX's promise is that it reuses existing standards instead of inventing its own: metrics
in Apache Ossie, contracts in ODCS, lineage in OpenLineage, policy in ODRL. In 0.2.0 that
promise was only a naming convention. A facet called `ossie.metric.v1` could hold any JSON,
and the fixtures and demo used invented fields (`formula`, `grain`, `dimensions`) that are
not Ossie. Nothing checked them.

## Proposal

1. **A profile registry** (`profiles/registry.json`) lists every facet key with its
   upstream standard, upstream version (and commit, for unreleased versions), the schema
   file and the definition inside it, and a status:
   * `bound`: the facet MUST validate against that schema definition.
   * `named`: the key is reserved for that standard; contents are not yet validated.
2. **Vendored schemas.** Bound schemas are copied unmodified into `profiles/schemas/`,
   with attribution in NOTICE, so validation is reproducible offline and pinned to a
   version. Moving to a new upstream version is a new file plus a registry update.
3. **`ossie.metric.v1` is bound** to Ossie 0.3.0.dev0 `#/$defs/Metric`. The facet is exactly
   one Ossie Metric object. Data Ossie has no field for goes in Ossie's own
   `nonportable_extensions`, not in new top-level keys.
4. **Conformance CT-13** validates every bound facet in an envelope. Negative fixture:
   `invalid/invalid_profile_facet_ossie.json`.

```json
"facets": {
  "ossie.metric.v1": {
    "name": "net_revenue",
    "display_name": "Net Revenue",
    "expression": { "sql": "SUM(gross_sales) - SUM(returns) - SUM(discounts)" },
    "datatype": "Decimal",
    "ai_context": { "instructions": "Use for reported revenue. Figures before 2026-10-15 were restated." },
    "nonportable_extensions": [
      { "vendor_name": "WOLFPACK", "data": { "grain": "day", "restatement": { "effective": "2026-07-01" } } }
    ]
  }
}
```

## Vendor extensions

Standards leave room for vendor data (Ossie: `nonportable_extensions`, each entry a
`vendor_name` and a free-form `data` object). A metadata platform acting as a CAX provider
will want to put its own identifiers, glossary links and classifications there, and
consumers that know the vendor will want to trust the shape.

1. A bound profile entry may declare its **extension point**
   (`{"array": "nonportable_extensions", "vendorKey": "vendor_name", "dataKey": "data"}`).
2. A vendor registers a schema for its `data` under `vendorExtensions`, in
   `profiles/registry.json` or in a registry file of its own (`--vendor-registry`). The
   schema lives with the vendor, not in this repository, so CAX stays neutral.
3. **CT-13** validates registered vendors' data. Unregistered vendors' data is carried and
   not checked, as the standard intends.
4. Generic data (a steward, a link to a glossary term) belongs upstream in the standard,
   or in a CAX relationship (see RFC 0003's `hasMeaning`), not in vendor data.

The demo registers `WOLFPACK` (`demo/retail/vendor-extensions.json`) and a test shows
that a bad `grain` is rejected while another vendor's data passes through.

## Why keep the key `ossie.metric.v1`

The `v1` is the version of the CAX profile, not of Ossie. The registry records which Ossie
version profile v1 carries. If Ossie makes a breaking change, CAX publishes
`ossie.metric.v2` bound to the new schema, and providers can send both during a migration.

## Not in this RFC

* Binding ODRL. It is JSON-LD and may need a SHACL check instead of a JSON Schema.

## Addendum: ODCS and OpenLineage bound

Bound the same way, after this RFC was accepted:

* `odcs.contract.v3`: a whole ODCS v3.2.0 data contract (dated snapshot 2026-10-29), used
  on datasets. `odcs.property.v3`: one ODCS `SchemaProperty`, used on column entities.
* `openlineage.job.v2`: an OpenLineage 2-0-2 `Job`. `openlineage.run.v2`: the job's
  latest `RunEvent`. Run state was split out because OpenLineage keeps it on the event,
  not on the job.
* Validators follow each schema's own `$schema` draft (ODCS uses 2019-09) and check
  formats. The fixtures, example and demo data were migrated, and there is a new negative
  fixture `invalid/invalid_profile_facet_odcs.json`.
* Whether a facet may carry a whole Ossie semantic model rather than one metric.
* Advertising profile versions in the capability document (RFC 0003).

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
