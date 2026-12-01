# JANE v0.2.0 release readiness

**Acceptance complete. Publication blocked by the existing tag target.**

| Check | Evidence |
|---|---|
| Implementation | Commit `7d5725b` on `feature/v0.2-ocular-intelligence`; runtime package version 0.2.0, CLI and preview show the v0.2 milestone |
| Compatibility | All 44 regressions passed, including all 19 original v0.1 tests; dependency consistency, compilation and CLI help passed |
| Hardware acceptance | Maintainer confirmed all ten Windows tests. Screenshot readings and historical synthetic measurements are separately identified in [Validation](VALIDATION.md) |
| Benchmark | 30-second run manually passed; saved aggregate output unavailable |
| Privacy and repository hygiene | Tracked inventory reviewed and common credential patterns scanned. No private camera media, model binaries, environment or generated caches were tracked. Local model, virtual environment and caches remain ignored |
| Scope | Documentation-only finalization. Ocular algorithms and dependency pins preserved |

## Publication blocker

During finalization, local and GitHub tag `v0.2.0` both resolved to `feb8f4b`, the v0.1 root commit on main. The validated ocular implementation is on the feature branch. Downloading source at the existing tag yields v0.1. The release owner must decide how to handle the already-published tag before distributing a v0.2.0 release. Keep that decision separate from the documentation commit.

Before publication, compare `git rev-parse 'v0.2.0^{commit}'` with the intended release commit and confirm the remote peeled target using `git ls-remote --tags origin 'refs/tags/v0.2.0*'`.
