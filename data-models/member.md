---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-12-11
status: needs-review
tags:
  [data-model, member, organizations, invitations, teams, product-tour, target]
related_docs:
  [
    business-decisions/BDR-005-mvp-first-steps.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-018-teams-and-team-feed.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md,
    data-models/README.md,
    data-models/membership.md,
    data-models/invitation.md,
    data-models/team.md,
    flows/invite-and-join.md,
    flows/product-tour.md,
    patterns/communication-across-boundaries.md,
  ]
---

# Data Model: Member

> `status` is `needs-review`, and this model is **target**: AI-drafted on 2026-11-23 from
> [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decisions 5, 11 and 15 and
> [ADR-018](../decisions/ADR-018-teams-and-team-feed.md); no code exists. Awaiting a named human's
> curation (ADR-015). When the two disagree, the ADR decides. Revised on 2026-12-11 from [ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md): a member
> is a person, keyed by their `personId`.

## Business Definition

A member is a person on an organization's roster, known by their `personId` from the moment an
administrator adds them. Adding someone finds or creates their account, so their `personId` exists
before they first sign in, while their person is created in that first session ([ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md)). It is what the
organization manages: who is in it, in which teams, with which role and title, and what kudos, teams and
rankings refer to. Once the person accepts their invitation the member also has a membership, which is
what the authorizers read
([`data-models/membership.md`](membership.md)).

## Key Fields

| Field                                    | Business Meaning                                                                  | Constraints                                                                              |
| ---------------------------------------- | --------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| `orgId`, `personId`                      | The organization and the person this member is                                    | Key; one member per person; the `personId` exists from the invitation (since 2026-12-11) |
| `name`, `email`                          | What the administrator wrote; they pre-fill the person's form                     | The email led to the person's identity                                                   |
| `title`                                  | Profile information, such as "Product designer"                                   | Optional; grants nothing                                                                 |
| `role`                                   | `org_admin`, `member_admin` or `member`                                           | Also on the membership; both change in one transaction                                   |
| `teamIds`                                | The member's teams                                                                | Kept with `teamMembers` in one transaction (ADR-018 decision 1)                          |
| `status`                                 | `invited`, `active` or `inactive`                                                 | Also on the membership once joined                                                       |
| `held`                                   | Added by the product tour; no invitation exists yet                               | Cleared when the tour sends the invitation                                               |
| `invitationId`, `invitedAt`, `sourceRef` | The current invitation, when it was sent and, on an import, the row that wrote it | A resend waits 24 hours after `invitedAt` (since 2026-11-23)                             |
| `tourCompletedAt`                        | When this person finished the product tour in this organization                   | Set once on the person's own member; no business rule reads it                           |
| `createdAt`, `joinedAt`, `updatedAt`     | When it was added, joined and last changed                                        | ISO 8601, UTC                                                                            |

## State Lifecycle

1. **invited** — added by an administrator, by the product tour (`held`) or, on the paid plan, by an
   import. A held member has no invitation until the tour sends it.
2. **active** — the person accepted the invitation: the member becomes `active` and a membership is
   created, in one transaction within the people limit (`maxPeople`, which must have arrived with
   `subscription.changed`).
3. **inactive** — an administrator inactivated an active member. They leave the pickers, the people limit
   and billing, and keep their kudos. Reactivating returns them to `active`, under the people limit.

A member who never joined can be **deleted**, which removes its invitation, its team memberships and,
through `member.deleted`, the kudos given to it. A member who joined can only be inactivated.

## Business Rules

- One member per person in an organization, by the key. Adding again someone invited who has not joined resends the
  invitation, at most once every 24 hours; someone who joined receives nothing; a held member receives
  their invitation.
- Organization-scoped data in other modules refers to a member by `personId`, within the organization's
  partition.
- A kudo can go to an `invited` or `active` member, never an `inactive` one.
- A held member's first kudo consumes no quota (ADR-015 decision 12).

## Relationships

| Related Entity | Relationship            | Business Meaning                             |
| -------------- | ----------------------- | -------------------------------------------- |
| Organization   | belongs to              | The roster it is on                          |
| Invitation     | has at most one current | The offer that turns it into a joined member |
| Membership     | has, once joined        | The access the authorizers read              |
| Team           | belongs to many         | Through `teamMembers` and `teamIds`          |
| Kudo           | receives and gives      | By `personId`, in `svc-kudos`                |

## Where It Lives

Owned by the organizations module of `cdk-modulith-core`, in the table `members` (`orgId` /
`personId`; until 2026-12-11 `orgId` / `memberId`, with a `memberEmails` guard table).
`svc-kudos` reads `members` with `GetItem` and `BatchGetItem` only, through the ARN organizations
publishes in SSM; its attributes `status`, `teamIds` and `held` are a published contract
([`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md),
Exceptions).
