"""Checks that only make sense on the real test Drive (SPIKE_STORAGE=drive).

ST-09 with a really invalid token, read-after-create visibility, and ST-11 numbers
(latency of autosave and Save, files per Save, rate limiting, upload > 32 MiB).
Results go to tests.support.REPORT and are printed by run_st.py.
"""
import json
import os
import sys
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request

from spike.diary import Diary
from spike.storage import Unavailable
from tests.support import MODE, client, make_storage

REPORT: dict = {}


def pct(values, p):
    if not values:
        return None
    values = sorted(values)
    return round(values[min(len(values) - 1, int(len(values) * p))] * 1000)


@unittest.skipUnless(MODE == "drive", "real test Drive only")
class ST09_RealRevokedToken(unittest.TestCase):
    def test_invalid_refresh_token_blocks_without_writes(self):
        from spike.drive import DriveClient, DriveStorage
        good = make_storage(self.id())
        before = good.file_count()
        bad_client = DriveClient(os.environ["DRIVE_SPIKE_CLIENT_ID"], os.environ["DRIVE_SPIKE_CLIENT_SECRET"],
                                 "1//revoked-or-invalid")
        bad = DriveStorage(bad_client, good.inner.folder_id)
        with self.assertRaises(Unavailable):
            bad.create(good.generate_ids(1)[0], "commits/slot", b"{}")
        self.assertEqual(good.file_count(), before)
        REPORT["st09_invalid_token"] = "blocked with Unavailable, no files written"


@unittest.skipUnless(MODE == "drive", "real test Drive only")
class ReadAfterCreate(unittest.TestCase):
    def test_created_file_is_readable_immediately(self):
        storage = make_storage(self.id())
        misses = 0
        for i in range(30):
            fid = storage.generate_ids(1)[0]
            self.assertEqual(storage.create(fid, "probe", json.dumps({"i": i}).encode()), "CREATED")
            if storage.read(fid) is None:
                misses += 1
        REPORT["read_after_create_misses_of_30"] = misses
        self.assertEqual(misses, 0, "a just-created slot read as absent")


