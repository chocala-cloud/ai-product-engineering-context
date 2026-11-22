---
type: flow
scope: system-wide
section_path: arc42/§6-runtime
last_updated: 2026-11-22
status: needs-review
tags:
  [
    flow,
    sign-in,
    login,
    logout,
    session,
    cookie,
    bff,
    cognito,
    pkce,
    authorizer,
    refresh,
  ]
related_docs:
  [
    flows/README.md,
    flows/onboarding.md,
    data-models/session.md,
    data-models/identity.md,
    repos/cdk-bff-subscriptions/CONTEXT.md,
    repos/web-subscriptions/CONTEXT.md,
    repos/cdk-modulith-core/CONTEXT.md,
    integrations/amazon-cognito.md,
    architecture/api-request-path.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-016-nextjs-server-is-the-web-view-bff.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    risks/login-path-cold-start-chain.md,
    risks/session-authorizer-cache-key.md,
  ]
---

# Flow: Sign-in — log in, keep the session, sign out

> `status` is `needs-review`: AI-drafted from the merged code for AVL-5 and AVL-6 on 2026-11-17
> (`cdk-bff-subscriptions` `e74c30d`, `web-subscriptions` `a591e7a`, `cdk-modulith-core` `eced951`);
> updated on 2026-11-20 from the merged code for AVL-10, AVL-14 and AVL-16 (`cdk-bff-subscriptions`
> `de954ad`), and on 2026-11-22 from the merged code for AVL-17 and AVL-44 (`cdk-bff-subscriptions`
> `f194fa2`) and AVL-25 (`web-subscriptions` `212641a`). Awaiting a named human's curation (ADR-015). Verify
> every claim below before relying on it.

## Summary

How a person signs in to the subscriptions web app, how every page and API call is tied to that sign-in,
and how they sign out — **as implemented and deployed in both environments**. The web is a
backend-for-frontend: the browser holds only two opaque `__Host-` cookies and never a token. Amazon
Cognito managed login renders the sign-in and sign-up screens; `cdk-bff-subscriptions` completes the
OAuth 2.0 authorization code flow with PKCE and a confidential client, keeps the tokens server-side in a
session row, and turns the session cookie into the user context `{ identityId, personId? }` for every API
route. What the person sees after signing in (which onboarding step) is
[`flows/onboarding.md`](onboarding.md).

## Actors

- **Person** — the human in the browser.
- **`subscriptions` app** (`web-subscriptions`) — the Next.js middleware, its server-side rendering, and
  the Amplify `/api/*` proxy rule.
- **`lambda-auth`** (`cdk-bff-subscriptions`) — one `auth` function behind the five `/auth/*` routes
  (`login`, `callback`, `session`, `refresh`, `logout`) and `GET /v1/identities/me`, which also owns the
  identity mapping.
