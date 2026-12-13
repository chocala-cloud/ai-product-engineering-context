---
type: infrastructure
scope: system-wide
section_path: arc42/§7-deployment
last_updated: 2026-12-13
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
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    decisions/ADR-018-teams-and-team-feed.md,
    business-decisions/BDR-005-mvp-first-steps.md,
    business-decisions/BDR-004-mobile-first-kudos-and-chat-channels.md,
    methodology/ADR-023-system-architecture-overview.md,
    methodology/ADR-028-diagrams-drawio-svg.md,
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
>
> The target updated on 2026-12-07 for AVL-46 with the notifications and documents modules
> ([ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md),
> [ADR-020](../decisions/ADR-020-documents-module-and-asynchronous-member-import.md), both proposed), in the
> text and the target diagram; the current state was not re-read.

## Summary

Two pictures of the AWS services the platform runs on, each service inside the repository and the
CloudFormation stack that deploys it, and nothing else: no repositories' internals, no delivery pipeline,
no SSM contracts. The first shows what one environment's account holds today (dev and prod are
identical) and which service calls which at runtime; the second, kept apart, shows the target the ADRs
and BDRs agreed up to 2026-12-07. Use it to see the moving parts at
a glance; the journeys are in [`flows/sign-in.md`](../flows/sign-in.md) and
[`flows/onboarding.md`](../flows/onboarding.md), the stacks and deploy order in
[`infrastructure/serverless-backend.md`](serverless-backend.md), and current versus target in
[`architecture/system-landscape.md`](../architecture/system-landscape.md).

## Current State

What `main` of each repository deploys, read on 2026-11-22 and again on 2026-12-01 for the diagram;
AVL-47 to AVL-50, merged since, changed no stack drawn here. Each repository's release workflows deploy it to both environments; which tag an environment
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

The components and connections of the two lists above, each inside the repository (coloured box) and the
CloudFormation stack (dashed box, named without its `-<env-slug>` suffix) that deploys it. Solid arrows
are calls on the request path; dashed arrows are the authorizer step and its reads. Two connections are
written in the labels rather than drawn: the session authorizer's hourly revalidation with Cognito, and
the metrics that feed the CloudWatch alarms. The root [`README.md`](../README.md) shows this same file.

![AWS architecture as deployed on 2026-12-01: each service inside the repository and the CloudFormation stack that deploys it, and the calls between them](aws-architecture-current.drawio.svg)

The bus is drawn because it exists; nothing publishes on it today.

**Legend.** Icons follow the AWS architecture icon categories: orange is compute (Lambda), magenta is
databases (DynamoDB), pink is application integration and management (API Gateway, EventBridge,
CloudWatch, SNS), purple is networking (Route 53), red is security, identity and front-end (Cognito, KMS,
Secrets Manager, ACM, SES, Amplify). The repositories are purple (`web-subscriptions`), blue
(`cdk-bff-subscriptions`), green (`cdk-modulith-core`) and gold (`cdk-platform-infra`).

### Drawn, though off the request path

- **ACM** — the wildcard certificate in `us-east-1` behind `auth.<zone>`; Amplify uses its own managed
  certificates.
- **SES** — Cognito sends its sign-up and recovery email through SES in both environments since AVL-26,
  from `mail.<zone>` with SPF and DMARC, and `PlatformCloudWatch-<env-slug>` draws the email dashboard;
  development stays in the SES sandbox
  ([`risks/cognito-default-email-limit.md`](../risks/cognito-default-email-limit.md)).
- **The origin-verify secret** in `us-east-1`, which exists although the WAF that would use it is off
  ([`risks/waf-activation-not-end-to-end.md`](../risks/waf-activation-not-end-to-end.md)).
- **The API's `$default` stage** with its throttling and access logs, **the BFF's confidential Cognito
  app client**, and **one CloudWatch dashboard per repository**.

### Deployed but not drawn

Left out on purpose, because they are not on the runtime path or not active:

