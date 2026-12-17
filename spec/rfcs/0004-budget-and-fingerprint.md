<!-- SPDX-License-Identifier: CC-BY-4.0 -->
<!-- Copyright Contributors to the Context Advisory Exchange (CAX) project. -->

# RFC 0004: Budget units and envelope fingerprints

* **Status:** Proposed (CAX 0.2.x; additive)
* **Depends on:** RFC 0001, RFC 0003

## Problem

1. **Budgets had no unit that both sides could check.** `budgetCeilingTokens` assumed
   tokens, but token counts depend on the tokenizer, which the provider usually does not
   share with the caller. The envelope did not say how much it used, so a caller could
   not tell whether the budget was honoured.
2. **Envelopes had no content identity.** Two answers could only be compared field by
   field, and `envelopeId` and `timestamp` change on every compile. Agents, caches and
   audit logs need to know whether two answers *say the same thing*. `attestation` signs,
   but nothing defined what is signed.

## Proposal

### 1. Budget with a unit

`constraints.budget` replaces `budgetCeilingTokens`:

```json
"budget": { "ceiling": 1800, "unit": "characters" }
```

| Unit | Measured as | Exact? |
| :--- | :--- | :--- |
| `characters` | Unicode code points of the RFC 8785 (JCS) form of `subGraph` | yes |
| `bytes` | UTF-8 bytes of the JCS form of `subGraph` | yes |
| `tokens` | Tokens of the JCS form of `subGraph`, using `tokenizer` if given | only with the same tokenizer |

* The provider reports what it used in `manifest.budgetUsed`
  (`{amount, unit, method: exact|estimated, tokenizer?}`). Dropped items are listed in
  `manifest.excluded` with reason `dropped_by_budget`, as before.
* The request hint is `budget`. It is `partially_applied` when the provider had to
  estimate (for example tokens without the named tokenizer), or when the anchor alone
  exceeds the ceiling and is returned whole. The note says which.
* `budgetCeilingTokens` stays as a deprecated alias for `{ceiling, unit: "tokens"}`.
* Capability documents list `supportedBudgetUnits`.

Measuring the whole `subGraph`, including relationships and markers, means "fits the
budget" is something either side can recompute.

### 2. Fingerprint

```json
"fingerprint": {
  "algorithm": "sha-256",
  "canonicalization": "jcs",
  "covers": ["subGraph", "manifest"],
  "value": "58aed54362b3…"
}
```

* `value` is the SHA-256, in lower-case hex, of the RFC 8785 canonical form of an object
  holding the envelope members listed in `covers`. The default and recommended `covers`
  is `subGraph` and `manifest`: what the agent reads and what it was told was left out.
* It does **not** cover `envelopeId`, `timestamp` or `compiledFor`. Two callers told the
  same thing, at different times, get the same fingerprint. Two callers whose policy
  differs get different content, and so different fingerprints.
* It is not a signature. A provider that signs (`attestation`) SHOULD sign the
  fingerprint value together with `envelopeId`, `timestamp` and `compiledFor`. That
  binding is left to a later RFC on trust profiles.
* Capability documents say `fingerprints: true` when every envelope carries one.

```mermaid
flowchart LR
    E["Envelope"] --> S["subGraph"]
    E --> M["manifest<br/>(incl. budgetUsed)"]
    E -. "not covered" .-> X["envelopeId, timestamp,<br/>compiledFor, attestation"]
    S & M --> J["RFC 8785 canonical JSON"] --> H["SHA-256"] --> F["fingerprint.value"]
    S --> B["measure in budget.unit"] --> U["manifest.budgetUsed"]
```

### 3. Conformance

* **CT-15:** when a fingerprint is present, it matches the content it covers. Negative
  fixture: `invalid/invalid_fingerprint_mismatch.json`.
* **CT-16:** a budget reported as applied is met in the requested unit. `budgetUsed`
  is present, and exact measurements in characters or bytes match the `subGraph`.
  Negative fixture: `invalid/invalid_budget_misreported.json`.

### 4. Reference implementation

* `cax_sdk.fingerprint` provides `canonical()`, `fingerprint()`, `verify_fingerprint()`
  and `measure()`, using the `rfc8785` package. The Python and Go models gain `Budget`,
  `BudgetUsage` and `Fingerprint`.
* The reference provider fits the budget greedily in ranked order (focus entities first,
  then the nearest), measuring the whole sub-graph each time. It fingerprints every
  envelope, and its MCP tool accepts `budget`.
* Demo scene 3 shows Ana and Marta, three hours apart, getting the same fingerprint for
  the same content, and a 1,800-character budget that drops one dataset.

## Compatibility

Additive. Old envelopes stay valid. `budgetCeilingTokens` still works, and the reference
provider now also reports `budgetUsed` for it.

## Not in this RFC

* A Go implementation of fingerprinting (the Go SDK has the types). This is a good
  contribution, using an RFC 8785 library.
* Signing: what `attestation` signs, key discovery, and DSSE.
* Caching headers built on the fingerprint (`cacheControl`, ETag-style revalidation).

---

License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Copyright Contributors to the Context Advisory Exchange (CAX) project.
