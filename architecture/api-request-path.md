---
type: reference
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-09-28
status: needs-review
tags:
  [
    architecture,
    c4-container,
    request-path,
    bff,
    amplify,
    cloudfront,
    waf,
    api-gateway,
    lambda,
    dynamodb,
    cedar,
    cognito,
    target,
  ]
related_docs:
  [
    architecture/README.md,
    architecture/system-landscape.md,
    architecture/system-context.md,
    repos.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-009-authorization-with-cedar-policies.md,
    decisions/ADR-010-waf-per-entry.md,
    integrations/amazon-cognito.md,
    infrastructure/frontend-hosting-amplify.md,
    risks/amplify-proxy-cookie-passthrough-unverified.md,
    methodology/ADR-023-system-architecture-overview.md,
  ]
---

# System View: Container — the request path: browser, web BFF and the two API entries

> `status` is `needs-review`: AI-drafted on 2026-09-25 from the target architecture the author fixed on 2026-09-24 and from the `web-subscriptions` code (base commit `fe564da`), updated 2026-09-27; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.

## Summary

This is the C4 **Container** view (arc42 §5, level 1) of **one thing only: the path a request takes** from the subscriber's browser to the business Lambdas and back — DNS, the two Amplify frontends, the web backend-for-frontend (BFF) entry of the API, the public entry, the backend services and Cognito managed login. It is the team's agreed diagram of 2026-09-24 drawn faithfully in Mermaid, so that the picture everyone points at lives in this repository. The wider landscape — delivery pipelines, SSM contracts, GitHub — is in [`system-landscape.md`](system-landscape.md); this view deliberately leaves it out.

**As-of scope.** Two boxes have code and are deployed (verified from both accounts on 2026-09-27): the `web-subscriptions` box — the two Amplify apps on their custom domains (HEAD `e0b3dd3`), with the `/api/*` proxy rule and the WAF association in code **behind flags that are off** — and the Route 53 zones, imported by `cdk-platform-infra` (HEAD `f09e6cf`). Everything else — Cognito managed login, both API entries, `lambda-auth`, the authorizers, the sessions table, the Lambdas, Cedar and the data tables — is **target** with no code and `proposed` decisions. Clients other than the browser and the landing site are not documented yet and are absent from this view on purpose.

## Components

One row per box in the diagram; the owning repository is the lane the box sits in. Detailed responsibilities per container are in [`system-landscape.md`](system-landscape.md); this table only fixes what each box means here.

| Component                                       | Responsibility                                                                                                                                                                                                                                                | Status                  | Repo / where it lives                                                                          |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- | ---------------------------------------------------------------------------------------------- |
| **Route 53**                                    | `chocala.cloud` in the PROD account; `dev.chocala.cloud` delegated to the DEV account. Resolves every host in this view (today: the apex and `app.`). Zones created by hand, imported by code.                                                                | current                 | `cdk-platform-infra` — `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py` |
| **Browser**                                     | A BFF client: it holds the opaque `__Host-avl-session` cookie and nothing else — never a token.                                                                                                                                                               | —                       | —                                                                                              |
| **Amplify · landing** `chocala.cloud`           | The public site. In the target it also reads anonymous data (plans) from the public entry.                                                                                                                                                                    | current                 | `web-subscriptions` — `${AVILA_REPOS_ROOT}/web-subscriptions/apps/landing`                     |
| **Amplify · subscriptions** `app.chocala.cloud` | The authenticated area: Next.js SSR, Amplify's **native WAF**, and the **proxy rule** `/api/<*>` → `web-api.<zone>/<*>` (an Amplify Hosting rewrite, status `200`, behind `webApi.enabled`, off).                                                             | current (proxy flagged) | `web-subscriptions` — `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`    |
| **CloudFront + WAF** `web-api.chocala.cloud`    | The web entry. Adds the secret header `x-origin-verify` towards its HTTP API. Sees Amplify's egress IP, so its WAF runs only IP-independent rules.                                                                                                            | target                  | `bff-web` (registered; no code)                                                                |
| **HTTP API · web**                              | API Gateway HTTP API with the default endpoint disabled. `/auth/*` → `lambda-auth`; `/v1/*` → the session authorizer, then the Lambdas.                                                                                                                       | target                  | `bff-web`                                                                                      |
| **lambda-auth**                                 | Completes OAuth 2.0 Authorization Code + PKCE with the web's **confidential** Cognito client; writes the session; issues, refreshes and ends the cookie.                                                                                                      | target                  | `bff-web`                                                                                      |
| **authorizer** (session)                        | First checks `x-origin-verify`, then turns the cookie into a session read from DynamoDB and checks the caller's membership in the organization named by `X-Org-Id` (both cached), building the user context `{ identityId, personId?, orgId?, role?, via? }`. | target                  | `bff-web`                                                                                      |
| **DynamoDB · sessions**                         | The server-side session store: tokens the browser never sees.                                                                                                                                                                                                 | target                  | `bff-web`                                                                                      |
| **Lambdas** `/v1/*`                             | The business API. Each service registers its own routes in **both** HTTP APIs and receives the user context from either authorizer.                                                                                                                           | target                  | backend services (repository pending)                                                          |
| **Cedar**                                       | Permissions, evaluated in-process by the Cedar library inside each Lambda.                                                                                                                                                                                    | target                  | backend services (repository pending)                                                          |
| **DynamoDB · data**                             | Domain data.                                                                                                                                                                                                                                                  | target                  | backend services (repository pending)                                                          |
| **CloudFront + WAF** `api.chocala.cloud`        | The public entry. Adds its own secret header. Sees the caller's real IP, so its WAF runs the full rule set.                                                                                                                                                   | target                  | public API entry (repository pending)                                                          |
| **HTTP API · public**                           | API Gateway HTTP API with the default endpoint disabled; `/v1/*` → the JWT authorizer, then the same Lambdas.                                                                                                                                                 | target                  | public API entry (repository pending)                                                          |
| **authorizer** (JWT)                            | First checks `x-origin-verify`, then validates a Cognito access token presented as `Authorization: Bearer` and builds the **same** user context as the session authorizer.                                                                                    | target                  | public API entry (repository pending)                                                          |
| **Cognito managed login** `auth.chocala.cloud`  | Renders sign-in and sign-up; issues the tokens. Owned by the platform base, reached by redirect from the browser and by the token exchange from `lambda-auth`.                                                                                                | target                  | `cdk-platform-infra`                                                                           |

