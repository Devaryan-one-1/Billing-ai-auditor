# AI Billing Auditor · UI design

**Approved public landing page.** Use the [working page](examples/ui/index.html) as the responsive layout reference and the [desktop screenshot](examples/ui/retro-landing.webp) for visual comparison.

## Current pages

Open the [landing page](examples/ui/index.html), choose **Explore the sample audit**, then **Inspect finding**. The pages run locally with no build step. They share the [same stylesheet](examples/ui/auditor.css) and show the [November retry fixture](examples/retry-audit.json). Read-only sample navigation and disclosures work without credentials.

| Page | Design and reviewer task | Preview |
|---|---|---|
| [Landing](examples/ui/index.html) | A mint mechanical adding machine feeds an ivory receipt across a cobalt grid. “One task. Two charges.” introduces the retry. The invoice strip gives the expected, billed and overcharged amounts in one reading line. | [Desktop screenshot](examples/ui/retro-landing.webp) |
| [Audit overview](examples/ui/audit.html) | Tangerine brings the overcharge to the front. Mint gives context to undercharges and coverage. The review queue opens the case, and each coverage disclosure explains the evidence available for the period. | [Desktop screenshot](examples/ui/retro-audit.webp) |
| [Finding detail](examples/ui/finding.html) | The ledger pairs the charge comparison with the approved rule. Two highlighted rows identify attempts a4 and a5 for task_3. The billed-ID disclosure ties both to invoice line il_tasks. | [Desktop screenshot](examples/ui/retro-finding.webp) |

## Reference decisions

| File in the inspiration folder | What carries into the design |
|---|---|
| 8228033.jpg | Deep petrol and mint give the review workspace its quieter palette. |
| 8228198.jpg | Wide curving bands and mint framing. The illustration crops the bands at its edge to carry the eye toward the receipt. |
| 9416708.jpg | Orange, ink-edged display lettering and a portrait arch. The compact adding machine occupies the arch, with the sample figures set below it. |
| Screenshot 2026-12-21 133318.png | A narrow cobalt surround frames the printed sheet. Yellow marks the sample action, and a mint ticket groups the invoice amounts. |
| Screenshot 2026-12-21 133519.png | A slim masthead, unequal columns and curved parallel lines give the illustration its own panel. The serif process heading starts the quieter reading section. |
| Screenshot 2026-12-21 134317.png | A drafting grid, coloured ribbons and heavy offset edges. Use these in the hero artwork. Keep evidence rows easy to scan. |
| Screenshot 2026-12-21 134029.png | A receding grid and a silhouette layered across geometric planes. The machine and its curling paper create depth inside the illustration. |

The original concept put three invoice slips beside the headline. The current version keeps the warm receipt stock and uses an adding machine to tie the retro references to the act of checking a charge. Concentrate texture and geometry in this single illustration. The earlier [invoice palette comparison](examples/ui/compare-invoice-palettes.html) remains available for design history.

## Palette and typography

| Token | Hex | Use |
|---|---|---|
| Petrol | `#123E46` | Workspace text, outlines and evidence table headers |
| Invoice ivory | `#FFF4DF` | Canvas, evidence sheets and text on petrol |
| Mint | `#A8DFCA` | Public sample-invoice strip, grouped evidence rows and workspace context totals |
| Cobalt | `#3659CB` | Illustration grid, source links on ivory and keyboard focus |
| Tangerine | `#FF7848` | Quantified discrepancy field with dark petrol text |
| Marigold | `#FFC451` | Workspace primary action with petrol lettering |

The landing page uses press blue `#305ADB` around blush paper `#FBEFE1`, with orange `#F65C25` display lettering edged in ink `#202020`. The cobalt side margins range from 8 to 20 px. Yellow `#FFE36A` marks the sample action and mint `#A8DFCA` backs the invoice amounts. Size the Arial Black headline relative to its text column, up to 96 px. Use Georgia for section and workspace headings, Trebuchet MS for body text and tabular numerals for monetary comparisons.

## Layout

```text
Landing                          Review workspace
Product name       Navigation    Product name            Navigation
Headline          Adding machine Period and page title
Explanation       and receipt    Three labelled amounts
Sample audit action              Evidence ledger         Source or terms
Sample / Expected / Billed / Δ   Billed IDs              Rule details
Usage → Approved terms → Bill
```

On desktop, give the headline slightly more than half the hero width. Centre the machine inside an arched frame capped at 448 px on desktop and 320 px on mobile. Carry the illustration panel’s thin outline into the mint invoice strip, using perforation-style dividers between amounts. The three-step sequence below the hero explains the audit in reading order.

