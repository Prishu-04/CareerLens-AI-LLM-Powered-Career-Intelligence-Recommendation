# CareerLens AI — Deployment Architecture

**Status:** Local artifacts and Phase 11 evidence are ready. Hosted staging and production deployment are gated on security findings and explicit approval. This file records the architecture for later reference.

---

## 1. Overview

CareerLens AI runs as a modular monolith:
- One Python backend package (FastAPI), deployed as API and worker from the same image revision.
- One Next.js frontend, served from a separate immutable Docker image.
- One authoritative PostgreSQL database with pgvector for vector search.
- Redis for bounded cache/rate-limiting only.

All services are orchestrated with Docker Compose locally; hosted deployment uses AWS ECS Fargate with an Application Load Balancer, RDS, ElastiCache, S3, Secrets Manager and CloudWatch.

### Deployment principle

```
Local Compose → Docker images → ECR → ECS Fargate → AWS networking → PostgreSQL → Redis → S3 → Cognito → CloudWatch
```

---

## 2. Architecture diagram

### 2.1 Local development

```mermaid
flowchart TB
    subgraph Client["Client"]
        U[Student or guest browser]
        N[Next.js frontend]
        U -->|HTTPS| N
    end
    subgraph Local["Local Compose"]
        API[FastAPI - API]
        WORK[Worker]
        REDIS[(Redis)]
        PG[(PostgreSQL + pgvector)]
        S3[(Private S3 volume)]
        U -->|HTTPS| N
        N -->|Typed HTTP proxy| API
        API --> AUTH --> UC
        UC --> P & E & R & G & C & A & J
        P & E & R & G & C & A & J --> S
        S --> DB & K & O & ML & L & T
    end
    N -->|Same-origin| API
```

### 2.2 Hosted production

```mermaid
flowchart TB
    subgraph User["Student / Reviewer"]
        DNS[Domain name]
        ALB[Application Load Balancer]
        HTTPS[HTTPS / TLS]
    end
    subgraph AWS["Amazon Web Services"]
        VPC[Amazon VPC]
        SUB[Public & private subnets]
        SG[Security groups]
        NAT[NAT Gateway]
        ECR[Amazon ECR]
        ALB2[ALB with ACM TLS certificate]
        WEB[ECS Fargate - Next.js]
        API[ECS Fargate - FastAPI]
        WORK[ECS Fargate - Background worker]
        DB[(Amazon RDS PostgreSQL + pgvector)]
        REDIS[(Amazon ElastiCache Redis)]
        S3[Amazon S3 - private storage]
        AUTH[AWS Cognito - authentication]
        LLM[Approved LLM provider adapter]
        CW[CloudWatch - logs, metrics, alarms]
        BUDGET[AWS Budgets - spending caps]
    end
    subgraph Auth["Identity"]
        PKCE[OIDC PKCE flow]
        COOKIE[HttpOnly SameSite cookies]
    end
    DNS -->|HTTPS| ALB2
    ALB2 -->|Port 443| WEB
    WEB -->|Private API calls| API
    API -->|DB queries| DB
    API -->|Cache ops| REDIS
    API -->|Uploads| S3
    API -->|Auth| AUTH
    AUTH -->|PKCE / cookies| API
    API -->|Provider calls| LLM
    API & WORK & WEB -->|Logs & metrics| CW
    DB & REDIS & S3 -->|Backup / cost| BUDGET
    NAT -->|Egress only| Internet
```

### 2.3 Data and model lifecycle

```mermaid
flowchart LR
    RAW[Approved raw data] --> V[Schema, license & quality validation]
    V --> Q{Valid?}
    Q -->|No| QUAR[Quarantine with reason]
    Q -->|Yes| CLEAN[Deduplicate, redact & normalize]
    CLEAN --> SPLIT[Group or time-based split manifest]
    SPLIT --> BASE[Fit baseline on training data]
    SPLIT --> MODEL[Fit NLP and embedding models]
    BASE & MODEL --> EVAL[Validation and held-out evaluation]
    EVAL --> GATE{Quality and safety gate}
    GATE -->|Pass| REG[Versioned model registry]
    GATE -->|Fail| REPORT[Error analysis and independent revision]
    REG --> SERVE[Version-pinned inference]
    CLEAN --> CHUNK[Chunk source documents with provenance]
    CHUNK --> EMB[Embed and index public corpus]
    EMB --> PG[(pgvector)]
    SERVE --> MON[Monitor errors, latency and drift]
```

