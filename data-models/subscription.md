---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-09-29
status: needs-review
tags: [data-model, subscription, plan, free-tier, subscriptions]
related_docs:
  [
    data-models/README.md,
    data-models/organization.md,
    data-models/billing-account.md,
    glossary/subscriptions.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    patterns/dynamodb-table-per-entity.md,
  ]
---

# Data Model: Subscription

> `status` is `needs-review`: AI-drafted on 2026-09-29 from
> [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md); no code exists yet — the service
> is created with the first paid plan. Awaiting a named human's curation (ADR-015).

## Business Definition

The paid plan an organization is on: which plan, whether it is in force, until when. It is what the
product consults to decide what the organization may do (limits, features). **An organization on the free
tier has no subscription**: "free" is the absence of an active paid subscription, and its limits come from
the plan catalogue. A subscription comes into existence when the organization upgrades and the external
payment engine confirms it; it carries a reference to its counterpart in that engine (`externalId`) — the
one place the domain acknowledges an external engine, kept for correlation.

## Key Fields

| Field                    | Business Meaning                                                       | Constraints                                                                |
| ------------------------ | ---------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| `subscriptionId`         | The subscription's own identifier                                      | Required; ULID                                                             |
| `orgId`                  | The subscriber                                                         | Required; at most one active subscription per organization                 |
| `plan`                   | The plan from the catalogue (`team`, … — never `free`)                 | Required                                                                   |
| `status`                 | `active`, `past_due`, `canceled`, … — the lifecycle the engine reports | Required; the value set follows the engine's events, translated by billing |
| `currentPeriodEnd`       | When the current paid period ends                                      | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                 |
| `externalId`             | The subscription in the external payment engine                        | Required; no provider name in the attribute                                |
| `createdAt`, `updatedAt` | Creation and last change                                               | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                 |

## State Lifecycle

Created `active` from `billing.subscription.activated`; updated from `billing.subscription.updated`
(plan or period change) and `billing.payment.failed` (`past_due`); ends with
`billing.subscription.canceled`. Whether a canceled subscription is kept as history or replaced is
ADR-014 open item 2.

## Business Rules

- No row for the free tier; plan limits for `free` and every other plan are catalogue configuration of
  `svc-subscriptions`.
- The plan is read only from this entity (or its cached result), never from the payment engine.
- Every change is driven by a billing event and emits `subscription.changed { orgId, plan, status }`.

## Relationships

| Related Entity  | Relationship | Business Meaning                                 |
| --------------- | ------------ | ------------------------------------------------ |
| Organization    | belongs to   | The subscriber                                   |
| Billing account | corresponds  | The organization's account in the payment engine |

## Where It Lives

Owned by `svc-subscriptions` (its own stack and repository, created with the first paid plan), in the
DynamoDB table `subscriptions` (partition key `subscriptionId`, GSI `byOrg`), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md). Written only from
billing events; read by `GET /v1/subscription` and by the Lambdas that enforce limits.
