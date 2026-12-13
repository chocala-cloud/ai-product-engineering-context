---
type: reference
scope: repo:cdk-platform-infra
section_path: arc42/§1-§5
last_updated: 2026-12-13
status: needs-review
tags:
  [
    cdk-platform-infra,
    platform,
    cdk,
    python,
    uv,
    route53,
    dns,
    cognito,
    waf,
    ssm,
    context,
  ]
related_docs:
  [
    repos/cdk-platform-infra/patterns/platform-stack.md,
    infrastructure/dns-hosted-zones.md,
    infrastructure/aws-accounts-and-environments.md,
    infrastructure/ci-cd-github-actions.md,
    integrations/amazon-cognito.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-001-separate-aws-accounts-per-environment.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-010-waf-per-entry.md,
    decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md,
    repos.md,
    CONTRIBUTING.md,
  ]
---

# CONTEXT.md — cdk-platform-infra

> `status` is `needs-review`: AI-drafted from the code on 2026-09-27; AI-drafted again from the merged
> code on `main` for AVL-2, AVL-3 and AVL-4 on 2026-10-12 (HEAD `10afadc`), with the stacks, parameters,
> secrets, user pools and SES identities read from both accounts that day; awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.
>
> Updated on 2026-11-20 from the merged code for AVL-27 (`c480078`) and the removal of `person.created`
> by AVL-21 in `cdk-modulith-core`; and on 2026-11-22 from the merged code for AVL-26 (`4a7036f`: Cognito
> email through SES, the sender domain's DNS records, `PlatformCloudWatch-<env-slug>`); and on
> 2026-12-01 from the merged code for AVL-47 (`d89e9fb`: tooling, architecture contracts and rules aligned
> with `cdk-modulith-core`), for AVL-49. Which tag production runs is the repository's release tags'
> answer, not this document's (ADR-018).
>
> Updated on 2026-12-13 from the merged code for AVL-56 (`2ed7296`, `8a18c32`) and the production deploy
> role read from IAM that day: production deploys wait for the owner's approval.

Repository root: `${AVILA_REPOS_ROOT}/cdk-platform-infra`.

Implementation-level guidance for the **shared platform base** of the avila-labs subscriptions platform,
written in **AWS CDK v2 with Python 3.14** (not TypeScript like `web-subscriptions`): everything more
than one repository depends on and no application should own — the Route 53 hosted zones and their
delegation, the ACM wildcard certificates, the Cognito User Pool with its managed-login domains, and the
Amplify WAF web ACL with the web entry's origin secret — published to other repositories only through SSM
Parameter Store ([`patterns/cross-repo-infrastructure-contracts.md`](../../patterns/cross-repo-infrastructure-contracts.md)).
Only the non-inferable is recorded here (ADR-009); the repository's own
`${AVILA_REPOS_ROOT}/cdk-platform-infra/CLAUDE.md` (layout, commands, where each rule lives) and its rule
files under `${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules` are the first sources for anything
else. The mechanism of the stacks is in [`patterns/platform-stack.md`](patterns/platform-stack.md).

**State on 2026-10-12:** `main` at `10afadc`. Since the bootstrap (AVL-1) three tickets merged —
**AVL-2** (`b508590`): `PlatformGlobal-<env-slug>` with the wildcard certificate, worktree scripts;
**AVL-3** (`53ace47`): the environment slug, the Amplify web ACL and the origin-verify secret behind
configuration switches; **AVL-4** (`5126a85`, `10afadc`): the rules and skills for AI-assisted
development, complexity and mutation tooling, the configuration split into one module per type, and the
Cognito User Pool in its own `PlatformAuth-<env-slug>` stack. Three stacks per account, built by
`${AVILA_REPOS_ROOT}/cdk-platform-infra/app.py` and named with the environment slug
(`development` / `production`):

- **`Platform-<env-slug>`** (`eu-west-1`) imports the hosted zone, writes the NS delegation of
  `dev.chocala.cloud` in prod, and publishes the DNS parameters and the two web-entry parameters
  `waf/origin-verify-secret-name` and `waf/origin-verify-mode`.
- **`PlatformGlobal-<env-slug>`** (`us-east-1`) creates the ACM wildcard certificate, the origin-verify
  secret `avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify` (generated, replicated to
  `eu-west-1`, retained) and — only when `waf.enabled` — the Amplify web ACL with its IP sets, publishing
  `waf/amplify-web-acl-arn`.
- **`PlatformAuth-<env-slug>`** (`eu-west-1`) creates the Cognito User Pool `chocala-<env-slug>` with a
  prefix domain and, behind `custom_domain_enabled`, the custom domain `auth.<zone>` on the wildcard
  certificate, plus the SES domain identity of the zone, and publishes the four `cognito/*` parameters.

**Since 2026-10-12** (`main` at `809bcdd` on 2026-11-17; read from the code, not from the accounts):

- **AVL-5** (`300bc80`, 2026-11-08) added a fourth stack, **`PlatformBus-<env-slug>`** (`eu-west-1`): the
  platform event bus `chocala-web-event-bus-<env-slug>`, a classic EventBridge custom bus because
  EventBridge Pipes cannot target the newer kind. It publishes
  `/avila-labs/<env-slug>/cdk-platform-infra/events/bus-arn`, read by `cdk-modulith-core` to put and
  route domain events (`person.created`) until AVL-21 removed that event on 2026-11-20; nothing reads it
  or publishes on the bus today.
- **AVL-5** (`015baff`, the same day) renamed the User Pool's construct to `ChocalaWebUserPool`. A new
  logical ID makes CloudFormation create a **new** pool and orphan the old one (`RETAIN`), so both
  managed-login domains were replaced and `cognito/user-pool-id`, `cognito/user-pool-arn` and
  `cognito/issuer-url` changed value; every reader (`cdk-modulith-core`, `cdk-bff-subscriptions`)
  redeploys to pick them up. Nothing in the code migrates users from the old pool to the new one.
- **AVL-41** (`809bcdd`) moved new worktrees to `.development/worktrees/<project>/<branch>`.
- **AVL-27** (`c480078`, 2026-11-17) added continuous delivery: `GithubAccessPlatform-<env-slug>`
  imports the account's GitHub OIDC provider by ARN and creates `github-deploy-cdk-platform-infra` and
  `github-diff-cdk-platform-infra`; the workflows run a `cdk diff` on every pull request, deploy dev on
  every push to `main` and production from a `v*.*.*` tag the owner pushes, with
  `--require-approval destructive` ([`infrastructure/ci-cd-github-actions.md`](../../infrastructure/ci-cd-github-actions.md)).
- **AVL-26** (`4a7036f`, 2026-11-22) sends Cognito's email **through SES in both environments**
  (`cognito.ses_email_enabled` on), from `Chocala <no-reply@<zone>>`. The SES identity gets the custom
  MAIL FROM domain `mail.<zone>`, whose MX and SPF records CDK writes, and the zone publishes DMARC
  (`_dmarc.<zone>`, `p=quarantine`); DKIM was already verified. Production has SES production access
  (granted 2026-11-21, 50,000 emails a day); development stays in the SES **sandbox**, so it delivers only
  to verified addresses. The user pool delivers its `userNotification` errors to a vended log group, and a
  fifth stack, **`PlatformCloudWatch-<env-slug>`**, draws the `platform-email-<env-slug>` dashboard (SES
  sends, deliveries, bounces, complaints, rejects and their rates, and the Cognito email errors). The owner
  chose a dashboard over an alarm. The pull request leaves the DNS records' status and the SES metric
  names to verify after the deploy; neither was read here.
- **AVL-47** (`d89e9fb`, 2026-11-22) aligned the tooling and the rules with `cdk-modulith-core` without
  changing a stack: Python 3.14, one configuration file per tool, ruff at line length 150, import-linter
  contracts behind `make lint-arch`, a branch-coverage floor of 100, and the two skills folded into the
  rules (see _Commands_ and _Conventions_). The pull request compared all twelve synthesised templates:
  only the CDK metadata's Python version differs.
- **AVL-56** (`2ed7296`, `8a18c32`, 2026-12-07) applied
  [ADR-022](../../decisions/ADR-022-production-releases-approved-by-the-owner.md): _Deploy PROD_'s deploy
  job runs in the GitHub environment `production`, which waits for the owner's approval and accepts only
  `v*.*.*` tags, and the production deploy role trusts only that environment's subject and the owner's
  actor ID, no longer the tag's ref (`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py`).
  The owner deployed `GithubAccessPlatform-production` by hand; IAM showed that trust on 2026-12-13.

**Deployed — read from both accounts on 2026-10-12:** the six stacks exist (`UPDATE_COMPLETE`); the
`cognito/domain` parameter is `auth.dev.chocala.cloud` / `auth.chocala.cloud` (custom domain on in both);
the SES identities of both zones are verified; the origin-verify secret exists in `us-east-1` with its
`eu-west-1` replica; `waf/origin-verify-mode` is `off` in both; **no web ACL exists** — `waf.enabled` is
off in both environments, so `waf/amplify-web-acl-arn` is not published yet. On that date the stacks were
deployed by the owner from a workstation; since AVL-27 GitHub Actions deploys them. Since AVL-47 the
root `README.md` describes the platform and its commands; before, it called the repository an empty base.

## Commands

Toolchain first, once per machine (`${AVILA_REPOS_ROOT}/cdk-platform-infra/mise.toml` pins Python 3.14,
`uv` and Node 22 — Node exists only to run the CDK CLI through `npx aws-cdk@2`;
`${AVILA_REPOS_ROOT}/cdk-platform-infra/.python-version` says 3.14 too, for `uv`):

```bash
mise trust && mise install
make install        # uv sync --all-groups + pre-commit install — from the main checkout only (see below)
direnv allow        # exports AWS_PROFILE=avila-labs-dev on cd
```

Everyday — every target is in `${AVILA_REPOS_ROOT}/cdk-platform-infra/Makefile`:

```bash
make check          # pre-commit on all files + mypy --strict + import-linter + complexipy + coverage + synth — as CI
make format         # ruff format + ruff check --fix
make test
make lint-arch      # import-linter: the contracts in .importlinter
make conventions    # complexipy: cognitive complexity of infra/ and app.py
make coverage       # the infra tests with the branch-coverage floor (100 %)
make mutation       # mutmut on infra/ (MUTANTS='infra.stacks.x*' to narrow)
make synth          # cdk synth --quiet — needs NO AWS credentials
```

GitHub Actions deploys dev on every push to `main` and production from a `v*.*.*` tag (AVL-27), once
the owner approves the run in the environment `production` (AVL-56). A replacement or a deletion fails
those runs, and the owner deploys it from a workstation — always `diff`
first and read it; **prod before dev**, because the delegation record that makes `dev.chocala.cloud`
resolve lives in the prod stack:

```bash
aws sso login --profile avila-labs-prod && aws sso login --profile avila-labs-dev
make diff-prod      # cdk diff 'Platform*-production' --profile avila-labs-prod
make deploy-prod
make diff-dev       # cdk diff 'Platform*-development' --profile avila-labs-dev
make deploy-dev
```

The `Platform*` selector picks every platform stack of an environment (five since AVL-26), and not
`GithubAccessPlatform-<env-slug>`. Every Make target passes its profile
explicitly; `.envrc` only sets the default for ad-hoc `aws` calls. Verify a deploy with
`aws ssm get-parameters-by-path --path /avila-labs/<env-slug> --recursive` in the right account and
region (the certificate ARN is in `us-east-1`, the rest in `eu-west-1`) and
`dig NS dev.chocala.cloud @8.8.8.8 +short` for the delegation.

Adding a dependency: `uv add <pkg>` (`--group test` or `--group dev` when not runtime) and commit
`${AVILA_REPOS_ROOT}/cdk-platform-infra/uv.lock`. Never `pip install`.

## Conventions

Since AVL-4 the conventions live in topic rule files under
`${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules`, each scoped by its `paths:` frontmatter (the
former single `cdk-python.md` is gone), indexed by area in
`${AVILA_REPOS_ROOT}/cdk-platform-infra/CLAUDE.md`. AVL-47 (`d89e9fb`) removed the two skills,
`develop-infra-change` and `generate-infra-tests`, because `cdk-modulith-core` keeps everything in rules:
`${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/testing-strategy.md` now holds the run protocol, the
mutation procedure and the tests each change ships with. The ones a newcomer would not guess:

- **Synth is offline** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/cdk-synth.md`). No
  `from_lookup`, no `Fn.import_value`, no context lookup, no environment variable read at synth: one
  `cdk synth` produces both environments. Zones are imported by ID — `from_hosted_zone_attributes`, or
  `PublicHostedZone.from_public_hosted_zone_attributes` where a construct needs a public zone (the SES
  DKIM records) — and never created
  ([ADR-011](../../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)).
- **Configuration is one frozen dataclass per type**
  (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/environment-config.md`): `ZoneConfig`,
  `Delegation`, `WafConfig`, `CognitoConfig` and `EnvironmentConfig` each in its own module under
  `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config`, each validating itself in `__post_init__` (a bad
  value raises `ValueError` and has a rejection test). Accounts, regions, zone IDs and name servers live
  **only** in `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py`.
