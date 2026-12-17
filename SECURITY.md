<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# Security Policy

## Reporting a vulnerability

Please **do not** report security vulnerabilities through public GitHub issues, discussions, or pull requests.

Report them privately through GitHub's [private vulnerability reporting](https://github.com/odpi/context-advisory-exchange/security/advisories/new) for this repository. If that is not available to you, contact one of the maintainers listed in [MAINTAINERS.md](MAINTAINERS.md) privately.

Please include:

- the affected component (specification, a binding, an SDK, the conformance suite, or an example),
- the version or commit,
- a description of the issue and its impact,
- steps to reproduce, or a proof of concept, if you have one.

We aim to acknowledge reports within 5 business days and to agree a disclosure timeline with the reporter.

## Scope

CAX is a protocol that carries governance-sensitive context (policy decisions, disclosure modes, exclusion manifests). Reports are in scope when the specification or a reference component could cause:

- disclosure of the existence or content of items the caller is not entitled to see (for example, leaks under `count_only` or `opaque_filtered` disclosure modes),
- policy or permission checks being bypassed or applied after ranking,
- tampering with envelopes, attestations, or continuation markers going undetected,
- credentials or tokens being carried inside CAX payloads.

## Supported versions

CAX is pre-1.0. Security fixes are made on the `main` branch and in the latest released version.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
