---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-12-11
status: proposed
authors: []
tags:
  [
    notifications,
    email,
    ses,
    sqs,
    invitations,
    templates,
    idempotency,
    rate-limiting,
    deliveries,
    eventbridge,
    modulith,
  ]
related_docs:
  [
    business-decisions/BDR-005-mvp-first-steps.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    patterns/communication-across-boundaries.md,
    patterns/dynamodb-table-per-entity.md,
  ]
---

# ADR-019: Notifications are a module of their own: other modules send it typed commands through its SQS queue, and it delivers email through SES at a controlled rate, recording every delivery

**Status:** Proposed
**Date:** 2026-11-22 (revised 2026-11-23, 2026-12-07 and 2026-12-11)
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-11-22 for AVL-46 from the author's approval of that day. The design was compared
> with four alternatives in the AVL-46 research. A named human must own this record — verify every claim
> and fill **Authors** — before it is accepted (ADR-015). No code exists.
>
> **Revised on 2026-11-23** (still `proposed`): production has had SES production access since
> 2026-11-21, so decision 9 no longer asks for it; a higher sending rate waits for bulk imports.
>
> **Revised on 2026-12-07** (still `proposed`): open item 2 records that the app speaks Spanish and
> English since AVL-52, so the first template has both locales.
>
> **Revised on 2026-12-11 for AVL-46** (still `proposed`), from the author's decision of that day
> ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)): **a new account's invitation is sent by Cognito**, with a temporary password, and this module
> sends the invitations of people who already have an account (decision 8). The `invitation-emails`
> consumer chooses the channel.

## Overview

Every email the product sends, starting with the member invitation of
[BDR-005](../business-decisions/BDR-005-mvp-first-steps.md), goes through one module, `notifications`,
in `cdk-modulith-core`. Other modules never call SES. A module sends notifications a typed command
through its SQS queue. A single dispatcher reads the queue at a rate SES accepts, picks the template for
the notification type, records the delivery so a repeated message is not sent twice, and sends it
through SES. SES then reports deliveries, bounces and complaints through EventBridge, and the module
records them too.

## Motivation / Context

- **The invitation email had no working path.**
  [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 11 sends the link from the
  `invitations` stream, but that stream only carries `tokenHash`: the clear token exists only in the
  link, so no stream consumer could build it. ADR-012 decision 11, amended on 2026-11-22, derives the
  token so its owner can rebuild it. This record decides where the email goes from there.
- **More modules will send email.** Invitations come first (one by one, the end of the product tour,
  and, on the paid plan, bulk imports of thousands of rows). Notifications about kudos follow. Each
  module calling SES on its own would repeat templates, retries and bounce handling, and they would
  compete for the same account sending rate without coordinating.
- **SES limits the rate.** An account sends at most its quota of messages per second and answers
  `Throttling` above it. A bulk import writes invitations much faster than that.
- **What exists.** SES with DKIM, SPF and DMARC is in `cdk-platform-infra` (AVL-26). It publishes no SSM
  parameter for the identity yet, and DEV is still in the SES sandbox. Amazon Pinpoint's support ended
  on 2026-10-30, and AWS points email to SES.
- **Rules already in force.** Events carry no personal data without a recorded reason
  ([`repos/cdk-modulith-core/CONTEXT.md`](../repos/cdk-modulith-core/CONTEXT.md)); consumers read from SQS with a dead-letter queue and are
  idempotent ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decision 4);
  no Lambda function waits on another (decision 2).

## Decision

1. **`notifications` is a module of `cdk-modulith-core`**, with its own data and function stacks
   (`ModulithCoreNotificationsData` and `ModulithCoreNotifications`, per the repository's convention). It
   has no HTTP surface in the MVP. Its functions are the event consumers `dispatch` and `track-delivery`
   ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decision 1).
2. **Commands arrive through its queue.** The queue is SQS standard, encrypted, with a dead-letter
   queue after five receives, an alarm on that queue, and a visibility timeout of at least six times the
   function timeout. The module publishes the queue's ARN and URL in SSM
   ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)), and each producer's role gets
   `sqs:SendMessage` on it and nothing else. A command carries `id`, `type`, `version`, `orgId`,
   `correlationId`, an `idempotencyKey`, the `recipient` (`email`, `locale`) and the template's `data`.
