# Implementation tickets

[Current stage and ticket status](../status.md) · [Product specification index](README.md) · [Release gates and acceptance cases A01–A14](07-delivery.md)

## Starting and finishing a ticket

Read the current handoff, this section, the assigned ticket and its named inputs. A dependency refers to a verified behaviour or interface in the workspace. A fresh agent can pick up the ticket once those prerequisites exist. Use the normal API, worker or browser entry point to demonstrate the outcome. Keep each ticket within its stated frontend or backend ownership. Use the versioned API contract and representative responses at that boundary. Record any needed change to the other side against its owning ticket.

**Before marking any ticket done**, complete every acceptance criterion, run the named scenarios and relevant regression checks, and record the command or walkthrough with its result and evidence location. Complete the frontend checks below for every frontend ticket. Update the active ticket, affected feature and next action in [status.md](../status.md) in the same change. An outstanding criterion keeps the ticket open. Track external partner sign-off and regional launch evidence at their respective stage gates.

**For every frontend ticket**, read [UI design and handoff checks](09-ui-design.md), open the [HTML reference flow](examples/ui/index.html), and inspect the [landing](examples/ui/retro-landing.webp), [overview](examples/ui/retro-audit.webp) and [finding](examples/ui/retro-finding.webp) images together with the [original images named in the design spec](../UI%20design%20inspiration/). Use the matching reference screen for an existing route and the specified workspace patterns for additional surfaces. Before closure, compare screenshots at 320, 768 and 1440 px, exercise the primary path by keyboard, and record the comparison and any intentional differences. Verify visible focus, labelled states and amounts, and contained table scrolling at narrow widths.

## Scaffold and module ownership

The first backend and frontend tickets create their own runnable entry points. The target structure follows the [architecture](03-architecture.md). Create each path when it has a working caller.

| Target path | Owns |
|---|---|
| `apps/service/` | Python modular monolith. FastAPI routes and worker entry points authenticate, validate and invoke the same application operations. Keep backend migrations and integration tests here. |
| `apps/service/auditor/evidence/` | Accept a delivery, close a period and retrieve a versioned snapshot. Own connectors, pagination, manifests, deduplication, provenance and freshness. |
| `apps/service/auditor/audit/` | Approve terms, evaluate a pinned scope and publish or review findings. Own pricing, immutable ledger observations and case transitions. Keep model extraction behind draft creation. |
| `apps/service/auditor/reporting/` | Produce a report for a period, currency and basis. Own cost attribution, allocations, history requirements and forecast evaluation. |
| `apps/service/auditor/notifications/` | Apply alert policy and deliver a qualifying transition. Own recipient checks, coalescing, dispatch and resumable cursors. |
| `apps/web/` | Next.js, React and TypeScript routes and feature components. A typed regional API client consumes published results. Keep sample data and production session state distinct. |
| `infra/` | Repeatable regional deployment and recovery. Keep deployment configuration separate from rating and product behaviour. |
| Service Dockerfiles and `.github/workflows/` | Service owners maintain their build definitions alongside their code. Operations owns workflow permissions, release publication and regional promotion. |
| `spec/` | Product rules, interface definitions, acceptance scenarios, worked fixture and design references used by both applications. |

Keep these modules deep. For example, the audit caller supplies a scope and cutoff to run a comparison. The module resolves approved versions, applies rounding and credits, and publishes a reproducible result behind that interface. API and worker callers use the same operation. A module owns its writes and exposes results through its public operations. Keep adapters and implementation details private. Add a boundary check as each module gains a caller.

## Stage 1 · Reference audit

<a id="t01"></a>
### T01 · Backend · Close an independent usage period

**Depends on** nothing. **Read** [architecture](03-architecture.md), [interfaces](04-interfaces.md), [reconciliation](02-reconciliation.md), [operations](06-operations.md), the [usage schema](contracts/usage-event.schema.json) and [worked audit](examples/retry-audit.json).

