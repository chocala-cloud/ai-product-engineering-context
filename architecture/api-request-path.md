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

> `status` is `needs-review`: AI-drafted on 2026-09-25 from the target architecture the author fixed on 2026-09-24 and from the `web-subscriptions` code (base commit `fe564da`), updated 2026-09-27 and revised 2026-09-29 with ADR-007's removal of the `web-api.<zone>` distribution; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.

## Summary

This is the C4 **Container** view (arc42 §5, level 1) of **one thing only: the path a request takes** from the subscriber's browser to the business Lambdas and back. It covers DNS, the two Amplify frontends, the web backend-for-frontend (BFF) entry of the API, the backend services and Cognito managed login, plus the public entry reserved for the future mobile app. It started as the team's agreed diagram of 2026-09-24, drawn in Mermaid so the picture everyone points at lives in this repository. It was revised on 2026-09-29, when the web entry lost its CloudFront distribution ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)). The wider landscape — delivery pipelines, SSM contracts, GitHub — is in [`system-landscape.md`](system-landscape.md); this view deliberately leaves it out.

**As-of scope.** Two boxes have code and are deployed (verified from both accounts on 2026-09-27):

- the `web-subscriptions` box: the two Amplify apps on their custom domains (HEAD `e0b3dd3`), with the subscriptions app's `/api/*` proxy rule and the WAF association in code **behind flags that are off**;
- the Route 53 zones, imported by `cdk-platform-infra` (HEAD `f09e6cf`).

Everything else is **target**, with no code and `proposed` decisions: Cognito managed login, the web API with its two authorizers, `lambda-auth`, the sessions table, the Lambdas, Cedar, the data tables, and the mobile app's public entry.

## Components

One row per box in the diagram; the owning repository is the lane the box sits in. Detailed responsibilities per container are in [`system-landscape.md`](system-landscape.md); this table only fixes what each box means here.

