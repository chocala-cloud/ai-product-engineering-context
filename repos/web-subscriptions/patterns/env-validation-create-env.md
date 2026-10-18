---
type: pattern
scope: repo:web-subscriptions
section_path: arc42/§8-crosscutting
last_updated: 2026-10-18
status: needs-review
tags:
  [
    web-subscriptions,
    environment-variables,
    zod,
    createEnv,
    nextjs,
    amplify,
    configuration,
  ]
related_docs:
  [
    repos/web-subscriptions/CONTEXT.md,
    repos/web-subscriptions/ARCHITECTURE.md,
    repos/web-subscriptions/patterns/error-hierarchy-and-mapper.md,
    repos/web-subscriptions/patterns/cdk-web-stack.md,
    infrastructure/frontend-hosting-amplify.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
  ]
---

# Pattern: Environment validation with `createEnv()`

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24; SSM names updated on 2026-10-08 to the producer-repository scheme the author decided that day; AI-drafted again from the merged code for AVL-3 and AVL-4 on 2026-10-12 (HEAD `feab636`: `NEXT_PUBLIC_MOCK_MODE`, the proxy and `WEB_API_URL` no longer set by infrastructure); awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.

## Summary

How configuration reaches the two Next.js apps of `${AVILA_REPOS_ROOT}/web-subscriptions`: each app
declares its environment **once**, as a Zod schema passed to `createEnv()` from `@repo/utils`, and the
build fails — listing every problem at once — when a variable is missing or malformed. The same variable
names are then wired by the CDK stack into each Amplify branch and copied into `.env.production` at
Amplify build time so the server-rendered code sees them at runtime. A new feature that needs a setting
adds it to the schema, to `.env.example`, and (if it comes from infrastructure) to the stack — nowhere
else.

## How It Works Here

**One schema per app.** `${AVILA_REPOS_ROOT}/web-subscriptions/apps/landing/src/lib/env.ts` declares
`NEXT_PUBLIC_SUBSCRIPTIONS_URL` (required URL), `NEXT_PUBLIC_CDN_BASE_URL` (optional) and
`NEXT_PUBLIC_MOCK_MODE`.
`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/lib/config/env.ts` declares `NODE_ENV`,
`NEXT_PUBLIC_LANDING_URL`, `COOKIE_PREFIX` (default `avl-`), `NEXT_PUBLIC_MOCK_MODE` and `WEB_API_URL` — the base URL of the web
API entry of `cdk-bff-subscriptions`, used only by server-side code (the browser calls `/api/*` on its own
origin). `WEB_API_URL` is **optional for now** — a `TODO` in that file says to make it required once
`cdk-bff-subscriptions` exists. `NEXT_PUBLIC_MOCK_MODE` (AVL-3) is parsed with `z.stringbool()` and defaults to
`false`; when `true` the apps skip `/api/*` — the landing's Sign in / Sign up links point at the
subscriptions root instead of the BFF login. There is no `COGNITO_*` variable: the app never talks to
Cognito itself (base commit `fe564da`; unchanged at HEAD `feab636`, 2026-10-12).

**`createEnv()`** (`${AVILA_REPOS_ROOT}/web-subscriptions/packages/utils/src/env/create-env.ts`) takes
the schema and a `runtimeEnv` object, runs `safeParse`, and on failure throws a `ConfigurationError`
whose message lists every issue as `path: message` — so a broken deployment reports all missing variables
in one build, not one per retry ([`error-hierarchy-and-mapper.md`](error-hierarchy-and-mapper.md)). A
`skipValidation` flag exists for tooling contexts and is unused by the apps.

**Two constraints the shape imposes:**

- `runtimeEnv` references each variable **explicitly** (`process.env.NEXT_PUBLIC_X`, one by one) rather
  than passing `process.env`. Next.js only inlines `NEXT_PUBLIC_*` values into the client bundle when it
  sees the literal reference.
- The subscriptions schema module imports `'server-only'`, so a client component that imports it fails
  the build; the landing schema holds only public variables and does not.

