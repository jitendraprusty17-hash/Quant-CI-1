import json
import sys
from dataclasses import asdict
from pathlib import Path
from uuid import UUID

from backend.app.intelligence.change_classifier import classify_commit
from backend.app.intelligence.commit_dependency_graph import (
    DependencyGraphCache,
    build_commit_dependency_graph,
)
from backend.app.intelligence.commit_diff import CommitDiffError, run_git
from backend.app.intelligence.commit_semantics import analyze_commit_semantics
from backend.app.intelligence.core_discovery import CoreInventoryCache, discover_core
from backend.app.intelligence.documentation import (
    DocumentationPolicy,
    assess_documentation,
)
from backend.app.intelligence.dynamic_uncertainty import refine_dynamic_nonimpact
from backend.app.intelligence.git_blob_store import GitBlobStore
from backend.app.intelligence.nonimpact import classify_static_nonimpact
from backend.app.intelligence.transitive_impact import assess_transitive_core_impact


def analyze_checkout(
    root,
    base_sha,
    head_sha,
    *,
    core_cache=None,
    dependency_cache=None,
    dynamic_cache=None,
    prefetch_blobs=True,
    cache_stats=None,
    documentation_policy: DocumentationPolicy | None = None,
):
    if (
        run_git(root, "rev-parse", "--verify", "HEAD").decode("ascii").strip()
        != head_sha
    ):
        raise CommitDiffError("Checkout does not match the requested commit")

    blobs = GitBlobStore(root)
    if prefetch_blobs:
        blobs.prefetch_commits(base_sha, head_sha)

    semantics = analyze_commit_semantics(root, base_sha, head_sha, blob_store=blobs)
    classification = classify_commit(semantics)
    imports = (
        DependencyGraphCache(root) if dependency_cache is None else dependency_cache
    )
    inventory = CoreInventoryCache(root) if core_cache is None else core_cache
    snapshots = (
        classification,
        build_commit_dependency_graph(root, base_sha, cache=imports, blob_store=blobs),
        build_commit_dependency_graph(root, head_sha, cache=imports, blob_store=blobs),
        discover_core(root, base_sha, cache=inventory, blob_store=blobs),
        discover_core(root, head_sha, cache=inventory, blob_store=blobs),
    )
    impact = assess_transitive_core_impact(*snapshots)
    static = classify_static_nonimpact(*snapshots, impact)
    if (
        static.state == "static_nonimpact_candidate"
        and not prefetch_blobs
        and dynamic_cache is not None
        and not dynamic_cache.restored
    ):
        blobs.prefetch_commits(base_sha, head_sha)
    dynamic = refine_dynamic_nonimpact(
        root, static, blob_store=blobs, cache=dynamic_cache
    )
    documentation = assess_documentation(root, semantics, documentation_policy)
    state = dynamic.state
    if state == "unknown" and documentation.state == "documentation_only_candidate":
        state = documentation.state
    examples = {}
    for path in impact.evidence:
        examples.setdefault((path.snapshot, path.dependency_distance == 0), path)
    if cache_stats is not None:
        for name, cache in (
            ("blobs", blobs),
            ("core", inventory),
            ("dependency", imports),
        ):
            stats = cache.statistics()
            cache_stats[name] = {key: stats[key] for key in ("hits", "misses")}

    return {
        "base_sha": impact.base_sha,
        "head_sha": impact.head_sha,
        "analyzer_version": impact.analyzer_version,
        "state": impact.state,
        "reasons": impact.reasons,
        "direct_core_count": len(impact.direct_core_paths),
        "indirect_core_count": len(impact.indirect_core_paths),
        "evidence": [asdict(path) for path in examples.values()],
        "unified_impact": {
            "version": "quantci-unified-impact-v1",
            "base_sha": base_sha,
            "head_sha": head_sha,
            "repository_id": str(documentation_policy.repository_id)
            if documentation_policy
            else None,
            "github_repository_id": documentation_policy.github_repository_id
            if documentation_policy
            else None,
            "documentation_policy_revision": documentation_policy.revision
            if documentation_policy
            else None,
            "state": state,
            "change_categories": classification.categories,
            "changed_paths": static.changed_paths,
            "documentation": asdict(documentation),
            "static_nonimpact": {
                "version": static.analyzer_version,
                "state": static.state,
                "reasons": static.reasons,
            },
            "dynamic_uncertainty": {
                "version": dynamic.analyzer_version,
                "assessed": static.state == "static_nonimpact_candidate",
                "reasons": tuple(sorted(set(dynamic.reasons) - set(static.reasons))),
            },
            "completeness": {
                "change_inventory": True,
                "python_semantics": semantics.complete
                and not classification.analysis_unresolved,
                "base_graph": snapshots[1].complete,
                "head_graph": snapshots[2].complete,
                "base_core_inventory": snapshots[3].python_scan_complete,
                "head_core_inventory": snapshots[4].python_scan_complete,
                "runtime_coverage": "unverified",
            },
            "full_suite_required": True,
        },
    }


if __name__ == "__main__":
    policy = None
    options = sys.argv[3:]
    stats = None
    if options[-1:] == ["--cache-stats"]:
        options.pop()
        stats = {}
    if options == ["--policy-stdin"]:
        raw = sys.stdin.buffer.read(40_001)
        if len(raw) > 40_000:
            raise ValueError("Documentation policy exceeds size limit")
        data = json.loads(raw)
        policy = DocumentationPolicy(
            UUID(data["repository_id"]),
            data["github_repository_id"],
            frozenset(data["paths"]),
        )
    elif options or len(sys.argv) < 3:
        raise SystemExit("Expected base and head commit identities")
    report = analyze_checkout(
        Path.cwd(),
        sys.argv[1],
        sys.argv[2],
        documentation_policy=policy,
        cache_stats=stats,
    )
    print(json.dumps(report if stats is None else {"report": report, "cache": stats}))
