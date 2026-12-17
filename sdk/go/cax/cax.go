// SPDX-License-Identifier: Apache-2.0
// Copyright Contributors to the Context Advisory Exchange (CAX) project.

// Package cax provides idiomatic Go types, client interfaces, validation helpers,
// and perspective-based projection filters for the Context Advisory Exchange (CAX v0.2.0).
package cax

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"strings"
	"time"
)

const SpecVersion = "0.2.0"

// PerspectiveContext identifies the perspective a sub-graph is projected for. It is an
// open identifier: the constants below are the well-known values, and providers may
// define others (preferably as a URI or reverse-DNS name).
type PerspectiveContext string

const (
	PerspectiveBusinessConsumer  PerspectiveContext = "BusinessConsumer"
	PerspectiveTechnicalBuilder  PerspectiveContext = "TechnicalBuilder"
	PerspectiveGovernanceAuditor PerspectiveContext = "GovernanceAuditor"
)

// DomainType identifies the core starter context domain of a sub-graph node.
type DomainType string

const (
	DomainTechnicalAsset        DomainType = "TechnicalAsset"
	DomainSemanticMetric        DomainType = "SemanticMetric"
	DomainProvenanceLineage     DomainType = "ProvenanceLineage"
	DomainGovernancePolicy      DomainType = "GovernancePolicy"
	DomainAccountabilitySteward DomainType = "AccountabilitySteward"
)

// VerificationState indicates how an edge relationship was established or verified.
type VerificationState string

const (
	VerificationVerifiedByLineage   VerificationState = "verifiedByLineage"
	VerificationUnverifiedException VerificationState = "unverifiedException"
	VerificationDeclaredDependency  VerificationState = "declaredDependency"
	VerificationPromised            VerificationState = "promised"
)

// Question is the question the context was compiled to answer: a reference to a
// registered question, free text, or both.
type Question struct {
	Ref           string   `json:"ref,omitempty"`
	Text          string   `json:"text,omitempty"`
	Intent        string   `json:"intent,omitempty"`
	FocusEntities []string `json:"focusEntities,omitempty"`
}

// TimeWindow bounds the period a scope covers.
type TimeWindow struct {
	From *time.Time `json:"from,omitempty"`
	To   *time.Time `json:"to,omitempty"`
}

// Scope is the slice of the world the context should cover. Keys outside the
// standard set must start with "x_"; they are kept in Extensions.
type Scope struct {
	Locations            []string                   `json:"locations,omitempty"`
	TimeWindow           *TimeWindow                `json:"timeWindow,omitempty"`
	BusinessCapabilities []string                   `json:"businessCapabilities,omitempty"`
	Organizations        []string                   `json:"organizations,omitempty"`
	RegulatoryRegimes    []string                   `json:"regulatoryRegimes,omitempty"`
	QualityFloor         string                     `json:"qualityFloor,omitempty"`
	Extensions           map[string]json.RawMessage `json:"-"`
}

var scopeKnownKeys = map[string]bool{
	"locations": true, "timeWindow": true, "businessCapabilities": true,
	"organizations": true, "regulatoryRegimes": true, "qualityFloor": true,
}

// UnmarshalJSON decodes known scope fields and keeps extension keys in Extensions.
func (s *Scope) UnmarshalJSON(data []byte) error {
	type plain Scope
	var p plain
	if err := json.Unmarshal(data, &p); err != nil {
		return err
	}
	ext, err := unknownKeys(data, scopeKnownKeys)
	if err != nil {
		return err
	}
	p.Extensions = ext
	*s = Scope(p)
	return nil
}

// MarshalJSON writes known scope fields plus any Extensions.
func (s Scope) MarshalJSON() ([]byte, error) {
	type plain Scope
	return withExtensions(plain(s), s.Extensions, scopeKnownKeys)
}

