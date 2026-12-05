"""Google Drive v3 implementation of the Storage primitive (scope drive.file).

create: multipart upload with a pre-generated ID (08 §2.1). 200 -> CREATED,
409 -> EXISTS. Timeouts, 5xx and network errors -> Unavailable (outcome unknown).
Rate-limit answers (429, 403 rate*) are rejected requests, so they are retried
here with backoff. read: 404 -> None (positively absent), errors -> Unavailable.
Tokens and secrets are never logged.
"""
from __future__ import annotations

import json
import os
import random
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from .storage import Storage, Unavailable

API = "https://www.googleapis.com/drive/v3"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
TOKEN_URL = "https://oauth2.googleapis.com/token"
FOLDER = "application/vnd.google-apps.folder"


class Response:
    def __init__(self, status: int, body: bytes):
        self.status, self.body = status, body

    def json(self):
        try:
            return json.loads(self.body or b"{}")
        except ValueError:
            return {}

    def reason(self) -> str:
        err = self.json().get("error")
        if isinstance(err, dict):
            errors = err.get("errors") or [{}]
            return str(errors[0].get("reason") or err.get("status") or err.get("message", ""))
        return str(err or "")


class DriveClient:
    """OAuth refresh + raw HTTP with metrics. Shared by all storages of one run."""

    def __init__(self, client_id: str, client_secret: str, refresh_token: str, timeout: float = 60):
        self._creds = (client_id, client_secret, refresh_token)
        self._token: str | None = None
        self._lock = threading.Lock()
        self.timeout = timeout
        self.metrics: dict[str, list[float]] = {}
        self.counters: dict[str, int] = {}

    @classmethod
    def from_env(cls) -> "DriveClient":
        return cls(os.environ["DRIVE_SPIKE_CLIENT_ID"], os.environ["DRIVE_SPIKE_CLIENT_SECRET"],
                   os.environ["DRIVE_SPIKE_REFRESH_TOKEN"])

    def count(self, key: str) -> None:
        with self._lock:
            self.counters[key] = self.counters.get(key, 0) + 1

    def _refresh(self) -> str:
        cid, secret, refresh = self._creds
        form = urllib.parse.urlencode({"client_id": cid, "client_secret": secret, "refresh_token": refresh,
                                       "grant_type": "refresh_token"}).encode()
        resp = self._send("POST", TOKEN_URL, form, {"Content-Type": "application/x-www-form-urlencoded"}, auth=False)
        if resp.status != 200:
            raise Unavailable(f"token refresh failed: HTTP {resp.status} {resp.json().get('error')}")
        with self._lock:
            self._token = resp.json()["access_token"]
        return self._token

    def _send(self, method, url, body=None, headers=None, auth=True, metric=None) -> Response:
        req = urllib.request.Request(url, data=body, method=method, headers=dict(headers or {}))
        if auth:
            req.add_header("Authorization", f"Bearer {self._token}")
        start = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                resp = Response(r.status, r.read())
        except urllib.error.HTTPError as err:
            resp = Response(err.code, err.read())
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, OSError) as exc:
            self.count("network_error")
            raise Unavailable(f"{method} network error: {type(exc).__name__}") from exc
        finally:
            if metric:
                with self._lock:
                    self.metrics.setdefault(metric, []).append(time.monotonic() - start)
        return resp

    def call(self, method, url, body=None, headers=None, metric=None, rate_retries=6) -> Response:
        if self._token is None:
            self._refresh()
        refreshed = False
        for attempt in range(rate_retries + 1):
            resp = self._send(method, url, body, headers, metric=metric)
            if resp.status == 401 and not refreshed:
                self._refresh()
                refreshed = True
                continue
            rate_limited = resp.status == 429 or (resp.status == 403 and "rate" in resp.reason().lower())
            if rate_limited and attempt < rate_retries:
                self.count("rate_limited")
                time.sleep(min(32, 2 ** attempt) + random.random())
                continue
            return resp
        return resp


