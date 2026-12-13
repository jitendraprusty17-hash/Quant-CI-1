import subprocess

import pytest

from integrations.quantci_ci.core_impact import analyze_checkout
from integrations.quantci_ci.trusted_checkout import (
    analyze_cached_checkout,
    cache_location,
)

SECRET = b"a" * 32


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
    root = tmp_path / "repository"
    root.mkdir()

    git(root, "init")
    git(root, "config", "user.name", "QuantCI Tests")
    git(root, "config", "user.email", "tests@example.invalid")

    (root / "auth.py").write_text(
        "import utility\ndef authenticate(user):\n    return utility.validate(user)\n",
        encoding="utf-8",
    )

    (root / "utility.py").write_text(
        "def validate(user): return user is not None\n",
        encoding="utf-8",
    )

    base = commit(root, "Initial repository")

    (root / "utility.py").write_text(
        "def validate(user): return bool(user)\n",
        encoding="utf-8",
    )

    head = commit(root, "Modify dependency")

    return root, base, head, tmp_path / "cache"


def run_cached(repository, secret=SECRET):
    root, base, head, directory = repository

    return analyze_cached_checkout(
        root,
        base,
        head,
        cache_directory=directory,
        secret=secret,
    )


def test_cold_cache_report_parity(repository):
    root, base, head, _ = repository

    expected = analyze_checkout(root, base, head)
    result = run_cached(repository)

    assert result["report"] == expected
    assert result["elapsed_seconds"] > 0
    warm = run_cached(repository)
    assert warm["elapsed_seconds"] > 0
    assert warm["report"] == result["report"]
    assert result["cache"]["enabled"]
    assert result["cache"]["core"]["saved"]
    assert result["cache"]["dependency"]["saved"]


def test_dynamic_cache_preserves_uncertainty_and_recovers(repository, monkeypatch):
    from backend.app.intelligence import dynamic_uncertainty

    root, _, _, directory = repository
    source = root / "formatter.py"
    source.write_text("def render(x): return str(x)\n")
    (root / "plugin.py").write_text("import importlib as loader\n")
    base = commit(root, "Add formatter and plugin")
    source.write_text("def render(x): return repr(x)\n")
    head = commit(root, "Change isolated function")
    checkout = root, base, head, directory
    expected = analyze_checkout(root, base, head)
    assert expected["unified_impact"]["state"] == "unknown"
    cold = run_cached(checkout)
    assert cold["report"] == expected
    assert cold["cache"]["dynamic"]["saved"]
    with monkeypatch.context() as patch:

        def unexpected(*args):
            raise AssertionError("Warm scan parsed source")

        patch.setattr(dynamic_uncertainty, "inspect_dynamic_source", unexpected)
        warm = run_lazy(checkout)
        assert warm["report"] == expected
        assert warm["cache"]["dynamic"]["hits"] == 8
        assert warm["cache"]["dynamic"]["misses"] == 0
    cache_path = cache_location(root, directory) / "dynamic.cache"
    cache_path.write_bytes(b"invalid signature")
    from backend.app.intelligence.git_blob_store import GitBlobStore

    prefetch = GitBlobStore.prefetch_commits
    batches = []

    def record_prefetch(store, before, after):
        batches.append((before, after))
        return prefetch(store, before, after)

    monkeypatch.setattr(GitBlobStore, "prefetch_commits", record_prefetch)
    rebuilt = run_lazy(checkout)
    assert batches == [(base, head)]
    assert rebuilt["report"] == expected
    assert rebuilt["cache"]["dynamic"]["misses"] == 5


def test_warm_cache_report_parity(repository):
    cold = run_cached(repository)
    warm = run_cached(repository)

    assert warm["report"] == cold["report"]
    assert warm["cache"]["core"]["persistent_hits"] > 0
    assert warm["cache"]["dependency"]["persistent_hits"] > 0


def test_dynamic_cache_budget_identity_and_invalid_record(repository, monkeypatch):
    from backend.app.intelligence import dynamic_uncertainty as dynamic
    from backend.app.intelligence.persistent_dynamic_cache import PersistentDynamicCache

    root, base, _, directory = repository
    path = directory / "dynamic.cache"
    cache = PersistentDynamicCache(root, path, SECRET)
    expected = dynamic.scan_dynamic_snapshot(root, base, cache=cache)
    assert cache.flush()["saved"]
    assert not PersistentDynamicCache(root, path, b"x" * 32).restored
    assert not PersistentDynamicCache(directory, path, SECRET).restored
    with pytest.raises(ValueError, match="repository mismatch"):
        dynamic.scan_dynamic_snapshot(directory, base, cache=cache)
    entries = cache.store.load()
    entries[next(iter(entries))] = {"size": True, "findings": []}
    cache.store.save(entries)
    restored = PersistentDynamicCache(root, path, SECRET)
    assert dynamic.scan_dynamic_snapshot(root, base, cache=restored) == expected
    assert restored.invalid_entries == 1
    monkeypatch.setattr(dynamic, "MAX_DYNAMIC_BYTES", 1)
    limited = dynamic.scan_dynamic_snapshot(root, base, cache=restored)
    assert not limited.complete
    assert limited == dynamic.scan_dynamic_snapshot(root, base)


