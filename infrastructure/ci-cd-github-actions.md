---
type: infrastructure
scope: system-wide
section_path: arc42/§7-deployment
last_updated: 2026-12-13
status: needs-review
tags:
  [
    infrastructure,
    ci-cd,
    github-actions,
    oidc,
    cdk,
    amplify,
    release,
    deploy-prod,
    rulesets,
    environments,
  ]
related_docs:
  [
    infrastructure/README.md,
    decisions/ADR-005-prod-releases-via-deploy-prod-branch.md,
    decisions/ADR-006-github-actions-oidc-to-aws.md,
    decisions/ADR-022-production-releases-approved-by-the-owner.md,
    infrastructure/aws-accounts-and-environments.md,
    infrastructure/frontend-hosting-amplify.md,
    repos/web-subscriptions/CONTEXT.md,
    repos/cdk-platform-infra/CONTEXT.md,
    risks/aws-pipeline-never-executed.md,
    risks/deploy-prod-branch-unprotected.md,
    risks/prod-deploy-role-wildcard-permissions.md,
    risks/prod-release-gate-is-the-tag-ruleset.md,
  ]
---

# Infrastructure: CI/CD with GitHub Actions

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24, updated 2026-09-27 (`web-subscriptions` HEAD `e0b3dd3`, `cdk-platform-infra` HEAD `f09e6cf`); AI-drafted again on 2026-10-12 from the merged code for `web-subscriptions` AVL-4 (HEAD `feab636`: slug stack selectors, the release gates GitHub Free allows) and from `cdk-platform-infra` `main` (`10afadc`, AVL-3 and AVL-4); awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.
>
> Updated on 2026-11-20 from the merged code of AVL-24 (`cdk-modulith-core` `9bf1b37`), AVL-27
> (`cdk-platform-infra` `c480078`, `cdk-bff-subscriptions` `e1549ea`) and the workflow runs of that day.
>
> Updated on 2026-12-01 from the _Deploy PROD_ runs of all four repositories and the merged code for
> AVL-47 (AVL-49); the summary and the constraints no longer describe the platform and the modulith as
> they were before AVL-24 and AVL-27.
>
> Updated on 2026-12-13 from the merged code for AVL-56 (the three CDK repositories' `main`), the
> `production` environments read through the GitHub API and the CDK production deploy roles read from IAM
> that day: every production deploy now waits for the owner's approval.

## Summary

Everything that moves `web-subscriptions` from a pull request to a running environment is a GitHub Actions workflow in that repository: **CI** validates every change, **Deploy DEV** previews and applies the dev CDK stack, and **Deploy PROD** releases production from a version tag that only the owner can create, once the owner approves the deploy in the GitHub environment `production` ([ADR-022](../decisions/ADR-022-production-releases-approved-by-the-owner.md)). Until 2026-12-06 the repository was private on GitHub Free, which offers neither rulesets nor required reviewers there, so the tag alone was the release decision and anyone with write access could push one ([ADR-005](../decisions/ADR-005-prod-releases-via-deploy-prod-branch.md), superseded). The three CDK repositories, `cdk-platform-infra`, `cdk-bff-subscriptions` and `cdk-modulith-core`, run their own CI, CDK diff, Deploy DEV and Deploy PROD workflows since AVL-24 and AVL-27, released production from a tag for the first time on 2026-11-23, and wait for the same approval since 2026-12-07 (AVL-56; see their section below). Workflows reach AWS only through OIDC-issued temporary credentials, per GitHub environment. This document is the deployment-pipeline view (arc42 §7): what runs when, with which permissions, and the GitHub-side settings the pipeline assumes. **All three `web-subscriptions` workflows have run against AWS** — verified on 2026-09-27 from CloudTrail in both accounts: the dev stack's change sets were executed from GitHub runners on every merge, and the first two production releases (`v0.1.0`, `v0.1.1`) deployed the prod stack and started the Amplify jobs under the prod deploy role's `GitHubActions` session ([`risks/aws-pipeline-never-executed.md`](../risks/aws-pipeline-never-executed.md), mitigated).

## Current State

### The composite setup action

Every job starts with `${AVILA_REPOS_ROOT}/web-subscriptions/.github/actions/setup/action.yml`: pnpm from the root `package.json` `packageManager` field, Node from `.node-version` with the pnpm cache enabled, then `pnpm install --frozen-lockfile`. CI, Amplify and local machines therefore resolve Node and pnpm from the same two sources.

### `CI` — `${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/ci.yml`

Runs on every pull request, on push to `main`, and as a reusable workflow (`workflow_call`) from the production release. Concurrency is keyed by workflow and ref, cancelling in-progress runs only for pull requests. Permissions are `contents: read`. Two `NEXT_PUBLIC_*` URLs are set to localhost values so the apps' environment validation passes at build time. Five jobs, four of them blocking:

| Job (check name)        | What it runs                                                                                      | Blocking                 |
| ----------------------- | ------------------------------------------------------------------------------------------------- | ------------------------ |
| `Lint, format & types`  | Biome in CI mode with GitHub annotations; TypeScript type-check across the workspace              | yes                      |
| `Unit tests & coverage` | Vitest with coverage; the 80 % threshold fails the job; coverage uploaded as an artefact (14 d)   | yes                      |
| `Build`                 | Turborepo build of packages and apps; Storybook build; `cdk synth` (needs no AWS credentials)     | yes                      |
| `E2E (Playwright)`      | Installs Chromium, builds, runs Playwright against `next start`; report uploaded on failure (7 d) | yes                      |
| `Dependency audit`      | `pnpm audit` at moderate level                                                                    | no (`continue-on-error`) |

### `Deploy DEV` — `${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/deploy-dev.yml`

Named `infra-dev.yml` in the base commit; renamed with its jobs in commit `a2ae047`. Triggered only when files under `${AVILA_REPOS_ROOT}/web-subscriptions/infra`, the lockfile or the workflow itself change (pull request or push to `main`), plus manual dispatch. Both jobs run in the GitHub environment `development`, request `id-token: write`, and assume `AWS_DEPLOY_ROLE_ARN` in `AWS_REGION` — both environment variables — through `aws-actions/configure-aws-credentials`.

- On a **pull request** (`CDK diff (DEV)`): `cdk diff` of the stacks matching `ChocalaWeb*-development`, with the diff written to the job summary so reviewers see the infrastructure change next to the code change.
- On **push to `main`** (or dispatch) (`CDK deploy (DEV)`): `cdk deploy` of the same selection with `--require-approval never`.

The selector is the `STACKS` variable, `ChocalaWeb*-<env-slug>` (`ChocalaWeb*-development` here, `ChocalaWeb*-production` in the release workflow, since AVL-4): it matches the main `ChocalaWeb-<env-slug>` stack and, once `waf.enabled` is on, the `us-east-1` `ChocalaWebWaf-<env-slug>` stack too, so the WAF stack joins the pipeline without a workflow change. The same wildcard is what the local scripts use — `diff:dev`, `deploy:dev`, `diff:prod`, `deploy:prod` in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/package.json`; the prod pair exists for a manual run and still needs an explicit `--profile avila-labs-prod`, since the repository's direnv pins dev.

Concurrency groups pull-request runs per ref (cancelling superseded ones) and serialises deploys under one `deploy` key.

### `Deploy PROD` — `${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/deploy-prod.yml`

Triggered by a tag matching `v*.*.*`, or manually with a choice of `all`, `landing` or `subscriptions`; the environment accepts only `v*.*.*` tags, so a manual run deploys only when started from a tag. A single `deploy-prod` concurrency group, never cancelled. Two jobs:

1. **`Verify`** re-runs the whole `CI` workflow through `workflow_call`; nothing deploys if it fails.
2. **`Deploy (PROD)`**, in the GitHub environment `production` — the only source of an OIDC token the prod deploy role trusts — with `contents: write` and `id-token: write`. **It waits for the owner's approval**: the owner is the environment's required reviewer (see _Configuration_). Once approved, it: force-pushes the workflow's commit to `refs/heads/deploy-prod` (the branch prod Amplify apps track, because a `RELEASE` job always builds a branch's latest commit); assumes the prod role; runs `cdk deploy` of the stacks matching `ChocalaWeb*-production` with `--require-approval never`; for each selected frontend reads its Amplify app ID from SSM `/avila-labs/production/web-subscriptions/chocala-web-<app>-production/amplify-app-id` and starts an Amplify `RELEASE` job on `deploy-prod`; and polls each job every 20 seconds until it reports `SUCCEED`, failing the workflow on `FAILED` or `CANCELLED`.

Dev frontends need no workflow step: Amplify's auto-build on `main` deploys them on merge ([`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md)). Releases so far: `v0.1.0` and `v0.1.1` (2026-09-27) and `v0.1.2` on `1ea4057` (2026-10-12), the first after the AVL-4 rebuild; the new prod apps show three successful jobs each that day (Amplify API, 2026-10-12), not attributed to a workflow run here. Later releases are the repository's tags, not listed here ([ADR-018](../methodology/ADR-018-versioning-main-source-of-truth.md)).

