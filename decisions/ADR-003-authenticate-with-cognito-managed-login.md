---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-11-22
status: proposed
authors: []
tags:
  [
    authentication,
    bff,
    cognito,
    oauth2,
    pkce,
    managed-login,
    session,
    dynamodb,
    cookies,
    identity,
  ]
related_docs:
  [
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-009-authorization-with-cedar-policies.md,
    decisions/ADR-010-waf-per-entry.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-016-nextjs-server-is-the-web-view-bff.md,
    patterns/dynamodb-table-per-entity.md,
    flows/onboarding.md,
    glossary/organizations.md,
    integrations/amazon-cognito.md,
    architecture/system-landscape.md,
    repos/web-subscriptions/CONTEXT.md,
    risks/cognito-public-client.md,
    risks/aws-pipeline-never-executed.md,
  ]
---

# ADR-003: Authenticate web subscribers through a BFF: Cognito managed login completed by `lambda-auth` with a confidential client, session stored in DynamoDB, `__Host-avl-session` cookie

**Status:** Proposed
**Date:** 2026-09-24
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-24 from the target architecture views the author supplied (the "full view", the
> per-entry WAF rules, the three flows and the ownership table) and from the `web-subscriptions` code. A
> named human must own this record — verify every claim and fill **Authors** — before it is accepted
> (ADR-015). This is a rewrite of an earlier draft that placed a public client and token cookies in the
> Next.js app; that draft is Alternative A below. Amended on 2026-09-28 with the author's decisions on what
> the session holds, the stateless login cookie and the organization vocabulary of
> [ADR-012](ADR-012-organizations-resolved-by-authorizers.md).
>
> **Updated on 2026-10-12** from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`) and `cdk-platform-infra` AVL-2 to AVL-4 (merged; `main` at `10afadc`): the environment slug `development` / `production` in stack, parameter and secret names, the Amplify alpha L2 rebuild without the `/api/*` proxy, and the moved tests. AI-drafted; verify before relying on it (ADR-015).
>
> **Revised on 2026-10-18** with the author's decisions while planning `cdk-bff-subscriptions` (the BFF
> repository, named `bff-web` until that day):
>
> - **Where the client secret lives.** In **Secrets Manager**, because CloudFormation cannot create an
>   SSM `SecureString` (decision 4).
> - **Who revalidates the session.** The session authorizer, **inline and transparently**, without
>   rotating the session id. The "`401` with a machine-readable code" is replaced, because HTTP APIs
>   cannot customise an authorizer's response (decision 7 and _Session lifecycle_).
> - **Open item 4, closed.** The BFF reference is RFC 10017, published in August 2026.
>
> AI-drafted from the AWS documentation and the RFC; nothing is in code yet (ADR-015).
>
> **Revised on 2026-11-16** with the author: Alternative D's rejection no longer rests on the Amplify
> rewrite, which made it circular with ADR-007's Alternative F. It now records the trade-off — the client
> secret in the Next.js server's blast radius, authorization at the API, and the SSR on every API call —
> and the hardening under which it could be revisited. AI-drafted from RFC 10017, the AWS documentation and
> the Next.js advisories (ADR-015).
>
> **Revised on 2026-11-22 for AVL-29** (still `proposed`), rewritten with the author to match the merged
> code of AVL-6, AVL-13, AVL-16, AVL-17 and AVL-44 (`cdk-bff-subscriptions` `f194fa2`) and AVL-25
> (`web-subscriptions` `212641a`), which implement
> [ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decisions 6b, 6c, 6d, 6g, 6h
> and 6j:
>
> - **The login cookie is sealed with a secret, not KMS** (AVL-6), and keeps the chosen `redirect_uri`
>   (decision 3).
> - **The client's URLs come from the zone**, plus `localhost` ones in development only, which closes open
>   item 3 (decisions 3 and 4).
> - **The identity is found or created in-process** in the auth component's own table and carries its
>   derived `personId` from the first login; it stores the email of the ID token (decision 5).
> - **The web derives the onboarding step from `GET /v1/people/me`** and no longer calls `GET /auth/session`
>   or `POST /auth/refresh`: the authorizer renews the tokens inline and nothing in the session changes when
>   the person is created (decisions 6 and 7, _Session lifecycle_).
>
> Constraints updated to match. AI-drafted from the merged code; verify before relying on it (ADR-015).

## Overview

Web subscribers sign in through **Amazon Cognito managed login**, but the browser **never holds an OAuth
token**. The `subscriptions` app acts as a **Backend-for-Frontend (BFF)**: its `/api/*` path is a proxy to
the web entry of the platform API (the web HTTP API, reached on its `execute-api` URL), where `lambda-auth` completes the OAuth 2.0
Authorization Code + PKCE exchange with a **confidential** Cognito client, keeps the session — the identity
that signed in, the person once the human has created one, and, encrypted, the refresh token; no other
token — in a DynamoDB `sessions` table and hands the
browser only an opaque session cookie, `__Host-avl-session`. The state of the login round-trip itself
travels in a short-lived, encrypted cookie, not in a store. Every later API call from the web carries the
session cookie on the same origin and names the organization it acts on (`X-Org`); a session authorizer
turns both into a user context for the Lambdas. The Cognito client, `lambda-auth`, the authorizer and the
sessions table belong to `cdk-bff-subscriptions`, not to the web.

## Motivation / Context

The public `landing` site sends a visitor to the authenticated `subscriptions` app, so the platform needs
registration, sign-in, recovery and token issuance. Building those screens is undifferentiated work; Cognito
managed login provides them with MFA, password policies and standards-based tokens, and Cognito follows from
the AWS-native stack choice — the author's notes record no comparison against other identity providers.

The open question was **who completes the login and what the browser keeps**. The earlier draft of this
record had the Next.js app exchange the code with a public client and keep the tokens in httpOnly cookies.
The target architecture the author fixed on 2026-09-24 answers it differently: the web app is a thin BFF,
sign-in is completed server-side in the API repository, and the browser keeps a session identifier only.
Three constraints drive that shape:

- A confidential client needs a secret, and AWS advises against secrets in Amplify Hosting environment
  variables; moving the exchange into a Lambda puts the secret where a server-side secret store and IAM
  already are.
- Tokens that never reach the browser cannot be exfiltrated by page scripts, and a server-side session can
  be revoked without waiting for a token to expire.
- The same business API will also be reached through a public entry, for the mobile app
  ([ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md)); keeping session logic in the API keeps one
  user-context contract for both entries.

State on 2026-09-24, verified against `web-subscriptions` at its base commit `fe564da` and unchanged on
the app side at HEAD `e0b3dd3` (2026-09-27):

- **The web side has already been unwound.** The public-client construct of the earlier draft is gone;
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` creates no Cognito resource and
  injects no `COGNITO_*` variable, and `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts`
  asserts exactly that (no `AWS::Cognito::UserPool`, no `AWS::Cognito::UserPoolClient`, no `COGNITO_` string
  in the template). The `/api/*` proxy was written as an Amplify Hosting rewrite rule — `/api/<*>` → `<BFF
url>/<*>` with status `200` — behind a `webApi.enabled` flag (off in both environments) that also read the
  BFF's URL from SSM and exposed it to the SSR as `WEB_API_URL`; the AVL-4 rebuild on the Amplify alpha
  constructs (2026-10-12) did not carry it over, and it returns once `cdk-bff-subscriptions` publishes its URL; `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/config/env.ts`
  declares `WEB_API_URL` optional until the BFF exists. The session middleware is **not** written yet.
- **The BFF repository is `cdk-bff-subscriptions`.**
  - **Naming.** The author confirmed a separate BFF repository on 2026-09-24, named it `bff-web` on
    2026-09-29, and created it on GitHub as `cdk-bff-subscriptions` on 2026-10-18. The web repository
    still calls it `bff-web`, in its `README.md`, `CLAUDE.md` and
    `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`.
  - **State.** The repository holds no committed code. Nothing exists on the API side: no
    `lambda-auth`, no authorizer, no sessions table, no confidential client.
  - It is registered in [`repos.md`](../repos.md).
- **The web is deployed** in both environments on its custom domains (verified from the accounts on
  2026-10-12), with no proxy rule: no login path exists yet, although the landing already links Sign in /
  Sign up to `/api/auth/login` on the subscriptions origin (AVL-3); because nothing on the API side exists.
- **The User Pool and managed login exist** since 2026-10-12 (`cdk-platform-infra` AVL-4,
  `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_auth_stack.py`): one pool per account
  with managed login at `auth.<zone>`, self sign-up, email confirmed by link, optional TOTP MFA, and no
  app client yet — the confidential client is `cdk-bff-subscriptions`'s ([`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md)).
- The author's local design note of 2026-09-24 (git-ignored in the web repository) records the rationale
  and the flows this record follows; the session lifecycle below is this record's proposal, amended by the
  author on 2026-09-28. The **organization model** the authorizers resolve against — one organization
  named per request, memberships in DynamoDB — is [ADR-012](ADR-012-organizations-resolved-by-authorizers.md),
  proposed the same day from the author's note of 2026-09-26.

## Decision

1. **Managed login only.** Cognito renders sign-up, sign-in and recovery at `auth.<zone>`; no component of
   the platform handles a password. Every app client disables the password-based auth flows.
2. **The web is a BFF.** In `subscriptions`, a Next.js middleware detects the absence of a session and
   redirects the browser to `/api/auth/login` **on its own origin**. An Amplify Hosting rewrite rule —
   `/api/<*>` → `<BFF url>/<*>`, status `200`, defined in
   `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` — proxies the request to the web
   entry of the platform API (the web HTTP API's `execute-api` URL, published in SSM by `cdk-bff-subscriptions`). Next.js has **no routes under `/api`**; no route handler
   implements authentication.
3. **`lambda-auth` completes the flow, with a stateless login cookie.** Behind the web entry, `/auth/*` is
   served by `lambda-auth` (`cdk-bff-subscriptions`). On `/auth/login` it generates the PKCE
   `code_verifier`/`code_challenge` and the `state`, chooses the `redirect_uri`, seals
   `{ state, codeVerifier, returnTo, redirectUri, issuedAt }` into a short-lived cookie
   **`__Host-avl-login`** (AES-256-GCM, with a key derived from the login-state secret
   `avila-labs/<env-slug>/cdk-bff-subscriptions/login-state-secret` in Secrets Manager; ten minutes; since
   AVL-6, no KMS call) and redirects the browser to Cognito managed login. Cognito returns to
   `app.<zone>/api/auth/callback?code=…&state=…`, which the proxy delivers to `lambda-auth`; it opens the
   cookie, checks that `state` matches — which binds the response to the browser that started the flow,
   the login-CSRF defence the OAuth security BCP asks for — exchanges the code at the token endpoint with
   `client_id`, the **client secret**, the `code_verifier` and the stored `redirect_uri`, and deletes the
   login cookie. No server-side store holds login state: nothing to revoke, nothing to expire.

   **Local development** (closes open item 3; AVL-44 with `web-subscriptions` AVL-25). A developer runs the
   subscriptions app with `next dev` on `https://localhost:3001` — HTTPS, so the browser accepts the
   `Secure`, `__Host-` cookies — and `next dev` proxies `/api/*` to the development API as Amplify's
   rewrite does. Only the **development** client also registers the callback
   `https://localhost:3001/api/auth/callback` and the logout URL `http://localhost:3000`. `lambda-auth`
   uses one of them when its host name equals the host name of the request's `X-Forwarded-Host` (port
   ignored), else the app's own. The header is set by the caller, but it can only choose a URL already
   registered on the client, so a forged value sends the code to the caller's own `localhost`, and only in
   development.

4. **A confidential client, owned by `cdk-bff-subscriptions`.** The web's Cognito app client has a
   secret, kept in the **Secrets Manager** secret
   `avila-labs/<env-slug>/cdk-bff-subscriptions/cognito/client-secret` (decided 2026-10-18).
   - **Why not Parameter Store.** CloudFormation cannot create an SSM `SecureString`: the
     `AWS::SSM::Parameter` type only admits `String` and `StringList`. This is the general rule of
     [ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md) for such secrets.
   - **How it is created.** The stack creates the secret from the client's generated secret, which CDK
     reads through a custom resource (`secret_string_value=client.user_pool_client_secret`). No literal
     appears in the template.
   - **Who reads it.** Only the roles of `lambda-auth` and of the session authorizer, which also needs
     it to revalidate (decision 7), each with a read grant on that one secret.
   - **Alternative considered.** Reading it at runtime with `cognito-idp:DescribeUserPoolClient`. It
     was rejected because that permission can only be scoped to the user pool, and would expose the
     secret of every client in the pool.

   The client, like `lambda-auth`,
   belongs to the BFF repository — not to `web-subscriptions`, which owns no Cognito resource. The BFF
   derives its URLs from the platform's `dns/zone-name` (ADR-017 decision 6g, AVL-13): the callback
   `https://app.<zone>/api/auth/callback` and the logout URL `https://<zone>`, the landing. In development
   it also registers the two `localhost` URLs of decision 3; the production client registers none.

5. **The session holds the identity, its derived person id and the refresh token — nothing else.**
   From the token response `lambda-auth` verifies the ID token against the pool's JWKS and reads `sub`,
   `username`, `email` and `email_verified`. It finds the identity **in-process**, in the auth component's
   own `identities` table, by `cognito#<poolId>#<sub>`
   ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decisions 6b and 6j). A
   known `sub` yields `identityId` and `personId`, and the identity's `email` and `emailVerified` are
   rewritten from the token. An unknown `sub` is a **registration**: one conditional put creates the
   identity with the email and the `personId` derived from its `identityId`, and a concurrent first login
   that loses the race reads the winner's row. The `personId` is present from the first login, whether or
   not the person exists yet: no person is created by a login, and whether it exists is answered by the
   person module ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 3,
   [ADR-013](ADR-013-onboarding-user-driven-free-tier.md)). The session keeps `identityId`, `personId` and
   the **refresh token**, encrypted with the BFF's KMS key; the ID and access tokens are discarded after
   the claims are read — no business Lambda ever receives or validates a Cognito token, so there is
   nothing to forward. No profile data and no organization are stored in the session (the organization is
   named per request); the email lives on the identity row, from which `lambda-auth` serves
   `GET /v1/identities/me`, so no request asks Cognito's admin API (ADR-017 decision 6d). It answers
   `Set-Cookie: __Host-avl-session=<id>` — `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`, no `Domain`, so
   the cookie exists only on `app.<zone>`. Cookie names keep being built with `buildCookieName()` from
   `${AVILA_REPOS_ROOT}/web-subscriptions/packages/utils/src/cookies/cookie-name.ts` (`avl-` prefix,
   `__Host-` over HTTPS): `buildCookieName('session')`, `buildCookieName('login')`.
6. **API calls from the web are same-origin; organization-scoped ones name their organization.** The
   browser calls `/api/v1/…` on `app.<zone>` with the cookie — no CORS — and, on organization-scoped
   routes, the `X-Org` header; the proxy forwards to `<web API URL>/v1/…`. The subscriptions app's server
   calls the API directly at `WEB_API_URL`, forwarding the request's `Cookie`
   ([ADR-016](ADR-016-nextjs-server-is-the-web-view-bff.md)). The **session authorizer** of the web HTTP
   API resolves the cookie to its session in DynamoDB (absolute and idle expiry checked on every lookup),
   revalidates it when it is due (decision 7), and either allows the request with the user context in
   `requestContext.authorizer.lambda` or answers `401`. Its cache is keyed on the cookie alone, for five
   minutes (ADR-017 decision 6h). The context today is `{ identityId, personId }`; since `personId` is the
   derived one, a service that needs the person to exist reads it, and `GET /v1/people/me` answers `404`
   when it does not.
   - **Decided, not built.** The authorizers first check the origin header the Amplify WAF inserts
     (`x-amzn-waf-origin-verify`, [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md), AVL-36).
     Organization-scoped routes run their own **organization authorizer**, keyed on the cookie and
     `X-Org`, which checks the caller's membership in that organization and adds `orgId`, `orgSlug`,
     `role` and `via` ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md), ADR-017 decision 6h,
     AVL-18). The full context `{ identityId, personId, orgId?, orgSlug?, role?, via? }` is the same shape
     the public entry's authorizer builds, and Cedar decides permissions in the Lambdas
     ([ADR-009](ADR-009-authorization-with-cedar-policies.md)).
   - **The web derives the onboarding step from the person module, not from the session**
     ([ADR-013](ADR-013-onboarding-user-driven-free-tier.md) decision 5): the session's `personId` cannot
     tell whether the person exists, so the web asks `GET /v1/people/me`. `GET /auth/session`, served by
     `lambda-auth` from its own table, still answers `{ identityId, personId, expiresAt }`, but no web code
     calls it since AVL-25.
7. **Revalidation, renewal and rotation** (revised 2026-10-18 and 2026-11-22). The session's only link to
   Cognito is the refresh token.
   - **Revalidation is transparent, inside the session authorizer.** When `revalidatedAt` is an hour old,
     the authorizer, while handling that same request:
     1. decrypts the refresh token;
     2. exchanges it at Cognito with the client secret, which proves the user is still enabled and not
        globally signed out;
     3. verifies the new ID token against the pool's JWKS and rewrites the identity's `email` and
        `emailVerified` from it;
     4. re-reads the identity (GSI `byIdentityId`) and keeps its `personId`;
     5. writes `revalidatedAt` — and `lastSeenAt`, when an hour old — with a condition on the item's
        `updatedAt`, and lets the request through; a lost condition still lets it through.

     The cookie does not change and the web takes no part. A refused refresh, or an identity that no
     longer exists, deletes the item and answers `401`. This is the "inline" refresh RFC 10017 §6.1.2.2
     describes for a BFF, and it is why **the web never calls `POST /auth/refresh` to keep a session
     alive**.

   - **Rotation happens only when what the session holds changes.** The id rotates at login and on
     `POST /api/auth/refresh`. There `lambda-auth` refreshes the tokens, verifies the new ID token and
     rewrites the email, re-reads the identity, writes a new item under a new id with the new refresh
     token, deletes the old one and answers a new cookie. That follows OWASP's rule to renew the session
     id after any privilege change, and gives the authorizer cache a new key. The web called it right after
     creating the person, while the session's `personId` only arrived through a link. Since the identity
     carries its derived `personId` from the first login (ADR-017 decision 6c), creating the person changes
     nothing in the session, so **the web no longer calls it** (AVL-25); the route stays. Periodic rotation
     is not used: OWASP presents it as optional, and parallel requests would invalidate each other.
   - **Why not a signal to the web.** The earlier design (the authorizer answers `401` with a
     machine-readable code and the web refreshes) is impossible on an HTTP API, which has no custom
     gateway responses: a denied request always carries API Gateway's fixed body.

   The standard is under _Session lifecycle_ below.

8. **The `auth.<zone>` domain** belongs to the User Pool and is provisioned by `cdk-platform-infra`;
   consumers read it from SSM and never hard-code it.

## Session lifecycle — proposed standard (AI-drafted default; accept or amend before acceptance)

The author asked for a default to be proposed and amended it on 2026-09-28 (what the item holds, its
metadata, the login cookie). It is built since AVL-5 in `cdk-bff-subscriptions`, and described below as
the code has it on 2026-11-22 (`f194fa2`); the numbers are still choices to be confirmed (open item 2).
The timings live in
`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/web/src/bff_subscriptions/web/domain/model/session_policy.py`.
Table conventions (camelCase, timestamps, TTL, hashing versus encryption) follow
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md).

- **Session id.** Opaque, 32 bytes of cryptographic randomness, base64url-encoded; it carries no
  information. The DynamoDB `sessions` item is keyed by `sessionId`, which holds the **SHA-256 of the id**,
  so a read of the table does not yield usable cookies.
- **Session item** — a key-value table, one item per session:

  | Attribute       | Written by                                                            | Meaning                                                                                                 |
  | --------------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
  | `sessionId`     | `lambda-auth` at login and refresh                                    | Partition key; SHA-256 of the cookie value                                                              |
  | `identityId`    | login                                                                 | The identity that signed in (from `identities[sub]`); the `sub` itself is not stored                    |
  | `personId`      | login; revalidation and refresh                                       | The identity's derived `personId`, present from the first login whether or not the person exists        |
  | `refreshToken`  | login; refresh                                                        | Encrypted with the BFF's KMS key (field-level, on top of encryption at rest); never hashed — it is used |
  | `revalidatedAt` | login; each revalidation or refresh                                   | Last confirmation by Cognito; drives the hourly revalidation                                            |
  | `lastSeenAt`    | login; the session authorizer, only when older than one hour; refresh | Basis of the idle timeout; written at most once an hour, so a request does not cost a write             |
  | `expiresAt`     | login                                                                 | Absolute expiry = login + 30 days, kept by a refresh; checked on every lookup                           |
  | `createdAt`     | login and refresh                                                     | When the item was written first                                                                         |
  | `updatedAt`     | every write                                                           | The condition of every update, so concurrent revalidations converge on one write                        |
  | `ttl`           | every write                                                           | DynamoDB TTL (epoch seconds), one day after `expiresAt`: garbage collection only, never the check       |

  Timestamps are `YYYY-MM-DDTHH:mm:ss.sssZ`. No ID or access token, no profile attributes, no
  organization.

- **Absolute lifetime: 30 days from login** (`expiresAt`) — equal to the client's refresh-token validity,
  so a session never outlives the refresh token it holds.
- **Idle timeout: 7 days.** A session is valid only while `now < expiresAt` **and** `now < lastSeenAt + 7 d`,
  both checked on every lookup; a session past either is refused as if it did not exist, and DynamoDB
  TTL removes the item later.
- **Cookie.** `__Host-avl-session=<id>; HttpOnly; Secure; SameSite=Lax; Path=/;
Max-Age=<seconds remaining of the absolute lifetime>`. `SameSite=Lax` lets the Cognito redirect land on
  `/api/auth/callback` with the cookie while blocking cross-site `POST`s.
- **Revalidation (1 hour), transparent.** When `revalidatedAt` is an hour old, the session authorizer
  exchanges the refresh token at Cognito inline (decision 7):
  - it verifies the new ID token and rewrites the identity's email from it;
  - it re-reads the identity and keeps its `personId`;
  - it writes `revalidatedAt` with a condition on the item's `updatedAt`, so concurrent revalidations
    converge on one write;
  - it keeps the stored refresh token: Cognito's refresh-token rotation is off.

  The session id does not change.
  - **If Cognito refuses the refresh** (user disabled, global sign-out, token expired), or the identity no
    longer exists, the item is deleted and the request answers `401`. The web sends the user to sign in
    again on any `401`.
  - **The web never retries a request to revalidate**, and never calls `POST /auth/refresh` to keep a
    session alive.
  - **If Cognito's refresh-token rotation is ever switched on**, concurrent revalidations need a lock
    (a conditional `revalidatingUntil`) before the call.
  - **The authorizer must answer within API Gateway's 10-second limit**, so its Cognito and JWKS calls time out after 2 seconds each.
  - This replaces the earlier "access-token expiry" trigger: no access token is stored.

- **Explicit refresh, with rotation.** `POST /api/auth/refresh` refreshes the tokens, verifies the new ID
  token and rewrites the email, re-reads `personId`, writes a **new item under a new session id** with the
  new refresh token, deletes the old one and answers a new cookie. A refused refresh deletes the item and
  answers `401`. No web code calls it since AVL-25: creating the person changes nothing in the session
  (decision 7).
- **Session read.** `GET /auth/session` returns `{ identityId, personId, expiresAt }` from the item, or
  `401`; it is served by `lambda-auth` and touches no other service. No web code calls it since AVL-25: the
  web derives the onboarding step from `GET /v1/people/me` (decision 6).
- **Logout.** `POST /api/auth/logout` deletes the item, expires the cookie (`Max-Age=0`) and redirects the
  browser to Cognito's `/logout` with `logout_uri` set to the landing URL — or, from the local web in
  development, `http://localhost:3000` (decision 3) — ending the managed-login session too.
- **Revocation.** Deleting the item revokes the session immediately; no token expiry has to be waited for.
- **Login state — a cookie, not a table.** `__Host-avl-login=<sealed>; HttpOnly; Secure; SameSite=Lax;
Path=/; Max-Age=600`, holding `{ state, codeVerifier, returnTo, redirectUri, issuedAt }` sealed with
  AES-256-GCM in the function, with a key derived (HKDF-SHA256) from the login-state secret
  `avila-labs/<env-slug>/cdk-bff-subscriptions/login-state-secret`, read once per container (AVL-6; no
  KMS call on the login path). The callback rejects a missing, unopenable, expired or mismatching `state`
  and deletes the cookie on success. Binding the state to the browser that started the flow is what
  defeats login CSRF; a table keyed by `state` alone would not. A `returnTo` is honoured only as a
  same-origin relative path.
- **Concurrency.** A user may hold several sessions (several browsers); logout ends one session, not all.

## Alternatives Considered

### Alternative A: Public client and token cookies set by the Next.js app (the earlier draft)

- **Description:** Register `subscriptions` as a public client (PKCE only), implement `/api/auth/callback`
  as a Next.js route handler, keep the tokens themselves in httpOnly `__Host-avl-<name>` cookies, protect
  routes in `middleware.ts`. An earlier iteration of the web repository built this; the code from the
  base commit `fe564da` onwards no longer contains it.
- **Pros:** No API repository needed to sign in; fewer moving parts before the first login; the pattern is
  well documented for Next.js.
- **Cons:** A confidential client would need its secret in Amplify environment variables (advised against)
  or an SSR compute role; the SSR application holds and forwards raw tokens; no server-side revocation —
  a stolen refresh-token cookie is valid until Cognito expires it; the auth logic would sit in the web app
  instead of the API, where the public entry's authorizer also lives.
- **Rejected because:** The target architecture places sign-in in the API so that tokens never reach the
  browser and one session model serves the web entry; see
  [`risks/cognito-public-client.md`](../risks/cognito-public-client.md) for the trade-off it closes.

### Alternative B: Client-side authentication with the Amplify or Cognito SDK

- **Description:** Let the browser run the OAuth flow with a JavaScript SDK and keep tokens in the client
  (memory or storage), sending Bearer tokens to the API.
- **Pros:** No BFF, no session store, the API validates JWTs uniformly.
- **Cons:** Tokens live in the browser, exposed to script injection; refresh tokens in storage are the
  classic weakness the browser-based-apps guidance warns about; CORS between `app.<zone>` and the API.
- **Rejected because:** The whole point of the BFF shape is that the browser never holds a token.

### Alternative C: A third-party session or identity service

- **Description:** Auth0, Clerk or a hosted session service in front of Cognito, or replacing it.
- **Pros:** Richer login UX and session tooling out of the box.
- **Cons:** A second vendor and bill; less integrated with API Gateway authorizers, WAF and IAM.
- **Rejected because:** _not recorded_ — the author's views do not compare providers; Cognito follows from
  the AWS-native stack.

### Alternative D: The Next.js server as the complete token handler

Considered on 2026-11-06, when the author adopted the Next.js server as the web's view BFF
([ADR-016](ADR-016-nextjs-server-is-the-web-view-bff.md)); its rejection was rewritten on 2026-11-16.
Unlike Alternative A, it keeps every token on the server. It is the canonical BFF of RFC 10017 §6.1 — a
component of the frontend that is the confidential client and forwards every API call with the access token
attached — and Next.js documents the same pattern for its route handlers.

- **Description:** The whole web BFF lives in the web app's server:
  - a confidential client, its secret read from Secrets Manager by the Amplify SSR compute role;
  - Next.js route handlers that complete the code + PKCE exchange;
  - a session written by the SSR, either in a server-side store or as an encrypted, stateless cookie;
  - route handlers under `/api`, in place of the Amplify rewrite, that forward every API call with the
    access token to an authorizer that validates the JWT.
- **Pros:**
  - It is the standard pattern, with maintained libraries for the OIDC exchange, the refresh and the
    session, instead of a hand-written `lambda-auth` and session authorizer.
  - Tokens still never reach the browser, and no secret sits in an Amplify environment variable.
  - The web and the mobile app would present the same Cognito access token, so the web entry could share
    the public entry's JWT authorizer instead of running a second, session-based one
    ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 6).
  - Revocation is no worse. Deleting the session stops the SSR attaching tokens at once, and five-minute
    access tokens bound a disabled user's window more tightly than this record's hourly revalidation
    (decision 7).
- **Cons:**
  - **Blast radius.** The client secret, and every token in flight, would sit in the most exposed runtime
    of the system: every page and route, its whole npm dependency tree, and user-supplied input. Next.js
    has had critical flaws exactly there — CVE-2025-29927, a middleware authorization bypass (March 2025),
    and CVE-2025-55182, "React2Shell", an unauthenticated remote code execution in React Server Components
    (December 2025, exploited within days). The Amplify SSR compute role serves the whole app, so the
    secret cannot be confined to the login routes, whereas `lambda-auth` and the session authorizer each
    have their own role. The gap is smaller than it first looks: a stateless session cookie leaves no store
    of refresh tokens to dump, and the SSR already sees session cookies in flight
    ([ADR-016](ADR-016-nextjs-server-is-the-web-view-bff.md) decision 1). What remains is the secret, and
    the tokens the SSR would handle.
  - **Authorization moves into Next.js.** Today the API enforces the session through its authorizers, so a
    bypass of the Next.js middleware exposes page shells but no data. Under this alternative Next.js
    decides which token to attach, so every route handler, server action and data access must check the
    session itself.
  - **The SSR on every API call.** Every browser call gains a hop through the Amplify compute, billed per
    request and per GB-hour, with the Next.js server's cold starts, and capped by Amplify's 5.72 MB response
    limit. The Amplify rewrite runs no code.
  - **A JWT authorizer does not remove the Lambda authorizer.** Resolving the person and `X-Org` into
    the user context ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md)) still needs one, so the
    saving over a native JWT authorizer is smaller than it looks.
  - **The token half is already built.** `cdk-bff-subscriptions` has `lambda-auth` and the session
    authorizer in code (for example
    `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/web/src/bff_subscriptions/web/lambdas/session_authorizer_function.py`),
    so switching rebuilds the login, the session and the proxy.
- **Rejected because:** It is a defensible pattern, not a wrong one. On this platform, though, it
  concentrates the client secret and the tokens in the runtime most exposed to framework flaws, and it
  puts the SSR on every API call with no composition to show for it. Keeping the token half in small,
  single-purpose Lambdas, with authorization at the API, buys a smaller blast radius at the cost of more
  code of our own. The rejection does not rest on the Amplify rewrite, which is itself a choice
  ([ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md)).
- **Revisit if** the SSR ends up on every API call anyway — for example if ADR-007's reverse-proxy test
  (its open item 5) fails — or if the token half has to be rebuilt. The alternative is then acceptable only
  with this hardening:
  - framework patches deployed within hours of an advisory;
  - the AWS WAF `KnownBadInputs` managed rule set at version 1.24 or later on the Amplify web ACL, plus a
    custom rule for oversized bodies: the managed rule does not match bodies past its inspection limit,
    and the ACL counts rather than blocks large bodies ([ADR-010](ADR-010-waf-per-entry.md));
  - the session checked in every route handler, server action and data access, with the middleware used
    only to redirect;
  - a maintained OIDC library rather than a hand-written exchange;
  - an allowlist of the destinations the proxy forwards to (RFC 10017 §6.1.3.6);
  - a stateless, encrypted session cookie, five-minute access tokens, and Cognito refresh-token rotation,
    which the pool's Essentials plan supports ([`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md)).

## Risk Assessment — ITsec

- **Information impacted:** the session identifier in the subscriber's browser; the **refresh token at
  rest in DynamoDB `sessions`** (encrypted; no ID or access token, no PII stored); the login state in the
  browser during the redirect; the confidential client secret; the BFF's KMS key.
- **Trust principles at risk:** Confidentiality and Security (session fixation or theft, refresh-token
  exposure at rest, secret leakage), Availability (the authorizer and DynamoDB are on the path of every
  web API call).
- **Risk rating:** MEDIUM. The browser holds an opaque identifier only; `__Host-` scoping blocks subdomain
  cookie injection over HTTPS; PKCE plus a browser-bound `state` defend the redirect; the secret
  authenticates the client at the token endpoint. Residual: the sessions table remains the high-value
  target (one encrypted refresh token per session; its access policy is not yet specified), and the
  session standard above is a proposal awaiting acceptance.
- **Mitigation:** PKCE and `state` mandatory, the state sealed in a browser-bound cookie; the client secret
  only in its Secrets Manager secret, read by the roles of `lambda-auth` and the session authorizer; session items keyed by the hash of
  the id; the refresh token encrypted with the BFF's KMS key; hourly revalidation against Cognito;
  encryption at rest and a TTL attribute on `sessions`; authorizer results cached with a bounded lifetime
  and keyed by cookie and organization; the open items below resolved before acceptance.

## Consequences

### Positive

- No token is ever readable by page JavaScript or stored in the SSR application.
- Sessions can be revoked server-side; the cookie is opaque and host-bound.
- Web calls are same-origin: no CORS configuration on the API for the browser.
- One user-context contract, produced by the session authorizer (web) and the JWT authorizer (public
  entry), feeds the same Lambdas and Cedar policies.

### Negative

- Sign-in cannot work until the API repository exists with `lambda-auth`, the session authorizer and the
  sessions table — a cross-repository dependency before the first login.
- Every web API call costs an authorizer invocation and a DynamoDB read (mitigated by caching).
- The `web-subscriptions` infrastructure written for the earlier draft had to be unwound — its public
  client, its `COGNITO_*` branch variables and its `web/cognito/client-id` SSM parameter are gone since
  the base commit `fe564da`; the confidential client now has to be created in `cdk-bff-subscriptions`, which
  has no code.
- Session lifetime, refresh and logout semantics exist only as the proposed standard above; the decision
  is half-specified until the author accepts or amends it.

### Constraints Introduced

- No OAuth token (ID, access or refresh) ever reaches the web browser; the only credential the browser
  holds is the opaque `__Host-avl-session` cookie, set on the `app.<zone>` host only.
- The web's Cognito app client is **confidential** and lives in `cdk-bff-subscriptions`. Its secret is the
  Secrets Manager secret `avila-labs/<env-slug>/cdk-bff-subscriptions/cognito/client-secret`, read only by
  the roles of `lambda-auth` and the session authorizer. It is never an SSM parameter, a template
  literal or an Amplify environment variable. `web-subscriptions` creates no Cognito client.
- On organization-scoped routes the organization is named by the request (`X-Org`), resolved by the
  organization authorizer against memberships ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md),
  ADR-017 decision 6h) and reaches the Lambdas only inside the user context, whose shape is identical to the one the JWT
  authorizer builds; person-scoped and identity-only routes carry no header.
- The session item holds the identity (`identityId`), its derived `personId` and the encrypted refresh
  token only — no Cognito `sub`, no ID or access token, no organization, no profile
  attributes. It is keyed by the hash of the session id, and the id is rotated at login and on every
  explicit refresh, never on the authorizer's hourly revalidation.
- Session revalidation against Cognito happens server-side, in the session authorizer; the web never
  retries a request to revalidate a session, and never refreshes one to keep it alive.
- A login never creates a person; an unknown `sub` registers an identity in-process, in the auth
  component's `identities` table, with its derived `personId`, and the person is created later by the
  person ([ADR-013](ADR-013-onboarding-user-driven-free-tier.md)).
- Only the development client registers `localhost` callback and logout URLs; the production client never
  does, and `lambda-auth` chooses among registered URLs only.
- Login state lives in the sealed `__Host-avl-login` cookie, never in a store.
- Every Cognito app client disables password-based auth flows; PKCE is mandatory on every Authorization
  Code client, confidential or public.
- On the web origin, `/api/*` is a proxy to the web HTTP API's `execute-api` URL — never a Next.js route handler for
  authentication or for API calls.
- Session lookup happens only in the session authorizer of the web HTTP API; Lambdas receive a user
  context and never read the `sessions` table themselves.
- Cookie names are built with `buildCookieName()`; cookies are never set on the `auth.*` subdomain.
- The `auth.<zone>` domain is owned by `cdk-platform-infra` and reached through SSM, never hard-coded.

## Open items before acceptance

Settled on 2026-09-24 and removed from this list: the proxy is an Amplify Hosting rewrite rule (in the
code); the secret store is SSM Parameter Store; the BFF reads the web's published URLs (declared in the web
repository's infra README); the organization is resolved by the authorizers. Settled on 2026-09-28 and
moved to [ADR-012](ADR-012-organizations-resolved-by-authorizers.md): the user context
`{ identityId, personId?, orgId?, orgSlug?, role?, via? }` and how the organization is resolved. Still open; the author decides.

1. **The role vocabulary and the remaining organization items** — tracked in ADR-012, not here.
2. **The session standard.** Accept or amend the proposed lifecycle above — in particular the 30-day
   absolute lifetime, the 7-day idle timeout, the hourly revalidation and `SameSite=Lax`.
3. _(Closed on 2026-11-22.)_ **Local development.** Resolved by decision 3: a local web on
   `https://localhost:3001` through `next dev`'s proxy, and `localhost` URLs on the development client
   only, chosen by `X-Forwarded-Host` (AVL-44, AVL-25). How local calls carry the origin header is
   [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) open item 6.
4. _(Closed on 2026-10-18.)_ The reference is
   [RFC 10017, _OAuth 2.0 for Browser-Based Applications_](https://www.rfc-editor.org/rfc/rfc10017.html),
   published in August 2026; its §6.1 is the BFF pattern this record follows. Cite the RFC number: the
   RFC's own text names RFC 8252 as BCP 212, so the BCP number needs checking against the RFC Editor's
   index before it is quoted.

The proxy's pass-through of `Cookie`, `Set-Cookie` and `X-Forwarded-For` on a real deployment is tracked in
[ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) and
[`risks/amplify-proxy-cookie-passthrough-unverified.md`](../risks/amplify-proxy-cookie-passthrough-unverified.md);
the whole session model depends on it.

## Next Steps

Status on 2026-11-22, from the merged code:

1. Write the session middleware in `web-subscriptions` — **done** (AVL-5): it redirects to
   `/api/auth/login?returnTo=<path>` when `__Host-avl-session` is absent, with a `matcher` that excludes
   `/api`.
2. Create `cdk-bff-subscriptions` with `lambda-auth`, the session authorizer, the `sessions` table, the
   KMS key for refresh tokens, the login-state secret, the confidential client and its Secrets Manager
   secret — **done** (AVL-5, AVL-6 and the tickets listed in the revision notes).
3. Close open items 1 and 2, then name the authors and accept.

## References

- [`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md) — the external-system view: the two app clients, endpoints, domain requirements.
- [`architecture/system-landscape.md`](../architecture/system-landscape.md) — where managed login, `lambda-auth` and the sessions table sit in the landscape.
- [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) — the two API entries the proxy targets.
- [ADR-009](ADR-009-authorization-with-cedar-policies.md) — what the Lambdas do with the user context.
- [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) — the organization model the session authorizer resolves against, and the context's fields.
- [ADR-016](ADR-016-nextjs-server-is-the-web-view-bff.md) — the view half of the web's BFF, in the Next.js server; this record is the token half.
- [ADR-010](ADR-010-waf-per-entry.md) — the Amplify web ACL's rules, including the large-body rule set to count.
- Alternative D: [Next.js — Backend for Frontend](https://nextjs.org/docs/app/guides/backend-for-frontend); RFC 10017 §6.1.3.6 (destination allowlist) and §6.1.4.1 (the impact of a vulnerable BFF); [CVE-2025-29927 postmortem](https://nextjs.org/blog/cve-2025-29927); [CVE-2025-55182](https://vercel.com/changelog/cve-2025-55182); AWS Security Bulletin [AWS-2025-030](https://aws.amazon.com/security/security-bulletins/AWS-2025-030/) (`KnownBadInputs` 1.24); [Amplify SSR troubleshooting](https://docs.aws.amazon.com/amplify/latest/userguide/troubleshooting-SSR.html) (5.72 MB response limit); [Amplify pricing](https://aws.amazon.com/amplify/pricing/); Cognito developer guide — [_Refresh tokens_](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-refresh-token.html) (rotation, Essentials or Plus) (all checked 2026-11-16).
- [`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md) — the table conventions the `sessions` item follows.
- The author's local design note of 2026-09-24 in the `web-subscriptions` repository (git-ignored, not linkable) — the decision table, the flows, the contracts with other repositories and the open questions this record carries forward.
- RFC 6749 (OAuth 2.0), RFC 7636 (PKCE); [RFC 10017](https://www.rfc-editor.org/rfc/rfc10017.html) _OAuth 2.0 for Browser-Based Applications_ (§6.1, the BFF pattern; §6.1.2.2, inline refresh); [OWASP Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) (renewing the id after a privilege change); AWS — [Choose between REST APIs and HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html) (no custom gateway responses), [`AWS::SSM::Parameter`](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-ssm-parameter.html) (no `SecureString`); Amazon Cognito developer guide — _managed login_, _user pool app clients_, _adding a custom domain_.
