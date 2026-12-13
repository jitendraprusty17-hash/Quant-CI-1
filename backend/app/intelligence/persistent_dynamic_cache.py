import json
import sys
from pathlib import Path

from backend.app.intelligence.cache_identity import analyzer_fingerprint
from backend.app.intelligence.dynamic_uncertainty import (
    DYNAMIC_VERSION,
    RUNTIME_NAMES,
    DynamicFinding,
)
from backend.app.intelligence.persistent_evidence import PersistentEvidenceStore
from backend.app.intelligence.semantic_diff import MAX_SOURCE_BYTES

MAX_RECORD_BYTES = 1500
MAX_LOCAL_ENTRIES = 2000
KINDS = frozenset(RUNTIME_NAMES.values()) | {
    "dynamic_dependency_module",
    "runtime_module_resolution",
    "wildcard_import",
}


def decode_record(path, record):
    if not isinstance(record, dict) or set(record) != {"size", "findings"}:
        return None
    size, rows = record["size"], record["findings"]
    if type(size) is not int or not 0 <= size <= MAX_SOURCE_BYTES:
        return None
    if not isinstance(rows, list) or len(rows) > 32:
        return None
    findings = []
    for row in rows:
        if not isinstance(row, list) or len(row) != 3:
            return None
        line, kind, symbol = row
        if (
            type(line) is not int
            or not 1 <= line <= size
            or not isinstance(kind, str)
            or kind not in KINDS
            or not isinstance(symbol, str)
            or len(symbol) > 256
        ):
            return None
        findings.append(DynamicFinding(path, line, kind, symbol))
    return size, tuple(findings)


class PersistentDynamicCache:
    def __init__(self, root, cache_path, secret):
        self.root = Path(root).resolve()
        scope = PersistentEvidenceStore.make_key(
            "dynamic-cache-v1",
            DYNAMIC_VERSION,
            str(self.root),
            sys.implementation.name,
            tuple(sys.version_info),
            analyzer_fingerprint(),
        )
        self.store = PersistentEvidenceStore(cache_path, scope, secret)
        self.restored = self.store.load()
        self.pending = {}
        self.hits = self.misses = self.invalid_entries = 0

    def lookup(self, path, blob, mode):
        key = self.store.make_key(path, blob, mode)
        if key in self.pending or key in self.restored:
            record = self.pending.get(key, self.restored.get(key))
            decoded = decode_record(path, record)
            if decoded is not None:
                self.hits += 1
                return decoded
            self.invalid_entries += 1
        self.misses += 1
        return None

    def remember(self, path, blob, mode, size, findings):
        if len(self.pending) >= MAX_LOCAL_ENTRIES or len(findings) > 32:
            return
        record = {
            "size": size,
            "findings": [[f.line, f.kind, f.symbol] for f in findings],
        }
        if (
            len(json.dumps(record)) <= MAX_RECORD_BYTES
            and decode_record(path, record) is not None
        ):
            self.pending[self.store.make_key(path, blob, mode)] = record

    def flush(self):
        return {
            "hits": self.hits,
            "misses": self.misses,
            "invalid_entries": self.invalid_entries,
            "saved": self.store.merge_save(self.pending) if self.pending else None,
        }