---

## 3. Hosted deployment steps

### 3.1 Preconditions

| Requirement | Status |
|---|---|
| AWS account and IAM role | Must be configured |
| AWS region | Your decision |
| Domain and HTTPS certificate | Must be provisioned |
| Approved monthly budget | Must be recorded |
| LLM provider credentials | Disabled or authorized |
| Security findings resolved | Phase 10 / Phase 11 gates |

### 3.2 Infrastructure provisioning (Terraform)

```text
1. Initialize encrypted remote state
   ↓
2. Configure environment variables
   ↓
3. Terraform validate
   ↓
4. Terraform plan
   ↓
5. Review resources and estimated costs
   ↓
6. Explicit approval
   ↓
7. Terraform apply
```

| AWS service | Purpose |
|---|---|
| VPC | Network isolation |
| Public & private subnets | Controlled connectivity |
| Security groups | Network access restrictions |
| NAT Gateway | Outbound internet connectivity |
| ECR | Docker image storage |
| ECS Fargate | Frontend, backend and worker hosting |
| Application Load Balancer | HTTPS traffic routing |
| ACM | TLS certificates |
| RDS PostgreSQL | Application database and vector search |
| ElastiCache | Redis caching |
| S3 | Encrypted private storage |
| Cognito | Student authentication |
| Secrets Manager | Secure credential storage |
| CloudWatch | Logs, metrics and alarms |
| AWS Budgets | Spending alerts |

### 3.3 Application configuration

| Environment variable | Connected service | Notes |
|---|---|---|
| `DATABASE_URL` | Amazon RDS PostgreSQL + pgvector | Must target `/careerlens_staging`? and use `sslmode=verify-full` with `/app/rds.pem` |
| `REDIS_URL` | Amazon ElastiCache Redis | Use `rediss://` URL when managed cache is provisioned |
| `SESSION_SECRET` | AWS Secrets Manager | Minimum 32 random bytes |
| `OIDC_ISSUER` | AWS Cognito | Must be HTTPS |
| `OIDC_CLIENT_ID` | AWS Cognito | |
| `APP_ORIGIN` | HTTPS application domain | Trailing slash not permitted |
| `COOKIE_SECURE` | `true` | Required in production |
| `CHAT_PROVIDER` | `disabled` (staging) or approved provider | |
| `CHAT_OPENAI_KEY` | Secrets Manager | When authorized |
| `DAILY_LLM_BUDGET` | `0` (staging) or approved cap | |
| `USER_DAILY_LLM_BUDGET` | `0` (staging) or approved cap | |
| `OBJECT_ROOT` | `/app/private` (local) or S3 path (hosted) | |

### 3.3.1 Database migration

1. Create separate migration and application database users.
2. Establish encrypted database connectivity.
3. Create a database snapshot.
4. Execute the controlled migration task (`alembic upgrade head`).
5. Initialize the approved synthetic dataset.
6. Verify model checksums and vector indexes.
7. Start the API and background worker.

### 3.3.2 Secrets management

| Secret | Source | Rotation |
|---|---|---|
| `SESSION_SECRET` | AWS Secrets Manager | Manual or scheduled |
| `OIDC_CLIENT_SECRET` | AWS Secrets Manager | |
| `CHAT_OPENAI_KEY` | AWS Secrets Manager | When authorized |
| `DATABASE_URL` | Derived from RDS hostname + `/app/rds.pem` | |

### 3.4 GitHub Actions workflow

The staging workflow (`.github/workflows/staging.yml`) runs against a dedicated Linux runner labeled `staging`. It performs:

