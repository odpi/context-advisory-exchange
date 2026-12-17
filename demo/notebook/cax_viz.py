# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""Draw CAX sub-graphs for the walkthrough notebook.

One function, draw(), takes either a CAX envelope or an assembled federation result and
draws the graph left to right, by hops from the anchor:

- node colour says which provider is authoritative for the item (from its id prefix);
- a dashed grey node is where a continuation marker points: an item held by another provider, or past maxHops;
- a red dashed node is an item the manifest reports as excluded;
- edge style says how far to trust the link (verificationState), and sameAs is drawn in purple.
"""
from __future__ import annotations

import textwrap
from collections import deque

import matplotlib.pyplot as plt
import networkx as nx

PROVIDERS = {  # id prefix -> (label, colour)
    "urn:wolfpack:sem:": ("Metrics & Glossary", "#4C78A8"),
    "urn:wolfpack:lin:": ("Data Platform", "#F58518"),
    "urn:wolfpack:bi:": ("Dashboards", "#54A24B"),
}
EDGE_STYLE = {  # verificationState -> (colour, linestyle)
    "verifiedByLineage": ("#2E7D32", "solid"),
    "declaredDependency": ("#1F5FA8", "dashed"),
    "promised": ("#B8860B", "dotted"),
    "unverifiedException": ("#C62828", "dotted"),
}
SAME_AS = "#7B3FA0"
STUB, EXCLUDED = "#BDBDBD", "#E57373"


def _short(entity_id: str) -> str:
    return ":".join(entity_id.split(":")[-2:])


def _colour(entity_id: str) -> str:
    return next((c for px, (_, c) in PROVIDERS.items() if entity_id.startswith(px)), "#9E9E9E")


def _graph(result):
    """Nodes and edges from an envelope (dict) or an assembled result (has .entities)."""
    g = nx.DiGraph()
    if isinstance(result, dict):
        sg = result["subGraph"]
        anchor = sg["rootAnchor"]["id"]
        entities = [sg["rootAnchor"], *sg["entities"]]
        relationships = sg["relationships"]
        stubs = [(m["boundaryEntityId"], m["targetStubId"], m["edgePredicate"], m["reasonTruncated"])
                 for m in sg.get("continuationMarkers", [])]
        excluded = [(x["id"], x["reason"]) for x in result["manifest"]["excluded"] if "id" in x]
    else:
        anchor = next(iter(result.entities))
        entities = list(result.entities.values())
        relationships = result.relationships
        stubs, excluded = [], []
    for e in entities:
        g.add_node(e["id"], name=e.get("name", _short(e["id"])), kind="entity")
    for r in relationships:
        for end in (r["sourceId"], r["targetId"]):
            if end not in g:
                g.add_node(end, name=_short(end), kind="stub")
        g.add_edge(r["sourceId"], r["targetId"], predicate=r["predicate"],
                   state=r.get("verificationState", ""))
    for src, stub, predicate, reason in stubs:
        g.add_node(stub, name=_short(stub), kind="stub", reason=reason)
        g.add_edge(src, stub, predicate=predicate, state="marker")
    for x, reason in excluded:
        if x not in g:
            g.add_node(x, name=_short(x), kind="excluded", reason=reason)
    return g, anchor


def _layers(g, anchor):
    """Hops from the anchor, ignoring edge direction; unconnected nodes go one layer past the last."""
    hops, queue = {anchor: 0}, deque([anchor])
    und = g.to_undirected()
    while queue:
        n = queue.popleft()
        for m in und.neighbors(n):
            if m not in hops:
                hops[m] = hops[n] + 1
                queue.append(m)
    last = max(hops.values()) + 1
    return {n: hops.get(n, last) for n in g}


def _untangle(g, pos, layer):
    """Order each column by the average height of its neighbours in earlier columns, to cut crossings."""
    und = g.to_undirected()
    for col in sorted(set(layer.values()))[1:]:
        nodes = [n for n in g if layer[n] == col]
        slots = sorted((pos[n][1] for n in nodes), reverse=True)

        def weight(n):
            ys = [pos[m][1] for m in und.neighbors(n) if layer[m] < col]
            return sum(ys) / len(ys) if ys else -1e9
        for n, y in zip(sorted(nodes, key=weight, reverse=True), slots):
            pos[n] = (pos[n][0], y)
    return pos


REASON_LABEL = {"external_authority": "held by another provider", "hop_budget_exceeded": "past maxHops"}


def draw(result, title: str = "", *, width: float = 10.0):
    """Draw the sub-graph in an envelope, or the graph a federating consumer assembled."""
    g, anchor = _graph(result)
    layer = _layers(g, anchor)
    nx.set_node_attributes(g, layer, "layer")
    pos = _untangle(g, nx.multipartite_layout(g, subset_key="layer", align="vertical"), layer)
    tallest = max(list(layer.values()).count(v) for v in set(layer.values()))
    fig, ax = plt.subplots(figsize=(width, max(2.8, 1.05 * tallest + 1.2)))

    for u, v, d in g.edges(data=True):
        if d["predicate"] == "sameAs":
            colour, ls, w = SAME_AS, "solid", 3.0
        elif d["state"] == "marker":
            colour, ls, w = "#757575", "dashed", 1.2
        else:
            colour, ls = EDGE_STYLE.get(d["state"], ("#616161", "solid"))
            w = 1.6
        same_column = layer[u] == layer[v]  # such links arc around the boxes between them
        nx.draw_networkx_edges(g, pos, edgelist=[(u, v)], edge_color=colour, style=ls, width=w,
                               arrows=True, arrowsize=14, node_size=1200 if same_column else 4200, node_shape="s",
                               connectionstyle=f"arc3,rad={0.5 if same_column else 0.06}", ax=ax)
    nx.draw_networkx_edge_labels(g, pos, edge_labels={(u, v): d["predicate"] for u, v, d in g.edges(data=True)},
                                 font_size=8.5, label_pos=0.45, rotate=False, font_color="#333333",
                                 bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9), ax=ax)

    for n, d in g.nodes(data=True):
        text = "\n".join(textwrap.wrap(d["name"], 18, break_long_words=False, break_on_hyphens=False))
        if d["kind"] == "entity":
            box = dict(boxstyle="round,pad=0.45", fc=_colour(n), ec="black", lw=2.4 if n == anchor else 0.6)
            colour = "white"
        else:
            reason = d.get("reason", "")
            text += "\n(" + REASON_LABEL.get(reason, reason.replace("_", " ") or "not included") + ")"
            box = dict(boxstyle="round,pad=0.45", fc=EXCLUDED if d["kind"] == "excluded" else STUB,
                       ec="#424242", ls="--", lw=1.0, alpha=0.9)
            colour = "black"
        ax.text(*pos[n], text, ha="center", va="center", fontsize=9, color=colour,
                fontweight="bold" if n == anchor else "normal", bbox=box, zorder=4)

    present = {_colour(n) for n, d in g.nodes(data=True) if d["kind"] == "entity"}
    handles = [plt.Line2D([], [], marker="s", ls="", markersize=10, color=c, label=name)
               for name, c in PROVIDERS.values() if c in present]
    states = {d["state"] for *_, d in g.edges(data=True)}
    for state, (c, ls) in EDGE_STYLE.items():
        if state in states:
            handles.append(plt.Line2D([], [], color=c, ls=ls, label=state))
    if any(d["predicate"] == "sameAs" for *_, d in g.edges(data=True)):
        handles.append(plt.Line2D([], [], color=SAME_AS, lw=3, label="sameAs (asserted match)"))
    if "marker" in states:
        handles.append(plt.Line2D([], [], color="#757575", ls="dashed", label="continuation marker"))
    if any(d["kind"] == "excluded" for _, d in g.nodes(data=True)):
        handles.append(plt.Line2D([], [], marker="s", ls="", markersize=10, color=EXCLUDED, label="excluded from the answer"))
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=min(4, len(handles)),
              fontsize=9, frameon=False)
    ax.set_title(title, fontsize=11, loc="left")
    xs, ys = [x for x, _ in pos.values()], [y for _, y in pos.values()]
    ax.set_xlim(min(xs) - 0.25, max(xs) + 0.25)  # text boxes don't move the axes limits, so set them
    ax.set_ylim(min(ys) - 0.3, max(ys) + 0.3)
    ax.axis("off")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.92, bottom=0.12)
    plt.show()
