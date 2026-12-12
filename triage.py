"""Failure Triage + Patch Candidates (L28). By Billy Fouts."""

from diagnose import content_hash, diagnose, ingest_failure, sources_hash
from patch_candidate import candidate_is_forbidden, generate_patch_candidate
from sandbox import Sandbox

CONFIG = {"title": "Failure Triage + Patch Candidates (L28)",
          "sandbox_only": True, "merge_allowed": False}

FIXTURE_SOURCES = {"calc.py": "def add(a, b):\n    return a - b\n"}
FIXTURE_TEST = (
    "def run_checks(modules):\n"
    "    add = modules['calc']['add']\n"
    "    return [('add two plus three', add(2, 3) == 5),\n"
    "            ('add negatives', add(-1, -2) == -3)]\n"
)
FIXTURE_LOG = [
    "Traceback (most recent call last):",
    '  File "calc.py", line 2, in add',
    "AssertionError: add(2, 3) == -1, expected 5",
]


def fixture_evidence(previously_passing=False):
    return ingest_failure(
        "test_add", FIXTURE_LOG,
        {path: content_hash(text) for path, text in FIXTURE_SOURCES.items()},
        previously_passing=previously_passing)


def run_pipeline(sources=None, evidence=None, fixture_source=None):
    """One full triage run; returns the sealed report dict."""
    live = dict(sources or FIXTURE_SOURCES)
    evidence = evidence or fixture_evidence()
    diagnosis = diagnose(evidence)
    candidate = generate_patch_candidate(diagnosis, live)
    sandbox = Sandbox(live)
    applied = sandbox.apply_candidate(candidate)
    results = sandbox.rerun_fixture(fixture_source or FIXTURE_TEST)
    fixture_passed = bool(results) and all(ok for _name, ok in results)
    live_hash_before = sources_hash(live)
    live_unchanged = sandbox.live_unchanged() and sources_hash(live) == live_hash_before
    rolled_back = sandbox.rollback()
    return {
        "title": CONFIG["title"],
        "diagnosis": diagnosis,
        "candidate": candidate,
        "applied_to_sandbox": applied,
        "fixture_results": results,
        "fixture_passed": fixture_passed,
        "live_hash": live_hash_before,
        "live_unchanged": live_unchanged,
        "rolled_back_exact": rolled_back,
        "sandbox_hash_after_rollback": sandbox.sandbox_hash(),
        "audit_hash": sandbox.audit_hash(),
        "audit_records": len(sandbox.audit),
        "sandbox_only": True,
        "merged": False,
    }


def forbidden_candidate_demo():
    """Gate/approval/self-modification scope is denied, by name."""
    denials = {}
    for path in ("test_triage.py", "triage.py", "sandbox.py"):
        candidate = {"path": path, "new_text": "x = 1\n", "sandbox_only": True}
        forbidden, reason = candidate_is_forbidden(candidate)
        denials[path] = {"forbidden": forbidden, "reason": reason}
    return denials


if __name__ == "__main__":
    report = run_pipeline()
    print(report["title"])
    print("fixture_passed:", report["fixture_passed"])
    print("live_unchanged:", report["live_unchanged"])
    print("merged:", report["merged"])
