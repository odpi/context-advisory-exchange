<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# CAX live conformance harness

The document suite (`conformance/cli/cax_conform.py`) checks envelopes that a provider has already produced. Some of what a provider owes its callers only shows up across calls:

- two callers with different rights get different answers;
- an item that doesn't exist and an item the caller may not see look the same;
- the provider stops at the edge of its authority.

This harness makes those calls. It talks to a running provider over MCP as two personas, a privileged one and a restricted one. It then checks the provider's behavior and runs every envelope it receives through the document suite.

```mermaid
flowchart LR
    T["target file<br/>(how to connect, two personas, anchors)"] --> H["cax_live.py"]
    H -- "privileged persona" --> P["CAX provider<br/>(in process, stdio or HTTP)"]
    H -- "restricted persona" --> P
    P -- "envelopes and errors" --> H
    H --> B["Behavior checks<br/>LV-01 … LV-11, LV-13"]
    H --> D["Document suite<br/>on every envelope (LV-12)"]
```

## Running it

```bash
# The reference provider, in process (one server answers both personas). CI runs this one.
uv run python conformance/live/cax_live.py --target conformance/live/targets/reference-inprocess.json

# The same provider as a real MCP server process over stdio.
uv run python conformance/live/cax_live.py --target conformance/live/targets/reference-stdio.json

# The reference aggregator over the three demo providers, in process. CI runs this one too.
uv run python conformance/live/cax_live.py --target conformance/live/targets/reference-aggregator-inprocess.json
```

`--target` can be repeated. `--json results.json` also writes the results as JSON. The exit code is non-zero if any check fails. A check that can't run against this provider, because the target file leaves out what it needs or the provider doesn't declare the feature, is reported as `SKIP` and doesn't fail the run.

## The checks

| Id | What it checks | Duty / CT |
|----|----------------|-----------|
| LV-01 | `cax://capabilities` can be read and passes CT-14. The provider has a `cax_get_context_subgraph` tool. | CT-14 |
| LV-02 | No tool takes identity or credentials as arguments. Each persona's envelope says, in `compiledFor.principal`, who it was compiled for, and the two differ. | duty 1, CT-12 |
| LV-03 | Near the same anchor, the privileged persona sees a protected entity and the restricted persona doesn't. No continuation marker points at it, and the manifest reports it as each disclosure mode requires. | duty 2, duty 3, CT-05, CT-06 |
| LV-04 | An item under a policy the provider doesn't know is refused to everyone. | duty 2 |
| LV-05 | A forbidden anchor and a missing anchor fail with the same error, apart from the anchor id. | duty 4, CT-06 |
| LV-06 | The provider won't answer for an id it doesn't own. Every node it returns is inside its `authority.idPrefixes`, and every edge leaving its authority ends at an `external_authority` marker. | duty 6, CT-08 |
| LV-07 | A hop-budget marker can be followed with `cax_continue_subgraph`. A marker that points at another provider is refused. | CT-08 |
| LV-08 | When the privileged persona asks first, the restricted persona's answer to the same request is still its own. This runs only when both personas reach the same server (in process or HTTP). | duty 7 |
| LV-09 | Hints the provider can't honor (an unknown `x_` scope key, `maxHops` beyond the limit, an unknown perspective, `asOfTime` on a current-only source) are reported in `requestHandling`, and none of them is reported as applied. | duty 5, CT-11 |
| LV-10 | For a provider that declares `asOfTime`, an answer as of an earlier time reports it applied, holds nothing recorded later, differs from today's answer, and replays the same way. | duty 8, CT-09 |
| LV-11 | The same request twice gives the same sub-graph and manifest. | CT-02 |
| LV-12 | Every envelope received passes the document suite. | CT-01 to CT-17 |
| LV-13 | For an aggregator (its capability document lists `aggregates`), each persona's envelope cites its source envelopes, and every source was compiled for that persona. If the target can report what the aggregator asked its upstream providers, the harness also checks that every upstream call was made as the caller. | duty 9, CT-17 |

