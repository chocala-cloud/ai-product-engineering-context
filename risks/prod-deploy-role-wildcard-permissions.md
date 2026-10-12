---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-10-12
status: needs-review
risk_status: mitigated
severity: low
owner: "@avila-labs-dev/platform"
tags: [risk, iam, least-privilege, github-actions, production]
related_docs:
  [
    risks/README.md,
    decisions/ADR-006-github-actions-oidc-to-aws.md,
    infrastructure/ci-cd-github-actions.md,
    infrastructure/aws-accounts-and-environments.md,
  ]
---

# The production deploy role's Amplify grant is scoped to the `deploy-prod` branch, not to the two app IDs

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24, updated 2026-09-27 from the live
> IAM policy; awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.
>
> Updated on 2026-10-12 from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`) and `cdk-platform-infra` AVL-2 plus its unmerged branch `feat/AVL-3-cognito-setup` (declared the standard by the author): environment-slug names, the Amplify alpha L2 rebuild without the `/api/*` proxy, the wildcard certificate, the GitHub Free release gates; deployed state read from both accounts that day. AI-drafted; verify before relying on it (ADR-015).

The IAM role that `${AVILA_REPOS_ROOT}/web-subscriptions/.github/workflows/deploy-prod.yml` assumes through OIDC — `GitHubAvilaLabsProd_WebSubscriptions_Deploy` — needs, besides the `sts:AssumeRole` on the CDK bootstrap roles, three extra actions for the Amplify release step: `amplify:StartJob`, `amplify:GetJob` and `ssm:GetParameter`. When this risk was raised, the recorded plan granted them on `Resource: "*"` because the Amplify app IDs did not exist before the first deploy. **Read from the prod account on 2026-09-27**, the role's single inline policy `cdk-deploy` is narrower than that plan: `sts:AssumeRole` on the `cdk-hnb659fds-*` bootstrap roles; the two Amplify actions on `arn:aws:amplify:eu-west-1:<account>:apps/*/branches/deploy-prod` and `…/apps/*/branches/deploy-prod/jobs/*`; `ssm:GetParameter` on `arn:aws:ssm:eu-west-1:<account>:parameter/avila-labs/prod/web/*`. The app IDs have since moved to `/avila-labs/production/web-subscriptions/…` (AVL-2, then the environment slug in AVL-4), and `${AVILA_REPOS_ROOT}/web-subscriptions/infra/README.md` lists `ssm:GetParameter` on `/avila-labs/production/web-subscriptions/*` as a prerequisite of the first release after AVL-4. The author updated the policy to `ssm:GetParameter` on `/avila-labs/production/web-subscriptions/*` (stated on 2026-10-12; not read from IAM in this session); the release after it (`v0.1.2`) shows three successful prod Amplify jobs per app. No managed policy is attached. What remains a wildcard is the **app ID** segment: the role can start a release on the `deploy-prod` branch of any Amplify app in the account — today exactly the two web apps.

- **Risk (residual):** A misused production workflow run could start a `deploy-prod` release on a future Amplify app in the same account that is not the web's. It cannot touch other branches, other SSM paths or anything outside CloudFormation's bootstrap roles.
- **Impact:** Low while the two web apps are the only Amplify apps in the prod account; least privilege ([ADR-006](../decisions/ADR-006-github-actions-oidc-to-aws.md)) is realised at branch granularity.
- **Mitigation / owner:** Mitigated by the branch scoping observed. Optional tightening: replace the `*` app-ID segment of those ARNs with the two concrete app IDs (published in SSM under `/avila-labs/production/web-subscriptions/chocala-web-<app>-production/amplify-app-id`); mandatory if another Amplify app ever lands in the prod account. Owner: the platform custodian.
