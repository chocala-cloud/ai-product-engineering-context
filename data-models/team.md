---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-12-11
status: needs-review
tags: [data-model, team, organizations, members, free-plan, target]
related_docs:
  [
    business-decisions/BDR-005-mvp-first-steps.md,
    decisions/ADR-018-teams-and-team-feed.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    data-models/README.md,
    data-models/member.md,
    data-models/team-feed-entry.md,
    data-models/organization.md,
  ]
---

# Data Model: Team

> `status` is `needs-review`, and this model is **target**: AI-drafted on 2026-11-23 from
> [ADR-018](../decisions/ADR-018-teams-and-team-feed.md); no code exists. Awaiting a named human's
> curation (ADR-015). When the two disagree, the ADR decides.

## Business Definition

A team groups members inside an organization, such as Product or Platform, so the feed can be narrowed
to it and, on the paid plan, so it can have values of its own. Teams never limit recognition: a kudo can
go to any member, in any team or none. On the free plan an organization has one team.

## Key Fields

| Field                    | Business Meaning                           | Constraints                          |
| ------------------------ | ------------------------------------------ | ------------------------------------ |
| `orgId`, `teamId`        | The organization and the team's identifier | Key                                  |
| `name`                   | The team's name                            | Required; renaming is a plain update |
| `createdAt`, `updatedAt` | When it was created and last changed       | ISO 8601, UTC                        |

A member's place in a team is a `teamMembers` item (`orgTeamId` = `orgId#teamId` / `personId`, the member's key since 2026-12-11), kept in
the same transaction as the member's `teamIds`.

## State Lifecycle

A team exists from its creation. Deleting one, with what happens to its values, its feed and its
members' `teamIds`, is ADR-018 open item 1.

## Business Rules

- On the free plan an organization has one team. Creating a team adds 1 to the organization's
  `teamCount` in the same transaction, conditioned on the plan's limit; above it the request answers
  `409` with `plan_limit` (ADR-018 decision 7).
- Teams are never counted by querying `teams`; the counter is the write condition.
- Adding a member to a team writes `teamMembers` and the member's `teamIds` in one transaction.
- A kudo copies its recipient's teams when given (`toTeamIds`); a later change of teams never moves it.
- Writes are for administrators and reads for every member, decided by Cedar.

## Relationships

| Related Entity  | Relationship   | Business Meaning                                 |
| --------------- | -------------- | ------------------------------------------------ |
| Organization    | belongs to     | Counted in its `teamCount`                       |
| Member          | groups many    | Through `teamMembers` and the member's `teamIds` |
| Team feed entry | has many       | The kudos its members received, in `svc-kudos`   |
| Value           | has, paid plan | Team values aligned with an organization value   |

## Where It Lives

Owned by the organizations module of `cdk-modulith-core`, in the tables `teams` (`orgId` / `teamId`)
and `teamMembers` (`orgTeamId` / `personId`), served by the module's single HTTP function under
`/v1/teams` (ADR-018 decision 2).
