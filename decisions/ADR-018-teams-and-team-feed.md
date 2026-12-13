---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-12-13
status: proposed
authors: []
tags:
  [
    teams,
    members,
    organizations,
    kudos,
    feed,
    values,
    dynamodb,
    streams,
    free-plan,
    limits,
  ]
related_docs:
  [
    business-decisions/BDR-005-mvp-first-steps.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-009-authorization-with-cedar-policies.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    patterns/dynamodb-table-per-entity.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
  ]
---

# ADR-018: Teams group members inside an organization; a kudo records its recipient's teams when given, and each team's feed is indexed from the kudos stream

**Status:** Proposed
**Date:** 2026-11-21 (revised 2026-11-22 and 2026-12-11)
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-11-21 from [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decisions 3, 4
> and 9, and from the author's choice that members are known by a `memberId`
> ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 15). A named human must own this
> record — verify every claim and fill **Authors** — before it is accepted (ADR-015). No code exists.
>
> **Revised on 2026-11-22 for AVL-46** (still `proposed`), from the author's answer that day: **on the
> free plan an organization has one team** (decision 7; open item 2 closed). More teams belong to the paid
> plan ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 8, revised that day).
>
> **Revised on 2026-12-11 for AVL-46** (still `proposed`), from the author's decisions of 2026-12-10 and
> 2026-12-11:
>
> - **Members are persons** ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)): `teamMembers` is keyed by the member's `personId`, and the routes name
>   it (decisions 1 and 2).
> - **The teams limit arrives with the plan**: the subscriptions module ships before teams, so the limit is
>   the organization's copy from `subscription.changed`, like the people limit, and no static default is
>   kept (decision 7).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).

## Overview

A **team** is a named group of members inside an organization, such as Platform or HR, and a member may
belong to several. Teams live in `svc-organizations`, beside the members they group. A kudo records the
teams its recipient belongs to at the moment it is given, so a team's feed shows the kudos its members
received while they were in it, and never changes afterwards. That feed is a small table in `svc-kudos`,
filled from the kudos table's stream. Teams narrow what the feed shows and which values a kudo may use;
they never limit who can be recognised.

## Motivation / Context

[BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decided what teams are for the MVP:

- they group members and narrow the feed; a member may belong to several (decision 3);
- a team's feed shows the kudos its members received, by the teams they belonged to when each kudo was
  given (decision 3);
- an administrator adds a member with their teams, one by one or from a CSV (decision 4);
- teams have no roles of their own in the MVP (decision 3);
- on the paid plan, teams define values aligned with organization values (decision 9).

[ADR-012](ADR-012-organizations-resolved-by-authorizers.md) knows organizations, members (by `memberId`
from 2026-11-21, by `personId` since 2026-12-11) and memberships; [ADR-015](ADR-015-kudos-service-and-tables.md) indexes kudos by
recipient, giver and value. Nothing groups members, and no index answers "the kudos received by this
team's members".

Two obvious shapes do not work:

- **An index on `kudos` by team.** A recipient in two teams puts the kudo in two feeds, and an index key
  holds one value.
- **Writing the team feed in the send transaction.** A send to N recipients already takes 2 + N of
  DynamoDB's 100 transaction actions (ADR-015 decision 3).

## Decision

1. **Teams belong to `svc-organizations`**, beside the members they group
   ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 15), in two tables:

   | Table         | Partition key / sort key                  | Attributes                       |
   | ------------- | ----------------------------------------- | -------------------------------- |
   | `teams`       | `orgId` / `teamId`                        | `name`, `createdAt`, `updatedAt` |
   | `teamMembers` | `orgTeamId` (`orgId#teamId`) / `personId` | `createdAt`                      |

   A member's teams are also kept on the member, as the set `teamIds`, so that reading a member returns
   them. Adding a member to a team writes the `teamMembers` item and adds the id to `teamIds` in one
   transaction; removing does the reverse. `teamMembers` lists a team's members; `teamIds` answers a
   member's teams.

