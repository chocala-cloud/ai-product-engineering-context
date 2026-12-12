---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-12-11
status: needs-review
tags: [data-model, billing, payments, external-engine, subscriptions]
related_docs:
  [
    business-decisions/BDR-002-roles-and-paying-entity.md,
    data-models/README.md,
    data-models/organization.md,
    data-models/subscription.md,
    glossary/subscriptions.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    patterns/dynamodb-table-per-entity.md,
  ]
---

# Data Model: Billing account

> `status` is `needs-review`: AI-drafted on 2026-09-29 from
> [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md); no code exists yet — the service
> is created with the first paid plan. Awaiting a named human's curation (ADR-015).

## Business Definition

A subscriber's account with the external payment engine (revised 2026-12-11: until then it was the
paying entity itself, opened by an organization): the link between the subscriber and the customer the
engine knows, through which checkout, payment methods, invoices and taxes are handled. It is
created **at the subscriber's first payment**, in the first payment's workflow, never at sign-up, and it is the only place in
the platform that references the engine's customer. Everything the engine holds (cards, invoices) stays
in the engine and is shown through its hosted portal; the platform stores the reference and nothing else.

## Key Fields

| Field                                | Business Meaning                                                | Constraints                                                                                             |
| ------------------------------------ | --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `billingAccountId`                   | The account's own identifier                                    | Required; ULID; it was `billingId` until 2026-12-11                                                     |
| `subscriberId`                       | The subscriber it belongs to, an individual or a legal entity   | Required; one billing account per subscriber (since 2026-12-11; it was the organization that opened it) |
| `externalId`                         | The customer in the external payment engine                     | Required; no provider name in the attribute; webhooks are matched through it                            |
| `termsAcceptedBy`, `termsAcceptedAt` | Who accepted the terms on behalf of the paying entity, and when | Required; the `personId` of the org admin who completed the checkout; `YYYY-MM-DDTHH:mm:ss.sssZ`        |
| `status`                             | Whether the account is usable                                   | `active` is the only value named                                                                        |
| `createdAt`, `updatedAt`             | Creation and last change                                        | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                                              |

## State Lifecycle

Created `active` by a subscriber's first payment. Closure is not decided.

## Business Rules

- Created only at a subscriber's first payment; a subscriber whose only organization is on `free` has
  none.
- Pays for all of its subscriber's organizations; each keeps its own subscription, which names the
  paying `billingAccountId` (consolidated billing,
  [BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md), revised 2026-12-11).
- A legal entity's data and representative are the subscriber's
  ([`data-models/subscriber.md`](subscriber.md)); the engine collects what its invoices need.
- Webhooks from the engine are attributed to an organization through `externalId`, verified by the
  engine's signature, and processed idempotently by the engine's event id.
- No other service reads this entity; the plan is read from the subscription.
- Whether an `engine` attribute accompanies `externalId` is ADR-014 open item 3.

## Relationships

| Related Entity | Relationship | Business Meaning                                                                              |
| -------------- | ------------ | --------------------------------------------------------------------------------------------- |
| Subscriber     | belongs to   | The subscriber whose organizations it pays for ([`data-models/subscriber.md`](subscriber.md)) |
| Subscription   | corresponds  | The paid plan the engine bills through this account                                           |

## Where It Lives

Owned by `svc-billing` (a module of the domain-services repository `cdk-modulith-core`, created with the first paid plan), in the DynamoDB
table `billing` (partition key `billingAccountId`, GSI `bySubscriber`, GSI `byExternalId`), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md). Written by the
checkout and webhook use cases; the engine's API key and webhook secret are SSM `SecureString` parameters
read only by this service.
