---
type: pattern
scope: repo:cdk-platform-infra
section_path: arc42/§8-crosscutting
last_updated: 2026-12-01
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
    cognito,
    waf,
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
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-010-waf-per-entry.md,
    decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md,
    integrations/amazon-cognito.md,
    repos/web-subscriptions/patterns/cdk-web-stack.md,
  ]
---

# Pattern: The platform stacks — how `cdk-platform-infra` turns one configuration into three stacks per account

> `status` is `needs-review`: AI-drafted from the code on 2026-09-27 (HEAD `f09e6cf`); AI-drafted again
> from the merged code on `main` for AVL-2, AVL-3 and AVL-4 on 2026-10-12 (HEAD `10afadc`), with the
> deployed stacks read from both accounts that day; awaiting a named human's curation (ADR-015). Verify
> every claim below before relying on it.
>
> Updated on 2026-11-17 from the merged code for AVL-5 (`main` at `809bcdd`): a **fourth** stack,
> `PlatformBus-<env-slug>` (`eu-west-1`), holds the platform event bus and publishes `events/bus-arn`; it
> is built by the same `build_app()` loop and matched by the same `Platform*-<env-slug>` selector. The
> User Pool's construct is now `ChocalaWebUserPool`. The rest of this page still describes three stacks;
> see [`repos/cdk-platform-infra/CONTEXT.md`](../CONTEXT.md).
>
> Updated on 2026-11-22 from the merged code for AVL-26 (`4a7036f`): a **fifth** stack,
> `PlatformCloudWatch-<env-slug>`, draws the email dashboard from the auth stack's log group, passed as an
> object reference (a weak `Fn::GetStackOutput`, never an export); the auth stack adds the MAIL FROM
> domain, its MX and SPF records, the DMARC record and Cognito's `userNotification` log group; and SES email
> is **on** in both environments.

## Summary

The mechanism by which `${AVILA_REPOS_ROOT}/cdk-platform-infra` turns one validated configuration object
per environment into three CloudFormation stacks in that account: `Platform-<env-slug>` (`eu-west-1`:
DNS delegation and the DNS and web-entry parameters), `PlatformGlobal-<env-slug>` (`us-east-1`:
CloudFront-scope resources — the wildcard certificate, the origin-verify secret and, behind a switch, the
Amplify web ACL) and `PlatformAuth-<env-slug>` (`eu-west-1`: the stateful Cognito User Pool and its SES
identity). It is the Python counterpart of the web repository's mechanism
([`repos/web-subscriptions/patterns/cdk-web-stack.md`](../../web-subscriptions/patterns/cdk-web-stack.md))
with two differences worth knowing: the stacks **import** a hosted zone that was created by hand instead
of creating one, and the code is deliberately **linear** — every resource and every SSM path written
where it is created. The resulting topology is described in
[`infrastructure/dns-hosted-zones.md`](../../../infrastructure/dns-hosted-zones.md) and the identity
provider in [`integrations/amazon-cognito.md`](../../../integrations/amazon-cognito.md).

## How It Works Here

**Entry point.** `${AVILA_REPOS_ROOT}/cdk-platform-infra/app.py` exposes `build_app()`, which iterates the
`environments` map and, per environment, instantiates `PlatformGlobalStack` as `PlatformGlobal-<env-slug>`
in `us-east-1`, `PlatformStack` as `Platform-<env-slug>` and `PlatformAuthStack` as
`PlatformAuth-<env-slug>` in the environment's region (`eu-west-1`). Every stack receives the configuration
as the keyword argument `environment_config` and carries termination protection on `production` only;
`PlatformAuth` also receives the global stack's certificate, which crosses regions through
`cross_region_references=True` on both. `cdk synth` runs the file as a script; tests import
`build_app()`, and stack tests build their app with `tests.support.cdk_app.create_app()`, which loads the
`cdk.json` feature flags so the asserted template is the deployed one. The Makefile selects
`Platform*-<env-slug>`, so the three stacks of an environment deploy together.

**Configuration, one type per module** (AVL-4), under `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config`,
each a frozen dataclass validating itself in `__post_init__`:

- `ZoneConfig` (zone ID matching `Z[A-Z0-9]+`, zone name, delegations) and `Delegation` (a strict
  subdomain with exactly four name servers), sharing a domain validator;
- `WafConfig` — `enabled`; `origin_verify` (`off`, `insert` or `enforce`, and not `off` only when
  `enabled`); `rate_limit` (at least 10) and `rate_window_sec` (60, 120, 300 or 600); blocked IPv4 and
  IPv6 CIDRs, each validated for its version;
