---
type: reference
scope: repo:cdk-bff-subscriptions
section_path: arc42/§1-§5
last_updated: 2026-11-17
status: needs-review
tags:
  [
    cdk,
    python,
    bff,
    lambda,
    http-api,
    cognito,
    session,
    authorizer,
    hexagonal,
    import-linter,
  ]
related_docs:
  [
    repos.md,
    repos/README.md,
    repos/cdk-bff-subscriptions/ARCHITECTURE.md,
    flows/sign-in.md,
    data-models/session.md,
    infrastructure/serverless-backend.md,
    infrastructure/ci-cd-github-actions.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    risks/modulith-routes-registered-by-bff.md,
    risks/session-authorizer-cache-key.md,
  ]
---

# CONTEXT.md — cdk-bff-subscriptions

> `status` is `needs-review`: AI-drafted from the merged code for AVL-5 and AVL-6 on 2026-11-17
> (`main` at `e74c30d`); awaiting a named human's curation (ADR-015). Verify every claim below before
> relying on it.

Implementation guidance for the **web entry of the platform API**: the HTTP API behind the Amplify
`/api/*` proxy, `lambda-auth` (OAuth 2.0 code + PKCE against Cognito managed login with a confidential
client) and the session authorizer. What it owns and its SSM contract are in
[`repos.md`](../../repos.md); its stacks and packages in
[`repos/cdk-bff-subscriptions/ARCHITECTURE.md`](ARCHITECTURE.md); the runtime journey in
[`flows/sign-in.md`](../../flows/sign-in.md). The repository's own rules are under
`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/.claude/rules` and win over this page when they disagree.

## Commands

The full table is `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/README.md`. What is not obvious from it:

- **`make synth` builds the Lambda artifact first** (`make package`, then `cdk synth --quiet`): the
  stacks point `Code.from_asset` at `dist/package`, which must exist. `make check` chains pre-commit,
  mypy, import-linter, complexipy, coverage and synth.
- **Four test layers need Docker**: `make test-int` (DynamoDB Local, a moto KMS and HTTP fakes),
  `make test-func` (the use cases end to end), `make test-pkg` (runs the built artifact in the arm64
  Lambda image) and `make coverage`, which includes the integration layer.
- **One routes stack at a time**: `make deploy-routes-dev ROUTES=Identity` deploys
  `BffSubscriptionsIdentityRoutes-development` and the stage with `--exclusively`, leaving the stacks it
  reads from alone. The stage goes too because it holds the per-route throttles.
- **The deploy role is local only**: `make deploy-access-dev` and `make deploy-access-prod` deploy
  `GithubAccessBffSubscriptions-<env-slug>`; no workflow touches it.
- **CDK is never installed globally**: the Makefile runs `npx --yes aws-cdk@2`.
- **Production**: `make deploy-prod` and `make deploy-routes-prod` are run by the owner only. GitHub
  deploys DEV on every push to `main` and PROD from a `vX.Y.Z` tag after the owner approves; no tag
  exists on 2026-11-17, so production has been deployed from a workstation.

## Conventions

- **Hexagonal, enforced by import-linter** (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/.importlinter`):
  the domain imports no `boto3`, `httpx`, `jwt` or Powertools; inbound adapters see only inbound ports,
  outbound adapters only outbound ports; **only `bff_subscriptions.lambdas` wires** adapters to use
  cases; the test layers are independent of each other.
- **One handler module per function** under `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/src/bff_subscriptions/lambdas`, one controller per route
  under `adapter/inbound`. Every function ships the same artifact and differs only by `handler`.
- **One routes stack per area**: `BffSubscriptions<Area>Routes-<env-slug>` (`Auth`, `Identity`,
  `Person`). A new area adds its stack in `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/app.py` and a
  `add_stack_dependency` from the stage stack, so the stage deploys after every route.
- **Imported function ARNs need `same_environment=True`**: without it CDK cannot tell an SSM token ARN is
  in this account, skips the invoke permission, and the route answers `500`.
- **Memory is 1769 MB** on every function: one full vCPU, chosen for the cold start (`d72f20e`).
- **The session authorizer's cache** is five minutes, keyed on `$request.header.cookie` and
  `$context.routeKey` — one entry per cookie per route
  ([`risks/session-authorizer-cache-key.md`](../../risks/session-authorizer-cache-key.md)).
- **Session timings live in one module**,
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/src/bff_subscriptions/domain/model/session_policy.py`; the
  meaning of each is in [`data-models/session.md`](../../data-models/session.md).
- **Cookies are `__Host-` prefixed** (`Path=/; Secure; HttpOnly; SameSite=Lax`), built in
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/src/bff_subscriptions/common/util/adapter/http/cookie.py`.
- **`returnTo` must be a same-origin path**, or login falls back to `/` (open-redirect guard in the start
  login use case).
- **SSM paths are written inline** where the parameter is created or read, and every published path is
  pinned by an exact-name test (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/.claude/rules/ssm-contract.md`).

## Forbidden

- **Never put a token in a response the browser reads**: the browser holds only the session and login
  cookies ([ADR-003](../../decisions/ADR-003-authenticate-with-cognito-managed-login.md)).
- **Never rename or remove a published SSM parameter** before its consumers move:
  `/avila-labs/<env-slug>/cdk-bff-subscriptions/api-url` is read by `web-subscriptions`.
- **No CloudFormation exports** for values other repositories read; SSM only
  ([`patterns/cross-repo-infrastructure-contracts.md`](../../patterns/cross-repo-infrastructure-contracts.md)).
- **No access keys**: SSO profiles `avila-labs-dev` and `avila-labs-prod` only.
- **No new Lambda-to-Lambda call**: the callback's synchronous `create_identity` invoke is the one being
  removed ([ADR-017](../../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md)
  decision 2).

## Non-standard Tooling

- **Python 3.14 with `uv`**, for both the CDK app and the Lambda runtime; `mise` pins the toolchain.
- **The Lambda artifact is built by hand**, not by a CDK bundler:
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/scripts/build_artifact.sh` exports only the `[project]`
  dependencies and installs arm64 manylinux wheels into `dist/package`.
- **complexipy** caps cognitive complexity; **mutmut** runs mutation testing on demand (`make mutation`).
- **testcontainers** start DynamoDB Local for the integration layer.

## Where it differs from the agreed design

Recorded so nobody copies the current shape. Each item is decided and ticketed, not yet built.

- Five `/auth/*` functions instead of one `auth` function — ADR-017 decision 6a, AVL-10.
- The BFF creates the modulith's routes and reads its ARNs — ADR-017 decision 6e, AVL-15.
- No origin authorizer; `/auth/*` has no authorizer — ADR-007, AVL-36.
- The Cognito app client is not `RETAIN` and its URLs come from `web-subscriptions` — ADR-017 decision 6g
  ([`risks/cognito-app-client-not-retained.md`](../../risks/cognito-app-client-not-retained.md),
  [`risks/web-bff-ssm-dependency-cycle.md`](../../risks/web-bff-ssm-dependency-cycle.md)).
