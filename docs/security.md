# Security and privacy review

**Public release blocked.** [Phase 13](phase-reports/phase-13.md) identifies the tested artifacts. Run development services on loopback only. Use fictional files, fresh local credentials and no provider keys. Never enable local identity in staging or production.

| Boundary | Evidence and remaining risk |
|---|---|
| Session and access | [Access tests](../backend/tests/integration/test_phase2.py) and [workspace tests](../backend/tests/integration/test_api_v1.py) cover ownership and mutations. Production smoke denied anonymous `/me` and checked untrusted-origin requests. Hosted Cognito and TLS remain untested. |
| Diagnostics | Production TestClient returned 404 for `/docs`, `/redoc`, `/openapi.json` and `/debug`. The [job probe](../backend/src/careerlens/adapters/inbound/api/v1/access.py) rejects production submissions. Verify proxy and ingress separately before hosting. |
| Private content | [Upload](../backend/tests/integration/test_resume.py), [essay](../backend/tests/integration/test_essay.py) and [chat](../backend/tests/integration/test_copilot.py) tests exercise private workflows. Keep hosted private uploads and essays disabled. Verify object purge, backup expiry and deletion replay before restoring access. |
| Abuse and cost | The HTTP limiter uses process-local counters. Verify aggregate limits across replicas. Staging disables chat providers and sets both LLM budgets to zero. Never log callback queries, prompts, session identifiers or secrets. |
| Web proxy | JSON request bodies are capped at 1 MiB and multipart requests at 6 MiB, including chunked requests. Upload files have a separate 5 MiB limit. CSP disallows framing, external base URIs and objects. |

## Known blocking defects

The earlier résumé extraction UI coupled local-processing acknowledgment with external-provider consent and returned 403. The working tree separates those choices: local dictionary mode sends false provider consent; the optional provider checkbox sends true only with `mode=llm`. The latest seven-test browser run is still pending. Keep provider credentials absent during tests. A prior essay job did not yield analysis; diagnose worker/configuration and disclose availability before claiming essay feedback works.

## Image and source review

Docker Scout reported two critical findings per image, CVE-2026-151128 and CVE-2026-151129. Both map to Perl. A search under `/usr` found no `Module/Load.pm` in either build. Review applicability against the exact digests. No earlier VEX was applied. Both images also report one high in Perl, three in glibc and one in zlib. Backend adds six in SQLite and four in OpenSSL. Rebuild from reviewed patched bases, rescan and record dispositions before publication.

Gitleaks 8.24.3 reported four generic-key matches on the tracked source snapshot. Three are the same public tokenizer SHA-256 in the encoder, ranker and Phase 7 validation JSON. One spans a blank OIDC secret and the following retention setting in `.env.example`. No credentials were identified in those matches. The inventory found no tracked private key, database dump or uploaded PDF. A snapshot scan cannot certify Git history, ignored files, external logs or every possible identifier.

For an incident, restrict ingress, suspend publishing and provider access, rotate affected credentials and invalidate sessions. Preserve sanitized evidence, verify withdrawal and follow the [recovery and shutdown procedures](deployment.md#incident-and-shutdown-procedures). Assign a maintenance owner before any hosted use.
