---
type: data-model
scope: repo:cdk-bff-subscriptions
section_path: arc42/§5-building-blocks
last_updated: 2026-11-22
status: needs-review
tags:
  [
    data-model,
    session,
    cookie,
    bff,
    refresh-token,
    dynamodb,
    kms,
    authentication,
  ]
related_docs:
  [
    data-models/README.md,
    data-models/identity.md,
    flows/sign-in.md,
    repos/cdk-bff-subscriptions/CONTEXT.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
  ]
---

# Data Model: Session

> `status` is `needs-review`: AI-drafted from the merged code for AVL-5 and AVL-6 on 2026-11-17
> (`cdk-bff-subscriptions` `e74c30d`), updated on 2026-11-22 from the merged code for AVL-16, AVL-17 and
> `web-subscriptions` AVL-25 (`cdk-bff-subscriptions` `f194fa2`, `web-subscriptions` `212641a`); awaiting
> a named human's curation (ADR-015). Verify every claim below before relying on it.

## Business Definition

A person's signed-in presence on the web: what lets the subscriptions app know who is calling without the
browser ever holding a token. It starts when a sign-in completes, is presented on every request as the
opaque `__Host-avl-session` cookie, and ends when the person signs out, stays away too long, reaches the
maximum lifetime, or Cognito stops accepting the sign-in. It belongs to the web entry, not to the domain:
it records **which identity** is signed in and, as a convenience, **which person** that identity is, so
the API can serve a request without reading the identity each time. It does **not** say whether that
person exists: since AVL-16 the `personId` is present from the first login, and the web asks the person
module instead (`GET /v1/people/me`, AVL-25). The journey is
[`flows/sign-in.md`](../flows/sign-in.md).

## Key Fields

| Field                   | Business Meaning                                                   | Constraints                                                                      |
| ----------------------- | ------------------------------------------------------------------ | -------------------------------------------------------------------------------- |
| `sessionId`             | The value of the session cookie                                    | Required; 32 random bytes; the table keeps only its hash; a refresh replaces it  |
| `identityId`            | Who signed in                                                      | Required; immutable for the session's life                                       |
| `personId`              | The person that identity is, whether or not that person exists yet | Copied from the identity, which carries it from the first login (AVL-16)         |
| `encryptedRefreshToken` | What lets the server prove, later, that Cognito still accepts them | Required; encrypted with the session KMS key; never leaves the server            |
| `revalidatedAt`         | When Cognito last confirmed the sign-in                            | Revalidated when an hour has passed                                              |
| `lastSeenAt`            | When the person last used the session                              | Written at most once an hour; drives the idle timeout                            |
| `expiresAt`             | The latest moment the session can live                             | 30 days after sign-in; kept by a refresh; the row's TTL is set a margin after it |

The timings are in
`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/web/src/bff_subscriptions/web/domain/model/session_policy.py`.

## State Lifecycle

1. **Active** — created by the sign-in callback. Every authorized request checks it.
2. **Revalidated** — an hour after the last check, the authorizer asks Cognito with the refresh token,
   verifies the new ID token, rewrites the identity's email from it (AVL-17) and reloads the identity's
   `personId`; the session stays active.
3. **Rotated** — `POST /auth/refresh` creates a new session with fresh tokens and the same expiry, and
   deletes the old one: the cookie value changes. The web has not called it since AVL-25: the authorizer
   renews the tokens inline every hour without changing the cookie (state 2), and creating the person no
   longer changes what the session holds, because `personId` is there from the first login. The route
   stays.
4. **Ended** — the row is deleted on sign-out, on a refresh or revalidation Cognito refuses, or when the
   identity no longer exists. A session past `expiresAt`, or unused for seven days, is refused as if it
   did not exist, and DynamoDB's TTL removes it later.

## Business Rules

- **No token in the browser**: the browser holds the session ID and, during a sign-in, the sealed login
  cookie; access, ID and refresh tokens stay server-side
  ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md)).
- **Sliding but bounded**: activity keeps a session alive up to 30 days, never longer; seven idle days end
  it.
- **A read of the table cannot replay a session**: rows are keyed by a hash of the cookie value, and the
  refresh token in them is KMS-encrypted.
- **Cognito stays authoritative**: a sign-in disabled or revoked in Cognito ends the session at the next
  hourly revalidation at the latest. Until then, a cached authorizer answer can serve for up to five
  minutes more.
- **The session carries no organization** today: the organization authorizer and `X-Org` of
  [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) are not built.

## Relationships

| Related Entity | Relationship | Business Meaning                                              |
| -------------- | ------------ | ------------------------------------------------------------- |
| Identity       | belongs to   | The sign-in it represents ([`identity.md`](identity.md))      |
| Person         | refers to    | Copied from the identity, so the API knows the person at once |

## Where It Lives

Owned by `cdk-bff-subscriptions`, in the DynamoDB table of `BffSubscriptionsData-<env-slug>` (partition key
`sessionId`, holding the hash of the cookie value; TTL attribute `ttl`; on-demand, deletion protection and `RETAIN`), defined in
`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_data_stack.py`. Written by the
`auth` function's callback and refresh routes and by the session authorizer; read by its session and
refresh routes and the authorizer; deleted by its logout and refresh routes and the authorizer (one `auth`
function since AVL-10). No other repository reads it.
[ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6b named
that stack `AuthData`; as built it keeps the name `BffSubscriptionsData` (AVL-11).
