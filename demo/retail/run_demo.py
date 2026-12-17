#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""Walk through the six Wolfpack demo scenes, explaining what each one proves.

    uv sync
    uv run python demo/retail/run_demo.py              # all six scenes, pausing after each
    uv run python demo/retail/run_demo.py --scene 3    # one scene
    uv run python demo/retail/run_demo.py --lines 60   # about 60 lines per page (default 40)
    uv run python demo/retail/run_demo.py --no-pause   # run straight through, no paging
    uv run python demo/retail/run_demo.py --json       # also print request and response bodies in full
    uv run python demo/retail/run_demo.py --save-svg out.svg   # keep a coloured copy
"""
import argparse
import asyncio
import json
import re
from dataclasses import asdict
from contextlib import AsyncExitStack
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "reference" / "python"), str(REPO / "sdk" / "python")]

try:
    from rich import box
    from rich.console import Console, Group
    from rich.markdown import Markdown
    from rich.panel import Panel
    from rich.rule import Rule
    from rich.syntax import Syntax
    from rich.table import Table
    from rich.text import Text
    from rich.tree import Tree
except ImportError:  # pragma: no cover
    sys.exit("This walkthrough needs the 'rich' package. Run `uv sync` from the repository root, then try again.")

from cax_reference import NotFound, SubGraphRequest  # noqa: E402
from cax_reference.provider import DEFAULT_MAX_HOPS  # noqa: E402
from cax_reference.consumer import Directory, assemble  # noqa: E402
from cax_reference.demo import caller, load_callers, load_providers  # noqa: E402
from cax_reference.mcp_server import capability_document  # noqa: E402
from cax_reference.aggregator import Aggregator  # noqa: E402

NET_REVENUE = "urn:wolfpack:sem:metric:net_revenue"
ORDERS_EU = "urn:wolfpack:lin:dataset:sales.orders_eu"
REVENUE_DAILY = "urn:wolfpack:lin:dataset:finance.revenue_daily"
EU_CLV = "urn:wolfpack:sem:metric:eu_customer_lifetime_value"
NET_REV_BI = "urn:wolfpack:bi:metric:net_rev"

console = Console(record=True)
P = load_providers()
SEM, LIN, BI = P["semantic"], P["lineage"], P["bi"]
SHOW_JSON = False

STATUS_STYLE = {
    "applied": "green",
    "partially_applied": "yellow",
    "not_supported": "red",
    "overridden_by_policy": "magenta",
}
VERIFY_STYLE = {
    "verifiedByLineage": "green",
    "declaredDependency": "cyan",
    "unverifiedException": "red",
    "promised": "yellow",
}


# ---------------------------------------------------------------- helpers
NAMES = {p["principal"]: p["name"] for p in
         json.loads((REPO / "demo/retail/principals.json").read_text())["principals"]}


def short(entity_id: str) -> str:
    """kind:name, so the metric and the glossary term (both 'net_revenue') stay distinct."""
    return ":".join(entity_id.split(":")[-2:])


def label(e) -> str:
    return f"{e.get('name', short(e['id']))} [dim]({short(e['id'])})[/]"


def first_name(principal: str) -> str:
    return NAMES.get(principal, principal).split()[0]


def scene_header(number: int, title: str, proves: str):
    console.print()
    console.print(Rule(f"[bold]Scene {number}: {title}", style="bright_blue"))
    console.print(Panel(Markdown(proves), title="What this proves", title_align="left",
                        border_style="bright_blue", box=box.ROUNDED))


def step(text: str):
    console.print(f"\n[bold bright_white]▶ {text}[/]")


def notice(points):
    body = Markdown("\n".join(f"- {p}" for p in points))
    console.print(Panel(body, title="What to notice", title_align="left", border_style="green", box=box.ROUNDED))


def request_args(req: SubGraphRequest) -> dict:
    return {k: v for k, v in asdict(req).items() if v is not None}


def provider_name(provider) -> str:
    return provider.store.provider["name"] if hasattr(provider, "store") else provider.name


def show_request(who, provider, req: SubGraphRequest, *, actor=None,
                 transport="called in process here; the same call goes over MCP in scene 5"):
    """The request exactly as an agent sends it (an MCP tools/call), plus the defaults the provider fills in."""
    whos = [who] if isinstance(who, str) else who
    first = load_callers()[whos[0]]
    defaults = []
    if req.perspective is None:
        defaults.append(f"perspective = {first.default_perspective} [dim](the caller's default; each caller gets their own)[/]"
                        if len(whos) > 1 else f"perspective = {first.default_perspective} [dim](the caller's default)[/]")
    if req.maxHops is None:
        defaults.append(f"maxHops = {DEFAULT_MAX_HOPS} [dim](provider default)[/]")
    if req.asOfTime is None:
        defaults.append("asOfTime = now")
    if req.disclosureMode is None:
        defaults.append("disclosureMode = verbose")
    ident = ", then ".join(f"{NAMES.get(w, w)} ({w})" for w in whos)
    if actor:
        ident += f", acting through {actor}"
    parts = [
        Text.from_markup(f"[dim]to[/] {provider_name(provider)} [dim]({transport})[/]\n"
                         "[bold]tools/call[/] cax_get_context_subgraph [dim]with arguments:[/]"),
        Syntax(json.dumps(request_args(req), indent=2), "json", theme="ansi_dark", word_wrap=True),
        Text.from_markup("[dim]not sent, so the provider applies:[/] " + ("; ".join(defaults) if defaults else "nothing")),
        Text.from_markup(f"[dim]caller (from the transport's authentication, never an argument):[/] {ident}"),
    ]
    console.print(Panel(Group(*parts), title="Request", title_align="left", border_style="cyan", box=box.ROUNDED))


def summarize(env) -> Table:
    """The response at a glance, labelled with the envelope's own field names."""
    sg, man = env["subGraph"], env["manifest"]
    root = sg["rootAnchor"]
    t = Table(box=None, show_header=False, pad_edge=False)
    t.add_column(style="dim", no_wrap=True)
    t.add_column()
    version = next((i.get("version") for i in man["included"] if i["id"] == root["id"]), None)
    t.add_row("subGraph.rootAnchor", f"[bold]{root.get('name', short(root['id']))}[/] ({root['type']}"
              + (f", version {version}" if version else "") + ")")
    for alt in root.get("alternateIds", []):
        t.add_row("rootAnchor.alternateIds", f"[cyan]{alt.get('name', '')}[/] {short(alt['id'])} [dim]in {alt['system']}[/]")
    if sg["entities"]:
        hops = max(e["hopDistance"] for e in sg["entities"])
        t.add_row("subGraph.entities", f"{len(sg['entities'])} within {hops} hop{'s' if hops > 1 else ''}: "
                  + ", ".join(e.get("name", short(e["id"])) for e in sg["entities"]))
    else:
        t.add_row("subGraph.entities", "none")
    excluded = man["excluded"]
    if excluded:
        by_reason = {}
        for x in excluded:
            by_reason.setdefault(x["reason"], []).append(short(x["id"]) if "id" in x else f"{x.get('count', 1)} unnamed")
        t.add_row("manifest.excluded", "[red]" + "; ".join(f"{', '.join(v)} ({r})" for r, v in by_reason.items()) + "[/]")
    elif env["constraints"]["disclosureMode"] == "opaque_filtered":
        t.add_row("manifest.excluded", "[dim]not reported (opaque_filtered)[/]")
    else:
        t.add_row("manifest.excluded", "nothing")
    for m in sg.get("continuationMarkers", []):
        t.add_row("continuationMarkers", f"[yellow]{short(m['targetStubId'])}[/] ({m['reasonTruncated']})")
    used = man.get("budgetUsed")
    if used:
        ceiling = env["constraints"].get("budget", {}).get("ceiling")
        t.add_row("manifest.budgetUsed", f"{used['amount']}" + (f" of {ceiling}" if ceiling else "")
                  + f" {used['unit']} ({used['method']})")
    if env.get("overlaps"):
        counts = {}
        for o in env["overlaps"]:
            counts[o["resolution"]["status"]] = counts.get(o["resolution"]["status"], 0) + 1
        t.add_row("overlaps", ", ".join(f"[{'green' if k == 'resolved' else 'red'}]{n} {k}[/]" for k, n in counts.items()))
    if env.get("sources"):
        t.add_row("sources", "; ".join(f"{s['provider']} {s['fingerprint'][:8]}…" for s in env["sources"]))
    off = [f"{h} {o['status']}" for h, o in env.get("requestHandling", {}).items() if o["status"] != "applied"]
    if off:
        t.add_row("requestHandling", "[magenta]" + ", ".join(off) + "[/]")
    cf = env["compiledFor"]
    t.add_row("compiledFor", f"{NAMES.get(cf['principal'], cf['principal'])} ({cf['principal']})"
              + (f" via {cf['actor']}" if "actor" in cf else "") + f", authMethod {cf['authMethod']}")
    t.add_row("perspective", env["perspective"])
    t.add_row("asOfTime", env["asOfTime"])
    if "fingerprint" in env:
        t.add_row("fingerprint", f"{env['fingerprint']['algorithm']} {env['fingerprint']['value'][:16]}…")
    return t


