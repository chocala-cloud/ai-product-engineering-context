---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-10-04
status: needs-review
tags: [data-model, quota, quota-usage, period, kudos]
related_docs:
  [
    data-models/README.md,
    data-models/kudos-settings.md,
    data-models/kudo.md,
    data-models/high-five.md,
    glossary/kudos.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    flows/send-kudos.md,
    flows/react-to-kudo.md,
  ]
---

# Data Model: Quota usage

> `status` is `needs-review`: AI-drafted on 2026-09-30 from
> [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) and revised on 2026-10-04 (half-year periods;
> the limit now lives in the kudos settings); no code exists yet. Awaiting a named human's curation
> (ADR-015).

## Business Definition

How much of the quota one member has consumed in one quota period. "You have 15 kudos left this month" is
the `amount` in the organization's [kudos settings](kudos-settings.md) minus this record's `used`. A record
appears the first time the member gives something in a period; no record means nothing used yet. It is a
counter, not a log: one record per member and period, because a write condition can protect one item and
cannot add up several.

## Key Fields

| Field               | Business Meaning                                     | Constraints                                                                                                               |
| ------------------- | ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `orgId`, `personId` | The member                                           | Required                                                                                                                  |
| `period`            | The quota period                                     | Required; `2026-10` (month), `2026-Q4` (quarter), `2026-H2` (half-year) or `2026` (year), in the organization's time zone |
| `used`              | Kudos sent (one per recipient) plus high fives given | Required; never above the settings' `amount` at the time of each write                                                    |
| `updatedAt`         | Last change                                          | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                                                                |

## State Lifecycle

None. Each period has its own record; a new period is a new record starting at zero — no reset job.

## Business Rules

- The limit is never stored here; it is read from the kudos settings on every write, which also say how
  to compute the current `period`.
- Every consumption is a conditional write on this record, in the same transaction as the kudo or the
  high five, so concurrent requests cannot exceed the quota.
- Undoing a high five within its window decrements `used` by 1 in the period the high five recorded.
- Old periods may be expired by TTL; nothing reads them. A history of what someone gave between two dates
  is answered from the kudos, not from this record.

## Relationships

| Related Entity | Relationship | Business Meaning                             |
| -------------- | ------------ | -------------------------------------------- |
| Kudos settings | limited by   | The amount and period type                   |
| Kudo           | consumed by  | One unit per recipient                       |
| High five      | consumed by  | One unit, returned on undo within the window |

## Where It Lives

Owned by `svc-kudos` (planned repository), in the DynamoDB table `quotaUsage` (partition key
`orgId#personId`, sort key `period`), as decided in
[ADR-015](../decisions/ADR-015-kudos-service-and-tables.md).
