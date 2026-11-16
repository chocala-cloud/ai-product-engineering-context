---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-16
status: needs-review
risk_status: open
severity: medium
owner: "@avila-labs-dev/platform"
tags: [risk, api-gateway, routes, ownership, coupling, deploy-order]
related_docs:
  [
    risks/README.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    patterns/cross-repo-infrastructure-contracts.md,
  ]
---

# `cdk-bff-subscriptions` registers the modulith's HTTP routes

> `status` is `needs-review`: AI-drafted from the code on 2026-11-16; awaiting a named human's curation
> (ADR-015).

The BFF's stacks read the ARNs of `create_person` and `get_identity` from SSM and create `POST /v1/people`
and `GET /v1/identities/me` on the web HTTP API. They also create the Lambda permission on those functions
(`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_person_routes_stack.py`,
`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_identity_routes_stack.py`).

**Security is fine:** the permission's source is scoped to the route. The problem is ownership:

- the repository that owns the code does not own its routes;
- the invoke permission lives in a stack that does not own the function.

- **Risk:**
  - Every new endpoint needs changes and ordered deploys in two repositories.
  - If a modulith function is replaced, its invoke permission is lost until the BFF redeploys.
- **Impact:** Slower delivery, and failures after a deploy that does not follow the order.
- **Mitigation / owner:**
  - Each repository defines its own routes on the shared web API, against the API and authorizer IDs the
    BFF publishes in SSM
    ([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6e,
    recommended).
  - The alternative is one HTTP API per service behind a custom domain with path mappings. It costs an
    authorizer per API and more proxy rules
    ([AWS — Path routing pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/api-routing-path.html);
    [HTTP API mappings](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-mappings.html);
    [shared gateway with per-service route definitions](https://dev.to/aws-builders/reusing-cloudfront-alb-and-api-gateway-in-a-serverless-platform-1boi)).
