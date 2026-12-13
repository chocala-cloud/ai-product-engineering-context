---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-12-13
status: needs-review
tags: [data-model, subscription, plan, free-tier, catalogue, subscriptions]
related_docs:
  [
    business-decisions/BDR-002-roles-and-paying-entity.md,
    data-models/README.md,
    data-models/organization.md,
    data-models/billing-account.md,
    glossary/subscriptions.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    flows/onboarding.md,
    patterns/dynamodb-table-per-entity.md,
  ]
---

# Data Model: Subscription

> `status` is `needs-review`: AI-drafted on 2026-09-29 from
> [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md) and
> [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md); no code exists yet. Awaiting a
> named human's curation (ADR-015). Revised on 2026-12-11 for AVL-46: a subscription is held by a
> subscriber, keeps a snapshot of its plan and a version, and nothing reads a missing row as `FREE`.

## Business Definition

What an organization has contracted: **exactly one current subscription per organization, from the
moment the organization exists**. It names a product of the plan catalogue (`FREE` included), when it
started, until when the current period runs, and its state — which is also the state of the customer
(there is no status on the organization itself). The `FREE` subscription is provisioned by the system
from the organization's creation event; a paid one replaces it at upgrade, confirmed by the external
payment engine, and only then does the subscription carry a reference to its counterpart there
(`externalId`). The product consults this entity to decide what the organization may do (limits,
features); Cedar reads its `status` to refuse a suspended customer.

## Key Fields

| Field                     | Business Meaning                                                                            | Constraints                                                                                    |
| ------------------------- | ------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `orgId`                   | The organization it is for — the table's key: one current subscription per organization     | Required; partition key                                                                        |
| `subscriberId`            | The subscriber that holds it, an individual or a legal entity                               | Required (since 2026-12-11); GSI `bySubscriber` lists a subscriber's subscriptions             |
| `subscriptionId`          | The subscription's own identifier, for history and events                                   | Required; ULID; changes when a new subscription replaces the current one                       |
| `plan`                    | The product contracted, from the plan catalogue (`FREE`, `TEAM`, …)                         | Required; must be a plan of the catalogue module, which also holds each plan's limits (AVL-75) |
| `entitlements`, `version` | The plan's limits when it was taken (a snapshot), and a number that grows with every change | Required (since 2026-12-11); a later change of the catalogue does not touch the snapshot       |
| `status`                  | The state of the subscription and, with it, of the customer                                 | Required; `ACTIVE` · `TRIALING` · `PAST_DUE` · `SUSPENDED` · `CANCELED`                        |
| `startDate`               | When the current subscription started                                                       | Required; `YYYY-MM-DDTHH:mm:ss.sssZ`; for `FREE`, the organization's creation                  |
| `currentPeriodEnd`        | When the current paid or trial period ends                                                  | Null for an open-ended `FREE`; set for paid periods and trials                                 |
| `billingAccountId`        | The billing account that pays it, its subscriber's                                          | Null on `free`; it was `billingId` until 2026-12-11                                            |
| `externalId`              | The subscription in the external payment engine                                             | Null on `FREE`; required on a paid plan; no provider name in the attribute                     |
| `createdAt`, `updatedAt`  | Creation and last change                                                                    | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                                     |

## State Lifecycle

1. **`ACTIVE` on `FREE`** — provisioned by `svc-subscriptions` when it consumes `organization.created`
   (from the `organizations` table's stream, through the platform bus), idempotently, with the individual
   subscriber in the same transaction when it does not exist yet.
2. **`TRIALING`** — a trial with a `currentPeriodEnd`, if the product offers one (same row).
3. **`ACTIVE` on a paid plan** — replaced from `billing.subscription.activated` at upgrade; `externalId`
   set.
4. **`PAST_DUE`** — from `billing.payment.failed`; **`SUSPENDED`** — the customer is blocked (by billing
   events or by staff, phase 2); **`CANCELED`** — from `billing.subscription.canceled`, after which the
   organization falls back to `FREE`.

Whether replaced rows are kept as history is open (ADR-014 open item 2); the current row is always the
one under `orgId`.

## Business Rules

- Every organization has one current subscription. In the milliseconds before it exists nothing assumes
  the free plan: the modules that enforce limits wait for `subscription.changed` (since 2026-12-11).
- Only an individual subscriber holds `FREE`, for at most `maxFreeOrganizations` of its organizations; a
  free organization that goes paid gives its place back (since 2026-12-12).
- No billing account and no `externalId` exist on `FREE`; both appear at the first upgrade
  ([`data-models/billing-account.md`](billing-account.md)).
- Plan limits are read from the catalogue module by `plan`, through its internal client; the payment engine is never consulted for them.
- Every change emits `subscription.changed` with `orgId`, `subscriberId`, `plan`, `status`, `entitlements`
  and `version`; consumers apply only a version newer than the one they hold.
- A `SUSPENDED` or `CANCELED` status is enforced by Cedar in the business Lambdas, not by the API
  authorizers, which only resolve identity and membership.

## Relationships

| Related Entity  | Relationship | Business Meaning                                                                            |
| --------------- | ------------ | ------------------------------------------------------------------------------------------- |
| Organization    | belongs to   | The organization it is for; exactly one current subscription per organization               |
| Subscriber      | is held by   | The individual or legal entity that holds it ([`data-models/subscriber.md`](subscriber.md)) |
| Billing account | is paid by   | Its subscriber's account in the payment engine, on paid plans                               |

## Where It Lives

Owned by `svc-subscriptions` (a module of the domain-services repository `cdk-modulith-core`; exists from the first organization, since it
provisions `FREE`), in the DynamoDB table `subscriptions` (partition key `orgId`), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md). Written by the
`organization.created` consumer and by the `billing.*` consumers; read by `GET /v1/subscription` and by
the Lambdas that enforce limits and status.
