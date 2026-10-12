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
> the producer-repository scheme the author decided that day, and the planned WAF toggles added on
> 2026-10-12; awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.

Repository root: `${AVILA_REPOS_ROOT}/cdk-platform-infra`.

Implementation-level guidance for the **shared platform base** of the avila-labs subscriptions platform,
written in **AWS CDK v2 with Python 3.13** (not TypeScript like `web-subscriptions`): everything more
than one repository depends on and no application should own — the Route 53 hosted zones and their
delegation today; the Cognito User Pool, the wildcard certificates and the Amplify WAF web ACL as the
next steps — published to other repositories only through SSM Parameter Store
([`patterns/cross-repo-infrastructure-contracts.md`](../../patterns/cross-repo-infrastructure-contracts.md)).
Only the non-inferable is recorded here (ADR-009); the repository's own
`${AVILA_REPOS_ROOT}/cdk-platform-infra/README.md` and the enforceable rule file
`${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/cdk-python.md` are the first sources for anything
else. The mechanism of the one stack is in [`patterns/platform-stack.md`](patterns/platform-stack.md).

**State on 2026-09-27:** five commits (HEAD `f09e6cf`), clean working tree. One stack per account,
`Platform-<env-slug>` in `eu-west-1`, built by `${AVILA_REPOS_ROOT}/cdk-platform-infra/app.py`: it **imports**
the hosted zone of its account by ID (the zones were created by hand —
[ADR-011](../../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)), creates in prod the
NS record delegating `dev.chocala.cloud` to the dev account, and publishes `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id`
and `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-name` — at HEAD `f09e6cf`, and as deployed, still under
the earlier names `/avila-labs/<env>/dns/zone-id` and `…/zone-name`, which the 2026-10-08 scheme
renames ([`patterns/cross-repo-infrastructure-contracts.md`](../../patterns/cross-repo-infrastructure-contracts.md)). **Both stacks are deployed** — verified from the accounts on
2026-09-27: `Platform-prod` and `Platform-dev` (the names of that time; the code on branch
`feat/AVL-3-cognito-setup`, commit `411c19a`, names them `Platform-production` and `Platform-development`)
are `CREATE_COMPLETE` (termination protection on in prod),
the two parameters exist in each account, the delegation record is in the prod zone, and CloudTrail
shows both change sets executed from a workstation session, prod first (`make deploy-prod` then
`make deploy-dev`); there is no deploy workflow in this repository yet. The `README.md` at the root still says "project base only — an empty
`CdkPlatformInfraStack`": it is stale. Everything else the platform is meant to own —
`PlatformGlobal-<env-slug>` in `us-east-1` (ACM wildcard certificate, Amplify web ACL and IP sets, and the
web entry's origin secret `avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify` in Secrets Manager with
a replica in `eu-west-1`, its name published by `Platform-<env-slug>` at
`/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-secret-name` — decided 2026-10-08), the
Cognito User Pool with its managed-login domains, a `GithubAccess-<env-slug>` stack with the OIDC deploy role
— is **planned** in the author's git-ignored design notes and has no code.

**WAF cost toggles (decided 2026-10-12, planned, no code —
[ADR-010](../../decisions/ADR-010-waf-per-entry.md)).** Two per-environment settings, both off in dev and
prod to begin with:

- **`waf.enabled`.** On, it creates the Amplify web ACL in `PlatformGlobal-<env-slug>`, with its blocklist IP
  sets, its per-IP rate limit and the AWS managed rule groups. It also publishes
  `/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn`. Off, nothing WAF-related exists.
- **The origin-verify mode, `off | insert | enforce`.** It requires `waf.enabled` unless it is `off`.
  `insert` and `enforce` make the ACL's default Allow action insert `x-amzn-waf-origin-verify` and add the
  anti-spoofing rule at priority 0. `Platform-<env-slug>` publishes the mode at
  `/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-mode`, and `bff-web`'s authorizers enforce
  the header only on `enforce`.

The origin secret and `/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-secret-name` exist whatever
the toggles say. A deleted Secrets Manager secret keeps its name reserved for 7–30 days, which would
make re-enabling fail. There is no dev IP allowlist: dev is gated by `web-subscriptions`' Amplify basic
auth.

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
account and `dig NS dev.chocala.cloud @8.8.8.8 +short` for the delegation.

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
  SSM path written inline where the parameter is created (`f"/avila-labs/{config.env_slug}/cdk-platform-infra/<area>/<name>"`: the producer-repository scheme of
  2026-10-08 with the environment slug of 2026-10-12, as on branch `feat/AVL-3-cognito-setup`, commit
  `411c19a`, where `EnvironmentConfig` carries `env` (`DEVELOPMENT|PRODUCTION`, the `Environment` tag)
  and `env_slug` (`development|production`, validated to be its lowercase); the rule file may still
  show an earlier form)
  and the three tags as three `Tags.of(self).add(...)` lines. No helper modules for one-liners, no loops
  over tuples of (id, name, value), no builder per item; a custom construct only when the same shape is
  used in two or more places, with a one-line reason. The earlier `common.py` / `app_factory.py` /
  `parameters.py` helpers were removed on that rule (commit `b1008ad`).
