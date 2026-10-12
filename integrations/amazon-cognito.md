---
type: integration
scope: system-wide
section_path: arc42/§3-context
last_updated: 2026-10-12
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
> Updated on 2026-10-12 from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`) and `cdk-platform-infra` AVL-2 plus its unmerged branch `feat/AVL-3-cognito-setup` (declared the standard by the author): environment-slug names, the Amplify alpha L2 rebuild without the `/api/*` proxy, the wildcard certificate, the GitHub Free release gates; deployed state read from both accounts that day. AI-drafted; verify before relying on it (ADR-015).

## Summary

Amazon Cognito is the platform's identity provider: a **User Pool** holds the subscribers, and Cognito's **managed login** (the hosted sign-in/sign-up UI, formerly "Hosted UI") at `auth.<zone>` renders every authentication screen, so no avila-labs component ever handles a password. The platform integrates with it as an OAuth 2.0 / OpenID Connect authorization server using the Authorization Code flow with PKCE, through a **confidential** app client for the web, used server-side by `lambda-auth` in `bff-web` so that tokens never reach the browser ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md)); the public API entry's JWT authorizer validates Cognito access tokens for any future client that presents one ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)) — no such client is documented yet. The User Pool, its custom domain and the SSM parameters that publish them are owned by `cdk-platform-infra` ([ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)). Nothing of this exists in AWS yet (2026-09-27): `cdk-platform-infra` has deployed only its DNS stack and plans the User Pool in its spec — `chocala-<env>`, `ESSENTIALS` plan, email sign-in, TOTP-only optional MFA, `RETAIN` with deletion protection, prefix domain `chocala-<env>` always, `auth.<zone>` behind a flag, publishing `cognito/user-pool-id`, `cognito/user-pool-arn`, `cognito/issuer-url` and `cognito/domain`; `web-subscriptions` removed the earlier design's public client from its code with its base commit (`fe564da`); and the confidential client is still to be created in `bff-web`, which is registered but has no code.

## Authentication

How subscribers authenticate **through** Cognito, and how each client authenticates **with** it.

### The web client (confidential, owned by `bff-web`)

- **Who uses it:** `lambda-auth` in `bff-web`, behind the web entry of the platform API (the web HTTP API, reached through the Amplify proxy), never the browser and never the Next.js app. The web app will only proxy `/api/<*>` to the BFF through an Amplify Hosting rewrite rule — written behind a `webApi.enabled` flag in the L1 stack, not yet rebuilt since AVL-4 ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)).
- **Client type:** confidential — it has a **client secret**, kept as an SSM `SecureString` parameter owned by `bff-web` (proposed name `/avila-labs/<env-slug>/bff-web/cognito-client-secret`, per the Parameter-Store rule decided on 2026-09-24 in [`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md)) and read at runtime by `lambda-auth`; the code exchange sends `client_id`, the secret and the PKCE `code_verifier`. Only the Authorization Code grant is enabled; every direct-credential flow (SRP, user-password, admin-password, custom) is disabled.
- **Scopes:** `openid`, `email`, `profile`. Identity provider: the Cognito user directory only (no social or SAML providers today).
- **Redirects:** callback `https://app.<zone>/api/auth/callback` — the subscriptions host, whose `/api/*` proxy delivers it to `lambda-auth`; logout returns to the landing URL. The web repository states that `bff-web` takes the subscriptions URL from the SSM parameter the web publishes (`/avila-labs/<env-slug>/web-subscriptions/chocala-web-subscriptions-<env-slug>/url`). Local development against the dev pool presumably keeps a `localhost` callback; which URLs `bff-web` registers is not yet in code.
- **What the browser gets:** an opaque, httpOnly `__Host-avl-session=<id>` cookie on `app.<zone>` (and, during the redirect only, the sealed `__Host-avl-login` cookie that carries the PKCE verifier and `state`); the DynamoDB `sessions` table of `bff-web` keeps the `identityId` the `sub` resolved to (`svc-identity`'s `identities` table), the `personId` once the person exists, and the **refresh token** (encrypted) — the ID and access tokens are read once and discarded (ADR-003, amended 2026-09-28). The session authorizer turns the cookie back into a user context on every `/v1/*` call — and it is the authorizer, not Cognito, that **resolves the organization** named by the request's `X-Org-Id` against memberships ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)).
- **Where the pool comes from:** the client imports the User Pool by ID read from SSM `/avila-labs/<env-slug>/cdk-platform-infra/cognito/user-pool-id`, and `lambda-auth` reaches managed login through the domain parameter — `/avila-labs/<env-slug>/cdk-platform-infra/cognito/domain` (fixed by the author on 2026-10-08, closing the open item of [ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md); the earlier `cognito/hosted-ui-domain` is dropped) — both to be published by `cdk-platform-infra` ([`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md)).
- **Token lifetimes:** the earlier client set access and ID tokens to 1 hour and refresh tokens to 30 days, with revocation and `preventUserExistenceErrors` on; whether the confidential client keeps those values is undecided (see _Known Limitations_).

### What the code does today

Verified against `web-subscriptions` at its base commit `fe564da` and unchanged at HEAD `feab636` (2026-10-12): the repository owns **no Cognito resource** — `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts` asserts no `AWS::Cognito::UserPool`, no `AWS::Cognito::UserPoolClient` and no `COGNITO_` string in the template; the earlier public-client construct is deleted. Until the AVL-4 rebuild, `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` added the `/api/<*>` → `<BFF url>/<*>` rewrite (status `200`) and a `WEB_API_URL` branch variable only when `webApi.enabled` was on (off in both environments); the rebuilt stack has neither, and they return reading `/avila-labs/<env-slug>/bff-web/api-url` once `bff-web` publishes it. The landing already sends Sign in / Sign up to `/api/auth/login` (and `?screen=signup`) on the subscriptions origin (AVL-3); `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/lib/config/env.ts` declares `WEB_API_URL` optional until the BFF exists, and no `COGNITO_*` variable remains. The session middleware is not written yet. `bff-web` — where the confidential client, `lambda-auth` and the sessions table go — is registered in [`repos.md`](../repos.md) but has no code; the authorizer of the public entry — for the mobile app, deferred — belongs to a repository not yet named.

## Endpoints Used

OAuth 2.0 / OIDC endpoints of the managed-login domain (`https://auth.<zone>`, or the default `https://<prefix>.auth.eu-west-1.amazoncognito.com` until the custom domain exists). Rate limits: not recorded.

| Endpoint                 | Method | Purpose                                                                                                                      | Rate Limits  |
| ------------------------ | ------ | ---------------------------------------------------------------------------------------------------------------------------- | ------------ |
| `/oauth2/authorize`      | GET    | Browser redirect that starts sign-in; carries `client_id`, `redirect_uri`, `scope`, `state`, PKCE `code_challenge`           | not recorded |
| `/oauth2/token`          | POST   | Exchange the authorisation code plus `code_verifier` (and the client secret for the web client) for tokens; refresh tokens   | not recorded |
| `/logout`                | GET    | End the Cognito session and redirect to the registered logout URI                                                            | not recorded |
| `/.well-known/jwks.json` | GET    | Signing keys to validate tokens — used by the JWT authorizer of the public API and by anything that verifies a Cognito token | not recorded |

Authoritative contract: Amazon Cognito's user-pool OIDC endpoints documentation (referenced, not copied).

## Data Mapping

Cognito is an identity source, not a data source; the only mapping is from token claims to the platform's notion of a user — the **user context** both authorizers build.

| External Entity                        | Our Entity                                                                   | Mapping Notes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| -------------------------------------- | ---------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| ID token claims `sub`, `email`, `name` | `User` in `${AVILA_REPOS_ROOT}/web-subscriptions/packages/types/src/user.ts` | **Decided (ADR-012), not implemented:** `sub` → `identityId` through `svc-identity`'s `identities` table (`cognito#<poolId>#<sub>`); the `sub` is never a domain key. A login creates no person: the person is created later by the human (`POST /v1/me`) and linked to the identity by `person.created`. `email` and `name` pre-fill that form; nothing profile-related is stored in the session or in Cognito attributes. The verified `email` claim is also what an invitation is matched against. The organization is **not** a Cognito claim: it is named per request and resolved by the authorizers against memberships into the context `{ userId, orgId, role, via }` ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)). The package is not consumed by any app yet. |

## Sync Strategy

Not applicable. No user data is synchronised from Cognito into a platform store; identity is asserted per request — through the server-side session for the web, through a Bearer token on the public entry (mobile app, deferred). If a profile store is added later, the mapping above is where it starts.

## Known Limitations

- **One Cognito user per person; a second provider is linked on request.** A person's second way of signing in (Google, Apple, a phone) is linked to their existing Cognito user with `AdminLinkProviderForUser`, only when the signed-in person asks for it, so that every provider yields the same `sub` and Cognito's `identities` attribute lists the linked providers ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md), decision 8). Never automatic, never by email match. The on-request sequence (let Cognito create the federated user, delete it, link) must be verified on a real pool before a second provider is offered — Cognito documents linking from the `PreSignUp` trigger, with a known first-sign-in quirk.
- **Custom domain prerequisites.** `auth.<zone>` requires an ACM certificate in `us-east-1` (Cognito serves managed login through CloudFront) even though the pool lives in `eu-west-1`, and the **parent** domain (`dev.chocala.cloud` / `chocala.cloud`) must already resolve with an A record. That A record is created by the landing app's Amplify domain association in `web-subscriptions`, which forces a first-rollout order between the two repositories — documented in [`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md).
- **Default domain until then.** Until the custom domain exists, clients must use the default `*.amazoncognito.com` managed-login domain; because consumers read the domain from SSM at deploy time, switching requires redeploying them after `cdk-platform-infra` updates the parameter.
- **Minimum TLS 1.2** on the managed-login domain, and no application sets cookies on the `auth` subdomain (the web's cookie lives on `app.<zone>`).
- **The client secret is a credential to protect** (an SSM `SecureString` parameter readable by `lambda-auth`'s role only). The earlier public-web-client risk is closed by the decision and its construct is already removed from the web code (since the base commit `fe564da`); it closes fully once the confidential client exists in `bff-web` — [`risks/cognito-public-client.md`](../risks/cognito-public-client.md).
- **Undecided:** the session standard (30 d absolute, 7 d idle, hourly revalidation, logout) is drafted for acceptance in ADR-003; the user context and the organization resolution are fixed in ADR-012 (`proposed`), whose open items include the role vocabulary; whether the 1 h / 1 h / 30 d token validities carry over to the new clients is still ADR-003's.
- **Managed-login branding** (logo, colours, custom CSS) is not decided or configured; the platform's spec keeps app clients and their branding with each consumer, not with the pool.
- **Default email quota.** The planned pool sends email through Cognito's default sender (about 50 a day) — enough for development; SES is a later phase.
- **No pool deployed** — confirmed on 2026-09-27: neither account has a User Pool, and `auth.<zone>` resolves in neither zone. Every statement above is verified against the author's views and spec and, where it still applies, the synthesised web template — not against a live pool. The apex A records the custom domain needs now exist (the frontends are on their domains), so step (3) of the rollout order in [`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md) is unblocked.

## Related Decisions

- [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md): web sign-in through a BFF — managed login completed by `lambda-auth` with a confidential client, session in DynamoDB, `__Host-avl-session` cookie.
- [ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md): the User Pool and `auth.<zone>` are owned by platform infrastructure and reached through SSM; each consumer owns its client.
- [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md): the two API entries and authorizers that consume Cognito's tokens.