The duties are the provider obligations in the design note on context and data. Duty 10 (obligations) has no live check yet, because the spec doesn't define an `obligations` block until RFC 0006.

An aggregator can't prove from its envelope alone that it asked as the caller: a dishonest one could ask as itself and then write the caller's name into `compiledFor` and `sources`. LV-13 catches that only when the target can observe the upstream calls. Without that, the policy checks (LV-03, LV-05, LV-08) run through the aggregator and catch the access it widened.

## Testing your own provider

Write a target file. You need three things:

1. **How to connect.** Use exactly one of these:
   - `inprocess`: a Python factory `module:function` that returns `(server, select)`. An aggregator can also return an observer, `(server, select, observer)`. The observer has `reset()` and `upstream_calls()`, which returns `(provider endpoint, principal)` pairs;
   - `stdio`: a command to launch;
   - `http`: a streamable HTTP URL.
2. **Two personas.** `privileged` can see something that `restricted` can't. Give each one the identity your transport expects:
   - over HTTP, the `headers` that carry its credentials;
   - over stdio, the `env` that sets it.

   `${NAME}` is read from the environment, so tokens stay out of the file. `principal` is optional: if it's given, the harness checks that `compiledFor.principal` matches it.
3. **Anchors** in your own data.

```json
{
  "name": "Example provider over HTTP",
  "connect": { "http": { "url": "https://cax.example.com/mcp" } },
  "personas": {
    "privileged": { "principal": "user:auditor", "headers": { "Authorization": "Bearer ${AUDITOR_TOKEN}" } },
    "restricted": { "principal": "user:analyst", "headers": { "Authorization": "Bearer ${ANALYST_TOKEN}" } }
  },
  "anchors": {
    "public": "urn:example:metric:revenue",
    "protected": "urn:example:metric:salary_band",
    "protectedNeighbour": { "anchor": "urn:example:steward:hr", "entity": "urn:example:metric:salary_band" },
    "unknownPolicy": "urn:example:metric:governed_by_undefined_policy",
    "hopMarker": { "anchor": "urn:example:steward:finance", "maxHops": 1 },
    "asOf": { "anchor": "urn:example:metric:revenue", "asOfTime": "2026-09-30T00:00:00Z" },
    "foreign": "urn:other-provider:dataset:orders"
  }
}
```

| Anchor | Meaning | Needed by |
|--------|---------|-----------|
| `public` | Visible to both personas. Required. | LV-02, LV-08, LV-09, LV-11 |
| `aggregate` | For an aggregator, an anchor that it builds from more than one provider. It defaults to `public`. | LV-13 |
| `protected` | Visible to `privileged` only. | LV-05 |
| `protectedNeighbour` | An anchor both personas can see, next to an entity only `privileged` can see. | LV-03, LV-08 |
| `unknownPolicy` | An item governed by a policy the provider doesn't define. | LV-04 (and LV-05 if `protected` is missing) |
| `hopMarker` | An anchor that, at `maxHops`, leaves at least one item behind a hop-budget marker. | LV-07 |
| `asOf` | An item that changed after `asOfTime`. Set `expectChange: false` if it didn't. | LV-10 |
| `foreign` | An id owned by another provider. It defaults to an id no one owns. | LV-06 |
| `missing` | An id that doesn't exist. It defaults to your first id prefix plus `x_cax_live_does_not_exist`. | LV-05 |

## How the harness tests itself

`reference_target.py` can inject faults into the reference provider:

- `shared_cache`: the cache ignores who is calling;
- `leaky_errors`: a forbidden anchor gets a different error from a missing one;
- `no_fail_closed`: an unknown policy is treated as allow;
- `aggregator_as_itself` (for `serve_aggregator`): the aggregator asks each provider as its own service identity, then writes the caller into `compiledFor` and `sources`.

`reference/python/tests/test_live_harness.py` checks that the clean provider passes every check, and that each fault fails the check written for it.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
