<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Wolfpack Outfitters: a CAX demo

Wolfpack Outfitters is a made-up outdoor-gear retailer selling in the US and the EU. Its
context lives with three providers that do not share a database:

| Provider | Holds | Can answer as of a past date? |
| :--- | :--- | :--- |
| **Metrics & Glossary** (`providers/semantic`) | Metric definitions with their published versions, stewards | Yes |
| **Data Platform** (`providers/lineage`) | Datasets, pipeline jobs, usage policies | No, current state only |
| **Dashboards** (`providers/bi`) | Dashboards and the metrics they show, copied from Metrics & Glossary | No, current state only |

Four people call them (`principals.json`): Ana (US finance analyst), Marta (EU finance
analyst, cleared for EU personal data), Devon (data engineer) and Priya (privacy officer).
One usage policy (`policies.json`) guards EU personal data. In Q3, Finance restated Net
Revenue to exclude gift-card breakage. The BI team's copy, `Net Rev`, was never updated.

The **Context Aggregator** (`aggregator.json`) assembles what the providers hold. A steward has decided that `Net
Rev` is the same metric as Net Revenue, and survivorship rules say Metrics & Glossary wins
on definitions and formulas. The aggregator serves the merged result as a CAX provider.

## What is in the data

```mermaid
flowchart LR
    subgraph Sem["Metrics & Glossary (urn:wolfpack:sem:)"]
        GM["Gross Margin %"] -- derivedFromMetric --> NR["Net Revenue<br/>v1 Jan, v2 Oct (restated)"]
        NR -- ownedBy --> FC["Finance Controller"]
        GM -- ownedBy --> FC
        RR["Return Rate"]
        CLV["EU Customer Lifetime Value<br/>personal, EU"] -- ownedBy --> PO["Privacy Office"]
    end
    subgraph Lin["Data Platform (urn:wolfpack:lin:)"]
        RD["finance.revenue_daily"] -- "producedBy ✔" --> J["build_revenue_daily"]
        J -- "reads ✔" --> OU["sales.orders_us (US)"]
        J -- "reads ✔" --> OE["sales.orders_eu (EU, GDPR)"]
        RT["returns.returns"] -- "derivedFrom ⚠ unverified" --> OU
        CU["crm.customers_eu<br/>personal, EU, GDPR"] -- "derivedFrom ✔" --> OE
        CU -- governedBy --> P["EU personal data policy"]
    end
    subgraph BI["Dashboards (urn:wolfpack:bi:)"]
        DB["Executive revenue dashboard"] -- uses --> NB["Net Rev<br/>pre-restatement formula"]
        NB -- ownedBy --> AT["Analytics team"]
    end
    NR -. computedFrom .-> RD
    NR <-. "sameAs (aggregator, steward decision)" .-> NB
    RR -. computedFrom .-> RT
    CLV -. computedFrom .-> CU
```

Solid arrows stay inside one provider. Dotted arrows cross between providers, so a
provider returns them as continuation markers. The `sameAs` link is not held by any
provider: the aggregator adds it from its identity map. ✔ marks an edge verified by lineage, and
⚠ marks a declared edge that lineage hasn't confirmed.

## The six scenes

| Scene | Question it answers | Shown by |
| :--- | :--- | :--- |
| 1. Grounding plus policy | Does the agent get the current definition, its owner, and no physical details it should not see? | Net Revenue v2 with its restatement note; connection strings removed for business readers |
| 2. Different callers, honest exclusions | Do two people asking the same thing get what each may see, and are they told what was left out? | Ana and Marta on EU orders; verbose, count-only and opaque disclosure; a protected anchor answers exactly like a missing one |
| 3. As-of replay and caching | Can we reproduce what an agent was told before the restatement? Is caching safe? | Net Revenue as of 30 Sep (v1) and now (v2); a repeat request is a cache hit; callers with different rights never share a cache entry; the current-only provider says it cannot replay |
| 4. Federation | Can context spread across providers be assembled? | Net Revenue (semantic) followed across a continuation marker into its pipeline and source tables (lineage) |
| 5. Discovery and fallback | How does a consumer find the right provider, and what happens when a provider cannot honour part of a request? | Routing by each provider's capability document; an unknown perspective, a question and an unsupported scope key reported in `requestHandling` |
| 6. Two names for one metric | When two systems hold copies of one thing under different ids, which one does the agent get, and is it told where they disagree? | The aggregator returns governed Net Revenue for the dashboard's `Net Rev`, with `alternateIds`, an asserted `sameAs`, overlaps (formula resolved, display name in conflict) and both sources |

See [the demo guide](../README.md) for a walk through each proof of concept. Run the walkthrough with `uv run python demo/retail/run_demo.py`. The same scenes are tests in
`reference/python/tests/test_scenes.py` and `test_aggregator.py`, and every envelope they produce must pass the
schema and the conformance invariants.

## Files

* `federation.json`: which provider is authoritative for which identifiers, and its endpoint.
* `aggregator.json`: the Context Aggregator's identity map (correlations with their assertion),
  which attributes it compares, and its survivorship rules.
* `principals.json`: the callers. In a real deployment these come from transport authentication.
* `policies.json`: the shared, machine-checkable form of the usage policy.
* `providers/<id>/provider.json`: the provider's capability declaration.
* `providers/<id>/entities.json`, `relationships.json`: its data.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
