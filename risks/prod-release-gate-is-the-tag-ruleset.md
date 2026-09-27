---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-09-27
status: needs-review
risk_status: accepted
severity: medium
owner: "@avila-labs-dev/platform"
tags: [risk, release, github, rulesets, approval, production]
related_docs:
  [
    risks/README.md,
    risks/deploy-prod-branch-unprotected.md,
    decisions/ADR-005-prod-releases-via-deploy-prod-branch.md,
    infrastructure/ci-cd-github-actions.md,
  ]
---

# Production releases have no approval step; the only gate is who can create a `v*` tag

> `status` is `needs-review`: AI-drafted from the code on 2026-09-27; awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.

The release design of `web-subscriptions` originally placed a human approval on the GitHub environment `production` ([ADR-005](../decisions/ADR-005-prod-releases-via-deploy-prod-branch.md)). That step does not exist: **required reviewers on environments need GitHub Enterprise for private repositories**, and the organisation is not on that plan (recorded by the author in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`, commit `f723a44`). Pushing a `v*.*.*` tag is therefore the release decision itself: `${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/deploy-prod.yml` re-runs CI, moves `deploy-prod`, deploys the prod stack and starts the Amplify release jobs with nobody asked in between. What limits that is a repository ruleset, `release-tags`, that restricts creating, updating and deleting `v*` tags to repository administrators. The first two releases (`v0.1.0`, `v0.1.1`) went through this path.

- **Risk:** Anyone in the administrator bypass list — and anyone who obtains their credentials — releases production with one `git push --tags`, with no second person in the loop; a mistaken tag on the wrong commit releases it too, since the only checks are the automated ones in CI. The `workflow_dispatch` path of the same workflow, allowed on `main` by the environment's deployment-branch rule, has the same property for anyone who can run workflows.
- **Impact:** The "deliberate prod" property ADR-005 promises rests on the size of the admin list and on the ruleset staying configured; a ruleset change is a GitHub setting no test can see. Combined with [`risks/deploy-prod-branch-unprotected.md`](../risks/deploy-prod-branch-unprotected.md), production is protected by settings only.
- **Mitigation / owner:** Accepted for a team of this size. Keep the `release-tags` bypass list minimal (repository admins only) and review it when membership changes; keep `main` protected so a tagged commit is always a merged, CI-passing one; run `cdk diff` against prod locally before tagging (the workflow shows no diff before deploying). Revisit — add required reviewers on `production` — if the organisation moves to a plan that supports them or the repository becomes public. Owner: the platform custodian.
