---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-12-13
status: proposed
authors: []
tags:
  [
    release,
    production,
    github,
    rulesets,
    environments,
    approval,
    oidc,
    iam,
    trust-policy,
    ci-cd,
  ]
related_docs:
  [
    decisions/ADR-005-prod-releases-via-deploy-prod-branch.md,
    decisions/ADR-006-github-actions-oidc-to-aws.md,
    decisions/ADR-021-rename-github-organization-to-chocala-cloud.md,
    business-decisions/BDR-006-public-repositories-one-organization-per-product.md,
    risks/prod-release-gate-is-the-tag-ruleset.md,
    infrastructure/ci-cd-github-actions.md,
    repos.md,
  ]
---

# ADR-022: Production releases need the owner twice: only the owner creates release tags, and the owner approves each production deploy in the GitHub environment `production`

**Status:** Proposed
**Date:** 2026-12-06
**Authors:** _to be named before acceptance_
**Supersedes:** [ADR-005](ADR-005-prod-releases-via-deploy-prod-branch.md)

> AI-drafted on 2026-12-06 from the owner's decision of that day and from the workflows and access stacks
> of the four code repositories on their `main`. A named human must own this record, verify every claim
> and fill **Authors** before it is accepted (ADR-015). _Next Steps_ updated on 2026-12-13 from the merged
> code for AVL-56: every decision is applied.

## Overview

Production is still released by pushing a `v*.*.*` tag, and the owner now decides it twice:

1. **Only the owner creates release tags.** A `release-tags` ruleset lets only repository admins create,
   move or delete `v*` tags. This is the first step, applied as each repository goes public.
2. **The owner approves each production deploy.** The deploy job runs in the GitHub environment
   `production`, which waits for the owner's approval and accepts only `v*.*.*` tags.

In the three CDK repositories, running in an environment changes the OIDC subject GitHub sends to AWS. Their
production deploy roles therefore move from the tag's ref to the environment, in steps that never break a
release. On GitHub Free both gates exist only in public repositories, which
[BDR-006](../business-decisions/BDR-006-public-repositories-one-organization-per-product.md) makes all of
them. Everything else in [ADR-005](ADR-005-prod-releases-via-deploy-prod-branch.md) stands.

## Motivation / Context

**Today a tag is the whole decision.** ADR-005 made pushing a `v*.*.*` tag the release: CI runs again,
and the deploy follows with nobody asked in between. On GitHub Free a private repository can have no
ruleset, so anyone with write access can push that tag. The trade-off was accepted in
[`risks/prod-release-gate-is-the-tag-ruleset.md`](../risks/prod-release-gate-is-the-tag-ruleset.md), and a
`release-tags` ruleset was kept on record for a plan upgrade.

**The four code repositories reach AWS in two ways.**

- **`cdk-platform-infra`, `cdk-modulith-core` and `cdk-bff-subscriptions`** deploy production from
  their _Deploy PROD_ workflow on a `v*.*.*` tag. Their production role, `github-deploy-<repository>` in
  the stack `GithubAccess<Repository>-production`, trusts two things:
  - the subject `repo:chocala-cloud@<org id>/<repository>@<repository id>:ref:refs/tags/v*`;
  - the owner's GitHub user ID in the `actor_id` claim.

  So AWS already refuses a production deploy that the owner did not start. Their workflows never declare
  `environment:`, and a pre-commit hook enforces it, because an environment replaces the ref in the
  subject.

- **`web-subscriptions`** already deploys production in the environment `production`. That environment
  accepts `v*.*.*` tags and `main` and has no reviewers, and its role trusts the subject
  `…:environment:production`
  ([ADR-006](ADR-006-github-actions-oidc-to-aws.md) decision 2).

**The repositories go public** (BDR-006), and on public repositories GitHub Free offers rulesets and
environment reviewers. On 2026-12-06 the owner decided that a production release is made by a tag, and
that both the tag and the deploy are approved by the owner. Until the second gate is built, only the owner
may create the tag.

## Decision

