"""Quarantined document storage abstraction with strict path confinement."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class DocumentStorage(Protocol):
    def put(self, *, key: str, data: bytes) -> None: ...

    def exists(self, *, key: str) -> bool: ...

    def delete(self, *, key: str) -> None: ...


class LocalQuarantinedStorage:
    """Writes quarantined document blobs outside static web roots with traversal checks."""

    def __init__(self, root_dir: Path | str) -> None:
        self._root = Path(root_dir).resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    @property
    def root(self) -> Path:
        return self._root

    def _resolve_confined(self, key: str) -> Path:
        if not key or "\x00" in key or "\\" in key or key.startswith("/"):
            raise ValueError("Invalid storage key.")
        candidate = (self._root / key).resolve()
        if not candidate.is_relative_to(self._root) or candidate == self._root:
            raise ValueError("Storage key escapes quarantine root.")
        return candidate

    def put(self, *, key: str, data: bytes) -> None:
        target = self._resolve_confined(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def exists(self, *, key: str) -> bool:
        target = self._resolve_confined(key)
        return target.is_file()

    def delete(self, *, key: str) -> None:
        target = self._resolve_confined(key)
        target.unlink(missing_ok=True)
