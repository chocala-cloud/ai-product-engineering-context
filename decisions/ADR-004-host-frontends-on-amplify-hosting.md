---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-10-12
status: proposed
authors: []
tags:
  [
    amplify,
    hosting,
    nextjs,
    ssr,
    web-compute,
    monorepo,
    domains,
    basic-auth,
    frontend,
  ]
related_docs:
  [
    decisions/ADR-001-separate-aws-accounts-per-environment.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-005-prod-releases-via-deploy-prod-branch.md,
    decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md,
    infrastructure/frontend-hosting-amplify.md,
    architecture/system-landscape.md,
    repos/web-subscriptions/CONTEXT.md,
    repos/web-subscriptions/ARCHITECTURE.md,
    repos/web-subscriptions/patterns/cdk-web-stack.md,
    risks/next-version-pinned-by-amplify.md,
    risks/amplify-domain-behaviour-unverified.md,
    risks/aws-pipeline-never-executed.md,
  ]
---

# ADR-004: Host the Next.js frontends on AWS Amplify Hosting (SSR, `WEB_COMPUTE`), pinned to the Next.js major Amplify supports

**Status:** Proposed
**Date:** 2026-09-24
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-24 from the `web-subscriptions` code and the rationale its author recorded in the
> repository's local learning notes (git-ignored). A named human must own this record — verify every claim
> and fill **Authors** — before it is accepted (ADR-015).
>
> **Updated on 2026-10-12** from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`): the environment slug in names, the Amplify alpha L2 rebuild without the `/api/*` proxy, the moved tests and the release gates GitHub Free allows. AI-drafted; verify before relying on it (ADR-015).

## Overview

The two Next.js frontends — the public `landing` and the authenticated `subscriptions` app — are built and
served by **AWS Amplify Hosting** with server-side rendering (`WEB_COMPUTE`), one Amplify app per frontend
per AWS account. Amplify's support matrix sets the framework ceiling: Next.js is pinned to the **15.x** line
(and TypeScript to 6) until Amplify supports a newer major. Custom domains are on in both environments,
the certificate left to Amplify; the dev frontends sit behind Amplify basic auth.

## Motivation / Context

Two SSR applications live in one monorepo (`${AVILA_REPOS_ROOT}/web-subscriptions`) and need hosting that
builds from GitHub, runs the Next.js server, fronts it with a CDN and manages certificates — without a
team operating servers or writing a Lambda packaging pipeline. The notes record the intent as
"hosting, two environments, login, everything as code"; the business case for the two-app split (public
site plus authenticated area) is not recorded as a BDR.

The stack is implemented, its template assertions pass, and as of 2026-09-27 all four Amplify apps are
deployed and serving on their custom domains — verified from the Amplify API and over HTTPS
([`risks/aws-pipeline-never-executed.md`](../risks/aws-pipeline-never-executed.md), mitigated). The six commits
between the base and HEAD `e0b3dd3` are what the first real builds taught — points 3, 6, 9 and 10 below.

## Decision

1. **Amplify Hosting, `WEB_COMPUTE` platform, one app per frontend per account** — four apps in total
   (`chocala-web-landing-development`, `chocala-web-subscriptions-development`,
   `chocala-web-landing-production`, `chocala-web-subscriptions-production`), created in
   `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` with the **L2 constructs of
   `@aws-cdk/aws-amplify-alpha`**, pinned to the exact version that matches `aws-cdk-lib`
   (`2.270.0-alpha.0` with `2.270.0` on 2026-10-12) and upgraded together with it. The author confirmed
   the alpha as the decision on 2026-10-12 (AVL-4), replacing the L1 `CfnApp` + `CfnBranch` resources of
   the former `AmplifyNextApp` construct (Alternative D). Three workarounds come with it and are part of
   the decision: a custom `GitHubAppSourceCodeProvider` sends the token as `accessToken` (the alpha's
   GitHub provider only sends the legacy `oauthToken`); `Next.js - SSR` is set on the underlying
   `CfnBranch` through an escape hatch (the alpha has no `framework` property); PR previews are turned
   off explicitly (the alpha enables them by default).
2. **Monorepo build spec.** `${AVILA_REPOS_ROOT}/web-subscriptions/amplify.yml` declares one application
   block per app root; each Amplify app carries `AMPLIFY_MONOREPO_APP_ROOT` (mandatory when the app is created
   through CloudFormation) so Amplify picks the right block. The build installs Node from `.node-version`
   and pnpm through corepack, then runs `turbo build` filtered to the one app.
3. **pnpm hoisted linker in Amplify only, for the whole build.** Amplify packages the SSR runtime from
   the root `node_modules`, so `next` must be hoisted there. The layout is forced through the build
   environment variable `pnpm_config_node_linker: hoisted` in `amplify.yml`: pnpm 12 ignores
   `node-linker` in `.npmrc`, and a `--config.node-linker=hoisted` flag on `pnpm install` — the base
   commit's approach — is undone by the next `pnpm turbo`, which silently reinstalls isolated (the first
   failed builds; commits `a2ae047`, `7dc28de`). A root `.npmrc` with `node-linker=hoisted` is committed
   only because Amplify's documentation requires it to detect the layout. Locally the strict (symlinked)
   layout is kept so undeclared dependencies keep failing fast.
4. **SSR environment variables are written to `.env.production` before the build.** Amplify exposes its
   variables at build time only; the build spec appends the `NEXT_PUBLIC_*`, `APP_*`, `COOKIE_*` and
   `WEB_API_*` variables to the app's `.env.production` so the server sees them at runtime. Those variables
   are injected by CDK ([`repos/web-subscriptions/patterns/cdk-web-stack.md`](../repos/web-subscriptions/patterns/cdk-web-stack.md));
   **no secret is ever placed in an Amplify environment variable** — if the server needs one, the route is
   an SSR compute role reading an SSM `SecureString` parameter ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)).
5. **GitHub connection** through the AWS Amplify GitHub App installed on the organisation and limited to
   the repository, plus a classic token with scopes `admin:repo_hook` and `repo` (the repository is
   private) read from Secrets Manager as a dynamic reference
   ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)); the organisation must allow deploy
   keys, and a branch created by CloudFormation gets no build until one is started.
6. **Custom domains behind a per-environment flag, on in both.** With `domain.enabled` on, the stack
   creates one Amplify domain association per app, **without `CertificateSettings`** — the certificate is
   left to Amplify's managed default (the explicit setting of the base commit was dropped on the first
   domain deploy, commit `981e6fb`): `landing` at the zone apex (`dev.chocala.cloud` / `chocala.cloud`,
   plus `www` redirected `301` to the apex in prod) and `subscriptions` at `app.<zone>`. Every URL derived
   from the apps — `NEXT_PUBLIC_*`, the published SSM `url` parameters — switches with it. The flag is
   **on in both environments** since the hosted zones exist
   ([ADR-011](ADR-011-hosted-zones-created-by-hand-imported-by-id.md)); it was off until then so that a
   DNS or certificate delay could not block the whole stack.
7. **Next.js pinned to 15.5, TypeScript to 6.** Amplify Hosting documents support up to Next.js 15, so the
   apps were brought down from 16 to the 15 line that still receives patches; Next 15 loads `next.config.ts`
   through TypeScript's JavaScript API, which TypeScript 7 no longer offers — the notes record a failing
   build with TS 7 as the verification. Route protection therefore uses `middleware.ts` (the Next 15
   name), `outputFileTracingRoot` points at the monorepo root, and Turbopack is used in `dev` only.
8. **Known Amplify SSR limits accepted:** no Edge API routes, no on-demand ISR, no streaming, image
   optimisation output capped — features the apps must not rely on while hosted here.
9. **DEV frontends behind Amplify basic auth; PROD public.** Behind `basicAuth.enabled` (dev `true`, prod
   `false`), both dev branches get a `BasicAuthConfig` whose username and password are read at deploy
   time from two plain `String` parameters (`/avila-labs/development/web-subscriptions/basic-auth/username`, `…/password`),
   created by hand (commit `e8a814c`). Not `SecureString`: `AWS::Amplify::Branch` does not accept that
   reference, and Amplify returns the credentials through its own API to anyone who can read the app —
   a recorded exception to [ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md).
10. **Stack names carry the product, not the repository:** `ChocalaWeb-<env-slug>` and `ChocalaWebWaf-<env-slug>`
    (from `name: 'chocala-web'` in the configuration), selected everywhere as `ChocalaWeb*-<env-slug>`; the
    base commit's `WebSubscriptions*` names were replaced before the first deploy.

## Alternatives Considered

### Alternative A: Self-managed serverless Next.js (CloudFront + Lambda via OpenNext / SST, or containers)

- **Description:** Package the Next.js server ourselves and run it on Lambda or ECS behind CloudFront that
  we own.
- **Pros:** No framework-version ceiling; full control of the CDN, routing and runtime; fits a single
  CloudFront distribution fronting both the frontends and the API.
- **Cons:** A packaging and deployment pipeline to build and maintain; runtime upgrades are ours;
  considerably more infrastructure code before the first page is served.
- **Rejected for now:** Amplify gives build, CDN, certificates and SSR compute as a managed service.
  Note that the target architecture diagram places a CloudFront distribution in front of Amplify with
  `/api/*` routed to API Gateway — whether that distribution is ours or Amplify's, and how it coexists with
  Amplify domain associations, is **undecided** and belongs to the pending serverless-API ADR.

### Alternative B: Vercel

- **Description:** Host on the framework vendor's platform.
- **Pros:** First-class Next.js support on the newest version; zero configuration.
- **Cons:** A second cloud vendor, separate identity and billing, data outside the AWS accounts that hold
  everything else.
- **Rejected because:** _not recorded_ — the notes do not evaluate Vercel; the AWS-native choice follows
  from keeping identity, secrets and networking in the two AWS accounts.

### Alternative C: Static export (no SSR)

- **Description:** Build both apps as static sites (`WEB` platform) served purely from the CDN.
- **Pros:** Cheapest and simplest hosting; no server runtime or SSR variable handling.
- **Cons:** The authenticated app needs server-side token handling (httpOnly cookies, callback route),
  which a static export cannot provide.
- **Rejected because:** [ADR-003](ADR-003-authenticate-with-cognito-managed-login.md) requires server
  code in the subscriptions app.

### Alternative D: Amplify L1 constructs (`CfnApp`, `CfnBranch`, `CfnDomain`)

- **Description:** Build the Amplify resources from the stable CloudFormation-level constructs, wrapped in
  an in-repository `AmplifyNextApp` construct — what the stack did until AVL-4.
- **Pros:** Stable API with no version pinning against `aws-cdk-lib`; every CloudFormation property
  reachable without escape hatches.
- **Cons:** More hand-written code (lazy environment variables, custom rules, domain wiring) that the L2
  constructs provide.
- **Rejected on 2026-10-12** by the author in favour of the alpha L2 constructs; the reason beyond the
  code it removes is not recorded (see _Next Steps_).

## Consequences

### Positive

- Build, CDN, certificates and SSR compute are managed; the infrastructure for two frontends in two
  accounts is a few hundred lines of CDK.
- Preview and dev deployments are automatic on merge; prod is controlled
  ([ADR-005](ADR-005-prod-releases-via-deploy-prod-branch.md)).
- Domains, callbacks and published URLs are derived from one place and switch together.

### Negative

- `@aws-cdk/aws-amplify-alpha` carries no API stability guarantee: it is pinned to the exact version
  matching `aws-cdk-lib`, every CDK upgrade moves both together, and a breaking alpha change can force a
  rewrite of the stack; the three workarounds above must be re-checked on each upgrade.

- The Next.js and TypeScript majors are dictated by Amplify's support matrix
  ([`risks/next-version-pinned-by-amplify.md`](../risks/next-version-pinned-by-amplify.md)).
- Two behaviours could only be verified on the first real deploy — automatic DNS/certificate setup when
  the zone is in the same account, and Amplify's cross-account domain verification; both were observed
  on 2026-09-27 (four `AVAILABLE` associations with `AMPLIFY_MANAGED` certificates, records and
  validation CNAMEs in the same-account zones) and the risk is resolved
  ([`risks/amplify-domain-behaviour-unverified.md`](../risks/amplify-domain-behaviour-unverified.md)).
- Amplify's SSR feature limits constrain what the apps may use.
- A GitHub personal access token must exist in each account's Secrets Manager for Amplify to connect.
- The pnpm layout Amplify needs differs from the local one; a change in pnpm's handling of
  `node-linker` can break the build again without any code change.

### Constraints Introduced

- Every frontend of this platform is an Amplify app in `web-subscriptions`'s CDK, built with the
  `@aws-cdk/aws-amplify-alpha` L2 constructs pinned to the exact version matching `aws-cdk-lib` and
  upgraded together with it, one app per
  frontend per account named `chocala-web-<app>-<env-slug>`, `WEB_COMPUTE` platform, no PR previews, in a
  stack named `ChocalaWeb<Suffix>-<env-slug>`.
- The Next.js major follows Amplify Hosting's documented support; an upgrade beyond it is a decision, not a
  dependency bump.
- No secret is placed in an Amplify environment variable; server-side secrets go through an SSR compute
  role and an SSM `SecureString` parameter.
- `domain.enabled` is on in every environment whose hosted zone exists; turning it off in a deployed
  environment deletes the domain associations and is not done casually.
- Basic auth is on in dev and off in prod; its credentials are the recorded `String` exception.
- The Amplify build keeps the hoisted pnpm layout through `pnpm_config_node_linker`, never through a CLI
  flag alone.
- Runtime-needed variables are declared in the app's `createEnv()` schema **and** matched by the
  `amplify.yml` filter, or the SSR server will not see them.

## Testing

`${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts` asserts one `WEB_COMPUTE` app per frontend
with its monorepo root, the dynamic-reference token sent as `accessToken`, the `Next.js - SSR` branches
without PR previews, the branch variables (including `NEXT_PUBLIC_MOCK_MODE`), basic auth on every dev
branch and on no prod branch, the domain associations with the certificate left to Amplify, the `www`
redirect rule in prod, and — with the domain flag toggled off in the test — the fallback to the Amplify
default URLs. The CI job runs
`pnpm build` and `pnpm synth` on every pull request.

## Next Steps

- Revisit Alternative A's note on CloudFront ownership — settled by
  [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md): CloudFront fronts the API entries, not Amplify.
- Lift the Next.js pin when Amplify supports the next major.
- Before acceptance, the author writes down the reason for choosing the alpha over the L1 constructs
  (Alternative D); the decision itself was confirmed on 2026-10-12.

## References

- [`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md) — the deployment view, domains and first-rollout order.
- [`repos/web-subscriptions/ARCHITECTURE.md`](../repos/web-subscriptions/ARCHITECTURE.md) — the monorepo the build spec targets.
- AWS Amplify Hosting user guide — _Deploy Next.js apps_, _Monorepo configuration_, _SSR environment variables_, _Supported Next.js features_, _Custom domains_.
