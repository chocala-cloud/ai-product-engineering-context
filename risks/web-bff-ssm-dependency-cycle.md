---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-20
status: needs-review
risk_status: mitigated
severity: low
owner: "@avila-labs-dev/platform"
tags: [risk, ssm, contracts, deploy-order, environments]
related_docs:
  [
    risks/README.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
  ]
---

# `web-subscriptions` and `cdk-bff-subscriptions` depend on each other through SSM

> `status` is `needs-review`: AI-drafted from the code on 2026-11-16; awaiting a named human's curation
> (ADR-015).

**Status on 2026-11-20: mitigated.** AVL-13 (`cdk-bff-subscriptions#16`) derives the callback (`https://app.<zone>/api/auth/callback`) and logout (`https://<zone>`) URLs from `cdk-platform-infra`'s `dns/zone-name`, so the BFF reads nothing from `web-subscriptions`. The URLs now assume the web keeps its custom domain and the `app` prefix; if it fell back to Amplify's default domain, Cognito would reject the redirect.

The two repositories each read a parameter the other publishes, so neither can be deployed first in an
empty account:

- **`web-subscriptions` reads the BFF's `api-url`**, for its `/api/*` rewrite and `WEB_API_URL`
  (`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`).
- **`cdk-bff-subscriptions` reads the web apps' `url` parameters**, for the Cognito callback and logout
  URLs (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_data_stack.py`).

- **Risk:** Creating a new environment (staging, a preview, disaster recovery) needs a multi-pass deploy
  in a remembered order.
- **Impact:** Slow, error-prone environment bootstrap.
- **Mitigation / owner:** Derive the callback and logout URLs in the BFF from the zone name that
  `cdk-platform-infra` already publishes, plus the `app` prefix convention. The BFF then no longer reads
  anything from the web.
