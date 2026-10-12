---
type: infrastructure
scope: system-wide
section_path: arc42/§7-deployment
last_updated: 2026-10-12
status: needs-review
tags:
  [
    infrastructure,
    amplify-hosting,
    nextjs,
    ssr,
    custom-domains,
    chocala-cloud,
    basic-auth,
    pnpm,
    monorepo,
    secrets-manager,
  ]
related_docs:
  [
    infrastructure/README.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
    decisions/ADR-005-prod-releases-via-deploy-prod-branch.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-010-waf-per-entry.md,
    decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md,
    infrastructure/aws-accounts-and-environments.md,
    infrastructure/ci-cd-github-actions.md,
    infrastructure/dns-hosted-zones.md,
    integrations/amazon-cognito.md,
    patterns/cross-repo-infrastructure-contracts.md,
    architecture/system-landscape.md,
    risks/amplify-domain-behaviour-unverified.md,
    risks/amplify-proxy-cookie-passthrough-unverified.md,
    risks/aws-pipeline-never-executed.md,
    risks/next-version-pinned-by-amplify.md,
  ]
---

# Infrastructure: Frontend hosting on AWS Amplify Hosting

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24, updated 2026-09-27 (HEAD `e0b3dd3`); SSM names updated on 2026-10-08 to the producer-repository scheme the author decided that day — the code at HEAD `e0b3dd3`, the deployed parameters and the hand-made dev basic-auth parameters still carry the earlier names until `web-subscriptions` merges its branch `refactor/AVL-2-ssm-paths-by-repo` and the new parameters exist; the platform's WAF cost toggles added on 2026-10-12; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.

## Summary

The two Next.js frontends — `landing` and `subscriptions` — are hosted on **AWS Amplify Hosting** with server-side rendering, as **four Amplify apps**: each frontend once per AWS account. Amplify connects to the GitHub repository, builds each app from the monorepo on its own branch, and serves it behind Amplify's CDN; in dev it builds on every push to `main`, in prod only when the release workflow asks. **As of 2026-09-27 all four apps are deployed** (verified from the Amplify API of both accounts): dev on every merge, prod from the tags `v0.1.0` and `v0.1.1`, both **on their custom domains** under `chocala.cloud` / `dev.chocala.cloud`, and dev behind Amplify **basic auth**. Two things remain modelled behind flags that are off until their producers publish: the `/api/*` reverse proxy to the web entry of `bff-web`, and the association of the platform's WAF web ACL. This document is the deployment view of that hosting (arc42 §7); the build conventions inside the repository are `repos/web-subscriptions/CONTEXT.md`, and the CDK mechanism that creates the apps is `repos/web-subscriptions/patterns/cdk-web-stack.md`.

## Current State

