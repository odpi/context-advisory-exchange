<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Demo notebooks

[`wolfpack_walkthrough.ipynb`](wolfpack_walkthrough.ipynb) tells the six Wolfpack Outfitters
scenes from [`../retail/run_demo.py`](../retail/run_demo.py) as a notebook: narrative, the
calls to the reference providers, and a diagram of each sub-graph that comes back. It opens
with a look inside one envelope, including checking it against the JSON Schema and
recomputing its fingerprint with standard Python.

[`payloads_deep_dive.ipynb`](payloads_deep_dive.ipynb) is the companion for people building a
provider or consumer: it takes an envelope apart section by section, shows each standard CAX
carries in its facets (Apache Ossie, ODCS, OpenLineage, ODRL) and checks them with the
conformance suite's own validators, explains extensions, and walks through a capability document.

Both notebooks are committed with their outputs, so GitHub shows them in full. To run them yourself,
from the repository root:

```bash
uv sync --group notebook
uv run --with jupyterlab jupyter lab demo/notebook/
```

```mermaid
flowchart LR
    NB["wolfpack_walkthrough.ipynb"] -->|display helpers| RD["retail/run_demo.py"]
    NB -->|diagrams| VZ["cax_viz.py"]
    NB -->|calls| REF["reference providers,<br/>aggregator, MCP server"]
    RD --> REF
```

| File | What it is |
|---|---|
| `wolfpack_walkthrough.ipynb` | The six scenes. |
| `payloads_deep_dive.ipynb` | Envelopes, facets, profiles, extensions and capability documents. |
| `cax_viz.py` | Draws a sub-graph from an envelope or an assembled result: color by provider, edge style by `verificationState`, and boxes for continuation markers and excluded items. |
| `run_notebook.py` | Runs every cell of every notebook here and fails on any error; CI runs it on every PR. `--save` writes fresh outputs back. |

The walkthrough reuses the terminal walkthrough's display helpers rather than copying them, so
a change to the demo shows up in both. After changing the demo or the reference provider,
refresh the saved outputs with `uv run python demo/notebook/run_notebook.py --save`.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
