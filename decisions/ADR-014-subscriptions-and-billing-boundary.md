---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-12-13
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
**Date:** 2026-09-29 (revised 2026-10-05, 2026-11-17, 2026-11-21 and 2026-12-11)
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
>
> **Revised on 2026-12-11 for AVL-30 and AVL-46** (still `proposed`), from the agreements of 2026-12-09
> recorded in the AVL-30 plan and the author's decisions of 2026-12-10 and 2026-12-11:
>
> - **The subscriber is no longer the organization.** It is abstract, with two kinds: an `INDIVIDUAL`
>   (the person's own, `subscriberId = personId`) and a `LEGAL_ENTITY` (its own ULID, its legal data in
>   `legalEntities`). An organization belongs to exactly one subscriber; a subscriber holds one or more
>   subscriptions, still one per organization (decisions 2, 7 and 8; [BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md) revised that day).
> - **The free plan is only an individual's**, and only an individual's first organization is free
>   (decision 8; [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md)).
> - **Nothing reads a missing row as free.** The subscription carries a snapshot of its plan and a version;
>   `subscription.changed` carries both, consumers apply only a newer version, and a join fails until the
>   organization has the limits (decisions 3 and 6; [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 15).
> - **A billing account belongs to a subscriber** and is created at the first payment, with the engine's
>   customer, in the first payment's workflow; a legal entity is created in that flow, so it always pays
>   (decision 7). The engine's identifiers live only in `billing` (decision 5).
> - **The plan catalogue is a table** written on deploy (decision 9).
> - **The subscriptions module ships in the MVP's first stage**, right after the organizations module.
>
> AI-drafted from the agreements and the author's decisions; verify before relying on it (ADR-015).
>
> **Revised on 2026-12-13 for AVL-30 and AVL-46, by AVL-80** (still `proposed`), from the author's
> decisions of 2026-12-12 and 2026-12-13:
>
> - **The plans belong to the catalogue module**, with the kinds of group and the starting values; the
>   subscriptions module reads a plan's `entitlements` through its internal client and keeps no catalogue
>   of its own (decisions 2, 6 and 9).
> - **The free plan's entitlements** are `maxPeople` 5, `kudosCap` 10, `maxValues` 5, `teamValues` false,
>   `maxTeams` 1 and `maxFreeOrganizations` 1; the name stays `entitlements` (decision 6).
> - **Only free organizations count** toward a subscriber's free places: a paid one never does, and one
>   that goes paid gives its place back (decision 8; [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 4).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).

## Overview

Two concerns that are easy to conflate are kept apart. **`svc-subscriptions`** is domain: which plan an
organization is on, what that plan allows, how it changes over time — what the product consults on every
request. **`svc-billing`** is the adapter to the external payment engine: customers, checkout, payment
methods, invoices, tax, webhooks, dunning — what changes when the provider or the way of charging changes.
Billing translates the provider's webhooks into domain events that subscriptions consumes; the provider's
model never enters the domain, and **no attribute, table or event names the provider**: the link to it is
an `externalId`. Every organization has exactly one current subscription from the moment it exists: the `FREE` one is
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
   it provisions the `FREE` subscription; `svc-billing` is created with the first paid plan.
2. **What each owns:**

   |               | `svc-subscriptions`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | `svc-billing`                                                                                                                                                                                                                                                                                               |
   | ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
   | Table         | `subscribers` — PK `subscriberId`; `kind` (`individual` \| `legal_entity`), `status`, `createdAt` (added 2026-12-11, decision 8). `legalEntities` — PK `legalEntityId` (its `subscriberId`); legal name, tax id, registered address, country, `legalRepresentativePersonId`; GSI `byRepresentative` (added 2026-12-11, decision 8). no catalogue since 2026-12-12: the plans are the catalogue module's (decision 9). `subscriptions` — PK `orgId` (one current subscription per organization); `subscriptionId`, `subscriberId` (added 2026-12-11), `plan` (a product of the catalogue, `free` included), `entitlements` (the plan's limits when it was taken), `version`, `status` (`active` · `trialing` · `past_due` · `suspended` · `canceled`), `startDate`, `currentPeriodEnd`, `billingAccountId` (the billing account that pays it; empty on `free`; it was `billingId`), `createdAt`, `updatedAt`; GSI `bySubscriber` | `billing` — PK `billingAccountId`; `subscriberId` (the subscriber it belongs to; it was `orgId` until 2026-12-11), `externalId` (the customer in the external engine), `status`, `createdAt`, `updatedAt`; GSI `bySubscriber`, GSI `byExternalId`. Since 2026-12-11 the engine's identifiers live only here |
   | Configuration | none: a plan's entitlements come from the catalogue module (decision 9)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | the map plan ↔ price in the external engine; the engine's API key and webhook secret (SSM `SecureString`)                                                                                                                                                                                                   |
   | Routes        | `GET /v1/subscription` (current plan and limits, organization-scoped)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | `POST /v1/billing/checkout`, `POST /v1/billing/portal` (organization-scoped); `POST /webhooks/billing` (no session authorizer — the engine's signature)                                                                                                                                                     |
   | Consumes      | `organization.created` (creates the individual subscriber if missing and provisions `FREE`); `billing.subscription.activated` / `updated` / `CANCELED`, `billing.payment.failed`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | the engine's webhooks, idempotent by the engine's event id                                                                                                                                                                                                                                                  |
   | Emits         | `subscription.changed` — `orgId`, `subscriberId`, `plan`, `status`, `entitlements`, `version` (2026-12-11)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | `billing.subscription.activated { orgId, plan, externalId, periodEnd }`, `billing.subscription.updated`, `billing.subscription.canceled`, `billing.payment.failed { orgId }`                                                                                                                                |

3. **The free tier is a row.** `svc-subscriptions` consumes `organization.created` (published from the
   `organizations` table's stream) and writes the organization's row with `plan: FREE`, `status: ACTIVE`,
   `startDate` and no `externalId`, as a conditional put. _Since 2026-12-11_ it first creates the
   organization's individual subscriber if it does not exist yet (the event's `subscriberId`, decision 8),
   in the same transaction, and the row keeps the free plan's `entitlements` and a `version`; it then emits
   `subscription.changed`. Nothing reads a missing row as free: a join fails until the organizations module
   has the limits ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 15). Limits for every plan come from the catalogue module, read through its internal client (decision 9).
   The subscription's `status` is also the customer's state — `SUSPENDED` blocks the organization — and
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
     [BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md)). Only the subscriptions module
     turns a plan into entitlements; it reads them from the catalogue module (decision 9). _Since
     2026-12-13_ the free plan's are `maxPeople` 5, `kudosCap` 10, `maxValues` 5, `teamValues` false,
     `maxTeams` 1 ([ADR-018](ADR-018-teams-and-team-feed.md) decision 7) and `maxFreeOrganizations` 1.
   - **`subscription.changed` carries the entitlements** and, since 2026-12-11, the subscription's
     `version`: events can arrive out of order, so a consumer applies one only when its version is newer
     than the one it holds (the organization's `subscriptionVersion`). A module that needs one keeps a local copy in
     its own table and applies it **when its own configuration changes and when the plan changes**, not
     on every request:
     - `svc-kudos` keeps `planCap` in `kudosSettings`, bounds the organization's quota by it, and lowers
       the quota on a downgrade;
     - `svc-organizations` keeps the people limit beside its member counter, and an invitation is accepted
       in a transaction conditioned on it.
   - **Worked cases** are in
     [`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md).
7. **A billing account is the paying entity and may pay for several organizations**
   ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)). _Revised on 2026-12-11:_ it
   belongs to a subscriber (`subscriberId`, which replaces `orgId`) and pays for that subscriber's
   organizations. It is created at the first payment, together with the customer in the engine, in the
   first payment's workflow (a Step Functions state machine); a legal entity is created in that flow, so a
   legal entity always pays, and the paying legal entity is now modelled (decision 8). The rest of this
   decision describes the earlier model, in which an organization opened the account. It is opened by a
   `ORG_ADMIN` at an organization's first upgrade and pays, by default, for that organization only;
   a holding's billing account may also pay for its companies. Subscriptions stay one per organization,
   each with its own plan, and each paid subscription records the `billingId` that pays it; in the engine,
   the billing account is one customer holding one subscription per paid organization, so the group
   receives consolidated invoices. The paying legal entity's data is the engine's (collected at
   checkout); no legal representative is modelled. The billing account records who accepted the terms and
   when (`termsAcceptedBy`, the `personId` of the org admin who completed the checkout, and
   `termsAcceptedAt`).

8. **The subscriber** (added 2026-12-11; [BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md) decisions 5–7, revised that day). A subscriber is who holds
   subscriptions; it is abstract, with two kinds:
   - an **`INDIVIDUAL`**: a person's own subscriber, one per person, whose `subscriberId` is its
     `personId`, so the subscriptions module creates it from `organization.created` on a key it already
     knows, with no lookup and no duplicate. It has no table besides `subscribers`; the human's data stays
     in the person;
   - a **`LEGAL_ENTITY`**: a company or any legal person, with an id of its own (a ULID) that its
     `legalEntities` item shares, holding the legal data an individual does not have (legal name, tax id,
     registered address, country, the legal representative's `personId`). It is created in the first
     payment's workflow, so it always pays. Its legal representative and the people they assign may create
     organizations on its account. A person may represent several.

   An organization belongs to exactly one subscriber (`subscriberId` on the organization and on its
   subscription). A subscriber has one or more subscriptions, one per organization, each with its own plan,
   listed by an index on `subscriberId`. The free plan is only an individual's, and an individual holds at
   most the free plan's number of free organizations (`maxFreeOrganizations`, 1 today): the organizations
   module counts each subscriber's free organizations
   ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 4), and that number reaches its counter with
   `subscription.changed`. _Since 2026-12-12_ only free organizations count: a paid one never does, and one
   that goes paid gives its place back, so raising the number is a change of the catalogue only. An
   organization moved to another subscriber frees a place on the old one only if it held one; a legal
   entity always pays, so it counts none.

9. **The plan catalogue belongs to the catalogue module** (since 2026-12-12; from 2026-12-11 it was a
   `plans` table of the subscriptions module). The catalogue module serves the plans and their
   `entitlements` with `GET /v1/plans`, and to other modules through its internal client, in the caller's
   function ([`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md)). It starts from constants in the code; its tables,
   written on deploy from git so environments never drift and later edited by a back-office through an
   API, come with that back-office. A subscription keeps a snapshot of its plan, so a later change of the
   catalogue does not touch it.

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
- Every organization has exactly one current `subscriptions` row, keyed by `orgId`, naming its
  `subscriberId`; `FREE` is a plan of the catalogue, provisioned from `organization.created`; the organization itself carries no status —
  `subscriptions.status` is the customer's state, enforced by Cedar.
