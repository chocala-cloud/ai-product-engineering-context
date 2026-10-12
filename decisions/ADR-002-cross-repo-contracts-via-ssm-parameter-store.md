---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-10-12
status: proposed
authors: []
tags:
  [
    ssm,
    parameter-store,
    securestring,
    secrets,
    secrets-manager,
    naming,
    cross-repo,
    contracts,
    ownership,
    cdk,
    cognito,
    dns,
  ]
related_docs:
  [
    decisions/ADR-001-separate-aws-accounts-per-environment.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md,
    patterns/cross-repo-infrastructure-contracts.md,
    integrations/amazon-cognito.md,
    infrastructure/frontend-hosting-amplify.md,
    infrastructure/dns-hosted-zones.md,
    repos/web-subscriptions/patterns/cdk-web-stack.md,
    repos/cdk-platform-infra/patterns/platform-stack.md,
    repos.md,
    risks/aws-pipeline-never-executed.md,
    methodology/ADR-013-content-origin.md,
  ]
---

# ADR-002: Share infrastructure values between repositories through SSM Parameter Store, and let the repository that controls a resource's lifecycle own it

**Status:** Proposed
**Date:** 2026-09-24 (revised 2026-10-08 and 2026-10-12)
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-24 from the `web-subscriptions` code and the rationale its author recorded in the
> repository's local learning notes (git-ignored), and **revised on 2026-10-08** with three decisions the
> author made that day: parameter names carry the producing repository
> (`/avila-labs/<env>/<producer-repo>/<service-or-area>/<name>`), the web entry's origin secret is a
> recorded Secrets Manager exception, and the managed-login domain parameter is `cognito/domain`.
> **Revised on 2026-10-12** with the author's WAF cost toggles: the platform publishes
> `waf/origin-verify-mode`, publishes `waf/amplify-web-acl-arn` only while its `waf.enabled` is on, and
> keeps the origin secret in every environment
> ([ADR-010](ADR-010-waf-per-entry.md)). The same day the author fixed the environment segment: it is the
> environment **slug** `development` or `production` (`<env-slug>`), not `dev` or `prod`, and the
> environment **name** `DEVELOPMENT` or `PRODUCTION` is what goes in the `Environment` tag. A named
> human must own this record — verify every claim and fill **Authors** — before it is accepted (ADR-015).

## Overview

Infrastructure is split across repositories — `cdk-platform-infra` (shared platform), `web-subscriptions`
(the frontends) and, in the target architecture, `bff-web` (the web entry of the API), a
public-entry repository and a backend-services repository, none of which has code yet — and
those repositories deploy independently. This ADR fixes two things: **which repository owns a resource**
(the one that controls its lifecycle) and **how repositories hand values to each other** (SSM Parameter
Store paths as a public interface, SecureString parameters for secrets, never CloudFormation exports).

## Motivation / Context

The Cognito User Pool is used by the web sign-in (through `lambda-auth`) and by the API authorizers. If
any one of those repositories created it, the others would depend on that repository's
stack, and a `cdk destroy` there would delete every user. Conversely, the Amplify apps exist only because the
web exists, and the web's Cognito client only because `lambda-auth` signs the web in.

Once resources live in different stacks and repositories, they still need each other's identifiers:
`lambda-auth` needs the User Pool ID and the managed-login domain; the web stack needs the BFF's URL to
proxy `/api/*` and the platform's web ACL ARN to attach the WAF; the production release workflow needs each
Amplify app's ID. CloudFormation's native mechanism — stack exports and `Fn::ImportValue` — locks an
exported value while anything imports it, which turns every change into a coordinated dance between
repositories that deploy separately.

The mechanism is implemented on both sides that exist and, as of 2026-09-27, **deployed**: the web
stack publishes its four parameters in both accounts, and `cdk-platform-infra` — no longer empty —
publishes the first two platform parameters (`/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id`, `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-name`;
deployed under the earlier names `/avila-labs/<env>/dns/zone-id` and `…/zone-name`, see §2)
from its `Platform-<env-slug>` stack — verified from SSM in both accounts on 2026-09-27: exactly the six
(prod) and eight (dev, with the two basic-auth parameters) `String` parameters expected, nothing in
`us-east-1` ([`risks/aws-pipeline-never-executed.md`](../risks/aws-pipeline-never-executed.md),
mitigated). The Cognito, certificate and WAF parameters the platform must publish do not exist yet.

