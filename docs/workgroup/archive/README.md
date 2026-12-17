<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Workgroup archive

These are working papers of the Context Intelligence Workgroup, kept **as they were written**. They are here for the record: they show where CAX came from and which ideas were weighed and set aside. They are not specifications, and they are not kept up to date. Where anything here disagrees with [`spec/`](../../../spec/), the specification wins.

Names in these papers predate the current one. The workgroup first called the idea a "context protocol", then the Context Exchange Protocol (CEP), then CXP, and now Context Advisory Exchange (CAX).

```mermaid
flowchart LR
    T["Context intelligence<br/>in Trellis<br/>(Sep 2026)"] --> G["AI Context Exchange &<br/>Governance Protocols<br/>(Nov 5)"]
    G --> M["Context Protocol<br/>mind map<br/>(Nov 17)"]
    M --> R["CEP requirements &<br/>decision guide + v2 map<br/>(Nov 30)"]
    R --> C["CXP repository<br/>(Dec 6)"]
    C --> X["CAX 0.2.0<br/>(Dec 17)"]
```

| File | Written | What it is |
|---|---|---|
| [`2026-09-08-context-intelligence-in-trellis.pptx`](2026-09-08-context-intelligence-in-trellis.pptx) | Sep 8 2026 | Slide deck (26 slides) on context compilation in Trellis, the workspace that joined Resource Explorer and Egeria Advisor. The working experience that the protocol grew out of. |
| [`2026-11-05-ai-context-exchange-governance-protocols.pdf`](2026-11-05-ai-context-exchange-governance-protocols.pdf) and [`.xmind`](2026-11-05-ai-context-exchange-governance-protocols.xmind) | Nov 5 2026 | Survey mind map of how MCP and A2A fall short on meaning, trust and federation, and which standards (Apache Ossie, IDSA/DSP, ODRL, OpenLineage and others) might fill the gaps. |
| [`2026-11-17-context-protocol.xmind`](2026-11-17-context-protocol.xmind) | Nov 17 2026 | The first sketch of the protocol itself: message header (constraints, trust, intent, evidence, visibility), payload, sessions, and the open question of dynamic versus pre-loaded context. |
| [`2026-11-30-cep-requirements-decision-guide.md`](2026-11-30-cep-requirements-decision-guide.md) and [`.docx`](2026-11-30-cep-requirements-decision-guide.docx) | Nov 30 2026 | *Context Exchange Protocol (CEP): Requirements, Characteristics & Workgroup Decision Guide*, draft v0.1 for workgroup review. Requirements R1–R12 and decisions D1–D10. The Markdown is an export of the original Google Doc; the `.docx` is the same document. |
| [`2026-11-30-context-protocol-v2-requirements-wg-decisions.xmind`](2026-11-30-context-protocol-v2-requirements-wg-decisions.xmind) | Nov 30 2026 | Companion mind map to the decision guide. |

The `.xmind` files open in [XMind](https://xmind.com) and most mind-map tools that read its format. The decision guide refers to other files "in the same Drive folder"; those are not part of this archive.

See [the workgroup page](../README.md) for what has changed since each paper.

## License

Every paper in this folder was created as part of the LF AI & Data Context Intelligence Workgroup. They are licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](../../../LICENSE-docs), Copyright Contributors to the LF AI & Data Context Intelligence Workgroup.

The slide deck, PDF, mind maps and Word document cannot carry a license line of their own, so this notice covers them. The Markdown decision guide carries the same license and copyright as comments at the top; its text is otherwise unchanged.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
