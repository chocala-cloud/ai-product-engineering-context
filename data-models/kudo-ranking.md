---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-09-30
status: needs-review
tags: [data-model, ranking, leaderboard, top-kudos, likes, kudos]
related_docs:
  [
    data-models/README.md,
    data-models/kudo.md,
    data-models/like.md,
    data-models/member-ranking.md,
    glossary/kudos.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-015-kudos-service-and-tables.md,
  ]
---

# Data Model: Kudo ranking

> `status` is `needs-review`: AI-drafted on 2026-09-30 from
> [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md); no code exists yet. Awaiting a named
> human's curation (ADR-015).

## Business Definition

The most-liked kudos of an organization, for one ranking window, in total or for one value: "the most
liked kudos of September". A kudo belongs to the window of its creation and is ranked by all its likes,
even those that arrive later. It is a different thing from a [member ranking](member-ranking.md) — it
orders kudos, not people — and it is the only ranking where likes count.

## Key Fields

| Field       | Business Meaning                              | Constraints                                           |
| ----------- | --------------------------------------------- | ----------------------------------------------------- |
| `boardKey`  | Which ranking: organization, window and value | Required; e.g. `org_ACME#2026-09#ALL`; value or `ALL` |
| `kudoId`    | The kudo ranked                               | Required                                              |
| `likeCount` | Likes of the kudo                             | Required; never negative                              |

## State Lifecycle

None; counters follow likes and unlikes.

## Business Rules

- Every like and every unlike updates 10 records: 5 windows × total/the kudo's value.
- The window is the kudo's creation time, read from its ULID — no date is copied.
- Written only by the rankings consumer, asynchronously and idempotently; read as top-N by `likeCount`,
  then the kudos themselves in one batch read.

## Relationships

| Related Entity | Relationship | Business Meaning                |
| -------------- | ------------ | ------------------------------- |
| Kudo           | ranks        | One record per kudo and ranking |
| Like           | counts       | Each like adds one              |

## Where It Lives

Owned by `svc-kudos` (planned repository), in the DynamoDB table `topKudos` (partition key `boardKey`, sort
key `kudoId`, index `byLikes` for the top-N), written by `update-stats` from the `likes` stream, as
decided in [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md).
