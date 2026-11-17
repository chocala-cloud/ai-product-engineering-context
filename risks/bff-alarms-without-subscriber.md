---
type: reference
scope: repo:cdk-bff-subscriptions
section_path: arc42/§11-risks
last_updated: 2026-11-17
status: needs-review
risk_status: open
severity: medium
owner: "@avila-labs-dev/platform"
tags: [risk, observability, alarms, sns, bff, lambda]
related_docs:
  [
    risks/README.md,
    infrastructure/serverless-backend.md,
    repos/cdk-bff-subscriptions/CONTEXT.md,
  ]
---

# The BFF's alarms send to an SNS topic nobody is subscribed to

> `status` is `needs-review`: AI-drafted from the merged code for AVL-5 on 2026-11-17
> (`cdk-bff-subscriptions` `e74c30d`); the accounts were not read, so a subscription made by hand would not
> show here. Awaiting a named human's curation (ADR-015).

`cdk-bff-subscriptions` raises three alarms — API `5xx`, the sum of its functions' errors, and the sum of
their throttles — and sends them to the SNS topic `bff-subscriptions-alarms-<env-slug>`, created in
`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_stack.py`. No code subscribes
anyone to that topic. Unless someone subscribed by hand in each account, a broken login or a throttled
authorizer in production goes unnoticed until a user reports it.

- **Risk:** The alarms fire into a topic with no subscriber, so nobody learns of an outage of the sign-in
  path. `cdk-modulith-core` has no alarms at all, including on its dead-letter queues.
- **Impact:** Sign-in or onboarding failures in production are found by users, not by the team; messages
  stuck in a dead-letter queue (a person never linked to their identity) are never seen.
- **Mitigation / owner:** Subscribe an owned destination (email, or a chat channel through AWS Chatbot) in
  code, and pin it with a template test. The modulith's alarms are ticket AVL-32. Watched by the platform
  custodian.
