---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-09-27
status: needs-review
risk_status: accepted
severity: medium
owner: "@avila-labs-dev/platform"
tags: [risk, dns, route53, hosted-zones, registrar, manual-step]
related_docs:
  [
    risks/README.md,
    decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md,
    infrastructure/dns-hosted-zones.md,
    repos/cdk-platform-infra/CONTEXT.md,
  ]
---

# The hosted zones and the registrar setting exist outside infrastructure-as-code

> `status` is `needs-review`: AI-drafted from the code on 2026-09-27; awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.

By decision ([ADR-011](../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)) the two Route 53 hosted zones — `chocala.cloud` in the prod account and `dev.chocala.cloud` in the dev account — were created by hand and are only **imported** by `cdk-platform-infra`; the registrar (Porkbun) points at the prod zone's name servers through a setting made by hand, and the prod stack delegates the dev zone with four name servers copied as constants into `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py`. The rationale is sound — a zone created by a stack changes its name servers on every replacement, and the registrar cannot follow — but it leaves three objects that no pipeline recreates and no test asserts: the two zones and the registrar setting.

- **Risk:** Someone deletes or recreates a zone (in the console, or by turning it into a stack resource), or changes the registrar's name servers; the identity the code and the registrar rely on changes silently. For the dev zone, its four name servers would no longer match the constants in the prod configuration and `dev.chocala.cloud` would stop resolving until prod is redeployed with the new values. For the prod zone, every platform host would be dark until Porkbun is updated by hand. Setting up a new account also depends on a runbook that lives in the author's git-ignored notes.
- **Impact:** Full DNS outage of the affected environment, recoverable only by manual steps; no CI check can catch the drift, and the recovery knowledge is not versioned anywhere yet except the summary in [`infrastructure/dns-hosted-zones.md`](../infrastructure/dns-hosted-zones.md).
- **Mitigation / owner:** Accepted as the price of stable name servers. Mitigations in place: the zone ID constants are validated against a Route 53 ID pattern, a template test asserts no zone is ever created, and the deploy order is prod first. To keep: the runbook in [`infrastructure/dns-hosted-zones.md`](../infrastructure/dns-hosted-zones.md) current; a `dig NS` verification after every platform deploy; and, if the zones ever need recreating, updating the constants and redeploying prod before dev. Owner: the platform custodian.
