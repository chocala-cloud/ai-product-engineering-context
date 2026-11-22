---
type: reference
scope: repo:cdk-bff-subscriptions
section_path: arc42/§1-§5
last_updated: 2026-11-22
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
> AVL-19 on 2026-11-20 (`main` at `de954ad`), updated from the merged code for AVL-17 and AVL-44 on
> 2026-11-22 (`main` at `f194fa2`); awaiting a named human's curation (ADR-015). Verify every claim below
> before relying on it.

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
- **The GitHub roles are local only**: `make deploy-github-stack-dev` and `make deploy-github-stack-prod`
  deploy `GithubAccessBffSubscriptions-<env-slug>`; no workflow touches it.
- **`make migrate-identities-dev|prod` is not part of any rollout**: it copies identities from the
  modulith's old table (AVL-16), but the owner confirmed on 2026-11-22 that no migration was needed, so it is not run. It still reads the modulith's
  `identity/identities-table-arn`, which left the modulith's code with AVL-23, until
  `cdk-bff-subscriptions#24` removes the script and its Make targets.
- **CDK is never installed globally**: the Makefile runs `npx --yes aws-cdk@2`.
- **Destructive changes are deployed by hand.** The workflows deploy with
  `--require-approval destructive`, so a replacement or a deletion fails the run and the owner deploys
  from a workstation; removing a stack from the app does not delete it, so the owner deletes it first.
  `make deploy-prod` is the owner's only.

## Conventions

- **Two workspace modules**, `web` and `auth`, under `modules/` in the `bff_subscriptions` namespace
  package (AVL-11). `web` calls `auth` only through `auth`'s internal client; both are hexagonal, and
  import-linter enforces it (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/.importlinter`, 12 contracts):
  the domain imports no `boto3`, `httpx`, `jwt` or Powertools; inbound adapters see only inbound ports,
  outbound adapters only outbound ports; only `web`'s Lambda handlers wire adapters to use cases.
- **One function per HTTP surface** (ADR-017 decision 6a, AVL-10): the `auth` function routes the five
  `/auth/*` paths and, since AVL-17, `GET /v1/identities/me` with a Powertools `APIGatewayHttpResolver`
  (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/web/src/bff_subscriptions/web/lambdas/auth_function.py`),
  with one `lru_cache` builder per use case so a route builds only its own port. The session authorizer is
  the only other function; both ship the same artifact.
- **Every route needs an authorizer**: `WebApiRoute`
  (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/web_api_route.py`) fails synth for a route without one
  unless its key is one of the five anonymous `/auth/*` routes. Other repositories keep their own copy
  of the file and register their routes from `web-api/api-id` and `web-api/session-authorizer-id`
  (AVL-15).
- **Path prefixes have one owner each**: `/auth/*` and `/v1/identities/*` here (the identity route is
  served by the `auth` function since AVL-17); `/v1/people/*` `cdk-modulith-core`. A new prefix goes in
  the README's table before its first route.
- **Memory is 1769 MB** on both functions: one full vCPU, chosen for the cold start.
- **The session authorizer's cache** is five minutes, keyed on the cookie only (AVL-14). It must never
  serve organization-scoped routes, which need their own authorizer keyed on the cookie and `X-Org`
  ([`risks/session-authorizer-cache-key.md`](../../risks/session-authorizer-cache-key.md)).
- **Identities are created in-process** by the callback: an idempotent conditional put on this
  repository's `identities` table, with `personId` derived once at creation (AVL-16,
  [`data-models/identity.md`](../../data-models/identity.md)).
- **The email comes from the ID token, never from Cognito's admin API** (ADR-017 decision 6d, AVL-17):
  the callback writes `email` and `emailVerified` on every login, and the authorizer's hourly
  revalidation and `POST /auth/refresh` rewrite them, after verifying the new ID token against the
  pool's JWKS. The BFF holds no `cognito-idp` permission.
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
- **A local web can sign in against dev** (AVL-44): DEVELOPMENT adds the callback
  `https://localhost:3001/api/auth/callback` and the logout URL `http://localhost:3000` to the app client
  (`extra_callback_urls` and `extra_logout_urls` in
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/config/environments.py`); PRODUCTION lists none. Login
  and logout pick the extra URL whose host name matches the request's `X-Forwarded-Host` (port ignored),
  else the app's own, and the login cookie keeps the chosen `redirect_uri` for the code exchange.
- **SSM paths are written inline** where the parameter is created or read, and every published path is
  pinned by an exact-name test (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/.claude/rules/ssm-contract.md`).

## Forbidden

- **Never put a token in a response the browser reads**: the browser holds only the session and login
  cookies ([ADR-003](../../decisions/ADR-003-authenticate-with-cognito-managed-login.md)).
- **Never change the app client's logical ID** or a property that replaces it (`GenerateSecret`,
  `UserPoolId`): `RETAIN` (AVL-12) keeps the old client but a replacement still logs everyone out.
- **No extra callback or logout URL in PRODUCTION**: an infra test pins the production client without
  `localhost` URLs, and an extra callback must be `https`, because the session cookie is `Secure`
  (AVL-44).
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

- No origin authorizer; `/auth/*` has no authorizer — ADR-007, AVL-36.
- No organization authorizer — ADR-012, AVL-18.
- Stack names, the separate stage and the `auth` module's scope differ from ADR-017 decision 6b; see
  [`repos/cdk-bff-subscriptions/ARCHITECTURE.md`](ARCHITECTURE.md).