- `CognitoConfig` — `prefix_domain` (a lowercase DNS label up to 63 characters without `aws`, `amazon`
  or `cognito`), `custom_domain_enabled`, `ses_email_enabled`, and `email_otp_enabled` (which requires
  SES);
- `EnvironmentConfig` — `env` (`DEVELOPMENT` / `PRODUCTION`), `env_slug` (validated to be its lowercase),
  account, region, zone, WAF and Cognito configuration; `termination_protection` follows the slug.

`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py` holds only the real values. On
2026-10-12 both environments have the WAF **off** (`origin_verify` `off`; rate limits 300 per 60 s in
development, 600 per 60 s in production, no blocked addresses), Cognito prefixes `chocala-development` /
`chocala-production`, the custom domain **on**, SES email and email OTP **off** (SES email **on** in both
since AVL-26).

**`PlatformStack`** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py`), top to
bottom: the imported zone; one `NsRecord` per delegation (TTL two days, prod only); four SSM parameters —
`/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id` and `…/dns/zone-name`,
`…/waf/origin-verify-secret-name` (the name of the origin-verify secret, for `cdk-bff-subscriptions`'s authorizers)
and `…/waf/origin-verify-mode` (the configured mode; the authorizers require the header only when it
says `enforce`); the three tags.

**`PlatformGlobalStack`** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_global_stack.py`),
top to bottom:

1. The imported zone and the **wildcard certificate** (`*.<zone>` plus the apex, DNS-validated), its ARN
   published at `/avila-labs/<env-slug>/cdk-platform-infra/acm/wildcard-certificate-arn` and exposed to
   `PlatformAuth` as `self.certificate`.
2. The **origin-verify secret** `avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify` — always
   created: a generated 64-character value without punctuation, replicated to the environment's region,
   `RemovalPolicy.RETAIN`.
3. `_create_waf_amplify()` — only when `waf.enabled`: two CloudFront-scope IP sets (blocked IPv4 and
   IPv6) and the web ACL `amplify-<env-slug>`, whose rules are, in priority order: when `origin_verify` is
   not `off`, a rule blocking any request carrying a header whose name starts with `x-amzn-waf-`; the
   blocked-IPs rule; a per-IP rate-based rule from the configured limit and window; and the AWS managed
   groups `AmazonIpReputationList`, `KnownBadInputsRuleSet` and `CommonRuleSet` (with
   `SizeRestrictions_BODY` only counting, because Next.js server actions send bodies over 8 KB). The default
   action is Allow; when `origin_verify` is not `off` it inserts the custom header `origin-verify` — which
   AWS WAF prefixes, so the API receives `x-amzn-waf-origin-verify` — with the secret's value as a
   `{{resolve:secretsmanager:…}}` dynamic reference. The ACL's ARN is published at
   `/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn`, the path `web-subscriptions`
   reads.
4. The three tags.

**`PlatformAuthStack`** (`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_auth_stack.py`),
top to bottom:

1. The zone imported as a **public** hosted zone, and an SES `EmailIdentity` for it — which writes its
   DKIM records into the zone and, since AVL-26, uses `mail.<zone>` as its MAIL FROM domain (CDK writes
   its MX and SPF records) — plus the DMARC record `_dmarc.<zone>` (`p=quarantine`).
2. The **User Pool** `chocala-<env-slug>` on the Essentials feature plan: sign-in with username, email
   or phone, case-insensitive; self sign-up; email required and auto-verified, confirmed by a **link**;
   password of at least 12 characters with lower case, upper case and digits; optional MFA by TOTP only
   (no SMS role); account recovery by email only; email sent by Cognito (or by SES from
   `no-reply@<zone>` when `ses_email_enabled`); password as first factor, plus email OTP when
   `email_otp_enabled`; deletion protection and `RemovalPolicy.RETAIN`. Since AVL-26 it delivers its
   `userNotification` errors to the vended log group
   `/aws/vendedlogs/cognito/chocala-<env-slug>/user-notification` (90 days, retained).
3. The **prefix domain** `<prefix>.auth.<region>.amazoncognito.com` with the newer managed login, always
   present; and, when `custom_domain_enabled`, the **custom domain** `auth.<zone>` on the wildcard
   certificate from `us-east-1`, with an alias A record in the zone.
4. Four SSM parameters under `/avila-labs/<env-slug>/cdk-platform-infra/cognito/`: `user-pool-id`,
   `user-pool-arn`, `issuer-url` and `domain` — the custom domain when it is on, the prefix domain
   otherwise.
5. The three tags.