1. **Release tags: only repository admins.**
   - What: every repository that deploys to production has a ruleset `release-tags` on `refs/tags/v*`. It
     restricts creation, update and deletion, with the repository's admin role as the only bypass,
     always. Only the owner holds that role today.
   - When: the ruleset is applied when each repository goes public.
   - Where: the four code repositories. The context repository deploys nothing.
2. **Production deploys: the owner approves in the `production` environment.**
   - The production deploy job of every code repository declares `environment: production`.
   - The environment has one required reviewer, the owner. Self-review is allowed, because the person who
     tags is the one who approves.
   - Its deployment policy accepts only `v*.*.*` tags. _Run workflow_ on a tag still works; a manual run
     from `main` no longer deploys production.
   - Development deploys are unchanged: a merge to `main` deploys development without approval.
3. **The CDK repositories' production role moves to the environment subject**, one repository at a time,
   in this order:
   1. The repository is public and has its `release-tags` ruleset (decision 1).
   2. The `production` environment is created with its reviewer and its tag-only policy.
   3. The owner deploys `GithubAccess<Repository>-production` from a workstation. The new trust accepts
      both subjects, the tag's ref and `…:environment:production`, and keeps the `actor_id` condition.
   4. A pull request declares `environment: production` on the deploy job and updates the access stack's
      tests. It also limits the `no-workflow-environment` hook to the workflows that must not use one: the
      development deploy and the diff.
   5. One release runs end to end with the owner's approval.
   6. The owner deploys the access stack again, without the ref subject.

   The development role keeps its `ref:refs/heads/main` subject, and the diff role keeps its
   `pull_request` subject.

4. **`web-subscriptions` only adds the reviewer** and drops `main` from the environment's policy. Its role
   already trusts the environment subject, so no IAM changes.
5. **The rest of ADR-005 stands:**
   - development auto-builds `main`;
   - the release workflow runs CI again as a reusable gate;
   - it moves the `deploy-prod` branch the production Amplify apps track;
   - it starts their `RELEASE` jobs.

## Alternatives Considered

### Alternative A: Keep ADR-005, where the tag is the whole decision

- **Pros:** Nothing to build.
- **Cons:** One push releases production, and a tag on the wrong commit deploys at once.
- **Rejected because:** The owner wants two deliberate acts.

### Alternative B: Stop at the tag ruleset

- **Pros:** No IAM change, and it is available as soon as a repository is public.
- **Cons:** The tag and the deploy are still one act.
- **Rejected as the end state, kept as the first step** (decision 1).

### Alternative C: Approve through a separate manual workflow

- **Description:** The tag builds and tests, and a second `workflow_dispatch` deploys.
- **Cons:** Anyone with write access can dispatch, unless the dispatch also runs in a protected
  environment. There is no record of who approved.
- **Rejected because:** It needs the environment anyway, plus a second workflow.

### Alternative D: Keep the ref in the OIDC subject with a custom subject template

- **Description:** Customize the repository's subject claim so that the environment is added without
  replacing the ref.
- **Cons:** These repositories' subjects would differ from ADR-006's, and every trust policy would depend
  on a repository setting that no test sees.
- **Rejected because:** Moving the trust in three deploys is simpler to read and to audit.

### Alternative E: Pay for GitHub Team and apply both gates while the repositories are private

- **Cons:** A cost per user per month, for gates the public repositories get for free.
- **Rejected because:** The repositories go public (BDR-006).

## Risk Assessment — ITsec

- **The migration window.** While a role trusts both subjects, a run in the `production` environment can
  assume it. The order of decision 3 closes that window: the environment, with its reviewer and its
  tag-only policy, and the tag ruleset exist before the trust widens. So a run that presents the new
  subject has passed both of the owner's gates.
- **One person approves their own release.** This is a deliberate second step, not four eyes. It guards
  against mistakes, such as a tag on the wrong commit or an unexpected `cdk diff`, more than against a
  stolen account. The `actor_id` condition and SSO for local deploys stay.
- **Local deploys bypass GitHub.** `make deploy-prod` from a workstation needs the owner's production SSO
  session and is unchanged. It remains the path for destructive changes, which CI refuses.

