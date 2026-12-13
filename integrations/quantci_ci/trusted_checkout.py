import argparse
import json
from pathlib import Path
from time import perf_counter

from backend.app.intelligence.persistent_core_cache import (
    PersistentCoreInventoryCache,
)
from backend.app.intelligence.persistent_dependency_cache import (
    PersistentDependencyGraphCache,
)
from backend.app.intelligence.persistent_dynamic_cache import PersistentDynamicCache
from backend.app.intelligence.persistent_evidence import PersistentEvidenceStore
from integrations.quantci_ci.core_impact import analyze_checkout


def cache_location(root, cache_directory):
    root = Path(root).resolve()
    directory = Path(cache_directory).resolve()

    if directory.is_relative_to(root):
        raise ValueError("Cache must be outside analyzed repository")

    identity = PersistentEvidenceStore.make_key(
        "quantci-checkout-cache-v1",
        str(root),
    )

    return directory / identity


def analyze_cached_checkout(
    root,
    base_sha,
    head_sha,
    *,
    cache_directory,
    secret,
    lazy_blobs=False,
):
    root = Path(root).resolve()

    started = perf_counter()
    if not isinstance(secret, bytes) or len(secret) < 32:
        raise ValueError("Invalid trusted cache secret")

    directory = cache_location(root, cache_directory)

    try:
        core = PersistentCoreInventoryCache(
            root,
            directory / "core.cache",
            secret,
        )

        dynamic = PersistentDynamicCache(root, directory / "dynamic.cache", secret)
        dependency = PersistentDependencyGraphCache(
            root,
            directory / "dependency.cache",
            secret,
        )

    except OSError, ValueError:
        return {
            "report": analyze_checkout(
                root,
                base_sha,
                head_sha,
            ),
            "cache": {
                "enabled": False,
                "reason": "cache_initialization_failed",
            },
            "elapsed_seconds": round(perf_counter() - started, 6),
        }

    use_lazy = lazy_blobs and bool(core.restored) and bool(dependency.restored)

    report = analyze_checkout(
        root,
        base_sha,
        head_sha,
        core_cache=core,
        dependency_cache=dependency,
        dynamic_cache=dynamic,
        prefetch_blobs=not use_lazy,
    )

    core_saved = core.flush()
    dependency_saved = dependency.flush()

    return {
        "report": report,
        "cache": {
            "enabled": True,
            "dynamic": dynamic.flush(),
            "blob_acquisition": "lazy" if use_lazy else "batched",
            "core": {
                **core.statistics(),
                "saved": core_saved,
            },
            "dependency": {
                **dependency.statistics(),
                "saved": dependency_saved,
            },
        },
        "elapsed_seconds": round(perf_counter() - started, 6),
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("root", type=Path)
    parser.add_argument("base")
    parser.add_argument("head")
    parser.add_argument(
        "--cache-directory",
        type=Path,
        required=True,
    )
    parser.add_argument(
        "--key-file",
        type=Path,
        required=True,
    )

    parser.add_argument("--lazy-blobs", action="store_true")

    args = parser.parse_args()

    root = args.root.resolve()
    key_path = args.key_file.resolve()
    cache_directory = args.cache_directory.resolve()

    if key_path.is_relative_to(root):
        raise ValueError("Signing key must be outside repository")

    if key_path.is_relative_to(cache_directory):
        raise ValueError("Signing key must be outside cache directory")

    with key_path.open("rb") as stream:
        secret = stream.read(33)

    if len(secret) != 32:
        raise ValueError("Signing key must contain exactly 32 bytes")

    result = analyze_cached_checkout(
        root,
        args.base,
        args.head,
        cache_directory=cache_directory,
        secret=secret,
        lazy_blobs=args.lazy_blobs,
    )

    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
