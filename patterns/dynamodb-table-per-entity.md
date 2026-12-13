---
type: pattern
scope: system-wide
section_path: arc42/§8-crosscutting
last_updated: 2026-12-13
status: needs-review
tags:
  [
    pattern,
    dynamodb,
    data-modelling,
    tables,
    naming,
    camelcase,
    ttl,
    encryption,
    isolation,
    lambda,
    events,
  ]
related_docs:
  [
    patterns/README.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    data-models/person.md,
    data-models/identity.md,
    data-models/organization.md,
    data-models/member.md,
    data-models/invitation.md,
    data-models/subscription.md,
    data-models/billing-account.md,
    decisions/ADR-015-kudos-service-and-tables.md,
  ]
---

# Pattern: DynamoDB data modelling — one table per entity, one service per stack, functions grouped per module, camelCase and provider-neutral attributes, `orgId`-first keys

> `status` is `needs-review`: AI-drafted on 2026-09-28/29 from the author's decisions; no table exists in
> code yet. Revised on 2026-11-06 after a review of `identities` and `persons`: the derived `personId`, the
> absent-not-`NULL` rule and the `byIdentityId` projection. Revised on 2026-11-16 by
> [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md):
>
> - functions are grouped per module instead of one per use case;
> - a write owned by another service is never a synchronous Lambda invocation.
>
> Updated on 2026-11-22 from the merged code for AVL-17: the `identities` row stores the email and its
> `byIdentityId` index projects `ALL`.
>
> Awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.

## Summary

Every domain service of the platform is its own CDK stack (a package of the domain-services repository, `cdk-modulith-core`), keeps its data in
DynamoDB **one table per entity**, and exposes its behaviour through the functions
[`patterns/lambda-function-granularity.md`](lambda-function-granularity.md) defines: one per module's
HTTP surface, plus its event consumers. Each function has IAM grants for exactly the tables its routes
touch. A table is written only by
its owner; other repositories may read it through an SSM-published ARN and a read-only grant, because a
stack boundary is not a data boundary — IAM is. The rules below fix what a table looks like — key style,
attribute naming, timestamps, TTL, what is hashed and what is encrypted, no provider names, how
organization isolation is expressed in the key — so that authorizers, business Lambdas and reviewers rely
on one shape everywhere. The author chose tables per entity over a single-table design on 2026-09-28: the
platform's access patterns lose nothing (`BatchGetItem` and `TransactWriteItems` both span tables) and
per-entity tables are easier to read, evolve and secure
([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md), Alternative D).

## How It Works Here

DynamoDB has no "database" grouping: tables are flat within an account and region. What groups them is
**ownership** — the stack that creates them — and the SSM contract that lets another repository read
one ([`patterns/cross-repo-infrastructure-contracts.md`](cross-repo-infrastructure-contracts.md)). A Lambda
in any stack of the same account reads a table created by another stack as soon as its role holds a grant
on that table's ARN — which is how the authorizers of both API entries read `identities`, `members`
and `organizations` without owning them. What a stack boundary does fix is **who writes** and **who
deploys**.

The tables decided so far (none in code on 2026-09-30):

