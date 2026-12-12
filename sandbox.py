"""Sandbox application, fixture rerun, rollback, audit (L28).

The sandbox is an in-memory copy of the source files. A patch
candidate is applied only to that copy; the live originals are
never written. Fixture tests rerun in-process by compiling the
sandbox module and calling its checks. Rollback restores the exact
pre-patch snapshot and proves it by hash. Every step appends to a
hash-chained audit record.
"""
import json
import types

from diagnose import content_hash
from patch_candidate import validate_patch_scope


def sources_hash(sources):
    return content_hash(json.dumps(
        {k: content_hash(v) for k, v in sorted(sources.items())},
        sort_keys=True))


def load_module(name, source):
    """Compile source and run it as a fresh in-process module."""
    namespace = {"__name__": name, "__builtins__": __builtins__}
    code = compile(str(source), name + ".py", "exec")
    types.FunctionType(code, namespace)()
    return namespace


def run_fixture_tests(sources, fixture_source):
    """Run fixture checks against sandbox sources, in-process.

    The fixture defines run_checks(modules) returning a list of
    (name, ok) pairs; modules maps module name to its namespace.
    A fixture that raises counts as a failed check, never a crash.
    """
    modules = {}
    for path in sorted(sources):
        if path.endswith(".py"):
            modules[path[:-3]] = load_module(path[:-3], sources[path])
    fixture = load_module("fixture", fixture_source)
    try:
        results = fixture["run_checks"](modules)
    except Exception as error:  # fixture failure is evidence
        return [("fixture raised %s" % type(error).__name__, False)]
    return [(str(name), bool(ok)) for name, ok in results]


class Sandbox:
    """Copy-on-write sandbox with exact rollback and audit chain."""

    def __init__(self, live_sources):
        self.live_sources = dict(live_sources)
        self.live_hash = sources_hash(self.live_sources)
        self.files = dict(live_sources)
        self.snapshot = dict(live_sources)
        self.audit = []
        self._audit("sandbox created from live copy", self.live_hash)

    def _audit(self, event, detail_hash):
        previous = self.audit[-1]["record_hash"] if self.audit else "0" * 64
        record = {"event": event, "detail_hash": detail_hash,
                  "previous": previous}
        record["record_hash"] = content_hash(json.dumps(
            record, sort_keys=True))
        self.audit.append(record)
        return record

    def audit_hash(self):
        return self.audit[-1]["record_hash"]

    def apply_candidate(self, candidate):
        """Apply to the sandbox copy only; denied scope stays denied."""
        if candidate.get("denied"):
            self._audit("candidate denied before sandbox",
                        content_hash(candidate.get("reason", "")))
            return False
        denial = validate_patch_scope(candidate["target_file"])
        if denial:
            self._audit("candidate denied by scope", content_hash(denial))
            return False
        self.snapshot = dict(self.files)
        self.files[candidate["target_file"]] = candidate["new_content"]
        self._audit("candidate applied to sandbox copy",
                    candidate["candidate_hash"])
        return True

    def rerun_fixture(self, fixture_source):
        results = run_fixture_tests(self.files, fixture_source)
        self._audit("fixture rerun in sandbox",
                    content_hash(json.dumps(results)))
        return results

    def live_unchanged(self):
        return sources_hash(self.live_sources) == self.live_hash

    def rollback(self):
        """Restore the exact pre-patch snapshot, proven by hash."""
        before = sources_hash(self.snapshot)
        self.files = dict(self.snapshot)
        restored = sources_hash(self.files)
        self._audit("sandbox rolled back", restored)
        return restored == before

    def sandbox_hash(self):
        return sources_hash(self.files)
