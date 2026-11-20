---
type: bdr
scope: business
section_path: business-decisions
last_updated: 2026-11-20
status: proposed
tags:
  [
    mvp,
    onboarding,
    first-run,
    product-tour,
    teams,
    members,
    invitations,
    kudos,
    feed,
    free-plan,
  ]
related_docs:
  [
    business-decisions/README.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    business-decisions/BDR-002-roles-and-paying-entity.md,
    business-decisions/BDR-003-plans-priced-per-person.md,
    business-decisions/BDR-004-mobile-first-kudos-and-chat-channels.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    flows/onboarding.md,
  ]
---

# BDR-005: The MVP's first steps — a simple organization, teams, a guided product tour and member management, on the free plan

**Status:** Proposed
**Date:** 2026-11-20
**Supersedes:** —

> AI-drafted on 2026-11-20 from the author's decisions of 2026-11-19 and 2026-11-20. The open items at
> the end carry proposals from the drafting session that the author has not confirmed yet. A named human
> must own this record before it is accepted (ADR-015).

## Context

The MVP must reach its value fast and still be solid. The value is the first recognition: a person
gives a kudo and sees it in the feed. Product teams call that first experience the **first-run
experience** (FTUE, first-time user experience), and the moment the product makes sense the **aha
moment**. A **product tour** is the guided form of it, which leads the person through the real steps.

What was already decided before this record:

- The customer is an **organization**, and a person joins it through a membership. A person is created
  only by that person; nobody pre-creates one
  ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md),
  [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md) decision 6).
- Onboarding asks for the person's data, then their organization, then offers invitations by link
  ([`flows/onboarding.md`](../flows/onboarding.md)).
- Every organization receives suggested values when it is created
  ([BDR-001](BDR-001-kudos-recognition-rules.md) rule 4). The feed can already be filtered by value
  ([ADR-015](../decisions/ADR-015-kudos-service-and-tables.md), access pattern A1).
- An organization starts on the free plan: up to 5 people and 20 kudos per member a month
  ([BDR-003](BDR-003-plans-priced-per-person.md)).

Nothing groups members inside an organization, nothing lets an administrator create or remove a member,
and nothing guides a new person to their first kudo.

## Decision

1. **The MVP's goal is the first kudo.** A new person gives a kudo and sees it in the feed within minutes
   of signing up.
2. **Creating the organization asks only for its name and industry.** The industry comes from a fixed
   list. The time zone is still detected from the browser
   ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)), and the slug is derived from
   the name instead of being asked.
3. **Teams group members inside an organization.**
   - A team is a named group, for example Platform or HR. A member may belong to several teams.
   - Kudos remain organization-wide ([BDR-001](BDR-001-kudos-recognition-rules.md) rule 1): a team never
     limits who can be recognised.
   - The feed can be narrowed to one team.
4. **Administrators add members, one by one or in bulk.**
   - One by one: name, email, teams, and role in the organization
     ([BDR-002](BDR-002-roles-and-paying-entity.md)). The person receives an invitation.
   - In bulk: a list of emails or a file, with the same columns.
   - The invitee completes or edits their data when joining. The person is still created by the person;
     the invitation only pre-fills it.
5. **Administrators can inactivate or delete a member.** This is also how a member created only to try
   the product is removed after the tour. How the two differ is open item 1.
6. **A guided product tour leads to the first kudo; nothing is created automatically.**
   - After creating the organization, the tour asks the person to create their first team and a member,
     by hand; then to give that member a kudo; then to see it in the feed and filter it by value and by
     team.
   - **Kudos given during the tour consume no quota.** It is the only exception to the quota of
     [BDR-001](BDR-001-kudos-recognition-rules.md).
   - The person can skip or close the tour at any point.
