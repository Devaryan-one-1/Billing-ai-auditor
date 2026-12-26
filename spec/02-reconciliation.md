# Deterministic reconciliation

## Evidence and scope

The comparison unit is workspace, Stripe account and mode, customer, subscription item, meter, currency and service period. Map by explicit identifiers and effective dates. Multiple invoice lines can form one group. Consume each line once and preserve its contribution. Overlapping mappings, ambiguous bundled lines and incompatible currencies return an incomplete result.

1. Freeze source snapshot IDs, completeness manifests, approved rule and mapping versions, invoice and credit-note revisions, cost-card version, engine version and evaluation cutoff in a run manifest. Event time determines service period. Receipt time determines what was known at cutoff.
2. Use half-open service intervals `[start, end)` internally. Derive them from the contract billing timezone and anchor, then convert to UTC. The connector records and converts each provider field's end-boundary convention once. A timestamp at the next start belongs to the next interval.
3. Require a usage manifest covering the interval, all declared partitions, authoritative counts and a closed-through watermark. Compare accepted unique rows against control totals after accounting for identical redeliveries. Rejected rows, conflicting IDs, missing pages or stale mappings block affected groups. If their scope is unknown, block the whole import period. An empty file alone cannot establish zero usage.
4. Independently enumerate expected customer-periods from effective subscriptions, billing schedules, terms and usage. Enumerate actuals from finalised invoices, including zero-usage accounts with an actual line. Use the union. A missing invoice requires a known issue deadline, elapsed configurable grace (proposed 48 hours), completed invoice inventory and closed usage. Drafts, unsettled syncs and periods before the deadline stay pending. Stripe processes usage asynchronously. [Stripe usage recording](https://docs.stripe.com/billing/subscriptions/usage-based/recording-usage-api)

## Three identities

| Identity | Grain | How it affects a calculation |
|---|---|---|
| Delivery | Workspace, source and event ID | Identical business payload on replay contributes once. A different payload for the same ID creates a conflict requiring review. |
| Attempt | Individual provider or application execution within a meter | Keep failed attempts and retries for cost. One attempt can have separate input and output token rows. |
| Billable operation | Approved business key within customer, meter and applicable contract scope | For a successful-task rule count one success per logical task. A per-request contract may charge every accepted attempt. |

The meter rule declares aggregation and outcome filter. Under a successful-task rule a later successful retry with the same logical key contributes zero incremental tasks, including across a period boundary (assign the task to its first qualifying success). Missing keys or insufficient lookback block classification. Time proximity alone cannot establish duplication. Aggregated invoices can prove an excess quantity. Attribute the excess to a retry only when billed itemisation or a billing trace ties that excess to a specific repeated operation. Candidate reasons share one monetary variance.

## Price and compare

The pilot supports monthly, per-unit, single-currency lines and an optional included quantity resetting each billing period. Express per-thousand token prices through an explicit unit divisor. Each approved rule declares scope, unit, effective dates, aggregation, outcome filter, rate, divisor, allowance, rounding mode and rounding stage. The pilot supports rounding once per matched line group only where equivalent to invoice rounding. Invoices rounded per component need a separately mapped group for each component. Multiple effective prices within a group require separately identifiable segments and explicit allowance allocation. Otherwise mark the group unsupported.

Use exact decimal or rational arithmetic. Keep counts integral and decimal rates as strings, with no binary floating-point conversion. For aggregated eligible quantity Q, allowance A, price P and divisor D, the unrounded amount is `max(0, Q − A) × P / D`. Apply the approved rounding mode to the currency exponent at the contracted stage. Use signed integer minor units for final amounts. GBP has two decimal places in the pilot. Never assume all currencies have two.

Compare the expected pretax usage charge to equivalent finalised pretax usage lines. Keep tax, fixed fees, account balance, credits, payments and refunds as separate components. A linked pretax usage credit note reduces the adjusted billed amount exactly once. Show original and adjusted variance. A refund alone establishes a cash movement. Unsupported discounts, proration, minimum commitments, shared allowances, graduated tiers or unallocated adjustments affecting the comparison mark that group unsupported. A fixed subscription fee separable from usage can be excluded with its amount and reason shown in coverage.

**Signed variance = adjusted billed minor units − expected minor units.** Positive is overcharged, negative is undercharged, zero is matched. Exact minor-unit equality is the default. A notification threshold can suppress a small alert while preserving the ledger entry. Report directions separately by currency. For a closed missing invoice or line, actual is zero. For incomplete evidence, expected or actual can be unknown and exposure is withheld. Voids and replacements trigger a new snapshot that follows the replacement chain and excludes voided amounts.

## Findings and coverage

Assign a stable discrepancy key from the comparison grain and discrepancy family. Each run writes an immutable observation with quantities, original and adjusted amounts, inputs, cutoff and provenance. Group diagnoses such as missing line, missing invoice, excess usage or wrong price under that exposure. Never add a parent missing invoice to its child line exposures. Aggregate only the latest published observation per grain at the selected cutoff. Retain superseded observations for historical views.

Use two coverage metrics. Invoice-value coverage is absolute pretax in-scope finalised line value with completed comparisons divided by all absolute in-scope finalised line value, counting unsupported usage lines in the denominator. Expected-scope coverage is completed customer-period groups divided by expected groups, including missing invoices. Publish excluded lines, values, counts and reasons alongside both metrics. A zero denominator displays “no eligible basis”. Partial runs can publish completed groups if their inputs are independent and the dashboard labels the run partial.
