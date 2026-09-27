# Patterns — arc42 §8 (Cross-cutting)

Cross-cutting architectural patterns that apply across services — protocols, security, auth, error handling, eventing — i.e. the **rules a feature must follow**. Distinct from [`../engineering-corpus/`](../engineering-corpus/README.md) (general, system-agnostic principles): patterns are _this system's_ concrete, mandated conventions.

- One pattern per file. Use [`_template.md`](_template.md).
- Write the **Rules and Conventions** as enforceable constraints — these are prime input for the conformance reviewer ([ADR-011](../methodology/ADR-011-ai-mr-review-against-context.md)).
- Record intentional **Exceptions** explicitly.
- Link the decision that established the pattern under _Related Decisions_.

## Documents

- [Cross-repository infrastructure contracts](cross-repo-infrastructure-contracts.md) — values shared between repositories go through SSM Parameter Store (never CloudFormation exports), under the `/avila-labs/<env>/<area>/<name>` naming; each resource is owned by the repository that controls its lifecycle; no secrets in Amplify environment variables.