- **SSM Parameter Store** — the contract between repositories, read at deploy time, never at runtime
  ([`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md)).
- **AWS WAF** — the Amplify web ACL and the `ChocalaWebWaf` stack are in code behind a switch that is
  off, so no ACL exists.
- **CloudWatch Logs, X-Ray, IAM roles, the GitHub OIDC deploy and diff roles of each repository (its
  `GithubAccess` stack) and the CDK bootstrap stacks.**

## Target — agreed in the ADRs and BDRs, not built yet

The AWS picture once the decisions recorded up to 2026-12-07 are implemented: those of 2026-11-17
(tickets AVL-10 to AVL-41, tracked as GitHub issues), the MVP's first steps of 2026-11-21
([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md): members, teams and the product tour) and
AVL-46's notifications and documents modules of 2026-11-23 (ADR-019, ADR-020). It is
drawn apart from the current state on purpose
([ADR-023](../methodology/ADR-023-system-architecture-overview.md)): nothing in this section exists yet
unless the current-state section above shows it.

### What changes

- **Edge.** The Amplify **AWS WAF** web ACL is switched on once there are real users; it filters by IP and
  rate and inserts the origin header the API checks
  ([ADR-010](../decisions/ADR-010-waf-per-entry.md); tickets AVL-36 to AVL-39).
- **Identity.** Cognito sends its email through **SES** with production access before launch
  ([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6i)
  — SES itself is built and deployed in both environments since AVL-26.
- **Web entry** (`cdk-bff-subscriptions`, ADR-017 decisions 6a, 6b, 6d and 6h). Three stacks:
  `AuthData` (retained: `sessions`, the **`identities`** table moved from the modulith, KMS, Secrets
  Manager), `WebApi` (the HTTP API) and `Auth`. The five `/auth/*` functions become **one `auth`
  function**, which also serves `GET /v1/identities/me` from the identity row. Three authorizers: the
  **session** authorizer (cookie only), the **organization** authorizer (cookie and `X-Org`, reading
  `members` and `organizationSlugs`, [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md))
  and the **origin** authorizer for `/auth/*` once the WAF enforces.
- **Domain** (`cdk-modulith-core`, ADR-017 decisions 6c, 6e and 6f). **One HTTP function per module**,
  each registering its own routes on the web API. The `identity` module disappears. Modules and tables:
  `person` (`persons`, with no pipe and no polling); `organizations` (`organizations`, `members`,
  `invitations`, `organizationSlugs`, `subscriberCounters`, `teams` and `teamMembers`: the
  roster of members known by their `personId` and their teams,
  [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 15 and
  [ADR-018](../decisions/ADR-018-teams-and-team-feed.md)); `subscriptions` (`subscriptions`, with the
  plan's entitlements); `billing` (`billing`) ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md));
  `kudos` (eleven tables, among them `teamKudos`, each team's feed,
  [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md)); `notifications` (`deliveries`, an SQS
  command queue, `dispatch` and `track-delivery`,
  [ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md)); `documents` (one S3 bucket,
  the upload-link route and `publish-uploaded`,
  [ADR-020](../decisions/ADR-020-documents-module-and-asynchronous-member-import.md)). On the paid plan,
  organizations adds `memberImports` and the member import, a Step Functions Standard workflow. The
  product tour keeps no server-side state: a kudo to a member the tour holds consumes no quota,
  derived from that member ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md), ADR-015 decision 12).
- **Events** ([`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md)).
  A table's stream feeds an **EventBridge Pipe** to the platform bus (`organization.created`,
  `member.deleted`, `subscription.changed`, `billing.*`; `member.created` only once a consumer needs it, decided 2026-12-13); a rule delivers each event to an **SQS**
  queue with a dead-letter queue and an idempotent **Lambda consumer** in the module that reacts.
  **Stripe** delivers its events to an EventBridge **partner bus** of the billing module, then rule →
  SQS → consumer, with no public webhook. The kudos module reads its own tables' streams directly:
  `update-stats` precomputes the rankings and `index-team-feed` writes each team's feed; its
  `remove-member-kudos` consumer removes the kudos given to a member deleted before joining. The
  invitations stream feeds organizations' `invitation-emails`, which sends each invitation's link as a
  command to the notifications queue; `dispatch` sends it through SES, and SES's events come back
  through the account's default bus and a rule of the module to `track-delivery` (ADR-019 decisions 2
  to 8). The documents bucket's `Object Created` events reach `publish-uploaded` through the default
  bus too, which puts `document.uploaded` on the platform bus; on the paid plan a rule of
  organizations starts the member import from it (ADR-020 decisions 5 and 8).
- **Operations.** Every function traced and every dead-letter queue alarmed, with the SNS topic subscribed.
- **Mobile, later.** The public API's authorizer creates the identity on a person's first call, with the
  shared `auth` library (ADR-017 decision 6j).

### How they connect

1. The browser resolves the hosts through Route 53 and reaches Amplify through the WAF; it signs in on
   Cognito's managed login, whose email goes out through SES.
2. Amplify forwards `/api/*` (with the WAF's origin header) to the HTTP API; its server-side rendering
   calls the API directly.
3. The HTTP API sends `/auth/*` and `GET /v1/identities/me` to the `auth` function, which works on
   `sessions` and `identities` and talks to Cognito's token endpoint.
4. Identity and person routes run the session authorizer; organization routes run the organization
   authorizer, which reads the organizations module's `members` and `organizationSlugs` and puts the
   member's `role` in the user context.
5. Each module's routes reach that module's HTTP function, which writes its own tables.
6. Table streams go through Pipes to the platform bus; rules deliver to the consumers' queues; Stripe's
   events reach the billing consumer through its partner bus.
7. Organizations sends each invitation as a command to the notifications queue; `dispatch` records it
   in `deliveries` and sends it through SES, and SES's events reach `track-delivery`, which updates the
   delivery.
8. The documents function signs an upload link; the browser uploads straight to the S3 bucket; the
   bucket's events reach `publish-uploaded`, which puts `document.uploaded` on the platform bus, and on
   the paid plan a rule of organizations starts the member import's workflow.

### Diagram

The components and connections of the two lists above, each inside its repository and the stack agreed
for it: the BFF's three stacks as in ADR-017 decision 6b; the module stacks follow the modulith's current
`<Module>DataStack` and `<Module>Stack` convention, not decided per module. Solid arrows are calls on the
request path; dashed arrows are the authorizer steps, the WAF's protection and the organization
authorizer's reads. Each module draws its own pipe, queue and consumer with the events they carry. The
diagram also shows what the lists name only in passing: the alarms on every dead-letter queue and the
subscribed SNS topic, the BFF's Cognito app client, the WAF web ACL and the origin-verify secret in the
platform's `us-east-1` stack. The faded lane at the bottom is the later work listed below. Not drawn: SSM
Parameter Store, ACM, IAM (including each repository's `GithubAccess` stack, already deployed),
CloudWatch Logs and the Slack and Teams apps, which are not designed yet. The notifications row
labels where its commands come from instead of drawing an arrow across the other modules.

![AWS architecture target agreed in the ADRs and BDRs up to 2026-12-07: each service inside its repository and stack, with a faded lane for later work](aws-architecture-target.drawio.svg)

### Later, drawn apart

The target diagram shows these in a faded lane of their own; Slack and Teams are not drawn.

- **The mobile app's entry** — CloudFront + WAF at `api.<zone>`, a public HTTP API whose routes reach the
  same module functions, and a Lambda authorizer for Bearer tokens that builds the same user context —
  is built with the mobile app ([BDR-004](../business-decisions/BDR-004-mobile-first-kudos-and-chat-channels.md),
  [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)).
- **AppSync Events** for real-time updates per organization arrives with the first real-time screen, in an
  ADR of its own (ADR-017 decision 7).
- **Step Functions** for processes beyond the member import, which is drawn in the organizations module
  (ADR-020), and **EventBridge Scheduler** with the first timer (ADR-017 decision 5).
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
- **One file per picture** ([ADR-028](../methodology/ADR-028-diagrams-drawio-svg.md)):
  [`aws-architecture-current.drawio.svg`](aws-architecture-current.drawio.svg) and
  [`aws-architecture-target.drawio.svg`](aws-architecture-target.drawio.svg), next to this document and
  edited in draw.io. The root README shows the current one by linking it, never a copy.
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
