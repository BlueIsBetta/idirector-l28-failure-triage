# idirector-l28-failure-triage

iDIRECTOR Test Ladder L28 failure triage by Billy Fouts — passing artifact and proof.

## What this is

Failure triage: it classifies a failure, diagnoses likely cause, builds a patch candidate, and checks it in a sandbox with a regression gate — deterministic, offline, stdlib-only Python.

## Clean proof

- App build `b20261212-l28` committed to BlueIsBetta/idirector main as `448ff51`; verified after refresh in the same tab: marker `b20261212-l28`, Licensed, Brain Active NVIDIA, Decisions 0.
- L27 exact Python files uploaded to BlueIsBetta/idirector-l27-distillation-compression root, replacing prior copies, as `42bb32e`.
- Director order: "Plan approved. Build now. Build failure triage Ladder L28."
- Routed skeleton-first, direct bundle (TriageFix) to Finn, dispatch #1797118931143.
- Operator approved on evidence at 5:43 PM CST, 2026-12-12.
- Artifact downloaded (25 KB): bundle `failure-triage`, entry `triage.py`, digest `2d34548a`.
- pythonExec: PASS — 14 PASS lines from test_triage.py via pyodide-0.27.7-worker at 2026-12-12T23:43:48.934Z; `ALL TESTS RAN CLEAN`.
- Seat majority confirmed: filesFromSeat [README.md, diagnose.py, sandbox.py, test_triage.py, triage.py] — 5 of 6 files; filesFromSeed [patch_candidate.py].
- Manifest (bytes / sha256 prefix): README.md 1352 / b4b4046e; diagnose.py 4247 / 9c8368ff; patch_candidate.py 4401 / c37c3992; sandbox.py 4020 / 2df50e61; test_triage.py 4049 / efbb128d; triage.py 3960 / 021f2faf.
- Clean files at repo root: triage.py, diagnose.py, patch_candidate.py, sandbox.py, test_triage.py.

Author: Billy Fouts