| Table                          | Owner (repository)                                         | Partition key / sort key                     | Style                                                                                                                                                      | Read by others                                                                             |
| ------------------------------ | ---------------------------------------------------------- | -------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `sessions`                     | `cdk-bff-subscriptions`                                    | `sessionIdHash`                              | key-value, TTL on `ttl`                                                                                                                                    | — (`lambda-auth` and the session authorizer are the owner)                                 |
| `identities`                   | the auth component (`cdk-bff-subscriptions`, since AVL-16) | `providerSubject` (`cognito#<poolId>#<sub>`) | key-value — one `sub` maps to one identity; GSI `byIdentityId` projecting `ALL` since AVL-17 (the email is read with `personId` and `status`)              | the `auth` function and the session authorizer; the mobile entry's authorizer (ADR-017 6j) |
| `persons`                      | `svc-person`                                               | `personId` (derived from `identityId`)       | key-value — one person per identity, by its key                                                                                                            | —                                                                                          |
| `organizations`                | `svc-organizations`                                        | `orgId`                                      | key-value; GSI `byParent`                                                                                                                                  | both authorizers                                                                           |
| `organizationSlugs`            | `svc-organizations`                                        | `slug`                                       | key-value — one item per slug, `TAKEN` or `RETIRED`, TTL on `ttl`; makes the slug unique (since 2026-12-11)                                                | both authorizers, to resolve `X-Org`                                                       |
| `subscriberCounters`           | `svc-organizations`                                        | `subscriberId`                               | key-value — counts a subscriber's free organizations, only the free ones (since 2026-12-11; free only since 2026-12-12)                                    | —                                                                                          |
| `members`                      | `svc-organizations`                                        | `orgId` / `personId`                         | composite key — the organization's roster and its access, one member per person (`personId` since 2026-12-11; the access since 2026-12-12); GSI `byPerson` | both authorizers; `svc-kudos` (`GetItem`, `BatchGetItem`)                                  |
| `invitations`                  | `svc-organizations`                                        | `tokenHash`                                  | key-value, TTL on `ttl`; GSI `byOrg`                                                                                                                       | —                                                                                          |
| `subscriptions`                | `svc-subscriptions`                                        | `orgId`                                      | key-value — one current subscription per organization; `free` provisioned from `organization.created`                                                      | business Lambdas that enforce limits and status                                            |
| `subscribers`                  | `svc-subscriptions`                                        | `subscriberId`                               | key-value — `individual` (its `personId`) or `legal_entity` (since 2026-12-11)                                                                             | —                                                                                          |
| `legalEntities`                | `svc-subscriptions`                                        | `legalEntityId` (its `subscriberId`)         | key-value; GSI `byRepresentative` (since 2026-12-11)                                                                                                       | —                                                                                          |
| `plans` (provisional)          | `svc-subscriptions`                                        | the plan's name                              | key-value — the plan catalogue, written on deploy from git (since 2026-12-11)                                                                              | —                                                                                          |
| `billing`                      | `svc-billing`                                              | `billingAccountId`                           | key-value; GSI `bySubscriber`, GSI `byExternalId`                                                                                                          | —                                                                                          |
| `kudos`                        | `svc-kudos`                                                | `orgId` / `kudoId`                           | composite key — the organization's feed in one partition; GSIs `byRecipient`, `byGiver`, `byValue`, `byRecipientValue`, `byGiverValue`                     | —                                                                                          |
| `likes`, `highFives`           | `svc-kudos`                                                | `orgKudoId` (`orgId#kudoId`) / `personId`    | composite key — one reaction per member and kudo; LSI `byCreatedAt`                                                                                        | —                                                                                          |
| `comments`                     | `svc-kudos`                                                | `orgKudoId` / `commentId`                    | composite key                                                                                                                                              | —                                                                                          |
| `values`                       | `svc-kudos`                                                | `orgId` / `valueId`                          | composite key; sparse GSI `byActive` (only active values)                                                                                                  | —                                                                                          |
| `kudosSettings`                | `svc-kudos`                                                | `orgId`                                      | key-value                                                                                                                                                  | —                                                                                          |
| `kudosTemplates` (provisional) | `svc-kudos`                                                | set with its ticket                          | key-value — the suggested values, written on deploy from git (since 2026-12-11)                                                                            | —                                                                                          |
| `quotaUsage`                   | `svc-kudos`                                                | `orgPersonId` (`orgId#personId`) / `period`  | composite key — one item per member and quota period                                                                                                       | —                                                                                          |
| `memberStats`, `topKudos`      | `svc-kudos`                                                | `boardKey` / `personId` · `kudoId`           | precomputed rankings; GSIs `byKudoCount`, `byLikes` with the counter as sort key                                                                           | —                                                                                          |
| `processedEvents`              | `svc-kudos`                                                | `eventId`                                    | key-value, TTL on `ttl` — idempotency markers of the stream consumer                                                                                       | —                                                                                          |

"Key-value" and "wide-column" are not different products here: a table with only a partition key is
used as a key-value store (`GetItem`); a table with a partition key and a sort key holds several related
items in one partition and answers a `Query` for all of them (`members`: "every member of this
organization"). The composite key is used where an access pattern needs it and nowhere else.

An entity's **business meaning** — fields, states, rules — lives in `data-models/` (for example
[`data-models/member.md`](../data-models/member.md)); the **physical shape** — key schema, GSIs, TTL
attribute — lives in the owning repository's CDK code and its template tests, and is summarised in the
decision that introduced the table.

