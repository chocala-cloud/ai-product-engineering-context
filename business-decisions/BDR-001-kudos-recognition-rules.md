---
type: bdr
scope: business
section_path: business-decisions
last_updated: 2026-11-21
status: proposed
tags:
  [
    kudos,
    recognition,
    company-values,
    quota,
    high-five,
    like,
    comments,
    rankings,
    leaderboard,
  ]
related_docs:
  [
    business-decisions/BDR-002-roles-and-paying-entity.md,
    business-decisions/BDR-003-plans-priced-per-person.md,
    business-decisions/BDR-005-mvp-first-steps.md,
    business-decisions/README.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    glossary/kudos.md,
    data-models/kudo.md,
    data-models/value.md,
    data-models/high-five.md,
    data-models/like.md,
    data-models/comment.md,
    data-models/kudos-settings.md,
    data-models/member-ranking.md,
    data-models/kudo-ranking.md,
    flows/send-kudos.md,
    flows/react-to-kudo.md,
  ]
---

# BDR-001: Kudos — members recognise each other against their company's values, within a quota the company sets, and a high five counts as one more kudo

**Status:** Proposed
**Date:** 2026-09-30 (revised 2026-10-04 and 2026-10-05)
**Supersedes:** —

> AI-drafted on 2026-09-30 from the author's answers in the design discussion of 2026-09-29, and revised
> in place on 2026-10-04 (still `proposed`) with the author's answers of that day: the half-year quota
> period, values created inactive with a maximum of active ones, the high five's undo window, and who
> may edit and delete comments; and on 2026-10-05: a 15-second undo window, suggested values for a new
> organization, and lowering the cap with a warning. A named human must own this record — verify every rule below — before it
> is accepted (ADR-015). No code exists.
>
> **Amended on 2026-11-20** by [BDR-005](BDR-005-mvp-first-steps.md) (still `proposed`): kudos given
> during the product tour consume no quota, the only exception to rules 5 and 6. Revised on 2026-11-21:
> deleting a member who never joined removes the kudos given to them, the one exception to rule 3
> (BDR-005 decision 5). Also on 2026-11-21 (BDR-005 decision 9): every organization starts with the same
> five suggested values, which it may rename, replace or remove; on the free plan it has at most five,
> for the whole organization, so "creating values is not limited" in rule 4 holds only on the paid plan,
> where values may also be defined per team.
>
> **Revised again on 2026-11-21** from BDR-005 decisions 8 and 9:
>
> - **The five suggested values** are teamwork, effort, creativity, a positive attitude and excellence.
>   This answers open item 1.
> - **A team value is aligned with one organization value.** The rankings by value of rule 9 count it
>   toward that organization value, and on its own. Removing or replacing an organization value requires
>   reassigning the team values aligned with it; deactivating it does not. A reassignment never moves
>   past kudos between organization values in the rankings.
> - **A send to several people (rule 2)** offers only the team values every recipient shares, plus the
>   giver's, so each of its kudos is valid on its own.
> - **The values a kudo may name** (rule 1) are the organization's active values plus those of the
>   giver's teams and the recipient's teams.
> - **The default quota of rule 5 is 10 a month**, the free plan's cap (20 until then). Kudos not given in
>   a period are lost; rule 6 already resets the quota every period, so nothing carries over on any plan.

## Context

