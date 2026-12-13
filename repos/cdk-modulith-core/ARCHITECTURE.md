---
type: reference
scope: repo:cdk-modulith-core
section_path: arc42/§5-building-blocks
last_updated: 2026-12-13
status: needs-review
tags:
  [
    architecture,
    building-blocks,
    modulith,
    modules,
    uv-workspace,
    stacks,
    artifact,
    eventbridge,
  ]
related_docs:
  [
    repos/cdk-modulith-core/CONTEXT.md,
    repos.md,
    data-models/person.md,
    data-models/value.md,
    flows/onboarding.md,
    infrastructure/serverless-backend.md,
    patterns/communication-across-boundaries.md,
    patterns/lambda-x-ray-active-tracing.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    methodology/ADR-026-per-repo-architecture-view.md,
  ]
---

# ARCHITECTURE.md — cdk-modulith-core

> `status` is `needs-review`: AI-drafted from the merged code for AVL-5 on 2026-11-17, updated from the
> merged code for AVL-20, AVL-21, AVL-24 and AVL-32 on 2026-11-20 (`main` at `bc81d90`), and from the merged
> code for AVL-23 and AVL-45 on 2026-11-22 (`main` at `ff97262`), and for AVL-54 on 2026-12-07 (`main` at
> `0405a43`), and from the
> merged code for AVL-75 and AVL-76 on 2026-12-13, documented as merged at the owner's request before
> their pull requests (`cdk-modulith-core#46` and `#45`) merge; AVL-30's `#44` merged on
> 2026-12-13 (`7e237c9`), and its `organizations` module is not described here yet; awaiting a named human's curation
> (ADR-015). Verify every claim below before relying on it.

The internal building blocks of the domain-services repository (arc42 §5, C4 Component level): a modular
monolith whose modules are closed packages in one `uv` workspace, each with its own stacks, tables,
functions and artifact. It exists because the structure is non-obvious: the modules share a repository
and a namespace and import each other only through an internal client. Since AVL-23 the `person` module
has been the first; the catalogue module, `catalog` (AVL-75), serves the onboarding's lists. The identity
mapping lives in the auth component of `cdk-bff-subscriptions` (ADR-017 decision 6b), and `personId` is
derived from `identityId` on both sides, so nothing links them (ADR-012 decision 3, ADR-017 decision 6c).
Commands and conventions are in [`repos/cdk-modulith-core/CONTEXT.md`](CONTEXT.md).

## Layout

