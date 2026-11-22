---
type: reference
scope: repo:web-subscriptions
section_path: arc42/§5-building-blocks
last_updated: 2026-11-22
status: needs-review
tags:
  [
    web-subscriptions,
    monorepo,
    turborepo,
    pnpm,
    workspace-graph,
    building-blocks,
  ]
related_docs:
  [
    repos/web-subscriptions/CONTEXT.md,
    repos/web-subscriptions/patterns/design-tokens-pipeline.md,
    repos/web-subscriptions/patterns/env-validation-create-env.md,
    repos/web-subscriptions/patterns/cdk-web-stack.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
    architecture/system-landscape.md,
    methodology/ADR-026-per-repo-architecture-view.md,
  ]
---

# ARCHITECTURE.md — web-subscriptions

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24, updated 2026-09-27 (HEAD
> `e0b3dd3`) and AI-drafted again from the merged code for AVL-3 and AVL-4 on 2026-10-12 (HEAD
> `feab636`); updated on 2026-11-17 from the merged code for AVL-5 and AVL-6 (`a591e7a`: `@repo/core`, the
> app's ports and adapters, the middleware) and on 2026-11-22 from the merged code for AVL-25 (`212641a`:
> the `session` module removed, the mock adapters per module, `/mock/login`, the `dev:remote` proxy);
> awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.

The internal building-block view (arc42 §5, C4 Component level) of `${AVILA_REPOS_ROOT}/web-subscriptions`:
a pnpm/Turborepo monorepo whose workspace graph — two Next.js apps over a small set of shared packages,
plus an independent CDK workspace — is the non-obvious part a newcomer needs before touching it
(ADR-026). Commands, conventions and forbidden actions are in [`CONTEXT.md`](CONTEXT.md); the system it
belongs to and what it talks to are in [`architecture/system-landscape.md`](../../architecture/system-landscape.md);
the hosting topology is in [`infrastructure/frontend-hosting-amplify.md`](../../infrastructure/frontend-hosting-amplify.md).

## Layout

Workspaces are declared in `${AVILA_REPOS_ROOT}/web-subscriptions/pnpm-workspace.yaml` as every folder under
apps and under packages, plus the infra workspace; every internal dependency is `workspace:*` under the `@repo/*` scope.

| Path                   | Workspace             | Responsibility                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ---------------------- | --------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| apps/landing           | `@repo/landing`       | Public, indexable site — since AVL-3 an under-construction page in English with a kudos preview. Port 3000. Its Sign in / Sign up links go to `/api/auth/login` (and `?screen=signup`) on the subscriptions origin (`NEXT_PUBLIC_SUBSCRIPTIONS_URL`), built by `buildAuthUrls()` from `@repo/utils`; in mock mode they point at the subscriptions root. Target: will also read anonymous data from the web API through its own `/api/*` proxy rule (ADR-007).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| apps/subscriptions     | `@repo/subscriptions` | Authenticated area, `noindex`. Port 3001. Since AVL-5 the BFF's browser side, in ports and adapters: `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/middleware.ts` redirects a request without the session cookie to `/api/auth/login`; `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/adapter/inbound` holds the Next.js step guards and the UI forms; `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/adapter/outbound` the BFF adapters (server side to `WEB_API_URL`, browser side to `/api/*`) and, since AVL-25, a mock adapter per port and module over one in-memory store; `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/composition` wires one set per runtime (server, browser), BFF or mock. Pages: `/onboarding/person`, `/onboarding/organization`, and `/mock/login` in mock builds only (`page.mock.tsx`). `/api/*` is the Amplify proxy's, never a Next.js route; under `pnpm dev:remote`, `next dev` rewrites it to `WEB_API_URL` instead (AVL-25). |
| packages/core          | `@repo/core`          | The app's hexagon since AVL-5: domain model, ports and use cases per module, exported per module; since AVL-25 only `onboarding` (`@repo/core/onboarding`: resolve the step from the person lookup, prefill and create the person), the `session` module removed with the polling. No dependencies and no DOM types, so it cannot import Next, React or `fetch`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| packages/ui            | `@repo/ui`            | Chakra UI v3 component library and theme: components, `UIProvider`, colour mode (`next-themes`), toasts, re-exported Chakra primitives. Two entry points (see below).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| packages/design-tokens | `@repo/design-tokens` | Tokens Studio JSON → Style Dictionary → generated TypeScript/CSS in `build/` (git-ignored). The **only package with a build step**.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| packages/utils         | `@repo/utils`         | Framework-agnostic helpers: `createEnv` (Zod-validated env), the `AppError` hierarchy + `ErrorMapper`, `buildCookieName`, `buildAuthUrls`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| packages/types         | `@repo/types`         | Shared domain types (`Subscription`, `Tenant`, `User`, pagination/filter shapes). **Declared but consumed by no app** on 2026-09-24.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| packages/config        | `@repo/config`        | `tsconfig` presets and the `createNextConfig()` factory every app's `next.config.ts` calls.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `infra`                | `@repo/infra`         | AWS CDK v2 (TypeScript, run with `tsx` from `bin/web.ts`) on the `@aws-cdk/aws-amplify-alpha` L2 constructs: one `WebStack` (`ChocalaWeb-<env-slug>`) per AWS account — two Amplify Hosting apps (`chocala-web-<app>-<env-slug>`) with their custom domains, DEV basic auth, the mock-mode flag, SSM outputs — plus a flagged `WebWafStack` (`ChocalaWebWaf-<env-slug>`) in `us-east-1` associating the platform's WAF web ACL. Owns no Cognito resource. Independent of the apps at build time.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| `.github/`             | —                     | Three workflows (`ci.yml`, `deploy-dev.yml`, `deploy-prod.yml`) and a composite `setup` action ([`infrastructure/ci-cd-github-actions.md`](../../infrastructure/ci-cd-github-actions.md)).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `amplify.yml`          | —                     | Amplify Hosting build spec: one application block per `appRoot`, pnpm hoisted through `pnpm_config_node_linker`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| root                   | —                     | `turbo.json` (task graph), `biome.json` (lint/format), `tsconfig.json` (strict + path aliases), `mise.toml` / `.node-version` (toolchain), `.npmrc` (hoisted layout, read by Amplify only), `.envrc` (AWS profile), Husky hooks.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |

