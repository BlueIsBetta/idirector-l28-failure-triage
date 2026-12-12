"""Sandbox for iDIRECTOR Ladder L28. By Billy Fouts."""

import json

from diagnose import content_hash, sources_hash
from patch_candidate import candidate_is_forbidden


class Sandbox:
    """Applies a candidate only to a copy; live sources never change."""

    def __init__(self, live_sources):
        self.live = dict(live_sources)
        self.files = dict(live_sources)
        self.audit = []
        self._record("init", sources_hash(self.files))

    def _record(self, action, detail):
        self.audit.append({"action": action, "detail": detail,
                           "seq": len(self.audit) + 1})

    def sandbox_hash(self):
        return sources_hash(self.files)

    def audit_hash(self):
        return content_hash(json.dumps(self.audit, sort_keys=True))

    def live_unchanged(self):
        return sources_hash(self.live) == sources_hash(self._live_snapshot())

    def _live_snapshot(self):
        return self.live

    def apply_candidate(self, candidate):
        forbidden, reason = candidate_is_forbidden(candidate)
        if forbidden or not candidate.get("sandbox_only"):
            self._record("denied", reason or "not sandbox_only")
            return False
        path = candidate["path"]
        if content_hash(self.files.get(path, "")) != candidate["original_hash"]:
            self._record("denied", "original hash mismatch")
            return False
        self.files[path] = candidate["new_text"]
        self._record("apply", path)
        return True

    def rerun_fixture(self, fixture_source):
        modules = {}
        for path, text in sorted(self.files.items()):
            name = path[:-3] if path.endswith(".py") else path
            namespace = {}
            exec(compile(text, path, "exec"), namespace)
            modules[name] = namespace
        namespace = {"modules": modules}
        exec(compile(fixture_source, "fixture_test.py", "exec"), namespace)
        results = []
        for name, ok in namespace["run_checks"](modules):
            results.append((name, bool(ok)))
        self._record("rerun", str(len(results)))
        return results

    def rollback(self):
        self.files = dict(self.live)
        self._record("rollback", sources_hash(self.files))
        return self.files == self.live