@unittest.skipUnless(MODE == "drive", "real test Drive only")
class ST11_LoadAndMetrics(unittest.TestCase):
    def test_latency_and_files_per_save(self):
        storage = make_storage(self.id())
        manifest = Diary.init(storage)
        diary = Diary(storage, manifest, "s1", checkpoint_every=50)
        diary.create_entry("e1")
        diary.acquire("e1")
        autosave, save = [], []
        n = int(os.environ.get("SPIKE_ST11_SAVES", "20"))
        creates_before = storage.calls["create"]
        for i in range(n):
            t = time.monotonic()
            diary.autosave("e1", f"synthetic text {i} " * 20, [])
            autosave.append(time.monotonic() - t)
            t = time.monotonic()
            self.assertEqual(diary.save("e1", f"op{i}").status, "COMMITTED")
            save.append(time.monotonic() - t)
        creates = storage.calls["create"] - creates_before
        t = time.monotonic()
        cold_cp = Diary(storage, manifest, "s1").load()
        cold_cp_s = time.monotonic() - t
        t = time.monotonic()
        cold_genesis = Diary(storage, manifest, "s1", use_checkpoints=False).load()
        cold_genesis_s = time.monotonic() - t
        self.assertEqual(cold_cp, cold_genesis)
        c = client()
        REPORT["st11"] = {
            "saves": n,
            "autosave_ms_p50": pct(autosave, 0.5), "autosave_ms_p95": pct(autosave, 0.95),
            "save_ms_p50": pct(save, 0.5), "save_ms_p95": pct(save, 0.95),
            "creates_per_autosave_plus_save": round(creates / n, 2),
            "global_publications": cold_genesis[1].seq,
            "cold_start_from_checkpoint_s": round(cold_cp_s, 1),
            "cold_start_from_genesis_s": round(cold_genesis_s, 1),
            "http_create_ms_p50": pct(c.metrics.get("create", []), 0.5),
            "http_read_ms_p50": pct(c.metrics.get("read", []), 0.5),
            "counters": dict(c.counters),
        }

    def test_upload_over_32_mib_resumed_after_interruption(self):
        """Resumable upload straight to Drive (bypassing Cloud Run's 32 MiB limit), interrupted
        after two chunks, resumed from the offset Drive reports, then downloaded and hash-checked."""
        import hashlib
        from spike.drive import API, UPLOAD
        storage = make_storage(self.id())
        c = client()
        size, chunk = 40 * 1024 * 1024, 8 * 1024 * 1024
        data = os.urandom(size)
        meta = json.dumps({"name": "large-synthetic.bin", "parents": [storage.inner.folder_id]}).encode()
        c.call("GET", f"{API}/about?fields=user")  # fresh token
        req = urllib.request.Request(f"{UPLOAD}?uploadType=resumable", data=meta, method="POST", headers={
            "Authorization": f"Bearer {c._token}", "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(size)})
        with urllib.request.urlopen(req, timeout=60) as r:
            session = r.headers["Location"]

        def put(start, end, total_header=None):
            body = data[start:end + 1] if total_header is None else b""
            rng = f"bytes {start}-{end}/{size}" if total_header is None else total_header
            req = urllib.request.Request(session, data=body, method="PUT", headers={"Content-Range": rng})
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    return r.status, r.headers, json.loads(r.read() or b"{}")
            except urllib.error.HTTPError as err:
                return err.code, err.headers, {}
        t = time.monotonic()
        for off in (0, chunk):                       # two chunks, then the client "goes away"
            status, _, _ = put(off, off + chunk - 1)
            self.assertEqual(status, 308)
        status, headers, _ = put(0, 0, total_header=f"bytes */{size}")   # ask Drive where to resume
        self.assertEqual(status, 308)
        resume_at = int(headers["Range"].split("-")[1]) + 1
        self.assertEqual(resume_at, 2 * chunk)
        off, body = resume_at, {}
        while off < size:
            end = min(size, off + chunk) - 1
            status, _, body = put(off, end)
            self.assertIn(status, (200, 201, 308))
            off = end + 1
        elapsed = time.monotonic() - t
        file_id = body["id"]
        resp = c.call("GET", f"{API}/files/{file_id}?alt=media")
        self.assertEqual(resp.status, 200)
        self.assertEqual(len(resp.body), size)
        self.assertEqual(hashlib.sha256(resp.body).hexdigest(), hashlib.sha256(data).hexdigest())
        REPORT["upload_40mib"] = {"seconds_incl_interruption": round(elapsed, 1), "chunk_mib": 8,
                                  "resumed_at_mib": resume_at // (1024 * 1024),
                                  "downloaded_size_and_sha256_match": True}
        storage.delete(file_id)


@unittest.skipUnless(MODE == "drive", "real test Drive only")
class ST03_RealProcessTermination(unittest.TestCase):
    """Real SIGKILL / os._exit instead of injected exceptions (review S7, point 3)."""

    def _env(self, **extra):
        env = dict(os.environ)
        env["PYTHONPATH"] = os.getcwd()
        env.update(extra)
        return env

    def test_killed_multipart_create_never_leaves_a_partial_slot(self):
        import signal
        import subprocess
        from spike.children import body_bytes
        storage = make_storage(self.id())
        c = client()
        c.call("GET", "https://www.googleapis.com/drive/v3/about?fields=user")
        size = 4 * 1024 * 1024
        outcomes = {}
        for label, kill_at, hold in (("10%", 0.1, "0"), ("50%", 0.5, "0"), ("90%", 0.9, "0"),
                                     ("all sent, before response", None, "15")):
            fid = storage.generate_ids(1)[0]
            proc = subprocess.Popen([sys.executable, "-m", "spike.children", "upload", storage.inner.folder_id,
                                     fid, str(size)], stdout=subprocess.PIPE, text=True,
                                    env=self._env(SPIKE_ACCESS_TOKEN=c._token, SPIKE_HOLD_BEFORE_RESPONSE=hold))
            for line in proc.stdout:
                if kill_at is not None and line.startswith("SENT"):
                    sent, total = map(int, line.split()[1:3])
                    if sent >= kill_at * total:
                        break
                if kill_at is None and line.startswith("ALL_SENT"):
                    time.sleep(1)
                    break
            proc.send_signal(signal.SIGKILL)
            proc.wait()
            expected = body_bytes(fid, size)
            seen = set()
            for _ in range(10):                      # watch the slot for ~20 s after the kill
                got = storage.read(fid)
                seen.add("absent" if got is None else ("complete" if got == expected else "PARTIAL"))
                time.sleep(2)
            self.assertNotIn("PARTIAL", seen, f"{label}: a partial slot became visible")
            again = storage.create(fid, "kill-probe", expected)   # retry the same bytes into the same ID
            self.assertIn(again, ("CREATED", "EXISTS"))
            self.assertEqual(storage.read(fid), expected)
            outcomes[label] = {"after_kill": sorted(seen), "retry": again}
        REPORT["st03_killed_upload"] = outcomes

    def test_terminated_save_recovers_once(self):
        import subprocess
        storage = make_storage(self.id())
        manifest = Diary.init(storage)
        diary = Diary(storage, manifest, "s1")
        outcomes = {}
        for n, point in enumerate(("after-register", "after-revision", "after-save-publish")):
            entry, op = f"e{n}", f"op{n}"
            diary.create_entry(entry)
            diary.acquire(entry)
            diary.autosave(entry, f"text {n}", [])
            proc = subprocess.run([sys.executable, "-m", "spike.children", "save", storage.inner.folder_id,
                                   manifest, entry, op, point], env=self._env(), capture_output=True, text=True,
                                  timeout=300)
            self.assertEqual(proc.returncode, 137, f"{point}: child was not terminated: {proc.stdout[-200:]}")
            recovered = Diary(storage, manifest, "s1")
            # the client kept (operationId, fingerprint); without it the call is only a status lookup
            registered = recovered.load()[0]["ops"].get(op)
            result = recovered.save(entry, op, fingerprint=registered["fingerprint"] if registered else None)
            self.assertEqual(result.status, "COMMITTED", point)
            state, _ = recovered.load()
            self.assertEqual(recovered.revision_text(state, entry), f"text {n}")
            records, _ = recovered.chain.walk(recovered.chain.first_slot(manifest))
            saves = [r for _, r, _ in records if r["body"]["kind"] == "SAVE" and r["body"]["operationId"] == op]
            self.assertEqual(len(saves), 1, point)
            outcomes[point] = "terminated (exit 137), recovered with the same operationId, one SAVE"
        REPORT["st03_terminated_save"] = outcomes


@unittest.skipUnless(MODE == "drive", "real test Drive only")
class ST13_RecoveryPrimitives(unittest.TestCase):
    """Review S7 (08 §13.2): probes of Drive behaviour the soft-stop recovery would rely on.
    They record what Drive does; the recovery design takes the outcome as evidence, so the
    probes pass whatever Drive answers, and only fail if the probe itself cannot run."""

    def _patch_trashed(self, storage, fid, value):
        from spike.drive import API
        resp = storage.inner.client.call("PATCH", f"{API}/files/{fid}?fields=id,trashed",
                                         json.dumps({"trashed": value}).encode(),
                                         {"Content-Type": "application/json"})
        self.assertEqual(resp.status, 200, f"trash={value}: HTTP {resp.status}")

    def test_recreate_same_id_after_permanent_delete(self):
        storage = make_storage(self.id())
        fid = storage.generate_ids(1)[0]
        data = json.dumps({"probe": "recreate"}).encode()
        self.assertEqual(storage.create(fid, "probe", data), "CREATED")
        storage.delete(fid)                                  # files.delete: permanent, bypasses trash
        self.assertIsNone(storage.read(fid), "permanently deleted file still readable")
        try:
            outcome = storage.create(fid, "probe", data)
        except Exception as exc:                             # noqa: BLE001 - recorded, not judged
            outcome = f"error: {exc}"
        readback = None
        if outcome == "CREATED":
            readback = storage.read(fid) == data
        REPORT["st13_recreate_after_permanent_delete"] = {"create": outcome, "same_bytes_readable": readback}

    def test_trashed_slot_visibility_and_restore(self):
        from spike.drive import API
        storage = make_storage(self.id())
        fid = storage.generate_ids(1)[0]
        data = json.dumps({"probe": "trash"}).encode()
        self.assertEqual(storage.create(fid, "probe-trash", data), "CREATED")
        self._patch_trashed(storage, fid, True)
        readable_in_trash = storage.read(fid) == data
        q = urllib.parse.quote(f"'{storage.inner.folder_id}' in parents and trashed=true and name = 'probe-trash'")
        listed = storage.inner.client.call("GET", f"{API}/files?q={q}&fields=files(id)")
        visible = listed.status == 200 and fid in [f["id"] for f in listed.json().get("files", [])]
        recreate_while_trashed = storage.create(fid, "probe-trash", data)
        self._patch_trashed(storage, fid, False)
        restored = storage.read(fid) == data
        REPORT["st13_trash"] = {"read_while_trashed_returns_bytes": readable_in_trash,
                                "listed_with_trashed_true": visible,
                                "create_same_id_while_trashed": recreate_while_trashed,
                                "untrash_restores_bytes": restored}
        self.assertTrue(restored, "untrash did not restore the file")
