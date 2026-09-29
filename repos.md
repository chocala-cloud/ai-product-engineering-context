---
type: reference
scope: system-wide
section_path: arc42/§1-§5
last_updated: 2026-09-24
status: needs-review
tags: [repositories, services, system-map, registry]
related_docs:
  [
    methodology/ADR-013-content-origin.md,
    methodology/ADR-024-env-anchored-repo-references.md,
    repos/README.md,
    architecture/README.md,
    architecture/system-landscape.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
  ]
---

# Repositories Map

The map of every service and repository in the system (arc42 §1 + §5) — the entry point for understanding "what exists and what talks to what". Each entry is a short, high-signal summary; implementation-level guidance for a repo lives in `repos/<service>/CONTEXT.md` ([ADR-009](methodology/ADR-009-context-md-agent-skills.md)).

**API contracts are referenced, never duplicated.** Each service points to its authoritative contract (OpenAPI/Swagger URL, `.proto`, GraphQL schema, route config) — this repo never holds a copy ([`methodology/ADR-013-content-origin.md`](methodology/ADR-013-content-origin.md)).

**Where the repos live.** Code is referenced by an **env-anchored path** — `${AVILA_REPOS_ROOT}/<repo>/…`, never a relative path ([ADR-024](methodology/ADR-024-env-anchored-repo-references.md)). Define **`AVILA_REPOS_ROOT`** — the local folder that holds the organization's repositories side by side, one directory per repository, named exactly as on GitHub (see `dotenvs/local/example.env` / `.envrc` / `make require-env`); references like `${AVILA_REPOS_ROOT}/web-subscriptions` then resolve **without any clone/pull/online/MCP** ([ADR-019](methodology/ADR-019-discoverability.md)). GitHub has no nested groups, so the layout is **flat**: the directory name _is_ the repository name. Canonical remotes (setup only): `git@github.com:avila-labs-dev/<repo>.git`.

**This file is the registry.** Every repository has a level-3 heading of the exact form ### `<repo>` — one inline-code span holding the repository name as it appears on GitHub. `_ci/validate_repo_refs.py` reads those headings to learn which names denote a source repository, so a repository-relative path that starts with a registered name and lacks the `${AVILA_REPOS_ROOT}/` prefix is flagged anywhere in the canonical docs. A repository that is not registered here is invisible to the validator: **register it first**, then reference it ([ADR-024](methodology/ADR-024-env-anchored-repo-references.md)).

## Service entry format

For each service, capture:

- **Name** — canonical repository name.
- **Responsibility** — one or two sentences: what it owns.
- **Protocol / role** — how it is reached and how it talks to others (gRPC, GraphQL, REST, events).
- **Contract** — link to the authoritative contract (live Swagger/OpenAPI URL, `.proto` path, GraphQL schema, or gateway route config). _Referenced, not copied._
- **CONTEXT.md** — link to `repos/<service>/CONTEXT.md` for implementation guidance.

---

## Services

Owned services/repositories (external systems are in [`integrations/`](integrations/README.md); the
"what talks to what" picture is in [`architecture/system-landscape.md`](architecture/system-landscape.md)).
Repositories do not share infrastructure values through CloudFormation exports: the contract between them
is SSM Parameter Store, and each resource is owned by the repository that controls its lifecycle
([`patterns/cross-repo-infrastructure-contracts.md`](patterns/cross-repo-infrastructure-contracts.md)).

### `web-subscriptions`

