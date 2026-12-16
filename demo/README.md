# CXP demos and proofs of concept

This folder shows CXP working end to end, with no particular metadata product behind
it. Everything here runs on the [reference provider](../reference/python/) and a small
fictional company, so you can read each step and change it.

* **[`retail/`](retail/)**: Wolfpack Outfitters, an outdoor-gear retailer whose context
  is split across two providers. Its README describes the data.

## Run it in two minutes

```bash
pip install pydantic jsonschema pytest "mcp>=2,<3"
python3 demo/retail/run_demo.py              # walk through all five proofs of concept
python3 -m pytest -q reference/python/tests  # the same proofs as tests
```

Every envelope the demo produces is checked against the JSON Schema and the conformance
invariants (`conformance/cli/cxp_conform.py`), so the proofs also show that the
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
    C -- "1. read cxp://capabilities" --> S
    C -- "1. read cxp://capabilities" --> L
    C -- "2. cxp_get_context_subgraph" --> S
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

```mermaid
flowchart LR
    ST["Static content<br/>pre-written envelopes,<br/>schema + invariants"] --> SS["Single source<br/>one provider compiles<br/>per caller, per request"] --> FD["Multi-source (federated)<br/>consumer assembles<br/>across providers"]
    ST -.- F1["examples/, conformance/fixtures/"]
    SS -.- F2["Proofs 1, 2, 3, 5"]
    FD -.- F3["Proof 4"]
```

### The cast

| Caller | Roles | Location | Default perspective |
| :--- | :--- | :--- | :--- |
| Ana | FinanceAnalyst | US | BusinessConsumer |
| Marta | FinanceAnalyst, EUDataUser | EU | BusinessConsumer |
| Devon | DataEngineer | US | TechnicalBuilder |
| Priya | PrivacyOfficer, EUDataUser | EU | GovernanceAuditor |

| Provider | Authoritative for | History |
| :--- | :--- | :--- |
| Wolfpack Metrics & Glossary (`semantic`) | `urn:wolfpack:sem:` (metrics, stewards) | Keeps every published version |
| Wolfpack Data Platform (`lineage`) | `urn:wolfpack:lin:` (datasets, jobs, policies) | Current state only |

---

## Proof 1: Grounding plus policy

**What it proves.** When an agent asks about "Net Revenue", it gets the governed
definition, the current version and why it changed, who owns it, and where the data
comes from. It doesn't get physical details a business reader shouldn't see.

```mermaid
sequenceDiagram
    autonumber
    actor Ana
    participant Agent as Finance copilot
    participant Sem as Metrics & Glossary
    Ana->>Agent: What is Net Revenue?
    Note over Agent,Sem: Ana is identified by the transport, not by tool arguments
    Agent->>Sem: cxp_get_context_subgraph(net_revenue)
    Sem->>Sem: pick current version (v2)<br/>check policy, walk 2 hops<br/>strip connection details for BusinessConsumer
    Sem-->>Agent: envelope: v2 definition + restatement note,<br/>Gross Margin, Finance Controller,<br/>marker to finance.revenue_daily (lineage provider),<br/>compiledFor = Ana via copilot
    Agent-->>Ana: Answer citing the governed definition and its owner
```

**Why plain MCP isn't enough.** A catalog tool can return a description. It doesn't say
which version is current, whether a definition was restated, or what the caller may see.

**Run it.** This is scene 1 in `run_demo.py`.

**What to look for.**
```text
formula:    SUM(gross_sales) - SUM(returns) - SUM(discounts)
ai_context: Use for reported revenue. Figures before 2026-10-15 were restated; quote v2 ...
neighbours: ['Gross Margin %', 'Finance Controller']
marker:     urn:wolfpack:lin:dataset:finance.revenue_daily -> cxp://lineage.wolfpack.example/... (external_authority)
compiledFor: {'principal': 'user:ana', 'actor': 'agent:finance-copilot', ...}
```
* The definition is v2, after the restatement, and `ai_context` tells the agent how to
  use it.
* The physical table belongs to another provider, so the envelope points to it with a
  continuation marker rather than guessing.
* `compiledFor` records that the envelope was compiled for Ana, through her copilot. It
  holds identity only, never a token.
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

## Proof 3: As-of replay and caching

**What it proves.** You can reproduce what an agent was told before a definition
changed. Caching is safe because callers with different rights never share a cached
answer. A source that can't replay says so.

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
    Agent->>Sem: net_revenue, now
    Sem-->>Agent: v2 (restated)
    Agent->>Lin: revenue_daily, asOf 2026-09-30
    Lin-->>Agent: current state, with requestHandling.asOfTime = not_supported
