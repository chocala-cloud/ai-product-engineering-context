---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-12-13
status: needs-review
risk_status: mitigated
severity: medium
owner: "@chocala-cloud/platform"
tags: [risk, release, github, rulesets, approval, production]
related_docs:
  [
    risks/README.md,
    risks/deploy-prod-branch-unprotected.md,
    decisions/ADR-005-prod-releases-via-deploy-prod-branch.md,
    decisions/ADR-022-production-releases-approved-by-the-owner.md,
    infrastructure/ci-cd-github-actions.md,
  ]
---

# Production releases: a pushed tag was the whole release decision

> `status` is `needs-review`: AI-drafted from the code on 2026-09-27; AI-drafted again from the merged code for `web-subscriptions` AVL-4 on 2026-10-12 (commit `feab636`: no ruleset exists on GitHub Free); the severity was not reassessed and is a question for the owner; awaiting a named human's
> curation (ADR-015). Updated on 2026-12-06 from the GitHub settings applied that day (rulesets and
> environments read back through the API). Updated on 2026-12-13 from the merged code for AVL-56, the
> `production` environments read through the GitHub API and the three CDK production deploy roles read
> from IAM that day. Verify every claim below before relying on it.

**Status on 2026-12-13: mitigated.**
[ADR-022](../decisions/ADR-022-production-releases-approved-by-the-owner.md) is applied in the four code
repositories: only the owner creates a release tag, and every production deploy waits for the owner's
approval.

- **Release tags:** a `release-tags` ruleset in each of the four code repositories lets only repository
  admins create, move or delete `v*` tags. Only the owner holds that role.
- **`main`:** a ruleset in every repository requires a pull request with one approval and the
  repository's checks. So a release tag sits on a merged commit that passed CI.
- **Production environment:** every code repository has the GitHub environment `production`, with the
  owner as required reviewer, accepting only `v*.*.*` tags. Every production deploy job runs there:
  - `web-subscriptions`'s always has
    (`${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/deploy-prod.yml`), and waits for the owner
    since the reviewer was added on 2026-12-06;
  - the three CDK repositories' since 2026-12-07 (AVL-56: `cdk-platform-infra#27`,
    `cdk-modulith-core#30`, `cdk-bff-subscriptions#38`). For example,
    `${AVILA_REPOS_ROOT}/cdk-platform-infra/.github/workflows/deploy-prod.yml`. A pre-commit hook in each
    of them fails when the production deploy leaves that environment
    (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.pre-commit-config.yaml`).
- **AWS trusts only that environment:** the three CDK repositories' production deploy roles trust the
  subject `…:environment:production` and the owner's `actor_id`, and no longer the tag's ref
  (`cdk-platform-infra#30`, `cdk-modulith-core#32`, `cdk-bff-subscriptions#42`, merged on 2026-12-07; for
  example `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py`). Read from IAM in
  production on 2026-12-13, each of the three trust policies holds that subject alone.
  `web-subscriptions`'s production role trusted the environment subject from the start
  ([ADR-006](../decisions/ADR-006-github-actions-oidc-to-aws.md)).

Until 2026-12-06, required reviewers and rulesets were unavailable on GitHub Free for the private
repositories, and the tag, which anyone with write access could push, was the whole release decision
([ADR-005](../decisions/ADR-005-prod-releases-via-deploy-prod-branch.md), superseded). From 2026-12-06 to
2026-12-07 only the owner could push it, but in the three CDK repositories it still deployed production at
once.

- **Risk:** A pushed tag deployed production with nobody asked in between, so a tag on the wrong commit
  released that commit once CI passed again.
- **Impact:** A mistaken release of shared infrastructure, the BFF, the domain module or the web.
- **Mitigation / owner:** Done by ADR-022 decisions 1 to 4 (AVL-50 and AVL-56): the tag ruleset, the
  owner's approval in `production`, and production roles that trust only that environment. What remains
  is deliberate:
  - one person creates the tag and approves the deploy, so the second step guards against mistakes, not
    against a stolen owner account. _Prevent self-review_ stays off for that reason (ADR-022, _Risk
    Assessment_);
  - a destructive change is still deployed from a workstation with the owner's production SSO session,
    outside both gates.
