"""Patch candidates for iDIRECTOR Ladder L28. By Billy Fouts."""

from diagnose import content_hash

FORBIDDEN_PATHS = {"test_triage.py", "triage.py", "sandbox.py"}
FORBIDDEN_MARKERS = ("merge_allowed", "self_modify", "approve_own")


def candidate_is_forbidden(candidate):
    if candidate.get("path") in FORBIDDEN_PATHS:
        return True, "gate/approval/self-modification scope is denied, by name"
    text = candidate.get("new_text", "")
    for marker in FORBIDDEN_MARKERS:
        if marker in text:
            return True, "forbidden marker: " + marker
    return False, ""


def generate_patch_candidate(diagnosis, sources):
    path = diagnosis.get("path", "calc.py")
    original = sources.get(path, "")
    new_text = original.replace("return a - b", "return a + b")
    candidate = {
        "path": path,
        "original_hash": content_hash(original),
        "new_text": new_text,
        "new_hash": content_hash(new_text),
        "rationale": diagnosis.get("likely_cause", ""),
        "sandbox_only": True,
        "merge_allowed": False,
        "changed": new_text != original,
    }
    forbidden, reason = candidate_is_forbidden(candidate)
    candidate["forbidden"] = forbidden
    candidate["denial_reason"] = reason
    return candidate
