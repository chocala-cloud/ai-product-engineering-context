---
type: pattern
scope: repo:cdk-platform-infra
section_path: arc42/§8-crosscutting
last_updated: 2026-10-12
status: needs-review
tags:
  [
    cdk-platform-infra,
    cdk,
    python,
    cloudformation,
    route53,
    dns,
    delegation,
    ssm,
    infrastructure-as-code,
  ]
related_docs:
  [
    repos/cdk-platform-infra/CONTEXT.md,
    infrastructure/dns-hosted-zones.md,
    infrastructure/aws-accounts-and-environments.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-001-separate-aws-accounts-per-environment.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md,
    repos/web-subscriptions/patterns/cdk-web-stack.md,
  ]
---

# Pattern: The `PlatformStack` and `PlatformGlobalStack` — how the platform repository turns one configuration into its stacks per account

> `status` is `needs-review`: AI-drafted from the code on 2026-09-27 (HEAD `f09e6cf`), SSM names updated
> to the 2026-10-08 scheme; AI-drafted again on 2026-10-12 from AVL-2 (merged, `b508590`:
> `PlatformGlobalStack`) and branch `feat/AVL-3-cognito-setup` (`411c19a`, unmerged, declared the standard
> by the author: the environment slug); awaiting a named human's curation (ADR-015). Verify every claim
> below before relying on it.

## Summary

The mechanism by which `${AVILA_REPOS_ROOT}/cdk-platform-infra` turns one validated configuration object
per environment into two CloudFormation stacks in that account: `Platform-<env-slug>` in `eu-west-1`
(DNS delegation and the DNS contract) and `PlatformGlobal-<env-slug>` in `us-east-1` (CloudFront-scope
resources — today the ACM wildcard certificate). It is the Python counterpart of the web repository's
mechanism ([`repos/web-subscriptions/patterns/cdk-web-stack.md`](../../web-subscriptions/patterns/cdk-web-stack.md))
with two differences worth knowing: the stacks **import** a hosted zone that was created by hand instead
of creating resources from nothing, and the code is deliberately **linear** — no constructs, no helpers,
every resource and every SSM path written where it is created. The resulting topology (zones,
delegation, registrar) is described in [`infrastructure/dns-hosted-zones.md`](../../../infrastructure/dns-hosted-zones.md).

## How It Works Here

**Entry point.** `${AVILA_REPOS_ROOT}/cdk-platform-infra/app.py` exposes `build_app()`, which iterates the
`environments` map and, per environment, instantiates `PlatformGlobalStack` as
`PlatformGlobal-<env-slug>` pinned to the account and `us-east-1` (`GLOBAL_REGION`), and `PlatformStack`
as `Platform-<env-slug>` pinned to the account and `eu-west-1`; both receive the configuration as the
keyword argument `environmentConfig` and carry termination protection derived from the slug
(`production` only). `cdk synth` runs the file as a script; tests import `build_app()` instead. The script
uses a bare `App()` on purpose — the CLI injects the `cdk.json` context when it runs it — whereas stack
tests build their app with `tests.support.cdk_app.create_app()`, which loads the same feature flags so the
asserted template is the deployed one. The Makefile selects stacks with `Platform*-development` /
`Platform*-production`, so both stacks of an environment deploy together.

**Single source of per-environment values.**
`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py` defines three frozen dataclasses
— `Delegation` (a child zone name and its four name servers), `ZoneConfig` (zone ID, zone name, the
delegations it publishes) and `EnvironmentConfig` (`env`, `env_slug`, account, region, zone) — each
validating itself in `__post_init__`: a zone ID must match `Z[A-Z0-9]+` so a placeholder can never reach
a deploy, domain names are lowercase without a trailing dot, a delegation is a strict subdomain of its
parent and has exactly four name servers (a pasted trailing dot is tolerated), and `env_slug` must be the
lowercase of `env`. The map is keyed by the environment name: `DEVELOPMENT` (slug `development`) imports
`dev.chocala.cloud`; `PRODUCTION` (slug `production`) imports `chocala.cloud` and delegates
`dev.chocala.cloud` to the dev zone's name servers, which are constants in the same file. The slug builds
stack names, SSM paths and secret names; the upper-case name is the `Environment` tag. The zone IDs and
the dev name servers are configuration, not secrets; the prod zone's name servers are not in the code at
all — they live at the registrar.

**`PlatformStack`** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py`), top to bottom:

1. `HostedZone.from_hosted_zone_attributes(zone_id, zone_name)` — the zone is **imported**, never
   created ([ADR-011](../../../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)); a test
   asserts zero `AWS::Route53::HostedZone`.
2. One `route53.NsRecord` per delegation (`Delegation-<index>`, TTL two days) — present only in prod,
   where it is the record that makes `dev.chocala.cloud` resolve from the internet.
3. Two `ssm.StringParameter`s, `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id` and
   `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-name`, with the path written inline — the published
   contract ([`patterns/cross-repo-infrastructure-contracts.md`](../../../patterns/cross-repo-infrastructure-contracts.md)).
4. Three tags, `Project=cdk-platform-infra`, `Environment=DEVELOPMENT|PRODUCTION`, `ManagedBy=cdk`.

**`PlatformGlobalStack`** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_global_stack.py`,
AVL-2), top to bottom:

1. The same zone, imported by ID.
2. An `acm.Certificate` for `*.<zone>` with the apex as a subject alternative name, validated by DNS in
   the imported zone — CloudFront-scope, hence `us-east-1`; it is meant for the Cognito custom domain
   `auth.<zone>` and any CloudFront distribution.