def envelope_tree(env) -> Tree:
    """The sub-graph as a tree: root, then each entity under the hop that reached it."""
    sg = env["subGraph"]
    root = sg["rootAnchor"]
    tree = Tree(f"[bold]{label(root)}[/] [dim]anchor[/]")
    by_hop = {}
    for e in sg["entities"]:
        by_hop.setdefault(e["hopDistance"], []).append(e)
    for hop in sorted(by_hop):
        branch = tree.add(f"[dim]hop {hop}[/]")
        for e in by_hop[hop]:
            branch.add(label(e))
    for m in sg.get("continuationMarkers", []):
        tree.add(f"[yellow]↪ continues at[/] {short(m['targetStubId'])} "
                 f"[dim]({m['reasonTruncated']}, {m['resolutionUri'].split('/subgraph/')[0]})[/]")
    return tree


def manifest_table(env) -> Table:
    t = Table(box=box.SIMPLE_HEAD, show_edge=False, pad_edge=False)
    t.add_column("Manifest")
    t.add_column("Item")
    t.add_column("Detail", style="dim")
    for i in env["manifest"]["included"]:
        t.add_row("[green]included[/]", short(i["id"]), f"v{i['version']}" if "version" in i else "")
    excluded = env["manifest"]["excluded"]
    for x in excluded:
        what = short(x["id"]) if "id" in x else f"{x.get('count', 1)} item(s)"
        t.add_row("[red]excluded[/]", what, f"{x['reason']} ({x.get('disclosure', 'verbose')})")
    if not excluded:
        t.add_row("[dim]excluded[/]", "[dim]nothing reported[/]", f"disclosureMode={env['constraints']['disclosureMode']}")
    return t


