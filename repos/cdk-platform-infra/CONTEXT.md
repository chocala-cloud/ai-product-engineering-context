---
type: reference
scope: repo:cdk-platform-infra
section_path: arc42/§1-§5
last_updated: 2026-10-12
status: needs-review
tags:
  [cdk-platform-infra, platform, cdk, python, uv, route53, dns, ssm, context]
related_docs:
  [
    repos/cdk-platform-infra/patterns/platform-stack.md,
    infrastructure/dns-hosted-zones.md,
    infrastructure/aws-accounts-and-environments.md,
    infrastructure/ci-cd-github-actions.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-001-separate-aws-accounts-per-environment.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md,
    repos.md,
    CONTRIBUTING.md,
  ]
---

# CONTEXT.md — cdk-platform-infra

> `status` is `needs-review`: AI-drafted from the code on 2026-09-27, SSM names updated on 2026-10-08 to
> the producer-repository scheme the author decided that day; AI-drafted again on 2026-10-12 from AVL-2
> (merged on `main` as `b508590`: `PlatformGlobal-<env-slug>` with the wildcard certificate, the `.orca/`
> worktree scripts) and from branch `feat/AVL-3-cognito-setup` (`411c19a`, **unmerged**, declared the
> standard by the author: the environment slug), with the stacks and parameters read from both accounts
> that day; awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.

Repository root: `${AVILA_REPOS_ROOT}/cdk-platform-infra`.

Implementation-level guidance for the **shared platform base** of the avila-labs subscriptions platform,
written in **AWS CDK v2 with Python 3.13** (not TypeScript like `web-subscriptions`): everything more
than one repository depends on and no application should own — the Route 53 hosted zones and their
delegation and the ACM wildcard certificates today; the Cognito User Pool and the Amplify WAF web ACL as
the next steps — published to other repositories only through SSM Parameter Store
([`patterns/cross-repo-infrastructure-contracts.md`](../../patterns/cross-repo-infrastructure-contracts.md)).
Only the non-inferable is recorded here (ADR-009); the repository's own
`${AVILA_REPOS_ROOT}/cdk-platform-infra/README.md` and the enforceable rule file
`${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/cdk-python.md` are the first sources for anything
else. The mechanism of the stacks is in [`patterns/platform-stack.md`](patterns/platform-stack.md).

**State on 2026-10-12:** `main` at `b508590` (AVL-1, then AVL-2 merged on 2026-10-09); branch
`feat/AVL-3-cognito-setup` two commits ahead (`411c19a`), which this document treats as the standard at
the author's request although it is not merged. Two stacks per account, built by
`${AVILA_REPOS_ROOT}/cdk-platform-infra/app.py` and named with the environment slug:

- **`Platform-<env-slug>`** in `eu-west-1` **imports** the hosted zone of its account by ID (the zones
  were created by hand — [ADR-011](../../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)),
  creates in prod the NS record delegating `dev.chocala.cloud` to the dev account, and publishes
  `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id` and `…/dns/zone-name`.
- **`PlatformGlobal-<env-slug>`** in `us-east-1` (AVL-2) creates the **ACM wildcard certificate** for
  `*.<zone>` plus the apex, DNS-validated in the imported zone, and publishes its ARN at
  `/avila-labs/<env-slug>/cdk-platform-infra/acm/wildcard-certificate-arn`
  (`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_global_stack.py`).

Each environment is declared in `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py`
with `env` (`DEVELOPMENT` / `PRODUCTION`, also the `Environment` tag) and `env_slug` (`development` /
`production`), validated to be the lowercase of `env`; the slug builds stack names, SSM paths and secret
names. Termination protection is on for `production`. **All four stacks are deployed** — read from the
accounts on 2026-10-12: `Platform-development`, `PlatformGlobal-development`, `Platform-production` and
`PlatformGlobal-production` are `CREATE_COMPLETE`, recreated that day after the `-dev` / `-prod` stacks
were deleted, and the three parameters exist in each account (the DNS pair in `eu-west-1`, the
certificate ARN in `us-east-1`). They are deployed from a workstation; there is no deploy workflow in this
repository yet. The `README.md` at the root still says "project base only — an empty
`CdkPlatformInfraStack`": it is stale. Everything else the platform is meant to own — in
`PlatformGlobal-<env-slug>`: the Amplify web ACL and IP sets, and the web entry's origin secret `avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify` in Secrets Manager with
a replica in `eu-west-1`, its name published by `Platform-<env-slug>` at
`/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-secret-name` — decided 2026-10-08), the
Cognito User Pool with its managed-login domains, a `GithubAccess-<env-slug>` stack with the OIDC deploy role
— is **planned** in the author's git-ignored design notes and has no code.

## Commands

Toolchain first, once per machine (`${AVILA_REPOS_ROOT}/cdk-platform-infra/mise.toml` pins `uv` and Node
22 — Node exists only to run the CDK CLI through `npx aws-cdk@2`; Python 3.13 comes from
`${AVILA_REPOS_ROOT}/cdk-platform-infra/.python-version`, read by `uv`):

