---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-20
status: needs-review
risk_status: mitigated
severity: medium
owner: "@avila-labs-dev/platform"
tags: [risk, cognito, app-client, sessions, removal-policy]
related_docs:
  [
    risks/README.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    integrations/amazon-cognito.md,
  ]
---

# The web's Cognito app client is not protected against replacement

> `status` is `needs-review`: AI-drafted from the code on 2026-11-16; awaiting a named human's curation
> (ADR-015).

**Status on 2026-11-20: mitigated.** AVL-12 (`cdk-bff-subscriptions#17`) gives the app client `RemovalPolicy.RETAIN`, and its logical ID was already pinned by a test. `RETAIN` keeps the client when the stack is deleted; it does not stop a replacement, so the pinned logical ID and the rule against changing `GenerateSecret` or `UserPoolId` remain the guard. The branding and the client secret keep `DESTROY`.

The confidential app client lives in `cdk-bff-subscriptions`, which is the right owner: the token handler
is the OAuth client. But it is created without `RemovalPolicy.RETAIN`, and no test pins its logical ID
(`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_data_stack.py`).

Replacing it gives a new client ID and a new secret. The refresh tokens stored in `sessions` belong to the
old client, so every session fails its next hourly revalidation. Managed-login branding is attached to the
client, so it goes too.

- **Risk:** A renamed construct, a refactor or a recreated stack logs every user out and resets the login
  page's branding.
- **Impact:** Every user is logged out at once, with no data loss.
- **Mitigation / owner:** Set `RemovalPolicy.RETAIN` on the client, and add a template test that pins its
  logical ID. Owner: whoever owns `cdk-bff-subscriptions`.
