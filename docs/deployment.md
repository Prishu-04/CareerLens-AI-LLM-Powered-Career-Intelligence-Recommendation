# Phase 11 operations runbook

**Hosted staging is blocked.** This runbook covers a restricted synthetic staging environment only. No AWS account, spend, registry publication, external provider or deployment is authorized. See [local evidence](phase-reports/phase-11.md).

## Local quick start

Use Docker Compose v2+, Python 3.14 with uv 0.14.0 and Git. From the repository root, prepare the two pinned MiniLM files if absent. This fetches public model weights and checks the hashes in `minilm.py`. Confirm redistribution terms before registry publication. The production build also verifies the AWS RDS trust bundle checksum. Review certificate rotations before changing that checksum.

```sh
cd backend
python -m uv run --locked python -c 'from careerlens.adapters.outbound.minilm import ROOT,verify; verify(ROOT,fetch=True)'
cd ..
python scripts/phase11_smoke.py
```

The runner generates disposable local credentials, builds `production` and standalone web, starts isolated Redis and tmpfs PostgreSQL, runs migration twice, then starts API, worker and web. It checks worker heartbeat, app readiness, private access denial, synthetic responses and disabled features on loopback port 13111. It tears down its own random project on exit. `--no-build` reuses local images. Keep the ordinary development stack separate. Never point the exercise at a persistent database. Local HTTP checks do not exercise TLS termination or Cognito.

With Terraform 1.17.3, run these commands from the root in a fresh checkout. The first initialization needs the provider registry. Tests use the mock AWS provider and plan mode only.

```sh
terraform -chdir=infra/terraform fmt -check -recursive
terraform -chdir=infra/terraform/staging init -backend=false -lockfile=readonly
terraform -chdir=infra/terraform/staging validate
terraform -chdir=infra/terraform/staging test
```

## Approval and cost worksheet

Obtain written approval for the staging account/environment, region, hostname, reviewer and runner IP range, services, monthly ceiling, expected requests and tokens, retention, operator, expiry date and teardown policy. Record the approval privately against an exact commit and reviewed plan. Resolve the image and Phase 10 security gates first. Confirm synthetic corpus publication rights, runner trust and model licenses. Require separate approvals for registry push, rollout and teardown.

