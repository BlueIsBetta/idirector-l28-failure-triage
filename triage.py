"""Automated failure triage + patch candidates (L28), sandbox only.

Pipeline: ingest failure evidence, diagnose the root cause, generate
a scoped patch candidate (gate/approval/self-modification paths and
live application are denied), apply it only to a sandbox copy, rerun
the failing fixture test in-process, prove the live original hash
unchanged, roll the sandbox copy back exactly, and seal the run in
a hash-chained audit record. No merge, no live change, ever.
"""
from diagnose import content_hash, diagnose, ingest_failure
from patch_candidate import generate_patch_candidate, validate_patch_scope
from sandbox import Sandbox, sources_hash

CONFIG = {"title": "Build failure triage Ladder L28", "sandbox_only": True,
          "merge_allowed": False}

FIXTURE_SOURCES = {
    "calc.py": "def add(a, b):\n    return a - b\n",
}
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
        {path: content_hash(text)
         for path, text in FIXTURE_SOURCES.items()},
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
    fixture_passed = bool(results) and all(ok for _, ok in results)
    live_hash_before = sources_hash(live)
    live_unchanged = sandbox.live_unchanged() and \
        sources_hash(live) == live_hash_before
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
    for target in ("gate.py", "approval.py", "self_mod.py"):
        diagnosis = {"category": "logic", "implicated_file": target}
        candidate = generate_patch_candidate(diagnosis, {target: "x = 1\n"})
        denials[target] = candidate["denied"] and bool(candidate["reason"])
    live_denial = validate_patch_scope("calc.py", apply_live=True)
    denials["live_apply"] = bool(live_denial)
    return denials


def _demo():
    report = run_pipeline()
    diagnosis = report["diagnosis"]
    print("failure triage: %s -> %s in %s (confidence %.2f)"
          % (diagnosis["test_name"], diagnosis["category"],
             diagnosis["implicated_file"], diagnosis["confidence"]))
    print("patch candidate diff (sandbox only):")
    print(report["candidate"]["diff_text"].rstrip())
    print("fixture rerun passed: %s" % report["fixture_passed"])
    print("live original hash unchanged: %s" % report["live_unchanged"])
    print("exact rollback: %s" % report["rolled_back_exact"])
    print("audit hash: %s" % report["audit_hash"][:16])
    print("merged: %s" % report["merged"])


if __name__ == "__main__":
    _demo()