Reference the live files rather than this table when in doubt — for example the task graph is
`${AVILA_REPOS_ROOT}/web-subscriptions/turbo.json` and the workspace list is the `pnpm-workspace.yaml`
above (ADR-013).

## How the parts relate

**Dependency direction.** Both apps depend on `@repo/ui` and `@repo/utils` at runtime; the subscriptions
app also depends on `@repo/core`, which depends on nothing; and on
`@repo/config` as a dev dependency (for `next.config.ts` and the `tsconfig` preset). `@repo/ui` is the
only consumer of `@repo/design-tokens`. `@repo/types` has no dependants. `infra` depends on nothing in
the workspace and nothing depends on it — it is co-located because infrastructure and app change together
in one pull request, but it is built, tested and deployed on its own.

```mermaid
graph LR
  landing["apps/landing<br/>@repo/landing"] --> ui["@repo/ui"]
  subs["apps/subscriptions<br/>@repo/subscriptions"] --> ui
  subs --> core["@repo/core<br/>(no dependencies)"]
  landing --> utils["@repo/utils"]
  subs --> utils
  ui --> tokens["@repo/design-tokens<br/>(built: JSON → TS)"]
  landing -. dev .-> config["@repo/config"]
  subs -. dev .-> config
  types["@repo/types<br/>(no dependants)"]
  infra["infra<br/>@repo/infra (CDK)"]
```

**Just-in-Time packages.** `@repo/ui`, `@repo/utils` and `@repo/types` are never compiled on their own:
their `package.json#exports` point at the TypeScript sources under each package's src folder, the root `tsconfig.json` aliases them, and each Next
app transpiles them through the `transpilePackages` list in
`${AVILA_REPOS_ROOT}/web-subscriptions/packages/config/next.config.base.ts`. Consequence: adding a
package means editing both places, and a type error in a package surfaces in the consuming app's build.

**Build order through Turbo.** Every task in `turbo.json` declares `dependsOn: ["^build"]`, so the one
real build — `@repo/design-tokens` generating `build/base/tokens.ts` and `build/dark/tokens.ts` — runs
before `@repo/ui` type-checks, tests or is compiled into an app. Without it the theme has no tokens to
map ([`patterns/design-tokens-pipeline.md`](patterns/design-tokens-pipeline.md)).

**Two entry points of `@repo/ui`.** `@repo/ui` (`${AVILA_REPOS_ROOT}/web-subscriptions/packages/ui/src/index.ts`) starts with `'use client'` and exports
components, providers, toasts and Chakra primitives — safe to _render_ from Server Components. `@repo/ui/theme`
(`${AVILA_REPOS_ROOT}/web-subscriptions/packages/ui/src/theme.ts`) has no React and no client directive: `theme`, `themeConfig` and tenant helpers, for
Server Components and config files. Importing the client entry from a server-only module is a mistake
the boundary below guards against.

**Configuration flow.** Each app declares its environment once with `createEnv()` and a Zod schema
(`${AVILA_REPOS_ROOT}/web-subscriptions/apps/landing/src/lib/env.ts`,
`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/config/env.ts`); the CDK stack
(`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`) injects variables with exactly
those names into each Amplify branch; `amplify.yml` copies them into `.env.production` for SSR. The three
files are coupled by name only ([`patterns/env-validation-create-env.md`](patterns/env-validation-create-env.md)).

