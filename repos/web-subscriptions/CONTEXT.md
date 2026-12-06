---
type: reference
scope: repo:web-subscriptions
section_path: arc42/§1-§5
last_updated: 2026-12-06
status: needs-review
tags:
  [web-subscriptions, frontend, nextjs, turborepo, pnpm, amplify, cdk, context]
related_docs:
  [
    repos/web-subscriptions/ARCHITECTURE.md,
    repos/web-subscriptions/patterns/env-validation-create-env.md,
    repos/web-subscriptions/patterns/error-hierarchy-and-mapper.md,
    repos/web-subscriptions/patterns/design-tokens-pipeline.md,
    repos/web-subscriptions/patterns/cdk-web-stack.md,
    infrastructure/aws-accounts-and-environments.md,
    infrastructure/frontend-hosting-amplify.md,
    infrastructure/ci-cd-github-actions.md,
    integrations/amazon-cognito.md,
    patterns/cross-repo-infrastructure-contracts.md,
    risks/amplify-proxy-cookie-passthrough-unverified.md,
    risks/prod-release-gate-is-the-tag-ruleset.md,
    CONTRIBUTING.md,
  ]
---

# CONTEXT.md — web-subscriptions

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24, updated 2026-09-27 (HEAD
> `e0b3dd3`); SSM names updated on 2026-10-08 to the producer-repository scheme the author decided that day; AI-drafted again from the merged code for AVL-2, AVL-3 and AVL-4 on 2026-10-12 (HEAD `feab636`: the Amplify alpha L2 rebuild, the environment slug, the mirrored test layout, the GitHub Free release gates, the under-construction landing and mock mode), with the deployed state read from both AWS accounts that day; updated on 2026-11-22 from the merged code for AVL-25 (`main` at `212641a`: onboarding without polling, the local mock mode, `pnpm dev:remote`); updated on 2026-12-01 for AVL-49, which leaves the version production runs to the repository's release tags (ADR-018); awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.

Repository root: `${AVILA_REPOS_ROOT}/web-subscriptions`.

Implementation-level guidance for the **frontend monorepo of the avila-labs subscriptions platform**:
Turborepo + pnpm workspaces holding two Next.js 15.5 apps (`${AVILA_REPOS_ROOT}/web-subscriptions/apps/landing`,
public; `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions`, authenticated area), six shared
`@repo/*` packages, and the AWS CDK workspace under `${AVILA_REPOS_ROOT}/web-subscriptions/infra` that hosts
both apps on Amplify Hosting and, behind a flag, associates the platform's WAF (and, since AVL-5, the subscriptions app's `/api/*` proxy rule to
`cdk-bff-subscriptions`, on in both environments). Only the non-inferable is recorded here
(ADR-009); the repository's own `${AVILA_REPOS_ROOT}/web-subscriptions/README.md` and
`${AVILA_REPOS_ROOT}/web-subscriptions/CLAUDE.md` are the first sources for anything else. Where the
parts live is [`ARCHITECTURE.md`](ARCHITECTURE.md); the mechanisms are under
[`patterns/`](patterns/cdk-web-stack.md).

**State on 2026-12-01:** `main` at `212641a`, read from the code. Which tag production runs is answered
by the repository's release tags, not here
([ADR-018](../../methodology/ADR-018-versioning-main-source-of-truth.md)).
Three tickets merged since the state below:

- **AVL-5** made the subscriptions app the browser side of the BFF login. `webApi.enabled` adds the
  Amplify `/api/<*>` rewrite to `cdk-bff-subscriptions` and the `WEB_API_URL` variable (`caf5fe8`), on in
  DEV and, since `9d8a49e`, in PROD. The **session middleware**
  (`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/middleware.ts`) redirects a request without the session
  cookie to `/api/auth/login?returnTo=…`. Pages read the session server-side from `WEB_API_URL`, sign-out
  is a form `POST`, and a failing BFF is a `BackendServiceError`, never a login loop (`343b44c`). The app
  moved to ports and adapters, with the use cases in the new **`@repo/core`** package, and gained the
  person step of the onboarding (`7d6ddaf`). The dependencies flagged by the audit were patched
  (`ae5692a`, `next` 15.5.29).
