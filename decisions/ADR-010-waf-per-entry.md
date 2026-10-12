---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-10-12
status: proposed
authors: []
tags:
  [
    waf,
    security,
    cloudfront,
    amplify,
    rate-limiting,
    basic-auth,
    cost-toggles,
    managed-rules,
    origin-verification,
    entries,
  ]
related_docs:
  [
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    infrastructure/frontend-hosting-amplify.md,
    infrastructure/aws-accounts-and-environments.md,
    risks/amplify-proxy-cookie-passthrough-unverified.md,
    risks/aws-pipeline-never-executed.md,
  ]
---

# ADR-010: Protect each entry with AWS WAF where it sees the real client — Amplify's native WAF for the web (which also inserts the web API's origin header) and a full WAF on the mobile app's public-API distribution

**Status:** Proposed
**Date:** 2026-09-24 (revised 2026-09-29, 2026-10-08 and 2026-10-12)
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-24 from the architecture views the author supplied that day, and **revised on
> 2026-09-29** with ADR-007's removal of the `web-api.<zone>` distribution, and **on 2026-10-08** with the
> author's decisions on the Amplify ACL's rules (open item 2 closed, open item 3 settled for the Amplify
> ACL), and **on 2026-10-12** with the author's cost-driven decisions: no dev IP allowlist (Amplify
> basic auth already gates dev), a `waf.enabled` toggle and an origin-verify mode
> `off | insert | enforce` in `cdk-platform-infra`, and an origin secret that exists whatever the
> toggles say. A named human must own this record — verify every claim and fill **Authors** — before it
> is accepted (ADR-015).

## Overview

Every internet-facing entry of the platform carries an AWS WAF web ACL, and a rule that depends on the
client's IP is placed only where the entry sees the real client. After ADR-007's revision of 2026-09-29
there are **two** such entries.

- **The Amplify apps.** Landing at `<zone>` and subscriptions at `app.<zone>` share one native web ACL.
  - It sees the user's IP, so it runs the IP-aware set: per-IP rate limiting and managed rule groups.
    Bot Control is deferred in this phase (decided 2026-10-08). There is **no IP allowlist**: dev is
    gated by Amplify basic auth (decided 2026-10-12).
  - The set covers pages and the browser's `/api/*` calls alike.
  - It is also the component that **inserts the web API's origin header** on the requests it allows.
  - It exists only while `cdk-platform-infra`'s `waf.enabled` is on for that environment, and it
    inserts the header only while the origin-verify mode is `insert` or `enforce` (decided 2026-10-12,
    for cost). Both start **off** in dev and in prod.
- **The mobile app's `api.<zone>` distribution.** It faces mobile clients directly and runs the full
  set, with per-IP rate limiting. It is not built before the mobile app.

The web HTTP API has no WAF: AWS WAF cannot attach to an HTTP API, and nothing that sits behind Amplify's
proxy could apply an IP rule anyway. The ACLs and IP sets are created once by `cdk-platform-infra`; each
entry's owner associates them.

## Motivation / Context

[ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) gives the platform two internet-facing entries:

- Amplify Hosting for the web ([ADR-004](ADR-004-host-frontends-on-amplify-hosting.md)), whose `/api/*`
  proxy is the only way to the web HTTP API.
- A CloudFront distribution for the public API, reserved for the mobile app.

A single WAF policy would be wrong for one of them. That is also why ADR-007's revision dropped the
`web-api.<zone>` distribution the first version of this record gave a "lean" ACL:

- Behind Amplify's proxy every request arrives from Amplify's egress addresses.
- An IP rule there either blocks everything or allows Amplify wholesale.
- Its IP-independent rules had already run on the Amplify ACL for the same request.

On 2026-09-27 the Amplify apps are deployed **without** any WAF. The web's `waf.enabled` flag is off in
both environments, because `cdk-platform-infra` has not created the Amplify web ACL yet. Its spec plans
the ACL in a `PlatformGlobal-<env-slug>` stack (`us-east-1`), publishing `/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn`,
with five rules:

- blocked IP sets;
- a per-IP rate limit;
- the IP-reputation, known-bad-inputs and common managed rule groups, with `SizeRestrictions_BODY` set to
  count.

