"""Storage primitive the protocol needs (08 §2): create-once by pre-generated ID.

A real adapter (Google Drive) and the in-memory fake both implement this.
Only three outcomes exist for create: CREATED, EXISTS, or an exception that
means the outcome is unknown (Unavailable). Absence of a file is reported as
None only when the storage positively answered "not found".
"""
from __future__ import annotations

import abc


class Unavailable(Exception):
    """Network, timeout, revoked access: the outcome of the call is unknown."""


class Crash(BaseException):
    """Simulated process death (fake only). Not caught by protocol code."""


class Storage(abc.ABC):
    @abc.abstractmethod
    def generate_ids(self, count: int) -> list[str]:
        """Provider IDs reserved for files that do not exist yet."""

    @abc.abstractmethod
    def create(self, file_id: str, name: str, data: bytes) -> str:
        """Create a file with this exact ID. Returns 'CREATED' or 'EXISTS'.

        Raises Unavailable when the outcome is unknown (the file may or may not exist).
        """

    @abc.abstractmethod
    def read(self, file_id: str) -> bytes | None:
        """Exact bytes, or None if the storage positively says the file does not exist.

        Raises Unavailable on timeout / permission / network problems.
        """

    @abc.abstractmethod
    def delete(self, file_id: str) -> None:
        """Remove a file (used only by cleanup of consumed Draft slots)."""

    @abc.abstractmethod
    def list_names(self, prefix: str) -> list[tuple[str, str]]:
        """(file_id, name) of files whose name starts with prefix. Used to find checkpoints."""
