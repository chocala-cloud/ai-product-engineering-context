---
type: reference
scope: repo:cdk-modulith-core
section_path: arc42/§1-§5
last_updated: 2026-12-13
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
> merged code for AVL-20, AVL-21, AVL-24 and AVL-32 on 2026-11-20 (`main` at `bc81d90`), and from the
> merged code for AVL-23 and AVL-45 on 2026-11-22 (`main` at `ff97262`), on 2026-11-24 from the lessons
> of the first production rollout (AVL-49), and on 2026-12-01 from AVL-48 (`a619fa1`, pushed to `main`
> without a pull request); awaiting a named human's curation (ADR-015). Verify every claim below before
> relying on it. Updated on 2026-12-13 from the merged code for AVL-56 (`8943bf0`, `0405a43`):
> production deploys wait for the owner's approval. Updated on 2026-12-13 from the merged code for
> AVL-30, AVL-75 and AVL-76 (`main` at `ebe5f03`).

Implementation guidance for the **domain-services repository**: one repository of independent modules,
today `person`, `organizations` (AVL-30) and the catalogue module, `catalog` (AVL-75); AVL-23 removed
the `identity` module once the BFF's auth component owned identities.
What it owns and its SSM contract are in [`repos.md`](../../repos.md); its modules, stacks and artifacts
in [`repos/cdk-modulith-core/ARCHITECTURE.md`](ARCHITECTURE.md); the entity in
[`data-models/person.md`](../../data-models/person.md). The repository's own rules are under
`${AVILA_REPOS_ROOT}/cdk-modulith-core/.claude/rules` — `modules.md` above all — and win over this page
when they disagree.

## Commands

The table is in `${AVILA_REPOS_ROOT}/cdk-modulith-core/README.md`. What is not obvious from it:

- **`make synth` builds every module's artifact first** (`make package` writes `dist/<module>/package`).
- **`make test-int`, `make test-func` and `make coverage` need Docker**: the tests start DynamoDB Local
  through testcontainers, one container per session. The WireMock container support stays for the next
  modules, but no test starts it since AVL-23 removed the only module that called Cognito.
- **`make test-pkg`** runs each module's artifact in the arm64 Lambda image.
- **GitHub Actions deploys** (AVL-24): CI on every pull request and push to `main`; a `cdk diff` of both
  environments on every pull request; dev on every push to `main`; production from a `v*.*.*` tag, once
  the owner approves the deploy job in the GitHub environment `production` (AVL-56). AWS access is GitHub
  OIDC with no stored keys. The development role trusts `main`; the production role trusts only the
  owner's runs in `production`, never a ref
  (`${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/config/environments.py`), and a pre-commit hook keeps
  `environment: production` on that job
  ([`infrastructure/ci-cd-github-actions.md`](../../infrastructure/ci-cd-github-actions.md)).
- **Destructive changes are deployed by hand**: the workflows run with `--require-approval destructive`,
  so a replacement or a deletion fails the run, and the owner runs `make deploy-dev` or
  `make deploy-prod` from a workstation. `make deploy-github-stack-dev|prod` deploys the roles CI runs as,
  which no workflow touches. When a change deletes and recreates stacks, a `RETAIN` table goes only after
  its stack: on 2026-11-23 the first production release failed (`UPDATE_FAILED`, the `persons` table does
  not exist) because the table was deleted while `ModulithCorePersonData-production` was still alive, and
  passed once the owner deleted the stacks and re-ran it.
- **The packaging tests run the arm64 Lambda image under QEMU** on x86 runners; the fixture waits for the
  runtime emulator before invoking, because a retried invoke crashes it.
- **Tooling through mise** when `uv` or `node` are not on the `PATH`: `mise exec -- make check`.

## Conventions

- **A module is a workspace member**: `modules/<module>/pyproject.toml` named `modulith-core-<module>`,
  package `modulith_core.<module>`. `modulith_core` is a **namespace package** — never add a
  `modulith_core/__init__.py`. Adding a module is the checklist in `${AVILA_REPOS_ROOT}/cdk-modulith-core/.claude/rules/modules.md`.
- **Two stacks per module**: `ModulithCore<Module>Data-<env-slug>` holds the tables (deletion
  protection, point-in-time recovery, `RETAIN`) and `ModulithCore<Module>-<env-slug>` the functions,
  queues and pipes. A module without tables has no data stack: `catalog` (AVL-75).
- **Hexagonal inside each module**, enforced by `${AVILA_REPOS_ROOT}/cdk-modulith-core/.importlinter`:
  a pure domain, inbound and outbound sides that never see each other's ports, wiring only in
  `lambdas`, and `Modules are independent` across modules.
- **Events leave from the table stream**, never from application code: an EventBridge Pipe reads the
  stream's `INSERT`s, shapes the event and puts it on the platform bus; consumers read from SQS with a
  dead-letter queue and report partial batch failures. The organizations module publishes
  `organization.created`, carrying the organization (AVL-30); AVL-21 removed `person.created`.