def handling_table(env) -> Table:
    t = Table(box=box.SIMPLE_HEAD, show_edge=False, pad_edge=False)
    t.add_column("Request hint")
    t.add_column("Status")
    t.add_column("Note", style="dim")
    for hint, outcome in env.get("requestHandling", {}).items():
        style = STATUS_STYLE.get(outcome["status"], "white")
        note = outcome.get("note", "")
        if "requested" in outcome:
            note = f"asked for {outcome['requested']}. {note}".strip()
        t.add_row(hint, f"[{style}]{outcome['status']}[/]", note)
    return t


def show_response(env, *, title: str, detail=True, handling=False, manifest=True):
    """Every response gets a summary. The tree and tables follow when detail is wanted; --json adds the body."""
    parts = [summarize(env)]
    if detail:
        parts += [Text(""), envelope_tree(env)]
        if manifest:
            parts += [Text(""), manifest_table(env)]
        if handling and env.get("requestHandling"):
            parts += [Text(""), handling_table(env)]
    console.print(Panel(Group(*parts), title=title, title_align="left", border_style="white", box=box.ROUNDED))
    if SHOW_JSON:
        console.print(Panel(Syntax(json.dumps(env, indent=2, ensure_ascii=False), "json", theme="ansi_dark",
                                   word_wrap=True), title=f"{title}: full JSON", title_align="left",
                            border_style="dim", box=box.ROUNDED))


def restatement_of(env):
    facet = env["subGraph"]["rootAnchor"]["facets"].get("ossie.metric.v1", {})
    for ext in facet.get("nonportable_extensions", []):
        if "restatement" in ext.get("data", {}):
            return ext["vendor_name"], ext["data"]["restatement"]
    return None, None


CAST = [
    ("user:ana", "1 (through her finance copilot), 2, 3, 4, 6"),
    ("user:marta", "2, 3, 5"),
    ("user:dev", "1, 3, 4"),
    ("user:priya", "4"),
]
SCENE_POINTS = [
    ("1", "Grounding plus policy", "The governed definition before and after a restatement, with its meaning, shaped for the caller's perspective."),
    ("2", "Honest exclusions", "Same request, different rights: each caller is told what was left out."),
    ("3", "Replay, caching, fingerprints, budgets", "A past answer replayed exactly; a fingerprint shows when two answers match; budgets name their unit; missing history is reported."),
    ("4", "Federation", "Two providers, one picture; each applies its own policy."),
    ("5", "Discovery over MCP", "A new consumer learns each provider's capabilities and vocabulary, and sees which hints were honoured."),
    ("6", "Two names for one metric", "An aggregator links copies held under different ids, says who decided they match, and shows where they disagree and which value won."),
]


def intro():
    console.print(Panel(Markdown(
        "# Wolfpack Outfitters: CAX in six scenes\n\n"
        "Wolfpack is a fictional outdoor-gear retailer selling in the US and the EU. Its context lives "
        "with **three providers that share no database**, and scene 6 adds an aggregator that merges what they hold. Four people ask for context, one of them through an "
        "agent. Each scene makes one point about what CAX adds on top of a plain tool call.\n\n"
        "Each request is shown as the MCP call an agent sends, with the defaults the provider fills in. Each "
        "response is summarised under the envelope's own field names. Run with `--json` to see every response "
        "body in full."),
        border_style="bright_blue", box=box.DOUBLE))
    callers = load_callers()
    people = Table(title="Who is asking", box=box.ROUNDED, title_justify="left")
    for col in ("Principal", "Name", "Roles", "Location", "Default perspective", "Appears in scenes"):
        people.add_column(col)
    for pid, scenes in CAST:
        c = callers[pid]
        people.add_row(c.principal, NAMES.get(pid, ""), ", ".join(c.roles), c.location or "",
                       c.default_perspective or "", scenes)
    console.print(people)
    console.print("  [dim]An agent acts for a person and never holds more rights than that person. "
                  "Identity comes from the transport (OAuth 2.1 for MCP); the demo stands in for it, so "
                  "envelopes record authMethod 'demo'.[/]")
    provs = Table(title="Who holds the context", box=box.ROUNDED, title_justify="left")
    for col in ("Provider", "Authoritative for", "History", "Holds"):
        provs.add_column(col)
    holds = {"semantic": "metrics, glossary terms, stewards", "lineage": "datasets, jobs, usage policies",
             "bi": "dashboards and the metrics they show"}
    for pid, p in P.items():
        doc = capability_document(p)
        provs.add_row(doc["provider"]["name"], ", ".join(doc["authority"]["idPrefixes"]),
                      doc["temporalCompleteness"], holds[pid])
    console.print(provs)
    plan = Table(title="The six scenes", box=box.ROUNDED, title_justify="left")
    for col in ("#", "Scene", "The point it makes"):
        plan.add_column(col)
    for row in SCENE_POINTS:
        plan.add_row(*row)
    console.print(plan)


