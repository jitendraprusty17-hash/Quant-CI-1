import argparse
import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def origin(value: str) -> str:
    parsed = urlsplit(value)
    if (
        (
            parsed.scheme != "https"
            and not (
                parsed.scheme == "http"
                and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
            )
        )
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in {"", "/"}
    ):
        raise argparse.ArgumentTypeError(
            "Use an HTTPS origin, or HTTP localhost, without credentials or a path"
        )
    return value.rstrip("/")


def verify_browser_headers(headers):
    required = {
        "X-Frame-Options": "DENY",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
    }
    for name, value in required.items():
        if headers.get(name, "").lower() != value.lower():
            raise ValueError(f"Missing or unexpected workspace header: {name}")
    directives = {
        part.strip() for part in headers.get("Content-Security-Policy", "").split(";")
    }
    if (
        not {
            "script-src 'self'",
            "frame-ancestors 'none'",
            "object-src 'none'",
            "base-uri 'none'",
        }
        <= directives
    ):
        raise ValueError(
            "Workspace content security policy is missing required directives"
        )
    permissions = {
        part.strip() for part in headers.get("Permissions-Policy", "").split(",")
    }
    if not {"camera=()", "microphone=()", "geolocation=()"} <= permissions:
        raise ValueError("Workspace permissions policy is incomplete")


def fetch(
    url: str, expected: int = 200, payload: dict | None = None, *, workspace=False
) -> dict | str:
    request = Request(
        url, headers={"Accept": "application/json", "Cache-Control": "no-cache"}
    )
    if payload is not None:
        request.data = json.dumps(payload).encode()
        request.add_header("Content-Type", "application/json")
    try:
        response = urlopen(request, timeout=20)
    except HTTPError as error:
        response = error
    with response:
        if response.status != expected:
            raise ValueError(
                f"{urlsplit(url).path}: expected HTTP {expected}, got {response.status}"
            )
        if workspace:
            verify_browser_headers(response.headers)
        content = response.read(4_000_001)
        if len(content) > 4_000_000:
            raise ValueError("Deployment response exceeds verification limit")
        return (
            json.loads(content)
            if "application/json" in response.headers.get("Content-Type", "")
            else content.decode("utf-8")
        )


def verify(frontend: str, api: str, revision: str | None) -> dict:
    manifest = fetch(frontend + "/build.json")
    health = fetch(api + "/api/v1/health")
    ready = fetch(api + "/api/v1/readiness")
    if not all(isinstance(item, dict) for item in (manifest, health, ready)):
        raise ValueError(
            "Frontend manifest or API returned HTML instead of JSON; check deployment versions and rewrites"
        )
    if "repository-workspace" not in manifest.get(
        "capabilities", []
    ) or "shadow-evaluation" not in health.get("capabilities", []):
        raise ValueError(
            "The deployed frontend or backend is missing the continuous intelligence release"
        )
    if ready.get("database") != "ready":
        raise ValueError("Production database readiness has not been verified")
    if revision and (
        manifest.get("revision") != revision or health.get("revision") != revision
    ):
        raise ValueError(
            "Frontend/backend revisions do not both match the requested commit"
        )
    if not revision and manifest.get("revision") != health.get("revision"):
        raise ValueError("Frontend/backend commit revisions do not match")
    if "unknown" in (manifest.get("revision"), health.get("revision")):
        raise ValueError("Deployment commit metadata is missing")
    for path in ("/app/repositories", "/app/projects", "/app/optimize"):
        page = fetch(frontend + path, workspace=True)
        if not isinstance(page, str) or '<div id="root">' not in page:
            raise ValueError(
                "Workspace deep link is not serving the frontend application"
            )
    for path in (
        "",
        "/00000000-0000-0000-0000-000000000001/analytics",
        "/00000000-0000-0000-0000-000000000001/workflow",
    ):
        fetch(frontend + "/api/v1/repositories" + path, expected=401)
    selected = fetch(
        frontend + "/api/optimization/select",
        payload={
            "budget_seconds": 0.3,
            "candidates": [
                {"test_id": "smoke-a", "risk_score": 0.9, "estimated_duration": 0.1},
                {"test_id": "smoke-b", "risk_score": 0.8, "estimated_duration": 0.2},
            ],
        },
    )
    if (
        set(selected.get("selected_tests", [])) != {"smoke-a", "smoke-b"}
        or selected["estimated_duration_seconds"] > 0.3
    ):
        raise ValueError("Optimizer smoke calculation failed")
    return {
        "status": "passed",
        "frontend_revision": manifest["revision"],
        "backend_revision": health["revision"],
        "database": "ready",
        "checks": [
            "deep links",
            "workspace security headers",
            "API proxy",
            "authentication",
            "analytics route",
            "workflow route",
            "fractional optimizer budget",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Verify matching deployed frontend/backend commits without storing test data"
    )
    parser.add_argument("--frontend-url", required=True, type=origin)
    parser.add_argument("--api-url", type=origin)
    parser.add_argument("--expected-revision")
    parser.add_argument("--attempts", type=int, default=1, choices=range(1, 31))
    args = parser.parse_args()
    for attempt in range(args.attempts):
        try:
            result = verify(
                args.frontend_url,
                args.api_url or args.frontend_url,
                args.expected_revision,
            )
            print(json.dumps(result, indent=2))
            return
        except (ValueError, URLError, TimeoutError, ConnectionError) as failure:
            if attempt + 1 == args.attempts:
                raise SystemExit(f"Deployment verification failed: {failure}") from None
            time.sleep(2)


if __name__ == "__main__":
    main()
