---
type: infrastructure
scope: system-wide
section_path: arc42/§7-deployment
last_updated: 2026-11-17
status: needs-review
tags:
  [
    infrastructure,
    aws,
    accounts,
    environments,
    dev,
    prod,
    sso,
    cdk,
    oidc,
    route53,
    eu-west-1,
  ]
related_docs:
  [
    infrastructure/README.md,
    decisions/ADR-001-separate-aws-accounts-per-environment.md,
    decisions/ADR-006-github-actions-oidc-to-aws.md,
    decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md,
    infrastructure/ci-cd-github-actions.md,
    infrastructure/dns-hosted-zones.md,
    infrastructure/frontend-hosting-amplify.md,
    patterns/cross-repo-infrastructure-contracts.md,
    repos/cdk-platform-infra/CONTEXT.md,
    architecture/system-landscape.md,
  ]
---

# Infrastructure: AWS accounts and environments (dev, prod)

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24, updated 2026-09-27; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.
>
> Updated on 2026-10-12 from the merged code of `web-subscriptions` AVL-4 and `cdk-platform-infra` AVL-2 to AVL-4 (`main` at `10afadc`), with the stacks, parameters and secrets read from both accounts that day.

## Summary

The platform runs in **two AWS accounts under one AWS Organization — one for `dev`, one for `prod`** — both in region `eu-west-1`, with the same infrastructure code deployed to each and only configuration differing. Two repositories deploy into them today: `web-subscriptions` (the `ChocalaWeb-<env-slug>` stack) and `cdk-platform-infra` (the `Platform-<env-slug>` stack), both **deployed in both accounts**, verified from the accounts on 2026-09-27. This document is the deployment-topology view of that arrangement (arc42 §7): what an environment is, which stacks live in it, how humans and CI obtain credentials for it, and the guard-rails that stop a change meant for dev from landing in prod. It matters for every feature because there is no third environment: local development points at dev, and production is reached only through the release workflow (web) or a deliberate local deploy by the platform owner (platform).

## Current State

