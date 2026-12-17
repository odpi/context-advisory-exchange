# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""A minimal federating consumer.

It discovers providers from their capability documents, routes an anchor to the
provider that is authoritative for it, follows continuation markers that point to
other providers, and assembles one graph. It keeps each provider's envelope intact,
so the honesty manifest and requestHandling of every source stay visible."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from .policy import Caller
from .provider import Provider, SubGraphRequest


@dataclass
class Assembled:
    envelopes: List[Dict[str, Any]] = field(default_factory=list)
    entities: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    relationships: List[Dict[str, Any]] = field(default_factory=list)
    unresolved: List[Dict[str, Any]] = field(default_factory=list)

    def entity_ids(self) -> List[str]:
        return sorted(self.entities)


class Directory:
    """Providers known to the consumer, each with the capability document it published.

    Routing uses only the documents: an anchor goes to the provider whose
    authority.idPrefixes match it, and a continuation URI goes to the provider whose
    endpoint it starts with. A handle is whatever the consumer calls the provider
    through: an in-process Provider here, or an MCP client session (see discovery.py)."""

    def __init__(self, entries: List[Tuple[Dict[str, Any], Any]]):
        self.entries = list(entries)

    @classmethod
    def in_process(cls, providers: List[Provider],
                   capability_doc: Callable[[Provider], Dict[str, Any]]) -> "Directory":
        """Build a directory without a transport, for tests and the federation scene."""
        return cls([(capability_doc(p), p) for p in providers])

    def documents(self) -> List[Dict[str, Any]]:
        return [doc for doc, _ in self.entries]

    def entry_for_anchor(self, entity_id: str) -> Optional[Tuple[Dict[str, Any], Any]]:
        for doc, handle in self.entries:
            if any(entity_id.startswith(prefix) for prefix in doc["authority"]["idPrefixes"]):
                return doc, handle
        return None

    def for_anchor(self, entity_id: str) -> Optional[Any]:
        entry = self.entry_for_anchor(entity_id)
        return entry[1] if entry else None

    def for_uri(self, uri: str) -> Optional[Any]:
        for doc, handle in self.entries:
            if uri.startswith(doc["endpoint"] + "/"):
                return handle
        return None


def assemble(directory: Directory, anchor_id: str, caller: Caller, *, max_hops: int = 2,
             perspective: Optional[str] = None, follow: int = 2) -> Assembled:
    """Fetch the anchor's sub-graph and follow cross-provider markers up to `follow` times."""
    out = Assembled()
    provider = directory.for_anchor(anchor_id)
    if provider is None:
        raise LookupError(f"No known provider is authoritative for {anchor_id}")
    pending = [(provider, SubGraphRequest(anchorId=anchor_id, maxHops=max_hops, perspective=perspective))]
    seen = set()
    rounds = 0
    while pending and rounds <= follow:
        nxt = []
        for prov, req in pending:
            if req.anchorId in seen:
                continue
            seen.add(req.anchorId)
            env = prov.get_subgraph(req, caller)
            out.envelopes.append(env)
            sg = env["subGraph"]
            for ent in [sg["rootAnchor"], *sg["entities"]]:
                out.entities.setdefault(ent["id"], ent)
            for rel in sg["relationships"]:
                if rel not in out.relationships:
                    out.relationships.append(rel)
            for m in sg.get("continuationMarkers", []):
                if m.get("reasonTruncated") != "external_authority":
                    continue
                target = directory.for_uri(m["resolutionUri"])
                if target is None:
                    out.unresolved.append(m)
                    continue
                nxt.append((target, SubGraphRequest(anchorId=target.anchor_from_uri(m["resolutionUri"]),
                                                    maxHops=max_hops, perspective=perspective)))
        pending = nxt
        rounds += 1
    return out
