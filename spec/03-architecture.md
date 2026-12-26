# Architecture and technology choices

Deploy the same regional application in the UK, EU and US at launch. Each workspace belongs to one region. Recommended AWS locations are London, Frankfurt and Northern Virginia. Provision a regional stack from the same Terraform modules and container images. The selection screen routes the browser to a regional hostname. Keep usage, invoices, contracts, users, credentials, findings, job payloads, logs and backups in the selected region. A global directory, if needed, stores only a random workspace handle and routing region.

```mermaid
flowchart LR
  U[Finance and engineering] --> W[Regional Next.js app]
  W --> A[FastAPI]
  S[Stripe] -->|Optional webhooks| A
  G[Usage API or CSV] --> A
  A --> P[(PostgreSQL)]
  A --> O[(Object storage)]
  P -->|Transactional outbox| Q[Regional job queues]
  Q --> J[Python workers]
  J -->|Allowlisted GETs| S
  J --> O
  J --> P
  J -->|Approved contract excerpts| L[Regional model endpoint]
  P -->|Alert outbox| N[In-app stream and email worker]
```

| Layer | Recommended implementation | Reason |
|---|---|---|
| User interface | Next.js, React, TypeScript, server-sent events for live alerts | The evidence view, line-item drilldown and live queue share one regional session. Reconnect by cursor and fall back to polling. |
| Application and workers | Python, FastAPI, Pydantic, SQLAlchemy and Alembic in a modular monolith | One versioned rating library serves replay, batch and event-triggered jobs. Separate API, ingestion, audit and extraction worker processes allow independent scaling. |
| Authoritative store | Managed PostgreSQL with row-level security, temporal versions, unique keys and transactional outbox | Charge comparison, approval, case history and notification state need atomic writes. |
| Bulk evidence | Regional S3 with encryption, versioning and lifecycle policies | Retain source snapshots, import manifests, contract versions and exports. PostgreSQL owns their metadata and release visibility. |
| Container builds | Versioned Dockerfiles in GitHub, GitHub Actions for builds and tests, GitHub Container Registry (`ghcr.io`) recommended for release images | Developers can build the same image locally. A release digest identifies the exact image tested and deployed. |
| Jobs and deployment | Regional SQS, dead-letter queues, scheduler, ECS Fargate, multi-AZ database and Terraform | AWS is the recommended runtime for hosted development, staging and production. Deploy and roll back each region independently. |
| Analytics | PostgreSQL partitions initially, ClickHouse as a derived regional analytical store when measured | Avoid paying for three additional clusters before load justifies them. Benchmark when 30-day analytics exceed 3 seconds p95 or ingest competes with audits. Add only if replayed aggregates agree with the ledger. |
| Intelligence | Provider-neutral structured-output adapter to a region-approved model, Python statistics and baseline forecasting | Model choice can change without changing approved prices. Benchmark extraction quality and cost on representative contracts. |

## Storage and transaction boundaries

| Records | Identity and invariants |
|---|---|
| Workspace, membership, connector, subscription mapping | Every business FK includes workspace. A connector binds one provider account, environment and secret reference. Mappings have effective intervals and source versions. |
| Import, event, attempt, manifest | Unique source/event within workspace. Hash canonical business payload. Record parse errors and completeness separately from accepted events. Raw source and receipt timestamps support replay. |
| Contract, clause, rule version, cost card | Bind document version and page span. Approval records reviewer, time, scope and effective dates. Prevent overlapping active rules of equal precedence. |
| Invoice, line and credit snapshot | Provider account, mode, resource ID and revision. Last successful full line enumeration controls snapshot visibility. Preserve original currency and line attribution. |
| Audit run, comparison, finding, case action | Run manifest pins inputs. A uniqueness constraint on run and comparison grain prevents duplicate observations. Case actions are append-only, actor-stamped and independent of reruns. |
| Alert preference, delivery, cost allocation, forecast | Version cost bases and model inputs. Unique delivery per workspace, observation transition, recipient and channel. Live views show last successful refresh. |

## Execution and failure recovery

1. Validate regional tenant context. Persist a receipt and an outbox entry in one transaction. For files, stage under a private object key, validate and checksum before committing the manifest. Sweep unreferenced staged objects after a short TTL.
2. Jobs carry references and workspace context. Workers recheck access, claim a renewable lease and write idempotently. Only advance an upstream cursor after all fetched pages and the new snapshot commit. Retry transient faults with backoff and jitter. Park permanent schema errors for operator review.
3. The daily scheduler sweeps invoices and credit notes with overlap and periodically re-enumerates historical revisions. The optional webhook path verifies the raw-body signature, durably records the provider event ID and acknowledges quickly. A worker refetches the authoritative resource. Deduplicate deliveries, tolerate out-of-order events and keep the daily sweep active. [Stripe webhooks](https://docs.stripe.com/webhooks)
4. Allocate a monotonic input generation per affected scope. Coalesce bursts, pin a manifest, calculate in staging, then atomically publish completed comparisons, coverage and alert decisions. An older generation finishing later cannot supersede a newer generation. A rerun with identical inputs returns equivalent monetary results.
5. Save a durable in-app notification before broadcasting. Email only to verified, opted-in workspace members. Recheck membership and preferences at dispatch, record delivery attempts and suppress duplicate sends using provider idempotency where supported. Surface ambiguous delivery states for review.

**Scaling assumption for the pilot.** Size each region for ten active workspaces, one million usage rows per workspace per month, 100 rows/second bursts per tenant and 10,000 invoice lines per monthly close per tenant. Apply per-tenant queue and upload limits. Measure real distributions during onboarding. These are load-test inputs, not contracted quotas.