- **Feature switches are configuration**: `waf.enabled`, `waf.origin_verify` (`off` / `insert` /
  `enforce`), `cognito.custom_domain_enabled`, `cognito.ses_email_enabled` and
  `cognito.email_otp_enabled`; the validation forbids the inconsistent combinations (origin-verify without
  the web ACL, email OTP without SES).
- **Linear stacks** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/cdk-stack-style.md`): `__init__`
  shows the steps in order; a long feature may live in one private method that builds it whole (the web
  ACL is `_create_waf_amplify()`); no helpers for one-liners, no loops over tuples, no builder per item; a
  construct or helper only at the third occurrence of the same shape. Stacks take their configuration as
  the keyword argument `environment_config`.
- **Never change a deployed construct ID** when refactoring; logical IDs are pinned by tests, and a
  refactor is proven by an unchanged `make diff-prod`.
- **The SSM contract** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/ssm-contract.md`): paths
  written inline as `f"/avila-labs/{environment_config.env_slug}/cdk-platform-infra/<area>/<name>"`, each
  pinned by an exact-name assertion; never renamed or removed without updating consumers first. Since
  AVL-47 the rule lists every parameter the platform publishes with the repository that reads it.
- **Resources** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/cdk-resources.md`): stateful
  resources keep `RemovalPolicy.RETAIN` and deletion protection everywhere; CloudFront-scope resources go
  only in `PlatformGlobalStack`; the stateful User Pool is kept apart in `PlatformAuthStack`; three tags
  per stack (`Project`, `Environment` = `DEVELOPMENT|PRODUCTION`, `ManagedBy`).
- **Tests** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/testing-strategy.md`) mirror the
  `infra` package under `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra`;
  stack tests build the app with `tests.support.cdk_app.create_app()` and configs with the factories in
  `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/support/factory/config.py` (one function per type);
  structured matchers only; branch coverage of 100 %
  (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.coveragerc.toml`, raised from 90 % by AVL-47 to the real
  figure); `pytest-randomly` shuffles the order, and `mutmut` checks that the tests kill mutants.
- **Complexity is gated**: Ruff with `C901` (max complexity 10) and `PLR`, and `complexipy` (cognitive
  complexity at most 10, `${AVILA_REPOS_ROOT}/cdk-platform-infra/complexipy.toml`) in `make check` and CI.
- **Architecture is gated** (AVL-47): import-linter
  (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.importlinter`, `make lint-arch`, in `make check` and CI) keeps
  `infra.config` free of the CDK and of the stacks, keeps the stacks independent of each other (they meet
  only in `app.py`), and forbids `infra` from importing `tests`.
