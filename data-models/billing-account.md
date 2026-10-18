---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-10-18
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

The entity that pays: the account in the external payment engine, the link between the paying legal
entity and the customer the engine knows, through which checkout, payment methods, invoices and taxes are handled. It is
created **when the organization starts its first upgrade**, never at sign-up, and it is the only place in
the platform that references the engine's customer. Everything the engine holds (cards, invoices) stays
in the engine and is shown through its hosted portal; the platform stores the reference and nothing else.

## Key Fields

| Field                                | Business Meaning                                                | Constraints                                                                                      |
| ------------------------------------ | --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| `billingId`                          | The account's own identifier                                    | Required; ULID                                                                                   |
| `orgId`                              | The organization that opened it                                 | Required; a company or a holding; one billing account per organization                           |
| `externalId`                         | The customer in the external payment engine                     | Required; no provider name in the attribute; webhooks are matched through it                     |
| `termsAcceptedBy`, `termsAcceptedAt` | Who accepted the terms on behalf of the paying entity, and when | Required; the `personId` of the org admin who completed the checkout; `YYYY-MM-DDTHH:mm:ss.sssZ` |
| `status`                             | Whether the account is usable                                   | `active` is the only value named                                                                 |
| `createdAt`, `updatedAt`             | Creation and last change                                        | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                                       |

## State Lifecycle

Created `active` by the first `POST /v1/billing/checkout` of an organization. Closure is not decided.

## Business Rules

- Created only at upgrade, by an `org_admin`; an organization on the `free` subscription has none.
- Pays for the organization that opened it and, for a holding, optionally for its companies; each keeps
  its own subscription, which names the paying `billingId` (consolidated billing,
  [BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)).
- The legal entity's data (legal name, tax id, address) is the engine's, collected at checkout; no legal
  representative is modelled.
- Webhooks from the engine are attributed to an organization through `externalId`, verified by the
  engine's signature, and processed idempotently by the engine's event id.
- No other service reads this entity; the plan is read from the subscription.
- Whether an `engine` attribute accompanies `externalId` is ADR-014 open item 3.

## Relationships

| Related Entity | Relationship         | Business Meaning                                               |
| -------------- | -------------------- | -------------------------------------------------------------- |
| Organization   | opened by / pays for | The organization that opened it; the organizations it pays for |
| Subscription   | corresponds          | The paid plan the engine bills through this account            |

## Where It Lives

Owned by `svc-billing` (its own stack in the domain-services repository `cdk-svc-core-subscriptions`, created with the first paid plan), in the DynamoDB
table `billing` (partition key `billingId`, GSI `byOrg`, GSI `byExternalId`), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md). Written by the
checkout and webhook use cases; the engine's API key and webhook secret are SSM `SecureString` parameters
read only by this service.
