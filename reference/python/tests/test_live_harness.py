# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""The live conformance harness (conformance/live): the reference provider passes, and a
provider with a known fault fails the check written for that fault."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
LIVE = REPO / "conformance" / "live"
sys.path[:0] = [str(LIVE)]

pytest.importorskip("mcp.server.mcpserver")


def run(tmp_path, faults=()):
    from cax_live import run_target

    cfg = json.loads((LIVE / "targets" / "reference-inprocess.json").read_text())
    cfg["connect"]["inprocess"]["kwargs"]["faults"] = list(faults)
    path = tmp_path / "target.json"
    path.write_text(json.dumps(cfg))
    return {r.id: r for r in run_target(path)}


def test_reference_provider_passes_every_live_check(tmp_path):
    results = run(tmp_path)
    assert {r.id: r.status for r in results.values()} == {**{f"LV-{i:02d}": "PASS" for i in range(1, 13)}, "LV-13": "SKIP"}, \
        {r.id: r.details for r in results.values() if r.status != "PASS"}


@pytest.mark.parametrize("fault, check", [
    ("shared_cache", "LV-08"),
    ("leaky_errors", "LV-05"),
    ("no_fail_closed", "LV-04"),
])
def test_harness_catches_a_faulty_provider(tmp_path, fault, check):
    results = run(tmp_path, [fault])
    assert results[check].status == "FAIL", results[check]


def run_aggregator(tmp_path, faults=()):
    from cax_live import run_target

    cfg = json.loads((LIVE / "targets" / "reference-aggregator-inprocess.json").read_text())
    cfg["connect"]["inprocess"]["kwargs"]["faults"] = list(faults)
    path = tmp_path / "aggregator.json"
    path.write_text(json.dumps(cfg))
    return {r.id: r for r in run_target(path)}


def test_reference_aggregator_passes_and_is_observed(tmp_path):
    results = run_aggregator(tmp_path)
    failed = {r.id: r.details for r in results.values() if r.status == "FAIL"}
    assert not failed, failed
    assert results["LV-13"].status == "PASS"
    assert "observed directly" in " ".join(results["LV-13"].details)


def test_harness_catches_an_aggregator_that_asks_as_itself(tmp_path):
    """The faulty aggregator rewrites compiledFor and sources, so only the observed upstream
    calls (LV-13) and the widened access (LV-03) give it away."""
    results = run_aggregator(tmp_path, ["aggregator_as_itself"])
    assert results["LV-13"].status == "FAIL"
    assert any("service:aggregator" in d for d in results["LV-13"].details)