// CompiledFor records who the provider compiled the envelope for, as established by
// the transport's authentication. It never carries tokens or other credentials.
type CompiledFor struct {
	Principal  string   `json:"principal"`
	Actor      string   `json:"actor,omitempty"`
	Roles      []string `json:"roles,omitempty"`
	Scopes     []string `json:"scopes,omitempty"`
	AuthMethod string   `json:"authMethod,omitempty"`
}

var compiledForKnownKeys = map[string]bool{"principal": true, "actor": true, "roles": true, "scopes": true, "authMethod": true}

// UnmarshalJSON rejects unknown keys, so a token or key placed in compiledFor is an
// error rather than something silently carried along.
func (c *CompiledFor) UnmarshalJSON(data []byte) error {
	type plain CompiledFor
	var p plain
	if err := json.Unmarshal(data, &p); err != nil {
		return err
	}
	ext, err := unknownKeys(data, compiledForKnownKeys)
	if err != nil {
		return err
	}
	for k := range ext {
		return fmt.Errorf("cax: compiledFor does not allow key %q (identity only, never credentials)", k)
	}
	*c = CompiledFor(p)
	return nil
}

// HintStatus reports how a provider treated one request hint.
type HintStatus string

const (
	HintApplied            HintStatus = "applied"
	HintPartiallyApplied   HintStatus = "partially_applied"
	HintNotSupported       HintStatus = "not_supported"
	HintOverriddenByPolicy HintStatus = "overridden_by_policy"
)

// HintOutcome is one entry of an envelope's requestHandling map.
type HintOutcome struct {
	Status    HintStatus      `json:"status"`
	Requested json.RawMessage `json:"requested,omitempty"`
	Note      string          `json:"note,omitempty"`
}

// SourceCapabilities declares what the producing source can guarantee.
type SourceCapabilities struct {
	SourceTier           string   `json:"sourceTier"`
	TemporalCompleteness string   `json:"temporalCompleteness"`
	SupportedDomains     []string `json:"supportedDomains"`
	SupportedProfiles    []string `json:"supportedProfiles,omitempty"`
	// SupportedRequestHints uses the same names as requestHandling keys, e.g. scope.locations.
	SupportedRequestHints []string             `json:"supportedRequestHints,omitempty"`
	SupportedPerspectives []PerspectiveContext `json:"supportedPerspectives,omitempty"`
}

// Source tiers.
const (
	SourceTier1File       = "Tier1_File"
	SourceTier2Catalog    = "Tier2_Catalog"
	SourceTier3Aggregator = "Tier3_Aggregator"
	// Deprecated: use SourceTier3Aggregator.
	SourceTier3NormalizedHub = "Tier3_NormalizedHub"
)

// Temporal completeness values.
const (
	TemporalBiTemporal      = "bi_temporal"
	TemporalAsOfContentOnly = "as_of_content_only"
	TemporalCurrentOnly     = "current_only"
)

// DisclosureMode controls how excluded items are reported in the honesty manifest.
type DisclosureMode string

const (
	DisclosureVerbose        DisclosureMode = "verbose"
	DisclosureCountOnly      DisclosureMode = "count_only"
	DisclosureOpaqueFiltered DisclosureMode = "opaque_filtered"
)

// Constraints bound the sub-graph. The schema allows implementation-specific keys,
// which are preserved in Extensions and written back on marshal.
type Constraints struct {
	MaxHops             int                        `json:"maxHops,omitempty"`
	BudgetCeilingTokens int                        `json:"budgetCeilingTokens,omitempty"` // Deprecated: use Budget.
	Budget              *Budget                    `json:"budget,omitempty"`
	DisclosureMode      DisclosureMode             `json:"disclosureMode,omitempty"`
	Extensions          map[string]json.RawMessage `json:"-"`
}

var constraintKnownKeys = map[string]bool{"maxHops": true, "budgetCeilingTokens": true, "budget": true, "disclosureMode": true}

// Budget is a ceiling in a stated unit, measured over the RFC 8785 (JCS) form of the
// sub-graph (RFC 0004).
type Budget struct {
	Ceiling   int    `json:"ceiling"`
	Unit      string `json:"unit"`
	Tokenizer string `json:"tokenizer,omitempty"`
}