**Deliver** the first backend scaffold around a source operator submitting a usage batch and attesting its period. Implement the service, validation worker, first PostgreSQL migration and evidence module needed for this path.

**Accept when**

- From a clean checkout, documented local commands install locked dependencies, migrate an empty database, start the API and worker, and run the slice checks. The module boundary check passes.
- Submit the fixture's five events with their defaults through `POST /v1/usage/batches`. The scoped token receives a receipt, the job reports five unique rows, and a valid manifest closes the period. An identical redelivery leaves the count at five.
- An invalid row reports its index and field. A conflicting event or failed control total keeps the affected scope incomplete after restart. A token bound to another source cannot submit on its behalf.

<a id="t02"></a>
### T02 · Backend · Explain one finalised invoice

**Depends on** T01's closed usage snapshot. **Read** [reconciliation](02-reconciliation.md), [architecture](03-architecture.md), [interfaces](04-interfaces.md), [worked audit](examples/retry-audit.json) and [A01–A06, A14](07-delivery.md).

**Deliver** a reviewer's on-demand invoice audit from an approved manual rule and effective mapping through read-only Stripe inventory to published comparisons, coverage and evidence. Use the audit module for replay. Include the fixture's direct cost and contribution in the worked-example check. General cost ingestion belongs to T06.

**Accept when**

- A reviewer can approve a versioned manual rule, start an audit through the API and retrieve its manifest, coverage and finding. A restricted-key sandbox sync verifies account, mode and complete invoice pages using allowlisted reads. Keep a reproducible fixture replay alongside sandbox evidence.
- A01–A02 reproduce 75p expected, 100p billed, one +25p finding and five costed attempts. A trace identifies the repeated operation. Removing the trace changes attribution to unverified. Missing required identity or lookback withholds the affected comparison.
- A03–A06 cover overdue versus pending, allowances and rounding, period boundaries, linked credit replay, partial pages, duplicate inputs and out-of-order publication. A14 separates currencies and exposes unsupported adjustments and exclusions. Return both coverage measures and preserve prior observations.

<a id="t03"></a>
### T03 · Frontend · Walk from the public sample to invoice evidence

**Depends on** T02's audit and finding response shapes. **Read** the mandatory frontend references above, [product workflow](01-product.md), [reconciliation](02-reconciliation.md), [interfaces](04-interfaces.md) and [worked audit](examples/retry-audit.json).

**Deliver** the first web scaffold through the approved landing → audit overview → finding journey. Keep the public sample available without credentials. A workspace audit route reads the published API shape through the web client.

**Accept when**

- A clean checkout can install locked web dependencies, run the app and pass its build and route checks with documented commands. The public route reproduces the approved landing and the sample walkthrough works by keyboard.
- The overview and finding show 75p expected, £1.00 billed and +25p overcharged. A reviewer can expand the billed IDs and inspect a4/a5, the approved rule and invoice line. Opening a workspace result shows its own cutoff and evidence.
- Compare all three routes against the specified images. Incomplete evidence displays a reason and an unknown amount. Verified zero displays as zero. Complete the shared visual checks.

## Stage 2 · Design-partner pilot

<a id="t04"></a>
### T04 · Backend · Run and adjudicate a workspace close

**Depends on** T01–T02. **Read** [product workflow](01-product.md), [architecture](03-architecture.md), [interfaces](04-interfaces.md), [operations](06-operations.md) and [A03, A06, A12](07-delivery.md).

**Deliver** a regional admin and reviewer's recurring close through the service. Extend the reference path with regional OIDC, restricted connection lifecycle, mapped CSV imports, scheduled runs, case actions and exports.

**Accept when**

- Two workspaces can onboard through their regional sessions. An admin previews matched and rejected rows before activating a mapping. CSV and API share validation and deduplication. A revoked Stripe credential marks the scope stale and blocks affected final comparisons.
- One run starts per workspace-local date across a daylight-saving transition. On-demand reruns preserve previous observations. Reviewers can filter findings, assign, confirm or dismiss with a reason, export a scoped CSV, and verify or reopen a case after an external change.
- Concurrent stale edits return 409. Exports are formula-safe and expire. A two-tenant check with colliding IDs covers API, jobs, stored evidence and signed exports. Viewers cannot approve terms or adjudicate findings.

