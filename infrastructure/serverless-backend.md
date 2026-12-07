---
type: infrastructure
scope: system-wide
section_path: arc42/§7-deployment
last_updated: 2026-12-07
status: needs-review
tags:
  [
    infrastructure,
    deployment,
    lambda,
    artifact,
    cdk,
    stacks,
    deploy-order,
    ssm,
    eventbridge,
    observability,
  ]
related_docs:
  [
    infrastructure/README.md,
    infrastructure/aws-accounts-and-environments.md,
    infrastructure/ci-cd-github-actions.md,
    infrastructure/frontend-hosting-amplify.md,
    repos.md,
    repos/cdk-bff-subscriptions/ARCHITECTURE.md,
    repos/cdk-modulith-core/ARCHITECTURE.md,
    repos/cdk-platform-infra/CONTEXT.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    risks/web-bff-ssm-dependency-cycle.md,
    risks/modulith-and-platform-without-continuous-delivery.md,
    risks/bff-alarms-without-subscriber.md,
    patterns/lambda-x-ray-active-tracing.md,
  ]
---

# Infrastructure: the serverless backend — stacks, Lambda artifacts and deploy order

> `status` is `needs-review`: AI-drafted from the merged code of `cdk-bff-subscriptions` (`e74c30d`),
> `cdk-modulith-core` (`eced951`), `cdk-platform-infra` (`809bcdd`) and `web-subscriptions` (`a591e7a`)
> on 2026-11-17, updated from `cdk-bff-subscriptions` `de954ad`, `cdk-modulith-core` `bc81d90` and
> `cdk-platform-infra` `c480078` on 2026-11-20, and from `cdk-bff-subscriptions` `f194fa2` and
> `cdk-modulith-core` `ff97262` on 2026-11-22 (AVL-17, AVL-23, AVL-45); the deployed state was not re-read
> from the accounts. On 2026-12-01 (AVL-49) the _Who deploys_ table was corrected from the release
> workflows of the three CDK repositories. On 2026-12-07 (AVL-54) the tracing, the BFF's functions and
> the observability were updated from `cdk-modulith-core` `49401eb` and `cdk-bff-subscriptions`
> `42721c5`. Awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.

## Summary

What the serverless backend deploys into each AWS account, as built under AVL-5, AVL-6 and the improvement tickets merged up to 2026-11-20: the
CloudFormation stacks of `cdk-platform-infra`, `cdk-modulith-core` and `cdk-bff-subscriptions`, the Lambda
artifacts they ship, the order in which they must be deployed because each reads the others' SSM
parameters at deploy time, and who deploys them. It matters for feature work because adding a route, a
module or an event touches this order and these artifacts. The frontends are in
[`infrastructure/frontend-hosting-amplify.md`](frontend-hosting-amplify.md); the accounts in
[`infrastructure/aws-accounts-and-environments.md`](aws-accounts-and-environments.md).

## Current State

### Stacks per account (`eu-west-1` unless noted)

| Repository              | Stacks                                                                                                                                                                                                                                                                                                         |
| ----------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `cdk-platform-infra`    | `PlatformGlobal-<env-slug>` (`us-east-1`), `Platform-<env-slug>`, `PlatformAuth-<env-slug>`, `PlatformBus-<env-slug>` (the event bus `chocala-web-event-bus-<env-slug>`, since AVL-5), `PlatformCloudWatch-<env-slug>` (the email dashboard, since AVL-26), `GithubAccessPlatform-<env-slug>` (since AVL-27)   |
| `cdk-modulith-core`     | `ModulithCorePersonData-<env-slug>`, `ModulithCorePerson-<env-slug>`, `ModulithCoreCloudWatch-<env-slug>`, `GithubAccessModulithCore-<env-slug>` (the identity stacks left the app with AVL-23 and are deleted by hand)                                                                                        |
| `cdk-bff-subscriptions` | `BffSubscriptionsData-<env-slug>`, `BffSubscriptions-<env-slug>`, `BffSubscriptionsAuth-<env-slug>`, `BffSubscriptionsStage-<env-slug>`, `BffSubscriptionsCloudWatch-<env-slug>`, `GithubAccessBffSubscriptions-<env-slug>` (`BffSubscriptionsIdentityRoutes` left the app with AVL-17 and is deleted by hand) |
| `web-subscriptions`     | `ChocalaWeb-<env-slug>` and, behind a flag that is off, `ChocalaWebWaf-<env-slug>` (`us-east-1`)                                                                                                                                                                                                               |

