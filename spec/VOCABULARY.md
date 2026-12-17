<!-- Generated from cax-v0.2-vocabulary.json by spec/tools/render_vocabulary.py. Do not edit by hand. -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# CAX 0.2.0 vocabulary

Every name that a capability document or an envelope may use, and what it means. A consumer reads a provider's capability document through this dictionary. Vocabulary id: `https://specs.odpi.org/cax/v0.2/vocabulary`.

**Extensions.** A name that is not defined here MUST start with x_ (for a scope key: scope.x_). A provider SHOULD define its x_ names, and its entity types, in a vocabulary extension that its capability document links to (vocabularyExtensions). Consumers MUST NOT assume anything about an x_ name they cannot look up.

## Request hints

Names in `supportedRequestHints` and keys of `requestHandling`. *Echoed at* is the envelope field that records what was asked; The last columns say what each status means for this hint; a blank cell means the general meaning under [Hint outcomes](#hint-outcomes).

| Hint | Echoed at | Meaning | `applied` means | `partially_applied` means |
| --- | --- | --- | --- | --- |
| `perspective` | `perspective` | Which view of the graph the caller wants (see perspectives). | Entities, relationships and facets were selected and shaped for the requested perspective. | The provider mapped the requested perspective to a related one it knows; the note says which. |
| `question` | `question` | The question the context is for: a registered question ref, free text, an intent, or a mix. | The provider used the question to rank or select what it returned. | Only some parts of the question were used (for example focusEntities but not text). |
| `question.focusEntities` | `question.focusEntities` | Entities the caller cares most about; they should survive a tight budget. | Focus entities were ranked first and kept when the budget forced cuts. | Some focus entities were outside the walk and could not be kept. |
| `scope` | `scope` | Shorthand for every scope.* key. A provider that lists scope supports all defined scope keys. | Every scope key in the request was honoured. |  |
| `scope.locations` | `scope.locations` | Jurisdictions, regions or sites, such as ISO 3166 codes (EU, US-CA). | Only items relevant to those locations were returned. |  |
| `scope.timeWindow` | `scope.timeWindow` | The business period the question is about. Not the same as asOfTime, which is when the knowledge is read. | Items outside the window were left out. |  |
| `scope.businessCapabilities` | `scope.businessCapabilities` | Business capabilities or processes the question concerns. | Selection was limited to those capabilities. |  |
| `scope.organizations` | `scope.organizations` | Organizational units the question concerns. | Selection was limited to items owned by or serving those organizations. |  |
| `scope.regulatoryRegimes` | `scope.regulatoryRegimes` | Regulatory regimes in play, such as GDPR, HIPAA or SOX. | Policies and obligations for those regimes were included and others left out. |  |
| `scope.qualityFloor` | `scope.qualityFloor` | The lowest quality or certification level the caller will accept. | Items below the floor were left out and listed in the honesty manifest. |  |
| `maxHops` | `constraints.maxHops` | How far to walk from the anchor. The provider's limit is maxHopsLimit in its capability document. | The walk stopped at maxHops and continuation markers show where it stopped. | The provider capped the walk below the request; the note says at what depth. |
| `asOfTime` | `asOfTime` | Answer as the graph stood at this time. What is possible depends on temporalCompleteness. | Content and relationships are as they were at asOfTime. | Content is historical but relationships are current (as_of_content_only). |
| `budget` | `constraints.budget` | The most content the caller can take, as a ceiling in tokens, characters or bytes, measured over the canonical (JCS) form of subGraph. The size used is reported in manifest.budgetUsed. | The returned subGraph fits the ceiling in the requested unit; dropped items are listed with reason dropped_by_budget. | The provider fitted the budget but had to estimate (for example tokens without the requested tokenizer), or the anchor alone is larger than the ceiling and was returned whole; the note says which. |
| `budgetCeilingTokens` | `constraints.budgetCeilingTokens` | Deprecated alias for budget with unit tokens. | The payload was trimmed to fit and dropped items are listed with reason dropped_by_budget. |  |
| `disclosureMode` | `constraints.disclosureMode` | How the honesty manifest describes items the caller may not see (see disclosureModes). | Excluded items are described in the requested mode. |  |

## Hint outcomes

Values of `requestHandling.<hint>.status`.

| Name | Meaning |
| --- | --- |
| `applied` | The provider did what the hint asked. |
| `partially_applied` | The provider did part of it; the note says what. |
| `not_supported` | The provider cannot act on this hint. The result is as if it had not been sent. |
| `overridden_by_policy` | The provider could act on it, but policy for this caller required something else. |

## Perspectives

Well-known values of `perspective` and `supportedPerspectives`.

| Name | Meaning |
| --- | --- |
| `BusinessConsumer` | Meaning, ownership and trustworthiness: definitions, stewards, quality, caveats. Little physical detail. |
| `TechnicalBuilder` | How it is built: tables, jobs, lineage, expressions, schemas. |
| `GovernanceAuditor` | Policy, obligations, access decisions and evidence, including what was withheld and why. |
| *(others)* | Providers may define more. A provider-defined perspective SHOULD be a URI or reverse-DNS name. A provider that receives a perspective it does not know SHOULD answer for one it does know, report perspective as not_supported, and name the fallback in the note. |

## Domains

Values of `supportedDomains` and of `domain` on entities.

| Name | Meaning |
| --- | --- |
| `TechnicalAsset` | Physical things: datasets, tables, columns, files, APIs, models. |
| `SemanticMetric` | Business meaning: metrics, terms, definitions. |
| `ProvenanceLineage` | How data moves: jobs, runs, transformations. |
| `GovernancePolicy` | Rules: policies, contracts, classifications, obligations. |
| `AccountabilitySteward` | People and teams responsible: owners, stewards, approvers. |

## Relationship predicates

Values of `predicate` on relationships. Read each as *source predicate target*. `hasMeaning` and `definedBy` carry context about the context: they link any item to the term or document that says what it means.

| Name | Meaning |
| --- | --- |
| `hasMeaning` | The source's business meaning is the target, a glossary term or concept. Lets a consumer fetch the definition behind any item. |
| `definedBy` | The source is defined by the target: a standard, policy, contract or document. |
| `ownedBy` | The target (a person, team or role) is accountable for the source. |
| `governedBy` | The target policy or contract constrains how the source may be used. |
| `computedFrom` | The source (for example a metric) is calculated from the target dataset. |
| `derivedFromMetric` | The source metric is calculated from the target metric. |
| `derivedFrom` | The source dataset is built from the target dataset. |
| `materializedIn` | The source (for example a model or metric) is stored in the target dataset. |
| `producedBy` | The target job writes the source dataset. |
| `writtenBy` | Same as producedBy, seen from a dataset that a job writes to. |
| `reads` | The source job reads the target dataset. |
| `mutatedBy` | The target job changes the source in place. |
| `uses` | A general dependency that none of the other predicates describes. |
| `sameAs` | The source and target are the same real-world thing, known by different ids in different systems. MUST carry an assertion saying who decided it and how (RFC 0005). |

## Entity types

CAX does not fix entity types (Table, Metric, GlossaryTerm...). A provider SHOULD describe the types it returns in its vocabulary extension.

## Temporal completeness

Values of `temporalCompleteness`: how far back a provider can answer.

| Name | Meaning |
| --- | --- |
| `bi_temporal` | Can answer as of any past time, for content and relationships. |
| `as_of_content_only` | Keeps history of content (definitions, facets) but relationships are current. |
| `current_only` | Knows only the present. asOfTime will be reported not_supported. |

## Source tiers

Values of `sourceTier`.

| Name | Meaning |
| --- | --- |
| `Tier1_File` | Serves context from files or a simple store. Easy to run; limited history and scale. |
| `Tier2_Catalog` | Fronts an existing data catalog or semantic layer. |
| `Tier3_Aggregator` | Assembles its answers from many sources, normalizing them and, where it correlates the same item across sources, merging them (RFC 0005). |
| `Tier3_NormalizedHub` | Deprecated alias for Tier3_Aggregator. Consumers treat the two the same; providers should send Tier3_Aggregator. |

## Disclosure modes

Values of `disclosureMode` and `supportedDisclosureModes`.

| Name | Meaning |
| --- | --- |
| `verbose` | Name each excluded item and the reason. |
| `count_only` | Say how many items were excluded, but not which. |
| `opaque_filtered` | Say only that something was filtered. |

## Budget units

Values of `budget.unit` and `supportedBudgetUnits`. Size is measured over the RFC 8785 (JCS) canonical form of `subGraph`.

| Name | Meaning |
| --- | --- |
| `tokens` | Model tokens. Depends on a tokenizer; without an agreed tokenizer the provider estimates (the reference provider uses characters / 4). |
| `characters` | Unicode code points of the canonical (JCS) form. |
| `bytes` | UTF-8 bytes of the canonical (JCS) form. |

## Assertion methods

Values of `assertion.method` on relationships: how a link such as `sameAs` was decided (RFC 0005).

| Name | Meaning |
| --- | --- |
| `exact_key` | The two records share a key both systems trust, such as a registered identifier. |
| `matching_rule` | A deterministic matching rule linked them; the rule is named in assertion.rule. |
| `steward_decision` | A person accountable for the data decided they are the same. |
| `model_inference` | A statistical or machine-learned matcher proposed the link; assertion.rule names the model. Treat it as a candidate until a steward confirms it. |

## Overlap statuses

Values of `overlaps[].resolution.status`: what happened when correlated entities disagreed (RFC 0005).

| Name | Meaning |
| --- | --- |
| `resolved` | A survivorship rule chose one candidate. The entity carries that value; the others are listed so the choice can be checked. |
| `conflict` | No rule could choose. The candidates are listed and the consumer must not assume any one of them. |

## Provider vocabulary extensions

A provider links its own dictionaries from `vocabularyExtensions` in its capability document. Each one matches [cax-v0.2-vocabulary-extension.schema.json](cax-v0.2-vocabulary-extension.schema.json) and defines the provider's `x_` hints and predicates, its perspectives and entity types, and where its business glossary is.

## Profiles

Facet keys (such as ossie.metric.v1) and the upstream standard each one carries. A profile in supportedProfiles MUST be in the registry or start with x_. The list is [profiles/registry.json](../profiles/registry.json).

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