### The three CDK repositories: the same pipeline since AVL-24 and AVL-27

`cdk-platform-infra` (AVL-27, `c480078`), `cdk-modulith-core` (AVL-24, `9bf1b37`) and
`cdk-bff-subscriptions` (AVL-5, hardened in `e1549ea` under AVL-27) run the same four workflows, read
from the code on 2026-11-20, and for production on 2026-12-13:

| Workflow      | Trigger                                      | What it does                                                                                                                                                       | AWS access                                                                                      |
| ------------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------- |
| `CI`          | every pull request and push to `main`        | pre-commit (with actionlint and zizmor), mypy, import-linter where the repository has it, complexipy, coverage, synth; the packaging tests where there are Lambdas | none                                                                                            |
| `CDK diff`    | every pull request                           | `cdk diff --method=template` of both environments, in the job summary                                                                                              | the diff role: read the repository's stacks only                                                |
| `Deploy DEV`  | every push to `main`, or by hand from `main` | the tests, then `cdk deploy '<Prefix>*-development' --require-approval destructive`                                                                                | the deploy role, trusted for `refs/heads/main`                                                  |
| `Deploy PROD` | a `v*.*.*` tag, or by hand from a tag        | the tests, a diff, then `cdk deploy '<Prefix>*-production' --require-approval destructive`; the job that assumes the role waits for the owner's approval           | the deploy role, trusted only for the owner's runs in the environment `production`, never a ref |

