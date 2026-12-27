# Remaining phases review

Reviewed 2026-12-27 against the project phase plan and Phase 10 evidence. The source README and phase-by-phase prompt are read-only for this work.

**Phase 11 update.** The [execution report](phase-reports/phase-11.md) supersedes the initial inventory below. Local production builds, Compose smoke and Terraform validation passed. The final scans still require security review. Hosted staging remains blocked. See the [operations runbook](deployment.md).

## Phase 11 — containers, IaC and staging readiness

**Proceed with local-only Phase 11 work. Hosted staging is blocked.**

- Backend and frontend images already use pinned base images and non-root runtime users. Compose defines health checks and API/worker use the same backend image build.
- Local image IDs and Docker Engine are available. Compose and local HTTP smoke were verified in Phase 10.
- Terraform is not installed. A non-elevated Chocolatey install was denied because its protected system package directory is not writable. No global installation occurred. No AWS credentials, approved region, domain, cost estimate or staging authorization are available.
- Docker Scout records 16 high findings with no package-level dispositions. The two critical Perl findings have a reviewed absent-component OpenVEX statement; that statement does not disposition the high findings.

### Work allowed now

1. Review Docker build contexts, image users, runtime configuration, health checks, secret handling and API/worker revision consistency.
2. Author Terraform modules and environment separation without credentials or state backends containing secrets.
3. Add a manually gated staging workflow that cannot publish or provision on ordinary CI events.
4. Write an operations runbook with migration, backup, rollback, budget, LLM-disable, restore and teardown procedures.
5. Install/use Terraform in a user-writable tool location if available; run format, init/validate without cloud credentials, and produce no apply plan that creates resources.
6. Triage all high image findings from package/SBOM data; remediate or document evidence-based dispositions before any staging deployment.

### Staging gate

Do not provision or deploy staging until the 16 high findings each have an evidence-backed disposition and the user has explicitly approved environment, region, service set, monthly cost range, expected LLM usage and teardown policy. After approval, validate provider/extension compatibility, use scoped credentials, and verify the staging migration and synthetic end-to-end flow.

## Phase 12 — public deployment

**Blocked pending Phase 10 and Phase 11 gates.** It requires resolved release-blocking security findings, verified staging, a selected domain/host/region, valid credentials through approved secret management, explicit publish and cost approval, and tested migration/rollback. No public deployment work should be represented as complete before a reviewer can reach the HTTPS endpoint and the synthetic core journey passes there.

## Phase 13 — final handover

**Last phase, after Phase 12 completion or an evidenced deployment blocker.** Audit documentation against actual code and receipts, verify clean-checkout reproduction commands, sanitize evidence, and prepare portfolio claims from measured results only. If deployment remains blocked, hand over a truthful local/staging status and exact blockers; do not label the project production-ready.

## Order and stop conditions

1. Phase 11 local artifacts, IaC validation and security triage.
2. Phase 11 staging only after the staging gate above is met.
3. Phase 12 only after verified staging and explicit publish/cost approval.
4. Phase 13 final audit and handover.

No phase can waive unresolved security findings, invent cloud approval, or infer permission to incur charges. The next phase is Phase 11; this review does not mark its implementation complete.