- **AVL-6** wired the dark theme tokens and split the onboarding into a person step and an organization
  step (a screen only; no organizations API exists), each guarding its own page (`a591e7a`).
- **AVL-25** derives the onboarding step from `GET /v1/people/me` (`401` → sign in, `404` with
  `code: person_not_found` → the person step, `200` → the organization step) and drops the session refresh
  polling, the **Try again** button and the whole `session` module of `@repo/core`. A `404` without that
  code is the HTTP API's own and is read as a failure, so a missing route never loops a person between
  the steps. The same ticket rebuilt the **local mock mode** and added **`pnpm dev:remote`** (`212641a`).

The journeys are [`flows/sign-in.md`](../../flows/sign-in.md) and the _Implemented so far_ section of
[`flows/onboarding.md`](../../flows/onboarding.md).

**State on 2026-10-12:** HEAD `feab636` on `main`, tags `v0.1.0`, `v0.1.1` and `v0.1.2` (`1ea4057`).
Since the bootstrap (AVL-1) three tickets merged: **AVL-2** named the SSM parameters and the GitHub token
secret after the producer repository and bumped `next` to 15.5.27 for an audit finding; **AVL-3** turned
the landing into an under-construction page with the Chócala palette, Sign in / Sign up links to the BFF
login and a mock-mode flag; **AVL-4** rebuilt the infrastructure on the Amplify **alpha L2** constructs,
renamed every stack, app, parameter and secret to the environment slug (`development` / `production`),
mirrored the source folders in the test folders, adopted the organisation's git convention and
documented the release gates GitHub Free allows. **Deployed (read from both AWS accounts on
2026-10-12):** the old `ChocalaWeb-dev` / `ChocalaWeb-prod` stacks were deleted that day and
`ChocalaWeb-development` / `ChocalaWeb-production` recreated from scratch, with **custom domains on in
both environments** (`dev.chocala.cloud` / `app.dev.chocala.cloud`, `chocala.cloud` / `app.chocala.cloud`)
and DEV behind Amplify basic auth; no `ChocalaWebWaf-*` stack exists. The web is the **browser side of a
backend-for-frontend**: it owns no Cognito resource and completes no login itself — that is
`lambda-auth` in `cdk-bff-subscriptions`, reached through the Amplify `/api/*` proxy rule. On the infrastructure side
the WAF-association stack is in code behind `waf.enabled` (off); the proxy rule and the `WEB_API_URL`
variable, which the L1 version had behind `webApi.enabled`, were **not rebuilt** on the alpha and return
once `cdk-bff-subscriptions` publishes `/avila-labs/<env-slug>/cdk-bff-subscriptions/api-url`. The landing already links Sign in /
Sign up to `/api/auth/login` (and `?screen=signup`) on the subscriptions origin through `buildAuthUrls()`
in `${AVILA_REPOS_ROOT}/web-subscriptions/packages/utils/src/auth/auth-urls.ts`; with
`NEXT_PUBLIC_MOCK_MODE=true` both links point at the subscriptions root instead, skipping `/api/*`.
On that date the app side — the session middleware and the proxy rule — was not written yet; both
arrived with AVL-5 (state on 2026-11-17 above). Also target: the landing
site will call the **public API entry** for anonymous data — which routes is open (ADR-007). Everything
below describes the code as it is; where a statement is target, it says so.

## Commands

Toolchain first, once per machine (versions come from `${AVILA_REPOS_ROOT}/web-subscriptions/.node-version`
and the `packageManager` field of `${AVILA_REPOS_ROOT}/web-subscriptions/package.json` — the same sources CI
and Amplify read):

