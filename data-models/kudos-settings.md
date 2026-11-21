---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-11-21
status: needs-review
tags: [data-model, kudos-settings, quota, time-zone, kudos]
related_docs:
  [
    data-models/README.md,
    data-models/quota-usage.md,
    data-models/value.md,
    data-models/organization.md,
    glossary/kudos.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
  ]
---

# Data Model: Kudos settings

> `status` is `needs-review`: AI-drafted on 2026-10-04 from
> [BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md) and
> [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md); it replaces the earlier _quota policy_
> entity, now one part of these settings. No code exists yet. Awaiting a named human's curation (ADR-015).

## Business Definition

The organization's configuration of the kudos context, in one record: how many kudos and high fives each
member may give per period (10 a month, 100 a quarter) and how many of its values may be active at once
(5 by default). It also holds the organization's time zone, which sets where every quota period and
ranking window begins, and how many values are active right now. Every organization has exactly one,
from its creation: the defaults are provisioned from `organization.created`, the same way the free
subscription is ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)), and an
administrator may change them. The quota and the cap live together because they share an owner, a
rhythm of change (rarely) and a moment of creation.

## Key Fields

| Field                    | Business Meaning                                    | Constraints                                                                 |
| ------------------------ | --------------------------------------------------- | --------------------------------------------------------------------------- |
| `orgId`                  | The organization                                    | Required; one record per organization                                       |
| `amount`                 | Kudos plus high fives a member may give per period  | Required; positive; default 10                                              |
| `periodType`             | The quota period                                    | `month` · `quarter` · `half` · `year`; default `month`                      |
| `timeZone`               | The organization's IANA time zone (`Europe/Madrid`) | Required; a copy of the organization's, updated from `organization.changed` |
| `maxActiveValues`        | How many values may be active at once               | Required; positive; default 5                                               |
| `activeValueCount`       | How many values are active now                      | Maintained by activating and deactivating; never above `maxActiveValues`    |
| `updatedAt`, `updatedBy` | When and by whom it was last changed                | `YYYY-MM-DDTHH:mm:ss.sssZ`; a `personId`                                    |

## State Lifecycle

None: provisioned once, then changed in place.

## Business Rules

- There is one record per organization, one quota for all values and one cap for all values.
- A reader that finds no record (the milliseconds after the organization's creation) applies the
  defaults: 10 a month, 5 active values.
- Raising or lowering `amount` takes effect immediately for the current period.
- Changing `periodType` starts consumption from zero in the new period type (accepted in BDR-001).
- Activating a value increments `activeValueCount` only while it is below `maxActiveValues`, in the same
  transaction as the value's change; deactivating decrements it.
- Lowering `maxActiveValues` below `activeValueCount` is allowed: the interface warns, no value is
  deactivated, and no value can be activated until the count is below the new maximum.
- An intranet admin or a company admin changes them ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)).

## Relationships

| Related Entity | Relationship | Business Meaning                                 |
| -------------- | ------------ | ------------------------------------------------ |
| Organization   | belongs to   | One record per organization; its time zone       |
| Quota usage    | limits       | Every member's consumption in each period        |
| Value          | caps         | How many of the organization's values are active |

## Where It Lives

Owned by `svc-kudos` (planned repository), in the DynamoDB table `kudosSettings` (partition key `orgId`,
no sort key), provisioned by its `organization.created` consumer, as decided in
[ADR-015](../decisions/ADR-015-kudos-service-and-tables.md).
