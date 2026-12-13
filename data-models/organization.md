---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-12-13
status: needs-review
tags: [data-model, organization, holding, subscriber, organizations]
related_docs:
  [
    business-decisions/BDR-002-roles-and-paying-entity.md,
    data-models/README.md,
    data-models/member.md,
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
> named human's curation (ADR-015). Revised on 2026-12-11 for AVL-30 and AVL-46: the organization belongs
> to a subscriber, has a kind of group, copies its people limit from `subscription.changed`, and its slug
> may change. Revised on 2026-12-13 by AVL-80: the kind of group has a category, `type` is `SINGLE` or
> `HOLDING`, only free organizations count, and the creator's member is also their access.

## Business Definition

The group whose members use the platform — a company, a team, a school. It belongs to one **subscriber**
(its creator, or a legal entity that pays for it; until 2026-12-11 the organization was the subscriber
itself). Everything a customer owns
(members, subscription, data) belongs to exactly one organization, and every organization-scoped request
acts on exactly one. It is created by its first person right after they gave their own data, and that
person becomes its company admin; the system then provisions its `FREE` subscription from the creation event
([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)). An organization may be a **holding**
that groups other organizations (phase 2). Vocabulary: [`glossary/organizations.md`](../glossary/organizations.md).

## Key Fields

| Field                                                               | Business Meaning                                                                                                                                                                                                                                                                                                                              | Constraints                                                                                                                                                                                   |
| ------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `orgId`                                                             | The organization's identity, used in every key and in the user context the authorizer builds                                                                                                                                                                                                                                                  | Required; ULID, never sequential; immutable                                                                                                                                                   |
| `slug`                                                              | The organization's current name in URLs and in the `X-Org` request header; screens work with it, the authorizer resolves it to `orgId` (decided 2026-11-17, [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md))                                                                                                         | Required; lowercase kebab, 3–39 characters, no reserved word; unique through its `organizationSlugs` item (`TAKEN`); may change since 2026-12-11, and the old slug stays `RETIRED` for 5 days |
| `name`                                                              | The company's name as shown to its members                                                                                                                                                                                                                                                                                                    | Required — the mandatory datum of the first onboarding screen                                                                                                                                 |
| `category`, `kind`, `kindDetails`                                   | The kind of group in two levels — a category (`WORK`, `SPORTS`, `EDUCATION`, `COMMUNITY`) and a kind inside it (`COMPANY`, `COMPANY_TEAM`, `SPORTS_TEAM`, `ESPORTS_TEAM`, `STUDENTS`, `CLASS`, `VOLUNTEERS`, `FRIENDS_FAMILY`, `OTHER`) — and that kind's own fields ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 2) | `kind` required, `category` derived from it (since 2026-12-12); every detail in `kindDetails` optional                                                                                        |
| `subscriberId`                                                      | The subscriber it belongs to, an individual (its creator's `personId`) or a legal entity ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md) decision 8)                                                                                                                                                                   | Required; the creator's at creation (added 2026-12-11)                                                                                                                                        |
| `activeMemberCount`, `maxPeople`, `maxTeams`, `subscriptionVersion` | Its active members, and the plan's people and teams limits copied from `subscription.changed` with the version they came in                                                                                                                                                                                                                   | Limits absent until the event arrives, and a join or a new team fails meanwhile (added 2026-12-11; `maxTeams` 2026-12-13)                                                                     |
| `type`                                                              | `SINGLE` or `HOLDING` (`company` or `holding` until 2026-12-13, renamed so it no longer collides with the kind `COMPANY`)                                                                                                                                                                                                                     | Required; a holding cannot be a child of another holding                                                                                                                                      |
| `countedAsFree`                                                     | Whether it holds one of its subscriber's free places                                                                                                                                                                                                                                                                                          | `true` for a free organization at creation; cleared when it goes paid, giving the place back (added 2026-12-12)                                                                               |
| `parentOrgId`                                                       | The holding this company belongs to, if any                                                                                                                                                                                                                                                                                                   | Optional; must reference a `HOLDING`; two levels at most                                                                                                                                      |
| `orgAdminCount`                                                     | How many company admins the organization has                                                                                                                                                                                                                                                                                                  | Starts at 1; never below 1 — the condition that protects the last company admin ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md))                                         |
| `teamCount`                                                         | How many teams the organization has; the free plan allows one ([ADR-018](../decisions/ADR-018-teams-and-team-feed.md) decision 7, added 2026-11-22)                                                                                                                                                                                           | Starts at 0; conditioned in the transaction that creates a team, never a count of `teams`                                                                                                     |
| `timeZone`                                                          | The organization's IANA time zone (`Europe/Madrid`); sets where every quota period and ranking window begins                                                                                                                                                                                                                                  | Required; detected from the creator's browser at creation and confirmed by them; one per organization, never the requester's                                                                  |
| `createdAt`, `updatedAt`                                            | Creation (the `startDate` of its `FREE` subscription) and last change                                                                                                                                                                                                                                                                         | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                                                                                                                                    |

