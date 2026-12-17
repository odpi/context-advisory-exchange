<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# CAX Python SDK (`sdk/python`)

Zero-dependency Pydantic v2 models, envelope validators, and perspective-based redaction helpers for CAX v0.2.0.

## Installation
From the repository root, with [uv](https://docs.astral.sh/uv/):
```bash
uv sync                          # installs cax-sdk (editable) and the dev tools into .venv
```
Or with pip: `pip install -e sdk/python`.

## Tests
```bash
uv run pytest sdk/python/tests   # every valid conformance fixture must parse and round-trip
```

## Usage
```python
import json
from cax_sdk import CaxEnvelope, apply_perspective_filter

with open("../../examples/metric_trust_arr_audit.json") as f:
    env = CaxEnvelope.model_validate(json.load(f))

safe_env = apply_perspective_filter(env)
print(safe_env.subGraph.rootAnchor.name)
```

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
