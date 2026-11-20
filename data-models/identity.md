---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-11-20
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
> identity per Cognito user, no `type` or `lastLoginAt`, `personId` absent until linked). Verified on
> 2026-11-17 against the merged code for AVL-5 (`cdk-modulith-core` `eced951`, module `identity`).
> Updated on 2026-11-20 from the merged code for AVL-16 and AVL-21 (`cdk-bff-subscriptions` `de954ad`,
> `cdk-modulith-core` `bc81d90`): the identity now lives in the BFF's auth component, with `personId`
> derived at creation and no link. Awaiting a named human's curation (ADR-015).

## Business Definition

The account a person signs in with: **one Amazon Cognito user**, whatever ways it accepts — email or
phone, which are aliases of that user, and later a Google or Apple account linked to it. Cognito gives the
user one stable subject (`sub`); an identity is the platform's record that **this `sub` exists and, once
known, is this person**. It is the only place the
platform stores a Cognito `sub`, and the boundary between authentication ("who authenticated") and the
domain ("who this is"). **Registration creates an identity and nothing else**: the identity carries the
`personId` the person will have, derived from its `identityId`, but the person is created later, when
the human provides their data. Nothing links them afterwards.

## Key Fields

| Field             | Business Meaning                                                                | Constraints                                                                               |
| ----------------- | ------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| `identityId`      | The identity's own identifier, referenced by sessions and audit                 | Required; ULID; never the `sub`                                                           |
| `providerSubject` | Which authenticated subject this is: provider, user pool and `sub` in one value | Required; unique — one `sub` maps to exactly one identity (it is the table's key)         |
| `personId`        | The person this identity belongs to, whether or not that person exists yet      | Derived from `identityId` and written once, at registration (since AVL-16); never changed |
| `username`        | The Cognito username used to look the user up                                   | Required; written at registration                                                         |
| `status`          | Whether this account may sign in                                                | `active` is the only value named                                                          |
| `createdAt`       | When it was registered                                                          | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                                |

## State Lifecycle

1. **Registered** — created on the first login of an unknown `sub`, with its derived `personId`. Whether
   the person exists is a question for the person module, not for this record.

The linked state of the earlier design is gone with the link (AVL-21).

Disabling or removing an identity is not decided.

## Business Rules

- **A `sub` belongs to one identity only**, enforced by the key; creating it is idempotent by `sub`: a
  conditional put, and on a lost race the existing row read consistently, so two concurrent first logins
  end on one identity.
- **One person per identity**: both repositories derive the `personId` from the `identityId` with the
  same function, pinned by the same four test vectors ([`data-models/person.md`](person.md)).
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

Owned by the **auth component of `cdk-bff-subscriptions`** since AVL-16 (ADR-017 decisions 6b and 6j):
the DynamoDB table `identities` of `BffSubscriptionsData-<env-slug>`, partition key `providerSubject`
(value `cognito#<poolId>#<sub>`), GSI `byIdentityId` projecting `personId` and `status`; on-demand,
point-in-time recovery, deletion protection and `RETAIN`. The code is the `auth` workspace module
(`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/auth/src/bff_subscriptions/auth/adapter/outbound/dynamodb/dynamodb_identity_client.py`),
following [`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md).

**Who touches it** (`cdk-bff-subscriptions` `de954ad`):

- **Written and read** by the `auth` function's callback: `GetItem` by `providerSubject`, and the
  conditional put that creates an unknown `sub`'s identity, in-process
  ([`flows/sign-in.md`](../flows/sign-in.md)).
- **Read** through `byIdentityId` by the session authorizer and the refresh route.
- **Migrated** from the modulith's table by `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/scripts/migrate_identities.py`, which keeps `identityId` and
  a stored `personId`, never overwrites a row and reports a subject with two identities as a conflict.

**The modulith's old table.** `cdk-modulith-core` still holds its own `identities` table and
`get_identity`, which serves `GET /v1/identities/me` from it until AVL-17; identities created after the
switch exist only in the BFF's table
([`risks/identity-cutover-interim-gaps.md`](../risks/identity-cutover-interim-gaps.md)). AVL-23 removes
the module.

**Not built yet:** the email and `email_verified` on the row (ADR-017 decision 6d, AVL-17). Nothing
writes on a known `sub`'s login, so the table records no last-login time.