- **Session authorizer** (`cdk-bff-subscriptions`) — the `session` Lambda authorizer of the web HTTP API.
- **Amazon Cognito** — managed login at `auth.<zone>` and the token endpoint
  ([`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md)).

## Repositories Involved

| Repository              | Role in this flow                                                                                                    |
| ----------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `web-subscriptions`     | Redirects a request without a session to `/api/auth/login`; proxies `/api/*`; forwards the cookie from its SSR       |
| `cdk-bff-subscriptions` | Runs the OAuth 2.0 flow, owns the `sessions` and `identities` tables and the cookies, authorizes every `/v1/*` route |
| `cdk-modulith-core`     | Not on the sign-in path since AVL-16; serves the API routes the authorizer protects                                  |
| `cdk-platform-infra`    | Owns the Cognito User Pool and its managed-login domain                                                              |

## Preconditions

- The person's browser reaches `app.<zone>`; the Amplify `/api/*` rule forwards to the web HTTP API's
  `execute-api` URL (flag `webApi` on in both environments).
- The web's confidential app client exists in `BffSubscriptionsData-<env-slug>`, with the callback URL
  `https://app.<zone>/api/auth/callback` and the landing URL `https://<zone>` as its logout URL, both
  derived from the zone (AVL-13). In development it also registers `https://localhost:3001/api/auth/callback`
  and `http://localhost:3000`, for a local web (AVL-44).

## Step-by-Step Flow

### Sign in

1. **The person opens a page** on `app.<zone>` without a `__Host-avl-session` cookie. The Next.js
   middleware (`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/middleware.ts`) redirects to
   `/api/auth/login?returnTo=<path>` on the same origin. In mock mode it does nothing.
2. **`GET /api/auth/login`** reaches the `auth` function through the proxy. It draws a `state`, a PKCE
   `code_verifier` and remembers `returnTo` (only a same-origin path, else `/`). It picks the
   `redirect_uri`: an extra callback whose host name matches the request's `X-Forwarded-Host` (port
   ignored; only development has one, the local web's), else the app's own (AVL-44). It seals all of them
   with the login-state secret into the **`__Host-avl-login`** cookie (10 minutes), and redirects to
   Cognito's authorize URL with the PKCE challenge and that `redirect_uri` — or to its sign-up page when
   the query says `screen=signup`.
3. **The person signs in or signs up** on Cognito's managed login. The platform never sees a password.
4. **Cognito redirects** to that callback — `app.<zone>/api/auth/callback?code=…&state=…`, or the local
   web's — and the proxy delivers it to the `auth` function's callback route with the login cookie.
5. **The callback checks the login cookie**: it must open with the secret, carry the same `state`
   (constant-time comparison) and be younger than 10 minutes.
6. **It exchanges the code** at Cognito's token endpoint with the client ID, the client secret, the
   `code_verifier` and the `redirect_uri` the login cookie kept, verifies the ID token against the pool's
   JWKS, and reads `sub`, `username`, `email` and `email_verified` from it.
7. **It finds or creates the identity, in-process** (AVL-16): a consistent `GetItem` on the BFF's own
   `identities` table by `cognito#<poolId>#<sub>`; for an unknown `sub`, a conditional put that creates an
   `active` identity carrying its derived `personId` and the email; for a known `sub`, an update of
   `email` and `emailVerified` (AVL-17). If two first logins race, the loser reads the winner's row, so
   both end on one identity ([`data-models/identity.md`](../data-models/identity.md)).
8. **It creates the session**: a row in `sessions` with the `identityId`, the identity's `personId` —
   present from the first login, whether or not the person exists yet — the refresh token encrypted with the session KMS key, and an absolute expiry of 30
   days ([`data-models/session.md`](../data-models/session.md)).
9. **It answers with a redirect to `returnTo`**, setting `__Host-avl-session=<sessionId>` until the
   session expires and expiring the login cookie. Because the response travels back through the proxy,
   both cookies belong to `app.<zone>`.

### Every page: what the API says

10. **The page's server-side rendering** calls the API directly at `<WEB_API_URL>/v1/…`, forwarding the
    request's `Cookie` header ([ADR-016](../decisions/ADR-016-nextjs-server-is-the-web-view-bff.md)): on
    the onboarding pages `GET /v1/people/me`, which decides the step, and on the person step
    `GET /v1/identities/me`, for the email prefill. Each call is authorized as in steps 13–14; a `401`
    sends the person to sign in again ([`flows/onboarding.md`](onboarding.md)).
11. **`GET /auth/session`** still answers `{ identityId, personId, expiresAt }` while the session is valid —
    not expired and seen within the last 7 days — or `401` with the session cookie expired, but **no web
    code calls it since AVL-25**. The web used it to choose the onboarding step, but the session's
    `personId` is present from the first login (AVL-16), so it cannot tell whether the person exists; the
    step comes from `GET /v1/people/me` instead. Nor does the web need it to learn whether the session is
    still valid: any API call answers `401` when it is not, and the middleware only checks that the cookie
    exists. The route stays.

### Every API call: the session authorizer

12. **The browser calls `/api/v1/…`** (today `POST /v1/people`) and the proxy forwards it; the server
    calls `<WEB_API_URL>/v1/…` (today `GET /v1/people/me` and `GET /v1/identities/me`) with the cookie.
13. **API Gateway runs the session authorizer**, unless it has a cached answer for the same cookie from
    the last five minutes; the route is not part of the cache key since AVL-14. The authorizer reads the session and denies (`401`) a missing,
    expired or idle one. When an hour has passed since the last revalidation it refreshes the tokens
    with Cognito, verifies the new ID token against the JWKS, rewrites the identity's email from it
    (AVL-17) and reloads the identity's `personId` from the BFF's table; when an hour has passed since `lastSeenAt` it
    records the visit. A refusal from Cognito, or an identity that no longer exists, deletes the session.
14. **It allows the request** with `{ identityId, personId? }` in `requestContext.authorizer.lambda`;
    the function behind the route — the modulith's person function, or the `auth` function for
    `GET /v1/identities/me` — reads the caller only from there.

### Refresh

15. **`POST /api/auth/refresh`** (from the browser, through the proxy) refreshes the tokens with Cognito,
    verifies the new ID token and rewrites the identity's email (AVL-17), reloads the identity's
    `personId`, writes a **new** session row and deletes the old one, and answers
    `{ identityId, personId, expiresAt }` with the new cookie. **No web code calls it since AVL-25**, for
    two reasons:
    - **Renewing the tokens is the authorizer's job**: once an hour it refreshes them with Cognito inline,
      in step 13, without changing the cookie, so the web never refreshes to keep a session alive.
    - **Nothing in the session changes when the person is created.** The web called this route after
      creating the person, to get a new session carrying the `personId` the link set afterwards, and a new
      cookie so the authorizer's cache could not serve the old context. Since the identity carries its
      derived `personId` from the first login (AVL-16), the session already holds it.

    The route stays; rotating the session id remains the rule for a future change of what a session
    holds ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md) decision 7).

### Sign out

16. **The sign-out button posts a form** to `/api/auth/logout`, so the answer is a navigation. The
    `auth` function's logout route deletes the session row, expires the cookie and redirects to Cognito's `/logout`,
    which signs the person out of managed login and sends them to the landing site — or, from a local web
    against development, to `http://localhost:3000`, picked by `X-Forwarded-Host` as in step 2 (AVL-44).

## Data Exchanged

| Step  | Contract                                         | Data                                                                                                                     |
| ----- | ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------ |
| 2     | `GET /auth/login?returnTo&screen`                | → `302` to Cognito, `Set-Cookie: __Host-avl-login` (sealed `state`, verifier, `returnTo`, `redirect_uri`)                |
| 4–9   | `GET /auth/callback?code&state`                  | → `302` to `returnTo`, `Set-Cookie: __Host-avl-session`; tokens stay in `sessions`                                       |
| 7     | the BFF's `identities` table (in-process)        | `sub`, `username`, `email`, `email_verified` → the identity row with its derived `personId`                              |
| 10    | `GET /v1/people/me`, `GET /v1/identities/me`     | → the person or `404` with `code: person_not_found`; `{ identityId, personId, email }` or `404`; `401` without a session |
| 11    | `GET /auth/session` (no web caller since AVL-25) | → `{ identityId, personId, expiresAt }` or `401`                                                                         |
| 13–14 | session authorizer (HTTP API, simple responses)  | cookie → allow with `{ identityId, personId? }` or `401`                                                                 |
| 15    | `POST /auth/refresh`                             | → `{ identityId, personId, expiresAt }` and a rotated cookie, or `401`                                                   |
| 16    | `POST /auth/logout`                              | → `302` to Cognito `/logout`, the session cookie expired                                                                 |

The contracts are in `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/README.md` and the controllers under
`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/web/src/bff_subscriptions/web/adapter/inbound/http`.

## Edge Cases and Error Handling

- **Callback without `code`, `state` or the login cookie, a wrong `state`, an expired login, or a code
  Cognito rejects** — the `callback` answers `401` and expires the login cookie; the person starts over
  from the app.
- **Cognito or the identities table failing during the callback** is not mapped to a rejection: the function
  fails and the HTTP API answers `500`. Starting over is safe: an identity created before the failure is
  found by the next login, and the session row is the last write.
- **A session that expired, went idle or was revoked by Cognito** — the authorizer (and `/auth/session`
  and `/auth/refresh`) answer `401`; the web redirects to sign in again.
- **The BFF unreachable or slow from the server** — the web raises a `BackendServiceError` (`503` on a
  failure, `504` after 10 seconds, `502` on an unexpected body) instead of sending the person to log in
  again, which would loop.
- **Concurrent refreshes** — each one rotates the session; no web code calls the route since AVL-25, so
  nothing races today.
- **Cold starts** — after idle, a first sign-in crosses the `auth` function and the authorizer, each
  cold once per sandbox; before AVL-10 and AVL-16 it crossed five functions and the modulith's
  `create_identity` too. The first page after it also wakes the modulith's person function: the AVL-25
  pull request measured 3.6 s for the first `GET /v1/people/me` after idle
  ([`risks/login-path-cold-start-chain.md`](../risks/login-path-cold-start-chain.md)).
- **`personId` before the person exists** — since AVL-16 every session carries a `personId` from the
  first login, so the session cannot say whether the person exists; since AVL-25 the web asks
  `GET /v1/people/me` instead ([`flows/onboarding.md`](onboarding.md)).
- **A local web against development** (AVL-44) — `X-Forwarded-Host` is set by the caller, but it can only
  pick a URL already registered on the development client: a forged value sends the code to the caller's
  own `localhost`. The production client registers none.
- **No origin check** — no route verifies the Amplify origin header today; the WAF is off
  ([`risks/waf-activation-not-end-to-end.md`](../risks/waf-activation-not-end-to-end.md)).

## Related Decisions

- [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md) — the BFF login with Cognito
  managed login, a confidential client and a server-side session.
- [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md) — the web HTTP API behind the
  Amplify proxy and its authorizers.
- [ADR-016](../decisions/ADR-016-nextjs-server-is-the-web-view-bff.md) — the Next.js server calls the API
  directly for the views.
- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) — one `auth`
  function (6a, built), the identity mapping inside the auth component (6b and 6j, built), the
  authorizer keyed on the cookie only (6h, built), and the email stored at login (6d, built: AVL-17).
