#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""Render spec/cax-v0.2-vocabulary.json as spec/VOCABULARY.md.

    uv run python spec/tools/render_vocabulary.py          # write the file
    uv run python spec/tools/render_vocabulary.py --check  # fail if it is out of date
"""
import argparse
import json
import sys
from pathlib import Path

SPEC = Path(__file__).resolve().parents[1]
SOURCE = SPEC / "cax-v0.2-vocabulary.json"
TARGET = SPEC / "VOCABULARY.md"


def cell(text: str) -> str:
    return text.replace("|", "\\|")


def table(title: str, intro: str, terms: dict) -> list:
    lines = [f"## {title}", "", intro, "", "| Name | Meaning |", "| --- | --- |"]
    for name, meaning in terms.items():
        shown = "*(others)*" if name == "$other" else f"`{name}`"
        lines.append(f"| {shown} | {cell(meaning)} |")
    return lines + [""]


def render(v: dict) -> str:
    out = [
        "<!-- Generated from cax-v0.2-vocabulary.json by spec/tools/render_vocabulary.py. Do not edit by hand. -->",
        "<!-- SPDX-License-Identifier: CC-BY-4.0 -->",
        "<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->",
        "",
        f"# CAX {v['specVersion']} vocabulary",
        "",
        "Every name that a capability document or an envelope may use, and what it means. "
        "A consumer reads a provider's capability document through this dictionary. "
        f"Vocabulary id: `{v['id']}`.",
        "",
        f"**Extensions.** {v['extensionRule']}",
        "",
        "## Request hints",
        "",
        "Names in `supportedRequestHints` and keys of `requestHandling`. *Echoed at* is the envelope field that records what was asked; "
        "The last columns say what each status means for this hint; "
        "a blank cell means the general meaning under [Hint outcomes](#hint-outcomes).",
        "",
        "| Hint | Echoed at | Meaning | `applied` means | `partially_applied` means |",
        "| --- | --- | --- | --- | --- |",
    ]
    for name, h in v["requestHints"].items():
        out.append(f"| `{name}` | `{h['echoedAt']}` | {cell(h['meaning'])} | {cell(h.get('applied', ''))} | {cell(h.get('partially_applied', ''))} |")
    out.append("")
    out += table("Hint outcomes", "Values of `requestHandling.<hint>.status`.", v["hintOutcomes"])
    out += table("Perspectives", "Well-known values of `perspective` and `supportedPerspectives`.", v["perspectives"])
    out += table("Domains", "Values of `supportedDomains` and of `domain` on entities.", v["domains"])
    out += table("Relationship predicates", "Values of `predicate` on relationships. Read each as *source predicate target*. "
                 "`hasMeaning` and `definedBy` carry context about the context: they link any item to the term or "
                 "document that says what it means.", v["predicates"])
    out += ["## Entity types", "", v["entityTypes"], ""]
    out += table("Temporal completeness", "Values of `temporalCompleteness`: how far back a provider can answer.", v["temporalCompleteness"])
    out += table("Source tiers", "Values of `sourceTier`.", v["sourceTiers"])
    out += table("Disclosure modes", "Values of `disclosureMode` and `supportedDisclosureModes`.", v["disclosureModes"])
    out += table("Budget units", "Values of `budget.unit` and `supportedBudgetUnits`. Size is measured over the RFC 8785 (JCS) canonical form of `subGraph`.", v["budgetUnits"])
    out += table("Assertion methods", "Values of `assertion.method` on relationships: how a link such as `sameAs` was decided (RFC 0005).", v["assertionMethods"])
    out += table("Overlap statuses", "Values of `overlaps[].resolution.status`: what happened when correlated entities disagreed (RFC 0005).", v["overlapStatuses"])
    out += ["## Provider vocabulary extensions", "",
            "A provider links its own dictionaries from `vocabularyExtensions` in its capability document. "
            "Each one matches [cax-v0.2-vocabulary-extension.schema.json](cax-v0.2-vocabulary-extension.schema.json) "
            "and defines the provider's `x_` hints and predicates, its perspectives and entity types, and where its "
            "business glossary is.", ""]
    out += ["## Profiles", "", f"{v['profiles']['meaning']} The list is [profiles/registry.json](../profiles/registry.json).", ""]
    out += ["---", "", "License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), "
            "Copyright Contributors to the Context Advisory Exchange (CAX) project.", ""]
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    text = render(json.loads(SOURCE.read_text()))
    if args.check:
        if not TARGET.exists() or TARGET.read_text() != text:
            print("spec/VOCABULARY.md is out of date: run spec/tools/render_vocabulary.py", file=sys.stderr)
            sys.exit(1)
        return
    TARGET.write_text(text)


if __name__ == "__main__":
    main()
