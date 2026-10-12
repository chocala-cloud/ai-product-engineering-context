---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-10-12
status: needs-review
risk_status: mitigated
severity: low
owner: "@avila-labs-dev/platform"
tags: [risk, deployment, cdk, amplify, github-actions, verified]
related_docs:
  [
    risks/README.md,
    infrastructure/ci-cd-github-actions.md,
    infrastructure/frontend-hosting-amplify.md,
    infrastructure/aws-accounts-and-environments.md,
    decisions/ADR-005-prod-releases-via-deploy-prod-branch.md,
  ]
---

# The delivery pipeline to AWS has never been executed end to end — verified: it has run

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24, updated 2026-09-27 from the live
> AWS accounts; awaiting a named human's curation (ADR-015). Verify every claim below before relying
> on it.
>
> Updated on 2026-10-12 from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`) and `cdk-platform-infra` AVL-2 plus its unmerged branch `feat/AVL-3-cognito-setup` (declared the standard by the author): environment-slug names, the Amplify alpha L2 rebuild without the `/api/*` proxy, the wildcard certificate, the GitHub Free release gates; deployed state read from both accounts that day. AI-drafted; verify before relying on it (ADR-015).

When this risk was raised, everything that ships `web-subscriptions` to AWS — the CDK stack per account, the Amplify Hosting build, the DEV infrastructure workflow and the PROD release workflow — existed as code and passed every offline check, but nothing had run against a real account. **Observed on 2026-09-27 from both AWS accounts:** `ChocalaWeb-dev` (`UPDATE_COMPLETE`) and `ChocalaWeb-prod` (`UPDATE_COMPLETE`, termination protection on) exist beside `Platform-dev` and `Platform-prod` (`CREATE_COMPLETE`, protection on in prod) and a `CDKToolkit` bootstrap in `eu-west-1` and `us-east-1` of each account; the four Amplify apps have succeeded builds — three on `main` in dev (the last for commit `e0b3dd3`), two `RELEASE` jobs on `deploy-prod` per prod app, matching the two tags `v0.1.0` and `v0.1.1`; the OIDC provider and the deploy roles `GitHubAvilaLabsDev_WebSubscriptions_Deploy` and `GitHubAvilaLabsProd_WebSubscriptions_Deploy` exist with the expected trust; the SSM contract is published in both accounts. The first real runs surfaced exactly the class of problem this risk predicted — the pnpm layout Amplify needs, the token scopes, deploy keys, the first build not starting, the unavailable approval step, the certificate settings — all fixed in the six commits between the base and HEAD `e0b3dd3` and recorded in [`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md) and [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md).

- **Risk (residual):** The GitHub side (workflow run logs, the environments) was not read — it needs a signed-in `gh` session; the AWS evidence shows the outcome of the runs, and CloudTrail shows which identity performed each action (see [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md)). The platform's deploys are manual, so a change there has no pipeline to prove it. On 2026-10-12 every stack was recreated under the environment-slug names (`ChocalaWeb-<env-slug>`, `Platform-<env-slug>`, `PlatformGlobal-<env-slug>`); the new Amplify apps built and released successfully that day (Amplify API), so the pipeline evidence carries over to them.
- **Impact:** Low. The infrastructure documents describe observed state.
- **Mitigation / owner:** Resolved for the web; kept in the register until the curator raises the infrastructure documents from `needs-review`. The platform's own deploy workflow is tracked in [`infrastructure/ci-cd-github-actions.md`](../infrastructure/ci-cd-github-actions.md). Owner: the platform custodian.
