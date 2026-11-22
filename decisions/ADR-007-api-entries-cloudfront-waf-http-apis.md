---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-11-22
status: proposed
authors: []
tags:
  [
    api,
    api-gateway,
    http-api,
    cloudfront,
    waf,
    amplify,
    lambda,
    serverless,
    bff,
    origin-verification,
    secrets-manager,
    entries,
  ]
related_docs:
  [
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
    decisions/ADR-009-authorization-with-cedar-policies.md,
    decisions/ADR-010-waf-per-entry.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    architecture/system-landscape.md,
    architecture/api-request-path.md,
    patterns/cross-repo-infrastructure-contracts.md,
    infrastructure/aws-accounts-and-environments.md,
    repos/web-subscriptions/CONTEXT.md,
    risks/amplify-proxy-cookie-passthrough-unverified.md,
    risks/aws-pipeline-never-executed.md,
  ]
---

# ADR-007: Expose the platform API as API Gateway HTTP APIs — the web API reached only through the Amplify apps' `/api/*` proxy, with the origin header inserted by Amplify's WAF, and a CloudFront + WAF public entry `api.<zone>` reserved for the mobile app

**Status:** Proposed
**Date:** 2026-09-24 (revised 2026-09-29, 2026-10-08, 2026-10-18 and 2026-11-17)
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-24 from the architecture views the author supplied that day, and **revised on
> 2026-09-29** after a design review with the author that removed the `web-api.<zone>` CloudFront
> distribution (see _Revision of 2026-09-29_ below). **Revised again on 2026-10-08**, when the author
> decided where the web entry's secret value is stored (open item 7, now closed). A named human must own
> this record — verify every claim and fill **Authors** — before it is accepted (ADR-015). The file name keeps its original slug so
> the links to it stay stable.
>
> **Updated on 2026-10-12** from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`): the environment slug in names, the Amplify alpha L2 rebuild without the `/api/*` proxy, the moved tests and the release gates GitHub Free allows. AI-drafted; verify before relying on it (ADR-015).
>
> **Revised on 2026-10-12** from the merged code of `cdk-platform-infra` AVL-3 (`53ace47`): the Amplify web ACL in code behind a switch (off), an IP blocklist instead of the dev allowlist, new rate limits, and the origin header rolled out in modes `off` / `insert` / `enforce` published at `waf/origin-verify-mode`. AI-drafted; the reasons are an open item (ADR-015).
>
> **Revised on 2026-10-18** with the author's decisions while planning `cdk-bff-subscriptions` (the
> web-entry repository, named `bff-web` until that day):
>
> - **How a service registers its routes.** Open item 2, closed. This repository publishes the API and
>   authorizer ids, and each service builds its own route against them (decision point 2).
> - **How the identity sources follow the origin-verify mode.** Settled in decision point 5.
> - **The session authorizer is attached as two authorizers**, because of how HTTP API caches
>   authorizer results (decision point 5).
>
> AI-drafted from the AWS documentation; nothing is in code yet (ADR-015).
>
> **Revised on 2026-11-17 for AVL-28** from the code of `cdk-bff-subscriptions` (`e74c30d`) and
> `web-subscriptions` (`a591e7a`): the subscriptions app's `/api/*` rule is back and on (decision 3); the
> authorizer IDs take the names of ADR-017 — `session` today, `org` and `origin` later — and none is
> published yet (decisions 2 and 5); the proxy test passed (open item 5).

## Overview

The platform API is **serverless** — API Gateway HTTP APIs in front of Lambda functions with DynamoDB
as the data store. There are **two front doors**, and they are built differently because different
clients use them:

- **The web entry.** Both Amplify apps — landing at `<zone>` and subscriptions at `app.<zone>` — proxy
  `/api/*` server-side to the **HTTP API · web** on its default `execute-api` URL. There is **no
  CloudFront distribution of our own and no custom domain** on this path. Amplify's native WAF sees the
  real user, applies every rule, and **inserts the secret origin header** `x-amzn-waf-origin-verify` on
  the requests it allows. The API's authorizers validate that header before anything else.
- **The public entry** `api.<zone>`. It is a CloudFront + WAF distribution in front of the **HTTP API ·
  public**, and it is **reserved for the mobile app**. It is not built until the mobile app exists.
  There, CloudFront adds the origin header `x-origin-verify`, and a single Lambda authorizer checks it
  before it validates the Bearer JWT.

The web HTTP API carries **two authorizers**, attached per route:

- A **header-only origin authorizer** guards `/auth/*` and the anonymous reads.
- The **session authorizer** guards everything that needs a session.

Both authorizers of every entry hand the business Lambdas the same user context, so the backend does not
know which door a request came through. The web entry belongs to the `cdk-bff-subscriptions` repository; the public
entry to a repository not yet named.

## Motivation / Context

`web-subscriptions` already runs the two Next.js frontends on Amplify Hosting
([ADR-004](ADR-004-host-frontends-on-amplify-hosting.md)) and authenticates subscribers at Cognito managed
login ([ADR-003](ADR-003-authenticate-with-cognito-managed-login.md)). This record decides **how the web
and future clients call the platform's business capabilities**. Three requirements drive the shape:

- **The browser must never talk to the API cross-origin.** The web is a BFF: the browser holds an
  opaque session cookie on `app.<zone>` and calls `/api/*` on that same origin. A cross-origin API would
  mean CORS, cookie `SameSite` trade-offs and a second WAF seeing the same user.
- **The API must not be reachable around its protections.** Whatever sits in front of an HTTP API, the
  API itself is public: its default `execute-api` URL is, and so is any custom domain given to it. The
  only thing that ties a request to its entry is a secret that the entry adds and the API verifies.
- **The client IP a WAF can see differs per entry.** Amplify's native WAF sees the real user. Anything
  behind Amplify's proxy sees only Amplify's egress addresses. A distribution that clients reach directly
  sees those clients' IPs. So IP-based rules belong in different places
  ([ADR-010](ADR-010-waf-per-entry.md)).

### Revision of 2026-09-29

The first version of this record, of 2026-09-24, put a CloudFront + WAF distribution at
`web-api.<zone>` between the Amplify proxy and the web HTTP API. That distribution added `x-origin-verify`,
and the landing site read anonymous data from the public entry. A review with the author on 2026-09-29
found that this web distribution **adds latency without adding the protection attributed to it**:

1. **The origin header proved the wrong thing.** CloudFront adds its origin header to _every_ request it
   forwards, including requests from anyone who calls `web-api.<zone>` directly. So the header proved
   that a request passed through CloudFront, **not that it came through Amplify**. A direct caller could:
   - skip every IP-aware rule of the Amplify WAF;
   - receive the header for free;
   - reach every route an authorizer does not further protect.

   The hostname is discoverable, because custom domains appear in Certificate Transparency logs.

2. **Its WAF could not make up for that.** Legitimate traffic reaches the distribution from Amplify's
   egress addresses, so it can carry no per-IP rule without risking blocking Amplify, and so every user,
   at once (ADR-010). AWS does not publish Amplify's egress addresses apart from CloudFront's shared
   ranges, so there is nothing to allowlist either. Shield Standard covers network-layer floods only, and
   it already protects API Gateway without CloudFront.
3. **Everything else it offered already exists upstream.** The IP-independent rules run on the Amplify
   WAF for the same request. Responses from the reverse proxy go through the Amplify-managed CloudFront
   cache, which honours the origin's `Cache-Control` ([Amplify cache configuration](https://docs.aws.amazon.com/amplify/latest/userguide/cache-configuration-type.html)).
4. **Only the Amplify WAF can tell Amplify traffic from direct traffic.** It is the one component that
   sees exclusively what entered through Amplify, and AWS WAF can insert request headers on the requests
   it allows (the name is always prefixed `x-amzn-waf-`,
   [AWS WAF custom request headers](https://docs.aws.amazon.com/waf/latest/developerguide/customizing-the-incoming-request.html)).
   A header inserted there proves the right thing. And once it does, a CloudFront in between has nothing
   left to add.

The same review settled three more facts:

- The **landing is an Amplify app too**, so it reaches the web API through its own proxy.
- The **public entry exists only for the mobile app**.
- **Each entry's HTTP API has one authorizer per kind of route.**

**On the API side none of this exists as code** on 2026-09-29: the web-entry repository (then `bff-web`, `cdk-bff-subscriptions` since 2026-10-18) is an empty directory, there is
no backend-services repository and no Lambda. On the web side, `web-subscriptions` has the subscriptions
app's `/api/<*>` proxy as an Amplify Hosting rewrite rule behind the `webApi.enabled` flag (removed by
the AVL-4 rebuild on 2026-10-12, to return once `cdk-bff-subscriptions` publishes its URL). The WAF association is a
separate `us-east-1` stack (`ChocalaWebWaf-<env-slug>`) behind `waf.enabled`. Both were off in both
environments, and no `CLOUDFRONT`-scope web ACL exists yet, as verified from the accounts on
2026-09-27 ([`risks/aws-pipeline-never-executed.md`](../risks/aws-pipeline-never-executed.md),
mitigated).

## Decision

1. **Serverless API on HTTP APIs.** Business capabilities are Lambda functions behind API Gateway
   **HTTP APIs** (not REST APIs), with DynamoDB as the data store. HTTP APIs were chosen for their
   per-request price: the author's note records roughly a third of REST's. Origin verification needs no
   WAF on the API (decision point 5). The Lambdas, their Cedar policies and their DynamoDB tables live in
   the backend-services repositories.
2. **Two HTTP APIs, one per entry, with routes declared once by their service.**
   - The **web API** (`cdk-bff-subscriptions`) exists now. It routes `/auth/*` to `lambda-auth`, the OAuth 2.0 client
     of [ADR-003](ADR-003-authenticate-with-cognito-managed-login.md). It serves `/v1/*` under the
     authorizers of decision point 5.
   - The **public API** (repository name pending) is built with the mobile app. It serves `/v1/*` under
     one Lambda authorizer that validates a Cognito access token presented as `Authorization: Bearer`.
   - **Each backend service registers its own routes**. This is the author's "model B": one declaration
     per route, landing in the web API now and as a twin route in the public API once that exists. The
     construct name `addTwinRoute()` is pending confirmation. The entry repositories own the APIs and
     their authorizers, never the routes.
   - **How a service registers a route in the web API** (decided 2026-10-18):
     - `cdk-bff-subscriptions` publishes in SSM the API id and the ids of its authorizers, named after
       the authorizers in its code
       ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decisions 6e and 6h):
       - `/avila-labs/<env-slug>/cdk-bff-subscriptions/web-api/api-id`;
       - `/avila-labs/<env-slug>/cdk-bff-subscriptions/web-api/session-authorizer-id`, for the `session`
         authorizer, the only one in code (AVL-5);
       - later `/avila-labs/<env-slug>/cdk-bff-subscriptions/web-api/org-authorizer-id`, for the
         organization authorizer, and `/avila-labs/<env-slug>/cdk-bff-subscriptions/web-api/origin-authorizer-id`,
         once the WAF enforces.

       None is published yet: on 2026-11-17 the code publishes only `api-url`, and the IDs arrive with
       ticket AVL-15. Until then `cdk-bff-subscriptions` creates the modulith's routes itself.

     - The service's own stack imports the API and the chosen authorizer (`HttpApi.from_http_api_attributes`,
       `HttpAuthorizer.from_http_authorizer_attributes` in CDK). It then creates the route, the Lambda
       integration and the invoke permission. The route lives and dies with the service.
     - It does so through a shared construct, working name `WebApiRoute`, whose authorizer argument is
       **mandatory**. Each service also carries a template test asserting `AuthorizationType: CUSTOM`
       on every route it creates.
     - `addTwinRoute()` will extend the construct to the public API when that API exists.
     - The `$default` stage deploys automatically, so a service's new route goes live without
       redeploying `cdk-bff-subscriptions`. This is to be verified with the first route created from
       another stack.

3. **The web entry is the Amplify proxy, with no CloudFront of our own.**
   - Both Amplify apps own an Amplify Hosting rewrite rule `/api/<*>` → `<web API URL>/<*>`, with status
     `200`. The subscriptions app's rule is in
     `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` behind `webApi.enabled`, on in both
     environments since AVL-5 (2026-11-08); the landing's rule is still target.
   - `<web API URL>` is the HTTP API's **default `execute-api` endpoint**, published by `cdk-bff-subscriptions` in SSM
     ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)) and read by the web stack at
     deploy time. It is never a custom domain.
   - The browser only ever calls `/api/…` on its own origin, and never learns this URL.
   - The endpoint's hostname carries a random API id, served under AWS's own wildcard certificate, so no
     DNS record or certificate of ours discloses it. That hides the endpoint, but it is **not a
     control**: the control is decision point 5.
4. **The public entry is CloudFront + WAF, for the mobile app only.**
   - `api.<zone>` fronts the public HTTP API: `api.chocala.cloud` in production, `api.dev.chocala.cloud`
     in dev.
   - Its web ACL runs the full, IP-aware rule set, because mobile clients reach it directly (ADR-010).
   - The public API disables its default endpoint, and CloudFront's origin is the API's custom domain.
   - That custom domain is public too, so CloudFront adds the origin header `x-origin-verify` as an
     origin custom header, and the authorizer checks it.
   - None of this is built before the mobile app.
5. **Origin verification: inserted by the entry, validated by the authorizers.**
   - **Web entry.** The Amplify web ACL inserts `x-amzn-waf-origin-verify` on the requests it allows (the
     custom header of its default Allow action). The ACL blocks any viewer request that already carries a
     header starting with `x-amzn-waf-`, following AWS's own advice, so the header cannot be forged
     upstream.
   - **Public entry.** CloudFront adds `x-origin-verify`.
   - **Rolled out in three modes** (since `cdk-platform-infra` AVL-3): `off` (no header inserted),
     `insert` (the ACL inserts it and blocks forged ones; the authorizers do not yet require it) and
     `enforce`. `cdk-platform-infra` publishes the mode at
     `/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-mode`, and the authorizers apply the
     checks below only when it says `enforce`. It is `off` in both environments on 2026-10-12, because the
     Amplify web ACL is not switched on yet ([ADR-010](ADR-010-waf-per-entry.md)).
   - **Who validates it.** The **authorizers**, as their first step once the mode is `enforce`: `401` when
     the header is missing, `403` when its value does not match. No WAF can do it, because AWS WAF cannot be associated with an
     HTTP API, only with a REST API (verified against the AWS documentation on 2026-09-24, see References).
   - **The web HTTP API has two authorizers, attached per route:**
     - The **origin authorizer** is a header-only Lambda authorizer. Its identity source is the origin
       header, and its decisions are cached. It returns no principal. It guards `/auth/*` and the
       anonymous reads that the landing and the onboarding need, such as plans and pricing.
     - The **session authorizer** checks the header, then turns the `__Host-avl-session` cookie into the
       user context, and revalidates the session with Cognito inline once an hour
       ([ADR-003](ADR-003-authenticate-with-cognito-managed-login.md) decision 7). It guards every route
       that needs a session.
       - **In code (AVL-5)** there is one authorizer, `session`, for the identity-only and person-scoped
         routes. Its identity sources are the cookie and `$context.routeKey`, and it does not check the
         header yet.
       - [ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6h keeps
         `session` keyed on the cookie only and adds a separate **organization authorizer**, `org`, for
         organization-scoped routes, keyed on the cookie and `X-Org`.
         HTTP API caches an authorizer's result **for every route of the API** unless the route key is
         an identity source, and a missing identity source is a `401` without invoking the Lambda. So
         `X-Org` can be an identity source only on routes that always carry it.
   - **Why a missing header costs nothing.** Because every route declares the header as an identity
     source, a request without it is refused by API Gateway **before any Lambda runs** — which only holds
     with the header declared as an identity source. That behaviour is documented for HTTP API Lambda
     authorizers.
   - **The identity sources follow the mode** (settled 2026-10-18).
     - The header is declared as an identity source **only when the mode is `enforce`**. In `off` and
       `insert` a declared header would refuse every request the WAF has not yet stamped.
     - The mode is a token resolved at deploy time, so the synthesis cannot branch on it.
       `cdk-bff-subscriptions` therefore states it in its own environment config.
     - Rolling out `enforce` is ordered: first the platform switches the mode, then
       `cdk-bff-subscriptions` redeploys.
     - In `insert` the authorizers validate the header without refusing a mismatch, and log it.
   - **The public API has one authorizer.** It checks `x-origin-verify`, then validates the JWT and builds
     the context.
   - **The secret values.**
     - Each entry has its **own** secret value.
     - The web entry's value is the Secrets Manager secret
       `avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify` (decided on 2026-10-08). `cdk-platform-infra`
       creates it in `PlatformGlobal-<env-slug>` (`us-east-1`) with a generated value and `RemovalPolicy.RETAIN`
       (deployed since 2026-10-12), and the Amplify web ACL (ADR-010) takes the header value from a `{{resolve:secretsmanager:…}}`
       dynamic reference. CloudFormation cannot resolve an `ssm-secure` reference in
       `AWS::WAFv2::WebACL`, so this is a recorded exception to the Parameter-Store rule of
       [ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md).
     - A Secrets Manager **replica in `eu-west-1`** is what the web authorizers read at runtime. They find
       its name at `/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-secret-name`, which
       `Platform-<env-slug>` (`eu-west-1`) publishes.
     - Rotation is a manual runbook: `put-secret-value`, then redeploy `PlatformGlobal-<env-slug>` pinning the
       new version. During the overlap the authorizers accept both `AWSCURRENT` and `AWSPREVIOUS`.
6. **The browser reaches the web API only through its own origin's proxy.**
   - The subscriptions app sends `/api/v1/…` and `/api/auth/…` with the session cookie, and no CORS.
   - The landing sends only anonymous `/api/v1/…` reads.
   - Amplify's WAF applies the IP-aware rules on that hop with the real client IP, and inserts the origin
     header.
7. **Caching through the Amplify proxy is the API's responsibility.**
   - Proxy responses use the app's Amplify cache policy, with a default TTL of `0`. So nothing is cached
     unless the API says so with `Cache-Control`.
   - Routes under the session authorizer always answer `Cache-Control: private, no-store`.
   - Anonymous reads may answer `public, max-age=<n>`.
   - The subscriptions app keeps the `AMPLIFY_MANAGED` cache type, which puts cookies in the cache key.
     The landing may use `AMPLIFY_MANAGED_NO_COOKIES`.
8. **One user context for every Lambda.**
   - The session authorizer (web) and the public API's authorizer both produce the **same context
     shape**. It is the principal the business Lambdas and Cedar
     ([ADR-009](ADR-009-authorization-with-cedar-policies.md)) reason about.
   - The organization named by the request's `X-Org` header is resolved against memberships and
     travels in the context as `orgId` ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md)).
   - The origin authorizer yields **no** principal, and the Lambdas behind it treat the caller as
     anonymous.
   - A Lambda never inspects a cookie, a JWT, the origin header or `X-Org`.
9. **Ownership by lifecycle** ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)):
   - `cdk-platform-infra` owns the hosted zones, the wildcard certificates, and the WAF web ACLs and IP
     sets. That includes the Amplify ACL's origin-header insertion and the web entry's secret value.
   - `cdk-bff-subscriptions` owns the web HTTP API and its published URL, `lambda-auth`, the origin and session
     authorizers, the `sessions` table and the web's confidential Cognito client.
   - The public-entry repository (name pending) owns the `api.*` distribution with its secret header, the
     public HTTP API and its authorizer.
   - The backend-services repositories own the Lambdas, the Cedar policies, the data tables and the
     registration of their routes.
   - `web-subscriptions` owns the Amplify apps, their domains, the WAF association, both `/api/*` proxy
     rules and the session middleware.

The same picture, as a diagram. All of it is target state: only the `web-subscriptions` box has code
today, and the public entry is not built before the mobile app.

```mermaid
flowchart LR
  browser(["Browser"])
  mobile(["Mobile app<br/>(future)"])
  subgraph web["web-subscriptions · Amplify (native WAF: IP rules + inserts x-amzn-waf-origin-verify)"]
    landing["landing · &lt;zone&gt;<br/>proxy /api/&lt;*&gt; → web API (anonymous reads)"]
    app["subscriptions · app.&lt;zone&gt;<br/>Next.js SSR<br/>proxy /api/&lt;*&gt; → web API"]
  end
  subgraph bff["cdk-bff-subscriptions · web entry (no CloudFront, no custom domain)"]
    webapi["HTTP API · web<br/>default execute-api URL"]
    oauth["origin authorizer<br/>header only · cached"]
    sauth["session authorizer<br/>header → cookie → session"]
    lauth["lambda-auth"]
    sessions[("DynamoDB sessions")]
  end
  subgraph pub["public entry · mobile only (repository name pending)"]
    cfpub["CloudFront + WAF<br/>api.&lt;zone&gt;<br/>+ x-origin-verify"]
    pubapi["HTTP API · public<br/>no default endpoint"]
    jauth["authorizer<br/>header → JWT → context"]
  end
  subgraph backend["backend-services repositories"]
    lambdas["Business Lambdas /v1/*<br/>routes registered by each service"]
    data[("DynamoDB data")]
  end
  browser -->|"/api/* anonymous"| landing
  browser -->|"cookie · /api/*"| app
  landing -->|"+ header"| webapi
  app -->|"+ header"| webapi
  webapi -->|"/auth/*, anonymous /v1/*"| oauth
  webapi -->|"/v1/* with session"| sauth
  webapi -->|"/auth/*"| lauth
  lauth --> sessions
  sauth --> sessions
  webapi -->|"context"| lambdas
  mobile -->|"Bearer JWT"| cfpub
  cfpub --> pubapi
  pubapi --> jauth
  pubapi -->|"context"| lambdas
  lambdas --> data
```

Read left to right:

- **Browser to the web API.** The browser calls only its Amplify origin. The Amplify WAF applies its
  rules and inserts the origin header on the requests it allows. The Amplify proxy then forwards `/api/*`
  to the web HTTP API's default URL.
- **Inside the web API.** The origin authorizer guards `/auth/*` and the anonymous reads. The session
  authorizer guards everything that needs a session, reading the `sessions` table. `lambda-auth` writes
  that table.
- **The mobile entry.** A future mobile app reaches the public HTTP API through CloudFront + WAF at
  `api.<zone>`, whose authorizer checks the CloudFront-added header and then the JWT.
- **The backend.** Both APIs hand the same context to the business Lambdas.

## Alternatives Considered

### Alternative A: One CloudFront in front of Amplify and the API, on the same host

- **Description:** The earlier sketch — a single distribution for `chocala.cloud` routing `/*` to Amplify
  and `/api/*` to API Gateway.
- **Pros:** One hostname, one certificate, one WAF; no proxy rule in the web app.
- **Cons:** Amplify Hosting already terminates its own domain, certificate and CDN, and offers a native
  WAF association. A CloudFront in front of it duplicates that layer and breaks the domain associations
  the web stack already defines.
- **Rejected because:** Amplify's own entry stays the web's front door.

### Alternative B: A single API entry for the web and public clients, with CORS

- **Description:** One HTTP API; the browser calls it cross-origin with credentials, public clients with
  a Bearer token.
- **Pros:** Half the entries to build and operate.
- **Cons:** The session cookie would have to travel cross-origin (`SameSite=None`, a CORS allow-list with
  credentials, preflights on every mutating call). The web's and the mobile entry's WAF needs differ
  (ADR-010). One authorizer would have to accept both cookies and JWTs.
- **Rejected because:** The BFF model of ADR-003 depends on same-origin calls; two entries keep each
  client's threat model separate.

### Alternative C: Keep a CloudFront + WAF distribution `web-api.<zone>` between the Amplify proxy and the web API

- **Description:** The 2026-09-24 version of this record. The proxy targets a CloudFront distribution
  with a lean, IP-independent WAF. That distribution adds `x-origin-verify` towards a web HTTP API whose
  default endpoint is disabled.
- **Pros:**
  - The origin secret sits in CloudFront, and no WAF-inserted header is needed.
  - The edge absorbs a network-layer flood aimed at that hostname.
- **Cons:**
  - The header proves the path through CloudFront, not through Amplify. A direct caller of
    `web-api.<zone>` skips the Amplify WAF's IP rules and gets the header added for them.
  - The distribution's WAF can carry no per-IP rule, because legitimate traffic arrives from Amplify's
    egress addresses.
  - Its IP-independent rules already ran on the Amplify WAF, and caching already happens in the
    Amplify-managed CloudFront.
  - It adds one hop of latency on every web API call, plus a distribution, a web ACL, a custom domain
    and a secret to operate.
- **Rejected because:** It pays latency and operations for a guarantee it does not deliver (see
  _Revision of 2026-09-29_). It returns only as a deliberate choice if the passthrough of open item 5
  fails and neither fallback of Alternative F is acceptable. Even then it would need the Amplify-inserted
  header to be meaningful.

### Alternative D: Containers (ECS/Fargate) instead of Lambda

- **Description:** Run the API as long-lived services behind an application load balancer.
- **Pros:** No cold starts; conventional framework stacks.
- **Cons:** Always-on cost and an orchestration layer to operate for a platform that starts small.
- **Rejected because:** _not recorded_ — the author's views state the serverless shape and do not record
  an evaluation of containers; a named human should confirm the reasoning before acceptance.

### Alternative E: REST APIs with a regional WAF validating the secret header

- **Description:** AWS's documented pattern for restricting API Gateway to a known caller. A regional web
  ACL associated with a REST API stage blocks requests whose origin header does not match.
- **Pros:** The check runs before any Lambda is invoked; it is the pattern the author first had in mind
  ("the WAF validates the header").
- **Cons:** Only REST APIs accept a WAF association; HTTP APIs do not. AWS WAF's protected-resource list
  names "Amazon API Gateway REST API", and the REST-versus-HTTP comparison marks WAF as REST-only. Moving
  to REST multiplies the per-request price the author's note quotes by roughly 3.5.
- **Rejected because:** An authorizer that declares the header as an identity source gives the same
  guarantee on HTTP APIs, and a missing header is refused before any Lambda runs. Revisit only if a
  WAF-only requirement forces REST.

### Alternative F: The Next.js server calls the API itself — header from SSM, or IAM (SigV4) with the SSR compute role

- **Description:** Replace the Amplify rewrite with Next.js route handlers under `/api`. They forward to
  the HTTP API, adding either the secret header read from SSM, or a SigV4 signature made with the Amplify
  SSR compute role
  ([Amplify SSR compute role](https://docs.aws.amazon.com/amplify/latest/userguide/amplify-SSR-compute-role.html)),
  against IAM authorization on the API.
- **Pros:** Does not depend on the Amplify proxy's undocumented header behaviour. With IAM, there is no
  static secret at all, and unsigned requests are refused by API Gateway.
- **Cons:**
  - It reverses ADR-003's rule that Next.js has no routes under `/api`, and it puts the SSR runtime on the
    path of every API call.
  - With IAM, the route's single authorizer slot is taken by IAM. So the session resolution and the
    `X-Org` check would move out of the session authorizer, which is a redesign of ADR-003 and ADR-012.
- **Rejected because:** The Amplify proxy keeps the BFF thin, provided the WAF-inserted header survives
  it. This is the **fallback** if open item 5 fails: the header-from-SSM variant first, IAM only with a
  new decision.

## Risk Assessment — ITsec

- **Information impacted:** every business capability behind `/v1/*`; subscriber sessions in DynamoDB
  `sessions`; each entry's secret header value, a shared credential between the entry and its API.
- **Trust principles at risk:**
  - Security: an entry bypassed, or the header leaked, for example through anyone with `wafv2:GetWebACL`
    in the account.
  - Availability: a flood aimed directly at the web API's `execute-api` URL spends the regional API
    Gateway throttle, which the whole account shares.
  - Confidentiality: session lookups, and a session response cached for the wrong user.
- **Risk rating:** MEDIUM until the proxy passthrough of open item 5 is proven and the first deploy
  shows the authorizers refusing header-less requests.
- **Mitigation:**
  - The origin header is an identity source of every web route, so a request without it costs no Lambda.
  - The header is inserted only by the WAF that sees the real user, which also blocks spoofed
    `x-amzn-waf-` headers.
  - One secret per entry; rotation with a bounded overlap (`AWSCURRENT` and `AWSPREVIOUS` accepted).
  - Stage throttling, plus tighter per-route limits and reserved concurrency on `lambda-auth` for
    `/auth/*`.
  - The `execute-api` URL is never published outside SSM and the Amplify rule.
  - `Cache-Control: private, no-store` on every session route (decision point 7).
  - Template tests asserting that, in `enforce`, every authorizer declares the header as an identity
    source, and that no route of the web API is left without an authorizer: in `cdk-bff-subscriptions`
    for its own routes, and in each service for the routes it registers.

## Consequences

### Positive

- The browser talks to one origin: no CORS, no cross-site cookie rules, no second WAF seeing the same
  user.
- The origin header proves what it is meant to prove: the request passed the WAF that saw the real user.
- One hop fewer on every web call: Amplify proxy → API Gateway.
- No distribution, custom domain or certificate to operate for the web entry, and no hostname in
  Certificate Transparency logs pointing at the API.
- The backend is client-agnostic: one context contract, one route definition per service.
- Everything is Lambda + DynamoDB: no servers to patch, and cost follows traffic.

### Negative

- The web entry depends on an **undocumented** behaviour: that a header inserted by the Amplify WAF, and
  the cookies, survive the Amplify reverse proxy to an external URL (open item 5).
- The web secret lives in a web ACL owned by `cdk-platform-infra` and is read by `cdk-bff-subscriptions`. That is a
  cross-repository secret that has to be stored, read and rotated in step.
- A flood aimed directly at the `execute-api` URL is not absorbed by any edge. It is refused before any
  Lambda runs, but it still spends the API Gateway throttle.
- The web API has two authorizers to build and test, and every new route must pick one; a route with
  none would be open to anyone who learns the URL.
- The web app depends on an endpoint URL it does not own. If `cdk-bff-subscriptions` replaces the HTTP API, the id
  changes and the web stack must redeploy to pick up the new SSM value.

### Constraints Introduced

- Every API route is declared **once**, by the backend service that owns it. It is registered in the web
  API, and in the public API as a twin route once that API exists. The entry repositories never
  hand-edit routes apart.
- The web HTTP API is reached **only** through the Amplify apps' `/api/*` proxy, on its default
  `execute-api` URL published in SSM. It gets no custom domain and no CloudFront distribution, and the URL
  is never given to a browser or used as a CORS origin.
- **Every route of the web HTTP API has an authorizer that validates the origin header before any other
  work** (`401` missing, `403` mismatch), and declares the header as an identity source once the
  origin-verify mode is `enforce`:
  - the origin authorizer for `/auth/*` and the anonymous reads;
  - the session authorizer for everything that needs a session.

  No route of the web API is left without an authorizer, and no WAF rule is relied on for the check.
  A service registers its route through the shared construct (`WebApiRoute`), naming one of the
  authorizers that `cdk-bff-subscriptions` publishes in SSM. A route without one is not possible.

- The origin header of the web entry is inserted by the Amplify web ACL, which also blocks inbound
  `x-amzn-waf-` headers. The origin header of the public entry is added by its CloudFront distribution.
  Each entry has its own secret value, rotated with an overlap window.
- The web entry's secret value lives only in the Secrets Manager secret
  `avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify` (`us-east-1`, owned by `cdk-platform-infra`)
  and its `eu-west-1` replica. The web ACL takes it through a `secretsmanager` dynamic reference; the
  authorizers read the replica at runtime, by the name published at
  `/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-secret-name`, and never copy it elsewhere.
- Every route under the session authorizer answers `Cache-Control: private, no-store`. Only anonymous
  reads may be cacheable, and an app that caches without cookies in the key serves no session route.
- The APIs stay **HTTP APIs**; a move to REST is a new decision, justified only by a requirement that HTTP
  APIs cannot meet (such as a WAF association).
- The public entry `api.<zone>` — CloudFront + WAF, public HTTP API with no default endpoint, one
  authorizer checking `x-origin-verify` and then the Bearer JWT — serves **only** the mobile app and is
  not built before it. No cookie-based route exists on the public API.
- A business Lambda receives the user context from its authorizer and never parses a cookie, a session, a
  JWT or the origin header itself.
- New backend capabilities are Lambdas in the backend-services repositories that register their own
  routes; neither entry repository grows a route on a service's behalf.

## Open items before acceptance

Settled and removed from this list:

- **On 2026-09-24.** The web-entry repository is `cdk-bff-subscriptions`, and backend services register their own
  routes (model B).
- **On 2026-09-29.**
  - There is no `web-api.<zone>` distribution.
  - The landing reads through its own Amplify proxy.
  - The public entry is for the mobile app only.
  - The web API has an origin authorizer and a session authorizer.
  - The origin header is validated by authorizers, not by a WAF. This was open item 7 of the first
    version.
  - Whether CloudFront's flat-rate plans admit API Gateway origins: yes. The Free plan covers one
    distribution with 1 M requests and 5 WAF rules; the Pro plan, 10 M requests and 25 rules
    ([CloudFront flat-rate plans](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/flat-rate-pricing-plan.html)).
    That choice is now only relevant to the mobile entry.
- **On 2026-10-08.** Open item 7, where the web entry's secret value is stored: in Secrets Manager as
  `avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify`, with a replica in `eu-west-1` for the
  authorizers and its name published in SSM (decision point 5). It is a recorded exception to ADR-002.

- **On 2026-10-18.** Open item 2, how a service registers its routes. The web entry publishes its API
  and authorizer ids in SSM, and services create their routes through `WebApiRoute`, which makes the
  authorizer mandatory (decision point 2). Repository granularity stays as [`repos.md`](../repos.md)
  states it: one repository for the domain services (`cdk-modulith-core`), one stack per service
  ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 12, revised 2026-10-18). The name of the twin for the public API (`addTwinRoute()`) is
  confirmed when that API is built.

Still open:

1. The GitHub name of the public-entry repository, due when the mobile app starts.
2. _(Closed on 2026-10-18; see above. The number is kept so the references stay stable.)_
3. The list of anonymous `/v1` routes under the origin authorizer. Plans and pricing are the known ones;
   what the onboarding needs before a session is still to be listed.
4. The mobile sign-in: presumably Cognito directly, with PKCE and a public native client, and no
   `lambda-auth`. It is decided with the mobile app, in ADR-003's successor or a new ADR.
   _Partly answered on 2026-11-18 by
   [ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6j:_ the public
   API's authorizer creates a mobile-first person's identity in-process with the shared `auth`
   library, and never invokes the web's `auth` function.
5. **The Amplify reverse-proxy test, run before any other work on the web entry.** It must show that the
   following traverse the `/api/<*>` rewrite of an SSR app, and what source address the API sees:
   - the WAF-inserted `x-amzn-waf-origin-verify`;
   - `Cookie` and `Set-Cookie`;
   - `X-Forwarded-For`.

   See [`risks/amplify-proxy-cookie-passthrough-unverified.md`](../risks/amplify-proxy-cookie-passthrough-unverified.md).
   **Done:** the owner confirmed on 2026-11-17 that the echo test was run and passed; the design stands.
   If the header does not survive, the fallback is Alternative F; if the cookies do not, it is the
   author's web gateway variant on `api.app.<zone>`, with a `__Secure-` cookie and single-origin CORS.

6. Local development without the Amplify proxy.
   - _(Sign-in half closed on 2026-11-22.)_ How a developer signs in from `localhost` is resolved in
     [ADR-003](ADR-003-authenticate-with-cognito-managed-login.md) decision 3: the subscriptions app runs
     with `next dev` on `https://localhost:3001`, so the browser accepts the `__Host-` cookies, and `next
dev` proxies `/api/*` straight to the development `execute-api` URL; only the development client
     registers the `localhost` callback and logout URLs (AVL-44, AVL-25).
   - **Still open: how local calls carry the origin header.** Nothing checks the header today. Once the
     origin authorizer enforces it (AVL-36), the local proxy's calls would be refused unless they carry it,
     as the AVL-44 pull request notes.

## Next Steps

- ~~Run the Amplify proxy test before any other work on the web entry (open item 5).~~ Done: the test passed (confirmed 2026-11-17).
- Register the public-entry repository in [`repos.md`](../repos.md) when the mobile app starts (open
  item 1).
- Define the user context contract shared with ADR-003 and ADR-009.

## References

- [ADR-003](ADR-003-authenticate-with-cognito-managed-login.md) — the web BFF session this API's web entry serves.
- [ADR-009](ADR-009-authorization-with-cedar-policies.md) — what happens with the context once it reaches a Lambda.
- [ADR-010](ADR-010-waf-per-entry.md) — the WAF rules per entry, including the Amplify ACL's header insertion.
- [`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md) — how the repositories share names and values.
- The author's local design note of 2026-09-24 in the `web-subscriptions` repository (git-ignored, not linkable) — the HTTP-versus-REST cost argument, the twin-route model, the proxy test and the fallback variant.
- AWS, [Choose between REST APIs and HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html) — "AWS WAF: REST API Yes, HTTP API No" (checked 2026-09-24).
- AWS, [Resources that you can protect with AWS WAF](https://docs.aws.amazon.com/waf/latest/developerguide/how-aws-waf-works-resources.html) — lists API Gateway REST APIs and Amplify apps; HTTP APIs are absent (checked 2026-09-24).
- AWS, [Control access to HTTP APIs with Lambda authorizers](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-lambda-authorizer.html) — a request missing a declared identity source gets `401` without the authorizer being invoked (checked 2026-09-29).
- AWS, [Inserting custom request headers for non-blocking actions](https://docs.aws.amazon.com/waf/latest/developerguide/customizing-the-incoming-request.html) — the `x-amzn-waf-` prefix and the advice to block inbound headers that mimic it (checked 2026-09-29).
- AWS, [How Amplify integrates with AWS WAF](https://docs.aws.amazon.com/amplify/latest/userguide/amplify-waf-configuration.html) and [Firewall pricing for Amplify applications](https://docs.aws.amazon.com/amplify/latest/userguide/waf-pricing.html) — CloudFront-scope ACLs only, $15 per app per month on top of WAF usage (checked 2026-09-29).
- AWS, [How Amplify applies cache configuration to an app](https://docs.aws.amazon.com/amplify/latest/userguide/cache-configuration-type.html) — reverse-proxy responses use the app's Amplify-Default or Amplify-DefaultNoCookies policy, default TTL `0` (checked 2026-09-29).
- AWS, [CloudFront flat-rate pricing plans](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/flat-rate-pricing-plan.html) — per-tier allowances, API Gateway origins (checked 2026-09-29).
- AWS blog, [Restricting access to HTTP API Gateway with a Lambda authorizer](https://aws.amazon.com/blogs/networking-and-content-delivery/restricting-access-http-api-gateway-lambda-authorizer) — the custom-header check in a Lambda authorizer, `401` missing / `403` wrong (checked 2026-09-24).
