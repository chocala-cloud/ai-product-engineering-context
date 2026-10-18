---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-10-18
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
> named human's curation (ADR-015).

## Business Definition

What an organization has contracted: **exactly one current subscription per organization, from the
moment the organization exists**. It names a product of the plan catalogue (`free` included), when it
started, until when the current period runs, and its state — which is also the state of the customer
(there is no status on the organization itself). The `free` subscription is provisioned by the system
from the organization's creation event; a paid one replaces it at upgrade, confirmed by the external
payment engine, and only then does the subscription carry a reference to its counterpart there
(`externalId`). The product consults this entity to decide what the organization may do (limits,
features); Cedar reads its `status` to refuse a suspended customer.

## Key Fields

| Field                    | Business Meaning                                                            | Constraints                                                                                 |
| ------------------------ | --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| `orgId`                  | The subscriber — the table's key: one current subscription per organization | Required; partition key                                                                     |
| `subscriptionId`         | The subscription's own identifier, for history and events                   | Required; ULID; changes when a new subscription replaces the current one                    |
| `plan`                   | The product contracted, from the plan catalogue (`free`, `team`, …)         | Required; must exist in `svc-subscriptions`' catalogue, which also holds each plan's limits |
| `status`                 | The state of the subscription and, with it, of the customer                 | Required; `active` · `trialing` · `past_due` · `suspended` · `canceled`                     |
| `startDate`              | When the current subscription started                                       | Required; `YYYY-MM-DDTHH:mm:ss.sssZ`; for `free`, the organization's creation               |
| `currentPeriodEnd`       | When the current paid or trial period ends                                  | Null for an open-ended `free`; set for paid periods and trials                              |
| `billingId`              | The billing account that pays it                                            | Null on `free`; may be a holding's account (BDR-002)                                        |
| `externalId`             | The subscription in the external payment engine                             | Null on `free`; required on a paid plan; no provider name in the attribute                  |
| `createdAt`, `updatedAt` | Creation and last change                                                    | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                                  |

## State Lifecycle

1. **`active` on `free`** — provisioned by `svc-subscriptions` when it consumes `organization.created`
   (from the `organizations` table's stream, through the platform bus), idempotently.
2. **`trialing`** — a trial with a `currentPeriodEnd`, if the product offers one (same row).
3. **`active` on a paid plan** — replaced from `billing.subscription.activated` at upgrade; `externalId`
   set.
4. **`past_due`** — from `billing.payment.failed`; **`suspended`** — the customer is blocked (by billing
   events or by staff, phase 2); **`canceled`** — from `billing.subscription.canceled`, after which the
   organization falls back to `free`.

Whether replaced rows are kept as history is open (ADR-014 open item 2); the current row is always the
one under `orgId`.

## Business Rules

- Every organization has one current subscription; a reader that finds none (the milliseconds between
  the organization's creation and the provisioning) treats it as `free` / `active`.
- No billing account and no `externalId` exist on `free`; both appear at the first upgrade
  ([`data-models/billing-account.md`](billing-account.md)).
- Plan limits are read from the catalogue by `plan`; the payment engine is never consulted for them.
- Every change emits `subscription.changed { orgId, plan, status }`.
- A `suspended` or `canceled` status is enforced by Cedar in the business Lambdas, not by the API
  authorizers, which only resolve identity and membership.

## Relationships

| Related Entity  | Relationship | Business Meaning                                                  |
| --------------- | ------------ | ----------------------------------------------------------------- |
| Organization    | belongs to   | The subscriber; exactly one current subscription per organization |
| Billing account | corresponds  | The organization's account in the payment engine, on paid plans   |

## Where It Lives

Owned by `svc-subscriptions` (its own stack in the domain-services repository `cdk-svc-core-subscriptions`; exists from the first organization, since it
provisions `free`), in the DynamoDB table `subscriptions` (partition key `orgId`), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md). Written by the
`organization.created` consumer and by the `billing.*` consumers; read by `GET /v1/subscription` and by
the Lambdas that enforce limits and status.
