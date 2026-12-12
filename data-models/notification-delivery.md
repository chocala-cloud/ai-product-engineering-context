---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-11-23
status: needs-review
tags: [data-model, notifications, deliveries, email, ses, idempotency, target]
related_docs:
  [
    decisions/ADR-019-notifications-module-command-queue-ses.md,
    data-models/README.md,
    flows/deliver-notification.md,
    integrations/amazon-ses.md,
  ]
---

# Data Model: Notification delivery

> `status` is `needs-review`, and this model is **target**: AI-drafted on 2026-11-23 from
> [ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md) decision 7; no code exists.
> Awaiting a named human's curation (ADR-015). When the two disagree, the ADR decides.

## Business Definition

A delivery is the record of one notification the platform sent, such as one invitation email. It
exists so that a repeated command is never sent twice and so that anyone can tell whether the email
arrived, bounced or was marked as spam. It does not hold the recipient's address: the producer's own
record, such as the invitation, holds it.

## Key Fields

| Field             | Business Meaning                                          | Constraints                               |
| ----------------- | --------------------------------------------------------- | ----------------------------------------- |
| `requestId`       | The command's idempotency key, such as the `invitationId` | Key; written under `attribute_not_exists` |
| `orgId`           | The organization the notification belongs to              | Required                                  |
| `type`            | The notification type, such as `member.invitation`        | Required                                  |
| `status`          | Where the delivery stands (below)                         | Required                                  |
| `sesMessageId`    | SES's identifier for the sent email                       | Once sent                                 |
| `attempts`        | How many times sending was tried                          | —                                         |
| timestamps, `ttl` | When it was created and last changed; expiry              | Removed after 90 days                     |

## State Lifecycle

1. **pending** — the dispatcher recorded the command before sending.
2. **sent** — SES accepted it.
3. **delivered**, **bounced** or **complained** — what SES reported afterwards.
4. **failed** — SES rejected it permanently, or the template failed to render.

## Business Rules

- One delivery per idempotency key; a second command with the same key is skipped.
- A bounced or complaining address goes to SES's account-level suppression list.
- No email address or message body is stored.

## Relationships

| Related Entity | Relationship   | Business Meaning                                  |
| -------------- | -------------- | ------------------------------------------------- |
| Invitation     | records, by id | The invitation email, keyed by its `invitationId` |

## Where It Lives

Owned by the notifications module of `cdk-modulith-core`, in the table `deliveries` (key `requestId`,
TTL of 90 days), written by `dispatch` and updated by `track-delivery`.