- **Accounts and region.** Two accounts, `dev` and `prod`, region `eu-west-1` (Ireland) in both. In code each is an environment named `DEVELOPMENT` / `PRODUCTION` whose lowercase **slug** (`development`, `production`) names the stacks, SSM parameters and secrets of both repositories (since 2026-10-12; the `dev` / `prod` names survive only in the SSO profiles and the account labels). The account IDs are configuration, not documentation: they live in the two per-repository configuration files, `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` and `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py`, and are not copied here ([ADR-013](../methodology/ADR-013-content-origin.md)). Both repositories assert them in tests.
- **Stacks per account.**
  - `web-subscriptions`: `ChocalaWeb-development` / `ChocalaWeb-production` from the same code (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/bin/web.ts`) — the four Amplify apps, their domains, DEV basic auth, the mock-mode flag and SSM outputs (the `/api/*` proxy is back since AVL-5, on in both environments). When `waf.enabled` is on, the same entry point adds `ChocalaWebWaf-<env-slug>` in **`us-east-1`** of the same account — Amplify only accepts CloudFront-scope web ACLs, which live there — linked to the main stack through cross-region references; scripts and workflows select both with `ChocalaWeb*-<env-slug>`. Everything that differs between environments — Amplify branch and auto-build, DNS zone, `www` redirect, the three flags with their SSM parameter paths (`domain`, `waf`, `basicAuth`) and `mockMode` — is a field of that one configuration file.
  - `cdk-platform-infra`: `Platform-development` / `Platform-production` from `${AVILA_REPOS_ROOT}/cdk-platform-infra/app.py` — the imported hosted zone, the dev delegation (prod only) and the DNS parameters — and `PlatformGlobal-development` / `PlatformGlobal-production` in **`us-east-1`** — the ACM wildcard certificate, the origin-verify secret and, behind a switch that is off, the Amplify web ACL — and `PlatformAuth-development` / `PlatformAuth-production` in `eu-west-1` — the Cognito User Pool, its domains and SES identity ([`repos/cdk-platform-infra/patterns/platform-stack.md`](../repos/cdk-platform-infra/patterns/platform-stack.md)). Planned, not code: a `GithubAccess-<env-slug>` stack.
  - Since AVL-5 (read from the code on 2026-11-17, not from the accounts): `cdk-platform-infra` adds
    `PlatformBus-<env-slug>` (the platform event bus); `cdk-modulith-core` deploys
    `ModulithCoreIdentityData-`, `ModulithCoreIdentity-`, `ModulithCorePersonData-` and
    `ModulithCorePerson-<env-slug>`; `cdk-bff-subscriptions` deploys `BffSubscriptionsData-`,
    `BffSubscriptions-`, three `BffSubscriptions<Area>Routes-`, `BffSubscriptionsStage-` and, locally,
    `GithubAccessBffSubscriptions-<env-slug>`. Their order and artifacts are in
    [`infrastructure/serverless-backend.md`](serverless-backend.md).
  - Every stack is pinned to its account and region through the CDK environment, so CDK refuses to deploy a stack with credentials for the other account; prod stacks have termination protection enabled.
- **Deployed — verified from both accounts on 2026-10-12.** `CDKToolkit` exists in `eu-west-1` **and** `us-east-1` of each account (created 2026-09-24). In `eu-west-1`: `ChocalaWeb-development` (`UPDATE_COMPLETE`), `Platform-development`, `ChocalaWeb-production` and `Platform-production` (`CREATE_COMPLETE`); in `us-east-1`: `PlatformGlobal-development` and `PlatformGlobal-production` (`CREATE_COMPLETE`). All were created on 2026-10-12, after the `-dev` / `-prod` stacks of 2026-09-27 (and the `PlatformGlobal-dev` / `-prod` of 2026-10-08) were deleted the same day; no `ChocalaWebWaf-*` stack exists. The SSM parameters and secrets exist only under the slug names: the DNS pair, the app IDs and URLs and, in dev, the basic-auth pair in `eu-west-1`; the certificate ARN in `us-east-1`; the GitHub token secret per account. **Re-read later on 2026-10-12**, after the platform's AVL-3 and AVL-4 deploys: `PlatformAuth-development` / `PlatformAuth-production` exist in `eu-west-1`, with one User Pool per account (`chocala-<env-slug>`), the four `cognito/*` parameters (domain `auth.<zone>`), a verified SES identity for the zone, the `waf/origin-verify-*` parameters (mode `off`) and the origin-verify secret in `us-east-1` with its `eu-west-1` replica. No CloudFront-scope web ACL exists in either account (the WAF switch is off). On 2026-09-27 CloudTrail attributed the web stacks' change sets to GitHub runners and the platform stacks' to a workstation session, prod before dev ([`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md)).
- **Human access: IAM Identity Center (SSO).** Engineers use SSO profiles `avila-labs-dev` and `avila-labs-prod` under one SSO session (`avila-labs`) configured in their own `~/.aws/config`; no long-lived access keys exist. Inside both checkouts direnv sets `AWS_PROFILE=avila-labs-dev` (`${AVILA_REPOS_ROOT}/web-subscriptions/.envrc` exports it; `${AVILA_REPOS_ROOT}/cdk-platform-infra/.envrc` resets it even if the shell had another), so "being in the repo" means dev; prod is never implicit and always requires `--profile avila-labs-prod` on the command — the platform's `make diff-prod` / `make deploy-prod` pass it themselves. The author's spec intends the prod permission set to be deploy-capable for the platform owner only; that is an Identity Center assignment outside the code, not confirmed here.
- **CI access: GitHub Actions through OIDC.** Each account has a GitHub OIDC identity provider and a deploy role for `web-subscriptions` — `GitHubAvilaLabsDev_WebSubscriptions_Deploy`, `GitHubAvilaLabsProd_WebSubscriptions_Deploy` — whose trust policy accepts tokens only from that repository in the matching GitHub environment (`environment:development` for dev, `environment:production` for prod), matched on the organisation's immutable-ID subject form with `StringEquals` (read from IAM on 2026-09-27). The role may only assume the CDK bootstrap roles (`cdk-hnb659fds-*`); the prod role additionally may start and poll Amplify jobs on the `deploy-prod` branch and, on 2026-09-27, read the `/avila-labs/prod/web/*` parameters; since AVL-4 the release workflow reads `/avila-labs/production/web-subscriptions/*`, and the role was updated by the author to `ssm:GetParameter` on `/avila-labs/production/web-subscriptions/*` (stated on 2026-10-12; not read from IAM in this session). `cdk-platform-infra` has no deploy role yet. Detail: [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md).
- **GitHub environments mirror the accounts** for `web-subscriptions`: `development` (no protection) and `production` (**no required reviewers** — unavailable without GitHub Enterprise on a private repository; deployments only from tags `v*.*.*` and branch `main`), each holding `AWS_REGION` and `AWS_DEPLOY_ROLE_ARN` as environment variables. On GitHub Free no tag ruleset or branch protection is possible on the private repository, so the production gates are write access and that deployment policy ([`risks/prod-release-gate-is-the-tag-ruleset.md`](../risks/prod-release-gate-is-the-tag-ruleset.md)).
- **DNS zones (current, `cdk-platform-infra`).** `chocala.cloud` is hosted in the prod account and `dev.chocala.cloud` in the dev account, delegated from the parent zone with an NS record that `Platform-production` creates, so each account manages its own DNS and certificates and a mistake in dev cannot touch prod's zone. The zones themselves were created by hand and are imported by ID ([ADR-011](../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)); the frontends' custom domains are on in both environments on that basis ([`infrastructure/dns-hosted-zones.md`](../infrastructure/dns-hosted-zones.md)).
- **Per-account prerequisites (once each), all done for the current stacks:** the hosted zone (by hand) and, in prod, the registrar's name servers; CDK bootstrap in `eu-west-1` (and in `us-east-1` before `waf.enabled` or `PlatformGlobal-<env-slug>`); the GitHub token secret `avila-labs/<env-slug>/web-subscriptions/github/amplify-access-token` in Secrets Manager, the Amplify GitHub App on the organisation and deploy keys allowed; the OIDC provider and the web deploy role; the DEV basic-auth `String` parameters. Still per flag, before it is switched on: `/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn` for the WAF association; `/avila-labs/<env-slug>/cdk-bff-subscriptions/api-url` once the proxy is rebuilt. The ordered checklist lives with the code in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`.

## Configuration

Where each environment-specific value is decided, so a new stack knows where to put its own:

| Concern                                 | Where it lives                                                                                                                                                                                                                                                                                                                                                                                                                                |
| --------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Account ID, region, per-env differences | `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` (web) and `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py` (platform) — one source per repository, both listing `dev` and `prod`                                                                                                                                                                                                                |
| Hosted zone IDs, dev name servers       | `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py`                                                                                                                                                                                                                                                                                                                                                                         |
| Shared values between repositories      | SSM `/avila-labs/<env-slug>/<producer-repo>/<service-or-area>/<name>` (since 2026-10-08) — [`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md)                                                                                                                                                                                                                                            |
| Secrets                                 | SSM `SecureString` parameters under the same scheme for secrets a person supplies (decided 2026-09-24); a secret a stack generates goes to Secrets Manager (decided 2026-10-18), such as the web entry's origin secret (`avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify`) and the web's Cognito client secret; the Amplify GitHub token in Secrets Manager and the DEV basic-auth `String` parameters are the recorded exceptions |
| CI credentials per environment          | GitHub environment variables `AWS_REGION`, `AWS_DEPLOY_ROLE_ARN` (web only)                                                                                                                                                                                                                                                                                                                                                                   |
| Default local profile                   | `${AVILA_REPOS_ROOT}/web-subscriptions/.envrc` and `${AVILA_REPOS_ROOT}/cdk-platform-infra/.envrc` (dev); personal overrides in a git-ignored `.envrc.local`                                                                                                                                                                                                                                                                                  |
| Stack tags                              | `Project` (`chocala-web` / `cdk-platform-infra`), `Environment`, `ManagedBy=cdk` applied to every stack                                                                                                                                                                                                                                                                                                                                       |

Layers of protection against acting on the wrong account, weakest to strongest: direnv defaults the shell to dev; prod requires an explicit `--profile`; the prod SSO permission set may be deploy-capable for fewer people than dev; CDK validates that the credentials' account matches the stack's pinned account and fails otherwise; the prod stacks cannot be deleted while termination protection is on; and in day-to-day operation the web's prod is deployed only by GitHub Actions from a `v*` tag that the ruleset restricts, and the platform's prod only by the owner after a read `make diff-prod`.

## Constraints

- **Two environments, no more.** Anything not in prod is in dev, including local development, which signs in against the dev User Pool. A new environment is an architecture decision, not a configuration change.
- **Same code, different configuration.** A new stack must be deployable to both accounts from the same code, with every difference expressed in a per-environment configuration object and asserted by tests on the synthesised template.
- **Pin every stack to its account and region.** Never leave a stack environment-agnostic; the account check is a guard-rail the whole design relies on.
- **Termination protection on every prod stack.**
- **No long-lived credentials anywhere** — SSO for humans, OIDC for CI. Access keys are not created.
- **Prod is explicit.** Nothing may default to the prod profile or the prod account; a tool that needs prod takes the profile as an argument.
- **Cross-account is out.** Each account owns its DNS zone, certificates and parameters; a stack never reads or writes another account's resources. The one deliberate link is the static NS delegation of the dev zone, written in the prod zone from constants — no cross-account role.
- **Region is `eu-west-1`** unless a service forces `us-east-1` — deployed: the ACM wildcard certificate (also for Cognito's managed-login domain) in the platform's `PlatformGlobal-<env-slug>` stack; in code there, switched off: the Amplify WAF web ACL and IP sets; in code behind a flag: the web's `ChocalaWebWaf-<env-slug>` stack that associates that ACL with the Amplify apps.
- **Platform deploys go prod first, then dev**, whenever the delegation or a DNS-validated resource in the dev zone is involved.

## Related Decisions

- [ADR-001](../decisions/ADR-001-separate-aws-accounts-per-environment.md): separate accounts for dev and prod, one stack per account.
- [ADR-006](../decisions/ADR-006-github-actions-oidc-to-aws.md): CI authenticates through OIDC, per environment.
- [ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md): the parameter namespace is per environment.
- [ADR-011](../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md): the zones are manual and imported; the delegation is a static record.