```

**Run it.** This is scene 3.

**What to look for.**
```text
as of 2026-09-30T00:00:00Z   v1: SUM(gross_sales) - SUM(returns) - SUM(discounts) + SUM(giftcard_breakage)
as of now                    v2: SUM(gross_sales) - SUM(returns) - SUM(discounts)
semantic cache: 1 hit(s), 5 miss(es)
lineage provider on asOfTime: {'status': 'not_supported', 'requested': '2026-09-30T00:00:00Z', ...}
```
* Asking as of 30 Sep returns v1, the definition in force before the Q3 restatement.
  The manifest records the version used.
* Repeating a request is a cache hit and returns an identical envelope, so the answer
  replays deterministically.
* The cache key includes the caller's roles and location. Ana and Marta never share a
  cached entry.
* The lineage provider keeps only current state. It reports `asOfTime` as
  `not_supported` and answers as of now, so the consumer knows the answer isn't a
  replay.

**Tests.** `test_scene3_*`.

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
    C->>Sem: cxp_get_context_subgraph(net_revenue)
    Sem-->>C: metric, Gross Margin, steward<br/>+ marker: revenue_daily (external_authority)
    C->>Lin: cxp_continue_subgraph(marker.resolutionUri)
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

**Run it.** This is scene 4.

**What to look for.**
```text
2 envelopes from ['Tier1_File', 'Tier2_Catalog']
  net_revenue -computedFrom-> finance.revenue_daily [declaredDependency]
  finance.revenue_daily -producedBy-> build_revenue_daily [verifiedByLineage]
  build_revenue_daily -reads-> sales.orders_us [verifiedByLineage]
  build_revenue_daily -reads-> sales.orders_eu [verifiedByLineage]
```
* The semantic provider stops where its authority ends and emits a marker with
  `reasonTruncated: external_authority`. The marker's `resolutionUri` names the lineage
  provider.
* The consumer (`reference/python/cxp_reference/consumer.py`) follows the marker and
  merges the graphs. It keeps both envelopes, so each source's manifest and request
  handling stay visible.
* Edge verification shows how far to trust each link: the metric-to-table link is
  *declared*, while the pipeline links are *verified by lineage*.
* Policy is applied by the provider that owns the item. Priya following EU Customer
  Lifetime Value into `crm.customers_eu` is allowed by the lineage provider. Ana would
  be refused there.

**Tests.** `test_scene4_*`.

---

## Proof 5: Discovery and fallback

**What it proves.** A consumer can find the right provider for an item, and can tell
which parts of its request a provider honoured.

```mermaid
sequenceDiagram
    autonumber
    participant C as Consumer
    participant Sem as Metrics & Glossary
    participant Lin as Data Platform
    C->>Sem: read cxp://capabilities
    Sem-->>C: authority urn:wolfpack:sem:, hints incl. asOfTime
    C->>Lin: read cxp://capabilities
    Lin-->>C: authority urn:wolfpack:lin:, current state only
    Note over C: route revenue_daily to Data Platform by id prefix
    C->>Lin: revenue_daily, perspective ClinicalReviewer,<br/>question, scope {locations EU, organizations Finance}
    Lin-->>C: envelope + requestHandling:<br/>perspective not_supported (fell back to BusinessConsumer)<br/>scope.locations applied, scope.organizations not_supported<br/>question not_supported
```

**Run it.** This is scene 5.

**What to look for.**
* Each provider publishes a **capability document**. Over MCP it is the
  `cxp://capabilities` resource. The same block can go in an MCP Registry entry or an
  A2A Agent Card. The document lists the provider's authority (id prefixes),
  perspectives, the request hints it supports, profiles and temporal completeness. The
  consumer routes each anchor by authority, so no CXP-specific registry is needed.
* A request with an unknown perspective, a question and a scope key the provider can't
  act on gets an honest `requestHandling` report:
  ```json
  "perspective":         { "status": "not_supported", "requested": "urn:example:perspective:ClinicalReviewer",
                           "note": "Unknown perspective; fell back to BusinessConsumer." },
  "scope.locations":     { "status": "applied" },
  "scope.organizations": { "status": "not_supported" },
  "question":            { "status": "not_supported", "note": "This source returns the anchor's neighbourhood regardless of the question." }
  ```
* A provider can't claim to have applied a hint it doesn't declare. The conformance
  suite checks this (CT-11).

**Tests.** `test_scene5_*`.

---

## Use the demo from an MCP host

Each provider runs as an MCP server over stdio. Over stdio the caller's identity comes
from the server's environment. Over HTTP it would come from MCP authorization.

```json
{
  "mcpServers": {
    "wolfpack-semantic": {
      "command": "python3",
      "args": ["-m", "cxp_reference.mcp_server", "semantic"],
      "cwd": "/path/to/context-exchange-protocol/reference/python",
      "env": { "CXP_PRINCIPAL": "user:ana", "PYTHONPATH": ".:../../sdk/python" }
    },
    "wolfpack-lineage": {
      "command": "python3",
      "args": ["-m", "cxp_reference.mcp_server", "lineage"],
      "cwd": "/path/to/context-exchange-protocol/reference/python",
      "env": { "CXP_PRINCIPAL": "user:ana", "PYTHONPATH": ".:../../sdk/python" }
    }
  }
}
```

Then ask the agent something like *"What is Net Revenue, who owns it, and which tables
feed it?"* It should call `cxp_get_context_subgraph` on the semantic server, then
`cxp_continue_subgraph` on the lineage server with the marker's URI. To see Proof 2
from the agent's side, switch `CXP_PRINCIPAL` to `user:marta`.

## Not shown yet

The following would make good contributions (see the reference README):

* The return path: an OpenLineage run event recording which context an answer used.
* HTTP transport with OAuth 2.1.
* An A2A binding.
* Adapters for real metadata sources.
* Question-aware ranking.
