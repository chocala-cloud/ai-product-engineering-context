---
type: pattern
scope: repo:web-subscriptions
section_path: arc42/§8-crosscutting
last_updated: 2026-10-12
status: needs-review
tags:
  [
    web-subscriptions,
    cdk,
    cloudformation,
    amplify,
    waf,
    reverse-proxy,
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
> 2026-09-27 (HEAD `e0b3dd3`); SSM names updated on 2026-10-08 to the producer-repository scheme the author decided that day (the code at HEAD `e0b3dd3` still carries the earlier names; the web renames them on its branch `refactor/AVL-2-ssm-paths-by-repo`); awaiting a named human's curation (ADR-015). Verify every claim below
> before relying on it. **Not yet backfilled for AVL-4:** `web-subscriptions`' `main` (commit `1ea4057`,
> 2026-10-12) rebuilt this workspace on the `@aws-cdk/aws-amplify-alpha` L2 constructs, moved the entry
> point to `${AVILA_REPOS_ROOT}/web-subscriptions/infra/bin/web.ts` and the tests to
> `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts` and its sibling, dropped the `webApi` flag and proxy
> rule until `bff-web` exists, and names stacks, apps and parameters with the environment slug
> (`development|production`). The mechanism below is the L1 one of HEAD `e0b3dd3`; the names are the
> current ones.

## Summary

The mechanism by which `${AVILA_REPOS_ROOT}/web-subscriptions/infra` turns one configuration object per
environment into the CloudFormation stacks that host both Next.js apps on Amplify. One `WebStack`
(`ChocalaWeb-<env-slug>`) is synthesised per AWS account from a single entry point; every
environment-specific value lives in one file; one construct (`AmplifyNextApp`) hides the Amplify
CloudFormation detail; four **flags** control what else the stack does — custom domains (**on** in both
environments), basic auth (**on** in dev only), the `/api/*` reverse proxy to the web API and the WAF
association (both **off** until the repository that produces what they need publishes it); a second,
`us-east-1` `WebWafStack` (`ChocalaWebWaf-<env-slug>`) appears only when the WAF flag is on. The stack
publishes what other repositories need to SSM and reads what it needs from SSM. It owns **no Cognito
resource**: the web's sign-in is a backend-for-frontend in `bff-web`
([ADR-003](../../../decisions/ADR-003-authenticate-with-cognito-managed-login.md)). This document is the
**mechanism**; the resulting topology — accounts, environments, domains, release flow — is described in
[`infrastructure/`](../../../infrastructure/frontend-hosting-amplify.md).

## How It Works Here

**Entry point.** `${AVILA_REPOS_ROOT}/web-subscriptions/infra/bin/web.ts` iterates the `environments`
map and instantiates `WebStack` as `ChocalaWeb-<env-slug>` pinned to that environment's account and region
(`env: { account, region }`), with `terminationProtection` on for `prod`. Pinning is what makes CDK
refuse to deploy a stack with credentials of the wrong account. When `waf.enabled` is true it also
instantiates `WebWafStack` as `ChocalaWebWaf-<env-slug>` in **`us-east-1`**, passing it both Amplify app
ARNs, with `crossRegionReferences` on in both stacks so the ARNs can cross the region boundary. The CDK
scripts and the workflows select stacks with the pattern `ChocalaWeb*-<env-slug>`, so the WAF stack is
included automatically once enabled. The stack IDs were `WebSubscriptions-<env>` /
`WebSubscriptionsEdge-<env>` in the base commit and were renamed before the first deploy (commit
`a2ae047`, then `e0b3dd3` for the class name) — no deployed stack ever carried the old names.
`cdk.json` runs the app through `tsx` and enables the recommended feature flags.