```bash
mise trust && mise install
make install        # uv sync --all-groups + pre-commit install — from the main checkout only (see below)
direnv allow        # exports AWS_PROFILE=avila-labs-dev on cd
```

Everyday — every target is in `${AVILA_REPOS_ROOT}/cdk-platform-infra/Makefile`:

```bash
make check          # check-format (pre-commit on all files) + typecheck (mypy --strict) + test (pytest --cov, ≥90 %) + synth
make format         # ruff format + ruff check --fix
make test
make synth          # cdk synth --quiet — needs NO AWS credentials
```

Deploying — always `diff` first and read it; **prod before dev**, because the delegation record that
makes `dev.chocala.cloud` resolve lives in the prod stack (a future dev certificate validates through
public DNS and needs it):

```bash
aws sso login --profile avila-labs-prod && aws sso login --profile avila-labs-dev
make diff-prod      # cdk diff 'Platform*-production' --profile avila-labs-prod
make deploy-prod
make diff-dev       # cdk diff 'Platform*-development' --profile avila-labs-dev
make deploy-dev
```

Every Make target passes its profile explicitly; `.envrc` only sets the default for ad-hoc `aws` calls.
Verify a deploy with `aws ssm get-parameters-by-path --path /avila-labs/<env-slug> --recursive` in the right
account (and region: the certificate ARN is in `us-east-1`) and `dig NS dev.chocala.cloud @8.8.8.8 +short` for the delegation.

Adding a dependency: `uv add <pkg>` (`--group test` or `--group dev` when not runtime) and commit
`${AVILA_REPOS_ROOT}/cdk-platform-infra/uv.lock`. Never `pip install`.

## Conventions

The enforceable set lives in `${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/cdk-python.md`
(scoped by its `paths:` frontmatter to the `infra` and `tests` packages, `app.py`, `cdk.json` and `pyproject.toml`); the ones a
newcomer would not guess:

- **Synth is offline.** No `from_lookup`, no `Fn.import_value`, no context lookup, no environment
  variable read at synth: one `cdk synth` produces both environments from
  `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py`. Accounts, regions, zone IDs and
  the dev name servers live **only** there, as frozen dataclasses whose `__post_init__` raises
  `ValueError` on a bad value (a zone ID must match `Z[A-Z0-9]+`, so a placeholder cannot deploy; a
  delegation must be a strict subdomain with exactly four name servers). A new config field gets its
  validation and a test for the rejection.
- **Zones are imported, never created** — `HostedZone.from_hosted_zone_attributes` only
  ([ADR-011](../../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)); a test asserts zero
  `AWS::Route53::HostedZone`.
- **Linear stacks.** Each stack declares its resources top to bottom in the stack that owns them, with the
  SSM path written inline where the parameter is created
  (`f"/avila-labs/{environmentConfig.env_slug}/cdk-platform-infra/<area>/<name>"`, as the rule file states;
  stacks receive their configuration as the keyword argument `environmentConfig`)
  and the three tags as three `Tags.of(self).add(...)` lines. No helper modules for one-liners, no loops
  over tuples of (id, name, value), no builder per item; a custom construct only when the same shape is
  used in two or more places, with a one-line reason. The earlier `common.py` / `app_factory.py` /
  `parameters.py` helpers were removed on that rule (commit `b1008ad`).
- **Never change a deployed construct ID** when refactoring — CloudFormation would replace the resource.
  A refactor is proven by an **empty `make diff-prod`**.
- **Every published SSM path is pinned by an exact-name assertion** in the stack's test; renaming or
  removing one is a breaking change for its consumers (`/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn` is
  already read by `web-subscriptions`, before it exists here).
- **Stateful resources keep `RemovalPolicy.RETAIN` and deletion protection in every environment**; the
  first one will be the User Pool. CloudFront-scope resources (certificates for CloudFront or Cognito
  custom domains, `CLOUDFRONT` web ACLs) go only in `PlatformGlobalStack` (`us-east-1`). Stack names use
  the slug: `Platform-<env-slug>`, `PlatformGlobal-<env-slug>`.
- **Tests** mirror the `infra` package under `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra`, every module
  marked `pytestmark = pytest.mark.infra`. Stack tests build the app with
  `tests.support.cdk_app.create_app()` — which loads the feature flags from `cdk.json`, so the asserted
  template is the deployed one — and their config with `tests.support.factory.config.create_config()`
  (fake account, fake zone ID); only `test_environments.py` and `test_app.py` touch the real
  `environments`. Structured matchers only (`has_resource_properties`, `find_resources`,
  `resource_count_is`), never substring checks on rendered JSON; an absence is asserted with
  `resource_count_is(type, 0)` or by enumerating `find_resources`, never with `Match.not_` around
  `has_resource_properties` (which passes when any one resource matches). Coverage on the `infra` package ≥ 90 %.