- A billing account belongs to one subscriber and pays only for that subscriber's organizations; it is
  created at the first payment, never before; every paid subscription names its `billingAccountId`.
- An individual subscriber's id is its person's id; a legal entity's is its own ULID, shared by its
  `legalEntities` item. Only an individual holds the free plan, for at most `maxFreeOrganizations` of its
  organizations; only free organizations count.
- No limit is assumed before `subscription.changed` has been processed, and a consumer applies a
  `subscription.changed` only when its version is newer than the one it holds.
- The plan catalogue belongs to the catalogue module; other modules read it only through its internal
  client, and only the subscriptions module turns a plan into entitlements.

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
   and 10 kudos a month**, so its resolved entitlements are a people limit of 3 and a kudos cap of 10.
   _Set back on 2026-12-11_ by the author: the free plan has **5 people**, so its people limit is 5; the
   kudos cap stays 10. Still open: the definition of
   an active member ([BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md) open item 1),
   how activity is recorded and reported to the engine (a usage meter at month end is the likely shape),
   and when a plan change takes effect.
5. From BDR-002: who attaches a company to its holding's billing account and whether it can leave it.
6. ~~The free plan's people~~ — decided on 2026-12-11: **5**, the creator included
   ([BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md) decision 1), so the catalogue
   writes a people limit of 5.
7. **The engine's flow** (added 2026-12-11): creating the subscription in the engine first, with the
   first invoice as the first payment, is recommended and not decided; and whether a paid organization
   may return to the free plan, or is suspended when it stops paying. A subscriber never holds two free
   organizations either way.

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
