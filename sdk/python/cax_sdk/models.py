# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, Field, model_validator

SPEC_VERSION = "0.2.0"


class PerspectiveContext(str, Enum):
    """Well-known perspective identifiers. The wire field is an open string: providers may define others."""

    BUSINESS_CONSUMER = "BusinessConsumer"
    TECHNICAL_BUILDER = "TechnicalBuilder"
    GOVERNANCE_AUDITOR = "GovernanceAuditor"


class DomainType(str, Enum):
    TECHNICAL_ASSET = "TechnicalAsset"
    SEMANTIC_METRIC = "SemanticMetric"
    PROVENANCE_LINEAGE = "ProvenanceLineage"
    GOVERNANCE_POLICY = "GovernancePolicy"
    ACCOUNTABILITY_STEWARD = "AccountabilitySteward"


class VerificationState(str, Enum):
    VERIFIED_BY_LINEAGE = "verifiedByLineage"
    UNVERIFIED_EXCEPTION = "unverifiedException"
    DECLARED_DEPENDENCY = "declaredDependency"
    PROMISED = "promised"


class Question(BaseModel):
    """The question the context was compiled to answer: a registered reference, free text, or both."""

    model_config = ConfigDict(extra="forbid")
    ref: Optional[str] = None
    text: Optional[str] = None
    intent: Optional[str] = None
    focusEntities: Optional[List[str]] = None

    @model_validator(mode="after")
    def _not_empty(self) -> "Question":
        if all(v is None for v in (self.ref, self.text, self.intent, self.focusEntities)):
            raise ValueError("question must carry at least one of ref, text, intent, focusEntities")
        return self


