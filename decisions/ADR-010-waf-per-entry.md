---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-10-18
status: proposed
authors: []
tags:
  [
    waf,
    security,
    cloudfront,
    amplify,
    rate-limiting,
    ip-blocklist,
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
**Date:** 2026-09-24 (revised 2026-09-29 and 2026-10-08)
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-24 from the architecture views the author supplied that day, and **revised on
> 2026-09-29** with ADR-007's removal of the `web-api.<zone>` distribution, and **on 2026-10-08** with the
> author's decisions on the Amplify ACL's rules (open item 2 closed, open item 3 settled for the Amplify
> ACL). A named human must own this record — verify every claim and fill **Authors** — before it is
> accepted (ADR-015).
>
> **Revised on 2026-10-12** from the merged code of `cdk-platform-infra` AVL-3 (`53ace47`): the Amplify web ACL in code behind a switch (off), an IP blocklist instead of the dev allowlist, new rate limits, and the origin header rolled out in modes `off` / `insert` / `enforce` published at `waf/origin-verify-mode`. AI-drafted; the reasons are an open item (ADR-015).

## Overview

Every internet-facing entry of the platform carries an AWS WAF web ACL, and a rule that depends on the
client's IP is placed only where the entry sees the real client. After ADR-007's revision of 2026-09-29
there are **two** such entries.

- **The Amplify apps.** Landing at `<zone>` and subscriptions at `app.<zone>` share one native web ACL.
  - It sees the user's IP, so it runs the IP-aware set: an IP blocklist, per-IP rate limiting and
    managed rule groups. Bot Control is deferred in this phase (decided 2026-10-08).
  - The set covers pages and the browser's `/api/*` calls alike.
  - It is also the component that **inserts the web API's origin header** on the requests it allows,
    in a staged rollout (`off` → `insert` → `enforce`).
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

The Amplify ACL is **in code** since `cdk-platform-infra` AVL-3 (merged 2026-10-12): `_create_waf_amplify()`
in `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_global_stack.py`, inside
`PlatformGlobal-<env-slug>` (`us-east-1`), behind a `WafConfig` switch, publishing
`/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn`. On 2026-10-12 the switch is **off** in
both environments, so no web ACL exists and the Amplify apps are still served **without** any WAF; the
web's `waf.enabled` flag is off too. The author fixed the Amplify ACL's rules on 2026-10-08
(decision point 1); the merged code changed three of them — see _Revision of 2026-10-12_.

## Decision

| Entry                                                | Client IP it sees    | Rules                                                                                                                                                                                                                                                                                                                                                               |
| ---------------------------------------------------- | -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Amplify `<zone>` and `app.<zone>` (native WAF)       | the real user's IP   | IP blocklist, per-IP rate limiting, AWS managed rule groups (Bot Control deferred, decision point 1); once the origin header is on, a rule blocking viewer requests that already carry an `x-amzn-waf-` header and, on the default Allow action, the insertion of the web API's origin header. Covers the pages **and** the `/api/*` calls before they are proxied. |
| CloudFront `api.<zone>` (mobile only, not yet built) | the real client's IP | IP allowlist in **dev**, per-IP rate limiting, bot control, AWS managed rule groups. The origin header is added by the distribution itself (a CloudFront origin custom header), not by the ACL.                                                                                                                                                                     |
| HTTP API · web                                       | —                    | **No web ACL** — HTTP APIs cannot be associated with AWS WAF. Origin verification is the authorizers' (ADR-007).                                                                                                                                                                                                                                                    |

1. **One web ACL per internet-facing entry, sized to what it sees.** The table above is the rule. For the
   Amplify ACL, as merged on 2026-10-12, in priority order:
   - **Priority 0, anti-spoofing** (only when the origin header is on, decision point 2): block any viewer
     request carrying a header whose name starts with `x-amzn-waf-`.
   - **Priority 1, blocklist:** block any request whose source is in the blocked IPv4 or IPv6 IP sets
     (empty in both environments on 2026-10-12).
   - **Priority 2, per-IP rate limit:** from the configuration — 300 requests per 60 seconds in
     development, 600 in production on 2026-10-12.
   - **Priorities 3–5, AWS managed rule groups:** IP reputation, known bad inputs, and the common rule set
     with `SizeRestrictions_BODY` set to count (Next.js server actions send bodies over 8 KB).
   - **Default action Allow**, inserting the custom header `origin-verify` when the origin header is on
     (decision point 2).

   **Bot Control is deferred in this phase**: it adds cost. The `api.*` entry's set is still open item 3.

2. **The Amplify ACL inserts the web API's origin header, rolled out in three modes.** The
   configuration's `origin_verify` is `off` (no insertion, no anti-spoofing rule), `insert` (both on; the
   authorizers do not yet require the header) or `enforce` (both on; the authorizers reject a request
   without the right value). `cdk-platform-infra` publishes the mode at
   `/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-mode` for `cdk-bff-subscriptions`, so the API follows the
   producer's switch; the mode can only leave `off` with the ACL enabled. It is `off` in both environments
   on 2026-10-12.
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
     require, by `cdk-platform-infra`. That includes the blocklists and the Amplify ACL's header insertion
     with its secret value.
   - `web-subscriptions` **associates** the Amplify ACL with both of its apps.
   - The public-entry repository (name pending) associates the `api.*` distribution's ACL.
   - Neither consumer defines rules of its own (confirmation is open item 1).
