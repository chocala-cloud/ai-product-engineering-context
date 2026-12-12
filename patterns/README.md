# Patterns — arc42 §8 (Cross-cutting)

Cross-cutting architectural patterns that apply across services — protocols, security, auth, error handling, eventing — i.e. the **rules a feature must follow**. Distinct from [`../engineering-corpus/`](../engineering-corpus/README.md) (general, system-agnostic principles): patterns are _this system's_ concrete, mandated conventions.

- One pattern per file. Use [`_template.md`](_template.md).
- Write the **Rules and Conventions** as enforceable constraints — these are prime input for the conformance reviewer ([ADR-011](../methodology/ADR-011-ai-mr-review-against-context.md)).
- Record intentional **Exceptions** explicitly.
- Link the decision that established the pattern under _Related Decisions_.

## Documents

- [Cross-repository infrastructure contracts](cross-repo-infrastructure-contracts.md) — values shared between repositories go through SSM Parameter Store (never CloudFormation exports), under the `/avila-labs/<env-slug>/<producer-repo>/<service-or-area>/<name>` naming (the segment after the environment is the publishing repository); each resource is owned by the repository that controls its lifecycle; no secrets in Amplify environment variables.
- [Lambda function granularity](lambda-function-granularity.md) — one function per module surface, routing in-process; separate functions only for authorizers, event consumers, jobs or a measured need; lean artifacts (precompiled bytecode); measure `Init Duration`; SnapStart and provisioned concurrency last.
- [Communication across boundaries](communication-across-boundaries.md) — choose by where the code lives and whether the user waits: conditional writes and transactions inside a function, an in-process call to the callee's internal client between modules, never a synchronous Lambda-to-Lambda call, events with idempotent consumers for side effects, Step Functions or durable functions for long processes, EventBridge Scheduler for timers, AppSync Events for real-time push (direction).
- [The README every repository carries](repository-readme.md) — the sections in order, which are required, what changes per kind of repository, and checkable rules: reference never copy, commands run and dated, only the deployed architecture, measured costs, no secrets or account IDs, images in `.github/readme/`, absolute links between repositories, updated in the same pull request.
- [DynamoDB data modelling](dynamodb-table-per-entity.md) — one table per entity, one service per stack, one Lambda per use case; tables written only by their owner and read elsewhere through SSM-published ARNs; camelCase, provider-neutral attributes (`externalId`), `YYYY-MM-DDTHH:mm:ss.sssZ` timestamps, `ttl` as garbage collection only; hash what is compared, encrypt what is used; `orgId`-first partition keys; creation events on the platform bus.
- [X-Ray active tracing on every Lambda function](lambda-x-ray-active-tracing.md) — `Tracing.ACTIVE` on every function in CDK, checked by a synthesized-template test that cannot pass empty; no X-Ray SDK, Powertools Tracer or OpenTelemetry layer until AVL-55's ADR; X-Ray's two actions on `*` are the one wildcard tracing brings; traces are read per account in CloudWatch, start at the function, and do not show the calls inside it.
