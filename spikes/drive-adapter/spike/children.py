"""Child processes for real-termination tests on the test Drive (review S7, ST-03).

    python3 -m spike.children upload <folder_id> <file_id> <size_bytes>
        multipart create of <size> bytes, streamed slowly; the parent SIGKILLs it mid-transfer.
        The body is deterministic (see body_bytes) so the parent can recognise complete bytes.
    python3 -m spike.children save <folder_id> <manifest_id> <entry_id> <op_id> <crash_point>
        Diary.save that terminates with os._exit at <crash_point>:
        after-register | after-revision | after-save-publish.

Credentials come from the environment (DRIVE_SPIKE_* for save, SPIKE_ACCESS_TOKEN for upload).
"""
from __future__ import annotations

import http.client
import json
import os
import sys
import time
import uuid


def body_bytes(file_id: str, size: int) -> bytes:
    seed = json.dumps({"slot": file_id, "synthetic": True}).encode()
    filler = (b"0123456789abcdef" * (size // 16 + 1))[: max(0, size - len(seed) - 20)]
    return seed[:-1] + b',"pad":"' + filler + b'"}'


def upload(folder_id: str, file_id: str, size: int) -> None:
    token = os.environ["SPIKE_ACCESS_TOKEN"]
    boundary = "kill-" + uuid.uuid4().hex
    meta = json.dumps({"id": file_id, "name": "kill-probe", "parents": [folder_id], "mimeType": "application/json"})
    head = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
            f"--{boundary}\r\nContent-Type: application/json\r\n\r\n").encode()
    tail = f"\r\n--{boundary}--\r\n".encode()
    payload = head + body_bytes(file_id, size) + tail
    conn = http.client.HTTPSConnection("www.googleapis.com", timeout=300)
    conn.putrequest("POST", "/upload/drive/v3/files?uploadType=multipart&fields=id")
    conn.putheader("Authorization", f"Bearer {token}")
    conn.putheader("Content-Type", f"multipart/related; boundary={boundary}")
    conn.putheader("Content-Length", str(len(payload)))
    conn.endheaders()
    step = 256 * 1024
    for i in range(0, len(payload), step):
        conn.send(payload[i:i + step])
        print(f"SENT {min(len(payload), i + step)} {len(payload)}", flush=True)
        time.sleep(0.05)
    print("ALL_SENT", flush=True)
    time.sleep(float(os.environ.get("SPIKE_HOLD_BEFORE_RESPONSE", "0")))
    resp = conn.getresponse()
    print(f"STATUS {resp.status}", flush=True)


def save(folder_id: str, manifest_id: str, entry_id: str, op_id: str, crash_point: str) -> None:
    from .diary import Diary
    from .drive import DriveClient, DriveStorage
    from .faulty import Fault, FaultyStorage

    storage = FaultyStorage(DriveStorage(DriveClient.from_env(), folder_id))
    die = lambda: os._exit(137)  # noqa: E731  real termination: no cleanup, no exception handlers
    globals_seen = {"n": 0}

    def nth_global(n):
        def match(fid, name):
            if name != "commits/slot":
                return False
            globals_seen["n"] += 1
            return globals_seen["n"] == n
        return match
    if crash_point == "after-register":
        storage.inject(Fault("create", "after", "hook", match=nth_global(1), hook=die))
    elif crash_point == "after-revision":
        storage.inject(Fault("create", "after", "hook", match=lambda f, n: n == "revision", hook=die))
    elif crash_point == "after-save-publish":
        storage.inject(Fault("create", "after", "hook", match=nth_global(2), hook=die))
    else:
        raise SystemExit(f"unknown crash point {crash_point}")
    result = Diary(storage, manifest_id, "s1").save(entry_id, op_id)
    print(f"NOT_KILLED {result.status}", flush=True)


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    if cmd == "upload":
        upload(args[0], args[1], int(args[2]))
    elif cmd == "save":
        save(*args)
    else:
        raise SystemExit(f"unknown command {cmd}")
