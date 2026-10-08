---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-10-05
status: needs-review
tags: [data-model, ranking, leaderboard, member-stats, kudos]
related_docs:
  [
    data-models/README.md,
    data-models/kudo.md,
    data-models/high-five.md,
    data-models/kudo-ranking.md,
    glossary/kudos.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-015-kudos-service-and-tables.md,
  ]
---

# Data Model: Member ranking

> `status` is `needs-review`: AI-drafted on 2026-09-30 from
> [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md); no code exists yet. Awaiting a named
> human's curation (ADR-015).

## Business Definition

A precomputed count of how many kudos a member gave or received in one organization, for one ranking
window, in total or for one value — high fives included, counted exactly as kudos. Ordered by that count,
the records of one ranking are the leaderboard: "who gave the most kudos this quarter", "who received the
most _Ownership_ kudos this year". It is derived data: it can be rebuilt from kudos and high fives.

## Key Fields

| Field       | Business Meaning                                        | Constraints                                                                                     |
| ----------- | ------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `boardKey`  | Which ranking: organization, window, metric and value   | Required; e.g. `org_ACME#2026-Q3#received#val_OWN`; metric `given` · `received`; value or `ALL` |
| `personId`  | The member ranked                                       | Required                                                                                        |
| `kudoCount` | Kudos plus high fives given or received in that ranking | Required; never negative                                                                        |

## State Lifecycle

None; counters only go up with kudos and high fives, and down with undone high fives.

## Business Rules

- Every kudo and every high five updates 20 records: 5 windows × given/received × total/its value.
- Windows are taken from the item's time — the kudo's creation, the high five's `createdAt` — so undoing a
  July high five in September subtracts from July.
- Written only by the rankings consumer, asynchronously (seconds), idempotently; read as top-N ordered by
  `kudoCount`.
- A member's received count may exceed their kudo cards by the high fives; the interface explains it.

## Relationships

| Related Entity | Relationship | Business Meaning                          |
| -------------- | ------------ | ----------------------------------------- |
| Kudo           | counts       | One given, one received                   |
| High five      | counts       | As a kudo from its giver to the recipient |
| Value          | per          | Rankings exist per value and in total     |

## Where It Lives

Owned by `svc-kudos` (planned repository), in the DynamoDB table `memberStats` (partition key `boardKey`,
sort key `personId`, index `byKudoCount` for the top-N), written by `update-stats` from the tables'
streams, as decided in [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md).
