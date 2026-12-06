---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-12-06
status: needs-review
risk_status: accepted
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

# Production releases have no approval step and no tag ruleset; anyone with write access can release

> `status` is `needs-review`: AI-drafted from the code on 2026-09-27; AI-drafted again from the merged code for `web-subscriptions` AVL-4 on 2026-10-12 (commit `feab636`: no ruleset exists on GitHub Free); the severity was not reassessed and is a question for the owner; awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.

The release design of `web-subscriptions` originally placed a human approval on the GitHub environment `production` ([ADR-005](../decisions/ADR-005-prod-releases-via-deploy-prod-branch.md)). That step does not exist: **required reviewers on environments need GitHub Enterprise for private repositories**, and the organisation is not on that plan (recorded by the author in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`, commit `f723a44`). Pushing a `v*.*.*` tag is therefore the release decision itself: `${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/deploy-prod.yml` re-runs CI, moves `deploy-prod`, deploys the prod stack and starts the Amplify release jobs with nobody asked in between. This risk was first recorded assuming a repository ruleset, `release-tags`, restricted `v*` tags to administrators. **That ruleset does not exist and cannot on the current plan**: rulesets and branch protection need GitHub Pro or Team on a private repository (the API answers "Upgrade to GitHub Pro or make this repository public"), as recorded by the author in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md` (commit `feab636`, 2026-10-12). The only gates are who has write access to the repository and the `production` environment's deployment branch and tag policy (tags `v*.*.*`, branch `main` for manual runs). Releases `v0.1.0`, `v0.1.1` and `v0.1.2` went through this path.

- **Risk:** Anyone with write access to the repository — and anyone who obtains their credentials — releases production with one `git push --tags`, with no second person in the loop; a mistaken tag on the wrong commit releases it too, since the only checks are the automated ones in CI. The `workflow_dispatch` path of the same workflow, allowed on `main` by the environment's deployment-branch rule, has the same property for anyone who can run workflows.
- **Impact:** The "deliberate prod" property ADR-005 promises rests on the size of the write-access list and on the environment's branch and tag policy staying configured; neither is visible to a test. `main` is not protected either, so a tagged commit is not guaranteed to be a merged, CI-passing one — the release workflow's `Verify` job (a full CI run) is the remaining automated check. Combined with [`risks/deploy-prod-branch-unprotected.md`](../risks/deploy-prod-branch-unprotected.md), production is protected by settings only.
- **Planned mitigation:** [ADR-022](../decisions/ADR-022-production-releases-approved-by-the-owner.md)
  (2026-12-06): only the owner creates release tags, and the owner approves each production deploy in
  the `production` environment. Both apply as each repository goes public; until then this risk stays
  accepted.
- **Mitigation / owner:** Accepted for a team of this size. Keep write access to the people who may release and review it when membership changes; keep the `production` environment's deployment policy to `v*.*.*` tags and `main`; run `cdk diff` against prod locally before tagging (the workflow shows no diff before deploying). If the plan is upgraded to Pro or Team, add the `release-tags` ruleset (tags `v*`, restrict creations, updates and deletions, bypass for repository admins) and protect `main` with the four blocking CI checks; with Enterprise or a public repository, add required reviewers on `production`. Owner: the platform custodian.
