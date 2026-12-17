# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""RFC 0005: identity correlation, deduplication and survivorship through the reference aggregator."""
from pathlib import Path

import pytest

from cax_reference import NotFound, SubGraphRequest
from cax_reference.aggregator import Aggregator
from cax_reference.consumer import Directory
from cax_reference.mcp_server import capability_document

REPO = Path(__file__).resolve().parents[3]

GOVERNED = "urn:wolfpack:sem:metric:net_revenue"
DASHBOARD = "urn:wolfpack:bi:metric:net_rev"
EU_CLV = "urn:wolfpack:sem:metric:eu_customer_lifetime_value"
SQL = "/facets/ossie.metric.v1/expression/sql"
DISPLAY = "/facets/ossie.metric.v1/display_name"


@pytest.fixture
def agg(providers):
    directory = Directory.in_process(list(providers.values()), capability_document)
    return Aggregator.from_file(directory, REPO / "demo" / "retail" / "aggregator.json")


def overlap(env, attribute):
    return next(o for o in env["overlaps"] if o["attribute"] == attribute)


@pytest.mark.parametrize("anchor", [GOVERNED, DASHBOARD])
def test_either_id_returns_the_governed_survivor(agg, who, conformant, anchor):
    env = conformant(agg.get_subgraph(SubGraphRequest(anchor), who("user:ana")))
    root = env["subGraph"]["rootAnchor"]
    assert root["id"] == GOVERNED
    assert root["alternateIds"] == [{"system": "cax://bi.wolfpack.example", "id": DASHBOARD, "name": "Net Rev"}]
    same = [r for r in env["subGraph"]["relationships"] if r["predicate"] == "sameAs"]
    assert len(same) == 1 and same[0]["targetId"] == DASHBOARD
    assert same[0]["assertion"]["method"] == "steward_decision"


def test_survivorship_keeps_the_governed_formula(agg, who, conformant):
    env = conformant(agg.get_subgraph(SubGraphRequest(DASHBOARD), who("user:ana")))
    sql = overlap(env, SQL)
    assert sql["resolution"] == {"status": "resolved", "survivorFrom": GOVERNED,
                                 "rule": "Formulas come from Metrics & Glossary, the system of record for metrics"}
    assert "giftcard_breakage" in next(c["value"] for c in sql["candidates"] if c["from"] == DASHBOARD)
    facet = env["subGraph"]["rootAnchor"]["facets"]["ossie.metric.v1"]
    assert "giftcard_breakage" not in facet["expression"]["sql"]


def test_unresolved_conflict_is_reported_not_guessed(agg, who, conformant):
    env = conformant(agg.get_subgraph(SubGraphRequest(GOVERNED), who("user:ana")))
    display = overlap(env, DISPLAY)
    assert display["resolution"]["status"] == "conflict"
    assert {c["value"] for c in display["candidates"]} == {"Net Revenue", "Net Rev"}
    assert "display_name" not in env["subGraph"]["rootAnchor"]["facets"]["ossie.metric.v1"]


def test_sources_cite_each_provider_envelope(agg, providers, who, conformant):
    env = conformant(agg.get_subgraph(SubGraphRequest(GOVERNED), who("user:ana")))
    direct = providers["bi"].get_subgraph(SubGraphRequest(DASHBOARD), who("user:ana"))
    assert {s["provider"] for s in env["sources"]} == {"cax://semantic.wolfpack.example", "cax://bi.wolfpack.example"}
    bi = next(s for s in env["sources"] if s["provider"] == "cax://bi.wolfpack.example")
    assert bi["fingerprint"] == direct["fingerprint"]["value"]
    assert env["sourceCapabilities"]["sourceTier"] == "Tier3_Aggregator"
    assert "overlaps" in env["fingerprint"]["covers"]


def test_aggregate_is_deterministic(agg, who):
    a = agg.get_subgraph(SubGraphRequest(DASHBOARD), who("user:ana"))
    b = agg.get_subgraph(SubGraphRequest(GOVERNED), who("user:ana"))
    assert a["fingerprint"] == b["fingerprint"] and a["envelopeId"] == b["envelopeId"]


def test_aggregator_never_widens_access(agg, who):
    # Ana may not see EU Customer Lifetime Value at its own provider, so not through the aggregator either.
    with pytest.raises(NotFound):
        agg.get_subgraph(SubGraphRequest(EU_CLV), who("user:ana"))


def test_uncorrelated_items_pass_through(agg, providers, who, conformant):
    env = conformant(agg.get_subgraph(SubGraphRequest(EU_CLV), who("user:priya")))
    assert "overlaps" not in env and "alternateIds" not in env["subGraph"]["rootAnchor"]
    assert len(env["sources"]) == 1


def test_aggregator_capability_document_conforms(agg):
    import json

    from cax_conform import check_capability_document, load_vocabulary

    load_vocabulary(REPO)
    schema = json.loads((REPO / "spec" / "cax-v0.2-capabilities.schema.json").read_text())
    doc = agg.capability_document()
    assert check_capability_document(doc, schema) == []
    assert doc["sourceTier"] == "Tier3_Aggregator"
    assert {a["endpoint"] for a in doc["aggregates"]} == {
        "cax://semantic.wolfpack.example", "cax://lineage.wolfpack.example", "cax://bi.wolfpack.example"}
    assert doc["temporalCompleteness"] == "current_only"  # no better than its weakest source


def test_aggregator_over_mcp(agg, monkeypatch, conformant):
    import asyncio
    import json

    pytest.importorskip("mcp.server.mcpserver")
    from mcp.client.client import Client

    from cax_reference.demo import load_callers
    from cax_reference.mcp_server import build_aggregator_server

    monkeypatch.setenv("CAX_PRINCIPAL", "user:ana")
    server = build_aggregator_server(agg, load_callers())

    async def go():
        async with Client(server) as c:
            names = {t.name for t in (await c.list_tools()).tools}
            caps = json.loads((await c.read_resource("cax://capabilities")).contents[0].text)
            res = await c.call_tool("cax_get_context_subgraph", {"anchorId": DASHBOARD})
            return names, caps, res

    names, caps, res = asyncio.run(go())
    assert names == {"cax_get_context_subgraph"}
    assert caps["provider"]["id"] == "aggregator"
    assert not res.is_error
    env = conformant(res.structured_content.get("result", res.structured_content))
    assert env["subGraph"]["rootAnchor"]["id"] == GOVERNED
    assert env["compiledFor"]["authMethod"] == "stdio-env"


def test_worked_aggregated_example_conforms(conformant):
    import json

    conformant(json.loads((REPO / "examples" / "arr_aggregated_finance_crm.json").read_text()))
