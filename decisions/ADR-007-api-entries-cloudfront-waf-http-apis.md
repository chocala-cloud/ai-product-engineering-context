---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-09-28
status: proposed
authors: []
tags:
  [
    api,
    api-gateway,
    http-api,
    cloudfront,
    waf,
    lambda,
    serverless,
    bff,
    origin-verification,
    entries,
  ]
related_docs:
  [
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
    decisions/ADR-009-authorization-with-cedar-policies.md,
    decisions/ADR-010-waf-per-entry.md,
    architecture/system-landscape.md,
    patterns/cross-repo-infrastructure-contracts.md,
    infrastructure/aws-accounts-and-environments.md,
    repos/web-subscriptions/CONTEXT.md,
    risks/aws-pipeline-never-executed.md,
  ]
---

# ADR-007: Expose the platform API as API Gateway HTTP APIs behind two CloudFront + WAF entries — `web-api.<zone>` for the web BFF and `api.<zone>` for public clients — with no default endpoint and an origin-verification header

**Status:** Proposed
**Date:** 2026-09-24
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-24 from the architecture views the author supplied that day (full view, WAF
> table, flows, ownership table). A named human must own this record — verify every claim and fill
> **Authors** — before it is accepted (ADR-015).

## Overview

The platform API is **serverless** — API Gateway HTTP APIs in front of Lambda functions with DynamoDB
as the data store — and it has exactly **two front doors**, each a CloudFront distribution with its own
WAF: `web-api.<zone>`, reached only through the subscriptions web app's `/api/*` proxy, and `api.<zone>`,
the public entry — used by the landing site's anonymous reads today and by any future client presenting a
Bearer JWT. API Gateway's default `execute-api` endpoint is disabled and
every entry distribution stamps a **secret header** that the API's **authorizers** verify before anything
else, so nothing can reach the API except through its CloudFront entry. Each backend service declares its
routes **once** and registers them in **both** HTTP APIs, and both authorizers hand the business Lambdas the
**same user context**, so the backend does not know which door a request came through. The web entry
belongs to the `bff-web` repository; the public entry to a repository not yet named.

## Motivation / Context

`web-subscriptions` already runs the two Next.js frontends on Amplify Hosting
([ADR-004](ADR-004-host-frontends-on-amplify-hosting.md)) and authenticates subscribers at Cognito managed
login ([ADR-003](ADR-003-authenticate-with-cognito-managed-login.md)). What did not exist was a decision
on **how the web and future public clients call the platform's business capabilities** — and the two
earlier sketches disagreed: one put a single CloudFront in front of Amplify and the API on the same host;
the code associated custom domains directly to Amplify with no CloudFront of its own.

The views the author supplied on 2026-09-24 settle it. Three requirements drove the shape:

- **The browser must never talk to the API cross-origin.** The web is a BFF: the browser holds an
  opaque session cookie on `app.<zone>` and calls `/api/*` on that same origin; a cross-origin API means
  CORS, cookie `SameSite` trade-offs and a second WAF that would see the same user.
- **The API must not be reachable around its protections.** An HTTP API's default `execute-api` URL is
  public; without CloudFront there is no WAF for it, and with CloudFront but a live default endpoint the
  WAF can be bypassed.
- **The client IP a WAF can see differs per entry.** Amplify's native WAF sees the real user; a
  distribution behind Amplify's proxy sees Amplify's egress IP; a distribution that public clients reach
  directly sees those clients' IPs. IP-based rules therefore belong in different places
  ([ADR-010](ADR-010-waf-per-entry.md)).

**On the API side none of this exists as code** on 2026-09-27: `bff-web` is an empty directory,
there is no backend-services repository, no CloudFront distribution, no Lambda. On the web side the
matching pieces landed in `web-subscriptions` with its base commit `fe564da` and hold at HEAD `e0b3dd3`:
the `/api/<*>` proxy is an Amplify Hosting rewrite rule behind the `webApi.enabled` flag, the WAF
association is a separate `us-east-1` stack (`ChocalaWebWaf-<env>`) behind `waf.enabled`, and the web
stack owns no Cognito resource; the session middleware is still to be written. The web stacks are
deployed in both environments with both flags off, so the frontends serve on their domains with no
API behind them yet — verified from the accounts on 2026-09-27: no CloudFront distribution, no
`CLOUDFRONT`-scope web ACL and no User Pool exist
([`risks/aws-pipeline-never-executed.md`](../risks/aws-pipeline-never-executed.md), mitigated). The
author's local design note of 2026-09-24 records the rationale summarised below; where it is
silent this record says so.

