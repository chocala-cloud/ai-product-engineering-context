---
type: pattern
scope: system-wide
section_path: arc42/§8-crosscutting
last_updated: 2026-12-13
status: needs-review
tags:
  [
    pattern,
    boundaries,
    modulith,
    consistency,
    transactions,
    events,
    outbox,
    idempotency,
    step-functions,
    durable-functions,
    eventbridge-scheduler,
    appsync-events,
    realtime,
  ]
related_docs:
  [
    patterns/README.md,
    patterns/lambda-function-granularity.md,
    patterns/dynamodb-table-per-entity.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    business-decisions/BDR-003-plans-priced-per-person.md,
    risks/person-identity-link-eventual-consistency.md,
    risks/identity-ownership-crosses-repositories.md,
  ]
---

# Pattern: Communication across boundaries — choose by where the code lives and whether the user waits

> `status` is `needs-review`: AI-drafted on 2026-11-16 from a review of the code and a search of 2025–2026
> practice; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.

## Summary

This pattern fixes how two pieces of the system talk to each other and how they stay consistent. Two
questions decide the tool:

1. **Where does the code of each side live?** Same module, same function, or another deployable.
2. **Is the user waiting for the result?**

What the user waits for is decided inside one deployable, with a conditional write, a DynamoDB transaction
or an in-process call. Everything else travels as an event. A Lambda function never calls another
synchronously. Decided in
[ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md).

## How It Works Here

| Where the two sides live                        | The user waits | Use                                                                                                                                                                                                                                 |
| ----------------------------------------------- | -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Same module, same function                      | Yes            | One **conditional write**, or a **`TransactWriteItems`**: up to 100 actions across tables of one account and Region, all or nothing, at twice the write capacity; `ClientRequestToken` makes a retry idempotent                     |
| Different modules, same function                | Yes            | An **in-process call** to the other module's internal client, through the caller's outbound port (below)                                                                                                                            |
| Different functions or repositories             | Yes            | **Restructure first**: move the data's ownership, derive identifiers, or merge the modules. If a need remains, an **HTTP call to the owner's route**, with a timeout and an idempotency key. Never `lambda:InvokeFunction` and wait |
| A multi-step process with waits or compensation | Long or no     | **Step Functions Standard** (callbacks with `.waitForTaskToken`, up to a year, billed per state transition, idle waits free) or **Lambda durable functions** (code-first, checkpointed, waits up to a year without compute)         |
| A short, idempotent synchronous orchestration   | Yes            | **Step Functions Express**, synchronous: up to 5 minutes, no callbacks, at-least-once steps                                                                                                                                         |
| "At date X, do Y"                               | No             | **EventBridge Scheduler**: trial end, cancellation at period end                                                                                                                                                                    |
| A side effect: notify, project, count, index    | No             | A **domain event**: the owner's table stream → EventBridge Pipe → platform bus → SQS → an idempotent consumer                                                                                                                       |
| A change a client must see live                 | No             | **AWS AppSync Events** (direction, below)                                                                                                                                                                                           |

Two worked examples from the current code:

- **Creating a person.** `personId` is derived from the `identityId` in the authorizer context
  ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 3). Creation is
  therefore **one conditional write** in `persons`, with no link to the identity, no event and no polling.
  Today it still runs through an asynchronous link
  ([`risks/person-identity-link-eventual-consistency.md`](../risks/person-identity-link-eventual-consistency.md)).
- **Creating an organization.** The organization, the owner's membership and the slug reservation go in
  **one transaction** with conditions. If the slug is taken, nothing is written and the request answers
  409 at once.

### Worked cases across modules (agreed 2026-11-17)

