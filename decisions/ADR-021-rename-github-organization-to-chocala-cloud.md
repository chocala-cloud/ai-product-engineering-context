---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-12-01
status: proposed
authors: []
tags:
  [
    github,
    github-organization,
    rename,
    chocala-cloud,
    oidc,
    iam,
    trust-policy,
    amplify,
    ci-cd,
  ]
related_docs:
  [
    business-decisions/BDR-006-public-repositories-one-organization-per-product.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
    decisions/ADR-006-github-actions-oidc-to-aws.md,
    infrastructure/ci-cd-github-actions.md,
    repos.md,
  ]
---

# ADR-021: Rename the GitHub organization `avila-labs-dev` to `chocala-cloud` without breaking a deploy: every deploy role trusts both names during the switch, and nothing in AWS is renamed

**Status:** Proposed
**Date:** 2026-12-01
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-12-01 from the owner's decision and from the code of the four Chocala repositories
> on that day. A named human must own this record, verify every claim and fill **Authors** before it is
> accepted (ADR-015). Two claims about GitHub's behaviour come from GitHub's documentation and were not
> tested here: the redirects after a rename, and the release of the old name. They are marked where
> they appear.

## Overview

[BDR-006](../business-decisions/BDR-006-public-repositories-one-organization-per-product.md) gives
Chocala's GitHub organization the product's name, `chocala-cloud`. The rename itself is one setting in
GitHub. What breaks is the trust every deploy role places in GitHub: each trust policy matches a token
subject that contains the organization's name. This ADR fixes the order that keeps deploys working:

1. Every deploy role first trusts the subject under both names.
2. The organization is renamed.
3. The repository reference the Amplify apps use is updated.
4. The old name is removed from every trust policy.

Nothing in AWS is renamed.

## Motivation / Context

The organization has **immutable IDs enabled in the OIDC `sub` claim**
([ADR-006](ADR-006-github-actions-oidc-to-aws.md)). A workflow's token subject therefore carries the
organization's name and ID and the repository's name and ID, followed by the ref or the environment.
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md` records the example
`repo:avila-labs-dev@328672814/web-subscriptions@1385478655:environment:development`. A rename keeps both
IDs and changes the name. Every trust policy compares the whole subject, so after a bare rename every
deploy role refuses every workflow.

What depends on the organization's name, checked in the code on 2026-12-01:

- **The CDK-managed deploy roles of three repositories.**
  - `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/github_access_stack.py`
  - `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/github_access_stack.py`
  - `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/github_access_stack.py`

  Each builds its subject from the organization's name and ID and its own repository's name and ID.
  Each repository's test of that stack asserts the same subject.

- **The hand-made deploy roles of `web-subscriptions`.** `GitHubAvilaLabsDev_WebSubscriptions_Deploy`
  and `GitHubAvilaLabsProd_WebSubscriptions_Deploy` were created by hand in each account
  ([ADR-006](ADR-006-github-actions-oidc-to-aws.md)), so their trust policies are edited by hand too.
- **The Amplify apps' repository.**
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` names the repository owner
  that the Amplify apps connect to ([ADR-004](ADR-004-host-frontends-on-amplify-hosting.md)), and the web
  stack's test asserts the resulting repository URL.
- **This context repository.** It has links to `github.com/avila-labs-dev/…`, the canonical remotes in
  `AGENTS.md`, and the `@avila-labs-dev/platform` owner in `CODEOWNERS`. That team does not exist: the
  organization had no teams on 2026-12-01.

What does **not** depend on it, although some of it carries the same words:

- **The AWS SSO profile `avila-labs-dev`.** The `AWS_PROFILE` in each repository's `.envrc` and the
  `DEV_PROFILE` in its `Makefile` name the AWS profile, not the GitHub organization.
- **The SSM Parameter Store and Secrets Manager names under `avila-labs/`**
  ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)).
- **The deploy roles' own names.**
- **The GitHub Apps installed on the organization** (AWS Amplify and Claude). They are bound to the
  organization, not to its name.

