#!/usr/bin/env python3
"""Runs a Python project's unittest suite and writes a JUnit XML report, with the standard library only, so the
gate's test check (E1) has evidence for a Python service without installing a test reporter.

usage: python3 junit_unittest.py --repo . [--start .] [--pattern "test_*.py"] [--out build/test-results/unittest]

It runs the project's own tests (the build and test command the user confirmed), in a child interpreter with the
repository as the working folder, exactly as `python3 -m unittest discover -s <start> -p <pattern> -t <repo>` would.
Writes <out>/TEST-unittest.xml (one testcase per test: passed, failed, errored or skipped, with the message) and
exits with the suite's own result: 0 when every test passed or was skipped, 1 otherwise.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile

RUNNER = r'''
import sys
# This script lives alone in a private folder; nothing beside it is ever imported (security audit M4).
del sys.path[0]
import time, unittest
from xml.sax.saxutils import escape, quoteattr

start, pattern, top, out = sys.argv[1:5]
suite = unittest.defaultTestLoader.discover(start, pattern=pattern, top_level_dir=top)
cases = []


class Result(unittest.TextTestResult):
    def startTest(self, test):
        self._t = time.time()
        super().startTest(test)

    def _add(self, test, status, detail="", sub=""):
        cid = test.id()
        cls, _, name = cid.rpartition(".")
        name = name + (" " + sub if sub else "")
        cases.append((cls, name, time.time() - getattr(self, "_t", time.time()), status, detail))

    def addSuccess(self, test):
        super().addSuccess(test); self._add(test, "pass")

    def addFailure(self, test, err):
        super().addFailure(test, err); self._add(test, "failure", self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err); self._add(test, "error", self._exc_info_to_string(err, test))

    def addSkip(self, test, reason):
        super().addSkip(test, reason); self._add(test, "skipped", reason)

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err); self._add(test, "pass")

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test); self._add(test, "failure", "unexpected success")

    def addSubTest(self, test, subtest, err):
        # A failing subTest never reaches addFailure; without this the report said 0 failures (code audit H5).
        super().addSubTest(test, subtest, err)
        if err is not None:
            status = "failure" if issubclass(err[0], test.failureException) else "error"
            self._add(test, status, self._exc_info_to_string(err, test), subtest._subDescription())


result = unittest.TextTestRunner(resultclass=Result, verbosity=1).run(suite)
if not result.wasSuccessful() and not any(c[3] in ("failure", "error") for c in cases):
    # The run failed but no case says so: the report must not read as a pass.
    cases.append(("unittest", "run", 0.0, "error", "the run failed, but no test was recorded as failing"))
fails = sum(1 for c in cases if c[3] == "failure")
errors = sum(1 for c in cases if c[3] == "error")
skips = sum(1 for c in cases if c[3] == "skipped")
lines = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<testsuite name="unittest" tests="%d" failures="%d" errors="%d" skipped="%d" time="%.3f">'
         % (len(cases), fails, errors, skips, sum(c[2] for c in cases))]
for cls, name, secs, status, detail in cases:
    lines.append('  <testcase classname=%s name=%s time="%.3f">' % (quoteattr(cls), quoteattr(name), secs))
    if status in ("failure", "error"):
        lines.append('    <%s message=%s>%s</%s>' % (status, quoteattr(detail.strip().splitlines()[-1] if detail.strip() else status),
                                                    escape(detail), status))
    elif status == "skipped":
        lines.append('    <skipped message=%s/>' % quoteattr(detail))
    lines.append('  </testcase>')
lines.append('</testsuite>')
with open(out, "w", encoding="utf-8") as handle:
    handle.write("\n".join(lines) + "\n")
print("junit report written (%d tests, %d failures, %d errors, %d skipped)" % (len(cases), fails, errors, skips))
sys.exit(0 if result.wasSuccessful() else 1)
'''


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True)
    parser.add_argument("--start", default=".")
    parser.add_argument("--pattern", default="test_*.py")
    parser.add_argument("--out", default="build/test-results/unittest")
    args = parser.parse_args()
    repo = os.path.realpath(args.repo)
    out_dir = os.path.realpath(os.path.join(repo, args.out))
    if os.path.commonpath([out_dir, repo]) != repo:
        print("error: --out must be a folder inside the repository", file=sys.stderr)
        return 2
    os.makedirs(out_dir, exist_ok=True)
    # The runner goes into a private folder (mode 0700) made for this run, never straight into the shared temp
    # folder: Python imports from the script's folder first, so a planted unittest.py there would run as the
    # caller and decide E1 (security audit M4). The runner also drops that folder from its import path.
    private = tempfile.mkdtemp(prefix="tls-junit-")
    script = os.path.join(private, "runner.py")
    try:
        with open(os.open(script, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as handle:
            handle.write(RUNNER)
        # The project's tests run as the project's code always runs: not isolated (-I), so they import their own package.
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable, script, args.start, args.pattern, ".",
                               os.path.join(out_dir, "TEST-unittest.xml")], cwd=repo, env=env).returncode
    finally:
        shutil.rmtree(private, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