```bash
mise trust && mise install          # Node 24.21.0 + pnpm 12.6.0; without mise: corepack enable
pnpm install
cp apps/landing/.env.example apps/landing/.env.local
cp apps/subscriptions/.env.example apps/subscriptions/.env.local
direnv allow                        # exports AWS_PROFILE=avila-labs-dev on cd (infra work only)
```

Everyday — every root script is `turbo run <task>`, so it fans out to all workspaces:

```bash
pnpm dev             # both apps: landing :3000, subscriptions :3001 (design tokens are built first)
pnpm dev:remote      # both apps against WEB_API_URL (DEV or a local backend), mock off, https://localhost:3001
pnpm build           # packages + apps
pnpm lint            # biome check — the only linter/formatter
pnpm format:write    # biome check --write
pnpm type-check      # tsc per workspace; the apps run `next typegen` first
pnpm test            # vitest (packages/ui, packages/utils, infra)
pnpm test:coverage   # vitest with the 80% gate on lines/branches/functions/statements
pnpm test:e2e        # Playwright, both apps; first time: pnpm exec playwright install chromium
pnpm storybook       # UI catalog on :6006
pnpm synth           # cdk synth for both stacks — needs NO AWS credentials
pnpm --filter @repo/<name> <script>   # one workspace: landing, subscriptions, ui, design-tokens, utils, types, config, infra
```

