---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-12-13
status: needs-review
tags:
  [
    data-model,
    member,
    membership,
    role,
    scope,
    organizations,
    authorization,
    invitations,
    teams,
    product-tour,
    target,
  ]
related_docs:
  [
    business-decisions/BDR-002-roles-and-paying-entity.md,
    business-decisions/BDR-005-mvp-first-steps.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-009-authorization-with-cedar-policies.md,
    decisions/ADR-018-teams-and-team-feed.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md,
    data-models/README.md,
    data-models/person.md,
    data-models/organization.md,
    data-models/invitation.md,
    data-models/team.md,
    flows/invite-and-join.md,
    flows/product-tour.md,
    glossary/organizations.md,
    patterns/communication-across-boundaries.md,
    patterns/dynamodb-table-per-entity.md,
  ]
---

# Data Model: Member

> `status` is `needs-review`, and this model is **target**: AI-drafted on 2026-11-23 from
> [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decisions 5, 11 and 15 and
> [ADR-018](../decisions/ADR-018-teams-and-team-feed.md); AVL-30 builds the first member. Awaiting a
> named human's curation (ADR-015). When the two disagree, the ADR decides. Revised on 2026-12-11 from
> [ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md): a
> member is a person, keyed by their `personId`. Revised on 2026-12-13 by AVL-80: the member is also the
> membership (there is no `memberships` table since 2026-12-12), it holds no copy of the person's name or
> email, and its enum values are upper case.

## Business Definition

A member is a person on an organization's roster, known by their `personId` from the moment an
administrator adds them. Adding someone finds or creates their account, so their `personId` exists
before they first sign in, while their person is created in that first session ([ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md)). It is what the
organization manages: who is in it, in which teams, with which role and title, and what kudos, teams and
rankings refer to.

Since 2026-12-12 the member is also the person's **membership**: the access the API authorizers check on
every organization-scoped request — with which role, over which scope (the organization alone, or every
child of a holding), and whether it is in force. Nothing in Cognito (groups, attributes, tokens) decides
where a person may act. Until then a separate `memberships` item held the access.

The member holds no copy of the person: their name and email are the person module's, so nothing has to
keep them in step (decided 2026-12-13). Where an invitee's or a held member's name waits until their
person exists is [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) open item 9.

## Key Fields

| Field                                    | Business Meaning                                                                  | Constraints                                                                              |
| ---------------------------------------- | --------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| `orgId`, `personId`                      | The organization and the person this member is                                    | Key; one member per person; the `personId` exists from the invitation (since 2026-12-11) |
| `title`                                  | Profile information, such as "Product designer"                                   | Optional; grants nothing                                                                 |
| `role`                                   | What the member may do, as a coarse label Cedar policies name                     | `ORG_ADMIN`, `MEMBER_ADMIN` or `ORG_MEMBER` (BDR-002)                                    |
| `scope`                                  | `SELF`: this organization only; `DESCENDANTS`: also every child of the holding    | `DESCENDANTS` is meaningful only when the organization is a holding                      |
| `teamIds`                                | The member's teams                                                                | Kept with `teamMembers` in one transaction (ADR-018 decision 1)                          |
| `status`                                 | `INVITED`, `ACTIVE` or `INACTIVE`                                                 | Only `ACTIVE` is admitted by the authorizers                                             |
| `held`                                   | Added by the product tour; no invitation exists yet                               | Cleared when the tour sends the invitation                                               |
| `invitationId`, `invitedAt`, `sourceRef` | The current invitation, when it was sent and, on an import, the row that wrote it | A resend waits 24 hours after `invitedAt` (since 2026-11-23)                             |
| `tourCompletedAt`                        | When this person finished the product tour in this organization                   | Set once on the person's own member; no business rule reads it                           |
| `createdAt`, `joinedAt`, `updatedAt`     | When it was added, joined and last changed                                        | ISO 8601, UTC                                                                            |

## State Lifecycle

1. **`INVITED`** — added by an administrator, by the product tour (`held`) or, on the paid plan, by an
   import. A held member has no invitation until the tour sends it.
2. **`ACTIVE`** — the person accepted the invitation: the member becomes `ACTIVE`, in one transaction
   within the people limit (`maxPeople`, which must have arrived with `subscription.changed`). The
   organization's creator is `ACTIVE`, `ORG_ADMIN` and `SELF` from the creation's transaction.
3. **`INACTIVE`** — an administrator inactivated an active member. The authorizers refuse them; they leave
   the pickers, the people limit and billing, and keep their kudos. Reactivating returns them to
   `ACTIVE`, under the people limit.

A member who never joined can be **deleted**, which removes its invitation, its team memberships and,
through `member.deleted`, the kudos given to it. A member who joined can only be inactivated. No
`member.created` is published until a consumer needs one (decided 2026-12-13).

## Business Rules

- One member per person in an organization, by the key. Adding again someone invited who has not joined
  resends the invitation, at most once every 24 hours; someone who joined receives nothing; a held member
  receives their invitation.
- Checked on **every organization-scoped request** by the authorizers, which read the member strongly
  consistent and admit only `ACTIVE`; revocation takes effect within their cache TTL (about five
  minutes).
- **Direct beats inherited.** A member of a child organization is governed there by that member, even
  when the person is also a holding's member with `scope: DESCENDANTS`. The role inherited from a holding
  is the same in every child.
- `ORG_ADMIN` includes every permission of `MEMBER_ADMIN`; only an `ORG_ADMIN` changes roles. An
  organization always keeps at least one `ORG_ADMIN`: revoking or removing one is conditioned on the
  organization's `orgAdminCount`, updated in the same transaction
  ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 14).
- Platform staff are never members of customer organizations.
- Organization-scoped data in other modules refers to a member by `personId`, within the organization's
  partition.
- A kudo can go to an `INVITED` or `ACTIVE` member, never an `INACTIVE` one.
- A held member's first kudo consumes no quota (ADR-015 decision 12).

## Relationships

| Related Entity | Relationship            | Business Meaning                             |
| -------------- | ----------------------- | -------------------------------------------- |
| Person         | is                      | The person this member is, by `personId`     |
| Organization   | belongs to              | The roster it is on, and the access it gives |
| Invitation     | has at most one current | The offer that turns it into a joined member |
| Team           | belongs to many         | Through `teamMembers` and `teamIds`          |
| Kudo           | receives and gives      | By `personId`, in `svc-kudos`                |

## Where It Lives

Owned by the organizations module of `cdk-modulith-core`, in the table `members` (`orgId` /
`personId`; until 2026-12-11 `orgId` / `memberId`, with a `memberEmails` guard table), with a GSI
`byPerson` (`personId` / `orgId`, projecting `status`) that lists a person's organizations for
`GET /v1/people/me/organizations`. An index lags a write by a fraction of a second, so the authorizers
never read it. The table's ARN is published in SSM: both API authorizers and `svc-kudos` read `members`
with `GetItem` and `BatchGetItem` only, and its attributes `role`, `scope`, `status`, `teamIds` and
`held` are a published contract
([`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md),
Exceptions). Written only by the organizations module.