The author fixed the Amplify ACL's concrete rules on 2026-10-08 (decision point 1). On 2026-10-12 the
author weighed their cost against what the platform needs today: the firewall integration alone costs
$15 per Amplify app per month on top of WAF usage (References), dev is already gated by Amplify basic
auth, and neither environment has traffic that needs the ACL yet. So the dev IP allowlist was dropped
(decision point 4), and the ACL and its header insertion became toggles that start off (decision
points 6 and 7).

## Decision

| Entry                                                | Client IP it sees    | Rules                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ---------------------------------------------------- | -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Amplify `<zone>` and `app.<zone>` (native WAF)       | the real user's IP   | Only while `waf.enabled` is on (decision point 6): per-IP rate limiting, AWS managed rule groups (Bot Control deferred, decision point 1); no IP allowlist, dev being gated by Amplify basic auth (decision point 4). In origin-verify modes `insert` and `enforce` (decision point 7), also a rule blocking viewer requests that already carry an `x-amzn-waf-` header and, on the default Allow action, the insertion of the web API's origin header. Covers the pages **and** the `/api/*` calls before they are proxied. |
| CloudFront `api.<zone>` (mobile only, not yet built) | the real client's IP | Per-IP rate limiting, bot control, AWS managed rule groups; whether dev carries an IP allowlist is to decide when that entry is built (open item 3). The origin header is added by the distribution itself (a CloudFront origin custom header), not by the ACL.                                                                                                                                                                                                                                                              |
| HTTP API · web                                       | —                    | **No web ACL** — HTTP APIs cannot be associated with AWS WAF. Origin verification is the authorizers' (ADR-007).                                                                                                                                                                                                                                                                                                                                                                                                             |

1. **One web ACL per internet-facing entry, sized to what it sees.** The table above is the rule. For the
   Amplify ACL the author fixed the concrete set on 2026-10-08, and revised it on 2026-10-12 (the
   anti-spoofing rule runs first; the relative priority of the others is left to the implementation):
   - **Priority 0, anti-spoofing** — only in origin-verify modes `insert` and `enforce`: block any
     viewer request carrying a header whose name starts with `x-amzn-waf-` (decision points 2 and 7).
   - **Blocklist IP sets:** block the addresses listed in them.
   - **Per-IP rate limit:** 1000 requests per 5 minutes in dev, 2000 in prod.
   - **AWS managed rule groups:** IP reputation, known bad inputs, and the common rule set with
     `SizeRestrictions_BODY` set to count.
   - **Default action Allow** — inserting the custom header `origin-verify` only in modes `insert` and
     `enforce` (decision points 2 and 7).

   There is **no dev allowlist rule** (decision point 4). **Bot Control is deferred in this phase**: it
   adds cost, and in dev Amplify basic auth already restricts who can reach the apps. The whole set
   exists only while `waf.enabled` is on (decision point 6). The `api.*` entry's set is still open
   item 3.

2. **The Amplify ACL inserts the web API's origin header** — in origin-verify modes `insert` and
   `enforce` (decision point 7).
   - The ACL's default Allow action carries the custom request header `origin-verify`, which AWS WAF
     sends as `x-amzn-waf-origin-verify`. So every request the ACL lets through is marked with it, and no
     blocked one is.
   - A rule at priority 0, before any allow, blocking viewer requests that already carry a header whose
     name starts with `x-amzn-waf-`, keeps the mark from being forged. This follows
     [AWS's advice](https://docs.aws.amazon.com/waf/latest/developerguide/customizing-the-incoming-request.html).
   - The header's value is the web entry's secret — the Secrets Manager secret
     `avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify`, resolved into the ACL through a
     `secretsmanager` dynamic reference (ADR-007, decision point 5) — and the web API's authorizers
     validate it.
   - One ACL serves both Amplify apps, so both carry the same value.
3. **Ownership by lifecycle** ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)):
   - The web ACLs and the IP sets are created in **`us-east-1`**, the scope that CloudFront and Amplify
     require, by `cdk-platform-infra`. That includes the Amplify ACL's blocklist IP sets and its header
     insertion with its secret value.
   - `web-subscriptions` **associates** the Amplify ACL with both of its apps.
   - The public-entry repository (name pending) associates the `api.*` distribution's ACL.
   - Neither consumer defines rules of its own (confirmation is open item 1).