```mermaid
flowchart TB
  cfg["infra/config<br/>EnvironmentConfig · ZoneConfig · WafConfig · CognitoConfig"] --> app["app.py build_app()<br/>three stacks per account"]
  app --> global["PlatformGlobal-&lt;env-slug&gt; (us-east-1)<br/>wildcard certificate · origin-verify secret<br/>web ACL + IP sets when waf.enabled"]
  app --> plat["Platform-&lt;env-slug&gt; (eu-west-1)<br/>NS delegation (prod) · SSM dns/* · waf/origin-verify-*"]
  app --> auth["PlatformAuth-&lt;env-slug&gt; (eu-west-1)<br/>User Pool · prefix domain · auth.&lt;zone&gt; · SES identity · SSM cognito/*"]
  global -- certificate (cross-region reference) --> auth
  global -. replica .-> secretR["origin-verify secret replica (eu-west-1)<br/>read by cdk-bff-subscriptions"]
  zone["Route 53 zone of the account<br/>(created by hand)"] -. imported by ID .-> global
  zone -. imported by ID .-> plat
  zone -. imported as public zone .-> auth
```

In words: the configuration feeds three stacks per account, each importing the hand-made zone. The
`us-east-1` stack owns everything CloudFront-scoped — the certificate, the origin secret and, when
switched on, the Amplify web ACL — and hands the certificate to the auth stack across regions. The
`eu-west-1` platform stack publishes the DNS and web-entry parameters and writes the dev delegation in
prod. The auth stack keeps the stateful User Pool apart, with its domains, SES identity and parameters.

**Tests** — `pytest` with `aws_cdk.assertions` under
`${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra`, mirroring the `infra` package: one config test module per type
(every validation rule and its rejection), the real values in `test_environments.py`, and one module per
stack. `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_global_stack.py` covers
the certificate, the secret (generated, replicated, retained, its value never in the template), no web ACL
when disabled, and — with the WAF on — the rule order, the spoof block and header insertion per mode, the
IP sets, the rate rule, the managed groups and the body-size override.
`${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_auth_stack.py` pins every User
Pool setting above, the SES identity and its DKIM records, both domains and the alias, and the published
contract. Every stack test pins its **logical IDs**; `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/test_app.py`
asserts the six stacks in their accounts and regions with termination protection on production only.
Branch coverage of 100 % (90 % until AVL-47), test order randomised, mutation testing with `make mutation`.

## Rules and Conventions

- A new per-environment value is a field of a config dataclass, validated in `__post_init__`, with a
  rejection test; real values only in `environments.py`.
- A new resource is declared explicitly in the stack that owns it: `eu-west-1` stateless resources in
  `Platform-<env-slug>`, CloudFront-scoped ones in `PlatformGlobal-<env-slug>`, the stateful identity
  resources in `PlatformAuth-<env-slug>`. A long feature may be one private method that builds it whole.
- A value another repository needs is an SSM `StringParameter` whose path is written inline and pinned by
  an exact-name assertion.
- A switch that another repository depends on is published too (`waf/origin-verify-mode`), so the
  consumer follows the producer's configuration instead of duplicating it.
- Logical IDs never change in a refactor; tests pin them and the proof is an unchanged `make diff-prod`.
- The rules live in `${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules` (index in
  `${AVILA_REPOS_ROOT}/cdk-platform-infra/CLAUDE.md`).

## Exceptions

- **The web ACL is not deployed**: `waf.enabled` is off in both environments, so the ARN parameter that
  `web-subscriptions` reads does not exist yet, while the origin secret and the mode parameter (`off`) do.
- **The origin secret value is unwrapped into the template** with `unsafe_unwrap()`; what lands is the
  dynamic-reference string, not the value, and a test asserts the value never appears.
- **No custom construct exists**: the zone import repeats once per stack, one line each, below the
  rule-of-three threshold.
- **Deploys are local**, by the owner; there is no workflow, GitHub environment or OIDC role for this
  repository yet.
- **The delegation is a static NS record**, values copied from the dev zone into the prod configuration —
  no cross-account role. If the dev zone is ever recreated, its four name servers change and the constant
  must be updated by hand.

## Related Decisions

- [ADR-011](../../../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md) — why the zones
  are created by hand and imported by ID, and why the delegation is a static record.
- [ADR-001](../../../decisions/ADR-001-separate-aws-accounts-per-environment.md) — one stack per account,
  identical code, configuration-only differences.
- [ADR-002](../../../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md) — why every
  value other repositories need is published to SSM rather than exported.
- [ADR-003](../../../decisions/ADR-003-authenticate-with-cognito-managed-login.md) — the managed-login
  sign-in the User Pool serves.
- [ADR-007](../../../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md) and
  [ADR-010](../../../decisions/ADR-010-waf-per-entry.md) — the Amplify web ACL, its rules and the
  origin header it inserts.
