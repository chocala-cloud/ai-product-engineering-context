---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-10-18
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
> [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)); no code exists yet. Awaiting a named
> human's curation (ADR-015).

## Business Definition

One human being as the platform knows them: who they are, how to contact them, what they have told us
about themselves. A person is created **by the person**, when they provide their mandatory data after
registering — never as a side effect of a login — and lives in the platform's own tables, **not** in
Amazon Cognito, which only knows how they authenticate. The same person may sign in through several
identities over time and may be a member of several organizations; there is never a second person for
the same human. `personId` is the identifier every other part of the platform uses for a human: sessions,
the user context, memberships, Cedar policies, audit.

## Key Fields

| Field                    | Business Meaning                                             | Constraints                                                                 |
| ------------------------ | ------------------------------------------------------------ | --------------------------------------------------------------------------- |
| `personId`               | The person's identity in the platform                        | Required; ULID, never sequential; immutable; never the Cognito `sub`        |
| `email`                  | Contact email, pre-filled from the identity used to register | Required; contact data — uniqueness as a credential belongs to the identity |
| `name`                   | How the person is addressed                                  | Required — the mandatory datum of the first onboarding screen; editable     |
| `phone`, …               | Contact and profile data the product needs                   | Optional; collected after onboarding, never from Cognito attributes         |
| `status`                 | Whether the person may use the platform                      | `active` is the only value named; suspension is not decided                 |
| `createdAt`, `updatedAt` | Creation and last change                                     | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                  |

## State Lifecycle

Created `active` by `POST /v1/me`, with the mandatory data already given — there is no `incomplete`
state. Suspension, deletion and data-retention rules are not decided.

## Business Rules

- **One human, one person.** A new sign-in method for an existing person is linked in Cognito at the
  person's request — never a second person ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md),
  decision 8).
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

Owned by `svc-person` (its own stack in the domain-services repository `cdk-svc-core-subscriptions`, not yet created), in the DynamoDB table `persons`
(partition key `personId`), following [`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md).
Created and updated through `POST /v1/me` / `PATCH /v1/me` (identity-only and person-scoped routes); read
by `/v1/me`.