## Decision

1. **Serverless API on HTTP APIs.** Business capabilities are Lambda functions behind API Gateway
   **HTTP APIs** (not REST APIs), with DynamoDB as the data store. HTTP APIs were chosen for their
   per-request price (the author's note records roughly a third of REST's) and because the WAF sits at
   CloudFront rather than on the API. The Lambdas, their Cedar policies and their DynamoDB tables live in
   the backend-services repository (name pending; one repository or one per service is open item 2).
2. **Two HTTP APIs, one per entry, with routes declared once by their service.** The **web API**
   (`bff-web`) routes `/auth/*` to `lambda-auth` (the OAuth 2.0 client of
   [ADR-003](ADR-003-authenticate-with-cognito-managed-login.md)) and protects `/v1/*` with the **session
   authorizer** (cookie → session in DynamoDB `sessions`); the **public API** (repository name pending)
   protects `/v1/*` with the **JWT authorizer**, which validates a Cognito access token presented as
   `Authorization: Bearer` — no client of that kind is documented yet; the landing's anonymous reads are
   open item 3.
   **Each backend service registers its own routes in both APIs** — the author's "model B", one declaration
   per route that lands as a twin route on the web and public APIs (the construct name `addTwinRoute()` is
   pending confirmation). The entry repositories own the APIs and their authorizers, never the routes.
3. **Two CloudFront + WAF entries, one per API.** `web-api.<zone>` fronts the web API and `api.<zone>`
   fronts the public API — `web-api.chocala.cloud` and `api.chocala.cloud` in production,
   `web-api.dev.chocala.cloud` and `api.dev.chocala.cloud` in dev (the web repository already names the
   first in `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/.env.example`). Each distribution
   carries the WAF web ACL that matches what it can see ([ADR-010](ADR-010-waf-per-entry.md)).
4. **No default endpoint.** The HTTP APIs disable API Gateway's default `execute-api` endpoint. The only
   path in is the CloudFront entry.
5. **Origin verification: CloudFront adds the header, the authorizers validate it.** Each distribution
   injects a secret header, `x-origin-verify`, on every origin request. It is validated **by the API's
   authorizers, as their first step** — `401` when the header is missing, `403` when its value does not
   match — before any session lookup or JWT check. `/auth/*` routes, which have no session yet, get a
   minimal header-only Lambda authorizer or the same check inside `lambda-auth`. The header cannot be
   validated by any WAF: CloudFront adds it to the origin request _after_ its own web ACL has evaluated the
   viewer request, a request that bypasses CloudFront never touches that web ACL at all, and AWS WAF cannot
   be associated with an HTTP API — only with a REST API (verified against the AWS documentation on
   2026-09-24, see References; AWS's own pattern for HTTP APIs is the Lambda-authorizer check). The author
   first placed the validation in the WAF; this authorizer-side model is **recorded pending the author's
   confirmation** (open item 7). Each entry has its **own** secret value, stored as an SSM SecureString
   parameter owned by the entry's repository — proposed name `/avila-labs/<env>/<entry-repo>/origin-verify`,
   e.g. `/avila-labs/dev/bff-web/origin-verify` — and rotated by updating the parameter and the
   distribution's origin header in one deployment, with a short overlap window in which the authorizer
   accepts the previous value. The authorizer's **identity sources include the header and the cookie or
   `Authorization` header**, so a cached authorizer decision is never reused for a request that lacks the
   header. This is what makes "no way in except through CloudFront" hold for the web entry, whose upstream
   is Amplify's proxy rather than an end user.
6. **The web reaches `web-api.*` only through its own proxy.** The subscriptions app owns an Amplify Hosting
   rewrite rule `/api/<*>` → `<web-api url>/<*>` (status `200`, in
   `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`, behind `webApi.enabled`, the URL
   read from SSM); the browser calls `/api/v1/…` and `/api/auth/…` on `app.<zone>`, same origin, with the
   session cookie and no CORS. Amplify's WAF applies the IP-aware rules on that hop with the real client IP;
   CloudFront `web-api.*` then adds the secret header.
7. **The landing also calls the public API.** Anonymous, read-only routes (plans, pricing) are served by
   the public entry `api.<zone>` to the landing site — and, when they exist, to clients presenting a Bearer
   JWT; which `/v1` routes are
   reachable without a principal is open item 3. No cookie-based route exists on the public API.
8. **One user context for every Lambda.** The session authorizer (web) and the JWT authorizer (public)
   both produce the **same context shape** — the principal the business Lambdas and Cedar
   ([ADR-009](ADR-009-authorization-with-cedar-policies.md)) reason about; the organization named by the
   request's `X-Org-Id` header is resolved by the authorizers against memberships and travels in it as
   `orgId` ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md)). A Lambda never inspects a cookie,
   a JWT or that header.