Each module is its own function
([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6f),
so none of these cases calls another module synchronously.

- **A payment arrives and the subscription changes.** Nobody waits: the provider confirms asynchronously.
  The modules **react to each other's events** (choreography,
  [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)):
  1. **Billing** processes the provider's event idempotently, by its event ID. It translates the price
     into a plan (that mapping is billing's) and emits `billing.subscription.activated`.
  2. **Subscriptions** checks the plan against the catalogue module's, through its internal client, and updates its row with a
     conditional write. The condition rejects an event older than the last one applied, because the
     provider does not guarantee order. It then emits `subscription.changed`.
  3. **Clients** hear about it by push. After checkout the screen shows "activating…" until then.
  - **Do not rebuild dunning.** Stripe already retries failed payments and moves the subscription's
    status ([Smart Retries](https://docs.stripe.com/billing/revenue-recovery/smart-retries); events
    [are not guaranteed in order](https://docs.stripe.com/webhooks#event-ordering)).
- **Giving a kudo within the quota.** The user waits, so it is **one transaction inside kudos**: the kudo
  plus the period's `quotaUsage` counter, conditioned on the limit
  ([ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) decision 4). The limit is the
  organization's policy in `kudosSettings` ([BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md)).
- **A plan limit that another module enforces.** Examples are the free plan's kudos cap and a plan's
  number of people ([BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md)).
  - **Subscriptions** resolves the plan, read from the catalogue module, into `entitlements` on its own row and sends them with
    `subscription.changed`.
  - **The enforcing module** keeps a local copy and applies it **when its own configuration changes and
    when the plan changes**, never by calling subscriptions on the hot path:
    - kudos keeps `planCap` and bounds the quota by it;
    - organizations keeps the people limit and accepts an invitation in a transaction that checks its
      member counter against it. Until the first `subscription.changed` arrives there is no limit to
      check, so the join fails rather than assuming the free plan (since 2026-12-11). A consumer applies an
      event only when its version is newer than the one it holds, because events can arrive out of order.
  - **The local copy is in the consumer's table.** Organization or kudos settings are never copied into
    the subscription.
- **A grace period after a failed payment** (wait, notify, restrict, suspend). It is owned by
  **subscriptions**. Use **EventBridge Scheduler** for one or two timers (create on failure, delete on
  payment). Use **Step Functions Standard** when there are branches and you want the history. Either way
  the process writes only subscriptions' tables and emits events for the rest.
- **Redeeming kudos for a reward from an external provider** (future,
  [BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md) decision 5). This is the natural
  **orchestrated saga** with Step Functions, owned by a future `rewards` module:
  1. reserve the points with a transaction conditioned on the balance;
  2. call the payout provider, with retries;
  3. on failure, release the points (compensation);
  4. on success, confirm and notify.

  The balance is an immutable ledger of entries. Kudos only emits `kudo.given`, and `rewards` credits the
  recipient from it.

### Module boundaries are kept in code, not in infrastructure

Inside a function that hosts several modules, a module calls another **only through the callee's internal
client** (revised 2026-12-11; until then this pattern named an `api.py` facade that no repository built).
It is the convention `cdk-bff-subscriptions` already follows, where the `web` module reaches `auth`:

- **The callee** exposes an inbound adapter under `adapter/inbound/internal/`, an internal client that
  delegates to its **inbound port**, its use case, and returns plain values. In the BFF it is
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/auth/src/bff_subscriptions/auth/adapter/inbound/internal/identity_internal_client.py`.
- **The callee's `config/`** builds that client with its dependencies
  (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/auth/src/bff_subscriptions/auth/config/identity_internal_client_config.py`).
- **The caller** reaches it through one of **its own outbound ports**, implemented by an adapter under its
  `adapter/outbound/internal/`
  (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/web/src/bff_subscriptions/web/adapter/outbound/internal/internal_identity_client.py`). Its
  use cases never know whether the other side is in-process, over HTTP or a read model.
- **Only the caller's handlers wire it**: the Lambda entry point takes the client from the callee's
  `config/` and hands it to the caller's adapter.

The caller never imports:

- the callee's **domain** (its model, ports and use cases) or its **outbound adapters**, its repository
  and tables included;
- the callee's **HTTP handler or controller**, which is transport code parsing API Gateway events.

If the modules later live in separate functions, only the caller's adapter changes: an HTTP client, or a
local read model. The use case does not.

**Enforcement.** The BFF's `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/.importlinter` keeps the caller out of the callee's `domain` and outbound
adapters, and allows only the import from the caller's `adapter.outbound.internal` to the callee's
`adapter.inbound.internal`. `${AVILA_REPOS_ROOT}/cdk-modulith-core/.importlinter` today holds an
`independence` contract that forbids any import between modules. The first in-process call there (the
organizations module reading the caller's person, AVL-30) keeps that contract and ignores exactly two
edges: the caller's `adapter.outbound.internal` to the callee's `adapter.inbound.internal`, and the
caller's `lambdas` to the callee's `config`, which builds the client (planned 2026-12-11).

### Data ownership

- A module or service **writes only its own tables**.
- It **reads another's only for the authorization lookups an authorizer needs**, such as `members`,
  or for a read listed under Exceptions below.
  The owner publishes those tables' ARNs in SSM, and the key schema is then a published contract.
- Any other need for another owner's data uses its internal client, its HTTP route, or a read model fed
  by its events.
- **An internal client runs in the caller's function**, so that function's role needs whatever the callee
  reads. The catalogue module (categories, kinds, starting values and plans, AVL-75) is read this way by
  the subscriptions and kudos modules: it starts from constants, and once its tables exist the caller's
  function gets read-only grants on them. The channel stays the client; no module queries the catalogue's
  tables itself (decided 2026-12-13).

### Events

- **Source.** A domain event leaves through the owning table's **DynamoDB stream** and an **EventBridge
  Pipe** to the platform bus. The stream only emits what was committed, so it is the outbox for free.
- **Envelope.** Every event carries `id`, `type`, `version`, `occurredAt`, `orgId` and `correlationId`,
  and its own fields in `data`, identifiers only.
- **Where the Pipe lives.** In the owning module's data stack, next to its table, so the stream's ARN never
  leaves that stack.
  - `orgId` gives tenant isolation and the real-time channel to publish on.
  - `version` lets the event change shape without breaking consumers.
- **Delivery is at least once,** so every consumer is idempotent (the
  [Powertools idempotency utility](https://docs.aws.amazon.com/powertools/python/latest/utilities/idempotency/))
  and reads through SQS with a dead-letter queue **and an alarm on it**.
- **External providers** deliver where they can straight to EventBridge. Stripe, for instance, sends its
  events to an EventBridge partner source with its own retries, so no webhook function is needed. Stripe
  is the payment engine since 2026-11-17
  ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md), decision 4).

### Real-time push to clients — direction, not built

The first need is notifying a member, on the web and on mobile, when they receive feedback or a like.

- **Channel.** **AWS AppSync Events** is AWS's managed WebSocket publish/subscribe. Channels are created on
  demand, an event is at most 240 KB, and the authorization modes are API key, Cognito, OIDC, Lambda and
  IAM.
- **Publishing.** A committed change goes through the stream and a Pipe to a publisher, which posts to a
  per-organization channel such as `/orgs/{orgId}/kudos`.
- **Connection auth with the web's session cookie.** The `__Host-` cookie cannot travel to AppSync's
  domain. So the web asks the BFF for a **short-lived ticket** scoped to its organization's channels, and
  an AppSync **Lambda authorizer** validates it, reusing the membership check of the API's authorizers.
- **Mobile** presents its Cognito token instead.

This gets its own ADR with the first real-time screen.

## Exceptions

Any synchronous call between two functions that survives, and any read of another owner's table beyond an
authorizer's lookups, must be listed here with its reason.

- **`svc-kudos` reads `members` of `svc-organizations`**
  ([ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) decision 3). Recorded on 2026-11-22 (AVL-46).
  - **Why.** Sending a kudo must see, in the same request, whether each recipient is a member, its status,
    its teams and whether the product tour holds it, including a member created a moment before. A read
    model fed by events would lag behind the tour, and a call to organizations' route would add a function
    in series.
  - **How it stays contained.** The read is a `BatchGetItem` through the table ARN that `svc-organizations`
    publishes in SSM, with a grant for `GetItem` and `BatchGetItem` only. The attributes kudos reads
    (`status`, `teamIds`, `held`) are a published contract that a test in organizations pins.
  - **How it can be undone.** Kudos reaches them through an outbound port of its own, so a read model can
    replace the adapter without changing the use case.
  - **Sources** (the AVL-46 research of 2026-11-22): AWS Compute blog —
    [Operating Lambda: anti-patterns in event-driven architectures, part 3](https://aws.amazon.com/blogs/compute/operating-lambda-anti-patterns-in-event-driven-architectures-part-3);
    Prescriptive Guidance —
    [orchestration](https://docs.aws.amazon.com/prescriptive-guidance/latest/modernization-integrating-microservices/orchestration.html);
    Lambda developer guide —
    [Orchestrating Lambda functions with Step Functions](https://docs.aws.amazon.com/lambda/latest/dg/with-step-functions.html).
    They weigh the read against a call to organizations' route, a read model fed by events, a
    synchronous Express workflow and merging the modules, which [`flows/send-kudos.md`](../flows/send-kudos.md)
    step 3 takes as given.

## Related Decisions

- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) — establishes
  this pattern. It replaces the "Lambda invocation through an SSM-published function ARN for a synchronous
  need" rule of [`patterns/dynamodb-table-per-entity.md`](dynamodb-table-per-entity.md).
- [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) — the derived `personId` and
  the authorizers' membership reads.

## References

Searched on 2026-11-16.

- AWS Compute Blog — [Operating Lambda: anti-patterns, Part 3](https://aws.amazon.com/blogs/compute/operating-lambda-anti-patterns-in-event-driven-architectures-part-3).
  Synchronous Lambda-to-Lambda calls cost the waiting caller, need hand-written error handling, and tie
  availability to the slowest function. Use SQS or Step Functions instead.
- Milan Jovanović — [The modular monolith boundary I couldn't take back (2026)](https://milanjovanovic.tech/blog/the-modular-monolith-boundary-i-couldnt-take-back)
  and [Modular monolith vs microservices](https://milanjovanovic.tech/blog/modular-monolith-vs-microservices.md):
  "let consistency draw your boundaries".
- [ADR: event-driven communication between modules](https://github.com/geekhybrid/modular-monolith-with-ddd/blob/master/docs/architecture-decision-log/0014-event-driven-communication-between-modules.md)
  and [Modular monolith communication](https://sebastiendegodez.github.io/copilot-instructions/instructions/modular-monolith-communication/):
  direct calls for immediate consistency, events with an outbox for the rest.
- Shared database anti-pattern — [archman.dev](https://archman.dev/docs/distributed-systems-and-microservices/anti-patterns/shared-database-between-services);
  [Serverless Forum](https://forum.serverless.com/t/architecture-for-multiple-services-accessing-the-same-database/4900).
- AWS — [DynamoDB transactions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html).
- AWS — [Step Functions Standard vs Express](https://docs.amazonaws.cn/en_us/step-functions/latest/dg/concepts-standard-vs-express.html);
  [Building cost-effective Step Functions workflows](https://aws.amazon.com/blogs/compute/building-cost-effective-aws-step-functions-workflows);
  [Serverless Lens — Express workflows](https://docs.aws.amazon.com/wellarchitected/latest/serverless-applications-lens/step-functions-workflows.html).
- AWS — [Lambda durable functions](https://aws.amazon.com/blogs/compute/building-fault-tolerant-long-running-application-with-aws-lambda-durable-functions);
  [Durable functions: when you don't need Step Functions](https://dev.to/aws-builders/lambda-durable-functions-when-you-dont-need-step-functions-20bn);
  [practical guide and when to use Step Functions instead](https://hidekazu-konishi.com/entry/aws_lambda_durable_functions_practical_guide.html).
- AWS — [AppSync Events concepts](https://docs.aws.amazon.com/appsync/latest/eventapi/event-api-concepts.html);
  [publishing over WebSocket (2025-03)](https://aws.amazon.com/about-aws/whats-new/2025/03/appsync-events-publishing-websocket-real-time-pub-sub);
  [Powertools AppSync Events handler](https://docs.aws.amazon.com/powertools/python/latest/core/event_handler/appsync_events);
  [AppSync Events and Powertools (Ran the Builder)](https://ranthebuilder.cloud/blog/aws-appsync-events-and-powertools-for-aws-lambda/).
- Stripe — [Send events to Amazon EventBridge](https://docs.stripe.com/event-destinations/eventbridge).
- Curity — [OAuth Proxy for AWS API Gateway](https://curity.io/resources/learn/aws-oauth-proxy/): the
  token-handler precedent for a cookie translated at the API's edge.
