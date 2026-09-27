---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-09-27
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
> Next.js app; that draft is Alternative A below.

## Overview

Web subscribers sign in through **Amazon Cognito managed login**, but the browser **never holds an OAuth
token**. The `subscriptions` app acts as a **Backend-for-Frontend (BFF)**: its `/api/*` path is a proxy to
the web entry of the platform API (`web-api.<zone>`), where `lambda-auth` completes the OAuth 2.0
Authorization Code + PKCE exchange with a **confidential** Cognito client, stores the tokens in a DynamoDB
`sessions` table and hands the browser only an opaque session cookie, `__Host-avl-session`. Every later API
call from the web carries that cookie on the same origin; a session authorizer turns it back into a user
context for the Lambdas. The Cognito client, `lambda-auth`, the authorizer and the sessions table belong to
`bff-subscriptions`, not to the web.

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
  variables; moving the exchange into a Lambda puts the secret where SSM Parameter Store (SecureString)
  and IAM already are.
- Tokens that never reach the browser cannot be exfiltrated by page scripts, and a server-side session can
  be revoked without waiting for a token to expire.
- The same business API is also reached through a public entry
  ([ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md)); keeping session logic in the API keeps one
  user-context contract for both entries.

State on 2026-09-24, verified against `web-subscriptions` at its base commit `fe564da` and unchanged on
the app side at HEAD `e0b3dd3` (2026-09-27):

