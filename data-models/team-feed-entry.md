---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-11-23
status: needs-review
tags: [data-model, team-feed, kudos, read-model, streams, target]
related_docs:
  [
    decisions/ADR-018-teams-and-team-feed.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    data-models/README.md,
    data-models/team.md,
    data-models/kudo.md,
  ]
---

# Data Model: Team feed entry

> `status` is `needs-review`, and this model is **target**: AI-drafted on 2026-11-23 from
> [ADR-018](../decisions/ADR-018-teams-and-team-feed.md) decision 5; no code exists. Awaiting a named
> human's curation (ADR-015). When the two disagree, the ADR decides.

## Business Definition

A team's feed shows the kudos its members received, by the teams they belonged to when each kudo was
given. Each entry says "this kudo belongs to this team's feed". It is a read model: nobody writes it
directly, and it can be rebuilt from the kudos.

## Key Fields

| Field                   | Business Meaning                                          | Constraints                       |
| ----------------------- | --------------------------------------------------------- | --------------------------------- |
| `orgTeamId`             | The organization and team (`orgId#teamId`)                | Partition key                     |
| `kudoId`                | The kudo, a ULID, so the feed sorts newest first          | Sort key                          |
| `valueId`, `orgValueId` | The kudo's value and the organization value it counts for | Copied, to filter a page by value |

## State Lifecycle

An entry is written when a kudo is inserted, one per team in the kudo's `toTeamIds`, and deleted when
the kudo is removed, as when a member who never joined is deleted.

## Business Rules

- Only the `index-team-feed` stream consumer writes it; puts and deletes are idempotent by key.
- A team's feed is `Query` on `orgTeamId`, newest first, then `BatchGetItem` on `kudos`.
- It trails the kudo by a moment, so a screen that just gave a kudo may show it optimistically.

## Relationships

| Related Entity | Relationship | Business Meaning             |
| -------------- | ------------ | ---------------------------- |
| Kudo           | indexes      | One entry per recipient team |
| Team           | belongs to   | The feed it makes up         |

## Where It Lives

Owned by `svc-kudos`, the kudos module of `cdk-modulith-core`, in the table `teamKudos`
(`orgTeamId` / `kudoId`), written by `index-team-feed` from the `kudos` stream.
