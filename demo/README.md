<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# CAX demos and proofs of concept

This folder shows CAX working end to end, with no particular metadata product behind
it. Everything here runs on the [reference provider](../reference/python/) and a small
fictional company, so you can read each step and change it.

* **[`retail/`](retail/)**: Wolfpack Outfitters, an outdoor-gear retailer whose context
  is split across three providers, with an aggregator that merges what they hold. Its README
  describes the data.
* **[`notebook/`](notebook/)**: the same six scenes as a Jupyter notebook, with the narrative,
  the code and a diagram of each sub-graph side by side. GitHub shows it with its outputs, so
  you can [read it here](notebook/wolfpack_walkthrough.ipynb) without running anything. A
  [payloads deep dive](notebook/payloads_deep_dive.ipynb) takes the envelope and its facets apart.

## Run it in two minutes

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and Python 3.10 or later.

```bash
uv sync                                      # one-time: creates .venv with everything needed
uv run python demo/retail/run_demo.py        # all six proofs of concept, a page at a time (q to stop)
uv run python demo/retail/run_demo.py --lines 60          # longer pages (default about 40 lines)
uv run python demo/retail/run_demo.py --scene 2 --json    # one scene, with full request and response bodies
uv run python demo/retail/run_demo.py --no-pause          # straight through, no paging or pauses
uv run pytest reference/python/tests         # the same proofs as tests

uv sync --group notebook                     # the notebook version, in JupyterLab
uv run --with jupyterlab jupyter lab demo/notebook/wolfpack_walkthrough.ipynb
```

The walkthrough shows each request's arguments (identity is not one of them: it comes from
the transport) and a short summary of each response: what came back, what was left out,
where the graph continues, which request hints were not fully honoured, and who it was
built for. Add `--json` to see every body in full.

Every envelope the demo produces is checked against the JSON Schema and the conformance
invariants (`conformance/cli/cax_conform.py`), so the proofs also show that the
envelopes are conformant.

## The big picture

```mermaid
flowchart LR
    subgraph Consumer["Consumer side"]
        U["Person<br/>(Ana, Marta, Devon or Priya)"] --> A["Agent / MCP host"]
        A --> C["Federating consumer<br/>(consumer.py)"]
    end
    subgraph Sem["Metrics & Glossary provider<br/>authority: urn:wolfpack:sem:"]
        S["MCP server"] --> SP["Reference provider"] --> SF[("metrics, stewards<br/>with version history")]
    end
    subgraph Lin["Data Platform provider<br/>authority: urn:wolfpack:lin:"]
        L["MCP server"] --> LP["Reference provider"] --> LF[("datasets, jobs, policies<br/>current state only")]
    end
    POL[("Shared usage policy<br/>policies.json")]
    C -- "1. read cax://capabilities" --> S
    C -- "1. read cax://capabilities" --> L
    C -- "2. cax_get_context_subgraph" --> S
    C -- "3. follow continuation marker" --> L
    SP -. "policy hook" .-> POL
    LP -. "policy hook" .-> POL
```

The caller signs in through the transport, so each provider knows who it is compiling
for. The consumer finds providers from their capability documents, asks the one that is
authoritative for the anchor, and follows continuation markers to the other provider.
Each provider applies policy to its own items.

## What the proofs of concept cover

The proofs run from the simplest setup to the hardest:

| Level | What it means | Where it is shown |
| :--- | :--- | :--- |
| Static content | Envelopes are written ahead of time and checked, with no provider running. | `examples/` and `conformance/fixtures/` |
| Single source | One provider compiles envelopes on request for a given caller. | Proofs 1, 2, 3 and 5 |
| Multi-source (federated) | Context is spread across providers and the consumer assembles it. | Proof 4 |
| Multi-source (aggregated) | An aggregator correlates copies held under different ids, merges them and serves the result as a provider. | Proof 6 |

```mermaid
flowchart LR
    ST["Static content<br/>pre-written envelopes,<br/>schema + invariants"] --> SS["Single source<br/>one provider compiles<br/>per caller, per request"] --> FD["Multi-source (federated)<br/>consumer assembles<br/>across providers"]
    ST -.- F1["examples/, conformance/fixtures/"]
    SS -.- F2["Proofs 1, 2, 3, 5"]
    FD --> AG["Multi-source (aggregated)<br/>aggregator merges copies,<br/>reports overlaps"]
    FD -.- F3["Proof 4"]
    AG -.- F4["Proof 6"]
```

