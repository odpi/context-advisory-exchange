# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""A small policy hook. Real deployments plug in their own policy decision point;
the provider only needs allow / deny for an entity and a caller."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Protocol

from .store import EntityView


@dataclass
class Caller:
    """Who the request is for. Established by the transport's authentication, never by
    request arguments."""

    principal: str
    roles: List[str] = field(default_factory=list)
    location: Optional[str] = None
    actor: Optional[str] = None
    scopes: List[str] = field(default_factory=list)
    auth_method: str = "demo"
    default_perspective: Optional[str] = None


@dataclass
class Decision:
    allowed: bool
    policy_id: Optional[str] = None


class PolicyHook(Protocol):
    def decide(self, entity: EntityView, caller: Caller) -> Decision: ...


class AllowAll:
    def decide(self, entity: EntityView, caller: Caller) -> Decision:
        return Decision(True)


class RolePolicy:
    """Evaluates policies of the form {id, permitRoles, permitLocations}."""

    def __init__(self, policies: Dict[str, dict]):
        self.policies = policies

    @classmethod
    def from_file(cls, path: Path) -> "RolePolicy":
        data = json.loads(Path(path).read_text())
        return cls({p["id"]: p for p in data["policies"]})

    def decide(self, entity: EntityView, caller: Caller) -> Decision:
        for pid in entity.policies:
            p = self.policies.get(pid)
            if p is None:
                # Unknown policy: fail closed.
                return Decision(False, pid)
            roles = p.get("permitRoles")
            if roles and not set(roles) & set(caller.roles):
                return Decision(False, pid)
            locations = p.get("permitLocations")
            if locations and caller.location not in locations:
                return Decision(False, pid)
        return Decision(True)
