---
type: pattern
scope: system-wide
section_path: arc42/§8-crosscutting
last_updated: 2026-09-29
status: needs-review
tags:
  [
    pattern,
    infrastructure,
    cdk,
    ssm-parameter-store,
    securestring,
    cross-repo,
    ownership,
    naming,
    tags,
  ]
related_docs:
  [
    patterns/README.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    patterns/dynamodb-table-per-entity.md,
    architecture/system-landscape.md,
    infrastructure/aws-accounts-and-environments.md,
    infrastructure/dns-hosted-zones.md,
    infrastructure/frontend-hosting-amplify.md,
    integrations/amazon-cognito.md,
    repos/cdk-platform-infra/CONTEXT.md,
    repos.md,
  ]
---

# Pattern: Cross-repository infrastructure contracts — ownership by lifecycle, values through SSM

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24, updated 2026-09-27; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.

## Summary

Every repository that deploys AWS infrastructure follows one rule set for what it may create and how it shares values with other repositories: a resource is created by the repository that controls its lifecycle, and anything another repository needs to know about it — an ID, a URL, a domain — is published to **SSM Parameter Store** under a fixed naming scheme and read at deploy time. Secrets live in the same store as **`SecureString` parameters** (decided on 2026-09-24; two recorded exceptions below), and CloudFormation exports are never used across repositories. An agent or engineer adding a stack should be able to decide from this document alone which repository owns a new resource and how a second repository gets at it.

## How It Works Here

Three repositories are wired to exchange values, each with AWS CDK v2 — TypeScript in the web, **Python** in the platform — and one stack per AWS account; two of them have code and are deployed ([`infrastructure/aws-accounts-and-environments.md`](../infrastructure/aws-accounts-and-environments.md)):

- **`cdk-platform-infra`** (registered in [`repos.md`](../repos.md); `Platform-<env>` deployed in both accounts, verified 2026-09-27) is the owner of the shared platform base. Today it **imports** the Route 53 hosted zones (created by hand — [ADR-011](../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)), creates the dev delegation, and **publishes** `/avila-labs/<env>/dns/zone-id` and `/avila-labs/<env>/dns/zone-name`, the paths written inline in `${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_stack.py` and pinned by exact name in `${AVILA_REPOS_ROOT}/cdk-platform-infra/tests/infra/stacks/test_platform_stack.py`. Planned in the author's spec, not code: the Cognito User Pool with its managed-login domains, the ACM wildcard certificate and the Amplify web ACL in `us-east-1`, publishing `/avila-labs/<env>/acm/wildcard-certificate-arn`, `/avila-labs/<env>/waf/amplify-web-acl-arn`, `/avila-labs/<env>/cognito/user-pool-id`, `/avila-labs/<env>/cognito/user-pool-arn`, `/avila-labs/<env>/cognito/issuer-url` and `/avila-labs/<env>/cognito/domain` (the hostname of the active managed-login domain). The rule file `${AVILA_REPOS_ROOT}/cdk-platform-infra/.claude/rules/cdk-python.md` forbids renaming or removing a published parameter without updating its consumers first.
- **`web-subscriptions`** owns what exists only because the web exists: the Amplify Hosting apps, their custom-domain associations, the `/api/*` proxy rule and the association of the platform's web ACL. Its stack **publishes** `/avila-labs/<env>/web/landing/amplify-app-id`, `/avila-labs/<env>/web/subscriptions/amplify-app-id`, `/avila-labs/<env>/web/landing/url` and `/avila-labs/<env>/web/subscriptions/url`, and **reads**, each behind a flag that is off until the producer exists, `/avila-labs/<env>/bff-subscriptions/api-url` (published by `bff-web`; enables the proxy rule and `WEB_API_URL`) and `/avila-labs/<env>/waf/amplify-web-acl-arn` (published by platform infrastructure in `us-east-1`; enables the WAF-association stack). In dev it also reads two plain `String` parameters created by hand, `/avila-labs/dev/web/dev-user-web-username` and `/avila-labs/dev/web/dev-user-web-password`, for Amplify basic auth (behind `basicAuth.enabled`). The parameter names are declared once, in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts`, and asserted by `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/web-stack.test.ts` and `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/web-waf-stack.test.ts`. It reads no Cognito parameter, no DNS parameter (Amplify finds the zone by name in the same account) and owns no Cognito resource.
- **`bff-web`** (registered in [`repos.md`](../repos.md); an empty directory, no code) will own the **web entry** of the API and the web's Cognito client. It reads `/avila-labs/<env>/web/subscriptions/url` to set that client's callback and logout URLs and publishes `/avila-labs/<env>/bff-web/api-url` — the web's `environments.ts` still reads the pre-rename name `/avila-labs/<env>/bff-subscriptions/api-url` (see _Exceptions_). It reads `svc-identity`'s `identities` table (ARN from SSM) on every login and invokes `svc-identity`'s `Register` (function ARN from SSM) on an unknown `sub` ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)).
- **`svc-identity`, `svc-person`, `svc-organizations`** (planned, one repository each — [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)) publish the ARNs of the tables other repositories may read — `/avila-labs/<env>/identity/identities-table-arn`, `/avila-labs/<env>/organizations/memberships-table-arn`, `/avila-labs/<env>/organizations/organizations-table-arn` — and `svc-identity` publishes `/avila-labs/<env>/identity/register-function-arn`. Both API entries' authorizers read those tables with read-only grants; nobody but the owner writes them. `svc-subscriptions` and `svc-billing` follow the same shape when they exist ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)). Domain events (`person.created`, `organization.created`, `billing.*`, …) travel on the platform event bus that `cdk-platform-infra` owns and publishes (`/avila-labs/<env>/events/bus-arn`, planned).