Dev is the same picture under `dev.chocala.cloud`: `app.dev.chocala.cloud`, `web-api.dev.chocala.cloud`, `api.dev.chocala.cloud`, `auth.dev.chocala.cloud`.

## How They Communicate

Prose first ([ADR-006](../methodology/ADR-006-writing-conventions.md)); the diagram below says the same thing. Contracts are referenced, never copied ([ADR-013](../methodology/ADR-013-content-origin.md)).

- **DNS.** Every hostname in this view is resolved by the Route 53 zones: the apex and `app.` for the frontends (records written by Amplify's domain associations — resolving today), `auth.` for managed login, `web-api.` and `api.` for the two entries (target). The zones were created by hand and are imported by `cdk-platform-infra`, which owns the dev delegation ([`infrastructure/dns-hosted-zones.md`](../infrastructure/dns-hosted-zones.md)).
- **Browsing.** The browser reaches **landing** at the zone apex over HTTPS and **subscriptions** at `app.<zone>` carrying the session cookie. Both are Amplify Hosting apps behind Amplify's own CDN and native WAF, which sees the user's real IP ([ADR-010](../decisions/ADR-010-waf-per-entry.md)).
- **The proxy hop.** Every `/api/*` request the browser makes to `app.<zone>` is rewritten by Amplify to `web-api.<zone>/*` — same origin for the browser, so the `__Host-` cookie travels and there is no CORS. This hop is the one AWS does not document for an SSR app; it must be proven before the flag is switched on ([`risks/amplify-proxy-cookie-passthrough-unverified.md`](../risks/amplify-proxy-cookie-passthrough-unverified.md)).
- **The web entry.** The `web-api.<zone>` distribution applies its lean WAF and adds the **secret header** on the way to the HTTP API · web, whose default endpoint is disabled so this is the only way in ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)). `/auth/*` goes to `lambda-auth`; `/v1/*` goes through the session authorizer.
- **Sign-in.** With no session, the subscriptions app redirects the browser to `/api/auth/login`; `lambda-auth` generates PKCE and `state` and redirects to **Cognito managed login** at `auth.<zone>`. Cognito returns to `app.<zone>/api/auth/callback?code=…`, the proxy delivers it to `lambda-auth`, which exchanges the code (client id, client secret, code verifier) for tokens, **writes** them to DynamoDB `sessions`, and answers `Set-Cookie: __Host-avl-session=<id>` ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md)).
- **Business calls from the web.** `/api/v1/…` with the cookie and the `X-Org-Id` header → proxy → `web-api.<zone>/v1/…` → the session authorizer checks the secret header, **reads** the session, checks the membership in the named organization ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)) and builds the **user context** → the HTTP API passes that context to the Lambdas. Once an hour the API answers `401` (revalidation) and the web calls `/api/auth/refresh`.
- **The public entry.** `api.<zone>` — its distribution adds its own secret header towards the HTTP API · public; the JWT authorizer checks the header and validates a Bearer token, producing the same context. The landing site uses this entry for anonymous reads; which `/v1/*` routes are anonymous is open ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)).
- **Authorisation and data.** Whatever the entry, a Lambda receives the same context, asks **Cedar** (embedded library) whether the principal may perform the action on the resource ([ADR-009](../decisions/ADR-009-authorization-with-cedar-policies.md)), and only then reads or writes **DynamoDB · data**.
- **What no arrow shows.** No WAF validates the secret header — CloudFront adds it after its web ACL has run, and AWS WAF cannot be associated with an HTTP API; the authorizers do it (ADR-007, ADR-010). The browser never calls `web-api.<zone>` or `api.<zone>` for authenticated work directly.

