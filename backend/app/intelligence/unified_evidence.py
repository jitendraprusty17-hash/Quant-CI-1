import json
import re
from uuid import UUID

from backend.app.intelligence.change_classifier import path_categories
from backend.app.intelligence.commit_diff import SHA_PATTERN, validate_path
from backend.app.intelligence.documentation import VERSION as DOCUMENTATION_VERSION
from backend.app.intelligence.documentation import DocumentationPolicy
from backend.app.intelligence.dynamic_uncertainty import DYNAMIC_VERSION
from backend.app.intelligence.nonimpact import NONIMPACT_VERSION
from backend.app.intelligence.transitive_impact import IMPACT_VERSION

UNIFIED_VERSION = "quantci-unified-impact-v1"

MAX_EVIDENCE_BYTES = 2_000_000
MAX_PATHS = 5000
MAX_PATH_LENGTH = 4096
MAX_REASONS = 256

STATES = {
    "unknown",
    "core_affected",
    "documentation_only_candidate",
    "static_nonimpact_candidate",
}

CATEGORIES = {
    "security",
    "database",
    "dependency",
    "configuration",
    "ci_cd",
    "unknown",
    "test",
    "presentation",
    "documentation",
    "application_logic",
}


class EvidenceValidationError(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise EvidenceValidationError(reason)


def exact_keys(value, keys):
    require(
        isinstance(value, dict) and set(value) == set(keys),
        "invalid_evidence_structure",
    )


def reject_duplicate_keys(pairs):
    result = {}

    for key, value in pairs:
        require(key not in result, "duplicate_evidence_key")
        result[key] = value

    return result


def decode_evidence(raw):
    require(isinstance(raw, (bytes, str)), "invalid_evidence_encoding")

    if isinstance(raw, str):
        raw = raw.encode("utf-8")

    require(len(raw) <= MAX_EVIDENCE_BYTES, "evidence_size_limit")

    try:
        return json.loads(
            raw,
            object_pairs_hook=reject_duplicate_keys,
        )
    except EvidenceValidationError:
        raise
    except ValueError, RecursionError:
        raise EvidenceValidationError("invalid_evidence_json") from None


def string_list(value, maximum, length):
    require(isinstance(value, list), "invalid_evidence_list")
    require(len(value) <= maximum, "evidence_list_limit")

    for item in value:
        require(
            isinstance(item, str)
            and 0 < len(item) <= length
            and not any(ord(char) < 32 or ord(char) == 127 for char in item),
            "invalid_evidence_string",
        )

    require(len(value) == len(set(value)), "duplicate_evidence_value")

    return set(value)


def paths(value, maximum=MAX_PATHS):
    result = string_list(value, maximum, MAX_PATH_LENGTH)

    for path in result:
        validate_path(path)

    return result


def reasons(value):
    return string_list(value, MAX_REASONS, 512)


def count(value):
    require(
        type(value) is int and 0 <= value <= MAX_PATHS,
        "invalid_impact_count",
    )

    return value


def expected_documentation_identity(policy):
    if policy is None:
        return None, None, None, set()

    exact_keys(
        policy,
        {"repository_id", "github_repository_id", "paths"},
    )

    approved = paths(policy["paths"], 100)

    documentation = DocumentationPolicy(
        UUID(policy["repository_id"]),
        policy["github_repository_id"],
        frozenset(approved),
    )

    return (
        str(documentation.repository_id),
        documentation.github_repository_id,
        documentation.revision,
        approved,
    )


def validate_commit_identity(report, base_sha, head_sha):
    require(
        isinstance(base_sha, str)
        and isinstance(head_sha, str)
        and SHA_PATTERN.fullmatch(base_sha)
        and SHA_PATTERN.fullmatch(head_sha),
        "invalid_expected_commit_identity",
    )

    require(
        report["base_sha"] == base_sha and report["head_sha"] == head_sha,
        "commit_identity_mismatch",
    )


def validate_transitive_evidence(report):
    require(
        report["analyzer_version"] == IMPACT_VERSION,
        "unsupported_transitive_version",
    )

    require(
        report["state"] in {"candidate_detected", "unknown"},
        "invalid_transitive_state",
    )

    reasons(report["reasons"])

    direct = count(report["direct_core_count"])
    indirect = count(report["indirect_core_count"])

    evidence = report["evidence"]

    require(
        isinstance(evidence, list) and len(evidence) <= 4,
        "invalid_transitive_evidence",
    )

    for item in evidence:
        exact_keys(
            item,
            {"snapshot", "changed_path", "core_path", "chain"},
        )

        require(
            item["snapshot"] in {"base", "head"},
            "invalid_evidence_snapshot",
        )

        paths([item["changed_path"]])
        paths([item["core_path"]])
        paths(item["chain"])

        require(bool(item["chain"]), "empty_dependency_chain")

        require(
            item["chain"][0] == item["changed_path"]
            and item["chain"][-1] == item["core_path"],
            "invalid_dependency_chain",
        )

        if len(item["chain"]) == 1:
            require(direct > 0, "contradictory_direct_impact")
        else:
            require(indirect > 0, "contradictory_indirect_impact")

    if report["state"] == "candidate_detected":
        require(
            direct + indirect > 0 and bool(evidence),
            "missing_core_impact_evidence",
        )
    else:
        require(
            direct == 0 and indirect == 0 and not evidence,
            "contradictory_core_impact",
        )


def validate_completeness(value):
    exact_keys(
        value,
        {
            "change_inventory",
            "python_semantics",
            "base_graph",
            "head_graph",
            "base_core_inventory",
            "head_core_inventory",
            "runtime_coverage",
        },
    )

    for key, item in value.items():
        if key == "runtime_coverage":
            require(item == "unverified", "untrusted_runtime_coverage")
        else:
            require(type(item) is bool, "invalid_completeness_flag")


def validate_documentation(value, changed, approved):
    exact_keys(
        value,
        {"analyzer_version", "state", "reasons", "checked_paths"},
    )

    require(
        value["analyzer_version"] == DOCUMENTATION_VERSION,
        "unsupported_documentation_version",
    )

    require(
        value["state"] in {"unknown", "documentation_only_candidate"},
        "invalid_documentation_state",
    )

    checked = paths(value["checked_paths"], 100)
    failures = reasons(value["reasons"])

    require(
        checked <= changed and checked <= approved,
        "unapproved_documentation_path",
    )

    if value["state"] == "documentation_only_candidate":
        require(
            bool(changed) and checked == changed and not failures,
            "incomplete_documentation_evidence",
        )

        require(
            all(path_categories(path) == {"documentation"} for path in checked),
            "invalid_documentation_category",
        )
    else:
        require(bool(failures), "missing_documentation_uncertainty")


def validate_static(value):
    exact_keys(value, {"version", "state", "reasons"})

    require(
        value["version"] == NONIMPACT_VERSION,
        "unsupported_static_version",
    )

    require(
        value["state"]
        in {
            "unknown",
            "core_affected",
            "static_nonimpact_candidate",
        },
        "invalid_static_state",
    )

    failures = reasons(value["reasons"])

    if value["state"] == "static_nonimpact_candidate":
        require(
            {
                "no_static_core_dependency_path",
                "runtime_nonimpact_not_proven",
                "full_suite_still_required",
            }
            <= failures,
            "missing_static_safety_evidence",
        )


def validate_dynamic(value, static_state):
    exact_keys(value, {"version", "assessed", "reasons"})

    require(
        value["version"] == DYNAMIC_VERSION,
        "unsupported_dynamic_version",
    )

    require(
        type(value["assessed"]) is bool,
        "invalid_dynamic_assessment_flag",
    )

    require(
        value["assessed"] == (static_state == "static_nonimpact_candidate"),
        "contradictory_dynamic_assessment",
    )

    failures = reasons(value["reasons"])

    if not value["assessed"]:
        require(not failures, "unexpected_dynamic_evidence")

    return failures


def validate_unified_impact(report, base_sha, head_sha, policy=None):
    exact_keys(
        report,
        {
            "base_sha",
            "head_sha",
            "analyzer_version",
            "state",
            "reasons",
            "direct_core_count",
            "indirect_core_count",
            "evidence",
            "unified_impact",
        },
    )

    validate_commit_identity(report, base_sha, head_sha)
    validate_transitive_evidence(report)

    unified = report["unified_impact"]

    exact_keys(
        unified,
        {
            "version",
            "base_sha",
            "head_sha",
            "repository_id",
            "github_repository_id",
            "documentation_policy_revision",
            "state",
            "change_categories",
            "changed_paths",
            "documentation",
            "static_nonimpact",
            "dynamic_uncertainty",
            "completeness",
            "full_suite_required",
        },
    )

    require(
        unified["version"] == UNIFIED_VERSION,
        "unsupported_unified_version",
    )

    validate_commit_identity(unified, base_sha, head_sha)

    repository, github, revision, approved = expected_documentation_identity(policy)

    require(
        unified["repository_id"] == repository
        and unified["github_repository_id"] == github,
        "repository_identity_mismatch",
    )

    require(
        unified["documentation_policy_revision"] == revision,
        "documentation_policy_revision_mismatch",
    )

    state = unified["state"]

    require(
        isinstance(state, str) and state in STATES,
        "unsupported_unified_state",
    )

    require(
        unified["full_suite_required"] is True,
        "unauthorized_full_suite_clearance",
    )

    changed = paths(unified["changed_paths"])
    categories = string_list(unified["change_categories"], len(CATEGORIES), 64)

    require(categories <= CATEGORIES, "invalid_change_category")

    for path in changed:
        require(
            path_categories(path) <= categories,
            "contradictory_change_categories",
        )

    completeness = unified["completeness"]

    validate_completeness(completeness)
    validate_documentation(unified["documentation"], changed, approved)
    validate_static(unified["static_nonimpact"])

    static_state = unified["static_nonimpact"]["state"]

    dynamic_reasons = validate_dynamic(
        unified["dynamic_uncertainty"],
        static_state,
    )

    require(
        (state == "core_affected")
        == (report["state"] == "candidate_detected")
        == (static_state == "core_affected"),
        "contradictory_core_impact_state",
    )

    if state == "documentation_only_candidate":
        require(policy is not None, "missing_documentation_policy")

        require(
            bool(changed)
            and categories == {"documentation"}
            and changed <= approved
            and completeness["change_inventory"]
            and static_state == "unknown"
            and unified["documentation"]["state"] == "documentation_only_candidate",
            "invalid_documentation_candidate",
        )

    if state == "static_nonimpact_candidate":
        require(
            bool(changed)
            and categories == {"application_logic"}
            and all(path.endswith(".py") for path in changed)
            and static_state == "static_nonimpact_candidate"
            and unified["dynamic_uncertainty"]["assessed"]
            and all(
                value is True
                for key, value in completeness.items()
                if key != "runtime_coverage"
            ),
            "incomplete_static_candidate_evidence",
        )

        require(
            dynamic_reasons == {"no_recognized_dynamic_dependency_signals"},
            "unresolved_dynamic_uncertainty",
        )

    return unified


def validate_worker_evidence(raw, base_sha, head_sha, policy=None, *, cache_stats=None):
    report = decode_evidence(raw)

    if cache_stats is not None:
        exact_keys(report, ("report", "cache"))
        cache = report["cache"]
        exact_keys(cache, ("blobs", "core", "dependency"))
        for counters in cache.values():
            exact_keys(counters, ("hits", "misses"))
            for value in counters.values():
                require(
                    type(value) is int and 0 <= value < 2**53, "invalid_cache_count"
                )
        report = report["report"]

    try:
        validate_unified_impact(report, base_sha, head_sha, policy)
    except EvidenceValidationError:
        raise
    except ValueError, TypeError, KeyError, AttributeError, RecursionError, re.error:
        raise EvidenceValidationError("invalid_impact_evidence") from None

    if cache_stats is not None:
        cache_stats.update(cache)
    return report