**The definitive ownership table (target, fixed on 2026-09-24).** The team's views assign every piece of the target architecture to the repository whose lifecycle it shares. The web's Cognito client belongs to `bff-web`: the login is completed by `lambda-auth` there with a **confidential** client, so the public client an earlier version of the web stack created — and the `/avila-labs/<env>/web/cognito/client-id` parameter it published — were **removed from the web code** on 2026-09-24.

| Repository                                                             | Owns                                                                                                                                                                                                                                                                                                                                                                                                      |
| ---------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `cdk-platform-infra`                                                   | Route 53 zones (imported; created by hand) and the records the platform owns in them (the dev delegation, the future `auth.` alias); the Cognito User Pool and its `auth.<zone>` domain; WAF web ACLs and IP sets (`us-east-1`, CloudFront scope), including the Amplify ACL's insertion of the web API's origin header and that header's secret value; wildcard certificates; the shared SSM parameters. |
| `bff-web` (no code yet)                                                | The **web entry**: the HTTP API · web on its default `execute-api` URL (published in SSM; no CloudFront, no custom domain); `lambda-auth`; the origin and session authorizers; DynamoDB `sessions`; the KMS key that seals the login cookie and encrypts refresh tokens; the web's confidential Cognito client and its secret (a `SecureString` parameter).                                               |
| Public API entry repository (name pending)                             | The **public entry**, for the mobile app only and built with it: CloudFront + WAF for `api.<zone>` with its own origin header; the HTTP API · public; its authorizer.                                                                                                                                                                                                                                     |
| `svc-identity` (planned)                                               | The `identities` table (the Cognito `sub` → identity → person mapping), `Register`, the `person.created` consumer, Cognito provider linking on request.                                                                                                                                                                                                                                                   |
| `svc-person` (planned)                                                 | The `persons` table and `/v1/me`.                                                                                                                                                                                                                                                                                                                                                                         |
| `svc-organizations` (planned)                                          | The `organizations`, `memberships` and `invitations` tables and their routes.                                                                                                                                                                                                                                                                                                                             |
| `svc-subscriptions`, `svc-billing` (planned, with the first paid plan) | The `subscriptions` table, the plan catalogue and limits; the `billing` table, the payment engine's secrets, checkout and webhooks ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)).                                                                                                                                                                                               |
| Business domain repositories (one per domain, names pending)           | The business Lambdas — each service **registers its own routes** (web API now, public API once it exists) — the Cedar policies (evaluated in-process by the Cedar library), the DynamoDB data tables of that domain.                                                                                                                                                                                      |
| `web-subscriptions`                                                    | The Amplify apps and their domains; the association of the platform's WAF web ACL; the `/api/*` proxy rule; the session middleware.                                                                                                                                                                                                                                                                       |