- **Python:** the package is `infra` — never a module named `platform` (shadows the standard library);
  `mypy --strict` clean, a `# type: ignore[code]` carries a one-line reason on the same line; `ruff
format` and `ruff check` clean, line length 100 (`${AVILA_REPOS_ROOT}/cdk-platform-infra/pyproject.toml`).
- **Comments** only for a non-obvious constraint or workaround, one short line; rationale goes in the
  README — the same rule as `web-subscriptions`.
- **Commits** follow `type(AVL-###): Title` with the colon, e.g. `feat(AVL-1): add Platform stack with the
dev zone delegation` — the organisation convention of [`CONTRIBUTING.md`](../../CONTRIBUTING.md), which
  `web-subscriptions` also adopted in its AVL-4. Branches: `<type>/AVL-<n>-<short-kebab-summary>`, created
  by `${AVILA_REPOS_ROOT}/cdk-platform-infra/.orca/new-worktree.sh` (AVL-2). AVL-2 itself merged as a
  squash titled `Feat/avl 2 cognito setup (#1)`, outside that format.

## Forbidden

- **Never create a hosted zone** (`route53.HostedZone` / `PublicHostedZone`) — the zones are manual and
  imported; recreating one changes its name servers and silently breaks DNS at the registrar.
- **Never put an account ID, region, zone ID or name server outside `environments.py`.**
- **Never read configuration from environment variables or `.envrc` at synth time.**
- **Never use `CfnOutput(export_name=…)`** for a value another repository consumes — SSM only. Values
  between this repository's own stacks in different regions use `cross_region_references=True`.
- **Never run `make install` from a worktree** — the pre-commit hook is shared by every worktree
  and pinned to the venv that installed it; use `uv sync --all-groups` there (the `.orca/` setup script does).
- **Never add AWS access keys**; SSO profiles `avila-labs-dev` and `avila-labs-prod` only, and a PROD
  command always carries `--profile avila-labs-prod`.
- **Never deploy dev before prod on a change that touches the delegation or a DNS-validated
  certificate.**
- Never commit `.env*`, `dotenvs/` or `docs/` — all git-ignored; `docs/` holds the author's local
  specs and learning notes and is copied into each worktree, never versioned.

## Non-standard Tooling

- **`uv`** manages the environment (`[tool.uv] package = false`, groups `test` and `dev` installed by
  default); `${AVILA_REPOS_ROOT}/cdk-platform-infra/cdk.json` runs the app as `uv run python app.py`
  and carries the recommended CDK feature flags, which the test helper reloads.
- **The CDK CLI is not a project dependency**: the Makefile pins `CDK := npx --yes aws-cdk@2`; CI does the
  same with Node 22 (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.github/workflows/ci.yml`).
- **pre-commit** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.pre-commit-config.yaml`): basic hooks, `ruff
check --fix`, `ruff format`, and Prettier for YAML, JSON and Markdown. `make check-format` runs it on all
  files; CI runs it with `--show-diff-on-failure`.
- **Worktrees** (AVL-2): `${AVILA_REPOS_ROOT}/cdk-platform-infra/.orca/new-worktree.sh` creates a
  `<type>/AVL-<n>-<summary>` branch under `.development/worktrees/` and runs
  `${AVILA_REPOS_ROOT}/cdk-platform-infra/.orca/setup-worktree.sh`, which copies the local-only files
  (`docs/`, env files, Claude config) from the main checkout and installs the toolchain with mise and uv.
  The earlier Conductor settings are removed on branch `feat/AVL-3-cognito-setup`.
- **direnv** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.envrc`) resets `AWS_PROFILE=avila-labs-dev` even if
  the shell exported another profile, and sources a git-ignored `.envrc.local`.
- The reference implementation the author built first — with the old helper style and without CI —
  is kept as the local tag `solution/foundation`; compare against it only knowing that difference.

## Open questions for the curator

1. The root `README.md` describes the repository as an empty base; it should describe the deployed
   `Platform-<env-slug>` stack and the SSM contract.
2. The planned resources and parameters (the web ACL in `PlatformGlobal-<env-slug>`, the User Pool,
   `GithubAccess-<env-slug>`, `/avila-labs/<env-slug>/cdk-platform-infra/cognito/*`) exist only in the
   author's git-ignored spec of 2026-09-24; the names this repository recorded in
   [`patterns/cross-repo-infrastructure-contracts.md`](../../patterns/cross-repo-infrastructure-contracts.md)
   are taken from it and are not yet asserted by any test.
3. Deploys are local, by the platform owner, from a workstation; the spec plans `deploy-dev.yml` and
   `deploy-prod.yml` workflows and a `GithubAccess-<env-slug>` stack. Until then this repository has **no
   GitHub environment, no deploy role and no tag ruleset** (rulesets would need a paid GitHub plan) — see
   [`infrastructure/ci-cd-github-actions.md`](../../infrastructure/ci-cd-github-actions.md).
4. Branch `feat/AVL-3-cognito-setup` is named for Cognito but, at `411c19a`, holds only the environment
   slug rename and the Conductor removal; the User Pool is still to come. Its stacks are already deployed
   from the branch — merge it, or a deploy from `main` would recreate the `-dev` / `-prod` stacks.
