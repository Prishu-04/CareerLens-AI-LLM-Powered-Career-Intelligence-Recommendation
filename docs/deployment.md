# CareerLens deployment architecture and operations

**Local only.** No verified AWS staging or public URL. [Phase 11](phase-reports/phase-11.md) describes packaging and [Phase 12](phase-reports/phase-12.md) records the closed release gate. No approval for spending, publication or teardown is implied. See the [final audit](phase-reports/phase-13.md).

## Local execution

```mermaid
flowchart LR
  B[Browser] -->|HTTP localhost 3000| W[Next.js]
  W -->|Same-origin proxy| A[FastAPI port 8000]
  A --> D[(PostgreSQL and pgvector)]
  A --> C[(Redis)]
  J[Worker] -->|Lease jobs and report heartbeat| D
  A --> V[Private Docker volume]
  J --> V
  M[Pinned MiniLM files] --> A
  M --> J
  A --> Q[Mock chat by default]
```

Follow the [local setup](../README.md#run-locally). For production-mode verification prepare `backend/artifacts/minilm/` as described there and run `python scripts/phase11_smoke.py`. It builds non-root images, initializes a disposable database twice, checks heartbeat, guest flows, origin handling and private access, then tears down its own project. Port 13111 is temporary. `--no-build` reuses local image tags. Development identity is forbidden in production mode. Local HTTP cannot verify hosted TLS or Cognito.

## Restricted staging target

```mermaid
flowchart TB
  Reviewer[Reviewer on approved network] -->|DNS and HTTPS 443| LB
  Cert[Issued ACM certificate] --> LB
  subgraph VPC[Staging VPC across two availability zones]
    subgraph Public[Public subnets]
      LB[Application Load Balancer]
      NAT[Single NAT gateway]
    end
    subgraph Private[Private subnets]
      LB -->|HTTP 3000| Web[Next.js task]
      Web -->|Cloud Map DNS and HTTP 8000| API[FastAPI task]
      API -->|TLS 5432| DB[(Private RDS PostgreSQL 16 and pgvector)]
      Worker[Worker task] -->|TLS 5432| DB
      Migration[One-shot migration task] -->|Schema owner| DB
      API -->|TLS 6379| Cache[(Private Redis)]
      API -->|Outbound HTTPS| NAT
    end
  end
  Reviewer -->|Sign-in and redirect| Cognito[Invite-only Cognito]
  NAT -->|Discovery and token exchange| Cognito
  Secrets[Secrets Manager] -->|Execution roles| Tasks[ECS task startup]
  ECR[Immutable ECR images] --> Tasks
  Tasks -->|Logs| CW[CloudWatch]
  CW --> SNS[SNS notifications]
  Budget[AWS Budgets] --> SNS
  Bucket[Encrypted private S3 bucket reserved for future storage]
```

Only the allowlisted load balancer accepts incoming HTTPS. Tasks have no public IP. Web forwards `/api` to `http://api.staging.internal:8000`. The browser never connects to RDS. The API uses `APP_ORIGIN` equal to the HTTPS origin without a trailing slash, secure cookies and origin plus CSRF checks. Cognito uses PKCE and the exact callback `/api/v1/auth/callback`. No client secret is generated. Redis is required for readiness. Supply an existing private TLS cache or provision the managed one. The S3 data bucket is reserved. The application uses local storage and has no S3 grant. Keep uploads and private essays disabled pending storage and privacy verification.

## From source to running tasks

```mermaid
flowchart TD
  SHA[Reviewed main commit] --> Verify[Tests, production smoke, audits and Trivy]
  Operator[Authorized operator] --> Plan[Review foundation plan and costs]
  Plan --> Foundation[Approved Terraform apply without images]
  Foundation --> ECR[Staging ECR repositories]
  Verify --> Publish[Approved publish via GitHub OIDC]
  Publish --> ECR
  ECR --> Digests[Web and backend digests]
  Digests --> Register[Second reviewed plan and operator apply]
  Register --> Tasks[Task definitions and zero initial replicas]
  Tasks --> Gate[Approved rollout and recent encrypted snapshot]
  Gate --> Migrate[Run migration task once]
  Migrate --> Check{Exit zero and compatible?}
  Check -->|No| Stop[Stop rollout]
  Check -->|Yes| API[API then worker then web]
  API --> Smoke{HTTPS smoke passes?}
  Smoke -->|No| Restore[Restore compatible set or scale down]
  Smoke -->|Yes| Review[Manual identity, jobs, purge and recovery checks]
```

## Operator sequence after approval

1. Resolve security findings and publication rights. Record staging account, region, two AZs, hostname, allowed runner/reviewer CIDR, service list, monthly ceiling, zero external tokens, retention, owner, expiry and teardown policy. Obtain separate written approval for resource creation, publishing images and rollout. Use short-lived credentials. Public production requires separate infrastructure, state, roles and approval.
2. Follow the [Terraform staging schema](../infra/terraform/staging/main.tf). Provide an issued regional certificate, GitHub OIDC provider, SNS topic with confirmed subscriptions, three distinct secret ARNs and an encrypted versioned S3 **state** bucket. Restrict state and its lock to staging operators. Keep backend configuration, state, plans, identifiers and secret values out of Git and logs. Use a private `staging.backend.hcl` with bucket, region and KMS key. The staging key is `careerlens/staging/terraform.tfstate`.
3. Check regional orderability with `aws rds describe-orderable-db-instance-options --engine postgres --engine-version 16.16 --db-instance-class db.t4g.small --region REGION`. Verify the [extension matrix](https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-extensions.html) and query `pg_available_extensions` on the approved instance. Require PostgreSQL 16 and vector 0.8.x. The local version does not prove regional availability.
4. In `infra/terraform/staging`, run `terraform init -reconfigure -backend-config=PATH/staging.backend.hcl` then `terraform plan -var-file=PATH/staging.tfvars -out=PATH/staging.tfplan`. Review permissions, ingress, replacements, backups and price. Apply only the expressly approved saved plan. Omit `images` for initial foundation only. Removing it later plans service deletion. GitHub Actions never applies Terraform.
5. Point DNS to the ALB. Through approved private admin access, bootstrap vector, create the migration owner and grant the runtime login only necessary DML, schema usage and sequence access including future defaults. Store separate PostgreSQL DSNs in Secrets Manager targeting the bound RDS hostname with `/careerlens_staging?sslmode=verify-full&sslrootcert=/app/rds.pem`. Supply a random session secret of at least 32 bytes. Keep RDS admin credentials away from tasks. For an external cache supply a `rediss://` secret and attach the cache security group. Review the pinned RDS CA checksum at rotation.
6. Protect GitHub environment `staging` with required reviewers, no self-review and protected main only. Use an ephemeral Linux x64 runner labeled `staging` with AWS CLI v2, Docker, jq, Bash and Python, approved network access and no ambient credentials. Set `STAGING_ENABLED=true` only after approval. Configure protected `PUBLISH_ROLE`, `ROLLOUT_ROLE`, `STAGING_REGION` and `STAGING_ORIGIN`. Restrict OIDC trust to the repository and environment.
7. Dispatch the [manual workflow](../.github/workflows/staging.yml) at the reviewed SHA. `verify` uses no AWS role. For `publish` set `STAGING_APPROVAL` to `<full-sha>-publish-<run-id>-<run-attempt>` at approval and clear afterwards. Record both ECR digests. Set `images` to those digests, review and apply the second plan, then store compact `terraform output -json release` privately as `STAGING_RELEASE`. API, worker and migration share a backend digest.
8. Verify backward compatibility and take an encrypted manual snapshot of `careerlens-staging`. Set `STAGING_SNAPSHOT` to its available identifier. Dispatch `rollout` at the same SHA with fresh `<full-sha>-rollout-<run-id>-<run-attempt>` approval. The [script](../scripts/staging.sh) checks snapshot age under 24 hours, private networking and task digests. The [migration](../backend/src/careerlens/staging.py) locks, upgrades to `009_workspace`, checks vector, then seeds and indexes only an empty synthetic corpus. Review existing indexes and model compatibility separately.
9. Confirm HTTPS, Cognito, anonymous 401, forbidden mutations, session expiry, worker jobs, guest comparison, gaps, provider-disabled status, restore and purge. Run `python scripts/phase11_smoke.py https://HOST` only against approved staging. Check 390, 768 and 1440 px layouts, keyboard controls, logs and alarms. Record UTC, exact revision, digests, model, corpus, schema, limitations and cost privately. Never promote an unverified tag.

## Cost and maintenance

Illustrative US East staging only, USD per 730-hour month, light traffic, one Linux x86 task per service, single-AZ DB, no free tier. Reprice in the [AWS calculator](https://calculator.aws/) before approval. No actual cloud bill was verified.

| Component | USD/month |
|---|---:|
| Fargate web, API, worker and occasional migration | 54–65 |
| ALB, public IPv4 and light LCUs | 27–40 |
| Single NAT and light processing | 37–50 |
| RDS db.t4g.small, 30 GiB gp3 and backups | 28–47 |
| Managed cache or existing cache | 0–17 |
| ECR, S3, DNS, secrets, identity, monitoring and traffic | 10–35 |
| External LLM disabled | 0 |
| **Estimated incremental total** | **156–254** |

Existing cache costs, taxes, domain, runner, additional snapshots and traffic are extra. A single NAT is a failure point. Assign an operator before hosting. That person owns patching, rotation, alarms, backups and spend. The account budget alerts at 80% actual spend and cannot stop charges. Verify SNS delivery. Monitor ALB target errors, latency, task health, DB storage and connections, queue age and heartbeat. Three target 5xx in each of two consecutive minutes trigger the configured alarm. Use request IDs in `/ecs/careerlens-staging/{web,api,worker,migration}` with 14-day retention. Exclude callback queries, keys and user text.

## Incident and shutdown procedures

- **Provider and secret rotation.** Keep `CHAT_PROVIDER=disabled`, both daily LLM budgets zero and keys absent. Revoke any compromised key. Rotate DB users with overlapping access, update Secrets Manager, replace tasks, verify readiness and revoke old credentials. Invalidate existing sessions on session-key rotation.
- **Withdrawal.** Use authenticated admin `POST /api/v1/admin/corpus/{source_id}/withdraw` with origin and CSRF token. Verify the event and exclusion from new retrieval and cached responses. Restrict access if evidence persists.
- **Rollback.** Stop promotion on failure. ECS circuit breakers cover individual deployments. For failed cross-service smoke restrict ingress and restore previous compatible task definitions, model and corpus together. On first deployment scale to zero. Recheck smoke. Avoid destructive schema downgrade.
- **Recovery.** Restore a snapshot or point in time into a separate private DB. Check migration, vector, ownership, counts and deletion ledger. Reapply purges before reconnecting. Replace the bound host and secret references via reviewed tasks. Retain the old instance isolated until accepted. Automated backups expire after seven days. Track manual snapshots separately.
- **Shutdown.** `make down` preserves local volumes. Hosted scaling to zero leaves NAT, IPv4, ALB, cache and DB costs. Teardown needs explicit approval. Disable dispatch and ingress, stop jobs, preserve approved final backups, review the destroy plan and handle deletion protection and nonempty repositories separately. Confirm residual storage and network charges and retain protected audit records.
