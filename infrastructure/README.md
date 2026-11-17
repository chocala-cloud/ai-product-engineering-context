# Infrastructure — arc42 §7 (Deployment)

Deployment topology, environments, and runtime services (clusters, databases, queues, gateways, schedulers). Describes the agreed/implemented deployment.

- One subject per file. Use [`_template.md`](_template.md).
- **Reference live config to its source** — never copy environment values, endpoints, or secrets ([ADR-013](../methodology/ADR-013-content-origin.md)).
- Keep it at the Container/Deployment altitude ([ADR-003](../methodology/ADR-003-c4-model.md)); per-service internals belong in `repos/<service>/CONTEXT.md`.

## Documents

- [AWS accounts and environments](aws-accounts-and-environments.md) — the two AWS accounts (dev, prod) in `eu-west-1`, the stacks each repository deploys per account (`ChocalaWeb-<env-slug>`; `Platform-<env-slug>`, `PlatformGlobal-<env-slug>`, `PlatformAuth-<env-slug>`), SSO profiles and the GitHub environments that map onto them.
- [DNS: the hosted zones and the dev delegation](dns-hosted-zones.md) — `chocala.cloud` (prod) and `dev.chocala.cloud` (dev), created by hand and imported by `cdk-platform-infra`; the NS delegation, the registrar, which repository writes which record.
- [Frontend hosting on Amplify](frontend-hosting-amplify.md) — the four Amplify Hosting apps, the build spec and its pnpm hoisting, custom domains (on), DEV basic auth, and the remaining rollout order with `cdk-platform-infra`.
- [AWS architecture](aws-architecture.md) — the AWS services deployed today and, in a separate diagram, the target agreed in the ADRs and BDRs; only AWS services and the runtime calls between them.
- [The serverless backend](serverless-backend.md) — the stacks of `cdk-platform-infra`, `cdk-modulith-core` and `cdk-bff-subscriptions`, their Lambda artifacts, the cross-repository deploy order and who deploys each (AVL-5).
- [CI/CD with GitHub Actions](ci-cd-github-actions.md) — the three `web-subscriptions` workflows (CI, Deploy DEV, Deploy PROD), OIDC to AWS, the `deploy-prod` branch, the tag ruleset that gates production, the platform's CI-only workflow with local deploys, and since AVL-5 the BFF's CI and deploy workflows (the modulith has none).
