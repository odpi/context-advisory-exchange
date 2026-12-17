# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""Serve a reference provider over MCP (Python MCP SDK 2.x).

Identity: over streamable HTTP with MCP authorization, the caller is the subject of
the verified OAuth 2.1 access token. Over stdio there is no token; following the MCP
guidance for stdio servers, identity comes from the environment of the process that
launched the server (CAX_PRINCIPAL, and optionally CAX_ACTOR). Tool arguments never
carry identity or credentials.

Run the Wolfpack demo providers:

    python -m cax_reference.mcp_server semantic      # stdio
    python -m cax_reference.mcp_server lineage
    python -m cax_reference.mcp_server bi
    python -m cax_reference.mcp_server aggregator   # merges the others (RFC 0005)
"""
from __future__ import annotations

import json
import os
import sys
from typing import Any, Callable, Dict, Optional

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .policy import Caller
from .provider import NotFound, Provider, SubGraphRequest, WrongProvider

MIME = "application/vnd.cax.subgraph+json"


def caller_from_transport(directory: Dict[str, Caller]) -> Caller:
    """Work out who is calling from the transport, never from tool arguments."""
    try:
        from mcp.server.auth.middleware.auth_context import get_access_token

        token = get_access_token()
    except Exception:  # auth extras not installed
        token = None
    if token is not None:
        principal = token.subject or token.client_id
        known = directory.get(principal)
        roles = list((token.claims or {}).get("roles", [])) or (known.roles if known else [])
        return Caller(
            principal=principal,
            actor=token.client_id if token.subject else None,
            roles=roles,
            scopes=list(token.scopes),
            location=(known.location if known else None),
            auth_method="oauth2.1",
            default_perspective=(known.default_perspective if known else None),
        )
    principal = os.environ.get("CAX_PRINCIPAL")
    if not principal or principal not in directory:
        raise PermissionError("No authenticated caller: set CAX_PRINCIPAL for stdio, or use MCP authorization over HTTP.")
    base = directory[principal]
    return Caller(
        principal=base.principal,
        roles=list(base.roles),
        location=base.location,
        actor=os.environ.get("CAX_ACTOR"),
        auth_method="stdio-env",
        default_perspective=base.default_perspective,
    )


def build_server(provider: Provider, directory: Dict[str, Caller],
                 identify: Optional[Callable[[], Caller]] = None) -> MCPServer:
    identify = identify or (lambda: caller_from_transport(directory))
    server = MCPServer(
        name=f"cax-{provider.store.provider['id']}",
        description=provider.store.provider.get("description"),
        instructions="Context Advisory Exchange provider. Read cax://capabilities first to see which perspectives and request hints this provider honours.",
    )

    @server.resource("cax://capabilities", name="CAX capability document", mime_type="application/json")
    def capabilities() -> str:
        """What this provider serves and which request hints it honours."""
        return json.dumps(capability_document(provider), indent=2)

    if vocabulary_extension(provider) is not None:
        @server.resource(VOCABULARY_EXTENSION_URI, name="CAX vocabulary extension", mime_type="application/json")
        def vocabulary() -> str:
            """This provider's own dictionary: entity types, x_ names and its glossary."""
            return json.dumps(vocabulary_extension(provider), indent=2)

    @server.tool(name="cax_get_context_subgraph")
    def get_context_subgraph(
        anchorId: str,
        perspective: Optional[str] = None,
        maxHops: Optional[int] = None,
        asOfTime: Optional[str] = None,
        question: Optional[Dict[str, Any]] = None,
        scope: Optional[Dict[str, Any]] = None,
        budgetCeilingTokens: Optional[int] = None,
        disclosureMode: Optional[str] = None,
        budget: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Retrieve a bounded, perspective-filtered context sub-graph around an anchor entity,
        optionally shaped by a question and a scope. Returns a CAX 0.2 envelope."""
        req = SubGraphRequest(anchorId, perspective, maxHops, asOfTime, question, scope, budgetCeilingTokens,
                              disclosureMode, budget)
        try:
            return provider.get_subgraph(req, identify())
        except NotFound:
            raise ToolError(f"No entity {anchorId} is visible to you at this provider.") from None

    @server.tool(name="cax_continue_subgraph")
    def continue_subgraph(resolutionUri: str, additionalHops: int = 2, perspective: Optional[str] = None) -> Dict[str, Any]:
        """Expand a truncated branch by resolving a continuation marker's resolutionUri."""
        try:
            return provider.continue_subgraph(resolutionUri, identify(), additionalHops, perspective)
        except WrongProvider as e:
            raise ToolError(f"{e}. Resolve it at the provider that owns it.") from None
        except NotFound:
            raise ToolError("That entity is not visible to you at this provider.") from None

    return server


def build_aggregator_server(aggregator, directory: Dict[str, Caller],
                            identify: Optional[Callable[[], Caller]] = None) -> MCPServer:
    """Serve an aggregator (RFC 0005) over MCP, like any other provider.

    It has no cax_continue_subgraph: the continuation markers it returns point at the
    source providers that own the next items, and the consumer resolves them there."""
    identify = identify or (lambda: caller_from_transport(directory))
    server = MCPServer(
        name=f"cax-{aggregator.config['id']}",
        description=aggregator.config.get("description"),
        instructions="Context Advisory Exchange aggregator. Read cax://capabilities to see which providers it "
                     "aggregates. Answers merge items held under different ids and report overlaps.",
    )

    @server.resource("cax://capabilities", name="CAX capability document", mime_type="application/json")
    def capabilities() -> str:
        """What this aggregator serves, and which providers it assembles answers from."""
        return json.dumps(aggregator.capability_document(), indent=2)

    @server.tool(name="cax_get_context_subgraph")
    def get_context_subgraph(
        anchorId: str,
        perspective: Optional[str] = None,
        maxHops: Optional[int] = None,
        disclosureMode: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Retrieve a merged context sub-graph around an anchor: one surviving entity for items that several
        providers hold under different ids, with alternateIds, sameAs links, overlaps and sources."""
        req = SubGraphRequest(anchorId, perspective, maxHops, disclosureMode=disclosureMode)
        try:
            return aggregator.get_subgraph(req, identify())
        except NotFound:
            raise ToolError(f"No entity {anchorId} is visible to you through this aggregator.") from None

    return server


VOCABULARY = "https://specs.odpi.org/cax/v0.2/vocabulary"
DISCLOSURE_MODES = ["verbose", "count_only", "opaque_filtered"]


VOCABULARY_EXTENSION_URI = "cax://vocabulary"


def vocabulary_extension(provider: Provider) -> Optional[Dict[str, Any]]:
    """The provider's vocabulary extension (vocabulary.json beside provider.json), if it has one."""
    path = provider.store.directory / "vocabulary.json"
    return json.loads(path.read_text()) if path.exists() else None


def capability_document(provider: Provider) -> Dict[str, Any]:
    """The capability document this provider publishes (spec/cax-v0.2-capabilities.schema.json).

    The provider is responsible for it. This server serves it as the MCP resource
    cax://capabilities; an A2A agent would carry the same object as the params of the
    CAX extension in its Agent Card. Every name in it is defined in the CAX vocabulary."""
    p = provider.store.provider
    caps = p["sourceCapabilities"]
    doc: Dict[str, Any] = {
        "specVersion": "0.2.0",
        "vocabulary": VOCABULARY,
        "provider": {"id": p["id"], "name": p["name"]},
        "endpoint": p["endpoint"],
        "authority": {"idPrefixes": [p["idPrefix"]]},
        "supportedPerspectives": caps.get("supportedPerspectives", []),
        "supportedRequestHints": caps.get("supportedRequestHints", []),
        "supportedProfiles": caps.get("supportedProfiles", []),
        "supportedDomains": caps.get("supportedDomains", []),
        "temporalCompleteness": caps["temporalCompleteness"],
        "maxHopsLimit": 8,
        "mimeType": MIME,
    }
    if "description" in p:
        doc["provider"]["description"] = p["description"]
    if vocabulary_extension(provider) is not None:
        doc["vocabularyExtensions"] = [{
            "uri": VOCABULARY_EXTENSION_URI,
            "description": "This provider's own dictionary: its entity types and where its glossary is.",
        }]
    if "sourceTier" in caps:
        doc["sourceTier"] = caps["sourceTier"]
    if "disclosureMode" in doc["supportedRequestHints"]:
        doc["supportedDisclosureModes"] = list(DISCLOSURE_MODES)
    if "budget" in doc["supportedRequestHints"]:
        doc["supportedBudgetUnits"] = ["tokens", "characters", "bytes"]
    doc["fingerprints"] = True
    return doc


def main(argv=None) -> None:
    from .demo import load_callers, load_providers

    argv = argv if argv is not None else sys.argv[1:]
    name = argv[0] if argv else "semantic"
    providers = load_providers()
    if name == "aggregator":
        from .aggregator import Aggregator
        from .consumer import Directory
        from .demo import DEMO_DIR

        directory = Directory.in_process(list(providers.values()), capability_document)
        aggregator = Aggregator.from_file(directory, DEMO_DIR / "aggregator.json")
        build_aggregator_server(aggregator, load_callers()).run("stdio")
        return
    if name not in providers:
        raise SystemExit(f"unknown provider {name!r}; choose one of {sorted(providers) + ['aggregator']}")
    build_server(providers[name], load_callers()).run("stdio")


if __name__ == "__main__":
    main()
