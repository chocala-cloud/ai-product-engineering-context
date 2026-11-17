---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-11-17
status: needs-review
tags: [data-model, organization, holding, subscriber, organizations]
related_docs:
  [
    business-decisions/BDR-002-roles-and-paying-entity.md,
    data-models/README.md,
    data-models/membership.md,
    data-models/invitation.md,
    data-models/subscription.md,
    data-models/kudos-settings.md,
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
person becomes its company admin; the system then provisions its `free` subscription from the creation event
([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)). An organization may be a **holding**
that groups other organizations (phase 2). Vocabulary: [`glossary/organizations.md`](../glossary/organizations.md).

## Key Fields

| Field                    | Business Meaning                                                                                                                                                                                                              | Constraints                                                                                                                                           |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| `orgId`                  | The organization's identity, used in every key and in the user context the authorizer builds                                                                                                                                  | Required; ULID, never sequential; immutable                                                                                                           |
| `slug`                   | The organization's name in URLs and in the `X-Org` request header; screens work with it, the authorizer resolves it to `orgId` (decided 2026-11-17, [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)) | Required; lowercase kebab; unique through a registry item written in the creation transaction; immutable in v1                                        |
| `name`                   | The company's name as shown to its members                                                                                                                                                                                    | Required — the mandatory datum of the first onboarding screen                                                                                         |
| `type`                   | `company` or `holding`                                                                                                                                                                                                        | Required; a holding cannot be a child of another holding                                                                                              |
| `parentOrgId`            | The holding this company belongs to, if any                                                                                                                                                                                   | Optional; must reference a `holding`; two levels at most                                                                                              |
| `orgAdminCount`          | How many company admins the organization has                                                                                                                                                                                  | Starts at 1; never below 1 — the condition that protects the last company admin ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)) |
| `timeZone`               | The organization's IANA time zone (`Europe/Madrid`); sets where every quota period and ranking window begins                                                                                                                  | Required; detected from the creator's browser at creation and confirmed by them; one per organization, never the requester's                          |
| `createdAt`, `updatedAt` | Creation (the `startDate` of its `free` subscription) and last change                                                                                                                                                         | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                                                                                            |

## State Lifecycle

Only `active` is defined. Suspension or closure, and what happens to memberships and data, are not
decided.

## Business Rules

- Created together with its `org_admin` membership and its slug registration (`organizationSlugs[slug]`,
  written only if absent) in one transaction; there is no organization without a member, and no two
  organizations share a slug.
- The `orgId` never reveals how many customers exist.
- Gets its `free` subscription provisioned by `svc-subscriptions` from `organization.created` within
  milliseconds of its creation; readers treat a missing subscription as `free` / `active` meanwhile
  ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md), [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)).
- `timeZone` travels in `organization.created` and, when it changes, `organization.changed`; `svc-kudos` keeps a copy in its kudos settings ([ADR-015](../decisions/ADR-015-kudos-service-and-tables.md)).
- Removing a company from a holding is a change of `parentOrgId`; inherited access disappears with it.
- Group-wide operations on a holding are explicit (`/v1/holdings/{id}/…`); a single-organization
  operation never spans children.

## Relationships

| Related Entity | Relationship               | Business Meaning                                                                     |
| -------------- | -------------------------- | ------------------------------------------------------------------------------------ |
| Organization   | belongs to (`parentOrgId`) | A company may belong to one holding; a holding has many companies                    |
| Membership     | has many                   | The persons who may act in it, each with a role; at least one company admin          |
| Invitation     | has many                   | Pending offers to join it                                                            |
| Subscription   | has exactly one current    | `free` from creation, a paid plan after an upgrade; it carries the customer's status |

## Where It Lives

Owned by `svc-organizations` (its own stack in the domain-services repository `cdk-svc-core-subscriptions`, not yet created), in the DynamoDB table
`organizations` (partition key `orgId`, GSI `byParent`) and the slug registry `organizationSlugs`
(partition key `slug`, attribute `orgId`; read by the authorizers to resolve `X-Org`), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md). Created by
`POST /v1/organizations`; read by both API authorizers to resolve holdings.