9. **Ownership by lifecycle** ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)):
   `cdk-platform-infra` owns the hosted zones, the wildcard certificates and the WAF web ACLs and IP sets;
   `bff-web` owns the `web-api.*` distribution, the web HTTP API, `lambda-auth`, the session
   authorizer, the `sessions` table, the web's confidential Cognito client and the web entry's secret
   header; the public-entry repository (name pending) owns the `api.*` distribution, the public HTTP API,
   the JWT authorizer and its secret header; the backend-services repository owns the Lambdas, the Cedar
   policies, the data tables and the registration of its routes; `web-subscriptions` owns the Amplify apps,
   their domains, the WAF association, the `/api/*` proxy rule and the session middleware.

The same picture, as a diagram (solid lines throughout — all of it is target state; only the
`web-subscriptions` box has code today):

```mermaid
flowchart LR
  browser(["Browser"])
  subgraph web["web-subscriptions · Amplify"]
    landing["landing · chocala.cloud"]
    app["app.&lt;zone&gt;<br/>Next.js SSR · native WAF<br/>proxy /api/&lt;*&gt; → web-api"]
  end
  subgraph bff["bff-web · web entry"]
    cfweb["CloudFront + WAF<br/>web-api.&lt;zone&gt;"]
    webapi["HTTP API · web<br/>no default endpoint"]
    lauth["lambda-auth"]
    sauth["session authorizer<br/>x-origin-verify → cookie → session"]
    sessions[("DynamoDB sessions")]
  end
  subgraph pub["public entry (repository name pending)"]
    cfpub["CloudFront + WAF<br/>api.&lt;zone&gt;"]
    pubapi["HTTP API · public<br/>no default endpoint"]
    jauth["JWT authorizer<br/>x-origin-verify → JWT"]
  end
  subgraph backend["backend-services repository (name pending)"]
    lambdas["Business Lambdas /v1/*<br/>routes registered in both APIs"]
    cedar["Cedar policies (library)"]
    data[("DynamoDB data")]
  end
  browser -->|"cookie · /api/*"| app
  browser --> landing
  landing -->|"anonymous /v1/*"| cfpub
  app -->|"/api/* → /*"| cfweb
  cfweb -->|"+ x-origin-verify"| webapi
  webapi -->|"/auth/*"| lauth
  webapi -->|"/v1/*"| sauth
  lauth --> sessions
  sauth --> sessions
  cfpub -->|"+ x-origin-verify"| pubapi
  pubapi -->|"/v1/*"| jauth
  webapi -->|"context"| lambdas
  pubapi -->|"context"| lambdas
  lambdas --> cedar
  lambdas --> data
```

## Alternatives Considered

### Alternative A: One CloudFront in front of Amplify and the API, on the same host

- **Description:** The earlier sketch — a single distribution for `chocala.cloud` routing `/*` to Amplify
  and `/api/*` to API Gateway.
- **Pros:** One hostname, one certificate, one WAF; no proxy rule in the web app.
- **Cons:** Amplify Hosting already terminates its own domain, certificate and CDN, and offers a native
  WAF association; putting another CloudFront in front duplicates that layer and breaks the domain
  associations the web stack already defines. Mixing the web's IP-aware rules with the API's on one ACL
  means either the API loses the real client IP or the web rules are re-evaluated on every API hop.
- **Rejected because:** Amplify's own entry stays the web's front door; the API gets entries of its own.

### Alternative B: A single API entry for the web and public clients, with CORS

- **Description:** One distribution, one HTTP API; the browser calls it cross-origin with credentials,
  public clients with a Bearer token.
- **Pros:** Half the entries to build and operate.
- **Cons:** The session cookie would have to travel cross-origin (`SameSite=None`, a CORS allow-list with
  credentials, preflights on every mutating call); the web's and the public entry's WAF needs differ
  (ADR-010); one authorizer would have to accept both cookies and JWTs.
- **Rejected because:** The BFF model of ADR-003 depends on same-origin calls; two entries keep each
  client's threat model separate.

### Alternative C: Expose API Gateway directly through its default endpoint

