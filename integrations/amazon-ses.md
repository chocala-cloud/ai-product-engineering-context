---
type: integration
scope: system-wide
section_path: arc42/§3-context
last_updated: 2026-11-23
status: needs-review
tags: [ses, email, notifications, cognito, dkim, dmarc, sandbox, invitations]
related_docs:
  [
    decisions/ADR-019-notifications-module-command-queue-ses.md,
    flows/deliver-notification.md,
    flows/invite-and-join.md,
    integrations/amazon-cognito.md,
    risks/cognito-default-email-limit.md,
  ]
---

# Integration: Amazon SES — the email the platform sends

> `status` is `needs-review`. The identity and Cognito's use of it were read from the code of
> `cdk-platform-infra` on 2026-11-23; the notifications module's use is **target**
> ([ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md), no code). AI-drafted;
> awaiting a named human's curation (ADR-015).

## Summary

Amazon SES sends every email the platform sends. Today that is Cognito's own email: sign-up codes and
password recovery, sent through SES since AVL-26. Target: the notifications module of
`cdk-modulith-core` sends the product's emails through it too, starting with member invitations, and
records each delivery ([`flows/deliver-notification.md`](../flows/deliver-notification.md)). No other
module calls SES.

## Authentication

- **The identity is the environment's domain**, verified through its public hosted zone, with DKIM
  records written by CDK, the MAIL FROM domain `mail.<zone>` and a DMARC record with `p=quarantine`
  (`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_auth_stack.py`).
- **Cognito** sends from `no-reply@<zone>` through that identity when the environment's
  `ses_email_enabled` is on, which it is in both environments
  (`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/config/environments.py`).
- **notifications** (target) will call SES with its own role, granted to send from that identity only.
  The identity's ARN and the sender address are not in SSM yet; `cdk-platform-infra` publishes them
  before the module's first deploy (ADR-019 decision 9).

## Endpoints Used

| Operation                                          | Used by                | Purpose                                                    |
| -------------------------------------------------- | ---------------------- | ---------------------------------------------------------- |
| Cognito's SES email setting                        | Cognito (built)        | Verification codes and password recovery                   |
| `SendEmail` with a template                        | notifications (target) | One email per command, with the type's template and locale |
| Configuration set event destination to EventBridge | notifications (target) | Sends, deliveries, bounces, complaints, rejections         |
| Account-level suppression list                     | SES itself             | Never mail again an address that bounced or complained     |

## Data Mapping

| SES side                              | Platform side                                         |
| ------------------------------------- | ----------------------------------------------------- |
| Template `member-invitation-<locale>` | the command `member.invitation` and its `data`        |
| Message tags `requestId`, `type`      | the `deliveries` item's key and the notification type |
| `MessageId`                           | `deliveries.sesMessageId`                             |
| Event type (delivery, bounce, …)      | `deliveries.status`                                   |

## Sync Strategy

Sending is asynchronous: producers enqueue commands and `dispatch` sends them at a bounded concurrency
(ADR-019 decision 5). Outcomes come back as events on the account's default EventBridge bus, which a
rule of the module sends through SQS to `track-delivery` (decision 6).

## Known Limitations

- **DEV is in the SES sandbox**: it delivers only to verified addresses, which matters when testing
  invitations.
- **Production has production access** since 2026-11-21, at 50,000 emails a day
  ([`risks/cognito-default-email-limit.md`](../risks/cognito-default-email-limit.md)). Bulk imports, on
  the paid plan, may need a higher rate.
- **SES throttles above the account's per-second rate**, answering `Throttling`; the dispatcher retries
  through its queue.
- **One sending reputation for every organization.** SES tenants could isolate it per customer once they
  send in volume (ADR-019 open item 3).

## Related Decisions

- [ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md) — the notifications module
  and its use of SES.
- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6i —
  SES before launch.
- [`integrations/amazon-cognito.md`](amazon-cognito.md) — the user pool that sends through SES.

## Sources

- SES developer guide —
  [Sending quotas](https://docs.aws.amazon.com/ses/latest/dg/manage-sending-quotas.html),
  [requesting an increase](https://docs.aws.amazon.com/ses/latest/DeveloperGuide/manage-sending-quotas-request-increase.html),
  [the account-level suppression list](https://docs.aws.amazon.com/ses/latest/DeveloperGuide/sending-email-suppression-list.html)
  and [tenants](https://docs.aws.amazon.com/ses/latest/dg/tenants.html).
- AWS What's New —
  [SES publishes email sending events to EventBridge](https://aws.amazon.com/about-aws/whats-new/2024/06/amazon-ses-publishes-email-sending-events-eventbridge).
- Amazon Pinpoint user guide —
  [migrating off Pinpoint](https://docs.aws.amazon.com/pinpoint/latest/userguide/migrate.html) (why email
  goes to SES).
