---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-10-18
status: needs-review
risk_status: mitigated
severity: medium
owner: "@avila-labs-dev/platform"
tags: [risk, cognito, oauth2, pkce, security, authentication, bff]
related_docs:
  [
    risks/README.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    integrations/amazon-cognito.md,
  ]
---

# The Cognito app client is public (PKCE only, no client secret)

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24 and updated the same day after the
> author fixed the target architecture and the web repository applied it; awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.

The first design of `web-subscriptions` created a **public** Cognito app client for the web — `generateSecret` off, Authorization Code grant only, the code exchange protected by PKCE alone — as a deliberate trade-off: a confidential client needs a secret, and AWS advises against placing secrets in Amplify environment variables. The risk is **mitigated**. [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md) moves the web's client to `cdk-bff-subscriptions` as a **confidential** client whose secret lives in an SSM `SecureString` parameter and is used only by `lambda-auth`, with the tokens kept server-side in DynamoDB and the browser holding an opaque session cookie; and the web repository has already applied its half: its only commit (`2b9c892`, 2026-09-24, clean tree) contains no public-client construct, and `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts` asserts the template contains no `AWS::Cognito::UserPoolClient` and no `COGNITO_` string. Nothing was ever deployed, so no public client has existed in AWS.

- **Risk:** Had the public client shipped, the token endpoint would authenticate the exchange only through the PKCE `code_verifier`. PKCE defends against an intercepted authorization code; it does not give the backend a credential of its own, so any party able to complete the redirect flow for that `client_id` and reach the callback could obtain tokens for a user who signs in.
- **Impact:** Weaker-than-possible client authentication on the login flow of the authenticated area. With no client in the web stack and nothing deployed there is no exposure today; the residual risk is that `cdk-bff-subscriptions` recreates the client as public.
- **Mitigation / owner:** Create the web client in `cdk-bff-subscriptions` with `generateSecret` on and its secret in the Secrets Manager secret `avila-labs/<env-slug>/cdk-bff-subscriptions/cognito/client-secret` (ADR-003, decision 4). Close this risk when that client exists in a synthesised template. Owner: the platform custodian, reviewed together with [`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md).