| Component                                       | Responsibility                                                                                                                                                                                                                                                                                                                                   | Status                           | Repo / where it lives                                                                          |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------- | ---------------------------------------------------------------------------------------------- |
| **Route 53**                                    | `chocala.cloud` in the PROD account; `dev.chocala.cloud` delegated to the DEV account. Resolves the frontends, `auth.` and, once built, `api.`. Zones created by hand, imported by code. The web API has no record: it is reached on its `execute-api` URL.                                                                                      | current                          | `cdk-platform-infra` — `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py` |
| **Browser**                                     | A BFF client: it holds the opaque `__Host-avl-session` cookie and nothing else — never a token.                                                                                                                                                                                                                                                  | —                                | —                                                                                              |
| **Amplify WAF** (native, one ACL for both apps) | Sees the user's real IP and runs every IP-aware rule. In origin-verify modes `insert` and `enforce`, it **inserts the origin header** `x-amzn-waf-origin-verify` on the requests it allows and blocks inbound `x-amzn-waf-` headers. It exists only while the platform's `waf.enabled` is on ([ADR-010](../decisions/ADR-010-waf-per-entry.md)). | target (association flagged off) | ACL: `cdk-platform-infra`; association: `web-subscriptions`                                    |
| **Amplify · landing** `chocala.cloud`           | The public site. In the target it proxies `/api/<*>` to the web API for anonymous reads, such as plans.                                                                                                                                                                                                                                          | current (proxy target)           | `web-subscriptions` — `${AVILA_REPOS_ROOT}/web-subscriptions/apps/landing`                     |
| **Amplify · subscriptions** `app.chocala.cloud` | The authenticated area: Next.js SSR, and the **proxy rule** `/api/<*>` → `<web API URL>/<*>`. The rule is an Amplify Hosting rewrite with status `200`, behind `webApi.enabled`, which is off.                                                                                                                                                   | current (proxy flagged)          | `web-subscriptions` — `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`    |
| **HTTP API · web**                              | API Gateway HTTP API on its **default `execute-api` URL**, published in SSM, with no custom domain and no CloudFront. `/auth/*` and anonymous `/v1/*` go through the origin authorizer; `/v1/*` with a session goes through the session authorizer.                                                                                              | target                           | `bff-web` (registered; no code)                                                                |
| **authorizer** (origin)                         | Header-only Lambda authorizer: validates `x-amzn-waf-origin-verify` when the origin-verify mode is `enforce`, with its decisions cached, and returns no principal. Guards `/auth/*` and the anonymous reads.                                                                                                                                     | target                           | `bff-web`                                                                                      |
| **authorizer** (session)                        | Validates the origin header first. Then it turns the cookie into a session read from DynamoDB and checks the caller's membership in the organization named by `X-Org-Id` (both cached), building the user context `{ identityId, personId?, orgId?, role?, via? }`.                                                                              | target                           | `bff-web`                                                                                      |
| **lambda-auth**                                 | Completes OAuth 2.0 Authorization Code + PKCE with the web's **confidential** Cognito client; writes the session; issues, refreshes and ends the cookie.                                                                                                                                                                                         | target                           | `bff-web`                                                                                      |
| **DynamoDB · sessions**                         | The server-side session store: tokens the browser never sees.                                                                                                                                                                                                                                                                                    | target                           | `bff-web`                                                                                      |
| **Lambdas** `/v1/*`                             | The business API. Each service registers its own routes, in the web API now and in the public API once it exists, and receives the user context from the authorizer.                                                                                                                                                                             | target                           | backend services (repositories pending)                                                        |
| **Cedar**                                       | Permissions, evaluated in-process by the Cedar library inside each Lambda.                                                                                                                                                                                                                                                                       | target                           | backend services (repositories pending)                                                        |
| **DynamoDB · data**                             | Domain data.                                                                                                                                                                                                                                                                                                                                     | target                           | backend services (repositories pending)                                                        |
| **CloudFront + WAF** `api.chocala.cloud`        | The public entry, **for the mobile app only**, not built before it. Adds `x-origin-verify` as an origin custom header. Sees the caller's real IP, so its WAF runs the full rule set.                                                                                                                                                             | target (deferred)                | public API entry (repository pending)                                                          |
| **HTTP API · public**                           | API Gateway HTTP API with the default endpoint disabled; `/v1/*` goes through one authorizer, then the same Lambdas.                                                                                                                                                                                                                             | target (deferred)                | public API entry (repository pending)                                                          |
| **authorizer** (public)                         | Validates `x-origin-verify` first, then a Cognito access token presented as `Authorization: Bearer`, and builds the **same** user context as the session authorizer.                                                                                                                                                                             | target (deferred)                | public API entry (repository pending)                                                          |
| **Cognito managed login** `auth.chocala.cloud`  | Renders sign-in and sign-up; issues the tokens. Owned by the platform base, reached by redirect from the browser and by the token exchange from `lambda-auth`.                                                                                                                                                                                   | target                           | `cdk-platform-infra`                                                                           |

Dev is the same picture under `dev.chocala.cloud`: `app.dev.chocala.cloud`, `auth.dev.chocala.cloud` and, once built, `api.dev.chocala.cloud`. The dev web API has its own `execute-api` URL.

## How They Communicate

Prose first ([ADR-006](../methodology/ADR-006-writing-conventions.md)); the diagram below says the same thing. Contracts are referenced, never copied ([ADR-013](../methodology/ADR-013-content-origin.md)).

- **DNS.** The Route 53 zones resolve:
  - the apex and `app.`, for the frontends (records written by Amplify's domain associations, resolving today);
  - `auth.`, for managed login;
  - `api.`, for the mobile entry once it is built.

  Route 53 only answers DNS queries: the browser resolves a hostname and then connects to it directly, so no request passes through Route 53. That is why the diagram draws it as a dotted DNS lookup, not as a hop. The web API gets no record of ours. The zones were created by hand and are imported by `cdk-platform-infra`, which owns the dev delegation ([`infrastructure/dns-hosted-zones.md`](../infrastructure/dns-hosted-zones.md)).

- **Browsing.** The browser reaches **landing** at the zone apex over HTTPS, and **subscriptions** at `app.<zone>` carrying the session cookie. Both are Amplify Hosting apps behind Amplify's own CDN and one native web ACL. The ACL sees the user's real IP, applies every IP-aware rule, and inserts the origin header on what it allows ([ADR-010](../decisions/ADR-010-waf-per-entry.md)).
- **The proxy hop.** Every `/api/*` request is rewritten by Amplify to the web HTTP API's `execute-api` URL, server-side:
  - to the subscriptions app, with the cookie;
  - to the landing, with anonymous reads only.

  It is the same origin for the browser, so the `__Host-` cookie travels and there is no CORS. This hop is the one AWS does not document for an SSR app. It must be proven before the flag is switched on: the cookies, `X-Forwarded-For` **and the WAF-inserted origin header** have to survive it ([`risks/amplify-proxy-cookie-passthrough-unverified.md`](../risks/amplify-proxy-cookie-passthrough-unverified.md)).

- **The web entry.** The HTTP API · web has no CloudFront and no custom domain ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)). Every route has an authorizer that declares the origin header as an identity source, so a request without it gets `401` before any Lambda runs.
  - `/auth/*` and the anonymous reads go through the **origin authorizer**. `/auth/*` then reaches `lambda-auth`.
  - `/v1/*` with a session goes through the **session authorizer**.
