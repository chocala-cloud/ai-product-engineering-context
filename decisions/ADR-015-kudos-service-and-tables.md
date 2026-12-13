---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-12-13
status: proposed
authors: []
tags:
  [
    kudos,
    dynamodb,
    data-modelling,
    quota,
    rankings,
    leaderboard,
    streams,
    idempotency,
    transactions,
    sparse-index,
    lsi,
    gsi,
  ]
related_docs:
  [
    business-decisions/BDR-001-kudos-recognition-rules.md,
    business-decisions/BDR-003-plans-priced-per-person.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    patterns/dynamodb-table-per-entity.md,
    patterns/cross-repo-infrastructure-contracts.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-009-authorization-with-cedar-policies.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    glossary/kudos.md,
    data-models/kudo.md,
    data-models/like.md,
    data-models/high-five.md,
    data-models/comment.md,
    data-models/value.md,
    data-models/kudos-settings.md,
    data-models/quota-usage.md,
    data-models/member-ranking.md,
    data-models/kudo-ranking.md,
    data-models/member.md,
    data-models/organization.md,
    flows/send-kudos.md,
    flows/react-to-kudo.md,
    repos.md,
    business-decisions/BDR-005-mvp-first-steps.md,
    decisions/ADR-018-teams-and-team-feed.md,
  ]
---

# ADR-015: Kudos is its own service (`svc-kudos`) with eleven DynamoDB tables; business rules are enforced as write conditions and rankings are precomputed from the tables' streams

**Status:** Proposed
**Date:** 2026-09-30 (revised 2026-10-04, 2026-10-05, 2026-11-17, 2026-11-21 and 2026-12-11)
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-30 from the design discussion of 2026-09-29, and revised in place on 2026-10-04
> (still `proposed`) after the author re-derived the model step by step: `kudosSettings` replaces
> `quotaPolicies`, values carry a sparse index of the active ones, `kudos` gains a fifth index, the high
> five's undo became a window of seconds, and comments can be deleted; on 2026-10-05, the undo window was
> set to 15 seconds, `byCreatedAt` became an LSI, and a new organization receives suggested values. A
> named human must own this record
> — verify every claim and fill **Authors** — before it is accepted (ADR-015). The service has no code
> and no repository.
>
> **Revised on 2026-11-17** (still `proposed`) from
> [BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md):
>
> - **`kudosSettings` gains `planCap`.** It holds the free plan's kudos cap, kept from
>   `subscription.changed` ([ADR-014](ADR-014-subscriptions-and-billing-boundary.md) decision 6), and
>   bounds the organization's quota (decision 4).
> - **Sending a kudo still reads only `kudosSettings`.** No other module is consulted on the hot path.
>
> **Revised on 2026-11-21** (still `proposed`) from
> [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decisions 8 and 9:
>
> - **The default quota is 10 a month**, the free plan's cap (decision 6).
> - **The suggested values are named** (decision 6).
>
> **Amended again on 2026-11-21 for AVL-43** (still `proposed`), from BDR-005 decisions 5, 6 and 9 and
> the author's choice of a `memberId` ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md)
> decision 15):
>
> - **Organization-scoped kudos data refers to members by `memberId`**, not `personId`, so a member who
>   has not joined can receive kudos (decisions 2 and 3).
> - **A value belongs to the organization or to a team**; a team value is aligned with one organization
>   value, and the free plan caps the organization's values at five (decision 5).
> - **A kudo may use the organization's values, its recipients' teams' and its giver's teams'**
>   (decision 3).
> - **Rankings by organization value include the team values aligned with it**, under the alignment each
>   kudo had when it was given (decision 7).
> - **A kudo to a member held by the product tour consumes no quota** (decision 12).
> - **Deleting a member who never joined deletes the kudos given to them** (decision 13).
> - **`teamKudos` holds each team's feed** ([ADR-018](ADR-018-teams-and-team-feed.md)).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).
>
> **Revised on 2026-12-11 for AVL-46** (still `proposed`), from the agreements of 2026-12-09 recorded in
> the AVL-30 plan and the author's decisions of 2026-12-11:
>
> - **Members are persons** ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)): kudos data refers to a member by `personId`, within the
>   organization's partition. The attributes and keys that carried `memberId` carry `personId`
>   (`fromPersonId`, `toPersonId`, `orgPersonId`) (decisions 2, 3 and 12).
> - **The suggested values come from a template table**, `kudosTemplates` (a provisional name), written on deploy from git
>   (decision 6).
> - **`kudosSettings` is created and updated from both `organization.created` and `subscription.changed`**,
>   by one writer, and **there is no default time zone**: until the settings exist, sending a kudo answers
>   "not ready" instead of assuming a zone or a plan (decisions 4, 5 and 6; proposed, open item 9).
> - **The kudos start ships in the MVP's first stage**, before the kudos themselves: settings, values, the
>   template and the consumers.
>
> AI-drafted from the agreements and the author's decisions; verify before relying on it (ADR-015).
>
> **Revised on 2026-12-13 for AVL-46, by AVL-80** (still `proposed`), from the author's decisions of
> 2026-12-12 and 2026-12-13:
>
> - **"Not ready" is decided**: a kudo sent before the organization's `kudosSettings` exist answers `409`
>   with `kudos_not_ready`, and the web retries once (decision 6; open item 9 closed).
> - **The starting values come from the catalogue module**, five per category of group, read through its
>   internal client; `kudosTemplates` is dropped ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 9; decision 6).
> - **Recipients are `INVITED` or `ACTIVE` members**, upper case like every enum value (decision 3).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).