# ---------------------------------------------------------------- scenes
def scene1():
    scene_header(1, "Grounding plus policy", (
        "An agent asking about **Net Revenue** gets the *governed* definition: which version is current, why "
        "it changed, what it means, who owns it, and where its data comes from. It does not get physical "
        "details a business reader should not see. A plain catalog tool returns a description; it cannot say "
        "which version an answer came from or what this caller may see."))
    question = {"text": "What was Wolfpack's net revenue for Q3 2026?"}
    sept = SubGraphRequest(NET_REVENUE, asOfTime="2026-09-30T00:00:00Z", question=question)
    step("30 September: Ana's finance copilot asks about Net Revenue while preparing the Q3 close.")
    show_request("user:ana", SEM, sept, actor="agent:finance-copilot")
    before = SEM.get_subgraph(sept, caller("user:ana", "agent:finance-copilot"))
    show_response(before, title="Response on 30 September", detail=False)

    step("Today: the copilot asks the same question again. In between, Finance restated the metric.")
    now = SubGraphRequest(NET_REVENUE, question=question)
    show_request("user:ana", SEM, now, actor="agent:finance-copilot")
    env = SEM.get_subgraph(now, caller("user:ana", "agent:finance-copilot"))
    show_response(env, title="Response today")

    def version(e):
        return next(i["version"] for i in e["manifest"]["included"] if i["id"] == NET_REVENUE)

    def sql(e):
        return e["subGraph"]["rootAnchor"]["facets"]["ossie.metric.v1"]["expression"]["sql"]

    vendor, rs = restatement_of(env)
    t = Table(box=box.SIMPLE_HEAD, title="The restatement, as the two responses show it", title_justify="left")
    t.add_column("")
    t.add_column(f"30 September (v{version(before)})")
    t.add_column(f"Today (v{version(env)})")
    t.add_row("[dim]definition[/]", before["subGraph"]["rootAnchor"]["description"],
              env["subGraph"]["rootAnchor"]["description"])
    t.add_row("[dim]Ossie expression.sql[/]",
              sql(before).replace("+ SUM(giftcard_breakage)", "[yellow]+ SUM(giftcard_breakage)[/]"), sql(env))
    t.add_row("[dim]restatement[/]", "[dim]none[/]",
              f"[yellow]{rs['reason']}[/], effective {rs['effective']} [dim](Ossie vendor extension {vendor})[/]"
              if rs else "[dim]none[/]")
    console.print(t)

    root = env["subGraph"]["rootAnchor"]
    m = root["facets"]["ossie.metric.v1"]
    d = Table(box=None, show_header=False, pad_edge=False)
    d.add_column(style="dim")
    d.add_column()
    d.add_row("use", m["ai_context"]["instructions"])
    for r in (r for r in env["subGraph"]["relationships"] if r["sourceId"] == NET_REVENUE):
        if r["predicate"] == "hasMeaning":
            term = next(e for e in env["subGraph"]["entities"] if e["id"] == r["targetId"])
            d.add_row("meaning (hasMeaning →)", f"{label(term)}: {term.get('description', '')}")
        if r["predicate"] == "ownedBy":
            owner = next(e for e in env["subGraph"]["entities"] if e["id"] == r["targetId"])
            d.add_row("owner (ownedBy →)", owner.get("name", short(owner["id"])))
    console.print(Panel(d, title="What else the copilot can now tell Ana", title_align="left",
                        border_style="white", box=box.ROUNDED))

    step("The physical table behind it, asked for by Ana (business reader) and by Devon (data engineer).")
    biz = LIN.get_subgraph(SubGraphRequest(REVENUE_DAILY, perspective="BusinessConsumer"), caller("user:ana"))
    eng = LIN.get_subgraph(SubGraphRequest(REVENUE_DAILY, perspective="TechnicalBuilder"), caller("user:dev"))
    t = Table(box=box.SIMPLE_HEAD)
    t.add_column("Caller")
    t.add_column("perspective")
    t.add_column("connectionString in finance.revenue_daily?")
    for who, e in (("Ana", biz), ("Devon", eng)):
        has = "connectionString" in e["subGraph"]["rootAnchor"]["facets"]
        t.add_row(who, e["perspective"], "[yellow]kept[/]" if has else "[green]removed[/]")
    console.print(t)
    if SHOW_JSON:
        show_response(biz, title="Response to Ana (BusinessConsumer)", detail=False)
        show_response(eng, title="Response to Devon (TechnicalBuilder)", detail=False)
    notice([
        "The same question gets **v1** on 30 September and **v2** today, and each response records the version "
        "it used. Anyone checking the Q3 close can see it was built on v1; an agent quoting Q3 revenue today uses v2.",
        "The response says *why* v2 exists: the restatement's reason and effective date travel in the Ossie metric's "
        "vendor extension, next to the formula and the agent guidance (`ai_context`).",
        "The definition is a real **Apache Ossie Metric**, not a CAX-specific format, and links to its **glossary "
        "term** with `hasMeaning`, so the agent gets the business meaning as well as the formula.",
        "The physical table belongs to the other provider, so the response **points to it** with a continuation "
        "marker instead of guessing.",
        "`compiledFor` records that each response was compiled for Ana through her copilot: identity, never a token.",
        "Perspective shapes the answer: `BusinessConsumer` strips connection strings; `TechnicalBuilder` keeps them.",
    ])


