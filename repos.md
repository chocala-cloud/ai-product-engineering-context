---
type: reference
scope: system-wide
section_path: arc42/§1-§5
last_updated: 2026-12-13
status: needs-review
tags: [repositories, services, system-map, registry]
related_docs:
  [
    methodology/ADR-013-content-origin.md,
    methodology/ADR-024-env-anchored-repo-references.md,
    repos/README.md,
    architecture/README.md,
    architecture/system-landscape.md,
    patterns/cross-repo-infrastructure-contracts.md,
    repos/cdk-bff-subscriptions/CONTEXT.md,
    repos/cdk-modulith-core/CONTEXT.md,
    infrastructure/serverless-backend.md,
    flows/sign-in.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
  ]
---

# Repositories Map

The map of every service and repository in the system (arc42 §1 + §5) — the entry point for understanding "what exists and what talks to what". Each entry is a short, high-signal summary; implementation-level guidance for a repo lives in `repos/<service>/CONTEXT.md` ([ADR-009](methodology/ADR-009-context-md-agent-skills.md)).

**API contracts are referenced, never duplicated.** Each service points to its authoritative contract (OpenAPI/Swagger URL, `.proto`, GraphQL schema, route config) — this repo never holds a copy ([`methodology/ADR-013-content-origin.md`](methodology/ADR-013-content-origin.md)).

**Which version an environment runs is not recorded here.** Each entry says how a repository is deployed;
which tag production runs is answered by that repository's release tags
([`methodology/ADR-018-versioning-main-source-of-truth.md`](methodology/ADR-018-versioning-main-source-of-truth.md)).

**Where the repos live.** Code is referenced by an **env-anchored path** — `${AVILA_REPOS_ROOT}/<repo>/…`, never a relative path ([ADR-024](methodology/ADR-024-env-anchored-repo-references.md)). Define **`AVILA_REPOS_ROOT`** — the local folder that holds the organization's repositories side by side, one directory per repository, named exactly as on GitHub (see `dotenvs/local/example.env` / `.envrc` / `make require-env`); references like `${AVILA_REPOS_ROOT}/web-subscriptions` then resolve **without any clone/pull/online/MCP** ([ADR-019](methodology/ADR-019-discoverability.md)). GitHub has no nested groups, so the layout is **flat**: the directory name _is_ the repository name. Canonical remotes (setup only): `git@github.com:chocala-cloud/<repo>.git`. The GitHub organization was named `avila-labs-dev` until 2026-12-01 (AVL-50); older commits and links still carry that name.

**This file is the registry.** Every repository has a level-3 heading of the exact form ### `<repo>` — one inline-code span holding the repository name as it appears on GitHub. `_ci/validate_repo_refs.py` reads those headings to learn which names denote a source repository, so a repository-relative path that starts with a registered name and lacks the `${AVILA_REPOS_ROOT}/` prefix is flagged anywhere in the canonical docs. A repository that is not registered here is invisible to the validator: **register it first**, then reference it ([ADR-024](methodology/ADR-024-env-anchored-repo-references.md)).

## Service entry format

For each service, capture:

- **Name** — canonical repository name.
- **Responsibility** — one or two sentences: what it owns.
- **Protocol / role** — how it is reached and how it talks to others (gRPC, GraphQL, REST, events).
- **Contract** — link to the authoritative contract (live Swagger/OpenAPI URL, `.proto` path, GraphQL schema, or gateway route config). _Referenced, not copied._
- **CONTEXT.md** — link to `repos/<service>/CONTEXT.md` for implementation guidance.

---

## Services

Owned services/repositories (external systems are in [`integrations/`](integrations/README.md); the
"what talks to what" picture is in [`architecture/system-landscape.md`](architecture/system-landscape.md)).
Repositories do not share infrastructure values through CloudFormation exports: the contract between them
is SSM Parameter Store, and each resource is owned by the repository that controls its lifecycle
([`patterns/cross-repo-infrastructure-contracts.md`](patterns/cross-repo-infrastructure-contracts.md)).

### `web-subscriptions`