4. **Dev is not IP-restricted by the WAF.** The 2026-10-08 decision to allowlist dev by IP is not in the
   merged code: both environments get the same blocklist rule, and dev's privacy rests on Amplify basic
   auth on the dev branches ([ADR-004](ADR-004-host-frontends-on-amplify-hosting.md)). Whether a dev
   allowlist returns is a question for the author (see _Revision of 2026-10-12_).
5. **Inserting is the WAF's job; validating is the authorizers'.** The Amplify ACL marks the request, and
   the HTTP API's authorizers check the mark (ADR-007, decision point 5). No web ACL validates an origin
   header, for two reasons:
   - AWS WAF cannot be associated with an HTTP API, only with a REST API (verified 2026-09-24, see
     References).
   - On the mobile entry, CloudFront adds its header to the origin request only after its web ACL has run
     on the viewer request.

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
- **Risk rating:** MEDIUM until the Amplify ACL is switched on, its rule groups and thresholds are
  observed in a real deployment, and the header insertion is proven to reach the API (ADR-007, open
  item 5).
- **Mitigation:**
  - per-entry ACLs as above, with blocklists in shared IP sets;
  - managed rule groups kept current by AWS;
  - the anti-spoofing rule for `x-amzn-waf-` headers;
  - least-privilege access to `wafv2:GetWebACL` and to the origin secret;
  - sampled-request logging on every ACL, to tune the thresholds.

## Consequences

### Positive

- Each rule runs where it is correct; no false positives from an upstream proxy's address.
- The web API's origin header is set by the only component that saw the real user, so it proves the
  request passed the IP-aware rules.
- Rules and blocklists are defined once and reused by every entry owner.
- The origin header can be rolled out without a coordinated cut-over: `insert` first, `enforce` once the
  API sees the header on every request.

### Negative

- The Amplify ACL now holds a secret, so a change to it touches `cdk-platform-infra` and `cdk-bff-subscriptions`
  together (ADR-007, decision point 5: a Secrets Manager secret in `us-east-1`, replicated to
  `eu-west-1`, rotated by a manual runbook).
- Two ACLs to keep coherent once the mobile entry exists, in a region (`us-east-1`) different from the
  workloads (`eu-west-1`).
- Blocking an address is a `cdk-platform-infra` change, not a per-repo one.
- Dev entries are not private by IP; until the WAF is on, they are protected by basic auth alone.
- Amplify's firewall integration costs $15 per app per month on top of WAF usage, so $30 for the two
  apps. The `api.*` ACL adds its own cost once built, or is covered by a CloudFront flat-rate plan.

### Constraints Introduced

- Every internet-facing entry — Amplify app, CloudFront distribution — has a web ACL associated before
  it serves traffic.
- Rules that depend on the client IP (allowlists, per-IP rate limits, geo/bot rules keyed on IP) are
  placed only on entries that see the real client IP. Nothing behind the Amplify proxy carries one.
