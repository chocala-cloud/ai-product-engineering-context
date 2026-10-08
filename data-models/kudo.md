---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-10-05
status: needs-review
tags: [data-model, kudo, recognition, kudos]
related_docs:
  [
    data-models/README.md,
    data-models/value.md,
    data-models/like.md,
    data-models/high-five.md,
    data-models/comment.md,
    data-models/quota-usage.md,
    data-models/membership.md,
    glossary/kudos.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    flows/send-kudos.md,
  ]
---

# Data Model: Kudo

> `status` is `needs-review`: AI-drafted on 2026-09-30 from
> [BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md) and
> [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md); no code exists yet. Awaiting a named
> human's curation (ADR-015).

## Business Definition

A permanent, public recognition that one member of an organization (the sender) gives another member of
the same organization (the recipient) for one of the organization's values, with a message. Sending one
message to several colleagues creates one kudo per recipient. A kudo is the unit the feed shows, the
thing others like, high-five and comment on, and — with high fives — what the rankings of people count.
Vocabulary: [`glossary/kudos.md`](../glossary/kudos.md).

## Key Fields

| Field                                        | Business Meaning                                                    | Constraints                                                                   |
| -------------------------------------------- | ------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| `orgId`                                      | The organization the kudo belongs to                                | Required; from the authorizer context only                                    |
| `kudoId`                                     | The kudo's identity; also its creation time (a ULID orders by time) | Required; ULID; immutable                                                     |
| `fromPersonId`                               | The sender                                                          | Required; a member of `orgId`                                                 |
| `toPersonId`                                 | The recipient                                                       | Required; a member of `orgId`; different from the sender                      |
| `valueId`                                    | The value it recognises                                             | Required; an `active` value of `orgId` when sent                              |
| `message`                                    | Why the recipient is recognised                                     | Required                                                                      |
| `sendId`                                     | Groups the kudos created by one send to several recipients          | Optional; ULID                                                                |
| `likeCount`, `highFiveCount`, `commentCount` | How many likes, high fives and comments it has                      | Maintained in the same transaction as the reaction or comment; never negative |
| `createdAt`                                  | When it was sent                                                    | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                    |

## State Lifecycle

None. A kudo exists from the moment it is sent and never changes, except its three counters.

## Business Rules

- Never edited, never deleted.
- Sending to N recipients creates N kudos and consumes N of the sender's quota, all or nothing; at most
  98 recipients per send ([`flows/send-kudos.md`](../flows/send-kudos.md)).
- Sender and recipient are members of the organization and are different persons.
- The kudo's `toPersonId` and `valueId` are copied by its high fives (and `valueId` by its likes); the copy
  is safe because the kudo is immutable.
- It counts once as `given` for the sender and once as `received` for the recipient, in every ranking
  window of its creation time, total and for its value.

## Relationships

| Related Entity | Relationship | Business Meaning                          |
| -------------- | ------------ | ----------------------------------------- |
| Organization   | belongs to   | Every kudo is in exactly one organization |
| Membership     | from / to    | Sender and recipient are members of it    |
| Value          | recognises   | Exactly one of the organization's values  |
| Like           | has many     | Free reactions                            |
| High five      | has many     | Members joining the recognition           |
| Comment        | has many     | Replies                                   |

## Where It Lives

Owned by `svc-kudos` (planned repository), in the DynamoDB table `kudos` — partition key `orgId`, sort key
`kudoId`, with indexes for received, given, received per value, given per value and feed per value — as decided in
[ADR-015](../decisions/ADR-015-kudos-service-and-tables.md), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md).
