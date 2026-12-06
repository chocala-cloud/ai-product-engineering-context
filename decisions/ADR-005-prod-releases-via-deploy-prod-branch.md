---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-12-06
status: superseded-by:ADR-022
authors: []
tags:
  [
    release,
    deployment,
    github-actions,
    amplify,
    deploy-prod,
    tags,
    rulesets,
    ci-cd,
  ]
related_docs:
  [
    decisions/ADR-001-separate-aws-accounts-per-environment.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
    decisions/ADR-006-github-actions-oidc-to-aws.md,
    infrastructure/ci-cd-github-actions.md,
    infrastructure/frontend-hosting-amplify.md,
    repos/web-subscriptions/CONTEXT.md,
    risks/deploy-prod-branch-unprotected.md,
    risks/prod-release-gate-is-the-tag-ruleset.md,
    risks/aws-pipeline-never-executed.md,
  ]
---

# ADR-005: Dev auto-builds `main`; production releases from a dedicated `deploy-prod` branch, driven by a `v*` tag — no approval step and no tag ruleset

**Status:** Superseded by [ADR-022](ADR-022-production-releases-approved-by-the-owner.md)
**Date:** 2026-09-24
**Authors:** _to be named before acceptance_
**Supersedes:** —

> Superseded on 2026-12-06 by [ADR-022](ADR-022-production-releases-approved-by-the-owner.md): only the
> owner creates release tags and approves each production deploy. The pipeline below stands; its gate
> section no longer does.
>
> AI-drafted on 2026-09-24 from the `web-subscriptions` code and the rationale its author recorded in the
> repository's local learning notes (git-ignored); updated 2026-09-27 for the tag-only gate (commit
> `f723a44`) after the first releases. A named human must own this record — verify every claim and fill
> **Authors** — before it is accepted (ADR-015).
>
> **Updated on 2026-10-12** from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`): the environment slug in names, the Amplify alpha L2 rebuild without the `/api/*` proxy, the moved tests and the release gates GitHub Free allows. AI-drafted; verify before relying on it (ADR-015).

## Overview

The **dev** environment tracks `main`: Amplify rebuilds both frontends on every merge, and the dev stack
redeploys when infrastructure files change. **Production** never follows `main`. A release is a `vX.Y.Z`
tag (or a manual run from `main`) that re-runs the full CI, moves a dedicated `deploy-prod` branch to the
tagged commit, deploys the prod stack and then asks Amplify to build that branch. **There is no approval
step**: GitHub's required reviewers on an environment need GitHub Enterprise for a private repository, so
the release decision is the tag itself — and since rulesets also need a paid plan (GitHub Pro or Team) for
a private repository, anyone with write access can create one. The branch
exists because an Amplify release job can only build the latest commit of a branch, never an arbitrary
commit.

## Motivation / Context

Dev should be effortless and prod should be deliberate — the same code, two cadences. Amplify's
auto-build gives the first for free. For the second, the constraint that shapes everything is Amplify's
API: a `RELEASE` job builds "the latest change from the specified branch"; it cannot be pointed at a
commit. If prod tracked `main`, releasing tag `v1.0.0` could build commits merged after the tag.

The original draft placed a human approval on the `production` environment. Configuring it showed that
**required reviewers are an Enterprise feature for private repositories**; the author replaced the gate
with a tag ruleset and documented it (commit `f723a44`); on 2026-10-12 (commit `feab636`) the author
recorded that the ruleset cannot exist either — the organisation is on GitHub Free and the API answers
"Upgrade to GitHub Pro or make this repository public" — so the gates are write access and the
`production` environment's branch and tag policy. All three workflows have since run against
AWS: dev deploys on every merge, and `v0.1.0` and `v0.1.1` released production — CloudTrail on
2026-09-27 shows the two prod change sets executed from GitHub runners and the four `StartJob` calls
under the prod deploy role's `GitHubActions` session
([`risks/aws-pipeline-never-executed.md`](../risks/aws-pipeline-never-executed.md), mitigated).

## Decision

### Dev

- Amplify apps in the dev account track `main` with **auto-build on**; a merge to `main` rebuilds and
  publishes both frontends (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts`,
  `amplify.branch`).
- `${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/deploy-dev.yml` (`infra-dev.yml` in the base
  commit) runs `cdk diff` on pull requests that touch infrastructure files and posts it to the job
  summary; on merge to `main` it runs `cdk deploy 'ChocalaWeb*-dev'`. Both use the GitHub environment
  `development`.
- `${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/ci.yml` runs on every pull request and push to
  `main`: Biome lint and format, type check, unit tests with an 80 % coverage gate, build, Storybook build,
  `cdk synth`, Playwright end-to-end tests, and an advisory dependency audit.

### Production

`${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/deploy-prod.yml`, triggered by a `v*.*.*` tag or a
manual dispatch from `main` (optionally one app only):

1. **Verify** — calls `ci.yml` as a reusable workflow; nothing deploys unless the whole CI passes again.
2. **Deploy job in the `production` environment** — the environment restricts deployments to `v*.*.*`
   tags and the `main` branch and holds the prod role ARN; it has **no required reviewers**. Nobody is
   asked between the tag and the deploy.
3. **Move `deploy-prod`** — the workflow force-pushes the tagged commit to `refs/heads/deploy-prod`, the
   branch the prod Amplify apps track (auto-build **off**).
4. **Deploy infrastructure** — `cdk deploy 'ChocalaWeb*-production'` with OIDC credentials for the prod account
   ([ADR-006](ADR-006-github-actions-oidc-to-aws.md)); a no-op when nothing changed.
5. **Release the frontends** — for each app, read its Amplify app ID from SSM
   (`/avila-labs/production/web-subscriptions/chocala-web-<app>-production/amplify-app-id`) and start a `RELEASE` job on `deploy-prod`; poll every
   20 s until every job reaches `SUCCEED`, failing the workflow on `FAILED` or `CANCELLED`.

The branch is named `deploy-prod`, not `deploy/prod`, because the branch name is the subdomain of the
default Amplify URL and a `/` is not valid there.

### The gate: who can tag

Pushing a `v*` tag **is** the release decision, and **anyone with write access can push one**: on GitHub
Free a private repository can have neither rulesets nor branch protection. The only gates are who holds
write access and the `production` environment's deployment policy (tags `v*.*.*`, branch `main` for manual
runs). A `release-tags` ruleset (tags `v*`, restrict creations, updates and deletions, bypass for
repository admins) is kept on record for a plan upgrade. The trade-off — no second person in the loop,
no restriction on who tags — is recorded and accepted in
[`risks/prod-release-gate-is-the-tag-ruleset.md`](../risks/prod-release-gate-is-the-tag-ruleset.md).
Because the workflow shows no `cdk diff` before deploying, the person tagging runs
`pnpm --filter @repo/infra diff:prod --profile avila-labs-prod` first.

### Protection of `deploy-prod`

`deploy-prod` is moved only by the workflow — **by convention, not by a ruleset**. On 2026-09-27 the
author accepted leaving the branch without a GitHub ruleset: a stray push publishes nothing on its own
(prod auto-build is off), a `RELEASE` job needs prod AWS credentials, and the next tagged release
force-pushes the branch back to a verified commit
([`risks/deploy-prod-branch-unprotected.md`](../risks/deploy-prod-branch-unprotected.md)). `main` is not
protected either — branch protection needs the same paid plan; on an upgrade it should require the four
blocking CI checks (`Lint, format & types`, `Unit tests & coverage`, `Build`, `E2E (Playwright)`).

## Alternatives Considered

### Alternative A: Production tracks `main` too

- **Description:** Both environments auto-build from `main`; a merge is a release.
- **Pros:** No tags, no branch juggling, no release workflow.
- **Cons:** Every merge reaches users; a tag-based release could build commits newer than the tag; no
  deliberate release point.
- **Rejected because:** The Amplify `RELEASE` semantics make "deploy this commit" impossible on a shared
  branch, and prod needs a deliberate act — the tag.

### Alternative B: Manual releases from the Amplify console

- **Description:** An operator starts the build in the console when ready.
- **Pros:** Nothing to automate.
- **Cons:** Unrepeatable, unaudited, not tied to a verified commit or a passing CI; infrastructure and
  frontends released separately by hand.
- **Rejected because:** It defeats the "everything as code, reviewable in pull requests" intent recorded in
  the notes.

### Alternative C: A separate production repository or long-lived release branch maintained by hand

- **Description:** Cherry-pick or merge releases into a `release` branch or a second repository that
  Amplify tracks.
- **Pros:** Familiar to some teams.
- **Cons:** Two histories to reconcile; the branch is only correct if humans keep it so.
- **Rejected because:** `deploy-prod` achieves the same tracking target with the workflow as its only
  writer, from a single history. (_Not recorded_ in the notes as an evaluated option; inferred from the
  chosen mechanism.)

## Consequences

### Positive

- Dev is always the latest `main`; prod is always a deliberately tagged, fully re-verified commit.
- One tag releases infrastructure and both frontends consistently.
- Releasing a specific app alone is possible through the manual dispatch input.
- The release history is the tag history.

### Negative

- No second person between the tag and production, and no restriction on who tags beyond write access
  ([`risks/prod-release-gate-is-the-tag-ruleset.md`](../risks/prod-release-gate-is-the-tag-ruleset.md)).
- Relies on GitHub settings (the environment's deployment rules, the write-access list) that live outside
  the repository and cannot be verified by its tests; no ruleset or branch protection exists on the
  current plan (accepted).
- The force-push to `deploy-prod` needs `contents: write` on the deploy job.
- Rolling back is "release an older tag", which rebuilds; there is no instant switch.
- A prod `cdk diff` is not shown by the workflow before deploying; it is run locally by hand.

### Constraints Introduced

- Nothing but `deploy-prod.yml` writes to the `deploy-prod` branch; humans never push to it.
- Every production release re-runs the complete CI; no path skips it.
- The prod stack is deployed only by a job running in the `production` GitHub environment, from a `v*.*.*`
  tag or a manual run from `main`.
- A `v*` tag is never pushed as a test or a placeholder; creating one is releasing.
- Write access to the repository is kept to the people who may release production; the `production`
  environment keeps its deployment policy to `v*.*.*` tags and `main`.
- Prod Amplify apps keep auto-build **off**; dev apps keep it **on**.
- Release identifiers are `vX.Y.Z` tags on `main`.

## Rollback Plan

Release the previous tag (tag-triggered or manual dispatch); the workflow moves `deploy-prod` back and
rebuilds. Infrastructure rollback is the same `cdk deploy` of the older commit.

## Next Steps

- On a move to GitHub Pro or Team: add the `release-tags` ruleset and the `main` branch protection (see
  [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md)), and reconsider
  a `deploy-prod` ruleset.
- Add required reviewers on `production` if the organisation moves to Enterprise or the repository
  becomes public.
- Add a prod `cdk diff` step to the workflow, visible before the deploy step runs.

## References

- [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md) — the workflows, environments and roles in detail.
- [`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md) — the Amplify apps and branches this releases to.
- AWS Amplify API reference, `StartJob` — the "latest change from the specified branch" semantics.
- GitHub Docs — _Managing environments for deployment_ (required reviewers: availability per plan), _Reusing workflows_, _About rulesets_.