- **Working agreements for AI sessions**
  (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/workflow.md`): no commit, push or PR unless the
  owner asks; explicit paths when staging; never deploy (`deploy-prod` is the owner's); tests are written
  only after the owner approves the production `cdk diff`; everything written to GitHub is in English.
- **Python:** the package is `infra` — never a module named `platform`; `mypy --strict`, `ruff format`
  and `ruff check` clean, line length 150 (`${AVILA_REPOS_ROOT}/cdk-platform-infra/ruff.toml`, with the
  `N`, `ANN` and `S` rules since AVL-47).
- **Commits** follow `type(AVL-###): Title` (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/git.md`,
  the organisation convention of [`CONTRIBUTING.md`](../../CONTRIBUTING.md)); branches
  `<type>/AVL-<n>-<short-kebab-summary>`, created by
  `${AVILA_REPOS_ROOT}/cdk-platform-infra/.orca/new-worktree.sh`. Squash merges of pull requests keep
  GitHub's default title (`Feat/avl 2 cognito setup (#1)`, `feat(AVL-3): amplify waf setup (#2)`).

## Forbidden

- **Never create a hosted zone** (`route53.HostedZone` / `PublicHostedZone`) — the zones are manual and
  imported; recreating one changes its name servers and silently breaks DNS at the registrar.
- **Never put an account ID, region, zone ID or name server outside `environments.py`.**
- **Never read configuration from environment variables or `.envrc` at synth time.**
- **Never use `CfnOutput(export_name=…)`** for a value another repository consumes — SSM only. Values
  between this repository's own stacks in different regions use `cross_region_references=True` (the
  wildcard certificate reaches `PlatformAuth` that way).
