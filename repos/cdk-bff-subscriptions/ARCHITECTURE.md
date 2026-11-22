---
type: reference
scope: repo:cdk-bff-subscriptions
section_path: arc42/§5-building-blocks
last_updated: 2026-11-22
status: needs-review
tags:
  [
    architecture,
    building-blocks,
    cdk,
    stacks,
    hexagonal,
    lambda,
    artifact,
    bff,
    workspace,
    identity,
  ]
related_docs:
  [
    repos/cdk-bff-subscriptions/CONTEXT.md,
    repos.md,
    flows/sign-in.md,
    data-models/session.md,
    data-models/identity.md,
    infrastructure/serverless-backend.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    methodology/ADR-026-per-repo-architecture-view.md,
  ]
---

# ARCHITECTURE.md — cdk-bff-subscriptions

> `status` is `needs-review`: AI-drafted from the merged code for AVL-5, AVL-6, AVL-10 to AVL-16 and
> AVL-19 on 2026-11-20 (`main` at `de954ad`), updated from the merged code for AVL-17 and AVL-44 on
> 2026-11-22 (`main` at `f194fa2`); awaiting a named human's curation (ADR-015). Verify every claim below
> before relying on it.

The internal building blocks of the web entry (arc42 §5, C4 Component level): which stack owns what, in
what order they deploy, and how the code is split into workspace modules. It exists because both are
non-obvious: six stacks per environment wired by object references, and two hexagonal modules whose
boundaries import-linter enforces. Commands and conventions are in
[`repos/cdk-bff-subscriptions/CONTEXT.md`](CONTEXT.md); the runtime journey is
[`flows/sign-in.md`](../../flows/sign-in.md). The authoritative tables of stacks, modules, routes and SSM
parameters are in `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/README.md`.

## Layout

- `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/app.py` builds every stack for both environments from
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/config/environments.py` (DEVELOPMENT and PRODUCTION,
  `eu-west-1`).
- `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks` holds the six stacks below.
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/web_api_route.py` is the route construct that refuses a
  route without an authorizer.