## Decision

### 1. Ownership follows lifecycle

A resource is defined in the repository that controls when it is created, changed and destroyed:

| Resource                                                                                                                                                                                                                                                          | Owner                                                   | Why                                                                                                                                  |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| Route 53 **hosted zones** (`chocala.cloud` in prod, `dev.chocala.cloud` in dev) — created by hand, **imported** by ID; the platform owns the delegation record and the DNS parameters                                                                             | `cdk-platform-infra`                                    | Platform-wide; the delegation between them is a platform concern ([ADR-011](ADR-011-hosted-zones-created-by-hand-imported-by-id.md)) |
| Cognito **User Pool**, its `auth.<zone>` custom domain and its default domain                                                                                                                                                                                     | `cdk-platform-infra`                                    | Shared by the web and the API; outlives any one of them                                                                              |
| **WAF web ACLs and IP sets** (in `us-east-1`, the CloudFront scope), including the Amplify ACL's origin-header insertion and its secret value (§3)                                                                                                                | `cdk-platform-infra`                                    | One rule catalogue for every entry; each consumer only associates the ACL that applies to its entry                                  |
| **Wildcard certificates** for the zones                                                                                                                                                                                                                           | `cdk-platform-infra`                                    | Belong to the zone, not to any one host                                                                                              |
| The **shared SSM parameters** (`/avila-labs/<env-slug>/cdk-platform-infra/cognito/*` and any other platform value)                                                                                                                                                | `cdk-platform-infra`                                    | The platform's published interface                                                                                                   |
| The **web API entry** — the web **HTTP API** on its `execute-api` URL (no CloudFront, no custom domain, [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md)), `lambda-auth`, the **origin** and **session authorizers**, the DynamoDB **`sessions`** table | `bff-web` (planned; empty directory, not on GitHub yet) | The web entry exists only for the web's sign-in and session mechanism                                                                |
| The web's Cognito **app client** (confidential) and its **secret**                                                                                                                                                                                                | `bff-web` (planned; empty directory, not on GitHub yet) | Used only by `lambda-auth`; the secret must live where that Lambda's role can read it                                                |
| The **public API entry** — CloudFront + WAF for `api.<zone>` with its own origin header — the public **HTTP API** and its **authorizer**                                                                                                                          | public-entry repository (name pending)                  | Serves the mobile app only, built with it; separate blast radius                                                                     |
| **Business Lambdas**, **Cedar policies**, DynamoDB **data** tables, and the **registration of their routes** in the HTTP APIs                                                                                                                                     | backend services (name pending)                         | Domain logic, its data and its routes change together; each service registers its own routes                                         |
| **Amplify apps**, branches and **domain associations** for the two frontends; the **WAF association** of the subscriptions app; the `/api/*` **proxy rule**; the **session middleware**                                                                           | `web-subscriptions`                                     | Infrastructure and application change together; one pull request shows both                                                          |

