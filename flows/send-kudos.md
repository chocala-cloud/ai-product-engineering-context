---
type: flow
scope: system-wide
section_path: arc42/§6-runtime
last_updated: 2026-10-18
status: needs-review
tags: [flow, kudos, send, quota, transaction, rankings, target]
related_docs:
  [
    flows/README.md,
    flows/react-to-kudo.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    data-models/kudo.md,
    data-models/kudos-settings.md,
    data-models/value.md,
    data-models/quota-usage.md,
    data-models/member-ranking.md,
    data-models/membership.md,
  ]
---

# Flow: Send kudos — one message to one or several colleagues, within the sender's quota

> `status` is `needs-review`, and this flow is **target**: it describes the agreed design of 2026-09-29
> ([BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md),
> [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md)); `svc-kudos` has no code. AI-drafted on
> 2026-09-30; awaiting a named human's curation (ADR-015).

## Summary

A member picks one or several colleagues, one of the company's values and a message, and sends. The
system creates one kudo per recipient and consumes one unit of the sender's quota per recipient, all or
nothing: if the quota does not cover every recipient, nothing is sent. The kudos appear in the
organization's feed at once; the rankings of people reflect them a few seconds later.

## Actors

- The **sender**, a member of the organization, in the web app.
- **`svc-kudos`**: the `send-kudos` Lambda (synchronous) and `update-stats` (asynchronous).
- **`svc-organizations`**' `memberships` table, read-only.

## Repositories Involved

| Repository                    | Role in this flow                                                                  |
| ----------------------------- | ---------------------------------------------------------------------------------- |
| `web-subscriptions`           | The sending screen; calls the web API through its `/api/*` proxy                   |
| `cdk-bff-subscriptions`       | The web entry and its session authorizer, which yields `{ personId, orgId, role }` |
| `svc-kudos` (planned)         | `send-kudos`, the tables, `update-stats`                                           |
| `svc-organizations` (planned) | Owns `memberships`, read to validate recipients                                    |

## Preconditions

- The sender has a session and an active membership in the organization named by `X-Org-Id`
  ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)).
- The value is `active` in the organization.

## Step-by-Step Flow

1. The sender submits recipients, value and message. REST, organization-scoped; the route name is open
   (ADR-015 open item 2). Session cookie; the user context carries `orgId` and `personId`.
2. `send-kudos` rejects a list that includes the sender, has duplicates, or exceeds 98 recipients.
3. It reads the recipients' memberships with one `BatchGetItem` on `memberships (personId, orgId)`; any
   recipient without an active membership rejects the whole send.
4. It reads the organization's kudos settings (`GetItem kudosSettings`) — or applies 20 a month if the
   row does not exist yet — and computes the current quota `period` (month, quarter, half-year or year)
   in the settings' time zone. If N is
   greater than `amount`, it rejects without writing.
5. It writes everything in one `TransactWriteItems`:
   - a `ConditionCheck` that the value is `active`;
   - N `Put`s on `kudos`, one per recipient, each with a new ULID and the same `sendId`, message and value;
   - one `Update` on `quotaUsage (orgId#senderId, period)` adding N, conditioned on the result staying
     within `amount`.
6. It returns the created kudos to the sender (the feed can show them without waiting for an index).
7. Asynchronously, the `kudos` table's stream delivers each `INSERT` to `update-stats`, which — in one
   transaction per kudo, with a `processedEvents` marker — adds 1 to 20 `memberStats` records (5 windows
   of the kudo's creation time × given for the sender / received for the recipient × total / the value).

## Data Exchanged

| Step | Contract                                    | Data (business level)                      | Auth context                 |
| ---- | ------------------------------------------- | ------------------------------------------ | ---------------------------- |
| 1    | REST route of `svc-kudos` (name open)       | recipients, value, message → created kudos | cookie + `X-Org-Id`          |
| 3    | `memberships` table (read-only, ARN in SSM) | (personId, orgId) × N → membership status  | `svc-kudos` role, read grant |
| 7    | `kudos` stream → `update-stats`             | the new kudo                               | service role                 |

## Edge Cases and Error Handling

- **Quota exhausted** (the `quotaUsage` condition fails): nothing is written; the client is told how many
  kudos remain in the period. The sender may retry with fewer recipients.
- **Value deactivated between the screen and the send** (the `ConditionCheck` fails): nothing is written; the
  client refreshes the values.
- **A recipient is not a member**: rejected at step 3; nothing is written.
- **Retry after a timeout**: the transaction carries a `ClientRequestToken` derived from the request, so
  a retry within ten minutes does not send twice.
- **Stream processing retried**: the `processedEvents` marker makes the second attempt fail as a whole;
  rankings are not counted twice.

## Related Decisions

- [BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md) — recipients, quota, permanence.
- [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) — the tables, write conditions and rankings.
- [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) — `orgId` from the authorizer;
  memberships.
