---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-23
status: needs-review
risk_status: open
severity: low
owner: "@chocala-cloud/platform"
tags: [risk, cognito, managed-login, invitations, ux]
related_docs:
  [risks/README.md, flows/invite-and-join.md, integrations/amazon-cognito.md]
---

# Cognito managed login may ignore `login_hint` on its sign-up screen, so the invited email is not pre-filled

> `status` is `needs-review`: AI-drafted on 2026-11-23 from the AVL-46 research; awaiting a named
> human's curation (ADR-015).

When an invited person opens their link, `lambda-auth` sends them to Cognito managed login's sign-up
screen ([`flows/invite-and-join.md`](../flows/invite-and-join.md) step 6). Passing `login_hint` with the
invited email would pre-fill it and steer the person to register with the address the invitation will
check. Cognito's documentation lists `login_hint` on the authorize endpoint, but a question on AWS
re:Post reports that managed login does not honour it. Nobody has tried it on this pool.

- **Risk:** The sign-up screen shows an empty email field, and the person registers with another
  address.
- **Impact:** The acceptance is refused because the verified email is not the invited one. The person
  must sign out and register again, which costs a signup at the very first contact.
- **Mitigation / owner:** Prove `login_hint` on the DEV pool with the first invitation ticket. If it is
  ignored, the `/invite/<token>` page shows the invited address before sending the person to sign up,
  and the refusal screen offers to sign in with the right one. Owner: platform.

## Sources

- Amazon Cognito developer guide —
  [the authorize endpoint](https://docs.aws.amazon.com/cognito/latest/developerguide/authorization-endpoint.html).
- AWS re:Post —
  [Cognito managed login doesn't seem to support login_hint](https://repost.aws/questions/QUeQyjJvFRSbeCwq2NS5rBMg/cognito-managed-login-doesn-t-seem-to-support-login-hint).