According to GitHub's documentation (not tested here), GitHub redirects the old organization's URLs
after a rename, but only until someone else takes the old name, which becomes free to claim at once.

## Decision

The rename runs in this order. Each step is done and checked before the next.

1. **Trust both names.** Every deploy role's trust policy accepts the subject under the old name and
   under `chocala-cloud`. Both are written out in full with the same organization ID and repository ID,
   as a list of exact values: no wildcard, and the IDs are never dropped.
   - **The three CDK repositories deploy a temporary local change that is never committed.**
     - **Why it can be local:** the access stacks are never deployed by a pipeline. Each repository
       deploys its own from a workstation through SSO, with its `deploy-github-stack-dev` and
       `deploy-github-stack-prod` Make targets (for example
       `${AVILA_REPOS_ROOT}/cdk-platform-infra/Makefile`). The deploy pipelines select only the
       `Platform*`, `BffSubscriptions*` and `ModulithCore*` stacks, so they never redeploy an access
       stack and never undo this change.
     - **What is deployed:** an uncommitted edit of `github_access_stack.py` that lists both subjects.
       The repositories record only the final state, in step 4.
     - **The one condition:** until step 4 is deployed, nobody deploys an access stack from `main`.
       `main` still trusts only the old name, so that deploy would remove the new one.
   - The two roles of `web-subscriptions` are edited by hand in IAM.
2. **Rename the organization** to `chocala-cloud` in GitHub's organization settings.
3. **Point the Amplify apps at the new owner.** `web-subscriptions` changes the repository owner in its
   environment configuration and its test, and deploys. A dev build and one deploy per repository
   confirm that every pipeline works under the new name.
4. **Drop the old name.** Every trust policy goes back to the single subject under `chocala-cloud`.
   - **CDK repositories:** one pull request each changes the subject straight from the old name to the
     new one, together with its test. It is merged and then deployed with the same Make targets.
   - **`web-subscriptions`:** its two roles are edited by hand again.
5. **Update the references.**
   - This context repository: `AGENTS.md`, the links, `CODEOWNERS`, and the subject example in
     [ADR-006](ADR-006-github-actions-oidc-to-aws.md), which is still `proposed` and editable in place.
   - Every local clone's remote.
   - The tracker's issue URLs.
6. **Move the other product out, last.** `avila-server-ai-agents` stays private through the rename, so
   it moves with the organization and nobody outside sees it. At the end it is transferred to its own
   organization (BDR-006). It has no workflows and no secrets, so a transfer is enough. Its project
   board, project 8, does not move with the repository and is recreated in the new organization.

**AWS keeps its names.** No account, SSO profile, role, SSM parameter or secret is renamed for this
(BDR-006 point 4).

## Alternatives Considered

### Alternative A: Create `chocala-cloud` as a new organization and transfer the repositories into it

- **Description:** Leave `avila-labs-dev` as it is and move Chocala's repositories one by one into a new
  organization.
- **Pros:** `avila-labs-dev` would stay, under its own name, for whatever else lives there.
- **Cons:**
  - The organization ID changes too, so every trust policy changes anyway.
  - The organization's project board, its settings and its installed apps stay behind and must be
    rebuilt.
  - Five repositories move instead of one: renaming moves the five Chocala repositories, and only
    `avila-server-ai-agents` has to leave. Rejected.

### Alternative B: Rename first and fix the trust policies afterwards

- **Description:** Rename, then change each trust policy.
- **Pros:** Fewer steps.
- **Cons:** Every pipeline fails from the rename until its role is fixed, and the fix can only be
  deployed from a workstation, one stack per repository and account. Rejected.

### Alternative C: Match the organization's name with a wildcard and keep only the IDs exact

- **Description:** A `StringLike` subject with a wildcard in place of the organization's name, the IDs
  still pinned.
- **Pros:** Survives any future rename without a change.
- **Cons:** The policy becomes harder to read and to review, for a change that happens once. Listing both
  exact subjects for the length of the switch keeps every policy exact. Rejected.

