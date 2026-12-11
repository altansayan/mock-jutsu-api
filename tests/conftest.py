"""
Session-wide guard: a skipped validation test is a test that did not run.

Audit 2026-12-11 found three "external validator" tests (NINO, SNILS, KPP) that had been skipped
on every run because python-stdnum has no such modules — yet the types were counted as
"independently validated". With MOCKJUTSU_FAIL_ON_SKIP=1 (set in the CI validation job) any
skip inside the validation suites fails the run instead of passing quietly.
"""
import os

_GUARDED = ("test_external_validators.py", "test_spec_rules.py", "test_known_vectors.py")


def pytest_sessionfinish(session, exitstatus):
    if os.environ.get("MOCKJUTSU_FAIL_ON_SKIP") != "1":
        return
    reporter = session.config.pluginmanager.get_plugin("terminalreporter")
    if reporter is None:
        return
    skipped = [r for r in reporter.stats.get("skipped", [])
               if any(g in str(getattr(r, "nodeid", "") or getattr(r, "location", ("",))[0]) for g in _GUARDED)]
    if skipped:
        names = sorted({str(getattr(r, "nodeid", r.location[0])) for r in skipped})
        reporter.write_line(f"MOCKJUTSU_FAIL_ON_SKIP: {len(skipped)} validation test(s) skipped: {names}", red=True)
        session.exitstatus = 1