// BudgetUsage reports how much of the budget the returned sub-graph uses.
type BudgetUsage struct {
	Amount    int    `json:"amount"`
	Unit      string `json:"unit"`
	Method    string `json:"method"`
	Tokenizer string `json:"tokenizer,omitempty"`
}

// Fingerprint is SHA-256 over the RFC 8785 (JCS) canonical form of the covered
// envelope members (RFC 0004).
type Fingerprint struct {
	Algorithm        string   `json:"algorithm"`
	Canonicalization string   `json:"canonicalization"`
	Covers           []string `json:"covers"`
	Value            string   `json:"value"`
}

// UnmarshalJSON decodes known constraint fields and keeps any others in Extensions.
func (c *Constraints) UnmarshalJSON(data []byte) error {
	type plain Constraints
	var p plain
	if err := json.Unmarshal(data, &p); err != nil {
		return err
	}
	ext, err := unknownKeys(data, constraintKnownKeys)
	if err != nil {
		return err
	}
	p.Extensions = ext
	*c = Constraints(p)
	return nil
}

// MarshalJSON writes known constraint fields plus any Extensions.
func (c Constraints) MarshalJSON() ([]byte, error) {
	type plain Constraints
	return withExtensions(plain(c), c.Extensions, constraintKnownKeys)
}

// unknownKeys returns the members of a JSON object whose keys are not in known, or nil.
func unknownKeys(data []byte, known map[string]bool) (map[string]json.RawMessage, error) {
	var all map[string]json.RawMessage
	if err := json.Unmarshal(data, &all); err != nil {
		return nil, err
	}
	var ext map[string]json.RawMessage
	for k, v := range all {
		if !known[k] {
			if ext == nil {
				ext = map[string]json.RawMessage{}
			}
			ext[k] = v
		}
	}
	return ext, nil
}

// withExtensions marshals v and adds the extension members that do not clash with known keys.
func withExtensions(v interface{}, ext map[string]json.RawMessage, known map[string]bool) ([]byte, error) {
	base, err := json.Marshal(v)
	if err != nil || len(ext) == 0 {
		return base, err
	}
	var all map[string]json.RawMessage
	if err := json.Unmarshal(base, &all); err != nil {
		return nil, err
	}
	for k, val := range ext {
		if !known[k] {
			all[k] = val
		}
	}
	return json.Marshal(all)
}

// IncludedItem records an item that made it into the sub-graph and its epistemic state.
type IncludedItem struct {
	ID      string          `json:"id"`
	Version json.RawMessage `json:"version,omitempty"` // integer or string
	State   string          `json:"state"`
	Rung    string          `json:"rung,omitempty"`
}

// ExcludedItem records an item (or a count of items) left out, and why.
type ExcludedItem struct {
	ID         string         `json:"id,omitempty"`
	Reason     string         `json:"reason"`
	Disclosure DisclosureMode `json:"disclosure,omitempty"`
	Count      int            `json:"count,omitempty"`
}

// HonestyManifest states what was included and what was excluded from the sub-graph.
type HonestyManifest struct {
	Included   []IncludedItem `json:"included,omitempty"`
	Excluded   []ExcludedItem `json:"excluded,omitempty"`
	BudgetUsed *BudgetUsage   `json:"budgetUsed,omitempty"`
}

// MarshalJSON keeps the difference between an absent list (nil) and an explicitly
// empty one ([]). An empty excluded list is meaningful under opaque_filtered disclosure.
func (m HonestyManifest) MarshalJSON() ([]byte, error) {
	out := map[string]interface{}{}
	if m.Included != nil {
		out["included"] = m.Included
	}
	if m.Excluded != nil {
		out["excluded"] = m.Excluded
	}
	if m.BudgetUsed != nil {
		out["budgetUsed"] = m.BudgetUsed
	}
	return json.Marshal(out)
}

