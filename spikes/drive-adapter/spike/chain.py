"""Append-only chain of create-once slots (08 §2.1).

Every record carries sequence, hash of the previous record and the pre-generated
ID of the next slot. Contenders for the next position all target the same ID
taken from the previous record, so at most one of them can win it.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from .storage import Storage, Unavailable


def encode(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class CorruptChain(Exception):
    """Schema/hash/link violation: stop mutations, reconcile (08 §6, last row)."""


class UnknownOutcome(Exception):
    """Could not establish whether a publication landed; never treat as failure."""


@dataclass(frozen=True)
class Head:
    seq: int              # sequence of the last record, 0 when empty
    last_hash: str | None
    next_slot: str        # provider ID the next record must be created with


@dataclass(frozen=True)
class Attempt:
    slot: str
    data: bytes


class Chain:
    def __init__(self, storage: Storage, name: str):
        self.storage = storage
        self.name = name

    # --- bootstrap ---------------------------------------------------------
    def bootstrap(self) -> str:
        """Create the manifest (genesis + binding of the first slot). Returns manifest ID."""
        manifest_id, first_slot = self.storage.generate_ids(2)
        data = encode({"chain": self.name, "genesis": True, "firstSlot": first_slot})
        if self.storage.create(manifest_id, f"{self.name}/manifest.json", data) != "CREATED":
            raise CorruptChain("manifest ID already taken")
        return manifest_id

    def first_slot(self, manifest_id: str) -> str:
        raw = self.storage.read(manifest_id)
        if raw is None:
            raise CorruptChain("manifest missing")
        return json.loads(raw)["firstSlot"]

    # --- reading -----------------------------------------------------------
    def walk(self, start_slot: str, start_seq: int = 1, prev_hash: str | None = None):
        """Follow nextSlot from start until the first empty slot.

        Returns (records, head). Unavailable propagates: an unreadable slot is
        UNKNOWN, never 'empty'.
        """
        records = []
        slot, seq, last_hash = start_slot, start_seq, prev_hash
        while True:
            raw = self.storage.read(slot)
            if raw is None:
                return records, Head(seq - 1, last_hash, slot)
            try:
                rec = json.loads(raw)
            except ValueError as exc:
                raise CorruptChain(f"{self.name}: slot {slot} is not JSON") from exc
            if rec.get("sequence") != seq:
                raise CorruptChain(f"{self.name}: slot {slot} sequence {rec.get('sequence')} != {seq}")
            if rec.get("previous") != last_hash:
                raise CorruptChain(f"{self.name}: slot {slot} breaks hash link")
            records.append((slot, rec, sha(raw)))
            last_hash = sha(raw)
            slot = rec["nextSlot"]
            seq += 1

    # --- publishing ----------------------------------------------------------
    def prepare(self, head: Head, body: dict) -> Attempt:
        next_id = self.storage.generate_ids(1)[0]
        record = {"sequence": head.seq + 1, "previous": head.last_hash, "nextSlot": next_id, "body": body}
        return Attempt(head.next_slot, encode(record))

    def publish(self, attempt: Attempt, retries: int = 3) -> str:
        """Create the slot once. Returns 'PUBLISHED' or 'HEAD_ADVANCED'.

        A lost response is resolved by reading the same slot and comparing bytes;
        the identical bytes are retried into the same slot, which is safe because
        a second create with the same ID cannot replace the first.
        """
        for _ in range(retries + 1):
            try:
                result = self.storage.create(attempt.slot, f"{self.name}/slot", attempt.data)
            except Unavailable:
                outcome = self._resolve(attempt)
                if outcome is not None:
                    return outcome
                continue
            if result == "CREATED":
                return "PUBLISHED"
            outcome = self._resolve(attempt)
            if outcome is not None:
                return outcome
            # EXISTS but the slot is unreadable or not visible yet: still unknown, never a failure
        raise UnknownOutcome(f"{self.name}: slot {attempt.slot} unresolved")

    def _resolve(self, attempt: Attempt) -> str | None:
        try:
            raw = self.storage.read(attempt.slot)
        except Unavailable:
            return None
        if raw is None:
            return None
        return "PUBLISHED" if raw == attempt.data else "HEAD_ADVANCED"
