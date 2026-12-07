"""TASK-0005 smoke check: OAuth refresh, spike root folder, create-once by pre-generated ID.

Synthetic data only. Scope drive.file: the token sees only files this app created.
Never prints tokens or secrets.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

ROOT_NAME = "ai-diary-drive-spike"
API = "https://www.googleapis.com/drive/v3"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&fields=id,name,md5Checksum"


def http(method, url, token=None, body=None, headers=None):
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as err:
        raw = err.read()
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = {"raw": raw[:300].decode("utf-8", "replace")}
        return err.code, payload


def access_token():
    form = urllib.parse.urlencode({
        "client_id": os.environ["DRIVE_SPIKE_CLIENT_ID"],
        "client_secret": os.environ["DRIVE_SPIKE_CLIENT_SECRET"],
        "refresh_token": os.environ["DRIVE_SPIKE_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }).encode()
    status, data = http("POST", "https://oauth2.googleapis.com/token", body=form,
                        headers={"Content-Type": "application/x-www-form-urlencoded"})
    if status != 200:
        sys.exit(f"FAIL token refresh: HTTP {status} {data.get('error')} {data.get('error_description', '')}")
    print(f"OK token refresh, scope={data.get('scope')}")
    return data["access_token"]


def root_folder(token):
    q = urllib.parse.quote(f"name='{ROOT_NAME}' and mimeType='application/vnd.google-apps.folder' and trashed=false")
    status, data = http("GET", f"{API}/files?q={q}&fields=files(id,name)", token)
    if status != 200:
        sys.exit(f"FAIL list folders: HTTP {status} {data}")
    if data.get("files"):
        print(f"OK spike root folder exists ({len(data['files'])} found)")
        return data["files"][0]["id"]
    body = json.dumps({"name": ROOT_NAME, "mimeType": "application/vnd.google-apps.folder"}).encode()
    status, data = http("POST", f"{API}/files?fields=id", token, body, {"Content-Type": "application/json"})
    if status != 200:
        sys.exit(f"FAIL create folder: HTTP {status} {data}")
    print("OK spike root folder created")
    return data["id"]


def multipart_create(token, file_id, parent, name, content):
    boundary = "spike-" + uuid.uuid4().hex
    meta = json.dumps({"id": file_id, "name": name, "parents": [parent], "mimeType": "application/json"})
    body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
            f"--{boundary}\r\nContent-Type: application/json\r\n\r\n").encode() + content + f"\r\n--{boundary}--\r\n".encode()
    return http("POST", UPLOAD, token, body, {"Content-Type": f"multipart/related; boundary={boundary}"})


def main():
    token = access_token()
    parent = root_folder(token)
    status, data = http("GET", f"{API}/files/generateIds?count=1&space=drive&type=files", token)
    if status != 200:
        sys.exit(f"FAIL generateIds: HTTP {status} {data}")
    slot = data["ids"][0]
    print("OK generateIds")
    first = json.dumps({"smoke": "first-writer", "synthetic": True}).encode()
    second = json.dumps({"smoke": "second-writer", "synthetic": True}).encode()
    s1, d1 = multipart_create(token, slot, parent, "smoke-slot.json", first)
    print(f"first create: HTTP {s1}")
    s2, d2 = multipart_create(token, slot, parent, "smoke-slot.json", second)
    print(f"second create with same ID: HTTP {s2} {d2.get('error', {}).get('message', '') if isinstance(d2.get('error'), dict) else ''}")
    s3, d3 = http("GET", f"{API}/files/{slot}?alt=media", token)
    print(f"read back: HTTP {s3} content={d3}")
    ok = s1 == 200 and s2 == 409 and s3 == 200 and d3.get("smoke") == "first-writer"
    print("RESULT:", "OK create-once holds for a sequential retry" if ok else "UNEXPECTED — see lines above")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
