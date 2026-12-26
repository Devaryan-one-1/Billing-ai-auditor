# Product requirements

## Buyer and first job

The first paid release serves Stripe-first AI SaaS and API businesses that can provide independent, itemised usage by CSV or API. The buyer is a founder or head of finance responsible for invoice accuracy. A billing engineer connects sources and explains retry semantics. A finance reviewer approves terms, investigates exceptions and records the outcome.

The pilot starts with one Stripe account per workspace and one recently closed billing period. A good design partner has stable event IDs, service-period boundaries, a signed pricing schedule and a person who can adjudicate disputed results. Tokens, requests, documents and successful tasks are separate units. A tenant may meter more than one unit on an invoice.

Stripe describes asynchronous usage aggregation, and Vayu markets both metering validation and billing execution. The commercial hypothesis is that teams keeping their current billing stack will pay for an independent check before a customer disputes an invoice. Validate willingness to pay with pilots. [Stripe usage recording](https://docs.stripe.com/billing/subscriptions/usage-based/recording-usage-api) · [Vayu platform](https://withvayu.com/)

## End-to-end workflow

1. **Connect.** An admin connects a restricted Stripe credential, selects an account and mode, imports independent usage, and maps customer, subscription item, meter and unit. Show a sample matched invoice line, rejects and unmapped records before activating a mapping.
2. **Establish terms.** Finance enters a rule or approves a contract-derived draft. Preview supported terms against a prior period. Any uncovered clause that affects the price blocks that scope.
3. **Audit.** Select account, period and currency. Show source freshness, expected customer-periods, complete invoice pages, eligible lines and exclusions. Show an explicit empty state for unavailable evidence.
4. **Investigate.** Queue filters include period, customer, direction, type, amount and status. A detail view shows expected and billed amounts side by side, applied terms, exact calculation, relevant events, retry groups and invoice revision. Link to the original Stripe invoice when one exists.
5. **Resolve.** Assign an owner, record a note, confirm or dismiss with reason, export a CSV and rerun after an external correction. Preserve previous observations. Distinguish detected exposure, reviewer-confirmed exposure and externally verified correction.

## Launch settings

Admins choose a hosted UK, EU or US region at signup. Daily audits and on-demand reruns feed a human review queue by default. A workspace admin can enable real-time alerts at launch, select severity and recipients, and disable them immediately. Live signals appear in-app and via opt-in email. The queue labels provisional evidence, confirmed monetary discrepancies and data gaps separately. The alert links to a permission-checked evidence view. A reviewer still decides how to handle it.

Schedule one audit per workspace-local date (02:00 by default, next valid time across a daylight-saving gap). On-demand runs can target one invoice or period. CSV tenants receive live signals when a file arrives. API events and optional Stripe webhooks can trigger them as evidence arrives. Display last delivery time for each source so users can see the delay between activity and observation.

| Live trigger | User sees | Effect on totals |
|---|---|---|
| A second successful attempt arrives for a once-per-task rule | Provisional retry signal with both attempts and “billing impact pending” | No exposure booked |
| A final invoice or usage close completes an eligible comparison | New or materially changed monetary discrepancy with its signed amount | One current observation per comparison |
| Connector access fails or conflicting event IDs block a close | Data-quality alert naming the source, affected period and next action | Affected scope marked incomplete |

Default the live severity filter to confirmed discrepancies and blocking data gaps. Admins may include provisional signals. Enabling alerts applies to future transitions. Coalesce repeated signals for the same case, and mark an alert superseded when evidence resolves it. In the case view, reviewers move Open → In review → Confirmed or Dismissed with reason. A correction verified by a new audit can move a case to Resolved. Reopen on a new material discrepancy and retain the earlier decision in the timeline.

## Release scope

| ID | Capability | First deliverable | Success at the point of use |
|---|---|---|---|
| F1 | Usage-to-invoice audit | Paid pilot | Finance can reproduce a signed per-line variance and identify a missing line or overdue invoice when coverage is complete. |
| F2 | Retry and duplicate detection | Paid pilot | Reviewer sees attempt IDs, the commercial billing key and whether evidence proves the cause. |
| F3 | Contract extraction | Paid pilot, with manual rule entry available | Reviewer can compare each proposed field with the source passage, edit, approve and replay. |
| F4 | Unusual spend and missing revenue | Deterministic missing revenue in pilot, statistical signals after sufficient history | Finance can distinguish a priced discrepancy from an unusual day requiring investigation. |
| F5 | Profitability | Pilot for directly attributable costs, expanded allocations later | Customer and model views disclose included costs, attribution coverage and revenue basis. |
| F6 | Infrastructure-cost forecast | Subsequent release | Operator sees a 30-day estimate by cost category, range, assumptions and backtest error. |

The billing platform owns invoice edits, collections, refunds, tax determination and accounting entries. The auditor produces findings and records decisions. Enterprise deployment, additional billing platforms and automated remediation require separate product decisions.

## Pricing and validation

Test £49, £149 and £299 per workspace per month. Offer the same correctness checks at every price. Test differentiation through included event volume, lookback and support. Publish quotas only after measuring storage, replay, model and support costs. Warn before a quota is reached and mark any uncovered period incomplete. Require opt-in for changes to subscription price.

For the first five design partners, record time from receipt of complete inputs to first reviewed audit (target one business day), adjudicated precision (target ≥90% across at least 30 reviewed monetary findings), and the share of eligible invoice value covered (target ≥95% per pilot, same currency). Report reviewed sample size, exclusions and unreviewed findings. Track gross overcharges and undercharges separately. Ask each buyer to choose a paid tier after reviewing their own close. Pricing, conversion and accuracy targets are hypotheses until measured.
