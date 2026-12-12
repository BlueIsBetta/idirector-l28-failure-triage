"""Tests for iDIRECTOR Ladder L28. By Billy Fouts."""

from diagnose import classify_failure, diagnose
from triage import fixture_evidence, forbidden_candidate_demo, run_pipeline


def check(name, condition):
    print(("PASS " if condition else "FAIL ") + name)
    return bool(condition)


def main():
    evidence = fixture_evidence()
    regression = fixture_evidence(previously_passing=True)
    diagnosis = diagnose(evidence)
    report = run_pipeline()
    denials = forbidden_candidate_demo()
    results = [
        check("evidence sealed with hash", bool(evidence["evidence_hash"])),
        check("classifies assertion failure", classify_failure(evidence)["kind"] == "assertion"),
        check("regression flagged when previously passing", classify_failure(regression)["regression"]),
        check("diagnosis names calc.py", diagnosis["path"] == "calc.py"),
        check("diagnosis names add function", diagnosis["function"] == "add"),
        check("candidate changes operator", report["candidate"]["changed"]),
        check("candidate sandbox only", report["candidate"]["sandbox_only"]),
        check("candidate not merge allowed", not report["candidate"]["merge_allowed"]),
        check("applied to sandbox", report["applied_to_sandbox"]),
        check("fixture passes after patch", report["fixture_passed"]),
        check("live sources unchanged", report["live_unchanged"]),
        check("rollback exact", report["rolled_back_exact"]),
        check("never merged", not report["merged"]),
        check("forbidden scope denied by name", all(v["forbidden"] for v in denials.values())),
    ]
    if all(results) and len(results) == 14:
        print("ALL TESTS RAN CLEAN")
    else:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
