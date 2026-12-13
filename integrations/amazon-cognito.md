---
type: integration
scope: system-wide
section_path: arc42/§3-context
last_updated: 2026-12-13
status: needs-review
tags:
  [
    integration,
    cognito,
    identity,
    oauth2,
    oidc,
    pkce,
    managed-login,
    bff,
    session,
  ]
related_docs:
  [
    integrations/README.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    patterns/cross-repo-infrastructure-contracts.md,
    infrastructure/frontend-hosting-amplify.md,
    architecture/system-landscape.md,
    risks/cognito-public-client.md,
    repos.md,
  ]
---

# Integration: Amazon Cognito (identity provider)

> `status` is `needs-review`: AI-drafted from the code and the author's target architecture views on 2026-09-24; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.
>
> Updated on 2026-10-12 from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`) and `cdk-platform-infra` AVL-2 to AVL-4 (`main` at `10afadc`: the User Pool in `PlatformAuth-<env-slug>`), with the user pools, parameters and SES identities read from both accounts that day. AI-drafted; verify before relying on it (ADR-015).
>
> Updated on 2026-11-17 from the merged code for AVL-5 (`cdk-bff-subscriptions` `e74c30d`,
> `cdk-platform-infra` `809bcdd`): the web's confidential client exists in `BffSubscriptionsData-<env-slug>`
> and sign-in runs through it ([`flows/sign-in.md`](../flows/sign-in.md)); the User Pool was recreated as
> `ChocalaWebUserPool` on 2026-11-08. The accounts were not re-read. AI-drafted; verify before relying on it
> (ADR-015).
>
> Updated on 2026-11-22 from the merged code for AVL-13, AVL-16, AVL-17 and AVL-44 (`cdk-bff-subscriptions`
> `f194fa2`): the redirect URLs derived from the zone plus dev-only `localhost` ones, the email copied from
> the ID token onto the identity, and the JWKS checks; and from AVL-26 (`cdk-platform-infra` `4a7036f`):
> the pool's email through SES. The accounts were not re-read. AI-drafted; verify
> before relying on it (ADR-015).

## Summary

Amazon Cognito is the platform's identity provider: a **User Pool** holds the subscribers, and Cognito's **managed login** (the hosted sign-in/sign-up UI, formerly "Hosted UI") at `auth.<zone>` renders every authentication screen, so no avila-labs component ever handles a password. The platform integrates with it as an OAuth 2.0 / OpenID Connect authorization server using the Authorization Code flow with PKCE, through a **confidential** app client for the web, used server-side by `lambda-auth` in `cdk-bff-subscriptions` so that tokens never reach the browser ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md)); the public API entry's JWT authorizer validates Cognito access tokens for any future client that presents one ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)) — no such client is documented yet. The User Pool, its custom domain and the SSM parameters that publish them are owned by `cdk-platform-infra` ([ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)). **The User Pool is deployed** in both accounts since 2026-10-12 (`cdk-platform-infra` AVL-4, `PlatformAuth-<env-slug>`), with managed login at `auth.<zone>` — see _The User Pool_ below; `web-subscriptions` removed the earlier design's public client from its code with its base commit (`fe564da`); and the confidential client is still to be created in `cdk-bff-subscriptions`, which is registered but has no code.

## Authentication

How subscribers authenticate **through** Cognito, and how each client authenticates **with** it.

### The User Pool (deployed, owned by `cdk-platform-infra`)

Created by `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_auth_stack.py` in the stack
`PlatformAuth-<env-slug>` (`eu-west-1`), its settings pinned by
`${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_auth_stack.py` — the code is the
reference; the settings that shape the integration:

- **Pool** `chocala-<env-slug>` on the **Essentials** feature plan, deletion-protected and retained.
- **Sign-in** with username, email or phone, case-insensitive; **self sign-up** on; email required,
  auto-verified and confirmed by a **link**; password as the first factor (email OTP behind a switch that
  is off and needs SES); password of at least 12 characters with lower case, upper case and digits.
- **MFA optional, TOTP only**; no SMS role, so SMS is never sent; account recovery by email only.
- **Email** sent **through SES** in both environments since AVL-26 (`ses_email_enabled` on), from
  `Chocala <no-reply@<zone>>`. The zone's SES identity is DKIM-verified, uses `mail.<zone>` as its MAIL
  FROM domain (MX and SPF records in the zone) and the zone publishes DMARC with `p=quarantine`.
  Production has SES production access (50,000 emails a day, granted 2026-11-21); development stays in
  the SES sandbox and delivers only to verified addresses. Delivery errors go to the vended log group
  `/aws/vendedlogs/cognito/chocala-<env-slug>/user-notification`, drawn with the SES metrics on the
  `platform-email-<env-slug>` dashboard; there is no alarm.
- **Domains**, both with the newer managed login: the prefix domain
  `<prefix>.auth.eu-west-1.amazoncognito.com` (prefix `chocala-<env-slug>`), always present, and the
  custom domain `auth.<zone>` on the `us-east-1` wildcard certificate with an alias record in the zone,
  behind `custom_domain_enabled` — **on in both environments**.
- **Published** under `/avila-labs/<env-slug>/cdk-platform-infra/cognito/`: `user-pool-id`,
  `user-pool-arn`, `issuer-url` and `domain` (`auth.dev.chocala.cloud` / `auth.chocala.cloud`, read on
  2026-10-12).
- **No app client** is created by the platform: each consumer owns its own (the web's belongs to
  `cdk-bff-subscriptions`, below).

### The web client (confidential, owned by `cdk-bff-subscriptions`)

- **Who uses it:** `lambda-auth` in `cdk-bff-subscriptions`, behind the web entry of the platform API (the web HTTP API, reached through the Amplify proxy), never the browser and never the Next.js app. The web app only proxies `/api/<*>` to the BFF through an Amplify Hosting rewrite rule, behind `webApi.enabled`, on in both environments since AVL-5 ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)). The client is created in `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_data_stack.py`, with its managed-login branding (`CfnManagedLoginBranding`, settings in `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/managed_login_settings.json`).
- **Client type:** confidential — it has a **client secret**, kept in the Secrets Manager secret `avila-labs/<env-slug>/cdk-bff-subscriptions/cognito/client-secret` owned by `cdk-bff-subscriptions` (decided 2026-10-18: CloudFormation cannot create an SSM `SecureString`, and a secret a stack generates goes to Secrets Manager — [`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md)) and read at runtime by `lambda-auth` and the session authorizer; the code exchange sends `client_id`, the secret and the PKCE `code_verifier`. Only the Authorization Code grant is enabled; every direct-credential flow (SRP, user-password, admin-password, custom) is disabled.
- **Scopes:** `openid` and `email` in code (AVL-5); `profile` is not requested. Identity provider: the Cognito user directory only (no social or SAML providers today).
- **Redirects:** callback `https://app.<zone>/api/auth/callback` — the subscriptions host, whose `/api/*` proxy delivers it to `lambda-auth`; logout returns to the landing URL `https://<zone>`. Both are derived from the platform's `dns/zone-name` since AVL-13, so the BFF reads no web parameter. Since AVL-44 the **development** client also registers `https://localhost:3001/api/auth/callback` and the logout URL `http://localhost:3000`, so a local web (`pnpm dev:remote` in `web-subscriptions`) can sign in against the dev pool; `lambda-auth` picks the URL whose host name matches the request's `X-Forwarded-Host`, sends the same `redirect_uri` to `/oauth2/token`, and the production client registers no `localhost` URL ([`repos/cdk-bff-subscriptions/CONTEXT.md`](../repos/cdk-bff-subscriptions/CONTEXT.md)).
- **What the browser gets:** an opaque, httpOnly `__Host-avl-session=<id>` cookie on `app.<zone>` (and, during the redirect only, the sealed `__Host-avl-login` cookie that carries the PKCE verifier and `state`); the DynamoDB `sessions` table of `cdk-bff-subscriptions` keeps the `identityId` the `sub` resolved to (the BFF's own `identities` table since AVL-16), the identity's derived `personId` (present from the first login), and the **refresh token** (encrypted) — the ID and access tokens are read once and discarded (ADR-003, amended 2026-09-28). The session authorizer turns the cookie back into a user context on every `/v1/*` call — and it is the authorizer, not Cognito, that **resolves the organization** named by the request's `X-Org` against memberships ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)).
- **Where the pool comes from:** the client imports the User Pool by ID read from SSM `/avila-labs/<env-slug>/cdk-platform-infra/cognito/user-pool-id`, and `lambda-auth` reaches managed login through the domain parameter — `/avila-labs/<env-slug>/cdk-platform-infra/cognito/domain` (fixed by the author on 2026-10-08, closing the open item of [ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md); the earlier `cognito/hosted-ui-domain` is dropped) — both published by `cdk-platform-infra` since 2026-10-12 ([`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md)).
- **Token lifetimes:** the confidential client keeps access and ID tokens at 1 hour and refresh tokens at 30 days, with token revocation and `preventUserExistenceErrors` on (AVL-5). The session's 30-day absolute lifetime matches the refresh token's ([`data-models/session.md`](../data-models/session.md)).

### What the code does today

Verified against `web-subscriptions` at its base commit `fe564da` and unchanged at HEAD `feab636` (2026-10-12): the repository owns **no Cognito resource** — `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts` asserts no `AWS::Cognito::UserPool`, no `AWS::Cognito::UserPoolClient` and no `COGNITO_` string in the template; the earlier public-client construct is deleted. Until the AVL-4 rebuild, `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` added the `/api/<*>` → `<BFF url>/<*>` rewrite (status `200`) and a `WEB_API_URL` branch variable only when `webApi.enabled` was on (off in both environments); the rebuilt stack has neither, and they return reading `/avila-labs/<env-slug>/cdk-bff-subscriptions/api-url` once `cdk-bff-subscriptions` publishes it. The landing already sends Sign in / Sign up to `/api/auth/login` (and `?screen=signup`) on the subscriptions origin (AVL-3); `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/config/env.ts` declares `WEB_API_URL` optional until the BFF exists, and no `COGNITO_*` variable remains. The session middleware is not written yet. `cdk-bff-subscriptions` — where the confidential client, `lambda-auth` and the sessions table go — is registered in [`repos.md`](../repos.md) but has no code; the authorizer of the public entry — for the mobile app, deferred — belongs to a repository not yet named.

## Endpoints Used

OAuth 2.0 / OIDC endpoints of the managed-login domain (`https://auth.<zone>`, or the default `https://<prefix>.auth.eu-west-1.amazoncognito.com` until the custom domain exists). Rate limits: not recorded.

| Endpoint                 | Method | Purpose                                                                                                                                                                                                                              | Rate Limits  |
| ------------------------ | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------ |
| `/oauth2/authorize`      | GET    | Browser redirect that starts sign-in; carries `client_id`, `redirect_uri`, `scope`, `state`, PKCE `code_challenge`                                                                                                                   | not recorded |
| `/oauth2/token`          | POST   | Exchange the authorisation code plus `code_verifier` (and the client secret for the web client) for tokens; refresh tokens                                                                                                           | not recorded |
| `/logout`                | GET    | End the Cognito session and redirect to the registered logout URI                                                                                                                                                                    | not recorded |
| `/.well-known/jwks.json` | GET    | Signing keys to validate tokens — used by `lambda-auth` to verify the ID token at the callback and on `POST /auth/refresh`, and by the session authorizer on each hourly revalidation (AVL-17); later by the public API's authorizer | not recorded |

Authoritative contract: Amazon Cognito's user-pool OIDC endpoints documentation (referenced, not copied).

**Target, agreed on 2026-12-11** ([ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md)): the organizations module will also call the user-pool
administrative API when it invites someone (how it reaches the `auth` code without a shared library is
ADR-023 open item 6, since 2026-12-13) — find the user by email,
create it with the email verified and no message (`AdminCreateUser` with the message suppressed), and
resend the invitation with a new temporary password when it is sent. A custom-message trigger builds that
invitation with our link, the language, the organization and the inviter, received as client metadata.
The trigger is deployed in `cdk-platform-infra`, beside the user pool (decided 2026-12-13); the quotas of
user creation are an open item of ADR-023.

## Data Mapping

Cognito is an identity source, not a data source; the only mapping is from token claims to the platform's notion of a user — the **user context** both authorizers build.

| External Entity                                          | Our Entity                                                                                                                               | Mapping Notes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| -------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ID token claims `sub`, `email`, `email_verified`, `name` | the identity (`cdk-bff-subscriptions`' `identities` table); `User` in `${AVILA_REPOS_ROOT}/web-subscriptions/packages/types/src/user.ts` | **Built (AVL-16, AVL-17):** `sub` → `identityId` through the BFF's `identities` table (`cognito#<poolId>#<sub>`); the `sub` is never a domain key. `email` and `email_verified` are copied onto the identity row at every login and revalidation, so `GET /v1/identities/me` never calls Cognito's admin API (only the boolean `true` counts as verified). A login creates no person: the person is created later by the human (`POST /v1/people`) at the `personId` the identity already carries, with no link afterwards (AVL-21). The email pre-fills that form; nothing profile-related is stored in the session or in Cognito attributes. **Decided, not built:** the verified `email` is what an invitation is matched against, and the organization is **not** a Cognito claim: it is named per request and resolved by the authorizers against memberships ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)). The `@repo/types` package is not consumed by any app yet. |

## Sync Strategy

Not applicable. No user data is synchronised from Cognito into a platform store; identity is asserted per request — through the server-side session for the web, through a Bearer token on the public entry (mobile app, deferred). If a profile store is added later, the mapping above is where it starts.

## Known Limitations

- **One Cognito user per person; a second provider is linked on request.** A person's second way of signing in (Google or Apple; email and phone are aliases of the user itself and need no linking) is linked to their existing Cognito user with `AdminLinkProviderForUser`, only when the signed-in person asks for it, so that every provider yields the same `sub` and Cognito's `identities` attribute lists the linked providers ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md), decision 8). Never automatic, never by email match. The on-request sequence (let Cognito create the federated user, delete it, link) must be verified on a real pool before a second provider is offered — Cognito documents linking from the `PreSignUp` trigger, with a known first-sign-in quirk.
- **Custom domain prerequisites.** `auth.<zone>` requires an ACM certificate in `us-east-1` (Cognito serves managed login through CloudFront) even though the pool lives in `eu-west-1` — the platform's wildcard certificate, passed across regions — and the **parent** domain (`dev.chocala.cloud` / `chocala.cloud`) must already resolve with an A record, created by the landing app's Amplify domain association in `web-subscriptions`. Both were in place, and the custom domain is on in both environments since 2026-10-12 ([`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md)).
- **Switching domains.** `cognito/domain` publishes the custom domain when it is on, the prefix domain otherwise, and the prefix domain always stays; because consumers read the parameter at deploy time, a switch requires redeploying them.
- **Minimum TLS 1.2** on the managed-login domain, and no application sets cookies on the `auth` subdomain (the web's cookie lives on `app.<zone>`).
- **The client secret is a credential to protect** (a Secrets Manager secret readable only by the roles of `lambda-auth` and the session authorizer). The earlier public-web-client risk is closed by the decision and its construct is already removed from the web code (since the base commit `fe564da`); the confidential client exists in `cdk-bff-subscriptions` since AVL-5 — [`risks/cognito-public-client.md`](../risks/cognito-public-client.md).
- **Undecided:** the session standard (30 d absolute, 7 d idle, hourly revalidation, logout) is drafted for acceptance in ADR-003; the user context and the organization resolution are fixed in ADR-012 (`proposed`), whose open items include the role vocabulary; the code carries the 1 h / 1 h / 30 d token validities over to the confidential client.
- **Managed-login branding** is configured per client by its consumer, as the platform's spec says: since AVL-5 `cdk-bff-subscriptions` sets the web client's branding from a settings file in its repository.
- **The development pool's email reaches verified addresses only.** Both pools send through SES since AVL-26, and development's SES account is still in the sandbox, so a sign-up or recovery email to an unverified address is not delivered there ([`risks/cognito-default-email-limit.md`](../risks/cognito-default-email-limit.md)).
- **Phone is a sign-in alias without SMS.** The pool accepts a phone number as an alias, but has no SMS role, so a phone number cannot be verified by SMS; whether phone sign-in is intended is not recorded.
- **The pool was recreated on 2026-11-08** (AVL-5): renaming its construct to `ChocalaWebUserPool` made CloudFormation create a new pool and orphan the old one (`RETAIN`), changing `cognito/user-pool-id`, `user-pool-arn` and `issuer-url` and replacing both domains. Nothing in code migrated users; identities created against the old pool's `sub`s would not match the new pool (their key includes the pool ID).

## Related Decisions

- [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md): web sign-in through a BFF — managed login completed by `lambda-auth` with a confidential client, session in DynamoDB, `__Host-avl-session` cookie.
- [ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md): the User Pool and `auth.<zone>` are owned by platform infrastructure and reached through SSM; each consumer owns its client.
- [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md): the two API entries and authorizers that consume Cognito's tokens.
