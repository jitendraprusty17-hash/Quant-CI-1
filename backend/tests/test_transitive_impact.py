import json
import subprocess
import sys
from pathlib import Path

import pytest

from backend.app.intelligence.change_classifier import (
    CommitClassification,
    FileClassification,
    classify_commit,
)
from backend.app.intelligence.commit_dependency_graph import (
    CommitDependencyGraph,
    build_commit_dependency_graph,
)
from backend.app.intelligence.commit_semantics import analyze_commit_semantics
from backend.app.intelligence.core_discovery import (
    CoreCandidate,
    CoreInventory,
    discover_core,
)
from backend.app.intelligence.transitive_impact import (
    assess_transitive_core_impact,
    trace_snapshot,
)
from integrations.quantci_ci import client
from integrations.quantci_ci.core_impact import analyze_checkout

BASE = "a" * 40
HEAD = "b" * 40


def graph(sha, edges=(), unresolved=()):
    return CommitDependencyGraph(
        commit_sha=sha,
        analyzer_version="test",
        paths=("auth.py", "service.py", "utility.py", "other.py"),
        edges=tuple(edges),
        unresolved=tuple(unresolved),
    )


def inventory(sha, complete=True):
    return CoreInventory(
        commit_sha=sha,
        analyzer_version="test",
        scanned_files=4,
        python_scan_complete=complete,
        candidates=(CoreCandidate("auth.py", ()),),
        unresolved=(),
    )


def classification(path, previous_path=None, unresolved=False):
    return CommitClassification(
        base_sha=BASE,
        head_sha=HEAD,
        classifier_version="test",
        categories=("application_logic",),
        documentation_candidate=False,
        risk_signals_present=True,
        analysis_unresolved=unresolved,
        files=(
            FileClassification(
                path=path,
                previous_path=previous_path,
                categories=("application_logic",),
                signals=("implementation_changed",),
                analysis_unresolved=unresolved,
            ),
        ),
    )


def assess(path, base_edges=(), head_edges=()):
    return assess_transitive_core_impact(
        classification(path),
        graph(BASE, base_edges),
        graph(HEAD, head_edges),
        inventory(BASE),
        inventory(HEAD),
    )


def test_direct_core_impact():
    result = assess("auth.py")

    assert result.state == "candidate_detected"
    assert result.direct_core_paths == ("auth.py",)
    assert result.indirect_core_paths == ()


def test_one_hop_impact():
    result = assess(
        "utility.py",
        head_edges=(("auth.py", "utility.py"),),
    )

    assert result.indirect_core_paths == ("auth.py",)
    assert result.evidence[0].chain == (
        "utility.py",
        "auth.py",
    )


def test_multiple_hop_impact():
    result = assess(
        "utility.py",
        head_edges=(
            ("auth.py", "service.py"),
            ("service.py", "utility.py"),
        ),
    )

    assert result.evidence[0].chain == (
        "utility.py",
        "service.py",
        "auth.py",
    )

    assert result.evidence[0].dependency_distance == 2


def test_dependency_cycle():
    result = assess(
        "utility.py",
        head_edges=(
            ("auth.py", "service.py"),
            ("service.py", "utility.py"),
            ("utility.py", "service.py"),
        ),
    )

    assert result.state == "candidate_detected"
    assert len(result.affected_paths) == 3


def test_unrelated_file_is_unknown():
    result = assess(
        "other.py",
        head_edges=(("auth.py", "utility.py"),),
    )

    assert result.state == "unknown"
    assert result.evidence == ()


def test_removed_dependency_preserved_in_base():
    result = assess(
        "utility.py",
        base_edges=(("auth.py", "utility.py"),),
    )

    assert result.state == "candidate_detected"
    assert result.evidence[0].snapshot == "base"


def test_snapshots_do_not_create_false_combined_chain():
    result = assess(
        "utility.py",
        base_edges=(("service.py", "utility.py"),),
        head_edges=(("auth.py", "service.py"),),
    )

    assert result.state == "unknown"


def test_renamed_path_uses_previous_identity():
    result = assess_transitive_core_impact(
        classification("other.py", previous_path="utility.py"),
        graph(BASE, (("auth.py", "utility.py"),)),
        graph(HEAD),
        inventory(BASE),
        inventory(HEAD),
    )

    assert result.evidence[0].changed_path == "utility.py"
    assert result.evidence[0].snapshot == "base"


def test_incomplete_graph_is_reported():
    result = assess_transitive_core_impact(
        classification("utility.py"),
        graph(BASE, unresolved=("broken.py:parse_failed",)),
        graph(HEAD),
        inventory(BASE),
        inventory(HEAD),
    )

    assert result.state == "unknown"
    assert "dependency_graph_incomplete" in result.reasons


def test_commit_mismatch_rejected():
    with pytest.raises(ValueError):
        trace_snapshot(
            graph(BASE),
            inventory(HEAD),
            {"utility.py"},
            "base",
        )


def git(root, *arguments):
    return subprocess.run(
        ["git", "-C", str(root), *arguments],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    ).stdout.strip()


