# Architecture Decision Records (ADRs) — arc42 §9

This folder holds **product/system ADRs**: technical/architectural decisions about how _this system_ is built (gRPC vs REST, the data store, a service boundary, etc.). Decisions about how the _repository itself_ is built live in [`../methodology/`](../methodology/README.md), kept deliberately separate ([ADR-012](../methodology/ADR-012-decision-records-architecture-and-business.md)).

- **Format:** Nygard + MADR frontmatter; **immutable once accepted** — supersede with a new ADR, never edit ([ADR-004](../methodology/ADR-004-adrs-immutable.md)).
- **One decision per ADR.** Significant, hard-to-reverse, or cross-cutting decisions.
- **Business is upstream:** an ADR references the BDR(s) that motivate it in [`../business-decisions/`](../business-decisions/README.md).
- **The reviewer reads these:** write the `Constraints Introduced` section as clear, enforceable rules — the CI reviewer checks code against them ([ADR-011](../methodology/ADR-011-ai-mr-review-against-context.md)).
- **Naming:** `ADR-NNN-short-slug.md`.

Start by copying [`_template.md`](_template.md).

## Index

All fourteen are `proposed` (drafted 2026-09-24 — ADR-001…006 from the author's recorded rationale,
ADR-007, 009 and 010 from the architecture views the author supplied; ADR-011 drafted 2026-09-27 from
the `cdk-platform-infra` code and spec; ADR-012 drafted 2026-09-28 and ADR-013/014 on 2026-09-29 from the
author's organization note and the design discussion of those days; ADR-015 on 2026-09-30 from the kudos design discussion of 2026-09-29; accepted per ADR via PR). ADR-001…006 were updated on
2026-09-27 for what the first real deploys changed — while `proposed`, a record is edited in place
([ADR-004](../methodology/ADR-004-adrs-immutable.md) applies once accepted). ADR-002, ADR-007 and
ADR-010 were updated on 2026-10-08 with the author's decisions of that day: SSM names carry the
publishing repository, the web entry's origin secret is a recorded Secrets Manager exception, and the
Amplify web ACL's rules are fixed. They were updated again on 2026-10-12 with the author's cost-driven
WAF decisions: no dev IP allowlist (Amplify basic auth gates dev), a `waf.enabled` toggle and an
origin-verify mode `off | insert | enforce` in `cdk-platform-infra`, and an origin secret kept in every
environment; and, in ADR-001 and ADR-002, the environment slug `development|production` in stack
names, SSM paths and secret names, with `DEVELOPMENT|PRODUCTION` in the `Environment` tag. **ADR-008 was withdrawn on
2026-09-25 before acceptance** — it covered native clients, which are out of scope for now — and its
number is not reused ([ADR-004](../methodology/ADR-004-adrs-immutable.md): identifiers are append-only).

- [ADR-001: Isolate dev and prod in separate AWS accounts, one CDK stack per account](ADR-001-separate-aws-accounts-per-environment.md)
- [ADR-002: Share infrastructure values between repositories through SSM Parameter Store, and let the repository that controls a resource's lifecycle own it](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)
- [ADR-003: Authenticate web subscribers through a BFF: Cognito managed login completed by `lambda-auth` with a confidential client, session stored in DynamoDB, `__Host-avl-session` cookie](ADR-003-authenticate-with-cognito-managed-login.md)
- [ADR-004: Host the Next.js frontends on AWS Amplify Hosting (SSR, WEB_COMPUTE), pinned to the Next.js major Amplify supports](ADR-004-host-frontends-on-amplify-hosting.md)
- [ADR-005: Dev auto-builds main; production releases from a dedicated deploy-prod branch, driven by a `v*` tag that a ruleset restricts — no approval step](ADR-005-prod-releases-via-deploy-prod-branch.md)
- [ADR-006: GitHub Actions authenticates to AWS through OIDC-federated roles; no long-lived credentials anywhere](ADR-006-github-actions-oidc-to-aws.md)
- [ADR-007: Expose the platform API as API Gateway HTTP APIs — the web API reached only through the Amplify apps' `/api/*` proxy, with the origin header inserted by Amplify's WAF, and a CloudFront + WAF public entry `api.<zone>` reserved for the mobile app](ADR-007-api-entries-cloudfront-waf-http-apis.md)
- ADR-008 — withdrawn 2026-09-25 (native clients, out of scope for now); number reserved.
- [ADR-009: Authorise every business request with Cedar policies evaluated against the user context built by the API authorizers](ADR-009-authorization-with-cedar-policies.md)
- [ADR-010: Protect each entry with AWS WAF where it sees the real client — Amplify's native WAF for the web (which also inserts the web API's origin header) and a full WAF on the mobile app's public-API distribution](ADR-010-waf-per-entry.md)
- [ADR-011: Route 53 hosted zones are created by hand and imported by ID; CDK owns every record inside them, including the static NS delegation of the dev zone](ADR-011-hosted-zones-created-by-hand-imported-by-id.md)
- [ADR-012: Customers are organizations — several per person, named on every request (`X-Org-Id`) and resolved by the API authorizers from memberships; identity, person and organization are separate services](ADR-012-organizations-resolved-by-authorizers.md)
- [ADR-013: Onboarding is user-driven and synchronous — a person exists only when the human provides their data; what has one correct answer (the free subscription) is provisioned asynchronously from the organization's creation event](ADR-013-onboarding-user-driven-free-tier.md)
- [ADR-014: Subscriptions (the plan an organization is on) and billing (the adapter to the external payment engine) are separate services; no provider is named in the domain](ADR-014-subscriptions-and-billing-boundary.md)
- [ADR-015: Kudos is its own service (`svc-kudos`) with ten DynamoDB tables; business rules are enforced as write conditions and rankings are precomputed from the tables' streams](ADR-015-kudos-service-and-tables.md)
