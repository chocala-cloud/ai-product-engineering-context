---
type: reference
scope: system-wide
section_path: arc42/§1-§5
last_updated: 2026-11-17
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
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
  ]
---

# Repositories Map

The map of every service and repository in the system (arc42 §1 + §5) — the entry point for understanding "what exists and what talks to what". Each entry is a short, high-signal summary; implementation-level guidance for a repo lives in `repos/<service>/CONTEXT.md` ([ADR-009](methodology/ADR-009-context-md-agent-skills.md)).

**API contracts are referenced, never duplicated.** Each service points to its authoritative contract (OpenAPI/Swagger URL, `.proto`, GraphQL schema, route config) — this repo never holds a copy ([`methodology/ADR-013-content-origin.md`](methodology/ADR-013-content-origin.md)).

**Where the repos live.** Code is referenced by an **env-anchored path** — `${AVILA_REPOS_ROOT}/<repo>/…`, never a relative path ([ADR-024](methodology/ADR-024-env-anchored-repo-references.md)). Define **`AVILA_REPOS_ROOT`** — the local folder that holds the organization's repositories side by side, one directory per repository, named exactly as on GitHub (see `dotenvs/local/example.env` / `.envrc` / `make require-env`); references like `${AVILA_REPOS_ROOT}/web-subscriptions` then resolve **without any clone/pull/online/MCP** ([ADR-019](methodology/ADR-019-discoverability.md)). GitHub has no nested groups, so the layout is **flat**: the directory name _is_ the repository name. Canonical remotes (setup only): `git@github.com:avila-labs-dev/<repo>.git`.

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

