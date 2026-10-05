---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-09-27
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

| Risk                                                                                                      | Severity | Owner                    | Status    | File                                                                                               |
| --------------------------------------------------------------------------------------------------------- | -------- | ------------------------ | --------- | -------------------------------------------------------------------------------------------------- |
| The Amplify `/api/*` reverse proxy may not carry cookies, the client IP or the WAF-inserted origin header | High     | @avila-labs-dev/platform | open      | [`amplify-proxy-cookie-passthrough-unverified.md`](amplify-proxy-cookie-passthrough-unverified.md) |
| Production releases have no approval step; the gate is who can create a `v*` tag                          | Medium   | @avila-labs-dev/platform | accepted  | [`prod-release-gate-is-the-tag-ruleset.md`](prod-release-gate-is-the-tag-ruleset.md)               |
| `deploy-prod` can be moved by anyone with write access — no ruleset                                       | Medium   | @avila-labs-dev/platform | accepted  | [`deploy-prod-branch-unprotected.md`](deploy-prod-branch-unprotected.md)                           |
| The hosted zones and the registrar setting exist outside infrastructure-as-code                           | Medium   | @avila-labs-dev/platform | accepted  | [`hosted-zones-outside-infrastructure-as-code.md`](hosted-zones-outside-infrastructure-as-code.md) |
| The Cognito app client is public (PKCE only, no client secret)                                            | Medium   | @avila-labs-dev/platform | mitigated | [`cognito-public-client.md`](cognito-public-client.md)                                             |
| The production deploy role's Amplify grant is scoped to a branch, not to app IDs                          | Low      | @avila-labs-dev/platform | mitigated | [`prod-deploy-role-wildcard-permissions.md`](prod-deploy-role-wildcard-permissions.md)             |
| The delivery pipeline to AWS has never been executed end to end — verified run                            | Low      | @avila-labs-dev/platform | mitigated | [`aws-pipeline-never-executed.md`](aws-pipeline-never-executed.md)                                 |
| Custom-domain behaviour in Amplify is unverified across accounts — verified                               | Low      | @avila-labs-dev/platform | mitigated | [`amplify-domain-behaviour-unverified.md`](amplify-domain-behaviour-unverified.md)                 |
| Next.js and TypeScript are pinned to the majors Amplify Hosting supports                                  | Low      | @avila-labs-dev/platform | accepted  | [`next-version-pinned-by-amplify.md`](next-version-pinned-by-amplify.md)                           |

`@avila-labs-dev/platform` is a placeholder for the custodian team until real GitHub teams exist. The
context repository's own staleness — drifting from the code it describes — is the standing candidate
for the next entry once an owner is named ([ADR-016](../methodology/ADR-016-freshness-review-gate.md)).

## How to add a risk

1. Copy [`_template.md`](_template.md) to `risks/<short-slug>.md`.
2. Fill the frontmatter (`severity`, `owner`, `risk_status`) and the body (**Risk**, **Impact**, **Mitigation / owner**).
3. Add a row to the **Register** above.
