---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-11-20
status: proposed
authors: []
tags: [bff, view-composition, nextjs, serverless, api, read-models, lambda]
related_docs:
  [
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-010-waf-per-entry.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    repos/web-subscriptions/CONTEXT.md,
    architecture/system-landscape.md,
  ]
---

# ADR-016: The Next.js server is the web's view BFF; domain Lambdas serve client-agnostic resources and API Gateway routes straight to them

**Status:** Proposed
**Date:** 2026-11-06
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-11-06 from the author's decision of that day, taken while discussing how a
> backend-for-frontend in front of a modular core maps onto this serverless platform. A named human must
> own this record — verify every claim and fill **Authors** — before it is accepted (ADR-015). Nothing it
> decides is in code yet.

## Overview

The web's backend-for-frontend has two halves in two places. The **view half** — what a screen needs,
composed and shaped, and every presentation rule — lives in the **Next.js server** of the
`web-subscriptions` apps. The **token half** — sign-in, the session and the authorizers — stays in
`cdk-bff-subscriptions` ([ADR-003](ADR-003-authenticate-with-cognito-managed-login.md)). The domain
services' Lambdas hold business only: each serves one use case and returns a resource that does not depend
on the client, and API Gateway routes to them directly, with no BFF Lambda in between. When a screen needs
data from several services, the Next.js server composes it or a read model serves it; a domain Lambda never
calls other Lambdas to build a screen.

## Motivation / Context

On a server, the usual split is a BFF in front of a modular core: the BFF holds view logic, the core holds
business, and a BFF route that only forwards a call costs almost nothing. The author asked on 2026-11-06
how that split maps onto this platform, where four facts change it:

- **`cdk-bff-subscriptions` is a BFF in the OAuth sense** (RFC 10017 §6.1): it keeps tokens out of the
  browser with `lambda-auth`, the `sessions` table and the authorizers. It holds no view logic and routes
  nothing in code: API Gateway routes, and each domain service creates its own `/v1/*` routes on the web
  API ([ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) decision 2).
- **The same use-case Lambda serves two clients.** It gets a twin route on the public API for the mobile
  app (ADR-007), so whatever it returns, both clients see.
- **Every layer is billed per request.** A BFF Lambda that only forwards adds an invocation, its latency and
  its cold starts to every call, and gives nothing back.
- **The web already runs a server.** The subscriptions app is rendered server-side on Amplify Hosting
  ([ADR-004](ADR-004-host-frontends-on-amplify-hosting.md)); that server is paid for whether it composes
  or not.

There is precedent: `GET /auth/session` returns what the session holds and the web derives the onboarding
step from it ([ADR-013](ADR-013-onboarding-user-driven-free-tier.md)) — facts from the API, view logic in
the web.

## Decision

1. **The Next.js server is the web's view BFF.** Composing a screen, shaping and formatting its data and
   every presentation rule live in the server side of the `web-subscriptions` apps (Server Components and
   other server-only code). It holds no business rule and no token: when it calls the web API it carries
   the subscriber's session cookie, which the session authorizer resolves as it does any browser call
   ([ADR-003](ADR-003-authenticate-with-cognito-managed-login.md)). ADR-003's rule stands: Next.js has no
   routes under `/api`, which belongs to the Amplify proxy.
2. **Domain Lambdas serve resources, not screens.** Each use-case Lambda
   ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 12) returns a representation of its
   own resource that does not depend on the client. Its handler is the inbound adapter: it maps the API
   Gateway event and the user context to a command, and the result to that representation. No route is
   shaped after one screen of one client.
3. **API Gateway routes straight to the domain Lambdas.** No Lambda exists only to forward a request; a
   screen that needs one service calls that service's route.
4. **Composition across services, in this order of preference:**
   1. the Next.js server calls the routes it needs, in parallel, and composes;
   2. a **read model** — a projection maintained from the owners' events or table streams — when a screen
      is read often or its composition is heavy, as kudos already precomputes its rankings
      ([ADR-015](ADR-015-kudos-service-and-tables.md)); who owns each read model is decided with it;
   3. a **composition Lambda**, only through an ADR of its own that names the screen needing it and where it
      lives.

   A domain Lambda never invokes other domain Lambdas to compose a response.

5. **The token half stays in `cdk-bff-subscriptions`.** ADR-003's Alternative D records why the sign-in is
   not moved into the Next.js server along with the view half.
6. **The mobile app's view layer is decided when the mobile app starts.** AppSync (GraphQL) and
   composition at the public entry are the candidates; nothing is built for it before then.

## Alternatives Considered

### Alternative A: View logic in the domain Lambdas (screen-shaped routes)