- **Four apps, one stack per account.** `landing-dev` and `subscriptions-dev` in the dev account (branch `main`, auto-build **on**, stage `DEVELOPMENT`); `landing-prod` and `subscriptions-prod` in the prod account (branch `deploy-prod`, auto-build **off**, stage `PRODUCTION`). All use platform `WEB_COMPUTE` (SSR compute, not static hosting) and framework `Next.js - SSR`. Created by `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/constructs/amplify-next-app.ts`, assembled in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` as the stack `ChocalaWeb-<env>`.
- **Why `deploy-prod` for prod.** An Amplify `RELEASE` job always builds the latest commit of its branch and cannot target an arbitrary commit, so prod tracks a branch that only the release workflow moves — force-pushed to the tagged commit right before the job starts ([ADR-005](../decisions/ADR-005-prod-releases-via-deploy-prod-branch.md)). The name has no slash because the branch name becomes the subdomain of Amplify's default URL.
- **Monorepo build spec.** `${AVILA_REPOS_ROOT}/web-subscriptions/amplify.yml` declares one application block per frontend, selected by the `AMPLIFY_MONOREPO_APP_ROOT` variable each app carries (mandatory when the app is created by CloudFormation). Each block installs Node from `.node-version` through `nvm`, enables pnpm through corepack (the version pinned in the root `package.json`), runs `pnpm install --frozen-lockfile`, then builds only that app through Turborepo, publishes `.next`, and caches `node_modules` and `.next/cache`. **The hoisted pnpm layout is forced for the whole build** through the build environment variable `pnpm_config_node_linker: hoisted`: Amplify packages the SSR runtime from the root `node_modules`, so `next` must be hoisted there; pnpm 12 ignores `node-linker` in `.npmrc`, and a flag on `pnpm install` alone is undone by the next `pnpm turbo`, which silently reinstalls isolated — the cause of the first failed builds (commits `a2ae047`, `7dc28de`). The committed root `${AVILA_REPOS_ROOT}/web-subscriptions/.npmrc` (`node-linker=hoisted`) exists only because Amplify's documentation requires it to detect the layout; local installs stay isolated.
- **DEV behind basic auth.** Behind `basicAuth.enabled` (`true` in dev, `false` in prod), both dev branches carry an Amplify `BasicAuthConfig` whose username and password are read at deploy time from the plain `String` parameters `/avila-labs/dev/web-subscriptions/basic-auth/username` and `/avila-labs/dev/web-subscriptions/basic-auth/password`, created by hand before the first deploy. They are not `SecureString`: `AWS::Amplify::Branch` does not accept that reference, and Amplify returns the credentials through its own API to anyone who can read the app — a recorded exception ([`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md)). A template test asserts basic auth on every dev branch and on no prod branch. Basic auth is dev's only access control: the WAF carries no dev IP allowlist ([ADR-010](../decisions/ADR-010-waf-per-entry.md), revised 2026-10-12).
- **Runtime environment variables in SSR.** Amplify variables are visible at build time but not to the Next.js server at runtime by default, so the build step appends every variable matching `NEXT_PUBLIC_*`, `APP_*`, `COOKIE_*` or `WEB_API_*` to the app's `.env.production` before building. A variable outside that filter is silently absent at runtime. The variables themselves are set on the Amplify **branch** by the CDK stack: `NEXT_PUBLIC_SUBSCRIPTIONS_URL` on landing; `NEXT_PUBLIC_LANDING_URL`, `COOKIE_PREFIX` and — once the web API flag is on — `WEB_API_URL` on subscriptions. There is no `COGNITO_*` variable: the web owns no Cognito resource (a template test asserts it). No secret is ever an Amplify variable.
- **`/api/*` reverse proxy to `bff-web` (modelled, disabled).** Behind `webApi.enabled` (`false` in both environments), the subscriptions app gets one Amplify custom rule `/api/<*>` → `<web API URL>/<*>` with status `200` — an Amplify Hosting rewrite, not a Next.js one — where the URL is read at deploy time from SSM `/avila-labs/<env>/bff-web/api-url`, and the same URL reaches the SSR code as `WEB_API_URL`. The browser therefore calls `/api/…` on `app.<zone>` only (no CORS; the `__Host-avl-session` cookie never leaves that origin) and Amplify forwards to the web HTTP API of `bff-web` on its `execute-api` URL, with no CloudFront in between. Landing gets no rule in code yet; the target gives it one for anonymous reads ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)). **Unverified:** that this rewrite, on an SSR app, forwards `Cookie`, returns `Set-Cookie` to the browser, passes `X-Forwarded-For` and forwards the `x-amzn-waf-origin-verify` header the Amplify WAF inserts — AWS does not document it, and the author's own notes call it the one undocumented point of the design. It must be proven with an echo endpoint on `subscriptions-dev` before the flag is enabled anywhere; the recorded fallback is "variant A′" (a web gateway on `api.app.<zone>`, a `__Secure-` cookie with `Domain=app.<zone>`, CORS for that single origin) — [`risks/amplify-proxy-cookie-passthrough-unverified.md`](../risks/amplify-proxy-cookie-passthrough-unverified.md). The Amplify web ACL **inserts** that origin header; no WAF validates it — AWS WAF cannot be attached to an HTTP API, so the authorizers in `bff-web` validate it ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md), [ADR-010](../decisions/ADR-010-waf-per-entry.md)). Proxy responses go through Amplify's own CloudFront cache, which keeps them only when the API sends `Cache-Control`; session routes answer `private, no-store`, and the subscriptions app keeps the `AMPLIFY_MANAGED` cache type (cookies in the key).
- **WAF association (modelled, disabled).** Behind `waf.enabled` (`false` in both environments), a second stack `ChocalaWebWaf-<env>` in **`us-east-1`** — Amplify only accepts CloudFront-scope web ACLs, which live there — associates the platform-owned web ACL (ARN read from SSM `/avila-labs/<env>/cdk-platform-infra/waf/amplify-web-acl-arn`) with **both** Amplify apps. The ACL and its rules belong to `cdk-platform-infra`, which has not created them yet ([ADR-010](../decisions/ADR-010-waf-per-entry.md)). Since 2026-10-12 it creates them, and publishes their ARN, only while its own `waf.enabled` is on: a cost toggle, off in both environments until needed. The platform switches it on before the web's flag and off after it. Enabling the web's flag also requires a CDK bootstrap in `us-east-1`.
- **GitHub connection.** Amplify reads the repository through the **Amplify GitHub App** installed on the `avila-labs-dev` organisation for `eu-west-1`, limited to this repository, plus a classic GitHub personal access token with scopes **`admin:repo_hook` and `repo`** — the repository is private; without `repo` Amplify gets a 404 — that Amplify uses to set up the connection. The token is stored per account in Secrets Manager as `avila-labs/<env>/web-subscriptions/github/amplify-access-token` and reaches the template only as a CloudFormation dynamic reference; a unit test asserts the value never appears in the synthesised template. Two more GitHub-side facts learned on the first deploy: the organisation must **allow deploy keys** (Amplify adds a read-only deploy key to the repository when it creates each app), and **creating a branch from CloudFormation starts no build** — after the first `cdk deploy` of an environment, push to the tracked branch or start a `RELEASE` job per app by hand (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`).
- **Default URLs.** With custom domains off (only in tests now), each app answers at `https://<branch>.<appId>.amplifyapp.com`, and every derived value — `NEXT_PUBLIC_*` URLs, the SSM `.../url` parameters — uses that hostname.
- **Custom domains (on in both environments).** Controlled by `domain.enabled` per environment in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts`, **`true` in both** since the hosted zones exist ([`infrastructure/dns-hosted-zones.md`](../infrastructure/dns-hosted-zones.md)). The stack creates one `AWS::Amplify::Domain` per app **without `CertificateSettings`** — the certificate is left to Amplify's default managed behaviour; the explicit `AMPLIFY_MANAGED` setting of the base commit was dropped on the first domain deploy (commit `981e6fb`) — and every derived URL uses the custom hostname:

  | App                              | DEV (zone `dev.chocala.cloud`)   | PROD (zone `chocala.cloud`)                      |
  | -------------------------------- | -------------------------------- | ------------------------------------------------ |
  | landing                          | `https://dev.chocala.cloud`      | `https://chocala.cloud`; `www` → 301 to the apex |
  | subscriptions                    | `https://app.dev.chocala.cloud`  | `https://app.chocala.cloud`                      |
  | Cognito managed login (platform) | `https://auth.dev.chocala.cloud` | `https://auth.chocala.cloud` — _target_          |

  Landing takes the zone apex and subscriptions its own `app.` hostname because one domain association belongs to one Amplify app. The hosted zones were created by hand and are imported by `cdk-platform-infra` ([ADR-011](../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)); Amplify finds the zone by name in the same account and writes the records and the certificate-validation records itself.

- **Rollout order across repositories, what is done and what remains.** Cognito requires the parent of `auth.<zone>` to resolve with an A record, and that record is created by landing's domain association here. Done: (1) the zones exist and `cdk-platform-infra` has deployed the delegation and the DNS parameters; (2) `web-subscriptions` is deployed with `domain.enabled: true`, so the apex A records exist in both zones. Remaining: (3) `cdk-platform-infra` creates the User Pool, the ACM wildcard certificate in `us-east-1` and the `auth.<zone>` custom domain; (4) `bff-web` points `lambda-auth` at `auth.<zone>`. The web API and WAF flags have their own, simpler precondition: the parameter each reads must exist — for the WAF flag, that means `cdk-platform-infra`'s `waf.enabled` is on. The web entry's origin secret `avila-labs/<env>/cdk-platform-infra/waf/origin-verify` exists in every environment with its `eu-west-1` replica, whatever the toggles say. The origin-verify mode then moves `off` → `insert` (when the web associates the ACL) → `enforce`, so `bff-web`'s authorizers require the header only once the ACL inserts it; disabling runs in reverse ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md), [ADR-010](../decisions/ADR-010-waf-per-entry.md)).
- **Amplify Hosting limits that shape the code.** Supported Next.js majors stop at 15, which is why the apps pin Next 15.5 and TypeScript 6 ([`risks/next-version-pinned-by-amplify.md`](../risks/next-version-pinned-by-amplify.md)); Edge API routes, on-demand ISR, Next.js streaming and `unstable_after` are unsupported; optimised images are capped at 4.3 MB.
- **Deployed — verified on 2026-09-27 from the Amplify API, Route 53 and public HTTPS.** Four `WEB_COMPUTE` apps: `landing-dev` and `subscriptions-dev` with branch `main` (auto-build on, stage `DEVELOPMENT`, basic auth on), `landing-prod` and `subscriptions-prod` with branch `deploy-prod` (auto-build off, stage `PRODUCTION`, no basic auth). Domain associations `AVAILABLE` with certificate type `AMPLIFY_MANAGED` on all four; prod landing also serves the `www` sub-domain and carries the single `301` rule to the apex; no other custom rule exists (the `/api/*` proxy is off). Job history: dev `main` builds 7–9 `SUCCEED` (the last for commit `e0b3dd3`); prod `deploy-prod` jobs 1 and 2 `SUCCEED` on each app — the two releases. Over HTTPS: `chocala.cloud` and `app.chocala.cloud` answer `200`, `www.chocala.cloud` redirects `301` to the apex, `dev.chocala.cloud` and `app.dev.chocala.cloud` answer `401` (basic auth). The pipeline and domain risks are mitigated on this evidence ([`risks/aws-pipeline-never-executed.md`](../risks/aws-pipeline-never-executed.md), [`risks/amplify-domain-behaviour-unverified.md`](../risks/amplify-domain-behaviour-unverified.md)); who ran what is in [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md). Every other statement here is verified against the synthesised template and its unit tests.
- **Landed, and still target.** The base commit (`fe564da`) already applies the definitive views on the infrastructure side: the `/api/*` proxy rule and the WAF association above exist in code behind their flags, and the **Cognito app client is gone** — the former `WebAuthClient` construct and the `/avila-labs/<env>/web/cognito/client-id` parameter were removed, because the login is completed by `lambda-auth` in `bff-web` with a confidential client ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md)). The six commits to HEAD `e0b3dd3` are the first-deploy fixes described above (hoisting, basic auth, domains on, certificate settings, stack and workflow renames). Still target, not in code: the **session middleware** in the subscriptions app that redirects to `/api/auth/login` when there is no `__Host-avl-session` cookie. One difference from the views to confirm: the code associates the web ACL with **both** apps, while the views describe it on the subscriptions app ([ADR-010](../decisions/ADR-010-waf-per-entry.md)).

