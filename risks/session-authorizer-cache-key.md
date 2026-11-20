---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-20
status: needs-review
risk_status: mitigating
severity: medium
owner: "@avila-labs-dev/platform"
tags: [risk, authorizer, caching, multi-tenancy, organizations]
related_docs:
  [
    risks/README.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
  ]
---

# The session authorizer's cache key multiplies invocations, and must never serve organization routes

> `status` is `needs-review`: AI-drafted from the code on 2026-11-16; awaiting a named human's curation
> (ADR-015).

**Status on 2026-11-20: mitigating.** AVL-14 (`cdk-bff-subscriptions#18`) keys the session authorizer's cache on the cookie only, so one session reads the store once per five minutes instead of once per route; tests pin that the decision does not depend on the route. What remains is the organization authorizer, keyed on the cookie and `X-Org`, for organization-scoped routes (AVL-18): until it exists, no such route may use the session authorizer.

The session authorizer caches its result for 5 minutes, keyed on the cookie and `$context.routeKey`
(`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_stack.py`). Its decision does
not depend on the route
(`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/web/src/bff_subscriptions/web/adapter/inbound/authorizer/session_authorizer_controller.py`).
So the route in the key only multiplies cache misses: one per route a page touches, each repeating the
session read.

**Organization routes make it a security matter.** The organization header is not in this authorizer's key.
If it were reused for organization-scoped routes, a cached result for organization A would serve
organization B for up to 5 minutes. That is a cross-tenant leak, and it would also break two tabs open on
two organizations.

On an HTTP API, a missing identity source returns 401 without invoking the authorizer. So one authorizer
cannot serve routes with and without the organization header.

- **Risk:** Avoidable authorizer invocations today. A tenant-isolation bug if the authorizer is reused
  carelessly.
- **Impact:** Latency and cost now; data from another organization later.
- **Mitigation / owner:**
  - Drop `$context.routeKey` from the identity sources.
  - Use **one authorizer per route class**:
    - session for identity and person routes, keyed on the cookie;
    - organization for organization-scoped routes, keyed on the cookie and the organization header, with
      membership checked on every miss.
  - Reference: [HTTP API Lambda authorizers — identity sources and caching](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-lambda-authorizer.html).