class TimeWindow(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    from_: Optional[datetime] = Field(default=None, alias="from")
    to: Optional[datetime] = None


class Scope(BaseModel):
    """The slice of the world the context should cover. Extension keys must start with x_."""

    model_config = ConfigDict(extra="allow")
    locations: Optional[List[str]] = None
    timeWindow: Optional[TimeWindow] = None
    businessCapabilities: Optional[List[str]] = None
    organizations: Optional[List[str]] = None
    regulatoryRegimes: Optional[List[str]] = None
    qualityFloor: Optional[str] = None

    @model_validator(mode="after")
    def _extensions_prefixed(self) -> "Scope":
        bad = [k for k in (self.model_extra or {}) if not k.startswith("x_")]
        if bad:
            raise ValueError(f"scope extension keys must start with x_: {bad}")
        return self


class CompiledFor(BaseModel):
    """Identity the provider compiled for, taken from transport authentication. Never credentials."""

    model_config = ConfigDict(extra="forbid")
    principal: str
    actor: Optional[str] = None
    roles: Optional[List[str]] = None
    scopes: Optional[List[str]] = None
    authMethod: Optional[str] = None


class HintStatus(str, Enum):
    APPLIED = "applied"
    PARTIALLY_APPLIED = "partially_applied"
    NOT_SUPPORTED = "not_supported"
    OVERRIDDEN_BY_POLICY = "overridden_by_policy"


class HintOutcome(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: HintStatus
    requested: Optional[Any] = None
    note: Optional[str] = None


class SourceTier(str, Enum):
    TIER1_FILE = "Tier1_File"
    TIER2_CATALOG = "Tier2_Catalog"
    TIER3_AGGREGATOR = "Tier3_Aggregator"
    TIER3_NORMALIZED_HUB = "Tier3_NormalizedHub"  # deprecated alias for TIER3_AGGREGATOR


class TemporalCompleteness(str, Enum):
    BI_TEMPORAL = "bi_temporal"
    AS_OF_CONTENT_ONLY = "as_of_content_only"
    CURRENT_ONLY = "current_only"


class DisclosureMode(str, Enum):
    VERBOSE = "verbose"
    COUNT_ONLY = "count_only"
    OPAQUE_FILTERED = "opaque_filtered"


class SourceCapabilities(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sourceTier: SourceTier
    temporalCompleteness: TemporalCompleteness
    supportedDomains: List[str]
    supportedProfiles: Optional[List[str]] = None
    supportedRequestHints: Optional[List[str]] = None
    supportedPerspectives: Optional[List[str]] = None


class Budget(BaseModel):
    """RFC 0004: a ceiling in a stated unit, measured over the JCS form of subGraph."""
    model_config = ConfigDict(extra="forbid")
    ceiling: int = Field(ge=1)
    unit: Literal["tokens", "characters", "bytes"]
    tokenizer: Optional[str] = None


class BudgetUsage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    amount: int = Field(ge=0)
    unit: Literal["tokens", "characters", "bytes"]
    method: Literal["exact", "estimated"]
    tokenizer: Optional[str] = None


class Fingerprint(BaseModel):
    """RFC 0004: SHA-256 over the RFC 8785 canonical form of the covered members."""
    model_config = ConfigDict(extra="forbid")
    algorithm: Literal["sha-256"]
    canonicalization: Literal["jcs"]
    covers: List[str] = Field(min_length=1)
    value: str = Field(pattern=r"^[0-9a-f]{64}$")


class Constraints(BaseModel):
    # The schema allows additional, implementation-specific constraint keys.
    model_config = ConfigDict(extra="allow")
    maxHops: Optional[int] = Field(default=None, ge=1, le=8)
    budgetCeilingTokens: Optional[int] = Field(default=None, ge=1)  # deprecated: use budget
    budget: Optional[Budget] = None
    disclosureMode: Optional[DisclosureMode] = None


class IncludedItem(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    version: Optional[Union[int, str]] = None
    state: Literal[
        "measured", "confirmed_fact", "not_established", "not_published", "nothing_found"
    ]
    rung: Optional[str] = None


class ExcludedItem(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: Optional[str] = None
    reason: Literal["excluded_by_policy", "dropped_by_budget", "not_published"]
    disclosure: Optional[DisclosureMode] = None
    count: Optional[int] = Field(default=None, ge=1)


class HonestyManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    included: Optional[List[IncludedItem]] = None
    excluded: Optional[List[ExcludedItem]] = None
    budgetUsed: Optional[BudgetUsage] = None


class GovernanceAttestation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    algorithm: Literal["Ed25519", "RS256", "ES256"]
    issuer: str
    signature: str
    keyId: Optional[str] = None


class AlternateId(BaseModel):
    """RFC 0005: an id the same thing has in another system."""
    model_config = ConfigDict(extra="forbid")
    system: str
    id: str
    name: Optional[str] = None


class Assertion(BaseModel):
    """RFC 0005: who asserted a relationship (required on sameAs) and how."""
    model_config = ConfigDict(extra="forbid")
    assertedBy: str
    method: str
    rule: Optional[str] = None
    assertedAt: Optional[datetime] = None


class SourceEnvelope(BaseModel):
    """RFC 0005: an envelope a derived or aggregated envelope was built from."""
    model_config = ConfigDict(extra="forbid")
    provider: str
    envelopeId: str
    fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    compiledFor: Optional[str] = None


class OverlapCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    from_: str = Field(alias="from")
    provider: Optional[str] = None
    value: Any = None


class OverlapResolution(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["resolved", "conflict"]
    survivorFrom: Optional[str] = None
    rule: Optional[str] = None


class Overlap(BaseModel):
    """RFC 0005: correlated entities disagree about one attribute, and how that was resolved."""
    model_config = ConfigDict(extra="forbid")
    entityId: str
    attribute: str
    candidates: List[OverlapCandidate] = Field(min_length=2)
    resolution: OverlapResolution


class AnchorNode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    type: str
    domain: DomainType
    name: Optional[str] = None
    description: Optional[str] = None
    alternateIds: Optional[List[AlternateId]] = None
    facets: Dict[str, Any]


class GraphEntity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    type: str
    domain: DomainType
    name: Optional[str] = None
    description: Optional[str] = None
    hopDistance: int = Field(ge=1, le=8)
    alternateIds: Optional[List[AlternateId]] = None
    facets: Dict[str, Any]


class GraphRelationship(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sourceId: str
    targetId: str
    predicate: str
    verificationState: VerificationState
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    annotations: Optional[Dict[str, str]] = None
    assertion: Optional[Assertion] = None


class ProxyContinuationMarker(BaseModel):
    model_config = ConfigDict(extra="forbid")
    edgePredicate: str
    boundaryEntityId: str
    targetStubId: str
    targetStubType: Optional[str] = None
    resolutionUri: str
    reasonTruncated: Optional[
        Literal[
            "hop_budget_exceeded",
            "policy_boundary",
            "rate_limit",
            "external_authority",
            "source_scope_boundary",
        ]
    ] = None


class SubGraph(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rootAnchor: AnchorNode
    entities: List[GraphEntity]
    relationships: List[GraphRelationship]
    continuationMarkers: List[ProxyContinuationMarker] = Field(default_factory=list)


class CaxEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")
    caxVersion: Literal["0.2.0"] = SPEC_VERSION
    envelopeId: str
    timestamp: datetime
    asOfTime: datetime
    hubAsOf: Optional[datetime] = None
    version: Optional[str] = None
    supersedes: Optional[str] = None
    perspective: str = Field(min_length=1, max_length=256)
    question: Optional[Question] = None
    scope: Optional[Scope] = None
    compiledFor: Optional[CompiledFor] = None
    requestHandling: Optional[Dict[str, HintOutcome]] = None
    sourceCapabilities: Optional[SourceCapabilities] = None
    constraints: Optional[Constraints] = None
    manifest: Optional[HonestyManifest] = None
    fingerprint: Optional[Fingerprint] = None
    attestation: Optional[GovernanceAttestation] = None
    sources: Optional[List[SourceEnvelope]] = None
    overlaps: Optional[List[Overlap]] = None
    subGraph: SubGraph


def apply_perspective_filter(envelope: CaxEnvelope) -> CaxEnvelope:
    """Pre-serialization projection filter enforcing perspective domain masks and ODRL redaction."""
    data = envelope.model_copy(deep=True)
    if data.perspective == PerspectiveContext.BUSINESS_CONSUMER:
        # Strip low-level physical connection details from technical assets for business consumers
        for ent in data.subGraph.entities:
            if ent.domain == DomainType.TECHNICAL_ASSET:
                ent.facets.pop("connectionString", None)
                ent.facets.pop("rawSql", None)
    return data