- **The web side has already been unwound.** The public-client construct of the earlier draft is gone;
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` creates no Cognito resource and
  injects no `COGNITO_*` variable, and `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/web-stack.test.ts`
  asserts exactly that (no `AWS::Cognito::UserPool`, no `AWS::Cognito::UserPoolClient`, no `COGNITO_` string
  in the template). The `/api/*` proxy exists as an Amplify Hosting rewrite rule — `/api/<*>` → `<BFF
url>/<*>` with status `200`, added through `addRewrite()` in
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/constructs/amplify-next-app.ts` — behind the
  `webApi.enabled` flag (off in both environments), which also reads the BFF's URL from SSM and exposes it
  to the SSR as `WEB_API_URL`; `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/lib/config/env.ts`
  declares `WEB_API_URL` optional until the BFF exists. The session middleware is **not** written yet.
- **The BFF repository is `bff-subscriptions`** — the web repository names it (its `README.md`, `CLAUDE.md`
  and `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`) and the author confirmed it on 2026-09-24. It
  exists only as an empty directory: nothing exists on the API side — no `lambda-auth`, no authorizer, no
  sessions table, no confidential client. It is registered in [`repos.md`](../repos.md) as a planned
  repository.
- **The web is deployed** in both environments on its custom domains (verified from the accounts on
  2026-09-27), still with
  `webApi.enabled` off: no login path exists yet, because nothing on the API side exists.
- The author's local design note of 2026-09-24 (git-ignored in the web repository) records the rationale
  and the flows this record follows; the session lifecycle below is this record's proposal, not the note's.
  A later note of 2026-09-26 in the same repository proposes the **multi-organisation model** the
  authorizers would resolve the tenant against (explicit tenant per request, memberships in DynamoDB);
  it is marked "pending confirmation" and is carried as open item 1 below, not decided here.

## Decision

1. **Managed login only.** Cognito renders sign-up, sign-in and recovery at `auth.<zone>`; no component of
   the platform handles a password. Every app client disables the password-based auth flows.
2. **The web is a BFF.** In `subscriptions`, a Next.js middleware detects the absence of a session and
   redirects the browser to `/api/auth/login` **on its own origin**. An Amplify Hosting rewrite rule —
   `/api/<*>` → `<BFF url>/<*>`, status `200`, defined in
   `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` — proxies the request to the web
   entry of the platform API (`web-api.<zone>`). Next.js has **no routes under `/api`**; no route handler
   implements authentication.
3. **`lambda-auth` completes the flow.** Behind the web entry, `/auth/*` is served by `lambda-auth`
   (`bff-subscriptions`). On `/auth/login` it generates the PKCE `code_verifier`/`code_challenge` and the
   `state`, and redirects the browser to Cognito managed login. Cognito returns to
   `app.<zone>/api/auth/callback?code=…`, which the proxy delivers to `lambda-auth`; it exchanges the code
   at the token endpoint with `client_id`, the **client secret** and the `code_verifier`.
4. **A confidential client, owned by `bff-subscriptions`.** The web's Cognito app client has a secret; the
   secret is an SSM Parameter Store **SecureString** parameter — proposed name
   `/avila-labs/<env>/bff-subscriptions/cognito-client-secret` — read at runtime by `lambda-auth`'s role
   (secrets live in Parameter Store, not Secrets Manager —
   [ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)). The client, like `lambda-auth`,
   belongs to the BFF repository — not to `web-subscriptions`, which owns no Cognito resource. The BFF
   registers `app.<zone>/api/auth/callback` and the landing URL on the client by reading the parameters the
   web publishes, `/avila-labs/<env>/web/subscriptions/url` and `/avila-labs/<env>/web/landing/url`
   (declared in the web repository's `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`).
5. **Tokens stay server-side.** `lambda-auth` stores the ID, access and refresh tokens in the DynamoDB
   `sessions` table and answers `Set-Cookie: __Host-avl-session=<id>` — httpOnly, `Secure`, `Path=/`, no
   `Domain`, so the cookie exists only on `app.<zone>`. Cookie names keep being built with
   `buildCookieName()` from `${AVILA_REPOS_ROOT}/web-subscriptions/packages/utils/src/cookies/cookie-name.ts`
   (`avl-` prefix, `__Host-` over HTTPS).
6. **API calls from the web are same-origin.** The browser calls `/api/v1/…` on `app.<zone>` with the
   cookie — no CORS. The proxy forwards to `web-api.<zone>/v1/…`; the **session authorizer** of the web
   HTTP API first checks the entry's `x-origin-verify` header
   ([ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md)), then resolves the cookie to its session in
   DynamoDB (result cached), **resolves the tenant** and builds the user context — the same shape the public
   entry's JWT authorizer builds — and passes it to the Lambdas, where Cedar decides permissions
   ([ADR-009](ADR-009-authorization-with-cedar-policies.md)). The tenant travels only in that context.
7. **Expiry and renewal.** When the stored access token has expired the authorizer answers `401` with a
   machine-readable code; the web calls `POST /api/auth/refresh`, and `lambda-auth` renews the session with
   the refresh token under the same session id — the standard below.
8. **The `auth.<zone>` domain** belongs to the User Pool and is provisioned by `cdk-platform-infra`;
   consumers read it from SSM and never hard-code it.

## Session lifecycle — proposed standard (AI-drafted default; accept or amend before acceptance)

The author asked for a default to be proposed; nothing below exists in code or in the author's note, and
the numbers are choices to be confirmed. Once accepted, this section is the contract `lambda-auth`, the
session authorizer and the web middleware implement.

- **Session id.** Opaque, at least 128 bits of cryptographic randomness, base64url-encoded; it carries no
  information. The DynamoDB `sessions` item is keyed by the **SHA-256 of the id**, so a read of the table
  does not yield usable cookies.
- **Session item.** The Cognito ID, access and refresh tokens; `sub`; the resolved tenant; `created_at`;
  `last_seen_at`; `expires_at` (the DynamoDB TTL attribute). Encrypted at rest.
- **Absolute lifetime: 30 days from login** — equal to the client's refresh-token validity, so a session
  never outlives the refresh token it holds.
- **Idle timeout: 7 days.** The session authorizer updates `last_seen_at` at most once every 5 minutes; a
  session not seen for 7 days is expired on the next lookup and its item deleted.
- **Cookie.** `__Host-avl-session=<id>; HttpOnly; Secure; SameSite=Lax; Path=/;
Max-Age=<seconds remaining of the absolute lifetime>`. `SameSite=Lax` lets the Cognito redirect land on
  `/api/auth/callback` with the cookie while blocking cross-site `POST`s.
- **Access-token expiry (1 hour).** The authorizer answers `401` with a machine-readable code; the web
  calls `POST /api/auth/refresh`; `lambda-auth` exchanges the refresh token at Cognito, updates the item
  and keeps the **same session id**. If Cognito refuses the refresh, the item is deleted, the call answers
  `401`, and the middleware sends the user to `/api/auth/login`.
- **Logout.** `POST /api/auth/logout` deletes the item, expires the cookie (`Max-Age=0`) and redirects the
  browser to Cognito's `/logout` with `logout_uri` set to the landing URL, ending the managed-login session
  too.
- **Revocation.** Deleting the item revokes the session immediately; no token expiry has to be waited for.
- **Login state.** The PKCE `code_verifier` and the `state` are kept server-side in a short-lived item
  (10-minute TTL) keyed by `state`; the callback rejects an unknown or expired `state`. A `returnTo` is
  honoured only as a same-origin relative path.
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

## Risk Assessment — ITsec

- **Information impacted:** the session identifier in the subscriber's browser; ID, access and refresh
  tokens **at rest in DynamoDB `sessions`** with the PII they carry (email, name); the confidential client
  secret.
- **Trust principles at risk:** Confidentiality and Security (session fixation or theft, token exposure at
  rest, secret leakage), Privacy (PII in stored tokens), Availability (the authorizer and DynamoDB are on
  the path of every web API call).
- **Risk rating:** MEDIUM. The browser holds an opaque identifier only; `__Host-` scoping blocks subdomain
  cookie injection over HTTPS; PKCE plus `state` defend the redirect; the secret authenticates the client
  at the token endpoint. Residual: the sessions table becomes the high-value target (its access policy is
  not yet specified), and the session standard above is a proposal awaiting acceptance.
- **Mitigation:** PKCE and `state` mandatory; the client secret only in an SSM SecureString parameter read
  by `lambda-auth`'s role; session items keyed by the hash of the id; short access-token validity with
  revocation; encryption at rest and a TTL attribute on `sessions`; authorizer results cached with a
  bounded lifetime; the open items below resolved before acceptance.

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
  the base commit `fe564da`; the confidential client now has to be created in `bff-subscriptions`, which
  has no code.
- Session lifetime, refresh and logout semantics exist only as the proposed standard above; the decision
  is half-specified until the author accepts or amends it.

### Constraints Introduced

- No OAuth token (ID, access or refresh) ever reaches the web browser; the only credential the browser
  holds is the opaque `__Host-avl-session` cookie, set on the `app.<zone>` host only.
- The web's Cognito app client is **confidential** and lives in `bff-subscriptions`; its secret is an SSM
  SecureString parameter read by `lambda-auth`'s role, never a Secrets Manager secret, a template literal
  or an Amplify environment variable. `web-subscriptions` creates no Cognito client.
- The tenant is resolved by the session authorizer and reaches the Lambdas only inside the user context,
  whose shape is identical to the one the JWT authorizer builds.
- Every Cognito app client disables password-based auth flows; PKCE is mandatory on every Authorization
  Code client, confidential or public.
- On the web origin, `/api/*` is a proxy to `web-api.<zone>/*` — never a Next.js route handler for
  authentication or for API calls.
- Session lookup happens only in the session authorizer of the web HTTP API; Lambdas receive a user
  context and never read the `sessions` table themselves.
- Cookie names are built with `buildCookieName()`; cookies are never set on the `auth.*` subdomain.
- The `auth.<zone>` domain is owned by `cdk-platform-infra` and reached through SSM, never hard-coded.

## Open items before acceptance

Settled on 2026-09-24 and removed from this list: the proxy is an Amplify Hosting rewrite rule (in the
code); the secret store is SSM Parameter Store; the BFF reads the web's published URLs (declared in the web
repository's infra README); the tenant is resolved by the authorizers. Still open; the author decides.

1. **The user context and the tenant model.** The fields both authorizers build (subject, email, tenant,
   roles or groups) — the contract Cedar and every Lambda consume (shared with
   [ADR-009](ADR-009-authorization-with-cedar-policies.md)). The author's note of 2026-09-26 proposes
   the shape — several organisations per user from day one, the organisation named explicitly on every
   request (`X-Tenant-Id`, part of the authorizer cache key), memberships as the source of truth in a
   DynamoDB table both authorizers read, a context `{ userId, tenantId, role, via }`, a two-level holding
   hierarchy and a separate back-office for platform administrators — and marks it **pending
   confirmation**. Confirm or amend it, then record it as its own ADR before any authorizer is written.
2. **The session standard.** Accept or amend the proposed lifecycle above — in particular the 30-day
   absolute lifetime, the 7-day idle timeout and `SameSite=Lax`.
3. **Local development.** From the author's note: how a developer signs in from `localhost` without the
   Amplify proxy — a `localhost` callback registered on the confidential client in **dev only**, and whether
   the browser accepts the `__Host-` cookie on `http://localhost`.
4. **The reference.** The author's note cites "RFC 10017 (BCP 212)" for the BFF pattern, linking the IETF
   _OAuth 2.0 for Browser-Based Apps_ draft. Verify the number and the publication status before
   acceptance.

The proxy's pass-through of `Cookie`, `Set-Cookie` and `X-Forwarded-For` on a real deployment is tracked in
[ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) and
[`risks/amplify-proxy-cookie-passthrough-unverified.md`](../risks/amplify-proxy-cookie-passthrough-unverified.md);
the whole session model depends on it.

## Next Steps

1. Write the session middleware in `web-subscriptions` (the unwinding is committed since `fe564da`):
   redirect to `/api/auth/login?returnTo=<path>` when `__Host-avl-session` is absent, `matcher` excluding
   `/api`.
2. Create `bff-subscriptions` with `lambda-auth`, the session authorizer and the `sessions` table
   ([ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md)), the confidential client and its SecureString
   secret; implement the session standard once accepted.
3. Close the open items above, then name the authors and accept.

## References

- [`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md) — the external-system view: the two app clients, endpoints, domain requirements.
- [`architecture/system-landscape.md`](../architecture/system-landscape.md) — where managed login, `lambda-auth` and the sessions table sit in the landscape.
- [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) — the two API entries the proxy targets.
- [ADR-009](ADR-009-authorization-with-cedar-policies.md) — what the Lambdas do with the user context.
- The author's local design note of 2026-09-24 in the `web-subscriptions` repository (git-ignored, not linkable) — the decision table, the flows, the contracts with other repositories and the open questions this record carries forward.
- RFC 6749 (OAuth 2.0), RFC 7636 (PKCE); IETF _OAuth 2.0 for Browser-Based Apps_ (BFF pattern; the author cites it as "RFC 10017 (BCP 212)" — to verify); Amazon Cognito developer guide — _managed login_, _user pool app clients_, _adding a custom domain_.