def scene2():
    scene_header(2, "Different callers, honest exclusions", (
        "The **same request** returns what each caller may see, and each response says what was left out, "
        "in as much detail as policy allows. A protected item never leaks through an error message."))
    req = SubGraphRequest(ORDERS_EU, maxHops=1)
    step("Ana (US analyst) and Marta (EU analyst, cleared for EU personal data) send the same request.")
    show_request(["user:ana", "user:marta"], LIN, req)
    show_response(LIN.get_subgraph(req, caller("user:ana")), title="Response to Ana")
    show_response(LIN.get_subgraph(req, caller("user:marta")), title="Response to Marta")

    step("Ana again, under the two stricter disclosure modes.")
    t = Table(box=box.SIMPLE_HEAD)
    t.add_column("disclosureMode")
    t.add_column("What Ana's response says about the excluded item")
    t.add_row("verbose", "[red]dataset:crm.customers_eu[/], excluded_by_policy")
    for mode in ("count_only", "opaque_filtered"):
        e = LIN.get_subgraph(SubGraphRequest(ORDERS_EU, maxHops=1, disclosureMode=mode), caller("user:ana"))
        x = e["manifest"]["excluded"]
        t.add_row(mode, f"{x[0]['count']} item(s), {x[0]['reason']}" if x else "[dim]nothing at all[/]")
    console.print(t)

    step("Ana asks for a protected metric, then for one that does not exist.")
    for anchor in (EU_CLV, "urn:wolfpack:sem:metric:no_such_metric"):
        try:
            SEM.get_subgraph(SubGraphRequest(anchor), caller("user:ana"))
            outcome = "[yellow]returned[/]"
        except NotFound:
            outcome = "[red]not found[/]"
        console.print(f"  {short(anchor):36} → {outcome}")
    notice([
        "One usage policy lets Marta see EU customer data and keeps it from Ana. Ana is **told** something was "
        "excluded and why, so her agent does not read the gap as 'nothing there'.",
        "Three disclosure levels: `verbose` names the item, `count_only` gives a count, `opaque_filtered` says "
        "nothing (for when even a count is sensitive).",
        "A protected anchor and a missing anchor get the **same** answer, so errors leak nothing.",
    ])


def scene3():
    scene_header(3, "As-of replay, caching, fingerprints and budgets", (
        "What an agent was told can be **replayed exactly**, even after a definition changed. Caching is safe because "
        "callers with different rights never share a cached answer, and a fingerprint shows when two answers "
        "carry the same content. Budgets state their unit. A source that cannot replay says so."))
    step("Scene 1 showed that Net Revenue was v1 on 30 September. Ana replays that answer, twice, "
         "and Marta asks the same.")
    sept = SubGraphRequest(NET_REVENUE, asOfTime="2026-09-30T00:00:00Z")
    show_request(["user:ana", "user:marta"], SEM, sept)

    def cached(who):
        hits = SEM.cache_hits
        env = SEM.get_subgraph(sept, caller(who))
        return env, SEM.cache_hits > hits

    first, _ = cached("user:ana")
    again, hit = cached("user:ana")
    _, marta_hit = cached("user:marta")
    yes, no = "[green]yes[/]", "[yellow]no[/]"
    console.print(f"  Ana, repeated:        served from cache {yes if hit else no}, identical response "
                  f"{yes if first == again else no}")
    marta_env, _ = cached("user:marta")
    console.print(f"  Marta, same request:  served from cache {yes if marta_hit else no} "
                  "[dim](her rights differ, so she gets her own entry)[/]")
    same = marta_env["fingerprint"]["value"] == first["fingerprint"]["value"]
    console.print(f"  Same content for both? fingerprint {first['fingerprint']['value'][:12]}… vs "
                  f"{marta_env['fingerprint']['value'][:12]}… → {yes if same else no}")

    step("A budget in a stated unit: Devon's agent can take 1,800 characters of the Data Platform's graph.")
    breq = SubGraphRequest(REVENUE_DAILY, maxHops=2, budget={"ceiling": 1800, "unit": "characters"})
    show_request("user:dev", LIN, breq)
    show_response(LIN.get_subgraph(breq, caller("user:dev")), title="Response to Devon, within budget", detail=False)

    step("Ana asks the Data Platform, which keeps no history, for a table as of 30 September.")
    lreq = SubGraphRequest(REVENUE_DAILY, asOfTime="2026-09-30T00:00:00Z")
    show_request("user:ana", LIN, lreq)
    env = LIN.get_subgraph(lreq, caller("user:ana"))
    show_response(env, title="Response from a current-state-only source", handling=True, manifest=False)
    notice([
        "A repeated request is a cache hit and returns an **identical** response: replay is deterministic. The "
        "cache key includes the caller's rights, so Ana and Marta never share an entry.",
        "The **fingerprint** (SHA-256 over the canonical JSON of the content) is the same for Ana and Marta because "
        "they were told the same thing. It identifies content, not the caller or the time, so agents and caches can "
        "tell whether two answers really differ.",
        "A **budget** names its unit (tokens, characters or bytes). The response reports how much it used and what "
        "it dropped; characters and bytes are exact and can be re-checked.",
        "The Data Platform **says** it cannot replay (`asOfTime: not_supported`) and answers as of now, so the "
        "agent knows this is not a replay.",
    ])