- **The gates live in GitHub and in AWS.** Since 2026-12-06 the repositories are public, so GitHub Free
  gives them rulesets and environment reviewers (see _GitHub settings_ below). Each repository's
  `GithubAccess<Repo>-<env-slug>` stack, deployed locally only, imports the account's existing GitHub OIDC
  provider by ARN and creates `github-deploy-<repo>` and `github-diff-<repo>`; their trust policies are
  the AWS-side gate. The development deploy role trusts `ref:refs/heads/main`.
- **Production waits for the owner's approval** (AVL-56, merged on 2026-12-07). The production deploy job
  declares `environment: production`, which requires the owner's approval and accepts only `v*.*.*` tags
  (for example `${AVILA_REPOS_ROOT}/cdk-platform-infra/.github/workflows/deploy-prod.yml`). GitHub then
  sends `…:environment:production` as the OIDC subject instead of the ref, and the production deploy role
  trusts that subject and the owner's `actor_id`, never a ref
  (`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py`; read from IAM on 2026-12-13 for
  all three repositories). The tag check therefore lives in GitHub: the environment's tag policy and the
  `release-tags` ruleset. In the modulith and the BFF the `test` job runs first and the deploy job waits
  for the approval; in the platform, whose tests run in the deploy job, the approval comes first.