Illustrative **US East (N. Virginia)** planning scenario only, USD per 730-hour month, Linux x86 on demand, one web task (0.25 vCPU/1 GiB), one API and one worker (each 0.5/2), single-AZ database, light demo traffic. No free tier or reserved discounts assumed. Reprice in the [AWS calculator](https://calculator.aws/) before requesting approval.

| Component | Estimated USD/month |
|---|---:|
| Fargate plus occasional migration | 54–65 |
| ALB, light LCUs and public IPv4 addresses | 27–40 |
| Single NAT, its IPv4 and low data processing | 37–50 |
| RDS db.t4g.small, 30 GiB gp3, backups | 28–47 |
| Optional ElastiCache cache.t4g.micro | 0–17 |
| ECR, S3, DNS/discovery, Secrets Manager, logs, alarms, identity and transfer | 10–35 |
| External LLM (disabled, zero requests and tokens) | 0 |
| **Total** | **156–254** |

The low end assumes an existing private TLS cache. Add existing cache costs, taxes, domains, extra snapshots, runner/CI costs and excess data separately. NAT is a single point of failure and cross-AZ traffic can cost extra. The 80% actual-cost alert covers the account monthly budget. It cannot stop spend. Verify SNS subscriptions and topic policy for Budgets and CloudWatch. At alert, pause rollout, inspect cost by service, and request shutdown approval. Scaling tasks to zero leaves database, cache, NAT, IPv4 and ALB charges.

## Hosted quick start after approval

1. Use a dedicated staging account and private, versioned, KMS-encrypted S3 state bucket with public access blocked. Permit only the staging operator to read/write `careerlens/staging/terraform.tfstate` and its lock. Supply bucket, region and KMS key via a private `staging.backend.hcl`. Never reuse this root, state key or roles across environments. Use short-lived operator credentials outside Terraform. No AWS credentials, secret values, plan dumps or state belong in Git, Actions variables or logs.
2. Prepare a regional issued ACM certificate, GitHub OIDC provider, restricted SNS alarm topic and three separate Secrets Manager references (session, runtime DB, migration DB). Use the default Secrets Manager encryption key or explicitly scope decryption for a customer key. Only reference ARNs in the [settings schema](../infra/terraform/staging/main.tf). Use two distinct AZs and a narrow allowed IPv4 range containing the dedicated runner and reviewers. Prefer /32 via shared VPN egress. Use a non-overlapping VPC range. Omit `images` for **initial foundation only**. Never remove it once deployed, since that would plan service deletion.
3. Check regional orderability with `aws rds describe-orderable-db-instance-options --engine postgres --engine-version 16.16 --db-instance-class db.t4g.small --region REGION`. The [AWS extension matrix](https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-extensions.html) lists 16.16 with pgvector 0.8.6. Confirm the selected instance via `SHOW server_version_num` and `SELECT default_version, installed_version FROM pg_available_extensions WHERE name='vector'`. Require PostgreSQL 16 and vector 0.8.x. A missing extension, unavailable version or incompatible migration stops rollout.
4. In `infra/terraform/staging`, initialize with `terraform init -reconfigure -backend-config=PATH/staging.backend.hcl`, then `terraform plan -var-file=PATH/staging.tfvars -out=PATH/staging.tfplan` in protected temporary storage. Inspect costs, replacements, private networking, roles, backup policy and planned outputs. The authorized operator alone may apply that exact approved plan. Never use auto-approval. No workflow runs Terraform apply.
5. Point the approved hostname at the ALB. Only HTTPS 443 from the staging allowlist reaches web. Web forwards same-origin `/api` calls privately to `api.staging.internal:8000`. No browser-facing API, public database or wildcard CORS. Keep `APP_ORIGIN` equal to the HTTPS origin without trailing slash. Cognito is invitation-only with code flow, PKCE and exact `/api/v1/auth/callback`. Check state, nonce, issuer, Secure HttpOnly SameSite cookies, `Origin` and CSRF rejection on mutation, anonymous 401, wrong-owner denial and logout. Never store tokens in browser storage.
6. From approved private administration access, bootstrap vector using the RDS-managed administrator secret, create a dedicated migration schema owner and a separate runtime login. Grant runtime schema usage, required DML and sequence privileges, including defaults for future migration-owned tables. Grant no administrative access to tasks. Populate the DB secrets out of band with URL-encoded PostgreSQL DSNs targeting the actual RDS hostname and `/careerlens_staging?sslmode=verify-full&sslrootcert=/app/rds.pem`. Supply an independent cryptographically random session secret of at least 32 bytes. The migration task runs without cache access. API readiness requires Redis. Either use the module's TLS cache or supply a `rediss` secret for an existing reachable private cache attached to the emitted cache security group. Keep S3 private and unused by the app while uploads are disabled. Real uploads require a verified shared storage adapter and purge policy.
7. Protect the GitHub `staging` environment with required reviewers, prevent self-review, restrict branches to protected main and restrict workflow changes. Use a clean, ephemeral Linux x64 runner labeled `staging` with AWS CLI v2, jq, Bash, Docker and Python 3, no ambient AWS privileges and allowed network access. Set repository variable `STAGING_ENABLED=true` only after authorization. Configure protected environment variables `PUBLISH_ROLE`, `ROLLOUT_ROLE` (the two generated staging role ARNs), `STAGING_REGION`, `STAGING_ORIGIN` and later `STAGING_RELEASE` (compact `terraform output -json release`) and `STAGING_SNAPSHOT`. Restrict these identifiers to trusted operators. Never supply credential values.
8. Dispatch [Staging only](../.github/workflows/staging.yml) manually on main at the reviewed SHA. `verify` has no AWS role. For `publish`, require green CI and successful scans. While waiting for environment approval set `STAGING_APPROVAL` to `<full-sha>-publish-<run-id>` and clear after use. The tested images are pushed with immutable SHA tags to the two staging repositories. Record their ECR digests. Replan with `images` set to those two `sha256:…` values. After review and approval, register definitions with the operator apply. Services start at zero, with desired count and revision subsequently owned by the rollout workflow. Review the exact task definitions, including role and secret references.
9. Confirm backward compatibility and create an encrypted manual snapshot of `careerlens-staging`. Wait until available. Set its identifier and the current release output. Dispatch `rollout` at the same SHA with fresh `<full-sha>-rollout-<run-id>` approval. The [script](../scripts/staging.sh) checks snapshot age under 24 hours, task ARNs, immutable digests and private networking. One migration task locks, checks versions, upgrades, and seeds/indexes an empty synthetic corpus only. Replay leaves an existing corpus alone. An existing corpus needs separate model/index compatibility review on every change. Stop on failure. API and worker use the same backend digest. Web follows stable API and worker. Collect the HTTPS smoke result, task revisions, migration, synthetic model and corpus versions and timestamp privately.
10. Before sign-off, verify approved Cognito login and protected journeys, a synthetic job and heartbeat, company comparison, guest recommendations and skill gaps, disabled provider status, deletion/purge and a restore drill. Check actual alarms, spending and redaction. Record failures and rollback. A green workflow alone cannot establish staging acceptance.

## Operations and incident response

- Inspect `/ecs/careerlens-staging/{web,api,worker,migration}` (14-day retention) by request ID. Monitor target health and 5xx, readiness, latency, ECS restarts, DB storage/connections, jobs, heartbeat freshness and provider spend. Three target 5xx in each of two consecutive minutes trigger the configured alarm. Keep access query strings, authorization codes, headers, session values, DSNs, uploads and prompts out of logs. Restrict access and rotate exposed credentials immediately.
- Leave chat disabled, both budgets zero and provider keys absent. To pause any subsequently authorized provider, revoke the provider key, disable the adapter, restore these limits, redeploy both backend processes and check `/api/v1/features`. Rotate secrets via Secrets Manager using overlapping DB users, restart affected tasks, verify readiness and revoke old access. Invalidate sessions after session-key rotation.
- To withdraw evidence, an authenticated admin sends `POST /api/v1/admin/corpus/{source_id}/withdraw` with matching origin and CSRF token. Verify the audit event and absence from fresh retrieval and cached answers. Stop access if evidence persists. Never replay a seed to reverse withdrawal.
- On failed rollout stop promotion. ECS circuit breakers handle individual failed deployments. For cross-service or smoke failure, restrict ingress, restore the previous compatible web/API/worker task ARNs, model and corpus as a set, then repeat smoke. For first deployment scale to zero. Avoid destructive downgrade. Restore a snapshot or point in time to a **separate private** instance, check revision, vector, counts, ownership and deletion ledger, reapply purges, then update the bound database host and secrets via reviewed task replacements. Keep the old DB isolated until recovery is accepted. Automated backup retention is seven days. Track manual snapshots separately through approved expiry.
- Teardown needs explicit approval. Disable dispatch and ingress, stop jobs, scale down services, capture permitted final backups, review a destroy plan and retention exclusions. Resolve nonempty ECR/S3 resources and DB/Cognito deletion protection only with specific approval. Ensure a unique final snapshot name. Verify removal of NAT/EIP, ALB, cache, ECS, DNS and residual storage charges. Preserve protected state, audit records and approved backups for their retention period.