def scene4():
    scene_header(4, "Federation across two providers", (
        "Context that lives in two systems is assembled into one picture. Each provider stays authoritative "
        "for its own items and applies its own policy. Most organisations keep definitions in one place and "
        "lineage in another, so a protocol that assumes a single source fails at the first real deployment."))
    directory = Directory.in_process(list(P.values()), capability_document)

    def provider_for(item_id):
        return next(p.store.provider["name"] for p in P.values()
                    if any(item_id.startswith(px) for px in capability_document(p)["authority"]["idPrefixes"]))

    def show_assembly(who, anchor):
        result = assemble(directory, anchor, caller(who))
        for env in result.envelopes:
            show_response(env, title=f"Response to {first_name(who)} from "
                          f"{provider_for(env['subGraph']['rootAnchor']['id'])}", detail=False)
        graph = Tree(f"[bold]Assembled graph for {first_name(who)}[/]")
        for rel in result.relationships:
            style = VERIFY_STYLE.get(rel["verificationState"], "white")
            graph.add(f"{short(rel['sourceId'])} [dim]─{rel['predicate']}→[/] {short(rel['targetId'])}  "
                      f"[{style}]{rel['verificationState']}[/]")
        console.print(Panel(graph, border_style="white", box=box.ROUNDED))

    step("Devon asks where Net Revenue comes from. The consumer starts at the provider that owns it and "
         "follows its marker to the other one.")
    show_request("user:dev", SEM, SubGraphRequest(NET_REVENUE), transport="sent by a federating consumer")
    show_assembly("user:dev", NET_REVENUE)

    step("Priya, the privacy officer, audits EU Customer Lifetime Value. It is built from EU personal data, "
         "which both providers protect.")
    show_request("user:priya", SEM, SubGraphRequest(EU_CLV), transport="sent by a federating consumer")
    show_assembly("user:priya", EU_CLV)
    try:
        assemble(directory, EU_CLV, caller("user:ana"))
        ana = "[yellow]returned[/]"
    except NotFound:
        ana = "[red]not found[/] [dim](the metric itself is protected, so the walk never starts)[/]"
    console.print(f"  The same request from Ana → {ana}")
    notice([
        "The Metrics provider stops where its authority ends and emits a marker (`external_authority`) naming "
        "the Data Platform; the consumer follows it and keeps **both** responses, so each manifest stays visible.",
        "Edge labels show how far to trust each link: metric→table is only *declared*, the pipeline links are "
        "*verified by lineage*.",
        "Policy is applied by the provider that owns each item: Priya's EU clearance opens both halves of the "
        "graph, while Ana gets nothing, not even a hint the metric exists.",
    ])


def scene5():
    scene_header(5, "Discovery over MCP", (
        "A consumer that has never seen these providers learns what each one can do from the "
        "**capability document** the provider publishes, reads every name in it through the shared "
        "**CAX vocabulary**, routes the request, and can tell exactly which parts of it were honoured."))
    asyncio.run(_scene5())


async def _scene5():
    from mcp.client.client import Client

    from cax_reference.discovery import call_subgraph, discover, explain_hints, fetch_vocabulary_extensions, load_json
    from cax_reference.mcp_server import build_server

    caps_schema = load_json(REPO / "spec" / "cax-v0.2-capabilities.schema.json")
    vocabulary = load_json(REPO / "spec" / "cax-v0.2-vocabulary.json")
    callers = load_callers()
    # In process, the server cannot see a real token, so the demo tells it who the
    # transport authenticated. Over HTTP this comes from MCP authorization.
    servers = {pid: build_server(p, callers, identify=lambda: caller("user:marta")) for pid, p in P.items()}

    async with AsyncExitStack() as stack:
        sessions = {pid: await stack.enter_async_context(Client(srv)) for pid, srv in servers.items()}

        step("Each provider is responsible for its own capability document. It serves it as the MCP "
             "resource cax://capabilities. The consumer connects and reads it from every provider.")
        directory = await discover(sessions, schema=caps_schema)
        lin_doc = directory.documents()[1]
        console.print(Panel(Syntax(json.dumps(lin_doc, indent=2), "json", theme="ansi_dark", word_wrap=True),
                            title="cax://capabilities from the Data Platform (read over MCP)",
                            title_align="left", border_style="white", box=box.ROUNDED))
        console.print("  [green]✓[/] every document matches [bold]spec/cax-v0.2-capabilities.schema.json[/]")

        step("The lists are not free text. Every name comes from the CAX vocabulary "
             "(spec/VOCABULARY.md), so the consumer knows what each one means.")
        t = Table(box=box.ROUNDED, title="Request hints the Data Platform honours, read through the vocabulary",
                  title_justify="left")
        t.add_column("Hint", style="bold")
        t.add_column("Meaning")
        for term in explain_hints(lin_doc, vocabulary):
            t.add_row(term.name, term.meaning if term.known else f"[red]{term.meaning}[/]")
        console.print(t)
        tc = lin_doc["temporalCompleteness"]
        console.print(f"  temporalCompleteness [bold]{tc}[/]: {vocabulary['temporalCompleteness'][tc]}")

        step("A provider can also publish its own dictionary. The Metrics provider's document links to one "
             "(vocabularyExtensions → cax://vocabulary): its entity types, and where its business glossary is.")
        sem_doc = directory.documents()[0]
        ext = (await fetch_vocabulary_extensions(sessions["semantic"], sem_doc,
                                                 load_json(REPO / "spec" / "cax-v0.2-vocabulary-extension.schema.json")))[0]
        et = Table(box=box.ROUNDED, title="cax://vocabulary from Metrics & Glossary", title_justify="left")
        for col in ("Entity type", "Domain", "Meaning"):
            et.add_column(col)
        for name, d in ext["entityTypes"].items():
            et.add_row(name, d["domain"], d["meaning"])
        console.print(et)
        console.print(f"  Glossary terms live under [bold]{ext['glossary']['idPrefix']}[/]; metrics point to them "
                      f"with [cyan]hasMeaning[/]: {vocabulary['predicates']['hasMeaning']}")

        step("Routing uses only the documents: an item goes to the provider whose authority covers its id.")
        r = Table(box=box.ROUNDED)
        for col in ("Item", "Routed to", "Because its id starts with"):
            r.add_column(col)
        for item in (NET_REVENUE, REVENUE_DAILY, "urn:other:thing"):
            entry = directory.entry_for_anchor(item)
            if entry is None:
                r.add_row(short(item), "[red]nobody[/]", "no provider claims it")
            else:
                doc = entry[0]
                r.add_row(short(item), doc["provider"]["name"],
                          next(px for px in doc["authority"]["idPrefixes"] if item.startswith(px)))
        console.print(r)

        step("Marta's agent calls the tool over MCP with a perspective this provider does not know, a question, "
             "and a scope it only partly supports.")
        req = SubGraphRequest(
            REVENUE_DAILY,
            perspective="urn:example:perspective:ClinicalReviewer",
            question={"text": "Is EU revenue complete for Q3?"},
            scope={"locations": ["EU"], "organizations": ["Finance"]},
        )
        show_request("user:marta", LIN, req, transport="over MCP")
        _, session = directory.entry_for_anchor(REVENUE_DAILY)
        env = await call_subgraph(session, REVENUE_DAILY, perspective=req.perspective, question=req.question,
                                  scope=req.scope)
        show_response(env, title="Response to Marta (over MCP)", handling=True, manifest=False)

    notice([
        "**Where documents come from:** each provider publishes its own, at cax://capabilities over MCP or as "
        "the CAX extension in an A2A Agent Card. No CAX-specific registry is needed.",
        "**How to read them:** every list is drawn from the CAX vocabulary. A name that is not in it must start "
        "with x_, so a consumer can always tell a standard term from an extension. The conformance suite checks "
        "this (CT-14).",
        "**Context about the context:** a provider can link its own dictionary and glossary, so a consumer can look up "
        "any provider-specific type or x_ name, and follow hasMeaning to the business definition of an item.",
        "Each hint in the request is reported back as applied, partially applied or not supported (CT-11): "
        "the unknown perspective fell back to a known one, and the scope was honoured only in part.",
    ])


