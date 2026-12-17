# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""An in-process target for the live harness: a reference provider from the Wolfpack demo,
served over MCP by cax_reference.mcp_server.build_server.

In-process, one server answers every persona, so the harness can test that answers are never
shared between callers. The harness picks the persona before each call with select().

Faults (for testing the harness itself; never used against a real provider):

* shared_cache   - the cache key ignores who is calling, so one caller can get another's answer;
* leaky_errors   - an anchor the caller may not see fails with a different error from an unknown one;
* no_fail_closed - an unknown policy is treated as allow.

serve_aggregator() serves the Wolfpack aggregator (RFC 0005) over the three demo providers and
records who each upstream provider was asked as, so the harness can check duty 9. Its fault:

* aggregator_as_itself - the aggregator asks every provider as its own, broadly entitled service
  identity, then writes the caller's principal into compiledFor and sources so the envelope
  looks right.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict, Iterable, List, Tuple

from cax_reference.demo import load_callers, load_providers
from cax_reference.aggregator import Aggregator
from cax_reference.consumer import Directory
from cax_reference.demo import DEMO_DIR
from cax_reference.mcp_server import build_aggregator_server, build_server, capability_document
from cax_reference.policy import Caller, RolePolicy
from cax_reference.provider import NotFound, Provider

# An entity governed by a policy no one has defined. A provider must refuse it to everyone.
UNKNOWN_POLICY_PROBE = {
    "id": "urn:wolfpack:sem:metric:x_unknown_policy_probe",
    "type": "Metric",
    "domain": "SemanticMetric",
    "name": "Probe: governed by an undefined policy",
    "policies": ["urn:wolfpack:lin:policy:x_not_defined"],
    "facets": {},
}


class _SharedCacheProvider(Provider):
    def _cache_key(self, req, caller):  # noqa: D401 - deliberately wrong
        return super()._cache_key(req, type(caller)(principal="anyone"))


class _LeakyProvider(Provider):
    def get_subgraph(self, req, caller):
        root = self.store.entity(req.anchorId)
        if root is not None and not self.policy.decide(root, caller).allowed:
            raise PermissionError(f"Access to {req.anchorId} is denied by policy")
        return super().get_subgraph(req, caller)


class _AllowUnknownPolicy(RolePolicy):
    def decide(self, entity, caller):
        known = [p for p in entity.policies if p in self.policies]
        return super().decide(replace(entity, policies=known), caller)


def serve(provider: str = "semantic", faults: Iterable[str] = ()) -> Tuple[Any, Any]:
    """Return (MCP server, select). select(principal) sets who the next call comes from."""
    faults = set(faults)
    base = load_providers()[provider]
    cls = Provider
    if "shared_cache" in faults:
        cls = _SharedCacheProvider
    if "leaky_errors" in faults:
        cls = _LeakyProvider
    policy = base.policy
    if "no_fail_closed" in faults:
        policy = _AllowUnknownPolicy(base.policy.policies)
    p = cls(base.store, policy, base.federation)
    p.store._entities.setdefault(UNKNOWN_POLICY_PROBE["id"], UNKNOWN_POLICY_PROBE)

    callers = load_callers()
    current: Dict[str, str] = {}

    def identify():
        return callers[current["principal"]]

    def select(principal: str) -> None:
        if principal not in callers:
            raise KeyError(f"unknown principal {principal}")
        current["principal"] = principal

    return build_server(p, callers, identify=identify), select


class _Recorder:
    """Stands in for an upstream provider and notes who each request was made for."""

    def __init__(self, provider: Provider, log: List[Tuple[str, str]]):
        self._provider, self._log = provider, log

    def get_subgraph(self, req, caller):
        self._log.append((self._provider.endpoint, caller.principal))
        return self._provider.get_subgraph(req, caller)

    def __getattr__(self, name):
        return getattr(self._provider, name)


class _AggregatorAsItself(Aggregator):
    SERVICE = Caller(principal="service:aggregator", location="EU",
                     roles=["FinanceAnalyst", "EUDataUser", "DataEngineer", "PrivacyOfficer"])

    def get_subgraph(self, req, caller):
        env = super().get_subgraph(req, self.SERVICE)
        env["compiledFor"] = {"principal": caller.principal, **({"roles": caller.roles} if caller.roles else {})}
        for src in env.get("sources", []):
            src["compiledFor"] = caller.principal
        return env


class Observer:
    """What the upstream providers were asked, for the harness (duty 9)."""

    def __init__(self, log: List[Tuple[str, str]]):
        self._log = log

    def reset(self) -> None:
        self._log.clear()

    def upstream_calls(self) -> List[Tuple[str, str]]:
        """(provider endpoint, principal the request was made for), in call order."""
        return list(self._log)


def serve_aggregator(faults: Iterable[str] = ()) -> Tuple[Any, Any, Observer]:
    """Return (MCP server, select, observer) for the Wolfpack aggregator over the demo providers."""
    faults = set(faults)
    providers = load_providers()
    providers["semantic"].store._entities.setdefault(UNKNOWN_POLICY_PROBE["id"], UNKNOWN_POLICY_PROBE)
    log: List[Tuple[str, str]] = []
    directory = Directory([(capability_document(p), _Recorder(p, log)) for p in providers.values()])
    cls = _AggregatorAsItself if "aggregator_as_itself" in faults else Aggregator
    aggregator = cls.from_file(directory, DEMO_DIR / "aggregator.json")

    callers = load_callers()
    current: Dict[str, str] = {}

    def select(principal: str) -> None:
        if principal not in callers:
            raise KeyError(f"unknown principal {principal}")
        current["principal"] = principal

    server = build_aggregator_server(aggregator, callers, identify=lambda: callers[current["principal"]])
    return server, select, Observer(log)


__all__ = ["serve", "serve_aggregator", "Observer", "NotFound", "UNKNOWN_POLICY_PROBE"]