**Use cases, grouped in a function.** `svc-organizations` is not "a Lambda per table". Its use cases are
the unit of code, as inbound ports:

- `create-organization` (`POST /v1/organizations`, writing `organizations`, `organizationSlugs`,
  `members` and `subscriberCounters` in one transaction);
- `list-my-organizations` (the `members` table's `byPerson` index);
- `invite-member` (`invitations` plus an e-mail);
- `accept-invitation` (`invitations` plus `members`);
- `list-members`;
- `list-invitations`.

Since [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) they are
served by one function per module's HTTP surface, whose role covers the module's tables. Event consumers
remain separate functions.

## Rules and Conventions

- **One table per entity; the entity's owner creates it.** A repository never writes to a table created by
  another repository. Another repository may **read** a table only when the owner publishes its ARN to SSM
  (`/avila-labs/<env>/<repo>/<area>/<table>-table-arn`, `<repo>` being the owning `svc-<name>` repository) and grants read-only access, and the read is recorded in
  both repositories' contracts. Cross-entity reads inside one owner use `BatchGetItem`; cross-entity
  writes use `TransactWriteItems` (both span tables). A write that belongs to another owner goes through
  that owner:
  - inside the same function, its internal client
    ([`patterns/communication-across-boundaries.md`](communication-across-boundaries.md));
  - across functions, its HTTP route;
  - when nobody waits for it, an event on the platform bus.

  It is never a synchronous Lambda invocation
  ([`patterns/communication-across-boundaries.md`](communication-across-boundaries.md), amended
  2026-11-16).

- **Functions per module**
  ([`patterns/lambda-function-granularity.md`](lambda-function-granularity.md)). Each function has IAM
  grants for the tables its routes touch and nothing more. There is no Lambda per table.
- **No single-table design** — no generic `PK`/`SK` with type prefixes, no overloaded GSIs — unless an ADR
  says why for one service.
- **Attributes are camelCase** (`orgId`, `createdAt`, `expiresAt`), in tables and in API payloads alike;
  code written in Python maps `org_id` ↔ `orgId` at its boundary. Key attributes are named after what they
  hold (`orgId`, `personId`, `tokenHash`), never `PK`/`SK`. GSIs are named by what they answer
  (`byOrg`, `byParent`, `byIdentityId`, `byExternalId`).
- **Identifiers are ULIDs**, generated by the owner, never sequential; every entity has its own id
  (`personId`, `identityId`, `orgId`, `subscriptionId`, `billingId`). They are random, except `personId`,
  which is derived from `identityId` (see _Exceptions_).
- **No provider is named in an attribute, table, event or parameter.** The identity provider's subject is
  confined to the `identities` partition key; the billing engine's identifiers are `externalId`
  ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)). Every other table, the session
  and the user context carry `personId`, `identityId`, `orgId`.
- **Timestamps** are ISO 8601 strings in the RFC 3339 profile, **always UTC with the `Z` designator and
  millisecond precision**: `YYYY-MM-DDTHH:mm:ss.sssZ`, e.g. `2026-09-28T14:03:07.123Z` — what
  `Date.toISOString()` produces in TypeScript; Python code normalises `+00:00` to `Z`. Never a local
  offset, never a date without time. The one exception is **`ttl`**, a Number in epoch seconds, because
  DynamoDB TTL requires it.
- **TTL is garbage collection, not expiry.** DynamoDB deletes an expired item at some point after `ttl`
  (it may take hours); code always checks the logical expiry (`expiresAt`, idle windows) itself and never
  relies on the item having disappeared.
- **Hash what you only compare; encrypt what you must use.** A session id is stored as its SHA-256
  (`sessionIdHash`); an invitation token as `tokenHash`. A refresh token must be sent to Cognito later, so
  it is stored **encrypted** with the owning service's KMS key (field-level, on top of the table's
  encryption at rest) and never hashed.
- **Organization-scoped data is keyed by the organization.** Any table holding data that belongs to one
  organization uses `orgId` as its partition key, or a partition key that begins with `orgId`, so that
  `dynamodb:LeadingKeys` conditions can enforce isolation later without a migration; the value comes only
  from the authorizer context ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)).
  Person-scoped tables are keyed by `personId`.