- **Responsibility:** The **frontend monorepo** (Turborepo + pnpm): the public **landing** site and the authenticated **subscriptions** area, both Next.js 15.5 apps rendered server-side, plus the shared UI library, design-token pipeline and utilities they build on. It also carries its **own CDK stacks** — `ChocalaWeb-<env-slug>` per AWS account, plus a flagged `ChocalaWebWaf-<env-slug>` in `us-east-1` — that provision the two Amplify Hosting apps, their **custom domains** (on in both environments), **basic auth on the dev branches**, the association of the platform's **WAF** web ACL (behind `waf.enabled`). It owns **no Cognito resource**: the web's client is a confidential client of `cdk-bff-subscriptions`, where `lambda-auth` completes the login. Per the ownership table fixed on 2026-09-24 it will also own the **session middleware** (`__Host-avl-session` cookie, no tokens in the browser), not written yet, and the **`/api/*` proxy rule** towards the web entry of `cdk-bff-subscriptions`, which the L1 stack had behind `webApi.enabled` and the AVL-4 rebuild on the Amplify alpha constructs (2026-10-12) has not carried over yet — see [`patterns/cross-repo-infrastructure-contracts.md`](patterns/cross-repo-infrastructure-contracts.md). **Deployed** to dev (on merge) and prod (latest tag `v0.1.2`), recreated under the environment-slug names on 2026-10-12.
- **Protocol / role:** HTTPS to browsers at `<zone>` and `app.<zone>`, served by Amplify Hosting (Amplify's native WAF is the target; not associated yet). Target: the landing site gets its own `/api/*` proxy rule to the web API for anonymous data (which routes is open — [ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)); the platform's Amplify web ACL, associated with both apps, inserts the web API's origin header ([ADR-010](decisions/ADR-010-waf-per-entry.md)). The subscriptions app is a **backend-for-frontend**: with no session it redirects to `/api/auth/login` on its own origin, the `/api/*` proxy carries the browser's calls to the web API entry, and Cognito managed login renders the sign-in ([ADR-003](decisions/ADR-003-authenticate-with-cognito-managed-login.md) — the proxy rule is in code behind a flag; the session middleware is not written yet). Landscape: [`architecture/system-landscape.md`](architecture/system-landscape.md).
- **Contract:** No API is exposed. Its cross-repo contract is the set of SSM parameters it **publishes** (`/avila-labs/<env-slug>/web-subscriptions/chocala-web-<app>-<env-slug>/amplify-app-id`, `/avila-labs/<env-slug>/web-subscriptions/chocala-web-<app>-<env-slug>/url` — `cdk-bff-subscriptions` reads the subscriptions URL for its Cognito callback and logout) and, behind flags, **reads** (`/avila-labs/<env-slug>/cdk-bff-subscriptions/api-url` from `cdk-bff-subscriptions`; `/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn` from platform infrastructure; in dev the hand-made basic-auth `String` parameters) — see [`patterns/cross-repo-infrastructure-contracts.md`](patterns/cross-repo-infrastructure-contracts.md); the authoritative list is `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` (referenced, not copied).
- **CONTEXT.md:** [`repos/web-subscriptions/CONTEXT.md`](repos/web-subscriptions/CONTEXT.md) · internal building blocks in [`repos/web-subscriptions/ARCHITECTURE.md`](repos/web-subscriptions/ARCHITECTURE.md).

### `cdk-platform-infra`

- **Responsibility:** The **shared platform base** in AWS CDK (**Python 3.13**, `uv`) — everything more than one repository depends on and no single application should own. **In code and deployed (re-read 2026-10-12):** the `Platform-<env-slug>` stack per account, which imports the Route 53 hosted zones (`chocala.cloud` in the production account, `dev.chocala.cloud` in the DEV account — created by hand, [ADR-011](decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)), writes the NS delegation of the dev zone in prod, and publishes the zone ID and name; the `PlatformGlobal-<env-slug>` stack in `us-east-1` with the **ACM wildcard certificate**, the web entry's **origin-verify secret** and — behind a switch that is off in both environments — the **Amplify WAF web ACL and IP sets** that the web associates, which insert the origin header ([ADR-010](decisions/ADR-010-waf-per-entry.md)); and the `PlatformAuth-<env-slug>` stack with the Cognito **User Pool**, its managed-login domains (custom domain `auth.<zone>` on) and the zone's SES identity, publishing the `cognito/*` parameters (`main` at `10afadc`, AVL-2 to AVL-4). **Planned in the author's spec, no code:** a `GithubAccess-<env-slug>` stack with the OIDC deploy roles. The serverless API itself is **not** here: per the ownership table fixed on 2026-09-24 it belongs to `cdk-bff-subscriptions` (web entry, below) and to the public-entry and backend-services repositories listed under _Planned repositories_ ([`architecture/system-landscape.md`](architecture/system-landscape.md)).
- **Protocol / role:** No runtime protocol of its own — it provisions DNS (Route 53) and identity (the Cognito User Pool, whose managed login serves at `auth.<zone>`). Deployed **locally** with `make deploy-prod` then `make deploy-dev` by the platform owner; CI runs checks and synth only ([`infrastructure/ci-cd-github-actions.md`](infrastructure/ci-cd-github-actions.md)).
- **Contract:** **Publishes** `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id` and `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-name` (no consumer yet; deployed under the pre-2026-10-08 names `/avila-labs/<env>/dns/…`, renamed on its own branch), and later the Cognito, certificate and WAF parameters — including `/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-secret-name`, the name of the web entry's origin secret, a recorded Secrets Manager exception ([`patterns/cross-repo-infrastructure-contracts.md`](patterns/cross-repo-infrastructure-contracts.md)); the authoritative paths are written inline in `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py` and pinned by `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_stack.py`. Exposes no API.
- **CONTEXT.md:** [`repos/cdk-platform-infra/CONTEXT.md`](repos/cdk-platform-infra/CONTEXT.md) · the stack mechanism in [`repos/cdk-platform-infra/patterns/platform-stack.md`](repos/cdk-platform-infra/patterns/platform-stack.md).

### `cdk-bff-subscriptions`

- **Responsibility:** The **web entry of the platform API**: the backend half of the web's
  backend-for-frontend. It will own:
  - the API Gateway **HTTP API · web**, on its default `execute-api` URL, which it publishes in SSM,
    with no custom domain and no CloudFront distribution since ADR-007's revision of 2026-09-29;
  - the **origin authorizer**, which validates the origin header the Amplify WAF inserts and guards
    `/auth/*` and the anonymous reads;
  - **`lambda-auth`**, which completes the OAuth 2.0 code + PKCE flow against Cognito managed login
    with the web's **confidential** client and issues the session;
  - the **session authorizer**, which validates the origin header, turns the `__Host-avl-session`
    cookie into the user context `{ identityId, personId?, orgId?, orgSlug?, role?, via? }` (resolving the
    organization named by `X-Org`, [ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md))
    and revalidates the session with Cognito inline once an hour;
  - the DynamoDB **`sessions`** table and the KMS key that seals the login cookie and encrypts refresh
    tokens;
  - the web's Cognito client, with its secret in **Secrets Manager**
    ([ADR-003](decisions/ADR-003-authenticate-with-cognito-managed-login.md),
    [ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)).

  It also serves `GET /auth/session` (what the session holds, for the web to derive its onboarding
  step — [ADR-013](decisions/ADR-013-onboarding-user-driven-free-tier.md)). It creates no person and no
  organization: `lambda-auth` reads `svc-identity`'s `identities` table and invokes its `Register` on an
  unknown `sub` ([ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md)).

  **State on 2026-10-18:**
  - **Naming history.** Named `bff-subscriptions` until 2026-09-29, then `bff-web`, and since
    2026-10-18 `cdk-bff-subscriptions`, the name the author gave the repository on GitHub.
  - **No code yet.** The GitHub repository `avila-labs-dev/cdk-bff-subscriptions` exists and is empty
    (created 2026-10-17); the local checkout holds only an uncommitted `cdk init` scaffold.
  - **Planned shape.** AWS CDK in **Python 3.14** with `uv`, on the base of `cdk-platform-infra`. The
    Lambda runtime is 3.14 too: the author chose it on 2026-10-18 and will move `cdk-platform-infra`
    (3.13) to it later. A
    stateful `BffSubscriptionsData-<env-slug>` stack (`sessions`, the KMS key) and a stateless
    `BffSubscriptions-<env-slug>` stack (the API, the authorizers, `lambda-auth`, the app client).
    Lambda code in the package `bff_subscriptions`, hexagonal. Taken from the author's base handoff,
    not from code.

- **Protocol / role:** HTTPS **only from the `/api/*` proxy of the Amplify apps**, never directly from
  browsers.
  - The browser calls `/api/…` on `app.<zone>` (or, for anonymous reads, on the landing's origin) and
    Amplify forwards the request to the `execute-api` URL. The session cookie stays same-origin and
    there is no CORS.
  - Every route has an authorizer that rejects a request without the origin header inserted by the
    Amplify WAF, before any Lambda runs ([ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)).
- **Contract:**
  - **Routes it serves itself:** `/auth/*` (login, callback, session, refresh, logout), all handled
    by `lambda-auth`.
  - **Routes it does not create:** `/v1/*`. Each backend service creates its own routes in its own
    stack against the imported API and one of this repository's authorizers
    ([ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md), decision 2).
  - **SSM — publishes:**
    - `/avila-labs/<env-slug>/cdk-bff-subscriptions/api-url`: the base URL of the web entry, read by
      `web-subscriptions` for its proxy rule and `WEB_API_URL`;
    - `/avila-labs/<env-slug>/cdk-bff-subscriptions/web-api/api-id`;
    - `/avila-labs/<env-slug>/cdk-bff-subscriptions/web-api/origin-authorizer-id`;
    - `/avila-labs/<env-slug>/cdk-bff-subscriptions/web-api/session-authorizer-id`;
    - `/avila-labs/<env-slug>/cdk-bff-subscriptions/web-api/session-org-authorizer-id`.

    The four `web-api/*` values are what a service needs to register its routes.

  - **SSM — reads:**
    - the platform's `cognito/*` and `waf/*` parameters;
    - `/avila-labs/<env-slug>/web-subscriptions/chocala-web-subscriptions-<env-slug>/url` and the
      landing's `url`, for the Cognito callback and logout URLs;
    - `svc-identity`'s ARNs.

  See [`patterns/cross-repo-infrastructure-contracts.md`](patterns/cross-repo-infrastructure-contracts.md).

- **CONTEXT.md:** _not yet written: the repository has no code. Create it from
  `repos/_CONTEXT_template.md` with the first commit._

### `cdk-modulith-core`

- **Responsibility:** The **domain-services repository**, planned below as `cdk-svc-core-subscriptions`.
  It exists on GitHub as `avila-labs-dev/cdk-modulith-core` and holds two modules, `identity` and
  `person` (`main` at `8c8d45d`, read on 2026-11-16). Registered on 2026-11-16 so that documents can
  reference its code; the other documents still use the planned name until a backfill aligns them.
  - It is a `uv` workspace on Python 3.14, with one package per module under `modules/` and one CDK
    stack pair per module (`IdentityDataStack` and `IdentityStack`, `PersonDataStack` and `PersonStack`).
  - The `identities` and `persons` tables have deletion protection, point-in-time recovery and `RETAIN`.
  - Today it has **one Lambda per use case**: `create_identity`, `get_identity`,
    `link_person_to_identity` and `create_person`, on ARM64 with 1024 MB.
  - New persons reach the identity module through the `persons` table's stream, an EventBridge Pipe, the
    platform bus and an SQS queue. The function granularity and that link are under review in
    [ADR-017](decisions/ADR-017-function-granularity-and-cross-boundary-communication.md).
- **Protocol / role:** It exposes no API of its own. `cdk-bff-subscriptions` registers its routes on the
  web HTTP API and invokes `create_identity` synchronously at the first login (see
  [`risks/modulith-routes-registered-by-bff.md`](risks/modulith-routes-registered-by-bff.md) and
  [`risks/identity-ownership-crosses-repositories.md`](risks/identity-ownership-crosses-repositories.md)).
  It has no CI/CD workflow
  ([`risks/modulith-and-platform-without-continuous-delivery.md`](risks/modulith-and-platform-without-continuous-delivery.md)).
- **Contract:** It publishes in SSM:
  - `/avila-labs/<env-slug>/cdk-modulith-core/identity/identities-table-arn`;
  - `/avila-labs/<env-slug>/cdk-modulith-core/identity/create-identity-function-arn`;
  - `/avila-labs/<env-slug>/cdk-modulith-core/identity/get-identity-function-arn`;
  - `/avila-labs/<env-slug>/cdk-modulith-core/person/create-person-function-arn`.

  The authoritative paths are in `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/identity_stack.py`,
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/identity_data_stack.py` and
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/person_stack.py`. Module boundaries are checked by
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/.importlinter`.

- **CONTEXT.md:** _not yet written._

## Planned repositories (not on GitHub yet)

The target architecture fixed on 2026-09-24 and the decisions of 2026-09-28/29 ([ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md), [ADR-013](decisions/ADR-013-onboarding-user-driven-free-tier.md), [ADR-014](decisions/ADR-014-subscriptions-and-billing-boundary.md)) assign seven more code bases that do not exist yet.

**Where they live (decided 2026-10-18, replacing "one repository per stack" of 2026-09-29).**

- **The domain services share one repository**, `cdk-svc-core-subscriptions`. It is a `uv` workspace with one package and one CDK stack per service, each
  deployed on its own, and a shared package. It now exists on GitHub as **`cdk-modulith-core`** (registered above).
- **The separation between services is kept** by their stacks, tables, IAM, the SSM and event
  contracts, and an import-linter `independence` contract
  ([ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 12).
- **The public API entry keeps a repository of its own**, like `cdk-bff-subscriptions` for the web.

The `svc-*` names below are service (package and stack) names, not repository names: every domain service is its own CDK stack and package in `cdk-svc-core-subscriptions`, with the functions [ADR-017](decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) defines and its own DynamoDB tables ([`patterns/dynamodb-table-per-entity.md`](patterns/dynamodb-table-per-entity.md)). The `svc-*` names are working names. They are listed here in prose, **without** a level-3 ``### `<repo>` `` heading on purpose: the validator derives repository names from those headings, so each one is registered as a service entry above only once it exists on GitHub. Decisions: [ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md), [ADR-009](decisions/ADR-009-authorization-with-cedar-policies.md), [ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md), [ADR-014](decisions/ADR-014-subscriptions-and-billing-boundary.md).

| Planned service         | Will own                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | Open                                                                                                    |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| **`svc-identity`**      | The `identities` table (the only place a Cognito `sub` is stored); `Register(sub, claims) → identityId`, invoked by `lambda-auth` on an unknown `sub`; the `person.created` consumer that links an identity to its person; linking a second sign-in method in Cognito on request. Publishes its table and function ARNs to SSM for `lambda-auth` and both entries' authorizers.                                                                                                                                                                                           | Final name; verification of Cognito's on-request linking (ADR-012 open item 3).                         |
| **`svc-person`**        | The `persons` table and the person-scoped routes `POST/GET/PATCH /v1/me`; emits `person.created`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Final name; the profile fields collected after onboarding (ADR-013).                                    |
| **`svc-organizations`** | The `organizations`, `memberships` and `invitations` tables; `POST /v1/organizations`, `GET /v1/me/memberships`, the invitation routes; emits `organization.created`, `membership.created`. Publishes its table ARNs to SSM for both entries' authorizers.                                                                                                                                                                                                                                                                                                                | Final name; the role vocabulary and `status` values (ADR-012 open items 1–2).                           |
| **`svc-subscriptions`** | The `subscriptions` table (one current row per organization, keyed by `orgId`; `free` provisioned from `organization.created`), the plan catalogue and limits, `GET /v1/subscription`; consumes `organization.created` and `billing.*`, emits `subscription.changed`. Exists from the first organization.                                                                                                                                                                                                                                                                 | The plan catalogue and limits; history of replaced subscriptions (ADR-014 open items 2 and 4).          |
| **`svc-billing`**       | The `billing` table (`externalId` to the payment engine's customer), checkout and portal sessions, the engine's webhook (signature-verified, idempotent), the engine's secrets; emits `billing.*` events. Created with the first paid plan.                                                                                                                                                                                                                                                                                                                               | The payment engine and its `integrations/` document (ADR-014 open item 1).                              |
| **`svc-kudos`**         | The kudos tables (`kudos`, `likes`, `highFives`, `comments`, `values`, `kudosSettings`, `quotaUsage`, `memberStats`, `topKudos`, `processedEvents`); the kudos routes (send, feed, received and given, reactions, comments, values, kudos settings, rankings); the `organization.created` consumer that provisions the default kudos settings (20 kudos a month, 5 active values); the stream consumer that precomputes rankings. Reads `memberships` read-only through the ARN `svc-organizations` publishes ([ADR-015](decisions/ADR-015-kudos-service-and-tables.md)). | Final name; route names and who administers values, settings and comments (ADR-015 open items 2 and 5). |
| **Public API entry**    | **For the mobile app only, built with it.** The CloudFront + WAF distribution at `api.<zone>` adding `x-origin-verify`; the API Gateway **HTTP API · public** (no default endpoint); one Lambda **authorizer** that checks the header, validates Bearer tokens, resolves `sub` → identity → person and `X-Org` → membership, and builds the same user context as the web.                                                                                                                                                                                                 | Name, when the mobile app starts. How the mobile app signs in (ADR-007 open item 4).                    |

Business domains beyond these (the subscriptions product itself) follow the same shape — one `svc-*` service per domain, a package and a stack of `cdk-svc-core-subscriptions`, registering its own routes (in the web API now, in the public API once it exists) and evaluating Cedar in-process ([ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md), [ADR-009](decisions/ADR-009-authorization-with-cedar-policies.md)); how a service registers its routes is still open.

## System overview

The **C4 Context + Container views** (every component and how data flows between them, current versus
target) live in the dedicated system **architecture overview** — [`architecture/system-context.md`](architecture/system-context.md)
(§3, the system and its actors) and [`architecture/system-landscape.md`](architecture/system-landscape.md)
(§5, the containers and how they connect) — not in this index ([ADR-023](methodology/ADR-023-system-architecture-overview.md)).
Deployment topology is in [`infrastructure/`](infrastructure/README.md).
