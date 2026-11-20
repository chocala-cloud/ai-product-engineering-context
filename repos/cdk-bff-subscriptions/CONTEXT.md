---
type: reference
scope: repo:cdk-bff-subscriptions
section_path: arc42/§1-§5
last_updated: 2026-11-20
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
    identity,
  ]
related_docs:
  [
    repos.md,
    repos/README.md,
    repos/cdk-bff-subscriptions/ARCHITECTURE.md,
    flows/sign-in.md,
    data-models/session.md,
    data-models/identity.md,
    infrastructure/serverless-backend.md,
    infrastructure/ci-cd-github-actions.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    risks/modulith-routes-registered-by-bff.md,
    risks/session-authorizer-cache-key.md,
    risks/identity-cutover-interim-gaps.md,
  ]
---

# CONTEXT.md — cdk-bff-subscriptions

> `status` is `needs-review`: AI-drafted from the merged code for AVL-5, AVL-6, AVL-10 to AVL-16 and
> AVL-19 on 2026-11-20 (`main` at `de954ad`); awaiting a named human's curation (ADR-015). Verify every
> claim below before relying on it.

Implementation guidance for the **web entry of the platform API**: the HTTP API behind the Amplify
`/api/*` proxy, the `auth` function (`lambda-auth`: OAuth 2.0 code + PKCE against Cognito managed login
with a confidential client), the session authorizer, and the identity mapping that every API entry
reuses. What it owns and its SSM contract are in [`repos.md`](../../repos.md); its stacks and modules in
[`repos/cdk-bff-subscriptions/ARCHITECTURE.md`](ARCHITECTURE.md); the runtime journey in
[`flows/sign-in.md`](../../flows/sign-in.md). The repository's own rules are under
`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/.claude/rules` and win over this page when they disagree.

## Commands

The full table is `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/README.md`. What is not obvious from it:

- **`make synth` builds the Lambda artifact first** (`make package`, then `cdk synth --quiet`): the
  stacks point `Code.from_asset` at `dist/web/package`, which must exist. `make check` chains pre-commit,
  mypy, import-linter, complexipy, coverage and synth.
- **Four test layers need Docker**: `make test-int` (DynamoDB Local, a moto KMS and HTTP fakes),
  `make test-func` (the use cases end to end), `make test-pkg` (runs the built artifact in the arm64
  Lambda image; `PACKAGING_REQUIRE=1` makes a missing artifact fail instead of skip) and `make coverage`,
  which includes the integration layer.
- **One routes stack at a time**: `make deploy-routes-dev ROUTES=Identity` deploys
  `BffSubscriptionsIdentityRoutes-development` and the stage with `--exclusively`, leaving the stacks it
  reads from alone. The stage goes too because it holds the per-route throttles.
- **The GitHub roles are local only**: `make deploy-github-stack-dev` and `make deploy-github-stack-prod`
  deploy `GithubAccessBffSubscriptions-<env-slug>`; no workflow touches it.
- **Identities migration** (AVL-16): `make migrate-identities-dev|prod` copies identities from the
  modulith's table into this repository's; it is a dry run unless `APPLY=1`, never overwrites a row, and
  reports a subject with two identities as a `conflict`. The runbook, with the order of deploys, is in the
  README.
- **CDK is never installed globally**: the Makefile runs `npx --yes aws-cdk@2`.
- **Destructive changes are deployed by hand.** The workflows deploy with
  `--require-approval destructive`, so a replacement or a deletion fails the run and the owner deploys
  from a workstation; removing a stack from the app does not delete it, so the owner deletes it first.
  `make deploy-prod` and `make deploy-routes-prod` are the owner's only.

## Conventions