- The Amplify web ACL inserts the web API's origin header (`x-amzn-waf-origin-verify`) on its default
  Allow action and blocks viewer requests that already carry an `x-amzn-waf-` header. No other ACL
  inserts that header.
- Web ACLs and IP sets are owned by `cdk-platform-infra` in `us-east-1`; entry owners associate them and
  do not define rules of their own.
- Blocked addresses live in the shared IP sets, not in per-repository configuration.
- The origin-header mode is published by `cdk-platform-infra`; the API's authorizers follow it and require
  the header only in `enforce`.
- No WAF rule is relied on to **validate** an origin header; that check belongs to the API authorizers
  (ADR-007), and a web ACL that claims to perform it is a defect.

## Revision of 2026-10-12

The Amplify ACL merged in `cdk-platform-infra` AVL-3 (`53ace47`) differs from the rules the author fixed
on 2026-10-08, and the merged code is the standard the author set for this repository. Recorded here
so the change is visible:

- **Dev allowlist → shared blocklist.** The dev-only rule blocking anything outside an allowlist is
  replaced by a rule blocking listed IPv4 and IPv6 addresses, in both environments.
- **Rate limits.** 1000 per 5 minutes (dev) and 2000 per 5 minutes (prod) became 300 per 60 seconds and
  600 per 60 seconds, set per environment in configuration.
- **Origin header in three modes** (`off`, `insert`, `enforce`), published at
  `/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-mode`; the 2026-10-08 text assumed the
  header always on.

The reasons are not recorded in the code; they are open item 4 below.

## Open items before acceptance

Settled and removed from this list on 2026-10-08:

- **Former open item 2.** The dev IP allowlist covers the dev landing too: one ACL serves both Amplify
  apps, with a dev-only rule blocking anything not in the allowlist IP sets (decision point 4).
- **Former open item 3, for the Amplify ACL.** Bot Control is deferred in this phase; the managed groups
  are IP reputation, known bad inputs and the common rule set with `SizeRestrictions_BODY` in count; the
  per-IP rate limit is 1000 requests per 5 minutes in dev and 2000 in prod (decision point 1).

Still open:

- **Open item 1.** Confirm the ownership split: web ACLs, IP sets and the header insertion in
  `cdk-platform-infra`, associations in each entry's repository — and that consumers add no rules of
  their own.
- **Open item 3, for the `api.*` entry.** Which managed rule groups, rate-limit thresholds and
  bot-control level apply to it — chosen with the mobile app — and whether Bot Control returns to the
  Amplify ACL after this phase.
- **Open item 4 (2026-10-12).** Why the merged ACL replaced the dev allowlist with a blocklist and
  changed the rate limits — and whether dev should be IP-restricted again once the ACL is switched on.

## References

- [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) — the entries this ADR protects and the origin-header validation.
- [`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md) — the Amplify entry.
- AWS, [Resources that you can protect with AWS WAF](https://docs.aws.amazon.com/waf/latest/developerguide/how-aws-waf-works-resources.html) — CloudFront distributions, API Gateway REST APIs and Amplify apps are protectable; HTTP APIs are not listed (checked 2026-09-24).
- AWS, [Choose between REST APIs and HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html) — "AWS WAF: REST API Yes, HTTP API No" (checked 2026-09-24).
- AWS, [Inserting custom request headers for non-blocking actions](https://docs.aws.amazon.com/waf/latest/developerguide/customizing-the-incoming-request.html) — the `x-amzn-waf-` prefix, the default-action insertion and the anti-spoofing advice (checked 2026-09-29).
- AWS, [How Amplify integrates with AWS WAF](https://docs.aws.amazon.com/amplify/latest/userguide/amplify-waf-configuration.html) — CloudFront-scope ACLs, one ACL shareable across apps in the same account and Region, applied to every branch and domain (checked 2026-09-29).
- AWS, [Firewall pricing for Amplify applications](https://docs.aws.amazon.com/amplify/latest/userguide/waf-pricing.html) — $15 per app per month plus WAF usage (checked 2026-09-29).
