# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""Load the Wolfpack retail demo: three providers, shared principals and policies."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional

from .policy import Caller, RolePolicy
from .provider import Provider
from .store import FileStore

DEMO_DIR = Path(__file__).resolve().parents[3] / "demo" / "retail"


def load_callers(demo_dir: Path = DEMO_DIR) -> Dict[str, Caller]:
    data = json.loads((demo_dir / "principals.json").read_text())
    return {
        p["principal"]: Caller(
            principal=p["principal"],
            roles=p["roles"],
            location=p.get("location"),
            default_perspective=p.get("defaultPerspective"),
        )
        for p in data["principals"]
    }


def load_providers(demo_dir: Path = DEMO_DIR, clock=None) -> Dict[str, Provider]:
    federation = json.loads((demo_dir / "federation.json").read_text())["providers"]
    policy = RolePolicy.from_file(demo_dir / "policies.json")
    providers = {}
    for p in federation:
        kwargs = {"clock": clock} if clock else {}
        providers[p["id"]] = Provider(FileStore(demo_dir / "providers" / p["id"]), policy, federation, **kwargs)
    return providers


def caller(principal: str, actor: Optional[str] = None, demo_dir: Path = DEMO_DIR) -> Caller:
    c = load_callers(demo_dir)[principal]
    c.actor = actor
    return c
