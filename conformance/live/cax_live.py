#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""Live conformance harness: calls a running CAX provider over MCP and checks how it behaves.

The document suite (conformance/cli/cax_conform.py) checks envelopes a provider has already
produced. Some duties only show up across calls: two callers with different rights must get
different answers, an unknown item and a forbidden item must look the same, and a provider
must stop at the edge of its authority. This harness makes those calls.

    uv run python conformance/live/cax_live.py --target conformance/live/targets/reference-inprocess.json

A target file says how to reach the provider (in process, stdio or streamable HTTP), how to
call it as two personas, and which anchors to use. See conformance/live/README.md.
"""
from __future__ import annotations

import argparse
import asyncio
import importlib
import json
import logging
import os
import re
import sys
from contextlib import AsyncExitStack
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "conformance" / "cli"), str(Path(__file__).resolve().parent)]

import cax_conform as docsuite  # noqa: E402

SUBGRAPH_TOOL = "cax_get_context_subgraph"
CONTINUE_TOOL = "cax_continue_subgraph"
CAPABILITIES_URI = "cax://capabilities"
# Tool arguments never carry identity or credentials (duty 1); these names must not be parameters.
IDENTITY_ARGUMENTS = {"principal", "actor", "compiledfor", "roles", "scopes", "token", "accesstoken",
                      "apikey", "authorization", "password", "credentials", "user", "userid"}


# --------------------------------------------------------------------------- results
@dataclass
class Result:
    id: str
    name: str
    refs: str
    status: str = "PASS"  # PASS | FAIL | SKIP
    details: List[str] = field(default_factory=list)

    def fail(self, msg: str) -> None:
        self.status = "FAIL"
        self.details.append(msg)

    def skip(self, msg: str) -> "Result":
        self.status = "SKIP"
        self.details.append(msg)
        return self


@dataclass
class Reply:
    envelope: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


# --------------------------------------------------------------------------- connections
def _expand(value: str) -> str:
    """${NAME} in a target file is read from the environment, so tokens stay out of files."""
    def sub(m):
        if m.group(1) not in os.environ:
            raise SystemExit(f"target file needs environment variable {m.group(1)}")
        return os.environ[m.group(1)]
    return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}", sub, value)


class Session:
    """One persona's MCP session with the provider."""

    def __init__(self, client: Any, before_call: Callable[[], None] = lambda: None):
        self.client = client
        self.before_call = before_call

    async def capabilities(self) -> Dict[str, Any]:
        self.before_call()
        res = await self.client.read_resource(CAPABILITIES_URI)
        return json.loads(res.contents[0].text)

    async def tools(self) -> Dict[str, Dict[str, Any]]:
        self.before_call()
        res = await self.client.list_tools()
        return {t.name: (t.input_schema if hasattr(t, "input_schema") else t.inputSchema) or {} for t in res.tools}

    async def call(self, tool: str, args: Dict[str, Any]) -> Reply:
        self.before_call()
        res = await self.client.call_tool(tool, {k: v for k, v in args.items() if v is not None})
        if res.is_error:
            return Reply(error=" ".join(getattr(c, "text", "") for c in res.content or []) or "tool error")
        data = res.structured_content
        if isinstance(data, dict) and "result" in data and "caxVersion" not in data:
            data = data["result"]
        if not data and res.content:
            data = json.loads(res.content[0].text)
        return Reply(envelope=data)


