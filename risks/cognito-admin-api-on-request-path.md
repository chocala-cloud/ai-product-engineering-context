---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-16
status: needs-review
risk_status: open
severity: low
owner: "@avila-labs-dev/platform"
tags: [risk, cognito, quotas, cost, identity]
related_docs:
  [
    risks/README.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    integrations/amazon-cognito.md,
  ]
---

# `GET /v1/identities/me` calls Cognito's admin API on every request

> `status` is `needs-review`: AI-drafted from the code on 2026-11-16; awaiting a named human's curation
> (ADR-015).

The `get_identity` function of `cdk-modulith-core` calls `AdminGetUser` on the user pool for each request,
to return the email
(`${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/identity/src/modulith_core/identity/adapter/outbound/cognito/cognito_user_client.py`).

- **Why it matters:**
  - Cognito enforces request-rate quotas per category, per account.
  - AWS warns that per-user detailed queries can noticeably increase the bill in large pools.
  - The route is on the path of every page the SSR renders.
- **Risk:** Throttling (`TooManyRequestsException`) or cost growth as users and pages grow.
- **Impact:** Pages fail or slow down when the quota is reached.
- **Mitigation / owner:**
  - Store `email` and `email_verified` in the identity row, from the ID token at login.
  - Refresh them when the session revalidates.
  - Make the route a single DynamoDB read
    ([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6d,
    agreed 2026-11-16).
  - References: [Quotas in Amazon Cognito](https://docs.aws.amazon.com/cognito/latest/developerguide/limits.html);
    [Monitoring and managing Cognito costs](https://docs.aws.eu/cognito/latest/developerguide/tracking-cost.html).
