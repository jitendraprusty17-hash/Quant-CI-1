import pytest

from backend.app.intelligence import persistent_evidence
from backend.app.intelligence.cache_identity import analyzer_fingerprint
from backend.app.intelligence.persistent_core_cache import (
    PersistentCoreInventoryCache,
)
from backend.app.intelligence.persistent_dependency_cache import (
    PersistentDependencyGraphCache,
)
from backend.app.intelligence.persistent_evidence import PersistentEvidenceStore

SECRET = b"a" * 32


def create_store(tmp_path):
    return PersistentEvidenceStore(
        tmp_path / "evidence.cache",
        "repository-a",
        SECRET,
    )


def test_fingerprint_deterministic(tmp_path):
    (tmp_path / "analyzer.py").write_text(
        "VALUE = 1",
        encoding="utf-8",
    )

    assert analyzer_fingerprint(tmp_path) == analyzer_fingerprint(tmp_path)


def test_fingerprint_changes_with_source(tmp_path):
    path = tmp_path / "analyzer.py"

    path.write_text("VALUE = 1", encoding="utf-8")

    first = analyzer_fingerprint(tmp_path)

    path.write_text("VALUE = 2", encoding="utf-8")

    assert analyzer_fingerprint(tmp_path) != first


def test_fingerprint_changes_with_new_module(tmp_path):
    (tmp_path / "first.py").write_text(
        "VALUE = 1",
        encoding="utf-8",
    )

    first = analyzer_fingerprint(tmp_path)

    (tmp_path / "second.py").write_text(
        "VALUE = 2",
        encoding="utf-8",
    )

    assert analyzer_fingerprint(tmp_path) != first


def test_fingerprint_changes_with_deleted_module(tmp_path):
    first = tmp_path / "first.py"
    second = tmp_path / "second.py"

    first.write_text("VALUE = 1", encoding="utf-8")
    second.write_text("VALUE = 2", encoding="utf-8")

    before = analyzer_fingerprint(tmp_path)

    second.unlink()

    assert analyzer_fingerprint(tmp_path) != before


def test_empty_analyzer_directory_rejected(tmp_path):
    with pytest.raises(ValueError):
        analyzer_fingerprint(tmp_path)


def test_merge_preserves_existing_entries(tmp_path):
    first = create_store(tmp_path)
    second = create_store(tmp_path)

    assert first.merge_save({"first": {"value": 1}})
    assert second.merge_save({"second": {"value": 2}})

    assert first.load() == {
        "first": {"value": 1},
        "second": {"value": 2},
    }


def test_merge_updates_existing_entry(tmp_path):
    store = create_store(tmp_path)

    assert store.merge_save({"entry": {"value": 1}})
    assert store.merge_save({"entry": {"value": 2}})

    assert store.load() == {
        "entry": {"value": 2},
    }


def test_busy_writer_does_not_overwrite_cache(tmp_path):
    store = create_store(tmp_path)

    assert store.merge_save({"first": {"value": 1}})

    lock = store.path.with_name(f"{store.path.name}.lock")

    lock.touch()

    assert not store.merge_save({"second": {"value": 2}})

    assert store.load() == {
        "first": {"value": 1},
    }

    assert lock.exists()


def test_successful_merge_removes_lock(tmp_path):
    store = create_store(tmp_path)

    assert store.merge_save({"entry": {}})

    lock = store.path.with_name(f"{store.path.name}.lock")

    assert not lock.exists()


def test_writer_guard_releases_on_close_and_can_be_reused(tmp_path):
    from backend.app.intelligence.persistent_evidence import acquire_writer

    store = create_store(tmp_path)
    guard = store.path.with_name(f"{store.path.name}.guard")
    with guard.open("a+b") as stream:
        acquire_writer(stream)
        assert not store.merge_save({"blocked": {}})
    assert store.merge_save({"saved": {}})
    assert store.load() == {"saved": {}}


def test_merge_entry_limit(tmp_path, monkeypatch):
    store = create_store(tmp_path)

    monkeypatch.setattr(
        persistent_evidence,
        "MAX_CACHE_ENTRIES",
        2,
    )

    assert store.merge_save({"first": {}, "second": {}})
    assert store.merge_save({"third": {}})

    assert len(store.load()) == 2
    assert "third" in store.load()


def test_merge_write_failure_preserves_cache(tmp_path, monkeypatch):
    store = create_store(tmp_path)

    assert store.merge_save({"first": {}})

    def fail(entries):
        raise OSError("Simulated write failure")

    monkeypatch.setattr(store, "save", fail)

    assert not store.merge_save({"second": {}})

    assert store.load() == {"first": {}}

    lock = store.path.with_name(f"{store.path.name}.lock")

    assert not lock.exists()


@pytest.mark.parametrize(
    "cache_class,module",
    [
        (
            PersistentCoreInventoryCache,
            "backend.app.intelligence.persistent_core_cache",
        ),
        (
            PersistentDependencyGraphCache,
            "backend.app.intelligence.persistent_dependency_cache",
        ),
    ],
)
def test_analyzer_change_invalidates_cache(
    tmp_path,
    monkeypatch,
    cache_class,
    module,
):
    path = tmp_path / "cache.json"

    monkeypatch.setattr(
        f"{module}.analyzer_fingerprint",
        lambda: "revision-one",
    )

    first = cache_class(
        tmp_path,
        path,
        SECRET,
    )

    first.store.save({"entry": {}})

    monkeypatch.setattr(
        f"{module}.analyzer_fingerprint",
        lambda: "revision-two",
    )

    second = cache_class(
        tmp_path,
        path,
        SECRET,
    )

    assert first.store.scope != second.store.scope
    assert second.restored == {}
