#!/usr/bin/env python3
"""Task registrar tests: no network, no token, no real user data."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("register_task.py")
SPEC = importlib.util.spec_from_file_location("register_task", SCRIPT)
REG = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(REG)


class RegistrarTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        base = self.root / REG.TASKS_ROOT
        (base / "active").mkdir(parents=True)
        (base / "completed" / "TASK-0001_initial").mkdir(parents=True)
        (base / "registry.json").write_text(json.dumps({"schema_version": 1, "requests": [
            {"request_key":"bootstrap-pr-13","id":"TASK-0002","slug":"review-file-format-save",
             "title":"Existing Claude task","requester":"Claude","source":"PR #13",
             "status":"reserved-in-open-pr"}
        ]}), encoding="utf-8")

    def call(self, key="request-abc", title="New task", slug="agent-team-mvp",
             requester="test-agent", source=""):
        return REG.allocate(self.root, key, slug, title, requester, source,
                            timestamp="2026-11-16T00:00:00+01:00")

    def test_skips_reserved_pr_id(self):
        task_id, created = self.call()
        self.assertEqual((task_id, created), ("TASK-0003", True))
        path = self.root / REG.TASKS_ROOT / "active" / "TASK-0003_agent-team-mvp" / "task.md"
        text = path.read_text(encoding="utf-8")
        self.assertIn("**Status:** draft", text)
        self.assertIn("**Created:** `2026-11-16T00:00:00+01:00`", text)
        self.assertIn("Создание этой записи", text)
        REG.validate(self.root)

    def test_retry_is_idempotent(self):
        self.call()
        self.assertEqual(self.call(), ("TASK-0003", False))
        self.assertEqual(len(REG.load_registry(self.root)["requests"]), 2)

    def test_duplicate_request_key_changed_content_rejected(self):
        self.call()
        with self.assertRaises(REG.RegistrationError):
            self.call(title="Different title")

    def test_duplicate_request_key_other_requester_rejected(self):
        self.call()
        with self.assertRaisesRegex(REG.RegistrationError, "requester"):
            self.call(requester="someone-else")

    def test_duplicate_request_key_other_source_rejected(self):
        self.call(source="https://example.invalid/discussion/1")
        with self.assertRaisesRegex(REG.RegistrationError, "source"):
            self.call(source="https://example.invalid/discussion/2")

    def test_retry_with_identical_fields_is_idempotent(self):
        first = self.call(requester="Claude", source="https://example.invalid/d/1")
        again = self.call(requester="Claude", source="https://example.invalid/d/1")
        self.assertEqual((first[0], again), (first[0], (first[0], False)))
        record = REG.load_registry(self.root)["requests"][-1]
        self.assertEqual((record["requester"], record["source"]), ("Claude", "https://example.invalid/d/1"))

    def test_registry_record_without_requester_rejected(self):
        path = self.root / REG.REGISTRY
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["requests"][0]["requester"]
        path.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(REG.RegistrationError):
            REG.validate(self.root)

    def test_new_task_after_commit_uses_next(self):
        self.call()
        self.assertEqual(self.call(key="request-def"), ("TASK-0004", True))

    def test_existing_folder_duplicate_id_rejected(self):
        (self.root / REG.TASKS_ROOT / "active" / "TASK-0001_duplicate").mkdir()
        with self.assertRaises(REG.RegistrationError):
            REG.validate(self.root)

    def test_registry_slug_conflict_rejected(self):
        (self.root / REG.TASKS_ROOT / "active" / "TASK-0002_wrong-slug").mkdir()
        with self.assertRaises(REG.RegistrationError):
            REG.validate(self.root)

    def test_invalid_slug_and_key_rejected(self):
        with self.assertRaises(REG.RegistrationError):
            self.call(slug="../escape")
        with self.assertRaises(REG.RegistrationError):
            self.call(key="bad key")

    def test_invalid_title_rejected(self):
        with self.assertRaises(REG.RegistrationError):
            self.call(title="multi\nline")
            
    def test_new_task_refuses_to_auto_start(self):
        self.call()
        task = self.root / REG.TASKS_ROOT / "active" / "TASK-0003_agent-team-mvp" / "task.md"
        self.assertIn("**Status:** draft", task.read_text())


GIT_ENV = {"GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid",
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"}

WORKER = """
import importlib.util, json, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("register_task", sys.argv[1])
reg = importlib.util.module_from_spec(spec); spec.loader.exec_module(reg)
out = []
for key in sys.argv[3:]:
    task_id, created, used = reg.register_with_retries(
        Path(sys.argv[2]), key, "parallel-" + key.lower().replace("_", "-"), "Parallel " + key,
        "worker", attempts=25, backoff=0.2)
    out.append([key, task_id, created, used])
