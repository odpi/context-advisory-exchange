# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""A reference aggregator: identity correlation, deduplication and survivorship (RFC 0005).

An aggregator is a consumer that serves what it assembles as a provider. It

* asks each provider for its own view of an item, with the caller's identity, so every
  provider still applies its own policy and the aggregate never widens access;
* correlates items that different providers hold under different ids, using an identity
  map that someone else maintains (a steward, a matching service, a master-data hub);
* merges them into one surviving entity that lists its other ids (alternateIds) and links
  to each of them with sameAs, saying who asserted it and how;
* compares chosen attributes, and where the correlated items disagree, applies a
  survivorship rule or reports an unresolved conflict (overlaps);
* cites the envelopes it was built from (sources), by envelopeId and fingerprint.

CAX carries the outcome of matching. The matching itself stays outside the protocol."""
from __future__ import annotations

import copy
import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from cax_sdk.fingerprint import fingerprint

from .consumer import Directory
from .policy import Caller
from .provider import NotFound, SubGraphRequest

_MISSING = object()


def _get(obj: Any, pointer: str) -> Any:
    cur = obj
    for part in [p.replace("~1", "/").replace("~0", "~") for p in pointer.lstrip("/").split("/")]:
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return _MISSING
    return cur


def _set(obj: Dict[str, Any], pointer: str, value: Any) -> None:
    parts = [p.replace("~1", "/").replace("~0", "~") for p in pointer.lstrip("/").split("/")]
    cur = obj
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


def _remove(obj: Dict[str, Any], pointer: str) -> None:
    parts = [p.replace("~1", "/").replace("~0", "~") for p in pointer.lstrip("/").split("/")]
    cur = obj
    for part in parts[:-1]:
        cur = cur.get(part, {})
    cur.pop(parts[-1], None)


class Aggregator:
    """Serves merged, deduplicated sub-graphs. Behaves like a provider: get_subgraph(req, caller)."""

    def __init__(self, directory: Directory, config: Dict[str, Any]):
        self.directory = directory
        self.config = config
        self.endpoint = config["endpoint"]
        self.name = config["name"]

    @classmethod
    def from_file(cls, directory: Directory, path: Path) -> "Aggregator":
        return cls(directory, json.loads(Path(path).read_text()))

    # ------------------------------------------------------------------ helpers
    def correlation_for(self, entity_id: str) -> Optional[Dict[str, Any]]:
        return next((c for c in self.config.get("correlations", []) if entity_id in c["members"]), None)

    def _endpoint_for(self, entity_id: str) -> str:
        entry = self.directory.entry_for_anchor(entity_id)
        return entry[0]["endpoint"] if entry else "unknown"

    def _rule_for(self, attribute: str) -> Optional[Dict[str, Any]]:
        return next((r for r in self.config.get("survivorship", []) if r["attribute"] == attribute), None)

    # ------------------------------------------------------------------ discovery
    def capability_document(self) -> Dict[str, Any]:
        """What this aggregator publishes at cax://capabilities (RFC 0003, RFC 0005).

        It answers for every id its sources own, so authority.idPrefixes is their union;
        aggregates lists the sources, which stay authoritative. Its history is only as good
        as its weakest source, and it passes through only the hints every source honours."""
        docs = self.directory.documents()
        passthrough = ["perspective", "maxHops", "asOfTime", "disclosureMode"]
        weakest = ["current_only", "as_of_content_only", "bi_temporal"]
        doc: Dict[str, Any] = {
            "specVersion": "0.2.0",
            "vocabulary": "https://specs.odpi.org/cax/v0.2/vocabulary",
            "provider": {"id": self.config["id"], "name": self.name, "description": self.config["description"]},
            "endpoint": self.endpoint,
            "authority": {"idPrefixes": [px for d in docs for px in d["authority"]["idPrefixes"]]},
            "aggregates": [{"endpoint": d["endpoint"], "name": d["provider"]["name"]} for d in docs],
            "supportedPerspectives": sorted(set.intersection(*(set(d["supportedPerspectives"]) for d in docs))),
            "supportedRequestHints": [h for h in passthrough if all(h in d["supportedRequestHints"] for d in docs)],
            "supportedProfiles": sorted({p for d in docs for p in d.get("supportedProfiles", [])}),
            "supportedDomains": sorted({x for d in docs for x in d["supportedDomains"]}),
            "temporalCompleteness": min((d["temporalCompleteness"] for d in docs), key=weakest.index),
            "sourceTier": "Tier3_Aggregator",
            "fingerprints": True,
            "maxHopsLimit": 8,
            "mimeType": "application/vnd.cax.subgraph+json",
        }
        if "disclosureMode" in doc["supportedRequestHints"]:
            doc["supportedDisclosureModes"] = ["verbose", "count_only", "opaque_filtered"]
        return doc

    # ------------------------------------------------------------------ the call
    def get_subgraph(self, req: SubGraphRequest, caller: Caller) -> Dict[str, Any]:
        group = self.correlation_for(req.anchorId)
        members = group["members"] if group else [req.anchorId]
        survivor_id = group["survivor"] if group else req.anchorId

        # 1. Each provider answers for its own item, for this caller.
        views: Dict[str, Dict[str, Any]] = {}
        for member in members:
            provider = self.directory.for_anchor(member)
            if provider is None:
                continue
            try:
                views[member] = provider.get_subgraph(
                    SubGraphRequest(member, perspective=req.perspective, maxHops=req.maxHops,
                                    asOfTime=req.asOfTime, disclosureMode=req.disclosureMode), caller)
            except NotFound:
                continue  # that provider's policy hides it from this caller: so does the aggregate
        if survivor_id not in views:
            if not views:
                raise NotFound(req.anchorId)
            survivor_id = next(iter(views))
        base = views[survivor_id]

        # 2. The surviving entity, with the other ids it is known by.
        sg = copy.deepcopy(base["subGraph"])
        root = sg["rootAnchor"]
        others = [m for m in members if m in views and m != survivor_id]
        if others:
            root["alternateIds"] = [
                {"system": self._endpoint_for(m), "id": m,
                 **({"name": views[m]["subGraph"]["rootAnchor"]["name"]}
                    if views[m]["subGraph"]["rootAnchor"].get("name") else {})}
                for m in others
            ]

        # 3. Bring in each correlated item and its neighborhood, linked by sameAs.
        seen = {root["id"], *(e["id"] for e in sg["entities"])}
        for m in others:
            other = views[m]["subGraph"]
            o_root = other["rootAnchor"]
            if o_root["id"] not in seen:
                sg["entities"].append({**{k: v for k, v in o_root.items() if k != "alternateIds"}, "hopDistance": 1})
                seen.add(o_root["id"])
            for e in other["entities"]:
                if e["id"] not in seen:
                    sg["entities"].append({**e, "hopDistance": min(e["hopDistance"] + 1, 8)})
                    seen.add(e["id"])
            for r in other["relationships"]:
                if r not in sg["relationships"]:
                    sg["relationships"].append(r)
            for mk in other.get("continuationMarkers", []):
                if all(mk["targetStubId"] != x["targetStubId"] for x in sg.get("continuationMarkers", [])):
                    sg.setdefault("continuationMarkers", []).append(mk)
            sg["relationships"].append({
                "sourceId": survivor_id, "targetId": m, "predicate": "sameAs",
                "verificationState": "declaredDependency", "assertion": dict(group["assertion"]),
            })

        # 4. Where the correlated items disagree: survivorship, or an honest conflict.
        overlaps: List[Dict[str, Any]] = []
        for attribute in self.config.get("compare", []) if others else []:
            candidates = []
            for m in [survivor_id, *others]:
                value = _get(views[m]["subGraph"]["rootAnchor"], attribute)
                if value is not _MISSING:
                    candidates.append({"from": m, "provider": self._endpoint_for(m), "value": value})
            if len({json.dumps(c["value"], sort_keys=True) for c in candidates}) < 2:
                continue
            rule = self._rule_for(attribute)
            winner = next((c for c in candidates if rule and c["from"].startswith(rule["authority"])), None)
            if winner:
                _set(root, attribute, winner["value"])
                resolution = {"status": "resolved", "survivorFrom": winner["from"], "rule": rule["rule"]}
            else:
                _remove(root, attribute)
                resolution = {"status": "conflict", "rule": "No survivorship rule covers this attribute"}
            overlaps.append({"entityId": survivor_id, "attribute": attribute,
                             "candidates": candidates, "resolution": resolution})

        # 5. One manifest, citing every source envelope.
        manifest = {"included": [], "excluded": []}
        for view in views.values():
            for item in view["manifest"]["included"]:
                if all(item["id"] != x["id"] for x in manifest["included"]):
                    manifest["included"].append(item)
            for item in view["manifest"]["excluded"]:
                if item not in manifest["excluded"]:
                    manifest["excluded"].append(item)
        sources = [{"provider": self._endpoint_for(m), "envelopeId": v["envelopeId"],
                    "fingerprint": v["fingerprint"]["value"], "compiledFor": v["compiledFor"]["principal"]}
                   for m, v in views.items()]

        env = {k: copy.deepcopy(v) for k, v in base.items() if k not in ("subGraph", "manifest", "fingerprint")}
        env["envelopeId"] = "urn:uuid:" + str(uuid.uuid5(
            uuid.NAMESPACE_URL, self.endpoint + "#" + "|".join(s["fingerprint"] for s in sources)))
        env["sourceCapabilities"] = {**base["sourceCapabilities"], "sourceTier": "Tier3_Aggregator"}
        env["sources"] = sources
        if overlaps:
            env["overlaps"] = overlaps
        env["manifest"] = manifest
        env["subGraph"] = sg
        env["fingerprint"] = fingerprint(env, ["subGraph", "manifest", "overlaps"] if overlaps else ["subGraph", "manifest"])
        return env
