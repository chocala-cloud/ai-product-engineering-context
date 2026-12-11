---
type: flow
scope: system-wide
section_path: arc42/§6-runtime
last_updated: 2026-11-23
status: needs-review
tags:
  [notifications, email, ses, sqs, eventbridge, idempotency, deliveries, target]
related_docs:
  [
    decisions/ADR-019-notifications-module-command-queue-ses.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    flows/invite-and-join.md,
    data-models/notification-delivery.md,
    integrations/amazon-ses.md,
  ]
---

# Flow: Deliver a notification — a module's command becomes one email through SES, recorded once

> `status` is `needs-review`, and this flow is **target**: it describes the agreed design of 2026-11-22
> ([ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md)). The notifications module
> has no code; the SES identity exists in `cdk-platform-infra` (AVL-26). AI-drafted on 2026-11-23 from
> the AVL-46 research; awaiting a named human's curation (ADR-015).

## Summary

When a module needs to email someone, it sends the notifications module a typed command through its
SQS queue. A single dispatcher reads the queue at a rate SES accepts, records the delivery so that a
repeated message is never sent twice, fills the template for the notification type and locale, and
sends the email through SES. SES then reports through EventBridge whether the email was delivered,
bounced or marked as spam, and the module records that too. The first producer is the organizations
module, which emails member invitations ([`flows/invite-and-join.md`](invite-and-join.md)).

## Actors

- A producer module: organizations' `invitation-emails` today.
- The notifications module: its queue, `dispatch` and `track-delivery`.
- Amazon SES and the account's default EventBridge bus
  ([`integrations/amazon-ses.md`](../integrations/amazon-ses.md)).
- The recipient's mailbox.

## Repositories Involved

| Repository           | Role in this flow                                                                     |
| -------------------- | ------------------------------------------------------------------------------------- |
| `cdk-modulith-core`  | The producer's consumer, and the notifications module: queue, functions, `deliveries` |
| `cdk-platform-infra` | The SES identity (DKIM, SPF, DMARC) and, still to add, its ARN and sender in SSM      |

## Preconditions

- The producer's role has `sqs:SendMessage` on the notifications queue, whose ARN and URL are in SSM.
- The template for the type and locale is deployed, for example `member-invitation-es`.
- DEV delivers only to addresses verified in the SES sandbox.

## Step-by-Step Flow

1. **The producer sends a command.** For a member invitation, `invitation-emails` reads a new pending
   invitation from the `invitations` stream, rebuilds the link, and sends `member.invitation` to the
   queue with `id`, `type`, `version`, `orgId`, `correlationId`, the `idempotencyKey` (the
   `invitationId`), the `recipient` (`email`, `locale`) and the template's `data` (organization name,
   inviter's name, link). The command may carry the secret link because it has one consumer; the
   platform bus never carries it (ADR-019 decisions 2, 3 and 8).
2. **`dispatch` takes a batch.** It reads up to ten messages, with the event source's maximum
   concurrency at two to start with (decision 5).
3. **It records the delivery once.** For each command it puts a `deliveries` item under
   `attribute_not_exists(requestId)`, the `requestId` being the idempotency key. If the item exists,
   the command was already handled and is skipped.
4. **It sends.** It calls SES `SendEmail` with the template, the module's configuration set and the
   tags `requestId` and `type`, and records `sesMessageId` and `status: sent`.
   - SES answers `Throttling`: the message returns to the queue as a failed batch item and is retried
     later.
   - SES rejects it permanently: the delivery is marked `failed` and not retried.
5. **SES delivers the email** to the recipient's mailbox.
6. **SES reports the outcome.** The configuration set publishes sends, deliveries, bounces, complaints,
   rejections and rendering failures to the account's default EventBridge bus. A rule of the module
   sends them through SQS to `track-delivery` (decision 6).
7. **`track-delivery` updates the record.** It finds the `deliveries` item by the `requestId` tag and
   sets `delivered`, `bounced` or `complained`. SES's account-level suppression list keeps a bounced or
   complaining address from being mailed again.
8. **A message that fails five times** moves to the dead-letter queue, and an alarm fires. Once the cause
   is fixed, a redrive returns the messages to the queue; none is lost.

## Data Exchanged

| Step | Contract                                     | Data (business level)                          | Auth context                     |
| ---- | -------------------------------------------- | ---------------------------------------------- | -------------------------------- |
| 1    | the notifications queue (ARN and URL in SSM) | the command, with recipient and template data  | producer role, `sqs:SendMessage` |
| 3, 7 | `deliveries` (notifications' own table)      | `requestId` → status, `sesMessageId`, attempts | notifications' functions         |
| 4    | SES `SendEmail` with a template              | template name, variables, tags                 | notifications' role              |
| 6    | SES events on the default bus → rule → SQS   | delivery outcome, tags                         | EventBridge rule                 |

## Edge Cases and Error Handling

- **The same command twice** (a producer retry or a redelivered message): the conditional put of step 3
  fails, and nothing is sent again.
- **SES throttling**: back-pressure through the queue; the dispatcher's concurrency bounds the rate.
- **A bounce or a complaint**: recorded on the delivery. How the members screen shows a bounced
  invitation is ADR-019 open item 1.
- **A template fails to render**: SES reports a rendering failure, recorded as `failed`.
- **Personal data**: `deliveries` stores no email address, and the logger redacts message bodies.

## Related Decisions

- [ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md): the module, its queue, the
  dispatcher, templates and deliveries.
- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decisions 1,
  2 and 4: consumers apart from the HTTP function, no function waiting on another, idempotent
  consumers behind SQS.
- [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 11: the derived
  invitation link the first command carries.

## Sources

- AWS Compute blog —
  [Maximum concurrency for Amazon SQS as an event source](https://aws.amazon.com/blogs/compute/introducing-maximum-concurrency-of-aws-lambda-functions-when-using-amazon-sqs-as-an-event-source).
- Lambda developer guide —
  [How Lambda scales with SQS](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-scaling.html).
- SES developer guide —
  [Sending quotas](https://docs.aws.amazon.com/ses/latest/dg/manage-sending-quotas.html) and
  [the account-level suppression list](https://docs.aws.amazon.com/ses/latest/DeveloperGuide/sending-email-suppression-list.html);
  AWS What's New —
  [SES publishes email sending events to EventBridge](https://aws.amazon.com/about-aws/whats-new/2024/06/amazon-ses-publishes-email-sending-events-eventbridge).
- Powertools for AWS Lambda (Python) —
  [Idempotency](https://docs.aws.amazon.com/powertools/python/latest/utilities/idempotency/).
