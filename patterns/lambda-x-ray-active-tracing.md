---
type: pattern
scope: system-wide
section_path: arc42/§8-crosscutting
last_updated: 2026-12-07
status: needs-review
tags: [pattern, lambda, observability, tracing, x-ray, iam, cdk]
related_docs:
  [
    patterns/README.md,
    patterns/lambda-function-granularity.md,
    infrastructure/serverless-backend.md,
    infrastructure/aws-accounts-and-environments.md,
    repos/cdk-bff-subscriptions/ARCHITECTURE.md,
    repos/cdk-modulith-core/ARCHITECTURE.md,
  ]
---

# Pattern: every Lambda function runs with X-Ray active tracing, set in CDK, with no tracing code

> `status` is `needs-review`: AI-drafted from the merged code for AVL-54 on 2026-12-07
> (`cdk-modulith-core` `49401eb`, `cdk-bff-subscriptions` `42721c5`); awaiting a named human's curation
> (ADR-015). Verify every claim below before relying on it.

## Summary

Every AWS Lambda function in the system runs with AWS X-Ray **active tracing**. It is set on the function
in CDK, and no tracing code runs inside it: no X-Ray SDK, no Powertools Tracer, no OpenTelemetry layer.
That gives one trace per sampled invocation, with the time the Lambda service spends initializing,
invoking and finishing it, at no cost in code. The calls a function makes inside that time (DynamoDB,
Secrets Manager, Cognito) are not visible yet.

The owner decided the rule on 2026-12-01. The X-Ray SDKs have been in maintenance since 2026-02-25 and
reach end of support on 2027-02-25, so none is added. On 2026-12-06 the owner asked that everything able
to send traces to X-Ray does so, in every repository. Whether to instrument the calls inside a trace with
OpenTelemetry is evaluated in AVL-55
([ai-product-engineering-context#26](https://github.com/chocala-cloud/ai-product-engineering-context/issues/26)),
which ends in an ADR either way.

Follow this pattern when a change adds a Lambda function, adds a repository that deploys functions, or
adds anything that would emit or read traces.

## How It Works Here

### Where tracing is set, and what enforces it

Code read on 2026-12-07, `main` of each repository:

| Repository              | Functions                                                                          | Set in                                                                                   | Enforced by                                                                                                                                                                     |
| ----------------------- | ---------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `cdk-bff-subscriptions` | `auth`, the session authorizer and the origin authorizer (AVL-36)                  | `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_auth_stack.py` | `test_every_function_is_traced` in `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/tests/infra/stacks/test_bff_subscriptions_auth_stack.py`, over the one stack that holds functions |
| `cdk-modulith-core`     | the person module's HTTP function, `modulith-core-person-create-person-<env-slug>` | `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/person_stack.py` (AVL-54)            | `test_every_function_of_every_stack_is_traced` in `${AVILA_REPOS_ROOT}/cdk-modulith-core/tests/infra/test_app.py`, over every stack the app builds, so a new module is covered  |
| `cdk-platform-infra`    | none                                                                               | —                                                                                        | —                                                                                                                                                                               |
| `web-subscriptions`     | none of its own; the Next.js server runs on Amplify Hosting                        | —                                                                                        | —                                                                                                                                                                               |

Both tests fail if a template holds no function, so they cannot pass vacuously.

### The one IAM wildcard

Setting active tracing makes CDK add a statement to the function role's default policy that allows
`xray:PutTraceSegments` and `xray:PutTelemetryRecords` on `*`. X-Ray has no resource-level permissions,
so `*` is the only resource those actions take. Both repositories' rules admit it as the only wildcard,
apart from the modulith's `dynamodb:ListStreams`, and their tests check it:

- the rules: `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/.claude/rules/cdk-resources.md` and
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/.claude/rules/cdk-resources.md`;
- the tests:
  - in the BFF, `test_no_statement_grants_a_wildcard` in
    `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/tests/infra/stacks/test_bff_subscriptions_auth_stack.py`
    expects the X-Ray statement once per function, and no other wildcard;
  - in the modulith, `test_no_statement_grants_a_wildcard_but_x_ray` in
    `${AVILA_REPOS_ROOT}/cdk-modulith-core/tests/infra/stacks/test_person_stack.py` does the same, and
    `test_create_person_can_only_send_traces_and_read_and_write_persons` pins that function's whole role
    policy.

### Reading a trace

- **Where.** In CloudWatch → Traces, or Trace Map, of the account and region the function runs in.
  Development and production are separate accounts, both in `eu-west-1`
  ([`infrastructure/aws-accounts-and-environments.md`](../infrastructure/aws-accounts-and-environments.md)),
  so each environment is read in its own account. No cross-account observability is configured.
- **Which requests.** X-Ray samples invocations, so not every request has a trace. To check a function,
  call its route several times, then filter by the function's name.
- **What a trace shows.** The Lambda service's segments for the invocation: initialization on a cold
  start, the invocation and the overhead.
- **What it does not show.**
  - The AWS SDK calls inside the function: DynamoDB, Secrets Manager, Cognito. Seeing them needs
    instrumentation, which waits for AVL-55.
  - Anything before the function. API Gateway HTTP APIs do not support X-Ray, and neither CloudFront nor
    Amplify Hosting add segments, so a trace starts at the Lambda function.
  - An authorizer and the function behind it as one request. API Gateway invokes each one separately,
    and nothing upstream hands them a shared trace ID, so they appear as separate traces.

## Rules and Conventions

- **Every `AWS::Lambda::Function` has `TracingConfig` `Active`.** Set it with `tracing=Tracing.ACTIVE` on
  the function's CDK construct, never by hand in the console.
- **A synthesized-template test fails any function without it.** A repository that deploys functions
  carries that test, and it asserts that functions exist so it cannot pass empty. Prefer the modulith's
  shape, which covers every stack the app builds, to one that covers a single stack.
- **No tracing code in a function**: no X-Ray SDK, no Powertools Tracer, no OpenTelemetry or ADOT layer,
  until AVL-55's ADR decides otherwise.
- **Tracing brings exactly one IAM wildcard.** X-Ray's two actions on `*` are admitted by name in the
  repository's rules and pinned by a test, and no other action joins that statement.
- **A new repository that deploys functions follows all of the above** from its first function.

## Exceptions

None in code on 2026-12-07: every function the system deploys is traced.

Two limits that are not exceptions:

- **What sits in front of a function stays untraced**: the HTTP APIs, CloudFront and Amplify Hosting
  have no X-Ray segments to send. The rule does not ask for workarounds.
- **The BFF's test covers one stack.** Its functions all live in `BffSubscriptionsAuth`, so the test
  covers them today. A function added to another BFF stack would not be checked until the test widens to
  the app, as the modulith's does.

## Related Decisions

- No ADR records this rule yet. The owner's decisions of 2026-12-01 and 2026-12-06 are stated in AVL-54's
  issues,
  [cdk-modulith-core#27](https://github.com/chocala-cloud/cdk-modulith-core/issues/27) and
  [ai-product-engineering-context#25](https://github.com/chocala-cloud/ai-product-engineering-context/issues/25).
  AVL-55's ADR will record the tracing decision, and this pattern then links to it.
- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decides how
  many functions exist, and so what there is to trace
  ([`patterns/lambda-function-granularity.md`](lambda-function-granularity.md)).
