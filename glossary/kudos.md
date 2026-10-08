---
type: reference
scope: system-wide
section_path: arc42/§12-glossary
last_updated: 2026-10-05
status: needs-review
tags: [glossary, ubiquitous-language, kudos, recognition, bounded-context]
related_docs:
  [
    glossary/README.md,
    glossary/organizations.md,
    glossary/subscriptions.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    data-models/kudo.md,
    data-models/like.md,
    data-models/high-five.md,
    data-models/comment.md,
    data-models/value.md,
    data-models/kudos-settings.md,
    data-models/quota-usage.md,
    data-models/member-ranking.md,
    data-models/kudo-ranking.md,
    methodology/ADR-005-glossary-ubiquitous-language.md,
  ]
---

# Glossary — kudos

> `status` is `needs-review`: AI-drafted on 2026-09-30 from the author's answers of 2026-09-29 and revised
> on 2026-10-04 ([BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md)); awaiting a named
> human's curation (ADR-015). No code exists.

The Ubiquitous Language of the **kudos** bounded context (arc42 §12): how members of an organization
recognise each other. These definitions are authoritative _within this context_; where the same word
means something else in another context, the collision is recorded in the [Context Map](README.md).

## Business overview

A member gives a **kudo** to one or several colleagues — one kudo per recipient — for one of the
**values** their company has defined and **activated**, with a message. Recognition is scarce twice over:
only a few values are active at a time, and each member has a **quota** per **quota period**. Both limits
are part of the organization's **kudos settings** (5 active values and 20 kudos a month by default).
Others react: a **like** is a free "nice" anyone can give; a **high five** is joining the recognition,
which counts as one more kudo of the same value to the same recipient and consumes quota. Kudos can be
commented on. The organization sees **rankings** of who gives and receives the most, total and per
value, and the most-liked kudos, for each **ranking window**. Kudos are permanent.

## Terms (owned by this context)

| Term             | Definition                                                                                                                                                                                                                                                                                                                                                                             |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| _Active value_   | A value that new kudos can name. At most the organization's configured number of values (5 by default) are active at once.                                                                                                                                                                                                                                                             |
| _Comment_        | A member's text reply to a kudo; edited only by its author, deleted by its author or an administrator; costs no quota.                                                                                                                                                                                                                                                                 |
| _High five_      | "Chócala" in the interface: a member joining a kudo's recognition. It counts, in every ranking of people, as one more kudo of the same value from them to the kudo's recipient; it consumes 1 of the quota. Neither the kudo's sender nor its recipient may give it; it can be undone only within 15 seconds of giving it, which returns the quota. It is not a kudo card in the feed. |
| _Kudo_           | A permanent, public recognition from one member (the _sender_) to another member (the _recipient_) of the same organization, for one of the organization's active values, with a message. Never edited, never deleted.                                                                                                                                                                 |
| _Kudos settings_ | The organization's configuration of the kudos context: the quota (an amount and a period type, e.g. 20 a month) and the maximum of active values. Every organization has one, with the defaults, from its creation.                                                                                                                                                                    |
| _Like_           | "Me gusta": a free, unlimited reaction to a kudo that anyone in the organization — the sender and the recipient included — can give and remove at any time. It counts only in the most-liked kudos ranking.                                                                                                                                                                            |
| _Quota_          | How many kudos and high fives a member may give in one quota period. One quota for all values.                                                                                                                                                                                                                                                                                         |
| _Quota period_   | The span a quota applies to — a month, a quarter, a half-year or a year — in the organization's time zone. Consumption starts from zero in each new period, and when the period type changes.                                                                                                                                                                                          |
| _Ranking_        | An ordered list, for one organization and one ranking window, of the members who gave or received the most kudos (total or of one value, high fives included), or of the most-liked kudos.                                                                                                                                                                                             |
| _Ranking window_ | The span a ranking covers: a month, a quarter, a half-year, a year, or since the beginning; in the organization's time zone.                                                                                                                                                                                                                                                           |
| _Recipient_      | The member a kudo is for. One kudo has exactly one recipient; sending to several people creates one kudo each.                                                                                                                                                                                                                                                                         |
| _Send_           | The act of giving a kudo with one message and value to one or several recipients; it creates one kudo per recipient and consumes one quota unit per recipient.                                                                                                                                                                                                                         |
| _Sender_         | The member who gave a kudo.                                                                                                                                                                                                                                                                                                                                                            |
| _Value_          | One of the principles an organization defines for itself (e.g. _Ownership_, _Customer first_); every kudo names exactly one. A new organization starts with suggested values; values it creates start inactive, and an administrator activates and deactivates them. Never deleted, because kudos refer to it.                                                                         |

## Enumerations (controlled vocabularies)

| Enum              | Values                                                                                          |
| ----------------- | ----------------------------------------------------------------------------------------------- |
| _QuotaPeriodType_ | `month` · `quarter` · `half` · `year`                                                           |
| _RankingWindow_   | a month (`2026-10`) · a quarter (`2026-Q4`) · a half-year (`2026-H2`) · a year (`2026`) · `ALL` |
| _RankingMetric_   | `given` · `received` (kudos and high fives) · likes (for the most-liked kudos)                  |
| _ValueStatus_     | `inactive` · `active`                                                                           |

## Lifecycle states (if any)

A kudo has no lifecycle: it exists from the moment it is sent and never changes except its counters. A
value is `inactive` when created and moves between `inactive` and `active` at an administrator's request,
within the maximum of active values. The lifecycle of the quota is the quota period.

## Relationships to other contexts

| Concept        | Owned by                                               | How this context relates to it                                                                                                                    |
| -------------- | ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| _Member_       | organizations ([`organizations.md`](organizations.md)) | Senders, recipients and reactors are members: a person identified by (`orgId`, `personId`); there is no member id.                                |
| _Organization_ | organizations ([`organizations.md`](organizations.md)) | Everything in this context belongs to one organization; its time zone sets period boundaries (a copy, from its events).                           |
| _Membership_   | organizations                                          | Read to validate that recipients are members of the organization before a send.                                                                   |
| _Role_         | organizations ([`organizations.md`](organizations.md)) | An _administrator_ of this context is an intranet admin or a company admin ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)). |
