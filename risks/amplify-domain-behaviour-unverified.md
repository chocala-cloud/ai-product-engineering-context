---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-09-27
status: needs-review
risk_status: mitigated
severity: low
owner: "@avila-labs-dev/platform"
tags: [risk, amplify, dns, route53, certificates, cognito, custom-domain]
related_docs:
  [
    risks/README.md,
    infrastructure/frontend-hosting-amplify.md,
    infrastructure/dns-hosted-zones.md,
    integrations/amazon-cognito.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
  ]
---

# Custom-domain behaviour in Amplify is unverified across accounts — verified on both accounts

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24, updated 2026-09-27 from the live
> AWS accounts; awaiting a named human's curation (ADR-015). Verify every claim below before relying
> on it.

Custom domains (`chocala.cloud` in production, `dev.chocala.cloud` in DEV, `app.` prefix for the subscriptions app) were kept off behind the `domain.enabled` flag in `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/config/environments.ts` until the hosted zones existed, because the stack relies on two behaviours of Amplify Hosting the author could only infer from documentation, plus an ordering constraint across repositories imposed by Cognito. **Observed on 2026-09-27 from the Amplify and Route 53 APIs of both accounts:** all four domain associations (`dev.chocala.cloud`, `app.dev.chocala.cloud`, `chocala.cloud` with its `www` sub-domain, `app.chocala.cloud`) are `AVAILABLE` with certificate type `AMPLIFY_MANAGED`; each hosted zone holds the apex and `app.` alias records to CloudFront plus the ACM validation CNAMEs Amplify wrote; every host resolves from public resolvers and answers over HTTPS (`200` in prod, `301` from `www` to the apex, `401` in dev behind basic auth). So (1) Amplify did create the records and the certificate in the same-account zone from a CloudFormation-created association — after one fix on the first domain deploy, the removal of the explicit `certificateSettings` (commit `981e6fb`) — and (2) two domains in two accounts of the same region triggered no cross-account verification.

- **Risk (residual):** Only (3): Cognito's `auth.<zone>` custom domain needs the apex A record before `cdk-platform-infra` creates it; the record exists in both zones now, so the constraint binds only a fresh account.
- **Impact:** None for the current accounts.
- **Mitigation / owner:** Resolved; kept in the register for the record and for the `auth.*` rollout note in [`infrastructure/frontend-hosting-amplify.md`](../infrastructure/frontend-hosting-amplify.md). Owner: the platform custodian.