print(json.dumps(out))
"""


class GitRaceTest(unittest.TestCase):
    """Гонка и повторы на настоящем git: локальный bare-remote и клоны, без сети."""

    def setUp(self):
        self._env = dict(os.environ)
        os.environ.update(GIT_ENV)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(self._env)))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.origin = self.tmp / "origin.git"
        self.git(self.tmp, "init", "--quiet", "--bare", str(self.origin))
        seed = self.tmp / "seed"
        self.git(self.tmp, "init", "--quiet", str(seed))
        base = seed / REG.TASKS_ROOT
        (base / "active").mkdir(parents=True)
        (base / "completed" / "TASK-0001_initial").mkdir(parents=True)
        (base / "completed" / "TASK-0001_initial" / "task.md").write_text("# TASK-0001\n", encoding="utf-8")
        (base / "registry.json").write_text(json.dumps({"schema_version": 1, "requests": [
            {"request_key": "bootstrap-pr-13", "id": "TASK-0002", "slug": "review-file-format-save",
             "title": "Existing", "requester": "Claude", "source": "PR #13", "status": "reserved-in-open-pr"},
            {"request_key": "bootstrap-task-0003", "id": "TASK-0003", "slug": "agent-team-orchestration-mvp",
             "title": "Registrar", "requester": "ChatGPT", "source": "", "status": "bootstrap-in-pr"}]},
            indent=2) + "\n", encoding="utf-8")
        self.git(seed, "add", "-A")
        self.git(seed, "commit", "--quiet", "-m", "seed")
        self.git(seed, "push", "--quiet", str(self.origin), "HEAD:refs/heads/master")
        self.git(self.origin, "symbolic-ref", "HEAD", "refs/heads/master")

    @staticmethod
    def git(cwd, *args):
        return subprocess.run(["git", *args], cwd=cwd, check=True, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

    def clone(self, name):
        path = self.tmp / name
        self.git(self.tmp, "clone", "--quiet", str(self.origin), str(path))
        return path

    def origin_registry(self):
        check = self.clone(f"check-{len(list(self.tmp.iterdir()))}")
        REG.validate(check)
        return REG.load_registry(check)["requests"]

    def test_competing_push_forces_retry_and_next_id(self):
        a, b = self.clone("a"), self.clone("b")
        calls = []

        def competitor(attempt):
            calls.append(attempt)
            if attempt == 1:  # пока B готовит push, A успевает зарегистрировать свою заявку
                self.assertEqual(REG.register_with_retries(a, "req-a", "task-a", "A", "agent-a",
                                                           backoff=0)[:2], ("TASK-0004", True))

        task_id, created, used = REG.register_with_retries(
            b, "req-b", "task-b", "B", "agent-b", backoff=0, before_push=competitor)
        self.assertEqual((task_id, created, used, calls), ("TASK-0005", True, 2, [1, 2]))
        ids = [r["id"] for r in self.origin_registry()]
        self.assertEqual(ids, ["TASK-0002", "TASK-0003", "TASK-0004", "TASK-0005"])

    def test_lost_response_retry_returns_same_id_without_commit(self):
        a = self.clone("a")
        first = REG.register_with_retries(a, "req-x", "task-x", "X", "agent", backoff=0)
        head = self.git(self.origin, "rev-parse", "master")
        again = REG.register_with_retries(self.clone("a2"), "req-x", "task-x", "X", "agent", backoff=0)
        self.assertEqual((first[:2], again[:2]), (("TASK-0004", True), ("TASK-0004", False)))
        self.assertEqual(self.git(self.origin, "rev-parse", "master"), head)

    def test_retry_exhaustion_fails_safely(self):
        hook = self.origin / "hooks" / "pre-receive"
        hook.write_text("#!/bin/sh\necho rejected-by-test-hook >&2\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        head = self.git(self.origin, "rev-parse", "master")
        pushes = []
        with self.assertRaisesRegex(REG.RegistrationError, "after 3 attempts.*nothing registered"):
            REG.register_with_retries(self.clone("a"), "req-y", "task-y", "Y", "agent",
                                      attempts=3, backoff=0, before_push=pushes.append)
        self.assertEqual(pushes, [1, 2, 3])
        self.assertEqual(self.git(self.origin, "rev-parse", "master"), head)

    def run_workers(self, keys_per_worker):
        procs = []
        for n, keys in enumerate(keys_per_worker):
            procs.append(subprocess.Popen(
                [sys.executable, "-c", WORKER, str(Path(REG.__file__)), str(self.clone(f"w{n}")), *keys],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True))
        results = []
        for p in procs:
            out, err = p.communicate(timeout=180)
            self.assertEqual(p.returncode, 0, err)
            results += json.loads(out)
        return results

    def test_parallel_processes_get_unique_sequential_ids(self):
        results = self.run_workers([["req_p1_a", "req_p1_b"], ["req_p2_a", "req_p2_b"], ["req_p3_a", "req_p3_b"]])
        ids = sorted(r[1] for r in results)
        self.assertTrue(all(r[2] for r in results))
        self.assertEqual(ids, [f"TASK-{n:04d}" for n in range(4, 10)])
        registry = self.origin_registry()
        self.assertEqual(len({r["id"] for r in registry}), len(registry))
        self.assertEqual(len(registry), 8)

    def test_parallel_same_request_key_creates_one_task(self):
        results = self.run_workers([["req_same_key"], ["req_same_key"]])
        self.assertEqual({r[1] for r in results}, {"TASK-0004"})
        # Обычно второй получает created=False. Если оба подготовили commit в одну секунду,
        # commit'ы байт-в-байт совпадают, и второй push видит «уже есть» — тоже успех.
        # Инвариант не в флаге, а в результате: одна запись и один номер.
        self.assertIn(True, [r[2] for r in results])
        self.assertEqual(len(self.origin_registry()), 3)
        self.assertEqual(int(self.git(self.origin, "rev-list", "--count", "master")), 2)


if __name__ == "__main__":
    unittest.main()