// GovernanceAttestation carries optional cryptographic proof of sub-graph assembly.
type GovernanceAttestation struct {
	Algorithm string `json:"algorithm"`
	Issuer    string `json:"issuer"`
	Signature string `json:"signature"`
	KeyID     string `json:"keyId,omitempty"`
}

// AlternateID is an id the same thing has in another system (RFC 0005).
type AlternateID struct {
	System string `json:"system"`
	ID     string `json:"id"`
	Name   string `json:"name,omitempty"`
}

// Assertion says who asserted a relationship and how. Required on sameAs (RFC 0005).
type Assertion struct {
	AssertedBy string     `json:"assertedBy"`
	Method     string     `json:"method"`
	Rule       string     `json:"rule,omitempty"`
	AssertedAt *time.Time `json:"assertedAt,omitempty"`
}

// SourceEnvelope cites an envelope that a derived or aggregated envelope was built from (RFC 0005).
type SourceEnvelope struct {
	Provider    string `json:"provider"`
	EnvelopeID  string `json:"envelopeId"`
	Fingerprint string `json:"fingerprint"`
	CompiledFor string `json:"compiledFor,omitempty"`
}

// OverlapCandidate is one correlated entity's value for an attribute.
type OverlapCandidate struct {
	From     string      `json:"from"`
	Provider string      `json:"provider,omitempty"`
	Value    interface{} `json:"value"`
}

// OverlapResolution says whether a survivorship rule chose a candidate.
type OverlapResolution struct {
	Status       string `json:"status"`
	SurvivorFrom string `json:"survivorFrom,omitempty"`
	Rule         string `json:"rule,omitempty"`
}

// Overlap records correlated entities that disagree about one attribute (RFC 0005).
type Overlap struct {
	EntityID   string             `json:"entityId"`
	Attribute  string             `json:"attribute"`
	Candidates []OverlapCandidate `json:"candidates"`
	Resolution OverlapResolution  `json:"resolution"`
}

// AnchorNode represents the root conceptual entity (0-hop boundary) of a sub-graph.
type AnchorNode struct {
	ID           string                 `json:"id"`
	Type         string                 `json:"type"`
	Domain       DomainType             `json:"domain"`
	Name         string                 `json:"name,omitempty"`
	Description  string                 `json:"description,omitempty"`
	AlternateIDs []AlternateID          `json:"alternateIds,omitempty"`
	Facets       map[string]interface{} `json:"facets"`
}

// GraphEntity represents a node linked within the allocated maxHops traversal budget.
type GraphEntity struct {
	ID           string                 `json:"id"`
	Type         string                 `json:"type"`
	Domain       DomainType             `json:"domain"`
	Name         string                 `json:"name,omitempty"`
	Description  string                 `json:"description,omitempty"`
	HopDistance  int                    `json:"hopDistance"`
	AlternateIDs []AlternateID          `json:"alternateIds,omitempty"`
	Facets       map[string]interface{} `json:"facets"`
}

// GraphRelationship represents a directed cross-domain or intra-domain edge.
type GraphRelationship struct {
	SourceID          string            `json:"sourceId"`
	TargetID          string            `json:"targetId"`
	Predicate         string            `json:"predicate"`
	VerificationState VerificationState `json:"verificationState"`
	Confidence        *float64          `json:"confidence,omitempty"`
	Annotations       map[string]string `json:"annotations,omitempty"`
	Assertion         *Assertion        `json:"assertion,omitempty"`
}

// ProxyContinuationMarker provides a lazy-traversal pointer where a branch was truncated.
type ProxyContinuationMarker struct {
	EdgePredicate    string `json:"edgePredicate"`
	BoundaryEntityID string `json:"boundaryEntityId"`
	TargetStubID     string `json:"targetStubId"`
	TargetStubType   string `json:"targetStubType,omitempty"`
	ResolutionURI    string `json:"resolutionUri"`
	ReasonTruncated  string `json:"reasonTruncated,omitempty"`
}

