"""Checks that only make sense on the real test Drive (SPIKE_STORAGE=drive).

ST-09 with a really invalid token, read-after-create visibility, and ST-11 numbers
(latency of autosave and Save, files per Save, rate limiting, upload > 32 MiB).
Results go to tests.support.REPORT and are printed by run_st.py.
"""
import json
import os
import time
import unittest
import urllib.error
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

    def test_upload_over_32_mib_directly_to_drive(self):
        """Resumable upload straight to Drive, bypassing Cloud Run's 32 MiB request limit."""
        from spike.drive import UPLOAD
        storage = make_storage(self.id())
        c = client()
        size = 40 * 1024 * 1024
        meta = json.dumps({"name": "large-synthetic.bin", "parents": [storage.inner.folder_id]}).encode()
        c.call("GET", "https://www.googleapis.com/drive/v3/about?fields=user")  # make sure the token is fresh
        req = urllib.request.Request(f"{UPLOAD}?uploadType=resumable", data=meta, method="POST", headers={
            "Authorization": f"Bearer {c._token}", "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(size)})
        with urllib.request.urlopen(req, timeout=60) as r:
            session = r.headers["Location"]
        chunk = 8 * 1024 * 1024
        data = os.urandom(size)
        t = time.monotonic()
        offset, status = 0, None
        while offset < size:
            part = data[offset:offset + chunk]
            end = offset + len(part) - 1
            req = urllib.request.Request(session, data=part, method="PUT", headers={
                "Content-Range": f"bytes {offset}-{end}/{size}"})
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    status = r.status
                    body = json.loads(r.read() or b"{}")
            except urllib.error.HTTPError as err:
                status = err.code
                body = {}
                if err.code != 308:
                    raise
            offset = end + 1
        elapsed = time.monotonic() - t
        self.assertIn(status, (200, 201))
        file_id = body.get("id")
        REPORT["upload_40mib"] = {"seconds": round(elapsed, 1), "chunk_mib": 8, "status": status}
        if file_id:
            storage.delete(file_id)

