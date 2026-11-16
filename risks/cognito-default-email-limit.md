---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-16
status: needs-review
risk_status: open
severity: high
owner: "@avila-labs-dev/platform"
tags: [risk, cognito, email, ses, launch-blocker]
related_docs: [risks/README.md, integrations/amazon-cognito.md]
---

# Cognito sends email with its default sender, whose daily cap is below production needs

> `status` is `needs-review`: AI-drafted from the code on 2026-11-16; awaiting a named human's curation
> (ADR-015).

Both environments set `ses_email_enabled=False`
(`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py`). The user pool therefore sends
sign-up confirmations and password recoveries through Cognito's default email
(`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_auth_stack.py`). The stack already supports
SES; only the switch is off.

AWS describes the default option's daily limit as below what typical production environments need.
Secondary sources give 50 messages a day; check the account's quota. SES itself starts in a **sandbox**
that only delivers to verified addresses until production access is granted.

- **Risk:** On launch day, or after the first campaign, sign-ups stop receiving confirmation emails.
- **Impact:** Users cannot finish registering or recover their accounts. It blocks the launch.
- **Mitigation / owner:** Before launch:
  - turn `ses_email_enabled` on in production;
  - request SES production access for the account;
  - watch Cognito's email-limit errors.

  References: [Email settings for Cognito user pools](https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-email.html);
  [Integrate SES with a Cognito user pool](https://aws.amazon.com/premiumsupport/knowledge-center/cognito-user-pool-ses-integration/).