2. **Routes are organization-scoped** and served by the organizations module's single HTTP function
   ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md)):
   - create, rename and list teams (`POST /v1/teams`, `PATCH /v1/teams/{teamId}`, `GET /v1/teams`);
   - list a team's members, and add or remove one (`GET /v1/teams/{teamId}/members`,
     `PUT` and `DELETE /v1/teams/{teamId}/members/{personId}`).

   Adding a member takes its teams in the same request (ADR-012 decision 11). Writes are for
   administrators and reads for every member, decided by Cedar
   ([ADR-009](ADR-009-authorization-with-cedar-policies.md)). The `orgId` comes only from the authorizer
   context, and every key begins with it.

3. **Teams never limit recognition.** A kudo can go to any `INVITED` or `ACTIVE` member, in any team or
   none ([BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md) rule 1).

4. **A kudo records its recipient's teams when it is given.** `send-kudos` already reads the recipients'
   member items before its transaction (ADR-015 decision 3, read-only through the ARN published in SSM).
   It copies each recipient's `teamIds` onto that recipient's kudo as `toTeamIds`. A later change to the
   member's teams never moves an existing kudo.

5. **Each team's feed is `teamKudos`, in `svc-kudos`, indexed from the kudos stream.**

   | Table       | Partition key / sort key                | Attributes              |
   | ----------- | --------------------------------------- | ----------------------- |
   | `teamKudos` | `orgTeamId` (`orgId#teamId`) / `kudoId` | `valueId`, `orgValueId` |

   It is written and read as follows:

   - A stream consumer, **`index-team-feed`**, writes one item per team in `toTeamIds` when a kudo is
     inserted, and deletes them when the kudo is removed (the kudos of a deleted member, ADR-015).
   - Puts and deletes are idempotent by key, so a retried record needs no deduplication table.
   - Reading a team's feed is `Query teamKudos` on `orgTeamId`, newest first (the sort key is a ULID),
     then `BatchGetItem kudos`.
   - Filtering a team's feed by a value filters that page on the copied `valueId`. A dedicated index waits
     for a measured need.

6. **Team values live with the other values**, in `svc-kudos`'s `values` table, with their `teamId` and the
   organization value they are aligned with ([ADR-015](ADR-015-kudos-service-and-tables.md), amended
   2026-11-21). `svc-kudos` learns a member's teams only from the `teamIds` of the members it already reads.

7. **On the free plan an organization has one team** (decided 2026-11-22). The `organizations` item
   counts its teams in `teamCount` ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md)
   decision 5). Creating a team is one transaction:
   - the `teams` item, under `attribute_not_exists`;
   - `ADD teamCount 1` on the organization, conditioned on `attribute_not_exists(teamCount) OR
teamCount < :maxTeams`.

   A failed condition answers `409` with `plan_limit`, so the screen can offer the paid plan. The limit is
   the organizations module's local copy of the plan's entitlement, kept like the people limit
   ([ADR-014](ADR-014-subscriptions-and-billing-boundary.md) decision 6). _Since 2026-12-11_ the
   subscriptions module ships before teams, so `maxTeams` is copied from `subscription.changed` like
   `maxPeople`, and creating a team fails while it is missing; the static default 1 is no longer needed.
   _Confirmed on 2026-12-13:_ `maxTeams` is one of the plan's `entitlements` in the catalogue module (1 on
   the free plan), which the subscriptions module copies into the subscription. Deleting a team, when decided (open
   item 1), subtracts 1 in the same transaction. A count of `teams` items cannot be a write condition,
   which is why the counter exists.

## Alternatives Considered

### Alternative A: An index on `kudos` by the recipient's team

- **Description:** The kudo carries one team, and a GSI on it serves the team feed.
- **Pros:** No extra table or consumer.
- **Cons:** A member in several teams belongs to several feeds; a GSI key holds one value.
- **Rejected because:** BDR-005 lets a member belong to several teams.

### Alternative B: Write the team feed in the send transaction

