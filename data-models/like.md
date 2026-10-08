---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-10-05
status: needs-review
tags: [data-model, like, reaction, kudos]
related_docs:
  [
    data-models/README.md,
    data-models/kudo.md,
    data-models/high-five.md,
    data-models/kudo-ranking.md,
    glossary/kudos.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    flows/react-to-kudo.md,
  ]
---

# Data Model: Like

> `status` is `needs-review`: AI-drafted on 2026-09-30 from
> [BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md); no code exists yet. Awaiting a
> named human's curation (ADR-015).

## Business Definition

A member's free "me gusta" on a kudo. Anyone in the organization — the kudo's sender and recipient
included — can like a kudo once and remove the like at any time. A like costs no quota and counts in no
ranking of people; it counts only in the most-liked kudos ranking. It is deliberately a different entity
from a [high five](high-five.md), which carries weight and rules.

## Key Fields

| Field             | Business Meaning                           | Constraints                                      |
| ----------------- | ------------------------------------------ | ------------------------------------------------ |
| `orgId`, `kudoId` | The kudo liked                             | Required; the kudo exists                        |
| `personId`        | Who liked it                               | Required; a member; one like per member and kudo |
| `valueId`         | The kudo's value, copied from it           | Required; for the most-liked ranking per value   |
| `createdAt`       | When it was given; orders "who liked this" | `YYYY-MM-DDTHH:mm:ss.sssZ`                       |

## State Lifecycle

Exists or not: created by liking, deleted by unliking.

## Business Rules

- At most one like per member and kudo — enforced by the key, not by a check.
- Adding or removing it updates the kudo's `likeCount` in the same transaction, and the most-liked
  ranking asynchronously.

## Relationships

| Related Entity | Relationship | Business Meaning        |
| -------------- | ------------ | ----------------------- |
| Kudo           | belongs to   | The kudo liked          |
| Membership     | given by     | The member who liked it |

## Where It Lives

Owned by `svc-kudos` (planned repository), in the DynamoDB table `likes` (partition key
`orgId#kudoId`, sort key `personId`, the local secondary index `byCreatedAt`), as decided in
[ADR-015](../decisions/ADR-015-kudos-service-and-tables.md).