The kudos capability of [BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md) — kudos
tied to company values, a cap on active values, a quota per member and period, likes, high fives that
count as kudos, comments and rankings per period — is realised by one domain service, **`svc-kudos`**, in
its own stack in the domain-services repository (`cdk-modulith-core`), with **eleven DynamoDB tables** (ten until `teamKudos` was added on 2026-11-21) designed from the access patterns under the
platform rules of [`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md).
Three choices carry the design: every business rule (uniqueness, quota, cap on active values, who may
high-five, the undo window) is a **condition of the write itself**, inside one `TransactWriteItems`,
never a check in code before writing; every limit is a **counter in one item** (`quotaUsage.used` keyed
by period, `kudosSettings.activeValueCount`), because a condition can only evaluate one item; and every
ranking is **precomputed** by a consumer of the tables' streams, idempotent through a `processedEvents`
marker, because DynamoDB cannot group or order by a changing number.

## Motivation / Context

The first sketch (2026-09-29) had three relational-style tables — `KUDOS (kudoId, memberId)`,
`LIKES (likeId, …)`, `COMMENTARIES (…)` — and no list of access patterns, so the feed would have needed
a `Scan`, nothing prevented a duplicate like, and nothing carried the organization. Working from the
access patterns instead produced the list below; the author refined the business rules on 2026-09-29
and 2026-10-04, and BDR-001 records them.

| #   | Access pattern                                                                 |
| --- | ------------------------------------------------------------------------------ |
| A1  | The organization's feed, newest first, infinite scroll; also filtered by value |
| A2  | One kudo                                                                       |
| A3  | Kudos a person received, newest first; also filtered by value                  |
| A4  | Kudos a person gave, newest first; also filtered by value                      |
| A5  | Who liked a kudo, and who high-fived it, by date                               |
| A6  | Whether I liked / high-fived each kudo of a feed page                          |
| A7  | A kudo's comments, by date                                                     |
| A8  | My quota in the current period (used and limit)                                |
| A9  | The organization's values (all, for administration; the active ones, to give)  |
| A10 | The organization's kudos settings                                              |
| A11 | Rankings of people (given / received, total or per value) for a window         |
| A12 | Most-liked kudos (total or per value) for a window                             |
| W1  | Send a kudo to N people within the sender's quota                              |
| W2  | Like / unlike; high-five / undo within the window; comment, edit, delete       |
| W3  | Create a value; activate / deactivate it within the cap; change the settings   |

## Decision

1. **`svc-kudos` is a domain service with its own CDK stack**, a package of the domain-services
   repository (working name `svc-kudos`; repository `cdk-modulith-core`; one repository for the domain services, one stack
   per service — [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 12), with one
   Lambda per use case: `send-kudos`, `list-feed`, `list-received`, `list-given`, `get-kudo`,
   `like-kudo`, `unlike-kudo`, `high-five`, `undo-high-five`, `list-likers`, `list-high-fivers`,
   `comment-kudo`, `edit-comment`, `delete-comment`, `list-comments`, `create-value`, `activate-value`,
   `deactivate-value`, `list-values`, `manage-kudos-settings`, `get-my-quota`, `list-rankings`,
   `list-top-kudos`, the event consumer `provision-kudos-settings` and the stream consumer
   `update-stats`. Every route is organization-scoped: the `orgId` comes only from the authorizer context
   ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md)); authorization — including who is an
   administrator — is Cedar ([ADR-009](ADR-009-authorization-with-cedar-policies.md)).

   _Since 2026-11-21_ ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md)): also
   `rename-value`, `remove-value` (with the reassignment of its team values), `list-values-for-kudo`,
   `list-team-feed`, and the consumers `index-team-feed`
   ([ADR-018](ADR-018-teams-and-team-feed.md)) and `remove-member-kudos` (decision 13). They are grouped
   into functions as [ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decides.

2. **The tables** — all on-demand, camelCase, identifiers ULIDs, every organization-scoped partition key
   `orgId` or beginning with `orgId`:

   | Table             | Partition key / sort key                                                                              | Indexes                                                                                                                                                                                                                                                                                                                                  | Stream                              |
   | ----------------- | ----------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------- |
   | `kudos`           | `orgId` / `kudoId`                                                                                    | GSIs `byRecipient` (`recipientKey` = `orgId#toPersonId`), `byGiver` (`giverKey` = `orgId#fromPersonId`), `byValue` (`valueKey` = `orgId#valueId`), `byRecipientValue` (`recipientValueKey` = `orgId#toPersonId#valueId`), `byGiverValue` (`giverValueKey` = `orgId#fromPersonId#valueId`) — all with sort key `kudoId`, projection `ALL` | `INSERT` → `update-stats`           |
   | `likes`           | `orgKudoId` (`orgId#kudoId`) / `personId`                                                             | LSI `byCreatedAt` (`orgKudoId` / `createdAt`)                                                                                                                                                                                                                                                                                            | `INSERT`, `REMOVE` → `update-stats` |
   | `highFives`       | `orgKudoId` / `personId`                                                                              | LSI `byCreatedAt`, as on `likes`                                                                                                                                                                                                                                                                                                         | `INSERT`, `REMOVE` → `update-stats` |
   | `comments`        | `orgKudoId` / `commentId`                                                                             | —                                                                                                                                                                                                                                                                                                                                        | —                                   |
   | `values`          | `orgId` / `valueId`                                                                                   | sparse GSI `byActive` (`activeOrgId` / `name`), projection `ALL`; since 2026-11-21 sparse GSIs `byActiveTeam` (`activeTeamKey` = `orgId#teamId` / `name`) and `byAligned` (`alignedKey` = `orgId#alignedValueId` / `valueId`)                                                                                                            | —                                   |
   | `kudosSettings`   | `orgId` (no sort key: one item per organization)                                                      | —                                                                                                                                                                                                                                                                                                                                        | —                                   |
   | `quotaUsage`      | `orgPersonId` (`orgId#personId`) / `period` (`2026-10`, `2026-Q4`, `2026-H2`, `2026`)                 | —                                                                                                                                                                                                                                                                                                                                        | —                                   |
   | `memberStats`     | `boardKey` (`orgId#window#given\|received#valueId\|ALL`) / `personId`                                 | GSI `byKudoCount` (`boardKey` / `kudoCount`)                                                                                                                                                                                                                                                                                             | —                                   |
   | `topKudos`        | `boardKey` (`orgId#window#valueId\|ALL`) / `kudoId`                                                   | GSI `byLikes` (`boardKey` / `likeCount`)                                                                                                                                                                                                                                                                                                 | —                                   |
   | `teamKudos`       | `orgTeamId` (`orgId#teamId`) / `kudoId` (added 2026-11-21, [ADR-018](ADR-018-teams-and-team-feed.md)) | —                                                                                                                                                                                                                                                                                                                                        | —                                   |
   | `processedEvents` | `eventId`                                                                                             | — ; TTL on `ttl` (48 h)                                                                                                                                                                                                                                                                                                                  | —                                   |

   Every composite key attribute has its own name (`recipientKey`, `valueKey`, …) and never reuses the
   name of a plain attribute: the kudo's `valueId` holds `val_OWN`, its `valueKey` holds
   `org_ACME#val_OWN`. _Since 2026-11-21:_ a value carries `scope` (`organization` or `team`), and a team
   value its `teamId` and `alignedValueId` (decision 5); a kudo carries `orgValueId` (decision 7) and
   `toTeamIds` ([ADR-018](ADR-018-teams-and-team-feed.md)). A ranking _window_ is `2026-10`, `2026-Q4`, `2026-H2`, `2026` or `ALL`, in the
   organization's time zone. The business meaning of every entity is in `data-models/` (linked under
   References); the physical shape is pinned by the repository's CDK template tests once it exists.

