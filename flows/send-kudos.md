---
type: flow
scope: system-wide
section_path: arc42/§6-runtime
last_updated: 2026-12-13
status: needs-review
tags:
  [flow, kudos, send, quota, transaction, rankings, teams, product-tour, target]
related_docs:
  [
    flows/README.md,
    flows/react-to-kudo.md,
    flows/product-tour.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    business-decisions/BDR-005-mvp-first-steps.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-018-teams-and-team-feed.md,
    data-models/kudo.md,
    data-models/kudos-settings.md,
    data-models/value.md,
    data-models/quota-usage.md,
    data-models/member-ranking.md,
    data-models/member.md,
    data-models/team-feed-entry.md,
    patterns/communication-across-boundaries.md,
  ]
---

# Flow: Send kudos — one message to one or several colleagues, within the sender's quota

> `status` is `needs-review`, and this flow is **target**: it describes the agreed design of 2026-09-29
> ([BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md),
> [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md)); `svc-kudos` has no code. AI-drafted on
> 2026-09-30; awaiting a named human's curation (ADR-015).
>
> **Updated on 2026-11-23 for AVL-46** with the decisions of 2026-11-21 to 2026-11-23: recipients are
> members by `memberId`, read from `members`; a kudo copies its recipients' teams; a held member's first
> kudo consumes no quota; rankings belong to the MVP's next stage
> ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decisions 6, 9 and 10,
> [ADR-018](../decisions/ADR-018-teams-and-team-feed.md)).
>
> **Updated on 2026-12-11 for AVL-46**: members are persons, so recipients are named by `personId`
> ([ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md)), and a
> kudo is answered "not ready" until the organization's kudos settings exist, instead of assuming them
> ([ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) decision 6, proposed).

## Summary

A member picks one or several colleagues, one of the values the kudo may use and a message, and sends.
The system creates one kudo per recipient and consumes one unit of the sender's quota per recipient,
all or nothing: if the quota does not cover every recipient, nothing is sent. A kudo to a member the
product tour holds is the one exception: their first kudo consumes no quota. The kudos appear in the
organization's feed at once and in each recipient team's feed a moment later.

## Actors

- The **sender**, a member of the organization, in the web app.
- **`svc-kudos`**: its HTTP function's send use case (synchronous) and the stream consumers
  `index-team-feed` and, in the next stage, `update-stats`.
- **`svc-organizations`**' `members` table, read-only.

## Repositories Involved

| Repository                    | Role in this flow                                                                       |
| ----------------------------- | --------------------------------------------------------------------------------------- |
| `web-subscriptions`           | The sending screen; calls the web API through its `/api/*` proxy                        |
| `cdk-bff-subscriptions`       | The web entry and its organization authorizer, which yields `{ personId, orgId, role }` |
| `svc-kudos` (planned)         | The send use case, the tables, `index-team-feed` and, later, `update-stats`             |
| `svc-organizations` (planned) | Owns `members`, read to validate the recipients                                         |

## Preconditions

- The sender has a session and is an `ACTIVE` member of the organization named by `X-Org`
  ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)).
- The value is active and one the kudo may use
  ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 9).

## Step-by-Step Flow

1. The sender submits recipients (by `personId`), value and message. REST, organization-scoped; the
   route name is open (ADR-015 open item 2). Session cookie and `X-Org`; the user context carries
   `orgId` and the sender's `personId`.
