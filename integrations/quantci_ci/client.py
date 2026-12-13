import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import UUID, uuid4
from xml.etree.ElementTree import ParseError, tostring

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import fromstring

from backend.app.intelligence.unified_evidence import (
    EvidenceValidationError,
    validate_worker_evidence,
)
from integrations.quantci_ci.code_scan import (
    scan_repository,
    write_report,
)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Api:
    def __init__(self, url: str, token: str, repository_id: str) -> None:
        parsed = urlsplit(url)
        if (
            parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path not in ("", "/")
        ):
            raise ValueError(
                "Use the API origin without credentials, paths, queries, or fragments"
            )
        if parsed.scheme != "https" and not (
            parsed.scheme == "http"
            and parsed.hostname in {"127.0.0.1", "localhost", "::1"}
        ):
            raise ValueError("Remote ingestion requires HTTPS")
        if not parsed.hostname or not token:
            raise ValueError("API URL and credential are required")
        self.repository_id = str(UUID(repository_id))
        self.base = f"{url.rstrip('/')}/api/v1/repositories/{self.repository_id}"
        self.token = token

    def post(self, path: str, payload: dict) -> dict:
        return self.request(path, payload)

    def request(self, path: str, payload: dict | None = None) -> dict:
        request = Request(
            self.base + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.token}",
            },
            method="POST" if payload is not None else "GET",
        )
        try:
            with build_opener(NoRedirect).open(request, timeout=30) as response:
                content = response.read(4000001)
                if len(content) > 4000000:
                    raise ValueError("API response is too large")
                data = json.loads(content)
                if not isinstance(data, dict):
                    raise TypeError("API response must be an object")
                return data
        except HTTPError, URLError, TimeoutError, TypeError:
            raise ValueError(
                "Quant Ci request failed; check connectivity, permissions, and report validity"
            ) from None


def repository_documentation_policy(api, head_sha):
    external_id = os.getenv("GITHUB_REPOSITORY_ID")
    if (
        api is None
        or not external_id
        or head_sha != os.getenv("GITHUB_SHA")
        or os.getenv("GITHUB_EVENT_NAME") not in {"push", "workflow_dispatch"}
    ):
        return None
    try:
        record = api.request("")
        if (
            record["id"] != api.repository_id
            or record["external_id"] != external_id
            or record["provider"] != "github"
            or record["status"] != "active"
            or f"{record['repository_owner']}/{record['name']}".casefold()
            != os.getenv("GITHUB_REPOSITORY", "").casefold()
        ):
            return None
        paths = record["policy"]["approved_documentation_paths"]
        if (
            not isinstance(paths, list)
            or len(paths) > 100
            or not all(isinstance(path, str) and len(path) <= 256 for path in paths)
        ):
            return None
        return {
            "repository_id": api.repository_id,
            "github_repository_id": external_id,
            "paths": paths,
        }
    except KeyError, OSError, ValueError, TypeError:
        return None


def checkout_impact(base_sha, head_sha, policy=None, *, cache_stats=None):
    reason = "missing_commit_range"
    if cache_stats is not None:
        cache_stats.clear()

    if base_sha and head_sha:
        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "integrations.quantci_ci.core_impact",
                    base_sha,
                    head_sha,
                    *(["--policy-stdin"] if policy is not None else []),
                    *(["--cache-stats"] if cache_stats is not None else []),
                ],
                input=json.dumps(policy).encode() if policy is not None else None,
                capture_output=True,
                check=True,
                timeout=90,
                env={
                    key: value
                    for key, value in os.environ.items()
                    if key != "QUANTCI_API_TOKEN"
                },
            )

            impact = validate_worker_evidence(
                result.stdout,
                base_sha,
                head_sha,
                policy,
                cache_stats=cache_stats,
            )

            impact["core_impact"] = (
                "yes" if impact["state"] == "candidate_detected" else "unknown"
            )

            impact["evidence_validation"] = "schema_validated"
            impact["full_suite_required"] = True

            return impact

        except EvidenceValidationError:
            reason = "invalid_impact_evidence"

        except subprocess.TimeoutExpired:
            reason = "impact_analysis_timeout"

        except OSError, ValueError, subprocess.SubprocessError:
            reason = "impact_analysis_unavailable"

    return {
        "state": "unknown",
        "core_impact": "unknown",
        "reasons": [reason],
        "evidence": [],
        "evidence_validation": "unverified",
        "full_suite_required": True,
    }


def apply_code_safety_policy(args, api=None):
    try:
        report = scan_repository(Path.cwd())
        policy = repository_documentation_policy(api, args.commit)
        stats = {}
        started = perf_counter()
        impact = checkout_impact(
            args.base_commit, args.commit, policy, cache_stats=stats
        )
        report["shadow_analysis"] = {
            "elapsed_seconds": round(perf_counter() - started, 6)
            if args.base_commit and args.commit
            else None,
            "cache": stats or None,
        }
        report["transitive_core_impact"] = impact
        report["requires_full_suite"] = (
            report["requires_full_suite"] or impact["core_impact"] != "no"
        )

        write_report(
            report,
            Path(".quantci/code_findings.json"),
        )

        print(f"QuantCI scanned {report['files_scanned']} Python files.")

        print(f"Security findings: {report['total_findings']}")
        print(f"Transitive core impact: {', '.join(impact['reasons'])}")

        if report["requires_full_suite"]:
            args.allow_selective = False

            print("QuantCI safety policy requires full-suite execution.")

    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        args.allow_selective = False

        print(f"QuantCI code analysis unavailable: {type(exc).__name__}")

        print("Falling back to full-suite execution.")

    return args


