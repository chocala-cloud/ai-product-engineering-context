---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-17
status: needs-review
risk_status: mitigated
severity: high
owner: "@avila-labs-dev/platform"
tags:
  [
    risk,
    amplify,
    reverse-proxy,
    cookies,
    waf,
    origin-verification,
    bff,
    web-subscriptions,
    cdk-bff-subscriptions,
  ]
related_docs:
  [
    risks/README.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-010-waf-per-entry.md,
    infrastructure/frontend-hosting-amplify.md,
    repos/web-subscriptions/patterns/cdk-web-stack.md,
  ]
---

# The Amplify reverse proxy must carry cookies, the client IP and the WAF-inserted origin header — verified by the echo test

> `status` is `needs-review`: AI-drafted from the code and the author's notes on 2026-09-24, and extended on 2026-09-29 with the origin header that ADR-007's revision makes the Amplify WAF insert; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.
>
> Updated on 2026-10-12 from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`) and `cdk-platform-infra` AVL-2 to AVL-4 (`main` at `10afadc`): environment-slug names, the Amplify alpha L2 rebuild without the `/api/*` proxy, the wildcard certificate, the GitHub Free release gates; deployed state read from both accounts that day. AI-drafted; verify before relying on it (ADR-015).
>
> **Mitigated on 2026-11-17:** the owner confirmed on 2026-11-17 that the echo test was run and passed, so the design stands. Since AVL-5 the proxy rule is back in
> `web-subscriptions` behind `webApi.enabled`, on in both environments, and the sign-in runs through it
> ([`flows/sign-in.md`](../flows/sign-in.md)). The run's evidence (date, headers observed) is not attached
> here.

The whole web sign-in design ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md)) and, since 2026-09-29, the protection of the web API ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)) rest on one Amplify Hosting feature used in a way AWS does not document. That feature is a reverse-proxy rewrite rule (`/api/<*>` → `<web API URL>/<*>`, status `200`) on a **server-side-rendered** (`WEB_COMPUTE`) app. It is defined in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` behind the `webApi.enabled` flag (removed by the AVL-4 rebuild of 2026-10-12, back since AVL-5 and on in both environments); `<web API URL>` is the web HTTP API's default `execute-api` URL.

For the backend-for-frontend to work and stay protected, that proxy must:

1. forward the browser's `Cookie` header to the web API;
2. return the `Set-Cookie: __Host-avl-session=<id>` that `lambda-auth` emits, so the browser stores it on `app.<zone>`;
3. pass `X-Forwarded-For`, so the API side knows the user's IP;
4. forward the `x-amzn-waf-origin-verify` header that the Amplify web ACL inserts on the requests it allows ([ADR-010](../decisions/ADR-010-waf-per-entry.md)). The web API's authorizers refuse every request without it.

Amplify documents proxy rewrites for static and SSR apps, but not how headers and cookies behave on the round trip. AWS WAF documents that it inserts its headers into the request it forwards to the protected resource, but not whether Amplify's proxy passes them on to an external URL. The author's notes in the web repository call this "the only point of the design AWS does not document". `risk_status` is the risk's own lifecycle; `status` is the document trust signal (ADR-016).

- **Risk:** With the proxy rule enabled (on in both environments since AVL-5), the proxy of an SSR app may strip or rewrite some of what the design needs:
  - If it drops `Cookie`, `Set-Cookie` or `X-Forwarded-For`, the login callback completes on `lambda-auth`, but the session cookie never lands in the browser, or never comes back on `/api/v1/*` calls.
  - If it drops the WAF-inserted header, every `/api/*` request is refused with `401` by the authorizers.

  Nothing downstream can compensate: the web API has no WAF and no other way to tell Amplify's traffic from a direct caller's.

- **Impact:** No web user can sign in, or a user signs in and is immediately signed out; or no web API call succeeds at all. Each fallback ripples into other decisions:
  - The cookie fallback changes the cookie model and the hostname layout. That touches `cdk-bff-subscriptions`'s Cognito callback URLs, the `__Host-` cookie prefix that the code's `buildCookieName()` already produces, and the same-origin assumption that lets the browser call `/api/*` without CORS.
  - The header fallback moves the proxy into Next.js route handlers (ADR-007, Alternative F).
- **Mitigation / owner:** Run the author's echo test **before** enabling the flag anywhere, and run it **with the Amplify web ACL associated and its header insertion configured**:
  1. Point a temporary `/api/<*>` rule of `chocala-web-subscriptions-development` at a Lambda function URL that echoes its request headers.
  2. Call `https://app.dev.chocala.cloud/api/test` from a browser with a test cookie.
  3. Confirm that the echo receives `Cookie` and `x-amzn-waf-origin-verify`, that `X-Forwarded-For` carries the client IP, and that a `Set-Cookie` it returns is stored by the browser on `app.dev.chocala.cloud`.

  If it passes, keep the design and close this risk. **Done:** the owner confirmed on 2026-11-17 that the echo test was run and passed; the risk is closed. If the cookies fail, apply the recorded fallback, "variant A′": a web gateway on `api.app.<zone>`, a `__Secure-` cookie with `Domain=app.<zone>` instead of `__Host-`, and CORS restricted to the single origin. If only the header fails, apply ADR-007's Alternative F: Next.js route handlers adding the header read from SSM. Either way, revise ADR-003 and ADR-007 accordingly. Owner: `@avila-labs-dev/platform` (placeholder), together with whoever brings up `cdk-bff-subscriptions`. Topology and the flag are described in [`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md); the CDK mechanism in [`repos/web-subscriptions/patterns/cdk-web-stack.md`](../repos/web-subscriptions/patterns/cdk-web-stack.md).