3. **Commands may carry what the email needs, including a secret link; the platform bus never does.**
   A command has one consumer and needs back-pressure, which a queue gives. The platform bus is for
   facts that interest several modules, and an event on it lands in every matching rule and in the
   archive. Notifications that react to domain facts later, such as a kudo received, subscribe to the bus
   with rules of their own and reach the same dispatcher; those events carry identifiers, never
   secrets.
4. **One SES template per notification type and locale**, such as `member-invitation-es`, versioned in
   the repository and deployed by CDK. The dispatcher only fills the template's variables.
5. **`dispatch` sends at a rate SES accepts.** It reads batches of ten with the event source's maximum
   concurrency, starting at two, and reports partial batch failures. For each command it:
   - puts a `deliveries` item under `attribute_not_exists(requestId)`, where `requestId` is the
     command's `idempotencyKey`, and skips the command if the item exists;
   - calls SES `SendEmail` with the template, the module's configuration set and the tags `requestId`
     and `type`;
   - returns a `Throttling` answer to the queue as a failed item, so it is retried later;
   - marks a permanent rejection as `failed`, without retrying it.
6. **Every delivery is tracked.** The configuration set publishes sends, deliveries, bounces,
   complaints, rejections and rendering failures to EventBridge. A rule of the module sends them through
   SQS to `track-delivery`, which updates the `deliveries` item found by the `requestId` tag. Bounces and
   complaints go to the account-level suppression list, so SES does not retry those addresses.
7. **`deliveries`** (key `requestId`) holds `orgId`, `type`, `status` (`pending`, `sent`, `delivered`,
   `bounced`, `complained`, `failed`), `sesMessageId`, `attempts` and timestamps, with a TTL of 90 days.
   It stores no email address: the producer's own record, such as the invitation, holds it.
8. **Invitations are the first producer.** `invitation-emails`, a consumer in the organizations module,
   reads the `invitations` stream. For each new pending invitation it rebuilds the link from the
   invitation's identifier (ADR-012 decision 11, amended on 2026-11-22) and sends the command
   `member.invitation`, with the `invitationId` as its idempotency key. One-by-one invitations, the
   tour's and, on the paid plan, imported ones all take this path. _Since 2026-12-11_ ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md) decision 3)
   it does so only for an invitee whose account has already been used; an account that has never signed
   in receives Cognito's invitation instead, resent with a new temporary password, whose content a
   custom-message trigger builds with our link. Those messages are outside `deliveries`.
9. **SES is a platform contract.** `cdk-platform-infra` publishes the SES identity's ARN and the sender
   address in SSM, and the module reads them. DEV stays in the sandbox and reaches only verified
   addresses. Production has had production access since 2026-11-21, at 50,000 emails a day
   ([`risks/cognito-default-email-limit.md`](../risks/cognito-default-email-limit.md)). A higher sending
   rate is requested with bulk imports, on the paid plan
   ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6i).
10. **The in-app channel comes later**, as a second channel of the same dispatcher: an inbox per member
    and AWS AppSync Events. It gets its own ADR with the first real-time screen (ADR-017 decision 7).

### Monitoring

The module's dashboard shows the queue's age and depth, the dead-letter queue's depth, SES throttles,
and the counts by `deliveries` status. The dead-letter queue and the bounce and complaint rates alarm.

## Alternatives Considered

### Alternative A: Each module sends its own email

- **Description:** organizations' stream consumer calls SES directly; later modules do the same.
- **Pros:** No new module before the first email.
- **Cons:** Templates, retries and bounce handling repeat per module, and nothing coordinates the
  account's sending rate.
- **Rejected because:** Email is a capability every module will need, and the rate is shared.

### Alternative B: One Step Functions execution per notification

- **Description:** Each email is a workflow with steps to render, send and retry.
- **Pros:** A visual history per email.
- **Cons:** Every email pays for several state transitions, and a workflow controls the rate no better
  than a queue with bounded concurrency. AWS notes that Step Functions adds unnecessary complexity
  where no complex orchestration is needed.
- **Rejected because:** A queue gives retries, back-pressure and a dead-letter queue for less. Step
  Functions stays for the bulk import, which is a real multi-step process.

### Alternative C: The platform bus as the only input

- **Description:** Producers publish facts, and notifications builds every email from events.
- **Pros:** The loosest coupling between producers and notifications.
- **Cons:** The invitation link is a bearer secret; on the bus it would reach the archive and any
  matching rule.
- **Rejected because:** Commands that carry secrets need a private channel. The bus remains the input for
  notifications driven by facts without secrets (decision 3).

### Alternative D: Amazon Pinpoint