3. **Rules are write conditions, inside one transaction per use case.**
   - Uniqueness is the primary key: `attribute_not_exists` on `likes` and `highFives`.
   - The quota is a condition on the `quotaUsage` item; the cap on active values a condition on the
     `kudosSettings` item.
   - "Neither the sender nor the recipient may high-five" is a condition on the `kudos` item
     (`toPersonId <> :me AND fromPersonId <> :me`).
   - "Undo a high five only within the window" is a condition on the `highFives` item
     (`createdAt >= :cutoff`, the cutoff being now minus **15 seconds**, computed in the Lambda); the quota is returned to the period the
     high five recorded in `period`, which matters when the window straddles a period boundary.
   - "Edit a comment only as its author" is `personId = :me` on the comment; deleting is the same
     condition for the author, and no ownership condition for an administrator, whom Cedar authorises.
   - A value state change is conditioned on the value's current status (`IF status = INACTIVE` to
     activate, `IF status = ACTIVE` to deactivate), so a repeated request never moves the counter twice.
   - Recipients are validated against `members` (`BatchGetItem`, read-only, through the ARN
     `svc-organizations` publishes in SSM —
     [ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)) before the transaction: each
     must be `INVITED` or `ACTIVE`, never `INACTIVE`. It was `memberships` until 2026-11-21; a member who
     has not joined has no membership ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md)
     decision 15). The same read returns the giver's and the recipients' `teamIds` and `held`.
   - **The value must be one the kudo may use** (BDR-005 decision 9), checked on that read before the
     transaction: an active organization value, or an active team value of a team the giver belongs to,
     or of a team every recipient belongs to. `list-values-for-kudo` offers them in that order: the
     organization's, the recipients' common teams', then the giver's teams'.
   - Sending to N people is `2 + N` actions, so a send is capped at **98 recipients**.

   The step-by-step writes are in [`flows/send-kudos.md`](../flows/send-kudos.md) and
   [`flows/react-to-kudo.md`](../flows/react-to-kudo.md).