**Single source of per-environment values.**
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` types `WebEnvironmentConfig`
and defines `dev` and `prod`: the app name `chocala-web` (the stack prefix and the `Project` tag),
account and region, the GitHub repository URL, the Secrets Manager name of the GitHub token, the Amplify
branch to build (`main` with auto-build for dev; `deploy-prod` without auto-build for prod) and its
stage, and four flagged blocks — `domain` (`enabled: true` in both, zone `dev.chocala.cloud` /
`chocala.cloud`, subscriptions prefix `app`, `www` redirect in prod only), `webApi` (`enabled: false`,
the SSM parameter `/avila-labs/<env-slug>/bff-web/api-url` that `bff-web` will publish),
`waf` (`enabled: false`, the SSM parameter `/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn` that platform
infrastructure will publish) and `basicAuth` (`enabled: true` in dev, `false` in prod; the two plain
`String` parameters `/avila-labs/<env-slug>/web-subscriptions/basic-auth/username` and `…/password`) — plus the cookie
prefix `avl-`. `outputParameters(env)` names the SSM parameters this stack publishes: each app's Amplify
app ID and URL. Nothing else in the CDK workspace branches on the environment.

**`AmplifyNextApp`** (up to commit `e0b3dd3`; removed by the AVL-4 rebuild, commit `79be369`, which
builds each app with the alpha L2 `App` and `Branch` in `createAmplifyApp()` of
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`) — one Amplify app for one Next.js workspace:

- `CfnApp` (L1) with `platform: WEB_COMPUTE` (SSR), the repository URL, and `AMPLIFY_MONOREPO_APP_ROOT`
  set explicitly (mandatory when the app is created through CloudFormation; it selects the block of
  `amplify.yml`). The GitHub `accessToken` is `SecretValue.secretsManager(...).unsafeUnwrap()`, which
  renders as a `{{resolve:secretsmanager:…}}` **dynamic reference**: the token is resolved by
  CloudFormation at deploy time and never appears in the template or in git. The app's `customRules` are
  produced **lazily** from a rule list, and omitted entirely when the list is empty.
- `CfnBranch` (L1) for the configured branch: `enableAutoBuild`, `stage`, framework `Next.js - SSR`, and
  environment variables produced lazily (`Lazy.any`) so variables added later through `addEnvironment()`
  are still included at synth.
- `url` is the custom domain when one was added, else `https://<branch>.<defaultDomain>`.
- `addRewrite({ source, target, status })` appends an Amplify custom rule; rules are evaluated in the
  order they are added.
- `enableBasicAuth(username, password)` sets `basicAuthConfig` on the branch — used for both DEV
  branches with credentials resolved at deploy time from the two `String` parameters.
- `addDomain({ domainName, redirectWww })` creates a `CfnDomain` bound to the branch, with **no
  `certificateSettings`** — the certificate is left to Amplify's default (managed) behaviour; the
  explicit `AMPLIFY_MANAGED` setting of the base commit was removed on the first domain deploy (commit
  `981e6fb`) and a test now asserts its absence. With `redirectWww` it also serves `www.` and adds,
  through `addRewrite`, a `301` rule to the apex. The domain depends on the branch explicitly.

**The `/api/*` reverse proxy** — the web half of the BFF. When `webApi.enabled` is on, `WebStack` reads
the web API's URL from SSM (`StringParameter.valueForStringParameter`: a CloudFormation parameter resolved
at deploy, so **synth needs no AWS access**) and adds to the **subscriptions app only** one Amplify custom
rule `source: /api/<*>` → `target: <web API URL>/<*>` with `status: 200` — an Amplify Hosting
reverse-proxy rewrite, not a Next.js rewrite. The browser therefore calls `/api/…` on its own origin
(no CORS; the session cookie never leaves `app.<zone>`), and Amplify forwards to the web entry of
`bff-web`. The same URL is exposed to the server-side code as the `WEB_API_URL` branch
variable, the name the app's `createEnv()` schema expects (optional until `bff-web` exists —
[`env-validation-create-env.md`](env-validation-create-env.md)).

