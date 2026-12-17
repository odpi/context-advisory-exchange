<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# RFC 0001: Request context — identity, question, scope, open perspectives, honest handling

* **Status:** Proposed (targets CAX 0.2.0)
* **Supersedes:** `questionLens` (0.1.0)
* **Discussion:** the pull request that adds this file

## Summary

CAX 0.1 told a provider *what anchor* and *which of three roles*, and carried a free-text
`questionLens`. That is not enough to compile context safely or usefully:

1. The provider has no standard record of **who** the context was compiled for, so a
   consumer cannot tell whether it may pass the envelope on, and an auditor cannot
   replay the policy decision.
2. **What is being asked** and **what slice of the world it covers** were mixed into one
   prompt string, so a provider could not act on location, time or regulatory scope.
3. The **perspective** enum was closed. Real deployments need their own perspectives.
4. Providers differ widely in what they can honour. A file-backed source cannot filter by
   regulatory regime; a catalog can. 0.1 had no way to say "I ignored that".

This RFC adds four envelope members and one capability field. It is a breaking change
(`questionLens` is removed, `caxVersion` becomes `0.2.0`), which GOVERNANCE.md allows
during 0.x.

## Changes

### 1. Identity comes from the transport; the envelope records it (`compiledFor`)

CAX does not define authentication. Callers authenticate with the transport they already
use: OAuth 2.1 with audience-bound tokens under MCP authorization, or the
`securitySchemes` of an A2A Agent Card. Providers MUST NOT accept credentials in CAX
request arguments and MUST NOT pass tokens through to other providers.

The provider records the identity it used for policy decisions:

```json
"compiledFor": {
  "principal": "user:analyst-417",
  "actor": "agent:finance-copilot",
  "roles": ["FinanceAnalyst"],
  "scopes": ["cax.read"],
  "authMethod": "oauth2.1"
}
```

`compiledFor` is closed (`additionalProperties: false`), so a token placed there fails
schema validation (CT-12). A consumer SHOULD NOT hand an envelope to a party other than
the `principal` without re-checking policy.

### 2. `question` and `scope` replace `questionLens`

```json
"question": { "ref": "urn:q:arr-eu", "text": "Which ARR figure for EU in Q3?", "intent": "MetricSelection" },
"scope": {
  "locations": ["EU"],
  "timeWindow": { "from": "2026-07-01T00:00:00Z", "to": "2026-09-30T23:59:59Z" },
  "businessCapabilities": ["Revenue Recognition"],
  "organizations": ["Finance"],
  "regulatoryRegimes": ["GDPR"],
  "qualityFloor": "certified"
}
```

* `question` can reference a question registered with a provider or catalog (`ref`),
  carry the text as asked, or both. At least one member is required.
* `scope` follows the idea of a data lens: location, time, capability, organization,
  regulation and quality. Every key is optional. Extension keys MUST start with `x_`.
* `scope.timeWindow` is the period the question is about. It is distinct from `asOfTime`,
  which is the point in the provider's knowledge the envelope reflects.

### 3. Perspective becomes an open identifier

`perspective` is a string of 1–256 characters. `BusinessConsumer`, `TechnicalBuilder` and
`GovernanceAuditor` stay as well-known values. Provider-defined perspectives SHOULD be a
URI or a reverse-DNS name. Providers list what they accept in
`sourceCapabilities.supportedPerspectives` and in their discovery card.

### 4. Honest request handling (`requestHandling`)

A provider MUST NOT silently ignore a hint. Every hint the consumer sent is reported:

```json
"requestHandling": {
  "perspective": { "status": "not_supported", "requested": "urn:example:perspective:ClinicalReviewer",
                   "note": "Unknown perspective; fell back to TechnicalBuilder." },
  "scope.locations": { "status": "applied" },
  "scope.timeWindow": { "status": "partially_applied", "note": "Current state only." },
  "scope.regulatoryRegimes": { "status": "not_supported" }
}
```

Statuses: `applied`, `partially_applied`, `not_supported`, `overridden_by_policy`.
Keys are hint names (`perspective`, `question`, `scope`, `scope.<key>`, `maxHops`,
`asOfTime`, `budgetCeilingTokens`, `disclosureMode`); an entry for `scope` covers all
of its keys.

The envelope's `perspective` is the one the provider applied; when it falls back,
`requested` holds what was asked. `question` and `scope` echo the request as sent, and
`requestHandling` says which parts of them took effect.

Providers declare what they can act on in `sourceCapabilities.supportedRequestHints`
using the same names. A provider that claims `applied` for a hint it does not list is
non-conformant.

## Conformance

* **CT-11 Honest Request Handling.** Each `question` and `scope.<key>` echoed in the
  envelope has a `requestHandling` entry; no `applied`/`partially_applied` claim for a
  hint missing from `supportedRequestHints` (when declared).
  Fixtures: `valid/ct11_honest_request_handling.json`,
  `invalid/invalid_silent_hint_drop.json`, `invalid/invalid_hint_overclaim.json`.
* **CT-12 Identity Without Credentials.** `compiledFor` carries no keys beyond the
  identity fields. Fixture: `invalid/invalid_credential_in_compiled_for.json`.

## Bindings

* **MCP:** `cax_get_context_subgraph` gains `question` and `scope` inputs; `perspective`
  is an open string. Identity comes from MCP authorization.
* **A2A:** the `cax` Agent Card extension gains `supportedRequestHints`; the example card
  declares an OAuth 2 security scheme.

## Not in this RFC

Budget units, an envelope fingerprint, caching semantics and discovery cards are separate
RFCs.

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
