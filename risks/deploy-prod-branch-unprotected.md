---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-12-06
status: needs-review
risk_status: accepted
severity: medium
owner: "@chocala-cloud/platform"
tags: [risk, release, github, branch-protection, production]
related_docs:
  [
    risks/README.md,
    risks/prod-release-gate-is-the-tag-ruleset.md,
    decisions/ADR-005-prod-releases-via-deploy-prod-branch.md,
    infrastructure/ci-cd-github-actions.md,
    infrastructure/frontend-hosting-amplify.md,
  ]
---

# `deploy-prod` can be moved by anyone with write access — accepted without a ruleset

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24, updated 2026-09-27 and, from the merged code for `web-subscriptions` AVL-4, on 2026-10-12; awaiting a
> named human's curation (ADR-015). Verify every claim below before relying on it.

Production frontends track a dedicated Git branch, `deploy-prod`, because an Amplify `RELEASE` job always builds the latest commit of its branch and cannot target an arbitrary commit ([ADR-005](../decisions/ADR-005-prod-releases-via-deploy-prod-branch.md)). The release workflow moves that branch by force-pushing the tagged commit to it just before starting the Amplify job (`${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/deploy-prod.yml`). The design assumes that **only the workflow** ever moves `deploy-prod`; GitHub enforces nothing of the sort by default. The branch now exists — the first release (`v0.1.0`) created it — and the repository's infra README (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`, commit `f723a44`) records, since 2026-10-12, that **no ruleset or branch protection exists at all** — neither for `v*` tags nor for any branch — because both need GitHub Pro or Team on a private repository.

- **Risk:** Any collaborator with write access pushes to `deploy-prod` (deliberately or by mistake). A push alone publishes nothing — the prod branches have auto-build off — but a `RELEASE` job started by hand afterwards (which needs prod AWS credentials: an SSO administrator or the deploy role) would build that unreviewed commit, bypassing the tag and the CI run the release workflow was designed around. The next tagged release force-pushes the branch back to a verified commit.
- **Impact:** Since 2026-12-06 the `production` environment requires the owner's approval and accepts only `v*.*.*` tags ([`risks/prod-release-gate-is-the-tag-ruleset.md`](../risks/prod-release-gate-is-the-tag-ruleset.md)); neither covers pushes to `deploy-prod`, which the `main` ruleset does not protect either. The exposure needs two things at once — write access to the repository and the ability to start a prod Amplify job — which is why the severity is medium, not high.
- **Mitigation / owner:** **Accepted on 2026-09-27 by the author: no `deploy-prod` ruleset will be created for now.** Compensating controls: prod auto-build stays off, every tagged release rewrites the branch, and starting a prod `RELEASE` job requires prod AWS access; humans never push to `deploy-prod` by convention ([ADR-005](../decisions/ADR-005-prod-releases-via-deploy-prod-branch.md)). Revisit if the collaborator list grows beyond the people who also hold prod AWS access, or if the organisation's GitHub plan changes (a branch ruleset is not available on GitHub Free for a private repository). Owner: the platform custodian. Since the repository went public on 2026-12-06 a ruleset is available on GitHub Free: one that blocks pushes to `deploy-prod` with GitHub Actions as the only bypass would close this risk; not decided yet.
