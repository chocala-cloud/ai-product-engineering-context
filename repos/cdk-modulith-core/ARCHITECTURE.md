---
type: reference
scope: repo:cdk-modulith-core
section_path: arc42/§5-building-blocks
last_updated: 2026-11-20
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
    data-models/identity.md,
    data-models/person.md,
    flows/onboarding.md,
    infrastructure/serverless-backend.md,
    patterns/communication-across-boundaries.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    methodology/ADR-026-per-repo-architecture-view.md,
  ]
---

# ARCHITECTURE.md — cdk-modulith-core

> `status` is `needs-review`: AI-drafted from the merged code for AVL-5 on 2026-11-17, updated from the
> merged code for AVL-20, AVL-21, AVL-24 and AVL-32 on 2026-11-20 (`main` at `bc81d90`); awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.

The internal building blocks of the domain-services repository (arc42 §5, C4 Component level): a modular
monolith whose modules are closed packages in one `uv` workspace, each with its own stacks, tables,
functions and artifact. It exists because the structure is non-obvious: the modules share a repository
and a namespace but never import each other, and since AVL-21 nothing links the two modules: `personId` is derived from `identityId` on both sides
(ADR-012 decision 3, ADR-017 decision 6c). Commands and conventions are in
[`repos/cdk-modulith-core/CONTEXT.md`](CONTEXT.md).

## Layout

- `${AVILA_REPOS_ROOT}/cdk-modulith-core/app.py` builds every stack for both environments.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks` holds a data stack and a function stack per module,
  the dashboard stack and the GitHub access stack.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/web_api_route.py` is this repository's copy of the BFF's
  route construct, with an empty anonymous list: a route without an authorizer fails synth.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/identity` — package `modulith_core.identity`: the
  Cognito user behind each sign-in. Use cases `create_identity` (no caller since AVL-16) and
  `get_identity` (HTTP); the link to a person was removed by AVL-21. The module is being retired (AVL-23).
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/person` — package `modulith_core.person`: the person as
  the domain knows them. Use case `create_person`, served by one HTTP function with a Powertools router
  (`lambdas/http_function.py`, AVL-20).
- Each module has the hexagonal layers `domain/` (model, ports, use cases), `adapter/inbound` (HTTP,
  invoke and event handlers), `adapter/outbound` (DynamoDB, and Cognito for identity), `config/` and
  `lambdas/`.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/scripts/build_artifact.sh` writes **one artifact per module**, `dist/<module>/package`, holding only
  that module's dependencies and its own `modulith_core.<module>` subpackage.

## How the parts relate

| Stack                                 | Owns                                                                                                                                        |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `ModulithCoreIdentityData-<env-slug>` | the `identities` table (key `providerSubject`, index `byIdentityId`) and its `identities-table-arn` parameter                               |
| `ModulithCoreIdentity-<env-slug>`     | `create_identity` and `get_identity`, and their two ARN parameters                                                                          |
| `ModulithCorePersonData-<env-slug>`   | the `persons` table (key `personId`, no stream since AVL-21)                                                                                |
| `ModulithCorePerson-<env-slug>`       | the person HTTP function and its route `POST /v1/people` on the BFF's web API                                                               |
| `ModulithCoreCloudWatch-<env-slug>`   | the dashboard `modulith-core-<env-slug>`: errors, duration, invocations and concurrency of every function the module stacks expose (AVL-32) |
| `GithubAccessModulithCore-<env-slug>` | the GitHub Actions deploy and diff roles, on the account's existing OIDC provider; deployed locally only (AVL-24)                           |

**Creating a person** (AVL-21). `POST /v1/people` puts the person on the `personId` derived from the
caller's `identityId`, with `attribute_not_exists(personId)`. A repeated or concurrent request reads the
stored person and answers `201` with it, so the identity is the idempotency key; an 80-bit collision
fails the invocation. The BFF derives the same `personId` when it creates the identity (AVL-16), so
nothing has to link them: the `persons` stream, the pipe, the `person.created` event, the queue and
`link_person_to_identity` are gone, and the modulith publishes no event today.

```mermaid
flowchart LR
  bff["cdk-bff-subscriptions<br/>web API · identity route"]
  subgraph person["module person"]
    cp["person HTTP function"]
    persons[("persons")]
  end
  subgraph identity["module identity (being retired)"]
    ci["create_identity"]
    gi["get_identity"]
    identities[("identities")]
  end
  cp -->|"registers POST /v1/people"| bff
  bff -->|"GET /v1/identities/me"| gi
  cp --> persons
  ci --> identities
  gi --> identities
```

The diagram shows the same paths as the prose. The person module registers its own route on the BFF's
web API, and the BFF still routes `GET /v1/identities/me` to `get_identity` until AVL-17. Since AVL-16
the BFF no longer invokes `create_identity`: it creates identities in its own table, so the identity
module here is being retired (AVL-23). No path joins the two modules any more.

## Boundaries that must not break

- **Modules are independent**: import-linter's `independence` contract in
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/.importlinter`, run by `make check`.
- **Each module's domain is pure**, and only its `lambdas` package wires adapters to use cases.
- **A module's artifact never contains another module**: the build exports one workspace member at a
  time, and the packaging test runs each artifact in the arm64 Lambda image.
- **IAM follows the module**: each function's role names only its own module's table, index or the
  Cognito user pool.

## Related decisions

- [ADR-012](../../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 12 — the domain
  services share one repository, kept apart by stacks, tables, IAM and import-linter.
- [ADR-017](../../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) — decisions
  6b, 6c, 6d, 6e and 6f: one HTTP function per module (person done), each repository registering its own
  routes (person done), `personId` derived without the link pipe (done, AVL-21), the email on the identity row, and the
  identity mapping moved to the auth component (done in the BFF; this module's removal is AVL-23).
- [`patterns/communication-across-boundaries.md`](../../patterns/communication-across-boundaries.md) and
  [`patterns/dynamodb-table-per-entity.md`](../../patterns/dynamodb-table-per-entity.md).
