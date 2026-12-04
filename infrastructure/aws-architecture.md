---
type: infrastructure
scope: system-wide
section_path: arc42/§7-deployment
last_updated: 2026-12-02
status: needs-review
tags:
  [
    infrastructure,
    aws,
    architecture-diagram,
    deployment,
    amplify,
    api-gateway,
    lambda,
    dynamodb,
    cognito,
    eventbridge,
    sqs,
  ]
related_docs:
  [
    infrastructure/README.md,
    infrastructure/serverless-backend.md,
    infrastructure/aws-accounts-and-environments.md,
    infrastructure/frontend-hosting-amplify.md,
    infrastructure/dns-hosted-zones.md,
    architecture/system-landscape.md,
    flows/sign-in.md,
    repos/cdk-bff-subscriptions/ARCHITECTURE.md,
    repos/cdk-modulith-core/ARCHITECTURE.md,
    integrations/amazon-cognito.md,
    patterns/communication-across-boundaries.md,
    decisions/ADR-010-waf-per-entry.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    business-decisions/BDR-004-mobile-first-kudos-and-chat-channels.md,
    methodology/ADR-023-system-architecture-overview.md,
    methodology/ADR-028-readme-architecture-image-drawio-svg.md,
  ]
---

# Infrastructure: AWS architecture — deployed today and the agreed target

> `status` is `needs-review`: AI-drafted from the merged code of `cdk-platform-infra` (`809bcdd`),
> `cdk-bff-subscriptions` (`e74c30d`), `cdk-modulith-core` (`eced951`) and `web-subscriptions`
> (`a591e7a`) on 2026-11-17; the current state updated from `cdk-bff-subscriptions` `de954ad` and
> `cdk-modulith-core` `bc81d90` on 2026-11-20 (AVL-10 to AVL-16, AVL-19 to AVL-21, AVL-32); the
> accounts were not read; and from `cdk-bff-subscriptions` `f194fa2`, `cdk-modulith-core` `ff97262` and
> `web-subscriptions` `212641a` on 2026-11-22 (AVL-17, AVL-23, AVL-25, AVL-44, AVL-45), and
> `cdk-platform-infra` `4a7036f` (AVL-26); and on 2026-12-01 for AVL-49 (the release workflows; AVL-47
> and AVL-48 changed no stack). Awaiting a named human's curation (ADR-015).
> Verify every claim below before relying on it.

## Summary

Two pictures of the AWS services the platform runs on, and nothing else: no repositories' internals, no
delivery pipeline, no SSM contracts. The first shows what one environment's account holds today (dev and
prod are identical) and which service calls which at runtime; the second, kept apart, shows the target
the ADRs and BDRs agreed up to 2026-11-17. Use it to see the moving parts at
a glance; the journeys are in [`flows/sign-in.md`](../flows/sign-in.md) and
[`flows/onboarding.md`](../flows/onboarding.md), the stacks and deploy order in
[`infrastructure/serverless-backend.md`](serverless-backend.md), and current versus target in
[`architecture/system-landscape.md`](../architecture/system-landscape.md).

## Current State

What `main` of each repository deploys, read on 2026-11-22; AVL-47 and AVL-48, merged since, changed
no stack. Each repository's release workflows deploy it to both environments; which tag an environment
runs is answered by that repository's release tags, not here
([ADR-018](../methodology/ADR-018-versioning-main-source-of-truth.md)).

### The components

Everything runs in one AWS account per environment, in `eu-west-1`, grouped here by the repository that
deploys it.

- **Edge.** **Route 53** holds the hosted zone (`chocala.cloud` in production, `dev.chocala.cloud` in
  development) and resolves the apex and `app.` to Amplify and `auth.` to Cognito. **Amplify Hosting**
  serves the two Next.js apps with server-side rendering: the landing at the apex and the subscriptions
  app at `app.<zone>` (`web-subscriptions`).
- **Identity.** An **Amazon Cognito User Pool** with its managed-login screens at `auth.<zone>`
  (`cdk-platform-infra`).