### Alternative D: Rename the AWS side to Chocala at the same time

- **Description:** Rename the SSM and Secrets Manager names, roles and profiles from "avila" to "chocala".
- **Pros:** One name everywhere.
- **Cons:**
  - The SSM names are a contract between four repositories
    ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)), and the secrets would have to
    be recreated.
  - No customer sees any of these names.
  - BDR-006 keeps Avila Labs as the operator's name. Rejected.

## Risk Assessment — ITsec

- **Information impacted:** the trust that lets GitHub Actions deploy to the dev and prod AWS accounts.
- **Trust principles at risk:** Security (who may assume a deploy role) and Availability (deploys
  failing).
- **Risk rating:** LOW.
- **Mitigation:**
  - **Old subject:** while it is still trusted, it pins organization ID `328672814`. An organization that
    later claims the name `avila-labs-dev` has a different ID, so its tokens never match.
  - **Leftover URLs:** the remaining exposure is a reference to the old URL left in place after the
    rename, such as the Amplify apps' repository. A new owner of the old name could serve its own
    repository at that URL. Step 3 removes that exposure right after the rename. Claiming the old name
    afterwards is an open item below.
  - **Uncommitted trust:** between steps 1 and 4, three access stacks run a trust policy that `main`
    does not hold, and nobody reviewed it in a pull request. The window lasts the day of the rename. Run
    `cdk diff` before each deploy to show that only the trust policy changes, and deploy no access stack
    from `main` in between.

## Consequences

### Positive

- No pipeline stops at any point of the rename.
- The trust policies stay exact, pinned to IDs, before, during and after the switch.

### Negative

- **Coordinated change:** one change spans four repositories and two hand-edited roles, plus a
  documentation sweep here.
- **Two rounds of trust changes:** each deploy role is deployed twice, once to add the new subject and
  once to remove the old. Only the second round goes through a pull request.

### Constraints Introduced

- A deploy role's trust policy always pins the organization ID and the repository ID. A name change is
  handled by listing both exact subjects for the switch, never by a wildcard or by dropping the IDs.
- After step 5, no repository, deploy configuration or document references `github.com/avila-labs-dev`,
  and no trust policy still accepts the old name.
- Renaming the GitHub organization renames nothing in AWS.

## Impact

- **`cdk-platform-infra`, `cdk-bff-subscriptions`, `cdk-modulith-core`:** a local, uncommitted deploy of
  the trust policy, then one pull request that moves the subject and its test to the new name.
- **`web-subscriptions`:** the Amplify apps' repository owner and its test, and two IAM roles edited by
  hand.
- **This repository:** a sweep of references once the rename is done.
- **Organization:** `avila-server-ai-agents` leaves the organization last, after the rename.

## Rollback Plan

Until step 4, every role trusts both names. Renaming the organization back to `avila-labs-dev` restores
the previous state, as long as nobody has claimed that name in the meantime. After step 4, rolling back
means adding the old subject again.

## Open items before acceptance

1. **Claim the old name.** Whether to create an empty organization named `avila-labs-dev` once step 5 is
   done, so nobody else can take it. That ends GitHub's redirects, which no longer matter once every
   reference is updated.
2. **The Amplify build between steps 2 and 3.** Whether an Amplify build started in that window still
   reaches the repository through GitHub's redirect is untested. The worst case is one failed build.

## Next Steps

Once this ADR and BDR-006 are merged, AVL-50 gets one issue in each code repository (steps 3 and 4).
Step 1 is a local deploy and needs no issue. A backfill here follows (step 5).

## References

- [BDR-006](../business-decisions/BDR-006-public-repositories-one-organization-per-product.md): why the
  organization is renamed and AWS is not.
- [ADR-006](ADR-006-github-actions-oidc-to-aws.md): the deploy roles and the immutable-ID subject.
- [ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md): the SSM naming that stays.
- [ADR-004](ADR-004-host-frontends-on-amplify-hosting.md): the Amplify apps connected to the repository.
