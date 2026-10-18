---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-10-18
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
    patterns/dynamodb-table-per-entity.md,
  ]
---

# Data Model: Invitation

> `status` is `needs-review`: AI-drafted on 2026-09-28/29 from
> [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md); no code exists yet. Awaiting a
> named human's curation (ADR-015).

## Business Definition

An organization administrator's offer, sent to an **address on a channel** (an email today), to join the
organization with a given role. It is how every membership other than the creator's is created: the
invitee follows the link, signs in or registers, creates their person if they have none, and accepts —
the platform then turns the invitation into a membership. The invitation targets an address, not a
person, because the invitee usually does not exist in the platform yet; no person is created on their
behalf.

## Key Fields

| Field                    | Business Meaning                                           | Constraints                                                                         |
| ------------------------ | ---------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| `tokenHash`              | The secret in the invitation link, stored only as its hash | Required; the clear token exists only in the link                                   |
| `orgId`                  | The organization the invitee would join                    | Required                                                                            |
| `channel`                | How the invitation is delivered and checked: `EMAIL` today | Required; `PHONE` and an open `LINK` later                                          |
| `address`                | Whom to reach on that channel — the invited email          | Required for `EMAIL`/`PHONE`; null for `LINK`                                       |
| `role`                   | The role the membership will carry                         | Required; same vocabulary as the membership role                                    |
| `status`                 | `pending`, `accepted`, `expired` or `revoked`              | Required                                                                            |
| `invitedByPersonId`      | Who issued it                                              | Required; audit and the pending list                                                |
| `createdAt`, `expiresAt` | When it was issued and when it stops being valid           | Seven days; `YYYY-MM-DDTHH:mm:ss.sssZ`. A `ttl` attribute removes stale items later |

## State Lifecycle

1. **pending** — created by an administrator; the link is sent on the channel.
2. **accepted** — a signed-in person whose verified address matches accepted it: the membership is
   created and the invitation marked used in one transaction.
3. **expired** — seven days passed without acceptance; the link no longer works.
4. **revoked** — withdrawn by an administrator before acceptance.

## Business Rules

- **Accepted only by the invited address.** On `EMAIL`, the accepter's verified email (the claim of the
  identity they signed in with, verified by Cognito or the federated provider) must equal `address`;
  otherwise the acceptance is refused. A `LINK` invitation has no such check by design.
- Accepting creates a membership, never a second person: an invitee who already has a person gets a
  membership added to it.
- The token is single-use and compared by hash; the clear value is never stored.
- Acceptance and the membership creation are one transaction across the two tables.
- Inviting an existing person by `personId` (`invitedPersonId`) and finding pending invitations by email
  are later options ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md), open item 5).

## Relationships

| Related Entity | Relationship | Business Meaning                                    |
| -------------- | ------------ | --------------------------------------------------- |
| Organization   | belongs to   | The organization extending the offer                |
| Person         | issued by    | The administrator who invited (`invitedByPersonId`) |
| Membership     | creates      | The membership that exists once accepted            |

## Where It Lives

Owned by `svc-organizations` (its own stack in the domain-services repository `cdk-svc-core-subscriptions`, not yet created), in the DynamoDB table
`invitations` (partition key `tokenHash`, GSI `byOrg` for the pending list, TTL on `ttl`), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md). Written by
`invite-member` and `accept-invitation`; e-mail delivery is asynchronous by nature.
