import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from scripts.validation.smoke_deployment import verify_browser_headers


def test_health():
    app = create_app(Settings(environment="test"))

    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["version"] == "1.0.0"


def test_readiness():
    app = create_app(Settings(environment="test"))

    with TestClient(app) as client:
        response = client.get("/api/v1/readiness")

    assert response.status_code == 200
    assert response.json()["upload_limit_bytes"] == 500_000_000
    assert response.json()["max_concurrent_jobs"] == 1


def test_request_security_headers():
    app = create_app(Settings(environment="test"))

    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["Cache-Control"] == "no-store"
    assert len(response.headers["X-Request-ID"]) == 32


def test_production_browser_policy_matches_vercel_on_success_and_errors():
    config = json.loads(
        (Path(__file__).resolve().parents[2] / "frontend/vercel.json").read_text()
    )
    rule = next(rule for rule in config["headers"] if rule["source"] == "/(.*)")
    headers = {item["key"]: item["value"] for item in rule["headers"]}
    verify_browser_headers(headers)
    for name in headers:
        with pytest.raises(ValueError):
            verify_browser_headers(
                {key: value for key, value in headers.items() if key != name}
            )
    with pytest.raises(ValueError):
        verify_browser_headers({**headers, "Content-Security-Policy": "script-src *"})
    policy = headers["Content-Security-Policy"].split("; ")
    assert "frame-ancestors 'none'" in policy
    assert "script-src 'self'" in policy
    assert "font-src 'self' data:" in policy
    assert "object-src 'none'" in policy
    assert "base-uri 'none'" in policy
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["Referrer-Policy"] == "no-referrer"
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert "camera=()" in headers["Permissions-Policy"]
    with TestClient(create_app(Settings(environment="production"))) as client:
        for path in ("/api/v1/health", "/api/v1/unknown", "/app/projects"):
            response = client.get(path)
            for name, value in headers.items():
                assert response.headers[name] == value


def test_request_logs_keep_route_templates_and_exclude_query_values(caplog):
    with (
        caplog.at_level("INFO", logger="quantci"),
        TestClient(create_app(Settings(environment="test"))) as client,
    ):
        client.get("/api/v1/health?code=private-query-value")
        client.get("/api/v1/private-unmatched-value")
    messages = [record.message for record in caplog.records if record.name == "quantci"]
    paths = [json.loads(message)["path"] for message in messages]
    assert paths[0].endswith("/health")
    assert paths[1] == "unmatched"
    assert all("private-" not in message for message in messages)


def test_unknown_endpoint():
    app = create_app(Settings(environment="test"))

    with TestClient(app) as client:
        response = client.get("/api/v1/unknown")

    assert response.status_code == 404


def test_production_disables_documentation():
    app = create_app(Settings(environment="production"))

    with TestClient(app) as client:
        response = client.get("/docs")

    assert response.status_code == 404


def test_configuration_isolation():
    app = create_app(
        Settings(
            environment="test",
            max_upload_bytes=100_000_000,
        )
    )

    with TestClient(app) as client:
        response = client.get("/api/v1/readiness")

    assert response.json()["upload_limit_bytes"] == 100_000_000