- **Sign-in.** With no session, the subscriptions app redirects the browser to `/api/auth/login`; `lambda-auth` generates PKCE and `state` and answers a `302` to **Cognito managed login** at `auth.<zone>`. The browser follows that redirect itself: it resolves `auth.<zone>` and goes straight to Cognito. **Amplify never calls Cognito.** The only component of ours that talks to Cognito is `lambda-auth`, server to server, for the token exchange. Sign-in and sign-up are the same Cognito URL; Cognito decides which screen to show. Cognito returns to `app.<zone>/api/auth/callback?code=…`, and the proxy delivers it to `lambda-auth`. `lambda-auth` exchanges the code (client id, client secret, code verifier) for tokens, **writes** them to DynamoDB `sessions`, and answers `Set-Cookie: __Host-avl-session=<id>` ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md)).
- **Business calls from the web.** `/api/v1/…` with the cookie and the `X-Org-Id` header goes to the proxy, then to `<web API URL>/v1/…`. There the session authorizer:
  - checks the origin header;
  - **reads** the session;
  - checks the membership in the named organization ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md));
  - builds the **user context**, which the HTTP API passes to the Lambdas.

  Session routes answer `Cache-Control: private, no-store`, so the Amplify-managed cache never keeps them. Once an hour the API answers `401` (revalidation) and the web calls `/api/auth/refresh`.

- **Anonymous reads from the landing.** `/api/v1/plans` and similar go through the landing's proxy and the origin authorizer. They may answer `Cache-Control: public, max-age=<n>`, which the Amplify-managed CloudFront honours.
- **The mobile entry (deferred).** `api.<zone>`: its distribution adds `x-origin-verify` towards the HTTP API · public, and the public authorizer checks it before validating a Bearer token, producing the same context.
- **Authorisation and data.** Whatever the entry, a Lambda receives the same context (or none, behind the origin authorizer). It asks **Cedar** (embedded library) whether the principal may perform the action on the resource ([ADR-009](../decisions/ADR-009-authorization-with-cedar-policies.md)), and only then reads or writes **DynamoDB · data**.
- **What no arrow shows.** No WAF validates an origin header: AWS WAF cannot be associated with an HTTP API, so the authorizers do it (ADR-007, ADR-010). The browser never learns the web API's `execute-api` URL.

## Diagram

The same path as the prose. **Legend:**

- each lane is the repository that owns its boxes;
- **dashed** boxes are target (no code);
- the **blue** box is the mobile app's CloudFront + WAF entry, deferred;
- **thick** arrows carry the session cookie; thin arrows are every other call;
- dotted arrows are DNS, the login redirect and the token exchange.

