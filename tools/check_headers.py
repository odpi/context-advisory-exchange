#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""Check (or add) the license and copyright header on every tracked file.

    python3 tools/check_headers.py          # list files without their header; exit 1 if any
    python3 tools/check_headers.py --fix    # add or update the headers in place

Code and configuration files are Apache-2.0 and carry two comment lines at the top:

    SPDX-License-Identifier: Apache-2.0
    Copyright Contributors to the Context Advisory Exchange (CAX) project.

Documentation (Markdown) is CC BY 4.0. It carries the same two lines as HTML comments at
the top, with CC-BY-4.0 as the identifier, and a visible license line at the end.

Files that cannot hold a comment (JSON, lock files, binaries), the license texts and the
historical workgroup archive (apart from its README) are skipped. A tracked file of any other kind fails the check
until a rule for it is added below, so a new file type is never skipped by accident.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PROJECT = "Context Advisory Exchange (CAX)"
COPYRIGHT = f"Copyright Contributors to the {PROJECT} project."
CODE_SPDX = "SPDX-License-Identifier: Apache-2.0"
DOCS_SPDX = "SPDX-License-Identifier: CC-BY-4.0"
DOCS_FOOTER = f"License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), {COPYRIGHT}"

# Paths (glob patterns, relative to the repo root) that are not checked.
SKIP = [
    # Historical originals, kept as they were written. Their license and copyright (CC BY 4.0,
    # Contributors to the LF AI & Data Context Intelligence Workgroup) are in the folder's README.
    "docs/workgroup/archive/*",
    "LICENSE", "LICENSE-docs", "NOTICE",  # license texts
    "*.json", "uv.lock",                  # cannot hold comments
    "*.png", "*.jpg", "*.svg", "*.pdf", "*.pptx", "*.docx", "*.xmind",
    # GitHub copies these into new issues and pull requests, where a header would be noise.
    ".github/ISSUE_TEMPLATE/*.md", ".github/pull_request_template.md",
]

HASH_SUFFIXES = {".py", ".toml", ".yml", ".yaml", ".cff", ".sh"}
HASH_NAMES = {".gitignore", "CODEOWNERS"}
SLASH_SUFFIXES = {".go"}
SLASH_NAMES = {"go.mod"}

HEAD_LINES = 6  # how far down the header may start (after a shebang or generated-file note)


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, check=True, capture_output=True, text=True)
    return [p for p in out.stdout.splitlines() if p]


# Files inside a skipped path that are checked after all.
CHECK_ANYWAY = ["docs/workgroup/archive/README.md"]


def rule_for(path: str) -> str | None:
    if path not in CHECK_ANYWAY and any(fnmatch.fnmatch(path, pat) for pat in SKIP):
        return "skip"
    p = Path(path)
    if p.suffix in HASH_SUFFIXES or p.name in HASH_NAMES:
        return "hash"
    if p.suffix in SLASH_SUFFIXES or p.name in SLASH_NAMES:
        return "slash"
    if p.suffix == ".md":
        return "markdown"
    if p.suffix == ".ipynb":
        return "notebook"
    return None


def header(rule: str) -> list[str]:
    if rule == "hash":
        return [f"# {CODE_SPDX}", f"# {COPYRIGHT}"]
    if rule == "slash":
        return [f"// {CODE_SPDX}", f"// {COPYRIGHT}"]
    if rule == "markdown":
        return [f"<!-- {DOCS_SPDX} -->", f"<!-- {COPYRIGHT} -->"]
    if rule == "notebook":
        return [f"<!-- {CODE_SPDX} -->", f"<!-- {COPYRIGHT} -->"]
    raise ValueError(rule)


def is_old_header_line(line: str) -> bool:
    """A license or copyright line from any earlier wording of the header."""
    return "SPDX-License-Identifier:" in line or "Copyright Contributors to the" in line


def problems(rule: str, text: str) -> list[str]:
    lines = text.splitlines()
    found = []
    want = header(rule)
    top = lines[:HEAD_LINES]
    for line in want:
        if line not in top:
            found.append(f"missing `{line}` near the top")
    if rule == "markdown":
        tail = [l for l in lines if l.strip()][-1:] or [""]
        if tail[0] != DOCS_FOOTER:
            found.append("missing the CC BY 4.0 license line at the end")
    return found


def fix_lines(rule: str, lines: list[str]) -> list[str]:
    # Drop old header lines near the top, and the blank line that followed them.
    keep_prefix: list[str] = []
    body = list(lines)
    if body and body[0].startswith("#!"):
        keep_prefix.append(body.pop(0))
    if body and body[0].startswith("<!-- Generated from"):
        keep_prefix.append(body.pop(0))
    removed = False
    while body and is_old_header_line(body[0]):
        body.pop(0)
        removed = True
    if removed and body and not body[0].strip() and rule in ("markdown", "slash", "notebook"):
        body.pop(0)
    new = keep_prefix + header(rule)
    if rule in ("markdown", "slash", "notebook"):
        new.append("")
    new += body
    if rule == "markdown":
        while new and (not new[-1].strip() or new[-1].startswith("License: [CC BY 4.0]")):
            new.pop()
        if new and new[-1].strip() == "---":
            new.pop()
            while new and not new[-1].strip():
                new.pop()
        new += ["", "---", "", DOCS_FOOTER]
    return new


def fix(rule: str, path: Path) -> None:
    if rule == "notebook":
        nb = json.loads(path.read_text())
        cell = nb["cells"][0]
        src = "".join(cell["source"]).splitlines()
        src = fix_lines("notebook", src)
        if cell["cell_type"] == "code":  # an HTML comment is not Python: use the code form
            src = [l.replace("<!-- ", "# ").replace(" -->", "") for l in src]
        cell["source"] = [l + "\n" for l in src[:-1]] + src[-1:]
        path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
        return
    text = path.read_text()
    out = "\n".join(fix_lines(rule, text.splitlines())) + "\n"
    path.write_text(out)


def check_notebook(path: Path) -> list[str]:
    nb = json.loads(path.read_text())
    first = "".join(nb["cells"][0]["source"]) if nb.get("cells") else ""
    if CODE_SPDX in first and COPYRIGHT in first:
        return []
    return ["first cell lacks the Apache-2.0 license and copyright lines"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fix", action="store_true", help="add or update headers in place")
    args = ap.parse_args()

    failures = 0
    for rel in tracked_files():
        path = ROOT / rel
        if not path.is_file():
            continue
        rule = rule_for(rel)
        if rule == "skip":
            continue
        if rule is None:
            print(f"{rel}: no header rule for this kind of file; add one (or a skip) to tools/check_headers.py")
            failures += 1
            continue
        issues = check_notebook(path) if rule == "notebook" else problems(rule, path.read_text())
        if not issues:
            continue
        if args.fix:
            fix(rule, path)
            issues = check_notebook(path) if rule == "notebook" else problems(rule, path.read_text())
            if not issues:
                print(f"{rel}: fixed")
                continue
        for issue in issues:
            print(f"{rel}: {issue}")
        failures += 1

    if failures:
        print(f"\n{failures} file(s) need a license header. Run: python3 tools/check_headers.py --fix",
              file=sys.stderr)
        return 1
    print("Every file carries its license header.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