## Diagram

The same path as the prose. **Legend:** each lane is the repository that owns its boxes; **dashed** boxes are target (no code); the two **blue** boxes are the CloudFront + WAF entries; **thick** arrows carry the session cookie; thin arrows are every other call; dotted arrows are DNS, the login redirect and the token exchange.

```mermaid
flowchart LR
  r53["Route 53 (imported zones)<br/>chocala.cloud (PROD account) · dev.chocala.cloud delegated to the DEV account<br/>resolves every host"]

  browser(["Browser<br/>BFF client · session cookie only"])

  subgraph web["web-subscriptions"]
    direction TB
    landing["Amplify · landing<br/>chocala.cloud"]
    subs["Amplify · subscriptions<br/>app.chocala.cloud<br/>Next.js SSR · native WAF · proxy /api/*"]
  end

  subgraph bff["bff-web · web entry"]
    direction TB
    cfweb["CloudFront + WAF<br/>web-api.chocala.cloud"]:::edge
    apiweb["HTTP API · web<br/>no default endpoint"]:::target
    lauth["lambda-auth<br/>OAuth 2.0 · confidential client"]:::target
    sauth["authorizer<br/>x-origin-verify · cookie → session"]:::target
    sessions[("DynamoDB<br/>sessions")]:::target
  end

  subgraph backend["backend services (repository pending)"]
    direction TB
    lambdas["Lambdas<br/>routes /v1/*"]:::target
    cedar["Cedar<br/>permissions · in-process library"]:::target
    data[("DynamoDB<br/>data")]:::target
  end

  subgraph pub["public API · public entry (repository pending)"]
    direction TB
    cfpub["CloudFront + WAF<br/>api.chocala.cloud"]:::edge
    apipub["HTTP API · public<br/>no default endpoint"]:::target
    jauth["authorizer<br/>x-origin-verify · validates JWT"]:::target
  end

  login["Cognito managed login<br/>auth.chocala.cloud<br/>cdk-platform-infra"]:::target

  browser -.->|"DNS"| r53
  browser -->|"HTTPS"| landing
  browser ==>|"cookie"| subs
  browser -.->|"login (redirect)"| login
  subs ==>|"/api/* → /*"| cfweb
  landing -->|"anonymous /v1/*"| cfpub
  cfweb -->|"+ secret header"| apiweb
  apiweb -->|"/auth/*"| lauth
  apiweb ==>|"/v1/*"| sauth
  lauth -.->|"token"| login
  lauth -->|"writes"| sessions
  sauth -->|"reads"| sessions
  apiweb -->|"context"| lambdas
  cfpub -->|"+ secret header"| apipub
  apipub -->|"/v1/*"| jauth
  apipub -->|"context"| lambdas
  lambdas -->|"permissions"| cedar
  lambdas --> data

  classDef target stroke-dasharray: 5 5
  classDef edge stroke:#4f6bff,stroke-width:2px,stroke-dasharray: 5 5
```

## Current vs Target

- **Current (code, deployed):** the two Amplify apps in `web-subscriptions` (HEAD `e0b3dd3`) on `<zone>` and `app.<zone>`, and the Route 53 zones imported by `cdk-platform-infra` (HEAD `f09e6cf`) that resolve them; the `/api/<*>` proxy rule and the WAF association are in the web code behind `webApi.enabled` and `waf.enabled`, both off; the session middleware is not written.
- **Target (no code, decisions `proposed`):** everything in the `bff-web`, backend-services and public-entry lanes, and Cognito managed login (the User Pool is planned in the platform's spec). The public-entry and backend-services repositories are not yet named; `bff-web` is registered in [`repos.md`](../repos.md) as an empty directory.
- **Open items** live in the decisions: [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md) (user context, session standard, local sign-in), [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md) (repository names, anonymous routes, the proxy test, confirmation of the authorizer-side header check), [ADR-009](../decisions/ADR-009-authorization-with-cedar-policies.md) (policy location) and [ADR-010](../decisions/ADR-010-waf-per-entry.md) (rule groups, dev allowlist scope).

## Related Decisions

- [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md): the web BFF — `lambda-auth`, confidential client, session in DynamoDB, `__Host-avl-session`.
- [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md): two CloudFront + WAF entries in front of HTTP APIs with no default endpoint; CloudFront adds the secret header, the authorizers validate it; services register their routes in both APIs.
- [ADR-009](../decisions/ADR-009-authorization-with-cedar-policies.md): Cedar, embedded in the Lambdas, decides permissions on the user context.
- [ADR-010](../decisions/ADR-010-waf-per-entry.md): which WAF rules each entry runs, by the client IP it can see.