## Navigation and working screens

The production workspace uses an ivory horizontal header with petrol text. **Overview**, **Findings**, **Contracts**, **Sources** and **Reports** are the persistent destinations. The workspace control identifies tenant, region and environment and contains settings. Show the signed-in user's notifications and preferences through an accessible header control. Preserve period, currency, filters and scroll position when a reviewer returns from a finding.

| Surface | Primary task and composition |
|---|---|
| Signup and Sources | Choose UK, EU or US before the first upload. Guide the admin through restricted Stripe access, CSV/API input and mapping. Show test/live mode, source freshness, accepted and rejected row counts and a matched sample before activation. Put remediation beside each rejected field. |
| Findings | Filters cover customer, period, direction, type, amount and case status. Rows lead with the finding and customer, then signed variance, status and owner. The evidence page includes source IDs, cutoff, revision, credits, applied terms and case history. Reviewers can assign, explain, confirm, dismiss, export and rerun as permitted. |
| Contracts | Place the source passage and editable draft side by side. Selecting a field takes the reviewer to its page and excerpt. Mark ambiguity in text, preserve edits and explain what blocks approval. Show the approver, effective scope and rule version on approved terms. |
| Reports | Lead with period, currency and attribution coverage. Profitability separates billed revenue, direct cost, contribution and unallocated values. Later anomaly and forecast views show measured versus estimated series with distinct line styles, labels and a table alternative. Display the history requirement when a forecast is unavailable. |
| Alerts | Daily and on-demand review are the defaults. Admins enable live alerts and choose severity. Each member controls email opt-in. Label events “Provisional signal”, “Monetary discrepancy” or “Data gap”. Open the evidence view with its observation time and case history. |

## Interactions that protect the meaning of the numbers

| Situation | UI behaviour |
|---|---|
| Completed comparison | Show expected, adjusted billed and signed variance in the same currency. Positive reads “Overcharged”, negative reads “Undercharged” and zero reads “Matched”. If there is a linked credit, disclose the original amount and the adjustment. |
| Missing or partial evidence | Display an em dash with “Usage manifest missing”, “Invoice still open for changes” or another precise reason. Show coverage and the last successful sync. Offer the relevant source or rule action. A genuinely verified zero displays £0.00. |
| Empty queue | A complete audit can say “No discrepancies in the covered scope”. A new workspace gets “Connect a source”. A filtered list offers **Clear filters**. |
| Running, failed or stale audit | Keep the prior result visible with its cutoff. Show the current job stage, completion or failure, and a retry when available. Announce status changes once. |
| Reviewer decision | Open a labelled form for owner and reason. Confirm the saved action in the case timeline. A stale edit prompts the reviewer to reload the newer case revision. Hide or explain controls according to role. |
| Live update while reading | Offer “New findings available” and apply updates on request. Preserve row order and keyboard focus during review. A provisional signal contributes no amount to monetary totals. |

## Responsive layout and accessibility

At 850 px, place the source or terms panel below the ledger. At 680 px and below, put hero copy before the illustration, stack the workspace comparison cells and wrap the header links. Keep the landing strip’s three values together. Use a labelled scroll region for the attempt table on narrow screens. Give disclosure summaries, primary actions and header links at least 44 px of height.

Use sentence-case labels beside every status and amount. Highlight both linked attempts, and explain in text why they belong together. Give source links an underline and keyboard controls a visible offset focus ring. The prototype uses no automatic movement. Production charts need text labels and a table alternative.

## Handoff checks

1. Navigate from the public sample to the review queue, open the finding, expand its billed IDs and inspect the approved rule using the keyboard.
2. Check that the five execution attempts produce three billable tasks at £0.25 each, four billed attempts and one +£0.25 finding.
3. Check the whole page at 320 px, 768 px and 1440 px. The table may scroll inside its region. The document should fit the viewport at each size.
   On the public page, check the 8–20 px cobalt side margins and the two-line “One task. Two charges.” headline. The mint strip should show £0.75 expected, £1.00 billed and +£0.25 overcharged, with an orange underline beneath the variance.
4. Production sign-in, connector setup, alerting and review mutations follow the [product requirements](01-product.md), [reconciliation rules](02-reconciliation.md) and [AI and analytics specification](05-intelligence.md). The local examples use the synthetic fixture.

**Illustration brief.** Built-in ImageGen produced the [adding-machine artwork](examples/ui/adding-machine.webp) from a brief for a three-quarter view of a mint enamel desktop adding machine, curled ivory paper, tangerine and marigold keys, printed shadows, a cobalt drafting grid and sweeping coloured bands. All prices, actions and evidence remain live HTML.