<a id="t05"></a>
### T05 · Backend · Turn a contract passage into an approved rule

**Depends on** T02's manual approval and replay, T04's regional access. **Read** [contract interpretation and evaluation](05-intelligence.md), [interfaces](04-interfaces.md), [operations](06-operations.md), [decision register](08-decisions.md) and [A07](07-delivery.md).

**Accept when**

- A scoped text PDF produces a versioned draft. Each material field links to a validated page and excerpt. A07 retains the per-1,000 divisor and blocks the unsupported pooled minimum. Unreadable documents, model outages and ambiguous clauses have a manual review path.
- An authorised reviewer previews, edits and approves supported terms. An amendment records precedence, schedules affected reruns and preserves earlier approvals. A stale, overlapping or unauthorised approval fails.
- Record held-out family results for the specified 50+ labelled examples against the proposed extraction gates. For assisted investigation, factual claims cite authorised evidence, amounts come from the ledger and insufficient evidence yields “cause unverified”. Enable model processing only for a region with an approved endpoint.

<a id="t06"></a>
### T06 · Backend · Explain one customer's usage contribution

**Depends on** T02's ledger and T04's import path. **Read** [cost input and reports](04-interfaces.md), [profitability](05-intelligence.md), [worked audit](examples/retry-audit.json) and [A01, A09, A14](07-delivery.md).

**Accept when**

- A reviewer imports actual provider charges or approves a dated cost card and requests a customer/model report. The fixture returns 75p direct cost, 25p billed contribution, 25% billed margin and zero expected contribution.
- A09 and A14 cover failed attempts, missing tags, replacement of estimates, partial cost feeds, currency separation and undefined percentages. Model rows plus unallocated reconcile exactly to the customer total. Return revenue basis, excluded fees, attribution coverage and estimated share.

<a id="t07"></a>
### T07 · Frontend · Prepare a workspace for its first close

**Depends on** T03's web scaffold, T04's onboarding and T05's contract API. **Read** the mandatory frontend references, [product workflow](01-product.md), [interfaces](04-interfaces.md), [contract interpretation](05-intelligence.md) and [regional boundary](06-operations.md).

**Accept when**

- An admin chooses a region before upload, connects the restricted account, sees test/live mode and freshness, and previews matches, rejects and field-level remediation before activating mappings. Show the selected workspace, region and environment.
- A reviewer can upload terms or enter them manually, inspect cited fields alongside the source, review a prior-period preview, correct a draft and see the approved revision. Ambiguity, unavailable extraction and stale edits have actionable states. Complete the shared visual checks for Sources and Contracts.

<a id="t08"></a>
### T08 · Frontend · Review and resolve a period close

**Depends on** T03's evidence pages, T04's case API and T06's margin report. **Read** the mandatory frontend references, [product workflow](01-product.md), [interfaces](04-interfaces.md), [profitability](05-intelligence.md) and [delivery gates](07-delivery.md).

**Accept when**

- A reviewer can run an audit, filter the queue, inspect evidence, record an owner and disposition, export and rerun. Returning from a finding preserves filters and position. The timeline distinguishes detected, confirmed and externally verified amounts. A stale edit offers a reload.
- Running, partial, empty and failed closes show the correct prior cutoff, coverage and next action. A viewer sees permitted controls. The Reports screen explains billed and expected revenue, costs, unallocated amounts and undefined margin. Exercise the journey on the pilot API and complete the shared visual checks.

## Stage 3 · First paid launch

<a id="t09"></a>
### T09 · Backend · Notify a member about a new billing transition

**Depends on** T04's workspace close and case history. **Read** [alert settings and triggers](01-product.md), [execution and recovery](03-architecture.md), [notification contracts](04-interfaces.md), [operations](06-operations.md) and [A06, A11–A12](07-delivery.md).

