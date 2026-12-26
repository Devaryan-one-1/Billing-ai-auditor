# Delivery plan and acceptance

## Sequence and release gates

| Milestone | Deliverable | Exit evidence |
|---|---|---|
| 1 · Reference audit | Schema, independent usage import, approved manual rule, Stripe sandbox snapshot, deterministic ledger, evidence view | Finance can reproduce the worked audit and explain every amount. Replay and missing-data cases pass. |
| 2 · Design-partner pilot | Secure regional onboarding, CSV/API and cost ingestion, daily/on-demand jobs, contract review, findings and export | A partner reviews one complete billing cycle. Every unsupported line and data gap is visible. |
| 3 · First paid launch | UK, EU and US hosted stacks, live toggle, in-app and opt-in email, cost views, operational ownership | Each region passes load, alert, isolation, vendor-location and restore gates. Verify identical engine output across regions. Pilot sign-off covers fit, monetary coverage and adjudicated precision. |
| 4 · Historical analytics | Spend detector, expanded cost allocation, forecast and evaluation reports | Sufficient complete history, held-out backtests and contribution totals that reconcile by model and customer. |

## Acceptance scenarios

For the first paid launch, capture a successful GitHub Actions build and test run, its source revision and the published image digest. Verify that staging and each production region use that digest for the same service release. Record the digest used in the rollback exercise. [Docker builds and releases](06-operations.md#docker-builds-and-releases)

| Case | Given and action | Required result |
|---|---|---|
| A01 · F1/F2/F5 | Run the [worked audit](examples/retry-audit.json), then deliver e5 again. | Three billable tasks, five costed attempts, £0.25 excess billed, one finding, £0.25 billed contribution. Same output on replay. |
| A02 · F2 | Remove billed operation trace, then separately remove required logical keys. | First audit still proves excess price/quantity, labels retry cause unverified. Second reports insufficient evidence for the affected scope. |
| A03 · F1/F4 | Three eligible tasks at £0.25, no actual line. Vary invoice availability, grace period and source completeness. | A complete overdue scope shows −75p. A draft or missing manifest is pending or incomplete with no quantified exposure. Parent and line amounts count only once. |
| A04 · F1 | Charge £0.005 per request. Test two requests, five included requests, period-end boundary and effective-date ambiguity. | Two paid units total 1p with aggregate half-up rounding. Two units under the allowance cost 0p. A boundary event moves to the next period. Ambiguous terms block comparison. |
| A05 · F1 | Apply a linked pretax 25p credit to the sample, then re-import the same credit. | Original excess 25p, adjusted variance 0p, one application, retained earlier observation. |
| A06 · F1 | Replay a page after timeout, vary webhook order, submit conflicting event ID and interleave older and newer runs. | Complete snapshot once, no duplicate exposure. Conflict marks coverage incomplete. Latest valid generation remains current. |
| A07 · F3 | Upload a pricing exhibit with a per-1,000-token divisor and an unsupported pooled minimum. | Cited draft includes divisor. Pricing affected by the minimum remains blocked. Extractor outage permits manual entry, and an unauthorised user cannot approve. |
| A08 · F4 | Feed 28 equal-cost days and one spike above the configured floor. Repeat the last input. | One explained episode, no monetary leakage entry. An incomplete day cannot create a confirmed cost spike. |
| A09 · F5 | Cost a failed attempt, omit a model tag and replace an estimate with an actual. | Failed attempt costs persist, unallocated remains visible, latest total includes the cost exactly once. |
| A10 · F6 | Forecast a stable weekday workload, then remove recent history or introduce an unpriced model. | Horizon totals equal category totals, display baseline error, mark missing category or history. No fabricated range. |
| A11 · Alerts | With default settings ingest a repeated success. Enable live alerts and provisional signals, ingest a new repeated operation, then replay it. Disable before a queued email. | Daily queue remains active. New provisional alert appears once in-app with no monetary exposure. Email requires opt-in. Suppress queued sends after disable. No historical notification storm. |
| A12 · Regional isolation | Two tenants share provider IDs in different regions. Request another tenant's evidence and revoke an active member. | Regional routing, jobs, exports, stream and links enforce membership. Revoked sessions stop receiving alerts. No cross-region fallback processes payloads. |
| A13 · Operations | Restore a regional backup and replay from source cutoffs. Exercise peak traffic while extraction is unavailable. | Recovery and latency meet the stated targets. Hashes, counts and reference ledger agree. Audits using approved rules continue. |
| A14 · Financial boundaries | Submit mixed currencies, separable fixed fees, unsupported discounts and a zero-revenue customer. | Currency totals remain separate, exclusions are visible, affected comparisons block and undefined margin is labelled. |

## Partner discovery packet

No partner data is available yet. Use synthetic inputs during implementation. Ask each prospective partner for a **redacted, complete closed service period** with a finalised invoice and all its lines, relevant credit notes, one pricing schedule and applicable amendments, usage with stable event/attempt/logical IDs and timezone, and an independent control count. Include expected invoice issue dates, model/provider cost records and a known-good or known-incorrect case with the finance owner's expected answer. Request a billed attempt trace if they want confirmed retry attribution.

Collect event volume and burst rate, maximum invoice size, normal delay for late usage, live alert urgency, preferred region, retention and email restrictions. Ask which currencies and contract features account for the largest share of billed value. Receive approved samples through the selected regional upload process. Use the first close to decide whether the supported pricing rules cover enough value to justify charging that partner.