## State Lifecycle

The organization has no status of its own: its state is its subscription's. Suspension or closure, and
what happens to members and data, are not decided.

## Business Rules

- Created together with its creator's member (`ORG_ADMIN`, `ACTIVE`, `SELF`, holding only the
  `personId`), its slug registration (`organizationSlugs[slug]`, `TAKEN`, written only if absent) and its
  subscriber's count of free organizations in one transaction; there is no organization without a
  member, and no two organizations share a slug. A subscriber holds at most `maxFreeOrganizations` free
  organizations (1 today); one more answers `403` (since 2026-12-09). Only free organizations count: a
  paid one never does, and a free one that goes paid gives its place back (since 2026-12-12).
- Changing the slug, or deleting the organization, retires the old slug in the same transaction; it stays
  reserved for 5 days, until its `ttl` (since 2026-12-11).
- The `orgId` never reveals how many customers exist.
- Gets its `FREE` subscription provisioned by `svc-subscriptions` from `organization.created` within
  milliseconds of its creation; nothing assumes the free plan meanwhile, and a join fails until
  `subscription.changed` has brought `maxPeople` (since 2026-12-11)
  ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md), [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)).
- `organization.created` carries `slug`, `name`, `category`, `kind`, `timeZone`, `createdByPersonId`,
  `subscriberId` and `createdAt` (since 2026-12-13), so its consumers need no read back.
- `timeZone` travels in `organization.created` and, when it changes, `organization.changed`; `svc-kudos` keeps a copy in its kudos settings ([ADR-015](../decisions/ADR-015-kudos-service-and-tables.md)).
- Removing a company from a holding is a change of `parentOrgId`; inherited access disappears with it.
- Group-wide operations on a holding are explicit (`/v1/holdings/{id}/…`); a single-organization
  operation never spans children.

## Relationships

| Related Entity | Relationship               | Business Meaning                                                                              |
| -------------- | -------------------------- | --------------------------------------------------------------------------------------------- |
| Organization   | belongs to (`parentOrgId`) | A company may belong to one holding; a holding has many companies                             |
| Member         | has many                   | The persons on its roster and who may act in it, each with a role; at least one company admin |
| Invitation     | has many                   | Pending offers to join it                                                                     |
| Subscription   | has exactly one current    | `FREE` from creation, a paid plan after an upgrade; it carries the customer's status          |

## Where It Lives

Owned by `svc-organizations` (a module of the domain-services repository `cdk-modulith-core`, built by AVL-30), in the DynamoDB table
`organizations` (partition key `orgId`, a stream that feeds `organization.created`; the GSI `byParent`
comes with holdings), the
slug registry `organizationSlugs` (partition key `slug`; `orgId`, `status` `TAKEN` or `RETIRED`,
`retiredAt`, `ttl`; read by the authorizers to resolve `X-Org`) and `subscriberCounters` (partition key
`subscriberId`; `freeOrganizationsCount`, `maxFreeOrganizations`), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md). Created by
`POST /v1/organizations`; the authorizers will read it to resolve `X-Org` and holdings (AVL-18). Built
by AVL-30 (`cdk-modulith-core` `7e237c9`): its creation writes `freeOrganizationsCount` only, so with no
`maxFreeOrganizations` on the counter the condition fails at a subscriber's second free organization,
which is today's number (1).
