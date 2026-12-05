"""In-memory Drive: create with a pre-generated ID is atomic and succeeds once.

Faults are added by wrapping it in FaultyStorage. Whether the real Drive behaves
like this is what the same scenarios check on the test Drive (S5).
"""
from __future__ import annotations

import itertools
import threading

from .storage import Storage


class FakeDrive(Storage):
    def __init__(self):
        self._files: dict[str, tuple[str, bytes]] = {}
        self._lock = threading.Lock()
        self._ids = itertools.count(1)

    def generate_ids(self, count: int) -> list[str]:
        with self._lock:
            return [f"fid{next(self._ids):06d}" for _ in range(count)]

    def create(self, file_id: str, name: str, data: bytes) -> str:
        with self._lock:
            if file_id in self._files:
                return "EXISTS"
            self._files[file_id] = (name, bytes(data))
            return "CREATED"

    def read(self, file_id: str) -> bytes | None:
        with self._lock:
            entry = self._files.get(file_id)
        return entry[1] if entry else None

    def delete(self, file_id: str) -> None:
        with self._lock:
            self._files.pop(file_id, None)

    def list_names(self, prefix: str) -> list[tuple[str, str]]:
        with self._lock:
            return sorted((fid, n) for fid, (n, _) in self._files.items() if n.startswith(prefix))

    # --- test helpers --------------------------------------------------------
    def tamper(self, file_id: str, data: bytes) -> None:
        """An external writer replaces bytes (Drive UI, sync client, another tool)."""
        with self._lock:
            name = self._files[file_id][0]
            self._files[file_id] = (name, data)

    def file_count(self) -> int:
        with self._lock:
            return len(self._files)