def scene6():
    scene_header(6, "Two names for one metric", (
        "The same thing often lives in several systems under different ids, and the copies drift. Here the BI "
        "team's dashboard shows **Net Rev**, a copy of Net Revenue that still uses the formula from *before* the "
        "Q3 restatement. A **context aggregator** links the two, says who decided they are the same, "
        "keeps the governed values, and reports every disagreement instead of hiding it. CAX carries the outcome "
        "of matching; the matching itself is done outside the protocol (RFC 0005)."))
    directory = Directory.in_process(list(P.values()), capability_document)
    agg = Aggregator.from_file(directory, REPO / "demo" / "retail" / "aggregator.json")
    caps = agg.capability_document()

    step("Ana's agent finds Net Rev on the executive dashboard and asks the BI provider about it directly.")
    req = SubGraphRequest(NET_REV_BI)
    show_request("user:ana", BI, req)
    direct = BI.get_subgraph(req, caller("user:ana"))
    show_response(direct, title="Response to Ana from Wolfpack Dashboards", detail=False)
    sql = direct["subGraph"]["rootAnchor"]["facets"]["ossie.metric.v1"]["expression"]["sql"]
    console.print(f"  The dashboard's formula: [yellow]{sql}[/]")
    console.print("  [dim]Nothing in this answer says it is a stale copy of a governed metric.[/]")

    step("The aggregator publishes its own capability document, like any provider. It names the providers it "
         "aggregates, and promises no more than its weakest source.")
    console.print(f"  [dim]sourceTier[/] {caps['sourceTier']}   [dim]temporalCompleteness[/] {caps['temporalCompleteness']}   "
                  f"[dim]supportedRequestHints[/] {', '.join(caps['supportedRequestHints'])}\n"
                  "  [dim]aggregates[/] " + "; ".join(a['name'] for a in caps['aggregates']))

    step("She asks the aggregator instead, with the same id. It asks each provider for its own view, as Ana, "
         "then merges them.")
    show_request("user:ana", agg, req, transport="called in process; the aggregator is a CAX provider like any other")
    env = agg.get_subgraph(req, caller("user:ana"))
    show_response(env, title="Response to Ana from the Wolfpack Context Aggregator", detail=False)

    same = next(r for r in env["subGraph"]["relationships"] if r["predicate"] == "sameAs")
    a = same["assertion"]
    console.print(Panel(Text.from_markup(
        f"{short(same['sourceId'])} [cyan]─sameAs→[/] {short(same['targetId'])}\n"
        f"[dim]assertion.assertedBy[/] {a['assertedBy']}\n[dim]assertion.method[/]     {a['method']}\n"
        f"[dim]assertion.rule[/]       {a['rule']}\n[dim]assertion.assertedAt[/] {a['assertedAt']}"),
        title="Who decided these are the same, and how", title_align="left", border_style="cyan", box=box.ROUNDED))

    t = Table(title="overlaps: where the two copies disagree", title_justify="left", box=box.ROUNDED)
    t.add_column("attribute", overflow="fold", max_width=24)
    t.add_column("candidates (✓ = survivor)")
    t.add_column("resolution")
    for o in env["overlaps"]:
        res = o["resolution"]
        cands = "\n".join(
            f"{'[green]✓[/] ' if c['from'] == res.get('survivorFrom') else '  '}{short(c['from'])}: {c['value']}"
            for c in o["candidates"])
        if res["status"] == "resolved":
            how = f"[green]resolved[/]\n[dim]{res['rule']}[/]"
        else:
            how = f"[red]conflict[/]\n[dim]{res['rule']}; the attribute is left out[/]"
        t.add_row(o["attribute"], cands, how)
    console.print(t)

    step("Asking the aggregator with the governed id gives the same answer, whichever id the agent happened to hold.")
    by_governed = agg.get_subgraph(SubGraphRequest(NET_REVENUE), caller("user:ana"))
    match = by_governed["fingerprint"]["value"] == env["fingerprint"]["value"]
    console.print(f"  fingerprint by {short(NET_REV_BI)}: {env['fingerprint']['value'][:16]}…\n"
                  f"  fingerprint by {short(NET_REVENUE)}: {by_governed['fingerprint']['value'][:16]}…  "
                  + ("[green]same content[/]" if match else "[red]different[/]"))

    step("Ana asks the aggregator about EU Customer Lifetime Value, which the Metrics provider hides from her.")
    try:
        agg.get_subgraph(SubGraphRequest(EU_CLV), caller("user:ana"))
        outcome = "[yellow]returned[/]"
    except NotFound:
        outcome = "[red]not found[/] [dim](the aggregator asks as Ana, so the provider's policy still holds)[/]"
    console.print(f"  The aggregator → {outcome}")
    notice([
        "**One survivor, every name:** the governed metric comes back with `alternateIds`, so an agent holding "
        "the dashboard's id knows what it is looking at. The dashboard's item stays in the graph, linked by `sameAs`.",
        "**Who said so:** `sameAs` must carry an assertion (CT-17). A steward's decision and a model's guess look "
        "different, so a consumer can weigh them, and a wrong link can be traced and challenged.",
        "**Survivorship, shown:** the governed formula wins by a named rule, and the stale one is still listed. The "
        "display name has no rule, so it is reported as a **conflict** and left out rather than guessed.",
        "**Provenance:** `sources` cites both provider envelopes by fingerprint, so the merged answer can be "
        "audited against what each provider said. The aggregator never sees more than the caller may see.",
    ])