- **Responsibility:** The **frontend monorepo** (Turborepo + pnpm): the public **landing** site and the authenticated **subscriptions** area, both Next.js 15.5 apps rendered server-side, plus the shared UI library, design-token pipeline and utilities they build on. It also carries its **own CDK stacks** — `ChocalaWeb-<env>` per AWS account, plus a flagged `ChocalaWebWaf-<env>` in `us-east-1` — that provision the two Amplify Hosting apps, their **custom domains** (on in both environments), **basic auth on the dev branches**, the **`/api/*` proxy rule** towards the web entry of `bff-web` (behind `webApi.enabled`) and the association of the platform's **WAF** web ACL (behind `waf.enabled`). It owns **no Cognito resource**: the web's client is a confidential client of `bff-web`, where `lambda-auth` completes the login. Per the ownership table fixed on 2026-09-24 it will also own the **session middleware** (`__Host-avl-session` cookie, no tokens in the browser), not written yet — see [`patterns/cross-repo-infrastructure-contracts.md`](patterns/cross-repo-infrastructure-contracts.md). **Deployed** to dev (on merge) and prod (tags `v0.1.0`, `v0.1.1`) as of 2026-09-27.
- **Protocol / role:** HTTPS to browsers at `<zone>` and `app.<zone>`, served by Amplify Hosting (Amplify's native WAF is the target; not associated yet). Target: the landing site also calls the **public API entry** for anonymous data (which routes is open — [ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)). The subscriptions app is a **backend-for-frontend**: with no session it redirects to `/api/auth/login` on its own origin, the `/api/*` proxy carries the browser's calls to the web API entry, and Cognito managed login renders the sign-in ([ADR-003](decisions/ADR-003-authenticate-with-cognito-managed-login.md) — the proxy rule is in code behind a flag; the session middleware is not written yet). Landscape: [`architecture/system-landscape.md`](architecture/system-landscape.md).
- **Contract:** No API is exposed. Its cross-repo contract is the set of SSM parameters it **publishes** (`/avila-labs/<env>/web/<app>/amplify-app-id`, `/avila-labs/<env>/web/<app>/url` — `bff-web` reads the subscriptions URL for its Cognito callback and logout) and, behind flags, **reads** (`/avila-labs/<env>/bff-subscriptions/api-url` from `bff-web`; `/avila-labs/<env>/waf/amplify-web-acl-arn` from platform infrastructure; in dev the hand-made basic-auth `String` parameters) — see [`patterns/cross-repo-infrastructure-contracts.md`](patterns/cross-repo-infrastructure-contracts.md); the authoritative list is `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` (referenced, not copied).
- **CONTEXT.md:** [`repos/web-subscriptions/CONTEXT.md`](repos/web-subscriptions/CONTEXT.md) · internal building blocks in [`repos/web-subscriptions/ARCHITECTURE.md`](repos/web-subscriptions/ARCHITECTURE.md).

### `cdk-platform-infra`

- **Responsibility:** The **shared platform base** in AWS CDK (**Python 3.13**, `uv`) — everything more than one repository depends on and no single application should own. **In code and deployed (2026-09-27):** the `Platform-<env>` stack per account, which imports the Route 53 hosted zones (`chocala.cloud` in the production account, `dev.chocala.cloud` in the DEV account — created by hand, [ADR-011](decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)), writes the NS delegation of the dev zone in prod, and publishes the zone ID and name. **Planned in the author's spec, no code:** the Cognito **User Pool** with its managed-login custom domain `auth.<zone>`, the **Amplify WAF web ACL and IP sets** (`us-east-1`, CloudFront scope) that the web associates, the **wildcard certificates**, the SSM parameters under `/avila-labs/<env>/cognito/`, `acm/` and `waf/`, and a `GithubAccess-<env>` stack with the OIDC deploy roles. The serverless API itself is **not** here: per the ownership table fixed on 2026-09-24 it belongs to `bff-web` (web entry, below) and to the public-entry and backend-services repositories listed under _Planned repositories_ ([`architecture/system-landscape.md`](architecture/system-landscape.md)).
- **Protocol / role:** No runtime protocol — it serves DNS (through Route 53) and, later, identity. Deployed **locally** with `make deploy-prod` then `make deploy-dev` by the platform owner; CI runs checks and synth only ([`infrastructure/ci-cd-github-actions.md`](infrastructure/ci-cd-github-actions.md)).
- **Contract:** **Publishes** `/avila-labs/<env>/dns/zone-id` and `/avila-labs/<env>/dns/zone-name` (no consumer yet), and later the Cognito, certificate and WAF parameters ([`patterns/cross-repo-infrastructure-contracts.md`](patterns/cross-repo-infrastructure-contracts.md)); the authoritative paths are written inline in `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py` and pinned by `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_stack.py`. Exposes no API.
- **CONTEXT.md:** [`repos/cdk-platform-infra/CONTEXT.md`](repos/cdk-platform-infra/CONTEXT.md) · the stack mechanism in [`repos/cdk-platform-infra/patterns/platform-stack.md`](repos/cdk-platform-infra/patterns/platform-stack.md).

### `bff-web`

- **Responsibility:** The **web entry of the platform API** — the backend half of the web's backend-for-frontend. It will own the CloudFront + WAF distribution at `web-api.<zone>` (which adds the origin-verification secret header), the API Gateway **HTTP API · web** (no default endpoint), **`lambda-auth`** (completes the OAuth 2.0 code + PKCE flow against Cognito managed login with the web's **confidential** client, issues and refreshes the session), the **session authorizer** (validates the secret header, turns the `__Host-avl-session` cookie into the user context `{ identityId, personId?, orgId?, role?, via? }`, resolving the organization named by `X-Org-Id` — [ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md)), the DynamoDB **`sessions`** table, and the web's Cognito client with its secret as an SSM `SecureString` parameter ([ADR-003](decisions/ADR-003-authenticate-with-cognito-managed-login.md), [ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)). **State on 2026-09-29:** renamed from `bff-subscriptions` to `bff-web` on 2026-09-29 (the local empty directory follows; the web's proxy parameter still carries the old name — see the web entry above); no code. It will also serve `GET /auth/session` (what the session holds, for the web to derive its onboarding step — [ADR-013](decisions/ADR-013-onboarding-user-driven-free-tier.md)) and own the KMS key that seals the login cookie and encrypts refresh tokens. It creates no person and no organization: `lambda-auth` reads `svc-identity`'s `identities` table and invokes its `Register` on an unknown `sub` ([ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md)).
- **Protocol / role:** HTTPS **from the Amplify `/api/*` proxy of the subscriptions app only**, never from browsers directly — the browser calls `/api/…` on `app.<zone>` and Amplify forwards to this entry, so the session cookie stays same-origin and there is no CORS. Reachable only through its CloudFront distribution: the HTTP API's default `execute-api` endpoint is disabled and the authorizers reject requests without the secret header.
- **Contract:** Exposes `/auth/*` (login, callback, session, refresh, logout — served by `lambda-auth`) and `/v1/*` (the business routes each backend service registers, behind the session authorizer); the route definition is this repository's public interface and is _not yet written_. SSM: **publishes** `/avila-labs/<env>/bff-subscriptions/api-url` (the base URL of the web entry, read by `web-subscriptions` for its proxy rule and `WEB_API_URL`) and **reads** `/avila-labs/<env>/web/subscriptions/url` (published by `web-subscriptions`, for the Cognito callback and logout URLs) — see [`patterns/cross-repo-infrastructure-contracts.md`](patterns/cross-repo-infrastructure-contracts.md).
- **CONTEXT.md:** _not yet written — the repository has no code; create it from `repos/_CONTEXT_template.md` with the first commit._