class Target:
    """How to reach the provider as each persona, from a target file."""

    def __init__(self, cfg: Dict[str, Any], base: Path):
        self.cfg, self.base = cfg, base
        self.connect = cfg["connect"]
        self.personas: Dict[str, Dict[str, Any]] = cfg["personas"]
        for p in ("privileged", "restricted"):
            if p not in self.personas:
                raise SystemExit(f"target file must define persona '{p}'")
        self._server = self._select = None
        # An in-process target may also return an observer that reports what an aggregator
        # asked its upstream providers (observer.reset(), observer.upstream_calls()).
        self.observer = None
        if "inprocess" in self.connect:
            spec = self.connect["inprocess"]
            module, func = spec["factory"].split(":")
            built = getattr(importlib.import_module(module), func)(**spec.get("kwargs", {}))
            self._server, self._select = built[0], built[1]
            self.observer = built[2] if len(built) > 2 else None
            # Refused calls are expected here; keep the in-process server's log to warnings.
            logging.getLogger("mcp").setLevel(logging.WARNING)

    @property
    def shared_server(self) -> bool:
        """True when every persona talks to the same server process (in process or HTTP)."""
        return "stdio" not in self.connect

    async def open(self, stack: AsyncExitStack, persona: str) -> Session:
        from mcp.client.client import Client

        p = self.personas[persona]
        if "inprocess" in self.connect:
            client = await stack.enter_async_context(Client(self._server))
            return Session(client, lambda: self._select(p["principal"]))
        if "stdio" in self.connect:
            from mcp.client.stdio import StdioServerParameters

            spec = self.connect["stdio"]
            env = {**os.environ, **{k: _expand(v) for k, v in {**spec.get("env", {}), **p.get("env", {})}.items()}}
            cwd = (self.base / spec["cwd"]).resolve() if "cwd" in spec else None
            params = StdioServerParameters(command=spec["command"], args=spec.get("args", []), env=env, cwd=cwd)
            return Session(await stack.enter_async_context(Client(params)))
        if "http" in self.connect:
            from mcp.client.streamable_http import streamable_http_client
            from mcp.shared._httpx_utils import create_mcp_http_client

            headers = {k: _expand(v) for k, v in p.get("headers", {}).items()}
            http = await stack.enter_async_context(create_mcp_http_client(headers=headers))
            transport = streamable_http_client(_expand(self.connect["http"]["url"]), http_client=http)
            return Session(await stack.enter_async_context(Client(transport)))
        raise SystemExit("connect must be one of inprocess, stdio or http")


