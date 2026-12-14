import argparse
import json
import math
import random
import sqlite3
import statistics
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import create_app

ROOT = Path(__file__).resolve().parents[2]


def reference_selection(candidates, budget):
    ranked = sorted(
        candidates,
        key=lambda item: (
            -Fraction(str(item["risk_score"]))
            / Fraction(str(item["estimated_duration"])),
            -item["risk_score"],
            item["test_id"],
        ),
    )
    selected = []
    duration = Fraction(0)
    for candidate in ranked:
        proposed = duration + Fraction(str(candidate["estimated_duration"]))
        if float(proposed) <= budget:
            selected.append(candidate["test_id"])
            duration = proposed
    return selected, float(duration)


def check_response(response, candidates, budget):
    assert response.status_code == 200, response.text
    actual = response.json()
    selected, duration = reference_selection(candidates, budget)
    assert actual["selected_tests"] == selected
    assert actual["selected_count"] == len(selected)
    assert actual["total_candidates"] == len(candidates)
    assert actual["estimated_duration_seconds"] == duration
    assert duration <= budget
    assert actual["budget_utilization"] == (duration / budget if budget else 0)
    return actual


def check_manual_api(client):
    rng = random.Random(20261201)
    for index in range(200):
        candidates = [
            {
                "test_id": f"test-{item}",
                "risk_score": rng.choice([0, 0.1, 0.5, 0.9, 1]),
                "estimated_duration": rng.choice([0.000001, 0.005, 0.1, 0.2, 1, 5]),
            }
            for item in range(rng.randint(1, 40))
        ]
        total = math.fsum(item["estimated_duration"] for item in candidates)
        budget = total * [0, 0.01, 0.1, 0.25, 1][index % 5]
        response = client.post(
            "/api/optimization/select",
            json={"candidates": candidates, "budget_seconds": budget},
        )
        check_response(response, candidates, budget)
    return 200


def training_statistics(connection, repository, commits):
    placeholders = ",".join("?" for _ in commits)
    rows = connection.execute(
        f"SELECT test_id, failed, duration_seconds FROM ci_executions "
        f"WHERE project = ? AND commit_sha IN ({placeholders})",
        [repository, *commits],
    )
    tests = defaultdict(lambda: {"count": 0, "failures": 0, "durations": []})
    durations = []
    for test_id, failed, duration in rows:
        entry = tests[test_id]
        entry["count"] += 1
        entry["failures"] += failed
        if duration is not None and duration > 0:
            entry["durations"].append(duration)
            durations.append(duration)
    median = statistics.median(durations)
    return {
        test_id: {
            "test_id": test_id,
            "risk_score": (entry["failures"] + 1) / (entry["count"] + 2),
            "estimated_duration": statistics.mean(entry["durations"])
            if entry["durations"]
            else median,
            "historical_executions": entry["count"],
            "historical_failures": entry["failures"],
        }
        for test_id, entry in tests.items()
    }, median


def check_history_api(client, repository, expected):
    response = client.get(
        "/api/optimization/historical-tests",
        params={"repository": repository, "limit": 50},
    )
    assert response.status_code == 200, response.text
    candidates = response.json()["tests"]
    ordered = sorted(
        expected.values(),
        key=lambda item: (-item["historical_executions"], item["test_id"]),
    )[:50]
    # PostgreSQL and SQLite use different collations to break equal-count ties.
    assert [item["historical_executions"] for item in candidates] == [
        item["historical_executions"] for item in ordered
    ]
    assert len({item["test_id"] for item in candidates}) == len(candidates)
    for candidate in candidates:
        source = expected[candidate["test_id"]]
        for field in ("risk_score", "historical_executions", "historical_failures"):
            assert candidate[field] == source[field]
        assert math.isclose(
            candidate["estimated_duration"], source["estimated_duration"], rel_tol=1e-12
        )
    reports = []
    for fraction in (0.1, 0.25, 1):
        budget = math.fsum(item["estimated_duration"] for item in candidates) * fraction
        response = client.post(
            "/api/optimization/select-from-history",
            json={
                "repository": repository,
                "candidates": candidates,
                "budget_seconds": budget,
            },
        )
        actual = check_response(response, candidates, budget)
        for prediction in actual["predictions"]:
            assert (
                prediction["risk_score"]
                == expected[prediction["test_id"]]["risk_score"]
            )
        reports.append(
            {
                "repository": repository,
                "budget_percent": fraction * 100,
                "budget_seconds": budget,
                "selected_count": actual["selected_count"],
                "estimated_seconds": actual["estimated_duration_seconds"],
            }
        )
    return reports