- **Description:** Give clients the `execute-api` URL (or a custom domain on API Gateway) and skip
  CloudFront.
- **Pros:** Simplest topology; no secret header to manage.
- **Cons:** AWS WAF does not attach to HTTP APIs directly, so there are no IP, rate or managed rules;
  even with a distribution in front, a live default endpoint lets a caller bypass it.
- **Rejected because:** Defence in depth — the WAF and the origin-verification header only mean something
  if the entry is the sole path in.

### Alternative D: Containers (ECS/Fargate) instead of Lambda

- **Description:** Run the API as long-lived services behind an application load balancer.
- **Pros:** No cold starts; conventional framework stacks.
- **Cons:** Always-on cost and an orchestration layer to operate for a platform that starts small.
- **Rejected because:** _not recorded_ — the author's views state the serverless shape and do not record
  an evaluation of containers; a named human should confirm the reasoning before acceptance.

### Alternative E: REST APIs with a regional WAF validating the secret header

- **Description:** AWS's documented pattern for restricting API Gateway to CloudFront: a regional web ACL
  associated with a REST API stage blocks requests whose `x-origin-verify` header does not match.
- **Pros:** The check runs before any Lambda is invoked; it is the pattern the author first had in mind
  ("the WAF validates the header").
- **Cons:** Only REST APIs accept a WAF association — HTTP APIs do not (AWS WAF's protected-resource list
  names "Amazon API Gateway REST API"; the REST-versus-HTTP comparison marks WAF as REST-only). Moving to
  REST multiplies the per-request price the author's note quotes by roughly 3.5, and the edge rules
  already run on the CloudFront web ACL, so the regional ACL would exist for one rule.
- **Rejected because:** The Lambda-authorizer check gives the same guarantee on HTTP APIs at no extra
  service; AWS's own guidance for HTTP APIs behind CloudFront uses exactly that. Revisit only if a
  WAF-only requirement forces REST.

## Risk Assessment — ITsec

- **Information impacted:** every business capability behind `/v1/*`; subscriber sessions in DynamoDB
  `sessions`; the secret header value (a shared credential between each distribution and its API).
- **Trust principles at risk:** Security (an entry bypassed or the header leaked), Availability
  (abuse that reaches Lambda without rate limiting), Confidentiality (session lookups).
- **Risk rating:** MEDIUM until the author confirms the authorizer-side validation (open item 7) and the
  first deploy proves the default endpoint is off and the authorizer rejects header-less requests.
- **Mitigation:** default endpoint disabled; header verified by every authorizer before any other work,
  with a bounded overlap window on rotation; one secret per entry so a leak is contained to one door; WAF
  on both entries per ADR-010; the browser never learns the `web-api.*` hostname's credentials; template
  tests asserting the endpoint is disabled and the header is an identity source of every authorizer.

## Consequences

### Positive

- The browser talks to one origin; no CORS, no cross-site cookie rules, no second WAF seeing the same
  user.
- Each entry is protected by rules that match what it can actually observe.
- The backend is client-agnostic: one context contract, one route definition, one deployment per API.
- Everything is Lambda + DynamoDB: no servers to patch, cost follows traffic.

### Negative

- Two distributions, two HTTP APIs and two authorizers to build, test and observe from day one, in two
  repositories.
- Each entry's secret header is a shared credential that has to be stored, verified and rotated; the
  verification costs an authorizer invocation on every request (it would have run for the session or JWT
  check anyway).
- Every web API call crosses three hops (Amplify proxy → CloudFront → API Gateway), each adding latency
  and a place to misconfigure.
- The web app depends on a hostname it does not own; renaming `web-api.*` is a cross-repository change.

### Constraints Introduced

- Every API route is declared **once**, by the backend service that owns it, and registered in **both**
  HTTP APIs as a twin route; the entry repositories never hand-edit routes apart.
- No HTTP API is reachable except through its CloudFront entry: the default `execute-api` endpoint is
  disabled and requests without the valid `x-origin-verify` header are refused.
- **Every authorizer rejects a request without a valid `x-origin-verify` header before any other work**
  (`401` missing, `403` mismatch); the header and the client credential (cookie or `Authorization`) are
  both identity sources of the authorizer. No WAF rule is relied on for this check.
- Each entry's secret is an SSM SecureString parameter owned by the entry's repository; rotation keeps an
  overlap window and never leaves a distribution and its authorizer disagreeing.
- The APIs stay **HTTP APIs**; a move to REST is a new decision, justified only by a requirement that HTTP
  APIs cannot meet (such as a WAF association).
