---
type: reference
scope: repo:cdk-modulith-core
section_path: arc42/§5-building-blocks
last_updated: 2026-11-22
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
    flows/onboarding.md,
    infrastructure/serverless-backend.md,
    patterns/communication-across-boundaries.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    methodology/ADR-026-per-repo-architecture-view.md,
  ]
---

# ARCHITECTURE.md — cdk-modulith-core

> `status` is `needs-review`: AI-drafted from the merged code for AVL-5 on 2026-11-17, updated from the
> merged code for AVL-20, AVL-21, AVL-24 and AVL-32 on 2026-11-20 (`main` at `bc81d90`), and from the merged
> code for AVL-23 and AVL-45 on 2026-11-22 (`main` at `ff97262`); awaiting a named human's curation
> (ADR-015). Verify every claim below before relying on it.

The internal building blocks of the domain-services repository (arc42 §5, C4 Component level): a modular
monolith whose modules are closed packages in one `uv` workspace, each with its own stacks, tables,
functions and artifact. It exists because the structure is non-obvious: the modules share a repository
and a namespace but never import each other. Since AVL-23 there is one module, `person`: the identity
mapping lives in the auth component of `cdk-bff-subscriptions` (ADR-017 decision 6b), and `personId` is
derived from `identityId` on both sides, so nothing links them (ADR-012 decision 3, ADR-017 decision 6c).
Commands and conventions are in [`repos/cdk-modulith-core/CONTEXT.md`](CONTEXT.md).

## Layout

- `${AVILA_REPOS_ROOT}/cdk-modulith-core/app.py` builds every stack for both environments.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks` holds a data stack and a function stack per module,
  the dashboard stack and the GitHub access stack.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/web_api_route.py` is this repository's copy of the BFF's
  route construct, with an empty anonymous list: a route without an authorizer fails synth.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/person` — package `modulith_core.person`: the person as
  the domain knows them. Use cases `create_person` and `get_person` (AVL-45), served by one HTTP function
  with a Powertools router (`lambdas/http_function.py`, AVL-20).
- Each module has the hexagonal layers `domain/` (model, ports, use cases), `adapter/inbound` (HTTP
  controllers today), `adapter/outbound` (DynamoDB), `config/` and `lambdas/`.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/scripts/build_artifact.sh` writes **one artifact per module**, `dist/<module>/package`, holding only
  that module's dependencies and its own `modulith_core.<module>` subpackage.

## How the parts relate

| Stack                                 | Owns                                                                                                                                                                               |
| ------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ModulithCorePersonData-<env-slug>`   | the `persons` table (key `personId`, no stream since AVL-21)                                                                                                                       |
| `ModulithCorePerson-<env-slug>`       | the person HTTP function and its routes on the BFF's web API, `POST /v1/people` and `GET /v1/people/me` (AVL-45), each with its own integration                                    |
| `ModulithCoreCloudWatch-<env-slug>`   | the dashboard `modulith-core-<env-slug>`: errors, duration, invocations and concurrency of every function the module stacks expose (AVL-32), the person function only since AVL-23 |
| `GithubAccessModulithCore-<env-slug>` | the GitHub Actions deploy and diff roles, on the account's existing OIDC provider; deployed locally only (AVL-24)                                                                  |

**Creating a person** (AVL-21). `POST /v1/people` puts the person on the `personId` derived from the
caller's `identityId`, with `attribute_not_exists(personId)`. A repeated or concurrent request reads the
stored person and answers `201` with it, so the identity is the idempotency key; an 80-bit collision
fails the invocation. The BFF derives the same `personId` when it creates the identity (AVL-16), so
nothing has to link them: the `persons` stream, the pipe, the `person.created` event, the queue and
`link_person_to_identity` are gone, and the modulith publishes no event today.

**Reading one's own person** (AVL-45). `GET /v1/people/me` derives the same `personId` from the caller's
`identityId` and reads it with one strongly consistent `GetItem`: `200` with the body of the `201`, or
`404` with `code: person_not_found`. The web derives the onboarding step from it (AVL-25).

```mermaid
flowchart LR
  bff["cdk-bff-subscriptions<br/>web API · session authorizer"]
  subgraph person["module person"]
    cp["person HTTP function"]
    persons[("persons")]
  end
  cp -->|"registers POST /v1/people and GET /v1/people/me"| bff
  cp --> persons
```

The diagram shows the same paths as the prose. The person module registers its two routes on the BFF's
web API, behind the session authorizer, from the IDs the BFF publishes in SSM; its function reads and
writes only `persons`. The identity module and its two stacks are gone (AVL-23): the BFF serves
`GET /v1/identities/me` from its own table since AVL-17.

## Boundaries that must not break

- **Modules are independent**: import-linter's `independence` contract in
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/.importlinter`, run by `make check`.
- **Each module's domain is pure**, and only its `lambdas` package wires adapters to use cases.
- **A module's artifact never contains another module**: the build exports one workspace member at a
  time, and the packaging test runs each artifact in the arm64 Lambda image.
- **IAM follows the module**: each function's role names only its own module's table or index.

## Related decisions

- [ADR-012](../../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 12 — the domain
  services share one repository, kept apart by stacks, tables, IAM and import-linter.
- [ADR-017](../../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) — decisions
  6b, 6c, 6e and 6f: one HTTP function per module (person done), each repository registering its own
  routes (person done), `personId` derived without the link pipe (done, AVL-21), and the identity mapping
  moved to the auth component (done: AVL-16 in the BFF, and this repository's module removed by AVL-23).
- [`patterns/communication-across-boundaries.md`](../../patterns/communication-across-boundaries.md) and
  [`patterns/dynamodb-table-per-entity.md`](../../patterns/dynamodb-table-per-entity.md).
