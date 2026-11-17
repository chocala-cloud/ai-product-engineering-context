---
type: reference
scope: repo:cdk-modulith-core
section_path: arc42/§5-building-blocks
last_updated: 2026-11-17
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

> `status` is `needs-review`: AI-drafted from the merged code for AVL-5 on 2026-11-17 (`main` at
> `eced951`); awaiting a named human's curation (ADR-015). Verify every claim below before relying on
> it.

The internal building blocks of the domain-services repository (arc42 §5, C4 Component level): a modular
monolith whose modules are closed packages in one `uv` workspace, each with its own stacks, tables,
functions and artifact. It exists because the structure is non-obvious: the modules share a repository
and a namespace but never import each other, and the only link between the two modules today is an
event that crosses the platform's bus. Commands and conventions are in
[`repos/cdk-modulith-core/CONTEXT.md`](CONTEXT.md).

## Layout

- `${AVILA_REPOS_ROOT}/cdk-modulith-core/app.py` builds every stack for both environments.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks` holds a data stack and a function stack per module.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/identity` — package `modulith_core.identity`: the
  Cognito user behind each sign-in and its link to a person. Use cases `create_identity` (invoked),
  `get_identity` (HTTP) and `link_person_to_identity` (SQS).
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/person` — package `modulith_core.person`: the person as
  the domain knows them. Use case `create_person` (HTTP).
- Each module has the hexagonal layers `domain/` (model, ports, use cases), `adapter/inbound` (HTTP,
  invoke and event handlers), `adapter/outbound` (DynamoDB, and Cognito for identity), `config/` and
  `lambdas/`.
- `${AVILA_REPOS_ROOT}/cdk-modulith-core/scripts/build_artifact.sh` writes **one artifact per module**, `dist/<module>/package`, holding only
  that module's dependencies and its own `modulith_core.<module>` subpackage.

## How the parts relate

| Stack                                 | Owns                                                                                                                                     |
| ------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `ModulithCoreIdentityData-<env-slug>` | the `identities` table (key `providerSubject`, index `byIdentityId`) and its `identities-table-arn` parameter                            |
| `ModulithCoreIdentity-<env-slug>`     | `create_identity`, `get_identity`, `link_person_to_identity`; the `person.created` rule, queue and dead-letter queue; two ARN parameters |
| `ModulithCorePersonData-<env-slug>`   | the `persons` table (key `personId`, stream `NEW_IMAGE`)                                                                                 |
| `ModulithCorePerson-<env-slug>`       | `create_person` and its ARN parameter; the pipe from the `persons` stream to the platform bus, with its dead-letter queue                |

**The person link.** `create_person` writes a row in `persons`. The `persons` stream feeds an EventBridge
Pipe that keeps only `INSERT`s and puts `person.created { personId, identityId }` (source
`modulith-core.person`) on the platform bus. A rule in the identity stack sends it to an SQS queue, and
`link_person_to_identity` sets `personId` on the identity row. Neither module knows the other: the pipe
belongs to `person`, the rule and the queue to `identity`.

```mermaid
flowchart LR
  bff["cdk-bff-subscriptions<br/>routes and callback"]
  subgraph person["module person"]
    cp["create_person"]
    persons[("persons<br/>stream NEW_IMAGE")]
    pipe["Pipe: INSERT → person.created"]
  end
  bus{{"platform bus<br/>cdk-platform-infra"}}
  subgraph identity["module identity"]
    rule["rule person.created → SQS"]
    link["link_person_to_identity"]
    ci["create_identity"]
    gi["get_identity"]
    identities[("identities")]
  end
  bff -->|"POST /v1/people"| cp
  bff -->|"GET /v1/identities/me"| gi
  bff -->|"invoke at first login"| ci
  cp --> persons --> pipe --> bus --> rule --> link --> identities
  ci --> identities
  gi --> identities
```

The diagram shows the same paths as the prose: the BFF reaches three functions directly, and the only
module-to-module path goes through the persons stream, the pipe, the platform bus and the identity queue.

## Boundaries that must not break

- **Modules are independent**: import-linter's `independence` contract in
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/.importlinter`, run by `make check`.
- **Each module's domain is pure**, and only its `lambdas` package wires adapters to use cases.
- **A module's artifact never contains another module**: the build exports one workspace member at a
  time, and the packaging test runs each artifact in the arm64 Lambda image.
- **IAM follows the module**: each function's role names only its own module's table, index, queue or the
  Cognito user pool; the pipe's role may only read the stream and put on the bus.

## Related decisions

- [ADR-012](../../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 12 — the domain
  services share one repository, kept apart by stacks, tables, IAM and import-linter.
- [ADR-017](../../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) — decisions
  6b, 6c, 6d and 6f change this structure: one HTTP function per module, `personId` derived without the
  link pipe, the email on the identity row, and the identity mapping moved to the auth component.
- [`patterns/communication-across-boundaries.md`](../../patterns/communication-across-boundaries.md) and
  [`patterns/dynamodb-table-per-entity.md`](../../patterns/dynamodb-table-per-entity.md).
