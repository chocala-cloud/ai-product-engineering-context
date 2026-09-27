---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-09-27
status: proposed
authors: []
tags:
  [
    waf,
    security,
    cloudfront,
    amplify,
    rate-limiting,
    ip-allowlist,
    managed-rules,
    entries,
  ]
related_docs:
  [
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    infrastructure/frontend-hosting-amplify.md,
    infrastructure/aws-accounts-and-environments.md,
    risks/aws-pipeline-never-executed.md,
  ]
---

# ADR-010: Protect each entry with AWS WAF according to the client IP it can see: Amplify's native WAF for the web, a lean WAF on the web-API distribution, a full WAF on the public-API distribution

**Status:** Proposed
**Date:** 2026-09-24
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-24 from the architecture views the author supplied that day (full view, WAF
> table, ownership table). A named human must own this record — verify every claim and fill **Authors**
> — before it is accepted (ADR-015).

## Overview

Every public entry of the platform carries an AWS WAF web ACL, but **not the same one**: a rule that
depends on the client's IP is only meaningful where the entry sees the real client. The Amplify app
`app.<zone>` sees the user's IP and runs the IP-aware set (allowlist in dev, rate limiting, bot control,
managed rule groups) for pages and for the browser's `/api/*` calls alike; the `web-api.<zone>`
distribution sits behind Amplify's proxy, sees only Amplify's egress IP, and runs just the
IP-independent rules; the `api.<zone>` distribution faces public clients directly and runs the full set
with per-IP rate limiting. The ACLs and IP sets are created once by `cdk-platform-infra`; each entry's
owner associates them.

## Motivation / Context

[ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) gives the platform three internet-facing
entries: Amplify Hosting for the web ([ADR-004](ADR-004-host-frontends-on-amplify-hosting.md)), a
CloudFront distribution for the web API and another for the public API. A single WAF policy would be
wrong for at least one of them: behind Amplify's `/api/*` proxy every request arrives from Amplify's
address, so an IP allowlist there would either block everything or allow Amplify wholesale, and a
per-IP rate limit would throttle all users as one. The author's WAF table records the split per entry
and what each can see. On 2026-09-27 the Amplify apps are deployed **without** any WAF: the web's
`waf.enabled` flag is off in both environments because `cdk-platform-infra` has not created the Amplify
web ACL yet — its spec plans it in a `PlatformGlobal-<env>` stack (`us-east-1`) with five rules (blocked
IP sets, a per-IP rate limit, the IP-reputation, known-bad-inputs and common managed rule groups with
`SizeRestrictions_BODY` set to count) publishing `/avila-labs/<env>/waf/amplify-web-acl-arn`.

## Decision

| Entry                             | Client IP it sees    | Rules                                                                                                                                                        |
| --------------------------------- | -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Amplify `app.<zone>` (native WAF) | the real user's IP   | IP allowlist in **dev**, rate limiting, bot control, AWS managed rule groups. Covers the pages **and** the browser's `/api/*` calls before they are proxied. |
| CloudFront `web-api.<zone>`       | Amplify's egress IP  | Only rules that do not depend on the IP — SQL injection, XSS, request-size limits. IP control already happened upstream.                                     |
| CloudFront `api.<zone>`           | the real client's IP | IP allowlist in **dev**, per-IP rate limiting, bot control, AWS managed rule groups.                                                                         |

1. **One web ACL per entry, sized to what it sees.** The table above is the rule; the concrete managed
   rule groups and thresholds are open item 3.
2. **Ownership by lifecycle** ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)): the
   web ACLs and the IP sets (including the dev allowlists) are created in **`us-east-1`** — the scope
   CloudFront and Amplify require — by `cdk-platform-infra`. `web-subscriptions` **associates** the
   Amplify ACL with its app; `bff-subscriptions` associates the `web-api.*` distribution's ACL and the
   public-entry repository (name pending) the `api.*` distribution's.
   Neither consumer defines rules of its own (confirmation is open item 1).
3. **Dev is IP-restricted.** The allowlists exist so that non-production entries are reachable only from
   known addresses; whether that also covers the landing at `dev.chocala.cloud` is open item 2.
4. **Defence in depth on the web API.** The secret header of ADR-007 already restricts `web-api.*` to
   requests from its distribution; the lean ACL still inspects payloads, because the header proves the
   path, not the content.