```mermaid
flowchart LR
  r53["Route 53 (imported zones)<br/>chocala.cloud (PROD account) · dev.chocala.cloud delegated to the DEV account<br/>resolves frontends, auth. and api."]

  browser(["Browser<br/>BFF client · session cookie only"])
  mobile(["Mobile app<br/>(future)"]):::target

  subgraph web["web-subscriptions · Amplify (native WAF: IP rules + inserts origin header)"]
    direction TB
    landing["Amplify · landing<br/>chocala.cloud<br/>proxy /api/* (anonymous)"]
    subs["Amplify · subscriptions<br/>app.chocala.cloud<br/>Next.js SSR · proxy /api/*"]
  end

  subgraph bff["bff-web · web entry (no CloudFront, no custom domain)"]
    direction TB
    apiweb["HTTP API · web<br/>default execute-api URL"]:::target
    oauth["origin authorizer<br/>header only · cached"]:::target
    sauth["session authorizer<br/>header · cookie → session"]:::target
    lauth["lambda-auth<br/>OAuth 2.0 · confidential client"]:::target
    sessions[("DynamoDB<br/>sessions")]:::target
  end

  subgraph backend["backend services (repositories pending)"]
    direction TB
    lambdas["Lambdas<br/>routes /v1/*"]:::target
    cedar["Cedar<br/>permissions · in-process library"]:::target
    data[("DynamoDB<br/>data")]:::target
  end

  subgraph pub["public entry · mobile only (repository pending, deferred)"]
    direction TB
    cfpub["CloudFront + WAF<br/>api.chocala.cloud"]:::edge
    apipub["HTTP API · public<br/>no default endpoint"]:::target
    jauth["authorizer<br/>x-origin-verify · validates JWT"]:::target
  end

  login["Cognito managed login<br/>auth.chocala.cloud<br/>cdk-platform-infra"]:::target

  browser -.->|"DNS"| r53
  browser -->|"HTTPS · /api/* anonymous"| landing
  browser ==>|"cookie"| subs
  browser -.->|"login (redirect)"| login
  landing -->|"+ origin header"| apiweb
  subs ==>|"/api/* → /* + origin header"| apiweb
  apiweb -->|"/auth/*, anonymous /v1/*"| oauth
  apiweb ==>|"/v1/* with session"| sauth
  apiweb -->|"/auth/*"| lauth
  lauth -.->|"token"| login
  lauth -->|"writes"| sessions
  sauth -->|"reads"| sessions
  apiweb -->|"context"| lambdas
  mobile -->|"Bearer JWT"| cfpub
  cfpub -->|"+ x-origin-verify"| apipub
  apipub -->|"/v1/*"| jauth
  apipub -->|"context"| lambdas
  lambdas -->|"permissions"| cedar
  lambdas --> data

  classDef target stroke-dasharray: 5 5
  classDef edge stroke:#4f6bff,stroke-width:2px,stroke-dasharray: 5 5
```

## Current vs Target

- **Current (code, deployed):**
  - the two Amplify apps in `web-subscriptions` (HEAD `e0b3dd3`) on `<zone>` and `app.<zone>`;
  - the Route 53 zones imported by `cdk-platform-infra` (HEAD `f09e6cf`) that resolve them.

  The subscriptions app's `/api/<*>` proxy rule and the WAF association are in the web code behind `webApi.enabled` and `waf.enabled`, both off. The landing's proxy rule and the session middleware are not written.

- **Target (no code, decisions `proposed`):**
  - everything in the `bff-web` and backend-services lanes;
  - the Amplify ACL with its header insertion (planned in the platform's spec, without the insertion yet);
  - Cognito managed login (the User Pool is planned in the platform's spec).

  The public-entry lane is **deferred** until the mobile app. Its repository and the backend-services repositories are not yet named; `bff-web` is registered in [`repos.md`](../repos.md) as an empty directory.

- **Open items** live in the decisions:
  - [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md): user context, session standard, local sign-in.
  - [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md): anonymous routes, the proxy test including the WAF-inserted header, the mobile repository. Where the web secret is stored was settled on 2026-10-08 (Secrets Manager, `avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify`).
  - [ADR-009](../decisions/ADR-009-authorization-with-cedar-policies.md): policy location.
  - [ADR-010](../decisions/ADR-010-waf-per-entry.md): the ownership split and the `api.*` entry's rule set. The Amplify ACL's rule groups were settled on 2026-10-08. On 2026-10-12 the dev allowlist was withdrawn (dev is gated by Amplify basic auth), and the ACL and its header insertion became cost toggles, `waf.enabled` and the origin-verify mode `off | insert | enforce`, both starting off.

## Related Decisions

- [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md): the web BFF — `lambda-auth`, confidential client, session in DynamoDB, `__Host-avl-session`.
- [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md): the web API is reached only through the Amplify proxy on its `execute-api` URL, with the origin header inserted by the Amplify WAF and validated by an origin and a session authorizer; CloudFront + WAF `api.<zone>` for the mobile app only.
- [ADR-009](../decisions/ADR-009-authorization-with-cedar-policies.md): Cedar, embedded in the Lambdas, decides permissions on the user context.
- [ADR-010](../decisions/ADR-010-waf-per-entry.md): which WAF rules each entry runs, by the client IP it can see, and the Amplify ACL's header insertion.
