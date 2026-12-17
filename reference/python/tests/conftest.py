# SPDX-License-Identifier: Apache-2.0
# Copyright Contributors to the Context Advisory Exchange (CAX) project.
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(REPO / "reference" / "python"), str(REPO / "sdk" / "python"), str(REPO / "conformance" / "cli")]

FIXED_NOW = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def providers():
    from cax_reference.demo import load_providers

    return load_providers(clock=lambda: FIXED_NOW)


@pytest.fixture
def who():
    from cax_reference.demo import caller

    return caller


@pytest.fixture
def conformant():
    """Assert an envelope passes the schema and every conformance invariant."""
    import json

    import cax_conform
    import jsonschema
    from cax_conform import check_invariants, check_profiles, load_profile_validators, load_vocabulary

    schema = json.loads((REPO / "spec" / "cax-v0.2-envelope.schema.json").read_text())
    validator = jsonschema.Draft202012Validator(schema)
    profiles = load_profile_validators(REPO)
    load_vocabulary(REPO)
    cax_conform.EXTENSION_POINTS.update(cax_conform.load_extension_points(REPO))
    vendors = cax_conform.load_vendor_validators(REPO, [REPO / "demo" / "retail" / "vendor-extensions.json"])

    def check(env):
        errors = [e.message for e in validator.iter_errors(env)] + check_invariants(env) + check_profiles(env, profiles, vendors)
        assert not errors, errors
        return env

    return check