4. **Quota stores `used`, keyed by period.** The limit (`amount`, `periodType`, `timeZone`) lives only in
   `kudosSettings`. _Since 2026-11-17, `amount` is also bounded by `planCap` when present (the free plan's
   kudos cap, [BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md))._ Two moments apply it:
   - when an administrator sets `amount`, the write is conditioned on `amount <= planCap`;
   - when a `subscription.changed` lowers the cap, a consumer lowers `amount` to it.

   Sending a kudo reads only `kudosSettings`; each write reads it, computes the current `period` — `YYYY-MM`, `YYYY-Qn`, `YYYY-Hn`
   or `YYYY` by `periodType`, in the organization's time zone — and updates `quotaUsage` with
   `SET used = if_not_exists(used, 0) + :n` under `attribute_not_exists(used) OR used <= :amountMinusN`
   (the subtraction is done in the Lambda; a condition cannot compute it). A new period is a new sort key
   — no reset job. Raising the limit takes effect at once. Counting the period's kudos and high fives
   instead was rejected: a condition cannot sum several items, so concurrent sends could exceed the
   quota.

5. **Active values: a counter for the cap, a sparse index for the reads.** A value is created `INACTIVE`
   with no counter change. Activating it is one transaction: `SET status = ACTIVE, activeOrgId = :org`
   on the value (`IF status = INACTIVE`) and `ADD activeValueCount 1` on `kudosSettings`
   (`IF activeValueCount < maxActiveValues`); deactivating reverses both (`REMOVE activeOrgId`,
   `ADD activeValueCount -1`). Because `activeOrgId` exists only on active values, the GSI `byActive`
   holds exactly the active values, ordered by `name`: `Query values.byActive activeOrgId = :org`. The
   index cannot enforce the cap — a condition cannot query an index — so the counter stays. `status` and
   `activeOrgId` are always written together, by one function. Lowering `maxActiveValues` below
   `activeValueCount` is accepted without a condition: the interface warns, no value is deactivated, and
   the activation condition blocks new activations until the count is below the new maximum.

   _Amended on 2026-11-21_ ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 9):

   - **A value belongs to the organization or to a team.** A team value carries `teamId` and
     `alignedValueId`, the organization value it belongs to. An active team value has `activeTeamKey`
     (`orgId#teamId`) instead of `activeOrgId`, so `byActive` keeps only the organization's active values
     and `byActiveTeam` holds each team's. The cap on active values counts organization values.
   - **The free plan caps the organization's values at five.** `kudosSettings` keeps `valueCount` and,
     from `subscription.changed`, `planMaxValues` (5 on the free plan, absent on the paid plan) and
     `planTeamValues` (false on the free plan), applied like `planCap` (decision 4). Creating an
     organization value is conditioned on `valueCount < planMaxValues` when present, and creating a team
     value on `planTeamValues`. _Since 2026-12-11_ a missing `kudosSettings` row means "not ready", not
     the free plan's defaults (decision 6).
   - **Renaming** changes `name` only: the alignment and past kudos stay as they are.
   - **Removing** marks the value `REMOVED`, which leaves the pickers and the settings and decrements
     `valueCount`. The item is never deleted, so past kudos keep showing its name. Replacing is removing
     one value and creating another.
   - **Removing or replacing an organization value reassigns its team values.** The request names the
     new organization value for each team value aligned with it, which are read through `byAligned`. One
     transaction removes the value and sets each team value's `alignedValueId`, conditioned on the old
     one, so a team value is never left without an organization value. Deactivating keeps the alignment.

