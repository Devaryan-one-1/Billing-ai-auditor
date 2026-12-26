# Data and API contracts

## Required inputs

| Source | Minimum contract | Failure or gap |
|---|---|---|
| Usage API or UTF-8 CSV | [Usage schema](contracts/usage-event.schema.json). Header names match schema properties. UTC event time, stable source/event IDs, external customer and subscription item, meter, quantity, outcome and attempt. Logical operation for task pricing, model for attribution. | Reject undeclared fields, malformed rows and negative counts. Supply row and field errors. Quarantine conflicts. |
| Usage close manifest | Source, interval, partition IDs, unique event count per partition, closed-through timestamp, producer identity and optional control quantity per meter. The CSV uploader can attest counts against a separate source report. | Unattested or failed totals keep affected periods incomplete. |
| Billing inventory | Account, mode, customer, subscription and item IDs, schedule, issue deadline, invoice ID/status/revision, full lines with currency, service bounds, quantity, price, pretax amounts, adjustments and linked credit-note items. | Draft or partial snapshots are visible as pending. Read every line page before publishing. [Stripe invoice lines](https://docs.stripe.com/api/invoice-line-item/retrieve) |
| Contract or manual terms | Text PDF or manual entry, customer and scope, effective start/end, document version, currency, billing key, eligible outcomes, unit/divisor, rate, allowance and rounding policy. | Highlight missing, conflicting and unsupported clauses. Scans go to manual review in the pilot. |
| Cost data | CSV of actual execution charges keyed by source/attempt/model and charge component, amount, currency, service date and unique provider charge ID, or approved effective-dated per-unit cost card plus resource quantities. | Mark estimates and unallocated costs. Model names alone cannot establish cost. |
| Billing trace (optional) | Link invoice line or billed batch to charged logical operations or attempts and their quantities, with source and checksum. | Can prove amount differences without naming a retry as the cause. |

Bind a source stream to an authenticated connector. Derive workspace, account and mode from that binding. Validate meter/unit and partition against the registered mapping. Store decimals as strings at financial interfaces and UTC RFC 3339 timestamps. Currency codes are uppercase. Pilot proposal supports GBP, USD and EUR in separate ledgers. CSV treats all IDs as opaque text, canonicalises quantities to integers and maps empty optional cells to absent keys. CSV and API share the same validator and idempotency namespace. Corrections require a reviewed replacement source version with an explicit supersedes link.

## Auditor service v1

All paths below are under `/v1`. Tenant members authenticate using regional OIDC sessions. Scoped, rotatable service tokens can ingest only for assigned sources. Mutation endpoints change the auditor's own state. Require an idempotency key for creates and asynchronous submissions. Reusing a key with a different body yields 409. Store request fingerprints and responses for seven days. Business object uniqueness continues after this window.

| Method and path | Actor | Request → response |
|---|---|---|
| POST /connections/stripe | Admin | Restricted credential, expected account and mode → masked connection ID, verified reads and last sync. Reject full-access keys. |
| PUT /mappings/{id} | Admin | Source identifiers, Stripe scope, unit, schedule and effective interval → version, preview coverage and conflicts. Require expected prior version on edit. |
| POST /imports | Admin or source token | Source, type (usage, costs or billing trace), byte size, checksum → import ID and short-lived upload URL. POST /imports/{id}/complete verifies bytes and queues validation. |
| POST /usage/batches | Source token | JSON object with events array (1–1,000). Schema errors reject the request with indexed errors. Valid envelope → 202 receipt. Worker reports accepted, identical and conflicting rows separately. |
| POST /usage/manifests | Source token or admin | Closed interval, partition counts and watermark → validation receipt. |
| GET /jobs/{id} | Authorised submitter or reviewer | Queued, running, partial, succeeded or failed, counts, error codes and permitted evidence links. |
| POST /contracts | Admin or reviewer | Scoped document upload reference or manual terms → versioned draft. |
| POST /contracts/uploads | Admin or reviewer | PDF size and checksum → bounded regional signed upload and private reference. |
| PATCH /rules/{id} | Reviewer | Expected draft version, field changes and reasons → revised draft and validation issues. |
| POST /cost-cards | Reviewer | Scoped model, effective interval, currency, unit/divisor, component rates and approval evidence → versioned cost card. |
| POST /rules/{id}/approve | Reviewer | Expected version, effective interval, reviewed fields and citation → immutable approved revision or 409 on overlap/stale edit. |
| POST /audits | Reviewer or admin | Invoice ID or account and period, optional snapshot cutoff → 202 with run and job IDs. |
| GET /audits/{id} | Member | Manifest summary, freshness, coverage and result cursor. |
| GET /findings and GET /findings/{id} | Member | Cursor-paged filters, or one observation with calculation, provenance and case history. |
| POST /findings/{id}/actions | Reviewer | Expected case version, disposition, reason, assignee → case version or 409. |
| GET /reports/{kind} | Member | Period, currency and optional groups → coverage plus margin, anomalies or forecast according to enabled release. |
| POST /exports | Reviewer | Filter snapshot and format → job ID and expiring scoped link after generation. |
| PUT /settings/alerts | Admin | Enabled flag, severity and region-local schedule → saved workspace policy. |
| PUT /me/notifications | Member | Per-user email opt-in and severity → saved preferences constrained by workspace policy. |
| GET /notifications/stream | Member | Server-sent events with resumable ID. GET /notifications supports cursor-based catch-up. |
| POST /webhooks/stripe/{connection} | Stripe signature | Match endpoint secret, account and mode → 2xx after durable receipt. |

Reads use opaque cursors, a default page of 100 and a maximum of 500. Errors include code, safe message, field or row, retryable flag and request ID. Use 401 for absent credentials, 403 for missing role, 404 for inaccessible object IDs, 413 for oversized files (pilot proposal 100 MiB), 422 for invalid data and 429 with Retry-After for limits. A connector permission error changes the connection to “action required” and suspends affected final comparisons.

## Stripe onboarding

Provide a restricted-key setup guide listing read access for invoices and line items, subscriptions, customers, prices and credit notes, plus schedules where required. Validate resource coverage with a read-only test sync against the pinned Stripe API version. Restrict connector egress to allowlisted GET paths. Require the customer to configure any webhook in their Stripe account. Store credentials only in the regional secret manager and show the account, mode, scopes requested and rotation status. Validate the permission template in a Stripe sandbox before release. [Stripe API keys](https://docs.stripe.com/keys)