- **A module registers its own routes** on the BFF's web API (AVL-20), reading
  `cdk-bff-subscriptions`'s `web-api/api-id` and `web-api/session-authorizer-id`, through
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/web_api_route.py`; the person module owns
  `/v1/people/*`, the organizations module `/v1/organizations/*` and the route
  `GET /v1/people/me/organizations` inside the person's prefix (AVL-30), and the catalog owns `/v1/values/*`, `/v1/plans/*` and the one route
  `GET /v1/organizations/categories` (AVL-75).
- **One HTTP function per module** (ADR-017 decision 6f): a Powertools `APIGatewayHttpResolver`
  routes the module's paths, and each controller returns a Powertools `Response`. The person module
  follows it: its function serves `POST /v1/people` and `GET /v1/people/me` (AVL-45), with one cached
  port builder per use case over one shared `persons` table. The catalog's function serves its three routes
  from constants (AVL-75), and the organizations function its three (AVL-30).
- **Facts about the caller come from the authorizer context** (`requestContext.authorizer.lambda`), never
  from the body: `identityId` and `personId`. A missing, `null` or empty `personId` means "no person".
- **Identifiers are ULIDs**; `personId` is derived from `identityId`
  ([`data-models/person.md`](../../data-models/person.md)) with the same function as
  `cdk-bff-subscriptions`' `to_person_id`; both repositories pin the same four test vectors.
- **Creating a person is idempotent** (AVL-21): a conditional put on the derived key; a repeat answers
  `201` with the stored person, which the use case reads strongly consistent (`ff97262`).
- **`me` is a reserved segment under `/v1/people/`** (AVL-45): `GET /v1/people/me` reads the caller's
  person at the id derived from `identityId`, with one strongly consistent `GetItem`. It answers `200`
  with the body of the `201`, or `404` with `code: person_not_found`, so a caller can tell it from the
  HTTP API's own `404` for a route it lacks. A person of another identity at that id fails the
  invocation, as on creation.
- **The catalogue is constants in code** (AVL-75): the categories, kinds, values and plans live in
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/catalog/src/modulith_core/catalog/domain/model/catalog.py`, answered as bare arrays of codes and English names that the
  web translates by code. A unit test fails when a kind could start with more values than its plan's
  `maxValues`, so adding a value means raising the limit or narrowing the value.
- **Enum values are upper case** (ADR-012 decision 2): the person's `status` is `ACTIVE` since AVL-76.
  Persons stored before it hold `active`, so the repository reads the stored value with `.upper()` until
  the owner's one-off rewrite has run in both accounts; a follow-up removes that read.
- **SSM paths are written inline** and pinned by exact-name tests, as in every repository here.
- **The design rules are checked, not only read** (AVL-48): the rules under
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/.claude/rules/design` name the check behind each one.
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/scripts/check_conventions.py` checks what ruff and complexipy
  cannot (no function that only raises or returns an exception, comprehensions with at most one `for` and
  one `if`, frozen dataclasses with tuple fields, `validate_*` and `require_*` returning `None`) and runs in
  pre-commit, so in CI too; ruff adds `RET`, `PERF` and `ERA`; complexipy caps cognitive complexity at 10
  and now covers `${AVILA_REPOS_ROOT}/cdk-modulith-core/scripts` too.

## Forbidden

- **A module never imports another module** (import-linter `independence`), except through the callee's
  `adapter/inbound/internal` client, called from the caller's `adapter/outbound/internal` adapter and
  wired by its `lambdas`, with one `ignore_imports` line per edge. The first edge is organizations →
  person (AVL-30); the catalog's `CatalogInternalClient` (AVL-75) has no caller yet.
- **A module never writes another module's table.**
- **No CloudFormation exports**, no access keys (SSO profiles only), and no `deploy-prod` by anyone but
  the owner.
- **No personal data in events** without a recorded reason: an event lands in every consumer's queue,
  dead-letter queue and logs.

## Non-standard Tooling

- **A `uv` workspace** on Python 3.14; each module's artifact holds only that module's dependencies
  (`${AVILA_REPOS_ROOT}/cdk-modulith-core/scripts/build_artifact.sh`).
- **`python-ulid`** for identifiers. **WireMock** stays in the test harness for later modules; no module
  uses it since AVL-23.
- **mutmut** covers the CDK code only: it cannot map mutants under the workspace's per-module source
  layout.
- **A Claude Code edit hook** (AVL-48): `${AVILA_REPOS_ROOT}/cdk-modulith-core/.claude/hooks/check-python.sh`
  formats each `.py` file Claude writes and returns ruff, complexipy, the conventions script and any
  broken import-linter contract as a hook error; `F401` and mypy are left to `make check`. The script is
  versioned, but it is registered in the git-ignored local `.claude/settings.json`, which
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/.orca/setup-worktree.sh` copies into each worktree: a fresh
  clone does not run it.

## Where it differs from the agreed design

- **The repository's own `modules.md` still says one Lambda per use case**
  (`${AVILA_REPOS_ROOT}/cdk-modulith-core/.claude/rules/modules.md`), while the person module runs one
  HTTP function, as [ADR-017](../../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md)
  decision 6f agreed. The code is the truth for how things run; the rule file needs the update.
- **The packaged artifact embeds the building checkout's `.venv` path**, so a build from another checkout
  shows a `Code.S3Key` change on every function with identical code (noted in AVL-23, AVL-24 and AVL-32;
  not ticketed).