- **Two workspace modules**, `web` and `auth`, under `modules/` in the `bff_subscriptions` namespace
  package (AVL-11). `web` calls `auth` only through `auth`'s internal client; both are hexagonal, and
  import-linter enforces it (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/.importlinter`, 12 contracts):
  the domain imports no `boto3`, `httpx`, `jwt` or Powertools; inbound adapters see only inbound ports,
  outbound adapters only outbound ports; only `web`'s Lambda handlers wire adapters to use cases.
- **One function per HTTP surface** (ADR-017 decision 6a, AVL-10): the `auth` function routes the five
  `/auth/*` paths with a Powertools `APIGatewayHttpResolver`
  (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/web/src/bff_subscriptions/web/lambdas/auth_function.py`),
  with one `lru_cache` builder per use case so a route builds only its own port. The session authorizer is
  the only other function; both ship the same artifact.
- **Every route needs an authorizer**: `WebApiRoute`
  (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/web_api_route.py`) fails synth for a route without one
  unless its key is one of the five anonymous `/auth/*` routes. Other repositories keep their own copy
  of the file and register their routes from `web-api/api-id` and `web-api/session-authorizer-id`
  (AVL-15).
- **Path prefixes have one owner each**: `/auth/*` here; `/v1/identities/*` and `/v1/people/*`
  `cdk-modulith-core` (the identity route is still registered here until AVL-17). A new prefix goes in the
  README's table before its first route.
- **Memory is 1769 MB** on both functions: one full vCPU, chosen for the cold start.
- **The session authorizer's cache** is five minutes, keyed on the cookie only (AVL-14). It must never
  serve organization-scoped routes, which need their own authorizer keyed on the cookie and `X-Org`
  ([`risks/session-authorizer-cache-key.md`](../../risks/session-authorizer-cache-key.md)).
- **Identities are created in-process** by the callback: an idempotent conditional put on this
  repository's `identities` table, with `personId` derived once at creation (AVL-16,
  [`data-models/identity.md`](../../data-models/identity.md)).
- **Session timings live in one module**,
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/web/src/bff_subscriptions/web/domain/model/session_policy.py`;
  the meaning of each is in [`data-models/session.md`](../../data-models/session.md).
- **Cookies are `__Host-` prefixed** (`Path=/; Secure; HttpOnly; SameSite=Lax`), built in
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/web/src/bff_subscriptions/web/common/util/adapter/http/cookie.py`.
- **`returnTo` must be a same-origin path**, or login falls back to `/` (open-redirect guard in the start
  login use case).
- **The Cognito URLs come from the zone name** (AVL-13): callback `https://app.<zone>/api/auth/callback`,
  logout `https://<zone>`, from `cdk-platform-infra`'s `dns/zone-name`. They assume `web-subscriptions`
  keeps its custom domain and the `app` prefix.
- **SSM paths are written inline** where the parameter is created or read, and every published path is
  pinned by an exact-name test (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/.claude/rules/ssm-contract.md`).

## Forbidden

- **Never put a token in a response the browser reads**: the browser holds only the session and login
  cookies ([ADR-003](../../decisions/ADR-003-authenticate-with-cognito-managed-login.md)).
- **Never change the app client's logical ID** or a property that replaces it (`GenerateSecret`,
  `UserPoolId`): `RETAIN` (AVL-12) keeps the old client but a replacement still logs everyone out.
- **Never rename or remove a published SSM parameter** before its consumers move: `api-url` is read by
  `web-subscriptions`, `web-api/*` by `cdk-modulith-core`.
- **No CloudFormation exports** for values other repositories read; SSM only
  ([`patterns/cross-repo-infrastructure-contracts.md`](../../patterns/cross-repo-infrastructure-contracts.md)).
- **No access keys**: SSO profiles `avila-labs-dev` and `avila-labs-prod` only.
- **No Lambda-to-Lambda call** ([ADR-017](../../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md)
  decision 2); the callback's invoke of the modulith's `create_identity` was removed by AVL-16.

## Non-standard Tooling

- **Python 3.14 with `uv`**, for both the CDK app and the Lambda runtime; `mise` pins the toolchain.
- **The Lambda artifact is built by hand**, not by a CDK bundler:
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/scripts/build_artifact.sh` exports `web`'s dependencies,
  copies every module's sources, installs arm64 manylinux wheels into `dist/web/package`, precompiles
  bytecode in `unchecked-hash` mode (a `.pyc` that never checks its source, PEP 552) and leaves `boto3`
  and `botocore` to the Lambda runtime (AVL-19; the zipped artifact went from 25 MB to 12 MB).
- **complexipy** caps cognitive complexity; **mutmut** runs mutation testing on demand
  (`make mutation`), on the CDK code only since the workspace layout; the full run needs
  `NODE_OPTIONS=--max-old-space-size=12288`.
- **testcontainers** start DynamoDB Local for the integration layer.

## Where it differs from the agreed design

Recorded so nobody copies the current shape. Each item is decided and ticketed, not yet built.

- `GET /v1/identities/me` is still registered here and served by the modulith's `get_identity`, which
  reads the modulith's table and calls Cognito `AdminGetUser` — ADR-017 decision 6d, AVL-17
  ([`risks/identity-cutover-interim-gaps.md`](../../risks/identity-cutover-interim-gaps.md)).
- No origin authorizer; `/auth/*` has no authorizer — ADR-007, AVL-36.
- No organization authorizer — ADR-012, AVL-18.
- Stack names, the separate stage and the `auth` module's scope differ from ADR-017 decision 6b; see
  [`repos/cdk-bff-subscriptions/ARCHITECTURE.md`](ARCHITECTURE.md).
