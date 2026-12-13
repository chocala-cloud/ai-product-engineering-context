---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-12-13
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
> derived at creation and no link. Updated on 2026-11-22 from the merged code for AVL-17 and AVL-23
> (`cdk-bff-subscriptions` `f194fa2`, `cdk-modulith-core` `ff97262`): the email on the row, and the
> modulith's table gone from its code. Awaiting a named human's curation (ADR-015).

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

| Field             | Business Meaning                                                                | Constraints                                                                                                                         |
| ----------------- | ------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `identityId`      | The identity's own identifier, referenced by sessions and audit                 | Required; ULID; never the `sub`                                                                                                     |
| `providerSubject` | Which authenticated subject this is: provider, user pool and `sub` in one value | Required; unique — one `sub` maps to exactly one identity (it is the table's key)                                                   |
| `personId`        | The person this identity belongs to, whether or not that person exists yet      | Derived from `identityId` and written once, at registration (since AVL-16); never changed                                           |
| `username`        | The Cognito username used to look the user up                                   | Required; written at registration                                                                                                   |
| `email`           | The email the person signed in with, as the ID token states it                  | Written at registration and rewritten at every login and revalidation (since AVL-17)                                                |
| `emailVerified`   | Whether Cognito verified that email                                             | Same writes as `email`; only the boolean `true` counts as verified                                                                  |
| `status`          | Whether this account may sign in                                                | `active` is the only value named; it becomes `ACTIVE` when `cdk-bff-subscriptions` applies the upper-case rule (ADR-012 decision 2) |
| `createdAt`       | When it was registered                                                          | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                                                                          |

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
- Credentials, MFA and the phone stay in Cognito. The record keeps a **copy** of the email and its
  verification, taken from the ID token, so no request asks Cognito's admin API
  ([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6d);
  an email changed in Cognito shows here after the next login or revalidation, within an hour. Identities
  created before AVL-17 carry no email until then.

## Relationships

| Related Entity | Relationship | Business Meaning                               |
| -------------- | ------------ | ---------------------------------------------- |
| Person         | belongs to   | The person who signs in this way, once created |

## Where It Lives

Owned by the **auth component of `cdk-bff-subscriptions`** since AVL-16 (ADR-017 decisions 6b and 6j):
the DynamoDB table `identities` of `BffSubscriptionsData-<env-slug>`, partition key `providerSubject`
(value `cognito#<poolId>#<sub>`), GSI `byIdentityId` projecting every attribute (`ALL` since AVL-17, confirmed by
the owner on 2026-11-22, so one query by `identityId` also returns the email and a later attribute needs
no index rebuild); on-demand,
point-in-time recovery, deletion protection and `RETAIN`. The code is the `auth` workspace module
(`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/auth/src/bff_subscriptions/auth/adapter/outbound/dynamodb/dynamodb_identity_client.py`),
following [`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md).

**Who touches it** (`cdk-bff-subscriptions` `f194fa2`):

- **Written and read** by the `auth` function's callback: `GetItem` by `providerSubject`, the
  conditional put that creates an unknown `sub`'s identity, in-process, and for a known `sub` an
  `UpdateItem` of `email` and `emailVerified` conditioned on the same `identityId`, which never creates a
  row ([`flows/sign-in.md`](../flows/sign-in.md)).
- **Read** through `byIdentityId` by the session authorizer, the refresh route and `GET /v1/identities/me`;
  the authorizer and the refresh route also rewrite the email when they revalidate.
- **Not migrated** from the modulith's old table: the owner confirmed on 2026-11-22 that no migration was needed, so an identity that
  existed only there is created again at its next login.
  The migration script was never run, and [`cdk-bff-subscriptions#24`](https://github.com/chocala-cloud/cdk-bff-subscriptions/pull/24) removed it on 2026-12-07.

**The modulith's old table.** Removed from `cdk-modulith-core`'s code by AVL-23, with `get_identity` and
`create_identity`. Its stacks and the `RETAIN` table are deleted by hand after the deploy
([`risks/identity-cutover-interim-gaps.md`](../risks/identity-cutover-interim-gaps.md)).

Nothing else is written on a known `sub`'s login, so the table records no last-login time.
