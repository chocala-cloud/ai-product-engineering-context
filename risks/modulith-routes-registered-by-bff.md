---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-22
status: needs-review
risk_status: mitigated
severity: low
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

**Status on 2026-11-20: mitigating.** AVL-15 (`cdk-bff-subscriptions#20`) publishes `web-api/api-id` and `web-api/session-authorizer-id` and removed the BFF's person routes stack; AVL-20 (`cdk-modulith-core#15`) registers `POST /v1/people` from the modulith, through its own copy of `WebApiRoute`. The BFF still registers `GET /v1/identities/me` until AVL-17 serves it from the `auth` function.

**Status on 2026-11-22: mitigated.** AVL-17 (`cdk-bff-subscriptions#25`) moved `GET /v1/identities/me` into the `auth` function and removed `BffSubscriptionsIdentityRoutes`, so the BFF registers no route of another repository and reads none of its function ARNs. The modulith registers both of its routes itself, `POST /v1/people` and `GET /v1/people/me` (AVL-20, AVL-45), each behind `WebApiRoute`'s authorizer guard and a template test.

The BFF's stacks read the ARNs of `create_person` and `get_identity` from SSM and create `POST /v1/people`
and `GET /v1/identities/me` on the web HTTP API. They also create the Lambda permission on those functions
([`bff_subscriptions_person_routes_stack.py` as it was at `feffbc1`](https://github.com/avila-labs-dev/cdk-bff-subscriptions/blob/feffbc16c5d359ddfd666a5d15c77a2fbb585e08/infra/stacks/bff_subscriptions_person_routes_stack.py), removed by AVL-15,
[`bff_subscriptions_identity_routes_stack.py` as it was at `de954ad`](https://github.com/avila-labs-dev/cdk-bff-subscriptions/blob/de954ad9a09ea7707955fba82e5ddc97acd34e20/infra/stacks/bff_subscriptions_identity_routes_stack.py), removed by AVL-17).

**Security is fine:** the permission's source is scoped to the route, and each route carries the session
authorizer. The problem is **ownership and dependency direction**:

- **The repository that owns the code does not own its routes.** The BFF, which is the stable piece
  (entry and authentication), depends on the volatile one (domain endpoints).
- **Every new endpoint needs three ordered steps in two repositories:** deploy the modulith so it
  publishes the ARN, change the BFF's route stack, deploy the BFF.
- **The invoke permission is created by a stack that does not own the function.** The code already
  needed `same_environment=True` to get it created at all; without it, the route answered 500 (the comment
  in the person route stack).

_Corrected 2026-11-17:_ a first draft said a replaced function would lose its permission. That cannot
happen here. The modulith's functions have fixed names (`function_name`), so CloudFormation refuses to
replace them, and a rename changes the ARN, which already forces the BFF to redeploy. It is the same
ordering problem, not a separate failure.

**What the current design gets right:**

- one place shows the whole API surface;
- one place guarantees that every route has an authorizer.

Self-registration must keep that guarantee with a shared construct and a template test.

- **Risk:** Delivery slows as domain endpoints multiply (subscriptions, billing, kudos). An endpoint
  deployed out of order answers 500 until the other repository catches up.
- **Impact:** Low at today's size (one developer, a handful of routes). It grows with the number of
  endpoints.
- **Mitigation / owner:** Owner: whoever owns `cdk-bff-subscriptions`.
  - Each repository defines its own routes on the shared web API
    ([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6e,
    agreed 2026-11-17). For that, the BFF must publish the API ID and the authorizer IDs in SSM. Its code
    publishes only `api-url` today, although [`repos.md`](../repos.md) describes the four `web-api/*`
    values as published.
  - A shared CDK construct refuses a route without an authorizer, and a template test pins it.
  - Do it with the modulith's next batch of endpoints, not before.
  - The alternative is one HTTP API per service behind a custom domain with path mappings. It costs an
    authorizer per API and more proxy rules
    ([AWS — Path routing pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/api-routing-path.html);
    [HTTP API mappings](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-mappings.html);
    [shared gateway with per-service route definitions](https://dev.to/aws-builders/reusing-cloudfront-alb-and-api-gateway-in-a-serverless-platform-1boi)).