Companies on the platform want their members to recognise each other publicly and to see who embodies
the company's values. A recognition that costs nothing is given without thought and loses its worth, so
recognition has to be scarce; a company also wants to decide how scarce, because a ten-person startup
and a three-hundred-person firm do not want the same rhythm. The same applies to the values themselves:
a company may write many, but recognition only means something if it focuses on a few at a time. Beyond
giving recognition, members react to it: sometimes only to say "nice", sometimes to join it ("I
recognise this too"). Those two reactions have different weight and must not share rules. Finally, the
company wants to see the result: who gives, who receives, and which values are recognised, per period.

## Decision

1. **A kudo is a public recognition from one member to another member of the same organization, tied to
   one of the company's active values and carrying a message.**
2. **One message to several people is several kudos.** A member may address a kudo to a list of
   colleagues; each recipient receives an independent kudo with the same message and value.
3. **A kudo is permanent.** Once given it cannot be edited or deleted.
4. **Each organization defines its own values, and only a few are active at a time.** A value is created
   **inactive**; an administrator activates and deactivates it. The number of active values at once has
   a maximum the organization configures (**5 by default**). Only active values can be named in a new
   kudo; existing kudos keep their value when it is deactivated. Creating values is not limited. **A new
   organization starts with a set of suggested values**, so its members can give kudos from the first
   day. **Lowering the maximum below the number of active values is allowed**: the screen warns, no value
   is deactivated, and no value can be activated until the count is below the new maximum.
5. **Recognition is limited by a quota the organization configures:** an amount per period, the period
   being a month, a quarter, a half-year or a year (e.g. 10 a month, 100 a quarter). There is **one quota
   per member for all values**. Every new organization starts with **10 a month** without configuring
   anything (20 until 2026-11-21, BDR-005 decision 8). _Since 2026-11-17:_ the quota is entirely the organization's policy on paid plans. On the free
   plan it cannot exceed the plan's kudos cap
   ([BDR-003](BDR-003-plans-priced-per-person.md)).
6. **Sending a kudo to N people consumes N of the sender's quota.** When the quota is exhausted, no more
   kudos or high fives can be given until the next period.
7. **Two reactions, with different weight:**
   - **Like** ("me gusta"): free, unlimited, anyone in the organization — including the kudo's sender
     and recipient — can like and unlike at any time. Likes do not count in any ranking of people.
   - **High five** ("chócala"): the member joins the recognition, and it **counts as one more kudo of the
     same value from them to the same recipient**. It consumes 1 of their quota. Neither the kudo's
     sender nor its recipient can high-five it. It can be **undone only within 15 seconds of giving
     it** — an "oops, wrong tap" — and undoing it returns the quota; after that window it is permanent.
   - A member may both like and high-five the same kudo.
8. **Comments.** Any member may comment on a kudo. A comment can be **edited by its author** and
   **deleted by its author or by an administrator**. Comments cost no quota and count in no ranking.
   Throughout this record, **administrator** means an **intranet admin** — or a **company admin**,
   which includes it ([BDR-002](BDR-002-roles-and-paying-entity.md)).
9. **Rankings per organization**, each for the month, quarter, half-year, year and since the beginning:
   who gave the most kudos, who gave the most of a given value, who received the most, who received the
   most of a given value (high fives count as kudos in all four), and the most-liked kudos (total and per
   value). The period boundaries follow the organization's time zone.
10. **The organization's time zone** is captured from the member's browser when the organization is
    created and confirmed by them; it is one per organization, never the requester's own.
11. **A change of the quota's period type** (e.g. monthly to quarterly) starts the new period's
    consumption from zero; this is accepted.
12. **Free-form analytics** (arbitrary date ranges, combined filters, exports) are out of scope for now.

## Alternatives Considered

### Alternative A: A single reaction that both signals and consumes quota

- **Description:** Only "like", which costs quota and counts in the rankings.
- **Pros:** One concept; simpler interface.
- **Cons:** A light "nice" costs the same as a real recognition, so people stop reacting; the rules
  (who may, when it can be undone) become a compromise between two intentions.
- **Rejected because:** The author separated the two on 2026-09-29 once the rules made the conflation
  visible.

### Alternative B: A quota per value

- **Description:** Each value has its own allowance (10 Ownership, 5 Customer first a month).
- **Pros:** Steers recognition towards under-used values.
- **Cons:** More configuration for every company; harder to explain.
- **Rejected because:** The author chose one quota for all values; a per-value quota remains a possible
  later extension.

### Alternative C: Undoing a high five during the whole quota period

- **Description:** A high five can be withdrawn any time before its quota period ends, returning the
  quota (the rule of 2026-09-29).
- **Pros:** Maximum freedom for the member.
- **Cons:** Recognition becomes revocable for weeks; rankings move backwards long after the fact.
- **Rejected because:** On 2026-10-04 the author limited undo to a short window for mistaken taps; a high
  five is otherwise as permanent as a kudo.

### Alternative D: Unlimited recognition and unlimited active values

- **Description:** No quota and no cap on active values.
- **Pros:** No configuration, no friction.
- **Cons:** Kudos become noise, rankings reward volume, and recognition spreads over too many values to
  mean anything.
- **Rejected because:** Scarcity — of kudos and of values — is what makes a kudo mean something.

## Consequences

### Positive

- Each company controls how scarce recognition is and which few values it focuses on; a new company
  works from its first day, with the default quota and the suggested values.
- Likes keep the feed lively without devaluing recognition; high fives let a team join a recognition.
- Rankings show values in action, per period, without manual reporting.

### Negative

- A member's profile may show more received kudos than kudo cards (high fives count but are not cards);
  the interface must explain it.
- Kudos cannot be corrected once sent, and a high five only within seconds.
- Changing the quota's period type mid-period resets consumption.
- After the maximum of active values is lowered, an organization may run above it until values are
  deactivated.

### Constraints Introduced

- A kudo belongs to exactly one organization and names one of that organization's values, active when
  the kudo is sent; sender and recipient are members of that organization and different persons.
- Kudos are never edited or deleted.
- No value can be activated while the active ones reach the configured maximum; creating values is
  unlimited; lowering the maximum never deactivates a value.
- Every kudo and every high five consumes quota; a like, a comment and a view never do.
- A high five counts, in every ranking of people, exactly as a kudo of the same value from its giver to
  the kudo's recipient.
- Neither the sender nor the recipient of a kudo can high-five it; anyone in the organization can like it.
- A high five can be undone only within 15 seconds of being given, and undoing it returns the quota; a
  like can be undone at any time.
- Only its author edits a comment; its author or an administrator deletes it.
- Period boundaries (quota and rankings) follow the organization's single time zone.

## Open items before acceptance

1. The suggested values a new organization receives, and whether they arrive active (up to the default
   maximum of 5) or inactive. _Partly answered on 2026-11-21_ by
   [BDR-005](BDR-005-mvp-first-steps.md) decision 9: teamwork, effort, creativity, a positive attitude
   and excellence. Whether they arrive active is still open; rule 4's "kudos from the first day" implies
   that they do.
2. ~~Which administrator role administers the kudos context~~ — decided on 2026-10-05: the intranet
   admin, and the company admin through inclusion ([BDR-002](BDR-002-roles-and-paying-entity.md)).

## Realized By (Architecture Decisions)

- [`decisions/ADR-015-kudos-service-and-tables.md`](../decisions/ADR-015-kudos-service-and-tables.md) —
  the `svc-kudos` service, its DynamoDB tables, how the rules are enforced in writes and how rankings are
  precomputed.

## References

- [`glossary/kudos.md`](../glossary/kudos.md) — the vocabulary.
- [`flows/send-kudos.md`](../flows/send-kudos.md), [`flows/react-to-kudo.md`](../flows/react-to-kudo.md) —
  the target runtime behaviour.
