---
type: pattern
scope: repo:web-subscriptions
section_path: arc42/§8-crosscutting
last_updated: 2026-11-17
status: needs-review
tags:
  [
    web-subscriptions,
    cdk,
    cloudformation,
    amplify,
    waf,
    amplify-alpha,
    basic-auth,
    custom-domains,
    ssm,
    infrastructure-as-code,
    constructs,
  ]
related_docs:
  [
    repos/web-subscriptions/CONTEXT.md,
    repos/web-subscriptions/ARCHITECTURE.md,
    repos/web-subscriptions/patterns/env-validation-create-env.md,
    infrastructure/aws-accounts-and-environments.md,
    infrastructure/frontend-hosting-amplify.md,
    infrastructure/ci-cd-github-actions.md,
    infrastructure/dns-hosted-zones.md,
    integrations/amazon-cognito.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-001-separate-aws-accounts-per-environment.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
    decisions/ADR-010-waf-per-entry.md,
  ]
---

# Pattern: The `WebStack` and `WebWafStack` — how the CDK workspace builds the hosting stacks

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24 (base commit `fe564da`), updated
> 2026-09-27 (HEAD `e0b3dd3`); SSM names updated on 2026-10-08 to the producer-repository scheme the author decided that day; AI-drafted again from the merged code for AVL-2, AVL-3 and AVL-4 on 2026-10-12 (HEAD `feab636`: the Amplify alpha L2 rebuild and the environment slug), with the deployed stacks read from both accounts that day; awaiting a named human's curation (ADR-015). Verify every claim below
> before relying on it.

## Summary

The mechanism by which `${AVILA_REPOS_ROOT}/web-subscriptions/infra` turns one configuration object per
environment into the CloudFormation stacks that host both Next.js apps on Amplify. One `WebStack`
(`ChocalaWeb-<env-slug>`) is synthesised per AWS account from a single entry point; every
environment-specific value lives in one file; since AVL-4 (2026-10-12) the Amplify resources are the
**L2 constructs of `@aws-cdk/aws-amplify-alpha`**, with two small workarounds; three **flags** control
what else the stack does — custom domains (**on** in both environments), basic auth (**on** in dev
only) and the WAF association (**off** until `cdk-platform-infra` publishes the web ACL) — plus a
`mockMode` value that sets a build-time variable; a second, `us-east-1` `WebWafStack`
(`ChocalaWebWaf-<env-slug>`) appears only when the WAF flag is on. The `/api/*` reverse proxy to the web
API, which the L1 version had behind a `webApi` flag, was not rebuilt on the alpha at AVL-4; AVL-5
(`caf5fe8`) added it back as `registerWebApi()`, behind `webApi.enabled` — on in both environments since
`9d8a49e` — which reads `/avila-labs/<env-slug>/cdk-bff-subscriptions/api-url` into a `/api/<*>`
rewrite (status `200`) on the subscriptions app and its `WEB_API_URL` branch variable. The stack
publishes what other repositories need to SSM and reads what it needs from SSM. It owns **no Cognito
resource**: the web's sign-in is a backend-for-frontend in `cdk-bff-subscriptions`
([ADR-003](../../../decisions/ADR-003-authenticate-with-cognito-managed-login.md)). This document is the
**mechanism**; the resulting topology — accounts, environments, domains, release flow — is described in
[`infrastructure/`](../../../infrastructure/frontend-hosting-amplify.md).

## How It Works Here