- **Web entry** (`cdk-bff-subscriptions`). An **API Gateway HTTP API** reached on its `execute-api` URL;
  two **Lambda** functions — `auth` (`lambda-auth`, one function behind the five `/auth/*` routes since
  AVL-10 and `GET /v1/identities/me` since AVL-17) and the session authorizer; the **DynamoDB** tables `sessions` and `identities` (the identity
  mapping moved here in AVL-16); a **KMS** key that encrypts the refresh tokens; two **Secrets Manager**
  secrets (the Cognito client secret and the login-state secret); **CloudWatch** alarms that publish to
  an **SNS** topic, and a CloudWatch dashboard.
- **Domain** (`cdk-modulith-core`). The `person` module — one **Lambda** HTTP function and the
  **DynamoDB** table `persons` — and a CloudWatch dashboard. The `identity` module and its table left the
  code with AVL-23.
- **Events.** An **EventBridge** custom bus, the platform event bus (`cdk-platform-infra`). Nothing
  publishes on it since AVL-21 removed `person.created`.

### How they connect at runtime

1. The browser resolves the hosts through Route 53 and loads both apps from Amplify Hosting.
2. To sign in, the browser is redirected to Cognito's managed login at `auth.<zone>`.
3. The subscriptions app forwards the browser's `/api/*` calls to the HTTP API through an Amplify rewrite;
   its server-side rendering calls the same API directly.
4. The HTTP API sends `/auth/*` to the `auth` function, which exchanges codes and refreshes tokens at
   Cognito's token endpoint, keeps sessions in `sessions` (refresh tokens encrypted with KMS, secrets
   from Secrets Manager), and finds or creates the identity in its own `identities` table with a
   conditional put, storing the email of the ID token.
5. Every `/v1/*` route runs the session authorizer first. It reads `sessions` and the BFF's `identities`,
   and revalidates with Cognito once an hour, rewriting the identity's email from the new ID token.
6. `GET /v1/identities/me` reaches the `auth` function, which reads the email from the BFF's
   `identities`; nothing calls Cognito's admin API (AVL-17). `POST /v1/people` and `GET /v1/people/me`,
   routes the person module registers itself, reach the person function, which writes `persons` with one
   conditional put or reads it with one consistent read.
7. The API's and the functions' metrics feed the CloudWatch alarms, which publish to the SNS topic, and
   the two dashboards.

### Diagram

The same components and connections as the two lists above. Solid arrows are calls on the request path;
dashed arrows are reads and calls that are secondary to the request: the authorizer step, the hourly
revalidation and the metrics.

```mermaid
flowchart LR
  user(["User · browser"])

  subgraph acct["AWS account of one environment · eu-west-1"]
    r53["Route 53<br/>hosted zone"]:::network
    amplify["Amplify Hosting<br/>landing · subscriptions (SSR)"]:::frontend
    cognito["Cognito User Pool<br/>managed login auth.&lt;zone&gt;"]:::security
    bus["EventBridge<br/>platform event bus (no publisher)"]:::integration

    subgraph bff["cdk-bff-subscriptions"]
      api["API Gateway<br/>HTTP API"]:::integration
      authz["Lambda<br/>session authorizer"]:::compute
      auth["Lambda<br/>auth (lambda-auth)"]:::compute
      sessions[("DynamoDB<br/>sessions")]:::database
      bffids[("DynamoDB<br/>identities")]:::database
      kms["KMS<br/>session key"]:::security
      secrets["Secrets Manager<br/>client and login-state secrets"]:::security
      alarms["CloudWatch alarms<br/>→ SNS topic · dashboard"]:::management
    end

    subgraph modulith["cdk-modulith-core"]
      createp["Lambda<br/>person HTTP function"]:::compute
      persons[("DynamoDB<br/>persons")]:::database
    end
  end

  user -->|DNS| r53
  user -->|HTTPS| amplify
  user -->|sign-in redirect| cognito
  amplify -->|"/api/* and SSR"| api
  api -->|"/auth/*, GET /v1/identities/me"| auth
  api -.->|"authorizes /v1/*"| authz
  api -->|"POST /v1/people, GET /v1/people/me"| createp
  auth -->|token endpoint| cognito
  auth --> sessions
  auth --> kms
  auth --> secrets
  auth -->|"find, create, email"| bffids
  authz --> sessions
  authz -.->|"read, email"| bffids
  authz -.->|hourly refresh| cognito
  createp --> persons
  api -.->|metrics| alarms

  classDef compute fill:#ED7100,stroke:#ED7100,color:#ffffff
  classDef database fill:#C925D1,stroke:#C925D1,color:#ffffff
  classDef integration fill:#E7157B,stroke:#E7157B,color:#ffffff
  classDef network fill:#8C4FFF,stroke:#8C4FFF,color:#ffffff
  classDef security fill:#DD344C,stroke:#DD344C,color:#ffffff
  classDef frontend fill:#DD344C,stroke:#DD344C,color:#ffffff
  classDef management fill:#E7157B,stroke:#E7157B,color:#ffffff
```

