# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""The five demo scenes as behaviour tests. Each envelope must also pass the
schema and the conformance invariants."""
import pytest

from cax_reference import NotFound, SubGraphRequest
from cax_reference.consumer import Directory, assemble
from cax_reference.mcp_server import capability_document

NET_REVENUE = "urn:wolfpack:sem:metric:net_revenue"
EU_CLV = "urn:wolfpack:sem:metric:eu_customer_lifetime_value"
ORDERS_EU = "urn:wolfpack:lin:dataset:sales.orders_eu"
CUSTOMERS_EU = "urn:wolfpack:lin:dataset:crm.customers_eu"
REVENUE_DAILY = "urn:wolfpack:lin:dataset:finance.revenue_daily"


def ids(env):
    return {e["id"] for e in env["subGraph"]["entities"]}


def facets_of(env, entity_id):
    sg = env["subGraph"]
    for e in [sg["rootAnchor"], *sg["entities"]]:
        if e["id"] == entity_id:
            return e["facets"]
    raise KeyError(entity_id)


# Scene 1: grounding plus policy ------------------------------------------------
def test_scene1_grounding(providers, who, conformant):
    env = conformant(providers["semantic"].get_subgraph(SubGraphRequest(NET_REVENUE), who("user:ana", "agent:finance-copilot")))
    metric = facets_of(env, NET_REVENUE)["ossie.metric.v1"]  # an Ossie Metric object
    assert "giftcard_breakage" not in metric["expression"]["sql"]  # current definition (v2)
    assert "restatement" in metric["nonportable_extensions"][0]["data"]
    assert "urn:wolfpack:sem:steward:finance_controller" in ids(env)
    assert env["compiledFor"] == {"principal": "user:ana", "actor": "agent:finance-copilot", "roles": ["FinanceAnalyst"], "authMethod": "demo"}
    # The physical table lives with another provider: a marker, not a guess.
    marker = next(m for m in env["subGraph"]["continuationMarkers"] if m["targetStubId"] == REVENUE_DAILY)
    assert marker["reasonTruncated"] == "external_authority"
    assert marker["resolutionUri"].startswith("cax://lineage.wolfpack.example/")


def test_scene1_business_reader_never_sees_connection_strings(providers, who, conformant):
    lin = providers["lineage"]
    business = conformant(lin.get_subgraph(SubGraphRequest(REVENUE_DAILY, perspective="BusinessConsumer"), who("user:ana")))
    builder = conformant(lin.get_subgraph(SubGraphRequest(REVENUE_DAILY, perspective="TechnicalBuilder"), who("user:dev")))
    assert "connectionString" not in facets_of(business, REVENUE_DAILY)
    assert "connectionString" in facets_of(builder, REVENUE_DAILY)


# Scene 2: different callers, honest exclusions ----------------------------------
def test_scene2_policy_excludes_for_us_analyst(providers, who, conformant):
    env = conformant(providers["lineage"].get_subgraph(SubGraphRequest(ORDERS_EU, maxHops=1), who("user:ana")))
    assert CUSTOMERS_EU not in ids(env)
    assert {"id": CUSTOMERS_EU, "reason": "excluded_by_policy", "disclosure": "verbose"} in env["manifest"]["excluded"]
    assert all(CUSTOMERS_EU not in (r["sourceId"], r["targetId"]) for r in env["subGraph"]["relationships"])


def test_scene2_eu_user_sees_it(providers, who, conformant):
    env = conformant(providers["lineage"].get_subgraph(SubGraphRequest(ORDERS_EU, maxHops=1), who("user:marta")))
    assert CUSTOMERS_EU in ids(env)
    assert env["manifest"]["excluded"] == []


@pytest.mark.parametrize("mode,expected", [
    ("count_only", [{"reason": "excluded_by_policy", "disclosure": "count_only", "count": 1}]),
    ("opaque_filtered", []),
])
def test_scene2_disclosure_modes(providers, who, conformant, mode, expected):
    env = conformant(providers["lineage"].get_subgraph(SubGraphRequest(ORDERS_EU, maxHops=1, disclosureMode=mode), who("user:ana")))
    assert env["manifest"]["excluded"] == expected
    assert CUSTOMERS_EU not in str(env)


def test_scene2_protected_anchor_looks_like_missing_anchor(providers, who):
    sem = providers["semantic"]
    with pytest.raises(NotFound):
        sem.get_subgraph(SubGraphRequest(EU_CLV), who("user:ana"))
    with pytest.raises(NotFound):
        sem.get_subgraph(SubGraphRequest("urn:wolfpack:sem:metric:does_not_exist"), who("user:ana"))
    sem.get_subgraph(SubGraphRequest(EU_CLV), who("user:priya"))


# Scene 3: as-of replay, recall and caching --------------------------------------
def test_scene3_as_of_returns_the_definition_in_force(providers, who, conformant):
    sem = providers["semantic"]
    before = conformant(sem.get_subgraph(SubGraphRequest(NET_REVENUE, asOfTime="2026-09-30T00:00:00Z"), who("user:ana")))
    after = conformant(sem.get_subgraph(SubGraphRequest(NET_REVENUE), who("user:ana")))
    assert "giftcard_breakage" in facets_of(before, NET_REVENUE)["ossie.metric.v1"]["expression"]["sql"]
    assert "giftcard_breakage" not in facets_of(after, NET_REVENUE)["ossie.metric.v1"]["expression"]["sql"]
    assert before["requestHandling"]["asOfTime"] == {"status": "applied"}
    versions = {i["id"]: i.get("version") for i in before["manifest"]["included"]}
    assert versions[NET_REVENUE] == 1


def test_scene3_replay_is_deterministic_and_cached(providers, who):
    sem = providers["semantic"]
    req = SubGraphRequest(NET_REVENUE, asOfTime="2026-09-30T00:00:00Z")
    first = sem.get_subgraph(req, who("user:ana"))
    second = sem.get_subgraph(req, who("user:ana"))
    assert first == second
    assert (sem.cache_misses, sem.cache_hits) == (1, 1)


def test_scene3_cache_never_shares_across_rights(providers, who):
    lin = providers["lineage"]
    req = SubGraphRequest(ORDERS_EU, maxHops=1)
    ana = lin.get_subgraph(req, who("user:ana"))
    marta = lin.get_subgraph(req, who("user:marta"))
    assert lin.cache_misses == 2 and lin.cache_hits == 0
    assert ids(ana) != ids(marta)


def test_scene3_current_only_source_says_so(providers, who, conformant):
    env = conformant(providers["lineage"].get_subgraph(SubGraphRequest(REVENUE_DAILY, asOfTime="2026-09-30T00:00:00Z"), who("user:ana")))
    assert env["requestHandling"]["asOfTime"]["status"] == "not_supported"
    assert env["asOfTime"] == "2026-12-16T12:00:00Z"


# Scene 4: federation across two providers ---------------------------------------
def test_scene4_federation_assembles_semantics_and_lineage(providers, who, conformant):
    directory = Directory.in_process(list(providers.values()), capability_document)
    result = assemble(directory, NET_REVENUE, who("user:dev"), max_hops=2)
    for env in result.envelopes:
        conformant(env)
    assert len(result.envelopes) == 2
    got = set(result.entity_ids())
    assert {NET_REVENUE, REVENUE_DAILY, "urn:wolfpack:lin:job:build_revenue_daily"} <= got
    verified = [r for r in result.relationships if r["verificationState"] == "verifiedByLineage"]
    assert verified
    assert not result.unresolved


def test_scene4_federation_respects_each_providers_policy(providers, who):
    directory = Directory.in_process(list(providers.values()), capability_document)
    priya = assemble(directory, EU_CLV, who("user:priya"), max_hops=1)
    assert CUSTOMERS_EU in priya.entities
    # The semantic provider does not decide for the lineage provider: the marker is
    # followed and the lineage provider applies its own policy for each caller.
    assert directory.for_anchor(CUSTOMERS_EU) is providers["lineage"]


# Scene 5: discovery and fallback ------------------------------------------------
def test_scene5_discovery_routes_by_authority(providers):
    directory = Directory.in_process(list(providers.values()), capability_document)
    assert directory.for_anchor(NET_REVENUE) is providers["semantic"]
    assert directory.for_anchor(ORDERS_EU) is providers["lineage"]
    assert directory.for_anchor("urn:other:thing") is None
    doc = capability_document(providers["lineage"])
    assert "asOfTime" not in doc["supportedRequestHints"]
    assert doc["temporalCompleteness"] == "current_only"


def test_scene5_unsupported_hints_are_reported_not_ignored(providers, who, conformant):
    req = SubGraphRequest(
        REVENUE_DAILY,
        perspective="urn:example:perspective:ClinicalReviewer",
        question={"text": "Is EU revenue complete for Q3?", "focusEntities": [ORDERS_EU]},
        scope={"locations": ["EU"], "organizations": ["Finance"], "regulatoryRegimes": ["GDPR"]},
    )
    env = conformant(providers["lineage"].get_subgraph(req, who("user:marta")))
    rh = env["requestHandling"]
    assert rh["perspective"]["status"] == "not_supported"
    assert rh["perspective"]["requested"] == "urn:example:perspective:ClinicalReviewer"
    assert env["perspective"] == "BusinessConsumer"
    assert rh["question"]["status"] == "not_supported"
    assert rh["scope.locations"] == {"status": "applied"}
    assert rh["scope.regulatoryRegimes"] == {"status": "applied"}
    assert rh["scope.organizations"] == {"status": "not_supported"}
    # scope.locations applied: US orders are out of scope.
    assert "urn:wolfpack:lin:dataset:sales.orders_us" not in ids(env)


def test_demo_metric_facets_are_real_ossie_metrics():
    """Every ossie.metric.v1 facet in the demo data, in every version, is a valid Ossie Metric."""
    import json
    from pathlib import Path

    from cax_conform import load_profile_validators

    REPO = Path(__file__).resolve().parents[3]

    validator = load_profile_validators(REPO)["ossie.metric.v1"]
    data = json.loads((REPO / "demo/retail/providers/semantic/entities.json").read_text())
    checked = 0
    for ent in data["entities"]:
        for version in ent.get("history", []):
            facet = version["facets"].get("ossie.metric.v1")
            if facet is not None:
                assert not list(validator.iter_errors(facet)), (ent["id"], version["version"])
                checked += 1
    assert checked >= 5


def test_vendor_extension_data_is_checked_against_the_vendors_schema():
    """RFC 0002: data a vendor keeps in Ossie's nonportable_extensions is validated when
    the vendor has registered a schema for it, and is carried unchecked otherwise."""
    import copy
    import json
    from pathlib import Path

    import cax_conform

    REPO = Path(__file__).resolve().parents[3]
    cax_conform.EXTENSION_POINTS.update(cax_conform.load_extension_points(REPO))
    vendors = cax_conform.load_vendor_validators(REPO, [REPO / "demo/retail/vendor-extensions.json"])
    assert ("ossie.metric.v1", "WOLFPACK") in vendors

    data = json.loads((REPO / "demo/retail/providers/semantic/entities.json").read_text())
    facets = [v["facets"]["ossie.metric.v1"] for e in data["entities"] for v in e.get("history", [])
              if "ossie.metric.v1" in v["facets"]]
    for facet in facets:
        assert cax_conform.check_vendor_data("ossie.metric.v1", facet, "x", vendors) == []

    bad = copy.deepcopy(facets[0])
    bad["nonportable_extensions"][0]["data"]["grain"] = "fortnight"
    errors = cax_conform.check_vendor_data("ossie.metric.v1", bad, "x", vendors)
    assert errors and "WOLFPACK" in errors[0]

    other = copy.deepcopy(bad)
    other["nonportable_extensions"][0]["vendor_name"] = "SOME_OTHER_TOOL"
    assert cax_conform.check_vendor_data("ossie.metric.v1", other, "x", vendors) == []


def test_every_bound_facet_in_the_demo_data_is_valid():
    """Every facet whose profile is bound (Ossie, ODCS, OpenLineage) validates against
    the pinned upstream schema, in every provider and every version."""
    import json
    from pathlib import Path

    from cax_conform import load_profile_validators

    REPO = Path(__file__).resolve().parents[3]
    validators = load_profile_validators(REPO)
    assert {"ossie.metric.v1", "odcs.contract.v3", "odcs.property.v3", "openlineage.job.v2", "openlineage.run.v2"} <= set(validators)
    seen = set()
    for provider in ("semantic", "lineage"):
        for ent in json.loads((REPO / f"demo/retail/providers/{provider}/entities.json").read_text())["entities"]:
            for facets in [ent.get("facets", {})] + [v["facets"] for v in ent.get("history", [])]:
                for key, facet in facets.items():
                    if key in validators:
                        assert not list(validators[key].iter_errors(facet)), (ent["id"], key)
                        seen.add(key)
    assert {"ossie.metric.v1", "odcs.contract.v3", "openlineage.job.v2", "openlineage.run.v2"} <= seen
