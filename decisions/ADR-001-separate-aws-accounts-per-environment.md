---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-10-12
status: proposed
authors: []
tags: [aws, accounts, environments, dev, prod, cdk, isolation, sso]
related_docs:
  [
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-006-github-actions-oidc-to-aws.md,
    decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md,
    infrastructure/aws-accounts-and-environments.md,
    architecture/system-landscape.md,
    repos/web-subscriptions/CONTEXT.md,
    repos/web-subscriptions/patterns/cdk-web-stack.md,
    repos/cdk-platform-infra/CONTEXT.md,
    repos/cdk-platform-infra/patterns/platform-stack.md,
    risks/aws-pipeline-never-executed.md,
    methodology/ADR-012-decision-records-architecture-and-business.md,
  ]
---

# ADR-001: Isolate dev and prod in separate AWS accounts, one CDK stack per account

**Status:** Proposed
**Date:** 2026-09-24
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-24 from the `web-subscriptions` code and the rationale its author recorded in the
> repository's local learning notes (git-ignored). A named human must own this record — verify every claim
> and fill **Authors** — before it is accepted (ADR-015).
>
> **Updated on 2026-10-12** from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`) and `cdk-platform-infra` AVL-2 (merged) and AVL-3 (branch `feat/AVL-3-cognito-setup`, unmerged, declared the standard by the author): the environment slug `development` / `production` in stack, parameter and secret names, the Amplify alpha L2 rebuild without the `/api/*` proxy, and the moved tests. AI-drafted; verify before relying on it (ADR-015).

## Overview

The platform runs two environments, **dev** and **prod**, and each one is a **separate AWS account**. The
same CDK code is deployed to both; the only thing that differs is configuration. This is the decision that
every other infrastructure decision assumes: where a resource lives, who may touch it, and how a mistake in
one environment is kept away from the other.

## Motivation / Context

`web-subscriptions` needs a place where the two Next.js frontends run and can be exercised freely (dev,
updated on every merge) and a place users depend on (prod, updated under control). The two must not share
a failure domain: a `cdk destroy`, a broad IAM permission or a wrong parameter in the first must be unable to
reach the second.

The design was implemented in code first and, by 2026-09-27, **deployed in both accounts by two
repositories** — `web-subscriptions` (`ChocalaWeb-<env-slug>`, through GitHub Actions) and `cdk-platform-infra`
(`Platform-<env-slug>`, from the platform owner's workstation) — verified from both accounts on 2026-09-27:
four stacks, termination protection on the two prod ones, CloudTrail attributing the web change sets
to GitHub runners and the platform ones to a workstation session
([`risks/aws-pipeline-never-executed.md`](../risks/aws-pipeline-never-executed.md), mitigated).
The business motivation for two environments (rather than one, or more) is not recorded as a BDR.

## Decision

1. **Two AWS accounts under one AWS Organization**, one for `dev` and one for `prod`, both in region
   `eu-west-1`. The account identifiers are configuration, held only in each repository's environment
   file — `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` and
   `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py` (referenced, never copied here).
2. **One stack per account, from identical code.** `${AVILA_REPOS_ROOT}/web-subscriptions/infra/bin/web.ts`
   iterates the environment map and instantiates one `WebStack` per entry — `ChocalaWeb-development` and
   `ChocalaWeb-production`; `${AVILA_REPOS_ROOT}/cdk-platform-infra/app.py` does the same for
   `Platform-development` / `PlatformGlobal-development` and `Platform-production` /
   `PlatformGlobal-production`. Each environment is named `DEVELOPMENT` or `PRODUCTION`, and its lowercase
   **slug** (`development`, `production`) names the stacks, the SSM parameters and the secrets — adopted on
   2026-10-12, replacing `dev` / `prod` ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)). Every value that differs between environments (account, region, Amplify branch and
   auto-build, SSM parameter names, DNS zone and its ID, delegations, `www` redirect, basic auth, cookie
   prefix) lives in that repository's single configuration file and nowhere else.
3. **Stacks are pinned to their account and region** through the CDK `env` property, so the CLI refuses to
   deploy a stack with credentials for a different account. A wrong profile produces a failure, never a
   deployment to the wrong place.
4. **The prod stack has termination protection** enabled; the dev stack does not.
5. **Humans reach the accounts through IAM Identity Center (SSO) profiles** — `avila-labs-dev` and
   `avila-labs-prod` — never through long-lived access keys. Inside the repository,
   `${AVILA_REPOS_ROOT}/web-subscriptions/.envrc` (direnv) exports `AWS_PROFILE=avila-labs-dev`
   unconditionally, so being in the repository means being in dev; prod is never implicit and always requires
   an explicit `--profile avila-labs-prod`.
6. **CI reaches the accounts through OIDC-federated roles**, one per account
   ([ADR-006](ADR-006-github-actions-oidc-to-aws.md)).
7. **Nothing crosses accounts at the resource level.** Each account is self-contained; values a repository
   needs from another are read within the same account through the SSM contract
   ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)). The one deliberate cross-account
   link is DNS: the `dev.chocala.cloud` hosted zone in the dev account is delegated by a **static** NS
   record that `Platform-production` writes into the `chocala.cloud` zone in the prod account — values from
   configuration, no cross-account role — and both zones are imported, not created, by `cdk-platform-infra`
   ([ADR-011](ADR-011-hosted-zones-created-by-hand-imported-by-id.md)).

## Alternatives Considered

### Alternative A: One account, environments separated by name prefixes and tags

- **Description:** A single AWS account hosting both environments, with `dev-`/`prod-` resource names and
  tags to tell them apart.
- **Pros:** One bootstrap, one set of credentials, simpler billing setup, no cross-account DNS delegation.
- **Cons:** Isolation depends on IAM policies being right everywhere; a broad permission or a destructive
  command in dev can reach prod resources; cost attribution needs tag discipline; the account is one blast
  radius.
- **Rejected because:** AWS's multi-account guidance recommends account-level separation for exactly this
  boundary, and the author's notes weigh the simpler permissions ("full access to dev, very restricted to
  prod") and the failure isolation as decisive.

### Alternative B: More accounts (per service, per team, or a sandbox account)

- **Description:** A larger account structure — sandbox accounts per engineer, or one account per service
  and environment.
- **Pros:** Finer isolation and cost attribution as the organisation grows.
- **Cons:** More bootstraps, roles and SSM contracts to maintain for a team of this size.
- **Rejected because:** _not recorded_ — the author's notes do not discuss this option; two accounts is
  the minimum that gives the isolation wanted, and nothing here prevents adding accounts later.

## Consequences

### Positive

- A mistake in dev cannot touch prod: not by DNS, not by IAM, not by a wrong `cdk` command.
- Permissions stay simple — a person or role either has the dev account or the prod account.
- Costs are visible per environment without tagging discipline.
- The stack code is exercised in dev with exactly the shape it will have in prod.

### Negative

- Every account needs its own CDK bootstrap, OIDC provider, deploy role, Secrets Manager entries and SSM
  parameters — the first-rollout checklist is doubled.
- Local work needs an SSO session and the right profile; the `.envrc` convention mitigates it but does not
  remove it.
- Cross-account DNS delegation is one more thing to stand up before custom domains work.

### Constraints Introduced

- Every new stack declares its `account` and `region` from the environments configuration and is pinned
  with the CDK `env` property; a stack that can deploy anywhere is not accepted.
- Per-environment values live only in the environments configuration; construct code never branches on
  the environment name.
- No resource in one account references a resource in the other; values are shared inside an account
  through the SSM contract of [ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md).
- No long-lived AWS access keys anywhere — SSO for people, OIDC for CI.

## Testing

`${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts` synthesizes both stacks from their
configuration and asserts the per-environment differences (branch, auto-build, stage, basic auth and mock
mode in dev only). `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/test_app.py` asserts the real platform
app produces its stacks per environment in their accounts with termination protection on prod only, and
`${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/config/test_environments.py` that each slug is the
lowercase of its environment name.
`pnpm synth` and `make synth` run in CI without AWS credentials.

## Rollback Plan

Collapsing to one account would mean moving prod resources across accounts, which for Amplify apps and
Cognito app clients is a recreate, not a move. Treat this decision as one-way in practice.

## References

- [`infrastructure/aws-accounts-and-environments.md`](../infrastructure/aws-accounts-and-environments.md) — the deployment view of this decision.
- [`repos/web-subscriptions/patterns/cdk-web-stack.md`](../repos/web-subscriptions/patterns/cdk-web-stack.md) — how the stack is assembled.
- AWS whitepaper, _Organizing Your AWS Environment Using Multiple Accounts_ — the recommendation the author's notes cite.
- AWS CDK guide, _Environments_ — why stacks are pinned to an account and region.