6. **`kudosSettings` is provisioned from `organization.created`**, like the free subscription
   ([ADR-013](ADR-013-onboarding-user-driven-free-tier.md)): `provision-kudos-settings` (rule → SQS →
   Lambda, DLQ) writes `{ amount: 10, periodType: month, timeZone, maxActiveValues: 5,
activeValueCount: 0 }` with `attribute_not_exists(orgId)`; the event carries the organization's
   `timeZone`. Until the row exists, readers apply the same defaults. `organization.changed` updates the
   copied `timeZone`. _Revised on 2026-12-11:_ the settings are written by one consumer of both
   `organization.created` (the time zone) and `subscription.changed` (the plan's cap, values and version),
   whichever arrives first creating the item and each event setting only its own fields. There is **no
   default time zone**: the organization's is required at creation, and until `kudosSettings` has it, a
   kudo is answered "not ready" (`409` with `kudos_not_ready`, retried once by the web) rather than
   counted in a guessed month (decided 2026-12-13; open item 9). The settings have no sort key: there is one item per organization. The same
   consumer creates the organization's **suggested values** with conditional puts (deterministic ids, so a
   retried event creates nothing twice); if it activates some, it sets `activeValueCount` to match in the
   same write. The values are the five of
   [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 9 (teamwork, effort, creativity,
   a positive attitude and excellence); whether they arrive active is BDR-001 open item 1. _Since
   2026-12-11_ they are read from **`kudosTemplates`**, a table of the kudos module whose content lives in
   git and is written on deploy, so environments never drift; the organization's values are copied from it
   and are then the organization's own to rename, replace or remove. _Since 2026-12-13_ the template is the
   **catalogue module's**: the consumer asks its internal client for the five starting values of the
   organization's category (`organization.created` carries `category` and `kind`), and there is no
   `kudosTemplates` table ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 9).

