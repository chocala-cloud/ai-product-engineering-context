---
type: bdr
scope: business
section_path: business-decisions
last_updated: 2026-11-21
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
    values,
    rankings,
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
**Date:** 2026-11-20 (revised 2026-11-21)
**Supersedes:** —

> AI-drafted on 2026-11-20 from the author's decisions of 2026-11-19 and 2026-11-20. **Revised on
> 2026-11-21** with the author's answers to every open item:
>
> - teams, members, deleting and inactivating them, and the tour (decisions 3 to 6);
> - the slug typed like a repository name on GitHub, reversing the draft, and the kind of group with its
>   own fields (decision 2);
> - the free plan's numbers: three people and ten kudos per person a month, unused kudos lost
>   (decision 8);
> - the values: the five every organization starts with, the free plan's cap, team values aligned with
>   the organization's, and which values a kudo can use (decision 9);
> - later the same day: the free plan does not expire (decision 8); a kudo's values are offered in the
>   order organization, recipient's teams, giver's teams; a send to several people offers only the team
>   values every recipient shares; removing or replacing an organization value reassigns its team
>   values, while deactivating it keeps them; and rankings keep each kudo's alignment at the time it
>   was given (decision 9).
>
> The one open item left concerns the paid plan and does not block the MVP. A named human must own this record
> before it is accepted (ADR-015).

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
- An organization starts on the free plan of [BDR-003](BDR-003-plans-priced-per-person.md), set on
  2026-11-17 at up to 5 people and 20 kudos per member a month. Decision 8 lowers both.
- The rankings already count kudos per value ([BDR-001](BDR-001-kudos-recognition-rules.md) rule 9).

Nothing groups members inside an organization, nothing lets an administrator create or remove a member,
and nothing guides a new person to their first kudo. The author also sees the product beyond companies:
a sports team, a group of friends or a small community can recognise each other the same way.

## Decision

1. **The MVP's goal is the first kudo.** A new person gives a kudo and sees it in the feed within minutes
   of signing up.
2. **Creating the organization asks for its name, its slug and what kind of group it is.**
   - **The slug is typed by the person, like a repository name on GitHub** (decided 2026-11-21). It is
     proposed from the name and can be changed; it accepts lowercase letters, digits and hyphens within a
     length limit, and refuses reserved words. Availability is checked as the person types, and when the
     slug is taken the screen suggests free alternatives. This is the behaviour
     [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 4 already
     describes.
   - **First the kind of group, then the fields of that kind** (decided 2026-11-21). The person picks what
     kind of group it is, and the screen asks for the details of that kind, which the platform keeps as
     the organization's data. The lists aim to cover every kind of group; they start as below and can grow
     without a new decision:
     - **Company** — its sector (technology and software; retail and e-commerce; health and care;
       education and training; finance and insurance; manufacturing and industry; construction and real
       estate; hospitality, tourism and food service; transport and logistics; professional services;
       marketing, media and communication; energy and utilities; agriculture and food; public sector;
       non-profit; other) and its size, as a range of people;
     - **Sports team or club** — its sport;
     - **School, class or academy** — its level;
     - **Community, association or NGO** — its focus;
     - **Friends or family** — nothing more;
     - **Other** — a short description.
   - The kind of group describes the organization. It does not choose the values (decision 9).
   - The time zone is still detected from the browser
     ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)).
3. **Teams group members inside an organization.**
   - A team is a named group, for example Platform or HR. A member may belong to several teams.
   - Kudos remain organization-wide ([BDR-001](BDR-001-kudos-recognition-rules.md) rule 1): a team never
     limits who can be recognised.
   - **A team's feed shows the kudos its members received**, by the teams they belonged to when each
     kudo was given (decided 2026-11-21).
   - Teams have no roles of their own in the MVP.
4. **Administrators add members, one by one or in bulk.**
   - One by one: name, email, teams, role in the organization
     ([BDR-002](BDR-002-roles-and-paying-entity.md)) and, optionally, the member's **title**, such as
     "Product designer". The title is information on the member's profile and grants nothing (decided
     2026-11-21).
   - **In bulk: a CSV file, one row per member with every field of the one-by-one form** (decided
     2026-11-21). Any spreadsheet exports CSV, and the platform offers a template to download.
   - The person receives an invitation, and completes or edits their data when joining. The person is
     still created by the person; the invitation only pre-fills it.
   - **A pending invitation does not count toward the plan's people limit**; the limit is checked when
     one is accepted, as [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md) decision 6
     already does (decided 2026-11-21).