`web-subscriptions` therefore owns **no Cognito resource at all**:
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts` asserts that its template contains no
`AWS::Cognito::UserPool`, no `AWS::Cognito::UserPoolClient` and no `COGNITO_` string. That has been the
state since the base commit `fe564da` and holds at HEAD `e0b3dd3` (2026-09-27); the earlier public-client
design that [ADR-003](ADR-003-authenticate-with-cognito-managed-login.md) replaces is no longer in the
repository. `bff-web`, the public-entry repository and the backend services have no code yet;
`bff-web` is registered in [`repos.md`](../repos.md) as a planned repository.

### 2. SSM Parameter Store is the contract between repositories

- A repository **publishes** the values others need as `String` parameters named
  `/avila-labs/<env-slug>/<producer-repo>/<service-or-area>/<name>`, and **reads** what it needs from the same
  account under the same scheme. `<producer-repo>` is the exact name of the repository that publishes
  the parameter — `cdk-platform-infra`, `web-subscriptions`, `bff-web`, a planned `svc-<name>` — so a
  path says who owns it. `<env-slug>` is the environment **slug**, `development` or `production`: the
  lowercase of the environment **name** `DEVELOPMENT` or `PRODUCTION`, which identifies the environment
  and is the value of every stack's `Environment` tag. Stack names and Secrets Manager names use the same
  slug (`Platform-development`, `ChocalaWeb-production`,
  `avila-labs/development/web-subscriptions/github/amplify-access-token`). The author decided the
  producer-repository scheme on 2026-10-08, replacing `/avila-labs/<env>/<area>/<name>`, and the slug on
  2026-10-12, replacing the `dev` / `prod` segment. AWS SSO profile names are not part of this scheme and
  stay `avila-labs-dev` and `avila-labs-prod`. The parameter paths are that repository's **public interface**:
  renaming one is a breaking change for its consumers.
- Reads happen **at deploy time** through CDK's `StringParameter.valueForStringParameter`, which becomes a
  CloudFormation parameter — `cdk synth` needs no AWS access, and a missing parameter fails `cdk deploy`
  with a clear error rather than synthesizing a wrong value.
- The contract as implemented on 2026-09-27 — in `web-subscriptions` (HEAD `e0b3dd3`), declared in
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` and wired in
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` and
  `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-waf-stack.ts`; in `cdk-platform-infra`
  (HEAD `f09e6cf`), written inline in `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py`.
  The table gives the names under the 2026-10-08 scheme. The code at those HEADs, and the parameters
  deployed on 2026-09-27, still carry the earlier names (`/avila-labs/<env>/dns/…`,
  `/avila-labs/<env>/web/<app>/…`, `/avila-labs/<env>/bff-subscriptions/api-url`,
  `/avila-labs/dev/web/dev-user-web-username` and `…-password`). Each repository renames them on its
  own branch (`web-subscriptions`: `refactor/AVL-2-ssm-paths-by-repo`). The slug is already in
  `web-subscriptions`' `main` (commit `1ea4057`, which also names each app's parameters after the app,
  `chocala-web-<app>-<env-slug>`) and in `cdk-platform-infra`'s branch `feat/AVL-3-cognito-setup` (commit
  `411c19a`):

| Direction                                | Parameter                                                                                                                                          | Owner                |
| ---------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------- |
| cdk-platform-infra publishes             | `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id`, `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-name`                                 | `cdk-platform-infra` |
| web-subscriptions reads (`basicAuth` on) | `/avila-labs/development/web-subscriptions/basic-auth/username`, `…/password` (dev only)                                                           | created by hand      |
| web-subscriptions reads (`webApi` on)    | `/avila-labs/<env-slug>/bff-web/api-url` — the BFF's base URL                                                                                      | `bff-web`            |
| web-subscriptions reads (`waf` on)       | `/avila-labs/<env-slug>/cdk-platform-infra/waf/amplify-web-acl-arn` — read in `us-east-1`; published only while the platform's `waf.enabled` is on | `cdk-platform-infra` |
| web-subscriptions publishes              | `/avila-labs/<env-slug>/web-subscriptions/chocala-web-<app>-<env-slug>/amplify-app-id` (`landing`, `subscriptions`)                                | `web-subscriptions`  |
| web-subscriptions publishes              | `/avila-labs/<env-slug>/web-subscriptions/chocala-web-<app>-<env-slug>/url`                                                                        | `web-subscriptions`  |

The `webApi` and `waf` reads sit behind flags that are off in both environments today, so the web stack
deploys with no producer in place for them; a stack fails to deploy if a flag is on and its parameter does
not exist. The DNS parameters have no consumer yet (Amplify finds the zone by name in the same account).
The Cognito parameters `/avila-labs/<env-slug>/cdk-platform-infra/cognito/*` are no longer read by the web: their consumer is
`lambda-auth` in `bff-web`, and the web's earlier `web/cognito/client-id` publication is gone
with the client. The platform's coming parameters, all under `/avila-labs/<env-slug>/cdk-platform-infra/`,
are `acm/wildcard-certificate-arn`, `waf/amplify-web-acl-arn`, `waf/origin-verify-secret-name` (§3),
`waf/origin-verify-mode`, `cognito/user-pool-id`, `cognito/user-pool-arn`, `cognito/issuer-url` and `cognito/domain`. The author
fixed `cognito/domain` on 2026-10-08; the `cognito/hosted-ui-domain` this record and
[`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md) used earlier is dropped.

Two of the WAF parameters follow the platform's cost toggles, decided by the author on 2026-10-12
([ADR-010](ADR-010-waf-per-entry.md), decision points 6 to 8):

- `waf/amplify-web-acl-arn` is published by `PlatformGlobal-<env-slug>` (`us-east-1`) **only while
  `waf.enabled` is on** for that environment. Its consumer's flag goes on after it and off before it.
- `waf/origin-verify-mode` is published by `Platform-<env-slug>` (`eu-west-1`) with the value `off`,
  `insert` or `enforce`. `bff-web`'s authorizers read it and require the origin header only on
  `enforce`.
- `waf/origin-verify-secret-name` is always published, as the secret always exists.

The production release workflow is itself a consumer: it reads `/avila-labs/production/web-subscriptions/chocala-web-<app>-production/amplify-app-id`
to start each Amplify release job ([ADR-005](ADR-005-prod-releases-via-deploy-prod-branch.md)).

One direction of the contract is declared but not yet implemented on its consuming side: the web
repository's `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md` states that `bff-web` reads
`/avila-labs/<env-slug>/web-subscriptions/chocala-web-subscriptions-<env-slug>/url` to register the web's callback and logout URLs on the confidential
client — so the BFF becomes a **reader** of a parameter the web publishes
([ADR-003](ADR-003-authenticate-with-cognito-managed-login.md) records it as settled on the web side).

### 3. Secrets are SecureString parameters in SSM Parameter Store

The author decided on 2026-09-24 that secrets live in **SSM Parameter Store as `SecureString`
parameters**, under the same scheme as every other parameter —
`/avila-labs/<env-slug>/<producer-repo>/<service-or-area>/<name>` since 2026-10-08 — and not in Secrets
Manager. A recorded Secrets Manager exception is named by the same scheme without the leading slash. A secret is read at runtime by the role that needs it (a Lambda reading its client secret
or its entry's origin-verification value), or enters a template only as a CloudFormation **`ssm-secure`
dynamic reference** where the resource property supports one — never as a literal value and never as an
Amplify environment variable. The author's own earlier note records the cost difference (standard
parameters are free; Secrets Manager bills per secret per month) but not the reason for the switch beyond
the decision itself.

**Recorded exceptions.** The one secret in code today, the GitHub token Amplify needs to connect to the
repository, is a Secrets Manager secret, `avila-labs/<env-slug>/web-subscriptions/github/amplify-access-token` (no leading slash, the
Secrets Manager convention), referenced as `{{resolve:secretsmanager:…}}` from
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts` (handed to Amplify by `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/constructs/github-app-source-code-provider.ts`); the template assertion in
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts` checks that only that reference appears
in the synthesized template. It stays there until the open item below is verified. The second: the DEV
basic-auth username and password are plain `String` parameters, because `AWS::Amplify::Branch` does not
accept a `SecureString` reference and Amplify returns the values through its API to anyone who can read
the app (commit `e8a814c`); they protect a non-public dev site, not a production secret.

The third, accepted by the author on 2026-10-08: the **web entry's origin secret** — the value the
Amplify web ACL inserts as `x-amzn-waf-origin-verify` and `bff-web`'s authorizers validate
([ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md)) — is the Secrets Manager secret
`avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify`. CloudFormation cannot resolve an `ssm-secure`
dynamic reference in `AWS::WAFv2::WebACL`, while `{{resolve:secretsmanager:…}}` works in any property.
`cdk-platform-infra` creates it in `PlatformGlobal-<env-slug>` (`us-east-1`) with a generated value and
`RemovalPolicy.RETAIN`, with a Secrets Manager replica in `eu-west-1` that the authorizers read at
runtime. It exists in every environment, whatever the WAF toggles say (decided 2026-10-12): a deleted
secret keeps its name reserved for 7–30 days, which would make re-enabling fail. `Platform-<env-slug>`
(`eu-west-1`) always publishes its name at
`/avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify-secret-name`. Rotation is a manual runbook:
`put-secret-value`, then redeploy `PlatformGlobal-<env-slug>` pinning the new version, while the authorizers
accept both `AWSCURRENT` and `AWSPREVIOUS` during the overlap.

### 4. CloudFormation exports are not used

No stack exports a value for another stack to import. Sharing is by SSM parameter, so a producer can
evolve without being blocked by its consumers.

## Alternatives Considered

### Alternative A: CloudFormation exports and `Fn::ImportValue`

- **Description:** The producing stack exports the value; the consuming stack imports it by export name.
- **Pros:** Native, declarative, no extra service; the dependency is visible to CloudFormation.
- **Cons:** An exported value cannot be changed or removed while any stack imports it; across repositories
  that deploy independently this produces blocked updates that are hard to unwind.
- **Rejected because:** The blocking behaviour is documented CloudFormation semantics and is exactly the
  coupling this decision removes.

### Alternative B: One infrastructure repository for everything

- **Description:** Put the platform resources, the web resources and future service resources in a single
  CDK repository and pass values as construct properties.
- **Pros:** No contract to define; refactors are one pull request.
- **Cons:** Infrastructure changes lose proximity to the application they serve; every service change
  waits on one repository's pipeline; the frontend and the platform end up with one blast radius.
- **Rejected because:** The author's notes favour keeping infrastructure next to the application that
  changes with it, and one repository per service (not per Lambda) as the unit of ownership — a judgement
  call they mark as such.

### Alternative C: Create the User Pool in the web repository

- **Description:** `web-subscriptions` owns the pool since it is the first consumer.
- **Pros:** No cross-repository prerequisite for the first deployment.
- **Cons:** The API would depend on the frontend repository; destroying the web stack would destroy every
  user; a second consumer would have nowhere natural to attach.
- **Rejected because:** The pool's lifecycle is the platform's, not the web's.

### Alternative D: Secrets Manager for every secret

- **Description:** Keep secrets in Secrets Manager, named `avila-labs/<env|technology>/<name>`, referenced
  as `secretsmanager` dynamic references — the scheme the earlier draft of this record and the web
  repository's infra README describe.
- **Pros:** Built-in rotation with Lambda rotation functions; the `secretsmanager` dynamic reference is
  supported by the Amplify app resource today (the recorded exception).
- **Cons:** A second store and naming scheme beside Parameter Store; a per-secret monthly cost the author's
  note records.
- **Rejected because:** The author chose Parameter Store on 2026-09-24; the reason beyond the decision is
  _not recorded_. Rotation of SecureString parameters is the consumer's responsibility. On 2026-10-08 the
  author accepted one more exception, where a template needs a secret in a property `ssm-secure` does not
  reach (the web entry's origin secret, §3); it does not reopen this alternative.

## Consequences

### Positive

- Repositories deploy independently; a producer changes a value without asking its consumers to
  un-import it first.
- Ownership is unambiguous and the tests can assert it (no User Pool in the web template).
- Secrets never appear in templates, in git or in CI logs.
- `cdk synth` — and therefore the CI's template assertions — runs with no AWS credentials.

### Negative

- A stack fails to deploy until its producers have published — the first rollout has a cross-repository
  order (platform first, then web).
- SSM values are read at deploy time: when a producer changes a value, consumers must be **redeployed** to
  pick it up; nothing propagates automatically.
- The parameter naming scheme is a convention enforced by review, not by a validator.

### Constraints Introduced

- Every SSM parameter shared between repositories is named
  `/avila-labs/<env-slug>/<producer-repo>/<service-or-area>/<name>`, where `<env-slug>` is `development` or
  `production` and `<producer-repo>` is the exact name of the repository that publishes it. The
  `Environment` tag carries the environment name, `DEVELOPMENT` or `PRODUCTION`. A secret is a `SecureString` parameter under the same scheme.
- **No new secret goes to Secrets Manager** beyond the recorded exceptions: the Amplify GitHub token
  `avila-labs/<env-slug>/web-subscriptions/github/amplify-access-token`, until its migration is verified (open item below), and the
  web entry's origin secret `avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify` (§3). A Secrets
  Manager exception is named by the parameter scheme without the leading slash.
- No stack uses CloudFormation exports or `Fn::ImportValue` to share values across repositories.
- A repository documents the parameters it **reads** and the parameters it **publishes**; renaming a
  published parameter is a breaking change and is treated as one.
- Secrets enter templates only as dynamic references (`ssm-secure`, or the recorded `secretsmanager`
  exception), never as literal values or as Amplify environment variables; at runtime they are read by the
  consuming role, never copied into another store.
- A resource is created in the repository that controls its lifecycle; a resource used by more than one
  repository belongs to `cdk-platform-infra`. The ownership table in §1 is the authoritative assignment;
  a new resource is added to it before it is created.
- [`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md) is
  the enforceable projection of this decision and is what a reviewer checks a change against.

## Impact

With `webApi` and `waf` off, the web stack deploys with no producer in place for them — and did. Enabling
`webApi` requires `bff-web` to have published its URL; enabling `waf` requires
`cdk-platform-infra` to have switched its own `waf.enabled` on and published the web ACL ARN in
`us-east-1` (and the account to be bootstrapped there). Disabling runs the other way: the web's flag
goes off first, then the platform's. `cdk-platform-infra` must publish the Cognito parameters (`user-pool-id`, `domain`, …) before
`bff-web` can deploy `lambda-auth`, and `bff-web` must hold its client secret as a SecureString parameter
before its first deploy. The web entry's origin secret
(`avila-labs/<env-slug>/cdk-platform-infra/waf/origin-verify`) exists in every environment, and its
`eu-west-1` replica must be readable by `bff-web`'s authorizers. The Amplify web ACL, which
`cdk-platform-infra` owns, inserts it only in origin-verify modes `insert` and `enforce`. `bff-web`
enforces it only once the published mode is `enforce`, and the mode moves `off` → `insert` →
`enforce` and back one step at a time. The rollout order across
the repositories — what is done and what remains — is recorded in
[`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md). How backend
Lambdas reach the HTTP APIs is settled in
[ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md): each service registers its own routes.

## Open items before acceptance

Settled and removed from this list on 2026-10-08:

- **The name of the managed-login domain parameter** is `cognito/domain` —
  `/avila-labs/<env-slug>/cdk-platform-infra/cognito/domain`, the hostname of whichever managed-login domain
  is active. `cognito/hosted-ui-domain` is dropped.
- **The web API URL parameter that carried the old repository name.** Under the producer-repository
  scheme the only name is `/avila-labs/<env-slug>/bff-web/api-url`; `web-subscriptions` drops
  `/avila-labs/<env>/bff-subscriptions/api-url` on its branch `refactor/AVL-2-ssm-paths-by-repo`, before
  `webApi.enabled` is switched on.

Still open:

- **Migrating the Amplify GitHub token to Parameter Store.** Verify whether CloudFormation's `ssm-secure`
  dynamic reference is supported for the `AccessToken` property of `AWS::Amplify::App` (dynamic references
  are supported only for listed resource properties). If it is, move the token to a SecureString parameter
  and update the template assertion; if it is not, keep the recorded exception and say so in the
  ownership table. Settled on 2026-10-08: while it stays in Secrets Manager it is named
  `avila-labs/<env-slug>/web-subscriptions/github/amplify-access-token` (one per account, copied from the former
  `avila-labs/github/amplify-access-token`, which is deleted after each environment deploys).

## Testing

`${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/stacks/web-stack.test.ts` asserts that the four published
parameters exist under their exact names, that the BFF URL parameter appears as a CloudFormation parameter
only when `webApi` is on (and no proxy rule or `WEB_API_URL` otherwise), that the basic-auth parameters
are read in dev only, that no Cognito resource or `COGNITO_` string is in the template, and that the
GitHub token appears only as a dynamic reference.
`${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_stack.py` asserts the platform
stack publishes exactly the two DNS parameters with the configured values — at HEAD `f09e6cf` under
their earlier names; after the rename, `/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-id` and
`/avila-labs/<env-slug>/cdk-platform-infra/dns/zone-name`.

## References

- [`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md) — the rule every repository follows.
- [`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md) — the shared resource this contract exists for today.
- [`repos.md`](../repos.md) — the repository registry; `cdk-platform-infra` and `bff-web` are registered there.
- The author's local design note of 2026-09-24 in the `web-subscriptions` repository (git-ignored, not linkable) — the contracts table this record's §2 follows; the author's earlier note on Parameter Store and Secrets Manager — the cost facts cited in §3.
- AWS CloudFormation, _Walkthrough: refer to resource outputs in another stack_ — the export locking behaviour; _Using dynamic references to specify template values_ — `ssm-secure` support per resource property.
- AWS CDK guide, _Get a value from the Systems Manager Parameter Store_.
