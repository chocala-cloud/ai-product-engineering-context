---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-10-12
status: proposed
authors: []
tags:
  [route53, dns, hosted-zones, delegation, registrar, porkbun, cdk, platform]
related_docs:
  [
    decisions/ADR-001-separate-aws-accounts-per-environment.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
    infrastructure/dns-hosted-zones.md,
    infrastructure/aws-accounts-and-environments.md,
    repos/cdk-platform-infra/CONTEXT.md,
    repos/cdk-platform-infra/patterns/platform-stack.md,
    risks/hosted-zones-outside-infrastructure-as-code.md,
  ]
---

# ADR-011: Route 53 hosted zones are created by hand and imported by ID; CDK owns every record inside them, including the static NS delegation of the dev zone

**Status:** Proposed
**Date:** 2026-09-27
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-27 from the `cdk-platform-infra` code and the rationale its author recorded in the
> repository's local design spec of 2026-09-24 (git-ignored). A named human must own this record — verify
> every claim and fill **Authors** — before it is accepted (ADR-015).

## Overview

The two public hosted zones of the platform — `chocala.cloud` in the prod account and `dev.chocala.cloud`
in the dev account — were **created once by hand** in the Route 53 console and are **imported by ID** by
`cdk-platform-infra`, which never creates a zone. CDK manages every record inside them; the first is the
NS record in the prod zone that delegates `dev.chocala.cloud` to the dev zone's four name servers, written
as **static values in configuration**. The domain stays registered at **Porkbun**, whose name servers point
at the prod zone. This is the first decision recorded from the platform repository and the one every
custom domain (`app.`, `auth.`, and the mobile entry's `api.`) depends on. The web API has no custom
domain since ADR-007's revision of 2026-09-29.

## Motivation / Context

`web-subscriptions` needs a hosted zone in each account to enable its custom domains
([ADR-004](ADR-004-host-frontends-on-amplify-hosting.md)), and `cdk-platform-infra` is the owner of DNS
([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)). The naive option — let CDK create the
zones — has a property the author judged unacceptable: a Route 53 zone gets **new name servers every time
it is created**, and the root zone's name servers live **outside AWS**, at the registrar. A stack
replacement, a `cdk destroy` or a construct-ID change would silently hand out a zone the registrar no
longer points at, and DNS would break until someone updated Porkbun by hand. The same holds one level
down: the delegation record in the prod zone would have to follow the dev zone's name servers.

State on 2026-09-27, verified against `cdk-platform-infra` at HEAD `f09e6cf`: the decision is implemented
in `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py` and
`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py`, and both `Platform-<env-slug>` stacks
are deployed — verified from the accounts the same day: one hosted zone per account with the configured
ID, the NS record for `dev.chocala.cloud` in the prod zone with the four dev name servers and a
two-day TTL, public resolvers returning the prod zone's name servers for `chocala.cloud` (the registrar
setting) and the dev zone's for `dev.chocala.cloud` (the delegation), and CloudTrail placing both
`ExecuteChangeSet` calls in a workstation session, prod before dev. The registrar step (Porkbun name
servers → the prod zone) and the two zone creations are recorded in the author's spec as done before the
first deploy; `web-subscriptions` has since enabled `domain.enabled` in both environments on that basis.

## Decision

1. **Both hosted zones are created manually, once**, in the console of their account — `chocala.cloud` in
   prod, `dev.chocala.cloud` in dev — and never by any stack. `cdk-platform-infra` forbids
   `route53.HostedZone` and `route53.PublicHostedZone`
   (`${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/cdk-synth.md`; a zone may be imported as a
   public zone where SES needs it), and
   `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_stack.py` asserts zero
   `AWS::Route53::HostedZone` in the template.
2. **Zones are imported by ID** with `HostedZone.from_hosted_zone_attributes` — not `from_lookup`, so
   `cdk synth` needs no AWS access. The zone IDs are constants in `environments.py`, validated against
   `Z[A-Z0-9]+` so that a placeholder can never reach a deploy. They are configuration, not secrets, and
   are referenced from this record rather than copied ([ADR-013](../methodology/ADR-013-content-origin.md)).
3. **CDK owns the contents of the zones.** Every record — the delegation today; the Amplify domain
   records that `web-subscriptions` creates through its domain associations; the future `auth.<zone>` alias —
   is created by the repository that owns the host, inside the imported zone.
4. **The delegation of `dev.chocala.cloud` is a static NS record** in the prod zone, values taken from the
   dev zone's four name servers as constants in the prod configuration, TTL two days. No cross-account
   IAM role and no lookup: the dev zone is manual, so its name-server set is known and stable. The
   configuration validates that a delegation names a strict subdomain and carries exactly four servers.
5. **The registrar stays Porkbun**, with its name servers replaced by the four of the prod zone (Porkbun's
   parking records were the only thing there; nothing was migrated). The prod name servers are **not** in
   the code — CDK does not use them.