def sanitize_report(path: Path) -> str:
    if path.stat().st_size > 5000000:
        raise ValueError("Report exceeds the 5 MB limit")
    root = fromstring(
        path.read_bytes(), forbid_dtd=True, forbid_entities=True, forbid_external=True
    )
    for element in root.iter():
        element.text = None
        element.tail = None
        if element.tag in {"failure", "error", "skipped"}:
            element.attrib.clear()
        for child in list(element):
            if (
                child.tag in {"system-out", "system-err"}
                or child.tag == "property"
                and child.get("name") not in {"quantci.nodeid", "quantci.attempt"}
            ):
                element.remove(child)
    return tostring(root, encoding="unicode")


def run(args: argparse.Namespace) -> int:
    api = None
    settings = [
        os.getenv(name, "")
        for name in ("QUANTCI_API_URL", "QUANTCI_API_TOKEN", "QUANTCI_REPOSITORY_ID")
    ]
    if all(settings):
        try:
            api = Api(*settings)
        except ValueError:
            print("Quant Ci configuration is invalid; executing the full suite.")
    apply_code_safety_policy(args, api)
    token_free_env = {
        key: value for key, value in os.environ.items() if key != "QUANTCI_API_TOKEN"
    }
    pytest_args = (
        args.pytest_args[1:] if args.pytest_args[:1] == ["--"] else args.pytest_args
    )
    with tempfile.TemporaryDirectory(prefix="quantci-ci-") as temporary:
        directory = Path(temporary)
        manifest_path = directory / "manifest.json"
        raw_report = directory / "report.xml"
        selection_path = directory / "selection.json"
        base = [
            sys.executable,
            "-m",
            "pytest",
            "-p",
            "integrations.quantci_ci.pytest_plugin",
        ]
        collected = subprocess.run(
            [
                *base,
                "--collect-only",
                "-q",
                "--quantci-manifest",
                str(manifest_path),
                *pytest_args,
            ],
            env=token_free_env,
            check=False,
        )
        discovery = (
            json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
        )
        recommendation = None
        if (
            api
            and collected.returncode == 0
            and discovery.get("complete")
            and discovery.get("candidates")
        ):
            try:
                recommendation = api.post(
                    "/optimize",
                    {
                        "commit_sha": args.commit,
                        "budget_seconds": args.budget,
                        "candidates": discovery["candidates"],
                        "discovery_complete": True,
                    },
                )
                UUID(str(recommendation["id"]))
                selection_path.write_text(json.dumps(recommendation), encoding="utf-8")
            except ValueError, KeyError:
                recommendation = None
                print("Quant Ci selection unavailable; executing the full suite.")
        command = [
            *base,
            "--quantci-manifest",
            str(manifest_path),
            "--junitxml",
            str(raw_report),
        ]
        if args.allow_selective and recommendation:
            command.extend(["--quantci-selection", str(selection_path)])
        started = datetime.now(UTC)
        completed = subprocess.run(
            [*command, *pytest_args], env=token_free_env, check=False
        )
        ended = datetime.now(UTC)
        if not raw_report.is_file():
            print("No JUnit report was generated; no outcomes were ingested.")
            return completed.returncode or (1 if args.require_ingestion else 0)
        try:
            sanitized = sanitize_report(raw_report)
        except ValueError, OSError, ParseError, DefusedXmlException:
            print(
                "The report could not be sanitized; no report was retained or ingested."
            )
            return completed.returncode or (1 if args.require_ingestion else 0)
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(sanitized, encoding="utf-8")
        execution = (
            json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
        )
        mode = (
            "selective"
            if execution.get("selective")
            else "shadow"
            if recommendation
            else "full"
        )
        if api:
            payload = {
                "report_id": args.report.name,
                "xml": sanitized,
                "run": {
                    "external_id": args.run_id,
                    "workflow_attempt": args.attempt,
                    "job": args.job,
                    "commit_sha": args.commit,
                    "branch": args.branch,
                    "started_at": started.isoformat(),
                    "completed_at": ended.isoformat(),
                    "exit_code": max(0, completed.returncode),
                    "mode": mode,
                    "expected_tests": len(execution.get("executed_ids", []))
                    if execution.get("complete")
                    else None,
                    "optimization_id": recommendation["id"] if recommendation else None,
                },
            }
            try:
                result = api.post("/reports", payload)
                print(
                    f"Quant Ci report {result['status']}; {result['inserted_executions']} observations added."
                )
            except ValueError, KeyError:
                print(
                    "Quant Ci ingestion failed; original pytest exit status is preserved."
                )
                return completed.returncode or (1 if args.require_ingestion else 0)
        return completed.returncode or (
            1 if args.require_ingestion and api is None else 0
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run pytest with conservative Quant Ci recommendations and JUnit ingestion"
    )
    parser.add_argument(
        "--commit",
        default=os.getenv("GITHUB_SHA"),
        required=not bool(os.getenv("GITHUB_SHA")),
    )
    parser.add_argument("--branch", default=os.getenv("GITHUB_REF_NAME", "local"))
    parser.add_argument("--base-commit", default=os.getenv("QUANTCI_BASE_SHA"))
    parser.add_argument("--run-id", default=os.getenv("GITHUB_RUN_ID", str(uuid4())))
    parser.add_argument(
        "--attempt", type=int, default=int(os.getenv("GITHUB_RUN_ATTEMPT", "1"))
    )
    parser.add_argument("--job", default=os.getenv("GITHUB_JOB", "pytest"))
    parser.add_argument("--budget", type=float, default=60)
    parser.add_argument("--allow-selective", action="store_true")
    parser.add_argument("--require-ingestion", action="store_true")
    parser.add_argument("--report", type=Path, default=Path(".quantci/report.xml"))
    parser.add_argument("pytest_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    sys.exit(run(args))


if __name__ == "__main__":
    main()