SCENES = [scene1, scene2, scene3, scene4, scene5, scene6]


ANSI = re.compile(r"\x1b\[[0-9;]*m")


def blocks(lines):
    """Split rendered output into whole blocks, so a panel, table or tree is never cut in two.

    A block ends when a box closes (╰ ╚) or before a step (▶) or rule (─) outside any box.
    A title line just above a box stays with it.
    """
    out, current, depth = [], [], 0
    for line in lines:
        plain = ANSI.sub("", line).rstrip()
        if depth == 0 and current and plain.startswith(("▶", "─")):
            out.append(current)
            current = []
        current.append(line)
        if plain.startswith(("╭", "╔")):
            depth += 1
        elif plain.startswith(("╰", "╚")) and depth:
            depth -= 1
            if depth == 0:
                out.append(current)
                current = []
    if current:
        out.append(current)
    return out


def pages(lines, size):
    """Group whole blocks into pages of about `size` lines. Only a block taller than a page is split."""
    page = []
    for block in blocks(lines):
        if page and len(page) + len(block) > size:
            yield page
            page = []
        while len(block) > size:
            if page:
                yield page
                page = []
            yield block[:size]
            block = block[size:]
        page += block
    if page:
        yield page


def main():
    global SHOW_JSON
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scene", type=int, choices=range(1, 7), help="run one scene only")
    ap.add_argument("--no-pause", action="store_true",
                    help="run straight through; by default the demo shows a page at a time and waits after each scene")
    ap.add_argument("--lines", type=int, default=40, metavar="N",
                    help="about how many lines per page (default 40); pages break between diagrams, never inside one")
    ap.add_argument("--json", action="store_true", help="also print each request and response body in full")
    ap.add_argument("--save-svg", metavar="PATH", help="also save the coloured output as an SVG image")
    args = ap.parse_args()
    SHOW_JSON = args.json
    # Page and pause only when someone is at a terminal: piped output, CI and --save-svg run straight through.
    pause = not args.no_pause and not args.save_svg and sys.stdin.isatty() and sys.stdout.isatty()

    def ask(prompt):
        answer = console.input(f"[dim]{prompt}[/] ").strip().lower()
        if answer == "q":
            sys.exit(0)
        return answer

    def show(part, what_next):
        """Run one part of the demo. When pausing, show its output a page at a time."""
        if not pause:
            part()
            return
        with console.capture() as cap:
            part()
        chunks = list(pages(cap.get().splitlines(), max(args.lines, 10)))
        for n, page in enumerate(chunks, 1):
            sys.stdout.write("\n".join(page) + "\n")
            sys.stdout.flush()
            if n < len(chunks):
                if ask(f"── page {n} of {len(chunks)}: Enter for more, s to show the rest, q to stop ──") == "s":
                    sys.stdout.write("\n".join(line for p in chunks[n:] for line in p) + "\n")
                    break
        ask(f"Press Enter for {what_next}, or q then Enter to stop…")

    chosen = [SCENES[args.scene - 1]] if args.scene else SCENES
    show(intro, "the first scene")
    for i, scene in enumerate(chosen):
        show(scene, "the next scene" if i < len(chosen) - 1 else "the end")
    console.print()
    console.print(Rule("[dim]See demo/README.md for diagrams of each scene, and reference/python/tests for the same scenes as tests"))
    if args.save_svg:
        console.save_svg(args.save_svg, title="CAX demo: Wolfpack Outfitters")


if __name__ == "__main__":
    main()
