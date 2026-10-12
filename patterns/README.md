# Patterns — arc42 §8 (Cross-cutting)

Cross-cutting architectural patterns that apply across services — protocols, security, auth, error handling, eventing — i.e. the **rules a feature must follow**. Distinct from [`../engineering-corpus/`](../engineering-corpus/README.md) (general, system-agnostic principles): patterns are _this system's_ concrete, mandated conventions.

- One pattern per file. Use [`_template.md`](_template.md).
- Write the **Rules and Conventions** as enforceable constraints — these are prime input for the conformance reviewer ([ADR-011](../methodology/ADR-011-ai-mr-review-against-context.md)).
- Record intentional **Exceptions** explicitly.
- Link the decision that established the pattern under _Related Decisions_.

## Documents

- [Cross-repository infrastructure contracts](cross-repo-infrastructure-contracts.md) — values shared between repositories go through SSM Parameter Store (never CloudFormation exports), under the `/avila-labs/<env-slug>/<producer-repo>/<service-or-area>/<name>` naming (the segment after the environment is the publishing repository); each resource is owned by the repository that controls its lifecycle; no secrets in Amplify environment variables.
- [DynamoDB data modelling](dynamodb-table-per-entity.md) — one table per entity, one service per stack, one Lambda per use case; tables written only by their owner and read elsewhere through SSM-published ARNs; camelCase, provider-neutral attributes (`externalId`), `YYYY-MM-DDTHH:mm:ss.sssZ` timestamps, `ttl` as garbage collection only; hash what is compared, encrypt what is used; `orgId`-first partition keys; creation events on the platform bus.