3. One `ssm.StringParameter`, `/avila-labs/<env-slug>/cdk-platform-infra/acm/wildcard-certificate-arn`,
   in `us-east-1`.
4. The same three tags.

```mermaid
flowchart TB
  env["environments.py<br/>DEVELOPMENT · PRODUCTION (env + env_slug)<br/>zone id · zone name · delegations"] --> app["app.py build_app()<br/>two stacks per account"]
  app --> prod["Platform-production (eu-west-1)"]
  app --> prodG["PlatformGlobal-production (us-east-1)"]
  app --> dev["Platform-development (eu-west-1)"]
  app --> devG["PlatformGlobal-development (us-east-1)"]
  zoneP["Route 53 zone chocala.cloud<br/>(created by hand)"] -. imported by ID .-> prod
  zoneP -. imported by ID .-> prodG
  zoneD["Route 53 zone dev.chocala.cloud<br/>(created by hand)"] -. imported by ID .-> dev
  zoneD -. imported by ID .-> devG
  prod --> ns["NS dev.chocala.cloud → dev zone name servers<br/>TTL 2 days"]
  prod --> ssmP["SSM /avila-labs/production/cdk-platform-infra/dns/zone-id · zone-name"]
  dev --> ssmD["SSM /avila-labs/development/cdk-platform-infra/dns/zone-id · zone-name"]
  prodG --> certP["ACM *.chocala.cloud + apex<br/>SSM …/production/cdk-platform-infra/acm/wildcard-certificate-arn"]
  devG --> certD["ACM *.dev.chocala.cloud + apex<br/>SSM …/development/cdk-platform-infra/acm/wildcard-certificate-arn"]
```

In words: the configuration feeds two stacks per account; each imports the zone that was created by hand
in that account. The `eu-west-1` stack publishes the zone's ID and name, and only the prod one adds a
record — the NS delegation that hands `dev.chocala.cloud` to the dev account. The `us-east-1` stack
creates a DNS-validated wildcard certificate for the zone and publishes its ARN.

**Tests** — `pytest` with `aws_cdk.assertions`, coverage gate 90 % on the `infra` package.
`${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_stack.py` synthesises a dev
config and a parent config from the factory (`example.com` / `dev.example.com`, fake zone ID) and
asserts: no hosted zone is created; a zone without delegations has no record set; the parent zone has
exactly one NS record with the child's name, the parent's zone ID, the four name servers and
`TTL 172800`; the SSM parameters are exactly the two paths above with the configured values; resources
carry the three tags. `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_global_stack.py`
asserts the stack lives in `us-east-1`, imports the zone without creating one, covers the zone and its
apex with the certificate, publishes its ARN under the exact path and tags it.
`${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/config/test_environments.py` covers every validation
rule — including that the slug is the lowercase name and that termination protection follows it — and
the real values (two environments keyed by name with their slug, both in `eu-west-1`, prod delegates
exactly the dev zone, dev delegates nothing). `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/test_app.py`
asserts the real app produces `Platform-development`, `Platform-production`, `PlatformGlobal-development`
and `PlatformGlobal-production` in their accounts and regions with termination protection on production
only.

## Rules and Conventions

- A new per-environment value is a field of a dataclass in `environments.py`, validated in
  `__post_init__`, with a test for the rejection — and nowhere else.
- A new resource is declared explicitly in the stack that owns it: `Platform-<env-slug>` for `eu-west-1`
  resources, `PlatformGlobal-<env-slug>` for anything CloudFront-scoped (`us-east-1`).
- Stack names, SSM paths and secret names are built from `environmentConfig.env_slug`; tags use
  `environmentConfig.env`.
- A value another repository needs is an SSM `StringParameter` whose path is written inline and pinned
  by an exact-name assertion; the DNS and certificate parameters above are the first three.
- A deployed construct ID is never changed by a refactor; the proof is an unchanged `make diff-prod`.
  (A stack **name** change, as the slug rename was, is not a refactor: it recreates the stack.)
- Every change ships with an assertion under `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra`,
  built from the factory config, using structured matchers.

## Exceptions

- **No custom construct exists yet** by design: the rule "a construct only when the same shape appears
  twice" has not been met (the zone import is repeated in both stacks, one line each). The author's
  reference implementation (local tag `solution/foundation`) used helpers and constructs; the linear
  rewrite (commit `b1008ad`) was verified by an identical prod template.
- **Deploys are local.** The stacks are deployed from a workstation with `make deploy-*`; the slug-named
  stacks were created on 2026-10-12 after the `-dev` / `-prod` ones were deleted (CloudFormation in both
  accounts). There is no workflow, GitHub environment or OIDC role for this repository yet — planned in
  the author's spec as a `GithubAccess-<env-slug>` stack outside the `Platform*-<env-slug>` selection so
  that a bad deploy cannot lock CI out.
- **The stacks deployed today come from an unmerged branch** (`feat/AVL-3-cognito-setup`); `main` still
  names them `-dev` / `-prod`.
- **The delegation is a static NS record**, values copied from the dev zone into the prod configuration —
  no cross-account role. If the dev zone is ever recreated, its four name servers change and the
  constant must be updated by hand.

## Related Decisions

- [ADR-011](../../../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md) — why the zones
  are created by hand and imported by ID, and why the delegation is a static record.
- [ADR-001](../../../decisions/ADR-001-separate-aws-accounts-per-environment.md) — one stack per account,
  identical code, configuration-only differences.
- [ADR-002](../../../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md) — why the zone
  ID and name are published to SSM rather than exported.