### The cast

| Caller | Roles | Location | Default perspective | Appears in scenes |
| :--- | :--- | :--- | :--- | :--- |
| Ana | FinanceAnalyst | US | BusinessConsumer | 1 (through her finance copilot), 2, 3, 4, 6 |
| Marta | FinanceAnalyst, EUDataUser | EU | BusinessConsumer | 2, 3, 5 |
| Devon | DataEngineer | US | TechnicalBuilder | 1, 3, 4 |
| Priya | PrivacyOfficer, EUDataUser | EU | GovernanceAuditor | 4 |

In scene 1 Ana asks through `agent:finance-copilot`. An agent acts for a person and never
holds more rights than that person; the envelope's `compiledFor` records both.

| Provider | Authoritative for | History |
| :--- | :--- | :--- |
| Wolfpack Metrics & Glossary (`semantic`) | `urn:wolfpack:sem:` (metrics, stewards) | Keeps every published version |
| Wolfpack Data Platform (`lineage`) | `urn:wolfpack:lin:` (datasets, jobs, policies) | Current state only |
| Wolfpack Dashboards (`bi`) | `urn:wolfpack:bi:` (dashboards and the metrics they show) | Current state only |

Scene 6 adds the **Wolfpack Context Aggregator** (`aggregator.json`), which is not
authoritative for anything. It asks the providers and merges what they say.

---

## Proof 1: Grounding plus policy

**What it proves.** When an agent asks about "Net Revenue", it gets the governed
definition: which version is current and why it changed, what it means, who owns it, and
where the data comes from. It doesn't get physical details a business reader shouldn't
see.

```mermaid
sequenceDiagram
    autonumber
    actor Ana
    participant Agent as Finance copilot
    participant Sem as Metrics & Glossary
    Note over Agent,Sem: Ana is identified by the transport, not by tool arguments
    Ana->>Agent: 30 Sep: What was Q3 net revenue?
    Agent->>Sem: cax_get_context_subgraph(net_revenue, asOfTime 30 Sep, question)
    Sem-->>Agent: v1 (includes gift-card breakage)
    Note over Sem: Finance restates the metric<br/>(recorded 15 Oct, effective 1 Jul)
    Ana->>Agent: Today: the same question
    Agent->>Sem: cax_get_context_subgraph(net_revenue, question)
    Sem->>Sem: pick current version (v2)<br/>check policy, walk 2 hops<br/>strip connection details for BusinessConsumer
    Sem-->>Agent: v2 + restatement reason and date,<br/>glossary term (hasMeaning), owner,<br/>marker to finance.revenue_daily,<br/>compiledFor = Ana via copilot
    Agent-->>Ana: Answer on v2, noting the restatement
```

**Why plain MCP isn't enough.** A catalog tool can return a description. It doesn't say
which version an answer came from, whether a definition was restated, or what the caller
may see.

**Run it.** This is scene 1 in `run_demo.py`.

