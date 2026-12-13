---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-12-13
status: proposed
authors: []
tags:
  [
    lambda,
    granularity,
    cold-start,
    modulith,
    boundaries,
    consistency,
    transactions,
    events,
    step-functions,
    realtime,
    identity,
  ]
related_docs:
  [
    patterns/lambda-function-granularity.md,
    patterns/communication-across-boundaries.md,
    patterns/dynamodb-table-per-entity.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-016-nextjs-server-is-the-web-view-bff.md,
    repos.md,
    risks/login-path-cold-start-chain.md,
    risks/identity-ownership-crosses-repositories.md,
    risks/person-identity-link-eventual-consistency.md,
    risks/modulith-routes-registered-by-bff.md,
  ]
---

# ADR-017: Group Lambda functions by module; no synchronous Lambda-to-Lambda calls; keep consistency inside one deployable; use events only for side effects

**Status:** Proposed
**Date:** 2026-11-16 (revised 2026-11-18, 2026-11-23 and 2026-12-11)
**Authors:** _to be named before acceptance_
**Supersedes:** — (amends the "one Lambda per use case" rule of ADR-012 decision 12 and of
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md))

> AI-drafted on 2026-11-16 from a review of the code in four repositories and a search of 2025–2026
> industry practice. The author asked that review to set this repository's earlier decisions aside.
> Decisions 1–4, 6a, 6b, 6c and 6d below were agreed by the author during that session. Decisions 5,
> 6e, 6f and 7 are recommendations awaiting the author. A named human must own this record — verify
> every claim and fill **Authors** — before it is accepted (ADR-015).
>
> **Revised on 2026-11-18** (still `proposed`), with the author: decision 6j records how each API
> entry creates and reads identities — in-process, through the shared `auth` library — and
> Alternatives E to H record the options rejected for it. The identity operation is named
> `create_identity` (idempotent); it was `ensure_identity`.
>
> **Revised on 2026-11-23 for AVL-46** (still `proposed`), with the author's agreement to the AVL-46
> research: decision 4 records where each table's EventBridge Pipe is deployed, as
> `cdk-modulith-core` already does. AI-drafted; verify before relying on it (ADR-015).
>
> **Revised on 2026-12-11 for AVL-30 and AVL-46** (still `proposed`), from the author's decisions of
> 2026-12-10 and 2026-12-11:
>
> - **A module calls another through the callee's internal client**, the convention `cdk-bff-subscriptions`
>   already follows, not through an `api.py` facade (decision 3 and its constraint).
> - **The Pipe is deployed in the owning module's data stack**, next to its table, so the stream's ARN never
>   leaves that stack (decision 4).
> - **The organizations module also uses the `auth` library**, to create an invitee's identity
>   ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)); it is the one writer of `identities` outside the API entries (decision 6j and its constraint).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).
>
> **Revised on 2026-12-13 for AVL-46, by AVL-80** (still `proposed`), from the author's decisions that day:
>
> - **The `auth` library is not built until the mobile app.** Until a second entry exists, `auth` stays a
>   module of the BFF; how the organizations module creates an invitee's identity meanwhile is
>   [ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md) open item 6 (decision 6j).
> - **The catalogue module is read through its internal client**, like any module: the client runs in the
>   caller's function, so that function gets read-only grants on the catalogue's tables once they exist
>   (decision 3; [`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md)).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).

## Overview

This record fixes three rules for the serverless code of every repository:

- **Granularity.** Group Lambda functions by module or deployable surface, not one per use case.
- **No chains.** A Lambda function never invokes another one synchronously.
- **Consistency by location.** Anything the user must see at once is kept consistent inside one
  deployable, with a conditional write, a DynamoDB transaction or an in-process call. Events are for
  side effects only.

It also records how those rules apply to the code as it is today. The rules themselves live in two
patterns: [`patterns/lambda-function-granularity.md`](../patterns/lambda-function-granularity.md) and
[`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md).

## Motivation / Context

The author reported that a login "eats the cold starts of several things". The review of 2026-11-16
confirmed it in the code.

- **The login path crosses up to seven cold functions after idle.** `cdk-bff-subscriptions` deploys six
  functions — `login`, `callback`, `session`, `refresh`, `logout` and the session authorizer — from
  **one shared 26 MB artifact** that bundles `botocore` (25 MB unpacked) and `cryptography` (14 MB)
  (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_stack.py`). On a first
  login the callback also **invokes `create_identity` of `cdk-modulith-core` synchronously**
  ([`modulith_identity_client.py` as it was at `048f8e5`](https://github.com/chocala-cloud/cdk-bff-subscriptions/blob/048f8e5b548054a166fb4d3ac0b8e111418c7674/src/bff_subscriptions/adapter/outbound/identity/modulith_identity_client.py)).
  The page that follows then reaches the session function, the authorizer and `get_identity`. Detail in
  [`risks/login-path-cold-start-chain.md`](../risks/login-path-cold-start-chain.md).
- **A user-facing invariant runs on asynchronous plumbing.** Linking a new person to its identity goes
  through the `persons` stream, an EventBridge Pipe, the platform bus, SQS and a Lambda function. The
  web polls `POST /auth/refresh` until the link lands and offers a "Try again" button
  (`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/adapter/inbound/ui/person-form.tsx`).
  Detail in
  [`risks/person-identity-link-eventual-consistency.md`](../risks/person-identity-link-eventual-consistency.md).
- **Ownership crosses repositories.** The BFF reads the modulith's `identities` table directly, invokes
  its function, and registers its HTTP routes. Detail in
  [`risks/identity-ownership-crosses-repositories.md`](../risks/identity-ownership-crosses-repositories.md)
  and [`risks/modulith-routes-registered-by-bff.md`](../risks/modulith-routes-registered-by-bff.md).

**What the industry says, 2025–2026.** Sources are listed under References.

- **Synchronous Lambda-to-Lambda calls are an anti-pattern for AWS.** The caller pays while it waits,
  error handling has to be hand-written, and "the availability of the entire workflow is limited by the
  slowest function". AWS points to SQS between functions, or to Step Functions for orchestration.
- **There is no consensus on granularity; traffic decides.**
  - AWS recommends one function per well-defined task.
  - Powertools for AWS Lambda says "start with a monolithic function … and possibly break into micro
    functions if necessary".
  - A 2026 benchmark of 45 split endpoints against one function found the split version faster for a
    single cold request (781 ms against 2,582 ms), but twice as slow over six sequential hits
    (5,946 ms against 2,986 ms).
  - A login is a sequence of hits.
- **Modular-monolith guidance is to "let consistency draw your boundaries".** Use synchronous calls or a
  shared transaction where the user must see the result at once. Use events, through an outbox, for
  what the user does not wait for.

## Decision

1. **Function granularity** ([`patterns/lambda-function-granularity.md`](../patterns/lambda-function-granularity.md)).
   - Each module or service exposes **one function per HTTP surface**, which routes in-process with the
     Powertools event handler.
   - Use cases stay the unit of code, as inbound ports, not the unit of deployment.
   - Separate functions are kept only for:
     - authorizers;
     - event consumers;
     - scheduled jobs;
     - a route whose scaling, timeout, memory or permissions measurably differ from its module's.
2. **No synchronous Lambda-to-Lambda calls.** No function calls `lambda:InvokeFunction` in
   request-response mode on another function and waits for it. The first answer is to restructure:
   - move the ownership of the data;
   - derive identifiers;
   - merge the modules into one function.

   If a synchronous need remains, it goes through the owner's HTTP route, with a timeout and an
   idempotency key.

3. **Consistency inside one deployable**
   ([`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md)).
   What the user must see at once is decided in a single function:
   - inside a module: one conditional write, or a `TransactWriteItems`;
   - across modules in the same function: an in-process call to the other module's **internal client**,
     through the caller's own outbound port. _Revised on 2026-12-11:_ the callee exposes its internal client
     under `adapter/inbound/internal/`; the caller reaches it from its own `adapter/outbound/internal/`
     adapter, behind its own port; the callee's `config/` builds the client, and only the caller's
     handlers wire it. This is the convention `cdk-bff-subscriptions` already follows, and it replaces the
     `api.py` facade this decision named until then ([`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md)).

   Module boundaries are enforced in code by import-linter, not by deployment. If two modules need a
   transaction between them, they belong in one module.

4. **Events only for side effects.**
   - Domain events leave through the owning table's DynamoDB stream and an EventBridge Pipe to the
     platform bus, which serves as the outbox.
   - **The Pipe belongs to the module that owns the table** (decided 2026-11-23). It is deployed with
     that module, in its data stack next to the table (since 2026-12-11: an exported stream ARN would
     block every later change of the stream, so the ARN never leaves the stack), reads its own table's stream, and targets the platform bus by the ARN that
     `cdk-platform-infra` publishes in SSM (`events/bus-arn`). Its filter and transformation shape the
     event, so the producer owns the event's contract, and the table and its event change in one pull
     request. The platform keeps the bus, its resource policy, its archive and the alarm standards, and
     never depends on a domain table. Each consumer creates its own rules and queues.
   - Consumers read from SQS and are idempotent.
   - Every event carries `id`, `type`, `version`, `occurredAt`, `orgId` and `correlationId`, and its own
     fields in `data` (since 2026-12-11; `organization.created`'s are `createdByPersonId`, `subscriberId`
     and `timeZone`, [ADR-013](ADR-013-onboarding-user-driven-free-tier.md) decision 3).
5. **Long-running processes and timers** (adopted with the first such flow, not before):
   - Step Functions Standard for multi-step processes with waits, callbacks, retries or compensation,
     such as checkout and dunning;
   - Lambda durable functions as the code-first alternative;
   - EventBridge Scheduler for "at date X, do Y", such as trial end or cancellation at period end.
6. **Application to the current code.**
   - a. **`cdk-bff-subscriptions` becomes two functions:** `auth` (`/auth/*`: login, callback, session,
     refresh and logout) and the session authorizer. _Agreed 2026-11-16._
   - b. **The identity mapping (IdP subject → `identityId`) belongs to the auth component**, shared by
     the web's token handler and, later, the mobile entry's authorizer.
     - The callback calls `create_identity(sub)` inside the `auth` function, never in a separate
       Lambda. It is idempotent: a conditional put that creates the row or returns the existing one.
     - It writes `personId`, derived once, into the identity row, so a future second identity can point
       at the same person.
     - _Agreed 2026-11-16._ It amends ADR-012's ownership of `identities` once implemented.
     - **Where it lives** (_agreed 2026-11-17_): in `cdk-bff-subscriptions`, not in a repository of its
       own, at the platform's current size. It is kept apart by stacks and by a package:
       - `AuthData` holds the stateful resources, with `RETAIN`: `sessions`, `identities`, the KMS key,
         the app client and its secrets;
       - `WebApi` holds the shared HTTP API and its stage;
       - `Auth` holds the `auth` function with its `/auth/*` routes, and the authorizers;
       - an `auth` package in the repository's workspace holds the identity mapping, the session and
         the user context. It is the piece the mobile entry reuses, or that is extracted when it
         arrives.
     - **As built** (_2026-11-20, AVL-11 and AVL-16; the differences were agreed with the author in the
       pull requests_): the stateful resources stay in `BffSubscriptionsData`, under that name, because a
       `TableV2` cannot move between stacks without stack refactoring; the HTTP API stays in
       `BffSubscriptions`; `BffSubscriptionsAuth` holds the `auth` function, its routes and the
       authorizer; the stage keeps its own stack, deployed last; and the `auth` workspace module holds
       only the identity mapping, while the session and the user context stay in the `web` module
       ([`repos/cdk-bff-subscriptions/ARCHITECTURE.md`](../repos/cdk-bff-subscriptions/ARCHITECTURE.md)).
   - c. **`personId` is derived from `identityId`** (ADR-012 decision 3), so creating a person is one
     conditional write in `persons`. The link pipe, the link function and the web's polling are
     removed. _Agreed 2026-11-16._
   - d. **The identity row stores `email` and `email_verified`** from the ID token at login, refreshed
     when the session revalidates. `GET /v1/identities/me` stops calling Cognito `AdminGetUser` on
     every request. _Agreed 2026-11-16._
     - **As built** (_2026-11-22, AVL-17; the projection confirmed by the author that day_): the row
       stores `email` and `email_verified` at every login, revalidation and `POST /auth/refresh`; the
       `byIdentityId` index projects `ALL`, so the authorizer and `GET /v1/identities/me` read the email
       in the same query and a later attribute needs no index rebuild.
   - e. **Each repository defines its own routes** on the shared web API, against the IDs
     `cdk-bff-subscriptions` publishes. The BFF stops importing other repositories' function ARNs.
     _Agreed 2026-11-17_, for the dependency direction: the stable gateway must not depend on volatile
     domain endpoints.
     - **What the BFF publishes in SSM** (IDs, not ARNs):
       - `web-api/api-id`;
       - `web-api/session-authorizer-id`;
       - later `web-api/org-authorizer-id`, and `web-api/origin-authorizer-id` once the WAF enforces.
     - **What each repository does.** It imports the API and the authorizer from those IDs, and creates its
       routes with a Lambda integration. The integration creates the invoke permission in the
       repository's own stack, on its own function. The stage auto-deploys, so new routes go live
       without redeploying the BFF.
     - **What stays with the BFF:** the stage, its default throttle, its access logs and any per-route
       throttle. Route settings are a property of the stage.
     - **What keeps the guarantee:**
       - each repository owns a path prefix (two stacks cannot create the same route key);
       - a construct refuses a route without an authorizer, unless the route is on an explicit anonymous
         list;
       - a template test pins it.
   - f. **The modulith exposes one HTTP function per module**, plus its event consumers, and later its
     workflow task functions. _Agreed 2026-11-17._
     - **Why not a single function for every module:** Powertools' "start with one function" applies
       per service, and each module is a future service. A function per module also gives:
       - IAM as a second barrier between modules (kudos cannot read billing's tables);
       - deploys and packages per module;
       - one module's spike not eating another's concurrency.
     - **The cost:** more cold starts when a page touches several modules. The Next.js server calls
       them in parallel ([ADR-016](ADR-016-nextjs-server-is-the-web-view-bff.md)), so the latency is
       the slowest, not the sum.
     - **Revisit if** measured cold starts hurt, or if two modules keep needing synchronous calls. The
       second case means merging them into one module, not into one function.
   - g. **The web's Cognito app client is protected and decoupled from the web.** _Agreed 2026-11-17._
     - It has `RemovalPolicy.RETAIN`, and a template test pins its logical ID.
     - Its callback and logout URLs are derived from the zone name `cdk-platform-infra` publishes, so the
       BFF no longer reads anything from `web-subscriptions`.
     - Details:
       [`risks/cognito-app-client-not-retained.md`](../risks/cognito-app-client-not-retained.md),
       [`risks/web-bff-ssm-dependency-cycle.md`](../risks/web-bff-ssm-dependency-cycle.md).
   - h. **One authorizer per route class.** _Agreed 2026-11-17._
     - The session authorizer serves identity and person routes, keyed on the cookie only, with
       `$context.routeKey` dropped.
     - The organization authorizer serves organization-scoped routes, keyed on the cookie and the
       organization header, and checks membership on every miss
       ([`risks/session-authorizer-cache-key.md`](../risks/session-authorizer-cache-key.md)).
   - i. **Operational follow-ups.** _Agreed 2026-11-17._
     - CI/CD for `cdk-modulith-core` and `cdk-platform-infra`.
     - SES with production access before launch.
     - Details:
       [`risks/modulith-and-platform-without-continuous-delivery.md`](../risks/modulith-and-platform-without-continuous-delivery.md),
       [`risks/cognito-default-email-limit.md`](../risks/cognito-default-email-limit.md).
   - j. **Every API entry creates and reads identities in-process, through the shared `auth`
     library.** _Agreed 2026-11-18._
     - **Web.** The `auth` function's callback calls `create_identity` at sign-in. The session and
       organization authorizers read identities with the same library.
     - **Mobile, when it is built.** The app signs in with Cognito directly
       ([ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) open item 4), so no callback of ours
       sees its first sign-in. The public API's authorizer calls `create_identity` when the identity is
       missing — only that first request writes — and builds the user context with the same library.
     - **No entry invokes another entry's function.** The public entry never calls the web's `auth`
       function. Its role reads and conditionally writes `identities` and reads memberships; it has
       nothing of the web's client secret, KMS key or `sessions`.
     - **No copied code.** The library owns the `identities` schema: key format and attributes. A schema
       change stays backward-compatible, so each entry upgrades on its own schedule.
     - **How the library is shared** follows where the public entry lives (ADR-007 open item 1):
       imported from the workspace if it is a stack of `cdk-bff-subscriptions`, or a pinned, versioned
       dependency if it has a repository of its own.
     - **Why no other shape.** Every alternative adds a function to a sign-in path, couples
       repositories, or recreates today's separate identity function (Alternatives E to H).
     - **The organizations module, since 2026-12-11** ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)). Inviting someone finds or creates their
       Cognito user and calls `create_identity` through the same library, so it is the one caller outside
       the API entries. It imports the library as a pinned, versioned dependency, the shape above for a
       repository of its own, and it writes `identities` only through it.
   - **Implementation tickets.** Everything decided on 2026-11-16/17 is broken into tickets AVL-9 to
     AVL-41, tracked in the improvement tracker artifact and as GitHub issues in each repository.
     AVL-36 to AVL-39 make the WAF activatable; AVL-40 records the owner's decisions of 2026-11-17;
     AVL-41 aligns the worktree script; AVL-42 records decision 6j. Each actionable ticket has a worktree under
     `.development/worktrees/<repo>/<branch>` of its repository, with its plan in `docs/features/`.
     Blocked tickets get their worktree when unblocked.
7. **Real-time push to clients** (direction, recorded so it is not forgotten). The first use is
   notifying a member when they receive feedback or a like. It is motivated by
   [BDR-004](../business-decisions/BDR-004-mobile-first-kudos-and-chat-channels.md): the mobile app is
   the main place to give kudos, and the recipient learns at once.
   - Changes reach the clients through **AWS AppSync Events** channels scoped per organization.
   - The connection is authorised with a **short-lived ticket** the BFF issues, because the session
     cookie cannot travel to AppSync's domain.
   - It gets its own ADR with the first real-time screen.

## Alternatives Considered

### Alternative A: One Lambda function per use case (the rule until now)

- **Description:** Every route and every consumer is its own function, with grants for exactly its
  tables (ADR-012 decision 12; the AVL-6 plan for `lambda-auth`).
- **Pros:**
  - The narrowest IAM per use case.
  - Each function scales on its own.
  - Distributed tracing reads like the business.
  - A smaller blast radius per deployment.
- **Cons:**
  - At low traffic every step of a journey cold-starts on its own.
  - Here all functions share one artifact, so they do not even get the smaller packages that justify
    the split.
  - Roles, alarms and permissions grow linearly with endpoints.
- **Rejected because:** It pays the cost of micro-functions without their benefit at the current
  traffic. A route is split out again when a measured need appears (decision 1).

### Alternative B: One function for the whole system

- **Description:** A single function behind every route of every repository.
- **Pros:** The fewest cold starts.
- **Cons:**
  - It is the "Lambda monolith" anti-pattern AWS describes: broad IAM, a large package, and every change
    redeploying everything.
  - It would also cross repository boundaries.
- **Rejected because:** The module, not the system, is the right unit.

### Alternative C: Events for user-facing invariants (the current person link)

- **Description:** Modules stay fully independent and agree through events, even when the user waits.
- **Pros:**
  - The loosest coupling.
  - Modules extract into services without change.
- **Cons:** Eventual consistency leaks into the interface as polling, retries and "Try again"; failures
  sit silently in a dead-letter queue.
- **Rejected because:** The user waits for the result, so the result must be decided in the request.

### Alternative D: Step Functions to coordinate every multi-function request

- **Description:** Replace each synchronous chain with an Express workflow invoked synchronously.
- **Pros:** Retries and visibility without hand-written code.
- **Cons:**
  - It coordinates, but every Lambda task still cold-starts.
  - It adds latency and cost to simple requests.
- **Rejected because:** The chains disappear when ownership is fixed (decision 6), and Step Functions is
  kept for real long-running processes (decision 5).

### Alternative E: A Cognito trigger creates the identity for every client

- **Description:** A Lambda trigger on the user pool, for example post-confirmation, writes the identity
  row whichever client signs in.
- **Pros:** One creation point for every client: web, mobile, a desktop app or a chat app. The entries
  only read.
- **Cons:**
  - It is one more Lambda on the sign-in path. Cognito invokes it synchronously, so its cold start is
    the user's wait: once per person at sign-up, or at every sign-in, depending on the trigger.
  - Triggers are configured on the user pool, which `cdk-platform-infra` owns. Wiring a function of the
    auth component into it couples the two repositories.
  - Which triggers fire on a federated sign-in would have to be verified first.
- **Rejected because:** It adds a function and a cross-repository coupling to replace one conditional
  write the entries already do in-process (6j).

### Alternative F: A registration route each client calls after signing in

- **Description:** An identity-only route, such as `POST /v1/identities`, creates the row; the
  authorizers only read.
- **Pros:** Creation is an ordinary, visible route.
- **Cons:**
  - On the public API the route needs a function. The web's `auth` function would give the mobile
    entry the web's permissions; a new function is today's separate `create_identity` Lambda again,
    called by the client instead of by the callback.
  - Every client must remember to call it, and its other routes fail until it does.
- **Rejected because:** It recreates the shape decision 6b removes.

### Alternative G: The mobile entry calls the web's `auth` function

- **Description:** The public authorizer invokes the web's function to create or read identities.
- **Pros:** No shared library.
- **Cons:** A synchronous Lambda-to-Lambda call, and the mobile entry would depend on the web's
  availability and get its permissions.
- **Rejected because:** It breaks decision 2.

### Alternative H: Each entry keeps its own copy of the identity code

- **Description:** The public entry reimplements the identity mapping and the user context.
- **Pros:** No dependency between the entries.
- **Cons:** Two implementations of the key format drift apart.
- **Rejected because:** It is the coupling
  [`risks/identity-ownership-crosses-repositories.md`](../risks/identity-ownership-crosses-repositories.md)
  describes, duplicated.

## Consequences

### Positive

- A login crosses about three cold functions instead of up to seven: the auth function, the authorizer
  and the module of the page.
- The person link, its pipe and the web's polling disappear.
- One deployable decides each user-facing invariant.
- Adding an endpoint touches one repository.
- Creating an identity adds no function to any sign-in path, web or mobile (6j).

### Negative

- A function's role covers every table of its module, so least privilege is per module, not per use
  case.
- A deployment ships the whole module.
- Boundaries inside a function depend on import-linter discipline in CI.
- The `auth` library is a contract between entries: its schema changes must stay backward-compatible,
  and it needs versioning once the public entry has a repository of its own.

### Constraints Introduced

- No function invokes another Lambda function synchronously and waits for it.
- A module or service exposes one function per HTTP surface. Splitting a route out requires a measured
  reason recorded next to the code.
- Writes the user waits for are decided in one function: a conditional write, a transaction or an
  in-process call. Never through an event.
- Modules call each other only through the callee's internal client (`adapter/inbound/internal/`),
  reached through the caller's own outbound port and adapter; import-linter keeps every other module
  package private.
- Events carry `orgId` and `correlationId`, and every consumer is idempotent.
- Every API entry creates and reads identities in-process through the shared `auth` library. No entry
  invokes another entry's function, and none keeps its own copy of the identity code. Until the mobile
  app the BFF is the only entry, and `auth` stays its module (decided 2026-12-13).
- A repository never writes another repository's table. It never reads one either, except for the
  authorization lookups an authorizer needs, published in SSM. The one exception is `identities`, which
  the organizations module writes only through the `auth` library that owns its schema (6j, since
  2026-12-11); how it does so while there is no library is [ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md) open item 6.

## Next Steps

Status on 2026-11-22, from the merged code:

1. Measure before and after each change — **done for the baseline** (AVL-10). The after numbers of
   AVL-19 are not recorded yet. Measure the time before init and the first invocation too, not only
   `Init Duration` ([`patterns/lambda-function-granularity.md`](../patterns/lambda-function-granularity.md)).
2. Merge the BFF's `/auth/*` functions (6a) and move the identity mapping to the auth component (6b) —
   **done** (AVL-10, AVL-11, AVL-16). The open AVL-6 pull request for "one Lambda per use case" in
   `lambda-auth` contradicts 6a and should be closed without merging.
3. Derive `personId` in code and remove the link pipe and the web's polling (6c) — **done** (AVL-16,
   AVL-21, AVL-25). Store the email (6d) — **done** (AVL-17): the identity row keeps `email` and
   `email_verified` from the ID token, and the `byIdentityId` index projects `ALL` so the authorizer and
   `GET /v1/identities/me` read it in the same query.
4. Let each repository register its own routes (6e) and give each module one HTTP function (6f) —
   **done**: the person module registers `POST /v1/people` and `GET /v1/people/me` (AVL-15, AVL-20,
   AVL-45), the BFF serves `GET /v1/identities/me` from the `auth` function and registers no route of
   another repository (AVL-17), and the modulith's identity module is removed (AVL-23).
5. Backfill the documents that described the old shape — **done on 2026-11-20 and 2026-11-22** (AVL-29),
   [`flows/onboarding.md`](../flows/onboarding.md) included.

## References

- AWS Compute Blog — [Operating Lambda: anti-patterns in event-driven architectures, Part 3](https://aws.amazon.com/blogs/compute/operating-lambda-anti-patterns-in-event-driven-architectures-part-3) (Lambda calling Lambda; the Lambda monolith).
- AWS Compute Blog — [Comparing design approaches for building serverless microservices](https://aws.amazon.com/blogs/compute/comparing-design-approaches-for-building-serverless-microservices).
- Powertools for AWS Lambda (Python) — [Event Handler, "Considerations": monolithic vs micro functions](https://docs.aws.amazon.com/powertools/python/latest/core/event_handler/api_gateway/).
- Yan Cui — [The pros and cons of Lambdalith (2025)](https://theburningmonk.com/2025/03/the-pros-and-cons-of-lambdalith/); Classmethod — [Lambdalith vs single-purpose Lambda](https://dev.classmethod.jp/articles/lambdalith-vs-single-purpose-lambda/); a 2026 benchmark of 45 endpoints against a Lambdalith — [Daikin, 2026-04-20](https://image.docswell.com/s/daikin-aic/K27MNM-2026-04-20-104158.md).
- Milan Jovanović — [The modular monolith boundary I couldn't take back (2026)](https://milanjovanovic.tech/blog/the-modular-monolith-boundary-i-couldnt-take-back); [ADR: event-driven communication between modules](https://github.com/geekhybrid/modular-monolith-with-ddd/blob/master/docs/architecture-decision-log/0014-event-driven-communication-between-modules.md).
- AWS — [Lambda durable functions (re:Invent 2025)](https://aws.amazon.com/blogs/compute/building-fault-tolerant-long-running-application-with-aws-lambda-durable-functions); Yan Cui — [The biggest re:Invent 2025 serverless announcements](https://theburningmonk.com/2025/12/the-biggest-reinvent-2025-serverless-announcements/); AWS — [Step Functions Standard vs Express](https://docs.amazonaws.cn/en_us/step-functions/latest/dg/concepts-standard-vs-express.html).
- AWS — [AppSync Events concepts](https://docs.aws.amazon.com/appsync/latest/eventapi/event-api-concepts.html); Stripe — [Send events to Amazon EventBridge](https://docs.stripe.com/event-destinations/eventbridge).
- [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) — the identity, person and organization model this record amends; [ADR-003](ADR-003-authenticate-with-cognito-managed-login.md) — the token half of the BFF; [ADR-016](ADR-016-nextjs-server-is-the-web-view-bff.md) — the view half.
- Sources for where the Pipes live (AVL-46, 2026-11-23): AWS Compute blog —
  [Implementing the transactional outbox pattern with Amazon EventBridge Pipes](https://aws.amazon.com/blogs/compute/implementing-the-transactional-outbox-pattern-with-amazon-eventbridge-pipes);
  AWS Architecture blog —
  [Best practices for implementing event-driven architectures in your organization](https://aws.amazon.com/blogs/architecture/best-practices-for-implementing-event-driven-architectures-in-your-organization);
  EventBridge user guide —
  [Best practices for rules](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rules-best-practices.html).
