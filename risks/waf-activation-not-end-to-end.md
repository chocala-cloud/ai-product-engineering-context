---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-17
status: needs-review
risk_status: accepted
severity: medium
owner: "@avila-labs-dev/platform"
tags:
  [risk, waf, origin-verify, authorizer, throttling, rate-limit, react2shell]
related_docs:
  [
    risks/README.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-010-waf-per-entry.md,
    decisions/ADR-016-nextjs-server-is-the-web-view-bff.md,
    risks/amplify-proxy-cookie-passthrough-unverified.md,
  ]
---

# Turning the WAF on today would not close the direct path to the web API

> `status` is `needs-review`: AI-drafted from the code on 2026-11-16; awaiting a named human's curation
> (ADR-015).

The Amplify WAF is off in both environments to save cost while there is no traffic. Both set
`WafConfig(enabled=False, origin_verify="off")`
(`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py`). The risk is **accepted** on that
basis.

**What is ready.**

- **The web ACL** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_global_stack.py`). Its
  rules:
  - spoofed-header block;
  - IPv4 and IPv6 blocklists;
  - per-IP rate limits (300 a minute in dev, 600 in prod);
  - IP reputation;
  - `KnownBadInputs`, whose default version includes the React2Shell rule;
  - `CommonRuleSet`, with the large-body rule set to count;
  - insertion of the origin header.
- **The association** with both Amplify apps
  (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-waf-stack.ts`).
- **The stage throttle of the web API:** 100 requests a second, with bursts of 200, and 20 a second on
  each `/auth/*` route
  (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_stage_stack.py`). It keeps a
  flood from draining the account-wide API Gateway quota, but it cannot tell clients apart. Only the WAF
  can.

**What is missing before `enforce` means anything.**

1. **The API validates no origin header.**
   - The session authorizer's identity sources are only the cookie and the route
     (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_stack.py`).
   - No origin authorizer exists.
   - The `/auth/*` routes have no authorizer.
   - Nothing reads `waf/origin-verify-mode`.
2. **The SSR's direct calls would get a 401 under `enforce`.** `bffGet` sends only the cookie
   (`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/adapter/outbound/bff/bff-get.ts`). The
   web stack also defines no Amplify SSR compute role that could read the secret ([ADR-016](../decisions/ADR-016-nextjs-server-is-the-web-view-bff.md) open
   item 1). The SSR must keep calling the API directly: through its own `/api/*`, every SSR call would
   share Amplify's egress IPs and trip the per-IP limit.
3. ~~**Nobody has checked that the WAF's header survives the rewrite.**~~ Addressed: the owner confirmed on 2026-11-17 that the echo test was run and passed
   ([`risks/amplify-proxy-cookie-passthrough-unverified.md`](amplify-proxy-cookie-passthrough-unverified.md),
   mitigated). With the WAF off, the header reaches production only once the ACL is switched on.
4. **The rate rule has no scope-down.** Static assets, React Server Component prefetches and offices
   behind one NAT all count against it.
5. **There is no count-mode rollout.** Every rule blocks from the first day.
6. **The React2Shell managed rule does not match bodies past the inspection limit,** and the ACL only
   counts large bodies. This is defence in depth, since Next.js 15.5.29 is patched.
7. **Cognito's managed login (`auth.<zone>`) sits behind no WAF.** A user pool can take its own regional
   web ACL.

- **Risk:** Once traffic exists, enabling the WAF gives a false sense of protection.
- **Impact:** The `execute-api` URL stays callable directly. Real users can be blocked by the rate rule.
- **Mitigation / owner:** Activate in order:
  1. Fix items 1 and 2 with the mode `off`.
  2. Enable the WAF with the mode `insert` and the rules in count.
  3. Verify item 3 and tune item 4.
  4. Switch the rules to block, then the mode to `enforce`, redeploying the BFF after the platform.
- **Decision (2026-11-17):** the author turns the WAF on only when there are real users, but the platform
  must be ready for it. Readiness is tickets AVL-36 (origin authorizers), AVL-37 (the SSR's header),
  AVL-38 (rule controls) and AVL-39 (a dry run on dev and the activation runbook). The risk stays
  accepted until activation.

  References: [AWS-2025-030](https://aws.amazon.com/security/security-bulletins/AWS-2025-030/);
  [Classmethod on `ReactJSRCE_BODY`](https://dev.classmethod.jp/articles/react-server-components-cve-2025-55182-aws-waf/);
  [Miggo — React2Shell](https://www.miggo.io/react2shell);
  [HTTP API throttling](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-throttling.html);
  [HTTP API Lambda authorizers](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-lambda-authorizer.html).