7. **Rankings are precomputed asynchronously and idempotently.** `update-stats` consumes the streams of
   `kudos` (`INSERT`, filtered at the event source), `highFives` and `likes` (`INSERT` adds, `REMOVE`
   subtracts; `NEW_AND_OLD_IMAGES`). For each record it writes, in one transaction, a `processedEvents`
   item under `attribute_not_exists(eventId)` plus the counter updates: **20** `memberStats` rows per
   kudo or high five (5 windows × given/received × total/value) and **10** `topKudos` rows per like
   (5 windows × total/value). Windows come from the **item's** time — the high five's `createdAt`, the
   kudo's time encoded in its ULID — never from the event's processing time. A high five updates the
   same `GIVEN`/`RECEIVED` rows as a kudo of the kudo's value; `highFives` copies `toPersonId` and
   `valueId` (and `likes` copies `valueId`) so that a `REMOVE` record carries everything needed.

   _Amended on 2026-11-21_ ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 9):

   - A kudo also carries `orgValueId`: the organization value its value was aligned with when it was
     given, or its own `valueId` for an organization value. `highFives` and `likes` copy it too.
   - When `valueId` and `orgValueId` differ, `update-stats` also writes the rows of `orgValueId`: **30**
     `memberStats` rows per kudo or high five and **15** `topKudos` rows per like.
   - A reassignment never moves past kudos between organization values.
   - The `kudos` stream's `REMOVE` records (decision 13) are consumed too, and subtract what the `INSERT`
     added.

8. **Top-N reads come from a GSI whose sort key is the counter** (`byKudoCount`, `byLikes`):
   `Query boardKey, ScanIndexForward=false, Limit=N`. No ranking is computed on read.

9. **Indexes.** The five `kudos` GSIs project `ALL`: the list screens show the counters, and the reads
   outnumber the likes. `likes` and `highFives` order their reactors by date through the **LSI**
   `byCreatedAt`: same partition key, another sort key. The author chose an LSI on 2026-10-05, over a GSI
   with the same keys, to work with one: it allows strongly consistent reads and shares the table's
   capacity, but it must be declared when the tables are created and can never be removed, and it limits
   each kudo's reactions (table plus index) to 10 GB, which a kudo's likes never approach.

10. **Every DynamoDB expression uses attribute-name aliases**, produced by a helper, never hand-written,
    so reserved words (`status`, `name`, …) never break an expression. The ranking counter is named
    `kudoCount`, not `count`.

11. **Free-form analytics are not served by these tables.** When needed, they are a separate decision
    (e.g. DynamoDB export to S3 queried with Athena), recorded in its own ADR.

12. **A kudo to a member held by the product tour consumes no quota** (added 2026-11-21,
    [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 6). The platform decides it, not
    the browser:
    - a member added during the tour is written `held`
      ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 11), and `send-kudos` reads it
      with the recipients (decision 3);
    - a send to a single held member writes no `quotaUsage`; any other send consumes quota as usual;
    - each held member receives at most one such kudo: the transaction puts
      `quotaUsage[orgId#<held personId>, tour]` with `attribute_not_exists`, and when that item already
      exists the send consumes quota as usual (decided 2026-11-21: one trial kudo per held member).

    Nothing server-side records whether the tour is running; the tour's screens may keep their own state
    in the browser ([ADR-013](ADR-013-onboarding-user-driven-free-tier.md) decision 5).

13. **Deleting a member who never joined deletes the kudos given to them** (added 2026-11-21,
    [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 5, the one exception to
    [BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md) rule 3).
    - `remove-member-kudos` consumes `member.deleted`
      ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 15) through a rule, a queue and
      a dead-letter queue.
    - It reads the member's kudos through `byRecipient` and deletes them with their likes, high fives and
      comments.
    - The streams' `REMOVE` records let `update-stats` subtract them from the rankings and
      `index-team-feed` remove them from the team feeds.
    - The quota those kudos consumed is not returned (decided 2026-11-21). The quota is the giver's, per
      member and per period; the period may have closed, and a kudo to a held member consumed none.

## Alternatives Considered

### Alternative A: Single-table design

- **Description:** One table with generic `PK`/`SK` and type prefixes for kudos, likes, comments and
  counters.
- **Pros:** Fewer tables; related items in one partition.
- **Cons:** Harder to read, evolve and secure per entity; the platform forbids it without an ADR that
  says why for one service.
- **Rejected because:** Every access pattern is served by per-entity tables; `BatchGetItem` and
  `TransactWriteItems` span tables.

