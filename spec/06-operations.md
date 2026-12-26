# Production security and operations

## Regional boundary

Deploy a complete hosted stack in each of the UK, EU and US before paid launch. Region selection precedes data upload. List the physical hosting region and approved subprocessors in onboarding. Store and process tenant payloads, keys, logs, application backups and ML inputs in the chosen region. Use multi-AZ recovery within each region. Fail closed on loss of the home region and show degraded status. A region move requires an explicit customer migration plan with verified export, import and source expiry.

Regional hosting applies to the auditor's systems. Document external data flows to the customer's Stripe account, identity provider, email recipient and any model provider. Use a regional transactional-email service, generic subject and opaque link. Disclose that delivery crosses into the recipient's mail system. Verify regional processing and retention terms for each vendor before enabling it. Keep manual contract entry available if a region lacks an approved model service. Review processor agreements, retention and incident contacts with qualified advisers before taking customer documents.

## Control ownership

| Risk | Production requirement | Verification |
|---|---|---|
| Cross-workspace access | Bind server-verified membership to all reads, writes, queue jobs, SSE, caches and signed exports. PostgreSQL policies cover tenant tables, with a non-owner runtime role, forced RLS as appropriate and a separate migration role. | Exercise two tenants with colliding external IDs across every access path, including stale links and pooled DB connections. [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) · [OWASP multi-tenant security](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html) |
| Credential misuse | Regional secret manager, TLS, encryption at rest, restricted read credential and code-level Stripe GET allowlist. Admins manage secrets, reviewers approve terms and findings, viewers read. Require MFA for privileged users. | Inspect sandbox request logs and cloud roles. Rotate and revoke a credential during a sync. |
| Excess collection | Accept only declared fields. Exclude prompts, completions, payment credentials and end-user emails from usage. Redact request bodies and contract text from application logs and traces. | Inspect sample observability payloads, import rejects and exports. |
| File and model input | Private upload, byte and page limits, isolated parser, malware scan, escaped display and formula-safe CSV export. Model endpoints receive least-data excerpts and cannot invoke tools. | Test malformed files, oversized batches, spreadsheet formulas and clauses that attempt to instruct the extractor. |
| Unauthorised changes | Log actor, region, workspace, resource, time and before/after revision for mapping, rule approval, alert settings, connector changes, exports and case actions. | Reviewer can reconstruct a decision and detect an unexpected settings change. Restrict audit-log modification to retention jobs. |

**Proposed retention.** Raw usage files and contract extraction scratch data expire after 90 days and 24 hours respectively. Keep normalised usage, relevant invoice snapshots, approved contract evidence and manifests for 13 months after the audited period, extending active contract evidence until 13 months after last use. Exports expire after 24 hours, access links after 10 minutes, operational logs after 30 days and backups after 35 days. Show the earliest reproducible period before each run. Delete on verified workspace closure within 30 days in live systems, with backup expiry bounded by the backup window. Reapply deletion records after any restore. Confirm these windows against customer requirements and cost before contract signature.

## Docker builds and releases

Keep each Dockerfile beside its service in the GitHub repository. The planned backend path is `apps/service/Dockerfile`. GitHub Actions reads workflow YAML from `.github/workflows/` at the project root.

| Stage | What runs and where |
|---|---|
| Local development | Build from the checked-in Dockerfile on a developer machine. Use synthetic fixtures and local PostgreSQL for service tests. |
| Pull request | A standard GitHub-hosted Linux runner builds the image and runs the service tests against temporary PostgreSQL. Use read-only repository permissions. This job requires no AWS environment or deployment credentials. |
| Release | Build and test the release revision, then publish that same image to the recommended GitHub Container Registry (`ghcr.io`). Give the publishing job package-write permission and record the source revision and image digest. [GitHub image publishing](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images) |
| Deployment | Configure regional ECS Fargate tasks to pull the release by digest. Promote the tested digest from staging to production. For a private image, supply read-only registry credentials through the regional secrets manager. Retain the previous release digest for rollback. |

Standard GitHub-hosted runners are free for public repositories. For private repositories, budget against the account’s included compute allowance. Track registry usage and AWS runtime costs separately. [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

## Service objectives and operations

Proposed launch targets apply per region. Measure monthly API availability at 99.9%. Target completion of 99% of daily audits within one hour of scheduled start at specified pilot load. Show incomplete source coverage separately from execution failures. For live alerts, target in-app visibility p95 ≤60 seconds and email-provider acceptance p95 ≤2 minutes from durable receipt of qualifying evidence. Measure recipient delivery separately where available. For interactive reruns target p95 ≤2 minutes for a single ≤1,000-line invoice with inputs already ingested.

Monitor sync lag, oldest queued job, rejected imports, uncovered invoice value, unresolved mappings, calculation version, repeated webhook events, extraction spend, notification backlog, bounces and region health. Give operators a dashboard for each region and a redacted run ID in every error. Route alerts for missed daily runs, growing live backlog or database replication lag to the on-call engineer.

| Incident | Operator response and exit condition |
|---|---|
| Stripe outage, rate limit or missed event | Back off per account, retain the last good snapshot, mark current scope stale and replay the cursor overlap after recovery. Exit when full inventory and lines verify. |
| Bad rule or engine release | Stop affected publications, preserve evidence, roll back the worker or revoke the rule version, rerun pinned inputs and supersede incorrect observations. Notify affected reviewers of changed findings. |
| Queue or notification failure | Replay from outbox or dead-letter queue with stable identities. Confirm run totals and recorded delivery status before closing. |
| Regional outage or data loss | Restore to the same region using encrypted backups and point-in-time recovery. Proposed RPO ≤15 minutes and RTO ≤4 hours for recoverable infrastructure failures. Full-region outage duration depends on regional recovery. Reconcile retained receipts with source inventories after restore. |
| Suspected tenant exposure | Restrict affected access, revoke tokens, preserve regional audit evidence, assess scope with the incident lead and follow agreed customer notification procedures. |

Use separate dev, stage and production accounts and secrets. Deploy immutable images with locked dependencies and vulnerability scans. Apply backward-compatible schema migrations before rolling workers. Canary each region with synthetic accounts. Practise rollback and restore before launch and quarterly. Assign named on-call, security and finance-domain owners before the first paid tenant.