2. The use case rejects a list that includes the sender, has duplicates, or exceeds 98 recipients.
3. It reads the sender and the recipients with one `BatchGetItem` on `members (orgId, personId)`,
   read-only through the ARN organizations publishes in SSM. This read of another module's table is a
   recorded exception
   ([`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md)).
   Each recipient must be `INVITED` or `ACTIVE`; the read also returns their `teamIds` and `held`
   (ADR-015 decision 3).
4. It checks that the value is one the kudo may use: an active organization value, or an active team
   value of a team the sender belongs to or that every recipient belongs to.
5. It reads the organization's kudos settings (`GetItem kudosSettings`). If the row does not exist yet,
   it answers "not ready" (`409`) and writes nothing; the web retries (since 2026-12-11, proposed). It
   computes the current quota `period` in the settings' time zone. If N is
   greater than `amount`, it rejects without writing.
6. It writes everything in one `TransactWriteItems`:
   - a `ConditionCheck` that the value is active;
   - N `Put`s on `kudos`, one per recipient, each with a new ULID, the same `sendId`, message and value,
     and the recipient's `teamIds` copied as `toTeamIds` ([ADR-018](../decisions/ADR-018-teams-and-team-feed.md)
     decision 4);
   - the quota: one `Update` on `quotaUsage (orgId#senderId, period)` adding N, conditioned on staying
     within `amount`; or, for a send to a single held member, a `Put` of
     `quotaUsage (orgId#<held personId>, tour)` under `attribute_not_exists` and no quota consumed
     (ADR-015 decision 12).
7. It returns the created kudos and whether quota was consumed (`quota.consumed`), so the feed can show
   them without waiting for an index and the tour can say "this kudo uses none of your quota".
8. Asynchronously, the `kudos` stream delivers each `INSERT` to `index-team-feed`, which writes one
   `teamKudos` entry per team in `toTeamIds` (ADR-018 decision 5).
9. **Next stage** ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 10): the same
   stream feeds `update-stats`, which — in one transaction per kudo, with a `processedEvents` marker —
   adds 1 to 20 `memberStats` records (5 windows of the kudo's creation time × given for the sender /
   received for the recipient × total / the value).

## Data Exchanged

| Step | Contract                                     | Data (business level)                                        | Auth context                 |
| ---- | -------------------------------------------- | ------------------------------------------------------------ | ---------------------------- |
| 1    | REST route of `svc-kudos` (name open)        | recipients, value, message → created kudos, `quota.consumed` | cookie + `X-Org`             |
| 3    | `members` table (read-only, ARN in SSM)      | (orgId, personId) × N → status, `teamIds`, `held`            | `svc-kudos` role, read grant |
| 8    | `kudos` stream → `index-team-feed`           | the new kudo → `teamKudos` entries                           | service role                 |
| 9    | `kudos` stream → `update-stats` (next stage) | the new kudo → `memberStats`                                 | service role                 |

## Edge Cases and Error Handling

- **Quota exhausted** (the `quotaUsage` condition fails): nothing is written; the client is told how many
  kudos remain in the period. The sender may retry with fewer recipients.
- **Value deactivated between the screen and the send** (the `ConditionCheck` fails): nothing is
  written; the client refreshes the values.
- **A recipient is not a member, or is inactive**: rejected at step 3; nothing is written.
- **A held member already has their trial kudo** (the `tour` marker exists): the send consumes quota as
  usual.
- **Retry after a timeout**: the transaction carries a `ClientRequestToken` derived from the request, so
  a retry within ten minutes does not send twice.
- **Stream processing retried**: `teamKudos` puts are idempotent by key; `update-stats`'s
  `processedEvents` marker makes a second attempt fail as a whole, so rankings are not counted twice.

## Related Decisions

- [BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md) — recipients, quota, permanence.
- [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) — the tour's trial kudo, the values a kudo
  may use, and the MVP's stages (decisions 6, 9 and 10).
- [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) — the tables, write conditions, the tour's
  exemption and rankings.
- [ADR-018](../decisions/ADR-018-teams-and-team-feed.md) — `toTeamIds` and the team feed.
- [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) — `orgId` and `personId` from
  the authorizer; members.

## Sources

- AWS Lambda developer guide —
  [Orchestrating Lambda functions with Step Functions](https://docs.aws.amazon.com/lambda/latest/dg/with-step-functions.html)
  and the Serverless Lens on
  [Step Functions](https://docs.aws.amazon.com/wellarchitected/latest/serverless-applications-lens/aws-step-functions.html):
  why a short request with one read and one transaction needs no workflow (the AVL-46 research of
  2026-11-22).
- AWS Compute blog —
  [Operating Lambda: anti-patterns in event-driven architectures, part 3](https://aws.amazon.com/blogs/compute/operating-lambda-anti-patterns-in-event-driven-architectures-part-3)
  (no function waiting on another to validate recipients).
- AWS Database blog —
  [How Amazon maintains accurate totals at scale with Amazon DynamoDB](https://aws.amazon.com/blogs/database/how-amazon-maintains-accurate-totals-at-scale-with-amazon-dynamodb)
  (counters updated from the stream).
- Feeds, third-party — Stream,
  [fan-out](https://getstream.io/blog/fan-out-activities-followers/) and
  [scalable activity feeds](https://getstream.io/blog/scalable-activity-feed-architecture/) (the team
  feed written on fan-out).