### Alternative B: Compute rankings on read

- **Description:** Query the kudos of a window and count per person in the Lambda.
- **Pros:** No counter tables, no stream consumer.
- **Cons:** Reads grow with the organization's history; "since the beginning" reads everything.
- **Rejected because:** It does not scale past small organizations and pays the full read on every view.

### Alternative C: Update rankings inside the write transaction

- **Description:** The same transaction that stores the kudo updates the ranking rows.
- **Pros:** Rankings exact at once; no idempotency marker.
- **Cons:** 20 more actions per recipient exceed the 100-action limit at a few recipients; every send
  costs twice as much.
- **Rejected because:** Rankings tolerate seconds of delay; the quota, which does not, stays in the
  transaction.

### Alternative D: One `reactions` table with a `type`

- **Description:** Likes and high fives in one table, told apart by an attribute or a key prefix.
- **Pros:** One table for two similar shapes.
- **Cons:** Two entities with different rules, permissions and ranking effects in one place; the
  platform forbids type prefixes in keys.
- **Rejected because:** BDR-001 makes them different entities.

### Alternative E: Store the remaining quota, or count consumption by date

- **Description:** Either `quotaUsage.remaining`, decremented on each use, or one item per consumption
  with a date sort key, summed over a range.
- **Pros:** The first reads naturally (`remaining >= :n`); the second answers any date range.
- **Cons:** The first copies the limit into every row, so changing it rewrites every member; the second
  cannot be enforced, because a condition cannot sum several items.
- **Rejected because:** One `used` counter per period is the only shape a single-item condition can
  protect, and the limit stays in one place.

### Alternative F: Read the active values with a filter, or from a map in `kudosSettings`

- **Description:** `Query values orgId = :org` with `FilterExpression status = ACTIVE`; or an
  `activeValues` map on `kudosSettings`, maintained by the activation transaction, whose `size()` would
  also replace the counter.
- **Pros:** The filter needs no index and costs little with a handful of values; the map makes the read
  one `GetItem`, strongly consistent.
- **Cons:** The filter reads the inactive values too, which grows with the organization's history; the
  map copies each value's name, so renaming touches two tables.
- **Rejected because:** The author chose the sparse index on 2026-10-04 as the general pattern for "only
  the items in a given state".

## Risk Assessment — ITsec

- **Information impacted:** kudo messages and comments (free text written by members, possibly
  personal), person identifiers, recognition statistics.
- **Trust principles at risk:** Confidentiality (cross-organization leakage), Processing integrity
  (rankings, quotas and the cap on values).
- **Risk rating:** LOW.
- **Mitigation:** Every key begins with `orgId`, taken only from the authorizer context, so
  `dynamodb:LeadingKeys` can enforce isolation later; pagination cursors return only the `kudoId` and the
  key is rebuilt server-side; quota, cap, uniqueness and permissions are enforced by write conditions;
  stream processing is idempotent.

## Consequences

### Positive

- No `Scan` anywhere; every screen is one `Query`, `GetItem` or `BatchGetItem`.
- Business rules cannot be bypassed by concurrent requests or a malicious client.
- Quota and cap changes need no job and no rewrite; periods roll over by themselves.
- Rankings of any window are one read.

### Negative

- Write amplification: a kudo costs about 48 writes (the kudo, its 5 GSI entries, the quota, 20 ranking
  rows and their 20 index entries, the marker); a like about 28 (the like, the kudo's counter and its 5
  GSI entries, 10 ranking rows and their 10 index entries, the marker). Each new window, ranking
  dimension or `kudos` index multiplies it.
- Rankings lag the writes by seconds; a newly activated value takes milliseconds to appear in `byActive`.
- The `byCreatedAt` LSIs must be right at table creation; changing or removing them means a new table and
  a migration.
- A member's received-kudos count (rankings) and their list of kudo cards differ by the high fives.

### Constraints Introduced

- Only `svc-kudos` writes its eleven tables; other services read them only through an SSM-published ARN and
  a read-only grant.
- Every kudos table's partition key is `orgId` or begins with `orgId`; the value comes only from the
  authorizer context, never from the request body or a client-supplied cursor.
- Uniqueness, quota, the cap on active values, who may high-five, the undo window and comment ownership
  are enforced as `ConditionExpression`s of the write, inside the use case's transaction; a check in code
  before writing is not a substitute.
