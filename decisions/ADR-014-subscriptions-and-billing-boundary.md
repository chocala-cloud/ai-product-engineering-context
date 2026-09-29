---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-09-29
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
**Date:** 2026-09-29
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-29 from the author's decisions of that day. A named human must own this record —
> verify every claim and fill **Authors** — before it is accepted (ADR-015). Neither service has code.

## Overview

Two concerns that are easy to conflate are kept apart. **`svc-subscriptions`** is domain: which plan an
organization is on, what that plan allows, how it changes over time — what the product consults on every
request. **`svc-billing`** is the adapter to the external payment engine: customers, checkout, payment
methods, invoices, tax, webhooks, dunning — what changes when the provider or the way of charging changes.
Billing translates the provider's webhooks into domain events that subscriptions consumes; the provider's
model never enters the domain, and **no attribute, table or event names the provider**: the link to it is
an `externalId`. The free tier is not a subscription row ([ADR-013](ADR-013-onboarding-user-driven-free-tier.md)).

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
   `svc-subscriptions` and `svc-billing`. Neither exists until the first paid plan; both are created
   together then.
2. **What each owns:**

   |               | `svc-subscriptions`                                                                                                                                                                 | `svc-billing`                                                                                                                                                                |
   | ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
   | Table         | `subscriptions` — PK `subscriptionId`; `orgId`, `plan`, `status`, `currentPeriodEnd`, `externalId` (the subscription in the external engine), `createdAt`, `updatedAt`; GSI `byOrg` | `billing` — PK `billingId`; `orgId`, `externalId` (the customer/account in the external engine), `status`, `createdAt`, `updatedAt`; GSI `byOrg`, GSI `byExternalId`         |
   | Configuration | the plan catalogue and its limits (`free`, …)                                                                                                                                       | the map plan ↔ price in the external engine; the engine's API key and webhook secret (SSM `SecureString`)                                                                    |
   | Routes        | `GET /v1/subscription` (current plan and limits, organization-scoped)                                                                                                               | `POST /v1/billing/checkout`, `POST /v1/billing/portal` (organization-scoped); `POST /webhooks/billing` (no session authorizer — the engine's signature)                      |
   | Consumes      | `billing.subscription.activated` / `updated` / `canceled`, `billing.payment.failed`                                                                                                 | the engine's webhooks, idempotent by the engine's event id                                                                                                                   |
   | Emits         | `subscription.changed { orgId, plan, status }`                                                                                                                                      | `billing.subscription.activated { orgId, plan, externalId, periodEnd }`, `billing.subscription.updated`, `billing.subscription.canceled`, `billing.payment.failed { orgId }` |

3. **The free tier is the absence of an active paid subscription** — no row; the plan resolves to `free`
   and its limits come from the catalogue. `organization.createdAt` dates the free period.
4. **Billing starts at upgrade.** The plan picker calls `POST /v1/billing/checkout`; `svc-billing` creates
   the customer in the external engine **then** (never at sign-up), stores the `billing` account, and
   returns the checkout session; the engine's webhook confirms the payment; `svc-billing` verifies the
   signature, records the external subscription id and emits `billing.subscription.activated`;
   `svc-subscriptions` writes the `subscriptions` row and emits `subscription.changed`. Invoices and
   payment methods are shown through the engine's hosted portal (`POST /v1/billing/portal`), not rebuilt.
5. **Provider-neutral naming.** No attribute, table, event or configuration key carries the provider's
   name; the link is `externalId` on `billing` (the account) and on `subscriptions` (the engine's
   subscription — the one place the domain acknowledges an external counterpart, kept for correlation).
   The engine may be named in `svc-billing`'s code and in `integrations/` when it is decided.
6. **Entitlements are read from the domain, never from the engine.** Cedar policies and limits consult
   `svc-subscriptions` (the `byOrg` read or its cached result), never the billing account.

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
- A `subscriptions` row exists only for a paid plan; the absence of an active row means `free`.

## Open items before acceptance

1. The payment engine itself (Stripe is the working assumption) and, once chosen, its `integrations/`
   document.
2. Whether `subscriptions` keeps history (one row per subscription, `byOrg` filtered by status) or only
   the current row per organization (PK `orgId`).
3. Whether `billing` carries an `engine` attribute beside `externalId` for the day a second engine exists.
4. The plan catalogue and limits, and where a plan change takes effect (immediately, at period end).

## Next Steps

- Create both services when the first paid plan is scheduled; before that, the free tier needs no code.
- Name the authors and accept.

## References

- [ADR-013](ADR-013-onboarding-user-driven-free-tier.md) — why nothing is provisioned at sign-up and the free tier is computed.
- [`data-models/subscription.md`](../data-models/subscription.md), [`data-models/billing-account.md`](../data-models/billing-account.md) — the entities in business terms.
- Stripe resources — _Freemium pricing explained_, _SaaS subscription models 101_; PriceWell — _How to build a SaaS freemium model using Stripe Billing_ (start the billing integration at upgrade).
- Evans, _Domain-Driven Design_ — core versus generic subdomains, anti-corruption layer.