The table is the source for the `Repo / where it lives` column of [`architecture/system-landscape.md`](../architecture/system-landscape.md) and for the entries in [`repos.md`](../repos.md).

Reading is done with the CDK `StringParameter.valueForStringParameter` helper, which becomes a CloudFormation parameter resolved at deploy time: `cdk synth` needs no AWS credentials, and a missing parameter fails `cdk deploy` with a clear error instead of silently deploying a wrong value. The one secret in the code today — the GitHub token Amplify needs to connect to the repository — is a **Secrets Manager** secret named `avila-labs/github/amplify-access-token`, referenced through a CloudFormation dynamic reference in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/constructs/amplify-next-app.ts` so the value never appears in a template, in Git, or in CI logs ([`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md)). It predates the decision to keep secrets in Parameter Store and is the recorded exception under _Exceptions_.

The production release workflow is a third consumer: it reads `/avila-labs/prod/web/<app>/amplify-app-id` to know which Amplify app to release, which is why the parameter paths are a public interface rather than an implementation detail.

## Rules and Conventions

Enforceable constraints for any repository that deploys infrastructure in the avila-labs accounts:

- **Ownership follows lifecycle.** A resource is created by the repository whose lifecycle it shares. Shared identity, DNS, WAF rule sets and certificates belong to `cdk-platform-infra`; a consumer creates only what would disappear if the consumer disappeared (its hosting apps, its domain associations, its WAF _association_ — not the ACL). A repository never creates a resource that another repository also depends on. The ownership table above is the reference for the target; a new piece is placed by the same test.
- **Shared values go through SSM Parameter Store**, as `String` parameters named `/avila-labs/<env>/<area>/<name>` — for example `/avila-labs/dev/dns/zone-id`. `<env>` is `dev` or `prod`; `<area>` names the owning concern (`dns`, `cognito`, `waf`, `acm`, `web`, `bff-web`, …). The path is written inline where the parameter is created and pinned by an exact-name test in the owning repository.
- **Secrets go through SSM Parameter Store as `SecureString` parameters**, under the same naming scheme `/avila-labs/<env>/<area>/<name>` — decided on 2026-09-24 — and are read at **runtime** by the role of the component that needs them (a Lambda, an SSR compute role), never copied into `String` parameters, environment variables or templates. It follows that the **web client's Cognito secret** is a `SecureString` parameter owned by `bff-web`, which is also where it is rotated. Each entry's **origin-header secret** follows the same rule, with one caveat. The web entry's value is written into the Amplify web ACL, so it is owned by `cdk-platform-infra` and read at runtime by `bff-web`'s authorizers. Whether CloudFormation can resolve it into the ACL from a `SecureString` is ADR-007's open item 7. **No new Secrets Manager secret is created**; the one that exists is the exception recorded below.
- **Four kinds of contract value, all under the same naming scheme.** `String` parameters for identifiers,
  URLs and names; **table ARNs** (`/avila-labs/<env>/<area>/<table>-table-arn`) for a read-only
  cross-repository read backed by an IAM grant — a stack boundary is not a data boundary; **function ARNs**
  (`/avila-labs/<env>/<area>/<operation>-function-arn`) for a synchronous call to an owner's operation
  (`lambda:InvokeFunction`), used sparingly and never per request; and the **platform event bus**
  (published by `cdk-platform-infra`) for domain events — published from the owning table's DynamoDB stream
  through an EventBridge Pipe, never by application code — and consumed idempotently behind a queue with
  retries and a dead-letter queue; no service attaches to another service's stream. A repository never writes to another repository's table; a write that belongs
  elsewhere is a function call or an event ([`patterns/dynamodb-table-per-entity.md`](dynamodb-table-per-entity.md)).