**Landed, and still target.** The base commit (`fe564da`) applied the definitive views on the
`infra` side without touching the package structure: the `/api/*` proxy as an **Amplify Hosting
rewrite rule** on the subscriptions app (`/api/<*>` → the web API URL read from SSM, status `200`, behind
`webApi.enabled`), the same URL reaching the SSR code as `WEB_API_URL`, and a second `WebWafStack` in
`us-east-1` (behind `waf.enabled`; named `WebEdgeStack` until commit `e0b3dd3`) associating the
platform-owned WAF web ACL with both apps. The AVL-4 rebuild on the alpha L2 constructs (2026-10-12)
kept the WAF stack but **dropped the proxy rule, `WEB_API_URL` and the `webApi` flag**; they return,
rewritten on the alpha, once `cdk-bff-subscriptions` publishes its URL. The former `WebAuthClient` construct, its
`web/cognito/client-id` output and every `COGNITO_*` variable are gone — the web's Cognito client is a
confidential client owned by `cdk-bff-subscriptions`, and a template test asserts the stack has no Cognito
resource. The six commits that followed (to HEAD `e0b3dd3`, 2026-09-27) touched only the CDK workspace,
`amplify.yml`, `.npmrc` and the workflows: custom domains on in both environments, basic auth on the
DEV branches, the hoisted pnpm layout for Amplify builds, and the tag-only production release. AVL-3
changed the landing and the shared packages (palette in the design tokens, `buildAuthUrls`, mock mode);
AVL-4 rebuilt `infra` and moved every test into folders that mirror the source. Still target, not in
code: the `/api/*` proxy rule and the **session middleware** in apps/subscriptions that redirects requests without
the `__Host-avl-session` cookie to `/api/auth/login`
([ADR-003](../../decisions/ADR-003-authenticate-with-cognito-managed-login.md)).

## Boundaries that must not break

| Invariant                                                                                                                                         | Where it is enforced                                                                                                                                                                   |
| ------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Apps import components only from `@repo/ui`, never `@chakra-ui/react` directly                                                                    | Convention only (`CLAUDE.md`); no lint rule today                                                                                                                                      |
| Components use semantic tokens (`bg.canvas`, `fg.muted`, …), never hardcoded colours; brand values live in the token JSON, not in `base-theme.ts` | Convention + Storybook a11y addon; `${AVILA_REPOS_ROOT}/web-subscriptions/.claude/skills/design-tokens-workflow/SKILL.md` describes the check                                          |
| Server-only config imports `'server-only'`; `NEXT_PUBLIC_*` referenced one by one                                                                 | `server-only` package throws if a client bundle imports the module; Next inlining requires the literal reference                                                                       |
| Variable names in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` match each app's `createEnv()` schema                     | A CDK test asserts the branch variables (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts`); the app build fails on a missing required variable              |
| `@repo/design-tokens` builds before `@repo/ui`                                                                                                    | `turbo.json` `^build`                                                                                                                                                                  |
| The CDK stacks create no Cognito resource (no pool, no client, no `COGNITO_` string) and no WAF web ACL, and never embed the GitHub token         | Template assertions in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts` and `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-waf-stack.test.ts` |
| DEV branches carry basic auth read from SSM; PROD branches carry none; the domains leave the certificate to Amplify; no PR previews               | Template assertions in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts`                                                                                     |
| Strict TypeScript across every workspace; Biome as the single style authority                                                                     | `tsc --noEmit` per workspace (`pnpm type-check`), `biome ci` in CI, `lint-staged` pre-commit                                                                                           |
| 80% coverage on lines, branches, functions and statements                                                                                         | `vitest` thresholds in each workspace's `vitest.config.ts` (packages/ui, packages/utils, `infra`)                                                                                      |

The first two rows have no mechanical backstop — a reviewer has to catch them. Whether to add a Biome
restriction on `@chakra-ui/react` imports in the apps is not decided.

## Related decisions

- [`decisions/ADR-004-host-frontends-on-amplify-hosting.md`](../../decisions/ADR-004-host-frontends-on-amplify-hosting.md) —
  why the apps are Next.js 15 on Amplify Hosting (SSR), which fixes the Next/TypeScript pins and the
  shape of the `infra` workspace.
- [`decisions/ADR-003-authenticate-with-cognito-managed-login.md`](../../decisions/ADR-003-authenticate-with-cognito-managed-login.md) —
  why apps/subscriptions is a backend-for-frontend whose login is completed by `lambda-auth` with a
  confidential client behind the `/api/*` proxy, why the browser holds only a session cookie, and why the
  User Pool and — in the target — the app client live outside this repository.
- [`patterns/cdk-web-stack.md`](patterns/cdk-web-stack.md) — the mechanism of the `infra` workspace.
