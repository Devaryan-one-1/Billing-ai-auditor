# AI Billing Auditor · Project status

**As of 2026-12-25 · Stage 1 of 4, reference audit · T01 complete, T02 ready**

Finance should be able to open a closed Stripe invoice, reproduce what the customer owed from independent usage and approved terms, and trace the difference to evidence. Stripe access is read-only. The auditor calculates amounts deterministically. Finance decides what to do with a finding.

**Handoff.** T01 closes the synthetic November period through the source API and validation worker. Its immutable snapshot contains five executions. No ticket is active. Next, start [T02 — explain one finalised invoice](spec/tickets.md#t02) and use the snapshot, approved terms and read-only Stripe evidence to establish what was owed. The [service guide](apps/service/README.md) documents setup, commands and the evidence interface.

## Release progress

| Stage | State | Evidence required to advance |
|---|---|---|
| 1 · Reference audit | In progress · T01 complete, T02 ready, T03 waiting for T02 | Finance traces three billable tasks and five executions to 75p expected, £1.00 billed and one +25p finding. A read-only Stripe sandbox sync, replay and incomplete-evidence cases pass. |
| 2 · Design-partner pilot | Planned · T04–T08 | A partner reviews one complete closed period, including exclusions, unsupported lines and data gaps. Partner inputs and review are outstanding. |
| 3 · First paid launch | Planned · T09–T11 | UK, EU and US pass the regional gates, including identical ledger output, isolation, alert delivery, load and restore. Finance signs off pilot coverage and adjudicated precision. |
| 4 · Historical analytics | Later · T12–T13 | Complete historical inputs support spend detection and forecast evaluation. Customer and model allocations reconcile. |

## Feature and ticket status

T01 is complete. T02–T13 are unstarted. Prerequisites are listed in the [ticket guide](spec/tickets.md).

| Feature or launch capability | Current state | Tickets |
|---|---|---|
| F1 · Compare usage to invoice | Independent usage ingestion, period attestation, scoped jobs and snapshot replay verified. Invoice comparison and production UI pending. | T01–T04, T07–T08 |
| F2 · Identify billed retries | Fixture includes the trace for attempts a4 and a5. Detection and evidence drill-down unstarted. | T02–T03, T08 |
| F3 · Approve contract terms | Manual pricing and cited extraction specified. Both unstarted. | T02, T05, T07 |
| F4 · Find missing revenue and unusual spend | Deterministic missing-line and overdue-invoice checks planned for Stage 1. Statistical spend detection deferred to Stage 4. | T02–T03, T08, T12–T13 |
| F5 · Explain customer and model margin | Direct-cost example available. Pilot reporting unstarted. Expanded allocations deferred to Stage 4. | T02, T06, T08, T12–T13 |
| F6 · Forecast infrastructure cost | Deferred to Stage 4, subject to complete history and backtests. | T12–T13 |
| Regional onboarding, scheduled audits and reviewer decisions | Source-bound tokens and database isolation verified for usage. Regional onboarding, scheduling and review remain planned. | T01–T02, T04, T07–T08, T11 |
| Optional live alerts | Specified. In-app delivery, opt-in email and preferences unstarted. | T09–T11 |

**External inputs.** Synthetic evidence is sufficient to begin. The pilot needs a redacted closed period, independent control counts, applicable terms and a finance reviewer. Regional model eligibility, operational owners and commercial targets remain open for launch. Confirmed decisions and proposed defaults are recorded in the [decision register](spec/08-decisions.md).

## Major changes

- **2026-12-25** — Completed T01. From `apps/service`, `python -m unittest discover -s tests -t . -v` passed 26 offline checks including the module boundary and isolated A/B replay. `python -m unittest tests.postgres_acceptance -v` passed 12 checks on a private PostgreSQL 18.7 cluster, including empty-database migration, row-level isolation, a live API request and a separate worker process. The fixture closed with five unique rows after redelivery. Conflict and failed-control cases stayed incomplete after service reconstruction. [Pipeline scenarios](apps/service/tests/pipeline/test_usage_close.py) · [PostgreSQL acceptance](apps/service/tests/postgres_acceptance.py)

- **2026-12-22** — Established the implementation baseline and ticket order against the existing four release gates. The worked audit and approved visual references are the starting evidence.

**Maintenance.** Update this file when a ticket starts, materially changes scope, becomes blocked, resumes or passes acceptance. Record the current ticket, next action, affected feature state and any blocker. On completion, link to reproducible acceptance evidence. Add history entries for delivered capabilities, stage transitions and decisions that change the build. Keep routine fixes and session notes in their normal development records.