## Configuration

| Concern                                   | Where it is decided                                                                                                        |
| ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| Branch, auto-build, stage per environment | `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts`                                                   |
| Domain flag, zone, `app.` prefix, `www`   | same file, `domain` block                                                                                                  |
| Web API proxy flag and URL parameter      | same file, `webApi` block — reads SSM `/avila-labs/<env>/bff-web/api-url`                                                  |
| WAF flag and web ACL parameter            | same file, `waf` block — reads SSM `/avila-labs/<env>/cdk-platform-infra/waf/amplify-web-acl-arn` (WAF stack, `us-east-1`) |
| Basic-auth flag and credential parameters | same file, `basicAuth` block — reads SSM `/avila-labs/<env>/web-subscriptions/basic-auth/username` and `…/password`        |
| Build commands, env filter, artefacts     | `${AVILA_REPOS_ROOT}/web-subscriptions/amplify.yml`; hoisting in `${AVILA_REPOS_ROOT}/web-subscriptions/.npmrc`            |
| Node and pnpm versions                    | `${AVILA_REPOS_ROOT}/web-subscriptions/.node-version` and the root `package.json` `packageManager` field                   |
| GitHub token                              | Secrets Manager `avila-labs/<env>/web-subscriptions/github/amplify-access-token` in each account                           |
| Published outputs                         | SSM `/avila-labs/<env>/web-subscriptions/<app>/amplify-app-id` and `/avila-labs/<env>/web-subscriptions/<app>/url`         |

