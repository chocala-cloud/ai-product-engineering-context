---
type: infrastructure
scope: system-wide
section_path: arc42/§7-deployment
last_updated: 2026-11-17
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
  ]
---

# Infrastructure: AWS architecture — deployed today and the agreed target

> `status` is `needs-review`: AI-drafted from the merged code of `cdk-platform-infra` (`809bcdd`),
> `cdk-bff-subscriptions` (`e74c30d`), `cdk-modulith-core` (`eced951`) and `web-subscriptions`
> (`a591e7a`) on 2026-11-17; the accounts were not read. Awaiting a named human's curation (ADR-015).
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
  **Lambda** functions — `lambda-auth` as five functions (`login`, `callback`, `session`, `refresh`,
  `logout`) and the session authorizer; a **DynamoDB** table `sessions`; a **KMS** key that encrypts the
  refresh tokens; two **Secrets Manager** secrets (the Cognito client secret and the login-state secret);
  and **CloudWatch** alarms that publish to an **SNS** topic.
- **Domain** (`cdk-modulith-core`). The `identity` module — **Lambda** `get_identity`, `create_identity`
  and `link_person_to_identity`, the **DynamoDB** table `identities` and an **SQS** queue with its
  dead-letter queue — and the `person` module — **Lambda** `create_person`, the **DynamoDB** table
  `persons` with a stream, and an **EventBridge Pipe** with its dead-letter queue.
- **Events.** An **EventBridge** custom bus, the platform event bus (`cdk-platform-infra`).

### How they connect at runtime

1. The browser resolves the hosts through Route 53 and loads both apps from Amplify Hosting.
2. To sign in, the browser is redirected to Cognito's managed login at `auth.<zone>`.
3. The subscriptions app forwards the browser's `/api/*` calls to the HTTP API through an Amplify rewrite;
   its server-side rendering calls the same API directly.
4. The HTTP API sends `/auth/*` to `lambda-auth`, which exchanges codes and refreshes tokens at Cognito's
   token endpoint, keeps sessions in `sessions` (refresh tokens encrypted with KMS, secrets from Secrets
   Manager), reads `identities`, and invokes `create_identity` synchronously on a first login.
5. Every `/v1/*` route runs the session authorizer first. It reads `sessions` and `identities`, and
   revalidates with Cognito once an hour.
6. `GET /v1/identities/me` reaches `get_identity`, which reads `identities` and asks Cognito for the email
   (`AdminGetUser`). `POST /v1/people` reaches `create_person`, which writes `persons`.
7. A new row in `persons` leaves through the table stream; the EventBridge Pipe turns it into
   `person.created` on the platform bus; a rule delivers it to the SQS queue; `link_person_to_identity`
   writes the `personId` into `identities`.
8. The API's and the functions' metrics feed the CloudWatch alarms, which publish to the SNS topic.

### Diagram

The same components and connections as the two lists above. Solid arrows are calls on the request path;
dashed arrows are reads and calls that are secondary to the request: the authorizer step, table reads
across modules, the hourly revalidation, the Cognito lookup and the metrics.

```mermaid
flowchart LR
  user(["User · browser"])

  subgraph acct["AWS account of one environment · eu-west-1"]
    r53["Route 53<br/>hosted zone"]:::network
    amplify["Amplify Hosting<br/>landing · subscriptions (SSR)"]:::frontend
    cognito["Cognito User Pool<br/>managed login auth.&lt;zone&gt;"]:::security
    bus["EventBridge<br/>platform event bus"]:::integration

    subgraph bff["cdk-bff-subscriptions"]
      api["API Gateway<br/>HTTP API"]:::integration
      authz["Lambda<br/>session authorizer"]:::compute
      auth["Lambda × 5<br/>lambda-auth"]:::compute
      sessions[("DynamoDB<br/>sessions")]:::database
      kms["KMS<br/>session key"]:::security
      secrets["Secrets Manager<br/>client and login-state secrets"]:::security
      alarms["CloudWatch alarms<br/>→ SNS topic"]:::management
    end

    subgraph modulith["cdk-modulith-core"]
      getid["Lambda<br/>get_identity"]:::compute
      createid["Lambda<br/>create_identity"]:::compute
      link["Lambda<br/>link_person_to_identity"]:::compute
      identities[("DynamoDB<br/>identities")]:::database
      queue["SQS<br/>person-created + DLQ"]:::integration
      createp["Lambda<br/>create_person"]:::compute
      persons[("DynamoDB<br/>persons + stream")]:::database
      pipe["EventBridge Pipe<br/>+ DLQ"]:::integration
    end
  end

  user -->|DNS| r53
  user -->|HTTPS| amplify
  user -->|sign-in redirect| cognito
  amplify -->|"/api/* and SSR"| api
  api -->|"/auth/*"| auth
  api -.->|"authorizes /v1/*"| authz
  api -->|"GET /v1/identities/me"| getid
  api -->|"POST /v1/people"| createp
  auth -->|token endpoint| cognito
  auth --> sessions
  auth --> kms
  auth --> secrets
  auth -->|"invoke on first login"| createid
  auth -.->|read| identities
  authz --> sessions
  authz -.->|read| identities
  authz -.->|hourly refresh| cognito
  getid --> identities
  getid -.->|AdminGetUser| cognito
  createid --> identities
  createp --> persons
  persons -->|stream| pipe
  pipe -->|person.created| bus
  bus -->|rule| queue
  queue --> link
  link --> identities
  api -.->|metrics| alarms

  classDef compute fill:#ED7100,stroke:#ED7100,color:#ffffff
  classDef database fill:#C925D1,stroke:#C925D1,color:#ffffff
  classDef integration fill:#E7157B,stroke:#E7157B,color:#ffffff
  classDef network fill:#8C4FFF,stroke:#8C4FFF,color:#ffffff
  classDef security fill:#DD344C,stroke:#DD344C,color:#ffffff
  classDef frontend fill:#DD344C,stroke:#DD344C,color:#ffffff
  classDef management fill:#E7157B,stroke:#E7157B,color:#ffffff
```

**Legend.** Colours follow the AWS architecture icon categories: orange is compute (Lambda), magenta is
databases (DynamoDB), pink is application integration and management (API Gateway, EventBridge, SQS,
CloudWatch, SNS), purple is networking (Route 53), red is security, identity and front-end (Cognito, KMS,
Secrets Manager, Amplify).

### Deployed but not drawn

Left out on purpose, because they are not on the runtime path or not active:

- **SSM Parameter Store** — the contract between repositories, read at deploy time, never at runtime
  ([`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md)).
- **ACM** — the wildcard certificate in `us-east-1` behind `auth.<zone>`; Amplify uses its own managed
  certificates.
- **SES** — the zone's email identity is verified, but Cognito still sends with its default sender
  ([`risks/cognito-default-email-limit.md`](../risks/cognito-default-email-limit.md)).
- **AWS WAF** — the Amplify web ACL is in code behind a switch that is off, so no ACL exists; its
  origin-verify secret does exist in Secrets Manager
  ([`risks/waf-activation-not-end-to-end.md`](../risks/waf-activation-not-end-to-end.md)).
- **CloudWatch Logs, X-Ray, IAM roles, the GitHub OIDC deploy role and the CDK bootstrap stacks.**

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
  ([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6i).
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
`${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/identity_stack.py` and
`${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/person_stack.py`;
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`.

## Constraints

- **The current state follows the code; the target follows the decisions.** When a component ships, move
  it from the target to the current state in the same change; when a decision changes, redraw the target.
- **Current and target never share a diagram** ([ADR-023](../methodology/ADR-023-system-architecture-overview.md)).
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
