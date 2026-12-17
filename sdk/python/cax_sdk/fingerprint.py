# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
"""Envelope fingerprints and budget measurement (RFC 0004).

A fingerprint is SHA-256 over the RFC 8785 (JCS) canonical form of the envelope members
it covers, by default subGraph and manifest: the content an agent reads. Two envelopes
with the same content have the same fingerprint, whoever they were compiled for and
whenever. Signatures (attestation) are separate and may sign the fingerprint."""
from __future__ import annotations

import hashlib
import math
from typing import Any, Dict, Iterable, Optional

import rfc8785

DEFAULT_COVERS = ("subGraph", "manifest")


def canonical(obj: Any) -> bytes:
    """RFC 8785 JSON Canonicalization Scheme."""
    return rfc8785.dumps(obj)


def fingerprint(envelope: Dict[str, Any], covers: Iterable[str] = DEFAULT_COVERS) -> Dict[str, Any]:
    covers = list(covers)
    material = {k: envelope[k] for k in covers if k in envelope}
    return {
        "algorithm": "sha-256",
        "canonicalization": "jcs",
        "covers": covers,
        "value": hashlib.sha256(canonical(material)).hexdigest(),
    }


def verify_fingerprint(envelope: Dict[str, Any]) -> Optional[str]:
    """Return None if the envelope's fingerprint matches its content, else a reason."""
    fp = envelope.get("fingerprint")
    if fp is None:
        return None
    expected = fingerprint(envelope, fp.get("covers", DEFAULT_COVERS))["value"]
    if fp.get("value") != expected:
        return f"fingerprint {fp.get('value', '')[:12]}… does not match content ({expected[:12]}…)"
    return None


def measure(obj: Any, unit: str) -> int:
    """Size of obj's canonical form in a budget unit. Tokens are estimated (characters / 4)."""
    text = canonical(obj)
    if unit == "bytes":
        return len(text)
    chars = len(text.decode("utf-8"))
    if unit == "characters":
        return chars
    if unit == "tokens":
        return max(1, math.ceil(chars / 4))
    raise ValueError(f"unknown budget unit {unit!r}")
