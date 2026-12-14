import sqlite3
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from scripts.validation.verify_results import check_heldout


@pytest.fixture
def replay():
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.execute(
            "CREATE TABLE ci_executions (project, run_id, commit_sha, test_id, failed)"
        )
        connection.executemany(
            "INSERT INTO ci_executions VALUES ('repo', 'run', 'head', ?, ?)",
            [("quick", 0), ("slow", 1), ("slow", 0)],
        )
        yield (
            connection,
            "repo",
            {"test": {"commit_shas": ["head"]}},
            {"quick": {"test_id": "quick", "risk_score": 0.8, "estimated_duration": 1}},
            9,
            [
                {
                    "repository": "repo",
                    "method": "quantci",
                    "budget_fraction": fraction,
                    "detected_failures": int(fraction == 1),
                    "total_failures": 1,
                }
                for fraction in (0.1, 0.25, 1)
            ],
        )


def test_replay_keeps_outcomes_out_of_optimizer_input_and_counts_retries_once(replay):
    with TestClient(create_app(Settings(environment="test"))) as client:
        send = client.post

        def check_inputs(url, *, json):
            assert url == "/api/optimization/select"
            for item in json["candidates"]:
                assert set(item) == {"test_id", "estimated_duration", "risk_score"}
            return send(url, json=json)

        client.post = check_inputs
        rows = check_heldout(client, *replay)
    assert [row["missed"] for row in rows] == [1, 1, 0]
    assert [row["failure_recall"] for row in rows] == [0, 0, 1]


def test_replay_rejects_wrong_order_even_with_correct_failure_count(
    replay, monkeypatch
):
    from backend.app.api import optimization

    select = optimization.optimize_tests

    def reversed_order(*args):
        result = select(*args)
        result["selected_tests"].reverse()
        return result

    monkeypatch.setattr(optimization, "optimize_tests", reversed_order)
    with (
        TestClient(create_app(Settings(environment="test"))) as client,
        pytest.raises(AssertionError, match="repo"),
    ):
        check_heldout(client, *replay)
