---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-11-06
status: needs-review
tags: [data-model, identity, cognito, sub, person, authentication, registration]
related_docs:
  [
    data-models/README.md,
    data-models/person.md,
    glossary/organizations.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    flows/onboarding.md,
    integrations/amazon-cognito.md,
    patterns/dynamodb-table-per-entity.md,
  ]
---

# Data Model: Identity

> `status` is `needs-review`: AI-drafted on 2026-09-28/29 from the author's decisions
> ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)); revised on 2026-11-06 (one
> identity per Cognito user, no `type` or `lastLoginAt`, `personId` absent until linked); no code exists
> yet. Awaiting a named human's curation (ADR-015).

## Business Definition

The account a person signs in with: **one Amazon Cognito user**, whatever ways it accepts — email or
phone, which are aliases of that user, and later a Google or Apple account linked to it. Cognito gives the
user one stable subject (`sub`); an identity is the platform's record that **this `sub` exists and, once
known, is this person**. It is the only place the
platform stores a Cognito `sub`, and the boundary between authentication ("who authenticated") and the
domain ("who this is"). **Registration creates an identity and nothing else**; the person arrives later,
when the human provides their data, and the identity is then linked to it.

## Key Fields

| Field             | Business Meaning                                                                | Constraints                                                                                                                 |
| ----------------- | ------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `identityId`      | The identity's own identifier, referenced by sessions and audit                 | Required; ULID; never the `sub`                                                                                             |
| `providerSubject` | Which authenticated subject this is: provider, user pool and `sub` in one value | Required; unique — one `sub` maps to exactly one identity (it is the table's key)                                           |
| `personId`        | The person this identity belongs to, once the person exists                     | Absent at registration (never stored as `null`); set once by `person.created`; re-linking is an explicit, audited operation |
| `status`          | Whether this account may sign in                                                | `active` is the only value named                                                                                            |
| `createdAt`       | When it was registered                                                          | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                                                                  |

## State Lifecycle

1. **Registered, no person** — created by `Register` on the first login of an unknown `sub`; the session
   reports no person and the app runs onboarding.
2. **Linked** — `personId` set when `svc-identity` consumes `person.created` (conditional: only while the
   attribute is absent).

Disabling or removing an identity is not decided.

## Business Rules

- **A `sub` belongs to one identity only**, enforced by the key; `Register` is idempotent by `sub`.
- **One person per identity**: `svc-person` derives the `personId` from the `identityId`, so one identity
  can only ever create one person ([`data-models/person.md`](person.md)); the link is written once, and a
  second `person.created` for the same identity is ignored.
- **A second sign-in method is linked in Cognito at the person's request**, so the person keeps one `sub`
  and one identity row; the provider list lives in Cognito's own `identities` attribute, and this record
  holds no sign-in method of its own. Several rows per person exist only if the fallback model of ADR-012
  open item 3 is adopted.
- **An unknown `sub` is a registration**, never an automatic attachment to an existing person by email
  match ([`data-models/person.md`](person.md)).
- **The `sub` never leaves this table**: sessions, contexts, memberships and Cedar carry `identityId` and
  `personId`.
- Credentials, MFA and verified email or phone stay in Cognito; this record holds only the mapping.

## Relationships

| Related Entity | Relationship | Business Meaning                               |
| -------------- | ------------ | ---------------------------------------------- |
| Person         | belongs to   | The person who signs in this way, once created |

## Where It Lives

Owned by `svc-identity` (its own stack in the domain-services repository `cdk-svc-core-subscriptions`, not yet created), in the DynamoDB table `identities`
(partition key `providerSubject`, value `cognito#<poolId>#<sub>`; GSI `byIdentityId` projecting
`personId` and `status`), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md). Read at every login by
`lambda-auth` (`cdk-bff-subscriptions`) and by the public entry's JWT authorizer to turn a `sub` into an identity and
person, and through `byIdentityId` by the session authorizer and `lambda-auth` to pick up a `personId`
linked since login; written by `Register` (invoked by `lambda-auth`) and by the `person.created` consumer.
Nothing writes on a known `sub`'s login, so the table records no last-login time.