Stateful stacks (`*Data-*`) hold the tables, keys and secrets with `RETAIN` and deletion protection on
the tables; the stateless ones can be destroyed and recreated. What each stack owns is in
[`repos/cdk-bff-subscriptions/ARCHITECTURE.md`](../repos/cdk-bff-subscriptions/ARCHITECTURE.md) and
[`repos/cdk-modulith-core/ARCHITECTURE.md`](../repos/cdk-modulith-core/ARCHITECTURE.md).

### Lambda artifacts

Every function runs Python 3.14 on ARM64 with JSON logs and X-Ray active tracing
([`patterns/lambda-x-ray-active-tracing.md`](../patterns/lambda-x-ray-active-tracing.md)). No CDK bundler is used: each repository builds
its zip with its own build script (e.g. `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/scripts/build_artifact.sh`), installing arm64 `manylinux` wheels for the runtime and
nothing from its CDK or test dependency groups.

| Repository              | Artifact                                                                                               | Functions                                                                                                                                                                                                | Memory  | Tracing        |
| ----------------------- | ------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- | -------------- |
| `cdk-bff-subscriptions` | one, `dist/web/package`, shared by its three functions; bytecode precompiled, `boto3` from the runtime | `auth` (the five `/auth/*` routes and `GET /v1/identities/me`), the session authorizer, the origin authorizer (AVL-36: on the five `/auth/*` routes when the platform's origin-verify mode is `enforce`) | 1769 MB | X-Ray          |
| `cdk-modulith-core`     | one per module, `dist/<module>/package`                                                                | `person`: one HTTP function (`POST /v1/people`, `GET /v1/people/me`)                                                                                                                                     | 1024 MB | X-Ray (AVL-54) |

Each repository has a packaging test that runs its artifact in the arm64 Lambda image, and both CIs run
it on every change (the modulith's under QEMU). Log
groups are named `/avila-labs/<env-slug>/<repo-area>-lambda-log-group`, kept one month.

### Deploy order

The stacks read each other's values with `StringParameter.value_for_string_parameter`, which CloudFormation
resolves **when the reading stack deploys**. A consumer therefore deploys after its producers, and picks up
a changed value only on its own next deploy.

1. **`cdk-platform-infra`** — the zones and certificates, then `PlatformAuth` (`cognito/*`) and
   `PlatformBus` (`events/bus-arn`).
2. **`web-subscriptions`** — publishes both apps' URLs. On a first deploy into an empty account its
   `webApi` flag must be off, because the API URL it reads does not exist yet.
3. **`cdk-bff-subscriptions`** — reads `cognito/*` and `dns/zone-name` (the Cognito URLs are derived from
   the zone since AVL-13); publishes `api-url`, `web-api/api-id` and `web-api/session-authorizer-id`.
   Inside the repository the stage stack goes last. It reads nothing of the modulith since AVL-17.
4. **`cdk-modulith-core`** — reads only the BFF's `web-api/*`, to register its own routes, and publishes
   nothing since AVL-23, so it always deploys after the BFF and nothing waits for it.
5. **`web-subscriptions` again** with `webApi` on — it reads `api-url` into the `/api/*` rule and
   `WEB_API_URL`.

Steps 2 and 5 are the `webApi` flag of `web-subscriptions`; the BFF no longer reads the web's URLs, so the
cycle of [`risks/web-bff-ssm-dependency-cycle.md`](../risks/web-bff-ssm-dependency-cycle.md) is gone. A recreated User Pool,
as on 2026-11-08, changes `cognito/*`, so every reader — the BFF's data and auth stacks, the only ones
since AVL-23 — must redeploy.

### Who deploys

| Repository              | DEV                                             | PROD                                                               |
| ----------------------- | ----------------------------------------------- | ------------------------------------------------------------------ |
| `cdk-platform-infra`    | GitHub Actions on every push to `main` (AVL-27) | GitHub Actions from a `v*.*.*` tag pushed by the owner, before DEV |
| `cdk-modulith-core`     | GitHub Actions on every push to `main` (AVL-24) | GitHub Actions from a `v*.*.*` tag pushed by the owner             |
| `cdk-bff-subscriptions` | GitHub Actions on every push to `main`          | GitHub Actions from a `v*.*.*` tag pushed by the owner             |
| `web-subscriptions`     | GitHub Actions on merge                         | GitHub Actions from a `vX.Y.Z` tag                                 |

No release step asks for an approval: in the three CDK repositories the production deploy role trusts
only a `v*` tag ref, pushed or dispatched by the owner, and `web-subscriptions` releases on the tag alone
([`infrastructure/ci-cd-github-actions.md`](ci-cd-github-actions.md)). Which tag each environment runs is
answered by each repository's release tags, not here
([ADR-018](../methodology/ADR-018-versioning-main-source-of-truth.md)).

Every workflow deploys with `--require-approval destructive`: a replacement or a deletion fails the run,
and the owner deploys that change from a workstation. The workflows are in
[`infrastructure/ci-cd-github-actions.md`](ci-cd-github-actions.md).

### Observability

- **`cdk-bff-subscriptions`**: X-Ray on every function; JSON access logs on the `$default` stage; three
  alarms (API `5xx`, the sum of function errors, the sum of throttles) sending to the SNS topic
  `bff-subscriptions-alarms-<env-slug>`, which has **no subscription in code**
  ([`risks/bff-alarms-without-subscriber.md`](../risks/bff-alarms-without-subscriber.md)); and a dashboard,
  `BffSubscriptionsCloudWatch-<env-slug>`, with a Logs Insights table of cold starts (AVL-10).
- **`cdk-modulith-core`**: X-Ray on every function since AVL-54; logs and a dashboard,
  `ModulithCoreCloudWatch-<env-slug>` (AVL-32); no alarms yet, deferred by the owner's re-scope of AVL-32.
- **Reading traces.** In CloudWatch → Traces or Trace Map, in each environment's own account. X-Ray
  samples invocations, and a trace starts at the Lambda function: the HTTP APIs, CloudFront and Amplify
  Hosting add no segments. It shows the Lambda service's time, not the DynamoDB, Secrets Manager or
  Cognito calls inside the function; instrumenting those is evaluated in AVL-55. The rule and its limits
  are in [`patterns/lambda-x-ray-active-tracing.md`](../patterns/lambda-x-ray-active-tracing.md).

## Configuration

- Accounts, region and termination protection per environment:
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/config/environments.py` and
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/config/environments.py` (referenced, not copied).
- Throttling of the web HTTP API: a default on the `$default` stage and one setting per `/auth/*` route,
  in `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_stage_stack.py` and
  `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_auth_stack.py`.
- The SSM names exchanged between the repositories:
  [`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md).

## Constraints

- **Never rename or remove a published parameter** before its readers move; a reader keeps the old value
  until it redeploys.
- **No CloudFormation exports between repositories**; SSM only
  ([ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)).
- **An imported function needs `same_environment=True`** in the stack that routes to it, or the route
  answers `500` for lack of an invoke permission.
- **The platform bus is a classic EventBridge custom bus**, because EventBridge Pipes, which carry the
  modulith's events, cannot target the newer kind (per the AVL-5 commit `300bc80`).
- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) changes these
  stacks and artifacts (one `auth` function, one HTTP function per module, routes registered by each
  repository). This page follows the code and will change when those tickets ship.

## Related Decisions

- [ADR-001](../decisions/ADR-001-separate-aws-accounts-per-environment.md): one AWS account per environment.
- [ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md): SSM as the contract
  between repositories.
- [ADR-006](../decisions/ADR-006-github-actions-oidc-to-aws.md): GitHub Actions reaches AWS through OIDC.
- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md): function
  granularity and the operational follow-ups (6i).
