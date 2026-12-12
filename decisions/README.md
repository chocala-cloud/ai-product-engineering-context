# Architecture Decision Records (ADRs) — arc42 §9

This folder holds **product/system ADRs**: technical/architectural decisions about how _this system_ is built (gRPC vs REST, the data store, a service boundary, etc.). Decisions about how the _repository itself_ is built live in [`../methodology/`](../methodology/README.md), kept deliberately separate ([ADR-012](../methodology/ADR-012-decision-records-architecture-and-business.md)).

- **Format:** Nygard + MADR frontmatter; **immutable once accepted** — supersede with a new ADR, never edit ([ADR-004](../methodology/ADR-004-adrs-immutable.md)).
- **One decision per ADR.** Significant, hard-to-reverse, or cross-cutting decisions.
- **Business is upstream:** an ADR references the BDR(s) that motivate it in [`../business-decisions/`](../business-decisions/README.md).
- **The reviewer reads these:** write the `Constraints Introduced` section as clear, enforceable rules — the CI reviewer checks code against them ([ADR-011](../methodology/ADR-011-ai-mr-review-against-context.md)).
- **Naming:** `ADR-NNN-short-slug.md`.

Start by copying [`_template.md`](_template.md).

## Index

All fifteen are `proposed` (drafted 2026-09-24 — ADR-001…006 from the author's recorded rationale,
ADR-007, 009 and 010 from the architecture views the author supplied; ADR-011 drafted 2026-09-27 from
the `cdk-platform-infra` code and spec; ADR-012 drafted 2026-09-28 and ADR-013/014 on 2026-09-29 from the
author's organization note and the design discussion of those days; ADR-015 on 2026-09-30 from the kudos design discussion of 2026-09-29; ADR-016 on 2026-11-06 from the author's decision on where the web's view logic lives; ADR-017 on 2026-11-16 from a review of the code against 2025–2026 industry practice; accepted per ADR via PR). ADR-001…006 were updated on
2026-09-27 for what the first real deploys changed — while `proposed`, a record is edited in place
([ADR-004](../methodology/ADR-004-adrs-immutable.md) applies once accepted). ADR-002, ADR-007 and
ADR-010 were updated on 2026-10-08 with the author's decisions of that day: SSM names carry the
publishing repository, the web entry's origin secret is a recorded Secrets Manager exception, and the
Amplify web ACL's rules are fixed. **ADR-008 was withdrawn on
2026-09-25 before acceptance** — it covered native clients, which are out of scope for now — and its
number is not reused ([ADR-004](../methodology/ADR-004-adrs-immutable.md): identifiers are append-only).

- [ADR-001: Isolate dev and prod in separate AWS accounts, one CDK stack per account](ADR-001-separate-aws-accounts-per-environment.md)
- [ADR-002: Share infrastructure values between repositories through SSM Parameter Store, and let the repository that controls a resource's lifecycle own it](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)
- [ADR-003: Authenticate web subscribers through a BFF: Cognito managed login completed by `lambda-auth` with a confidential client, session stored in DynamoDB, `__Host-avl-session` cookie](ADR-003-authenticate-with-cognito-managed-login.md)
- [ADR-004: Host the Next.js frontends on AWS Amplify Hosting (SSR, WEB_COMPUTE), pinned to the Next.js major Amplify supports](ADR-004-host-frontends-on-amplify-hosting.md)
- [ADR-005: Dev auto-builds main; production releases from a dedicated deploy-prod branch, driven by a `v*` tag — no approval step and no tag ruleset](ADR-005-prod-releases-via-deploy-prod-branch.md) — superseded by ADR-022
- [ADR-006: GitHub Actions authenticates to AWS through OIDC-federated roles; no long-lived credentials anywhere](ADR-006-github-actions-oidc-to-aws.md)
- [ADR-007: Expose the platform API as API Gateway HTTP APIs — the web API reached only through the Amplify apps' `/api/*` proxy, with the origin header inserted by Amplify's WAF, and a CloudFront + WAF public entry `api.<zone>` reserved for the mobile app](ADR-007-api-entries-cloudfront-waf-http-apis.md)
- ADR-008 — withdrawn 2026-09-25 (native clients, out of scope for now); number reserved.
- [ADR-009: Authorise every business request with Cedar policies evaluated against the user context built by the API authorizers](ADR-009-authorization-with-cedar-policies.md)
- [ADR-010: Protect each entry with AWS WAF where it sees the real client — Amplify's native WAF for the web (which also inserts the web API's origin header) and a full WAF on the mobile app's public-API distribution](ADR-010-waf-per-entry.md)
- [ADR-011: Route 53 hosted zones are created by hand and imported by ID; CDK owns every record inside them, including the static NS delegation of the dev zone](ADR-011-hosted-zones-created-by-hand-imported-by-id.md)
- [ADR-012: Customers are organizations — several per person, named on every request (`X-Org`, the organization's slug) and resolved by the API authorizers from memberships; identity, person and organization are separate services](ADR-012-organizations-resolved-by-authorizers.md)
- [ADR-013: Onboarding is user-driven and synchronous — a person exists only when the human provides their data; what has one correct answer (the free subscription) is provisioned asynchronously from the organization's creation event](ADR-013-onboarding-user-driven-free-tier.md)
- [ADR-014: Subscriptions (the plan an organization is on) and billing (the adapter to the external payment engine) are separate services; no provider is named in the domain](ADR-014-subscriptions-and-billing-boundary.md)
- [ADR-015: Kudos is its own service (`svc-kudos`) with eleven DynamoDB tables; business rules are enforced as write conditions and rankings are precomputed from the tables' streams](ADR-015-kudos-service-and-tables.md)
- [ADR-016: The Next.js server is the web's view BFF; domain Lambdas serve client-agnostic resources and API Gateway routes straight to them](ADR-016-nextjs-server-is-the-web-view-bff.md)
- [ADR-017: Group Lambda functions by module; no synchronous Lambda-to-Lambda calls; keep consistency inside one deployable; use events only for side effects](ADR-017-function-granularity-and-cross-boundary-communication.md)
- [ADR-018: Teams group members inside an organization; a kudo records its recipient's teams when given, and each team's feed is indexed from the kudos stream](ADR-018-teams-and-team-feed.md)
- [ADR-019: Notifications are a module of their own: other modules send it typed commands through its SQS queue, and it delivers email through SES at a controlled rate, recording every delivery](ADR-019-notifications-module-command-queue-ses.md)
- [ADR-020: Files go through a documents module that signs direct uploads to S3 by organization and purpose; a member import is a Step Functions workflow started by the uploaded document](ADR-020-documents-module-and-asynchronous-member-import.md)
- [ADR-021: Rename the GitHub organization `avila-labs-dev` to `chocala-cloud` without breaking a deploy: every deploy role trusts both names during the switch, and nothing in AWS is renamed](ADR-021-rename-github-organization-to-chocala-cloud.md). Drafted 2026-12-01 in AVL-50; realises [BDR-006](../business-decisions/BDR-006-public-repositories-one-organization-per-product.md). ADR-019 and ADR-020 are reserved by AVL-46, which is still in progress.
- [ADR-022: Production releases need the owner twice: only the owner creates release tags, and the owner approves each production deploy in the GitHub environment `production`](ADR-022-production-releases-approved-by-the-owner.md)
- [ADR-023: Members are persons — an invitation provisions the invitee's Cognito user and identity, Cognito sends a new user's invitation with a temporary password, and the person is created in their first session](ADR-023-members-are-persons-and-invitations-provision-the-identity.md). Drafted 2026-12-11 in AVL-46.