**How the values arrive.**

- Locally: Next.js loads each app's `.env.local`, copied from the committed
  `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/.env.example` (and the landing equivalent).
  direnv does **not** manage app variables — that would create a second source of truth that overrides
  the file.
- In CI: the two required `NEXT_PUBLIC_*` URLs are set at workflow level in
  `${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/ci.yml` so `pnpm build` passes validation.
- In Amplify: the CDK stack (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`)
  sets the branch environment variables with exactly these names — landing gets
  `NEXT_PUBLIC_SUBSCRIPTIONS_URL`; subscriptions gets `NEXT_PUBLIC_LANDING_URL` and `COOKIE_PREFIX`; both get
  `NEXT_PUBLIC_MOCK_MODE` when the environment's `mockMode` is set (DEV `false`, PROD unset). Since the
  AVL-4 rebuild infrastructure no longer sets `WEB_API_URL`; it returns with the `/api/*` proxy rule,
  from SSM `/avila-labs/<env-slug>/cdk-bff-subscriptions/api-url`, once `cdk-bff-subscriptions` publishes it. Then
  `${AVILA_REPOS_ROOT}/web-subscriptions/amplify.yml` appends every variable matching
  `NEXT_PUBLIC_|APP_|COOKIE_|WEB_API_` to the app's `.env.production` before `next build`, because
  Amplify exposes branch variables at build time but the SSR server does not see them at runtime
  otherwise.
- Turbo declares the same prefixes under the `build` task's `env` in
  `${AVILA_REPOS_ROOT}/web-subscriptions/turbo.json`, so a change in any of them invalidates the build
  cache.

## Rules and Conventions

- Declare every variable in the app's `createEnv()` schema **and** in that app's `.env.example`; never
  read `process.env` anywhere else.
- Keep server-only configuration behind `'server-only'`; keep `NEXT_PUBLIC_*` truly public.
- A variable produced by infrastructure is added in three places with one name: the schema, the
  `addEnvironment()` calls in `web-stack.ts`, and — if its prefix is new — the `grep` filter in
  `amplify.yml` and the `env` list in `turbo.json`. The existing prefixes are `NEXT_PUBLIC_`, `APP_`,
  `COOKIE_`, `WEB_API_`.
- Fail fast at build. Do not add runtime fallbacks that hide a misconfigured environment; the
  `ConfigurationError` is the intended signal.
- Never commit `.env*` except `.env.example`.

## Exceptions

- `WEB_API_URL` is optional until `cdk-bff-subscriptions` publishes its URL and the proxy is rebuilt;
  server-side code must not assume it is present yet.
- `NEXT_PUBLIC_MOCK_MODE` is inlined at build: changing it in the Amplify console has no effect until the
  next build and is overwritten by the next `cdk deploy`; change `mockMode` in
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts`, deploy, then rebuild.
- `NODE_ENV` defaults to `development` in the subscriptions schema; besides it, only `COOKIE_PREFIX`
  (`avl-`) and `NEXT_PUBLIC_MOCK_MODE` (`false`) have defaults.
- The CDK test that pins the branch variables
  (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts`) matches them as a set
  (`arrayContaining` / `toContainEqual`) since AVL-4, so reordering the `addEnvironment()` calls no
  longer breaks it.

## Related Decisions

- [`decisions/ADR-004-host-frontends-on-amplify-hosting.md`](../../../decisions/ADR-004-host-frontends-on-amplify-hosting.md) —
  Amplify's build-time/runtime variable split is why `.env.production` is written during the build.
- [`patterns/cross-repo-infrastructure-contracts.md`](../../../patterns/cross-repo-infrastructure-contracts.md) —
  the `WEB_API_URL` value will originate in an SSM parameter owned by `cdk-bff-subscriptions`.
- [`decisions/ADR-003-authenticate-with-cognito-managed-login.md`](../../../decisions/ADR-003-authenticate-with-cognito-managed-login.md) —
  why the app has no Cognito configuration: the login is completed by `lambda-auth` behind the proxy.
