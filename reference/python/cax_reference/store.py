# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""A file-backed metadata store: one directory per provider holding provider.json,
entities.json and relationships.json. Entities may carry a version history, which
lets a provider answer as of a past point in time."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@dataclass
class EntityView:
    """One entity as it stood at a given time."""

    id: str
    type: str
    domain: str
    name: Optional[str]
    description: Optional[str]
    facets: Dict[str, Any]
    version: Optional[int] = None
    recorded_at: Optional[datetime] = None
    location: Optional[str] = None
    organization: Optional[str] = None
    classification: str = "internal"
    regulatory_regimes: List[str] = field(default_factory=list)
    policies: List[str] = field(default_factory=list)


class FileStore:
    def __init__(self, directory: Path):
        self.directory = Path(directory)
        self.provider = json.loads((self.directory / "provider.json").read_text())
        self._entities = {e["id"]: e for e in json.loads((self.directory / "entities.json").read_text())["entities"]}
        self.relationships: List[Dict[str, Any]] = json.loads(
            (self.directory / "relationships.json").read_text()
        )["relationships"]

    @property
    def id_prefix(self) -> str:
        return self.provider["idPrefix"]

    def owns(self, entity_id: str) -> bool:
        return entity_id.startswith(self.id_prefix)

    def latest_recorded(self) -> Optional[datetime]:
        times = [parse_time(h["recordedAt"]) for e in self._entities.values() for h in e.get("history", [])]
        return max(times) if times else None

    def entity(self, entity_id: str, as_of: Optional[datetime] = None) -> Optional[EntityView]:
        """The entity as recorded at as_of (None means now). None if it did not exist yet."""
        raw = self._entities.get(entity_id)
        if raw is None:
            return None
        version = recorded = None
        description, facets = raw.get("description"), raw.get("facets", {})
        history = raw.get("history")
        if history:
            candidates = [h for h in history if as_of is None or parse_time(h["recordedAt"]) <= as_of]
            if not candidates:
                return None
            current = max(candidates, key=lambda h: parse_time(h["recordedAt"]))
            version, recorded = current["version"], parse_time(current["recordedAt"])
            description, facets = current.get("description", description), current.get("facets", {})
        return EntityView(
            id=raw["id"],
            type=raw["type"],
            domain=raw["domain"],
            name=raw.get("name"),
            description=description,
            facets=json.loads(json.dumps(facets)),
            version=version,
            recorded_at=recorded,
            location=raw.get("location"),
            organization=raw.get("organization"),
            classification=raw.get("classification", "internal"),
            regulatory_regimes=list(raw.get("regulatoryRegimes", [])),
            policies=list(raw.get("policies", [])),
        )

    def neighbours(self, entity_id: str) -> List[Dict[str, Any]]:
        """Relationships touching entity_id, in either direction."""
        return [r for r in self.relationships if entity_id in (r["sourceId"], r["targetId"])]
