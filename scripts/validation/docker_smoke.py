import argparse
import json
import subprocess
import time
from urllib.error import URLError
from uuid import uuid4

from scripts.validation.smoke_deployment import verify


def verify_restore(docker, database):
    def postgres(tool, *args):
        return docker("exec", database, tool, "-U", "quantci", *args)

    def query(name, sql):
        return postgres("psql", "-XAt", "-v", "ON_ERROR_STOP=1", "-d", name, "-c", sql)

    marker = uuid4()
    query(
        "quantci",
        "INSERT INTO live_owners (id, name, created_at) "
        f"VALUES ('{marker}', 'Disposable restore check', now())",
    )
    revision = query("quantci", "SELECT version_num FROM alembic_version")
    archive = "/tmp/quantci-check.dump"
    postgres("pg_dump", "-Fc", "-f", archive, "quantci")
    postgres("createdb", "restore_check")
    postgres("pg_restore", "--exit-on-error", "-d", "restore_check", archive)
    restored = query("restore_check", "SELECT version_num FROM alembic_version")
    owner = query(
        "restore_check", f"SELECT name FROM live_owners WHERE id = '{marker}'"
    )
    if not revision or revision != restored or owner != "Disposable restore check":
        raise RuntimeError("Restored migration revision or test owner did not match")
    print("Disposable PostgreSQL backup and restore passed.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Verify the production image against a disposable empty PostgreSQL database"
    )
    parser.add_argument("--image", required=True)
    parser.add_argument("--expected-revision", required=True)
    args = parser.parse_args()
    namespace = "quantci-verify-" + uuid4().hex[:12]
    network, database, application = namespace, namespace + "-db", namespace + "-app"
    created = []

    def docker(*arguments: str) -> str:
        result = subprocess.run(
            ["docker", *arguments], check=True, capture_output=True, text=True
        )
        return result.stdout.strip()

    try:
        docker("network", "create", network)
        created.append(network)
        docker(
            "run",
            "-d",
            "--name",
            database,
            "--network",
            network,
            "-e",
            "POSTGRES_USER=quantci",
            "-e",
            "POSTGRES_PASSWORD=temporary_verification_only",
            "-e",
            "POSTGRES_DB=quantci",
            "postgres:17.12-bookworm",
        )
        created.append(database)
        for _ in range(30):
            result = subprocess.run(
                ["docker", "exec", database, "pg_isready", "-U", "quantci"],
                capture_output=True,
                check=False,
            )
            if result.returncode == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError("Temporary PostgreSQL did not start")
        docker(
            "run",
            "-d",
            "--name",
            application,
            "--network",
            network,
            "-p",
            "127.0.0.1::10000",
            "-e",
            "QUANTCI_ENV=production",
            "-e",
            f"DATABASE_URL=postgresql://quantci:temporary_verification_only@{database}:5432/quantci",
            args.image,
        )
        created.append(application)
        binding = docker("port", application, "10000/tcp")
        base = "http://" + binding
        last_error = "Application did not start"
        for _ in range(30):
            try:
                result = verify(base, base, args.expected_revision)
                print(json.dumps(result, indent=2))
                break
            except (ValueError, URLError, TimeoutError, ConnectionError) as error:
                last_error = str(error)
                if (
                    docker("inspect", "--format", "{{.State.Running}}", application)
                    != "true"
                ):
                    raise RuntimeError(
                        "Production container exited before becoming ready"
                    ) from None
                time.sleep(1)
        else:
            raise RuntimeError(last_error)
        docker("restart", application)
        base = "http://" + docker("port", application, "10000/tcp")
        for _ in range(30):
            try:
                verify(base, base, args.expected_revision)
                print("Production restart and idempotent migrations passed.")
                break
            except ValueError, URLError, TimeoutError, ConnectionError:
                time.sleep(1)
        else:
            raise RuntimeError("Production restart did not become ready")
        verify_restore(docker, database)
    except Exception:
        if application in created:
            print(docker("logs", application))
        raise
    finally:
        for container in (application, database):
            if container in created:
                subprocess.run(
                    ["docker", "rm", "-f", "-v", container],
                    capture_output=True,
                    check=False,
                )
        if network in created:
            subprocess.run(
                ["docker", "network", "rm", network], capture_output=True, check=False
            )


if __name__ == "__main__":
    main()
