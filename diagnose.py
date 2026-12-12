"""Failure evidence ingestion and root-cause diagnosis (L28).

Evidence is the failing test name, traceback/log lines, and the
hashes of the files under suspicion. Diagnosis is deterministic
rule-based classification over that evidence -- the same evidence
always yields the same category, implicated file, and evidence hash.
Categories: syntax_truncation, contamination_narration, missing_file,
regression, logic
"""
import hashlib
import json
import re

CATEGORIES = ("syntax_truncation", "contamination_narration",
              "missing_file", "regression", "logic")


def content_hash(text):
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()


def ingest_failure(test_name, log_lines, file_hashes,
                   previously_passing=False):
    """Normalize and hash one failure-evidence record."""
    if not str(test_name or "").strip():
        raise ValueError("failure evidence needs a failing test name")
    lines = [str(line).rstrip("\n") for line in (log_lines or [])]
    if not lines:
        raise ValueError("failure evidence needs traceback/log lines")
    hashes = {str(k): str(v) for k, v in sorted((file_hashes or {}).items())}
    evidence = {
        "test_name": str(test_name).strip(),
        "log_lines": lines,
        "file_hashes": hashes,
        "previously_passing": bool(previously_passing),
    }
    evidence["evidence_hash"] = content_hash(json.dumps(
        {k: evidence[k] for k in
         ("test_name", "log_lines", "file_hashes", "previously_passing")},
        sort_keys=True))
    return evidence


def implicated_file(evidence):
    """Last traceback frame file wins; else first hashed file."""
    found = None
    for line in evidence["log_lines"]:
        match = re.search(r'File "([^"]+\.py)"', line)
        if match:
            found = match.group(1).rsplit("/", 1)[-1]
    if found:
        return found
    missing = re.search(r"(?:No module named|missing file:?)\s*'?([\w./-]+\.py|[\w]+)",
                        "\n".join(evidence["log_lines"]))
    if missing:
        name = missing.group(1)
        return name if name.endswith(".py") else name + ".py"
    if evidence["file_hashes"]:
        return sorted(evidence["file_hashes"])[0]
    return "unknown.py"


def classify_root_cause(evidence):
    """Classify root cause from evidence text, strongest signal first."""
    text = "\n".join(evidence["log_lines"])
    low = text.lower()
    if ("modulenotfounderror" in low or "filenotfounderror" in low
            or "no such file" in low or "missing file" in low
            or "importerror" in low):
        return "missing_file", 0.95
    if ("narration prefix" in low or "prose prefix" in low
            or "contamination" in low or "here is the complete" in low
            or "non-ascii tail" in low):
        return "contamination_narration", 0.95
    if ("syntaxerror" in low or "indentationerror" in low
            or "unexpected eof" in low or "truncated" in low
            or "unterminated" in low):
        return "syntax_truncation", 0.95
    if evidence.get("previously_passing") and (
            "assertionerror" in low or "regression" in low):
        return "regression", 0.9
    if "assertionerror" in low:
        return "logic", 0.85
    return "logic", 0.5


def diagnose(evidence):
    """Full diagnosis record: category, file, confidence, summary."""
    category, confidence = classify_root_cause(evidence)
    target = implicated_file(evidence)
    summaries = {
        "syntax_truncation": "file does not parse: syntax error or "
                             "truncated delivery",
        "contamination_narration": "narration/prose contamination in "
                                   "delivered code",
        "missing_file": "required file or module is missing",
        "regression": "previously passing test now fails: regression",
        "logic": "assertion failure with no stronger signal: logic bug",
    }
    return {
        "test_name": evidence["test_name"],
        "category": category,
        "implicated_file": target,
        "confidence": confidence,
        "evidence_hash": evidence["evidence_hash"],
        "previously_passing": evidence["previously_passing"],
        "summary": summaries[category],
    }
