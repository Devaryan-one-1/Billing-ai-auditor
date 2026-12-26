# Decision register

## Confirmed with the founder

| Decision | Product commitment |
|---|---|
| Audience and ingestion | Stripe-first AI SaaS and API companies with itemised usage via CSV or API. |
| Workflow | Daily and on-demand audits with human review by default. Optional real-time alerts are available at launch. |
| Delivery | Live in-app alerts and opt-in email with evidence links. |
| Hosting | Region-selectable hosted SaaS in the UK, EU and US at launch. |
| Container build workflow | Keep Dockerfiles under version control in GitHub and use GitHub Actions to build and test the containers. |
| Starting evidence | No design-partner data yet. Use synthetic examples and collect a redacted closed period for validation. |
| Financial authority | Read-only external billing access. Deterministic calculations establish monetary values. AI interprets contracts and assists investigation. |
| Public landing page | Approved the retro print design with narrow cobalt side margins, a compact adding-machine illustration and a mint sample-invoice strip. [Approved preview](examples/ui/retro-landing.webp) |

## Recommended defaults pending validation

| Decision | Recommendation | Revisit when |
|---|---|---|
| Pilot terms | Monthly per-unit and included-unit pricing first, with GBP, USD and EUR supported independently. | First redacted invoice contains tiers, shared credits, a different currency or a rounding rule outside the supported set. |
| Production infrastructure | AWS regional stacks, PostgreSQL, object storage and durable queues. Gate ClickHouse on measured load. | A region misses latency targets after indexing and partition tuning, or a buyer requires a specific provider. |
| Release image storage | Use GitHub Container Registry (`ghcr.io`) and promote images by digest. | Before hosted deployment, verify that the regional runtimes can pull a private release image. |
| Model provider | Choose a structured-output endpoint per region using residency terms, extraction evaluations, latency and cost. | Before enabling extraction in each region and on every material provider change. |
| Alerts and close | 02:00 local daily audit, 48-hour missing-invoice grace, live in-app p95 ≤60 seconds after receipt. | Partner schedules, source delays or observed false alerts justify per-workspace overrides. |
| Pricing | Test £49, £149 and £299 per month. Estimate gross contribution after per-tenant ingest, retention, AI and support plus shared regional overhead. | First five sales interviews and measured pilot unit economics are available. |
| Operations | Adopt the proposed load envelope, retention and recovery objectives as test targets. | Before promising contractual limits, retention, service credits or recovery times. |
| Delivery schedule | Sequence by exit criteria. Name engineering, finance-domain and on-call owners before committing dates. | Team size, budget and design-partner launch window are known. |

## Decisions requiring partner evidence

1. **Which billable action survives a retry?** Collect examples for failures, timeouts, partial success and retries across periods. Approve the commercial identity per meter before asserting a duplicate.
2. **Can each source prove the period is complete?** Agree how the partner supplies manifest totals, closed-through timestamps and a billing deadline. Without this, live indications can still be useful but final missing-revenue claims are limited.
3. **What share of spend can be attributed?** Obtain cost quantities, effective provider rates, discounts and allocation bases. Publish measured coverage with margin and forecasts.
4. **What triggers a paid subscription?** Record whether the buyer values recovered revenue, prevention of customer overcharges, or time saved at close. Test the proposed prices against that outcome and the actual cost to serve.
