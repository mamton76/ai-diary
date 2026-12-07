"""Minimal diary protocol over the chains: just enough of 07/08 to run ST scenarios.

Global chain: CREATE, LEASE, REGISTER, SAVE, FAIL, CHECKPOINT_MARK.
Per-entry Draft chain: autosave slots (07 §5.1) and takeover markers. Current Draft = last
non-stale snapshot from draftCursor. Every acquire writes a marker {marker: LEASE, epoch} into the
Draft chain; create-once orders it against every autosave, so a slot of an older epoch is valid
iff it precedes the first slot of a newer epoch (review S7, run 3). After a committed Save a
marker {marker: SAVED, rev} follows the same way: snapshots written during the Save (before the
marker) are rebased onto the new revision; an autosave with the old base after it gets Conflict.
Every global mutation re-reads the head, validates on it, then appends; a lost
race (HEAD_ADVANCED) means re-read and validate again, never resend blindly.
"""
from __future__ import annotations

import copy
import json
import threading
from dataclasses import dataclass

from .chain import Chain, CorruptChain, Head, UnknownOutcome, encode, sha
from .storage import Storage, Unavailable


class Conflict(Exception):
    pass


class _Done(Exception):
    def __init__(self, op):
        self.op = op


@dataclass
class SaveResult:
    status: str                     # COMMITTED | CONFLICT | NO_DRAFT | IDEMPOTENCY_MISMATCH | PREPARING (lookup)
    revision_id: str | None = None
    reason: str | None = None
    fingerprint: str | None = None   # the client keeps it with operationId and sends it on retries


def empty_state() -> dict:
    return {"entries": {}, "ops": {}, "tags": {}}


def apply(state: dict, body: dict) -> None:
    kind = body["kind"]
    entries, ops = state["entries"], state["ops"]
    if kind == "CREATE":
        entries[body["entryId"]] = {
            "draftManifest": body["draftManifest"],
            # maxEpoch: highest epoch among Draft slots before the cursor (staleness carries over)
            "draftCursor": {"slot": body["draftFirstSlot"], "seq": 1, "prev": None, "maxEpoch": 0},
            "epoch": 0, "owner": None, "rev": None, "prevRev": None, "pending": None,
        }
    elif kind == "LEASE":
        e = entries[body["entryId"]]
        e["epoch"], e["owner"] = body["epoch"], body["owner"]
    elif kind == "REGISTER":
        ops[body["operationId"]] = {
            "status": "PREPARING", "entryId": body["entryId"], "fingerprint": body["fingerprint"],
            "epoch": body["epoch"], "baseRev": body["baseRev"], "draft": body["draft"],
            "revisionId": body["revisionId"], "revisionBlob": body["revisionBlob"],
            "session": body.get("session"),
        }
        entries[body["entryId"]]["pending"] = body["operationId"]
    elif kind == "SAVE":
        e = entries[body["entryId"]]
        e["prevRev"] = (e["rev"] or {}).get("id")
        e["rev"] = {"id": body["revisionId"], "blob": body["revisionBlob"]}
        e["draftCursor"] = body["draftCursorAfter"]
        e["pending"] = None
        for tag in body["newTags"]:
            state["tags"][tag["name"].casefold()] = tag["tagId"]
        op = ops[body["operationId"]]
        op["status"] = "COMMITTED"
    elif kind == "FAIL":
        ops[body["operationId"]]["status"] = "FAILED"
        ops[body["operationId"]]["reason"] = body["reason"]
        entries[body["entryId"]]["pending"] = None
    elif kind == "CHECKPOINT_MARK":
        pass
    else:
        raise CorruptChain(f"unknown publication kind {kind}")


