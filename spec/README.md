# AI Billing Auditor

**Product specification · Draft for design-partner validation**

An AI SaaS finance lead should be able to open a closed Stripe invoice, see what an independently measured workload should have cost under the customer's contract, and trace each difference to its evidence. The auditor reads the billing system. Finance decides how to resolve a finding in its existing workflow.

## Specification map

| Start here if you own | File | What it defines |
|---|---|---|
| Product or commercial decisions | [Product requirements](01-product.md) | Buyers, workflows, release scope, pricing experiment and success measures |
| Billing correctness | [Reconciliation](02-reconciliation.md) | Source completeness, charge identity, pricing arithmetic, adjustments and evidence |
| Engineering delivery | [Architecture](03-architecture.md) | Components, stack, data ownership, replay and scale decisions |
| Integrations | [Data and API contracts](04-interfaces.md) | Required inputs, endpoints, permissions and error semantics |
| Machine-readable inputs | [Usage event schema](contracts/usage-event.schema.json) | Shared contract for CSV conversion and API ingestion |
| Implementation and QA | [Worked audit](examples/retry-audit.json) | Synthetic input, approved terms, invoice evidence and exact expected output |
| Data science and finance analytics | [AI and analytics](05-intelligence.md) | Contract approval, investigations, anomalies, customer and model margin, forecasting |
| Production operations | [Security and operations](06-operations.md) | GitHub Actions and Docker releases, regional deployment, tenant boundaries, retention and recovery |
| Release ownership | [Delivery and acceptance](07-delivery.md) | Build order, release gates and verification cases |
| Founder and design partners | [Decision register](08-decisions.md) | Confirmed choices, proposed defaults and evidence needed before launch |
| Product design and frontend | [UI design](09-ui-design.md) and [interactive sample](examples/ui/index.html) | Approved public landing page, responsive layout, audit overview and invoice evidence |

Read the worked audit alongside the reconciliation spec. Its £0.25 overcharge and £0.75 of provider costs arise from the same five attempts. That distinction drives the ingestion contract, evidence view and margin report.