- **Never change a deployed construct ID** when refactoring — CloudFormation would replace the resource.
  A refactor is proven by an **empty `make diff-prod`**.
- **Every published SSM path is pinned by an exact-name assertion** in the stack's test; renaming or
  removing one is a breaking change for its consumers (`/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn` is
  already read by `web-subscriptions`, before it exists here; once it exists, it is published only
  while `waf.enabled` is on).
- **Stateful resources keep `RemovalPolicy.RETAIN` and deletion protection in every environment**; the
  first one will be the User Pool. CloudFront-scope resources (certificates for CloudFront or Cognito
  custom domains, `CLOUDFRONT` web ACLs) go only in the planned `PlatformGlobalStack` (`us-east-1`).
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
dev zone delegation` — the organisation convention of [`CONTRIBUTING.md`](../../CONTRIBUTING.md), unlike
  `web-subscriptions`, whose hook documents the no-colon form. Branches:
  `<type>/AVL-<n>-<short-kebab-summary>` (generated by the Conductor rename prompt, whose settings file
  is local-only since commit `04d4407` on branch `feat/AVL-3-cognito-setup`).

## Forbidden

- **Never create a hosted zone** (`route53.HostedZone` / `PublicHostedZone`) — the zones are manual and
  imported; recreating one changes its name servers and silently breaks DNS at the registrar.
- **Never put an account ID, region, zone ID or name server outside `environments.py`.**
- **Never read configuration from environment variables or `.envrc` at synth time.**
- **Never use `CfnOutput(export_name=…)`** for a value another repository consumes — SSM only. Values
  between this repository's own stacks in different regions use `cross_region_references=True`.
- **Never run `make install` from a Conductor worktree** — the pre-commit hook is shared by every worktree
  and pinned to the venv that installed it; use `uv sync --all-groups` there.
- **Never add AWS access keys**; SSO profiles `avila-labs-dev` and `avila-labs-prod` only, and a PROD
  command always carries `--profile avila-labs-prod`.
- **Never deploy dev before prod on a change that touches the delegation or a DNS-validated
  certificate.**
- **Never switch `waf.enabled` off while `web-subscriptions` still has its own `waf.enabled` on**. Its
  association reads the ARN parameter and references the ACL. Switching on goes the other way: the
  platform first.
- **Never move the origin-verify mode more than one step at a time** (`off` ↔ `insert` ↔ `enforce`).
  Never leave `enforce` before `bff-web` has redeployed with `insert`, or every web API request is
  refused. Never delete the origin secret to save cost.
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
- **Worktrees:** `${AVILA_REPOS_ROOT}/cdk-platform-infra/.orca/setup-worktree.sh` (run by Orca, or by
  `${AVILA_REPOS_ROOT}/cdk-platform-infra/.orca/new-worktree.sh` after `git worktree add`) copies the
  local-only `docs/`, `dotenvs/`, `.claude`, `.conductor` and env files from the main checkout into each
  worktree and installs the toolchain with `mise`. The Conductor settings file was tracked until commit
  `04d4407` on branch `feat/AVL-3-cognito-setup` and is local-only from then on.
- **direnv** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.envrc`) resets `AWS_PROFILE=avila-labs-dev` even if
  the shell exported another profile, and sources a git-ignored `.envrc.local`.
- The reference implementation the author built first — with the old helper style and without CI —
  is kept as the local tag `solution/foundation`; compare against it only knowing that difference.

## Open questions for the curator

1. The root `README.md` describes the repository as an empty base; it should describe the deployed
   `Platform-<env-slug>` stack and the SSM contract.
2. The planned stacks and parameters (`PlatformGlobal-<env-slug>`, the User Pool, `GithubAccess-<env-slug>`,
   `/avila-labs/<env-slug>/cdk-platform-infra/acm/*`, `/avila-labs/<env-slug>/cdk-platform-infra/cognito/*`) exist only in the author's git-ignored spec of
   2026-09-24; the names this repository recorded in
   [`patterns/cross-repo-infrastructure-contracts.md`](../../patterns/cross-repo-infrastructure-contracts.md)
   are taken from it and are not yet asserted by any test.
3. Deploys are local, by the platform owner, from a workstation; the spec plans `deploy-dev.yml` and
   `deploy-prod.yml` workflows and a `GithubAccess-<env-slug>` stack. Until then this repository has **no
   GitHub environment, no deploy role and no tag ruleset** — see
   [`infrastructure/ci-cd-github-actions.md`](../../infrastructure/ci-cd-github-actions.md).