class Diary:
    def __init__(self, storage: Storage, manifest_id: str, session: str, checkpoint_every: int = 0,
                 use_checkpoints: bool = True):
        self.storage = storage
        self.manifest_id = manifest_id
        self.session = session
        self.chain = Chain(storage, "commits")
        self.checkpoint_every = checkpoint_every
        self.use_checkpoints = use_checkpoints
        self._cache: tuple[dict, Head] | None = None   # verified state + head of this process
        # verified Draft records from the last cursor seen, per entry: create-once slots never change,
        # so a later walk reads only the tail (same trust model as the global warm cache)
        self._dcache: dict[str, tuple[list, Head]] = {}
        self._dlock = threading.Lock()
        self.checkpoint_failures = 0   # optional checkpoints that did not complete (primary outcome unaffected)

    @staticmethod
    def init(storage: Storage) -> str:
        return Chain(storage, "commits").bootstrap()

    # --- reading -------------------------------------------------------------
    def load(self, fresh: bool = True) -> tuple[dict, Head]:
        """Warm: cached state, then read only the slots after the cached head (usually one 404).
        Cold: newest valid checkpoint, else genesis (08 §2.1).
        fresh=False skips the tail read: only for an optimistic publication, where create-once
        at the cached head's next slot loses (HEAD_ADVANCED) if the cache is behind."""
        if self._cache is not None and not fresh:
            return copy.deepcopy(self._cache[0]), self._cache[1]
        if self._cache is not None:
            state, head = copy.deepcopy(self._cache[0]), self._cache[1]
            records, head = self.chain.walk(head.next_slot, head.seq + 1, head.last_hash)
            for _, rec, _ in records:
                apply(state, rec["body"])
            self._cache = (copy.deepcopy(state), head)
            return state, head
        state, head = self._cold_load()
        self._cache = (copy.deepcopy(state), head)
        return state, head

    def _cold_load(self) -> tuple[dict, Head]:
        loaded = None
        if self.use_checkpoints:
            for cp in self._checkpoints():
                loaded = self._load_from(cp)
                if loaded is not None:
                    break
        if loaded is None:
            state = empty_state()
            records, head = self.chain.walk(self.chain.first_slot(self.manifest_id))
            for _, rec, _ in records:
                apply(state, rec["body"])
            loaded = (state, head)
        return self._check_not_truncated(*loaded)

    def _check_not_truncated(self, state: dict, head: Head) -> tuple[dict, Head]:
        """Fail closed if published slots exist beyond the reachable head.

        A slot that reads as 404 looks like the empty tail, but on Drive 404 also means
        'deleted' or 'no access'. Every create of a slot is a publication, so the number of
        slot files must not exceed the head sequence; more files means the chain was cut.
        A concurrent writer may publish between the walk and the listing (review S7, run 3):
        so the tail is read again *after* the listing. Every file counted by the listing existed
        before this re-read, so if the chain is intact the re-read reaches at least that many.
        A deleted *last* slot cannot be told apart from one never written (known limitation).
        """
        published = len(self.storage.list_names("commits/slot"))
        if published > head.seq:
            records, head = self.chain.walk(head.next_slot, head.seq + 1, head.last_hash)
            for _, rec, _ in records:
                apply(state, rec["body"])
            if published > head.seq:
                raise CorruptChain(f"chain truncated: {published} slot files, head reaches only {head.seq}")
        return state, head

    def _checkpoints(self) -> list[str]:
        names = self.storage.list_names("checkpoint/")
        return [fid for fid, _ in sorted(names, key=lambda x: x[1], reverse=True)]

    def _load_from(self, checkpoint_id: str):
        """Verified start from a checkpoint, or None to fall back to an older one / genesis."""
        raw = self.storage.read(checkpoint_id)
        try:
            cp = json.loads(raw)
            if sha(encode(cp["state"])) != cp["stateSha"]:
                return None
            ref = cp["publicationRef"]
            pub = self.storage.read(ref["slot"])
            if pub is None or sha(pub) != ref["sha"]:
                return None
            pub_rec = json.loads(pub)
            if pub_rec["sequence"] != ref["seq"] or pub_rec["nextSlot"] != cp["nextSlot"]:
                return None
        except (ValueError, KeyError, TypeError):
            return None
        state = copy.deepcopy(cp["state"])
        records, head = self.chain.walk(cp["nextSlot"], ref["seq"] + 1, ref["sha"])
        # stateSha is self-declared; trust comes only from a CHECKPOINT_MARK in the hash-linked
        # chain that names this exact checkpoint file and its bytes
        marked = any(rec["body"]["kind"] == "CHECKPOINT_MARK" and rec["body"]["checkpointId"] == checkpoint_id
                     and rec["body"]["checkpointSha"] == sha(raw) for _, rec, _ in records)
        if not marked:
            return None
        for _, rec, _ in records:
            apply(state, rec["body"])
        return state, head

    def draft_chain(self, entry_id: str) -> Chain:
        return Chain(self.storage, f"draft:{entry_id}")

    def _draft_view(self, entry_id: str, entry: dict):
        """Walk the Draft chain from the cursor.

        Returns (snapshots, max_epoch, head, saved_revs): non-stale snapshots as
        (slot, rec, digest, max_epoch_through_it) and the revisions named by SAVED markers seen.
        A snapshot is stale when
        - an earlier slot (or the cursor) carries a newer epoch: written after a takeover marker, or
        - its baseRev is not the current revision, unless it is the previous revision and the SAVED
          marker of the current revision is still ahead: then it was written during that Save and is
          rebased onto it (the editor kept the newest text)."""
        records, head = self._walk_draft(entry_id, entry["draftCursor"])
        cursor = entry["draftCursor"]
        cur_rev = (entry["rev"] or {}).get("id")
        running = cursor.get("maxEpoch", 0)
        saved_revs: list[str] = []
        snapshots = []
        for slot, rec, digest in records:
            body = rec["body"]
            if body.get("marker") == "SAVED":
                saved_revs.append(body["rev"])
                continue
            if body["epoch"] < running:
                continue                          # stale: written after a newer epoch's marker
            running = body["epoch"]
            if "marker" in body:
                continue
            base_ok = body["baseRev"] == cur_rev or (
                cur_rev is not None and body["baseRev"] == entry.get("prevRev") and cur_rev not in saved_revs)
            if base_ok:
                snapshots.append((slot, rec, digest, running))
        return snapshots, running, head, saved_revs

    def _walk_draft(self, entry_id: str, cursor: dict):
        """Records from the cursor to the tail. Reuses verified records cached by this process and
        reads only after the cached head (usually one 404); falls back to a full walk from the cursor."""
        with self._dlock:
            cached = self._dcache.get(entry_id)
        if cached is not None:
            records, head = cached
            if cursor["slot"] == head.next_slot and cursor["seq"] == head.seq + 1:
                idx = len(records)
            else:
                idx = next((i for i, (slot, rec, _) in enumerate(records)
                            if slot == cursor["slot"] and rec["sequence"] == cursor["seq"]), None)
            if idx is not None:
                tail, head = self.draft_chain(entry_id).walk(head.next_slot, head.seq + 1, head.last_hash)
                records = records[idx:] + tail
                self._store_draft(entry_id, records, head)
                return records, head
        records, head = self.draft_chain(entry_id).walk(cursor["slot"], cursor["seq"], cursor["prev"])
        self._store_draft(entry_id, records, head)
        return records, head

    def _store_draft(self, entry_id: str, records: list, head: Head) -> None:
        with self._dlock:
            old = self._dcache.get(entry_id)
            if old is None or head.seq >= old[1].seq:
                self._dcache[entry_id] = (list(records), head)

    def _publish_draft(self, entry_id: str, head: Head, body: dict) -> str:
        """Publish into the Draft chain; on success extend this process's cache with our own record
        (we know its bytes), so the next walk does not read it back."""
        dchain = self.draft_chain(entry_id)
        attempt = dchain.prepare(head, body)
        outcome = dchain.publish(attempt)
        if outcome == "PUBLISHED":
            rec = json.loads(attempt.data)
            with self._dlock:
                cached = self._dcache.get(entry_id)
            if cached is not None and cached[1] == head:
                self._store_draft(entry_id, cached[0] + [(attempt.slot, rec, sha(attempt.data))],
                                  Head(head.seq + 1, sha(attempt.data), rec["nextSlot"]))
        return outcome

    def _cached_draft_record(self, entry_id: str, slot: str, digest: str):
        with self._dlock:
            cached = self._dcache.get(entry_id)
        for s_, rec, d in (cached[0] if cached else []):
            if s_ == slot and d == digest:
                return rec
        return None

    def current_draft(self, state: dict, entry_id: str):
        """Last non-stale snapshot from the cursor. Stale slots stay in storage for recovery, never current."""
        snapshots, _, head, _ = self._draft_view(entry_id, state["entries"][entry_id])
        if not snapshots:
            return None, head
        slot, rec, digest, max_epoch = snapshots[-1]
        return {"slot": slot, "seq": rec["sequence"], "sha": digest, "body": rec["body"],
                "maxEpoch": max_epoch}, head

    def _ensure_markers(self, entry_id: str, entry: dict) -> None:
        """Write this epoch's takeover marker and the current revision's SAVED marker into the Draft
        chain unless they are already ahead of the cursor (a crashed writer leaves them to the next one).
        Conflict if a newer epoch has already marked the chain."""
        epoch, cur_rev = entry["epoch"], (entry["rev"] or {}).get("id")
        while True:
            _, running, head, saved = self._draft_view(entry_id, entry)
            if running > epoch:
                raise Conflict("taken over")
            if running < epoch:
                body = {"marker": "LEASE", "epoch": epoch}
            elif cur_rev is not None and cur_rev not in saved:
                body = {"marker": "SAVED", "epoch": epoch, "rev": cur_rev}
            else:
                return
            self._publish_draft(entry_id, head, body)   # PUBLISHED or lost to a concurrent slot: re-check

    def _write_saved_marker(self, entry_id: str) -> None:
        """Best effort right after a committed Save; if it fails, the next autosave/Save writes it."""
        try:
            state, _ = self.load(fresh=False)     # just committed: the cache holds this revision
            e = state["entries"][entry_id]
            _, _, head, saved = self._draft_view(entry_id, e)
            rev = (e["rev"] or {}).get("id")
            while rev is not None and rev not in saved:
                if self._publish_draft(entry_id, head, {"marker": "SAVED", "epoch": e["epoch"], "rev": rev}) \
                        == "PUBLISHED":
                    return
                _, _, head, saved = self._draft_view(entry_id, e)
        except (Unavailable, UnknownOutcome):
            pass

    # --- global publication with revalidation --------------------------------
    def _publish(self, build) -> tuple[dict, dict]:
        optimistic = True
        while True:
            # first attempt on the cached state: if it is behind, create-once at its next slot loses
            state, head = self.load(fresh=not optimistic)
            try:
                body = build(state)
            except (Conflict, _Done):
                if optimistic:                 # judged on a possibly stale cache: decide on fresh state
                    optimistic = False
                    continue
                raise
            optimistic = False
            attempt = self.chain.prepare(head, body)
            if self.chain.publish(attempt) == "PUBLISHED":
                apply(state, body)
                new_head = Head(head.seq + 1, sha(attempt.data), json.loads(attempt.data)["nextSlot"])
                self._cache = (copy.deepcopy(state), new_head)
                try:
                    self._maybe_checkpoint(state, new_head, attempt.slot)
                except (Unavailable, UnknownOutcome):
                    # the primary publication is committed; an unfinished checkpoint is only an
                    # optimisation (an unmarked file is ignored). Corruption and Crash still propagate.
                    self.checkpoint_failures += 1
                return state, body
            # HEAD_ADVANCED: someone else took the slot; re-read and validate again

    def _maybe_checkpoint(self, state: dict, head: Head, last_slot: str) -> None:
        if not self.checkpoint_every or head.seq % self.checkpoint_every:
            return
        snapshot = copy.deepcopy(state)
        data = encode({
            "publicationRef": {"seq": head.seq, "slot": last_slot, "sha": head.last_hash},
            "nextSlot": head.next_slot, "state": snapshot, "stateSha": sha(encode(snapshot)),
        })
        cp_id = self.storage.generate_ids(1)[0]
        self.storage.create(cp_id, f"checkpoint/{head.seq:08d}", data)
        self._publish(lambda st: {"kind": "CHECKPOINT_MARK", "checkpointId": cp_id,
                                  "checkpointSha": sha(data), "seq": head.seq})

    # --- commands --------------------------------------------------------------
    def create_entry(self, entry_id: str) -> None:
        dchain = self.draft_chain(entry_id)
        manifest = dchain.bootstrap()
        first = dchain.first_slot(manifest)

        def build(state):
            if entry_id in state["entries"]:
                raise Conflict("entry exists")
            return {"kind": "CREATE", "entryId": entry_id, "draftManifest": manifest, "draftFirstSlot": first}
        self._publish(build)

    def acquire(self, entry_id: str) -> int:
        """Take (or take over) the editing lease; old epochs are fenced by this publication.
        Idempotent for the current owner: a retry after a lost response does not advance the epoch."""
        state, _ = self.load()
        e = state["entries"][entry_id]
        if e["owner"] == self.session:
            self._ensure_markers(entry_id, e)
            return e["epoch"]

        def build(st):
            cur = st["entries"][entry_id]
            if cur["owner"] == self.session:
                raise _Done(cur)                 # our earlier attempt landed
            return {"kind": "LEASE", "entryId": entry_id, "owner": self.session, "epoch": cur["epoch"] + 1}
        try:
            state, _ = self._publish(build)
        except _Done:
            state, _ = self.load()
        e = state["entries"][entry_id]
        # the marker, not the LEASE, is the boundary for old-epoch autosaves (ordered by create-once);
        # if this fails or the process dies here, the next autosave/Save of this epoch writes it
        try:
            self._ensure_markers(entry_id, e)
        except (Unavailable, UnknownOutcome):
            pass
        return e["epoch"]

    def autosave(self, entry_id: str, text: str, tags: list[dict]) -> int:
        """Write a full Draft snapshot into the entry's own chain. Returns its slot sequence.

        One loop does the marker check and the write: per attempt one walk of the Draft tail and one
        re-read of the global tail (usually two 404 reads) plus the create."""
        state, _ = self.load()
        fresh = state["entries"][entry_id]
        if fresh["owner"] != self.session:
            raise Conflict("not the lease owner")
        epoch, base = fresh["epoch"], (fresh["rev"] or {}).get("id")
        body = {"text": text, "tags": tags, "epoch": epoch, "baseRev": base}
        while True:
            _, running, head, saved = self._draft_view(entry_id, fresh)
            if running > epoch:
                # a newer epoch's marker is ahead: this snapshot would be stale, so report, don't write
                raise Conflict("taken over")
            # every marker seen in the walk was written after its global publication, so a re-read of
            # the global state sees it; if state moved, the view is inconsistent: check again
            # (review S7, cb2394d)
            now = self.load()[0]["entries"][entry_id]
            if now["rev"] != fresh["rev"] or now["epoch"] != fresh["epoch"] or now["owner"] != fresh["owner"]:
                fresh = now
                if fresh["owner"] != self.session or fresh["epoch"] != epoch:
                    raise Conflict("taken over")
                continue
            cur = (fresh["rev"] or {}).get("id")
            if cur != base and (cur in saved or fresh["prevRev"] != base):
                # a Save committed on top of our base and its SAVED marker is ahead: a snapshot on the
                # old base would land after it and be stale, so report instead (review S7, b15cae7).
                # Before the marker it is still a snapshot "written during the Save" and is rebased.
                raise Conflict("saved meanwhile: reload the current revision")
            if running < epoch:
                marker = {"marker": "LEASE", "epoch": epoch}          # this epoch's takeover marker is missing
            elif cur is not None and cur == base and cur not in saved:
                marker = {"marker": "SAVED", "epoch": epoch, "rev": cur}  # the Save's own marker is missing
            else:
                marker = None
            if marker is not None:
                self._publish_draft(entry_id, head, marker)          # then look again
                continue
            if self._publish_draft(entry_id, head, body) == "PUBLISHED":
                return head.seq + 1
            # lost the slot to a concurrent autosave or marker: look again, text kept

    def save(self, entry_id: str, op_id: str, fingerprint: str | None = None) -> SaveResult:
        """Retry contract (08 §4): the client keeps (operationId, fingerprint) and resends both.
        Same ID + same fingerprint -> the original outcome; same ID + other fingerprint ->
        IDEMPOTENCY_MISMATCH. A call without fingerprint for an existing ID is a pure status lookup:
        it never writes. Only the operation's own session or the current lease owner may resume
        (or fail) a PREPARING operation; anyone else is refused without any publication."""
        state, _ = self.load()
        op = state["ops"].get(op_id)
        if op is not None:
            if op["entryId"] != entry_id or (fingerprint is not None and fingerprint != op["fingerprint"]):
                return SaveResult("IDEMPOTENCY_MISMATCH", fingerprint=op["fingerprint"])
            if fingerprint is None and op["status"] == "PREPARING":
                return SaveResult("PREPARING", op["revisionId"], fingerprint=op["fingerprint"])
            if op["status"] == "PREPARING" and self.session not in (
                    op.get("session"), state["entries"][entry_id]["owner"]):
                return SaveResult("CONFLICT", reason="not allowed to resume this operation")
        if op is None:
            e = state["entries"][entry_id]
            if e["owner"] != self.session:
                return SaveResult("CONFLICT", reason="not the lease owner")
            try:
                self._ensure_markers(entry_id, e)
            except Conflict as exc:
                return SaveResult("CONFLICT", reason=str(exc))
            draft, _ = self.current_draft(state, entry_id)
            if draft is None:
                return SaveResult("NO_DRAFT")
            base = (e["rev"] or {}).get("id")
            computed = sha(encode({"entryId": entry_id, "baseRev": base, "draft": draft["sha"], "epoch": e["epoch"]}))
            if fingerprint is not None and fingerprint != computed:
                return SaveResult("IDEMPOTENCY_MISMATCH", fingerprint=computed)
            fingerprint = computed
            blob_id = self.storage.generate_ids(1)[0]
            draft_ref = {"slot": draft["slot"], "seq": draft["seq"], "sha": draft["sha"], "maxEpoch": draft["maxEpoch"]}

            def build_register(st):
                if op_id in st["ops"]:
                    raise _Done(st["ops"][op_id])
                cur = st["entries"][entry_id]
                if cur["epoch"] != e["epoch"] or cur["owner"] != self.session:
                    raise Conflict("owner changed before register")
                if (cur["rev"] or {}).get("id") != base or cur["pending"]:
                    raise Conflict("base changed or another save pending")
                return {"kind": "REGISTER", "operationId": op_id, "entryId": entry_id, "fingerprint": fingerprint,
                        "epoch": e["epoch"], "baseRev": base, "draft": draft_ref,
                        "revisionId": f"rev_{op_id}", "revisionBlob": blob_id, "session": self.session}
            try:
                state, _ = self._publish(build_register)
            except _Done:
                state, _ = self.load()
            except Conflict as exc:
                return SaveResult("CONFLICT", reason=str(exc))
            op = state["ops"][op_id]
            # lost REGISTER to another call with the same ID: compare before using its outcome
            if op["fingerprint"] != fingerprint:
                return SaveResult("IDEMPOTENCY_MISMATCH", fingerprint=op["fingerprint"])
        if op["entryId"] != entry_id:
            return SaveResult("IDEMPOTENCY_MISMATCH")
        if op["status"] == "COMMITTED":
            return SaveResult("COMMITTED", op["revisionId"], fingerprint=op["fingerprint"])
        if op["status"] == "FAILED":
            return SaveResult("CONFLICT", reason=op.get("reason"))

        # Prepare: immutable revision blob, create-once with the ID fixed at REGISTER
        draft_rec = self._cached_draft_record(entry_id, op["draft"]["slot"], op["draft"]["sha"])
        if draft_rec is None:                  # resumed by another process: read and verify
            draft_raw = self.storage.read(op["draft"]["slot"])
            if draft_raw is None or sha(draft_raw) != op["draft"]["sha"]:
                raise CorruptChain("frozen draft input missing or changed")
            draft_rec = json.loads(draft_raw)
        blob = encode({"revisionId": op["revisionId"], "entryId": entry_id, "operationId": op_id,
                       "previousRevisionId": op["baseRev"], "text": draft_rec["body"]["text"],
                       "tagIds": [t["tagId"] for t in draft_rec["body"]["tags"]]})
        self._create_blob(op["revisionBlob"], blob)
        new_tags = [{"tagId": t["tagId"], "name": t["name"]} for t in draft_rec["body"]["tags"] if t.get("new")]

        def build_save(st):
            o = st["ops"][op_id]
            if o["status"] != "PREPARING":
                raise _Done(o)
            cur = st["entries"][entry_id]
            if cur["epoch"] != o["epoch"] or cur["owner"] != self.session:
                raise Conflict("lease taken over")
            if (cur["rev"] or {}).get("id") != o["baseRev"] or cur["pending"] != op_id:
                raise Conflict("base revision changed")
            for tag in new_tags:
                owner = st["tags"].get(tag["name"].casefold())
                if owner is not None and owner != tag["tagId"]:
                    raise Conflict(f"tag name '{tag['name']}' taken")
            return {"kind": "SAVE", "operationId": op_id, "entryId": entry_id, "epoch": o["epoch"],
                    "baseRev": o["baseRev"], "revisionId": o["revisionId"],
                    "revisionBlob": {"id": o["revisionBlob"], "sha": sha(blob)}, "newTags": new_tags,
                    "draftCursorAfter": {"slot": draft_rec["nextSlot"], "seq": draft_rec["sequence"] + 1,
                                         "prev": o["draft"]["sha"],
                                         "maxEpoch": o["draft"].get("maxEpoch", 0)}}
        try:
            self._publish(build_save)
        except _Done as done:
            if done.op["status"] == "COMMITTED":
                return SaveResult("COMMITTED", done.op["revisionId"], fingerprint=done.op["fingerprint"])
            return SaveResult("CONFLICT", reason=done.op.get("reason"))
        except Conflict as exc:
            self._fail(entry_id, op_id, str(exc))
            return SaveResult("CONFLICT", reason=str(exc))
        self._write_saved_marker(entry_id)
        return SaveResult("COMMITTED", op["revisionId"], fingerprint=op["fingerprint"])

    def _create_blob(self, blob_id: str, blob: bytes, retries: int = 3) -> None:
        """Same bytes into the same pre-generated ID: a retry can never produce a second blob."""
        for _ in range(retries + 1):
            try:
                result = self.storage.create(blob_id, "revision", blob)
            except Unavailable:
                result = None
            if result == "CREATED":
                return                         # create-once with our bytes: nothing to compare
            try:
                existing = self.storage.read(blob_id)
            except Unavailable:
                continue
            if existing is None:
                continue
            if existing != blob:
                raise CorruptChain("revision blob differs from frozen input")
            return
        raise UnknownOutcome("revision blob create unresolved")

    def _fail(self, entry_id: str, op_id: str, reason: str) -> None:
        """Definite failure is itself a publication: it releases pending, Draft stays."""
        def build(st):
            if st["ops"][op_id]["status"] != "PREPARING":
                raise _Done(st["ops"][op_id])
            return {"kind": "FAIL", "operationId": op_id, "entryId": entry_id, "reason": reason}
        try:
            self._publish(build)
        except _Done:
            pass

    def cleanup_consumed_drafts(self, entry_id: str, from_slot: str, from_seq: int, from_prev: str | None) -> int:
        """Delete Draft slots strictly before the *current* cursor, read fresh from the chain.

        Callers may hold stale knowledge (late cleanup); the bound comes from state, not from them.
        """
        state, _ = self.load()
        cursor = state["entries"][entry_id]["draftCursor"]
        records, _ = self.draft_chain(entry_id).walk(from_slot, from_seq, from_prev)
        deleted = 0
        for slot, rec, _ in records:
            if rec["sequence"] < cursor["seq"] and slot != cursor["slot"]:
                self.storage.delete(slot)
                deleted += 1
        return deleted

    def revision_text(self, state: dict, entry_id: str) -> str | None:
        rev = state["entries"][entry_id]["rev"]
        if rev is None:
            return None
        raw = self.storage.read(rev["blob"]["id"])
        if raw is None or sha(raw) != rev["blob"]["sha"]:
            raise CorruptChain("revision blob missing or changed")
        return json.loads(raw)["text"]