- The browser never calls `web-api.<zone>` directly; the subscriptions app's `/api/*` proxy is the only
  path, and `web-api.*` is never a CORS origin for any site.
- Public clients — the landing's anonymous reads, and any future client presenting a Bearer JWT — use
  `api.<zone>`; a Bearer JWT is the only credential there, and no cookie-based route exists on the public API.
- A business Lambda receives the user context from its authorizer and never parses a cookie, a session or
  a JWT itself.
- New backend capabilities are Lambdas in the backend-services repository that register their own routes;
  neither entry repository grows a route on a service's behalf.

## Open items before acceptance

Settled on 2026-09-24 and removed from this list: the web-entry repository is `bff-web`; backend
services register their own routes (model B); the dev hostnames are `web-api.dev.chocala.cloud` and
`api.dev.chocala.cloud`; the landing calls the public API. Still open:

1. The GitHub name of the public-entry repository (`api.<zone>`, public HTTP API, JWT authorizer).
2. Backend services: one repository or one per service (the author's earlier notes mentioned
   `<servicio>-api`)? And the confirmed name of the twin-route construct (`addTwinRoute()`).
3. Which `/v1` routes are reachable **without a principal** — the anonymous reads the landing needs — and
   how the public API distinguishes them from Bearer-protected routes.
4. From the author's note: does CloudFront's flat-rate (Free) plan admit API Gateway origins, what happens
   past its request quota, and are its WAF rule limits enough for the per-entry rule sets of ADR-010?
5. The Amplify reverse-proxy test the author's note prescribes — that `Cookie`, `Set-Cookie` and
   `X-Forwarded-For` traverse the `/api/<*>` rewrite on an SSR app — has not run; the whole web entry
   depends on it ([`risks/amplify-proxy-cookie-passthrough-unverified.md`](../risks/amplify-proxy-cookie-passthrough-unverified.md)).
   The author's fallback if it fails is a web gateway on `api.app.<zone>` with a `__Secure-` cookie and
   single-origin CORS.
6. Local development without the Amplify proxy: how a developer signs in from `localhost` (a `localhost`
   callback registered on the confidential client in dev only, and whether the browser accepts the
   `__Host-` cookie on `http://localhost`).
7. **Confirm the authorizer-side validation of `x-origin-verify`** (decision point 5). The author's table
   placed the validation in the WAF; the AWS documentation cited below rules that out for HTTP APIs, so
   this record moved it to the authorizers. Accepting this ADR accepts that move.

## Next Steps

- Register the public-entry and backend-services repositories in [`repos.md`](../repos.md) once named
  (open items 1–2) and give each a `CONTEXT.md`; `bff-web` is registered as planned.
- Run the Amplify proxy test before any other work on the web entry (open item 5).
- Define the user context contract shared with ADR-003 and ADR-009.

## References

- [ADR-003](ADR-003-authenticate-with-cognito-managed-login.md) — the web BFF session this API's web entry serves.
- [ADR-009](ADR-009-authorization-with-cedar-policies.md) — what happens with the context once it reaches a Lambda.
- [ADR-010](ADR-010-waf-per-entry.md) — the WAF rules per entry.
- [`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md) — how the repositories share names and values.
- The author's local design note of 2026-09-24 in the `web-subscriptions` repository (git-ignored, not linkable) — the HTTP-versus-REST cost argument, the twin-route model, the proxy test and the fallback variant.
- AWS, [Choose between REST APIs and HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html) — "AWS WAF: REST API Yes, HTTP API No" (checked 2026-09-24).
- AWS, [Resources that you can protect with AWS WAF](https://docs.aws.amazon.com/waf/latest/developerguide/how-aws-waf-works-resources.html) — lists API Gateway REST APIs and Amplify apps; HTTP APIs are absent (checked 2026-09-24).
- AWS, [Restrict access to an AWS origin](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-origin.html) — origin access control exists for S3, Lambda function URLs, MediaPackage/MediaStore and VPC origins, not for API Gateway (checked 2026-09-24).
- AWS blog, [Restricting access to HTTP API Gateway with a Lambda authorizer](https://aws.amazon.com/blogs/networking-and-content-delivery/restricting-access-http-api-gateway-lambda-authorizer) — the custom-header check in a Lambda authorizer, `401` missing / `403` wrong; states WAF support is limited to REST APIs (checked 2026-09-24).
- AWS docs — API Gateway HTTP API _Disabling the default endpoint_; CloudFront _Adding custom headers to origin requests_.