5. **No WAF validates the secret header.** The `x-origin-verify` header is added by CloudFront to the
   _origin_ request, after the distribution's web ACL has evaluated the viewer request, so the CloudFront
   ACL never sees it; and AWS WAF cannot be associated with an API Gateway HTTP API at all — only with REST
   APIs (verified 2026-09-24, see References). The header is validated by the API's Lambda authorizers as
   their first step ([ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md), decision point 5). The
   WAF's job at each entry is the rule table above; origin verification is the authorizers'.

## Alternatives Considered

### Alternative A: One WAF policy for every entry

- **Description:** A single web ACL with the full rule set, associated with all three entries.
- **Pros:** One thing to author and audit.
- **Cons:** Behind Amplify's proxy every request shares Amplify's IP: the allowlist and the rate limit
  become meaningless or harmful; managed rule groups evaluated twice on the same request.
- **Rejected because:** IP-based rules are only correct where the real IP is visible.

### Alternative B: No WAF on `web-api.*` — trust the secret header

- **Description:** Rely on the origin-verification header alone for the web API distribution.
- **Pros:** One fewer ACL; lower per-request cost on the busiest path.
- **Cons:** The header proves the request came through Amplify, not that its body is safe; a payload
  attack that passes Amplify's rules would reach API Gateway uninspected.
- **Rejected because:** Defence in depth — the lean ACL costs little and closes that gap.

### Alternative C: WAF only on a single CloudFront in front of Amplify and the API

- **Description:** The earlier sketch's topology with one ACL at its one distribution.
- **Pros:** One entry, one ACL, real client IP everywhere.
- **Cons:** Requires the single-CloudFront topology.
- **Rejected because:** ADR-007 rejected that topology; Amplify keeps its own entry and native WAF.

## Risk Assessment — ITsec

- **Information impacted:** availability of all three entries; the payloads reaching Lambda; the dev
  environments' exposure.
- **Trust principles at risk:** Availability (abuse, floods), Security (injection, bots), Confidentiality
  in dev (an unrestricted dev entry leaks pre-release behaviour).
- **Risk rating:** MEDIUM until the concrete rule groups and thresholds are chosen and observed in a
  real deployment.
- **Mitigation:** per-entry ACLs as above; dev allowlists in shared IP sets; managed rule groups kept
  current by AWS; sampled-request logging on every ACL to tune thresholds.

## Consequences

### Positive

- Each rule runs where it is correct; no false positives from an upstream proxy's address.
- Dev entries are private by IP without any code change in the applications.
- Rules and allowlists are defined once and reused by every entry owner.

### Negative

- Three ACLs to keep coherent, in a region (`us-east-1`) different from the workloads (`eu-west-1`).
- Adding a developer's address to a dev allowlist is a `cdk-platform-infra` change, not a per-repo one.
- WAF cost per request on the two API entries in addition to Amplify's.

### Constraints Introduced

- Every internet-facing entry — Amplify app, CloudFront distribution — has a web ACL associated before
  it serves traffic.
- Rules that depend on the client IP (allowlists, per-IP rate limits, geo/bot rules keyed on IP) are
  placed only on entries that see the real client IP; never on `web-api.*`.
- Web ACLs and IP sets are owned by `cdk-platform-infra` in `us-east-1`; entry owners associate them and
  do not define rules of their own.
- Dev allowlists live in the shared IP sets, not in per-repository configuration.
- No WAF rule is relied on to validate the origin-verification header; that check belongs to the API
  authorizers (ADR-007) and a web ACL that claims to perform it is a defect.

## Open items before acceptance

1. Confirm the ownership split: web ACLs and IP sets in `cdk-platform-infra`, associations in each
   entry's repository — and that consumers add no rules of their own.
2. The dev IP allowlist implies dev is private: does it also cover the landing at `dev.chocala.cloud`?
3. Which managed rule groups, rate-limit thresholds and bot-control level apply to each entry?

## References

- [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) — the entries this ADR protects.
- [`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md) — the Amplify entry.
- AWS, [Resources that you can protect with AWS WAF](https://docs.aws.amazon.com/waf/latest/developerguide/how-aws-waf-works-resources.html) — CloudFront distributions, API Gateway REST APIs and Amplify apps are protectable; HTTP APIs are not listed (checked 2026-09-24).
- AWS, [Choose between REST APIs and HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html) — "AWS WAF: REST API Yes, HTTP API No" (checked 2026-09-24).
- AWS docs — _AWS WAF web ACLs_ (CloudFront scope, `us-east-1`); _Amplify Hosting — Firewall support_; _AWS Managed Rules_.