5. **Administrators can delete a member who never joined, and inactivate one who did** (decided
   2026-11-21).
   - Deleting removes the invitation and the kudos given to that member. It is the one exception to
     [BDR-001](BDR-001-kudos-recognition-rules.md) rule 3, which keeps kudos permanent.
   - Inactivating keeps the member's kudos; the member can no longer act and leaves the pickers, the
     people limit and billing.
   - This is how a member created only to try the product is removed after the tour.
6. **A guided product tour leads to the first kudo; nothing is created automatically.**
   - After creating the organization, the tour asks the person to create their first team and a member,
     by hand; then to give that member a kudo; then to see it in the feed and filter it by value and by
     team.
   - **No email is sent to a member created during the tour.** When the tour ends, the person chooses for
     each one: send the invitation, or delete the member (decided 2026-11-21).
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
   [BDR-003](BDR-003-plans-priced-per-person.md), the entry plan, with these numbers (decided 2026-11-21,
   replacing the 5 people and 20 kudos of 2026-11-17):
   - **at most three people** in the organization, the person who created it included;
   - **ten kudos per person a month**, high fives included
     ([BDR-001](BDR-001-kudos-recognition-rules.md) rule 7). It is the default quota and the most the
     organization can set;
   - **kudos not given in a month are lost.** Nothing carries over to the next month;
   - **it does not expire**, for now: an organization may stay on it as long as it wants.

   The numbers let a small group try the product and give a larger one a reason to pay. Once paying, the
   organization sets the kudos per member or per team as it wants, and the price grows with its members,
   which is what BDR-003 already decided for the paid plan.

9. **The values to give kudos with depend on the plan** (decided 2026-11-21).
   - **Every organization starts with the same five values**, chosen to fit any kind of group:
     **teamwork**, **effort**, **creativity**, **a positive attitude** and **excellence**, for whoever does
     the best work or stands out. Excellence replaced the proposed "helping others", which overlapped
     teamwork. This answers [BDR-001](BDR-001-kudos-recognition-rules.md) open item 1.
   - **On the free plan an organization has at most five values, for the whole organization.** It may
     rename, replace or remove the five it starts with; it may keep fewer, never more.
   - **On the paid plan the organization configures its values as it wants**: for the whole
     organization, per team, or both, beyond five. The rules of
     [BDR-001](BDR-001-kudos-recognition-rules.md) rule 4 (created inactive, a maximum of active values
     the organization sets) apply to them.
   - **Every team value is aligned with one organization value.** A team that defines its own value
     chooses which of the organization's values it belongs to. The rankings by value
     ([BDR-001](BDR-001-kudos-recognition-rules.md) rule 9) then work at two levels: an organization
     value counts its own kudos plus those of every team value aligned with it, and each team value also
     has its own ranking.
   - **When giving a kudo, the giver chooses among three sets of values**, shown in this order: the
     organization's, those of the teams the recipient belongs to, and those of the teams the giver
     belongs to. Recognising someone from another team can therefore use that team's own values. A team
     the giver and the recipient share appears once.
   - **A kudo to several people offers only the team values every recipient shares.** Every recipient
     receives the same value ([BDR-001](BDR-001-kudos-recognition-rules.md) rule 2), so the send offers
     the organization's values, those of the teams every recipient belongs to, and the giver's, in that
     order. Each kudo of the send is then valid on its own. Recipients of one team see that team's
     values; recipients of different teams see the organization's and the giver's.
   - **Removing or replacing an organization value requires reassigning its team values.** Each team
     value aligned with it moves to another organization value, which the administrator chooses, before
     the change completes. Renaming it keeps the alignment, since it is the same value. Deactivating it
     also keeps the alignment, because it can be undone.
   - **Rankings keep each kudo's alignment at the time it was given.** A reassignment does not move past
     kudos from one organization value to another, as the team feed counts the teams a member had when
     each kudo was given (decision 3).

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
- **Pros:** It pushes toward paying sooner.
- **Cons:** It needs the `trialing` state, end dates and notices before the MVP, and the paid plan has
  nothing extra to try yet.
- **Rejected for now:** the free plan does not expire (decided 2026-11-21). A trial can return when the
  paid plan has something to try.

### Alternative F: A slug derived from the name, never asked

- **Description:** The platform derives the slug and resolves a taken one with a suffix.
- **Pros:** One field fewer.
- **Cons:** The person does not choose the name of their organization's address.
- **Rejected because:** The author wants it typed and checked like a repository name on GitHub (decided
  2026-11-21, reversing the draft of 2026-11-20).

