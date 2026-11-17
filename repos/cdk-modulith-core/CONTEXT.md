---
type: reference
scope: repo:cdk-modulith-core
section_path: arc42/§1-§5
last_updated: 2026-11-17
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

> `status` is `needs-review`: AI-drafted from the merged code for AVL-5 on 2026-11-17 (`main` at
> `eced951`); awaiting a named human's curation (ADR-015). Verify every claim below before relying on
> it.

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
- **Deploying is manual and owner-only**: `make deploy-dev` and `make deploy-prod` deploy every
  `ModulithCore*` stack of one environment from a workstation. There is no GitHub workflow
  ([`risks/modulith-and-platform-without-continuous-delivery.md`](../../risks/modulith-and-platform-without-continuous-delivery.md);
  ADR-017 decision 6i).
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
  dead-letter queue and report partial batch failures.
- **Facts about the caller come from the authorizer context** (`requestContext.authorizer.lambda`), never
  from the body: `identityId` and `personId`. A missing, `null` or empty `personId` means "no person".
- **Identifiers are ULIDs**; `personId` is derived from `identityId`
  ([`data-models/person.md`](../../data-models/person.md)).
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

- **One Lambda per use case** today; ADR-017 decision 6f moves each module to one HTTP function plus its
  event consumers.
- **No module creates a route** today (`cdk-bff-subscriptions` does); ADR-017 decision 6e makes each
  repository register its own routes, ticket AVL-15.
- **The person link travels by event and the web polls for it**; ADR-017 decision 6c removes the pipe,
  the link function and the polling.
- **`get_identity` calls Cognito `AdminGetUser` per request** for the email; ADR-017 decision 6d stores
  it on the identity row ([`risks/cognito-admin-api-on-request-path.md`](../../risks/cognito-admin-api-on-request-path.md)).
- **The `identities` table and `create_identity` are here**; ADR-017 decision 6b moves the identity
  mapping to the auth component in `cdk-bff-subscriptions`.
