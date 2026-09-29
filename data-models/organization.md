---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-09-29
status: needs-review
tags: [data-model, organization, holding, subscriber, organizations]
related_docs:
  [
    data-models/README.md,
    data-models/membership.md,
    data-models/invitation.md,
    data-models/subscription.md,
    glossary/organizations.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    flows/onboarding.md,
    patterns/dynamodb-table-per-entity.md,
  ]
---

# Data Model: Organization

> `status` is `needs-review`: AI-drafted on 2026-09-28/29 from
> [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md); no code exists yet. Awaiting a
> named human's curation (ADR-015).

## Business Definition

The customer company whose employees use the platform — the **subscriber**: everything a customer owns
(members, subscription, data) belongs to exactly one organization, and every organization-scoped request
acts on exactly one. It is created by its first person right after they gave their own data, and that
person becomes its `owner`; it starts on the free tier, which needs no further record
([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)). An organization may be a **holding**
that groups other organizations (phase 2). Vocabulary: [`glossary/organizations.md`](../glossary/organizations.md).

## Key Fields

| Field                    | Business Meaning                                                                                  | Constraints                                                   |
| ------------------------ | ------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| `orgId`                  | The organization's identity, used in every organization-scoped request (`X-Org-Id`) and every key | Required; ULID, never sequential; immutable                   |
| `name`                   | The company's name as shown to its members                                                        | Required — the mandatory datum of the first onboarding screen |
| `type`                   | `company` or `holding`                                                                            | Required; a holding cannot be a child of another holding      |
| `parentOrgId`            | The holding this company belongs to, if any                                                       | Optional; must reference a `holding`; two levels at most      |
| `status`                 | Whether the organization is in service                                                            | `active` is the only value named                              |
| `createdAt`, `updatedAt` | Creation (the start of the free period) and last change                                           | `YYYY-MM-DDTHH:mm:ss.sssZ`                                    |

## State Lifecycle

Only `active` is defined. Suspension or closure, and what happens to memberships and data, are not
decided.

## Business Rules

- Created together with its `owner` membership in one transaction; there is no organization without a
  member.
- The `orgId` never reveals how many customers exist.
- On the free tier by construction: no subscription row exists until a paid plan
  ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)).
- Removing a company from a holding is a change of `parentOrgId`; inherited access disappears with it.
- Group-wide operations on a holding are explicit (`/v1/holdings/{id}/…`); a single-organization
  operation never spans children.

## Relationships

| Related Entity | Relationship               | Business Meaning                                                    |
| -------------- | -------------------------- | ------------------------------------------------------------------- |
| Organization   | belongs to (`parentOrgId`) | A company may belong to one holding; a holding has many companies   |
| Membership     | has many                   | The persons who may act in it, each with a role; at least the owner |
| Invitation     | has many                   | Pending offers to join it                                           |
| Subscription   | has at most one active     | The paid plan, when there is one                                    |

## Where It Lives

Owned by `svc-organizations` (its own stack and repository, not yet created), in the DynamoDB table
`organizations` (partition key `orgId`, GSI `byParent`), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md). Created by
`POST /v1/organizations`; read by both API authorizers to resolve holdings.