class DriveStorage(Storage):
    """Storage inside one Drive folder. Only files this app created are visible (drive.file)."""

    def __init__(self, client: DriveClient, folder_id: str, id_pool: int = 50):
        self.client = client
        self.folder_id = folder_id
        self._pool: list[str] = []
        self._pool_size = id_pool
        self._lock = threading.Lock()

    # --- folders -------------------------------------------------------------
    @staticmethod
    def ensure_folder(client: DriveClient, name: str, parent: str | None = None) -> str:
        parts = [f"name='{name}'", f"mimeType='{FOLDER}'", "trashed=false"]
        if parent:
            parts.append(f"'{parent}' in parents")
        q = urllib.parse.quote(" and ".join(parts))
        resp = client.call("GET", f"{API}/files?q={q}&fields=files(id)")
        if resp.status != 200:
            raise Unavailable(f"list folder: HTTP {resp.status}")
        found = resp.json().get("files", [])
        if found:
            return found[0]["id"]
        meta = {"name": name, "mimeType": FOLDER}
        if parent:
            meta["parents"] = [parent]
        resp = client.call("POST", f"{API}/files?fields=id", json.dumps(meta).encode(),
                           {"Content-Type": "application/json"})
        if resp.status != 200:
            raise Unavailable(f"create folder: HTTP {resp.status}")
        return resp.json()["id"]

    # --- Storage -----------------------------------------------------------------
    def generate_ids(self, count: int) -> list[str]:
        with self._lock:
            while len(self._pool) < count:
                n = max(count - len(self._pool), self._pool_size)
                resp = self.client.call("GET", f"{API}/files/generateIds?count={n}&space=drive&type=files",
                                        metric="generateIds")
                if resp.status != 200:
                    raise Unavailable(f"generateIds: HTTP {resp.status}")
                self._pool.extend(resp.json()["ids"])
            ids, self._pool = self._pool[:count], self._pool[count:]
            return ids

    def create(self, file_id: str, name: str, data: bytes) -> str:
        boundary = "spike-" + uuid.uuid4().hex
        meta = json.dumps({"id": file_id, "name": name, "parents": [self.folder_id], "mimeType": "application/json"})
        body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
                f"--{boundary}\r\nContent-Type: application/json\r\n\r\n").encode() + data + \
               f"\r\n--{boundary}--\r\n".encode()
        resp = self.client.call("POST", f"{UPLOAD}?uploadType=multipart&fields=id", body,
                                {"Content-Type": f"multipart/related; boundary={boundary}"}, metric="create")
        if resp.status == 200:
            self.client.count("create_created")
            return "CREATED"
        if resp.status == 409:
            self.client.count("create_exists")
            return "EXISTS"
        self.client.count(f"create_http_{resp.status}")
        if resp.status >= 500 or resp.status in (408, 429) or resp.status == 403:
            raise Unavailable(f"create: HTTP {resp.status} {resp.reason()}")
        raise RuntimeError(f"create: unexpected HTTP {resp.status} {resp.reason()}")

    def read(self, file_id: str) -> bytes | None:
        resp = self.client.call("GET", f"{API}/files/{file_id}?alt=media", metric="read")
        if resp.status == 200:
            return resp.body
        if resp.status == 404:
            return None
        self.client.count(f"read_http_{resp.status}")
        raise Unavailable(f"read: HTTP {resp.status} {resp.reason()}")

    def delete(self, file_id: str) -> None:
        resp = self.client.call("DELETE", f"{API}/files/{file_id}", metric="delete")
        if resp.status not in (200, 204, 404):
            raise Unavailable(f"delete: HTTP {resp.status} {resp.reason()}")

    def list_names(self, prefix: str) -> list[tuple[str, str]]:
        out, token = [], ""
        q = urllib.parse.quote(f"'{self.folder_id}' in parents and trashed=false and name contains '{prefix}'")
        while True:
            url = f"{API}/files?q={q}&fields=nextPageToken,files(id,name)&pageSize=1000"
            if token:
                url += f"&pageToken={urllib.parse.quote(token)}"
            resp = self.client.call("GET", url, metric="list")
            if resp.status != 200:
                raise Unavailable(f"list: HTTP {resp.status} {resp.reason()}")
            data = resp.json()
            out += [(f["id"], f["name"]) for f in data.get("files", []) if f["name"].startswith(prefix)]
            token = data.get("nextPageToken", "")
            if not token:
                return sorted(out)

    # --- test helpers ----------------------------------------------------------------
    def tamper(self, file_id: str, data: bytes) -> None:
        """External writer: overwrite content (Drive allows updates; create-once does not prevent them)."""
        resp = self.client.call("PATCH", f"{UPLOAD}/{file_id}?uploadType=media", data,
                                {"Content-Type": "application/json"})
        if resp.status != 200:
            raise RuntimeError(f"tamper: HTTP {resp.status}")

    def file_count(self) -> int:
        out, token = 0, ""
        q = urllib.parse.quote(f"'{self.folder_id}' in parents and trashed=false")
        while True:
            url = f"{API}/files?q={q}&fields=nextPageToken,files(id)&pageSize=1000"
            if token:
                url += f"&pageToken={urllib.parse.quote(token)}"
            data = self.client.call("GET", url).json()
            out += len(data.get("files", []))
            token = data.get("nextPageToken", "")
            if not token:
                return out
