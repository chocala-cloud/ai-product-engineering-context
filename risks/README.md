---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-17
status: needs-review
tags: [risks, technical-debt, index]
related_docs:
  [
    methodology/ADR-016-freshness-review-gate.md,
    methodology/ADR-014-ownership.md,
    risks/_template.md,
  ]
---

# Risks and Technical Debt (arc42 §11)

Known risks and technical debt across the system (arc42 §11), surfaced so they are managed deliberately rather than discovered after they cause harm. This is a folder of **one risk per file**, not a single flat list, so that each risk carries its own owner, severity, lifecycle status, and `last_updated` — which lets it participate in ownership ([`methodology/ADR-014-ownership.md`](../methodology/ADR-014-ownership.md)) and the freshness gate ([`methodology/ADR-016-freshness-review-gate.md`](../methodology/ADR-016-freshness-review-gate.md)) at the granularity that matters.

## Register

> _Keep this table as the index; one row per risk file. Sort by severity._

| Risk                                                                                                                                               | Severity | Owner                    | Status     | File                                                                                                           |
| -------------------------------------------------------------------------------------------------------------------------------------------------- | -------- | ------------------------ | ---------- | -------------------------------------------------------------------------------------------------------------- |
| The Amplify `/api/*` reverse proxy may not carry cookies, the client IP or the WAF-inserted origin header — verified by the echo test              | High     | @avila-labs-dev/platform | mitigated  | [`amplify-proxy-cookie-passthrough-unverified.md`](amplify-proxy-cookie-passthrough-unverified.md)             |
| Cognito sends email with its default sender, whose daily cap is below production needs                                                             | High     | @avila-labs-dev/platform | open       | [`cognito-default-email-limit.md`](cognito-default-email-limit.md)                                             |
| The login path crosses up to seven cold Lambda functions                                                                                           | Medium   | @avila-labs-dev/platform | mitigating | [`login-path-cold-start-chain.md`](login-path-cold-start-chain.md)                                             |
| Until AVL-17, AVL-23 and AVL-25 ship, the identity move leaves gaps: a 404 on `GET /v1/identities/me`, a skippable person step, a manual migration | Medium   | @avila-labs-dev/platform | open       | [`identity-cutover-interim-gaps.md`](identity-cutover-interim-gaps.md)                                         |
| The identity mapping is split between the BFF and the modulith (direct table read, synchronous Lambda call)                                        | Medium   | @avila-labs-dev/platform | mitigating | [`identity-ownership-crosses-repositories.md`](identity-ownership-crosses-repositories.md)                     |
| Linking a new person to its identity is asynchronous, so the onboarding polls                                                                      | Medium   | @avila-labs-dev/platform | mitigating | [`person-identity-link-eventual-consistency.md`](person-identity-link-eventual-consistency.md)                 |
| The web's Cognito app client is not protected against replacement                                                                                  | Medium   | @avila-labs-dev/platform | mitigated  | [`cognito-app-client-not-retained.md`](cognito-app-client-not-retained.md)                                     |
| `cdk-modulith-core` has no CI/CD and `cdk-platform-infra` is deployed by hand                                                                      | Medium   | @avila-labs-dev/platform | mitigated  | [`modulith-and-platform-without-continuous-delivery.md`](modulith-and-platform-without-continuous-delivery.md) |
| The session authorizer's cache key multiplies invocations and must never serve organization routes                                                 | Medium   | @avila-labs-dev/platform | mitigating | [`session-authorizer-cache-key.md`](session-authorizer-cache-key.md)                                           |
| The BFF's alarms send to an SNS topic nobody is subscribed to                                                                                      | Medium   | @avila-labs-dev/platform | open       | [`bff-alarms-without-subscriber.md`](bff-alarms-without-subscriber.md)                                         |
| Turning the WAF on today would not close the direct path to the web API                                                                            | Medium   | @avila-labs-dev/platform | accepted   | [`waf-activation-not-end-to-end.md`](waf-activation-not-end-to-end.md)                                         |
| Production releases have no approval step and no tag ruleset; anyone with write access can release                                                 | Medium   | @avila-labs-dev/platform | accepted   | [`prod-release-gate-is-the-tag-ruleset.md`](prod-release-gate-is-the-tag-ruleset.md)                           |
| `deploy-prod` can be moved by anyone with write access — no ruleset                                                                                | Medium   | @avila-labs-dev/platform | accepted   | [`deploy-prod-branch-unprotected.md`](deploy-prod-branch-unprotected.md)                                       |
| The hosted zones and the registrar setting exist outside infrastructure-as-code                                                                    | Medium   | @avila-labs-dev/platform | accepted   | [`hosted-zones-outside-infrastructure-as-code.md`](hosted-zones-outside-infrastructure-as-code.md)             |
| The Cognito app client is public (PKCE only, no client secret)                                                                                     | Medium   | @avila-labs-dev/platform | mitigated  | [`cognito-public-client.md`](cognito-public-client.md)                                                         |
| The production deploy role's Amplify grant is scoped to a branch, not to app IDs                                                                   | Low      | @avila-labs-dev/platform | mitigated  | [`prod-deploy-role-wildcard-permissions.md`](prod-deploy-role-wildcard-permissions.md)                         |
| The delivery pipeline to AWS has never been executed end to end — verified run                                                                     | Low      | @avila-labs-dev/platform | mitigated  | [`aws-pipeline-never-executed.md`](aws-pipeline-never-executed.md)                                             |
| Custom-domain behaviour in Amplify is unverified across accounts — verified                                                                        | Low      | @avila-labs-dev/platform | mitigated  | [`amplify-domain-behaviour-unverified.md`](amplify-domain-behaviour-unverified.md)                             |
| Next.js and TypeScript are pinned to the majors Amplify Hosting supports                                                                           | Low      | @avila-labs-dev/platform | accepted   | [`next-version-pinned-by-amplify.md`](next-version-pinned-by-amplify.md)                                       |
| `cdk-bff-subscriptions` registers the modulith's HTTP routes                                                                                       | Low      | @avila-labs-dev/platform | mitigating | [`modulith-routes-registered-by-bff.md`](modulith-routes-registered-by-bff.md)                                 |
| `GET /v1/identities/me` calls Cognito's admin API on every request                                                                                 | Low      | @avila-labs-dev/platform | open       | [`cognito-admin-api-on-request-path.md`](cognito-admin-api-on-request-path.md)                                 |
| `web-subscriptions` and `cdk-bff-subscriptions` depend on each other through SSM                                                                   | Low      | @avila-labs-dev/platform | mitigated  | [`web-bff-ssm-dependency-cycle.md`](web-bff-ssm-dependency-cycle.md)                                           |
| Leaving Cognito gets harder with every user; settle the identity provider early                                                                    | Low      | @avila-labs-dev/platform | accepted   | [`identity-provider-lock-in.md`](identity-provider-lock-in.md)                                                 |

`@avila-labs-dev/platform` is a placeholder for the custodian team until real GitHub teams exist. The
context repository's own staleness — drifting from the code it describes — is the standing candidate
for the next entry once an owner is named ([ADR-016](../methodology/ADR-016-freshness-review-gate.md)).

## How to add a risk

1. Copy [`_template.md`](_template.md) to `risks/<short-slug>.md`.
2. Fill the frontmatter (`severity`, `owner`, `risk_status`) and the body (**Risk**, **Impact**, **Mitigation / owner**).
3. Add a row to the **Register** above.