- **Uniqueness is a primary key.** DynamoDB enforces uniqueness only on the primary key; an invariant
  that must hold (one `sub` → one identity, one identity → one person) is a partition key with a
  conditional write, never a GSI check in code. When what must be unique is not the id readers know, the
  id is derived from it, so that both are the same key (`personId` from `identityId`).
- **An attribute that is not set yet is absent, never `NULL`.** A condition such as
  `attribute_not_exists(personId)` is false when the attribute holds DynamoDB's `NULL` type, so a write
  that should happen once never happens. Python code must not send `None`: boto3 serialises it as `NULL`.
- **Creation events come from the table's stream.** Every table whose entity others may react to has a
  DynamoDB stream and an EventBridge Pipe (owned by the same stack) that turns each insert (and, where it
  matters, each change) into `<entity>.created` / `.changed` on the platform bus — change data capture
  as a transactional outbox: the event cannot be lost after the write succeeded, and application code
  never publishes it by hand ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)). No
  service attaches to another service's stream; consumers subscribe to the bus, are idempotent
  (conditional writes) and sit behind an SQS queue with retries and a DLQ.
- **Table settings:** on-demand capacity unless measured otherwise; point-in-time recovery on in `prod`;
  `RemovalPolicy.RETAIN` and deletion protection on every table that holds customer or session data, in
  every environment; encryption at rest with an AWS-owned or the owner's KMS key; streams only when a
  consumer exists.
- **Every table ships with a template test** in the owning repository pinning the key schema, the GSIs,
  the TTL attribute and the removal policy — the same discipline as the stacks in
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts` and
  `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_stack.py`.

## Exceptions

- **`members` uses a composite key** (`orgId` / `personId`) although the rule prefers simple keys: the
  authorizer's point read and the "members of this organization" query need it, and its GSI `byPerson`
  (projecting `status`) answers "organizations of this person". It remains one entity per table: since
  2026-12-12 the member is also the membership, and there is no `memberships` table.
- **`sessions` is a pure key-value table with no GSI**; a `personId` index is added only if "sign out
  everywhere" is ever required ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md)
  makes logout end one session).
- **The login state** of the OAuth flow is deliberately **not** a table: it lives in a stateless, encrypted
  cookie ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md)).
- **`identities.personId` is derived, not linked.** The auth component writes it when it creates the
  identity (AVL-16), with the same derivation `svc-person` uses for the person's key, so no event has to
  tell the identity which person it has (the `person.created` link was removed by AVL-21).
- **`persons.personId` is derived, not random.** It keeps the 48-bit timestamp of `identityId` and takes
  its 80 random bits from `SHA-256("person:" + identityId)`, so every `POST /v1/people` of one identity
  computes the same key and a conditional put admits only one person. `persons` stores `identityId` too,
  to tell a retry (same identity: return the person) from a hash collision (fail and alert)
  ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 3).
- **`subscriptions` is written by a consumer of another service's event** (`organization.created`) as
  well as by billing events — still only by its owner, `svc-subscriptions`. Since 2026-12-11 nothing reads
  a missing row as `free`: the limits reach other modules with `subscription.changed`
  ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)).
- **`identities` is also written by the organizations module**, when an invitation creates the invitee's
  identity, and only through the `auth` library that owns its schema (since 2026-12-11, [ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md)).
  The library is not built until the mobile app (decided 2026-12-13); how the module writes meanwhile is
  that ADR's open item 6.
- **`likes` and `highFives` carry a local secondary index** (`byCreatedAt`) — the rules above speak only
  of GSIs. An LSI is declared only when the table is created and can never be removed, so it is part of
  the first deploy ([ADR-015](../decisions/ADR-015-kudos-service-and-tables.md)).
- **`svc-kudos`' streams also feed its own consumer**, not only a Pipe to the bus: `update-stats` reads the
  `kudos`, `likes` and `highFives` streams to maintain the ranking tables, idempotently through
  `processedEvents`. It is still the owner reading its own streams
  ([ADR-015](../decisions/ADR-015-kudos-service-and-tables.md)).

## Related Decisions

- [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md): the identity, person and
  organizations tables, the `orgId`-first key rule, repositories per stack and Lambdas per use case.
- [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md): creation events as the seam;
  nothing provisioned ahead of the user.
- [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md): the `subscriptions` and `billing`
  tables and provider-neutral naming.
- [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md): the `sessions` table and what
  it holds.
- [ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md): ownership by lifecycle
  and the SSM contract through which a table or function ARN is shared.
