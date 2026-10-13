---
type: reference
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-10-12
status: needs-review
tags:
  [
    architecture,
    c4-container,
    system-landscape,
    serverless,
    amplify,
    cognito,
    bff,
    cloudfront,
    waf,
    api-gateway,
    lambda,
    dynamodb,
    cedar,
    current-vs-target,
  ]
related_docs:
  [
    architecture/README.md,
    architecture/system-context.md,
    architecture/api-request-path.md,
    repos.md,
    repos/web-subscriptions/CONTEXT.md,
    repos/cdk-platform-infra/CONTEXT.md,
    integrations/amazon-cognito.md,
    infrastructure/aws-accounts-and-environments.md,
    infrastructure/dns-hosted-zones.md,
    infrastructure/frontend-hosting-amplify.md,
    infrastructure/ci-cd-github-actions.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-009-authorization-with-cedar-policies.md,
    decisions/ADR-010-waf-per-entry.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    risks/amplify-proxy-cookie-passthrough-unverified.md,
    methodology/ADR-023-system-architecture-overview.md,
  ]
---

# System View: Container — the avila-labs landscape, current and target

> `status` is `needs-review`: AI-drafted from the code and the agreed target views on 2026-09-24, updated 2026-09-27 and revised 2026-09-29 with ADR-007's removal of the `web-api.<zone>` distribution; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.
>
> Updated on 2026-10-12 from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`) and `cdk-platform-infra` AVL-2 to AVL-4 (`main` at `10afadc`): environment-slug names, the Amplify alpha L2 rebuild without the `/api/*` proxy, the wildcard certificate, the GitHub Free release gates; deployed state read from both accounts that day. AI-drafted; verify before relying on it (ADR-015).

## Summary

This is the C4 **Container** view (arc42 §5, level 1): every deployable component of the avila-labs subscriptions platform and how they talk to each other — "what talks to what". It is the entry point for understanding the architecture before drilling into one repository. **As-of scope:** on 2026-10-12 the components with code are the two Next.js frontends on Amplify Hosting with their custom domains and the SSM parameters they exchange (`web-subscriptions`, HEAD `feab636`), and the Route 53 hosted zones with the dev delegation, the DNS parameters and the ACM wildcard certificates, the origin-verify secret and the Cognito User Pool with managed login at `auth.<zone>` (`cdk-platform-infra`, `main` `10afadc`) — **all deployed in both accounts** under the environment-slug names, verified from CloudFormation, Amplify and Route 53 on 2026-10-12 (and from CloudTrail on 2026-09-27). The rest is the **target** the team fixed on 2026-09-24 in a set of definitive views: the web is a **backend-for-frontend (BFF)** — the browser holds only a session cookie — and the platform API has **two entries**, both on API Gateway HTTP APIs. The **web entry** is reached only through the two Amplify apps' `/api/*` proxy, on the web HTTP API's default `execute-api` URL, with no CloudFront of its own. There, Amplify's native WAF inserts the origin header that the API's authorizers validate. The **public entry** is CloudFront + WAF at `api.<zone>`, reserved for the future mobile app and not built before it. The web repository already applies the target on its infrastructure side: the WAF association behind a flag and no Cognito resource of its own. The API side has no code — the web entry's repository, `bff-web`, is registered in [`repos.md`](../repos.md) as an empty directory, and the public entry's repository is not yet named — and its decisions are recorded as `proposed` ADRs; the platform's User Pool, certificates and WAF are planned, not code. Current and target are separated in the table, in the prose and in the diagram.

## Components

One row per container. "Status" is `current` when the component exists as code in a registered repository, `target` when it exists only in the agreed views. Owners follow the ownership table the team fixed: `cdk-platform-infra` (shared base — zones, certificates, User Pool and the Amplify WAF, the last switched off), **`bff-web`** (the **web entry** of the API — registered, an empty directory, no code), the **public API entry** repository (unnamed; mobile only, deferred), the **backend services** repository (unnamed) and `web-subscriptions`. Per-module internals belong to `repos/<repo>/CONTEXT.md` and `data-models/`.

| Component                                                                                                                                                 | Responsibility                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | Status                 | Repo / where it lives                                                                                                                                                                        |
| --------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **landing** (Next.js 15 SSR)                                                                                                                              | Public site at the zone apex: service offering, plans, sign-up call to action. Indexable, static-first. Amplify app `chocala-web-landing-<env-slug>`. Target: its own `/api/*` proxy to the web API for anonymous reads (plans).                                                                                                                                                                                                                                                                                        | current                | `web-subscriptions` — `${AVILA_REPOS_ROOT}/web-subscriptions/apps/landing`                                                                                                                   |
| **subscriptions** (Next.js 15 SSR)                                                                                                                        | Authenticated area at `app.<zone>`. Not indexed. Amplify app `chocala-web-subscriptions-<env-slug>`. Target: the Amplify rule proxying `/api/*` to the web API entry (in code behind a flag until the AVL-4 rebuild of 2026-10-12) and the session middleware. Holds no token.                                                                                                                                                                                                                                          | current                | `web-subscriptions` — `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions`                                                                                                             |
| **Amplify Hosting** (4 apps: 2 frontends × 2 envs)                                                                                                        | Builds the frontends from GitHub and serves them with SSR compute behind Amplify's own CDN on their **custom domains** (on in both environments); dev behind basic auth. Built with the `@aws-cdk/aws-amplify-alpha` L2 constructs since AVL-4. The WAF association (`ChocalaWebWaf-<env-slug>` in `us-east-1`) is in code behind a flag, off today; the `/api/*` rewrite rule is target. Amplify's own CloudFront caches proxy responses only when the API sends `Cache-Control`.                                      | current                | `web-subscriptions` — `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`                                                                                                  |
| **SSM Parameter Store** (contract)                                                                                                                        | The cross-repository interface: the web stack publishes its Amplify app IDs and URLs and, behind a flag, reads the web ACL ARN from platform infra (the web API URL from `bff-web` once the proxy is rebuilt); the platform stacks publish each zone's ID and name and the wildcard certificate's ARN. Every name carries the environment slug `development` / `production`.                                                                                                                                            | current                | Names in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` and inline in `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py`; rule in `patterns/` |
| **GitHub Actions** (CI, deploy dev, deploy prod)                                                                                                          | Validates every pull request, deploys the dev web stack on merge, and releases production from a `v*` tag — no approval step and, on GitHub Free, no tag ruleset: write access is the gate. The platform repository has CI only; its stacks are deployed from a workstation.                                                                                                                                                                                                                                            | current                | `web-subscriptions` — `${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/ci.yml` and siblings; `${AVILA_REPOS_ROOT}/cdk-platform-infra/.github/workflows/ci.yml`                       |
| **Route 53 hosted zones**                                                                                                                                 | `chocala.cloud` in the prod account; `dev.chocala.cloud` in the dev account, delegated from the parent with a static NS record. Created by hand, imported by the `Platform-<env-slug>` stack, which owns the delegation and publishes the zone ID and name. Resolve the apex and `app.` today; `auth.` and, with the mobile app, `api.` in the target. The web API gets no record: it is reached on its `execute-api` URL.                                                                                              | current                | `cdk-platform-infra` — `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py`                                                                                               |
| **Cognito User Pool + managed login** `auth.<zone>`                                                                                                       | The user directory and the hosted sign-in/sign-up screens (newer managed login): username, email or phone sign-in, self sign-up, email confirmed by link, optional TOTP MFA. Publishes its ID, ARN, issuer and managed-login domain (`auth.<zone>`, on the `us-east-1` wildcard certificate) to SSM.                                                                                                                                                                                                                    | current                | `cdk-platform-infra` — `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_auth_stack.py` (`PlatformAuth-<env-slug>`)                                                              |
| **WAF web ACLs and IP sets** (`us-east-1`)                                                                                                                | The rule sets each entry associates: IP blocklists, per-IP rate limiting, managed rules (Bot Control deferred on the Amplify ACL). The Amplify ACL also **inserts the web API's origin header** (`x-amzn-waf-origin-verify`) on the requests it allows, and blocks inbound `x-amzn-waf-` headers, once its mode leaves `off` ([ADR-010](../decisions/ADR-010-waf-per-entry.md)). Created once, associated by each consumer. The Amplify ACL is in code behind a switch that is off; the origin secret exists.           | current (switched off) | `cdk-platform-infra` — `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_global_stack.py` (`PlatformGlobal-<env-slug>`)                                                          |
| **Wildcard certificates**                                                                                                                                 | ACM certificates covering the platform hosts under each zone — `*.<zone>` plus the apex, DNS-validated (CloudFront-scoped, `us-east-1`); ARN published in SSM.                                                                                                                                                                                                                                                                                                                                                          | current                | `cdk-platform-infra` — `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_global_stack.py` (`PlatformGlobal-<env-slug>`)                                                          |
| **HTTP API · web** (API Gateway, default `execute-api` URL)                                                                                               | Routes `/auth/*` to `lambda-auth` and the anonymous reads to the business Lambdas, both through the **origin authorizer**. Routes `/v1/*` with a session through the **session authorizer**. The business Lambdas register their routes here. No custom domain and no CloudFront: it is reached only through the Amplify apps' `/api/*` proxy, on its default URL, which `bff-web` publishes in SSM. AWS WAF cannot be attached to an HTTP API, so the authorizers validate the origin header (401 missing, 403 wrong). | target                 | `bff-web` (registered; no code yet)                                                                                                                                                          |
| **Origin authorizer**                                                                                                                                     | Header-only Lambda authorizer: validates `x-amzn-waf-origin-verify`, caches its decision and returns no principal. Guards `/auth/*` and the anonymous reads. A request missing the header gets `401` without any Lambda running.                                                                                                                                                                                                                                                                                        | target                 | `bff-web` (registered; no code yet)                                                                                                                                                          |
| **lambda-auth**                                                                                                                                           | Completes the OAuth 2.0 code flow for the web with a **confidential** Cognito client: generates PKCE and `state`, exchanges the code, stores tokens in the sessions table, issues and refreshes the session.                                                                                                                                                                                                                                                                                                            | target                 | `bff-web` (registered; no code yet)                                                                                                                                                          |
| **Session authorizer**                                                                                                                                    | Attached to the HTTP API · web: checks the origin header first, then turns the `__Host-avl-session` cookie into a session read from the sessions table and checks that the caller may act in the organization named by `X-Org-Id` (results cached) — the user context `{ identityId, personId?, orgId?, role?, via? }` ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)).                                                                                                                      | target                 | `bff-web` (registered; no code yet)                                                                                                                                                          |
| **DynamoDB — sessions**                                                                                                                                   | Server-side session store: written by `lambda-auth`, read by the session authorizer. Holds the tokens the browser never sees.                                                                                                                                                                                                                                                                                                                                                                                           | target                 | `bff-web` (registered; no code yet)                                                                                                                                                          |
| **Web Cognito client (confidential) + secret**                                                                                                            | The web's registration in the User Pool; its secret is an SSM `SecureString` parameter used only by `lambda-auth`. The public client the web stack used to create was removed from the web code on 2026-09-24.                                                                                                                                                                                                                                                                                                          | target                 | `bff-web` (registered; no code yet)                                                                                                                                                          |
| **CloudFront + WAF — public entry** `api.<zone>`                                                                                                          | Entry for the **mobile app only**, not built before it. Sees the caller's real IP. Adds `x-origin-verify` as an origin custom header towards its HTTP API.                                                                                                                                                                                                                                                                                                                                                              | target (deferred)      | public API entry repository (name pending)                                                                                                                                                   |
| **HTTP API · public** (API Gateway, no default endpoint)                                                                                                  | Routes `/v1/*` through its single authorizer to the same business Lambdas, which register their routes here as twin routes once it exists.                                                                                                                                                                                                                                                                                                                                                                              | target (deferred)      | public API entry repository (name pending)                                                                                                                                                   |
| **Public authorizer** (Lambda)                                                                                                                            | Checks `x-origin-verify`, validates the Cognito access token presented as `Authorization: Bearer`, resolves `X-Org-Id` the same way, and builds the **same user context** the session authorizer builds. A Lambda, not the native JWT authorizer, because the native one checks neither the header nor memberships.                                                                                                                                                                                                     | target (deferred)      | public API entry repository (name pending)                                                                                                                                                   |
| **`svc-identity`** (table `identities`)                                                                                                                   | Which identity a Cognito `sub` is, and which person it is linked to; `Register` for an unknown `sub` (invoked by `lambda-auth`); consumes `person.created`. Read by both entries' authorizers and by `lambda-auth` through SSM-published ARNs. Its own stack and repository — neither entry owns it ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)).                                                                                                                                         | target                 | `svc-identity` (repository pending)                                                                                                                                                          |
| **`svc-organizations`** (tables `organizations`, `memberships`, `invitations`)                                                                            | Who may act in which organization: creates organizations with their org-admin membership, issues and accepts invitations; read by both entries' authorizers through SSM-published table ARNs. Its own stack and repository ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)).                                                                                                                                                                                                                  | target                 | `svc-organizations` (repository pending)                                                                                                                                                     |
| **`svc-person`** (table `persons`)                                                                                                                        | The person as the domain knows them, created by the person through `POST /v1/me` after registration — never by a login; emits `person.created`. Its own stack and repository ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md), [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)).                                                                                                                                                                                           | target                 | `svc-person` (repository pending)                                                                                                                                                            |
| **`svc-subscriptions`** (table `subscriptions`) and **`svc-billing`** (table `billing`)                                                                   | The plan an organization is on and its limits (`free` provisioned from `organization.created`; the subscription's status is the customer's state), and the adapter to the external payment engine (checkout, webhooks, `externalId`; created with the first paid plan) ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)).                                                                                                                                                                         | target                 | `svc-subscriptions`, `svc-billing` (repositories pending)                                                                                                                                    |
| **`svc-kudos`** (tables `kudos`, `likes`, `highFives`, `comments`, `values`, `kudosSettings`, `quotaUsage`, `memberStats`, `topKudos`, `processedEvents`) | Recognition between members: kudos against the company's values within a quota per period and a cap on active values, likes, high fives that count as kudos, comments and precomputed rankings; provisions the default kudos settings from `organization.created` and reads `memberships` read-only ([BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md), [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md)).                                                                                 | target                 | `svc-kudos` (repository pending)                                                                                                                                                             |
| **Business Lambdas** (`/v1/*`)                                                                                                                            | The domain API. Each service **registers its own routes** — in the web API now, and in the public API once it exists; receives the user context from its authorizer, or none behind the origin authorizer; reads and writes the data tables; asks Cedar what the caller may do.                                                                                                                                                                                                                                         | target                 | backend services repository (name pending)                                                                                                                                                   |
| **Cedar policies**                                                                                                                                        | Declarative authorisation policies evaluated for each request **in-process by the Cedar library inside the business Lambdas** (not Amazon Verified Permissions).                                                                                                                                                                                                                                                                                                                                                        | target                 | backend services repository (name pending)                                                                                                                                                   |
| **DynamoDB — data**                                                                                                                                       | Domain data for the business Lambdas.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | target                 | backend services repository (name pending)                                                                                                                                                   |

Every component exists once per environment; dev and prod are the same topology in different AWS accounts and DNS zones ([`infrastructure/aws-accounts-and-environments.md`](../infrastructure/aws-accounts-and-environments.md)).

## How They Communicate

Prose first ([ADR-006](../methodology/ADR-006-writing-conventions.md)). Contracts are referenced, never copied ([ADR-013](../methodology/ADR-013-content-origin.md)); [`repos.md`](../repos.md) holds the authoritative per-repository links. Each subsection says whether it describes current code or the target.

### Browsing (current)

The browser reaches **landing** over HTTPS at the zone apex (`chocala.cloud`, `dev.chocala.cloud`), resolved by the platform's hosted zones. Landing is static-first and renders no user data. Its sign-up call to action is a plain link to **subscriptions**, whose URL the CDK stack injects at build time as `NEXT_PUBLIC_SUBSCRIPTIONS_URL`. Subscriptions is served the same way at `app.<zone>`. Both are SSR Next.js apps on Amplify's `WEB_COMPUTE` platform; how Amplify builds them is in [`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md). **Target:** landing gets its own `/api/*` proxy rule to the web API, for anonymous data such as plans. Those routes sit behind the origin authorizer and may be cached through `Cache-Control`. The full list of anonymous `/v1/*` routes is open ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)).

### Signing in on the web — the BFF login flow (target)

The web is a backend-for-frontend: the browser never holds a token, only an opaque session cookie, and every `/api/*` call it makes stays on its own origin. The flow the team fixed, step by step ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md)):

1. The Next.js **session middleware** in the subscriptions app finds no session and redirects the browser to `/api/auth/login` — same origin.
2. The app's **`/api/*` proxy rule** forwards that request to the web API's `execute-api` URL at `/auth/login`, behind the origin authorizer; there **`lambda-auth`** generates the PKCE verifier and a `state`, and redirects the browser to Cognito managed login at `auth.<zone>`.
3. The user signs in (or up) on Cognito's screens; the platform never sees a password.
4. Cognito redirects back to `app.<zone>/api/auth/callback?code=…` — the web's hostname — and the proxy delivers the callback to `lambda-auth`.
5. `lambda-auth` exchanges the code at Cognito's token endpoint with the web's **confidential** client (`client_id`, its secret and the `code_verifier`) and stores the resulting tokens in the **DynamoDB sessions** table.
6. It answers with `Set-Cookie: __Host-avl-session=<id>`; because the response travels back through the proxy, the cookie is set on `app.<zone>` and stays there.

Detail on the identity provider and the client: [`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md).

### Calling the API from the web (target)

1. The browser calls `/api/v1/<resource>` on `app.<zone>` with the session cookie — same origin, so **no CORS**.
2. Amplify's native **WAF** evaluates its rules with the user's real IP (IP blocklist, per-IP rate limiting, managed rules; Bot Control deferred in this phase) before the app sees the request, and on the requests it allows it **inserts the origin header** `x-amzn-waf-origin-verify`.
3. The proxy forwards the request, with that header, to `<web API URL>/v1/<resource>`: the HTTP API's default `execute-api` URL. There is no CloudFront of our own in between.
4. The **session authorizer** validates that header first (no WAF can do it on an HTTP API), then looks the session up in DynamoDB, checks the caller's membership in the organization the request names in `X-Org-Id` and builds the user context `{ identityId, personId?, orgId?, role?, via? }`; the result is cached for subsequent calls, keyed by cookie and organization ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)).
5. The **business Lambdas** receive the context and the **Cedar library** they embed decides what the caller may do ([ADR-009](../decisions/ADR-009-authorization-with-cedar-policies.md)).
6. Every session route answers `Cache-Control: private, no-store`, so Amplify's own CDN never keeps a user's response.
7. If the access token stored in the session has expired, the API answers `401`; the web calls `/api/auth/refresh` and `lambda-auth` renews the session with the refresh token.

The two entries, the origin header and the HTTP APIs are decided in [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md); the WAF rules per entry in [ADR-010](../decisions/ADR-010-waf-per-entry.md).

### The public entry (target, deferred to the mobile app)

The `api.<zone>` distribution exists only for the future mobile app, which presents a Cognito access token as `Authorization: Bearer`, and it is not built before that app. CloudFront's WAF sees the caller's real IP, and the distribution adds `x-origin-verify` towards the public HTTP API. Its single Lambda **authorizer** validates the header, then the token, resolves the organization named by `X-Org-Id` against the same memberships, and builds the **same user context** the session authorizer builds — so the business Lambdas and Cedar do not know which entry a request came through ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)). The landing does **not** use this entry: it reads through its own Amplify proxy.

### Deploying (current)

**GitHub Actions** validates each pull request of `web-subscriptions` (lint, types, unit tests with coverage, build, Storybook, CDK synth, Playwright). On merge to `main`, Amplify (dev) builds both frontends from the webhook, and — when the infrastructure code under `${AVILA_REPOS_ROOT}/web-subscriptions/infra` changed — the workflow runs `cdk deploy` of the dev stack after assuming the dev deploy role through OIDC. Production is released from a `vX.Y.Z` tag: CI re-runs, the workflow moves the `deploy-prod` branch to the tagged commit, deploys the prod stack and starts one Amplify `RELEASE` job per frontend, polling until each succeeds — with **no approval step** (unavailable on the organisation's GitHub plan) and no tag ruleset (also unavailable on GitHub Free for a private repository), so anyone with write access can release. `cdk-platform-infra` runs CI only (pre-commit, mypy, pytest, synth); its `Platform-<env-slug>` and `PlatformGlobal-<env-slug>` stacks are deployed by the platform owner from a workstation with `make deploy-prod` then `make deploy-dev`. Detail: [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md). The API and backend repositories do not exist yet; when they do, the same OIDC-per-repository rule applies ([ADR-006](../decisions/ADR-006-github-actions-oidc-to-aws.md)).

### Sharing infrastructure values (current rule, producers arriving)

The web stack publishes its Amplify app IDs and URLs to **SSM Parameter Store** — `bff-web` reads the subscriptions URL to set its Cognito client's callback and logout URLs — and, behind its flags, reads at deploy time the web API's `execute-api` URL that `bff-web` will publish (`/avila-labs/<env-slug>/bff-web/api-url`) and the web ACL ARN that `cdk-platform-infra` will publish (`/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn`); neither producer has published yet, so both flags stay off. The platform stack publishes the first platform parameters, `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id` and `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-name`, with no consumer yet (deployed under the pre-2026-10-08 names `/avila-labs/<env>/dns/…`; the repositories move to the producer-repository scheme on their own branches). The web stack no longer reads any Cognito parameter. The rule — SSM `String` parameters for shared values, SSM `SecureString` parameters for secrets (including the web client's secret; the Amplify GitHub token and the web entry's origin secret `avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify` in Secrets Manager, and the dev basic-auth `String` parameters, are the recorded exceptions), never CloudFormation exports — is [`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md).

## Diagram

The same landscape as the prose. **Legend:** solid boxes and arrows exist as code in `web-subscriptions` or `cdk-platform-infra` and are deployed (the `/api/*` proxy and the WAF association are behind flags, off); dashed boxes and arrows are the agreed target with no code behind them. Dev and prod are one instance each of this picture. The request path alone — the team's agreed diagram, without delivery and contracts — is drawn in [`api-request-path.md`](api-request-path.md).

```mermaid
flowchart TB
  browser(["Subscriber's browser<br/>BFF client · session cookie only"])

  subgraph dns["DNS — cdk-platform-infra"]
    r53["Route 53 zones (imported)<br/>chocala.cloud (prod) · dev.chocala.cloud (dev)<br/>NS delegation · dns/* parameters"]
  end

  subgraph web["Frontends — web-subscriptions (Amplify Hosting)"]
    landing["landing<br/>Next.js SSR · zone apex<br/>proxy /api/* (anonymous, target)"]
    subs["subscriptions<br/>Next.js SSR · app.&lt;zone&gt;<br/>native WAF (inserts origin header) · proxy /api/* · session middleware"]
  end

  subgraph identity["Identity — cdk-platform-infra"]
    login["Cognito managed login<br/>auth.&lt;zone&gt;"]
    pool["Cognito User Pool"]
  end

  subgraph apiweb["bff-web · web entry (registered, no code yet; no CloudFront, no custom domain)"]
    httpweb["HTTP API · web<br/>default execute-api URL"]:::target
    oauth["origin authorizer<br/>header only"]:::target
    lauth["lambda-auth<br/>OAuth 2.0 · confidential client"]:::target
    sessauth["session authorizer<br/>header · cookie → session"]:::target
    sessions[("DynamoDB sessions")]:::target
  end

  subgraph apipub["Public API entry — mobile only, deferred (repository name pending)"]
    cfapi["CloudFront + WAF<br/>api.&lt;zone&gt;"]:::target
    httppub["HTTP API · public<br/>no default endpoint"]:::target
    jwtauth["authorizer<br/>header · JWT"]:::target
  end

  subgraph backend["Domain services — one repository per stack: svc-identity · svc-person · svc-organizations · svc-subscriptions · svc-billing · svc-kudos · business domains (repositories pending)"]
    lambdas["Business Lambdas<br/>routes /v1/*"]:::target
    cedar["Cedar policies"]:::target
    ddb[("DynamoDB data")]:::target
  end

  subgraph delivery["Delivery"]
    gh["GitHub + Actions"]
    ssm["SSM Parameter Store<br/>String + SecureString"]
    secrets["Secrets Manager<br/>(GitHub token only — exception)"]
  end

  browser -->|DNS| r53
  browser -->|HTTPS| landing
  landing -->|CTA link| subs
  browser -->|"HTTPS + __Host-avl-session"| subs
  browser -.->|"login redirect"| login
  subs -.->|"/api/* → /* + origin header"| httpweb
  landing -.->|"/api/* anonymous + origin header"| httpweb
  httpweb -.->|"/auth/*, anonymous"| oauth
  httpweb -.->|"/auth/*"| lauth
  httpweb -.->|"/v1/* with session"| sessauth
  lauth -.->|"code exchange (PKCE + secret)"| login
  login -.- pool
  lauth -.->|writes| sessions
  sessauth -.->|reads| sessions
  httpweb -.->|context| lambdas

  cfapi -.->|"+ x-origin-verify"| httppub
  httppub -.->|"/v1/*"| jwtauth
  httppub -.->|context| lambdas
  lambdas -.->|permissions| cedar
  lambdas -.-> ddb

  gh -->|"webhook build dev · RELEASE job prod"| web
  gh -->|"OIDC → cdk deploy"| web
  r53 -->|"publishes zone id, name"| ssm
  pool -.->|"publishes id, domain"| ssm
  httpweb -.->|"publishes execute-api url"| ssm
  ssm -->|"read at deploy (flags): api-url, web ACL ARN"| web
  ssm -.->|"subscriptions url"| lauth
  secrets -->|"GitHub token, dynamic ref"| web
  web -->|"publishes app ids, urls"| ssm

  classDef target stroke-dasharray: 5 5
```

## Current vs Target

**Current, in code and deployed** (`web-subscriptions`, HEAD `feab636`; `cdk-platform-infra`, `main` `10afadc` — deploys verified from both accounts on 2026-10-12): landing, subscriptions, their Amplify apps, branches and custom domains, dev basic auth, the SSM parameters they publish and — behind a flag — read, the three GitHub Actions workflows, and part of the target's web-side infrastructure: the `us-east-1` WAF stack associating the platform's web ACL with both apps (flag off) and **no Cognito resource** (the public app client an earlier version created is gone); on the platform side, the two hosted zones imported by `Platform-<env-slug>`, the dev delegation and the DNS parameters, the wildcard certificates and the origin-verify secret in `PlatformGlobal-<env-slug>` (the Amplify web ACL in code, switched off), and the Cognito User Pool with managed login at `auth.<zone>` in `PlatformAuth-<env-slug>`, with the platform's CI workflow. Still missing on the web side: the Amplify rewrite rule proxying `/api/*` to the web API (written behind a flag before the AVL-4 rebuild, not carried over) and the session middleware in the subscriptions app.

**Target, platform infrastructure** (`cdk-platform-infra`, planned in the author's spec): switching the Amplify web ACL on (and its origin header to `insert`, then `enforce`), the mobile entry's ACL, and a `GithubAccess-<env-slug>` stack with the OIDC deploy roles. The web's `waf` flag depends on the first.

**Target, API side** (no code yet, decisions `proposed`): `bff-web` — registered, an empty directory today — owns the **web entry**: the HTTP API · web on its `execute-api` URL, `lambda-auth`, the origin and session authorizers, the sessions table, the web's confidential Cognito client and its secret; a **public-entry repository not yet named**, deferred to the mobile app, owns the `api.<zone>` distribution, the HTTP API · public and its authorizer; the backend services repositories own the business Lambdas — which register their own routes — the Cedar policies and the data tables. New services and a new integration are [ADR-017](../methodology/ADR-017-feature-lifecycle.md) high-impact paths, so nothing here is implemented before the decisions below are accepted.

**Resolved on 2026-09-24.** The two reconciliation questions an earlier version of this view left open are settled by the definitive views: (a) **CloudFront does not front Amplify** — the frontends keep their Amplify domain associations and Amplify's native WAF, and, since the revision of 2026-09-29, CloudFront + WAF fronts only the mobile app's public entry; (b) **`/api/auth/*` is owned by `lambda-auth`**, reached through the subscriptions app's `/api/*` proxy — the web is a BFF with a session cookie, and no token ever reaches the browser. The web code settles two more: the proxy is an **Amplify Hosting rewrite rule** (`/api/<*>` → the web API URL, status `200`), not a Next.js rewrite; and the web entry's repository is **`bff-web`**, whose published `api-url` parameter the web reads. The author's answers of the same day settle six more: the secret header is **validated by the authorizers** (AWS WAF cannot be attached to an HTTP API — verified against AWS documentation); secrets are **SSM `SecureString` parameters**; Cedar runs as a **library inside the Lambdas**; the **organization is resolved by the authorizers** (from `X-Org-Id`, [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)); each backend service **registers its own routes** in both APIs; and the **landing site also calls the public API** (reversed on 2026-09-29: the landing reads through its own Amplify proxy, and the public entry is for the mobile app only). What remains open — the names of the public-entry and backend repositories and whether backend services are one repository or several; which `/v1/*` routes are anonymous; the mechanism by which a service registers routes; the role vocabulary and the name of the user–organization relationship (ADR-012 open items; the context's fields are fixed there); acceptance of the proposed session standard (lifetime, refresh, logout); the proxy pass-through test, now including the WAF-inserted origin header; where the origin-header secret is stored ([`risks/amplify-proxy-cookie-passthrough-unverified.md`](../risks/amplify-proxy-cookie-passthrough-unverified.md)); local sign-in from `localhost`; the "RFC 10017" reference; where Cedar policies live and how they are versioned — is recorded, unresolved, under _Open items before acceptance_ in [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md), [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md), [ADR-009](../decisions/ADR-009-authorization-with-cedar-policies.md) and [ADR-010](../decisions/ADR-010-waf-per-entry.md).

## Related Decisions

- [ADR-001](../decisions/ADR-001-separate-aws-accounts-per-environment.md): one AWS account per environment, one stack per account.
- [ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md): repositories share infrastructure values through SSM; each resource is owned by the repository that controls its lifecycle.
- [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md): web subscribers authenticate through the BFF — Cognito managed login completed by `lambda-auth` with a confidential client, session in DynamoDB, `__Host-avl-session` cookie.
- [ADR-004](../decisions/ADR-004-host-frontends-on-amplify-hosting.md): frontends on Amplify Hosting.
- [ADR-005](../decisions/ADR-005-prod-releases-via-deploy-prod-branch.md): production releases from the `deploy-prod` branch.
- [ADR-006](../decisions/ADR-006-github-actions-oidc-to-aws.md): GitHub Actions reaches AWS through OIDC.
- [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md): two API entries on HTTP APIs — the web API reached only through the Amplify proxy on its `execute-api` URL, with the origin header inserted by the Amplify WAF and validated by an origin and a session authorizer; CloudFront + WAF `api.<zone>` for the mobile app only.
- [ADR-009](../decisions/ADR-009-authorization-with-cedar-policies.md): authorisation decisions with Cedar policies in the business Lambdas.
- [ADR-010](../decisions/ADR-010-waf-per-entry.md): which WAF rules each entry applies, and the Amplify ACL's origin-header insertion.
- [ADR-011](../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md): the hosted zones are created by hand and imported; CDK owns the records and the delegation.