- **Responsibility:** The **frontend monorepo** (Turborepo + pnpm): the public **landing** site and the authenticated **subscriptions** area, both Next.js 15.5 apps rendered server-side, plus the shared UI library, design-token pipeline and utilities they build on. It also carries its **own CDK stacks** — `ChocalaWeb-<env-slug>` per AWS account, plus a flagged `ChocalaWebWaf-<env-slug>` in `us-east-1` — that provision the two Amplify Hosting apps, their **custom domains** (on in both environments), **basic auth on the dev branches**, the association of the platform's **WAF** web ACL (behind `waf.enabled`). It owns **no Cognito resource**: the web's client is a confidential client of `cdk-bff-subscriptions`, where `lambda-auth` completes the login. Since AVL-5 it owns the **session middleware** (`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/middleware.ts`: a request without the `__Host-avl-session` cookie is redirected to `/api/auth/login` with its `returnTo`; no token ever reaches the browser) and the subscriptions app's **`/api/*` proxy rule** towards the web entry of `cdk-bff-subscriptions`, behind `webApi.enabled` — **on in both environments** since `9d8a49e` (2026-11-08). The subscriptions app is ports and adapters: the `@repo/core` package holds the onboarding use cases (since AVL-25 the step comes from `GET /v1/people/me`, and the `session` module and its polling are gone), and the app holds the BFF and mock adapters ([`repos/web-subscriptions/ARCHITECTURE.md`](repos/web-subscriptions/ARCHITECTURE.md)). The landing's own proxy rule is still target. **Deployed** to dev on every merge and to prod from a `v*.*.*` tag.
- **Protocol / role:** HTTPS to browsers at `<zone>` and `app.<zone>`, served by Amplify Hosting (Amplify's native WAF is the target; not associated yet). Target: the landing site gets its own `/api/*` proxy rule to the web API for anonymous data (which routes is open — [ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)); the platform's Amplify web ACL, associated with both apps, inserts the web API's origin header ([ADR-010](decisions/ADR-010-waf-per-entry.md)). The subscriptions app is a **backend-for-frontend**: with no session it redirects to `/api/auth/login` on its own origin, the `/api/*` proxy carries the **browser's** calls to the web API entry, and Cognito managed login renders the sign-in ([ADR-003](decisions/ADR-003-authenticate-with-cognito-managed-login.md)). Its **server-side rendering** calls the web API directly at `WEB_API_URL` (the `execute-api` URL), forwarding the request's `Cookie` header, so SSR reads never pass through the proxy ([ADR-016](decisions/ADR-016-nextjs-server-is-the-web-view-bff.md)). The journey is [`flows/sign-in.md`](flows/sign-in.md). Landscape: [`architecture/system-landscape.md`](architecture/system-landscape.md).
- **Contract:** No API is exposed. Its cross-repo contract is the set of SSM parameters it **publishes** (`/avila-labs/<env-slug>/web-subscriptions/chocala-web-<app>-<env-slug>/amplify-app-id`, `/avila-labs/<env-slug>/web-subscriptions/chocala-web-<app>-<env-slug>/url` — `cdk-bff-subscriptions` reads the subscriptions URL for its Cognito callback and logout) and, behind flags, **reads** (`/avila-labs/<env-slug>/cdk-bff-subscriptions/api-url` from `cdk-bff-subscriptions`, flag `webApi` on in both environments; `/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn` from platform infrastructure; in dev the hand-made basic-auth `String` parameters) — see [`patterns/cross-repo-infrastructure-contracts.md`](patterns/cross-repo-infrastructure-contracts.md); the authoritative list is `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` (referenced, not copied).
- **CONTEXT.md:** [`repos/web-subscriptions/CONTEXT.md`](repos/web-subscriptions/CONTEXT.md) · internal building blocks in [`repos/web-subscriptions/ARCHITECTURE.md`](repos/web-subscriptions/ARCHITECTURE.md).

### `cdk-platform-infra`

- **Responsibility:** The **shared platform base** in AWS CDK (**Python 3.14** since AVL-47, `uv`) — everything more than one repository depends on and no single application should own. **In code and deployed (re-read 2026-10-12):** the `Platform-<env-slug>` stack per account, which imports the Route 53 hosted zones (`chocala.cloud` in the production account, `dev.chocala.cloud` in the DEV account — created by hand, [ADR-011](decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)), writes the NS delegation of the dev zone in prod, and publishes the zone ID and name; the `PlatformGlobal-<env-slug>` stack in `us-east-1` with the **ACM wildcard certificate**, the web entry's **origin-verify secret** and — behind a switch that is off in both environments — the **Amplify WAF web ACL and IP sets** that the web associates, which insert the origin header ([ADR-010](decisions/ADR-010-waf-per-entry.md)); and the `PlatformAuth-<env-slug>` stack with the Cognito **User Pool**, its managed-login domains (custom domain `auth.<zone>` on) and the zone's SES identity, publishing the `cognito/*` parameters (AVL-2 to AVL-4). Since AVL-5 (2026-11-08) the User Pool's logical ID is `ChocalaWebUserPool`: the change created a **new** pool and left the old one orphaned (`RETAIN`), so `cognito/user-pool-id`, `user-pool-arn` and `issuer-url` changed value; and the `PlatformBus-<env-slug>` stack holds the **platform event bus** `chocala-web-event-bus-<env-slug>` (a classic EventBridge custom bus, because Pipes cannot target the newer kind), publishing `/avila-labs/<env-slug>/cdk-platform-infra/events/bus-arn` for `cdk-modulith-core`'s domain events. Since AVL-27 `GithubAccessPlatform-<env-slug>` holds the GitHub Actions deploy and diff roles, and since AVL-26 (`4a7036f`, 2026-11-22) the pool's email goes through **SES** in both environments — MAIL FROM `mail.<zone>`, SPF and DMARC; production with SES production access, development in the SES sandbox — and a `PlatformCloudWatch-<env-slug>` stack draws the email dashboard. `main` at `d89e9fb`, read on 2026-12-01 (AVL-47 changed no stack). The serverless API itself is **not** here: per the ownership table fixed on 2026-09-24 it belongs to `cdk-bff-subscriptions` (web entry, below) and to the public-entry and backend-services repositories listed under _Planned repositories_ ([`architecture/system-landscape.md`](architecture/system-landscape.md)).
- **Protocol / role:** No runtime protocol of its own — it provisions DNS (Route 53) and identity (the Cognito User Pool, whose managed login serves at `auth.<zone>`). Deployed by GitHub Actions since AVL-27: dev on every push to `main`, production from a `v*.*.*` tag the owner pushes; a destructive change is deployed by the owner from a workstation ([`infrastructure/ci-cd-github-actions.md`](infrastructure/ci-cd-github-actions.md)).
- **Contract:** **Publishes** `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id` and `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-name` (no consumer yet; deployed under the pre-2026-10-08 names `/avila-labs/<env>/dns/…`, renamed on its own branch), and later the Cognito, certificate and WAF parameters — including `/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-secret-name`, the name of the web entry's origin secret, a recorded Secrets Manager exception ([`patterns/cross-repo-infrastructure-contracts.md`](patterns/cross-repo-infrastructure-contracts.md)); the authoritative paths are written inline in `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py` and pinned by `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_stack.py`. Exposes no API.
- **CONTEXT.md:** [`repos/cdk-platform-infra/CONTEXT.md`](repos/cdk-platform-infra/CONTEXT.md) · the stack mechanism in [`repos/cdk-platform-infra/patterns/platform-stack.md`](repos/cdk-platform-infra/patterns/platform-stack.md).

### `cdk-bff-subscriptions`

- **Responsibility:** The **web entry of the platform API** and the **auth component** every API entry
  reuses: the backend half of the web's backend-for-frontend. In code on `main` at `f350fb8` (read on
  2026-12-01; built under AVL-5, AVL-6, AVL-10 to AVL-17, AVL-19, AVL-44 and AVL-47, which changed the
  tests, the rules and the functions' test seams, not the stacks). The release workflows deploy it to both environments; the
  production rebuild of 2026-11-23 is recorded in
  [`risks/identity-cutover-interim-gaps.md`](risks/identity-cutover-interim-gaps.md). It owns:
  - the API Gateway **HTTP API · web** `bff-subscriptions-<env-slug>`, on its default `execute-api` URL,
    with no custom domain and no CloudFront ([ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md));
  - the **`auth` function** (`lambda-auth`), one function behind the five `/auth/*` routes since AVL-10
    and `GET /v1/identities/me` since AVL-17:
    the OAuth 2.0 authorization code + PKCE client of Cognito managed login with the web's
    **confidential** app client;
  - the **session authorizer** `session`, which turns the `__Host-avl-session` cookie into the user
    context `{ identityId, personId? }`, is cached per cookie (AVL-14) and revalidates the session with
    Cognito once an hour;
  - the **identity mapping** since AVL-16: the `identities` table, and the identity created in-process by
    the callback with the email of the ID token (AVL-17), in the `auth` workspace module that other
    entries reuse
    ([ADR-017](decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decisions 6b
    and 6j);
  - the DynamoDB **`sessions`** table, the KMS key that encrypts refresh tokens, and the login-state
    secret that seals the `__Host-avl-login` cookie;
  - the web's Cognito app client (`RETAIN` since AVL-12; its URLs derived from the zone name since
    AVL-13, plus a `localhost` callback and logout URL in dev only since AVL-44), its managed-login
    branding and its secret in Secrets Manager
    ([ADR-003](decisions/ADR-003-authenticate-with-cognito-managed-login.md));
  - the `$default` stage (throttling, access logs), the alarms and their SNS topic, a CloudWatch
    dashboard, and the GitHub Actions deploy and diff roles.

  **Not built yet:** the origin authorizer (ticket AVL-36), and the organization authorizer with the
  `X-Org` resolution of [ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md) (ticket
  AVL-18).

  **Naming history.** Named `bff-subscriptions` until 2026-09-29, then `bff-web`, and since 2026-10-18
  `cdk-bff-subscriptions`, the name the author gave the repository on GitHub.

- **Protocol / role:** HTTPS, never called by a browser directly.
  - The **browser** calls `/api/…` on `app.<zone>`, and the subscriptions app's Amplify `/api/*` rule
    forwards the request to the `execute-api` URL. The cookies stay same-origin and there is no CORS.
  - The subscriptions app's **server-side rendering** calls the `execute-api` URL directly
    (`WEB_API_URL`), forwarding the request's `Cookie` header
    ([ADR-016](decisions/ADR-016-nextjs-server-is-the-web-view-bff.md)).
  - Other repositories attach their routes to this API and its authorizer (ADR-007 decision 2, ADR-017
    decision 6e).
  - No route checks an origin header today: the Amplify WAF and its origin verification are off in both
    environments ([`risks/waf-activation-not-end-to-end.md`](risks/waf-activation-not-end-to-end.md)).
  - The journey is [`flows/sign-in.md`](flows/sign-in.md).
- **Contract:**
  - **Routes it serves itself:** `GET /auth/login`, `GET /auth/callback`, `GET /auth/session`,
    `POST /auth/refresh` and `POST /auth/logout`, with no authorizer; and `GET /v1/identities/me`,
    behind the `session` authorizer, from the identity row (AVL-17). Since AVL-25 the web calls only
    `login`, `callback` and `logout` of the `/auth/*` routes: the authorizer renews the tokens inline, and
    the onboarding step comes from `GET /v1/people/me`. It registers no route of another
    repository since AVL-17.
  - **SSM — publishes:** `/avila-labs/<env-slug>/cdk-bff-subscriptions/api-url`, read by
    `web-subscriptions` for its proxy rule and `WEB_API_URL`; and, since AVL-15,
    `/avila-labs/<env-slug>/cdk-bff-subscriptions/web-api/api-id` and
    `/avila-labs/<env-slug>/cdk-bff-subscriptions/web-api/session-authorizer-id`, read by
    `cdk-modulith-core` to register its own routes.
  - **Secrets Manager:** `avila-labs/<env-slug>/cdk-bff-subscriptions/cognito/client-secret` and
    `avila-labs/<env-slug>/cdk-bff-subscriptions/login-state-secret`, read only by its own functions.
  - **SSM — reads** at deploy time: the platform's `cognito/user-pool-id`, `cognito/domain`,
    `cognito/issuer-url` and `dns/zone-name`; nothing of `cdk-modulith-core` since AVL-17. Its unused
    migration script still reads the modulith's `identity/identities-table-arn`, which AVL-23 removed from
    the modulith's code; no migration was needed (the owner, 2026-11-22), and `cdk-bff-subscriptions#24`,
    still open, removes the script.

  The authoritative list is `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/README.md` and the stacks under
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks` (referenced, not copied); the cross-repository
  rule is [`patterns/cross-repo-infrastructure-contracts.md`](patterns/cross-repo-infrastructure-contracts.md).

- **CONTEXT.md:** [`repos/cdk-bff-subscriptions/CONTEXT.md`](repos/cdk-bff-subscriptions/CONTEXT.md) ·
  stacks and modules in [`repos/cdk-bff-subscriptions/ARCHITECTURE.md`](repos/cdk-bff-subscriptions/ARCHITECTURE.md).

### `cdk-modulith-core`

- **Responsibility:** The **domain-services repository**: one repository, independent modules. It exists
  on GitHub as `chocala-cloud/cdk-modulith-core` (`main` at `ebe5f03`, read on 2026-12-13; built under
  AVL-5, AVL-20, AVL-21, AVL-23, AVL-24, AVL-32, AVL-45, AVL-48, AVL-30, AVL-75 and AVL-76) and holds the
  `person` module, `organizations` (AVL-30) and the catalogue module `catalog` (AVL-75); AVL-23 removed the `identity` module once the BFF owned
  identities. The other planned services (subscriptions, billing, kudos) become modules here
  ([ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 12).
  - It is a `uv` workspace on Python 3.14, with one package per module under `modules/` and one CDK
    stack pair per module (`ModulithCorePersonData-<env-slug>` and `ModulithCorePerson-<env-slug>`,
    `ModulithCoreOrganizationsData-<env-slug>` and `ModulithCoreOrganizations-<env-slug>`; the catalog has only `ModulithCoreCatalog-<env-slug>`, since it has no table), plus
    `ModulithCoreCloudWatch-<env-slug>` (a dashboard of every function, AVL-32) and
    `GithubAccessModulithCore-<env-slug>` (the GitHub Actions roles, AVL-24).
  - Every table (`persons`; `organizations`, `organizationSlugs`, `members`, `subscriberCounters`) has
    deletion protection, point-in-time recovery and `RETAIN`.
  - The `person` module serves its HTTP routes from **one function** with a Powertools router (AVL-20,
    ADR-017 decision 6f). Creating a person is one idempotent conditional write on the `personId` derived
    from the caller's `identityId` (AVL-21), and `GET /v1/people/me` reads it back with one strongly
    consistent read (AVL-45).
  - The `organizations` module creates an organization, its slug, its first `ORG_ADMIN` member and its
    free-organization count in one transaction, checks a slug, and lists a person's organizations, from
    one function that reads the creator's person through the person module's internal client (AVL-30).
  - The `catalog` module serves the categories of group and their kinds, the values and the plans with
    their entitlements from constants in code, from one function with no data permission (AVL-75).
  - The `person` module emits no event since AVL-21 (ADR-017 decision 6c): the `persons` stream, the
    pipe, the `person.created` event, its queue and `link_person_to_identity` were removed. The
    `organizations` module emits `organization.created` from its table's stream through a pipe (AVL-30).
- **Protocol / role:** It exposes no API of its own. The `person` module registers `POST /v1/people`
  (AVL-20) and `GET /v1/people/me` (AVL-45) on the BFF's web HTTP API, behind the session authorizer,
  from the IDs the BFF publishes; the `organizations` module registers `POST /v1/organizations`,
  `GET /v1/organizations/slugs/{slug}` and `GET /v1/people/me/organizations` (AVL-30), and the `catalog` module registers `GET /v1/organizations/categories`,
  `GET /v1/values` and `GET /v1/plans` the same way (AVL-75). CI runs on every pull request, and GitHub Actions deploys dev on every push to
  `main` and production from a `v*.*.*` tag, through GitHub OIDC (AVL-24); destructive changes are
  deployed by the owner from a workstation.
- **Contract:** Since AVL-30 it publishes `organizations/organizations-table-arn`,
  `organizations/organization-slugs-table-arn` and `organizations/members-table-arn` for the authorizers
  (from AVL-23, which removed the identity module's three parameters, until AVL-30 it published nothing).
  It reads the BFF's `web-api/api-id` and `web-api/session-authorizer-id`, and `cdk-platform-infra`'s
  `events/bus-arn` for the organizations pipe. The response bodies of its routes are defined in
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/person/src/modulith_core/person/adapter/inbound/http/person_body.py`,
  the routes and their parameters in `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/person_stack.py`,
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/organizations_stack.py` (with the shape of
  `organization.created`) and `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/catalog_stack.py`, the catalogue's content in
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/catalog/src/modulith_core/catalog/domain/model/catalog.py`,
  and module boundaries are checked by `${AVILA_REPOS_ROOT}/cdk-modulith-core/.importlinter`.

- **CONTEXT.md:** [`repos/cdk-modulith-core/CONTEXT.md`](repos/cdk-modulith-core/CONTEXT.md) · modules,
  stacks and artifacts in [`repos/cdk-modulith-core/ARCHITECTURE.md`](repos/cdk-modulith-core/ARCHITECTURE.md).

## Planned services (modules and repositories not built yet)

The target architecture fixed on 2026-09-24 and the decisions of 2026-09-28/29 ([ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md), [ADR-013](decisions/ADR-013-onboarding-user-driven-free-tier.md), [ADR-014](decisions/ADR-014-subscriptions-and-billing-boundary.md)) assign seven more code bases. Two of them are built: `svc-person` as the `person` module of `cdk-modulith-core`, and `svc-identity` as the auth component of `cdk-bff-subscriptions` (AVL-16), not as a module — the modulith's `identity` module was removed by AVL-23. Their rows below say what is built and what is still target (reconciled by AVL-29 on 2026-11-22). `svc-organizations` is built in part (AVL-30, 2026-12-13), and the catalogue module, added on 2026-12-12 ([ADR-014](decisions/ADR-014-subscriptions-and-billing-boundary.md) decision 9), is built too (AVL-75).

**Where they live (decided 2026-10-18, replacing "one repository per stack" of 2026-09-29).**

- **The domain services share one repository**, `cdk-modulith-core` (registered above). It is a `uv`
  workspace with one package and one CDK stack pair per module, each deployed on its own.
- **The separation between services is kept** by their stacks, tables, IAM, the SSM and event
  contracts, and an import-linter `independence` contract
  ([ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 12).
- **The public API entry keeps a repository of its own**, like `cdk-bff-subscriptions` for the web.

The `svc-*` names below are service (package and stack) names, not repository names: every domain service is a module of `cdk-modulith-core` (package `modulith_core.<module>`, its own stacks), with the functions [ADR-017](decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) defines and its own DynamoDB tables ([`patterns/dynamodb-table-per-entity.md`](patterns/dynamodb-table-per-entity.md)). The `svc-*` names are working names. They are listed here in prose, **without** a level-3 ``### `<repo>` `` heading on purpose: the validator derives repository names from those headings, so each one is registered as a service entry above only once it exists on GitHub. Decisions: [ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md), [ADR-009](decisions/ADR-009-authorization-with-cedar-policies.md), [ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md), [ADR-014](decisions/ADR-014-subscriptions-and-billing-boundary.md).

| Planned service         | Will own                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | Open                                                                                                    |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------- |
| **`svc-identity`**      | **Built as the auth component of `cdk-bff-subscriptions`** (AVL-16, AVL-17), not as a module: the `identities` table (the only place a Cognito `sub` is stored), the identity created in-process at the first login with its derived `personId`, the email and `emailVerified` of the ID token, and `GET /v1/identities/me`. The mobile entry's authorizer reuses the same `auth` library in-process ([ADR-017](decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) 6j). Still target: linking a second sign-in method in Cognito on request.                                                                | Verification of Cognito's on-request linking (ADR-012 open item 3).                                     |
| **`svc-person`**        | **Built** as the `person` module of `cdk-modulith-core`: the `persons` table, `POST /v1/people` and `GET /v1/people/me` (AVL-20, AVL-21, AVL-45). Updating one's own person is not named yet. Emits no event since AVL-21.                                                                                                                                                                                                                                                                                                                                                                                                           | Final name; the profile fields collected after onboarding (ADR-013).                                    |
| **`svc-catalog`**       | **Built** as the `catalog` module of `cdk-modulith-core` (AVL-75): the categories of group and their kinds, the values and the plans with their `entitlements`, as constants in code, with no table; `GET /v1/organizations/categories`, `GET /v1/values`, `GET /v1/plans`; read by other modules through its internal client. Emits no event.                                                                                                                                                                                                                                                                                       | The order of a category's values; a table, once the content is edited without a deploy.                 |
| **`svc-organizations`** | **Built in part** as the `organizations` module of `cdk-modulith-core` (AVL-30): the `organizations`, `organizationSlugs`, `subscriberCounters` and `members` tables, `POST /v1/organizations`, `GET /v1/organizations/slugs/{slug}` and `GET /v1/people/me/organizations` (it was `/v1/me/memberships` until 2026-12-11). Still target: the `invitations` table and the invitation routes (AVL-71); emits `organization.created` (`member.created` only once a consumer needs it, decided 2026-12-13). Publishes its table ARNs to SSM for both entries' authorizers.                                                               | Final name; the role vocabulary and `status` values (ADR-012 open items 1–2).                           |
| **`svc-subscriptions`** | The `subscriptions` table (one current row per organization, keyed by `orgId`; `FREE` provisioned from `organization.created`), each subscription's `entitlements` read from the catalogue module, `GET /v1/subscription`; consumes `organization.created` and `billing.*`, emits `subscription.changed`. Exists from the first organization.                                                                                                                                                                                                                                                                                        | Where a plan change takes effect; history of replaced subscriptions (ADR-014 open items 2 and 4).       |
| **`svc-billing`**       | The `billing` table (`externalId` to the payment engine's customer), checkout and portal sessions, the engine's webhook (signature-verified, idempotent), the engine's secrets; emits `billing.*` events. Created with the first paid plan.                                                                                                                                                                                                                                                                                                                                                                                          | The payment engine and its `integrations/` document (ADR-014 open item 1).                              |
| **`svc-kudos`**         | The kudos tables (`kudos`, `likes`, `highFives`, `comments`, `values`, `kudosSettings`, `quotaUsage`, `memberStats`, `topKudos`, `processedEvents`); the kudos routes (send, feed, received and given, reactions, comments, values, kudos settings, rankings); the `organization.created` consumer that provisions the default kudos settings (10 kudos a month, and the starting values of the group's category read from the catalogue module); the stream consumer that precomputes rankings. Reads `members` read-only through the ARN `svc-organizations` publishes ([ADR-015](decisions/ADR-015-kudos-service-and-tables.md)). | Final name; route names and who administers values, settings and comments (ADR-015 open items 2 and 5). |
| **Public API entry**    | **For the mobile app only, built with it.** The CloudFront + WAF distribution at `api.<zone>` adding `x-origin-verify`; the API Gateway **HTTP API · public** (no default endpoint); one Lambda **authorizer** that checks the header, validates Bearer tokens, resolves `sub` → identity → person and `X-Org` → membership, and builds the same user context as the web.                                                                                                                                                                                                                                                            | Name, when the mobile app starts. How the mobile app signs in (ADR-007 open item 4).                    |

Business domains beyond these (the subscriptions product itself) follow the same shape — one `svc-*` service per domain, a module of `cdk-modulith-core`, registering its own routes (in the web API now, in the public API once it exists) and evaluating Cedar in-process ([ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md), [ADR-009](decisions/ADR-009-authorization-with-cedar-policies.md)); how a service registers its routes is still open.

## System overview

The **C4 Context + Container views** (every component and how data flows between them, current versus
target) live in the dedicated system **architecture overview** — [`architecture/system-context.md`](architecture/system-context.md)
(§3, the system and its actors) and [`architecture/system-landscape.md`](architecture/system-landscape.md)
(§5, the containers and how they connect) — not in this index ([ADR-023](methodology/ADR-023-system-architecture-overview.md)).
Deployment topology is in [`infrastructure/`](infrastructure/README.md).