6. **Deploy order is prod, then dev**: the delegation lives in the prod stack, and anything in the dev
   zone that validates through public DNS (the planned dev wildcard certificate) needs it first.
7. **Zone ID and name are published** to SSM as `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id` and
   `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-name` for consumers that need to create records or validate certificates
   in the zone ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)).

## Alternatives Considered

### Alternative A: CDK creates the zones (`PublicHostedZone`) and publishes their name servers

- **Description:** The platform stack owns the zones end to end; the registrar and the parent delegation
  are updated from stack outputs after each deploy.
- **Pros:** Everything in code; no manual step; `cdk destroy` of a fresh account is clean.
- **Cons:** Any replacement of the zone resource changes its name servers; the registrar (outside AWS) and
  the parent's NS record then point at a zone that no longer exists, and DNS is down until a human
  intervenes. A stateful resource whose identity lives outside the account.
- **Rejected because:** The root zone's identity is anchored at Porkbun; the author chose one rule —
  "zones manual, contents CDK" — and one code path for both environments.

### Alternative B: Cross-account delegation through a role (`CrossAccountZoneDelegationRecord`)

- **Description:** The dev stack assumes a role in the prod account to write its own NS record into the
  parent zone, so the delegation follows the dev zone automatically.
- **Pros:** No name servers copied into configuration; a recreated dev zone re-delegates itself.
- **Cons:** A cross-account IAM role from dev into prod — exactly the link
  [ADR-001](ADR-001-separate-aws-accounts-per-environment.md) forbids — and a custom resource in the
  delegation path.
- **Rejected because:** The dev zone is manual and stable, so a static record with four constants is
  sufficient and keeps the accounts isolated.

### Alternative C: Move the domain to Route 53 Registrar

- **Description:** Transfer `chocala.cloud` so that the registrar and the zone live in the same AWS
  account.
- **Pros:** One vendor; the registrar's name servers could be managed from AWS.
- **Cons:** A transfer for no functional gain; CDK still could not manage the registrar's name-server
  setting safely.
- **Rejected because:** _not recorded_ as evaluated; the spec states the domain is already owned at
  Porkbun and only its name servers were changed.

## Consequences

### Positive

- The zones' identities — and therefore the registrar setting and the delegation — never change because
  of a deploy; `cdk destroy` of either platform stack removes records and parameters, never a zone.
- Synth is offline; tests use a fake zone ID and assert the shape of the delegation without real values.
- The same code path serves both environments; only the delegations tuple differs.

### Negative

- Two console steps and one registrar step exist outside code and must be reproduced by hand in a new
  account ([`risks/hosted-zones-outside-infrastructure-as-code.md`](../risks/hosted-zones-outside-infrastructure-as-code.md)).
- If the dev zone is ever recreated, four constants in the prod configuration must be updated and prod
  redeployed before dev resolves again.
- Prod must be deployed before dev whenever the delegation or a DNS-validated resource in the dev zone
  changes.

### Constraints Introduced

- No stack in any repository creates a Route 53 hosted zone; a zone is imported by ID from the
  `environments.py` of `cdk-platform-infra`, or read from `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id` by a consumer.
- Every DNS record inside the zones is created by code, in the repository that owns the host, never by
  hand — the only manual objects are the two zones and the registrar's name-server setting.
- The delegation of a child zone is a static NS record in the parent's configuration, validated for
  exactly four name servers and a strict subdomain.
- Platform deploys go prod first, then dev.

## Testing

`${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_stack.py` asserts that no hosted
zone is created, that a zone without delegations has no record set, and that a parent zone carries exactly
one NS record with the child's name, four values and a two-day TTL;
`${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/config/test_environments.py` asserts the validation
rules and that prod delegates exactly the dev zone. The first deploy was verified by the author with
`dig NS dev.chocala.cloud` against public resolvers (procedure in the local guide; not linkable) and
re-checked for this record on 2026-09-27 from Route 53 and public resolvers
([`infrastructure/dns-hosted-zones.md`](../infrastructure/dns-hosted-zones.md)).

## Next Steps

- Record the manual zone creation and the Porkbun setting as a runbook in
  [`infrastructure/dns-hosted-zones.md`](../infrastructure/dns-hosted-zones.md) (done in this draft) and
  keep it current.
- Name the authors and accept.

## References

- [`infrastructure/dns-hosted-zones.md`](../infrastructure/dns-hosted-zones.md) — the deployment view: zones, delegation, registrar, parameters.
- [`repos/cdk-platform-infra/patterns/platform-stack.md`](../repos/cdk-platform-infra/patterns/platform-stack.md) — the mechanism.
- The author's local design spec of 2026-09-24 in the `cdk-platform-infra` repository (git-ignored, not linkable) — decisions D1–D3 this record follows.
- AWS Route 53 developer guide — _Routing traffic for subdomains_ (delegating a subdomain with an NS record), _Migrating DNS service for a domain that is in use_.