## Planned repositories (not on GitHub yet)

The target architecture fixed on 2026-09-24 and the decisions of 2026-09-28/29 ([ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md), [ADR-013](decisions/ADR-013-onboarding-user-driven-free-tier.md), [ADR-014](decisions/ADR-014-subscriptions-and-billing-boundary.md)) assign six more code bases that do not exist yet. **One repository per stack** (the author's choice, 2026-09-29): every domain service is its own CDK stack in its own repository, with one Lambda per use case and its own DynamoDB tables ([`patterns/dynamodb-table-per-entity.md`](patterns/dynamodb-table-per-entity.md)). The `svc-*` names are working names. They are listed here in prose, **without** a level-3 ``### `<repo>` `` heading on purpose: the validator derives repository names from those headings, so each one is registered as a service entry above only once it exists on GitHub. Decisions: [ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md), [ADR-009](decisions/ADR-009-authorization-with-cedar-policies.md), [ADR-012](decisions/ADR-012-organizations-resolved-by-authorizers.md), [ADR-014](decisions/ADR-014-subscriptions-and-billing-boundary.md).

| Planned repository      | Will own                                                                                                                                                                                                                                                                                                                                                                        | Open                                                                            |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| **`svc-identity`**      | The `identities` table (the only place a Cognito `sub` is stored); `Register(sub, claims) → identityId`, invoked by `lambda-auth` on an unknown `sub`; the `person.created` consumer that links an identity to its person; linking a second sign-in method in Cognito on request. Publishes its table and function ARNs to SSM for `lambda-auth` and both entries' authorizers. | Final name; verification of Cognito's on-request linking (ADR-012 open item 3). |
| **`svc-person`**        | The `persons` table and the person-scoped routes `POST/GET/PATCH /v1/me`; emits `person.created`.                                                                                                                                                                                                                                                                               | Final name; the profile fields collected after onboarding (ADR-013).            |
| **`svc-organizations`** | The `organizations`, `memberships` and `invitations` tables; `POST /v1/organizations`, `GET /v1/me/memberships`, the invitation routes; emits `organization.created`, `membership.created`. Publishes its table ARNs to SSM for both entries' authorizers.                                                                                                                      | Final name; the role vocabulary and `status` values (ADR-012 open items 1–2).   |
| **`svc-subscriptions`** | The `subscriptions` table (paid plans only; the free tier has no row), the plan catalogue and limits, `GET /v1/subscription`; consumes `billing.*` events, emits `subscription.changed`. Created with the first paid plan.                                                                                                                                                      | History versus current row (ADR-014 open item 2).                               |
| **`svc-billing`**       | The `billing` table (`externalId` to the payment engine's customer), checkout and portal sessions, the engine's webhook (signature-verified, idempotent), the engine's secrets; emits `billing.*` events. Created with the first paid plan.                                                                                                                                     | The payment engine and its `integrations/` document (ADR-014 open item 1).      |
| **Public API entry**    | The CloudFront + WAF distribution at `api.<zone>` with its own secret header; the API Gateway **HTTP API · public** (no default endpoint); the **JWT authorizer** that validates Bearer tokens, resolves `sub` → identity → person and `X-Org-Id` → membership, and builds the same user context as the web.                                                                    | Name. Which `/v1/*` routes are anonymous (the landing site will call them).     |

Business domains beyond these (the subscriptions product itself) follow the same shape — one `svc-*` repository per domain, registering its routes in both HTTP APIs and evaluating Cedar in-process ([ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md), [ADR-009](decisions/ADR-009-authorization-with-cedar-policies.md)); how a service registers its routes is still open.

## System overview

The **C4 Context + Container views** (every component and how data flows between them, current versus
target) live in the dedicated system **architecture overview** — [`architecture/system-context.md`](architecture/system-context.md)
(§3, the system and its actors) and [`architecture/system-landscape.md`](architecture/system-landscape.md)
(§5, the containers and how they connect) — not in this index ([ADR-023](methodology/ADR-023-system-architecture-overview.md)).
Deployment topology is in [`infrastructure/`](infrastructure/README.md).
