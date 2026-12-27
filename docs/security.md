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

The earlier résumé extraction UI coupled local-processing acknowledgment with external-provider consent and returned 403. The client now separates those choices: local dictionary mode sends false provider consent; the optional provider checkbox sends true only with `mode=llm`. The final seven-test browser suite passed its synthetic TXT extraction and explicit claim confirmation flow with external providers disabled. The baseline essay job also completed in this configuration.

## Image and source review

Docker Scout 1.28.0 rescanned the final local images. Backend digest `c5a23134d6a2` has 2 critical and 15 high findings; web digest `8554be59c945` has 2 critical and 5 high. Both criticals (CVE-2026-151128 and CVE-2026-151129) map to Debian's `perl` package, show no fixed version, and have been associated with Module::Load; prior filesystem inspection did not find `Module/Load.pm`. The prior VEX names different image products and does not apply to these digests. Treat the findings as open until applicability is reviewed against the current images. High findings also affect Perl, glibc and zlib; backend additionally has SQLite and OpenSSL findings. Package audits reported zero known Python/Node dependency vulnerabilities. No OS finding is waived by that result.

Gitleaks 8.24.3 reported four generic-key matches on the tracked source snapshot. Three are the same public tokenizer SHA-256 in the encoder, ranker and Phase 7 validation JSON. One spans a blank OIDC secret and the following retention setting in `.env.example`. No credentials were identified in those matches. The inventory found no tracked private key, database dump or uploaded PDF. A snapshot scan cannot certify Git history, ignored files, external logs or every possible identifier.

For an incident, restrict ingress, suspend publishing and provider access, rotate affected credentials and invalidate sessions. Preserve sanitized evidence, verify withdrawal and follow the [recovery and shutdown procedures](deployment.md#incident-and-shutdown-procedures). Assign a maintenance owner before any hosted use.
