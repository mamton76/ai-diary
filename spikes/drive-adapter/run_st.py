"""Run the ST scenarios and print a report (no secrets in output).

    SPIKE_STORAGE=fake|drive python3 run_st.py [report.md]
    SPIKE_ONLY=ST05b,ST06b,ST09   run only these scenario classes (prefix of the class name + "_")
"""
import json
import os
import sys
import time
import unittest

from tests import support


class Collect(unittest.TextTestResult):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.rows, self._t = [], {}

    def startTest(self, test):
        self._t[test.id()] = time.monotonic()
        super().startTest(test)

    def _row(self, test, status, detail=""):
        dur = time.monotonic() - self._t.get(test.id(), time.monotonic())
        self.rows.append((test.id().replace("tests.", ""), status, round(dur, 1), detail.strip().splitlines()[-1:] or [""]))

    def addSuccess(self, test):
        super().addSuccess(test); self._row(test, "PASS")

    def addFailure(self, test, err):
        super().addFailure(test, err); self._row(test, "FAIL", self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err); self._row(test, "ERROR", self._exc_info_to_string(err, test))

    def addSkip(self, test, reason):
        super().addSkip(test, reason); self._row(test, "SKIP", reason)


def _flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _flatten(item)
        else:
            yield item


def main():
    suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
    only = [x.strip() for x in os.environ.get("SPIKE_ONLY", "").split(",") if x.strip()]
    if only:
        tests = list(_flatten(suite))
        # every selector must match: a typo must not turn into a green run without the requested checks
        unknown = [p for p in only if not any(type(t).__name__.startswith(f"{p}_") for t in tests)]
        if unknown:
            print(f"SPIKE_ONLY: no scenario matches {unknown}", file=sys.stderr)
            sys.exit(2)
        suite = unittest.TestSuite(t for t in tests if any(type(t).__name__.startswith(f"{p}_") for p in only))
    runner = unittest.TextTestRunner(resultclass=Collect, verbosity=1)
    started = time.time()
    result = runner.run(suite)
    from tests.test_drive_only import REPORT
    request = {}
    try:
        request = json.load(open("RUN_REQUEST.json"))
    except (OSError, ValueError):
        pass
    lines = [f"# ST report — storage={support.MODE}, run={support.RUN_ID}", "",
             f"Code SHA: `{os.environ.get('GITHUB_SHA', 'local')}`; workflow run: "
             f"`{os.environ.get('GITHUB_RUN_ID', '-')}`; run request: `{json.dumps(request, ensure_ascii=False)}`", "",
             f"Started {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(started))}, "
             f"{round(time.time() - started)} s, ST-01 rounds={support.st01_rounds()} writers={support.st01_writers()}, "
             f"only={','.join(only) or 'all'}", "",
             "| Test | Result | s | Detail |", "|---|---|---|---|"]
    for name, status, dur, detail in sorted(result.rows):
        lines.append(f"| {name} | {status} | {dur} | {detail[0][:160].replace('|', '/')} |")
    lines += ["", "## Metrics", "", "```json", json.dumps(REPORT, indent=2, ensure_ascii=False), "```"]
    if support.MODE == "drive" and support._client is not None:
        lines += ["", "## HTTP counters", "", "```json", json.dumps(support._client.counters, indent=2), "```"]
    text = "\n".join(lines)
    print("\n===== REPORT =====\n" + text + "\n===== END REPORT =====")
    if len(sys.argv) > 1:
        open(sys.argv[1], "w").write(text + "\n")
    sys.exit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
