---
type: reference
scope: system-wide
section_path: arc42/§3-context
last_updated: 2026-12-01
status: needs-review
tags:
  [
    architecture,
    c4-context,
    system-context,
    actors,
    aws,
    github,
    serverless,
    bff,
    current-vs-target,
  ]
related_docs:
  [
    architecture/README.md,
    architecture/system-landscape.md,
    architecture/api-request-path.md,
    repos.md,
    integrations/amazon-cognito.md,
    infrastructure/aws-accounts-and-environments.md,
    infrastructure/ci-cd-github-actions.md,
    infrastructure/dns-hosted-zones.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    methodology/ADR-023-system-architecture-overview.md,
  ]
---

# System View: Context — the avila-labs subscriptions platform and its surroundings

> `status` is `needs-review`: AI-drafted from the code and the agreed target views on 2026-09-24, updated 2026-09-27; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.
>
> Updated on 2026-10-12 from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`) and `cdk-platform-infra` AVL-2 to AVL-4 (`main` at `10afadc`): environment-slug names, the Amplify alpha L2 rebuild without the `/api/*` proxy, the wildcard certificate, the GitHub Free release gates; deployed state read from both accounts that day. AI-drafted; verify before relying on it (ADR-015).
>
> Updated on 2026-12-01 (AVL-49) from the release workflows of the three CDK repositories (AVL-24, AVL-27): the engineer no longer deploys the platform stacks from a workstation, only the destructive changes the workflows refuse. AI-drafted; verify before relying on it (ADR-015).

## Summary

This is the C4 **Context** view (arc42 §3): the avila-labs subscriptions platform drawn as a single box, the people who use it, and the external systems it depends on. It exists to fix the boundary — what is _ours_ (the platform), what we consume as a managed service (AWS), and what we merely connect to (GitHub, Figma) — before any container-level detail in [`system-landscape.md`](system-landscape.md).

**As-of scope.** Two states are shown and told apart throughout. **Current** is what exists as code and is deployed on 2026-10-12 (verified from both AWS accounts): in `web-subscriptions` (HEAD `feab636`), two Next.js frontends and their Amplify Hosting infrastructure on their custom domains — already shaped for the target, with a flagged WAF association and no Cognito resource of its own (the `/api/*` proxy to the web API returned with AVL-5); in `cdk-platform-infra` (`main` `10afadc`), the Route 53 hosted zones imported with the dev delegation, the ACM wildcard certificates and the web entry's origin secret in `us-east-1` (the Amplify web ACL in code, switched off), and the Cognito User Pool with managed login at `auth.<zone>`. **Target** is the architecture the team fixed in its definitive views on 2026-09-24: the web as a **backend-for-frontend** whose browser holds only a session cookie, and a serverless API with **two entries** — a web entry reached only through the frontends' `/api/*` proxy, whose origin header the Amplify WAF inserts, and a CloudFront + WAF public entry reserved for the future mobile app — each an API Gateway HTTP API, with Lambda, DynamoDB and Cedar behind them; plus the platform's User Pool, certificates and WAF rule sets. The target has no code and its decisions are `proposed`; nothing in it may be read as implemented.

## Components

The actors and external systems around the platform, at Context altitude. Containers (the frontends, the API entries, the data stores) belong to [`system-landscape.md`](system-landscape.md); per-repository detail belongs to `repos/<repo>/CONTEXT.md`.

| Component                                            | Responsibility                                                                                                                                                                                                                                                                                             | Repo / where it lives                                                                                                                                                                                                                                                                                                                                                                             |
| ---------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Visitor** (person)                                 | Reads the public site and decides to sign up.                                                                                                                                                                                                                                                              | —                                                                                                                                                                                                                                                                                                                                                                                                 |
| **Subscriber, on the web** (person)                  | Signs in through the browser and manages a subscription in the authenticated area. Holds a session cookie, never a token.                                                                                                                                                                                  | —                                                                                                                                                                                                                                                                                                                                                                                                 |
| **Engineer / operator** (person)                     | Changes code, reviews pull requests, releases production by pushing a `v*` tag in each repository, deploys from a workstation only the destructive changes the workflows refuse, operates the AWS accounts through SSO.                                                                                    | —                                                                                                                                                                                                                                                                                                                                                                                                 |
| **avila-labs subscriptions platform** (the system)   | Today: a public landing site and an authenticated subscriptions area on `chocala.cloud` / `dev.chocala.cloud`, and the DNS that resolves them. Target: additionally the two API entries, the BFF login completed server-side, a session store and a Cedar-based authorisation model over the business API. | Frontends and their infrastructure: `web-subscriptions`. Shared platform base: `cdk-platform-infra` — the hosted zones and delegation, the certificates, the Cognito User Pool and the Amplify WAF rule set (in code, switched off) ([`repos.md`](../repos.md)). Web API entry: `cdk-bff-subscriptions` — registered, empty today. Public-entry and backend-services repositories: not yet named. |
| **GitHub** (external)                                | Source of truth for code; runs CI/CD (GitHub Actions); hosts the Amplify GitHub App that lets Amplify Hosting read the repository and build on push; on GitHub Free it has no rulesets, so write access and the `production` environment's deployment policy are the release gate.                         | Organisation `chocala-cloud`. Workflows: [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md).                                                                                                                                                                                                                                                                   |
| **AWS — dev and prod accounts** (external, managed)  | Runs the platform. Current: Route 53, Amplify Hosting, SSM Parameter Store, Secrets Manager, ACM, Cognito, SES (domain identity), WAF association and web ACL (both switched off). Target, platform base: the WAF switched on. Target, API side: CloudFront, API Gateway, Lambda, DynamoDB.                | Two accounts, region `eu-west-1`: [`infrastructure/aws-accounts-and-environments.md`](../infrastructure/aws-accounts-and-environments.md); DNS: [`infrastructure/dns-hosted-zones.md`](../infrastructure/dns-hosted-zones.md).                                                                                                                                                                    |
| **Amazon Cognito managed login** (external, managed) | The identity provider: renders sign-in/sign-up, issues OAuth 2.0 / OIDC tokens. Called out separately because the browser is redirected to it directly at `auth.<zone>`.                                                                                                                                   | User Pool and `auth.*` domain: `cdk-platform-infra` (deployed 2026-10-12). Web client: `cdk-bff-subscriptions` (confidential; target — the web repository owns no Cognito resource). Detail: [`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md).                                                                                                                               |
| **Figma / Tokens Studio** (external, offline)        | Source of the design tokens that become the UI theme. Consumed through a manual export of Tokens Studio JSON committed to the repository; there is no runtime dependency on Figma.                                                                                                                         | Pipeline: `repos/web-subscriptions/patterns/design-tokens-pipeline.md`.                                                                                                                                                                                                                                                                                                                           |

## How They Communicate

Every connection, who initiates it and over what, at the business level. Contracts are referenced, never copied ([ADR-013](../methodology/ADR-013-content-origin.md)); the authoritative per-repository map is [`repos.md`](../repos.md).

- **Visitor → platform (landing), HTTPS.** The public site is served by Amplify Hosting at the zone apex (`chocala.cloud` in prod, `dev.chocala.cloud` in dev), resolved by the platform's Route 53 zones; dev additionally sits behind Amplify basic auth. The sign-up call to action links to the subscriptions app (`NEXT_PUBLIC_SUBSCRIPTIONS_URL`, wired by the CDK stack in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`). In the target the landing site also reads anonymous data (plans) from the web API, through its own `/api/*` proxy; which routes are anonymous is open ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)).
- **Subscriber → platform (subscriptions area), HTTPS with a session cookie.** The authenticated area is served by Amplify Hosting at `app.<zone>`. Sign-in is **not** rendered by the platform: with no session, the app sends the browser to `/api/auth/login` on its own origin and, from there, to Cognito managed login. In the target every `/api/*` call the browser makes is same-origin — the frontend proxies it to the web API entry — so the browser holds `__Host-avl-session` and nothing else.
- **Subscriber's browser ↔ Cognito managed login, HTTPS (OAuth 2.0 Authorization Code + PKCE).** Cognito renders the screens at `auth.<zone>` and redirects back to `app.<zone>/api/auth/callback` with an authorisation code. In the target the callback is proxied to `lambda-auth`, which exchanges the code with the web's confidential client and keeps the tokens server-side ([`system-landscape.md`](system-landscape.md), _Signing in on the web_). The code implements none of this yet.
- **Engineer → GitHub, HTTPS.** Pull requests, merges to `main` and `vX.Y.Z` tags all happen in GitHub; the tag is the production release decision (no approval step, and no ruleset on GitHub Free — anyone with write access can create one).
- **GitHub Actions → AWS, HTTPS (OIDC).** `web-subscriptions` workflows assume a per-account deploy role with short-lived credentials — no stored keys — to run `cdk diff`/`cdk deploy` and to start Amplify release jobs in production. `cdk-platform-infra` has no deploy workflow: its stacks are deployed by the engineer over SSO. See [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md).
- **Amplify Hosting ← GitHub, webhook + Git read.** Through the Amplify GitHub App: in dev, every push to `main` triggers a build; in prod, builds are started explicitly by the release workflow.
- **Engineer → AWS, HTTPS (IAM Identity Center SSO).** Human access uses SSO profiles; the dev profile is the default inside the repository, prod always needs an explicit profile ([`infrastructure/aws-accounts-and-environments.md`](../infrastructure/aws-accounts-and-environments.md)).
- **Platform ↔ AWS managed services, in-account.** SSM Parameter Store is written to (Amplify app IDs, URLs; the zone ID and name; the certificate ARN; the Cognito pool ID, ARN, issuer and domain; the origin secret's name and mode) and read at deploy time (behind a flag, the web ACL ARN from platform infra; the dev basic-auth credentials; once the proxy is rebuilt, the web API URL from `cdk-bff-subscriptions`); Route 53 resolves every host from zones created by hand and imported by code; in the target it also holds every secret as a `SecureString` parameter — such as the web client's secret — read at runtime by the owning Lambda. Secrets Manager holds the recorded exceptions: the GitHub token Amplify needs, read by CloudFormation through a dynamic reference, and the web entry's origin secret `avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify` (deployed 2026-10-12), resolved into the Amplify web ACL by CloudFormation once the ACL is switched on, and read at runtime from its `eu-west-1` replica by `cdk-bff-subscriptions`'s authorizers (target). Rule: [`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md).
- **Figma → platform, offline.** Designers export Tokens Studio JSON; engineers commit it and the build turns it into the Chakra UI theme. No network call at build or runtime.

## Diagram

The same picture as the prose. Solid arrows are connections that exist in code today; dashed arrows and dashed boxes are the agreed target with no code behind them yet.

```mermaid
flowchart LR
  visitor(["Visitor"])
  subscriber(["Subscriber (web)"])
  engineer(["Engineer / operator"])

  subgraph platform["avila-labs subscriptions platform"]
    web["Landing + Subscriptions frontends<br/>(web-subscriptions, Amplify Hosting, &lt;zone&gt; · app.&lt;zone&gt;)<br/>BFF: session cookie, /api/* proxy"]
    dns["Route 53 zones<br/>(cdk-platform-infra, imported)"]
    apiweb["Web API entry<br/>(Amplify /api/* proxy → HTTP API execute-api URL → lambda-auth, origin and session authorizers)"]:::target
    apipub["Public API entry, mobile only, deferred<br/>(api.&lt;zone&gt;: CloudFront + WAF → HTTP API → authorizer)"]:::target
    backend["Business Lambdas · Cedar · DynamoDB"]:::target
  end

  github["GitHub<br/>(source, Actions, Amplify GitHub App)"]
  aws["AWS dev + prod accounts<br/>(Route 53, Amplify, SSM, Secrets Manager, ACM, Cognito, SES; WAF in code, off; target: CloudFront, API Gateway, Lambda, DynamoDB)"]
  cognito["Amazon Cognito managed login<br/>(auth.&lt;zone&gt;)"]
  figma["Figma / Tokens Studio<br/>(design tokens, offline)"]

  visitor -->|DNS| dns
  visitor -->|HTTPS| web
  subscriber -->|"HTTPS + session cookie"| web
  subscriber -.->|"login redirect (code + PKCE)"| cognito
  cognito -.->|"redirect to app.&lt;zone&gt;/api/auth/callback"| web
  web -.->|"/api/* proxied"| apiweb
  web -.->|"landing: anonymous /v1/*"| apipub
  apiweb -.-> backend
  apipub -.-> backend
  engineer -->|PRs, tags| github
  engineer -->|"SSO · cdk deploy (platform)"| aws
  github -->|"OIDC → cdk deploy, release jobs"| aws
  github -->|webhook / Git read| web
  figma -.->|manual token export| web
  web --- aws
  dns --- aws
  apiweb -.- aws
  apipub -.- aws
  backend -.- aws

  classDef target stroke-dasharray: 5 5
```

Prose legend: `web` and `dns` are the platform components with code today, both deployed, and the platform base also runs the Cognito User Pool behind managed login; the two API entries and the backend are target. Cognito is drawn outside the platform because both clients are redirected to it directly and it is a managed service, even though the User Pool is provisioned by our own platform infrastructure.

## Current vs Target

- **Current (in code and deployed, verified from both accounts on 2026-09-27):** the two frontends on Amplify Hosting on their custom domains (dev behind basic auth), the SSM parameters they publish and — behind flags — read, the flagged `/api/*` proxy rule to `cdk-bff-subscriptions`, the flagged WAF association (both off), and the GitHub Actions workflows — all in `web-subscriptions`; the Route 53 hosted zones (created by hand, imported), the dev delegation and the DNS parameters in `cdk-platform-infra`. The web owns no Cognito resource. Still to come on the web side: the session middleware.
- **Target — platform base (`cdk-platform-infra`):** the Amplify web ACL switched on (in code, off), the mobile entry's web ACL (the User Pool, its managed-login domain, the wildcard certificates and the origin secret are already deployed), and a stack with the GitHub OIDC deploy roles. The web's WAF flag and every API-side component depend on these.
- **Current since AVL-5 (read from the code on 2026-11-17):** the web entry in `cdk-bff-subscriptions` — the HTTP API · web, `lambda-auth`, the session authorizer without the origin and organization checks, the sessions table and the web's confidential client — and the `identity` and `person` modules of `cdk-modulith-core`; in `web-subscriptions`, the `/api/*` proxy rule (on) and the session middleware. Detail in [`system-landscape.md`](system-landscape.md) and [`flows/sign-in.md`](../flows/sign-in.md).
- **Target — API side (decisions `proposed`; what remains after AVL-5 is listed above):** `cdk-bff-subscriptions` — named `bff-web` until 2026-10-18 — owns the web entry: the HTTP API · web on its `execute-api` URL (no CloudFront, no custom domain), `lambda-auth`, the origin and session authorizers, the sessions table and the web's confidential Cognito client; a public-entry repository not yet named, deferred to the mobile app, owns the `api.<zone>` distribution, the HTTP API · public and its authorizer; the backend services repositories own the business Lambdas (which register their own routes), the Cedar policies evaluated in-process and the data tables. The origin header is inserted by the Amplify WAF (web) or CloudFront (mobile) and validated by the authorizers, never by a WAF. Decisions: [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md) and the ones listed in [`system-landscape.md`](system-landscape.md). New services and integrations are [ADR-017](../methodology/ADR-017-feature-lifecycle.md) high-impact paths: none is implemented before its decision is accepted.
- **Environments:** dev and prod share this context one-for-one; they differ only in the AWS account and DNS zone ([`infrastructure/aws-accounts-and-environments.md`](../infrastructure/aws-accounts-and-environments.md)).

## Related Decisions

- [ADR-001](../decisions/ADR-001-separate-aws-accounts-per-environment.md): dev and prod are separate AWS accounts.
- [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md): web subscribers authenticate through the BFF — Cognito managed login completed by `lambda-auth`, session cookie in the browser.
- [ADR-004](../decisions/ADR-004-host-frontends-on-amplify-hosting.md): the frontends run on Amplify Hosting.
- [ADR-006](../decisions/ADR-006-github-actions-oidc-to-aws.md): GitHub Actions reaches AWS through OIDC.
- [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md): two API entries on HTTP APIs — the web API only through the Amplify proxy, CloudFront + WAF for the mobile app only.
