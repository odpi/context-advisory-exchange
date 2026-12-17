# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""Reference CAX provider over a FileStore.

It shows the envelope semantics a provider owes its callers:

* identity from the transport (``Caller``), recorded in ``compiledFor``;
* permission before ranking: policy is checked before anything is counted or budgeted;
* hop-bounded traversal with continuation markers at the hop limit and at the edge of
  the provider's authority (federation);
* honest request handling: every hint is reported as applied, partially applied or
  not supported, and unsupported hints are never silently ignored;
* honest exclusions under three disclosure modes;
* answers as of a past time when the store keeps history;
* a cache keyed by everything that changes the answer, including the caller's rights.
"""
from __future__ import annotations

import copy
import hashlib
import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import quote, unquote, urlsplit

from cax_sdk import SPEC_VERSION, CaxEnvelope
from cax_sdk.fingerprint import fingerprint, measure

from .policy import AllowAll, Caller, PolicyHook
from .store import EntityView, FileStore, parse_time

WELL_KNOWN_DEFAULT_PERSPECTIVE = "BusinessConsumer"
DEFAULT_MAX_HOPS = 2
# Facets a business reader never needs and that can leak physical details.
BUSINESS_REDACTED_FACETS = ("connectionString", "rawSql")


class NotFound(Exception):
    """Raised for an unknown anchor and for an anchor the caller may not see, alike,
    so the error itself does not reveal that a protected entity exists."""


class WrongProvider(Exception):
    """A continuation URI that belongs to another provider."""


@dataclass
class SubGraphRequest:
    anchorId: str
    perspective: Optional[str] = None
    maxHops: Optional[int] = None
    asOfTime: Optional[str] = None
    question: Optional[Dict[str, Any]] = None
    scope: Optional[Dict[str, Any]] = None
    budgetCeilingTokens: Optional[int] = None
    disclosureMode: Optional[str] = None
    budget: Optional[Dict[str, Any]] = None  # {ceiling, unit: tokens|characters|bytes, tokenizer?} (RFC 0004)


BUDGET_UNITS = ("tokens", "characters", "bytes")


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Provider:
    def __init__(
        self,
        store: FileStore,
        policy: Optional[PolicyHook] = None,
        federation: Optional[List[Dict[str, str]]] = None,
        clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ):
        self.store = store
        self.policy = policy or AllowAll()
        self.federation = federation or []
        self.clock = clock
        self._cache: Dict[str, Dict[str, Any]] = {}
        self.cache_hits = 0
        self.cache_misses = 0

    # ------------------------------------------------------------------ identity
    @property
    def endpoint(self) -> str:
        return self.store.provider["endpoint"]

    @property
    def capabilities(self) -> Dict[str, Any]:
        return self.store.provider["sourceCapabilities"]

    def supports(self, hint: str) -> bool:
        return hint in self.capabilities.get("supportedRequestHints", [])

    def resolution_uri(self, entity_id: str) -> str:
        for p in self.federation:
            if entity_id.startswith(p["idPrefix"]):
                return f"{p['endpoint']}/subgraph/{quote(entity_id, safe='')}"
        return f"{self.endpoint}/subgraph/{quote(entity_id, safe='')}"

    # ------------------------------------------------------------------ public API
    def get_subgraph(self, req: SubGraphRequest, caller: Caller) -> Dict[str, Any]:
        key = self._cache_key(req, caller)
        if key in self._cache:
            self.cache_hits += 1
            return copy.deepcopy(self._cache[key])
        self.cache_misses += 1
        envelope = self._compile(req, caller, key)
        CaxEnvelope.model_validate(envelope)  # never hand out an envelope that breaks the schema
        self._cache[key] = envelope
        return copy.deepcopy(envelope)

    def continue_subgraph(self, resolution_uri: str, caller: Caller, additional_hops: int = 2,
                          perspective: Optional[str] = None) -> Dict[str, Any]:
        anchor = self.anchor_from_uri(resolution_uri)
        return self.get_subgraph(SubGraphRequest(anchorId=anchor, maxHops=additional_hops, perspective=perspective), caller)

    def anchor_from_uri(self, resolution_uri: str) -> str:
        if not resolution_uri.startswith(self.endpoint + "/subgraph/"):
            raise WrongProvider(f"{resolution_uri} is not served by {self.endpoint}")
        return unquote(urlsplit(resolution_uri).path.split("/subgraph/", 1)[1])

    def invalidate(self) -> None:
        """Drop cached envelopes, e.g. after the store changes."""
        self._cache.clear()

    # ------------------------------------------------------------------ internals
    def _cache_key(self, req: SubGraphRequest, caller: Caller) -> str:
        # Everything that can change the answer is in the key, including the caller's
        # rights. Two callers with different roles never share a cached envelope.
        material = {
            "req": asdict(req),
            "roles": sorted(caller.roles),
            "location": caller.location,
            "principal": caller.principal,
            "actor": caller.actor,
            "data": self.store.provider.get("dataVersion", ""),
        }
        if req.asOfTime is None:
            # A "now" answer is only reusable while the data has not changed; the
            # file store is immutable for the life of the process.
            material["now"] = True
        return hashlib.sha256(json.dumps(material, sort_keys=True).encode()).hexdigest()

    def _compile(self, req: SubGraphRequest, caller: Caller, key: str) -> Dict[str, Any]:
        handling: Dict[str, Dict[str, Any]] = {}
        now = self.clock()

        # asOf ----------------------------------------------------------------
        as_of: Optional[datetime] = None
        if req.asOfTime is not None:
            if self.supports("asOfTime"):
                as_of = parse_time(req.asOfTime)
                handling["asOfTime"] = {"status": "applied"}
            else:
                handling["asOfTime"] = {
                    "status": "not_supported",
                    "requested": req.asOfTime,
                    "note": "This source holds current state only; the answer reflects now.",
                }

        # perspective ---------------------------------------------------------
        supported_p = self.capabilities.get("supportedPerspectives", [WELL_KNOWN_DEFAULT_PERSPECTIVE])
        fallback = caller.default_perspective if caller.default_perspective in supported_p else WELL_KNOWN_DEFAULT_PERSPECTIVE
        if req.perspective is None:
            perspective = fallback
        elif req.perspective in supported_p:
            perspective = req.perspective
            handling["perspective"] = {"status": "applied"}
        else:
            perspective = fallback
            handling["perspective"] = {
                "status": "not_supported",
                "requested": req.perspective,
                "note": f"Unknown perspective; fell back to {fallback}.",
            }

        # maxHops -------------------------------------------------------------
        max_hops = DEFAULT_MAX_HOPS
        if req.maxHops is not None:
            max_hops = min(max(int(req.maxHops), 1), 8)
            handling["maxHops"] = {"status": "applied"} if max_hops == req.maxHops else {
                "status": "partially_applied", "requested": req.maxHops, "note": f"Clamped to {max_hops}."}

        # scope and question --------------------------------------------------
        scope = req.scope or {}
        active_scope: Dict[str, Any] = {}
        for k, v in scope.items():
            hint = f"scope.{k}"
            if self.supports(hint):
                active_scope[k] = v
                handling[hint] = {"status": "applied"}
            else:
                handling[hint] = {"status": "not_supported"}

        focus: List[str] = []
        if req.question is not None:
            q = req.question
            if q.get("focusEntities") and self.supports("question.focusEntities"):
                focus = list(q["focusEntities"])
                unused = [k for k in ("ref", "text", "intent") if q.get(k)]
                handling["question"] = (
                    {"status": "partially_applied", "note": f"focusEntities used to rank; {', '.join(unused)} not interpreted."}
                    if unused else {"status": "applied"}
                )
            else:
                handling["question"] = {"status": "not_supported", "note": "This source returns the anchor's neighborhood regardless of the question."}

        # root ----------------------------------------------------------------
        root = self.store.entity(req.anchorId, as_of)
        if root is None or not self.policy.decide(root, caller).allowed:
            raise NotFound(req.anchorId)

        # traversal (permission before ranking) --------------------------------
        hops: Dict[str, int] = {root.id: 0}
        views: Dict[str, EntityView] = {root.id: root}
        excluded: List[Dict[str, Any]] = []
        excluded_ids = set()
        markers: List[Dict[str, Any]] = []
        frontier = [root.id]
        for depth in range(1, max_hops + 2):
            nxt = []
            for node in frontier:
                for rel in self.store.neighbours(node):
                    other = rel["targetId"] if rel["sourceId"] == node else rel["sourceId"]
                    if other in hops or other in excluded_ids:
                        continue
                    if not self.store.owns(other):
                        markers.append(self._marker(rel, node, other, "external_authority"))
                        continue
                    view = self.store.entity(other, as_of)
                    if view is None or not self._in_scope(view, active_scope):
                        continue
                    # Permission before anything else: a protected entity is never
                    # counted, ranked, budgeted or pointed at by a marker.
                    if not self.policy.decide(view, caller).allowed:
                        if depth <= max_hops:
                            excluded.append({"id": other, "reason": "excluded_by_policy"})
                        excluded_ids.add(other)
                        continue
                    if depth > max_hops:
                        markers.append(self._marker(rel, node, other, "hop_budget_exceeded"))
                        continue
                    hops[other] = depth
                    views[other] = view
                    nxt.append(other)
            frontier = nxt
        # A marker per boundary target is enough.
        markers = list({(m["boundaryEntityId"], m["targetStubId"]): m for m in markers}.values())

        # projection ----------------------------------------------------------
        entities = []
        for eid, depth in sorted(hops.items(), key=lambda kv: (eid_rank(kv[0], focus), kv[1], kv[0])):
            if depth == 0:
                continue
            entities.append(self._project(views[eid], perspective, depth))
        anchor = self._project(root, perspective, None)

        def assemble_subgraph(ents: List[Dict[str, Any]]) -> Dict[str, Any]:
            ids = {anchor["id"]} | {e["id"] for e in ents}
            rels = [
                self._relationship(r) for r in self.store.relationships
                if r["sourceId"] in ids and r["targetId"] in ids
            ]
            rels += [
                self._relationship(r) for r in self.store.relationships
                if (r["sourceId"] in ids and not self.store.owns(r["targetId"]))
                or (r["targetId"] in ids and not self.store.owns(r["sourceId"]))
            ]
            return {
                "rootAnchor": anchor,
                "entities": ents,
                "relationships": rels,
                "continuationMarkers": [m for m in markers if m["boundaryEntityId"] in ids],
            }

        # budget (RFC 0004) ---------------------------------------------------
        budget = req.budget
        budget_hint = "budget"
        if budget is None and req.budgetCeilingTokens is not None:
            budget, budget_hint = {"ceiling": req.budgetCeilingTokens, "unit": "tokens"}, "budgetCeilingTokens"
        budget_used = None
        if budget is not None:
            if self.supports(budget_hint) and budget.get("unit") in BUDGET_UNITS:
                unit, ceiling = budget["unit"], int(budget["ceiling"])
                kept: List[Dict[str, Any]] = []
                for ent in entities:  # already ranked: focus entities first, then nearest
                    if measure(assemble_subgraph(kept + [ent]), unit) <= ceiling:
                        kept.append(ent)
                    else:
                        excluded.append({"id": ent["id"], "reason": "dropped_by_budget"})
                entities = kept
                used = measure(assemble_subgraph(entities), unit)
                budget_used = {"amount": used, "unit": unit, "method": "estimated" if unit == "tokens" else "exact"}
                notes = []
                if used > ceiling:
                    notes.append("The anchor alone is larger than the ceiling; it is returned whole.")
                if unit == "tokens" and budget.get("tokenizer"):
                    notes.append(f"Tokens are estimated as characters / 4; tokenizer {budget['tokenizer']} is not available.")
                handling[budget_hint] = {"status": "partially_applied", "note": " ".join(notes)} if notes else {"status": "applied"}
            else:
                handling[budget_hint] = {"status": "not_supported"}

        subgraph = assemble_subgraph(entities)

        # disclosure ----------------------------------------------------------
        mode = req.disclosureMode or "verbose"
        if req.disclosureMode is not None:
            handling["disclosureMode"] = {"status": "applied"} if self.supports("disclosureMode") else {"status": "not_supported"}
            if not self.supports("disclosureMode"):
                mode = "verbose"
        excluded_out = self._disclose(excluded, mode)

        included = [{"id": anchor["id"], "state": "confirmed_fact", **({"version": root.version} if root.version else {})}]
        included += [
            {"id": e["id"], "state": "confirmed_fact", **({"version": views[e["id"]].version} if views[e["id"]].version else {})}
            for e in entities
        ]

        envelope: Dict[str, Any] = {
            "caxVersion": SPEC_VERSION,
            "envelopeId": f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, self.endpoint + '#' + key)}",
            "timestamp": _iso(now),
            "asOfTime": _iso(as_of or now),
            "perspective": perspective,
        }
        hub = [v.recorded_at for v in views.values() if v.recorded_at]
        if hub:
            envelope["hubAsOf"] = _iso(max(hub))
        if req.question is not None:
            envelope["question"] = req.question
        if scope:
            envelope["scope"] = scope
        envelope["compiledFor"] = {k: v for k, v in {
            "principal": caller.principal,
            "actor": caller.actor,
            "roles": caller.roles or None,
            "scopes": caller.scopes or None,
            "authMethod": caller.auth_method,
        }.items() if v is not None}
        if handling:
            envelope["requestHandling"] = handling
        envelope["sourceCapabilities"] = self.capabilities
        constraints: Dict[str, Any] = {"maxHops": max_hops, "disclosureMode": mode}
        if req.budgetCeilingTokens is not None:
            constraints["budgetCeilingTokens"] = req.budgetCeilingTokens
        if req.budget is not None:
            constraints["budget"] = req.budget
        envelope["constraints"] = constraints
        envelope["manifest"] = {"included": included, "excluded": excluded_out}
        if budget_used is not None:
            envelope["manifest"]["budgetUsed"] = budget_used
        envelope["subGraph"] = subgraph
        envelope["fingerprint"] = fingerprint(envelope)
        return envelope

    # helpers ---------------------------------------------------------------
    @staticmethod
    def _in_scope(view: EntityView, scope: Dict[str, Any]) -> bool:
        if "locations" in scope and view.location and view.location not in scope["locations"]:
            return False
        if "organizations" in scope and view.organization and view.organization not in scope["organizations"]:
            return False
        if "regulatoryRegimes" in scope and view.regulatory_regimes and not set(view.regulatory_regimes) & set(scope["regulatoryRegimes"]):
            return False
        return True

    @staticmethod
    def _project(view: EntityView, perspective: str, hop: Optional[int]) -> Dict[str, Any]:
        facets = dict(view.facets)
        if perspective == "BusinessConsumer":
            for k in BUSINESS_REDACTED_FACETS:
                facets.pop(k, None)
        out: Dict[str, Any] = {"id": view.id, "type": view.type, "domain": view.domain}
        if view.name:
            out["name"] = view.name
        if view.description:
            out["description"] = view.description
        if hop is not None:
            out["hopDistance"] = hop
        out["facets"] = facets
        return out

    @staticmethod
    def _relationship(r: Dict[str, Any]) -> Dict[str, Any]:
        return {k: r[k] for k in ("sourceId", "targetId", "predicate", "verificationState", "confidence", "annotations") if k in r}

    def _marker(self, rel: Dict[str, Any], boundary: str, target: str, reason: str) -> Dict[str, Any]:
        return {
            "edgePredicate": rel["predicate"],
            "boundaryEntityId": boundary,
            "targetStubId": target,
            "resolutionUri": self.resolution_uri(target),
            "reasonTruncated": reason,
        }

    @staticmethod
    def _disclose(excluded: List[Dict[str, Any]], mode: str) -> List[Dict[str, Any]]:
        if mode == "opaque_filtered":
            return []
        if mode == "count_only":
            counts: Dict[str, int] = {}
            for e in excluded:
                counts[e["reason"]] = counts.get(e["reason"], 0) + 1
            return [{"reason": r, "disclosure": "count_only", "count": n} for r, n in sorted(counts.items())]
        return [dict(e, disclosure="verbose") for e in excluded]


def eid_rank(entity_id: str, focus: List[str]) -> int:
    return 0 if entity_id in focus else 1
