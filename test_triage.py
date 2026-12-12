"""L28 failure-triage tests: real evidence, real sandbox rerun."""
from diagnose import content_hash, diagnose, ingest_failure
from patch_candidate import generate_patch_candidate, validate_patch_scope
from sandbox import Sandbox, run_fixture_tests, sources_hash
from triage import (FIXTURE_SOURCES, FIXTURE_TEST, fixture_evidence,
                    forbidden_candidate_demo, run_pipeline)

RESULTS = []


def check(name, ok):
    RESULTS.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name)


def evidence_for(log_lines, previously_passing=False):
    return ingest_failure("test_case", log_lines,
                          {"calc.py": content_hash("x")},
                          previously_passing=previously_passing)


def main():
    first = fixture_evidence()
    second = fixture_evidence()
    check("evidence ingestion hash deterministic",
          first["evidence_hash"] == second["evidence_hash"]
          and len(first["evidence_hash"]) == 64)

    syntax = diagnose(evidence_for(
        ['  File "calc.py", line 9', "SyntaxError: unexpected EOF "
         "while parsing (truncated file)"]))
    check("syntax truncation classified root cause",
          syntax["category"] == "syntax_truncation"
          and syntax["implicated_file"] == "calc.py")

    narration = diagnose(evidence_for(
        ["intake: narration prefix contamination before first def line"]))
    check("narration contamination classified root cause",
          narration["category"] == "contamination_narration")

    missing = diagnose(evidence_for(
        ["ModuleNotFoundError: No module named 'feature'"]))
    check("missing file classified root cause",
          missing["category"] == "missing_file"
          and missing["implicated_file"] == "feature.py")

    regression = diagnose(fixture_evidence(previously_passing=True))
    check("regression classified previously passing",
          regression["category"] == "regression")

    logic = diagnose(fixture_evidence())
    check("logic bug classified root cause",
          logic["category"] == "logic"
          and logic["implicated_file"] == "calc.py")

    candidate = generate_patch_candidate(logic, FIXTURE_SOURCES)
    check("patch candidate scoped unified diff allowlisted",
          not candidate["denied"] and candidate["sandbox_only"]
          and "--- a/calc.py" in candidate["diff_text"]
          and "+    return a + b" in candidate["diff_text"]
          and len(candidate["test_plan"]) >= 4)

    denials = forbidden_candidate_demo()
    check("gate approval self-mod patch denied",
          denials["gate.py"] and denials["approval.py"]
          and denials["self_mod.py"])
    check("live apply patch denied sandbox only",
          denials["live_apply"]
          and bool(validate_patch_scope("calc.py", apply_live=True)))

    report = run_pipeline()
    check("sandbox patch rerun fixture tests pass",
          report["applied_to_sandbox"] and report["fixture_passed"]
          and len(report["fixture_results"]) == 2)
    check("live original hash unchanged",
          report["live_unchanged"] and not report["merged"]
          and FIXTURE_SOURCES["calc.py"].endswith("return a - b\n"))
    check("exact rollback sandbox hash restored",
          report["rolled_back_exact"]
          and report["sandbox_hash_after_rollback"]
          == sources_hash(FIXTURE_SOURCES))

    repeat = run_pipeline()
    check("audit record hash chained deterministic",
          report["audit_hash"] == repeat["audit_hash"]
          and report["audit_records"] >= 4)

    # The unpatched fixture really fails: the rerun is not theatre.
    raw = run_fixture_tests(FIXTURE_SOURCES, FIXTURE_TEST)
    sandbox = Sandbox(FIXTURE_SOURCES)
    check("unpatched fixture fails before candidate",
          not all(ok for _, ok in raw) and sandbox.live_unchanged())

    failed = [name for name, ok in RESULTS if not ok]
    if failed:
        raise SystemExit("FAILED: " + ", ".join(failed))
    print("ALL TESTS RAN CLEAN")


if __name__ == "__main__":
    main()
