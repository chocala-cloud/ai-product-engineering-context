---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-20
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
  ]
---

# `cdk-modulith-core` has no CI/CD, and `cdk-platform-infra` is deployed by hand

> `status` is `needs-review`: AI-drafted from the repositories on 2026-11-16; awaiting a named human's
> curation (ADR-015).

**Status on 2026-11-20: mitigated.** AVL-27 (`cdk-platform-infra#13`) and AVL-24 (`cdk-modulith-core#14`) add CI, a `cdk diff` on every pull request, dev deploys on every push to `main` and production deploys from a `v*.*.*` tag, through GitHub OIDC roles whose trust policies are the gates. Destructive changes still fail the run on purpose and are deployed by the owner ([`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md)).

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
  - Give `cdk-modulith-core` the same workflows as `cdk-bff-subscriptions`: CI on pull requests (tests,
    import-linter, synth), CD to dev on merge and to prod on release, through GitHub OIDC.
  - Add CD to `cdk-platform-infra`.
  - Context: [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md).