- Every limit is a counter in a single item (`quotaUsage.used` per period, `kudosSettings.activeValueCount`,
  `kudosSettings.valueCount`);
  limits are never enforced by counting items.
- `quotaUsage` stores `used` keyed by `period`; the limit is read from `kudosSettings`, never stored per
  member.
- A value's `status` and `activeOrgId` change together, in one write; `byActive` is read-only for the cap.
- Composite key attributes have their own names and never reuse a plain attribute's name.
- Rankings are written only by `update-stats`, from the streams, in a transaction that includes the
  `processedEvents` marker; ranking windows are derived from the item's time, not from processing time.
- `highFives` copies `toPersonId`, `valueId` and `orgValueId`, and `likes` copies `valueId` and `orgValueId`,
  from the kudo at write time;
  these are the only denormalised copies, valid because a kudo is immutable.
- DynamoDB expressions use attribute-name aliases generated by a helper.
- `likes` and `highFives` declare the LSI `byCreatedAt` in their first deploy.
- No kudo is ever updated except its counters (`likeCount`, `highFiveCount`, `commentCount`) and never
  deleted, except the kudos given to a member who never joined, when that member is deleted
  (decision 13).
- Organization-scoped kudos data refers to members by `personId`, within the organization's partition; a
  recipient is `INVITED` or `ACTIVE`.
- `kudosSettings` has one writer, the consumer of `organization.created` and `subscription.changed`; no
  default time zone or plan is assumed while it is missing.
- The suggested values are read from `kudosTemplates`, whose content is written on deploy from git.
- A kudo's value is an active organization value, or an active team value of a team of the giver or of
  every recipient, checked before the transaction.
- A kudo's `orgValueId` and `toTeamIds` are fixed when it is given and never recomputed.
- Only a send to a single held member skips the quota; no flag from the client does.

## Open items before acceptance

1. The suggested values and whether they arrive active (BDR-001 open item 1).
2. Route names. (Who administers values, settings and comment deletion is decided: `MEMBER_ADMIN`,
   and `ORG_ADMIN` through inclusion — [BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md);
   the Cedar policies name them.)
3. Whether `kudos` also publishes `kudo.created` on the platform bus (notifications), and its payload.
4. ~~`timeZone` on the organization and in its events~~ — decided on 2026-12-09: required at creation and
   carried in `organization.created`'s `data`
   ([ADR-013](ADR-013-onboarding-user-driven-free-tier.md) decision 3).
5. Final repository name.
6. ~~The tour exemption's guard~~ — decided on 2026-11-21 (decision 12): one exempt kudo per held member,
   so that held members cannot become a way around the quota.
7. ~~The quota consumed by the kudos of a deleted member~~ — decided on 2026-11-21 (decision 13): not
   returned.
8. **Whether team values have a cap on active values of their own** on the paid plan.
9. ~~The "not ready" answer~~ — decided on 2026-12-13: `409` with `kudos_not_ready`, retried once by the
   web (decision 6). The alternative, creating `kudosSettings` in the same request that creates the
   organization, is ruled out by a module writing only its own tables.

## Next Steps

- Create the repository with the tables — the LSIs included — and template tests pinning keys, indexes,
  TTL and removal policy.
- Name the authors and accept together with BDR-001.

## References

- [BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md) — the business rules this realises.
- [`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md) — the platform's
  DynamoDB rules.
- Data models: [`kudo.md`](../data-models/kudo.md), [`like.md`](../data-models/like.md),
  [`high-five.md`](../data-models/high-five.md), [`comment.md`](../data-models/comment.md),
  [`value.md`](../data-models/value.md), [`kudos-settings.md`](../data-models/kudos-settings.md),
  [`quota-usage.md`](../data-models/quota-usage.md), [`member-ranking.md`](../data-models/member-ranking.md),
  [`kudo-ranking.md`](../data-models/kudo-ranking.md).
- Flows: [`flows/send-kudos.md`](../flows/send-kudos.md), [`flows/react-to-kudo.md`](../flows/react-to-kudo.md).
- Powertools for AWS Lambda — idempotency utility (the marker-in-DynamoDB pattern).