- **Description:** `send-kudos` writes the `teamKudos` items with the kudos.
- **Pros:** The team feed is consistent at once.
- **Cons:** Each recipient adds one action per team to a transaction already at 2 + N of 100 actions.
- **Rejected because:** It would lower the 98-recipient cap by an amount that depends on the teams.

### Alternative C: Compute the team feed on read

- **Description:** Query the kudos received by each member of the team (`byRecipient`) and merge.
- **Pros:** No new data.
- **Cons:** One query per member for every page, and it shows a member's kudos from before they joined
  the team.
- **Rejected because:** It costs in proportion to the team's size and contradicts BDR-005 decision 3.

### Alternative D: Teams in `svc-kudos`

- **Description:** Teams are a kudos concept and live with the kudos tables.
- **Pros:** The team feed and the teams sit in one module.
- **Cons:** Teams group members and are managed with them (a member is added with its teams in one
  request), so their writes would cross modules.
- **Rejected because:** The roster's owner, `svc-organizations`, owns its groups.

## Risk Assessment — ITsec

- **Information impacted:** team names and who belongs to each team, inside one organization. No new
  personal data.
- **Trust principles at risk:** Confidentiality between organizations.
- **Risk rating:** LOW.
- **Mitigation:** the `orgId` comes only from the authorizer context and every key begins with it
  ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 7).

## Consequences

### Positive

- A team's feed is one query and one batch read, whatever the team's size.
- Attribution never changes: a kudo stays in the feeds of the teams its recipient had when it was given.
- The send transaction keeps its size and its 98-recipient cap.

### Negative

- The team feed is eventually consistent: a kudo reaches it shortly after the organization's feed.
- A member's teams are kept twice, in `teamMembers` and in `teamIds`, written together in one transaction.
- One more table and one more stream consumer in `svc-kudos`.

### Constraints Introduced

- Only `svc-organizations` writes `teams` and `teamMembers`; a member's `teamIds` and its `teamMembers`
  items change together, in one transaction.
- Teams narrow the feed and the values a kudo may use; they never limit who can be recognised.
- A kudo's teams (`toTeamIds`) are fixed when it is given and never recomputed.
- Only `index-team-feed` writes `teamKudos`, from the kudos stream; no use case writes it directly.
- The number of teams is limited by `teamCount` on the organization, conditioned in the transaction that
  creates a team; on the free plan the limit is one. Teams are never counted by querying `teams`.

## Open items before acceptance

1. **Deleting a team**: what happens to its team values on the paid plan, to its feed, and to its
   members' `teamIds`. Renaming a team is a plain update.
2. ~~Whether the free plan limits the number of teams~~ — decided on 2026-11-22: one team (decision 7).

## Next Steps

- Merge with BDR-005 (AVL-43).
- Plan the code per repository with `ctx-plan-feature`: the teams routes in the organizations module, and
  `teamKudos` with `index-team-feed` in the kudos module.

## References

- [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) — teams, members and the values by plan.
- [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) — organizations, members (`personId`) and
  memberships.
- [ADR-015](ADR-015-kudos-service-and-tables.md) — the kudos tables, the send transaction and the
  streams.
- [`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md) — the data-modelling
  rules the tables follow.
- Target descriptions drafted from this record on 2026-11-23:
  [`data-models/team.md`](../data-models/team.md) and
  [`data-models/team-feed-entry.md`](../data-models/team-feed-entry.md).
- Sources from the AVL-46 research: AWS Database blog —
  [Implement resource counters with Amazon DynamoDB](https://aws.amazon.com/blogs/database/implement-resource-counters-with-amazon-dynamodb)
  (`teamCount`, decision 7); Lambda developer guide —
  [batch failure reporting for DynamoDB streams](https://docs.aws.amazon.com/lambda/latest/dg/services-ddb-batchfailurereporting.html)
  (`index-team-feed`); feeds, third-party — Stream,
  [fan-out](https://getstream.io/blog/fan-out-activities-followers/) (a team's feed written on fan-out,
  decision 5).
