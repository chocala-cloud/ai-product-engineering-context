---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-10-05
status: needs-review
tags: [data-model, comment, kudos]
related_docs:
  [
    data-models/README.md,
    data-models/kudo.md,
    glossary/kudos.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    flows/react-to-kudo.md,
  ]
---

# Data Model: Comment

> `status` is `needs-review`: AI-drafted on 2026-09-30 from the design discussion of 2026-09-29 and revised
> on 2026-10-04 (deletion by the author or an administrator); no code exists yet. Awaiting a named human's
> curation (ADR-015).

## Business Definition

A member's text reply to a kudo, shown under it in the order written. Its author may edit it; its author
or an administrator may delete it. Commenting costs no quota and counts in no ranking.

## Key Fields

| Field                    | Business Meaning                                    | Constraints                |
| ------------------------ | --------------------------------------------------- | -------------------------- |
| `orgId`, `kudoId`        | The kudo commented on                               | Required; the kudo exists  |
| `commentId`              | The comment's identity; orders the comments by time | Required; ULID             |
| `personId`               | The author                                          | Required; a member         |
| `text`                   | The content                                         | Required                   |
| `createdAt`, `updatedAt` | Written and last edited                             | `YYYY-MM-DDTHH:mm:ss.sssZ` |

## State Lifecycle

Created; edited any number of times by its author; deleted by its author or an administrator.

## Business Rules

- Writing a comment adds 1 to the kudo's `commentCount`, and deleting one subtracts 1, in the same
  transaction; editing changes only `text` and `updatedAt`.
- Only the author edits — a condition on the comment (`personId = :me`).
- The author deletes under the same condition; an administrator deletes without it, authorised by Cedar.
  The administrator is an intranet admin or a company admin
  ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)).

## Relationships

| Related Entity | Relationship | Business Meaning    |
| -------------- | ------------ | ------------------- |
| Kudo           | belongs to   | The kudo replied to |
| Membership     | written by   | The author          |

## Where It Lives

Owned by `svc-kudos` (planned repository), in the DynamoDB table `comments` (partition key
`orgId#kudoId`, sort key `commentId`), as decided in
[ADR-015](../decisions/ADR-015-kudos-service-and-tables.md).
