---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-10-05
status: needs-review
tags: [data-model, high-five, chocala, reaction, quota, kudos]
related_docs:
  [
    data-models/README.md,
    data-models/kudo.md,
    data-models/like.md,
    data-models/quota-usage.md,
    data-models/member-ranking.md,
    glossary/kudos.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    flows/react-to-kudo.md,
  ]
---

# Data Model: High five

> `status` is `needs-review`: AI-drafted on 2026-09-30 from
> [BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md) and revised on 2026-10-04 (undo only
> within a window of seconds); no code exists yet. Awaiting a named human's curation (ADR-015).

## Business Definition

"Chócala" in the interface: a member joins a kudo's recognition. A high five **counts as one more kudo of
the same value from its giver to the kudo's recipient** in every ranking of people, and consumes 1 of the
giver's quota — but it is not a kudo card in the feed; it shows as the kudo's `highFiveCount`. It can be
undone only within 15 seconds of being given, for a mistaken tap; after that it is permanent. It is a
different entity from a [like](like.md), which is free and weightless.

## Key Fields

| Field             | Business Meaning                                                                              | Constraints                                                     |
| ----------------- | --------------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| `orgId`, `kudoId` | The kudo joined                                                                               | Required; the kudo exists                                       |
| `personId`        | Who gave the high five (the _giver_ in rankings)                                              | Required; a member; neither the kudo's sender nor its recipient |
| `toPersonId`      | The kudo's recipient, copied from it                                                          | Required; who receives the extra kudo in rankings               |
| `valueId`         | The kudo's value, copied from it                                                              | Required                                                        |
| `period`          | The quota period it consumed                                                                  | Required; e.g. `2026-10`; where an undo returns the quota       |
| `createdAt`       | When it was given; orders "who high-fived this"; opens the undo window; picks ranking windows | `YYYY-MM-DDTHH:mm:ss.sssZ`                                      |

## State Lifecycle

Exists or not: created by high-fiving; deleted only by undoing it within the window.

## Business Rules

- At most one high five per member and kudo — enforced by the key.
- Neither the kudo's sender nor its recipient may give one — enforced as a condition on the kudo in the
  same transaction.
- Consumes 1 of the giver's quota in the current period; fails when the quota is exhausted.
- Undo is possible only while `createdAt` is within 15 seconds; it returns the quota to `period`, even when the window crossed into a new period.
- In rankings it adds (and its undo subtracts) exactly what a kudo of `valueId` from `personId` to
  `toPersonId` would, in the windows of its `createdAt`.
- A member may both like and high-five the same kudo.

## Relationships

| Related Entity | Relationship | Business Meaning                       |
| -------------- | ------------ | -------------------------------------- |
| Kudo           | belongs to   | The kudo joined                        |
| Membership     | given by     | The member who joined                  |
| Quota usage    | consumes     | One unit of the giver's current period |

## Where It Lives

Owned by `svc-kudos` (planned repository), in the DynamoDB table `highFives` (partition key
`orgId#kudoId`, sort key `personId`, the local secondary index `byCreatedAt` to list the givers by date), as decided in
[ADR-015](../decisions/ADR-015-kudos-service-and-tables.md).
