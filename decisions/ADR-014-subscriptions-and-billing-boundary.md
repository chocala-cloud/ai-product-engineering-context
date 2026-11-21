---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-11-21
status: proposed
authors: []
tags:
  [
    subscriptions,
    billing,
    plans,
    free-tier,
    payments,
    anti-corruption-layer,
    events,
    naming,
  ]
related_docs:
  [
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    business-decisions/BDR-003-plans-priced-per-person.md,
    patterns/communication-across-boundaries.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    patterns/dynamodb-table-per-entity.md,
    data-models/subscription.md,
    data-models/billing-account.md,
    glossary/subscriptions.md,
    repos.md,
  ]
---

# ADR-014: Subscriptions (the plan an organization is on) and billing (the adapter to the external payment engine) are separate services; no provider is named in the domain

**Status:** Proposed
**Date:** 2026-09-29 (revised 2026-10-05)
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-29 from the author's decisions of that day. A named human must own this record —
> verify every claim and fill **Authors** — before it is accepted (ADR-015). Neither service has code.
> Revised in place on 2026-10-05 (still `proposed`): a billing account may pay for several organizations
> ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)), decision 7.
>
> **Revised on 2026-11-17** (still `proposed`), from [BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md)
> and [ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md):
>
> - **Decision 6 is now concrete.** The subscription row stores the plan's limits resolved from the
>   catalogue. Other modules receive them with `subscription.changed` and keep the fields they need.
> - **Open item 4 is partly answered.** The plan limits are people, and kudos only on the free plan.
>
> **Revised again on 2026-11-17** (still `proposed`), with the author's answers of that day:
>
> - **The payment engine is Stripe** (open item 1). Its events reach `svc-billing` through Stripe's
>   Amazon EventBridge destination, not a webhook route (decision 4).
> - **The free plan's numbers and the launch price are fixed** in
>   [BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md) (open item 4).
>
> **Revised on 2026-11-21** (still `proposed`) from
> [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 8: the free plan's numbers are
> lowered to 3 people and 10 kudos a month (open item 4). For BDR-005 decision 9 the resolved
> entitlements also gain `maxValues` (5 on the free plan) and `teamValues` (false on the free plan), which
> `svc-kudos` keeps beside `planCap` ([ADR-015](ADR-015-kudos-service-and-tables.md) decision 5).

## Overview

Two concerns that are easy to conflate are kept apart. **`svc-subscriptions`** is domain: which plan an
organization is on, what that plan allows, how it changes over time — what the product consults on every
request. **`svc-billing`** is the adapter to the external payment engine: customers, checkout, payment
methods, invoices, tax, webhooks, dunning — what changes when the provider or the way of charging changes.
Billing translates the provider's webhooks into domain events that subscriptions consumes; the provider's
model never enters the domain, and **no attribute, table or event names the provider**: the link to it is
an `externalId`. Every organization has exactly one current subscription from the moment it exists: the `free` one is
provisioned by `svc-subscriptions` from `organization.created`
([ADR-013](ADR-013-onboarding-user-driven-free-tier.md)), and its `status` is the customer's status —
the organization carries none of its own.

## Motivation / Context

An organization will hold a subscription (the author's plan: free tier for a couple of employees, then a
paid plan) and the platform will charge through an external engine — Stripe is the working assumption,
not a decision. The question on 2026-09-29 was whether billing deserves its own service. It does, for the
reasons the domain-driven design literature gives for a **core subdomain** (plans, entitlements) supported
by a **generic one that is bought** (payments) behind an anti-corruption layer: they change for different
reasons, the provider's secrets deserve the smallest blast radius, and the provider must be replaceable.
The honest cost is one more repository and one event hop between "the provider says paid" and "the
organization is on plan X"; the honest risk is `svc-subscriptions` becoming a mirror of the provider —
avoided because the free tier and the entitlements live in the platform, not in the provider.

## Decision

1. **Two services, two repositories** (one per stack — [ADR-012](ADR-012-organizations-resolved-by-authorizers.md)):
   `svc-subscriptions` and `svc-billing`. `svc-subscriptions` exists from the first organization, since
   it provisions the `free` subscription; `svc-billing` is created with the first paid plan.
2. **What each owns:**

   |               | `svc-subscriptions`                                                                                                                                                                                                                                                                                                                                                                                                           | `svc-billing`                                                                                                                                                                                                                  |
   | ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
   | Table         | `subscriptions` — PK `orgId` (one current subscription per organization); `subscriptionId`, `plan` (a product of the catalogue, `free` included), `status` (`active` · `trialing` · `past_due` · `suspended` · `canceled`), `startDate`, `currentPeriodEnd`, `externalId` (the subscription in the external engine; null on `free`), `billingId` (the billing account that pays it; null on `free`), `createdAt`, `updatedAt` | `billing` — PK `billingId`; `orgId` (the organization that opened it: a company or a holding), `externalId` (the customer/account in the external engine), `status`, `createdAt`, `updatedAt`; GSI `byOrg`, GSI `byExternalId` |
   | Configuration | the plan catalogue and its limits (`free`, …)                                                                                                                                                                                                                                                                                                                                                                                 | the map plan ↔ price in the external engine; the engine's API key and webhook secret (SSM `SecureString`)                                                                                                                      |
   | Routes        | `GET /v1/subscription` (current plan and limits, organization-scoped)                                                                                                                                                                                                                                                                                                                                                         | `POST /v1/billing/checkout`, `POST /v1/billing/portal` (organization-scoped); `POST /webhooks/billing` (no session authorizer — the engine's signature)                                                                        |
   | Consumes      | `organization.created` (provisions `free`); `billing.subscription.activated` / `updated` / `canceled`, `billing.payment.failed`                                                                                                                                                                                                                                                                                               | the engine's webhooks, idempotent by the engine's event id                                                                                                                                                                     |
   | Emits         | `subscription.changed { orgId, plan, status }`                                                                                                                                                                                                                                                                                                                                                                                | `billing.subscription.activated { orgId, plan, externalId, periodEnd }`, `billing.subscription.updated`, `billing.subscription.canceled`, `billing.payment.failed { orgId }`                                                   |

3. **The free tier is a row.** `svc-subscriptions` consumes `organization.created` (published from the
   `organizations` table's stream) and writes the organization's row with `plan: free`, `status: active`,
   `startDate` and no `externalId`, as a conditional put; a reader that finds no row in the milliseconds
   before that treats the organization as `free` / `active`. Limits for every plan come from the catalogue.
   The subscription's `status` is also the customer's state — `suspended` blocks the organization — and
   `organizations` carries no status of its own; Cedar enforces it in the business Lambdas, the API
   authorizers do not read it.
4. **Billing starts at upgrade.** The plan picker calls `POST /v1/billing/checkout`; `svc-billing` creates
   the customer in the external engine **then** (never at sign-up), stores the `billing` account, and
   returns the checkout session; the engine's event confirms the payment; `svc-billing` records the
   external subscription id and emits `billing.subscription.activated`;
   `svc-subscriptions` writes the `subscriptions` row and emits `subscription.changed`. Invoices and
   payment methods are shown through the engine's hosted portal (`POST /v1/billing/portal`), not rebuilt.
   _Amended 2026-11-17:_ the engine is Stripe, and its events arrive through **Stripe's Amazon
   EventBridge destination**: a partner event source on a bus of `svc-billing`, with a rule → SQS →
   Lambda and a DLQ, so there is no public webhook route and no signature to verify. The consumer is
   idempotent by event id and ignores an event older than the state it holds, because Stripe does not
   guarantee order. Failed payments are retried by Stripe's own retry and dunning settings, not rebuilt
   here. A webhook route stays the fallback if the destination ever falls short.
5. **Provider-neutral naming.** No attribute, table, event or configuration key carries the provider's
   name; the link is `externalId` on `billing` (the account) and on `subscriptions` (the engine's
   subscription — the one place the domain acknowledges an external counterpart, kept for correlation).
   The engine may be named in `svc-billing`'s code and in `integrations/` when it is decided.
6. **Entitlements are read from the domain, never from the engine.** Cedar policies and limits consult
   `svc-subscriptions` (the read by `orgId` or its cached result), never the billing account.
   _Made concrete on 2026-11-17:_
   - **The subscription row holds `entitlements`**, the plan's limits resolved from the catalogue when the
     plan changes (for example `{ maxPeople, kudosCap }`, where `kudosCap` is set only on the free plan,
     [BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md)). No other module reads the
     catalogue.
   - **`subscription.changed` carries the entitlements.** A module that needs one keeps a local copy in
     its own table and applies it **when its own configuration changes and when the plan changes**, not
     on every request:
     - `svc-kudos` keeps `planCap` in `kudosSettings`, bounds the organization's quota by it, and lowers
       the quota on a downgrade;
     - `svc-organizations` keeps the people limit beside its member counter, and an invitation is accepted
       in a transaction conditioned on it.
   - **Worked cases** are in
     [`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md).
7. **A billing account is the paying entity and may pay for several organizations**
   ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)). It is opened by a
   `org_admin` at an organization's first upgrade and pays, by default, for that organization only;
   a holding's billing account may also pay for its companies. Subscriptions stay one per organization,
   each with its own plan, and each paid subscription records the `billingId` that pays it; in the engine,
   the billing account is one customer holding one subscription per paid organization, so the group
   receives consolidated invoices. The paying legal entity's data is the engine's (collected at
   checkout); no legal representative is modelled. The billing account records who accepted the terms and
   when (`termsAcceptedBy`, the `personId` of the org admin who completed the checkout, and
   `termsAcceptedAt`).

## Alternatives Considered

### Alternative A: One service owning both the subscription state and the provider integration

- **Description:** A single `svc-billing` (or `svc-subscriptions`) holds the webhook handler, the provider
  ids and the plan projection.
- **Pros:** One repository, no event hop, no risk of a thin mirror service.
- **Cons:** The provider's model and secrets sit next to the entitlements the whole product reads; a
  provider change touches the domain; the free tier — which the provider does not know — has no natural
  home.
- **Rejected because:** The two concerns change for different reasons and have opposite read patterns
  (constant versus rare).

### Alternative B: Rely on the external engine as the source of truth for the plan

- **Description:** Every request that needs the plan asks the engine (or a cache of its state).
- **Pros:** No subscription table at all.
- **Cons:** A network dependency on the engine in the request path; the free tier and platform-defined
  limits do not exist there; rate limits and latency.
- **Rejected because:** The plan is domain state the product reads on every request.

### Alternative C: Provider-named attributes (`stripeCustomerId`, `stripeSubscriptionId`)

- **Description:** Name the provider in the columns, as most tutorials do.
- **Pros:** Self-explanatory while there is one provider.
- **Cons:** Renames or dual columns when a second provider or a migration arrives; the provider leaks into
  the domain vocabulary.
- **Rejected because:** The author asked for provider-neutral naming (2026-09-29).

## Consequences

### Positive

- Provider secrets and webhooks are confined to one small stack; the domain never sees them.
- Replacing or adding a payment engine touches `svc-billing` only.
- Free tier and entitlements are platform rules, independent of any provider.
- No billing infrastructure exists until the first paying customer.

### Negative

- One event hop (seconds) between a confirmed payment and the plan change being visible.
- Two repositories for what is, at first, one webhook that flips a plan.
- `externalId` on `subscriptions` is a deliberate small leak of the engine's existence into the domain.

### Constraints Introduced

- Subscription state and plan limits are read only from `svc-subscriptions`; no service calls the billing
  engine to learn an organization's plan.
- The billing engine's API key and webhook secret are read only by `svc-billing`; no other Lambda holds
  them.
- No attribute, table, event or SSM parameter names the billing provider; external references are
  `externalId`.
- No customer is created in the billing engine before the organization starts an upgrade.
- Webhook handling is idempotent by the engine's event id; the webhook route is not behind the session
  authorizer but verifies the engine's signature.
- Every organization has exactly one current `subscriptions` row, keyed by `orgId`; `free` is a plan of
  the catalogue, provisioned from `organization.created`; the organization itself carries no status —
  `subscriptions.status` is the customer's state, enforced by Cedar.
- A billing account is opened only by an `org_admin`; it pays for the organization that opened it
  and, for a holding, optionally for its companies; every paid subscription names its `billingId`.

## Open items before acceptance

1. ~~The payment engine itself~~ — **Stripe**, decided on 2026-11-17. Still to write: its
   `integrations/` document when `svc-billing` is built.
2. History: the current subscription is the row under `orgId` (decided); whether replaced subscriptions
   are kept in a history table or only as `subscription.changed` events.
3. Whether `billing` carries an `engine` attribute beside `externalId` for the day a second engine exists.
4. The plan catalogue and limits, and where a plan change takes effect (immediately, at period end).
   _Partly answered on 2026-11-17 by [BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md):_
   plans are limited by people, and kudos are capped only on the free plan. _Answered later that day:_ the
   free plan has 5 people and 20 kudos a month, and the one paid plan costs €1 (or $1) per person and
   month, billed per active member (so only the free plan caps people). _Lowered on 2026-11-21_ by
   [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 8: the free plan has **3 people
   and 10 kudos a month**, so its resolved entitlements are a people limit of 3 and a kudos cap of 10. Still open: the definition of
   an active member ([BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md) open item 1),
   how activity is recorded and reported to the engine (a usage meter at month end is the likely shape),
   and when a plan change takes effect.
5. From BDR-002: who attaches a company to its holding's billing account and whether it can leave it.

## Next Steps

- Create `svc-subscriptions` with `svc-organizations` (the `organization.created` consumer, the
  catalogue, `GET /v1/subscription`); create `svc-billing` when the first paid plan is scheduled.
- Name the authors and accept.

## References

- [ADR-013](ADR-013-onboarding-user-driven-free-tier.md) — why the user drives onboarding and the free subscription is provisioned from the organization's creation event.
- [`data-models/subscription.md`](../data-models/subscription.md), [`data-models/billing-account.md`](../data-models/billing-account.md) — the entities in business terms.
- Stripe — [Send events to Amazon EventBridge](https://docs.stripe.com/event-destinations/eventbridge); [Smart Retries](https://docs.stripe.com/billing/revenue-recovery/smart-retries); [Event ordering](https://docs.stripe.com/webhooks#event-ordering).
- Stripe resources — _Freemium pricing explained_, _SaaS subscription models 101_; PriceWell — _How to build a SaaS freemium model using Stripe Billing_ (start the billing integration at upgrade).
- Evans, _Domain-Driven Design_ — core versus generic subdomains, anti-corruption layer.
