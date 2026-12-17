<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# CAX documentation

Start here if you are new to the Context Advisory Exchange.

```mermaid
flowchart TD
    WP["White paper<br/>docs/whitepaper.md<br/><i>why CAX, how it works, what's open</i>"]
    SPEC["Specification<br/>spec/ (schemas, vocabulary, RFCs)"]
    BIND["Bindings<br/>bindings/mcp, bindings/a2a"]
    DEMO["Demo and notebooks<br/>demo/"]
    REF["Reference implementation and SDKs<br/>reference/python, sdk/"]
    CONF["Conformance<br/>conformance/ (documents) and conformance/live/ (running providers)"]
    WG["Workgroup history<br/>docs/workgroup/"]
    WP --> SPEC
    WP --> DEMO
    SPEC --> BIND
    SPEC --> CONF
    DEMO --> REF
    WP --> WG
```

| If you want to… | Read |
|-----------------|------|
| Understand what CAX is for and how it works | [White paper](whitepaper.md) |
| See it working | [Demo guide](../demo/README.md) and the [walkthrough notebook](../demo/notebook/wolfpack_walkthrough.ipynb) |
| Implement a provider or consumer | [Specification](../spec/README.md), [vocabulary](../spec/VOCABULARY.md), [MCP binding](../bindings/mcp/README.md), [A2A binding](../bindings/a2a/README.md) |
| Check an implementation | [Document suite](../conformance/README.md) and [live harness](../conformance/live/README.md) |
| Follow how the spec changes | [RFCs](../spec/rfcs/) |
| Know where CAX came from | [Workgroup history](workgroup/README.md) and its [archive of working papers](workgroup/archive/README.md) |
| Contribute | [CONTRIBUTING](../CONTRIBUTING.md) and [GOVERNANCE](../GOVERNANCE.md) |

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
