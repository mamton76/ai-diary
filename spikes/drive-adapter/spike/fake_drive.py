"""In-memory Drive with fault injection, for running ST scenarios without network.

It models only what 08 relies on: a create with a pre-generated ID is atomic and
succeeds once; later creates with the same ID get EXISTS. Faults are injected
around calls: before the effect (nothing happened) or after it (effect happened,
response lost). Whether the real Drive behaves like this is what S5 checks.
"""
from __future__ import annotations

import itertools
import threading
from dataclasses import dataclass, field
from typing import Callable

from .storage import Crash, Storage, Unavailable


@dataclass
class Fault:
    op: str                      # 'create' | 'read' | 'delete'
    phase: str                   # 'before' | 'after'
    action: str                  # 'timeout' | 'crash' | 'hook'
    match: Callable[[str, str], bool] = lambda file_id, name: True
    times: int = 1
    hook: Callable[[], None] | None = None
    fired: int = field(default=0)


class FakeDrive(Storage):
    def __init__(self):
        self._files: dict[str, tuple[str, bytes]] = {}
        self._lock = threading.Lock()
        self._ids = itertools.count(1)
        self.faults: list[Fault] = []
        self.revoked = False
        self.calls = {"create": 0, "read": 0, "delete": 0}

    # --- fault injection -------------------------------------------------
    def inject(self, fault: Fault) -> Fault:
        self.faults.append(fault)
        return fault

    def _fire(self, op: str, phase: str, file_id: str, name: str) -> None:
        for fault in list(self.faults):
            if fault.op != op or fault.phase != phase or fault.fired >= fault.times:
                continue
            if not fault.match(file_id, name):
                continue
            fault.fired += 1
            if fault.action == "timeout":
                raise Unavailable(f"injected timeout {phase} {op} {name}")
            if fault.action == "crash":
                raise Crash(f"injected crash {phase} {op} {name}")
            if fault.action == "hook" and fault.hook:
                fault.hook()

    def _name(self, file_id: str) -> str:
        entry = self._files.get(file_id)
        return entry[0] if entry else ""

    # --- Storage ---------------------------------------------------------
    def generate_ids(self, count: int) -> list[str]:
        with self._lock:
            return [f"fid{next(self._ids):06d}" for _ in range(count)]

    def create(self, file_id: str, name: str, data: bytes) -> str:
        if self.revoked:
            raise Unavailable("403 access revoked")
        self.calls["create"] += 1
        self._fire("create", "before", file_id, name)
        with self._lock:
            if file_id in self._files:
                result = "EXISTS"
            else:
                self._files[file_id] = (name, bytes(data))
                result = "CREATED"
        self._fire("create", "after", file_id, name)
        return result

    def read(self, file_id: str) -> bytes | None:
        if self.revoked:
            raise Unavailable("403 access revoked")
        self.calls["read"] += 1
        self._fire("read", "before", file_id, self._name(file_id))
        with self._lock:
            entry = self._files.get(file_id)
        return entry[1] if entry else None

    def delete(self, file_id: str) -> None:
        if self.revoked:
            raise Unavailable("403 access revoked")
        self.calls["delete"] += 1
        self._fire("delete", "before", file_id, self._name(file_id))
        with self._lock:
            self._files.pop(file_id, None)

    def list_names(self, prefix: str) -> list[tuple[str, str]]:
        if self.revoked:
            raise Unavailable("403 access revoked")
        with self._lock:
            return sorted((fid, n) for fid, (n, _) in self._files.items() if n.startswith(prefix))

    # --- test helpers ----------------------------------------------------
    def tamper(self, file_id: str, data: bytes) -> None:
        """An external writer replaces bytes (Drive UI, sync client, other tool)."""
        with self._lock:
            name = self._files[file_id][0]
            self._files[file_id] = (name, data)

    def file_count(self) -> int:
        with self._lock:
            return len(self._files)
