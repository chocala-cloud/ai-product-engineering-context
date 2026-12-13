---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-12-13
status: needs-review
tags: [data-model, value, active-value, suggested-values, kudos]
related_docs:
  [
    data-models/README.md,
    data-models/kudo.md,
    data-models/kudos-settings.md,
    glossary/kudos.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-015-kudos-service-and-tables.md,
  ]
---

# Data Model: Value

> `status` is `needs-review`: AI-drafted on 2026-09-30 from
> [BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md), revised on 2026-10-04 (values are
> created inactive; a cap on active values) and on 2026-10-05 (suggested values for a new organization;
> lowering the cap). No code exists yet. Awaiting a named human's curation (ADR-015).

## Business Definition

One of the principles an organization defines for itself — _Ownership_, _Customer first_ — and against
which its members recognise each other: every kudo names exactly one value. Each organization has its own
list, which may be long; only a few are **active** at a time — the ones new kudos can name — up to the
maximum in the organization's [kudos settings](kudos-settings.md). A new organization starts with a set of
**suggested values**, so its members can recognise each other from the first day; the organization then
adapts them. Vocabulary: [`glossary/kudos.md`](../glossary/kudos.md).

## Key Fields

| Field                    | Business Meaning                                      | Constraints                                             |
| ------------------------ | ----------------------------------------------------- | ------------------------------------------------------- |
| `orgId`                  | The organization that defined it                      | Required                                                |
| `valueId`                | The value's identity                                  | Required; ULID; immutable                               |
| `name`                   | What members see; orders the list of active values    | Required                                                |
| `description`            | What the value means in that company                  | Optional                                                |
| `status`                 | Whether new kudos can name it                         | `INACTIVE` · `ACTIVE`; `INACTIVE` on creation           |
| `activeOrgId`            | Present only while active; puts it in the active list | Equals `orgId` when `status = ACTIVE`; absent otherwise |
| `createdAt`, `updatedAt` | Creation and last change                              | `YYYY-MM-DDTHH:mm:ss.sssZ`                              |

## State Lifecycle

1. **`INACTIVE`** — on creation by an administrator, and after deactivation. No new kudo can name it;
   existing kudos and rankings keep referring to it.
2. **`ACTIVE`** — an administrator activated it while the organization had fewer active values than its
   maximum. New kudos can name it.

A value moves between the two states any number of times. It is never deleted.

## Business Rules

- A new organization receives the suggested values when it is created, from `organization.created`.
  _Since 2026-12-13_ they are the five of its category, served by the catalogue module ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md)
  decision 9): Work — Ownership, Customer first, Teamwork, Bold ideas, Integrity; Sports and esports —
  Effort, Team play, Good comms, Leadership, Clutch moment; Education — Helping out, Curiosity,
  Perseverance, Teamwork, Great idea; Community and personal — Showing up, Kindness, Initiative,
  Generosity, Teamwork. Whether they arrive active is open (BDR-001 open item 1). Their codes, English
  names and descriptions are constants of the catalogue module (AVL-75), in
  `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/catalog/src/modulith_core/catalog/domain/model/catalog.py`;
  the web translates them by code.
- Creating values is unlimited; activating one is allowed only while the organization's active values are
  below `maxActiveValues` — enforced by a counter in the kudos settings, changed in the same transaction.
- Lowering `maxActiveValues` below the number of active values is allowed: the interface warns, no value
  is deactivated, and no value can be activated until the count is below the new maximum.
- A state change is conditioned on the current state, so a repeated request never counts twice.
- `status` and `activeOrgId` always change together.
- An intranet admin or a company admin creates, renames, activates and deactivates values
  ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)).

## Relationships

| Related Entity | Relationship  | Business Meaning                                   |
| -------------- | ------------- | -------------------------------------------------- |
| Organization   | belongs to    | Each organization defines its own values           |
| Kudos settings | capped by     | The maximum of active values and the current count |
| Kudo           | recognised by | Every kudo names exactly one value                 |

## Where It Lives

Owned by `svc-kudos` (planned repository), in the DynamoDB table `values` (partition key `orgId`, sort key
`valueId`), with the sparse index `byActive` (`activeOrgId` / `name`) that holds only the active values,
as decided in [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md). The entity is singular here,
as every data model is; the table is plural, as every table is.