**`WebWafStack`** (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-waf-stack.ts`) — the
WAF association. Amplify only accepts web ACLs with CloudFront scope, which live in `us-east-1`, so the
association is a separate stack in that region: it reads the platform-owned web ACL ARN from SSM and
creates one `AWS::WAFv2::WebACLAssociation` per Amplify app — **both** landing and subscriptions. It
creates no web ACL of its own; the ACL and its rules belong to `cdk-platform-infra`
([ADR-010](../../../decisions/ADR-010-waf-per-entry.md)). Enabling it requires a CDK bootstrap in
`us-east-1` as well as in `eu-west-1`.

**The stack** (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`) assembles the
pieces in this order: two `AmplifyNextApp`s (`chocala-web-landing-<env-slug>` at
`${AVILA_REPOS_ROOT}/web-subscriptions/apps/landing`, `chocala-web-subscriptions-<env-slug>` at
`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions`); domains if `domain.enabled` (landing at the
zone apex, subscriptions at `app.<zone>`); basic auth on both branches if `basicAuth.enabled`, the
username and password read from SSM at deploy time (`StringParameter.valueForStringParameter`); the
**branch environment variables** — landing: `NEXT_PUBLIC_SUBSCRIPTIONS_URL`; subscriptions:
`NEXT_PUBLIC_LANDING_URL`, `COOKIE_PREFIX` and, with the web API flag on, `WEB_API_URL`; the proxy rule
described above; SSM `StringParameter`s publishing each app's Amplify app ID and URL
(`/avila-labs/<env-slug>/web-subscriptions/chocala-web-<app>-<env-slug>/amplify-app-id`, `/avila-labs/<env-slug>/web-subscriptions/chocala-web-<app>-<env-slug>/url` — four parameters) plus
`CfnOutput`s; and tags `Project=chocala-web`, `Environment=DEVELOPMENT|PRODUCTION`, `ManagedBy=cdk` on everything. No
`COGNITO_*` variable and no Cognito resource: `bff-web` reads the published subscriptions URL
to configure its own Cognito client's callback and logout URLs.

**Why there is no circular dependency** although landing needs the subscriptions URL and vice versa:
URLs derive from the **apps** (`attrDefaultDomain`) while the variables are set on the **branches**;
CloudFormation orders apps → branches on its own.

```mermaid
flowchart TB
  env["environments.ts<br/>(dev · prod · four flags)"] --> app["bin/app.ts<br/>one WebStack per account<br/>+ WebWafStack in us-east-1 when waf.enabled"]
  app --> stack["WebStack ChocalaWeb-&lt;env&gt; (eu-west-1)"]
  app -. waf.enabled .-> edge["WebWafStack ChocalaWebWaf-&lt;env&gt; (us-east-1)<br/>WebACLAssociation × 2"]
  stack --> landing["AmplifyNextApp landing<br/>CfnApp + CfnBranch + CfnDomain &lt;zone&gt;<br/>(+ basic auth in dev)"]
  stack --> subs["AmplifyNextApp subscriptions<br/>CfnApp + CfnBranch + CfnDomain app.&lt;zone&gt;<br/>(+ basic auth in dev)<br/>(+ rule /api/&lt;*&gt; → web API, 200)"]
  ssmAuth["SSM /avila-labs/development/web-subscriptions/basic-auth/username · password<br/>(created by hand, String)"] -. basicAuth.enabled, read at deploy .-> stack
  ssmApi["SSM /avila-labs/&lt;env&gt;/bff-web/api-url<br/>(owned by bff-web)"] -. webApi.enabled, read at deploy .-> subs
  ssmWaf["SSM /avila-labs/&lt;env&gt;/cdk-platform-infra/waf/amplify-web-acl-arn<br/>(owned by platform infra)"] -. read at deploy .-> edge
  secret["Secrets Manager<br/>avila-labs/&lt;env&gt;/web-subscriptions/github/amplify-access-token"] -. dynamic reference .-> landing
  secret -. dynamic reference .-> subs
  landing -- app ARN --> edge
  subs -- app ARN --> edge
  stack --> ssmOut["SSM /avila-labs/&lt;env&gt;/web-subscriptions/*<br/>app ids · urls"]
```