def test_cache_does_not_change_safety_state(repository):
    root, base, head, _ = repository

    expected = analyze_checkout(root, base, head)
    result = run_cached(repository)

    assert expected["state"] == "candidate_detected"
    assert result["report"]["state"] == expected["state"]


def test_corrupted_cache_rebuilds_evidence(repository):
    root, _, _, directory = repository

    first = run_cached(repository)
    location = cache_location(root, directory)

    (location / "core.cache").write_bytes(b"corrupted")
    (location / "dependency.cache").write_bytes(b"corrupted")

    second = run_cached(repository)

    assert second["report"] == first["report"]
    assert second["cache"]["core"]["persistent_hits"] == 0
    assert second["cache"]["dependency"]["persistent_hits"] == 0


def test_wrong_signing_key_rebuilds_evidence(repository):
    first = run_cached(repository)
    second = run_cached(repository, secret=b"b" * 32)

    assert first["report"] == second["report"]
    assert second["cache"]["core"]["persistent_hits"] == 0
    assert second["cache"]["dependency"]["persistent_hits"] == 0


def test_cache_initialization_failure(repository, monkeypatch):
    root, base, head, _ = repository

    expected = analyze_checkout(root, base, head)

    def unavailable(*args, **kwargs):
        raise OSError("Cache unavailable")

    monkeypatch.setattr(
        "integrations.quantci_ci.trusted_checkout.PersistentCoreInventoryCache",
        unavailable,
    )

    actual = run_cached(repository)

    assert actual["report"] == expected
    assert not actual["cache"]["enabled"]


def test_cache_write_failure_preserves_report(repository, monkeypatch):
    root, base, head, _ = repository

    expected = analyze_checkout(root, base, head)

    monkeypatch.setattr(
        "integrations.quantci_ci.trusted_checkout.PersistentCoreInventoryCache.flush",
        lambda self: False,
    )

    actual = run_cached(repository)

    assert actual["report"] == expected
    assert not actual["cache"]["core"]["saved"]


def test_cache_inside_repository_rejected(repository):
    root, base, head, _ = repository

    with pytest.raises(ValueError, match="outside"):
        analyze_cached_checkout(
            root,
            base,
            head,
            cache_directory=root / "cache",
            secret=SECRET,
        )


def test_invalid_secret_rejected(repository):
    with pytest.raises(ValueError, match="secret"):
        run_cached(repository, secret=b"invalid")


def test_repository_cache_isolation(tmp_path):
    cache = tmp_path / "cache"

    first = cache_location(tmp_path / "first", cache)
    second = cache_location(tmp_path / "second", cache)

    assert first != second


def run_lazy(repository):
    root, base, head, directory = repository

    return analyze_cached_checkout(
        root,
        base,
        head,
        cache_directory=directory,
        secret=SECRET,
        lazy_blobs=True,
    )


def test_lazy_cold_checkout(repository):
    root, base, head, _ = repository

    result = run_lazy(repository)

    assert result["report"] == analyze_checkout(root, base, head)
    assert result["cache"]["blob_acquisition"] == "batched"


def test_lazy_warm_checkout(repository, monkeypatch):
    first = run_cached(repository)

    def forbidden(*args, **kwargs):
        raise AssertionError("Warm checkout performed bulk prefetch")

    monkeypatch.setattr(
        "backend.app.intelligence.git_blob_store.GitBlobStore.prefetch_commits",
        forbidden,
    )

    second = run_lazy(repository)

    assert second["report"] == first["report"]
    assert second["cache"]["blob_acquisition"] == "lazy"
    assert second["cache"]["core"]["persistent_hits"] > 0
    assert second["cache"]["dependency"]["persistent_hits"] > 0


def test_lazy_mode_is_opt_in(repository):
    run_cached(repository)

    second = run_cached(repository)

    assert second["cache"]["blob_acquisition"] == "batched"


def test_lazy_corrupted_cache_fallback(repository):
    root, _, _, directory = repository

    first = run_cached(repository)

    location = cache_location(root, directory)

    (location / "core.cache").write_bytes(b"corrupted")

    second = run_lazy(repository)

    assert second["report"] == first["report"]
    assert second["cache"]["blob_acquisition"] == "batched"


def test_lazy_new_commit_retrieves_missing_evidence(repository):
    root, _, head, directory = repository

    run_cached(repository)

    (root / "utility.py").write_text(
        "def validate(user): return user is not None and bool(user)\n",
        encoding="utf-8",
    )

    new_head = commit(root, "Modify utility again")

    actual = run_lazy((root, head, new_head, directory))

    expected = analyze_checkout(
        root,
        head,
        new_head,
    )

    assert actual["report"] == expected
    assert actual["cache"]["blob_acquisition"] == "lazy"
    assert actual["cache"]["core"]["misses"] > 0
    assert actual["cache"]["dependency"]["misses"] > 0


def test_lazy_wrong_secret_fallback(repository):
    first = run_cached(repository)

    root, base, head, directory = repository

    second = analyze_cached_checkout(
        root,
        base,
        head,
        cache_directory=directory,
        secret=b"b" * 32,
        lazy_blobs=True,
    )

    assert second["report"] == first["report"]
    assert second["cache"]["blob_acquisition"] == "batched"