## Constraints

- A frontend is one Amplify app per account; a new frontend adds an application block to `amplify.yml`, an `AmplifyNextApp` in the stack, its SSM outputs and a template test.
- Prod apps never auto-build; they build only from a `RELEASE` job started by the release workflow against `deploy-prod`.
- Any runtime variable an SSR page needs must match the `amplify.yml` filter prefixes, be declared in the app's `createEnv()` schema, and be set by the CDK stack — three places, or it is not there.
- No secrets in Amplify environment variables; a server-side secret is an SSM `SecureString` parameter read at runtime through an Amplify SSR compute role ([`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md)). The GitHub token in Secrets Manager and the DEV basic-auth `String` parameters are the recorded exceptions.
- The `/api/*` proxy flag is not enabled in any environment until the echo test above has passed.
- Keep Next.js within the major Amplify Hosting supports; check the support matrix before upgrading.
- The web API and WAF flags are enabled only after their SSM parameter exists (and, for WAF, after a `us-east-1` bootstrap and with the platform's `waf.enabled` on; the web's WAF flag goes off before the platform's); custom domains stay on — turning the flag off in a deployed environment would delete the domain associations.
- Basic auth stays off in prod; prod is public.
- The web stack owns no Cognito resource and no web ACL; it proxies to `bff-web` and associates the platform's ACL.

## Current vs Target

**Resolved on 2026-09-24:** CloudFront does **not** front Amplify. The frontends keep their Amplify domain associations with Amplify-managed certificates at the zone apex and `app.<zone>`, and Amplify's native WAF protects them; since ADR-007's revision of 2026-09-29, a CloudFront + WAF distribution exists only in front of the mobile app's public entry `api.<zone>`, and the `/api/*` proxy targets the web HTTP API directly — see [`architecture/system-landscape.md`](../architecture/system-landscape.md) and [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md). The `NEXT_PUBLIC_*` URLs and the published SSM URLs therefore keep deriving from the Amplify hostnames, and `bff-web` reads the published subscriptions URL for its Cognito callback and logout URLs. The proxy mechanism is settled by the code: an **Amplify Hosting rewrite rule**, not a Next.js rewrite. What landed and what is still target is listed under _Current State_ above.

Observed on 2026-09-27 from both accounts: all four domain associations are `AVAILABLE` with Amplify-managed certificates, the apex and `app.` alias records and the ACM validation CNAMEs sit in the same-account hosted zones, and every host resolves and answers — so Amplify does configure DNS and the certificate from a CloudFormation-created association in a same-account zone, and dev and prod domains in different accounts did not trigger a cross-account verification ([`risks/amplify-domain-behaviour-unverified.md`](../risks/amplify-domain-behaviour-unverified.md), resolved). Still unverified: that the reverse-proxy rewrite carries cookies and the client IP on an SSR app ([`risks/amplify-proxy-cookie-passthrough-unverified.md`](../risks/amplify-proxy-cookie-passthrough-unverified.md)).

## Related Decisions

- [ADR-004](../decisions/ADR-004-host-frontends-on-amplify-hosting.md): host the frontends on Amplify Hosting with SSR, pinning Next.js to the supported major.
- [ADR-005](../decisions/ADR-005-prod-releases-via-deploy-prod-branch.md): prod tracks `deploy-prod`; dev auto-builds `main`.
- [ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md): app IDs and URLs are published to SSM; secrets are `SecureString` parameters, the GitHub token in Secrets Manager being the recorded exception.
- [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md): the BFF login — why the app client leaves this stack and the app gains a session middleware and the `/api/*` proxy.
- [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md): the `/api/*` proxy is the web API's only entry; CloudFront + WAF fronts only the mobile app's public entry, never Amplify.
- [ADR-010](../decisions/ADR-010-waf-per-entry.md): the rules Amplify's native WAF applies to `app.<zone>`.
- [ADR-011](../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md): the zones the domain associations write into were created by hand and are imported, never created, by code.