**What to look for.**
* Each request is shown as the MCP `tools/call` an agent sends, with the defaults the
  provider fills in (here, perspective from Ana's role, `maxHops` 2, `asOfTime` now).
* Each response is summarised under the envelope's own field names: `subGraph`,
  `manifest`, `continuationMarkers`, `requestHandling`, `compiledFor`, `perspective`,
  `asOfTime` and `fingerprint`.
* The same question gets **v1** on 30 September and **v2** today, and each response
  records the version used. A table puts the two side by side:
```text
                        30 September (v1)                       Today (v2)
  Ossie expression.sql  ... + SUM(giftcard_breakage)            SUM(gross_sales) - SUM(returns) - SUM(discounts)
  restatement           none                                    Gift-card breakage reclassified to other income,
                                                                effective 2026-07-01 (Ossie vendor extension WOLFPACK)
```
* The `ossie.metric.v1` facet is a real [Apache Ossie](https://ossie.apache.org/) Metric
  object, checked against Ossie's own schema (see [profiles](../profiles/)). The
  restatement travels in its `nonportable_extensions`, under the `WOLFPACK` vendor
  extension registered in [vendor-extensions.json](retail/vendor-extensions.json).
  `ai_context` tells the agent to quote v2 unless it is reproducing an old report.
* The metric links to its glossary term with `hasMeaning`, and to its owner with `ownedBy`.
* The physical table belongs to another provider, so the envelope points to it with a
  continuation marker rather than guessing.
* `compiledFor` records that the envelope was compiled for Ana, through her copilot. It
  holds identity only, never a token.
* The question comes back as `requestHandling.question: not_supported`, because this
  provider returns the anchor's neighbourhood whatever the question. Scene 5 covers
  request handling.
* For a `BusinessConsumer`, connection strings and raw SQL are removed. Devon, as a
  `TechnicalBuilder`, sees them.

**Tests.** `test_scene1_grounding` and `test_scene1_business_reader_never_sees_connection_strings`.

---

## Proof 2: Different callers, honest exclusions

**What it proves.** The same request returns what each caller may see. Each envelope
says what was left out, in as much detail as policy allows. A protected item never
leaks through an error message.

```mermaid
flowchart TD
    R["Same request:<br/>anchor sales.orders_eu, 1 hop"] --> N["Neighbour crm.customers_eu<br/>governed by EU personal-data policy"]
    N --> D{"Caller has EUDataUser<br/>and is in the EU?"}
    D -- "Marta: yes" --> IN["Included in the sub-graph"]
    D -- "Ana: no" --> EX["Excluded before ranking or budgeting"]
    EX --> M{"disclosureMode"}
    M -- verbose --> V["manifest names it:<br/>excluded_by_policy, id"]
    M -- count_only --> CO["manifest says: 1 item<br/>excluded_by_policy"]
    M -- opaque_filtered --> OP["manifest says nothing"]
```

**Run it.** This is scene 2.

**What to look for.**
```text
user:ana    sees ['build_revenue_daily']; excluded: [{'id': '...crm.customers_eu', 'reason': 'excluded_by_policy', ...}]
user:marta  sees ['crm.customers_eu', 'build_revenue_daily']; excluded: []
user:ana    under count_only: excluded = [{'reason': 'excluded_by_policy', 'disclosure': 'count_only', 'count': 1}]
user:ana    under opaque_filtered: excluded = []
user:ana    asking for eu_customer_lifetime_value: not found (same answer either way)
user:ana    asking for no_such_metric: not found (same answer either way)
```
* The EU personal-data policy allows Marta and blocks Ana. Ana is told that something
  was excluded and why, so her agent doesn't treat the gap as "nothing there".
* There are three disclosure modes:
  * `verbose` names the excluded item.
  * `count_only` gives only a count.
  * `opaque_filtered` says nothing, for cases where even the count is sensitive.
* The policy check comes first. A protected item is never counted, ranked, budgeted or
  pointed to by a marker.
* Asking for a protected anchor returns the same answer as asking for one that doesn't
  exist.

**Tests.** `test_scene2_*`.

---

## Proof 3: As-of replay, caching, fingerprints and budgets

**What it proves.** What an agent was told can be replayed exactly, even after a
definition changed. Caching is safe because callers with different rights never share a cached
answer, and a fingerprint shows when two answers carry the same content. A budget names
its unit and the envelope says how much it used. A source that can't replay says so.

```mermaid
sequenceDiagram
    autonumber
    participant Agent
    participant Cache as Provider cache
    participant Sem as Metrics & Glossary
    participant Lin as Data Platform
    Agent->>Sem: net_revenue, asOf 2026-09-30
    Sem->>Cache: key = request + caller roles + location
    Cache-->>Sem: miss
    Sem-->>Agent: v1 (includes gift-card breakage)
    Agent->>Sem: same request again
    Sem->>Cache: same key
    Cache-->>Agent: hit: identical envelope (replay)
    Note over Agent,Sem: Marta gets her own cache entry,<br/>but the same fingerprint: same content
    Agent->>Lin: revenue_daily, asOf 2026-09-30
    Lin-->>Agent: current state, with requestHandling.asOfTime = not_supported
```

**Run it.** This is scene 3.

**What to look for.**
```text
Ana, repeated:        served from cache yes, identical response yes
Marta, same request:  served from cache no (her rights differ, so she gets her own entry)
Same content for both? fingerprint 58aed54362b3… vs 58aed54362b3… → yes
manifest.budgetUsed   1593 of 1800 characters (exact)
requestHandling       asOfTime not_supported
```
* Scene 1 showed that asking as of 30 Sep returns v1. Here Ana replays that answer.
  Repeating a request is a cache hit and returns an identical envelope, so the answer
  replays deterministically.
* The cache key includes the caller's roles and location. Ana and Marta never share a
  cached entry.
* Ana and Marta get the same **fingerprint** for the same 30 Sep answer: SHA-256 over the
  RFC 8785 canonical form of `subGraph` and `manifest`. It identifies content, not the
  caller or the time ([RFC 0004](../spec/rfcs/0004-budget-and-fingerprint.md)).
* Devon asks with `budget: {ceiling: 1800, unit: characters}`. The envelope reports
  `manifest.budgetUsed` (1,593 characters, exact) and lists the two items it dropped with
  reason `dropped_by_budget`.
* The lineage provider keeps only current state. It reports `asOfTime` as
  `not_supported` and answers as of now, so the consumer knows the answer isn't a
  replay.

**Tests.** `test_scene3_*` and `reference/python/tests/test_budget_fingerprint.py`.

---

## Proof 4: Federation across two providers

**What it proves.** Context that lives in two systems can be assembled into one picture.
Each provider stays authoritative for its own items and applies its own policy.

```mermaid
sequenceDiagram
    autonumber
    actor Devon
    participant C as Federating consumer
    participant Sem as Metrics & Glossary
    participant Lin as Data Platform
    Devon->>C: Where does Net Revenue come from?
    C->>Sem: cax_get_context_subgraph(net_revenue)
    Sem-->>C: metric, Gross Margin, steward<br/>+ marker: revenue_daily (external_authority)
    C->>Lin: cax_continue_subgraph(marker.resolutionUri)
    Note over Lin: Lin applies its own policy for Devon
    Lin-->>C: revenue_daily, build_revenue_daily job,<br/>orders_us, orders_eu (verifiedByLineage)
    C-->>Devon: one assembled graph, two envelopes kept for provenance
```

```mermaid
flowchart LR
    subgraph Sem["Metrics & Glossary"]
        GM["Gross Margin %"] -- derivedFromMetric --> NR["Net Revenue"]
        NR -- ownedBy --> FC["Finance Controller"]
    end
    subgraph Lin["Data Platform"]
        RD["finance.revenue_daily"] -- producedBy --> J["build_revenue_daily"]
        J -- reads --> OU["sales.orders_us"]
        J -- reads --> OE["sales.orders_eu"]
    end
    NR -- "computedFrom (declared)<br/>continuation marker" --> RD
```

**Why it matters.** Most organisations hold definitions in one place and lineage in
another. A protocol that assumes one source fails at the first real deployment.

**Run it.** This is scene 4. Devon traces Net Revenue to its source tables. Priya, the
privacy officer, then audits EU Customer Lifetime Value, which is built from EU personal
data; the same request from Ana finds nothing.

**What to look for.**
```text
2 envelopes, one from each provider
  net_revenue -computedFrom-> finance.revenue_daily [declaredDependency]
  finance.revenue_daily -producedBy-> build_revenue_daily [verifiedByLineage]
  build_revenue_daily -reads-> sales.orders_us [verifiedByLineage]
  build_revenue_daily -reads-> sales.orders_eu [verifiedByLineage]
```
* The semantic provider stops where its authority ends and emits a marker with
  `reasonTruncated: external_authority`. The marker's `resolutionUri` names the lineage
  provider.
* The consumer (`reference/python/cax_reference/consumer.py`) follows the marker and
  merges the graphs. It keeps both envelopes, so each source's manifest and request
  handling stay visible.
* Edge verification shows how far to trust each link: the metric-to-table link is
  *declared*, while the pipeline links are *verified by lineage*.
* Policy is applied by the provider that owns the item. Priya's EU clearance opens both
  halves of EU Customer Lifetime Value's graph, down to `crm.customers_eu` and the policy
  that governs it. Ana is refused at the metric itself, with the same answer as a metric
  that does not exist.

**Tests.** `test_scene4_*`.

---

## Proof 5: Discovery over MCP

**What it proves.** A consumer that has never seen a provider can learn what it can do,
understand every term it uses, route an item to it, and tell which parts of a request it
honoured. Everything in this scene goes over MCP.

```mermaid
sequenceDiagram
    autonumber
    participant C as Consumer
    participant Sem as Metrics & Glossary
    participant Lin as Data Platform
    participant V as CAX vocabulary + schema
    C->>Sem: read cax://capabilities
    Sem-->>C: capability document
    C->>Lin: read cax://capabilities
    Lin-->>C: capability document
    C->>V: check each document against the schema,<br/>look up every name in the vocabulary
    Note over C: route revenue_daily to Data Platform<br/>by authority urn:wolfpack:lin:
    C->>Lin: cax_get_context_subgraph(revenue_daily,<br/>perspective ClinicalReviewer, question, scope)
    Lin-->>C: envelope + requestHandling:<br/>perspective not_supported (fell back),<br/>scope.locations applied, scope.organizations not_supported,<br/>question not_supported
```

**Run it.** This is scene 5.

**What to look for.**
* **Where the document comes from.** Each provider is responsible for publishing its own
  capability document. Over MCP it is the `cax://capabilities` resource; in A2A it is the
  `params` of the CAX extension in the Agent Card. The consumer reads it over the same
  connection it will call tools on. See [RFC 0003](../spec/rfcs/0003-capability-document.md).
* **How to read it.** The document has a schema
  ([cax-v0.2-capabilities.schema.json](../spec/cax-v0.2-capabilities.schema.json)) and
  every name in its lists is defined in the CAX vocabulary
  ([VOCABULARY.md](../spec/VOCABULARY.md)): request hints, perspectives, domains,
  temporal completeness, source tiers, disclosure modes. Profile keys come from
  [profiles/registry.json](../profiles/registry.json). A name that is not defined must
  start with `x_`, so a consumer can always tell a standard term from an extension. The
  scene prints each hint with its meaning from the vocabulary.

```mermaid
flowchart LR
    D["Capability document<br/>(published by the provider)"] --> S["Schema<br/>shape and closed lists"]
    D --> V["Vocabulary<br/>what each name means"]
    D --> R["Profile registry<br/>which standard each facet carries"]
    S & V & R --> C{"Consumer decides:<br/>call it? with which hints?"}
```

* **Context about the context.** The Metrics provider's document links to its own
  dictionary (`vocabularyExtensions` → `cax://vocabulary`): its entity types and where its
  business glossary is. Metrics point to their glossary term with the standard
  `hasMeaning` predicate (scene 1 shows Net Revenue's).
* **Routing.** The consumer routes each anchor by the `authority.idPrefixes` in the
  documents, so no CAX-specific registry is needed.
* **Which parts of the request were honoured.** Each hint comes back with a status, so
  the agent knows what it actually got (scene 3 shows the same for `asOfTime`):
  ```json
  "perspective":         { "status": "not_supported", "requested": "urn:example:perspective:ClinicalReviewer",
                           "note": "Unknown perspective; fell back to BusinessConsumer." },
  "scope.locations":     { "status": "applied" },
  "scope.organizations": { "status": "not_supported" },
  "question":            { "status": "not_supported",
                           "note": "This source returns the anchor's neighbourhood regardless of the question." }
  ```
* A provider can't claim to have applied a hint it doesn't declare (CT-11), and can't use
  a name outside the vocabulary unless it starts with `x_` (CT-14).

**Tests.** `test_scene5_*` and `reference/python/tests/test_discovery.py`.

---

## Proof 6: Two names for one metric

**What it proves.** The same thing is often held by several systems under different ids,
and the copies drift. An aggregator can link the copies, say who decided they are the
same, keep the governed values, and report each disagreement and how it was settled. CAX
carries the outcome; how matching is done stays outside the protocol
([RFC 0005](../spec/rfcs/0005-identity-and-overlap.md)).

```mermaid
sequenceDiagram
    autonumber
    actor Ana
    participant H as Context Aggregator
    participant Sem as Metrics & Glossary
    participant BI as Dashboards (BI)
    Ana->>H: cax_get_context_subgraph(bi:metric:net_rev)
    Note over H: identity map: net_rev sameAs net_revenue<br/>(steward decision DQ-142)
    H->>Sem: net_revenue, as Ana
    Sem-->>H: governed metric (v2, restated)
    H->>BI: net_rev, as Ana
    BI-->>H: dashboard copy (pre-restatement formula)
    Note over H: survivorship rules: Metrics & Glossary<br/>wins description and formula
    H-->>Ana: survivor + alternateIds, sameAs + assertion,<br/>overlaps (2 resolved, 1 conflict), sources
```

```mermaid
flowchart LR
    NR["Net Revenue<br/>urn:wolfpack:sem:metric:net_revenue<br/>alternateIds: bi:metric:net_rev"]
    NB["Net Rev<br/>urn:wolfpack:bi:metric:net_rev"]
    D["Executive revenue dashboard"] -- uses --> NB
    NR -- "sameAs<br/>assertedBy finance_controller<br/>method steward_decision" --> NB
    O[["overlaps<br/>description: resolved (semantic)<br/>expression.sql: resolved (semantic)<br/>display_name: conflict, left out"]] -.- NR
```

**Why it matters.** Without this, an agent that finds the dashboard's `Net Rev` quotes the
formula from before the restatement, with nothing to say that a governed definition
exists. With it, the agent gets the governed definition whichever id it held, sees the
stale formula listed as the losing candidate, and is told where no rule could decide.

**Run it.** This is scene 6. Ana asks the BI provider about `Net Rev` directly, then asks
the aggregator with the same id, then with the governed id.

**What to look for.**
* **`alternateIds`** on the surviving entity list the other ids it is known by.
* **`sameAs`** links the survivor to the dashboard's item, with an `assertion`: who
  decided (`assertedBy`), how (`method`, from the vocabulary's `assertionMethods`), the
  decision record and when.
* **`overlaps`** list each attribute where the copies disagree:
  ```text
  /description                            resolved  survivorFrom metric:net_revenue
  /facets/ossie.metric.v1/expression/sql  resolved  survivorFrom metric:net_revenue
  /facets/ossie.metric.v1/display_name    conflict  (left out of the entity)
  ```
* The aggregator publishes its own capability document: `sourceTier: Tier3_Aggregator`,
  an `aggregates` list naming its providers, and no more history or hints than its weakest
  source (`current_only`, because the dashboards keep no history).
* **`sources`** cite both provider envelopes by fingerprint, and the aggregator reports
  `sourceTier: Tier3_Aggregator`.
* Both ids give the same fingerprint, so the answer does not depend on which id the
  agent held.
* The aggregator asks each provider **as Ana**. EU Customer Lifetime Value, which the Metrics
  provider hides from her, is not found through the aggregator either.
* CT-17 checks all of this: `sameAs` without an assertion, a survivor whose value the
  entity does not carry, or a conflict that still shows a value, all fail.

**Tests.** `reference/python/tests/test_aggregator.py`.

---

## Use the demo from an MCP host

Each provider runs as an MCP server over stdio. Over stdio the caller's identity comes
from the server's environment. Over HTTP it would come from MCP authorization.

```json
{
  "mcpServers": {
    "wolfpack-semantic": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/context-advisory-exchange", "cax-reference-mcp", "semantic"],
      "env": { "CAX_PRINCIPAL": "user:ana" }
    },
    "wolfpack-lineage": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/context-advisory-exchange", "cax-reference-mcp", "lineage"],
      "env": { "CAX_PRINCIPAL": "user:ana" }
    },
    "wolfpack-bi": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/context-advisory-exchange", "cax-reference-mcp", "bi"],
      "env": { "CAX_PRINCIPAL": "user:ana" }
    },
    "wolfpack-aggregator": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/context-advisory-exchange", "cax-reference-mcp", "aggregator"],
      "env": { "CAX_PRINCIPAL": "user:ana" }
    }
  }
}
```

Then ask the agent something like *"What is Net Revenue, who owns it, and which tables
feed it?"* It should call `cax_get_context_subgraph` on the semantic server, then
`cax_continue_subgraph` on the lineage server with the marker's URI. To see Proof 2
from the agent's side, switch `CAX_PRINCIPAL` to `user:marta`.

To see Proof 6 from the agent's side, ask *"What is Net Rev on the executive dashboard?"*
with `wolfpack-aggregator` connected. It answers with governed Net Revenue, the overlaps
and both sources. The aggregator has no `cax_continue_subgraph`: the markers it returns
point at the providers that own the next items.

## Not shown yet

The following would make good contributions (see the reference README):

* The return path: an OpenLineage run event recording which context an answer used.
* HTTP transport with OAuth 2.1.
* An A2A binding.
* Adapters for real metadata sources.
* Question-aware ranking.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
