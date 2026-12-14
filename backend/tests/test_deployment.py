from unittest.mock import Mock

from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.app.core.config import Settings
from backend.app.deployment import build_revision, database_is_ready, migrate
from backend.app.main import create_app


def test_deployment_uses_only_application_request_logs(monkeypatch):
    from backend.app import start

    run = Mock()
    monkeypatch.setattr(start, "get_settings", Mock())
    monkeypatch.setattr(start, "database_url", lambda: "configured")
    monkeypatch.setattr(start, "create_postgres_engine", Mock())
    monkeypatch.setattr(start, "migrate", Mock())
    monkeypatch.setattr(start.uvicorn, "run", run)
    monkeypatch.setenv("PORT", "10000")
    start.main()
    assert run.call_args.kwargs["access_log"] is False
    assert run.call_args.kwargs["server_header"] is False


def test_build_revision_uses_provider_commit(monkeypatch):
    monkeypatch.delenv("QUANTCI_BUILD_REVISION", raising=False)
    monkeypatch.setenv("RENDER_GIT_COMMIT", "a" * 40)
    assert build_revision() == "a" * 40
    monkeypatch.setenv("QUANTCI_BUILD_REVISION", "not-a-commit")
    assert build_revision() == "unknown"


def test_production_readiness_requires_complete_schema(postgres):
    application = create_app(Settings(environment="production"))
    application.state.live_engine = postgres
    with TestClient(application) as client:
        assert client.get("/api/v1/readiness").json()["database"] == "ready"
        with postgres.begin() as connection:
            connection.execute(
                text("UPDATE alembic_version SET version_num='0001_history'")
            )
        response = client.get("/api/v1/readiness")
        assert response.status_code == 503
        assert "migrations" in response.json()["detail"]
        assert client.get("/api/v1/health").status_code == 200


def test_startup_migration_is_idempotent(postgres):
    migrate(postgres, attempts=1, delay=0)
    migrate(postgres, attempts=1, delay=0)
    assert database_is_ready(postgres)


def test_missing_database_does_not_report_ready(monkeypatch):
    monkeypatch.setattr(
        "backend.app.api.health.live_engine",
        lambda request: (_ for _ in ()).throw(ValueError("private connection details")),
    )
    with TestClient(create_app(Settings(environment="production"))) as client:
        response = client.get("/api/v1/readiness")
    assert response.status_code == 503
    assert "private connection details" not in response.text


def test_empty_production_startup_has_no_research_file_dependency(
    postgres, monkeypatch
):
    from pathlib import Path

    original = Path.open

    def without_research(path, *args, **kwargs):
        if {"research", "data", "results", "models"}.intersection(path.parts):
            raise FileNotFoundError("Research files are absent in production")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", without_research)
    application = create_app(Settings(environment="production"))
    application.state.live_engine = postgres
    with TestClient(application) as client:
        assert client.get("/api/v1/health").status_code == 200
        assert client.get("/api/v1/readiness").status_code == 200
        assert (
            client.get(
                "/api/optimization/historical-tests", params={"repository": "activemq"}
            ).status_code
            == 404
        )
        assert (
            client.post("/api/optimization/select-from-history", json={}).status_code
            == 404
        )