**Entry point.** `${AVILA_REPOS_ROOT}/web-subscriptions/infra/bin/web.ts` iterates the `environments`
map and instantiates `WebStack` as `ChocalaWeb-<env-slug>` — the slug is `getEnvironmentSlug(env)`, the
lowercase of `DEVELOPMENT` / `PRODUCTION` — pinned to that environment's account and region
(`env: { account, region }`), with `terminationProtection` on for `PRODUCTION`. Pinning is what makes CDK
refuse to deploy a stack with credentials of the wrong account. When `waf.enabled` is true it also
instantiates `WebWafStack` as `ChocalaWebWaf-<env-slug>` in **`us-east-1`**, passing it both Amplify app
ARNs keyed by app name, with `crossRegionReferences` on in both stacks so the ARNs can cross the region
boundary. The CDK scripts and the workflows select stacks with the pattern `ChocalaWeb*-<env-slug>`
(`ChocalaWeb*-development`, `ChocalaWeb*-production`), so the WAF stack is included automatically once
enabled. Stack IDs have changed three times: `WebSubscriptions-<env>` in the base commit,
`ChocalaWeb-dev` / `ChocalaWeb-prod` from `a2ae047` until AVL-4, and the slug names since — the AVL-4
rename changed logical IDs too, so both environments were destroyed and recreated rather than updated
(done on 2026-10-12, read from both accounts that day). `${AVILA_REPOS_ROOT}/web-subscriptions/infra/cdk.json`
runs the app through `tsx` and enables the recommended feature flags.

**Single source of per-environment values.**
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` types `EnvironmentConfig` and
defines `DEVELOPMENT` and `PRODUCTION` (the `EnvironmentName`, also used as the Amplify branch stage and
the `Environment` tag): the app name `chocala-web` (the stack prefix and the `Project` tag), account and
region, the GitHub repository owner and name, the Secrets Manager name of the GitHub token
(`avila-labs/<env-slug>/web-subscriptions/github/amplify-access-token`), the Amplify branch to build
(`main` with auto-build for DEVELOPMENT; `deploy-prod` without auto-build for PRODUCTION) and its stage,
three flagged blocks — `domain` (`enabled: true` in both, zone `dev.chocala.cloud` / `chocala.cloud`,
subscriptions prefix `app`, `www` redirect in PRODUCTION only), `waf` (`enabled: false`, the SSM parameter
`/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn` that platform infrastructure will
publish) and `basicAuth` (`enabled: true` in DEVELOPMENT, `false` in PRODUCTION; the two plain `String`
parameters `/avila-labs/development/web-subscriptions/basic-auth/username` and `…/password`) — the cookie
prefix `avl-`, and `mockMode` (`false` in DEVELOPMENT, unset in PRODUCTION). Every SSM path and secret
name, read or published, carries the slug. Nothing else in the CDK workspace branches on the
environment.

**The Amplify app, on the alpha L2** (`createAmplifyApp()` in
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`) — one Amplify app per Next.js
workspace, named `chocala-web-<app>-<env-slug>`:

- `App` with `platform: WEB_COMPUTE` (SSR) and `AMPLIFY_MONOREPO_APP_ROOT` set explicitly (mandatory when
  the app is created through CloudFormation; it selects the block of `amplify.yml`). With `WEB_COMPUTE`
  the alpha also creates a service role and an SSR compute role per app.
