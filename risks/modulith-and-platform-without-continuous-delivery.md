---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-24
status: needs-review
risk_status: mitigated
severity: medium
owner: "@avila-labs-dev/platform"
tags: [risk, ci-cd, github-actions, deploy, drift]
related_docs:
  [
    risks/README.md,
    infrastructure/ci-cd-github-actions.md,
    risks/aws-pipeline-never-executed.md,
    patterns/cross-repo-infrastructure-contracts.md,
    risks/identity-cutover-interim-gaps.md,
  ]
---

# `cdk-modulith-core` has no CI/CD, and `cdk-platform-infra` is deployed by hand

> `status` is `needs-review`: AI-drafted from the repositories on 2026-11-16, updated on 2026-11-24 from
> the _Deploy PROD_ runs of 2026-11-23 (AVL-49); awaiting a named human's curation (ADR-015).

**Status on 2026-11-20: mitigated.** AVL-27 (`cdk-platform-infra#13`) and AVL-24 (`cdk-modulith-core#14`) add CI, a `cdk diff` on every pull request, dev deploys on every push to `main` and production deploys from a `v*.*.*` tag, through GitHub OIDC roles whose trust policies are the gates. Destructive changes still fail the run on purpose and are deployed by the owner ([`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md)).

**2026-11-23: both pipelines have released production.** `cdk-platform-infra` `v0.1.0` (`d89e9fb`) and `cdk-modulith-core` `v0.1.0` (`a619fa1`) were each deployed by their _Deploy PROD_ run, the first time either pipeline deployed production, alongside `cdk-bff-subscriptions` `v0.1.0` (`f350fb8`). The modulith's run succeeded on its second attempt, after the owner deleted the stacks of the old shape by hand ([`risks/identity-cutover-interim-gaps.md`](identity-cutover-interim-gaps.md)).

When the risk was raised on 2026-11-16:

- **`cdk-modulith-core` has no GitHub Actions workflow at all.** Tests, import-linter and deploys run from
  a laptop.
- **`cdk-platform-infra` runs CI only**, which means checks and synth. It is deployed locally with
  `make deploy-prod` and `make deploy-dev`.
- **`web-subscriptions` and `cdk-bff-subscriptions` do deploy** through GitHub Actions with OIDC.

The four repositories share values through SSM, and some depend on each other's order
([`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md)).

- **Risk:**
  - A manual deploy from an uncommitted or stale tree reaches production.
  - A deploy out of order breaks a dependent repository.
  - Nothing runs the modulith's tests before a merge.
- **Impact:** Production drift that cannot be traced to a commit, and regressions merged unchecked.
- **Mitigation / owner:**
  - _Done by AVL-24:_ give `cdk-modulith-core` the same workflows as `cdk-bff-subscriptions`: CI on pull
    requests (tests, import-linter, synth), CD to dev on merge and to prod on release, through GitHub OIDC.
  - _Done by AVL-27:_ add CD to `cdk-platform-infra`.
  - Still manual: the destructive changes, which the owner deploys from a workstation.
  - Context: [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md).