- **Never CloudFormation exports across repositories.** `Fn::ImportValue` locks the exporting stack while any importer exists and blocks independent deployment; it is not used between repositories.
- **Read at deploy time, not at synth time.** Consumers resolve SSM values through CloudFormation parameters so that `cdk synth` runs without credentials in CI and a missing producer fails loudly at `cdk deploy`.
- **Every repository documents its contract**: what it reads and what it publishes, in one place in its own infrastructure code, and that surface is summarised in its `repos/<repo>/CONTEXT.md` here.
- **Parameter paths are a public interface.** Renaming or removing one is a breaking change for every consumer and is treated as such (coordinated across repositories, never silently).
- **No secrets in Amplify environment variables.** Anyone with access to build artefacts can read them; a server-side secret is a `SecureString` parameter read at runtime through an Amplify SSR compute role.
- **Every stack is tagged** `Project`, `Environment` and `ManagedBy` so cost and inventory can be attributed per repository and environment.
- **A consumer must state the producer it depends on** and the order of first deployment when a circular DNS or certificate dependency exists — see the first-rollout order in [`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md).

## Exceptions

- **The Amplify GitHub token stays in Secrets Manager** (`avila-labs/github/amplify-access-token`, consumed as a CloudFormation dynamic reference). It was created before the Parameter-Store decision and CloudFormation resolves it at deploy time, not at runtime; whether an `ssm-secure` dynamic reference is accepted for the Amplify app's access token has not been verified, so the exception stands until it is. No further Secrets Manager secret is added on its account.
- **The DEV basic-auth credentials are plain `String` parameters** (`/avila-labs/dev/web/dev-user-web-username`, `/avila-labs/dev/web/dev-user-web-password`), created by hand and read at deploy time by `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`: `AWS::Amplify::Branch` does not accept a `SecureString` reference for `BasicAuthConfig`, and Amplify returns the credentials through its own API to anyone who can read the app, so a `SecureString` would protect nothing. They gate a non-public dev site, not a production secret.
- **The hosted zones are not created by any stack** — they were created by hand and are imported by ID ([ADR-011](../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md)); ownership by lifecycle still applies to every record inside them.
- **The web's proxy parameter carries the pre-rename repository name.** `bff-subscriptions` became `bff-web` on 2026-09-29; `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` still reads `/avila-labs/<env>/bff-subscriptions/api-url`, while `bff-web` will publish `/avila-labs/<env>/bff-web/api-url`. The web renames its parameter (and the assertion in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/test/web-stack.test.ts`) before `webApi.enabled` is switched on; until then the two names are recorded here so nobody publishes under the old one.

The bootstrap-time shortcut of creating a platform parameter by hand while `cdk-platform-infra` has not published it is an interim step, not an exception to the rule: the parameter keeps the same name and the platform repository takes ownership of it when its stack lands (the DNS parameters are already platform-owned; the Cognito, ACM and WAF ones are still to come).

## Related Decisions

- [ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md): establishes this pattern — SSM for shared values, ownership by lifecycle, no cross-repository CloudFormation exports.
- [ADR-001](../decisions/ADR-001-separate-aws-accounts-per-environment.md): the `<env>` segment exists because dev and prod are separate accounts with separate parameter namespaces.
- [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md): the Cognito parameters this pattern carries, and why the web client moves to the API repository.
- [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md): the origin header between each entry and its HTTP API — inserted by the Amplify WAF (web) or CloudFront (mobile), validated by the authorizers; its secret stored under the rules above.
- [ADR-011](../decisions/ADR-011-hosted-zones-created-by-hand-imported-by-id.md): the zones are the one platform resource created outside code; their ID and name are published through this contract.