def commit(root, message):
    git(root, "add", "--all")
    git(root, "commit", "--no-gpg-sign", "-m", message)

    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def repository(tmp_path):
    git(tmp_path, "init")
    git(tmp_path, "config", "user.name", "QuantCI Tests")
    git(tmp_path, "config", "user.email", "tests@example.invalid")
    git(tmp_path, "config", "core.autocrlf", "false")

    sources = {
        "utility.py": "def validate(user): return user is not None\n",
        "service.py": (
            "from utility import validate\ndef check(user): return validate(user)\n"
        ),
        "auth.py": (
            "from service import check\ndef authenticate(user): return check(user)\n"
        ),
    }

    for filename, source in sources.items():
        (tmp_path / filename).write_text(
            source,
            encoding="utf-8",
        )

    return tmp_path, commit(tmp_path, "Initial repository")


def test_actual_commit_dependency_chain(repository):
    root, base = repository

    (root / "utility.py").write_text(
        "def validate(user): return True\n",
        encoding="utf-8",
    )

    head = commit(root, "Modify validation")

    result = assess_transitive_core_impact(
        classify_commit(analyze_commit_semantics(root, base, head)),
        build_commit_dependency_graph(root, base),
        build_commit_dependency_graph(root, head),
        discover_core(root, base),
        discover_core(root, head),
    )

    assert result.state == "candidate_detected"
    assert result.indirect_core_paths == ("auth.py",)

    assert any(
        item.chain
        == (
            "utility.py",
            "service.py",
            "auth.py",
        )
        for item in result.evidence
    )


def test_working_tree_changes_do_not_modify_graph(repository):
    root, base = repository

    original = build_commit_dependency_graph(root, base)

    (root / "auth.py").write_text(
        "VALUE = True\n",
        encoding="utf-8",
    )

    current = build_commit_dependency_graph(root, base)

    assert current == original


def test_invalid_python_marks_graph_incomplete(repository):
    root, _base = repository

    (root / "broken.py").write_text(
        "def invalid(",
        encoding="utf-8",
    )

    head = commit(root, "Invalid Python")

    result = build_commit_dependency_graph(root, head)

    assert not result.complete
    assert "broken.py:parse_failed" in result.unresolved


def test_live_client_vetoes_selective_proposal_for_transitive_change(
    repository, monkeypatch
):
    root, base = repository
    (root / "utility.py").write_text("def validate(user): return False\n")
    (root / "test_service.py").write_text(
        "def test_first(): pass\ndef test_second(): pass\n"
    )
    head = commit(root, "Change a transitive dependency")
    monkeypatch.chdir(root)
    monkeypatch.setenv("PYTHONPATH", str(Path(client.__file__).resolve().parents[2]))
    monkeypatch.setenv("QUANTCI_API_URL", "http://localhost")
    monkeypatch.setenv("QUANTCI_API_TOKEN", "test-token")
    monkeypatch.setenv("QUANTCI_REPOSITORY_ID", "00000000-0000-0000-0000-000000000001")
    monkeypatch.setenv("QUANTCI_BASE_SHA", base)
    monkeypatch.setattr(
        sys, "argv", ["quantci", "--allow-selective", "--commit", head, "--", "-q"]
    )
    reports = []
    pytest_runs = []
    run = subprocess.run

    def run_and_record(command, **kwargs):
        if command[:3] == [sys.executable, "-m", "pytest"]:
            pytest_runs.append(command)
        return run(command, **kwargs)

    def post(self, path, payload):
        if path == "/optimize":
            return {
                "id": "00000000-0000-0000-0000-000000000002",
                "execution_mode": "selective",
                "feasible": True,
                "candidates": payload["candidates"],
                "execution_tests": [payload["candidates"][0]["canonical_id"]],
            }
        assert path == "/reports"
        reports.append(payload)
        return {"status": "processed", "inserted_executions": 2}

    monkeypatch.setattr(client.Api, "post", post)
    monkeypatch.setattr(subprocess, "run", run_and_record)
    with pytest.raises(SystemExit) as result:
        client.main()
    assert result.value.code == 0
    assert len(pytest_runs) == 2
    assert "--quantci-selection" not in pytest_runs[-1]
    assert reports[0]["run"]["mode"] == "shadow"
    assert reports[0]["run"]["expected_tests"] == 2
    report = json.loads((root / ".quantci/code_findings.json").read_text())
    assert report["requires_full_suite"] is True
    impact = report["transitive_core_impact"]
    shadow = report["shadow_analysis"]
    assert shadow["elapsed_seconds"] > 0
    stats = {}
    expected = analyze_checkout(root, base, head, cache_stats=stats)
    assert shadow["cache"] == stats
    assert stats["blobs"]["hits"] > 0
    assert impact["unified_impact"] == json.loads(
        json.dumps(expected["unified_impact"])
    )
    assert "shadow_analysis" not in impact
    assert impact["base_sha"] == base and impact["head_sha"] == head
    assert "transitive_core_candidate_match" in impact["reasons"]
    assert any(
        item["chain"] == ["utility.py", "service.py", "auth.py"]
        for item in impact["evidence"]
    )


def test_unrelated_change_keeps_core_safety_unknown(repository):
    root, base = repository
    (root / "other.py").write_text("VALUE = 2\n")
    head = commit(root, "Add isolated module")
    impact = analyze_checkout(root, base, head)
    assert impact["state"] == "unknown"
    assert "core_safety_not_proven" in impact["reasons"]


def test_impact_rejects_a_different_checkout(repository):
    root, base = repository
    (root / "broken.py").write_text("def broken(\n")
    head = commit(root, "Add incomplete source")
    with pytest.raises(ValueError, match="Checkout does not match"):
        analyze_checkout(root, head, base)
    impact = analyze_checkout(root, base, head)
    assert impact["state"] == "unknown"
    assert "dependency_graph_incomplete" in impact["reasons"]
