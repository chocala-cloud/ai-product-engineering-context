---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-12-06
status: proposed
authors: []
tags: [github-actions, oidc, iam, aws, credentials, security, ci-cd, sso]
related_docs:
  [
    decisions/ADR-001-separate-aws-accounts-per-environment.md,
    decisions/ADR-005-prod-releases-via-deploy-prod-branch.md,
    infrastructure/ci-cd-github-actions.md,
    infrastructure/aws-accounts-and-environments.md,
    repos/cdk-platform-infra/CONTEXT.md,
    risks/prod-deploy-role-wildcard-permissions.md,
    risks/prod-release-gate-is-the-tag-ruleset.md,
    risks/aws-pipeline-never-executed.md,
  ]
---

# ADR-006: GitHub Actions authenticates to AWS through OIDC-federated roles; no long-lived credentials anywhere

**Status:** Proposed
**Date:** 2026-09-24
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-24 from the `web-subscriptions` code and the rationale its author recorded in the
> repository's local learning notes (git-ignored). A named human must own this record — verify every claim
> and fill **Authors** — before it is accepted (ADR-015).
>
> **Updated on 2026-10-12** from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`): the environment slug in names, the Amplify alpha L2 rebuild without the `/api/*` proxy, the moved tests and the release gates GitHub Free allows. AI-drafted; verify before relying on it (ADR-015).

## Overview

No AWS access key exists in GitHub, in the repositories or on developer machines. **GitHub Actions**
obtains short-lived credentials by presenting its OIDC token to AWS STS and assuming a **deploy role** that
trusts only this repository and a specific GitHub environment; **humans** obtain theirs through IAM
Identity Center (SSO). The deploy role holds almost no permissions of its own — it passes control to the
roles CDK's bootstrap created.

## Motivation / Context

The workflows in `${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/deploy-dev.yml` and
`${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/deploy-prod.yml` run `cdk deploy` and, in prod,
start Amplify release jobs — they need AWS credentials for the right account. The traditional answer, an
IAM user with access keys stored as GitHub secrets, leaves permanent credentials that stay valid until
someone rotates them after a leak.

The roles and trust policies this ADR describes are prerequisites created **outside** the code — in each
AWS account, by hand. As of 2026-09-27 both exist for `web-subscriptions` and both workflows have assumed
them — verified on 2026-09-27 from IAM (both roles, their trust policies and inline policies) and
CloudTrail (the dev change sets executed from GitHub runners; the two prod releases' `StartJob` calls
under the prod role's `GitHubActions` session;
[`risks/aws-pipeline-never-executed.md`](../risks/aws-pipeline-never-executed.md), mitigated).
`cdk-platform-infra` has no deploy role yet: its stacks are deployed locally through SSO.

## Decision

1. **An OIDC identity provider for `token.actions.githubusercontent.com`** (audience `sts.amazonaws.com`)
   exists in each AWS account.
2. **One deploy role per account and repository**, whose trust policy allows
   `sts:AssumeRoleWithWebIdentity` only when the token's subject identifies **this repository and one
   GitHub environment**, matched with `StringEquals`. The `chocala-cloud` organisation has **immutable
   IDs enabled in the `sub` claim**, so the subject is not the plain `repo:<org>/<repo>:…` form but
   `repo:chocala-cloud@<org id>/web-subscriptions@<repo id>:environment:development` for the dev account
   and `…:environment:production` for the prod account — the IDs are recorded in
   `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`. The roles are named
   `GitHubAvilaLabsDev_WebSubscriptions_Deploy` and `GitHubAvilaLabsProd_WebSubscriptions_Deploy`. The
   subject condition is the critical control: a
   workflow copied to another repository, or run outside the environment, presents a different subject
   and is refused.
3. **Minimal role permissions.** CDK deploys by assuming the roles its bootstrap created, so the deploy role
   needs only `sts:AssumeRole` on the account's `cdk-hnb659fds-*` roles. The prod role additionally needs
   `amplify:StartJob`, `amplify:GetJob` and `ssm:GetParameter` for the release step
   ([ADR-005](ADR-005-prod-releases-via-deploy-prod-branch.md)). As read from IAM on 2026-09-27, each
   role has one inline policy (`cdk-deploy`) and no managed policy; the prod role's Amplify actions are
   scoped to `arn:aws:amplify:eu-west-1:<account>:apps/*/branches/deploy-prod` (and its jobs) and its SSM read to
   `parameter/avila-labs/prod/web/*` — narrower than the `Resource: *` the original design recorded; only
   the app-ID segment is a wildcard. Under the SSM naming scheme of 2026-10-08 the app IDs move to
   `/avila-labs/production/web-subscriptions/chocala-web-<app>-production/amplify-app-id`, so this resource must become
   `parameter/avila-labs/production/web-subscriptions/*` before the renamed parameters replace the old ones, or
   the release workflow loses its read
   ([`risks/prod-deploy-role-wildcard-permissions.md`](../risks/prod-deploy-role-wildcard-permissions.md)).
4. **Workflows request the token and assume the role** with `aws-actions/configure-aws-credentials`, using
   `permissions: id-token: write` and the two variables each GitHub environment defines: `AWS_REGION` and
   `AWS_DEPLOY_ROLE_ARN`. The same workflow file therefore targets the dev or prod account depending only on
   the environment it declares.
5. **Humans use IAM Identity Center.** Local access is through the SSO profiles `avila-labs-dev` and
   `avila-labs-prod` ([ADR-001](ADR-001-separate-aws-accounts-per-environment.md)); no `~/.aws/credentials`
   with static keys.
6. **The only stored credential is not an AWS one:** the GitHub personal access token Amplify needs to
   connect to the repository, kept in Secrets Manager and referenced dynamically
   ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)).

## Alternatives Considered

### Alternative A: IAM user access keys stored as GitHub secrets

- **Description:** Create an IAM user per account, generate access keys, store them as repository secrets.
- **Pros:** Simplest to set up; works with any CI.
- **Cons:** Permanent credentials; a leak grants access until rotation; rotation is manual; the same keys
  serve every branch and environment of the repository.
- **Rejected because:** OIDC removes the stored secret entirely and scopes trust to repository and
  environment — the notes cite the official GitHub and AWS guidance for this.

### Alternative B: One shared deploy role for every repository of the organisation

- **Description:** A single role per account trusted by any repository under `chocala-cloud`.
- **Pros:** One role to create and audit.
- **Cons:** Any repository — or any fork granted the organisation's OIDC subject pattern — could deploy
  any stack; the environment-based deployment rules lose their teeth because the subject no longer
  encodes the environment.
- **Rejected because:** _not recorded_ as an evaluated option in the notes; it contradicts the per-repo,
  per-environment subject condition the decision relies on.

## Risk Assessment — ITsec

- **Information impacted:** deployment credentials for both AWS accounts; through them, every resource
  those roles can reach.
- **Trust principles at risk:** Security and Confidentiality (credential theft or misuse), Availability
  (a hostile deploy).
- **Risk rating:** LOW (observed on 2026-09-27: the prod role's Amplify grant is scoped to the
  `deploy-prod` branch, with only the app-ID segment left as a wildcard). Tokens are
  short-lived and minted per job; trust is scoped to repository and environment; the prod path is
  reachable only from a `v*` tag. Since 2026-12-06 only the owner can create one, and the deploy waits
  for the owner's approval in the `production` environment
  ([ADR-022](ADR-022-production-releases-approved-by-the-owner.md),
  [`risks/prod-release-gate-is-the-tag-ruleset.md`](../risks/prod-release-gate-is-the-tag-ruleset.md)).
- **Mitigation:** subject condition on repo **and** environment; least-privilege role (pass-through to CDK
  roles); optionally pin the prod role's Amplify grant to the two app IDs; since the repositories went public,
  the `main` and `release-tags` rulesets make sure only reviewed code reaches the environments.

## Consequences

### Positive

- No secret to leak, rotate or audit for AWS access from CI.
- The identity that deploys is verifiable: this repository, this environment, this workflow run.
- Adding a repository means adding a role with its own subject, not sharing a key.

### Negative

- Two pieces of per-account setup — provider and role — that are outside the code and must be reproduced
  in every account by hand or by a future platform stack.
- The prod role's Amplify grant names the branch but not the app IDs; a second Amplify app in the prod
  account would fall under it until the policy is pinned.
- A misconfigured subject fails with an STS error that is easy to misread as a missing permission.

### Constraints Introduced

- No AWS access keys in any repository, CI secret store or developer machine; CI uses OIDC, humans use
  SSO.
- Every deploy role's trust policy conditions the OIDC subject on **both** the repository and the GitHub
  environment, in the organisation's immutable-ID form with `StringEquals`; a wildcard subject is not
  accepted.
- Every new repository that deploys to AWS gets its own deploy role per account, with `sts:AssumeRole` on
  the `cdk-hnb659fds-*` bootstrap roles as its baseline permission.
- Workflows obtain `AWS_REGION` and `AWS_DEPLOY_ROLE_ARN` from the GitHub environment they declare, never
  from hard-coded values or repository-wide secrets.

## Next Steps

- Define the OIDC provider and the deploy roles as code in `cdk-platform-infra` — the author's spec plans
  a `GithubAccess-<env-slug>` stack, deployed locally and outside the `Platform*-<env-slug>` selection so that a bad
  deploy cannot lock CI out — and add a role for `cdk-platform-infra` itself so its deploys leave the
  workstation.
- Optionally pin the prod role's Amplify grant to the two concrete app IDs (published to SSM by the
  stack); mandatory before any other Amplify app lands in the prod account.

## References

- [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md) — workflows, environments and the role setup.
- [`infrastructure/aws-accounts-and-environments.md`](../infrastructure/aws-accounts-and-environments.md) — the accounts these roles live in.
- GitHub Docs — _Configuring OpenID Connect in Amazon Web Services_, _About security hardening with OpenID Connect_; AWS IAM — _Creating OpenID Connect identity providers_; `aws-actions/configure-aws-credentials`.