- **Never deploy as an AI session**, and never deploy dev before prod on a change that touches the
  delegation or a DNS-validated certificate.
- **Never run `make install` from a worktree** — the pre-commit hook is shared by every worktree and
  pinned to the venv that installed it; use `uv sync --all-groups` there (the `.orca/` setup script does).
- **Never add AWS access keys**; SSO profiles `avila-labs-dev` and `avila-labs-prod` only, and a PROD
  command always carries `--profile avila-labs-prod`.
- Never commit `.env*`, `dotenvs/` or `docs/` — all git-ignored; `docs/` holds the author's local specs
  and learning notes, never versioned.

## Non-standard Tooling

- **`uv`** manages the environment (groups `test` and `dev` installed by default);
  `${AVILA_REPOS_ROOT}/cdk-platform-infra/cdk.json` runs the app as `uv run python app.py` and carries the
  recommended CDK feature flags, which the test helper reloads.
- **The CDK CLI is not a project dependency**: the Makefile pins `CDK := npx --yes aws-cdk@2`; CI does the
  same with Node 22 (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.github/workflows/ci.yml`, which also runs
  import-linter and `complexipy`).
- **One configuration file per tool** (AVL-47): `ruff.toml`, `mypy.ini`, `pytest.toml`,
  `.coveragerc.toml` and `complexipy.toml` at the root, as in `cdk-modulith-core`;
  `${AVILA_REPOS_ROOT}/cdk-platform-infra/pyproject.toml` keeps the project, its dependency groups and the `uv` and `mutmut` settings.
- **`complexipy`** (cognitive complexity), **import-linter** (architecture contracts) and **`mutmut`**
  (mutation testing, one child process because parallel forks share the jsii Node process) are dev
  dependencies with Make targets.
- **pre-commit** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.pre-commit-config.yaml`): basic hooks, `ruff
check --fix`, `ruff format`, Prettier for YAML, JSON and Markdown, actionlint and zizmor for the
  workflows, and three local checks: only the production deploy sets `environment:`
  (`no-workflow-environment`, since an environment replaces the ref in the OIDC subject and no role
  trusts any other), the production deploy sets `environment: production`
  (`production-deploy-waits-for-approval`, AVL-56), and every deploy workflow carries
  `--require-approval destructive`.
- **Worktrees**: `${AVILA_REPOS_ROOT}/cdk-platform-infra/.orca/new-worktree.sh` creates a
  `<type>/AVL-<n>-<summary>` branch under `.development/worktrees/` and runs
  `${AVILA_REPOS_ROOT}/cdk-platform-infra/.orca/setup-worktree.sh`, which copies the local-only files
  (`docs/`, env files, Claude config) and installs the toolchain with mise and uv.
- **direnv** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.envrc`) sets `AWS_PROFILE=avila-labs-dev` and
  sources a git-ignored `.envrc.local`.

## Open questions for the curator

1. The User Pool accepts **phone** as a sign-in alias, but `enable_sms_role=False` and SMS MFA is off, so
   a phone number cannot be verified by SMS; whether phone sign-in is meant for later is not recorded.
2. The Amplify web ACL differs from [ADR-010](../../decisions/ADR-010-waf-per-entry.md) as drafted (an IP
   **blocklist** instead of a dev allowlist, different rate limits, origin-verify modes); see that record.
