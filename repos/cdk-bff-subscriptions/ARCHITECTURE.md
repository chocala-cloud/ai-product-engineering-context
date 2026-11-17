---
type: reference
scope: repo:cdk-bff-subscriptions
section_path: arc42/§5-building-blocks
last_updated: 2026-11-17
status: needs-review
tags:
  [architecture, building-blocks, cdk, stacks, hexagonal, lambda, artifact, bff]
related_docs:
  [
    repos/cdk-bff-subscriptions/CONTEXT.md,
    repos.md,
    flows/sign-in.md,
    data-models/session.md,
    infrastructure/serverless-backend.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    methodology/ADR-026-per-repo-architecture-view.md,
  ]
---

# ARCHITECTURE.md — cdk-bff-subscriptions

> `status` is `needs-review`: AI-drafted from the merged code for AVL-5 and AVL-6 on 2026-11-17
> (`main` at `e74c30d`); awaiting a named human's curation (ADR-015). Verify every claim below before
> relying on it.

The internal building blocks of the web entry (arc42 §5, C4 Component level): which stack owns what, in
what order they deploy, and how the Python package is layered. It exists because both are non-obvious —
seven stacks per environment wired by object references, and a hexagonal package whose rules are
enforced by import-linter rather than by folders alone. Commands and conventions are in
[`repos/cdk-bff-subscriptions/CONTEXT.md`](CONTEXT.md); the runtime journey is
[`flows/sign-in.md`](../../flows/sign-in.md).

## Layout

- `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/app.py` builds every stack for both environments from
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/config/environments.py` (DEVELOPMENT and PRODUCTION, `eu-west-1`).
- `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks` holds the seven stacks below.
- `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/src/bff_subscriptions` is the Lambda code, one package:
  - `domain/` — `model/` (session, login state, identity, tokens, the session policy), `port/inbound`
    and `port/outbound`, `usecase/` (one per use case: start login, complete login, get session,
    refresh session, logout, authorize session) and `service/` (session validity);
  - `adapter/inbound/` — one HTTP controller per `/auth/*` route and the authorizer controller;
  - `adapter/outbound/` — DynamoDB sessions, Cognito (the authorize, sign-up and logout URLs, and the token endpoint), KMS (refresh-token
    encryption), AES-GCM with a Secrets Manager key (login state), and the modulith identity client;
  - `lambdas/` — one handler module per function, the only place that builds adapters;
  - `common/` — HTTP and clock helpers that depend on nothing of ours.
- `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/scripts/build_artifact.sh` produces one artifact, `dist/package`, shared by every function.

## How the parts relate

**Stacks, per environment.** The data stack is stateful and created first. The main stack takes its
objects and creates the API, the functions and the authorizer. Each routes stack takes the API, and the
functions or the authorizer, and creates its routes. The stage stack takes the per-route throttles and is
made to depend on every routes stack, so it deploys last. The access stack stands alone.

| Stack                                       | Owns                                                                                                     | Depends on                              |
| ------------------------------------------- | -------------------------------------------------------------------------------------------------------- | --------------------------------------- |
| `BffSubscriptionsData-<env-slug>`           | `sessions` table, session KMS key, login-state secret, the web's Cognito app client, branding and secret | platform and web SSM parameters         |
| `BffSubscriptions-<env-slug>`               | HTTP API (no stage), `api-url` parameter, five `/auth/*` functions, session authorizer, alarms           | the data stack; modulith SSM parameters |
| `BffSubscriptionsAuthRoutes-<env-slug>`     | the five `/auth/*` routes, no authorizer, and their throttles                                            | the main stack                          |
| `BffSubscriptionsIdentityRoutes-<env-slug>` | `GET /v1/identities/me` → the modulith's `get_identity`, `session` authorizer                            | the main stack; modulith SSM parameter  |
| `BffSubscriptionsPersonRoutes-<env-slug>`   | `POST /v1/people` → the modulith's `create_person`, `session` authorizer                                 | the main stack; modulith SSM parameter  |
| `BffSubscriptionsStage-<env-slug>`          | the `$default` stage: auto-deploy, default and per-route throttles, JSON access logs                     | the main stack and every routes stack   |
| `GithubAccessBffSubscriptions-<env-slug>`   | the OIDC deploy role `github-deploy-cdk-bff-subscriptions`, limited to the CDK bootstrap roles           | the hand-made GitHub OIDC provider      |

```mermaid
flowchart LR
  data["BffSubscriptionsData<br/>sessions · KMS key · login secret · app client"]
  main["BffSubscriptions<br/>HTTP API · lambda-auth ×5 · session authorizer"]
  auth["AuthRoutes<br/>/auth/*"]
  ident["IdentityRoutes<br/>GET /v1/identities/me"]
  person["PersonRoutes<br/>POST /v1/people"]
  stage["Stage<br/>$default · throttles · access logs"]
  data --> main
  main --> auth
  main --> ident
  main --> person
  auth --> stage
  ident --> stage
  person --> stage
```

The diagram says the same as the table: data before main, main before the three routes stacks, and the
stage after all of them.

**Package layers.** The `lambdas` modules depend on adapters and use cases; inbound adapters depend on
inbound ports; outbound adapters implement outbound ports; use cases depend on ports and the model; the
model and the domain service depend on nothing outside the domain. `common` is a leaf.

## Boundaries that must not break

All enforced by `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/.importlinter` in `make check` and CI:

- the domain is pure: no `boto3`, `botocore`, `httpx`, `jwt` or Powertools;
- domain services import no port or use case;
- inbound and outbound sides never see each other's ports;
- nothing but `lambdas` imports `lambdas`;
- unit tests do no I/O, and the test layers (unit, integration, functional, packaging, infra) are
  independent of each other.

At the infrastructure level, every published SSM path is pinned by a test under
`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/tests/infra/stacks`, and the packaging test runs the real
artifact in the arm64 Lambda image.

## Related decisions

- [ADR-003](../../decisions/ADR-003-authenticate-with-cognito-managed-login.md) — the BFF login with a
  confidential client and a server-side session.
- [ADR-007](../../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md) — the web HTTP API and who
  registers routes.
- [ADR-017](../../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) — decisions
  6a, 6b and 6e reshape these stacks into `AuthData`, `WebApi` and `Auth`, with one `auth` function and
  route registration by each repository.
