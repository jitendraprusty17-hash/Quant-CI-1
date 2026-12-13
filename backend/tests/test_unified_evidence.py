import json
import subprocess
from copy import deepcopy
from uuid import UUID

import pytest

from backend.app.intelligence.documentation import DocumentationPolicy
from backend.app.intelligence.unified_evidence import (
    EvidenceValidationError,
    validate_worker_evidence,
)
from integrations.quantci_ci.client import checkout_impact

BASE = "a" * 40
HEAD = "b" * 40

POLICY = {
    "repository_id": str(UUID(int=1)),
    "github_repository_id": "42",
    "paths": ["README.md"],
}


@pytest.fixture
def documentation_report():
    revision = DocumentationPolicy(
        UUID(POLICY["repository_id"]),
        POLICY["github_repository_id"],
        frozenset(POLICY["paths"]),
    ).revision

    return {
        "base_sha": BASE,
        "head_sha": HEAD,
        "analyzer_version": "quantci-transitive-impact-v1",
        "state": "unknown",
        "reasons": [
            "no_core_candidate_path_found",
            "core_safety_not_proven",
        ],
        "direct_core_count": 0,
        "indirect_core_count": 0,
        "evidence": [],
        "unified_impact": {
            "version": "quantci-unified-impact-v1",
            "base_sha": BASE,
            "head_sha": HEAD,
            "repository_id": POLICY["repository_id"],
            "github_repository_id": POLICY["github_repository_id"],
            "documentation_policy_revision": revision,
            "state": "documentation_only_candidate",
            "change_categories": ["documentation"],
            "changed_paths": ["README.md"],
            "documentation": {
                "analyzer_version": "quantci-documentation-v1",
                "state": "documentation_only_candidate",
                "reasons": [],
                "checked_paths": ["README.md"],
            },
            "static_nonimpact": {
                "version": "quantci-static-nonimpact-v1",
                "state": "unknown",
                "reasons": ["unsupported_change_category"],
            },
            "dynamic_uncertainty": {
                "version": "quantci-dynamic-uncertainty-v1",
                "assessed": False,
                "reasons": [],
            },
            "completeness": {
                "change_inventory": True,
                "python_semantics": False,
                "base_graph": True,
                "head_graph": True,
                "base_core_inventory": True,
                "head_core_inventory": True,
                "runtime_coverage": "unverified",
            },
            "full_suite_required": True,
        },
    }


@pytest.fixture
def static_report(documentation_report):
    report = deepcopy(documentation_report)
    unified = report["unified_impact"]

    unified.update(
        {
            "state": "static_nonimpact_candidate",
            "change_categories": ["application_logic"],
            "changed_paths": ["formatter.py"],
        }
    )

    unified["documentation"].update(
        {
            "state": "unknown",
            "reasons": ["non_documentation_change"],
            "checked_paths": [],
        }
    )

    unified["static_nonimpact"].update(
        {
            "state": "static_nonimpact_candidate",
            "reasons": [
                "no_static_core_dependency_path",
                "runtime_nonimpact_not_proven",
                "full_suite_still_required",
            ],
        }
    )

    unified["dynamic_uncertainty"].update(
        {
            "assessed": True,
            "reasons": ["no_recognized_dynamic_dependency_signals"],
        }
    )

    unified["completeness"]["python_semantics"] = True

    return report


def validate(report):
    return validate_worker_evidence(
        json.dumps(report),
        BASE,
        HEAD,
        POLICY,
    )


def test_valid_documentation_candidate(documentation_report):
    result = validate(documentation_report)

    assert result["unified_impact"]["state"] == "documentation_only_candidate"
    assert result["unified_impact"]["full_suite_required"] is True


def test_valid_static_candidate(static_report):
    result = validate(static_report)

    assert result["unified_impact"]["state"] == "static_nonimpact_candidate"
    assert result["unified_impact"]["full_suite_required"] is True


def test_valid_unknown_impact(documentation_report):
    unified = documentation_report["unified_impact"]

    unified["state"] = "unknown"
    unified["documentation"]["state"] = "unknown"
    unified["documentation"]["reasons"] = ["documentation_content_unverified"]
    unified["documentation"]["checked_paths"] = []

    assert validate(documentation_report)["unified_impact"]["state"] == "unknown"


