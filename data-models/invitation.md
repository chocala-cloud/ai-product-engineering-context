---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-12-11
status: needs-review
tags: [data-model, invitation, onboarding, organizations, membership]
related_docs:
  [
    data-models/README.md,
    data-models/organization.md,
    data-models/membership.md,
    data-models/person.md,
    glossary/organizations.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    flows/onboarding.md,
    flows/invite-and-join.md,
    data-models/member.md,
    patterns/dynamodb-table-per-entity.md,
  ]
---

# Data Model: Invitation

> `status` is `needs-review`: AI-drafted on 2026-09-28/29 from
> [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md); no code exists yet. Awaiting a
> named human's curation (ADR-015).
>
> **Updated on 2026-11-23 for AVL-46** from ADR-012 decision 11 as amended on 2026-11-21 to 2026-11-23:
> an invitation belongs to a member, its token is derived from `invitationId`, a resend supersedes the
> previous invitation and waits 24 hours. When this model and the ADR disagree, the ADR decides.
>
> **Updated on 2026-12-11 for AVL-46** from [ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md): the invitee's identity exists from the invitation, so
> the invitation names their `personId`, and a new account's invitation is Cognito's own message with a
> temporary password.

## Business Definition

An organization administrator's offer, sent to an **address on a channel** (an email today), to join the
organization with a given role. It is how every membership other than the creator's is created: the
invitee follows the link, signs in or registers, creates their person if they have none, and accepts —
the platform then turns the invitation into a membership. The invitation targets an address, and
since 2026-12-11 the identity that address leads to: adding the member finds or creates the invitee's
account, so the invitation carries their `personId` ([ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md)). No person is created on their behalf; they
create it in their first session.

## Key Fields

| Field                    | Business Meaning                                                        | Constraints                                                                                                    |
| ------------------------ | ----------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `tokenHash`              | The secret in the invitation link, stored only as its hash              | Required; the token is HMAC-SHA-256 of `invitationId` under the module's secret, never stored                  |
| `invitationId`           | The invitation's identifier, from which the token is derived            | Required; kept on the member as its current invitation (since 2026-11-22)                                      |
| `personId`               | The invitee, the member this invitation would turn into a joined member | Required; the invitee's identity is found or created when they are added (since 2026-12-11; it was `memberId`) |
| `orgId`                  | The organization the invitee would join                                 | Required                                                                                                       |
| `channel`                | How the invitation is delivered and checked: `EMAIL` today              | Required; `PHONE` and an open `LINK` later                                                                     |
| `address`                | Whom to reach on that channel — the invited email                       | Required for `EMAIL`/`PHONE`; null for `LINK`                                                                  |
| `role`                   | The role the membership will carry                                      | Required; same vocabulary as the membership role                                                               |
| `status`                 | `pending`, `accepted`, `expired`, `revoked` or `superseded`             | Required; `superseded` since 2026-11-22                                                                        |
| `invitedByPersonId`      | Who issued it                                                           | Required; audit and the pending list                                                                           |
| `createdAt`, `expiresAt` | When it was issued and when it stops being valid                        | Seven days; `YYYY-MM-DDTHH:mm:ss.sssZ`. A `ttl` attribute removes stale items later                            |

## State Lifecycle

1. **pending** — created by an administrator; the link is sent on the channel.
2. **accepted** — a signed-in person whose verified address matches accepted it: the membership is
   created and the invitation marked used in one transaction.
3. **expired** — seven days passed without acceptance; the link no longer works.
4. **revoked** — withdrawn by an administrator before acceptance.
5. **superseded** — a resend replaced it with a new invitation and a new token; its link no longer works
   (since 2026-11-22).

## Business Rules

- **Accepted only by the invited address.** On `EMAIL`, the accepter's verified email (the claim of the
  identity they signed in with, verified by Cognito or the federated provider) must equal `address`;
  otherwise the acceptance is refused. A `LINK` invitation has no such check by design.
- Accepting creates a membership, never a second person: an invitee who already has a person gets a
  membership added to it.
- The token is single-use and compared by hash; the clear value is never stored. Because it is derived
  from `invitationId`, `invitation-emails` rebuilds the link from the `invitations` stream and sends it
  through the notifications module ([`flows/invite-and-join.md`](../flows/invite-and-join.md)). An
  account that has never signed in receives Cognito's invitation instead, with a temporary password and
  the same link (since 2026-12-11).
- Adding again a member who was invited and has not joined resends: a new invitation, the previous one
  `superseded`, at most once every 24 hours per member.
- Accepting also makes the member `active` and counts toward the plan's people limit, in the same
  transaction ([`data-models/member.md`](member.md)).
- Acceptance and the membership creation are one transaction across the two tables.
- Inviting an existing person by `personId` (`invitedPersonId`) and finding pending invitations by email
  are later options ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md), open item 5).

## Relationships

| Related Entity | Relationship | Business Meaning                                    |
| -------------- | ------------ | --------------------------------------------------- |
| Organization   | belongs to   | The organization extending the offer                |
| Person         | issued by    | The administrator who invited (`invitedByPersonId`) |
| Membership     | creates      | The membership that exists once accepted            |
| Member         | belongs to   | The member it was sent for (`orgId` / `personId`)   |

## Where It Lives

Owned by `svc-organizations` (a module of the domain-services repository `cdk-modulith-core`, not created yet), in the DynamoDB table
`invitations` (partition key `tokenHash`, GSI `byOrg` for the pending list, TTL on `ttl`), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md). Written by
adding a member and accepting; the email leaves asynchronously, from the table's stream.