- Security scans (Trivy).
- Dependency audits (`uv audit`, `npm audit`).
- Terraform format and plan validation (mock AWS provider).
- Disposable Compose smoke test (`scripts/phase11_smoke.py`).
- Image publication with immutable SHA tags (requires approval).
- Rollout validation against approved digests.

The workflow has **no AWS role** in `verify` mode. `publish` and `rollout` modes require explicit approval and scoped IAM roles.

### 3.5 Rollback procedure

If any check fails after a new deployment:

1. ECS circuit breakers handle individual failed deployments.
2. Restore the previous compatible web/API/worker task ARNs, model and corpus as a set.
3. Re-apply the prior compatible release.
4. Collect HTTPS smoke result, task revisions, migration, synthetic model and corpus versions and timestamp privately.
5. Keep the old DB isolated until recovery is accepted.
6. Automated backup retention is seven days. Track manual snapshots separately through approved expiry.

---

## 4. Cost estimate (illustrative staging, USD/month)

| Service | Estimated cost |
|---|---:|
| ECS Fargate (one web, one API, one worker) | $54–65 |
| ALB, light LCUs and public IPv4 addresses | $27–40 |
| Single NAT, its IPv4 and low data processing | $37–50 |
| RDS db.t4g.small, 30 GiB gp3, backups | $28–47 |
| Optional ElastiCache cache.t4g.micro | $0–17 |
| ECR, S3, DNS/discovery, Secrets Manager, logs, alarms, identity and transfer | $10–35 |
| External LLM (disabled, zero requests and tokens) | $0 |
| **Total** | **$156–254/month** |

The low end assumes an existing private TLS cache. Add existing cache costs, taxes, domains, extra snapshots, runner/CI costs and excess data separately. NAT is a single point of failure and cross-AZ traffic can cost extra. The 80% actual-cost alert covers the account monthly budget but cannot stop spend.

---

## 5. Current readiness checklist

| Component | Status |
|---|---|
| Application implementation | ✅ Available locally |
| Docker production builds | ✅ Passed |
| Backend tests (unit + integration) | ✅ 128 passed |
| Terraform format and validation | ✅ Passed |
| Terraform mock plans | ✅ 6/6 passed |
| Container security clearance | ⚠️ Pending |
| GitHub staging workflow | ✅ Prepared |
| Operations runbook | ✅ Prepared |
| AWS connectivity | ⬜ Pending |
| Domain and HTTPS | ⬜ Pending |
| Cloud staging | ⬜ Pending |
| Public deployment | ⬜ Pending |

### Remaining security findings

| Image | Critical | High |
|---|---:|---:|
| API and worker | 2 | 15 |
| Frontend | 2 | 5 |

Both critical findings concern an absent Perl module. Scans were unfiltered by VEX.

### What you need before cloud deployment

| Decision | Your input |
|---|---|
| AWS account | Existing or new |
| AWS region | Your choice |
| Monthly budget | Maximum approved expenditure |
| Domain | Existing domain or new registration |
| LLM usage | Disabled or approved provider with spending limit |
| Hosting duration | Temporary or continuously running |
| Teardown policy | When resources should be shut down |
| Deployment authorization | Separate staging and production approval |

---

## 6. What I need from you before resuming cloud work

| Gate | Required before |
|---|---|
| Resolve container security findings | Rebuild and rescan images; record approved immutable digests |
| Authorize AWS staging | Provide account, region, budget and explicit approval |
| Finalize hosting configuration | Domain, HTTPS certificate, LLM provider status |
| Record maintenance operator | Separate responsibility for alerts, patching, backups, costs and incidents |
| Confirm teardown policy | When resources should be shut down |

Once these gates pass, we can proceed with verified staging and production deployment under your existing architecture.

**No AWS resources have been created, no deployment charges have been incurred, and Phase 13 has not started.** Your README and phase-by-phase prompt remain untouched. The detailed operational instructions are in this file and in the [Phase 11 operations runbook](phase-reports/phase-11.md).