def check_heldout(
    client, connection, repository, partitions, expected, median, published
):
    commits = partitions["test"]["commit_shas"]
    placeholders = ",".join("?" for _ in commits)
    groups = defaultdict(list)
    for run, commit, test, failed in connection.execute(
        f"SELECT run_id, commit_sha, test_id, MAX(failed) FROM ci_executions "
        f"WHERE project = ? AND commit_sha IN ({placeholders}) "
        "GROUP BY run_id, commit_sha, test_id ORDER BY commit_sha, run_id, test_id",
        [repository, *commits],
    ):
        groups[(commit, run)].append(
            {
                **expected.get(
                    test,
                    {"test_id": test, "risk_score": 0.5, "estimated_duration": median},
                ),
                "failed": failed,
            }
        )
    result = []
    assert groups, f"No held-out groups for {repository}"
    for fraction in (0.1, 0.25, 1):
        caught = total = 0
        for (commit, run), candidates in groups.items():
            budget = (
                math.fsum(item["estimated_duration"] for item in candidates) * fraction
            )
            inputs = [
                {
                    key: item[key]
                    for key in ("test_id", "risk_score", "estimated_duration")
                }
                for item in candidates
            ]
            response = client.post(
                "/api/optimization/select",
                json={"candidates": inputs, "budget_seconds": budget},
            )
            try:
                actual = check_response(response, inputs, budget)
            except AssertionError as error:
                raise AssertionError((repository, commit, run, fraction)) from error
            selected = set(actual["selected_tests"])
            total += sum(item["failed"] for item in candidates)
            caught += sum(
                item["failed"] for item in candidates if item["test_id"] in selected
            )
        stored = next(
            row
            for row in published
            if row["repository"] == repository
            and row["method"] == "quantci"
            and row["budget_fraction"] == fraction
        )
        assert (caught, total) == (
            stored["detected_failures"],
            stored["total_failures"],
        ), (repository, fraction, caught, total, stored)
        result.append(
            {
                "repository": repository,
                "budget_percent": fraction * 100,
                "caught": caught,
                "missed": total - caught,
                "failure_recall": caught / total if total else None,
                "total_failures": total,
                "groups": len(groups),
            }
        )
    return result


def main():
    if not __debug__:
        raise RuntimeError("Result verification requires Python assertions enabled")
    parser = argparse.ArgumentParser(
        description="Verify optimizer API selections against independent historical replay"
    )
    parser.add_argument(
        "--output", type=Path, default=ROOT / ".validation/accuracy-report.json"
    )
    args = parser.parse_args()
    manifest = json.loads(
        (ROOT / "results/history/chronological_split_v2.json").read_text()
    )
    published = json.loads(
        (ROOT / "results/evaluation/heldout_summary_v2.json").read_text()
    )["results"]
    database = ROOT / "data/processed/history/quantci_history.sqlite3"
    connection = sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True)
    try:
        counts = dict(
            connection.execute(
                "SELECT project, COUNT(*) FROM ci_executions GROUP BY project"
            )
        )
        assert counts == {"activemq": 159402, "hbase": 547289}
        report = {"record_counts": counts, "historical_api": [], "heldout": []}
        with TestClient(create_app()) as client:
            report["manual_api_cases"] = check_manual_api(client)
            for repository, partitions in manifest["repositories"].items():
                sets = [
                    set(partitions[name]["commit_shas"])
                    for name in ("train", "validation", "test")
                ]
                assert not (sets[0] & sets[1] or sets[0] & sets[2] or sets[1] & sets[2])
                expected, median = training_statistics(
                    connection, repository, partitions["train"]["commit_shas"]
                )
                report["historical_api"].extend(
                    check_history_api(client, repository, expected)
                )
                report["heldout"].extend(
                    check_heldout(
                        client,
                        connection,
                        repository,
                        partitions,
                        expected,
                        median,
                        published,
                    )
                )
        report["heldout_api_cases"] = sum(item["groups"] for item in report["heldout"])
        report["status"] = "passed"
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
    finally:
        connection.close()


if __name__ == "__main__":
    main()
