---
type: pattern
scope: system-wide
section_path: arc42/§8-crosscutting
last_updated: 2026-11-22
status: needs-review
tags:
  [
    pattern,
    lambda,
    granularity,
    cold-start,
    packaging,
    snapstart,
    powertools,
    python,
  ]
related_docs:
  [
    patterns/README.md,
    patterns/communication-across-boundaries.md,
    patterns/dynamodb-table-per-entity.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    risks/login-path-cold-start-chain.md,
  ]
---

# Pattern: Lambda function granularity — one function per module surface, separate functions only for a reason

> `status` is `needs-review`: AI-drafted on 2026-11-16 from a review of the code and a search of 2025–2026
> practice; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.

## Summary

This pattern decides how many Lambda functions a repository deploys and what goes into each. The rule:

- a **module or service exposes one function per HTTP surface**, which routes in-process;
- the **use case stays the unit of code** (an inbound port), not the unit of deployment;
- **separate functions exist only for a stated reason**: an authorizer, an event consumer, a scheduled
  job, or a measured difference in scaling, timeout, memory or permissions.

It exists because, at the platform's traffic, one function per use case turns every step of a user journey
into its own cold start
([`risks/login-path-cold-start-chain.md`](../risks/login-path-cold-start-chain.md)). Decided in
[ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md).

## How It Works Here