- The Lambda code is a **virtual `uv` workspace** under `modules/`, in the `bff_subscriptions` namespace
  package (since AVL-11), one hexagon per module:
  - **`web`** (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/web/src/bff_subscriptions/web`) — the
    token handler: the `/auth/*` controllers and `GET /v1/identities/me` (AVL-17), the cookie session,
    the Cognito code flow, the session authorizer, the user context and the Lambda handlers;
  - **`auth`** (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/auth/src/bff_subscriptions/auth`) —
    the identity mapping: the identity model, its find, get, create and update-email use cases, and the
    DynamoDB adapter on this repository's `identities` table (since AVL-16; the email since AVL-17).
- `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/scripts/build_artifact.sh` produces one artifact,
  `dist/web/package`, shared by both functions and shipping every module.
- `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/scripts/migrate_identities.py` copies identities from the
  modulith's old table (AVL-16). It is not run — the owner confirmed on 2026-11-22 that no migration was needed — and
  `cdk-bff-subscriptions#24`, still open, removes it.

## How the parts relate

**Stacks, per environment.** The data stack is stateful and created first. The web API stack creates the
HTTP API. The auth stack takes both and creates the functions, the authorizer, the `/auth/*` routes and
`GET /v1/identities/me`. The stage stack depends on the auth stack, the only one here that creates
routes, so it deploys last. The dashboard reads the auth stack's functions. The access stack
stands alone.

| Stack                                     | Owns                                                                                                                                                                                                                       | Depends on                                       |
| ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| `BffSubscriptionsData-<env-slug>`         | `sessions` and `identities` tables, the session KMS key, the login-state secret, the web's Cognito app client (`RETAIN`, logical ID pinned), its branding and its secret                                                   | platform SSM parameters (Cognito, the zone name) |
| `BffSubscriptions-<env-slug>`             | the HTTP API (no stage), and the `api-url` and `web-api/api-id` parameters                                                                                                                                                 | —                                                |
| `BffSubscriptionsAuth-<env-slug>`         | the `auth` function, its five `/auth/*` routes (no authorizer) and `GET /v1/identities/me` (session authorizer, AVL-17), the session authorizer and `web-api/session-authorizer-id`, X-Ray, the alarms and their SNS topic | the web API and data stacks                      |
| `BffSubscriptionsStage-<env-slug>`        | the `$default` stage: auto-deploy, default and per-route throttles, JSON access logs                                                                                                                                       | the web API and auth stacks                      |
| `BffSubscriptionsCloudWatch-<env-slug>`   | a dashboard of both functions: errors, duration, invocations, concurrency, and a cold-start table from Logs Insights                                                                                                       | the auth stack                                   |
| `GithubAccessBffSubscriptions-<env-slug>` | the GitHub Actions deploy and diff roles, deployed locally only                                                                                                                                                            | the account's existing GitHub OIDC provider      |

```mermaid
flowchart LR
  data["BffSubscriptionsData<br/>sessions · identities · KMS key · secrets · app client"]
  api["BffSubscriptions (web API)<br/>HTTP API · api-url · web-api/api-id"]
  auth["BffSubscriptionsAuth<br/>auth function · /auth/* · GET /v1/identities/me · session authorizer · alarms"]
  stage["Stage<br/>$default · throttles · access logs"]
  cw["CloudWatch<br/>dashboard"]
  data --> auth
  api --> auth
  api --> stage
  auth --> stage
  auth --> cw
```

The diagram says the same as the table: data and web API before auth, the stage after auth (the only
stack with routes since AVL-17 removed `BffSubscriptionsIdentityRoutes`), and the dashboard after auth. Routes of other repositories,
such as `POST /v1/people` from `cdk-modulith-core`, attach to the API and the authorizer through the IDs
published in SSM, outside this graph.

**Modules.** `web` calls `auth` only through `auth`'s internal inbound adapter
(`adapter/inbound/internal/`), from an outbound adapter of its own (`adapter/outbound/internal/`), behind
`web`'s unchanged `IdentityClient` port. `auth` builds that adapter in its `config/`, and only `web`'s
Lambda handlers call the builder. Inside each module the layers are hexagonal: handlers depend on adapters
and use cases, inbound adapters on inbound ports, outbound adapters implement outbound ports, use cases
depend on ports and the model, and the model depends on nothing outside the domain.

## Boundaries that must not break

All enforced by `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/.importlinter` (12 contracts) in `make check`
and CI:

- the domain is pure: no `boto3`, `botocore`, `httpx`, `jwt` or Powertools;
- inbound and outbound sides never see each other's ports;
- `auth` never imports `web`; `web` reaches `auth` only through the internal client and `auth`'s config;
  `web`'s domain knows nothing of `auth`; only `web`'s Lambda handlers wire `auth`;
- unit tests do no I/O, and the test layers (unit, integration, functional, packaging, infra) are
  independent of each other.

At the infrastructure level, every published SSM path is pinned by a test under
`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/tests/infra/stacks`, every route's authorization type is pinned
by a template test, the logical IDs of the stateful resources are pinned, and the packaging test runs
the real artifact in the arm64 Lambda image.

## Where it differs from ADR-017 decision 6b

Recorded for the human curating ADR-017; the code is the truth for how things run.

- **Stack names.** 6b names `AuthData`, `WebApi` and `Auth`. The code keeps the stateful resources in
  `BffSubscriptionsData`, under that name, because a `TableV2` cannot move between stacks without stack
  refactoring; keeps the HTTP API in `BffSubscriptions`; and adds `BffSubscriptionsAuth` (AVL-11, agreed
  with the owner in the pull request).
- **The stage.** 6b puts the stage in `WebApi`; the code keeps it in its own stack, deployed last.
- **The `auth` module holds only the identity mapping.** 6b puts the session and the user context in the
  `auth` package too; the code keeps them in `web` (AVL-11, agreed with the owner in the pull request).

## Related decisions

- [ADR-003](../../decisions/ADR-003-authenticate-with-cognito-managed-login.md) — the BFF login with a
  confidential client and a server-side session.
- [ADR-007](../../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md) — the web HTTP API, and each
  repository registering its own routes.
- [ADR-017](../../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) — decisions
  6a (one `auth` function), 6b (the auth component and its stacks), 6d (the email on the identity row,
  AVL-17), 6e (route self-registration), 6g (the app client protected) and 6h (the session authorizer
  keyed on the cookie).
