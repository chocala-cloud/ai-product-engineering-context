---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-09-24
status: needs-review
risk_status: open
severity: high
owner: "@avila-labs-dev/platform"
tags:
  [
    risk,
    amplify,
    reverse-proxy,
    cookies,
    bff,
    web-subscriptions,
    bff-subscriptions,
  ]
related_docs:
  [
    risks/README.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    infrastructure/frontend-hosting-amplify.md,
    repos/web-subscriptions/patterns/cdk-web-stack.md,
  ]
---

# The Amplify reverse proxy must carry cookies and the client IP, and nobody has proven it does

> `status` is `needs-review`: AI-drafted from the code and the author's notes on 2026-09-24; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.

The whole web sign-in design ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md)) rests on one Amplify Hosting feature used in a way AWS does not document: a reverse-proxy rewrite rule (`/api/<*>` → `<web API URL>/<*>`, status `200`) on a **server-side-rendered** (`WEB_COMPUTE`) app, defined in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` behind the `webApi.enabled` flag. For the backend-for-frontend to work, that proxy must (1) forward the browser's `Cookie` header to `web-api.<zone>`, (2) return the `Set-Cookie: __Host-avl-session=<id>` that `lambda-auth` emits so the browser stores it on `app.<zone>`, and (3) pass `X-Forwarded-For` so the API side knows the user's IP. Amplify documents proxy rewrites for static and SSR apps, but not header and cookie behaviour on the round trip; the author's notes in the web repository call it "the only point of the design AWS does not document". `risk_status` is the risk's own lifecycle; `status` is the document trust signal (ADR-016).

- **Risk:** Once `webApi.enabled` is switched on, the proxy strips or rewrites `Cookie`, `Set-Cookie` or `X-Forwarded-For` on an SSR app, so the login callback completes on `lambda-auth` but the session cookie never lands in the browser (or never comes back on `/api/v1/*` calls), and every `/api/*` request reaches the web entry as anonymous — while the WAF at the web entry, which is designed to ignore IPs because it only sees Amplify's, cannot compensate ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)).
- **Impact:** No web user can sign in, or signs in and is immediately signed out; the fallback changes the cookie model and the hostname layout, which ripples into `bff-subscriptions`' Cognito callback URLs, the `__Host-` cookie prefix that the code's `buildCookieName()` already produces, and the same-origin assumption that lets the browser call `/api/*` without CORS.
- **Mitigation / owner:** Run the author's echo test **before** enabling the flag anywhere: point a temporary `/api/<*>` rule of `subscriptions-dev` at a Lambda function URL that echoes its request headers, call `https://app.dev.chocala.cloud/api/test` from a browser with a test cookie, and confirm that the echo receives `Cookie`, that a `Set-Cookie` it returns is stored by the browser on `app.dev.chocala.cloud`, and that `X-Forwarded-For` carries the client IP. If it passes, keep the design and close this risk. If it fails, apply the recorded fallback — "variant A′": a web gateway on `api.app.<zone>`, a `__Secure-` cookie with `Domain=app.<zone>` instead of `__Host-`, and CORS restricted to the single origin — and revise ADR-003 and ADR-007 accordingly. Owner: `@avila-labs-dev/platform` (placeholder), together with whoever brings up `bff-subscriptions`. Topology and the flag are described in [`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md); the CDK mechanism in [`repos/web-subscriptions/patterns/cdk-web-stack.md`](../repos/web-subscriptions/patterns/cdk-web-stack.md).
