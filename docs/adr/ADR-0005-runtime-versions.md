# ADR-0005: Pin the locally available Python and Node runtimes

- **Status:** Accepted for Phase 1
- **Date:** 2026-12-24
- **Context:** Phase 0 proposed Python 3.12 and Node 22 pending verification. The current machine reports Python 3.14.7 and Node 24.21.0. The `py` launcher lists a Python 3.13 installation path, but invoking it fails because that executable is missing. Choosing 3.12/22 would prevent the requested local lock, test and build verification without installing a second runtime.
- **Decision:** Pin Python 3.14.7 (`.python-version`, project metadata, CI and container base) and Node 24.21.0 (`.nvmrc`, package engine, CI and container base) for this foundation. Pin uv 0.14.0. Before freezing dependencies, resolve and run actual installs/tests against these runtimes. Revisit at a future phase if an important project dependency or deployment target does not support them; record that change before implementation.
- **Alternatives:** Keep Python 3.12/Node 22 (rejected for this phase because those runtimes are unavailable here and would leave foundation acceptance unverified); trust the stale Python 3.13 launcher entry (rejected because process creation fails); use unpinned `latest` (rejected because local/CI/container drift would undermine reproducibility).
- **Consequences:** This uses the installed environment and supports the package versions available during Phase 1. Python 3.14 is relatively new; dependency wheel support and deployment image availability must be verified. Node 24 is pinned consistently. All dependency versions are exact and lockfiles are committed as files (not staged/committed by this work).
- **Cost:** No cloud or paid service. Dependency downloads are ordinary package registry access.