- **Before (code read on 2026-11-16).**
  - `cdk-bff-subscriptions` deploys six functions from one shared 26 MB artifact
    (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_stack.py`).
  - `cdk-modulith-core` deploys one function per use case: `create_identity`, `get_identity`,
    `link_person_to_identity` and `create_person`
    ([`identity_stack.py` as it was at `8c8d45d`](https://github.com/avila-labs-dev/cdk-modulith-core/blob/8c8d45d3c05d044cc1d56b84bc7c21e9d82f9558/infra/stacks/identity_stack.py), removed by AVL-23,
    `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/person_stack.py`).
- **Now (code read on 2026-11-22).**
  - `cdk-bff-subscriptions` runs two functions, `auth` and the session authorizer, from a 12 MB
    artifact (AVL-10, AVL-19); `auth` also serves `GET /v1/identities/me` since AVL-17.
  - `cdk-modulith-core` runs one function: the person module's HTTP function, behind `POST /v1/people`
    and `GET /v1/people/me` (AVL-20, AVL-45). `link_person_to_identity` went with AVL-21, and the identity
    module's `create_identity` and `get_identity` with AVL-23.
  - The AVL-10 baseline showed that most of a cold `/auth/*` request is the first invocation and the
    time before init, not Init Duration: measure all three
    ([`risks/login-path-cold-start-chain.md`](../risks/login-path-cold-start-chain.md)).
- **Target.**
  - `cdk-bff-subscriptions` keeps two functions: `auth` (`/auth/*`) and the session authorizer. The
    organization authorizer joins them when organization-scoped routes exist.
  - `cdk-modulith-core` exposes one HTTP function per module, or one for all modules while they are
    small, plus its event consumers.
  - Each HTTP function routes with the Powertools event handler (`APIGatewayHttpResolver`) to the
    module's controllers, which call the use cases.
- **Why an authorizer stays apart.**
  - It runs on every protected request and must carry the least code and the fewest permissions.
  - It receives a different event shape.

## Rules and Conventions

- **One function per HTTP surface of a module or service**, routing in-process. Never one function per
  table. Never one function for the whole system or across repositories.
- **A separate function needs a reason, written next to its CDK definition.** Acceptable reasons:
  - an authorizer;
  - an event consumer (SQS, EventBridge, a stream);
  - a scheduled job;
  - a route whose measured scaling, timeout, memory or permission needs differ from its module's.
- **One IAM role per function**, granting what its routes touch and nothing more. Least privilege is
  applied per function, therefore per module.
- **One artifact per deployable**, kept lean:
  - **ship precompiled bytecode** (`uv` with `--compile-bytecode`, or `python -m compileall`). Lambda's
    code directory is read-only, so Python cannot cache bytecode there and compiles every imported
    module at each cold start;
  - **decide per repository whether to bundle `boto3`/`botocore`.** The runtime already provides them,
    and they are 25 MB of the BFF's artifact. Bundle them only when a pinned SDK version is needed;
  - **import lazily in the composition root** (as `_build_port` does today) and drop dependencies no
    route imports.
- **Measure before and after any change** with the `Init Duration` of the REPORT lines (CloudWatch Logs
  Insights):

  ```text
  filter @type = "REPORT" and ispresent(@initDuration)
  | stats count(*), avg(@initDuration), pct(@initDuration, 95), max(@initDuration) by @log
  ```

- **Cold-start levers, in this order:**
  1. grouping;
  2. package and initialisation hygiene;
  3. **SnapStart**, which supports Python 3.12 and later, 3.14 included. Before enabling it, check that
     initialisation creates no unique values and no secrets that would be reused across restored
     environments;
  4. **provisioned concurrency**, only for a measured latency target, because it is paid while idle.
- **ARM64 by default.** Latency-sensitive functions use 1769 MB, where a function gets the equivalent of
  one full vCPU.
- **Synchronous calls between functions are not a way to share code.** Inside a deployable, modules call
  each other in-process; across deployables, see
  [`patterns/communication-across-boundaries.md`](communication-across-boundaries.md).

## Exceptions

None recorded yet. A route split out of its module must name its reason next to the code.

## Related Decisions

- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) — establishes
  this pattern. It replaces "one Lambda per use case" in
  [`patterns/dynamodb-table-per-entity.md`](dynamodb-table-per-entity.md) and in ADR-012 decision 12.

## References

Searched on 2026-11-16; primary AWS sources first.

- AWS Compute Blog — [Operating Lambda: anti-patterns, Part 3](https://aws.amazon.com/blogs/compute/operating-lambda-anti-patterns-in-event-driven-architectures-part-3):
  the "Lambda monolith" and "Lambda functions calling Lambda functions" anti-patterns.
- AWS Compute Blog — [Comparing design approaches for building serverless microservices](https://aws.amazon.com/blogs/compute/comparing-design-approaches-for-building-serverless-microservices):
  single-purpose functions have smaller bundles but more cold starts on sporadic traffic.
- Powertools for AWS Lambda (Python) — [Event Handler, "Considerations"](https://docs.aws.amazon.com/powertools/python/latest/core/event_handler/api_gateway/):
  "Start with a monolithic function, add additional functions with new handlers, and possibly break into
  micro functions if necessary".
- Yan Cui — [The pros and cons of Lambdalith (2025)](https://theburningmonk.com/2025/03/the-pros-and-cons-of-lambdalith/)
  and [Monolithic functions won't help you with cold starts (2018)](https://theburningmonk.com/2018/02/aws-lambda-monolithic-functions-wont-help-you-with-cold-starts/):
  under high concurrency, grouping does not remove cold starts.
- A 2026 benchmark, 45 split endpoints against one FastAPI function —
  [Daikin, 2026-04-20](https://image.docswell.com/s/daikin-aic/K27MNM-2026-04-20-104158.md). The split
  version won a single cold request (781 ms against 2,582 ms) and lost six sequential hits (5,946 ms
  against 2,986 ms). It is one team's result.
- Classmethod — [Lambdalith vs single-purpose Lambda](https://dev.classmethod.jp/articles/lambdalith-vs-single-purpose-lambda/);
  Uriel Bitton — [Lambdaliths vs single-focus functions](https://urielbitton.substack.com/p/lambdaliths-vs-lambda-single-focus).
- AWS — [SnapStart for Python and .NET (2024-11)](https://aws.amazon.com/about-aws/whats-new/2024/11/aws-lambda-snapstart-python-net-functions);
  [Python 3.14 runtime on Lambda (2025-11)](https://aws.amazon.com/about-aws/whats-new/2025/11/aws-lambda-python-314).