// Reasons a branch was truncated with a ProxyContinuationMarker.
const (
	ReasonHopBudgetExceeded   = "hop_budget_exceeded"
	ReasonPolicyBoundary      = "policy_boundary"
	ReasonRateLimit           = "rate_limit"
	ReasonExternalAuthority   = "external_authority"
	ReasonSourceScopeBoundary = "source_scope_boundary"
)

// SubGraph encapsulates the root anchor, linked entities, relationships, and proxy markers.
type SubGraph struct {
	RootAnchor          AnchorNode                `json:"rootAnchor"`
	Entities            []GraphEntity             `json:"entities"`
	Relationships       []GraphRelationship       `json:"relationships"`
	ContinuationMarkers []ProxyContinuationMarker `json:"continuationMarkers,omitempty"`
}

// MarshalJSON always writes entities and relationships (required by the schema, as []
// when empty) and writes continuationMarkers whenever it was set, even if empty.
func (g SubGraph) MarshalJSON() ([]byte, error) {
	entities, relationships := g.Entities, g.Relationships
	if entities == nil {
		entities = []GraphEntity{}
	}
	if relationships == nil {
		relationships = []GraphRelationship{}
	}
	out := map[string]interface{}{
		"rootAnchor":    g.RootAnchor,
		"entities":      entities,
		"relationships": relationships,
	}
	if g.ContinuationMarkers != nil {
		out["continuationMarkers"] = g.ContinuationMarkers
	}
	return json.Marshal(out)
}

// Envelope is the top-level CAX v0.2.0 wire payload.
type Envelope struct {
	CaxVersion         string                 `json:"caxVersion"`
	EnvelopeID         string                 `json:"envelopeId"`
	Timestamp          time.Time              `json:"timestamp"`
	AsOfTime           time.Time              `json:"asOfTime"`
	HubAsOf            *time.Time             `json:"hubAsOf,omitempty"`
	Version            string                 `json:"version,omitempty"`
	Supersedes         string                 `json:"supersedes,omitempty"`
	Perspective        PerspectiveContext     `json:"perspective"`
	Question           *Question              `json:"question,omitempty"`
	Scope              *Scope                 `json:"scope,omitempty"`
	CompiledFor        *CompiledFor           `json:"compiledFor,omitempty"`
	RequestHandling    map[string]HintOutcome `json:"requestHandling,omitempty"`
	SourceCapabilities *SourceCapabilities    `json:"sourceCapabilities,omitempty"`
	Constraints        *Constraints           `json:"constraints,omitempty"`
	Manifest           *HonestyManifest       `json:"manifest,omitempty"`
	Fingerprint        *Fingerprint           `json:"fingerprint,omitempty"`
	Attestation        *GovernanceAttestation `json:"attestation,omitempty"`
	Sources            []SourceEnvelope       `json:"sources,omitempty"`
	Overlaps           []Overlap              `json:"overlaps,omitempty"`
	SubGraph           SubGraph               `json:"subGraph"`
}

// SubGraphRequest defines parameters for querying a perspective-filtered context sub-graph.
type SubGraphRequest struct {
	AnchorID    string             `json:"anchorId"`
	Perspective PerspectiveContext `json:"perspective,omitempty"`
	MaxHops     int                `json:"maxHops,omitempty"`
	AsOfTime    *time.Time         `json:"asOfTime,omitempty"`
	Question    *Question          `json:"question,omitempty"`
	Scope       *Scope             `json:"scope,omitempty"`
}

// ContinuationRequest defines parameters for lazily expanding a ProxyContinuationMarker.
type ContinuationRequest struct {
	ResolutionURI  string             `json:"resolutionUri"`
	Perspective    PerspectiveContext `json:"perspective"`
	AdditionalHops int                `json:"additionalHops,omitempty"`
}

// ContextClient defines the standard transport-agnostic Go client interface for CAX.
// Implementations can wrap MCP Resources/Tools, A2A Task Artifacts, HTTP gateways,
// or any catalog or metadata service that serves CAX sub-graphs.
type ContextClient interface {
	// GetContextSubGraph resolves a bounded, perspective-filtered sub-graph around an anchor entity.
	GetContextSubGraph(ctx context.Context, req SubGraphRequest) (*Envelope, error)

	// ContinueSubGraph lazily expands a truncated branch using a ProxyContinuationMarker URI.
	ContinueSubGraph(ctx context.Context, req ContinuationRequest) (*Envelope, error)
}