**Before finishing any change** (the repository's own definition of done, from its `CLAUDE.md`):

```bash
pnpm exec biome check --write . && pnpm type-check && pnpm test:coverage
```

Infrastructure — assertions and synth are offline; `diff`/`deploy` need an SSO session in the DEV
account:

```bash
pnpm --filter @repo/infra test        # assertions on the synthesized CloudFormation templates
aws sso login --sso-session avila-labs
pnpm --filter @repo/infra diff:dev    # cdk diff 'ChocalaWeb*-development' (main stack + WAF stack once waf.enabled)
pnpm --filter @repo/infra deploy:dev  # cdk deploy of the same selection (normally left to CI)
pnpm --filter @repo/infra diff:prod --profile avila-labs-prod    # the prod pair exists; PROD is never implicit
```

Production is released by GitHub Actions from a `vX.Y.Z` tag. Since 2026-12-06 only the owner can
create one (ruleset `release-tags`), and the deploy waits for the owner's approval in the environment
`production`, which no longer accepts runs from `main`
([`infrastructure/ci-cd-github-actions.md`](../../infrastructure/ci-cd-github-actions.md),
[ADR-022](../../decisions/ADR-022-production-releases-approved-by-the-owner.md)). Run
`diff:prod` locally before tagging: the workflow shows no diff before it deploys. The `diff:prod` /
`deploy:prod` scripts always carry an explicit `--profile avila-labs-prod`, because direnv pins the
shell to dev. After the very first `cdk deploy` of an environment the Amplify branch has no build:
push to the tracked branch or start a `RELEASE` job per app by hand (recorded in
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`).

Adding things: `pnpm --filter @repo/subscriptions add <pkg>` for a workspace dependency; a dependency
that needs a build script must be approved with `pnpm approve-builds` (it lands in `allowBuilds` of
`${AVILA_REPOS_ROOT}/web-subscriptions/pnpm-workspace.yaml`; today only `esbuild` is allowed).

## Conventions

- **TypeScript 6, strict, `noUncheckedIndexedAccess`** (root `${AVILA_REPOS_ROOT}/web-subscriptions/tsconfig.json`).
  No `any`, no `@ts-ignore`. TypeScript stays on 6 while Next.js is on 15 (see Non-standard Tooling).
- **Biome 2 is the only linter and formatter** — no ESLint, no Prettier. Single quotes, semicolons,
  trailing commas `es5`, 2 spaces, line width 100, strict a11y rules, organized imports
  (`${AVILA_REPOS_ROOT}/web-subscriptions/biome.json`). `lint-staged` runs `biome check --write` on
  staged files via the Husky pre-commit hook.
- **Apps import UI only from `@repo/ui`.** Chakra primitives (`Box`, `Flex`, `Heading`, `Text`, `Link`,
  …) are re-exported there; `@chakra-ui/react` is never imported directly for components. The
  server-safe theme entry is `@repo/ui/theme` (no React) — importable from Server Components and config.
- **Semantic tokens only** — `bg.canvas`, `fg.muted`, `border.default`, …; no hardcoded colours in
  components. Palette and typography come from `@repo/design-tokens`; dark mode via `next-themes`. Single
  brand today, multi-brand-ready — the pipeline still calls a brand a "tenant"; that word is retired for
  the customer company, which is an _organization_
  ([`glossary/organizations.md`](../../glossary/organizations.md)) — ([`patterns/design-tokens-pipeline.md`](patterns/design-tokens-pipeline.md)).
- **Environment variables** are declared once per app with `createEnv()` (`@repo/utils`) and a Zod
  schema, and mirrored in that app's `.env.example`. Server-only config imports `'server-only'`;
  `NEXT_PUBLIC_*` values are referenced one by one so Next inlines them. Invalid variables fail the
  build listing every issue ([`patterns/env-validation-create-env.md`](patterns/env-validation-create-env.md)).
- **Errors** extend `AppError` (`ConfigurationError`, `BackendServiceError`); anything shown to a user
  goes through `ErrorMapper`, which never leaks internal details
  ([`patterns/error-hierarchy-and-mapper.md`](patterns/error-hierarchy-and-mapper.md)).
- **The server side is the view BFF** (decided 2026-11-06, [ADR-016](../../decisions/ADR-016-nextjs-server-is-the-web-view-bff.md)):
  composing a screen from several API calls, shaping its data and every presentation rule belong in
  Server Components and other server-only code — never in the domain services' Lambdas, which return
  client-agnostic resources. Business rules stay in the services, and the server holds no token: it calls
  the API with the subscriber's session cookie. How server-side calls reach the API under the origin
  header's `enforce` mode is ADR-016's open item 1.
- **Server integrations** (backend APIs, Cognito) follow `IXxxService` interface + class + exported
  singleton. This is a stated convention with **no implementation yet** — nothing under
  `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src` (or the landing equivalent) defines a
  service today.
- **Cookies** are named with `buildCookieName()` from `@repo/utils`: `avl-<name>`, and `__Host-avl-<name>`
  over HTTPS (`__Host-` forces `Secure`, `Path=/`, no `Domain`); always `httpOnly`. The prefix is also
  injected by infrastructure as `COOKIE_PREFIX` (`avl-`). Since AVL-5 the browser holds `__Host-avl-session=<id>`
  (a session id, never a token) and, only while the login redirect is in flight, the sealed
  `__Host-avl-login` cookie with the PKCE state — both set by `lambda-auth` through the proxy
  ([ADR-003](../../decisions/ADR-003-authenticate-with-cognito-managed-login.md)). _Target:_ every `/api/v1/*` call
  will also carry the `X-Org` header naming the organization it acts on, and the app's routes will be
  organization-scoped (`/t/<org>/…` in the author's note; the segment name is an open item of
  [ADR-012](../../decisions/ADR-012-organizations-resolved-by-authorizers.md)).
- **Authentication — the BFF design, implemented in AVL-5.** Amazon Cognito managed
  login renders sign-in — never headless, the app never sees a password. The app itself does **not**
  complete the OAuth 2.0 flow: its session middleware (`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/middleware.ts` —
  Next 15's name; `proxy.ts` is Next 16's) redirects an unauthenticated request to
  `/api/auth/login` on the same origin; the Amplify `/api/*` rule (on in both environments)
  delivers `/api/auth/*` to `lambda-auth` in `cdk-bff-subscriptions`, which runs the code + PKCE exchange with
  a **confidential** client, keeps the session (identity + encrypted refresh token) in the DynamoDB
  sessions table and sets the session cookie.
  Every `/api/v1/*` call from the browser is same-origin (no CORS) and is authorised by the session
  authorizer behind the proxy ([ADR-003](../../decisions/ADR-003-authenticate-with-cognito-managed-login.md),
  [`integrations/amazon-cognito.md`](../../integrations/amazon-cognito.md)). Server-side rendering does
  not use the proxy: it calls `WEB_API_URL` directly with the request's `Cookie`
  (`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/adapter/outbound/bff/bff-get.ts`). The journey is
  [`flows/sign-in.md`](../../flows/sign-in.md).
- **Tests mirror the source folders** (AVL-4): a package's test sits under its `__tests__` folder in
  the same sub-folder as the source — `${AVILA_REPOS_ROOT}/web-subscriptions/packages/ui/src/components/button.tsx`
  is tested in `${AVILA_REPOS_ROOT}/web-subscriptions/packages/ui/src/__tests__/components/button.test.tsx` —
  and the infrastructure tests mirror the stacks folder:
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` is tested in
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts`. Import
  `describe/it/expect` from `vitest`; UI tests render with `render` from
  `${AVILA_REPOS_ROOT}/web-subscriptions/packages/ui/src/__tests__/test-utils.tsx`, which wraps `UIProvider`. Coverage
  gate **80%** in every workspace with tests. E2E specs in each app's `e2e` folder (e.g.
  `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/e2e`); stories in
  `${AVILA_REPOS_ROOT}/web-subscriptions/packages/ui/src/components/__stories__`.
- **Comments** only where the code cannot be understood without them (a non-obvious constraint or
  workaround), one short line; no JSDoc restating names, no section banners. Rationale goes in the
  relevant README.
- **Commits and branches** follow the organisation convention in [`CONTRIBUTING.md`](../../CONTRIBUTING.md)
  since AVL-4: `type(AVL-###): Title in sentence case`, branches `type/AVL-###-short-ref`, written down in
  `${AVILA_REPOS_ROOT}/web-subscriptions/.claude/rules/git.md` and pointed to from the repository's
  `CLAUDE.md`. The hook (`${AVILA_REPOS_ROOT}/web-subscriptions/.husky/commit-msg`) still enforces only
  non-empty and at least 10 characters. Earlier history mixes `type: description` and the no-colon
  `type(AVL-1) description`; from AVL-4 on, commits carry the colon form.
- The landing's copy is **English** (`lang="en"`, AVL-3) and forced to light mode until a dark mode is
  designed; the authenticated app's copy is Spanish (`lang="es"`) and it sets `robots: noindex, nofollow`.
- **Mock mode** (AVL-3, rebuilt in AVL-25): `NEXT_PUBLIC_MOCK_MODE`, parsed with `z.stringbool()` in both
  apps' `createEnv()` schemas, makes the apps skip `/api/*`. Every outbound port has a mock adapter under
  `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/adapter/outbound/mock` over one in-memory
  store of the dev server, and both composition roots build their clients from one interface, so a port
  without its mock fails the type check. Sign-in is `/mock/login` with `MOCK_USER_EMAIL` and
  `MOCK_USER_PASSWORD`. **Mock code never reaches Amplify**: `page.mock.tsx` is a route only in a mock
  build (`pageExtensions`), and the mock server actions refuse to run outside mock mode, because a server
  action is a public endpoint. Infrastructure sets the flag from `mockMode` in
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` (DEV `false`, PROD unset); it is
  inlined at build, so a change needs a deploy and then a branch rebuild — a value edited in the Amplify
  console is overwritten by the next `cdk deploy`.
- **Against DEV from a workstation** (AVL-25 with `cdk-bff-subscriptions` AVL-44): `pnpm dev:remote` makes
  `next dev` proxy `/api/*` to `WEB_API_URL`, as Amplify's rewrite does, and serves the subscriptions app
  on `https://localhost:3001`, because the BFF's cookies are `__Host-` and `Secure`. The proxy sends
  `X-Forwarded-Host: localhost:3001`, so DEV's BFF returns from Cognito to the local callback and from the
  logout to `http://localhost:3000`. Port 3001 is the only local callback DEV accepts; PROD accepts none.

## Forbidden

- **Never commit `.env*` files** other than `.env.example`. `.env`, `.env*.local` and `.env.production`
  are git-ignored; the repository's Claude Code settings additionally deny reading them.
- **Never run `pnpm build` while `pnpm dev` is running** — both write to each app's `.next/`.
- **Never create a Cognito resource in this repository** — no User Pool, no app client, no `COGNITO_*`
  variable. The web's client is a confidential client owned by `cdk-bff-subscriptions`; a template test asserts
  zero `AWS::Cognito::UserPool` and `AWS::Cognito::UserPoolClient` resources and no `COGNITO_` string. Never
  reintroduce a client or a client secret in this stack.
- **Never create a WAF web ACL here** — the WAF stack only _associates_ the ACL that `cdk-platform-infra`
  publishes at `/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn` (a test asserts zero `AWS::WAFv2::WebACL`).
- **Never call the web API cross-origin from the browser** — browser calls go to `/api/*` on the app's own
  origin and the Amplify rule forwards them; only SSR code uses `WEB_API_URL` directly.
- **Never add a Next.js route under `/api`** — that prefix is the Amplify proxy's, delivered to
  `cdk-bff-subscriptions`; a route handler there would shadow the BFF (the repository's `CLAUDE.md` states
  "Next has no routes under `/api`").
- **Never share values across repositories through CloudFormation exports** — cross-repo contracts go
  through SSM Parameter Store, named `/avila-labs/<env-slug>/<producer-repo>/<service-or-area>/<name>` (the producer is the exact name of
  the publishing repository — here `web-subscriptions`); secrets are `SecureString`
  parameters under the same scheme, never new Secrets Manager secrets
  ([`patterns/cross-repo-infrastructure-contracts.md`](../../patterns/cross-repo-infrastructure-contracts.md)).
  The DEV basic-auth username and password are the recorded exception: plain `String` parameters
  (`/avila-labs/development/web-subscriptions/basic-auth/username`, `…/password`), because `AWS::Amplify::Branch` does not
  accept a `SecureString` reference and Amplify returns the credentials through its own API anyway.
- **Never push a `v*` tag as a test.** A tag matching `v*.*.*` starts the production release; only the
  owner's approval in the `production` environment stands between it and the deploy
  ([`risks/prod-release-gate-is-the-tag-ruleset.md`](../../risks/prod-release-gate-is-the-tag-ruleset.md)).
- **Never put a secret in an Amplify environment variable.** The GitHub token Amplify needs is a
  Secrets Manager dynamic reference resolved by CloudFormation — the recorded exception to the
  Parameter-Store rule; a test asserts it never appears in the template.
- **Never add AWS access keys** — local access is IAM Identity Center (SSO) profiles `avila-labs-dev` and
  `avila-labs-prod`; CI assumes roles through GitHub OIDC.
- **Never touch PROD implicitly.** `.envrc` pins `AWS_PROFILE=avila-labs-dev`; a PROD command needs an
  explicit `--profile avila-labs-prod`, and CDK refuses a stack whose account does not match the
  credentials.
- **Never edit the generated tokens** under `${AVILA_REPOS_ROOT}/web-subscriptions/packages/design-tokens/build`
  — produced by Style Dictionary, git-ignored.
- **Never change the CDK code without a template test** in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts`
  (or a sibling file there).
- Never push to the `deploy-prod` branch by hand — only the release workflow moves it
  ([`infrastructure/ci-cd-github-actions.md`](../../infrastructure/ci-cd-github-actions.md)).

## Non-standard Tooling

- **mise** pins the toolchain from idiomatic files (`${AVILA_REPOS_ROOT}/web-subscriptions/mise.toml`
  enables Node from `.node-version` and pnpm from `packageManager`): Node **24.21.0**, pnpm **12.6.0**.
  CI (`actions/setup-node` with `node-version-file`) and Amplify (`nvm install "$(cat .node-version)"` +
  `corepack enable`) read the same two sources.
- **direnv** (`${AVILA_REPOS_ROOT}/web-subscriptions/.envrc`) exports `AWS_PROFILE=avila-labs-dev`
  unconditionally on entering the folder and sources a git-ignored `.envrc.local` for personal
  overrides. App variables are **not** managed by direnv — Next.js loads each app's `.env.local`.
- **Just-in-Time packages.** `@repo/ui`, `@repo/utils` and `@repo/types` have no build step: their
  `exports` point at TypeScript sources (e.g. `${AVILA_REPOS_ROOT}/web-subscriptions/packages/utils/src/index.ts`)
  and each Next app compiles them through `transpilePackages` in
  `${AVILA_REPOS_ROOT}/web-subscriptions/packages/config/next.config.base.ts`. Adding a package means
  adding it to the root `tsconfig.json` `paths` **and** to that `transpilePackages` list.
- **`@repo/design-tokens` is the only package with a build** (JSON → TypeScript into `build/`, git-ignored).
  Turbo's `dependsOn: ["^build"]` is what makes tokens exist before `ui` and the apps compile
  (`${AVILA_REPOS_ROOT}/web-subscriptions/turbo.json`).
- **pnpm 12 blocks dependency build scripts** unless listed under `allowBuilds` (`esbuild` only) and
  pins `next>postcss` to a patched line through `overrides` (`pnpm-workspace.yaml`).
- **Next.js is pinned to 15.5, not 16**, because Amplify Hosting documents support up to Next 15; that
  pin forces **TypeScript 6** (Next 15 loads `next.config.ts` through TypeScript's JS API, which TS 7
  dropped — the build fails on TS 7), `middleware.ts` naming, `outputFileTracingRoot` at the monorepo
  root, and **Turbopack only in `dev`** (`next build` stays on webpack).
- **Amplify build spec** (`${AVILA_REPOS_ROOT}/web-subscriptions/amplify.yml`) declares one application
  per `appRoot`, forces pnpm's **hoisted** layout for the whole build (Amplify packages the SSR runtime
  from the root `node_modules`, so `next` must be there) and appends
  `NEXT_PUBLIC_*|APP_*|COOKIE_*|WEB_API_*` to `.env.production` so the SSR server sees them at runtime
  (the same prefixes `turbo.json` lists under the `build` task's `env`). The hoisting is done with the
  build environment variable `pnpm_config_node_linker: hoisted`, **not** a CLI flag: pnpm 12 ignores
  `node-linker` in `.npmrc`, and a flag on `pnpm install` is forgotten by the next `pnpm turbo`, which
  silently reinstalls isolated (the cause of the first failed Amplify builds, commits `a2ae047` and
  `7dc28de`). The committed root `${AVILA_REPOS_ROOT}/web-subscriptions/.npmrc` (`node-linker=hoisted`)
  stays only because Amplify's docs require it to detect the layout; local installs remain isolated.
- **CDK runs on `tsx`** (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/cdk.json`: `tsx bin/web.ts`) — no
  compile step, no `ts-node`. Since AVL-4 Amplify resources use the **L2 constructs of
  `@aws-cdk/aws-amplify-alpha`**, pinned to the exact `2.270.0-alpha.0` that matches `aws-cdk-lib 2.270.0`
  (alpha modules have no stable API), with two workarounds: a custom `GitHubAppSourceCodeProvider` sends
  the token as `accessToken`, and the `Next.js - SSR` framework is set on the underlying `CfnBranch`
  ([`patterns/cdk-web-stack.md`](patterns/cdk-web-stack.md)). The `infra` workspace is on TypeScript
  `~7.0.2`, unlike the apps.
- **Playwright's `webServer` launches `./node_modules/.bin/next` directly, not through pnpm**, because
  pnpm does not forward `SIGTERM` and leaves the server orphaned; locally it runs `next dev`, in CI
  `next start` after `pnpm build` (`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/playwright.config.ts`).
- **Husky** hooks: `pre-commit` → `pnpm lint-staged`; `commit-msg` → non-empty and ≥ 10 characters
  (comment lines ignored), nothing else.
- **Stacks are selected by wildcard.** Scripts and workflows pass `'ChocalaWeb*-<env-slug>'` to `cdk`
  (stack IDs `ChocalaWeb-<env-slug>` and `ChocalaWebWaf-<env-slug>`, from the `name: 'chocala-web'` in
  `environments.ts`), so the `us-east-1` WAF stack joins automatically once `waf.enabled` is on — which
  also requires a CDK bootstrap in `us-east-1` first.
- **DEV frontends are behind Amplify basic auth** (`basicAuth.enabled`, dev only): the username and
  password are read at deploy time from two plain `String` parameters and set on both branches through
  the alpha's `BasicAuth.fromCredentials()` in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`;
  PROD has no basic auth (a template test asserts both).
- **Custom domains are on in both environments** and the certificate is left to Amplify: the alpha's
  `addDomain()` sets no certificate settings (Amplify-managed certificate). Recreating the stacks in AVL-4
  required deleting the Amplify records left in each zone and waiting at least an hour before
  re-associating the domains (`CNAMEAlreadyExistsException` otherwise), as recorded in
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`.
- The repository ships two Claude Code skills of its own under
  `${AVILA_REPOS_ROOT}/web-subscriptions/.claude/skills/design-tokens-workflow/SKILL.md` (palette/tenant
  changes through the token pipeline) and a frontend→backend concept translator, plus the git rule
  `${AVILA_REPOS_ROOT}/web-subscriptions/.claude/rules/git.md`; its settings allow the pnpm quality
  commands and deny reading env files.

## Open questions for the curator

1. _Closed 2026-10-12:_ the repository adopted the organisation's commit and branch convention in
   AVL-4 (see Conventions). The hook does not enforce it.
2. `@repo/types` is declared, aliased and listed in `transpilePackages`, but no app depends on it. Keep,
   wire, or drop.
3. The rationale behind several choices (the move from L1 to the alpha L2 constructs, `tsx`, the BFF with a confidential client in
   `cdk-bff-subscriptions`, `deploy-prod` branch) is written in the author's **local, unversioned** learning
   notes inside the repository's git-ignored `docs/` folder. The proposed ADRs in
   [`decisions/README.md`](../../decisions/README.md) now carry it; accept them before those notes are lost.
4. _Closed 2026-11-17:_ the owner confirmed on 2026-11-17 that the echo test was run and passed: the Amplify reverse proxy carries what the design needs on an SSR
   app — [`risks/amplify-proxy-cookie-passthrough-unverified.md`](../../risks/amplify-proxy-cookie-passthrough-unverified.md)
   (mitigated).
5. The stacks, parameters and secrets were read from the AWS accounts on 2026-10-12; the prod deploy
   role's grant on `/avila-labs/production/web-subscriptions/*` was updated by the author that day (not
   read from IAM here). The GitHub side — the `production` environment's branch and tag policy, the
   variables, the run logs — was not read and needs a signed-in session to confirm.
6. The repository's `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md` still says that parameters and
   secrets read from other repositories "keep their `dev` / `prod` paths", which the AVL-4 commit
   `1ea4057` made untrue (the WAF ACL parameter it reads is
   `/avila-labs/production/cdk-platform-infra/waf/amplify-web-acl-arn`); its contract table and the
   repository's `CLAUDE.md` also still write `<env>` for the secret scheme. A fix belongs in that
   repository.
