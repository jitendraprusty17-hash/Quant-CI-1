import hashlib
import hmac
import json
import os
import tempfile
from pathlib import Path

FORMAT_VERSION = 1
MAX_CACHE_BYTES = 8_000_000
MAX_CACHE_ENTRIES = 4096


def acquire_writer(stream):
    if os.name == "nt":
        import msvcrt

        stream.seek(0)
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


class PersistentEvidenceStore:
    def __init__(self, path, scope, secret):
        if not isinstance(scope, str) or not scope.strip():
            raise ValueError("Invalid cache scope")

        if not isinstance(secret, bytes) or len(secret) < 32:
            raise ValueError("Cache authentication requires 32 secret bytes")

        self.path = Path(path)
        self.scope = scope
        self.secret = secret

    def _signature(self, payload):
        return (
            hmac.new(
                self.secret,
                payload,
                hashlib.sha256,
            )
            .hexdigest()
            .encode("ascii")
        )

    def load(self):
        try:
            with self.path.open("rb") as stream:
                raw = stream.read(MAX_CACHE_BYTES + 1)

            if len(raw) > MAX_CACHE_BYTES:
                return {}

            signature, separator, payload = raw.partition(b"\n")

            if not separator:
                return {}

            if not hmac.compare_digest(
                signature,
                self._signature(payload),
            ):
                return {}

            document = json.loads(payload)

            if not isinstance(document, dict):
                return {}

            if document.get("version") != FORMAT_VERSION:
                return {}

            if document.get("scope") != self.scope:
                return {}

            entries = document.get("entries")

            if not isinstance(entries, dict):
                return {}

            if len(entries) > MAX_CACHE_ENTRIES:
                return {}

            return entries

        except (
            OSError,
            ValueError,
            UnicodeError,
            RecursionError,
        ):
            return {}

    def save(self, entries):
        if not isinstance(entries, dict):
            raise TypeError("Invalid cache entries")

        if len(entries) > MAX_CACHE_ENTRIES:
            raise ValueError("Cache entry limit exceeded")

        if not all(isinstance(key, str) for key in entries):
            raise ValueError("Invalid cache key")

        payload = json.dumps(
            {
                "version": FORMAT_VERSION,
                "scope": self.scope,
                "entries": entries,
            },
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")

        raw = self._signature(payload) + b"\n" + payload

        if len(raw) > MAX_CACHE_BYTES:
            raise ValueError("Cache byte limit exceeded")

        self.path.parent.mkdir(parents=True, exist_ok=True)

        descriptor, temporary = tempfile.mkstemp(
            prefix=".evidence-",
            dir=self.path.parent,
        )

        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())

            os.replace(temporary, self.path)

        finally:
            Path(temporary).unlink(missing_ok=True)

    def merge_save(self, entries):
        if not isinstance(entries, dict):
            raise TypeError("Invalid cache entries")

        if not all(isinstance(key, str) for key in entries):
            raise ValueError("Invalid cache key")

        lock = self.path.with_name(f"{self.path.name}.lock")

        try:
            self.path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            with self.path.with_name(f"{self.path.name}.guard").open("a+b") as guard:
                acquire_writer(guard)
                if lock.exists():
                    return False
                previous = self.load()
                merged = {
                    key: value for key, value in previous.items() if key not in entries
                }
                merged.update(entries)
                self.save(dict(list(merged.items())[-MAX_CACHE_ENTRIES:]))

        except OSError, ValueError:
            return False

        return True

    @staticmethod
    def make_key(*parts):
        payload = json.dumps(
            parts,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("utf-8")

        return hashlib.sha256(payload).hexdigest()
