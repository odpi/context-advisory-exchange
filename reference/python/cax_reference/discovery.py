# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""Discovery over MCP: how a consumer learns what each provider can do.

Each provider publishes a capability document (spec/cax-v0.2-capabilities.schema.json)
as the MCP resource cax://capabilities. The consumer reads it over the same MCP session
it will later call tools on, checks it against the schema, and reads every name in it
through the CAX vocabulary (spec/cax-v0.2-vocabulary.json), so it knows what each
request hint means before it sends one.

    async with Client(server_a) as a, Client(server_b) as b:
        directory = await discover({"metrics": a, "platform": b}, schema=load_json(...))
        session = directory.for_anchor(anchor_id)
        envelope = await call_subgraph(session, anchor_id, perspective="TechnicalBuilder")
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from .consumer import Directory

CAPABILITIES_URI = "cax://capabilities"
SUBGRAPH_TOOL = "cax_get_context_subgraph"


class InvalidCapabilityDocument(ValueError):
    pass


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(Path(path).read_text())


def check_document(doc: Dict[str, Any], schema: Optional[Dict[str, Any]] = None) -> None:
    """Reject a capability document that does not match the schema."""
    if schema is None:
        return
    import jsonschema

    errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(doc), key=lambda e: list(e.path))
    if errors:
        e = errors[0]
        where = "/".join(str(p) for p in e.path) or "(document)"
        raise InvalidCapabilityDocument(f"{e.message} at {where}")


async def fetch_capabilities(session: Any, schema: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Read cax://capabilities from one MCP session and check it."""
    result = await session.read_resource(CAPABILITIES_URI)
    doc = json.loads(result.contents[0].text)
    check_document(doc, schema)
    return doc


async def fetch_vocabulary_extensions(session: Any, doc: Dict[str, Any],
                                     schema: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Read the provider's own dictionaries that its capability document links to."""
    out = []
    for ref in doc.get("vocabularyExtensions", []):
        result = await session.read_resource(ref["uri"])
        ext = json.loads(result.contents[0].text)
        check_document(ext, schema)
        out.append(ext)
    return out


async def discover(sessions: Mapping[str, Any], schema: Optional[Dict[str, Any]] = None) -> Directory:
    """Build a Directory whose handles are MCP sessions, from documents read over MCP."""
    entries = []
    for _, session in sessions.items():
        entries.append((await fetch_capabilities(session, schema), session))
    return Directory(entries)


async def call_subgraph(session: Any, anchor_id: str, **arguments: Any) -> Dict[str, Any]:
    """Call cax_get_context_subgraph on the session the directory routed to."""
    args = {"anchorId": anchor_id, **{k: v for k, v in arguments.items() if v is not None}}
    res = await session.call_tool(SUBGRAPH_TOOL, args)
    if res.is_error:
        raise RuntimeError(res.content[0].text if res.content else "tool error")
    return res.structured_content.get("result", res.structured_content)


@dataclass
class Term:
    name: str
    known: bool
    meaning: str


def explain_hints(doc: Dict[str, Any], vocabulary: Dict[str, Any],
                  extensions: Optional[List[Dict[str, Any]]] = None) -> List[Term]:
    """Read each supported request hint through the vocabulary, then through the provider's
    own extensions. An x_ name nobody defines is unknown; any other unknown name is an error."""
    terms = []
    for name in doc.get("supportedRequestHints", []):
        entry = vocabulary["requestHints"].get(name)
        ext = next((e["requestHints"][name] for e in extensions or [] if name in e.get("requestHints", {})), None)
        if entry is not None:
            terms.append(Term(name, True, entry["meaning"]))
        elif ext is not None:
            terms.append(Term(name, True, ext["meaning"] + " (provider extension)"))
        elif name.split(".")[-1].startswith("x_"):
            terms.append(Term(name, False, "Extension: not defined by CAX. Treat as unknown."))
        else:
            terms.append(Term(name, False, "Not in the CAX vocabulary and not an x_ extension: invalid."))
    return terms
