import os
import subprocess
import tempfile
from pathlib import Path

from backend.app.intelligence.commit_diff import SHA_PATTERN, run_git
from backend.app.intelligence.github import (
    CLONE_TIMEOUT_SECONDS,
    MAX_REPOSITORY_BYTES,
    GitHubImportError,
    directory_size,
    validate_github_url,
)
from backend.app.intelligence.workflow_impact import analyze_workflows


def remote(*arguments):
    environment = {
        key: os.environ[key]
        for key in (
            "PATH",
            "SYSTEMROOT",
            "SystemRoot",
            "TEMP",
            "TMP",
            "HTTPS_PROXY",
            "NO_PROXY",
            "SSL_CERT_FILE",
        )
        if key in os.environ
    }
    environment.update(
        GIT_TERMINAL_PROMPT="0",
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_ALLOW_PROTOCOL="https",
    )
    try:
        return (
            subprocess.run(
                [
                    "git",
                    "-c",
                    "credential.helper=",
                    "-c",
                    "http.followRedirects=false",
                    "-c",
                    "core.hooksPath=" + os.devnull,
                    *map(str, arguments),
                ],
                capture_output=True,
                check=True,
                timeout=CLONE_TIMEOUT_SECONDS,
                env=environment,
            )
            .stdout.decode("ascii")
            .strip()
        )
    except OSError, subprocess.SubprocessError, UnicodeError:
        raise GitHubImportError(
            "Unable to read public GitHub history. Check the URL and repository visibility."
        ) from None


def scan_public_workflows(url, previous=None):
    url = validate_github_url(url)
    if previous:
        if not SHA_PATTERN.fullmatch(previous):
            raise GitHubImportError("Invalid comparison commit")
        if remote("ls-remote", "--exit-code", url, "HEAD").split()[0] == previous:
            return {"head": previous, "unchanged": True}
    with tempfile.TemporaryDirectory(prefix="quantci-workflows-") as folder:
        root = Path(folder) / "repo"
        remote(
            "clone", "--bare", "--depth=2", "--single-branch", "--no-tags", url, root
        )
        head = run_git(root, "rev-parse", "HEAD").decode("ascii").strip()
        if previous == head:
            return {"head": head, "unchanged": True}
        parents = (
            run_git(root, "rev-list", "--parents", "-n", "1", head)
            .decode("ascii")
            .split()[1:]
        )
        base = previous or (parents[0] if parents else None)
        if previous and previous not in parents:
            try:
                remote(
                    "-C", root, "fetch", "--depth=1", "--no-tags", "origin", previous
                )
            except GitHubImportError:
                pass
        if directory_size(root) > MAX_REPOSITORY_BYTES:
            raise GitHubImportError("Repository exceeds size limit")
        return analyze_workflows(root, base, head)
