---
type: reference
scope: repo:cdk-modulith-core
section_path: arc42/§1-§5
last_updated: 2026-11-20
status: needs-review
tags:
  [
    cdk,
    python,
    modulith,
    modules,
    lambda,
    dynamodb,
    eventbridge,
    import-linter,
    uv-workspace,
  ]
related_docs:
  [
    repos.md,
    repos/README.md,
    repos/cdk-modulith-core/ARCHITECTURE.md,
    data-models/identity.md,
    data-models/person.md,
    flows/onboarding.md,
    flows/sign-in.md,
    infrastructure/serverless-backend.md,
    patterns/cross-repo-infrastructure-contracts.md,
    patterns/dynamodb-table-per-entity.md,
    patterns/communication-across-boundaries.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    risks/modulith-and-platform-without-continuous-delivery.md,
  ]
---

# CONTEXT.md — cdk-modulith-core

> `status` is `needs-review`: AI-drafted from the merged code for AVL-5 on 2026-11-17, updated from the
> merged code for AVL-20, AVL-21, AVL-24 and AVL-32 on 2026-11-20 (`main` at `bc81d90`); awaiting a named
> human's curation (ADR-015). Verify every claim below before relying on it.

Implementation guidance for the **domain-services repository**: one repository of independent modules,
today `identity` and `person`. What it owns and its SSM contract are in [`repos.md`](../../repos.md); its
modules, stacks and artifacts in [`repos/cdk-modulith-core/ARCHITECTURE.md`](ARCHITECTURE.md); the
entities in [`data-models/identity.md`](../../data-models/identity.md) and
[`data-models/person.md`](../../data-models/person.md). The repository's own rules are under
`${AVILA_REPOS_ROOT}/cdk-modulith-core/.claude/rules` — `modules.md` above all — and win over this page
when they disagree.

## Commands

The table is in `${AVILA_REPOS_ROOT}/cdk-modulith-core/README.md`. What is not obvious from it:

- **`make synth` builds every module's artifact first** (`make package` writes `dist/<module>/package`).
- **`make test-int`, `make test-func` and `make coverage` need Docker**: the tests start DynamoDB Local
  and WireMock (standing in for Cognito) through testcontainers, sharing one container per session.
- **`make test-pkg`** runs each module's artifact in the arm64 Lambda image.
- **GitHub Actions deploys** (AVL-24): CI on every pull request and push to `main`; a `cdk diff` of both
  environments on every pull request; dev on every push to `main`; production from a `v*.*.*` tag. AWS
  access is GitHub OIDC with no stored keys, and the trust policies are the gates.
- **Destructive changes are deployed by hand**: the workflows run with `--require-approval destructive`,
  so a replacement or a deletion fails the run, and the owner runs `make deploy-dev` or
  `make deploy-prod` from a workstation. `make deploy-github-stack-dev|prod` deploys the roles CI runs as,
  which no workflow touches.
- **The packaging tests run the arm64 Lambda image under QEMU** on x86 runners; the fixture waits for the
  runtime emulator before invoking, because a retried invoke crashes it.
- **Tooling through mise** when `uv` or `node` are not on the `PATH`: `mise exec -- make check`.

## Conventions

- **A module is a workspace member**: `modules/<module>/pyproject.toml` named `modulith-core-<module>`,
  package `modulith_core.<module>`. `modulith_core` is a **namespace package** — never add a
  `modulith_core/__init__.py`. Adding a module is the checklist in `${AVILA_REPOS_ROOT}/cdk-modulith-core/.claude/rules/modules.md`.
- **Two stacks per module**: `ModulithCore<Module>Data-<env-slug>` holds the tables (deletion
  protection, point-in-time recovery, `RETAIN`) and `ModulithCore<Module>-<env-slug>` the functions,
  queues and pipes.
- **Hexagonal inside each module**, enforced by `${AVILA_REPOS_ROOT}/cdk-modulith-core/.importlinter`:
  a pure domain, inbound and outbound sides that never see each other's ports, wiring only in
  `lambdas`, and `Modules are independent` across modules.
- **Events leave from the table stream**, never from application code: an EventBridge Pipe reads the
  stream's `INSERT`s, shapes the event and puts it on the platform bus; consumers read from SQS with a
  dead-letter queue and report partial batch failures. No module publishes an event today: AVL-21
  removed `person.created`, the only one.
- **A module registers its own routes** on the BFF's web API (AVL-20), reading
  `cdk-bff-subscriptions`'s `web-api/api-id` and `web-api/session-authorizer-id`, through
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/web_api_route.py`; the person module owns
  `/v1/people/*`.
- **One HTTP function per module** (ADR-017 decision 6f): a Powertools `APIGatewayHttpResolver`
  routes the module's paths, and each controller returns a Powertools `Response`. The person module
  follows it; the identity module, being retired, does not.
- **Facts about the caller come from the authorizer context** (`requestContext.authorizer.lambda`), never
  from the body: `identityId` and `personId`. A missing, `null` or empty `personId` means "no person".
- **Identifiers are ULIDs**; `personId` is derived from `identityId`
  ([`data-models/person.md`](../../data-models/person.md)) with the same function as
  `cdk-bff-subscriptions`' `to_person_id`; both repositories pin the same four test vectors.
- **Creating a person is idempotent** (AVL-21): a conditional put on the derived key; a repeat answers
  `201` with the stored person.
- **SSM paths are written inline** and pinned by exact-name tests, as in every repository here.

## Forbidden

- **A module never imports another module** (import-linter `independence`).
- **A module never writes another module's table.**
- **No CloudFormation exports**, no access keys (SSO profiles only), and no `deploy-prod` by anyone but
  the owner.
- **No personal data in events** without a recorded reason: an event lands in every consumer's queue,
  dead-letter queue and logs.

## Non-standard Tooling

- **A `uv` workspace** on Python 3.14; each module's artifact holds only that module's dependencies
  (`${AVILA_REPOS_ROOT}/cdk-modulith-core/scripts/build_artifact.sh`).
- **`python-ulid`** for identifiers; **WireMock** as the Cognito admin API in tests.
- **mutmut** covers the CDK code only: it cannot map mutants under the workspace's per-module source
  layout.

## Where it differs from the agreed design

The repository's own `modules.md` still states the shape before
[ADR-017](../../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md). Each change
below is agreed and ticketed, not yet built; until it lands, the code and `modules.md` are the truth for
how things run, and ADR-017 for where they are going.

- **The identity module** still has one Lambda per use case, and `GET /v1/identities/me` is still
  registered by the BFF. The BFF owns identities since AVL-16; ticket AVL-17 serves the route from its
  `auth` function and AVL-23 removes this module.
- **The web still polls for the person link**, which no longer exists: ticket AVL-25 derives the
  onboarding step from whether the person exists.
- **`get_identity` calls Cognito `AdminGetUser` per request** for the email; ADR-017 decision 6d stores
  it on the identity row ([`risks/cognito-admin-api-on-request-path.md`](../../risks/cognito-admin-api-on-request-path.md)).
- **The `identities` table and `create_identity` are still here** but no longer used by sign-in: the BFF
  creates identities in its own table since AVL-16, and identities created since then exist only there
  ([`risks/identity-cutover-interim-gaps.md`](../../risks/identity-cutover-interim-gaps.md)).
- **The packaged artifact embeds the building checkout's `.venv` path**, so a build from another checkout
  shows a `Code.S3Key` change on every function with identical code (noted in AVL-24 and AVL-32; not
  ticketed).
