---
type: flow
scope: system-wide
section_path: arc42/§6-runtime
last_updated: 2026-10-18
status: needs-review
tags: [flow, kudos, like, high-five, comment, quota, transaction, target]
related_docs:
  [
    flows/README.md,
    flows/send-kudos.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    data-models/like.md,
    data-models/high-five.md,
    data-models/comment.md,
    data-models/kudos-settings.md,
    data-models/quota-usage.md,
    data-models/member-ranking.md,
    data-models/kudo-ranking.md,
  ]
---

# Flow: React to a kudo — like, high five and comment, and their undo

> `status` is `needs-review`, and this flow is **target**: it describes the agreed design of 2026-09-29,
> revised on 2026-10-04 ([BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md),
> [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md)); `svc-kudos` has no code. AI-drafted;
> awaiting a named human's curation (ADR-015).

## Summary

A member reacts to a kudo in the feed in one of three ways. A **like** is free and anyone may give or
remove it at any time. A **high five** ("chócala") joins the recognition: it consumes 1 of the member's
quota, cannot be given by the kudo's sender or recipient, counts in the rankings as one more kudo, and can
be undone only within 15 seconds of giving it, which returns the quota. A **comment** is a reply its
author may edit and its author or an administrator may delete. Each reaction and its counter on the kudo
change together or not at all; rankings follow within seconds.

## Actors

- The **member** reacting, in the web app; an **administrator** for deleting others' comments.
- **`svc-kudos`**: `like-kudo`, `unlike-kudo`, `high-five`, `undo-high-five`, `comment-kudo`,
  `edit-comment`, `delete-comment` (synchronous) and `update-stats` (asynchronous).

## Repositories Involved

| Repository              | Role in this flow                                                  |
| ----------------------- | ------------------------------------------------------------------ |
| `web-subscriptions`     | The feed and its reaction buttons; calls through `/api/*`          |
| `cdk-bff-subscriptions` | The web entry and session authorizer (`{ personId, orgId, role }`) |
| `svc-kudos` (planned)   | The reaction Lambdas, the tables, `update-stats`                   |

## Preconditions

- The member has a session and an active membership in the organization; the kudo exists in it.

## Step-by-Step Flow

**Like.**

1. The member likes the kudo. REST, organization-scoped (route name open); session cookie.
2. `like-kudo` reads the kudo (`GetItem kudos`) to copy its `valueId`.
3. One transaction: `Put likes (orgId#kudoId, personId)` if it does not exist, and `ADD likeCount 1` on the
   kudo if the kudo exists.
4. Asynchronously, `update-stats` adds 1 to 10 `topKudos` records (5 windows of the kudo's creation × total
   / its value). **Unlike** is the same with `Delete` (if it exists), `ADD likeCount -1` and a subtraction.
   No read is needed before an unlike: the conditions check existence.

**High five.**

1. The member high-fives the kudo.
2. `high-five` reads the kudo (to copy `toPersonId` and `valueId`) and the kudos settings (limit, period
   type, time zone), and computes the current quota `period`.
3. One transaction:
   - `Put highFives (orgId#kudoId, personId)` with `toPersonId`, `valueId`, `period`, `createdAt`, if it
     does not exist;
   - `ADD highFiveCount 1` on the kudo, if the kudo exists and the member is neither its sender nor its
     recipient;
   - `ADD 1` to `quotaUsage (orgId#personId, period)` if it stays within `amount`.
4. Asynchronously, `update-stats` adds 1 to 20 `memberStats` records, exactly as a kudo of `valueId` from
   the member to `toPersonId` would, in the windows of the high five's `createdAt`.

**Undo a high five (within 15 seconds).**

1. The interface offers "undo" for 15 seconds after the tap.
2. One transaction: `Delete highFives (orgId#kudoId, personId)` if it exists **and** `createdAt` is later
   than the cutoff (now minus 15 seconds); `ADD highFiveCount -1`; `ADD used -1` on the `quotaUsage` of the
   period the high five recorded.
3. Asynchronously, `update-stats` subtracts from the same 20 records, using the removed item's `createdAt`
   (from the stream's old image).

**Comment.** One transaction: `Put comments (orgId#kudoId, commentId)` and `ADD commentCount 1`. No quota,
no ranking.

**Edit a comment.** `Update comments (orgId#kudoId, commentId)` setting `text` and `updatedAt`, if the
comment exists and its `personId` is the member. No counter changes.

**Delete a comment.** One transaction: `Delete comments (orgId#kudoId, commentId)` and
`ADD commentCount -1`. The author deletes under the condition `personId = :me`; an administrator, whom
Cedar authorises, deletes with only an existence condition.

## Data Exchanged

| Reaction  | Contract (route names open)                    | Data (business level)         | Auth context        |
| --------- | ---------------------------------------------- | ----------------------------- | ------------------- |
| Like      | REST route of `svc-kudos`                      | kudo → like                   | cookie + `X-Org-Id` |
| High five | REST route of `svc-kudos`                      | kudo → high five, quota left  | cookie + `X-Org-Id` |
| Comment   | REST routes of `svc-kudos`                     | kudo, text → comment          | cookie + `X-Org-Id` |
| Rankings  | `likes` / `highFives` streams → `update-stats` | the reaction added or removed | service role        |

## Edge Cases and Error Handling

- **Already liked / already high-fived** (the `Put` condition fails): nothing changes; the client treats it
  as success (idempotent from the member's point of view).
- **High five on one's own kudo** — as sender or recipient (the kudo condition fails): rejected; the
  interface hides the button, but the condition is what enforces it.
- **Quota exhausted**: the high five is rejected; the client shows the remaining quota (zero).
- **Undo after 15 seconds** (the `Delete` condition fails): rejected with a conflict; the high five stays.
- **Undo across a period boundary** (given at 23:59:58 on the last day, undone two seconds later): the
  quota returns to the period recorded on the high five, not to the new one.
- **Editing or deleting someone else's comment** without being an administrator (the ownership condition
  fails, or Cedar denies): rejected.
- **Stream processing retried**: the `processedEvents` marker prevents double counting.

## Related Decisions

- [BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md) — like versus high five, the undo
  window and comment permissions.
- [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) — the tables, write conditions and rankings.