// UnmarshalAndValidate parses raw JSON bytes into a CAX Envelope and checks core invariants.
func UnmarshalAndValidate(data []byte) (*Envelope, error) {
	var env Envelope
	if err := json.Unmarshal(data, &env); err != nil {
		return nil, fmt.Errorf("cax: failed to decode envelope JSON: %w", err)
	}
	if err := env.Validate(); err != nil {
		return nil, err
	}
	return &env, nil
}

// Validate verifies required CAX v0.2.0 envelope invariants.
func (e *Envelope) Validate() error {
	if e.CaxVersion != SpecVersion {
		return fmt.Errorf("cax: unsupported caxVersion %q (expected %q)", e.CaxVersion, SpecVersion)
	}
	if e.EnvelopeID == "" {
		return errors.New("cax: envelopeId is required")
	}
	if e.Perspective == "" || len(e.Perspective) > 256 {
		return fmt.Errorf("cax: perspective must be 1..256 characters, got %q", e.Perspective)
	}
	if e.Question != nil && e.Question.Ref == "" && e.Question.Text == "" && e.Question.Intent == "" && len(e.Question.FocusEntities) == 0 {
		return errors.New("cax: question must carry at least one of ref, text, intent, focusEntities")
	}
	if e.Scope != nil {
		for k := range e.Scope.Extensions {
			if !strings.HasPrefix(k, "x_") {
				return fmt.Errorf("cax: scope extension key %q must start with x_", k)
			}
		}
	}
	if e.CompiledFor != nil && e.CompiledFor.Principal == "" {
		return errors.New("cax: compiledFor.principal is required")
	}
	for hint, outcome := range e.RequestHandling {
		switch outcome.Status {
		case HintApplied, HintPartiallyApplied, HintNotSupported, HintOverriddenByPolicy:
		default:
			return fmt.Errorf("cax: requestHandling[%q] has invalid status %q", hint, outcome.Status)
		}
	}
	if e.SubGraph.RootAnchor.ID == "" {
		return errors.New("cax: subGraph.rootAnchor.id is required")
	}
	for _, ent := range e.SubGraph.Entities {
		if ent.HopDistance < 1 || ent.HopDistance > 8 {
			return fmt.Errorf("cax: entity %q hopDistance %d out of bounds [1..8]", ent.ID, ent.HopDistance)
		}
	}
	for _, rel := range e.SubGraph.Relationships {
		switch rel.VerificationState {
		case VerificationVerifiedByLineage, VerificationUnverifiedException, VerificationDeclaredDependency, VerificationPromised:
		default:
			return fmt.Errorf("cax: invalid relationship verificationState %q", rel.VerificationState)
		}
	}
	return nil
}

// ApplyPerspectiveFilter enforces pre-serialization perspective redaction rules.
func ApplyPerspectiveFilter(env *Envelope) {
	if env == nil {
		return
	}
	if env.Perspective == PerspectiveBusinessConsumer {
		for i := range env.SubGraph.Entities {
			if env.SubGraph.Entities[i].Domain == DomainTechnicalAsset && env.SubGraph.Entities[i].Facets != nil {
				delete(env.SubGraph.Entities[i].Facets, "connectionString")
				delete(env.SubGraph.Entities[i].Facets, "rawSql")
			}
		}
	}
}

// UnverifiedExceptions returns all relationships flagged with verificationState == unverifiedException.
func (e *Envelope) UnverifiedExceptions() []GraphRelationship {
	var alerts []GraphRelationship
	for _, rel := range e.SubGraph.Relationships {
		if rel.VerificationState == VerificationUnverifiedException {
			alerts = append(alerts, rel)
		}
	}
	return alerts
}
