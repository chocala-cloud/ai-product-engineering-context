---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-11-17
status: needs-review
tags: [data-model, person, identity, organizations, profile]
related_docs:
  [
    data-models/README.md,
    data-models/identity.md,
    data-models/membership.md,
    glossary/organizations.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    flows/onboarding.md,
    integrations/amazon-cognito.md,
    patterns/dynamodb-table-per-entity.md,
  ]
---

# Data Model: Person

> `status` is `needs-review`: AI-drafted on 2026-09-28/29 from the author's decisions
> ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md),
> [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)); revised on 2026-11-06 (`personId`
> derived from `identityId`, which the person now stores). Verified on 2026-11-17 against the merged code
> for AVL-5 (`cdk-modulith-core` `eced951`, module `person`), which implements it; the differences are
> listed under _Where It Lives_. Awaiting a named human's curation (ADR-015).

## Business Definition

One human being as the platform knows them: who they are, how to contact them, what they have told us
about themselves. A person is created **by the person**, when they provide their mandatory data after
registering — never as a side effect of a login — and lives in the platform's own tables, **not** in
Amazon Cognito, which only knows how they authenticate. The same person may sign in through several
identities over time and may be a member of several organizations; there is never a second person for
the same human. `personId` is the identifier every other part of the platform uses for a human: sessions,
the user context, memberships, Cedar policies, audit.

## Key Fields

| Field                    | Business Meaning                                             | Constraints                                                                                    |
| ------------------------ | ------------------------------------------------------------ | ---------------------------------------------------------------------------------------------- |
| `personId`               | The person's identity in the platform                        | Required; ULID derived from `identityId`, never sequential; immutable; never the Cognito `sub` |
| `identityId`             | The identity that created this person                        | Required; immutable; tells a repeated `POST /v1/people` from a hash collision                  |
| `email`                  | Contact email, pre-filled from the identity used to register | Required; contact data — uniqueness as a credential belongs to the identity                    |
| `name`                   | How the person is addressed                                  | Required — the mandatory datum of the first onboarding screen; editable                        |
| `phone`, …               | Contact and profile data the product needs                   | Optional; collected after onboarding, never from Cognito attributes                            |
| `status`                 | Whether the person may use the platform                      | `active` is the only value named; suspension is not decided                                    |
| `createdAt`, `updatedAt` | Creation and last change                                     | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                                     |

## State Lifecycle

Created `active` by `POST /v1/people`, with the mandatory data already given — there is no `incomplete`
state. A repeated `POST /v1/people` by the same identity returns the existing person instead of creating
another (decided; not built yet — see _Where It Lives_). Suspension, deletion and data-retention rules are not decided.

## Business Rules

- **One human, one person.** A new sign-in method for an existing person is linked in Cognito at the
  person's request — never a second person ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md),
  decision 8).
- **One identity, one person — enforced by the key.** `personId` is derived from the creating identity's
  `identityId`: a ULID that keeps the identity's timestamp and takes its 80 random bits from
  `SHA-256("person:" + identityId)`. Every attempt by one identity computes the same `personId`, and the
  person is written only if that key does not exist yet. When it already exists, the stored `identityId`
  decides: the caller's means a retry, and the person is returned; another means a hash collision, which
  fails and alerts and never returns someone else's person
  ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md), decision 3).
- **Never created by a login, never merged by email.** Registration creates an identity only; an unknown
  identity whose email matches an existing person is not attached to that person automatically.
- **Linked to its identity by event.** Creating a person publishes `person.created { personId, identityId }`;
  `svc-identity` records the link. Until then the session reports no person and the app keeps the person
  in onboarding.
- Profile data is edited in the platform; nothing is written back to Cognito except what Cognito itself
  needs to authenticate.

## Relationships

| Related Entity | Relationship | Business Meaning                                           |
| -------------- | ------------ | ---------------------------------------------------------- |
| Identity       | has          | The way(s) this person signs in; one at creation           |
| Membership     | has many     | The organizations this person may act in, with a role each |
| Invitation     | accepts      | Accepting one creates a membership for this person         |

## Where It Lives

Owned by the **`person` module of `cdk-modulith-core`** (the planned `svc-person`), in the DynamoDB table
`persons` of `ModulithCorePersonData-<env-slug>`: partition key `personId`, derived from `identityId`; a
`NEW_IMAGE` stream; deletion protection, point-in-time recovery and `RETAIN`
(`${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/person_data_stack.py`), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md).

**Who touches it today** (AVL-5): `create_person`, behind `POST /v1/people` on the web HTTP API, writes it
with a conditional put on `personId`; the `identityId` comes from the session authorizer, never from the
body. The stream's `INSERT`s become `person.created { personId, identityId }` on the platform bus through
an EventBridge Pipe, which the `identity` module consumes to link the identity
([`repos/cdk-modulith-core/ARCHITECTURE.md`](../repos/cdk-modulith-core/ARCHITECTURE.md)). No route reads
or updates a person yet.

**Decided, not built yet** (confirmed by the owner on 2026-11-17): a repeated create by the same
identity must return the existing person. Until that change ships the code answers `409 Conflict`, and the
web treats `409` as "already created" and carries on. The routes that read and update one's own person
are not named or built yet.

**Where the code differs from this page**, for the human curating it:

- The model holds more than `name`: `firstName` and `nationality` are required with `email`, and
  `middleName`, `lastName`, `salutation`, `birthDate`, `gender`, `locale`, `externalId`, travel documents,
  phones and addresses are optional
  (`${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/person/src/modulith_core/person/domain/model/person.py`).

[ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6c
removes the event link once `personId` is derived everywhere; ticket AVL-29 reconciles this page then.