In words: the environment map feeds one stack per account and, behind a flag, one WAF stack in
`us-east-1`; the main stack builds two Amplify apps with their custom domains, protects the dev
branches with basic auth, wires their URLs and the cookie prefix into the branches, adds the `/api/*`
proxy to subscriptions when the web API's URL is published, reads the GitHub token from Secrets Manager
(resolved at deploy, not at synth) and publishes its own identifiers back to SSM; the WAF stack
associates the platform's web ACL with both apps.

**Tests** — Vitest + CDK `assertions`, 80% coverage threshold.
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts` synthesises both stacks and
asserts: two `WEB_COMPUTE` apps with their monorepo roots; the GitHub token appears only as a
`resolve:secretsmanager` reference; dev builds `main` with auto-build, prod builds `deploy-prod` without;
the subscriptions branch carries `NEXT_PUBLIC_LANDING_URL` and `COOKIE_PREFIX` and the landing branch
`NEXT_PUBLIC_SUBSCRIPTIONS_URL`; **both DEV branches carry basic auth** whose username and password are
CloudFormation parameters defaulting to the two SSM paths, and **PROD branches carry none**; **zero
Cognito resources** (no pool, no client) and no `COGNITO_` string anywhere; exactly four SSM parameters
are published; with the web API flag off there is no custom rule and no `WEB_API_URL`, with it on the
`bff-web` URL parameter is read, subscriptions has exactly one rule `/api/<*>` with status
`200` and a target ending in `/<*>`, `WEB_API_URL` is on its branch, and landing has no rule; with
domains enabled (the real setting), landing maps to the apex and subscriptions to `app.<zone>`, no
`CfnDomain` carries `CertificateSettings`, URLs and SSM parameters switch to the custom domain, and prod
serves `www` with a `301` to the apex while keeping the proxy on subscriptions; with domains toggled
off in the test there is no `CfnDomain` and no `chocala.cloud` string anywhere.
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-waf-stack.test.ts` asserts the WAF stack is in
`us-east-1`, associates the web ACL with every Amplify app it is given, reads the ACL ARN from the
platform SSM parameter, and creates no web ACL of its own.

**What changed and what is still to come.** The base commit (`fe564da`) already applies the target
architecture on the infrastructure side: the former `WebAuthClient` construct (a public Cognito client
created by the web stack) and the `/avila-labs/<env>/web/cognito/client-id` output are **gone**,
replaced by the proxy rule, `WEB_API_URL` and the WAF stack above — the web's Cognito client is now a
confidential client owned by `bff-web`. The six commits to HEAD `e0b3dd3` (2026-09-27) came
from the first real deploys: the stack rename to `ChocalaWeb*`, the hoisted pnpm layout for Amplify
builds, basic auth on the DEV branches, `domain.enabled` switched on in both environments with the
certificate left to Amplify, and the `WebEdgeStack` → `WebWafStack` rename. What is **not** in code
yet is the app side: the session middleware in `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions`
that redirects to `/api/auth/login` when the `__Host-avl-session` cookie is absent
([ADR-003](../../../decisions/ADR-003-authenticate-with-cognito-managed-login.md),
[`patterns/cross-repo-infrastructure-contracts.md`](../../../patterns/cross-repo-infrastructure-contracts.md)).

## Rules and Conventions

- A new per-environment value goes in `environments.ts` and nowhere else; a new resource goes in a
  construct under `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/constructs` and is instantiated in
  `WebStack` — or in `WebWafStack` when it must live in `us-east-1`. A new stack is named
  `ChocalaWeb<Suffix>-<env-slug>` so the `ChocalaWeb*-<env-slug>` selector picks it up.
- A dependency on another repository is a **flag plus an SSM parameter**, off until the producer
  publishes the parameter; a stack fails to deploy if a flag is on and the parameter does not exist
  ([`patterns/cross-repo-infrastructure-contracts.md`](../../../patterns/cross-repo-infrastructure-contracts.md)).