- **Two pre-commit hooks keep it that way** in each repository
  (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.pre-commit-config.yaml`): `production-deploy-waits-for-approval`
  requires `environment: production` in `deploy-prod.yml`, and `no-workflow-environment` rejects
  `environment:` in every other workflow, because no role trusts any other environment.
- **The deploy role may only assume the CDK bootstrap roles** of its account; the diff role may only read
  the repository's own stacks. Each repository's selector (`Platform*`, `ModulithCore*`,
  `BffSubscriptions*`) leaves out its access stack, so CI never deploys the roles it runs as.
- **Destructive changes are deployed by hand.** `--require-approval destructive` makes a replacement or a
  deletion fail the run; the owner deploys it with `make deploy-dev` or `make deploy-prod`, and deletes a
  stack the app no longer declares before the deploy that needs its names.
- **Supply chain:** actions are pinned by commit SHA, Dependabot updates the pins, and a hook keeps
  `--require-approval destructive` in every deploy workflow.
- **What differs per repository:** the modulith and, since AVL-47 (`f350fb8`), the BFF run their tests
  in a `test` job separate from the job that assumes the deploy role, which `needs` it; the BFF runs on
  arm64 runners, the modulith runs its packaging tests under QEMU on x86 runners; the platform has no
  Lambda, runs its tests in the deploy job itself, before `cdk deploy`, and deploys to two regions
  (`us-east-1` for `PlatformGlobal`).
- **First production releases, 2026-11-23:** `cdk-platform-infra` `v0.1.0` (`d89e9fb`),
  `cdk-bff-subscriptions` `v0.1.0` (`f350fb8`) and `cdk-modulith-core` `v0.1.0` (`a619fa1`), in that
  order, then `web-subscriptions` `v0.1.5`, whose stack reads the BFF's `api-url`. The BFF's and the
  modulith's diffs held deletions, so the owner deleted their old stacks by hand and the runs created
  them anew; the modulith's run passed on its second attempt
  ([`risks/identity-cutover-interim-gaps.md`](../risks/identity-cutover-interim-gaps.md)).

`web-subscriptions` keeps its own workflows, described above; the same hardening is a follow-up noted in
AVL-27's pull request.

### Credentials: OIDC, no stored keys

No AWS access key exists in GitHub. A job that declares `id-token: write` receives a GitHub-signed OIDC token whose subject names the repository and the GitHub environment. The `chocala-cloud` organisation uses **immutable IDs in the `sub` claim**, so the trust policy must match with `StringEquals` on the exact subject `repo:chocala-cloud@<org id>/web-subscriptions@<repo id>:environment:development` (dev) or `…:environment:production` (prod) — the IDs are recorded in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`, not copied here. The roles, read from IAM on 2026-09-27, are `GitHubAvilaLabsDev_WebSubscriptions_Deploy` (dev) and `GitHubAvilaLabsProd_WebSubscriptions_Deploy` (prod), created by hand, each with one inline policy `cdk-deploy` and no managed policy. Both may assume the CDK bootstrap roles (`cdk-hnb659fds-*`) that actually deploy; the prod role may additionally `amplify:StartJob` / `amplify:GetJob` on the **`deploy-prod` branch of any app** in the account (`arn:aws:amplify:eu-west-1:<account>:apps/*/branches/deploy-prod` and its jobs) and, on 2026-09-27, `ssm:GetParameter` under `/avila-labs/prod/web/*`; since AVL-4 the release workflow reads `/avila-labs/production/web-subscriptions/*`, and the role was updated by the author to `ssm:GetParameter` on `/avila-labs/production/web-subscriptions/*` (stated on 2026-10-12; not read from IAM in this session) — narrower than the wildcard the original design recorded ([`risks/prod-deploy-role-wildcard-permissions.md`](../risks/prod-deploy-role-wildcard-permissions.md), mitigated). Account-side setup is in [`infrastructure/aws-accounts-and-environments.md`](../infrastructure/aws-accounts-and-environments.md).

### What CloudTrail shows for the first day (2026-09-27)

Read from both accounts' management-event history; identities are role sessions, not people, except where SSO is named. Every stack named here was deleted on 2026-10-12 and recreated under its slug name (`ChocalaWeb-development`, `ChocalaWeb-production`, `Platform-development`, `Platform-production`); this section is the record of the first day, not current state:

- **`ChocalaWeb-dev`** — every `ExecuteChangeSet` (eight between 16:04 and 18:48 UTC) ran under the CDK bootstrap deploy role with the session name `aws-cdk-runner`, the name CDK gives itself on a GitHub-hosted runner: the `Deploy DEV` workflow, not a workstation. Three `DeleteStack` calls by the same session between 16:36 and 16:45 UTC are CDK clearing failed first creations before retrying — the first-deploy fixes in the commit history.
- **`ChocalaWeb-prod`** — two `ExecuteChangeSet` (18:31 and 18:54 UTC) under `aws-cdk-runner`, each followed within a minute by two `amplify:StartJob` calls (one per app) under `GitHubAvilaLabsProd_WebSubscriptions_Deploy` with session `GitHubActions`: the two runs of `Deploy PROD`, `v0.1.0` and `v0.1.1`. Both Amplify jobs per run reached `SUCCEED`.
- **`Platform-prod` and `Platform-dev`** — `ExecuteChangeSet` under the bootstrap deploy role with session `aws-cdk-andersongonzalez`: a workstation, as recorded; prod at 17:50 UTC before dev at 17:54, the required order. One `DeleteStack` per account minutes earlier — a failed first attempt cleared by CDK.
- **First dev builds** — the first two `amplify:StartJob` calls in dev (16:51 UTC) came from the SSO administrator session, confirming that a branch created by CloudFormation gets no build until one is started by hand; later dev builds were webhook-triggered on merge.
- **Bootstrap** — the `CDKToolkit` stacks in both accounts were created from the SSO session on 2026-09-24, in `eu-west-1` and `us-east-1`.

GitHub-side evidence (workflow run logs, the environments' variables and branch policy) was not read: it needs a signed-in `gh` session.

### Pinned action majors

`web-subscriptions`: `actions/checkout@v5`, `actions/setup-node@v5`, `pnpm/action-setup@v4`, `actions/upload-artifact@v4`, `aws-actions/configure-aws-credentials@v4`. `cdk-platform-infra`: `actions/checkout@v5`, `actions/setup-node@v4`, `astral-sh/setup-uv@v6`.

## Configuration

GitHub-side settings the `web-subscriptions` workflows assume, as recorded in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`; they are repository settings, not code, and were created by an administrator:

| Setting                   | Value                                                                                                                                                                                                                                                                                                                                            |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Environment `development` | Variables `AWS_REGION`, `AWS_DEPLOY_ROLE_ARN` (the full dev role ARN); no protection rules                                                                                                                                                                                                                                                       |
| Environment `production`  | Same variables (prod role); **the owner is the required reviewer** and only tags `v*.*.*` may deploy (`main` removed on 2026-12-06), so every production deploy waits for the owner's approval ([ADR-022](../decisions/ADR-022-production-releases-approved-by-the-owner.md))                                                                    |
| Ruleset `release-tags`    | **Active since 2026-12-06**: tags `v*`; creations, updates and deletions restricted; repository admins bypass, so only the owner creates release tags                                                                                                                                                                                            |
| Ruleset `main`            | **Active since 2026-12-06**: pull request with one approval (repository admins bypass, through a pull request only), squash or rebase only, linear history, no force push or deletion; required checks `Lint, format & types`, `Unit tests & coverage`, `Build`, `E2E (Playwright)`                                                              |
| Ruleset on `deploy-prod`  | **None — accepted on 2026-09-27**; possible since the repository went public, not decided. Any collaborator with write access can move the branch; a prod `RELEASE` job still needs prod AWS credentials, and every tagged release rewrites the branch ([`risks/deploy-prod-branch-unprotected.md`](../risks/deploy-prod-branch-unprotected.md)) |
| `deploy-prod` branch      | Created by the first release run (`v0.1.0`), not by hand                                                                                                                                                                                                                                                                                         |

The Amplify GitHub App must be installed on the organisation for the region and limited to the repository, the organisation must allow deploy keys, and the GitHub token for Amplify (scopes `admin:repo_hook` and `repo`) stored in Secrets Manager per account — all account or organisation prerequisites, not workflow settings. So is the CDK bootstrap: `eu-west-1` for the main stack and, before `waf.enabled` is switched on, `us-east-1` for the WAF stack — a deploy of the wildcard selection fails otherwise ([`infrastructure/aws-accounts-and-environments.md`](../infrastructure/aws-accounts-and-environments.md)).

### GitHub settings of every repository (since 2026-12-06)

Every Chocala repository is public
([BDR-006](../business-decisions/BDR-006-public-repositories-one-organization-per-product.md)).

| Setting                  | Value                                                                                                                                                                                                                                                                                                                                                 |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Security                 | Private vulnerability reporting, secret scanning with push protection, Dependabot alerts and security updates                                                                                                                                                                                                                                         |
| Merges                   | Squash or rebase only; the branch is deleted on merge                                                                                                                                                                                                                                                                                                 |
| Ruleset `main`           | A pull request with one approval, which repository admins may bypass through a pull request only; linear history; no force push or deletion; the repository's CI checks required. The CDK repositories require `Format, types, architecture, tests, synth`, `CDK diff (development)` and `CDK diff (production)`                                      |
| Ruleset `release-tags`   | In the four code repositories: only repository admins create, move or delete `v*` tags                                                                                                                                                                                                                                                                |
| Environment `production` | In the four code repositories: the owner as required reviewer, _Prevent self-review_ off, `v*.*.*` tags only. Every production deploy job runs there, the three CDK repositories' since 2026-12-07 (AVL-56), so every production deploy waits for the owner's approval ([ADR-022](../decisions/ADR-022-production-releases-approved-by-the-owner.md)) |
| Organization             | Workflows from pull requests of external contributors wait for approval                                                                                                                                                                                                                                                                               |

## Constraints

- **In `web-subscriptions`, every path to an environment goes through a workflow with `environment:` set** (the CDK repositories do so for production only; their development deploy and diff roles trust a ref or a pull request instead, above), so credentials and variables come from GitHub environments and the OIDC subject carries the environment name. A workflow that assumes an AWS role without an environment cannot be trusted by either deploy role.
- **Prod deploys only from a `v*.*.*` tag**, pushed or dispatched by hand, and only once the owner approves the run in `production`; in `web-subscriptions` always through the `deploy-prod` branch. Nothing else may push to that branch. A `v*` tag starts a release: never push one as a test.
- **`Verify` before every prod deploy** — the release workflow reuses `CI`; do not add a release path that skips it.
- **`contents: read` by default**; raise permissions per job only where needed (`contents: write` to move `deploy-prod`, `id-token: write` to assume a role).
- **Infrastructure changes are previewed on the pull request** (`cdk diff` in the job summary) before they are applied on merge; a new web stack is named `ChocalaWeb<Suffix>-<env-slug>` so the `ChocalaWeb*-<env-slug>` selector picks it up, or gets an equivalent pair of jobs. Prod shows no diff before deploying: run `diff:prod` locally before tagging.
- **A destructive platform deploy is a local, deliberate act** by the platform owner, prod before dev, after `make check` and a read `make diff-*` (selecting `Platform*-<env-slug>`); every other change reaches `Platform*-<env-slug>` through the AVL-27 workflows, and nothing in CI touches `GithubAccessPlatform-<env-slug>`.
- **Every change to `.github/workflows/` is linted with actionlint** before merge.
- **Pinned majors** for third-party actions; bump deliberately.

## Related Decisions

- [ADR-005](../decisions/ADR-005-prod-releases-via-deploy-prod-branch.md): production releases from a dedicated `deploy-prod` branch, tag-driven, with write access and the `production` environment's branch and tag policy as the only gates on GitHub Free; dev auto-builds `main`. Superseded by ADR-022 for the gate only.
- [ADR-022](../decisions/ADR-022-production-releases-approved-by-the-owner.md): only the owner creates release tags, and the owner approves each production deploy in the environment `production`; the CDK production roles trust that environment, never a ref.
- [ADR-006](../decisions/ADR-006-github-actions-oidc-to-aws.md): GitHub Actions assumes AWS roles through OIDC; no long-lived credentials.
- [ADR-001](../decisions/ADR-001-separate-aws-accounts-per-environment.md): one deploy role and one GitHub environment per AWS account.
