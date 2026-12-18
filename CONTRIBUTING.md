<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Contributing to the Context Advisory Exchange

Thank you for your interest in CAX. We welcome contributors from any organization or background. Everyone taking part is expected to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

## Ways to contribute

- **Specification:** propose changes to the envelope schema, bindings, or domain profiles (see [Specification changes](#specification-changes-rfcs)).
- **Implementations:** build a CAX provider or consumer for your catalog, semantic layer, or agent framework, and tell us about it so we can list it.
- **SDKs and bindings:** improve the Python and Go SDKs, the MCP and A2A bindings, or add a new language or transport.
- **Conformance:** add fixtures and behavioural checks to the conformance suite.
- **Docs and examples:** worked examples for new use cases are especially valuable.

Issues labelled `good first issue` and `help wanted` are a good place to start.

## Developer Certificate of Origin (DCO)

All contributions are made under the project's licenses, the [Apache License 2.0](LICENSE) for code and [CC BY 4.0](LICENSE-docs) for documentation, and must be signed off under the [Developer Certificate of Origin](https://developercertificate.org/). Sign off each commit with:

```bash
git commit -s -m "Your message"
```

This adds a `Signed-off-by: Your Name <you@example.com>` line, certifying that you wrote the change or otherwise have the right to submit it under the project's license.

Pull requests prepared by the Claude assistant are the one exception: their commits carry no sign-off, because a DCO sign-off must come from a person. A maintainer squash-merges them and adds their own `Signed-off-by` line to the squash commit message before confirming the merge. (GitHub's "require sign off on web-based commits" setting does not cover merge or squash commits.)

## License headers

Every file says which license it is under, and who holds the copyright. Put these lines at the top of a new code or configuration file, using that language's comment syntax (after a `#!` line, if the file has one):

```python
# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
```

Markdown documentation is under CC BY 4.0. Start the file with:

```markdown
<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->
```

and end it with:

```markdown
---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
```

CI runs `python3 tools/check_headers.py` and fails if a file lacks its header. Run `python3 tools/check_headers.py --fix` to add them for you. JSON and other files that cannot hold a comment, generated lock files, the license texts, and the historical papers in `docs/workgroup/archive/` are skipped (that folder's README gives their license and copyright). For a new kind of file, add a rule (or a skip) to the script.

## Pull request process

1. For anything beyond a small fix, open an issue first so the approach can be discussed.
2. Fork the repository and create a branch from `main`.
3. Keep each pull request focused on one change. Include tests or conformance fixtures where they apply.
4. Run the checks locally before opening the pull request:
   ```bash
   pip install jsonschema pydantic pytest
   python3 conformance/cli/cax_conform.py --level 2
   (cd sdk/python && python3 -m pytest -q tests)
   (cd sdk/go && go vet ./... && go test ./...)
   ```
5. Open the pull request against `main` and fill in the template. CI must pass.
6. Approval rules are set out in [GOVERNANCE.md](GOVERNANCE.md#3-roles--decision-making): documentation, example and SDK bug fixes need one maintainer approval; specification changes follow the RFC process below.

## Specification changes (RFCs)

Changes to the envelope schema, new domain profiles, and wire binding updates are made through a lightweight RFC pull request:

1. Open a pull request with the change and a short rationale (problem, proposal, compatibility impact, alternatives considered). Use the `rfc` label.
2. The pull request stays open for at least **5 business days** for comment, unless every maintainer approves it sooner.
3. It is merged by lazy consensus: at least two maintainer approvals and no unresolved blocking objections.

Breaking changes are allowed in `0.x` minor versions but must be called out in the pull request and the changelog.

## Reporting security issues

Do not open public issues for security vulnerabilities. See [SECURITY.md](SECURITY.md).

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
