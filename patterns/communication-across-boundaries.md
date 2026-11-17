---
type: pattern
scope: system-wide
section_path: arc42/§8-crosscutting
last_updated: 2026-11-17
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
| Different modules, same function                | Yes            | An **in-process call** to the other module's `api.py` facade, through an outbound port (below)                                                                                                                                      |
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
  2. **Subscriptions** checks the plan against its **own** catalogue and updates its row with a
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
  - **Subscriptions** resolves its catalogue into `entitlements` on its own row and sends them with
    `subscription.changed`.
  - **The enforcing module** keeps a local copy and applies it **when its own configuration changes and
    when the plan changes**, never by calling subscriptions on the hot path:
    - kudos keeps `planCap` and bounds the quota by it;
    - organizations keeps the people limit and accepts an invitation in a transaction that checks its
      member counter against it.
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

Inside a function that hosts several modules, a module calls another **only through the callee's public
facade**. That facade is a module `api.py` exposing plain functions and immutable view types.

- **The caller** reaches it through one of **its own outbound ports**, implemented by an outbound adapter.
  Its use cases never know whether the other side is in-process, over HTTP or a read model.
- **The facade** delegates to the callee's **inbound port**, its use case.

The caller never imports:

- the callee's **HTTP handler or controller**, which is transport code parsing API Gateway events;
- the callee's **repository**, nor touches its **tables**.

```python
# modules/catalog/src/modulith_core/catalog/api.py — the only importable surface of `catalog`
@dataclass(frozen=True, slots=True)
class PlanLimitsView:
    plan: str
    max_members: int

def get_plan_limits(plan: str) -> PlanLimitsView | None:
    return _get_plan_limits_port().handle(plan)  # the callee's inbound port (use case)

# modules/subscription/.../adapter/outbound/catalog/in_process_plan_catalog.py — implements subscription's port
from modulith_core.catalog import api as catalog

class InProcessPlanCatalog(PlanCatalog):
    def limits_for(self, plan: str) -> PlanLimits | None:
        view = catalog.get_plan_limits(plan)
        return None if view is None else PlanLimits(plan=view.plan, max_members=view.max_members)
```

If the modules later live in separate functions, only the adapter changes: an HTTP client, or a local read
model. The use case does not.

**Enforcement.** `${AVILA_REPOS_ROOT}/cdk-modulith-core/.importlinter` today holds an `independence`
contract that forbids any import between modules. When the first in-process call is needed, replace it
with:

- a `forbidden` contract that keeps every module out of the others' `domain`, `adapter` and `lambdas`
  packages, leaving `api` open;
- a contract that keeps `modulith_core.<caller>.domain` from importing other modules at all;
- the dependency on the callee's package, declared in the caller's `pyproject.toml`.

### Data ownership

- A module or service **writes only its own tables**.
- It **reads another's only for the authorization lookups an authorizer needs**, such as `memberships`.
  The owner publishes those tables' ARNs in SSM, and the key schema is then a published contract.
- Any other need for another owner's data uses its facade, its HTTP route, or a read model fed by its
  events.

### Events

- **Source.** A domain event leaves through the owning table's **DynamoDB stream** and an **EventBridge
  Pipe** to the platform bus. The stream only emits what was committed, so it is the outbox for free.
- **Envelope.** Every event carries `id`, `type`, `version`, `occurredAt`, `orgId` and `correlationId`.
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

None recorded yet. Any synchronous call between two functions that survives must be listed here with its
reason.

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