7. **The dashboard looks like a social feed** (the author's reference is Instagram on the web):
   - the organization's kudo feed, newest first;
   - a prominent "give a kudo" button;
   - the active values as a horizontal menu where a social feed shows stories, each filtering the feed;
   - a team filter and a left-hand navigation.

   A received kudo offers "give one back". It is a manual action under the normal rules; nothing replies
   automatically.

8. **Plans in the MVP.** Every organization is on the free plan of
   [BDR-003](BDR-003-plans-priced-per-person.md); the MVP has no trial.
   - **Direction after the MVP:** a time-limited trial with more capacity. When it ends, the organization
     moves to a reduced free plan, for example 5 kudos per member a month instead of 20.
   - That direction is decided in a revision of BDR-003, with the trial's length and capacity.

## Alternatives Considered

### Alternative A: The team is the organization

- **Description:** No new entity; "your team" in the interface means the organization's members.
- **Pros:** Fewer pieces before the MVP.
- **Cons:** No way to narrow the feed to a department, such as Platform or HR.
- **Rejected because:** The author wants the feed narrowed by team from the start.

### Alternative B: A sample team created automatically

- **Description:** When the person skips adding colleagues, the platform creates a team with two
  invented members, so the feed is never empty.
- **Pros:** An instantly populated dashboard.
- **Cons:**
  - Invented members are special records that every context must exclude: the people limit, billing,
    quota and rankings.
  - The feed shows people who do not exist.
- **Rejected because:** The guided tour reaches the same first kudo through the real flows (decided
  2026-11-20).

### Alternative C: An automatic reply kudo

- **Description:** After the person's first kudo, a colleague answers with one, to simulate the human
  interaction.
- **Pros:** The person also experiences receiving a kudo.
- **Cons:** A recognition nobody gave.
- **Rejected because:** The author prefers a manual "give one back" action.

### Alternative D: A demo only in the browser

- **Description:** The tour runs on data the browser invents, with no backend.
- **Pros:** The fastest to build.
- **Cons:** Nothing persists and the dashboard is not real.
- **Rejected because:** The MVP must be solid.

### Alternative E: A time-limited trial in the MVP

- **Description:** Start every organization on a trial of the paid plan.
- **Pros:** It is the commercial model the author wants after the MVP.
- **Cons:** It needs the `trialing` state, end dates and notices before the MVP, and the paid plan has
  nothing extra to try yet.
- **Deferred:** Decided in a revision of BDR-003 after the MVP (decision 8).

## Consequences

### Positive

- The tour exercises the real flows, so it tests the product while it teaches it.
- No invented records leak into limits, billing or rankings.
- The MVP needs no billing.

### Negative

- The MVP's scope grows: teams, creating members with invitations, bulk import, inactivating and
  deleting members.
- Invitation emails need SES with production access (AVL-26), or a shareable link until then.
- Deleting a member touches the rule that a kudo is permanent
  ([BDR-001](BDR-001-kudos-recognition-rules.md) rule 3; open item 1).
- Narrowing the feed by team is a new access pattern for the kudos tables.
- Exempting tour kudos from the quota means the platform, not only the browser, must know whether the
  tour is running.

### Constraints Introduced

- Kudos stay organization-wide. A team narrows what the feed shows, never who can be recognised.
- A person is still created only by that person. Creating a member creates an invitation with
  pre-filled data.
- Kudos given during the product tour consume no quota. No other exception to the quota exists.
- In the MVP every organization is on the free plan.

## Open items before acceptance

Proposals from the drafting session, to be confirmed by the author:

1. **Delete or inactivate.** Proposal:
   - only a member who never joined can be deleted; it removes the invitation and the kudos addressed
     to them, the one exception to [BDR-001](BDR-001-kudos-recognition-rules.md) rule 3;
   - a member who joined can only be inactivated: their kudos stay, they can no longer act, and they
     leave the pickers, the people limit and billing.
2. **Invitations of the members created in the tour.** Proposal: no email is sent during the tour. When
   it ends, the person chooses for each one: send the invitation, or delete it.
3. **Which kudos a team's feed shows.** Proposal: those received by the team's members, by the
   membership they had when the kudo was given.
4. **A role inside a team**, such as a lead. The author mentioned one; it is not defined.
5. **The industry list, and the suggested values for each industry.** This closes
   [BDR-001](BDR-001-kudos-recognition-rules.md) open item 1.
6. **The bulk format.** Proposal: pasted emails and a CSV file in the MVP, since spreadsheets export CSV;
   Excel files later.
7. **The trial:** its length, its capacity and the reduced free plan's numbers, in a revision of
   [BDR-003](BDR-003-plans-priced-per-person.md).
8. **Pending invitations and the 5-person limit.** Proposal: a pending invitation does not count; the
   limit is enforced when it is accepted, as
   [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md) decision 6 already does.

## Realized By (Architecture Decisions)

_To be written, once this record is accepted:_

- A new ADR for teams and team memberships in `svc-organizations`, and the team-feed access pattern,
  which amends [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md).
- Amendments to [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) and
  [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md): membership statuses (active,
  inactive) and deletion; invitations with pre-filled data, created one by one or in bulk.
- An amendment to [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md): kudos given during the
  tour consume no quota, and where the tour's state is kept. ADR-013 decision 5 lets a dismissed tour
  live in the browser; the quota exemption needs it on the server.
- The organization's `industry` in [`data-models/organization.md`](../data-models/organization.md).

## References

- [BDR-001](BDR-001-kudos-recognition-rules.md) — kudo rules, quota, suggested values.
- [BDR-002](BDR-002-roles-and-paying-entity.md) — the roles a member can be given.
- [BDR-003](BDR-003-plans-priced-per-person.md) — the free and paid plans.
- [BDR-004](BDR-004-mobile-first-kudos-and-chat-channels.md) — a kudo as easy as a like.
- [`flows/onboarding.md`](../flows/onboarding.md) — the onboarding this record extends.