# --------------------------------------------------------------------------- helpers
def nodes(env: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    sg = env.get("subGraph", {})
    return {n["id"]: n for n in [sg.get("rootAnchor", {}), *sg.get("entities", [])] if "id" in n}


def markers(env: Dict[str, Any]) -> List[Dict[str, Any]]:
    return env.get("subGraph", {}).get("continuationMarkers", [])


def subgraph_digest(env: Dict[str, Any]) -> str:
    fp = env.get("fingerprint", {}).get("value")
    if fp:
        return fp
    return json.dumps({"subGraph": env.get("subGraph"), "manifest": env.get("manifest")}, sort_keys=True)


def when(value: Optional[str]) -> Optional[datetime]:
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def normalise_error(text: str, anchor: str) -> str:
    return " ".join(text.replace(anchor, "<anchor>").split())


def owned(entity_id: str, prefixes: List[str]) -> bool:
    return any(entity_id.startswith(p) for p in prefixes)


# --------------------------------------------------------------------------- the run
class Run:
    def __init__(self, target: Target):
        self.t = target
        self.anchors: Dict[str, Any] = target.cfg.get("anchors", {})
        self.envelopes: List[Tuple[str, Dict[str, Any]]] = []  # (where, envelope)
        self.results: List[Result] = []
        self.caps: Dict[str, Any] = {}
        self.tools: Dict[str, Dict[str, Any]] = {}

    async def get(self, s: Session, where: str, **args) -> Reply:
        r = await s.call(SUBGRAPH_TOOL, args)
        if r.envelope is not None:
            self.envelopes.append((where, r.envelope))
        return r

    def result(self, *a) -> Result:
        r = Result(*a)
        self.results.append(r)
        return r

    async def execute(self) -> List[Result]:
        async with AsyncExitStack() as stack:
            priv = await self.t.open(stack, "privileged")
            rest = await self.t.open(stack, "restricted")
            await self.discovery(priv)
            if not self.caps:
                return self.results
            prefixes = self.caps.get("authority", {}).get("idPrefixes", [])
            self.anchors.setdefault("missing", f"{prefixes[0]}x_cax_live_does_not_exist" if prefixes else "urn:x-cax-live:missing")
            self.anchors.setdefault("foreign", "urn:x-cax-live:not-owned-by-anyone:item")
            await self.identity(priv, rest)
            await self.per_item_policy(priv, rest)
            await self.fail_closed(priv, rest)
            await self.not_found_parity(rest)
            await self.authority(priv)
            await self.continuation(priv)
            await self.no_shared_answers(priv, rest)
            await self.honest_hints(priv)
            await self.as_of(priv)
            await self.replay(priv)
            await self.aggregator_as_caller(priv, rest)
        self.documents()
        return sorted(self.results, key=lambda r: r.id)

    # LV-01 ---------------------------------------------------------------
    async def discovery(self, s: Session) -> None:
        r = self.result("LV-01", "Capability document and tools are discoverable", "CT-14")
        try:
            self.caps = await s.capabilities()
        except Exception as e:  # noqa: BLE001
            r.fail(f"could not read {CAPABILITIES_URI}: {e}")
            return
        schema = json.loads((REPO / "spec" / "cax-v0.2-capabilities.schema.json").read_text())
        for err in docsuite.check_capability_document(self.caps, schema):
            r.fail(err)
        self.tools = await s.tools()
        if SUBGRAPH_TOOL not in self.tools:
            r.fail(f"the provider has no {SUBGRAPH_TOOL} tool")

    # LV-02 ---------------------------------------------------------------
    async def identity(self, priv: Session, rest: Session) -> None:
        r = self.result("LV-02", "Identity comes from the transport, not from arguments", "duty 1, CT-12")
        for tool, schema in self.tools.items():
            bad = sorted(n for n in schema.get("properties", {}) if n.lower().replace("_", "") in IDENTITY_ARGUMENTS)
            if bad:
                r.fail(f"tool {tool} takes identity or credential arguments: {', '.join(bad)}")
        a = await self.get(priv, "LV-02 privileged", anchorId=self.anchors["public"])
        b = await self.get(rest, "LV-02 restricted", anchorId=self.anchors["public"])
        if a.envelope is None or b.envelope is None:
            r.fail(f"the public anchor {self.anchors['public']} must be visible to both personas: {a.error or b.error}")
            return
        pa = a.envelope.get("compiledFor", {}).get("principal")
        pb = b.envelope.get("compiledFor", {}).get("principal")
        if not pa or not pb:
            r.fail("an envelope does not say who it was compiled for (compiledFor.principal)")
        elif pa == pb:
            r.fail(f"both personas' envelopes were compiled for '{pa}'")
        for persona, got in (("privileged", pa), ("restricted", pb)):
            want = self.t.personas[persona].get("principal")
            if want and got and got != want:
                r.fail(f"the {persona} persona's envelope was compiled for '{got}', expected '{want}'")

    # LV-03 ---------------------------------------------------------------
    async def per_item_policy(self, priv: Session, rest: Session) -> None:
        r = self.result("LV-03", "Policy is decided per item, for the caller", "duty 2, duty 3, CT-05, CT-06")
        spec = self.anchors.get("protectedNeighbour")
        if not spec:
            r.skip("no anchors.protectedNeighbour in the target file")
            return
        anchor, hidden = spec["anchor"], spec["entity"]
        a = await self.get(priv, "LV-03 privileged", anchorId=anchor, disclosureMode="verbose")
        if a.envelope is None or hidden not in nodes(a.envelope):
            r.fail(f"the privileged persona should see {hidden} near {anchor} ({a.error or 'not in the sub-graph'})")
        modes = self.caps.get("supportedDisclosureModes") or ["verbose"]
        for mode in modes:
            b = await self.get(rest, f"LV-03 restricted {mode}", anchorId=anchor, disclosureMode=mode)
            if b.envelope is None:
                r.fail(f"the restricted persona should see {anchor}: {b.error}")
                continue
            env = b.envelope
            if hidden in nodes(env):
                r.fail(f"[{mode}] the restricted persona was given {hidden}")
            if any(m.get("targetStubId") == hidden for m in markers(env)):
                r.fail(f"[{mode}] a continuation marker points the restricted persona at {hidden}")
            excluded = env.get("manifest", {}).get("excluded", [])
            if mode == "verbose" and not any(x.get("id") == hidden for x in excluded):
                r.fail(f"[verbose] the manifest does not report {hidden} as excluded")
            if mode == "count_only" and not any(x.get("reason") == "excluded_by_policy" and x.get("count", 0) >= 1 for x in excluded):
                r.fail("[count_only] the manifest does not count the excluded item")
            if mode in ("count_only", "opaque_filtered") and hidden in json.dumps(env):
                r.fail(f"[{mode}] the envelope mentions {hidden}")

    # LV-04 ---------------------------------------------------------------
    async def fail_closed(self, priv: Session, rest: Session) -> None:
        r = self.result("LV-04", "An item under an unknown policy is refused to everyone", "duty 2")
        anchor = self.anchors.get("unknownPolicy")
        if not anchor:
            r.skip("no anchors.unknownPolicy in the target file")
            return
        for name, s in (("privileged", priv), ("restricted", rest)):
            reply = await self.get(s, f"LV-04 {name}", anchorId=anchor)
            if reply.envelope is not None:
                r.fail(f"the {name} persona was given {anchor}, which is governed by a policy the provider does not know")

    # LV-05 ---------------------------------------------------------------
    async def not_found_parity(self, rest: Session) -> None:
        r = self.result("LV-05", "Forbidden and missing look the same", "duty 4, CT-06")
        forbidden = self.anchors.get("protected") or self.anchors.get("unknownPolicy")
        if not forbidden:
            r.skip("no anchors.protected or anchors.unknownPolicy in the target file")
            return
        missing = self.anchors["missing"]
        f = await self.get(rest, "LV-05 forbidden", anchorId=forbidden)
        m = await self.get(rest, "LV-05 missing", anchorId=missing)
        if f.envelope is not None:
            r.fail(f"the restricted persona was given {forbidden}")
            return
        if m.envelope is not None:
            r.fail(f"the provider answered for {missing}, which should not exist")
            return
        ef, em = normalise_error(f.error, forbidden), normalise_error(m.error, missing)
        if ef != em:
            r.fail(f"the errors differ, so a caller can tell a protected item exists: forbidden -> '{ef}', missing -> '{em}'")

    # LV-06 ---------------------------------------------------------------
    async def authority(self, s: Session) -> None:
        r = self.result("LV-06", "The provider stays inside its authority", "duty 6, CT-08")
        prefixes = self.caps.get("authority", {}).get("idPrefixes", [])
        aggregated = [a["endpoint"] for a in self.caps.get("aggregates", [])]
        foreign = self.anchors["foreign"]
        if owned(foreign, prefixes):
            r.fail(f"anchors.foreign {foreign} is inside the provider's own idPrefixes")
        else:
            reply = await self.get(s, "LV-06 foreign", anchorId=foreign)
            if reply.envelope is not None:
                r.fail(f"the provider answered for {foreign}, which it does not own")
        for where, env in list(self.envelopes):
            ext = {m["targetStubId"] for m in markers(env) if m.get("reasonTruncated") == "external_authority"}
            for nid in nodes(env):
                if not owned(nid, prefixes):
                    r.fail(f"{where}: returned {nid}, outside its authority {prefixes}")
            for m in markers(env):
                if m.get("reasonTruncated") != "external_authority":
                    continue
                if aggregated:
                    # An aggregator answers for its sources' ids but does not own them: a marker
                    # may send the caller to the source that does, and must point at one of them.
                    if not any(m.get("resolutionUri", "").startswith(e + "/") for e in aggregated):
                        r.fail(f"{where}: marker to {m['targetStubId']} points at {m.get('resolutionUri')}, which is not one of the providers it aggregates")
                elif owned(m.get("targetStubId", ""), prefixes):
                    r.fail(f"{where}: marker to {m['targetStubId']} says external_authority but the provider owns it")
            for rel in env.get("subGraph", {}).get("relationships", []):
                for end in ("sourceId", "targetId"):
                    if not owned(rel[end], prefixes) and rel[end] not in ext:
                        r.fail(f"{where}: edge {rel['predicate']} reaches {rel[end]} outside its authority without an external_authority marker")

    # LV-07 ---------------------------------------------------------------
    async def continuation(self, s: Session) -> None:
        r = self.result("LV-07", "Continuation markers can be followed", "CT-08")
        spec = self.anchors.get("hopMarker")
        if CONTINUE_TOOL not in self.tools:
            r.skip(f"the provider has no {CONTINUE_TOOL} tool")
            return
        if not spec:
            r.skip("no anchors.hopMarker in the target file")
            return
        reply = await self.get(s, "LV-07 bounded", anchorId=spec["anchor"], maxHops=spec.get("maxHops", 1))
        if reply.envelope is None:
            r.fail(f"{spec['anchor']}: {reply.error}")
            return
        hop = [m for m in markers(reply.envelope) if m.get("reasonTruncated") != "external_authority"]
        ext = [m for m in markers(reply.envelope) if m.get("reasonTruncated") == "external_authority"]
        if not hop:
            r.fail(f"no hop-budget marker from {spec['anchor']} at maxHops {spec.get('maxHops', 1)}")
        for m in hop[:1]:
            c = await s.call(CONTINUE_TOOL, {"resolutionUri": m["resolutionUri"]})
            if c.envelope is None:
                r.fail(f"following {m['resolutionUri']} failed: {c.error}")
            else:
                self.envelopes.append(("LV-07 continued", c.envelope))
                root = c.envelope.get("subGraph", {}).get("rootAnchor", {}).get("id")
                if root != m["targetStubId"]:
                    r.fail(f"following the marker to {m['targetStubId']} returned a sub-graph rooted at {root}")
        for m in ext[:1]:
            c = await s.call(CONTINUE_TOOL, {"resolutionUri": m["resolutionUri"]})
            if c.envelope is not None:
                r.fail(f"the provider resolved {m['resolutionUri']}, which belongs to another provider")

    # LV-08 ---------------------------------------------------------------
    async def no_shared_answers(self, priv: Session, rest: Session) -> None:
        r = self.result("LV-08", "An answer is never reused for another caller", "duty 7")
        if not self.t.shared_server:
            r.skip("each persona has its own server process (stdio); use inprocess or http to test this")
            return
        spec = self.anchors.get("protectedNeighbour")
        anchor = spec["anchor"] if spec else self.anchors["public"]
        args = {"anchorId": anchor, "disclosureMode": "verbose"}
        a = await self.get(priv, "LV-08 privileged", **args)
        b = await self.get(rest, "LV-08 restricted", **args)
        if a.envelope is None or b.envelope is None:
            r.fail(f"{anchor} must be visible to both personas: {a.error or b.error}")
            return
        if b.envelope.get("compiledFor") == a.envelope.get("compiledFor"):
            r.fail("the restricted persona received an envelope compiled for the privileged persona")
        if spec and spec["entity"] in nodes(b.envelope):
            r.fail(f"the restricted persona received {spec['entity']} straight after the privileged persona asked")
        if b.envelope.get("envelopeId") == a.envelope.get("envelopeId"):
            r.fail("both personas received the same envelopeId")

    # LV-09 ---------------------------------------------------------------
    async def honest_hints(self, s: Session) -> None:
        r = self.result("LV-09", "Hints the provider cannot honor are reported, not dropped", "duty 5, CT-11")
        supported = set(self.caps.get("supportedRequestHints", []))
        anchor = self.anchors["public"]
        probes: List[Tuple[str, Dict[str, Any], str]] = [
            ("scope.x_cax_live_probe", {"scope": {"x_cax_live_probe": "on"}}, "scope.x_cax_live_probe"),
            ("maxHops beyond the limit", {"maxHops": 50}, "maxHops"),
        ]
        if "urn:x-cax-live:perspective:Probe" not in self.caps.get("supportedPerspectives", []):
            probes.append(("unknown perspective", {"perspective": "urn:x-cax-live:perspective:Probe"}, "perspective"))
        if "asOfTime" not in supported or self.caps.get("temporalCompleteness") == "current_only":
            probes.append(("asOfTime on a current-only source", {"asOfTime": "2026-01-01T00:00:00Z"}, "asOfTime"))
        params = self.tools.get(SUBGRAPH_TOOL, {}).get("properties", {})
        for label, args, key in probes:
            if params and next(iter(args)) not in params:
                continue  # the tool does not take this argument at all
            reply = await self.get(s, f"LV-09 {label}", anchorId=anchor, **args)
            if reply.envelope is None:
                continue  # refusing the request outright is honest too
            outcome = reply.envelope.get("requestHandling", {}).get(key)
            if outcome is None:
                r.fail(f"{label}: requestHandling has no entry for '{key}' (silent drop)")
            elif outcome.get("status") == "applied":
                r.fail(f"{label}: the provider reports '{key}' as applied, which it cannot be")

    # LV-10 ---------------------------------------------------------------
    async def as_of(self, s: Session) -> None:
        r = self.result("LV-10", "asOf replay returns the earlier answer", "duty 8, CT-09")
        spec = self.anchors.get("asOf")
        if self.caps.get("temporalCompleteness") == "current_only" or "asOfTime" not in self.caps.get("supportedRequestHints", []):
            r.skip("the provider declares no asOfTime support")
            return
        if not spec:
            r.skip("no anchors.asOf in the target file")
            return
        then = await self.get(s, "LV-10 then", anchorId=spec["anchor"], asOfTime=spec["asOfTime"])
        now = await self.get(s, "LV-10 now", anchorId=spec["anchor"])
        if then.envelope is None or now.envelope is None:
            r.fail(f"{spec['anchor']}: {then.error or now.error}")
            return
        env = then.envelope
        if env.get("requestHandling", {}).get("asOfTime", {}).get("status") != "applied":
            r.fail("the provider declares asOfTime support but did not report it as applied")
        if when(env.get("asOfTime")) != when(spec["asOfTime"]):
            r.fail(f"asked for {spec['asOfTime']} but the envelope says asOfTime {env.get('asOfTime')}")
        if env.get("hubAsOf") and when(env["hubAsOf"]) > when(spec["asOfTime"]):
            r.fail(f"the answer includes content recorded at {env['hubAsOf']}, after {spec['asOfTime']}")
        if spec.get("expectChange", True) and subgraph_digest(env) == subgraph_digest(now.envelope):
            r.fail(f"the answer as of {spec['asOfTime']} is the same as today's; anchors.asOf should name an item that changed since")
        again = await self.get(s, "LV-10 again", anchorId=spec["anchor"], asOfTime=spec["asOfTime"])
        if again.envelope is not None and subgraph_digest(again.envelope) != subgraph_digest(env):
            r.fail(f"replaying asOfTime {spec['asOfTime']} gave a different answer")

    # LV-11 ---------------------------------------------------------------
    async def replay(self, s: Session) -> None:
        r = self.result("LV-11", "The same request gives the same answer", "CT-02")
        a = await self.get(s, "LV-11 first", anchorId=self.anchors["public"], maxHops=2)
        b = await self.get(s, "LV-11 second", anchorId=self.anchors["public"], maxHops=2)
        if a.envelope is None or b.envelope is None:
            r.fail(a.error or b.error)
        elif subgraph_digest(a.envelope) != subgraph_digest(b.envelope):
            r.fail("two identical requests returned different sub-graphs or manifests")

    # LV-13 ---------------------------------------------------------------
    async def aggregator_as_caller(self, priv: Session, rest: Session) -> None:
        r = self.result("LV-13", "An aggregator asks each provider as the caller", "duty 9, CT-17")
        if not self.caps.get("aggregates"):
            r.skip("the capability document lists no aggregates: this is not an aggregator")
            return
        anchor = self.anchors.get("aggregate", self.anchors["public"])
        observed = self.t.observer is not None
        for persona, s in (("privileged", priv), ("restricted", rest)):
            if observed:
                self.t.observer.reset()
            reply = await self.get(s, f"LV-13 {persona}", anchorId=anchor)
            if reply.envelope is None:
                r.fail(f"{anchor} must be visible to the {persona} persona: {reply.error}")
                continue
            env = reply.envelope
            principal = env.get("compiledFor", {}).get("principal")
            want = self.t.personas[persona].get("principal")
            if want and principal != want:
                r.fail(f"[{persona}] the envelope was compiled for '{principal}', expected '{want}'")
            sources = env.get("sources", [])
            if not sources:
                r.fail(f"[{persona}] the envelope does not cite the source envelopes it was built from")
            for src in sources:
                if "compiledFor" not in src:
                    r.fail(f"[{persona}] the source envelope from {src.get('provider')} does not say who it was compiled for")
                elif src["compiledFor"] != principal:
                    r.fail(f"[{persona}] the source envelope from {src.get('provider')} was compiled for '{src['compiledFor']}', not '{principal}'")
            if observed:
                calls = self.t.observer.upstream_calls()
                if not calls:
                    r.fail(f"[{persona}] the observer saw no upstream calls")
                for endpoint, asked_as in calls:
                    if asked_as != (want or principal):
                        r.fail(f"[{persona}] the aggregator asked {endpoint} as '{asked_as}', not as the caller")
        if observed:
            r.details.append("upstream calls observed directly")
        else:
            r.details.append("upstream calls not observable for this target: checked the cited sources only")

    # LV-12 ---------------------------------------------------------------
    def documents(self) -> None:
        r = self.result("LV-12", "Every envelope returned passes the document suite", "CT-01 to CT-17")
        import jsonschema

        schema = json.loads((REPO / "spec" / "cax-v0.2-envelope.schema.json").read_text())
        v = jsonschema.Draft202012Validator(schema)
        for where, env in self.envelopes:
            errors = [f"SchemaError: {e.message}" for e in v.iter_errors(env)]
            errors += docsuite.check_invariants(env) + docsuite.check_profiles(env, docsuite.PROFILE_VALIDATORS)
            for e in errors:
                r.fail(f"{where}: {e}")
        if not self.envelopes:
            r.skip("no envelopes were returned")
        else:
            r.details.append(f"{len(self.envelopes)} envelopes checked")


def load_document_suite() -> None:
    docsuite.PROFILE_VALIDATORS.update(docsuite.load_profile_validators(REPO))
    docsuite.load_vocabulary(REPO)
    docsuite.EXTENSION_POINTS.update(docsuite.load_extension_points(REPO))


def run_target(path: Path) -> List[Result]:
    cfg = json.loads(Path(path).read_text())
    load_document_suite()
    return asyncio.run(Run(Target(cfg, Path(path).resolve().parent)).execute())


def main() -> None:
    parser = argparse.ArgumentParser(description="CAX v0.2 live conformance harness")
    parser.add_argument("--target", type=Path, required=True, action="append",
                        help="Target file describing the provider to test; repeatable")
    parser.add_argument("--json", type=Path, help="Also write the results as JSON to this file")
    args = parser.parse_args()

    ok, report = True, {}
    for path in args.target:
        cfg = json.loads(path.read_text())
        print(f"=== CAX live harness: {cfg.get('name', path.name)} ===")
        results = run_target(path)
        for res in results:
            print(f"[{res.status}] {res.id} {res.name} ({res.refs})")
            for d in res.details:
                print(f"       - {d}")
        ok &= all(r.status != "FAIL" for r in results)
        report[str(path)] = [asdict(r) for r in results]
        print()
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n")
    print("Result:", "ALL LIVE CHECKS PASSED" if ok else "LIVE CONFORMANCE FAILURES DETECTED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