## Consequences

### Positive

- A production release needs two deliberate acts by the owner, and GitHub records the approval of each
  deploy.
- The three CDK repositories trust the environment subject, as ADR-006 decided for the web, so all four
  repositories release the same way.
- The risk of a release without a second step is mitigated once every repository has both gates.

### Negative

- Every production release waits for a click; if the owner is unavailable, nothing reaches production
  from CI.
- The trust migration touches production IAM three times per CDK repository. A mistake blocks production
  releases until the trust is restored, as the rollback plan describes.
- The rule that workflows never declare an environment, enforced by a hook in each CDK repository, is
  relaxed for the production deploy.

### Constraints Introduced

- In a repository that deploys to production, only the repository's admins create, move or delete `v*`
  tags.
- Every production deploy from CI runs in the GitHub environment `production`, which requires the owner's
  approval and accepts only `v*.*.*` tags.
- Once its migration ends, a production deploy role trusts the subject `…:environment:production`, and
  the owner's `actor_id` where it already does; never a branch or tag ref.
- The tag ruleset and the environment exist before a role trusts the environment subject.

## Impact

- **`cdk-platform-infra`, `cdk-modulith-core`, `cdk-bff-subscriptions`:** a ruleset; an environment; two
  deploys of the production access stack by the owner; one pull request to the deploy workflow, the
  pre-commit hook and the access stack's tests.
- **`web-subscriptions`:** a ruleset and the environment's reviewer and policy. No code change.
- **This repository:** once applied, the risk is marked mitigated, and
  [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md) describes the
  approval.

## Rollback Plan

- **A failed trust migration:** deploy the access stack again with the ref subject and revert the
  workflow's `environment:`.
- **An unavailable approver:** remove the environment's reviewer, or deploy from a workstation.
- **The ruleset:** delete it. It has no effect on AWS.

## Open items before acceptance

1. **Authors**, as ADR-015 requires.
2. **Role ARNs: resolved by the owner on 2026-12-13.** The CDK repositories keep their role ARN written
   in the workflow (for example
   `${AVILA_REPOS_ROOT}/cdk-platform-infra/.github/workflows/deploy-prod.yml`), as their workflow rules
   require. They do not move it to the environment's `AWS_DEPLOY_ROLE_ARN` variable, as the web does
   (ADR-006 decision 4).

## Next Steps

All four decisions are applied. Read back on 2026-12-13 from the code on each `main`, the GitHub API and
IAM in production:

- **Decisions 1 and 4**, since 2026-12-06: the `release-tags` ruleset in the four code repositories, and
  `web-subscriptions`'s environment with the owner as reviewer and `v*.*.*` tags only.
- **Decisions 2 and 3**, in the three CDK repositories on 2026-12-07 (AVL-56), in the order decision 3
  sets:
  - each deploy job runs in `production` (`cdk-platform-infra#27`, `cdk-modulith-core#30`,
    `cdk-bff-subscriptions#38`);
  - one release per repository was approved by the owner and deployed;
  - then the production roles dropped the ref subject (`cdk-platform-infra#30`, `cdk-modulith-core#32`,
    `cdk-bff-subscriptions#42`). IAM shows each trusting only `…:environment:production` and the owner's
    `actor_id`.
- **Left before acceptance:** open item 1, the authors.

## References

- [ADR-005](ADR-005-prod-releases-via-deploy-prod-branch.md): the release pipeline this record keeps,
  except its gate.
- [ADR-006](ADR-006-github-actions-oidc-to-aws.md): OIDC roles and the environment subject.
- [BDR-006](../business-decisions/BDR-006-public-repositories-one-organization-per-product.md): the
  repositories go public.
- [`risks/prod-release-gate-is-the-tag-ruleset.md`](../risks/prod-release-gate-is-the-tag-ruleset.md): the
  risk this record mitigates.
- GitHub documentation:
  [rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)
  and
  [deployment environments](https://docs.github.com/en/actions/managing-workflow-runs-and-deployments/managing-deployments/managing-environments-for-deployment).