- **Description:** Each route returns exactly what one web screen needs.
- **Pros:** One call per screen, no composition layer.
- **Cons:** It couples the domain to the web's screens, and the mobile app's twin route inherits them. A
  screen change becomes a change and a deployment of a domain service, and a screen that crosses services
  pushes services to call each other.
- **Rejected because:** The same Lambdas serve two clients (ADR-007), and services stay independent of each
  other (ADR-012 decision 12).

### Alternative B: A BFF Lambda in front of every route (the server-world BFF ported to Lambda)

- **Description:** `cdk-bff-subscriptions`, or a new repository, holds one Lambda per web route that calls
  the domain services and shapes the response.
- **Pros:** The familiar split, with one place for the web's view logic outside the frontend.
- **Cons:** Every call pays two invocations, two possible cold starts and the time the BFF Lambda spends
  waiting; the routes that only forward add cost for nothing; the Next.js server already exists for this.
- **Rejected because:** A serverless layer is billed per request, so it exists only where it composes —
  which decision 4.3 leaves open, one screen at a time.

### Alternative C: AppSync (GraphQL) as the web's BFF

- **Description:** One GraphQL API as the web's entry, its resolvers reaching the services' tables or
  Lambdas.
- **Pros:** Each screen asks for exactly its data; simple reads resolve against DynamoDB without a Lambda;
  caching and real-time subscriptions are built in; it suits several clients with different needs.
- **Cons:** A second API style beside the HTTP APIs of ADR-007; the cookie session needs a Lambda
  authorizer on AppSync; a learning curve; for the web alone, the Next.js server already covers it.
- **Rejected because:** For the web it adds a layer the Next.js server already provides. It remains the
  leading candidate for the mobile app (decision 6).

## Risk Assessment — ITsec

N/A — the decision moves no credential. The Next.js server handles only the session cookie it already
receives, never a token (ADR-003); how it reaches the API is open item 1.

## Consequences

### Positive

- The domain services stay client-agnostic, and the mobile app reuses them unchanged.
- No request pays for a layer that only forwards it.
- A view change ships with the web, without redeploying a domain service.

### Negative

- Server-side composition depends on the Next.js server reaching the API, which is not settled for the
  origin header's `enforce` mode (open item 1).
- A screen composed in Next.js pays one API call per service, each through an authorizer (whose result is
  cached).
- Read models add projections to maintain, and the screens they serve are eventually consistent.

### Constraints Introduced

- The web's view logic and screen composition live in the Next.js server of `web-subscriptions`; domain
  Lambdas hold none.
- A domain Lambda returns its own resource, independent of the client; no route is shaped after one
  client's screen.
- API Gateway routes straight to the domain Lambdas; no Lambda exists only to forward a request.
- A domain Lambda never invokes another domain Lambda to compose a response; a screen that crosses services
  is composed by the Next.js server or served by a read model.
- A composition Lambda requires an ADR of its own.
- The Next.js server holds no token; it reaches the API with the subscriber's session cookie.

## Open items before acceptance

1. **How the Next.js server reaches the web API.** The subscriptions app exposes `WEB_API_URL` to server
   code (`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/config/env.ts`, optional), but a
   server-side call to the `execute-api` URL does not cross the Amplify WAF, so it lacks the origin header
   the authorizers require once the mode is `enforce` ([ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md),
   [ADR-010](ADR-010-waf-per-entry.md)). The options: send server-side calls through the app's own public
   `/api/*`, crossing the WAF and the proxy again; or add the header from the secret at runtime, the
   fallback variant of ADR-007's Alternative F.
2. **Who owns a read model** — the service whose data dominates it, or a projection of its own — decided
   with the first one.
3. **The mobile app's view layer** (decision 6).

## References

- [ADR-003](ADR-003-authenticate-with-cognito-managed-login.md) — the token half of the BFF, and its
  Alternative D (the Next.js server as the complete token handler).
- [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) — services create their own routes (decision
  2), twin routes on the public API, and Alternative F (the Next.js server calling the API itself).
- [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 12 — independent services, with one
  function per module surface since [ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md).
- [ADR-013](ADR-013-onboarding-user-driven-free-tier.md) — the web derives the onboarding step from whether
  the person exists and from the memberships (revised 2026-11-20).
- [ADR-015](ADR-015-kudos-service-and-tables.md) — rankings precomputed from table streams, the read-model
  precedent.
- [`repos/web-subscriptions/CONTEXT.md`](../repos/web-subscriptions/CONTEXT.md) — the apps whose server
  side holds the view half.
- Sam Newman, _Backends For Frontends_ (the per-client composition layer); RFC 10017, _OAuth 2.0 for
  Browser-Based Applications_ §6.1 (the BFF as token handler); AWS Lambda developer guide, event-driven
  anti-patterns — _Lambda functions calling Lambda functions_.
