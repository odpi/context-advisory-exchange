// SPDX-License-Identifier: Apache-2.0
// Copyright Contributors to the Context Advisory Exchange (CAX) project.

package cax

import (
	"encoding/json"
	"os"
	"path/filepath"
	"reflect"
	"testing"
	"time"
)

func validEnvelopeFiles(t *testing.T) []string {
	t.Helper()
	fixtures, err := filepath.Glob("../../../conformance/fixtures/valid/*.json")
	if err != nil {
		t.Fatal(err)
	}
	examples, err := filepath.Glob("../../../examples/*.json")
	if err != nil {
		t.Fatal(err)
	}
	files := append(fixtures, examples...)
	if len(fixtures) < 7 {
		t.Fatalf("expected at least 7 valid fixtures, found %d", len(fixtures))
	}
	return files
}

// normalizeTimes rewrites RFC 3339 timestamps so that "Z" and "+00:00" compare equal.
func normalizeTimes(v interface{}) interface{} {
	switch x := v.(type) {
	case map[string]interface{}:
		for k, val := range x {
			x[k] = normalizeTimes(val)
		}
		return x
	case []interface{}:
		for i := range x {
			x[i] = normalizeTimes(x[i])
		}
		return x
	case string:
		if ts, err := time.Parse(time.RFC3339Nano, x); err == nil {
			return ts.UTC().Format(time.RFC3339Nano)
		}
		return x
	default:
		return v
	}
}

// TestValidEnvelopesRoundTrip checks that every valid fixture parses, validates,
// and marshals back without losing or changing any field.
func TestValidEnvelopesRoundTrip(t *testing.T) {
	for _, path := range validEnvelopeFiles(t) {
		t.Run(filepath.Base(path), func(t *testing.T) {
			raw, err := os.ReadFile(path)
			if err != nil {
				t.Fatal(err)
			}
			env, err := UnmarshalAndValidate(raw)
			if err != nil {
				t.Fatalf("UnmarshalAndValidate: %v", err)
			}
			out, err := json.Marshal(env)
			if err != nil {
				t.Fatal(err)
			}
			var want, got interface{}
			if err := json.Unmarshal(raw, &want); err != nil {
				t.Fatal(err)
			}
			if err := json.Unmarshal(out, &got); err != nil {
				t.Fatal(err)
			}
			want, got = normalizeTimes(want), normalizeTimes(got)
			if !reflect.DeepEqual(want, got) {
				wb, _ := json.MarshalIndent(want, "", "  ")
				gb, _ := json.MarshalIndent(got, "", "  ")
				t.Errorf("round trip changed the envelope\nwant: %s\ngot:  %s", wb, gb)
			}
		})
	}
}

func TestSchemaInvalidFixturesRejected(t *testing.T) {
	for _, name := range []string{
		"invalid_hop_overflow.json",
		"invalid_verification_state.json",
		"invalid_credential_in_compiled_for.json",
	} {
		raw, err := os.ReadFile(filepath.Join("../../../conformance/fixtures/invalid", name))
		if err != nil {
			t.Fatal(err)
		}
		if _, err := UnmarshalAndValidate(raw); err == nil {
			t.Errorf("%s: expected validation error", name)
		}
	}
}

func TestOpenPerspectiveAndScopeExtensions(t *testing.T) {
	raw, err := os.ReadFile("../../../examples/metric_trust_arr_audit.json")
	if err != nil {
		t.Fatal(err)
	}
	var doc map[string]interface{}
	if err := json.Unmarshal(raw, &doc); err != nil {
		t.Fatal(err)
	}
	doc["perspective"] = "urn:example:perspective:ClinicalReviewer"
	doc["scope"].(map[string]interface{})["x_site"] = "plant-7"
	ok, _ := json.Marshal(doc)
	env, err := UnmarshalAndValidate(ok)
	if err != nil {
		t.Fatalf("custom perspective and x_ scope key should be accepted: %v", err)
	}
	if string(env.Scope.Extensions["x_site"]) != `"plant-7"` {
		t.Errorf("scope extension not kept: %v", env.Scope.Extensions)
	}

	doc["scope"].(map[string]interface{})["site"] = "plant-7"
	bad, _ := json.Marshal(doc)
	if _, err := UnmarshalAndValidate(bad); err == nil {
		t.Error("unprefixed scope extension key should be rejected")
	}
}
