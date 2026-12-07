"""ST-01…ST-11 (08 §11). Storage is the fake (default) or the test Drive (SPIKE_STORAGE=drive).

On the fake these prove the protocol logic under injected faults. On the test
Drive the same scenarios check that Drive behaves as the protocol assumes.
"""
import json
import threading
import unittest

from spike.chain import Chain, CorruptChain, Head, UnknownOutcome, encode, sha
from spike.diary import Conflict, Diary
from spike.faulty import Fault
from spike.storage import Crash, Unavailable
from tests.support import make_storage, st01_rounds, st01_writers


def setup(test, entry="e1", session="s1", checkpoint_every=0):
    drive = make_storage(test.id())
    manifest = Diary.init(drive)
    diary = Diary(drive, manifest, session, checkpoint_every=checkpoint_every)
    diary.create_entry(entry)
    diary.acquire(entry)
    return drive, manifest, diary


def save_bodies(diary):
    """All global publications of kind SAVE, read straight from the chain."""
    records, _ = diary.chain.walk(diary.chain.first_slot(diary.manifest_id))
    return [rec["body"] for _, rec, _ in records if rec["body"]["kind"] == "SAVE"]


def is_global_slot(name):
    return lambda fid, n: n == "commits/slot"


class ST01_ConcurrentWritersGlobalChain(unittest.TestCase):
    def test_one_winner_per_slot_over_1000_rounds(self):
        drive = make_storage(self.id())
        chain = Chain(drive, "commits")
        manifest = chain.bootstrap()
        writers, rounds = st01_writers(), st01_rounds()
        _, head = chain.walk(chain.first_slot(manifest))
        for rnd in range(rounds):
            attempts = [chain.prepare(head, {"round": rnd, "writer": w}) for w in range(writers)]
            results = [None] * writers
            barrier = threading.Barrier(writers)

            def run(i):
                barrier.wait()
                results[i] = chain.publish(attempts[i])
            threads = [threading.Thread(target=run, args=(i,)) for i in range(writers)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            self.assertEqual(results.count("PUBLISHED"), 1, f"round {rnd}: {results}")
            self.assertEqual(results.count("HEAD_ADVANCED"), writers - 1)
            winner = attempts[results.index("PUBLISHED")]
            rec = json.loads(winner.data)
            head = Head(rec["sequence"], sha(winner.data), rec["nextSlot"])
        records, final = chain.walk(chain.first_slot(manifest))
        self.assertEqual(len(records), rounds)
        self.assertEqual([r["sequence"] for _, r, _ in records], list(range(1, rounds + 1)))


class ST02_ConcurrentAutosaveDraftChain(unittest.TestCase):
    def test_loser_moves_to_next_slot_without_losing_text(self):
        drive, manifest, diary = setup(self)
        texts = [f"draft text {i}" for i in range(6)]
        seqs = [None] * len(texts)
        barrier = threading.Barrier(len(texts))

        def run(i):
            barrier.wait()
            seqs[i] = diary.autosave("e1", texts[i], [])
        threads = [threading.Thread(target=run, args=(i,)) for i in range(len(texts))]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        # seq 1 is the acquire's takeover marker
        self.assertEqual(sorted(seqs), list(range(2, len(texts) + 2)), "one slot per version")
        state, _ = diary.load()
        cursor = state["entries"]["e1"]["draftCursor"]
        records, _ = diary.draft_chain("e1").walk(cursor["slot"], cursor["seq"], cursor["prev"])
        self.assertEqual(sorted(r["body"]["text"] for _, r, _ in records if "marker" not in r["body"]), sorted(texts))


class ST02b_AutosaveDuringSave(unittest.TestCase):
    """Review S7 (b15cae7, P1): an autosave racing a Save in the same session. Snapshots written
    during the Save are rebased onto the new revision; one on the old base after the Save's SAVED
    marker is refused with Conflict, never silently appended."""

    def test_autosave_with_old_base_after_save_is_rejected(self):
        drive, manifest, a = setup(self)
        a.autosave("e1", "v1", [])
        b = Diary(drive, manifest, "s1")   # another call in the same session
        # a has loaded the entry (base: no revision); b commits Save right before a writes its slot
        drive.inject(Fault("create", "before", "hook", match=lambda f, n: n == "draft:e1/slot",
                           hook=lambda: self.assertEqual(b.save("e1", "op1").status, "COMMITTED")))
        with self.assertRaises(Conflict):
            a.autosave("e1", "typed on the old base", [])
        state, _ = a.load()
        self.assertEqual(a.revision_text(state, "e1"), "v1")
        draft, _ = a.current_draft(state, "e1")
        self.assertIsNone(draft, "nothing on the old base became current")

    def test_save_between_state_read_and_draft_walk_is_not_lost(self):
        """Review S7 (cb2394d, P1): Save + SAVED land after autosave read the global state but
        before it walked the Draft chain; the autosave must not succeed on the overtaken base."""
        drive, manifest, a = setup(self)
        a.autosave("e1", "v1", [])
        b = Diary(drive, manifest, "s1")
        inner_load, seen = a.load, {"n": 0}

        def load_then_concurrent_save():
            result = inner_load()
            seen["n"] += 1
            if seen["n"] == 2:               # the autosave loop's state read; the Draft walk is next
                self.assertEqual(b.save("e1", "op1").status, "COMMITTED")
            return result
        a.load = load_then_concurrent_save
        with self.assertRaises(Conflict, msg="told, not silently written after the SAVED marker"):
            a.autosave("e1", "v2 on the old base", [])
        a.load = inner_load
        state, _ = a.load()
        self.assertEqual(a.revision_text(state, "e1"), "v1")
        self.assertIsNone(a.current_draft(state, "e1")[0])

    def test_autosave_during_save_is_rebased_not_lost(self):
        drive, manifest, a = setup(self)
        a.autosave("e1", "v1", [])
        b = Diary(drive, manifest, "s1")
        calls = {"n": 0}

        def before_save_publication(fid, name):
            if name != "commits/slot":
                return False
            calls["n"] += 1
            return calls["n"] == 2          # REGISTER landed; SAVE is about to be created
        drive.inject(Fault("create", "before", "hook", match=before_save_publication,
                           hook=lambda: b.autosave("e1", "v2 typed during save", [])))
        self.assertEqual(a.save("e1", "op1").status, "COMMITTED")
        state, _ = a.load()
        self.assertEqual(a.revision_text(state, "e1"), "v1", "Save commits its frozen input")
        draft, _ = a.current_draft(state, "e1")
        self.assertEqual(draft["body"]["text"], "v2 typed during save", "rebased, not dropped")
        self.assertEqual(a.save("e1", "op2").status, "COMMITTED")
        state, _ = a.load()
        self.assertEqual(a.revision_text(state, "e1"), "v2 typed during save")
        self.assertEqual(state["entries"]["e1"]["prevRev"], "rev_op1")

    def test_missing_saved_marker_is_restored_by_next_writer(self):
        drive, manifest, a = setup(self)
        a.autosave("e1", "v1", [])
        stale = Diary(drive, manifest, "s1")
        stale.load()                         # holds the pre-Save state in its cache
        drive.inject(Fault("create", "before", "crash", match=lambda f, n: n == "draft:e1/slot"))
        with self.assertRaises(Crash):       # process dies after SAVE, before its SAVED marker
            a.save("e1", "op1")
        fresh = Diary(drive, manifest, "s1")
        fresh.autosave("e1", "v2", [])       # writes the missing marker first
        state, _ = fresh.load()
        draft, _ = fresh.current_draft(state, "e1")
        self.assertEqual(draft["body"]["text"], "v2")
        self.assertEqual(len(save_bodies(fresh)), 1)


class ST03_FailureInjection(unittest.TestCase):
    """Every row of 08 §6 that a writer can hit, followed by recovery with the same operationId."""

    def _check_recovered(self, drive, manifest, op="op1"):
        recovered = Diary(drive, manifest, "s1")
        # the client kept (operationId, fingerprint) before sending; a call without it is only a lookup
        registered = recovered.load()[0]["ops"].get(op)
        result = recovered.save("e1", op, fingerprint=registered["fingerprint"] if registered else None)
        self.assertEqual(result.status, "COMMITTED")
        state, _ = recovered.load()
        self.assertEqual(recovered.revision_text(state, "e1"), "hello")
        self.assertEqual(len([b for b in save_bodies(recovered) if b["operationId"] == op]), 1)
        draft, _ = recovered.current_draft(state, "e1")
        self.assertIsNone(draft, "consumed draft is not current any more")
        return result

    def _prepared(self):
        drive, manifest, diary = setup(self)
        diary.autosave("e1", "hello", [])
        return drive, manifest, diary

    def test_crash_before_register(self):
        drive, manifest, diary = self._prepared()
        drive.inject(Fault("create", "before", "crash", match=is_global_slot("REGISTER")))
        with self.assertRaises(Crash):
            diary.save("e1", "op1")
        state, _ = Diary(drive, manifest, "s1").load()
        self.assertNotIn("op1", state["ops"])
        self._check_recovered(drive, manifest)

    def test_register_published_response_lost(self):
        drive, manifest, diary = self._prepared()
        # REGISTER lands, its response is lost, and the first read-back also times out
        def register_then_unreadable(fid, name):
            if name != "commits/slot":
                return False
            drive.inject(Fault("read", "before", "timeout", match=lambda f, n: f == fid, times=1))
            return True
        drive.inject(Fault("create", "after", "timeout", match=register_then_unreadable, times=1))
        self.assertEqual(diary.save("e1", "op1").status, "COMMITTED")
        self._check_recovered(drive, manifest)

    def test_crash_while_uploading_revision(self):
        drive, manifest, diary = self._prepared()
        drive.inject(Fault("create", "before", "crash", match=lambda f, n: n == "revision"))
        with self.assertRaises(Crash):
            diary.save("e1", "op1")
        state, _ = Diary(drive, manifest, "s1").load()
        self.assertEqual(state["ops"]["op1"]["status"], "PREPARING")
        self.assertIsNone(state["entries"]["e1"]["rev"], "nothing committed yet")
        self._check_recovered(drive, manifest)

    def test_revision_written_crash_before_publish(self):
        drive, manifest, diary = self._prepared()
        drive.inject(Fault("create", "after", "crash", match=lambda f, n: n == "revision"))
        with self.assertRaises(Crash):
            diary.save("e1", "op1")
        self._check_recovered(drive, manifest)

    def test_publish_timeout_without_effect(self):
        drive, manifest, diary = self._prepared()
        # skip REGISTER, hit SAVE: second global create
        calls = {"n": 0}

        def second_global(fid, name):
            if name != "commits/slot":
                return False
            calls["n"] += 1
            return calls["n"] == 2
        drive.inject(Fault("create", "before", "timeout", match=second_global, times=1))
        self.assertEqual(diary.save("e1", "op1").status, "COMMITTED")
        self._check_recovered(drive, manifest)

    def test_publish_landed_response_lost_then_crash(self):
        drive, manifest, diary = self._prepared()
        calls = {"n": 0}

        def second_global(fid, name):
            if name != "commits/slot":
                return False
            calls["n"] += 1
            return calls["n"] == 2
        drive.inject(Fault("create", "after", "crash", match=second_global, times=1))
        with self.assertRaises(Crash):
            diary.save("e1", "op1")
        result = self._check_recovered(drive, manifest)
        self.assertEqual(result.revision_id, "rev_op1", "same revision, no new one")

    def test_unknown_stays_unknown_while_storage_unreadable(self):
        drive, manifest, diary = self._prepared()
        def register_then_unreadable(fid, name):
            if name != "commits/slot":
                return False
            drive.inject(Fault("read", "before", "timeout", match=lambda f, n: f == fid, times=50))
            return True
        drive.inject(Fault("create", "after", "timeout", match=register_then_unreadable, times=1))
        with self.assertRaises((UnknownOutcome, Unavailable)):
            diary.save("e1", "op1")
        drive.faults.clear()
        self._check_recovered(drive, manifest)


class ST04_SameNewTagFromTwoEntries(unittest.TestCase):
    def test_one_winner_other_conflict_with_draft_kept(self):
        drive = make_storage(self.id())
        manifest = Diary.init(drive)
        a = Diary(drive, manifest, "sa")
        b = Diary(drive, manifest, "sb")
        a.create_entry("ea")
        b.create_entry("eb")
        a.acquire("ea")
        b.acquire("eb")
        a.autosave("ea", "walk A", [{"tagId": "tag_a", "name": "Walk", "new": True}])
        b.autosave("eb", "walk B", [{"tagId": "tag_b", "name": "walk", "new": True}])
        results = {}
        barrier = threading.Barrier(2)

        def run(d, e, op):
            barrier.wait()
            results[e] = d.save(e, op)
        ts = [threading.Thread(target=run, args=(a, "ea", "opa")), threading.Thread(target=run, args=(b, "eb", "opb"))]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        statuses = sorted(r.status for r in results.values())
        self.assertEqual(statuses, ["COMMITTED", "CONFLICT"])
        loser = "ea" if results["ea"].status == "CONFLICT" else "eb"
        state, _ = a.load()
        self.assertEqual(len([k for k in state["tags"] if k == "walk"]), 1)
        draft, _ = (a if loser == "ea" else b).current_draft(state, loser)
        self.assertIsNotNone(draft, "loser keeps its draft")
        self.assertIsNone(state["entries"][loser]["pending"])


class ST05_TakeoverBetweenValidateAndPublish(unittest.TestCase):
    def test_old_writer_cannot_publish_after_fence(self):
        drive, manifest, old = setup(self)
        old.autosave("e1", "old session text", [])
        new = Diary(drive, manifest, "s2")
        calls = {"n": 0}

        def before_save_publish(fid, name):
            if name != "commits/slot":
                return False
            calls["n"] += 1
            return calls["n"] == 2  # REGISTER passed; now SAVE is about to be created

        drive.inject(Fault("create", "before", "hook", match=before_save_publish, hook=lambda: new.acquire("e1")))
        result = old.save("e1", "op_old")
        self.assertEqual(result.status, "CONFLICT")
        state, _ = new.load()
        self.assertEqual(state["entries"]["e1"]["owner"], "s2")
        self.assertIsNone(state["entries"]["e1"]["rev"])
        self.assertEqual(save_bodies(new), [])


class ST05b_StaleAutosaveAfterTakeover(unittest.TestCase):
    """Review S7: the takeover boundary for Draft is a marker in the Draft chain itself,
    ordered by create-once against every autosave."""

    def test_old_session_autosave_after_takeover_is_rejected_not_lost(self):
        drive, manifest, old = setup(self)
        old.autosave("e1", "written before takeover", [])
        new = Diary(drive, manifest, "s2")
        draft_slot = lambda fid, n: n == "draft:e1/slot"  # noqa: E731
        # the old session passed its ownership check; the takeover lands right before its slot write
        drive.inject(Fault("create", "before", "hook", match=draft_slot, hook=lambda: new.acquire("e1")))
        with self.assertRaises(Conflict, msg="the old session is told, its text is not silently dropped"):
            old.autosave("e1", "stale text from old session", [])
        state, _ = new.load()
        draft, _ = new.current_draft(state, "e1")
        self.assertEqual(draft["body"]["text"], "written before takeover")
        self.assertEqual(new.save("e1", "op_new").status, "COMMITTED")
        state, _ = new.load()
        self.assertEqual(new.revision_text(state, "e1"), "written before takeover")
        self.assertEqual(old.save("e1", "op_old").status, "CONFLICT")

    def test_autosave_completed_before_lease_publication_is_kept(self):
        """Review S7 run 3 (P1): old owner finishes an autosave after the new owner read the
        Draft head but before LEASE is published; that confirmed autosave must stay current."""
        drive, manifest, old = setup(self)
        old.autosave("e1", "v1", [])
        new = Diary(drive, manifest, "s2")
        drive.inject(Fault("create", "before", "hook", match=is_global_slot(None),
                           hook=lambda: old.autosave("e1", "v2", [])))
        new.acquire("e1")
        self.assertEqual(new.save("e1", "op_new").status, "COMMITTED")
        state, _ = new.load()
        self.assertEqual(new.revision_text(state, "e1"), "v2")

    def test_stale_slot_stays_stale_after_a_later_takeover(self):
        """A slot of an old epoch after a newer marker (e.g. a client without the check) is never current,
        also after the cursor moved past the marker and after one more takeover."""
        drive, manifest, a = setup(self)
        b = Diary(drive, manifest, "s2")
        a.autosave("e1", "a1", [])
        b.acquire("e1")
        dchain = a.draft_chain("e1")
        state, _ = a.load()
        c = state["entries"]["e1"]["draftCursor"]
        _, head = dchain.walk(c["slot"], c["seq"], c["prev"])
        dchain.publish(dchain.prepare(head, {"text": "a-stale", "tags": [], "epoch": 1, "baseRev": None}))
        self.assertEqual(b.save("e1", "opb").status, "COMMITTED")
        state, _ = b.load()
        self.assertEqual(b.revision_text(state, "e1"), "a1", "b saved the pre-takeover draft, not the stale one")
        a.acquire("e1")  # a takes the entry back later
        state, _ = a.load()
        draft, _ = a.current_draft(state, "e1")
        self.assertIsNone(draft, "the stale slot must not come back as the current draft")


class ST06_RetryReturnsSameOutcome(unittest.TestCase):
    def test_retry_after_lost_response_and_after_next_save(self):
        drive, manifest, diary = setup(self)
        diary.autosave("e1", "v1", [])
        first = diary.save("e1", "op1")
        diary.autosave("e1", "v2", [])
        second = diary.save("e1", "op2")
        retry = Diary(drive, manifest, "s1").save("e1", "op1")
        self.assertEqual((first.status, retry.status), ("COMMITTED", "COMMITTED"))
        self.assertEqual(retry.revision_id, first.revision_id)
        self.assertNotEqual(second.revision_id, first.revision_id)
        self.assertEqual(len(save_bodies(diary)), 2, "no duplicate")
        state, _ = diary.load()
        self.assertEqual(diary.revision_text(state, "e1"), "v2", "current not moved back")


class ST06b_IdempotencyMismatch(unittest.TestCase):
    def test_same_operation_id_with_other_input_is_rejected(self):
        drive, manifest, diary = setup(self)
        diary.autosave("e1", "v1", [])
        first = diary.save("e1", "op1")
        self.assertEqual(first.status, "COMMITTED")
        diary.autosave("e1", "v2", [])
        other = sha(b"some other frozen input")
        self.assertEqual(diary.save("e1", "op1", fingerprint=other).status, "IDEMPOTENCY_MISMATCH")
        second = diary.save("e1", "op2")
        retry = Diary(drive, manifest, "s1").save("e1", "op1", fingerprint=first.fingerprint)
        self.assertEqual((retry.status, retry.revision_id), ("COMMITTED", first.revision_id))
        self.assertNotEqual(second.revision_id, first.revision_id)

    def test_concurrent_first_use_of_one_id_with_other_input_is_rejected(self):
        """Review S7 run 3 (P1): both calls pass the early check while the op does not exist yet;
        the one that loses REGISTER must compare fingerprints, not adopt the winner's outcome."""
        drive, manifest, first = setup(self)
        first.autosave("e1", "v1", [])
        second = Diary(drive, manifest, "s1")   # same session, another tab/process

        def second_saves_v2():
            second.autosave("e1", "v2", [])
            self.assertEqual(second.save("e1", "op1").status, "COMMITTED")
        drive.inject(Fault("create", "before", "hook", match=is_global_slot(None), hook=second_saves_v2))
        result = first.save("e1", "op1")
        self.assertEqual(result.status, "IDEMPOTENCY_MISMATCH")
        state, _ = first.load()
        self.assertEqual(first.revision_text(state, "e1"), "v2")
        self.assertEqual(len(save_bodies(first)), 1)

    def test_new_operation_with_stale_frozen_input_is_rejected(self):
        drive, manifest, diary = setup(self)
        diary.autosave("e1", "v1", [])
        self.assertEqual(diary.save("e1", "op1", fingerprint=sha(b"frozen elsewhere")).status,
                         "IDEMPOTENCY_MISMATCH")
        state, _ = diary.load()
        self.assertNotIn("op1", state["ops"], "nothing registered")


class ST06c_ForeignSessionCannotFailInFlightSave(unittest.TestCase):
    """Review S7 (b15cae7, P1): only the operation's session or the current owner may resume/fail
    a PREPARING operation; a call without fingerprint is a lookup and never writes."""

    def _in_flight(self):
        drive, manifest, s1 = setup(self)
        s1.autosave("e1", "v1", [])
        calls = {"n": 0}

        def save_publication(fid, name):
            if name != "commits/slot":
                return False
            calls["n"] += 1
            return calls["n"] == 2
        drive.inject(Fault("create", "before", "crash", match=save_publication))
        with self.assertRaises(Crash):
            s1.save("e1", "op1")
        fp = s1.load()[0]["ops"]["op1"]["fingerprint"]
        return drive, manifest, fp

    def test_other_session_cannot_abort_and_lookup_does_not_write(self):
        drive, manifest, fp = self._in_flight()
        other = Diary(drive, manifest, "s2")
        before = drive.calls["create"]
        self.assertEqual(other.save("e1", "op1").status, "PREPARING")
        self.assertEqual(other.save("e1", "op1", fingerprint=fp).status, "CONFLICT")
        self.assertEqual(drive.calls["create"], before, "neither the lookup nor the refusal wrote anything")
        state, _ = other.load()
        self.assertEqual(state["ops"]["op1"]["status"], "PREPARING")
        resumed = Diary(drive, manifest, "s1").save("e1", "op1", fingerprint=fp)
        self.assertEqual(resumed.status, "COMMITTED")

    def test_new_owner_may_fail_a_fenced_operation(self):
        drive, manifest, fp = self._in_flight()
        owner = Diary(drive, manifest, "s2")
        owner.acquire("e1")
        self.assertEqual(owner.save("e1", "op1", fingerprint=fp).status, "CONFLICT")
        state, _ = owner.load()
        self.assertEqual(state["ops"]["op1"]["status"], "FAILED", "fenced op released by the current owner")
        self.assertIsNone(state["entries"]["e1"]["pending"])
        owner.autosave("e1", "v2", [])
        self.assertEqual(owner.save("e1", "op2").status, "COMMITTED")


class ST12_ReadOptimisationsKeepDecisionsFresh(unittest.TestCase):
    """Read optimisations (cached Draft records, optimistic publication) must not decide on stale state."""

    def test_stale_cache_does_not_produce_a_false_conflict(self):
        drive, manifest, a = setup(self)
        a.autosave("e1", "v1", [])
        self.assertEqual(a.save("e1", "op1").status, "COMMITTED")
        b = Diary(drive, manifest, "s2")
        b.load()                                  # b caches: owner s1, rev op1
        a.autosave("e1", "v2", [])
        self.assertEqual(a.save("e1", "op2").status, "COMMITTED")
        # b's cached state is behind (rev op1); its takeover must be validated on fresh state
        self.assertEqual(b.acquire("e1"), 2)
        b.autosave("e1", "b text", [])
        self.assertEqual(b.save("e1", "opb").status, "COMMITTED")
        state, _ = b.load()
        self.assertEqual(b.revision_text(state, "e1"), "b text")
        self.assertEqual(state["ops"]["opb"]["baseRev"], "rev_op2")

    def test_cached_draft_records_do_not_hide_new_slots(self):
        drive, manifest, a = setup(self)
        other = Diary(drive, manifest, "s1")      # same session, another process
        a.autosave("e1", "from a", [])
        state, _ = a.load()
        self.assertEqual(a.current_draft(state, "e1")[0]["body"]["text"], "from a")
        other.autosave("e1", "from other", [])
        state, _ = a.load()
        self.assertEqual(a.current_draft(state, "e1")[0]["body"]["text"], "from other")
        self.assertEqual(a.save("e1", "op1").status, "COMMITTED")
        state, _ = a.load()
        self.assertEqual(a.revision_text(state, "e1"), "from other")


class ST07_RebuildFromCheckpointAndGenesis(unittest.TestCase):
    def _busy_diary(self):
        drive, manifest, diary = setup(self, checkpoint_every=5)
        for i in range(12):
            diary.autosave("e1", f"text {i}", [])
            self.assertEqual(diary.save("e1", f"op{i}").status, "COMMITTED")
        return drive, manifest

    def test_checkpoint_and_genesis_agree(self):
        drive, manifest = self._busy_diary()
        via_cp = Diary(drive, manifest, "s1").load()
        via_genesis = Diary(drive, manifest, "s1", use_checkpoints=False).load()
        self.assertEqual(via_cp, via_genesis)
        self.assertTrue(drive.list_names("checkpoint/"), "checkpoints were written")

    def test_self_consistent_forged_checkpoint_is_ignored(self):
        """Review finding: stateSha is self-declared. A forger can recompute it."""
        drive, manifest = self._busy_diary()
        newest = sorted(drive.list_names("checkpoint/"), key=lambda x: x[1])[-1][0]
        raw = json.loads(drive.read(newest))
        raw["state"]["ops"]["op0"]["status"] = "FAILED"   # nothing later in the chain rewrites op0
        raw["stateSha"] = sha(encode(raw["state"]))
        drive.tamper(newest, encode(raw))
        via_cp = Diary(drive, manifest, "s1").load()
        via_genesis = Diary(drive, manifest, "s1", use_checkpoints=False).load()
        self.assertEqual(via_cp, via_genesis)
        self.assertEqual(via_cp[0]["ops"]["op0"]["status"], "COMMITTED")

    def test_checkpoint_without_mark_is_ignored(self):
        """Crash between writing the checkpoint file and publishing its mark."""
        drive, manifest, diary = setup(self, checkpoint_every=5)
        drive.inject(Fault("create", "after", "crash", match=lambda f, n: n.startswith("checkpoint/")))
        with self.assertRaises(Crash):
            for i in range(6):
                diary.autosave("e1", f"t{i}", [])
                diary.save("e1", f"op{i}")
        drive.faults.clear()
        cp_id = drive.list_names("checkpoint/")[0][0]
        # make the unmarked file wrong but self-consistent: only the missing mark can reject it
        raw = json.loads(drive.read(cp_id))
        raw["state"]["ops"]["op0"]["status"] = "FAILED"
        raw["stateSha"] = sha(encode(raw["state"]))
        drive.tamper(cp_id, encode(raw))
        self.assertEqual(Diary(drive, manifest, "s1").load(),
                         Diary(drive, manifest, "s1", use_checkpoints=False).load())

    def test_bad_checkpoint_is_ignored(self):
        drive, manifest = self._busy_diary()
        newest = sorted(drive.list_names("checkpoint/"), key=lambda x: x[1])[-1][0]
        raw = json.loads(drive.read(newest))
        raw["state"]["entries"]["e1"]["rev"] = None  # forged, stateSha no longer matches
        drive.tamper(newest, json.dumps(raw).encode())
        via_cp = Diary(drive, manifest, "s1").load()
        via_genesis = Diary(drive, manifest, "s1", use_checkpoints=False).load()
        self.assertEqual(via_cp, via_genesis)


class ST07b_CheckpointFailureKeepsPrimaryOutcome(unittest.TestCase):
    """Review S7 (b15cae7, P2): a checkpoint is optional; its failure must not turn a committed
    publication into an error (a retried acquire would advance the epoch again)."""

    def _save_with(self, *faults):
        drive, manifest, diary = setup(self, checkpoint_every=3)   # REGISTER is publication 3
        diary.autosave("e1", "v1", [])
        for f in faults:
            drive.inject(f)
        self.assertEqual(diary.save("e1", "op1").status, "COMMITTED")
        self.assertEqual(diary.checkpoint_failures, 1)
        self.assertEqual(len(save_bodies(diary)), 1)
        with_cp, _ = Diary(drive, manifest, "s1").load()
        genesis, _ = Diary(drive, manifest, "s1", use_checkpoints=False).load()
        self.assertEqual(with_cp, genesis)
        self.assertEqual(Diary(drive, manifest, "s1").revision_text(genesis, "e1"), "v1")

    def test_checkpoint_create_fails_before(self):
        self._save_with(Fault("create", "before", "timeout", match=lambda f, n: n.startswith("checkpoint/")))

    def test_checkpoint_create_lands_response_lost(self):
        self._save_with(Fault("create", "after", "timeout", match=lambda f, n: n.startswith("checkpoint/")))

    def test_checkpoint_mark_unresolved(self):
        armed = {"on": False}
        self._save_with(
            Fault("create", "after", "hook", match=lambda f, n: n.startswith("checkpoint/"),
                  hook=lambda: armed.update(on=True)),
            Fault("create", "before", "timeout", times=4, match=lambda f, n: armed["on"] and n == "commits/slot"))

    def test_acquire_retry_does_not_advance_epoch(self):
        drive, manifest, old = setup(self, checkpoint_every=3)
        new = Diary(drive, manifest, "s2", checkpoint_every=3)
        drive.inject(Fault("create", "before", "timeout", match=lambda f, n: n.startswith("checkpoint/")))
        self.assertEqual(new.acquire("e1"), 2)        # LEASE is publication 3: its checkpoint fails
        self.assertEqual(new.checkpoint_failures, 1)
        self.assertEqual(new.acquire("e1"), 2, "a retry by the owner keeps the epoch")


class ST08_LateCleanupKeepsNewDraft(unittest.TestCase):
    def test_new_draft_survives_stale_cleanup(self):
        drive, manifest, diary = setup(self)
        diary.autosave("e1", "consumed", [])
        state0, _ = diary.load()
        old_cursor = state0["entries"]["e1"]["draftCursor"]
        self.assertEqual(diary.save("e1", "op1").status, "COMMITTED")
        # process "crashed" before cleanup; user keeps typing in a new draft
        diary.autosave("e1", "new draft", [])
        # the stale cleanup from the crashed process runs late with its old knowledge
        deleted = Diary(drive, manifest, "s1").cleanup_consumed_drafts(
            "e1", old_cursor["slot"], old_cursor["seq"], old_cursor["prev"])
        self.assertEqual(deleted, 2, "the consumed draft and the acquire marker before it")
        state, _ = diary.load()
        draft, _ = diary.current_draft(state, "e1")
        self.assertEqual(draft["body"]["text"], "new draft")
        self.assertEqual(diary.revision_text(state, "e1"), "consumed")


class ST09_ExternalChangesAndRevokedAccess(unittest.TestCase):
    def test_external_edit_of_published_slot_is_detected(self):
        drive, manifest, diary = setup(self)
        diary.autosave("e1", "x", [])
        diary.save("e1", "op1")
        first_slot = diary.chain.first_slot(manifest)
        raw = json.loads(drive.read(first_slot))
        raw["body"]["entryId"] = "forged"
        drive.tamper(first_slot, json.dumps(raw).encode())
        with self.assertRaises(CorruptChain):
            Diary(drive, manifest, "s1", use_checkpoints=False).load()

    def test_deleted_middle_slot_fails_closed(self):
        """Review finding: 404 also means deleted / no access; a cut chain must not look shorter."""
        drive, manifest, diary = setup(self)
        diary.autosave("e1", "x", [])
        diary.save("e1", "op1")
        records, _ = diary.chain.walk(diary.chain.first_slot(manifest))
        drive.delete(records[1][0])
        with self.assertRaises(CorruptChain):
            Diary(drive, manifest, "s1", use_checkpoints=False).load()

    def test_concurrent_publication_during_cold_start_is_not_corruption(self):
        """Review S7 run 3 (P2): a writer publishes between the cold walk and the slot listing."""
        drive, manifest, diary = setup(self)
        diary.autosave("e1", "x", [])
        diary.save("e1", "op1")
        cold = Diary(drive, manifest, "s1", use_checkpoints=False)
        other = Diary(drive, manifest, "s3")
        inner_list = drive.list_names
        fired = {"n": 0}

        def list_after_concurrent_create(prefix):
            if prefix == "commits/slot" and not fired["n"]:
                fired["n"] += 1
                other.create_entry("e2")
            return inner_list(prefix)
        drive.list_names = list_after_concurrent_create
        state, head = cold.load()
        self.assertEqual(fired["n"], 1)
        self.assertIn("e2", state["entries"])
        self.assertEqual(head.seq, len(inner_list("commits/slot")))

    def test_external_edit_of_revision_blob_is_detected(self):
        drive, manifest, diary = setup(self)
        diary.autosave("e1", "x", [])
        diary.save("e1", "op1")
        state, _ = diary.load()
        drive.tamper(state["entries"]["e1"]["rev"]["blob"]["id"], b'{"text":"edited outside"}')
        with self.assertRaises(CorruptChain):
            diary.revision_text(state, "e1")

    def test_revoked_access_blocks_without_damage(self):
        drive, manifest, diary = setup(self)
        diary.autosave("e1", "before revoke", [])
        before = drive.file_count()
        drive.revoked = True
        with self.assertRaises(Unavailable):
            diary.save("e1", "op1")
        self.assertEqual(drive.file_count(), before, "nothing written while revoked")
        drive.revoked = False
        self.assertEqual(diary.save("e1", "op1").status, "COMMITTED")


@unittest.skip("ST-10 needs FQ-08 destructive retention design (permanent delete); not implemented in the spike yet")
class ST10_Retention(unittest.TestCase):
    def test_deleted_bytes_do_not_return(self):
        pass


@unittest.skip("ST-11 measures the real Drive: see tests/test_drive_only.py (SPIKE_STORAGE=drive)")
class ST11_LoadAndMetrics(unittest.TestCase):
    def test_metrics(self):
        pass


if __name__ == "__main__":
    unittest.main()