- The source provider is a custom `GitHubAppSourceCodeProvider`
  (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/constructs/github-app-source-code-provider.ts`): the
  alpha's own GitHub provider only sends the legacy `oauthToken`, while Amplify's GitHub App flow needs
  `accessToken`. The token is `SecretValue.secretsManager(...)`, which renders as a
  `{{resolve:secretsmanager:…}}` **dynamic reference**: resolved by CloudFormation at deploy time, never in
  the template or in git.
- `addBranch()` for the configured branch with `autoBuild`, `stage` and **`pullRequestPreview: false`**
  (the alpha turns previews on by default). The alpha has no `framework` property, so `Next.js - SSR` is
  set on the underlying `CfnBranch` — an escape hatch. Basic auth, when enabled, is
  `BasicAuth.fromCredentials()` with both values read from SSM at deploy time.
- When `mockMode` is defined, the branch gets `NEXT_PUBLIC_MOCK_MODE` as a string.
- Domains (`registerDomain()`): `addDomain()` on the landing app for the zone apex (`mapRoot`) and, with
  `redirectWww`, `mapSubDomain(…, 'www')` plus a `301` custom rule from `www.<zone>` to the apex; on the
  subscriptions app `addDomain()` for `app.<zone>`. No certificate settings — the certificate is
  Amplify-managed.
- Each app's URL is the custom domain when one was added, else `https://<branch>.<defaultDomain>`.

**`WebWafStack`** (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-waf-stack.ts`) — the
WAF association. Amplify only accepts web ACLs with CloudFront scope, which live in `us-east-1`, so the
association is a separate stack in that region: it reads the platform-owned web ACL ARN from SSM and
creates one `AWS::WAFv2::WebACLAssociation` per Amplify app — **both** landing and subscriptions. It
creates no web ACL of its own; the ACL and its rules belong to `cdk-platform-infra`
([ADR-010](../../../decisions/ADR-010-waf-per-entry.md)). Enabling it requires a CDK bootstrap in
`us-east-1` as well as in `eu-west-1`.

**The `/api/*` reverse proxy — target, not in code since AVL-4.** The L1 version added, behind
`webApi.enabled` (off), one Amplify custom rule on the subscriptions app, `source: /api/<*>` →
`target: <web API URL>/<*>` with `status: 200` — an Amplify Hosting reverse-proxy rewrite — and exposed
the same URL to SSR code as `WEB_API_URL`. The rebuild dropped the flag, the rule and the variable; the
repository's `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md` records that they come back once
`cdk-bff-subscriptions` publishes `/avila-labs/<env-slug>/cdk-bff-subscriptions/api-url`. The design they implement is unchanged
([ADR-003](../../../decisions/ADR-003-authenticate-with-cognito-managed-login.md)).

**The stack** assembles the pieces in this order: two Amplify apps (`chocala-web-landing-<env-slug>` at
`${AVILA_REPOS_ROOT}/web-subscriptions/apps/landing`, `chocala-web-subscriptions-<env-slug>` at
`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions`); domains if `domain.enabled` (landing at the
zone apex, subscriptions at `app.<zone>`); the **branch environment variables** — landing:
`NEXT_PUBLIC_SUBSCRIPTIONS_URL`; subscriptions: `NEXT_PUBLIC_LANDING_URL` and `COOKIE_PREFIX`; both:
`NEXT_PUBLIC_MOCK_MODE` when `mockMode` is set; SSM `StringParameter`s publishing each app's Amplify app
ID and URL under the app's full name
(`/avila-labs/<env-slug>/web-subscriptions/chocala-web-<app>-<env-slug>/amplify-app-id` and `…/url` —
four parameters, e.g. `/avila-labs/production/web-subscriptions/chocala-web-landing-production/amplify-app-id`)
plus `CfnOutput`s; and tags `Project=chocala-web`, `Environment=DEVELOPMENT|PRODUCTION`,
`ManagedBy=cdk` on everything. No `COGNITO_*` variable and no Cognito resource: `cdk-bff-subscriptions` reads the
published subscriptions URL to configure its own Cognito client's callback and logout URLs.

**Why there is no circular dependency** although landing needs the subscriptions URL and vice versa:
URLs derive from the **apps** (`defaultDomain`) while the variables are set on the **branches**;
CloudFormation orders apps → branches on its own.

```mermaid
flowchart TB
  env["environments.ts<br/>(DEVELOPMENT · PRODUCTION · three flags + mockMode)"] --> app["bin/web.ts<br/>one WebStack per account<br/>+ WebWafStack in us-east-1 when waf.enabled"]
  app --> stack["WebStack ChocalaWeb-&lt;env-slug&gt; (eu-west-1)"]
  app -. waf.enabled .-> edge["WebWafStack ChocalaWebWaf-&lt;env-slug&gt; (us-east-1)<br/>WebACLAssociation × 2"]
  stack --> landing["alpha App chocala-web-landing-&lt;env-slug&gt;<br/>Branch + Domain &lt;zone&gt;<br/>(+ basic auth in dev)"]
  stack --> subs["alpha App chocala-web-subscriptions-&lt;env-slug&gt;<br/>Branch + Domain app.&lt;zone&gt;<br/>(+ basic auth in dev)"]
  ssmAuth["SSM /avila-labs/development/web-subscriptions/basic-auth/username · password<br/>(created by hand, String)"] -. basicAuth.enabled, read at deploy .-> stack
  ssmWaf["SSM /avila-labs/&lt;env-slug&gt;/cdk-platform-infra/waf/amplify-web-acl-arn<br/>(owned by platform infra)"] -. read at deploy .-> edge
  secret["Secrets Manager<br/>avila-labs/&lt;env-slug&gt;/web-subscriptions/github/amplify-access-token"] -. dynamic reference, accessToken .-> landing
  secret -. dynamic reference, accessToken .-> subs
  landing -- app ARN --> edge
  subs -- app ARN --> edge
  stack --> ssmOut["SSM /avila-labs/&lt;env-slug&gt;/web-subscriptions/chocala-web-&lt;app&gt;-&lt;env-slug&gt;/*<br/>app ids · urls"]
```

In words: the environment map feeds one stack per account and, behind a flag, one WAF stack in
`us-east-1`; the main stack builds two Amplify apps on the alpha constructs with their custom domains,
protects the dev branches with basic auth, wires their URLs, the cookie prefix and the mock-mode flag
into the branches, reads the GitHub token from Secrets Manager (resolved at deploy, not at synth) and
publishes its own identifiers back to SSM; the WAF stack associates the platform's web ACL with both
apps. No proxy rule is created today.

**Tests** — Vitest + CDK `assertions`, 80% coverage threshold, in test folders that mirror the source folders.
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts` synthesises the stack per
environment and asserts: one `WEB_COMPUTE` app per frontend with its monorepo root; the GitHub token
reaches Amplify as `accessToken` from a `resolve:secretsmanager` reference (the PROD one in PRODUCTION);
a service role and an SSR compute role per app; DEVELOPMENT auto-builds `main` as a `Next.js - SSR`
branch without PR previews, PRODUCTION builds `deploy-prod` without auto-build; the branch variables
wiring each app to the other plus `COOKIE_PREFIX`; `NEXT_PUBLIC_MOCK_MODE=false` on both DEV branches and
absent in PROD; basic auth on both DEV branches from SSM and none in PROD; zero Cognito resources; each
app's ID and URL published to SSM (in PROD, where `deploy-prod.yml` reads them) and as outputs; the
landing at the apex and subscriptions at `app.<zone>` with the certificate left to Amplify, `www` and its
`301` in PROD only; and, with domains toggled off, no domain associations and the Amplify default URLs.
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-waf-stack.test.ts` asserts the WAF stack is
in `us-east-1`, associates the web ACL read from SSM with every app, owns no web ACL, is tagged like the
web stack, and takes the app ARNs from the `eu-west-1` stack across regions.

**What changed and what is still to come.** The base commit (`fe564da`) applied the target architecture
on the infrastructure side: the former `WebAuthClient` construct (a public Cognito client) and the
`/avila-labs/<env>/web/cognito/client-id` output are **gone** — the web's Cognito client is a confidential
client owned by `cdk-bff-subscriptions`. The six commits to `e0b3dd3` (2026-09-27) came from the first real deploys.
AVL-2 renamed the SSM parameters and the token secret by producer repository; AVL-3 added `mockMode`;
AVL-4 replaced the L1 `AmplifyNextApp` construct with the alpha L2, introduced the environment slug and
dropped the proxy. Still **not** in code: the proxy rule and `WEB_API_URL`, and on the app side the
session middleware in `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions` that redirects to
`/api/auth/login` when the `__Host-avl-session` cookie is absent
([ADR-003](../../../decisions/ADR-003-authenticate-with-cognito-managed-login.md),
[`patterns/cross-repo-infrastructure-contracts.md`](../../../patterns/cross-repo-infrastructure-contracts.md)).

## Rules and Conventions

- A new per-environment value goes in `environments.ts` and nowhere else; a new resource is created in
  `WebStack` (or a construct under `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/constructs`) — or in
  `WebWafStack` when it must live in `us-east-1`. A new stack is named `ChocalaWeb<Suffix>-<env-slug>` so
  the `ChocalaWeb*-<env-slug>` selector picks it up.
- Names derive from the environment slug — stacks, Amplify apps, SSM parameters and secrets — never from
  a hand-written `dev` / `prod`.
- A dependency on another repository is a **flag plus an SSM parameter**, off until the producer
  publishes the parameter; a stack fails to deploy if a flag is on and the parameter does not exist
  ([`patterns/cross-repo-infrastructure-contracts.md`](../../../patterns/cross-repo-infrastructure-contracts.md)).
- A value another repository needs is published to SSM from `WebStack`, its path pinned by a test.
- Every change ships with an assertion in a test file that mirrors the source path (e.g.
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts`) — the tests above are the
  contract of the stacks.
- This workspace creates no Cognito resource and no WAF web ACL; it only associates the platform's ACL.
- `@aws-cdk/aws-amplify-alpha` is pinned to the **exact** version that matches `aws-cdk-lib`
  (`2.270.0-alpha.0` with `2.270.0` on 2026-10-12) and upgraded together with it; alpha modules carry no
  API stability guarantee.
- Nothing sensitive in the template: secrets only as dynamic references; no account-specific values in
  code outside `environments.ts`.
- Review the `cdk diff` that the DEV workflow posts on every pull request touching the CDK workspace.

## Exceptions

- The alpha L2 constructs are the decided choice
  ([ADR-004](../../../decisions/ADR-004-host-frontends-on-amplify-hosting.md), confirmed by the author on
  2026-10-12), replacing the earlier L1 `AmplifyNextApp`; the exact pin, the `accessToken` provider, the
  framework escape hatch and previews off are part of that decision. `tsx` as the runner remains the
  author's reported choice (no compile step), **reported, not verified**.
- `mockMode` is inlined at build time: changing it means editing `environments.ts`, deploying, then
  rebuilding the branch; a value edited in the Amplify console is overwritten by the next `cdk deploy`.
- `waf` is off in both environments until `cdk-platform-infra` publishes the web ACL; `domain` is on in
  both since the hosted zones exist
  ([`infrastructure/dns-hosted-zones.md`](../../../infrastructure/dns-hosted-zones.md)); the remaining
  cross-repository order is described in
  [`infrastructure/frontend-hosting-amplify.md`](../../../infrastructure/frontend-hosting-amplify.md).
- The basic-auth credentials are plain `String` parameters, created by hand, not `SecureString`:
  `AWS::Amplify::Branch` does not accept an `ssm-secure` reference for them, and Amplify returns the
  values through its own API to anyone who can read the app — a recorded exception to the secrets rule
  of [`patterns/cross-repo-infrastructure-contracts.md`](../../../patterns/cross-repo-infrastructure-contracts.md).
- The WAF association covers **both** apps, while the team's views describe the WAF on the subscriptions
  app; whether landing is meant to be behind the same ACL is not recorded.
- Both stacks are deployed under the slug names — `ChocalaWeb-development` (`UPDATE_COMPLETE`) and
  `ChocalaWeb-production` (`CREATE_COMPLETE`), recreated on 2026-10-12 and read from CloudFormation in
  both accounts that day; tag `v0.1.2` (`1ea4057`) is the first release after the rebuild
  ([`infrastructure/frontend-hosting-amplify.md`](../../../infrastructure/frontend-hosting-amplify.md)).

## Related Decisions

- [`decisions/ADR-001-separate-aws-accounts-per-environment.md`](../../../decisions/ADR-001-separate-aws-accounts-per-environment.md) —
  one stack per account, identical code, config-only differences.
- [`decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md`](../../../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md) —
  why the web API URL and the web ACL ARN are read from SSM and the outputs are published there.
- [`decisions/ADR-003-authenticate-with-cognito-managed-login.md`](../../../decisions/ADR-003-authenticate-with-cognito-managed-login.md) —
  the BFF login; why this stack owns no Cognito client and, once the rule is rebuilt, proxies `/api/*`
  to `cdk-bff-subscriptions`.
- [`decisions/ADR-004-host-frontends-on-amplify-hosting.md`](../../../decisions/ADR-004-host-frontends-on-amplify-hosting.md) —
  Amplify `WEB_COMPUTE` as the hosting target, and the alpha L2 constructs it is built with.
- [`decisions/ADR-010-waf-per-entry.md`](../../../decisions/ADR-010-waf-per-entry.md) — the rules the
  associated web ACL applies at the Amplify entry.
- [`integrations/amazon-cognito.md`](../../../integrations/amazon-cognito.md) — the identity provider
  the BFF's client registers with.
