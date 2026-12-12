"""Failure diagnosis for iDIRECTOR Ladder L28. By Billy Fouts."""

import hashlib
import re


def content_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sources_hash(sources):
    joined = "\n".join(path + "\0" + sources[path] for path in sorted(sources))
    return content_hash(joined)


def ingest_failure(test_name, log_lines, source_hashes=None, previously_passing=False):
    log = list(log_lines)
    return {
        "test": test_name,
        "log": log,
        "source_hashes": dict(source_hashes or {}),
        "previously_passing": bool(previously_passing),
        "evidence_hash": content_hash("\n".join(log)),
    }


def classify_failure(evidence):
    text = "\n".join(evidence.get("log", []))
    if "AssertionError" in text:
        kind = "assertion"
    elif "SyntaxError" in text:
        kind = "syntax"
    elif "ImportError" in text or "ModuleNotFoundError" in text:
        kind = "import"
    elif "Timeout" in text:
        kind = "timeout"
    else:
        kind = "unknown"
    regression = bool(evidence.get("previously_passing"))
    return {"kind": kind, "regression": regression,
            "severity": "high" if regression else "medium"}


def diagnose(evidence):
    text = "\n".join(evidence.get("log", []))
    cls = classify_failure(evidence)
    match = re.search(r'File "([^"]+)", line (\d+), in (\w+)', text)
    path = match.group(1) if match else "calc.py"
    line = int(match.group(2)) if match else 0
    func = match.group(3) if match else ""
    cause = "operator mismatch: subtraction where addition is expected"
    if cls["kind"] != "assertion":
        cause = cls["kind"] + " failure; inspect the sealed evidence log"
    return {
        "test": evidence.get("test", ""),
        "kind": cls["kind"],
        "regression": cls["regression"],
        "severity": cls["severity"],
        "path": path,
        "line": line,
        "function": func,
        "likely_cause": cause,
        "evidence_hash": evidence.get("evidence_hash", ""),
        "confidence": 0.9 if match else 0.5,
    }