- A value another repository needs is published to SSM through `outputParameters`.
- Every change ships with an assertion in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test` — the tests
  above are the contract of the stacks.
- This workspace creates no Cognito resource and no WAF web ACL; it only associates the platform's ACL.
- Prefer stable L1 constructs for Amplify over `@aws-cdk/aws-amplify-alpha`; use L2 where the module is
  stable (SSM).
- Nothing sensitive in the template: secrets only as dynamic references; no account-specific values in
  code outside `environments.ts`.
- Review the `cdk diff` that the DEV workflow posts on every pull request touching the CDK workspace.

## Exceptions

- The L1 choice for Amplify and `tsx` as the runner are recorded by the author as deliberate (the alpha
  L2 has an unstable API; `tsx` avoids a compile step and is faster than `ts-node`), in local,
  unversioned learning notes kept in the repository's git-ignored `docs/` folder — not in a decision
  record. Treat the rationale as **reported, not verified**.
- `unsafeUnwrap()` on the GitHub token looks alarming but is safe here: the unwrapped value is the
  dynamic-reference string, not the secret. The test guards it.
- `webApi` and `waf` are off in both environments until the producing repositories publish their
  parameter. The platform publishes the web ACL ARN only while its own `waf.enabled` is on, which it
  switches on before the web's flag and off after it; both start off for cost (decided 2026-10-12,
  [ADR-010](../../../decisions/ADR-010-waf-per-entry.md)); `domain` is on in both since the hosted zones exist
  ([`infrastructure/dns-hosted-zones.md`](../../../infrastructure/dns-hosted-zones.md)); the remaining
  cross-repository order is described in
  [`infrastructure/frontend-hosting-amplify.md`](../../../infrastructure/frontend-hosting-amplify.md).
- The basic-auth credentials are plain `String` parameters, created by hand, not `SecureString`:
  `AWS::Amplify::Branch` does not accept an `ssm-secure` reference for them, and Amplify returns the
  values through its own API to anyone who can read the app — a recorded exception to the secrets rule
  of [`patterns/cross-repo-infrastructure-contracts.md`](../../../patterns/cross-repo-infrastructure-contracts.md).
- The WAF association covers **both** apps; ADR-010 confirms that one ACL serves landing and
  subscriptions alike. Dev's access control is the basic auth above, not a WAF IP allowlist (ADR-010,
  revised 2026-10-12).
- Both stacks are deployed (dev on merge, prod from tags `v0.1.0` and `v0.1.1`) — verified on
  2026-09-27 from CloudFormation, Amplify and CloudTrail in both accounts
  ([`infrastructure/frontend-hosting-amplify.md`](../../../infrastructure/frontend-hosting-amplify.md)).

## Related Decisions

- [`decisions/ADR-001-separate-aws-accounts-per-environment.md`](../../../decisions/ADR-001-separate-aws-accounts-per-environment.md) —
  one stack per account, identical code, config-only differences.
- [`decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md`](../../../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md) —
  why the web API URL and the web ACL ARN are read from SSM and the outputs are published there.
- [`decisions/ADR-003-authenticate-with-cognito-managed-login.md`](../../../decisions/ADR-003-authenticate-with-cognito-managed-login.md) —
  the BFF login; why this stack owns no Cognito client and proxies `/api/*` to `bff-web`.
- [`decisions/ADR-004-host-frontends-on-amplify-hosting.md`](../../../decisions/ADR-004-host-frontends-on-amplify-hosting.md) —
  Amplify `WEB_COMPUTE` as the hosting target.
- [`decisions/ADR-010-waf-per-entry.md`](../../../decisions/ADR-010-waf-per-entry.md) — the rules the
  associated web ACL applies at the Amplify entry.
- [`integrations/amazon-cognito.md`](../../../integrations/amazon-cognito.md) — the identity provider
  the BFF's client registers with.
