---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-12-13
status: needs-review
tags: [data-model, person, identity, organizations, profile]
related_docs:
  [
    data-models/README.md,
    data-models/identity.md,
    data-models/member.md,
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
> listed under _Where It Lives_. Updated on 2026-11-20 from the merged code for AVL-20 and AVL-21
> (`main` at `bc81d90`), and on 2026-11-22 from the merged code for AVL-45 (`main` at `ff97262`): the read
> of one's own person. Awaiting a named human's curation (ADR-015).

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
| `status`                 | Whether the person may use the platform                      | `ACTIVE` is the only value named (upper case since AVL-76); suspension is not decided          |
| `createdAt`, `updatedAt` | Creation and last change                                     | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                                     |

## State Lifecycle

Created `ACTIVE` by `POST /v1/people`, with the mandatory data already given — there is no `INCOMPLETE`
state. Persons stored before AVL-76 hold `active`: the repository reads the stored value upper-cased until
the owner's one-off rewrite of those items has run in development and production, and a follow-up then
removes that read (`cdk-modulith-core#45`). A repeated `POST /v1/people` by the same identity returns the existing person instead of creating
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
- **Nothing links it to its identity.** The identity already carries the same derived `personId`
  (AVL-16), so no event is published when a person is created (AVL-21). Whether a person exists is
  answered by the person module, not by the session.
- Profile data is edited in the platform; nothing is written back to Cognito except what Cognito itself
  needs to authenticate.

## Relationships

| Related Entity | Relationship | Business Meaning                                           |
| -------------- | ------------ | ---------------------------------------------------------- |
| Identity       | has          | The way(s) this person signs in; one at creation           |
| Membership     | has many     | The organizations this person may act in, with a role each |
| Invitation     | accepts      | Accepting one makes this person's member `ACTIVE`          |

## Where It Lives

Owned by the **`person` module of `cdk-modulith-core`** (the planned `svc-person`), in the DynamoDB table
`persons` of `ModulithCorePersonData-<env-slug>`: partition key `personId`, derived from `identityId`; no
stream since AVL-21; deletion protection, point-in-time recovery and `RETAIN`
(`${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/person_data_stack.py`), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md).

**Who touches it today** (AVL-20, AVL-21, AVL-45): the person module's HTTP function, behind two routes
the module registers itself on the web HTTP API, with the `identityId` from the session authorizer, never
from the body. `POST /v1/people` writes it with a conditional put on `personId`; `GET /v1/people/me`
reads it at the same derived id with one strongly consistent `GetItem`, answering `200` with the body of
the `201` or `404` with `code: person_not_found`. That read is how the web knows whether the person exists
(AVL-25). No route updates a person yet.

**A repeated create returns the existing person** (decided 2026-11-17, built in AVL-21): a repeated or
concurrent request reads the stored person and answers `201` with it; the `409` is gone. The route that
updates one's own person is not named or built yet.

**Where the code differs from this page**, for the human curating it:

- The model holds more than `name`: `firstName` and `nationality` are required with `email`, and
  `middleName`, `lastName`, `salutation`, `birthDate`, `gender`, `locale`, `externalId`, travel documents,
  phones and addresses are optional
  (`${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/person/src/modulith_core/person/domain/model/person.py`).

[ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6c
removed the event link: `personId` is derived on both sides since AVL-16 and AVL-21.
