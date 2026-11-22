---
type: infrastructure
scope: system-wide
section_path: arc42/§7-deployment
last_updated: 2026-11-22
status: needs-review
tags:
  [
    infrastructure,
    dns,
    route53,
    hosted-zones,
    delegation,
    porkbun,
    chocala-cloud,
    ssm,
    cdk,
  ]
related_docs:
  [
    infrastructure/README.md,
    infrastructure/aws-accounts-and-environments.md,
    infrastructure/frontend-hosting-amplify.md,
    decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    patterns/cross-repo-infrastructure-contracts.md,
    repos/cdk-platform-infra/CONTEXT.md,
    repos/cdk-platform-infra/patterns/platform-stack.md,
    risks/hosted-zones-outside-infrastructure-as-code.md,
  ]
---

# Infrastructure: DNS — the `chocala.cloud` hosted zones and the dev delegation

> `status` is `needs-review`: AI-drafted from the code on 2026-09-27; SSM names updated on 2026-10-08 to the producer-repository scheme; updated on 2026-10-12 for the environment slug (`cdk-platform-infra` AVL-3, `web-subscriptions` AVL-4) and the wildcard certificate (AVL-2), with the records read from both zones that day; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.
>
> Updated on 2026-11-22 from the merged code for AVL-26 (`cdk-platform-infra` `4a7036f`): the email
> records of the zone. Not read from the accounts. AI-drafted; verify before relying on it (ADR-015).

## Summary

The platform's DNS is two public Route 53 hosted zones, one per AWS account: **`chocala.cloud` in the prod account** and **`dev.chocala.cloud` in the dev account**, the second delegated from the first by an NS record. The zones were created by hand and are imported by `cdk-platform-infra`, which owns the delegation record and publishes each zone's ID and name to SSM; every other record inside them is created by the repository that owns the host — today the Amplify domain associations of `web-subscriptions` ([ADR-011](../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)). This document is the deployment view of DNS (arc42 §7): what resolves where, which repository writes which record, and the manual objects that exist outside code. As of 2026-09-27 the `Platform-<env-slug>` stacks are deployed in both accounts and both frontends serve on their custom hostnames — verified from Route 53, CloudFormation and public resolvers (see _Current State_).

## Current State

- **Registrar: Porkbun.** `chocala.cloud` is registered at Porkbun; its authoritative name servers were replaced by the four name servers of the prod hosted zone. Porkbun's parking records were the only thing there before. The prod name servers appear nowhere in code — CDK never needs them.
- **Prod zone `chocala.cloud`** — created by hand in the prod account; imported by ID in `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py` ([ADR-013](../methodology/ADR-013-content-origin.md): the ID is referenced, not copied). Records it holds today: the **NS delegation** `dev.chocala.cloud` → the dev zone's four name servers (TTL two days), created by `Platform-production`; the DNS-validation record of the platform's wildcard certificate, from `PlatformGlobal-production`; the alias A record `auth.chocala.cloud` of the Cognito custom domain and the three DKIM CNAMEs of the zone's SES identity, from `PlatformAuth-production`; and the records Amplify creates for the prod frontends — the apex (`chocala.cloud`, landing, plus `www`), `app.chocala.cloud` (subscriptions) and their certificate validation records — through the `ChocalaWeb-production` stack of `web-subscriptions` ([`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md)).
- **Dev zone `dev.chocala.cloud`** — created by hand in the dev account; imported by ID in the same file. Records: the Amplify records for `dev.chocala.cloud` (landing) and `app.dev.chocala.cloud` (subscriptions) with their validation records, through `ChocalaWeb-development`, the validation record of the wildcard certificate from `PlatformGlobal-development`, and `auth.dev.chocala.cloud` plus the three SES DKIM CNAMEs from `PlatformAuth-development`. `Platform-development` creates no record — it only publishes the parameters.
- **Published parameters** (`String`, `eu-west-1`, one pair per account): `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id` and `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-name`, created by `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py` and pinned by exact name in `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_stack.py`. No consumer reads them yet: `web-subscriptions` lets Amplify find the zone by name in the same account and needs no parameter.
- **Hosts, current and target.** Every platform host is a name in one of the two zones:

  | Host                                               | Owner of the record    | Status                                                                                                             |
  | -------------------------------------------------- | ---------------------- | ------------------------------------------------------------------------------------------------------------------ |
  | `<zone>` (apex), `www.`                            | `web-subscriptions`    | current — Amplify domain association, landing                                                                      |
  | `app.<zone>`                                       | `web-subscriptions`    | current — Amplify domain association, subscriptions                                                                |
  | `dev.chocala.cloud` (NS)                           | `cdk-platform-infra`   | current — delegation in the prod zone                                                                              |
  | `auth.<zone>`                                      | `cdk-platform-infra`   | current — Cognito managed-login custom domain                                                                      |
  | `mail.<zone>` (MX, SPF TXT), `_dmarc.<zone>` (TXT) | `cdk-platform-infra`   | current since AVL-26 — SES MAIL FROM domain and the zone's DMARC policy (`p=quarantine`); DKIM records since AVL-4 |
  | `api.<zone>`                                       | public entry (unnamed) | target — CloudFront distribution, mobile app only                                                                  |

  The email records are written by `PlatformAuth-<env-slug>`
  (`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_auth_stack.py`); whether they resolve was
  left to verify after the AVL-26 deploy.

  The web API has **no** record: since ADR-007's revision of 2026-09-29 it is reached only through the Amplify proxy, on its `execute-api` URL.

  where `<zone>` is `chocala.cloud` in prod and `dev.chocala.cloud` in dev.