- **Description:** Managed templates and campaigns.
- **Pros:** Less to build.
- **Cons:** AWS ended Pinpoint's support on 2026-10-30 and recommends SES for email.
- **Rejected because:** It is no longer an option.

## Risk Assessment — ITsec

- **Information impacted:** recipients' email addresses and invitation links, which are bearer secrets,
  in queue messages.
- **Trust principles at risk:** Confidentiality, Privacy.
- **Risk rating:** LOW.
- **Mitigation:** encrypted queues; a short retention on the dead-letter queue; no message body in logs
  (the logger redacts it); `deliveries` stores no address; invitation links are single-use and expire in
  seven days, and a resend voids the previous link (ADR-012 decision 11).

## Consequences

### Positive

- One place owns templates, the sending rate, retries, bounces and future channels.
- A bulk import cannot overload SES: the queue absorbs it and drains at the account's rate.
- A repeated message is never sent twice, and every email's fate is queryable.

### Negative

- One more module before the first invitation can be sent.
- Producers depend on the command's schema, a versioned contract.
- Emails from a large import take minutes, not seconds.

### Constraints Introduced

- Only the notifications module calls SES to send email; other modules send it commands.
- Commands reach notifications only through its SQS queue; a command that carries a secret never travels
  on the platform bus.
- Every command carries an `idempotencyKey`, and notifications sends at most one email per key, enforced
  by a conditional put in `deliveries`.
- Email content comes only from SES templates versioned in the repository; the dispatcher fills
  variables and never builds bodies in code.
- `deliveries` stores no email address.
- The dispatcher's concurrency is bounded at the event source, and SES `Throttling` is retried through
  the queue, never in a loop inside the function.

## Open items before acceptance

1. **How a bounce reaches the members screen**: the web reading `deliveries` through a route of
   notifications, or notifications publishing `notification.bounced` for organizations to mark the
   invitation. Decided with that screen.
2. **Locales and copy** of the first template. Since AVL-52 the app speaks Spanish, first, and English,
   and each person keeps a `locale`, so `member-invitation` needs `es` and `en`. Still open: which
   locale an invitation uses while the invitee has no person yet, the inviter's or one the
   administrator picks. Since 2026-12-11 the same question applies to Cognito's invitation, whose trigger
   receives the language as client metadata.
3. **SES tenants** per organization, to isolate sending reputation, once customers send in volume.

## References

- [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) — invitations, the tour and bulk import.
- [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) — members, invitations and the derived
  token (decision 11).
- [ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) — consumers, no chains,
  and real-time push (decisions 2, 4 and 7).
- AWS — [Maximum concurrency for Amazon SQS as an event source](https://aws.amazon.com/blogs/compute/introducing-maximum-concurrency-of-aws-lambda-functions-when-using-amazon-sqs-as-an-event-source);
  [SES sending quotas](https://docs.aws.amazon.com/ses/latest/dg/manage-sending-quotas.html);
  [SES events in EventBridge](https://aws.amazon.com/about-aws/whats-new/2024/06/amazon-ses-publishes-email-sending-events-eventbridge);
  [SES account-level suppression list](https://docs.aws.amazon.com/ses/latest/DeveloperGuide/sending-email-suppression-list.html);
  [Amazon Pinpoint end of support](https://docs.aws.amazon.com/pinpoint/latest/userguide/migrate.html);
  [Orchestrating Lambda functions with Step Functions](https://docs.aws.amazon.com/lambda/latest/dg/with-step-functions.html).
- More AWS sources from the AVL-46 research:
  [Requesting an increase to SES sending quotas](https://docs.aws.amazon.com/ses/latest/DeveloperGuide/manage-sending-quotas-request-increase.html)
  (the rate for bulk imports); [SES tenants](https://docs.aws.amazon.com/ses/latest/dg/tenants.html)
  (open item 3); AWS Messaging blog —
  [Building a scalable messaging API with AWS End User Messaging and SES](https://aws.amazon.com/blogs/messaging-and-targeting/building-a-scalable-messaging-api-with-aws-end-user-messaging-and-ses)
  (one dispatcher behind a queue); Lambda developer guide —
  [How Lambda scales with SQS](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-scaling.html).
- Target descriptions drafted from this record on 2026-11-23:
  [`flows/deliver-notification.md`](../flows/deliver-notification.md),
  [`data-models/notification-delivery.md`](../data-models/notification-delivery.md) and
  [`integrations/amazon-ses.md`](../integrations/amazon-ses.md).