## Consequences

### Positive

- The tour exercises the real flows, so it tests the product while it teaches it.
- No invented records leak into limits, billing or rankings.
- The MVP needs no billing.

### Negative

- The MVP's scope grows: teams, creating members with invitations, bulk import, inactivating and
  deleting members.
- Invitation emails need SES with production access (AVL-26), or a shareable link until then.
- Deleting a member who never joined removes kudos, an exception to
  [BDR-001](BDR-001-kudos-recognition-rules.md) rule 3.
- Narrowing the feed by team is a new access pattern for the kudos tables.
- Exempting tour kudos from the quota means the platform, not only the browser, must know whether the
  tour is running.
- Checking slug availability as the person types needs a rate-limited lookup.
- With three people, most of a bulk import on the free plan cannot join. Every row becomes an
  invitation, but only two can be accepted before the organization pays
  ([BDR-003](BDR-003-plans-priced-per-person.md) open item 2 decides what the others see).
- A kudo given with a team value updates two rankings by value: the team value's and that of the
  organization value it is aligned with.

### Constraints Introduced

- Kudos stay organization-wide. A team narrows what the feed shows, never who can be recognised.
- A person is still created only by that person. Creating a member creates an invitation with
  pre-filled data.
- Only a member who never joined can be deleted; a member who joined can only be inactivated.
- No email reaches a member created during the tour until the person confirms it at the end.
- Kudos given during the product tour consume no quota. No other exception to the quota exists.
- In the MVP every organization is on the free plan.
- The free plan allows at most three people and ten kudos per person a month. Kudos not given in a month
  are lost. The free plan does not expire.
- On the free plan an organization has at most five values, editable and organization-wide; values per
  team, and more than five, belong to the paid plan.
- Every team value is aligned with exactly one organization value, and counts toward it in the rankings.
  An organization value is removed or replaced only after its team values are reassigned.
- A kudo's value is an active value of the organization, of a team the giver belongs to, or of a team
  the recipient belongs to. Every kudo of a send to several people meets this on its own.
- A kudo counts in the rankings under the alignment its value had when the kudo was given.

## Open items

None blocks this record. One question concerns the paid plan and is decided after the MVP:

1. **How a paying organization limits kudos per team**, beside the per-member quota of
   [BDR-001](BDR-001-kudos-recognition-rules.md) rule 5. Decided in a revision of
   [BDR-003](BDR-003-plans-priced-per-person.md).

## Realized By (Architecture Decisions)

_To be written in AVL-43, before this record is merged:_

- A new ADR for teams and team memberships in `svc-organizations`, and the team feed (the kudos
  received by a team's members), which amends
  [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md)'s access patterns.
- Amendments to [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) and
  [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md): membership statuses (active,
  inactive) and deletion before joining; invitations with pre-filled data and an optional title, one by
  one or from a CSV; members created during the tour held without an email.
- An amendment to [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md): kudos given during the
  tour consume no quota, and where the tour's state is kept. ADR-013 decision 5 lets a dismissed tour
  live in the browser; the quota exemption needs it on the server.
- An amendment to [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) for values:
  - the free plan's cap of five values, seeded with the five of decision 9;
  - values defined per team on the paid plan, each aligned with one organization value, and reassigned
    when that organization value is removed or replaced;
  - the values a kudo may use: the organization's, the recipient's teams' and the giver's teams', and in
    a send to several people only the team values every recipient shares;
  - the rankings by organization value, counting the team values aligned with it under the alignment
    each kudo had when it was given.
- An amendment to [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md) and
  [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) for the free plan's numbers. They are
  applied in place on 2026-11-21: three people and a cap of ten kudos.
- The data models (the organization's kind of group and its fields, teams, membership statuses,
  invitations) follow the
  implementation ([ADR-018](../methodology/ADR-018-versioning-main-source-of-truth.md)).

## References

- [BDR-001](BDR-001-kudos-recognition-rules.md) — kudo rules, quota, suggested values.
- [BDR-002](BDR-002-roles-and-paying-entity.md) — the roles a member can be given.
- [BDR-003](BDR-003-plans-priced-per-person.md) — the free and paid plans, and the pricing benchmark.
- [BDR-004](BDR-004-mobile-first-kudos-and-chat-channels.md) — a kudo as easy as a like.
- [`flows/onboarding.md`](../flows/onboarding.md) — the onboarding this record extends.
