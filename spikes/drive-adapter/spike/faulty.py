"""Fault injection around any Storage (fake or real Drive).

'before' faults fire before the call reaches storage (nothing happened);
'after' faults fire after the real call returned (effect happened, response lost).
"""
from __future__ import annotations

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


class FaultyStorage(Storage):
    def __init__(self, inner: Storage):
        self.inner = inner
        self.faults: list[Fault] = []
        self.revoked = False
        self.calls = {"create": 0, "read": 0, "delete": 0}
        self._names: dict[str, str] = {}
        self._lock = threading.Lock()

    def __getattr__(self, item):
        return getattr(self.inner, item)

    def inject(self, fault: Fault) -> Fault:
        self.faults.append(fault)
        return fault

    def _fire(self, op: str, phase: str, file_id: str, name: str) -> None:
        for fault in list(self.faults):
            with self._lock:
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

    def _check(self) -> None:
        if self.revoked:
            raise Unavailable("403 access revoked (simulated)")

    def generate_ids(self, count: int) -> list[str]:
        self._check()
        return self.inner.generate_ids(count)

    def create(self, file_id: str, name: str, data: bytes) -> str:
        self._check()
        self.calls["create"] += 1
        self._fire("create", "before", file_id, name)
        result = self.inner.create(file_id, name, data)
        with self._lock:
            self._names[file_id] = name
        self._fire("create", "after", file_id, name)
        return result

    def read(self, file_id: str) -> bytes | None:
        self._check()
        self.calls["read"] += 1
        self._fire("read", "before", file_id, self._names.get(file_id, ""))
        return self.inner.read(file_id)

    def delete(self, file_id: str) -> None:
        self._check()
        self.calls["delete"] += 1
        self._fire("delete", "before", file_id, self._names.get(file_id, ""))
        self.inner.delete(file_id)

    def list_names(self, prefix: str) -> list[tuple[str, str]]:
        self._check()
        return self.inner.list_names(prefix)
