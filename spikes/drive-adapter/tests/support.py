"""Storage factory for the ST scenarios: fake (default) or the real test Drive.

SPIKE_STORAGE=drive runs every scenario in its own subfolder of
ai-diary-drive-spike/runs/<run>/ on the test Drive (scope drive.file).
"""
import os
import time

from spike.fake_drive import FakeDrive
from spike.faulty import FaultyStorage

MODE = os.environ.get("SPIKE_STORAGE", "fake")
_client = None
_run_folder = None
RUN_ID = os.environ.get("SPIKE_RUN_ID") or time.strftime("run_%Y%m%dT%H%M%SZ", time.gmtime())


def client():
    global _client, _run_folder
    from spike.drive import DriveClient, DriveStorage
    if _client is None:
        _client = DriveClient.from_env()
        root = DriveStorage.ensure_folder(_client, "ai-diary-drive-spike")
        runs = DriveStorage.ensure_folder(_client, "runs", root)
        _run_folder = DriveStorage.ensure_folder(_client, RUN_ID, runs)
    return _client


def make_storage(test_id: str) -> FaultyStorage:
    if MODE == "fake":
        return FaultyStorage(FakeDrive())
    from spike.drive import DriveStorage
    c = client()
    folder = DriveStorage.ensure_folder(c, test_id.split(".")[-2] + "." + test_id.split(".")[-1], _run_folder)
    return FaultyStorage(DriveStorage(c, folder))


def st01_rounds() -> int:
    return int(os.environ.get("SPIKE_ST01_ROUNDS", "1000" if MODE == "fake" else "100"))


def st01_writers() -> int:
    return int(os.environ.get("SPIKE_ST01_WRITERS", "8" if MODE == "fake" else "4"))
