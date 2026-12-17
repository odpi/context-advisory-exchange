<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Context Intelligence Workgroup

CAX is a project of the Context Intelligence Workgroup (CIWG), an open workgroup originally sponsored by LF AI & Data. This folder keeps the workgroup's history and its papers, so that the reasoning behind CAX stays next to the specification it produced.

The papers here are **historical records**. Each one is kept as it was written, with a note on where CAX has since moved on. Where a paper and the specification disagree, the specification wins.

## Timeline

```mermaid
timeline
    2025 : LF AI & Data MLOps working group
    Feb 2026 : Context Intelligence Workgroup chartered
    Sep 2026 : Response to the LF AI & Data position paper on context engineering
    Nov 2026 : Context Exchange Protocol requirements and decision guide (R1–R12, D1–D10)
    Dec 2026 : Repository created (CXP)
             : Renamed Context Advisory Exchange (CAX)
```

Names changed along the way. The requirements guide speaks of the Context Exchange Protocol (CEP). The first repository called it CXP. A trademark conflict led to the current name, CAX. The ideas carried through: a governed, honest answer about an organization's data, fit for an agent to act on.

## Papers

The papers are in [`archive/`](archive/), as originals. They were written for workgroup discussion, not publication, so read them as drafts: some ideas were adopted, some were changed, and some were dropped.

| Paper | Date | What has changed since |
|---|---|---|
| [Context intelligence in Trellis](archive/2026-09-08-context-intelligence-in-trellis.pptx) (slides) | Sep 2026 | Describes one application's context compiler, built on Egeria. CAX keeps the lessons (say what is missing rather than leave a silent gap, carry provenance, pack deterministically) but does not depend on Egeria or on Trellis. |
| [AI Context Exchange & Governance Protocols](archive/2026-11-05-ai-context-exchange-governance-protocols.pdf) (mind map, PDF and XMind) | Nov 2026 | A survey of the landscape. CAX binds to MCP and A2A rather than replacing them, and names Ossie, ODCS, OpenLineage and ODRL through profiles. The IDSA/Gaia-X dataspace layer was not taken up. |
| [Context Protocol](archive/2026-11-17-context-protocol.xmind) (mind map) | Nov 2026 | The first sketch. Header ideas survive as `compiledFor`, `question`, `scope`, `perspective`, `constraints` and the manifest. Sessions were dropped: every CAX request stands alone. |
| [CEP requirements and decision guide](archive/2026-11-30-cep-requirements-decision-guide.md) with its [companion mind map](archive/2026-11-30-context-protocol-v2-requirements-wg-decisions.xmind) | Nov 30 2026 | The direct ancestor of CAX. Since then: the protocol was renamed twice (CEP, CXP, CAX); a sub-graph with continuation markers replaced the envelope of facets with several payload shapes; dynamic requests came first and static packs with delta sync were not built; the return path (R11, D6) and the cross-boundary Profile 2 (DIDs, VCs, signed envelopes, DSP contracts) were left out; obligations in ODRL terms are still open, as RFC 0006. |

## People

The workgroup's work on CAX has been led by Dan Wolfson and Mandy Chessell, with Peter Coldicott. See [MAINTAINERS](../../MAINTAINERS.md) for the project's maintainers.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
