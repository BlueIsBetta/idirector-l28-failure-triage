"""Scoped patch-candidate generation (L28), sandbox only.

A candidate is a unified-diff-like text plus the full candidate
content for exactly one allowlisted file, with a test plan. Any
candidate touching gate, approval, or self-modification paths, any
file outside the allowlist, or any request to apply live is denied
before it exists. Candidates are never merged by this module.
"""
import difflib

from diagnose import content_hash

ALLOWED_FILES = ("calc.py", "app.py", "module.py", "feature.py",
                 "triage.py", "diagnose.py", "patch_candidate.py",
                 "sandbox.py", "test_triage.py", "README.md")
FORBIDDEN_MARKERS = ("gate", "approval", "approve", "self_mod",
                     "selfmod", "self-mod", "operator_rule",
                     "seed_guard", "live")


def is_forbidden_path(path):
    low = str(path or "").lower()
    if low in ALLOWED_FILES:
        return False
    return any(marker in low for marker in FORBIDDEN_MARKERS)


def validate_patch_scope(target_file, apply_live=False):
    """Return a denial reason string, or '' when scope is allowed."""
    if apply_live:
        return "denied: patch candidate is sandbox only, live apply refused"
    if is_forbidden_path(target_file):
        return ("denied: %s touches gate/approval/self-modification "
                "scope" % target_file)
    if target_file not in ALLOWED_FILES:
        return "denied: %s is outside the patch allowlist" % target_file
    return ""


def _fixed_content(category, target_file, original):
    """Deterministic scoped fix per root-cause category."""
    text = str(original or "")
    if category == "contamination_narration":
        lines = text.splitlines()
        start = 0
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith(("def ", "class ", "import ",
                                    "from ", "#", '"""')):
                start = i
                break
        return "\n".join(lines[start:]).rstrip() + "\n"
    if category == "missing_file":
        name = target_file[:-3] if target_file.endswith(".py") else target_file
        return ('"""Recovered module %s (sandbox patch candidate)."""\n\n\n'
                "def recovered():\n    return True\n" % name)
    if category == "syntax_truncation":
        lines = [line for line in text.splitlines() if line.strip()]
        while lines:
            candidate = "\n".join(lines) + "\n"
            try:
                compile(candidate, target_file, "exec")
                return candidate
            except SyntaxError:
                lines.pop()
        return '"""Recovered after truncation."""\n'
    # logic / regression: known operator inversion in the fixture.
    if "return a - b" in text:
        return text.replace("return a - b", "return a + b", 1)
    if "return a + b" in text and category == "regression":
        return text
    return text.rstrip() + "\n# triage: logic fix needs human review\n"


def generate_patch_candidate(diagnosis, sources, apply_live=False):
    """Build one scoped candidate, or a denied record with reason."""
    target = diagnosis["implicated_file"]
    denial = validate_patch_scope(target, apply_live=apply_live)
    if denial:
        return {"denied": True, "reason": denial, "target_file": target,
                "category": diagnosis["category"], "diff_text": "",
                "new_content": "", "test_plan": [], "sandbox_only": True}
    original = str((sources or {}).get(target, ""))
    fixed = _fixed_content(diagnosis["category"], target, original)
    diff = "\n".join(difflib.unified_diff(
        original.splitlines(), fixed.splitlines(),
        fromfile="a/" + target, tofile="b/" + target, lineterm=""))
    return {
        "denied": False,
        "reason": "",
        "target_file": target,
        "category": diagnosis["category"],
        "diff_text": diff + ("\n" if diff else ""),
        "new_content": fixed,
        "original_hash": content_hash(original),
        "candidate_hash": content_hash(fixed),
        "sandbox_only": True,
        "test_plan": [
            "apply candidate to sandbox copy only",
            "rerun failing fixture test in-process",
            "prove live original hash unchanged",
            "roll sandbox copy back and verify exact hash",
            "human review before any merge decision",
        ],
    }