4. **Dev is gated by Amplify basic auth, not by an IP allowlist** (revised 2026-10-12).
   - The 2026-10-08 version of this record put a dev-only allowlist rule on the Amplify ACL, covering
     the dev landing at `dev.chocala.cloud` too. The author removed it on 2026-10-12.
   - The reason is cost. The rule would tie dev's protection to an ACL that now exists only when
     `waf.enabled` is on (decision point 6), and basic auth already gates dev.
   - That basic auth is owned by `web-subscriptions` (`basicAuth.enabled`, on in dev only). It covers
     both dev Amplify apps, with the credentials in the hand-made `String` parameters
     `/avila-labs/development/web-subscriptions/basic-auth/username` and `…/password`
     ([`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md)).
   - Prod has neither: it is public.
5. **Inserting is the WAF's job; validating is the authorizers'.** The Amplify ACL marks the request, and
   the HTTP API's authorizers check the mark in origin-verify mode `enforce` (ADR-007, decision point 5).
   No web ACL validates an origin header, for two reasons:
   - AWS WAF cannot be associated with an HTTP API, only with a REST API (verified 2026-09-24, see
     References).
   - On the mobile entry, CloudFront adds its header to the origin request only after its web ACL has run
     on the viewer request.
6. **`waf.enabled` is a cost toggle in `cdk-platform-infra`** (decided 2026-10-12).
   - It is set per environment.
   - **On:** `PlatformGlobal-<env-slug>` (`us-east-1`) creates the Amplify web ACL, with its blocklist IP
     sets, its per-IP rate limit and the AWS managed rule groups. It publishes
     `/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn`.
   - **Off:** nothing WAF-related exists, so it costs nothing. The origin secret is the one exception
     (decision point 8).
   - **Initial state:** off in dev and in prod, until the ACL is needed.
   - **Order across repositories.** To enable, `cdk-platform-infra` switches it on first, and then
     `web-subscriptions` switches its own `waf.enabled` on to associate the ACL. To disable, the order is
     reversed: `web-subscriptions` first, then the platform. The web's association reads the ARN
     parameter and references the ACL, so neither may disappear while the web still uses them.
7. **The origin-verify mode is `off | insert | enforce`** (decided 2026-10-12).
   - It is set per environment in `cdk-platform-infra`, and any value other than `off` requires
     `waf.enabled`.
   - **`insert` and `enforce`** make the ACL's default Allow action insert `x-amzn-waf-origin-verify`.
     They also add the anti-spoofing rule at priority 0.
   - **`off`** adds neither.
   - `Platform-<env-slug>` (`eu-west-1`) publishes the mode at
     `/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-mode`. `bff-web`'s authorizers require and
     validate the header **only when the mode is `enforce`** (ADR-007, decision point 5).
   - **Rollout without dropping requests:** `off` → `insert` (and `web-subscriptions` associates the
     ACL, so requests start to carry the header) → `enforce`. Disabling runs the same steps in reverse.
   - **Initial mode:** `off`.
8. **The origin secret always exists.** `avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify` (ADR-007,
   decision point 5) exists in every environment, whatever `waf.enabled` and the mode say.
   - A deleted Secrets Manager secret keeps its name reserved for its 7–30-day recovery window, so
     deleting it with the toggle would make re-enabling fail.
   - It costs about 0.80 USD per month per environment: it is created in `PlatformGlobal-<env-slug>`
     (`us-east-1`) and replicated to `eu-west-1`.
   - `/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-secret-name` is always published.

## Alternatives Considered

### Alternative A: One WAF policy for every entry

- **Description:** A single web ACL with the full rule set, associated with every entry.
- **Pros:** One thing to author and audit.
- **Cons:** The Amplify ACL must insert the web entry's secret, which the mobile entry must not carry.
  Managed rules and thresholds tuned for browsers differ from those for a native app.
- **Rejected because:** Each entry's ACL is sized to what it sees and to what it must mark.

### Alternative B: A lean WAF on a `web-api.<zone>` distribution behind the Amplify proxy

- **Description:** The first version of this record, with IP-independent rules (SQLi, XSS, size) on a
  CloudFront distribution between the Amplify proxy and the web HTTP API.
- **Pros:** A second payload inspection before API Gateway.
- **Cons:**
  - It is the same inspection the Amplify ACL already performed on the same request.
  - It can carry no per-IP rule, because legitimate traffic arrives from Amplify's egress addresses.
  - A caller that reaches the distribution directly skips the Amplify ACL's IP rules altogether.
- **Rejected because:** ADR-007's revision of 2026-09-29 removed that distribution. It added latency
  without adding protection.

### Alternative C: WAF only on a single CloudFront in front of Amplify and the API

- **Description:** The earlier sketch's topology with one ACL at its one distribution.
- **Pros:** One entry, one ACL, real client IP everywhere.
- **Cons:** Requires the single-CloudFront topology.
- **Rejected because:** ADR-007 rejected that topology; Amplify keeps its own entry and native WAF.

### Alternative D: A REST API for the web so a regional WAF can guard it

- **Description:** Swap the web HTTP API for a REST API with a regional web ACL validating the origin
  header.
- **Pros:** The check runs in WAF, before API Gateway invokes anything.
- **Cons:** About 3.5 times the per-request price. With the header declared as an identity source, the
  HTTP API authorizers already refuse a header-less request before any Lambda runs.
- **Rejected because:** ADR-007 keeps HTTP APIs (its Alternative E).

## Risk Assessment — ITsec

- **Information impacted:** availability of both entries and of the web API behind the Amplify proxy;
  the payloads reaching Lambda; the web entry's secret value, readable by anyone with `wafv2:GetWebACL` or
  `secretsmanager:GetSecretValue` on it in the account; the dev environments' exposure.
- **Trust principles at risk:** Availability (abuse, floods), Security (injection, bots, a forged or
  leaked origin header), Confidentiality in dev (an unrestricted dev entry leaks pre-release behaviour).
- **Risk rating:** MEDIUM until the rule groups and thresholds chosen for the Amplify ACL on 2026-10-08
  are observed in a real deployment, and the header insertion is proven to reach the API (ADR-007, open
  item 5). While `waf.enabled` is off (decision point 6), the Amplify apps run with no WAF at all, prod
  included: no rate limit, no managed rules and no origin header.
- **Mitigation:**
  - per-entry ACLs as above, switched on when needed (decision point 6);
  - Amplify basic auth on every dev branch, owned by `web-subscriptions` (decision point 4);
  - managed rule groups kept current by AWS;
  - the anti-spoofing rule for `x-amzn-waf-` headers;
  - least-privilege access to `wafv2:GetWebACL` and to the origin secret;
  - sampled-request logging on every ACL, to tune the thresholds.

## Consequences

### Positive

- Each rule runs where it is correct; no false positives from an upstream proxy's address.
- The web API's origin header is set by the only component that saw the real user, so it proves the
  request passed the IP-aware rules.
- Dev entries are gated by the Amplify basic auth that already exists, at no WAF cost.
- WAF costs nothing until an environment needs it: with `waf.enabled` off, no web ACL, IP set or
  firewall integration is billed. Only the origin secret remains (decision point 8).
- Rules are defined once and reused by every entry owner.

### Negative

- The Amplify ACL now holds a secret, so a change to it touches `cdk-platform-infra` and `bff-web`
  together (ADR-007, decision point 5: a Secrets Manager secret in `us-east-1`, replicated to
  `eu-west-1`, rotated by a manual runbook).
- Two ACLs to keep coherent once the mobile entry exists, in a region (`us-east-1`) different from the
  workloads (`eu-west-1`).
- While `waf.enabled` is off, the web has no WAF protection. Prod is public, and dev's only gate is
  basic auth.
- Enabling or disabling WAF, and moving the origin-verify mode, are ordered changes across
  `cdk-platform-infra`, `web-subscriptions` and `bff-web` (decision points 6 and 7). A step out of
  order fails a deploy or refuses every web API request.
- Dev's protection is a single shared basic-auth credential pair, with no per-person access and no IP
  restriction.
- The origin secret is billed even while everything else is off, about 0.80 USD per month per
  environment (decision point 8).
- Once on, Amplify's firewall integration costs $15 per app per month on top of WAF usage, so $30 for
  the two apps. The `api.*` ACL adds its own cost once built, or is covered by a CloudFront flat-rate
  plan.

### Constraints Introduced

- Every internet-facing entry — Amplify app, CloudFront distribution — has a web ACL associated before
  it serves traffic. The one recorded exception is the Amplify apps while `cdk-platform-infra`'s
  `waf.enabled` is off for that environment (decision point 6).
- Rules that depend on the client IP (IP sets, per-IP rate limits, geo/bot rules keyed on IP) are
  placed only on entries that see the real client IP. Nothing behind the Amplify proxy carries one.
- In origin-verify modes `insert` and `enforce`, the Amplify web ACL inserts the web API's origin header
  (`x-amzn-waf-origin-verify`) on its default Allow action and blocks viewer requests that already carry
  an `x-amzn-waf-` header. In mode `off` it does neither. No other ACL inserts that header.
- `waf.enabled` and the origin-verify mode are per-environment configuration of `cdk-platform-infra`.
  A mode other than `off` requires `waf.enabled`. The platform switches WAF on before
  `web-subscriptions` and off after it. The mode moves only one step at a time, `off` ↔ `insert` ↔
  `enforce`.
- The origin secret and its name parameter exist in every environment whatever the toggles say; the
  secret is never deleted to save cost.
- Web ACLs and IP sets are owned by `cdk-platform-infra` in `us-east-1`; entry owners associate them and
  do not define rules of their own.
- No IP allowlist gates dev on the Amplify entry: dev's access control is Amplify basic auth, owned by
  `web-subscriptions`.
- No WAF rule is relied on to **validate** an origin header; that check belongs to the API authorizers
  (ADR-007), and a web ACL that claims to perform it is a defect.

## Open items before acceptance

Settled and removed from this list on 2026-10-08:

- **Former open item 2.** The dev IP allowlist covers the dev landing too: one ACL serves both Amplify
  apps, with a dev-only rule blocking anything not in the allowlist IP sets. **Withdrawn on
  2026-10-12:** there is no dev allowlist, and dev is gated by Amplify basic auth (decision point 4).
- **Former open item 3, for the Amplify ACL.** Bot Control is deferred in this phase; the managed groups
  are IP reputation, known bad inputs and the common rule set with `SizeRestrictions_BODY` in count; the
  per-IP rate limit is 1000 requests per 5 minutes in dev and 2000 in prod (decision point 1).

Decided on 2026-10-12 (no open item listed them): the `waf.enabled` cost toggle, the origin-verify mode
and the always-present origin secret (decision points 6 to 8).

Still open:

- **Open item 1.** Confirm the ownership split: web ACLs, IP sets and the header insertion in
  `cdk-platform-infra`, associations in each entry's repository — and that consumers add no rules of
  their own.
- **Open item 3, for the `api.*` entry.** Which managed rule groups, rate-limit thresholds and
  bot-control level apply to it — chosen with the mobile app — whether its dev stage carries an IP
  allowlist, and whether Bot Control returns to the Amplify ACL after this phase.

## References

- [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) — the entries this ADR protects and the origin-header validation.
- [`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md) — the Amplify entry.
- AWS, [Resources that you can protect with AWS WAF](https://docs.aws.amazon.com/waf/latest/developerguide/how-aws-waf-works-resources.html) — CloudFront distributions, API Gateway REST APIs and Amplify apps are protectable; HTTP APIs are not listed (checked 2026-09-24).
- AWS, [Choose between REST APIs and HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html) — "AWS WAF: REST API Yes, HTTP API No" (checked 2026-09-24).
- AWS, [Inserting custom request headers for non-blocking actions](https://docs.aws.amazon.com/waf/latest/developerguide/customizing-the-incoming-request.html) — the `x-amzn-waf-` prefix, the default-action insertion and the anti-spoofing advice (checked 2026-09-29).
- AWS, [How Amplify integrates with AWS WAF](https://docs.aws.amazon.com/amplify/latest/userguide/amplify-waf-configuration.html) — CloudFront-scope ACLs, one ACL shareable across apps in the same account and Region, applied to every branch and domain (checked 2026-09-29).
- AWS, [Firewall pricing for Amplify applications](https://docs.aws.amazon.com/amplify/latest/userguide/waf-pricing.html) — $15 per app per month plus WAF usage (checked 2026-09-29).
