---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-12-06
status: needs-review
risk_status: mitigating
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

# Production releases: only the owner can tag, and the deploy approval reaches the CDK repositories last

> `status` is `needs-review`: AI-drafted from the code on 2026-09-27; AI-drafted again from the merged code for `web-subscriptions` AVL-4 on 2026-10-12 (commit `feab636`: no ruleset exists on GitHub Free); the severity was not reassessed and is a question for the owner; awaiting a named human's
> curation (ADR-015). Updated on 2026-12-06 from the GitHub settings applied that day (rulesets and
> environments read back through the API). Verify every claim below before relying on it.

**Since 2026-12-06**, with every repository public
([BDR-006](../business-decisions/BDR-006-public-repositories-one-organization-per-product.md)),
[ADR-022](../decisions/ADR-022-production-releases-approved-by-the-owner.md) is half applied:

- **Release tags:** a `release-tags` ruleset in each of the four code repositories lets only repository
  admins create, move or delete `v*` tags. Only the owner holds that role.
- **`main`:** a ruleset in every repository requires a pull request with one approval and the
  repository's checks. So a release tag sits on a merged commit that passed CI.
- **Production environment:** every code repository has the GitHub environment `production`, with the
  owner as required reviewer, accepting only `v*.*.*` tags.
  - `web-subscriptions`'s release workflow already runs there, so its production deploys wait for the
    owner's approval.
  - The three CDK repositories' workflows do not declare it yet. Their production role trusts the tag's
    ref, so a tag still deploys at once.

Before 2026-12-06, required reviewers and rulesets were unavailable on GitHub Free for the private
repositories, and the tag, which anyone with write access could push, was the whole release decision
([ADR-005](../decisions/ADR-005-prod-releases-via-deploy-prod-branch.md), superseded).

- **Risk:** In `cdk-platform-infra`, `cdk-modulith-core` and `cdk-bff-subscriptions`, the owner's tag
  deploys production without a separate approval. A tag on the wrong commit releases that commit after
  CI passes again.
- **Impact:** A mistaken release of shared infrastructure, the BFF or the domain module. AWS still refuses
  a production deploy that the owner did not start (the `actor_id` condition).
- **Mitigation / owner:** Finish ADR-022 decision 3 in each CDK repository: the role trusts the
  environment subject, and the deploy job declares `environment: production`. Until then, run `cdk diff`
  against production before tagging. The risk becomes `mitigated` when the three repositories are done.