def test_valid_core_impact(static_report):
    static_report["state"] = "candidate_detected"
    static_report["direct_core_count"] = 1

    static_report["evidence"] = [
        {
            "snapshot": "head",
            "changed_path": "formatter.py",
            "core_path": "formatter.py",
            "chain": ["formatter.py"],
        }
    ]

    unified = static_report["unified_impact"]
    unified["state"] = "core_affected"
    unified["static_nonimpact"]["state"] = "core_affected"

    unified["dynamic_uncertainty"].update(
        {
            "assessed": False,
            "reasons": [],
        }
    )

    assert validate(static_report)["state"] == "candidate_detected"


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("version", "unknown-version"),
        ("head_sha", "c" * 40),
        ("base_sha", "d" * 40),
        ("repository_id", str(UUID(int=2))),
        ("github_repository_id", "99"),
        ("documentation_policy_revision", "invalid"),
        ("full_suite_required", False),
        ("full_suite_required", 1),
        ("state", "safe_to_skip"),
        ("changed_paths", ["../README.md"]),
        ("changed_paths", ["README.md", "README.md"]),
        ("changed_paths", ["other.md"]),
        ("change_categories", ["security"]),
        ("change_categories", ["documentation", "unknown_category"]),
    ],
)
def test_invalid_unified_evidence(documentation_report, key, value):
    documentation_report["unified_impact"][key] = value

    with pytest.raises(EvidenceValidationError):
        validate(documentation_report)


@pytest.mark.parametrize(
    "field",
    [
        "change_inventory",
        "python_semantics",
        "base_graph",
        "head_graph",
        "base_core_inventory",
        "head_core_inventory",
    ],
)
def test_incomplete_static_evidence(static_report, field):
    static_report["unified_impact"]["completeness"][field] = False

    with pytest.raises(EvidenceValidationError):
        validate(static_report)


def test_dynamic_uncertainty_blocks_static_candidate(static_report):
    static_report["unified_impact"]["dynamic_uncertainty"]["reasons"] = [
        "dynamic_dependency_detected"
    ]

    with pytest.raises(EvidenceValidationError):
        validate(static_report)


def test_forged_runtime_coverage(static_report):
    static_report["unified_impact"]["completeness"]["runtime_coverage"] = "verified"

    with pytest.raises(EvidenceValidationError):
        validate(static_report)


def test_missing_unified_evidence(documentation_report):
    del documentation_report["unified_impact"]

    with pytest.raises(EvidenceValidationError):
        validate(documentation_report)


def test_unexpected_field(documentation_report):
    documentation_report["unified_impact"]["skip_tests"] = True

    with pytest.raises(EvidenceValidationError):
        validate(documentation_report)


def test_contradictory_core_impact(documentation_report):
    documentation_report["state"] = "candidate_detected"

    with pytest.raises(EvidenceValidationError):
        validate(documentation_report)


def test_unapproved_documentation(documentation_report):
    unified = documentation_report["unified_impact"]

    unified["changed_paths"] = ["other.md"]
    unified["documentation"]["checked_paths"] = ["other.md"]

    with pytest.raises(EvidenceValidationError):
        validate(documentation_report)


def test_missing_documentation_policy(documentation_report):
    with pytest.raises(EvidenceValidationError):
        validate_worker_evidence(
            json.dumps(documentation_report),
            BASE,
            HEAD,
        )


@pytest.mark.parametrize(
    "payload",
    [
        b"{",
        b"null",
        b"[]",
        b'{"state":"unknown","state":"clear"}',
        b"x" * 2_000_001,
    ],
)
def test_invalid_raw_payload(payload):
    with pytest.raises(EvidenceValidationError):
        validate_worker_evidence(payload, BASE, HEAD, POLICY)


def test_valid_client_candidate_preserves_full_suite(
    monkeypatch,
    documentation_report,
):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args,
            0,
            json.dumps(documentation_report),
        ),
    )

    result = checkout_impact(BASE, HEAD, POLICY)

    assert result["core_impact"] == "unknown"
    assert result["evidence_validation"] == "schema_validated"
    assert result["full_suite_required"] is True


def test_invalid_client_evidence_fails_closed(
    monkeypatch,
    documentation_report,
):
    documentation_report["unified_impact"]["full_suite_required"] = False

    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args,
            0,
            json.dumps(documentation_report),
        ),
    )

    result = checkout_impact(BASE, HEAD, POLICY)

    assert result["core_impact"] == "unknown"
    assert result["reasons"] == ["invalid_impact_evidence"]
    assert result["full_suite_required"] is True
    assert result["evidence_validation"] == "unverified"


@pytest.mark.parametrize("value", [True, -1, 1.5, "1", 2**53, None])
def test_invalid_cache_counts_fail_closed(monkeypatch, documentation_report, value):
    cache = {name: {"hits": 1, "misses": 0} for name in ("blobs", "core", "dependency")}
    cache["dependency"]["hits"] = value
    raw = json.dumps({"report": documentation_report, "cache": cache})
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(args, 0, raw),
    )
    stats = {}
    impact = checkout_impact(BASE, HEAD, POLICY, cache_stats=stats)
    assert not stats
    assert impact["full_suite_required"]
    assert impact["reasons"] == ["invalid_impact_evidence"]


def test_timeout_fails_closed(monkeypatch):
    def fail(*args, **kwargs):
        raise subprocess.TimeoutExpired("analysis", 90)

    monkeypatch.setattr(subprocess, "run", fail)

    result = checkout_impact(BASE, HEAD, POLICY)

    assert result["core_impact"] == "unknown"
    assert result["full_suite_required"] is True
    assert result["reasons"] == ["impact_analysis_timeout"]