The bus is drawn because it exists; nothing publishes on it today.

**Legend.** Colours follow the AWS architecture icon categories: orange is compute (Lambda), magenta is
databases (DynamoDB), pink is application integration and management (API Gateway, EventBridge,
CloudWatch, SNS), purple is networking (Route 53), red is security, identity and front-end (Cognito, KMS,
Secrets Manager, Amplify).

### Deployed but not drawn

Left out on purpose, because they are not on the runtime path or not active:

- **SSM Parameter Store** — the contract between repositories, read at deploy time, never at runtime
  ([`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md)).
- **ACM** — the wildcard certificate in `us-east-1` behind `auth.<zone>`; Amplify uses its own managed
  certificates.
- **SES** — Cognito sends its sign-up and recovery email through SES in both environments since AVL-26,
  from `mail.<zone>` with SPF and DMARC, and `PlatformCloudWatch-<env-slug>` draws the email dashboard;
  development stays in the SES sandbox. It is off the API's request path, so it is not drawn
  ([`risks/cognito-default-email-limit.md`](../risks/cognito-default-email-limit.md)).
- **AWS WAF** — the Amplify web ACL is in code behind a switch that is off, so no ACL exists; its
  origin-verify secret does exist in Secrets Manager
  ([`risks/waf-activation-not-end-to-end.md`](../risks/waf-activation-not-end-to-end.md)).
- **CloudWatch Logs, X-Ray, IAM roles, the GitHub OIDC deploy and diff roles of each repository and the
  CDK bootstrap stacks.**

## Target — agreed in the ADRs and BDRs, not built yet

The AWS picture once the decisions recorded up to 2026-11-17 are implemented (tickets AVL-10 to AVL-41,
tracked as GitHub issues). It is drawn apart from the current state on purpose
([ADR-023](../methodology/ADR-023-system-architecture-overview.md)): nothing in this section exists yet
unless the current-state section above shows it.

### What changes

- **Edge.** The Amplify **AWS WAF** web ACL is switched on once there are real users; it filters by IP and
  rate and inserts the origin header the API checks
  ([ADR-010](../decisions/ADR-010-waf-per-entry.md); tickets AVL-36 to AVL-39).
- **Identity.** Cognito sends its email through **SES** with production access before launch
  ([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6i)
  — built in AVL-26; production applies it on its next tag deploy.
- **Web entry** (`cdk-bff-subscriptions`, ADR-017 decisions 6a, 6b, 6d and 6h). Three stacks:
  `AuthData` (retained: `sessions`, the **`identities`** table moved from the modulith, KMS, Secrets
  Manager), `WebApi` (the HTTP API) and `Auth`. The five `/auth/*` functions become **one `auth`
  function**, which also serves `GET /v1/identities/me` from the identity row. Three authorizers: the
  **session** authorizer (cookie only), the **organization** authorizer (cookie and `X-Org`, reading
  `memberships` and `organizationSlugs`, [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md))
  and the **origin** authorizer for `/auth/*` once the WAF enforces.
- **Domain** (`cdk-modulith-core`, ADR-017 decisions 6c, 6e and 6f). **One HTTP function per module**,
  each registering its own routes on the web API. The `identity` module disappears. Modules and tables:
  `person` (`persons`, with no pipe and no polling); `organizations` (`organizations`, `memberships`,
  `invitations`, `organizationSlugs`); `subscriptions` (`subscriptions`, with the plan's entitlements);
  `billing` (`billing`) ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)); `kudos`
  (ten tables, [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md)).
- **Events** ([`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md)).
  A table's stream feeds an **EventBridge Pipe** to the platform bus (`organization.created`,
  `membership.created`, `subscription.changed`, `billing.*`); a rule delivers each event to an **SQS**
  queue with a dead-letter queue and an idempotent **Lambda consumer** in the module that reacts.
  **Stripe** delivers its events to an EventBridge **partner bus** of the billing module, then rule →
  SQS → consumer, with no public webhook. The kudos module's `update-stats` reads the kudos tables'
  streams directly to precompute rankings.
- **Operations.** Every function traced and every dead-letter queue alarmed, with the SNS topic subscribed.

### How they connect

1. The browser resolves the hosts through Route 53 and reaches Amplify through the WAF; it signs in on
   Cognito's managed login, whose email goes out through SES.
2. Amplify forwards `/api/*` (with the WAF's origin header) to the HTTP API; its server-side rendering
   calls the API directly.
3. The HTTP API sends `/auth/*` and `GET /v1/identities/me` to the `auth` function, which works on
   `sessions` and `identities` and talks to Cognito's token endpoint.
4. Identity and person routes run the session authorizer; organization routes run the organization
   authorizer, which reads the organizations module's `memberships` and `organizationSlugs`.
5. Each module's routes reach that module's HTTP function, which writes its own tables.
6. Table streams go through Pipes to the platform bus; rules deliver to the consumers' queues; Stripe's
   events reach the billing consumer through its partner bus.

### Diagram

The same components and connections as the two lists above. Solid arrows are calls on the request path;
dashed arrows are the authorizer steps, the WAF's protection and the organization authorizer's reads.

```mermaid
flowchart LR
  user(["User · browser"])
  stripe(["Stripe"])

  subgraph acct["AWS account of one environment · eu-west-1 · target"]
    r53["Route 53<br/>hosted zone"]:::network
    waf["AWS WAF<br/>web ACL"]:::security
    amplify["Amplify Hosting<br/>landing · subscriptions (SSR)"]:::frontend
    cognito["Cognito User Pool<br/>managed login"]:::security
    ses["SES<br/>Cognito email"]:::security
    bus["EventBridge<br/>platform bus"]:::integration

    subgraph bff["cdk-bff-subscriptions · AuthData · WebApi · Auth"]
      api["API Gateway<br/>HTTP API (web)"]:::integration
      origin["Lambda<br/>origin authorizer"]:::compute
      sauthz["Lambda<br/>session authorizer"]:::compute
      oauthz["Lambda<br/>organization authorizer"]:::compute
      auth["Lambda<br/>auth"]:::compute
      sessions[("DynamoDB<br/>sessions")]:::database
      identities[("DynamoDB<br/>identities")]:::database
      kms["KMS<br/>session key"]:::security
      secrets["Secrets Manager<br/>client and login-state secrets"]:::security
    end

    subgraph modulith["cdk-modulith-core · one HTTP function per module"]
      personfn["Lambda<br/>person"]:::compute
      persons[("DynamoDB<br/>persons")]:::database
      orgfn["Lambda<br/>organizations"]:::compute
      orgdb[("DynamoDB ×4<br/>organizations · memberships<br/>invitations · organizationSlugs")]:::database
      subfn["Lambda<br/>subscriptions"]:::compute
      subdb[("DynamoDB<br/>subscriptions")]:::database
      billfn["Lambda<br/>billing"]:::compute
      billdb[("DynamoDB<br/>billing")]:::database
      kudofn["Lambda<br/>kudos"]:::compute
      kudodb[("DynamoDB ×10<br/>kudos tables")]:::database
      stats["Lambda<br/>update-stats"]:::compute
      pipes["EventBridge Pipes<br/>from the table streams"]:::integration
      queues["SQS + DLQ<br/>one per consumer"]:::integration
      consumers["Lambda consumers<br/>idempotent"]:::compute
      partner["EventBridge<br/>partner bus (Stripe)"]:::integration
    end
  end

  user -->|DNS| r53
  user -->|HTTPS| amplify
  user -->|sign-in redirect| cognito
  waf -.->|protects| amplify
  cognito -->|email| ses
  amplify -->|"/api/* + origin header, SSR"| api
  api -.->|"/auth/*"| origin
  api -.->|"identity and person routes"| sauthz
  api -.->|"organization routes"| oauthz
  api -->|"/auth/*, GET /v1/identities/me"| auth
  auth --> sessions
  auth --> identities
  auth --> kms
  auth --> secrets
  auth -->|token endpoint| cognito
  sauthz --> sessions
  sauthz --> identities
  oauthz -.->|read| orgdb
  api -->|"routes of each module"| personfn
  api --> orgfn
  api --> subfn
  api --> billfn
  api --> kudofn
  personfn --> persons
  orgfn --> orgdb
  subfn --> subdb
  billfn --> billdb
  kudofn --> kudodb
  kudodb -->|streams| stats
  orgdb -->|stream| pipes
  subdb -->|stream| pipes
  billdb -->|stream| pipes
  pipes --> bus
  bus -->|rules| queues
  stripe --> partner
  partner -->|rule| queues
  queues --> consumers

  classDef compute fill:#ED7100,stroke:#ED7100,color:#ffffff
  classDef database fill:#C925D1,stroke:#C925D1,color:#ffffff
  classDef integration fill:#E7157B,stroke:#E7157B,color:#ffffff
  classDef network fill:#8C4FFF,stroke:#8C4FFF,color:#ffffff
  classDef security fill:#DD344C,stroke:#DD344C,color:#ffffff
  classDef frontend fill:#DD344C,stroke:#DD344C,color:#ffffff
```

### Later, and not drawn

- **The mobile app's entry** — CloudFront + WAF at `api.<zone>`, a public HTTP API whose routes reach the
  same module functions, and a Lambda authorizer for Bearer tokens that builds the same user context —
  is built with the mobile app ([BDR-004](../business-decisions/BDR-004-mobile-first-kudos-and-chat-channels.md),
  [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)).
- **AppSync Events** for real-time updates per organization arrives with the first real-time screen, in an
  ADR of its own (ADR-017 decision 7).
- **Step Functions and EventBridge Scheduler** arrive with the first long-running process or timer
  (ADR-017 decision 5).
- **Slack and Teams** are channels for giving a kudo (BDR-004); their AWS components are not designed yet.

## Configuration

The components are defined in the stacks of each repository, referenced rather than copied:
`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_auth_stack.py` and
`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_bus_stack.py`;
`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_stack.py` and
`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_data_stack.py`;
`${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/person_data_stack.py` and
`${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/person_stack.py`;
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`.

## Constraints

- **The current state follows the code; the target follows the decisions.** When a component ships, move
  it from the target to the current state in the same change; when a decision changes, redraw the target.
- **Current and target never share a diagram** ([ADR-023](../methodology/ADR-023-system-architecture-overview.md)).
- **The root README draws the current state as an image.**
  [`.github/readme/aws-architecture-deployed.drawio.svg`](../.github/readme/aws-architecture-deployed.drawio.svg)
  shows the same components and calls, and adds the repository and CloudFormation stack that deploys
  each one, the resources listed above as deployed but not drawn (ACM, SES, the origin-verify secret),
  the API stage, the Cognito app client and the dashboards.
  The current-state diagram above stays canonical; when it changes, the image changes in the same pull
  request ([ADR-028](../methodology/ADR-028-readme-architecture-image-drawio-svg.md)).
- **Only AWS services and the runtime calls between them.** The system-level views with repositories and
  decisions are in [`architecture/system-landscape.md`](../architecture/system-landscape.md); stack names,
  artifacts and deploy order in [`infrastructure/serverless-backend.md`](serverless-backend.md).

## Related Decisions

- [ADR-001](../decisions/ADR-001-separate-aws-accounts-per-environment.md): one AWS account per
  environment.
- [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md): the BFF login with Cognito
  managed login.
- [ADR-004](../decisions/ADR-004-host-frontends-on-amplify-hosting.md): frontends on Amplify Hosting.
- [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md): the web API on an HTTP API
  behind the Amplify proxy.
- [ADR-010](../decisions/ADR-010-waf-per-entry.md): the WAF rules of each entry.
- [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md): organizations resolved by the
  authorizers.
- [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md): subscriptions and billing, with
  Stripe through EventBridge.
- [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md): the kudos module and its tables.
- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md): function
  granularity and communication across boundaries.
- [BDR-004](../business-decisions/BDR-004-mobile-first-kudos-and-chat-channels.md): web first, mobile and
  chat channels later.