**Accept when**

- Enabling live alerts applies prospectively to qualifying transitions from imports, API events and signed Stripe webhook receipts. Replayed or reordered deliveries coalesce. Repeated successes can produce one provisional signal with zero booked exposure. Resolution supersedes the signal.
- A11–A12 pass for resumable in-app delivery, cursor catch-up, severity, verified member email opt-in, dispatch-time disable and revoked membership. Daily audits continue with alerts disabled. Record receipt-to-stream and receipt-to-email-provider latency for T11.

<a id="t10"></a>
### T10 · Frontend · Configure and follow a live alert

**Depends on** T08's workspace and T09's stream and preferences. **Read** the mandatory frontend references, [launch settings](01-product.md), [interfaces](04-interfaces.md) and [A11–A12](07-delivery.md).

**Accept when** an admin can toggle live delivery and severity, a member can change email opt-in, and a notification opens the permitted evidence and observation time. Distinguish provisional signals, monetary discrepancies and gaps in text. A disconnect resumes or falls back to polling. New rows preserve keyboard focus and review order until accepted. Recheck daily-only, disabled and revoked-session states and complete the shared visual checks.

<a id="t11"></a>
### T11 · Backend and operations · Recover a tenant's close in its home region

**Depends on** T04–T06 and T09. Use released web builds from T08 and T10 for launch verification. **Read** [regional architecture and load envelope](03-architecture.md), [operations and targets](06-operations.md), [release gates and A12–A13](07-delivery.md) and [open launch decisions](08-decisions.md).

**Accept when**

- Repeatable infrastructure deploys the same application to UK, EU and US. A synthetic close in each region produces the same ledger. Verify region selection, tenant isolation including streams and exports, vendor location, retention, deletion and absence of cross-region payload fallback.
- Demonstrate the [Docker build and release workflow](06-operations.md#docker-builds-and-releases). A pull request builds and tests the service against temporary PostgreSQL. A release publishes the tested image, and deployment records tie each region to its digest.
- Restore a regional backup, reapply deletions and replay pinned inputs. Verify hashes, counts and money. Measure recovery, scheduled and interactive audits, and alert latency under the specified pilot load, including model outage. Record measurements against the targets in operations.
- Record the canary and rollback exercise, redacted monitoring evidence and named operational owners. Paid-launch sign-off additionally requires the Stage 2 partner close and measured pilot coverage and precision from [product requirements](01-product.md).

## Stage 4 · Historical analytics

<a id="t12"></a>
### T12 · Backend · Explain historical costs and their 30-day outlook

**Depends on** T06's reconciled cost reports. **Read** [analytics and evaluation](05-intelligence.md), [report contracts](04-interfaces.md) and [A08–A10, A14](07-delivery.md).

**Accept when**

- Reports allocate additional evidenced costs on named bases and reconcile customer, model and unallocated rows. A08 yields one explained spike after 28 complete baseline days. Incomplete days and replay cannot inflate episodes or audited exposure.
- A10 returns a 30-day category forecast, rate and volume assumptions, baseline backtest error and exclusions. Require eight complete weeks for the baseline and 20 historical origins for an empirical range. Withhold unsupported categories and ranges. Record held-out performance and keep forecasts outside the ledger.

<a id="t13"></a>
### T13 · Frontend · Investigate a cost spike and inspect the forecast

**Depends on** T08's report UI and T12's historical reports. **Read** the mandatory frontend references, [analytics](05-intelligence.md), [interfaces](04-interfaces.md) and [A08–A10](07-delivery.md).

**Accept when** an operator can select period and currency, inspect an episode's measured cost, baseline and contributors, and explore a 30-day rate or volume scenario with assumptions and error. Show attributed and unallocated costs, last complete day, exclusions and unavailable-history/range states. Distinguish measured and forecast values with labels, line styles and a table alternative. Verify A08 and A10 response states in the browser and complete the shared visual checks.