- **Deploy order.** `Platform*-production` before `Platform*-development`: the delegation lives in prod, and anything in the dev zone that validates through public DNS needs it to resolve first. Verification after a deploy: `dig NS dev.chocala.cloud @8.8.8.8 +short` returns the four dev name servers; `aws ssm get-parameters-by-path --path /avila-labs/<env-slug> --recursive` lists the two DNS parameters in each account (in `eu-west-1`; the certificate ARN is under the same path in `us-east-1`). Recreating the web's Amplify domains (AVL-4) means deleting the Amplify records first and keeping NS, SOA, the `dev` delegation and the platform certificate's validation CNAME (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md`) — and, since `PlatformAuth` exists, the `auth.` alias and the `_domainkey` CNAMEs too.
- **Verified on 2026-09-27 from both accounts and public resolvers.** Each account holds exactly one hosted zone, with the ID the configuration imports. The prod zone has eight record sets: its own NS and SOA, the **NS delegation of `dev.chocala.cloud`** (TTL 172800, the four dev name servers), an A alias for the apex and one for `app.` to their CloudFront distributions, a `www` CNAME to the apex's distribution, and two ACM validation CNAMEs — the last five written by Amplify. The dev zone has six: NS, SOA, the two A aliases and two validation CNAMEs. Public resolvers return the prod zone's four name servers for `chocala.cloud` (the registrar setting holds) and the four dev name servers for `dev.chocala.cloud` (the delegation holds); the five frontend hosts resolve to CloudFront addresses; `auth.<zone>` does not resolve in either zone (target). Both `Platform-<env-slug>` stacks were `CREATE_COMPLETE`, protection on in prod, and the two DNS parameters existed in each account with the zone's ID and name. **Re-read on 2026-10-12**, after the stacks were recreated under the slug names: the prod zone has nine record sets and the dev zone seven — the same as above plus, in each, one more validation CNAME (the platform wildcard certificate's, per the web repository's README; the records do not name their owner). **Read again later that day**, after `PlatformAuth` was deployed: the prod zone has thirteen record sets and the dev zone eleven — adding in each the `auth.` A alias and three `_domainkey` CNAMEs — and `auth.chocala.cloud` / `auth.dev.chocala.cloud` resolve to CloudFront addresses.

## Configuration

| Concern                                      | Where it is decided                                                                                                    |
| -------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Zone IDs, zone names, dev name servers       | `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py` (constants, validated dataclasses)               |
| The delegation record                        | `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py` (one `NsRecord` per delegation)                |
| Frontend hostnames (`<zone>`, `app.`, `www`) | `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts`, `domain` block                               |
| Registrar name servers                       | Porkbun account (outside code; the four prod-zone name servers)                                                        |
| Published zone parameters                    | SSM `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id`, `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-name` |

## Constraints

- **Never create a hosted zone from code**, in any repository; import by ID (platform) or let the service find the zone by name in its own account (Amplify) — [ADR-011](../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md).
- **A record is created by the repository that owns its host**, inside the imported zone; the only manual objects are the two zones and the registrar setting.
- **Each account writes only its own zone.** The delegation is the one cross-account link, and it is a static record in the parent — no cross-account role ([ADR-001](../decisions/ADR-001-separate-aws-accounts-per-environment.md)).
- **Platform deploys go prod first.**
- **Never recreate a zone.** Its name servers would change; the registrar (prod) or the delegation constants (dev) would then point at a zone that no longer exists ([`risks/hosted-zones-outside-infrastructure-as-code.md`](../risks/hosted-zones-outside-infrastructure-as-code.md)).

## Related Decisions

- [ADR-011](../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md): zones by hand, imported by ID; CDK owns the records; static NS delegation; registrar Porkbun.
- [ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md): the zone ID and name are published to SSM, never exported.
- [ADR-001](../decisions/ADR-001-separate-aws-accounts-per-environment.md): one zone per account; the delegation is the deliberate cross-account link.
