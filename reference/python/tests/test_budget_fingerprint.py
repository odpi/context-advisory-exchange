# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""RFC 0004: budgets in a stated unit, and content fingerprints."""
import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from cax_reference import SubGraphRequest
from cax_sdk.fingerprint import measure, verify_fingerprint

REVENUE_DAILY = "urn:wolfpack:lin:dataset:finance.revenue_daily"
NET_REVENUE = "urn:wolfpack:sem:metric:net_revenue"


@pytest.mark.parametrize("unit,ceiling", [("characters", 1800), ("bytes", 1800), ("tokens", 450)])
def test_budget_is_met_in_the_requested_unit(providers, who, conformant, unit, ceiling):
    env = conformant(providers["lineage"].get_subgraph(
        SubGraphRequest(REVENUE_DAILY, maxHops=2, budget={"ceiling": ceiling, "unit": unit}), who("user:dev")))
    used = env["manifest"]["budgetUsed"]
    assert used["unit"] == unit and used["amount"] <= ceiling
    assert used["amount"] == measure(env["subGraph"], unit)
    assert used["method"] == ("estimated" if unit == "tokens" else "exact")
    assert env["requestHandling"]["budget"]["status"] == "applied"
    assert any(x["reason"] == "dropped_by_budget" for x in env["manifest"]["excluded"])


def test_named_tokenizer_is_reported_as_an_estimate(providers, who, conformant):
    env = conformant(providers["lineage"].get_subgraph(
        SubGraphRequest(REVENUE_DAILY, budget={"ceiling": 5000, "unit": "tokens", "tokenizer": "o200k_base"}), who("user:dev")))
    h = env["requestHandling"]["budget"]
    assert h["status"] == "partially_applied" and "o200k_base" in h["note"]


def test_anchor_larger_than_budget_is_returned_whole_and_said_so(providers, who, conformant):
    env = conformant(providers["lineage"].get_subgraph(
        SubGraphRequest(REVENUE_DAILY, budget={"ceiling": 10, "unit": "bytes"}), who("user:dev")))
    assert env["subGraph"]["entities"] == []
    assert env["requestHandling"]["budget"]["status"] == "partially_applied"
    assert env["manifest"]["budgetUsed"]["amount"] > 10


def test_legacy_budget_ceiling_tokens_still_works(providers, who, conformant):
    env = conformant(providers["lineage"].get_subgraph(
        SubGraphRequest(REVENUE_DAILY, maxHops=2, budgetCeilingTokens=450), who("user:dev")))
    assert env["requestHandling"]["budgetCeilingTokens"]["status"] == "applied"
    assert env["manifest"]["budgetUsed"]["unit"] == "tokens"


def test_fingerprint_identifies_content_not_caller_or_time(providers, who, conformant):
    from cax_reference.demo import load_providers

    later = load_providers(clock=lambda: datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc) + timedelta(hours=3))
    a = conformant(providers["semantic"].get_subgraph(SubGraphRequest(NET_REVENUE), who("user:ana")))
    b = conformant(later["semantic"].get_subgraph(SubGraphRequest(NET_REVENUE), who("user:marta")))
    assert a["timestamp"] != b["timestamp"] and a["compiledFor"] != b["compiledFor"]
    assert a["subGraph"] == b["subGraph"] and a["manifest"] == b["manifest"]
    assert a["fingerprint"]["value"] == b["fingerprint"]["value"]
    assert verify_fingerprint(a) is None
    a["subGraph"]["rootAnchor"]["name"] = "tampered"
    assert verify_fingerprint(a) is not None


def test_policy_shows_up_in_the_fingerprint(providers, who):
    """Two callers who see different content get different fingerprints."""
    marta = providers["lineage"].get_subgraph(SubGraphRequest(REVENUE_DAILY, maxHops=3), who("user:marta"))
    ana = providers["lineage"].get_subgraph(SubGraphRequest(REVENUE_DAILY, maxHops=3), who("user:ana"))
    assert marta["subGraph"] != ana["subGraph"]  # Ana (US) may not see EU personal data
    assert marta["fingerprint"]["value"] != ana["fingerprint"]["value"]


def test_budget_over_mcp(providers, who, conformant):
    pytest.importorskip("mcp.server.mcpserver")
    from mcp.client.client import Client

    from cax_reference.demo import load_callers
    from cax_reference.discovery import call_subgraph, fetch_capabilities
    from cax_reference.mcp_server import build_server

    server = build_server(providers["lineage"], load_callers(), identify=lambda: who("user:dev"))

    async def go():
        async with Client(server) as s:
            doc = await fetch_capabilities(s)
            env = await call_subgraph(s, REVENUE_DAILY, maxHops=2, budget={"ceiling": 1800, "unit": "characters"})
            return doc, env

    doc, env = asyncio.run(go())
    assert doc["supportedBudgetUnits"] == ["tokens", "characters", "bytes"] and doc["fingerprints"] is True
    conformant(env)
    assert env["manifest"]["budgetUsed"]["amount"] <= 1800
