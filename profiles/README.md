<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Domain profiles (`/profiles`)

CAX does not define its own metric, contract, lineage or policy formats. Each entity's
`facets` map carries objects from existing open standards, under a key that says which
standard and which version. `registry.json` binds every key to its upstream schema.

```mermaid
flowchart LR
    E["Entity in a CAX sub-graph"] --> F["facets"]
    F --> O["ossie.metric.v1<br/>= one Apache Ossie Metric"]
    F --> C["odcs.contract.v3 / odcs.property.v3<br/>= ODCS data contract / column"]
    F --> L["openlineage.job.v2 / openlineage.run.v2<br/>= OpenLineage Job / latest RunEvent"]
    F --> P["odrl.policy.v2<br/>= ODRL policy (named only)"]
    O -. "CT-13" .-> OS[("schemas/ossie/<br/>Ossie 0.3.0.dev0")]
    C -. "CT-13" .-> CS[("schemas/odcs/<br/>ODCS v3.2.0 snapshot")]
    L -. "CT-13" .-> LS[("schemas/openlineage/<br/>OpenLineage 2-0-2")]
```

## Profiles

| Facet key | Upstream standard | Carries | Status |
| :--- | :--- | :--- | :--- |
| `ossie.metric.v1` | [Apache Ossie (Incubating)](https://ossie.apache.org/) 0.3.0.dev0 | One Ossie `Metric` object: `name`, `expression` (`sql` or `nonportable_dialects`), optional `display_name`, `description`, `datatype`, `ai_context`, `extended_metadata`, `nonportable_extensions` | **Bound**: validated by CT-13 |
| `odcs.contract.v3` | [Bitol ODCS](https://github.com/bitol-io/open-data-contract-standard) v3.2.0 (dated snapshot 2026-10-29) | One whole ODCS data contract: `apiVersion`, `kind: DataContract`, `id`, `version`, plus `schema`, `slaProperties`, `quality` and so on. Use on a dataset. | **Bound**: validated by CT-13 |
| `odcs.property.v3` | Bitol ODCS v3.2.0 | One ODCS `SchemaProperty` (a column or field): `name`, `logicalType`, `physicalType`, `required`, `classification`, `customProperties`... Use on a column entity. | **Bound**: validated by CT-13 |
| `openlineage.job.v2` | [OpenLineage](https://openlineage.io/) 2-0-2 | One OpenLineage `Job`: `namespace`, `name`, optional job facets | **Bound**: validated by CT-13 |
| `openlineage.run.v2` | OpenLineage 2-0-2 | The job's latest OpenLineage `RunEvent`: `eventType`, `eventTime`, `run.runId`, `job`, `producer`, `schemaURL` | **Bound**: validated by CT-13 |
| `odrl.policy.v2` | [W3C ODRL 2.2](https://www.w3.org/TR/odrl-model/) | Permissions, prohibitions and constraints | Named; not yet validated |

**Bound** means the facet must validate against the pinned upstream schema, and the
conformance suite rejects an envelope whose facet does not. **Named** means the key is
reserved for that standard, but the contents are not yet checked. ODRL is the one left:
it is JSON-LD, so binding it probably needs a SHACL shape rather than a JSON Schema. That
is a good first contribution.

## Data the standard has no field for

Put it where the standard says vendor data goes. For Ossie that is
`nonportable_extensions`: for example, the demo keeps a metric's grain, dimensions and
restatement note there under `vendor_name: "WOLFPACK"`.

## Vendor extensions

A catalog, semantic layer or metadata platform that adds its own data to a profile
(identifiers, glossary links, classifications) can make that data checkable:

1. Write a JSON Schema for its `data` object and **keep it in its own repository**.
2. Register it, either in `vendorExtensions` in `registry.json` or in a registry file of
   its own (same shape) that users pass with `--vendor-registry`.
3. CT-13 then validates that vendor's entries in the profile's extension point. Entries
   from vendors with no registered schema are carried unchecked, as Ossie intends.

Where the profile's standard has a vendor list (Ossie's schema points to
`extensions/vendors.md`), register the vendor name there too. Anything that is not
vendor-specific, such as a steward or a link to a glossary term, is better proposed to
the standard itself, because other tools ignore non-portable data.

The demo registers `WOLFPACK` in
[`demo/retail/vendor-extensions.json`](../demo/retail/vendor-extensions.json) with the
schema in [`demo/retail/extensions/`](../demo/retail/extensions/).

```mermaid
flowchart LR
    F["ossie.metric.v1 facet"] --> O{"Ossie Metric schema<br/>(bound profile)"}
    F --> X["nonportable_extensions[]"]
    X -- "vendor_name registered?" --> R[("vendorExtensions<br/>registry.json or --vendor-registry")]
    R -- yes --> V{"Vendor's own schema<br/>(kept by the vendor)"}
    R -- no --> C["carried, not checked"]
    O & V --> CT["CT-13"]
```

## Adding a profile

Use a reverse-DNS or `standard.object.vN` key (for example `org.example.clinical.v1`),
add an entry to `registry.json` and, if the standard publishes a JSON Schema, vendor it
under `schemas/` and mark the entry `bound`. See [RFC 0002](../spec/rfcs/0002-profiles.md).

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