- `${AVILA_REPOS_ROOT}/cdk-modulith-core/app.py` builds every stack for both environments.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks` holds a data stack and a function stack per module
  (a module without tables, like `catalog`, has no data stack), the dashboard stack and the GitHub access
  stack.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/web_api_route.py` is this repository's copy of the BFF's
  route construct, with an empty anonymous list: a route without an authorizer fails synth.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/person` — package `modulith_core.person`: the person as
  the domain knows them. Use cases `create_person` and `get_person` (AVL-45), served by one HTTP function
  with a Powertools router (`lambdas/http_function.py`, AVL-20).
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/catalog` — package `modulith_core.catalog` (AVL-75): the
  categories of group with their kinds, the values and the plans with their entitlements, as constants in
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/catalog/src/modulith_core/catalog/domain/model/catalog.py`. One HTTP function serves them, and other modules read them through
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/catalog/src/modulith_core/catalog/adapter/inbound/internal/catalog_internal_client.py`.
- Each module has the hexagonal layers `domain/` (model, ports, use cases), `adapter/inbound` (HTTP
  controllers, and `internal` for the client other modules call), `adapter/outbound` (DynamoDB), `config/`
  and `lambdas/`.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/scripts/build_artifact.sh` writes **one artifact per module**, `dist/<module>/package`, holding only
  that module's dependencies and its own `modulith_core.<module>` subpackage.

## How the parts relate

| Stack                                 | Owns                                                                                                                                                                                                   |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `ModulithCorePersonData-<env-slug>`   | the `persons` table (key `personId`, no stream since AVL-21)                                                                                                                                           |
| `ModulithCorePerson-<env-slug>`       | the person HTTP function, with X-Ray active tracing (AVL-54), and its routes on the BFF's web API, `POST /v1/people` and `GET /v1/people/me` (AVL-45), each with its own integration                   |
| `ModulithCoreCatalog-<env-slug>`      | the catalog HTTP function `modulith-core-catalog-http-<env-slug>`, with X-Ray and no data permission, and its routes `GET /v1/organizations/categories`, `GET /v1/values` and `GET /v1/plans` (AVL-75) |
| `ModulithCoreCloudWatch-<env-slug>`   | the dashboard `modulith-core-<env-slug>`: errors, duration, invocations and concurrency of every function the module stacks expose (AVL-32), the person and catalog functions since AVL-75             |
| `GithubAccessModulithCore-<env-slug>` | the GitHub Actions deploy and diff roles, on the account's existing OIDC provider; deployed locally only (AVL-24)                                                                                      |

**Creating a person** (AVL-21). `POST /v1/people` puts the person on the `personId` derived from the
caller's `identityId`, with `attribute_not_exists(personId)`. A repeated or concurrent request reads the
stored person and answers `201` with it, so the identity is the idempotency key; an 80-bit collision
fails the invocation. The BFF derives the same `personId` when it creates the identity (AVL-16), so
nothing has to link them: the `persons` stream, the pipe, the `person.created` event, the queue and
`link_person_to_identity` are gone, and the modulith publishes no event today.

**Reading one's own person** (AVL-45). `GET /v1/people/me` derives the same `personId` from the caller's
`identityId` and reads it with one strongly consistent `GetItem`: `200` with the body of the `201`, or
`404` with `code: person_not_found`. The web derives the onboarding step from it (AVL-25).

**Reading the catalogue** (AVL-75). The three routes answer bare JSON arrays of codes and English names,
which the web translates by code: the 4 categories with their 9 kinds, the values with the categories,
kinds and plans each can be assigned to, and the plans with their `entitlements` (only `FREE` today). A
value is offered to a group by its category or by its kind. A unit test fails when a kind could start
with more values than its plan's `maxValues`. The internal client answers `list_assignable_values` (the
values a new group of a category and kind starts with, for kudos) and `get_entitlements` (a plan's
limits, for subscriptions), and raises `NotInCatalogError` for an unknown code instead of answering an
empty list. No module calls it yet.

![The person module's HTTP function registers two routes on the BFF's web API and writes the persons table; the catalog module's HTTP function registers three routes and has no table](ARCHITECTURE.drawio.svg)

The diagram shows the same paths as the prose. The person module registers its two routes on the BFF's
web API, behind the session authorizer, from the IDs the BFF publishes in SSM; its function reads and
writes only `persons`. The catalog module registers its three routes the same way; its content is
constants in code, so it has no table. The identity module and its two stacks are gone (AVL-23): the BFF serves
`GET /v1/identities/me` from its own table since AVL-17.

## Boundaries that must not break

- **Modules are independent**: import-linter's `independence` contract in
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/.importlinter`, run by `make check`. The one way across is a
  module's `adapter/inbound/internal` client, called from the caller's `adapter/outbound/internal`
  adapter, with one `ignore_imports` line per edge; the catalog's client has no caller yet.
- **Each module's domain is pure**, and only its `lambdas` package wires adapters to use cases.
- **A module's artifact never contains another module**: the build exports one workspace member at a
  time, and the packaging test runs each artifact in the arm64 Lambda image.
- **IAM follows the module**: each function's role names only its own module's table or index; the
  catalog function has none.

## Related decisions

- [ADR-012](../../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 12 — the domain
  services share one repository, kept apart by stacks, tables, IAM and import-linter.
- [ADR-017](../../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) — decisions
  6b, 6c, 6e and 6f: one HTTP function per module (person done), each repository registering its own
  routes (person done), `personId` derived without the link pipe (done, AVL-21), and the identity mapping
  moved to the auth component (done: AVL-16 in the BFF, and this repository's module removed by AVL-23).
- [ADR-014](../../decisions/ADR-014-subscriptions-and-billing-boundary.md) decision 9 — the plans belong to
  the catalogue module (built by AVL-75).
- [`patterns/communication-across-boundaries.md`](../../patterns/communication-across-boundaries.md) and
  [`patterns/dynamodb-table-per-entity.md`](../../patterns/dynamodb-table-per-entity.md).
