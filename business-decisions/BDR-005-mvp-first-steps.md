---
type: bdr
scope: business
section_path: business-decisions
last_updated: 2026-12-13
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
    decisions/ADR-018-teams-and-team-feed.md,
    decisions/ADR-019-notifications-module-command-queue-ses.md,
    flows/onboarding.md,
  ]
---

# BDR-005: The MVP's first steps — a simple organization, teams, a guided product tour and member management, on the free plan

**Status:** Proposed
**Date:** 2026-11-20 (revised 2026-11-21, 2026-11-22, 2026-11-23 and 2026-12-11)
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
>
> **Revised on 2026-11-22** with the author's answers for AVL-46:
>
> - on the free plan an organization has **one team**; more teams belong to the paid plan (decisions 3
>   and 8);
> - **bulk import belongs to the paid plan**; on the free plan members are added one by one (decisions 4
>   and 8);
> - **one member per email**: adding again someone invited who has not joined resends the invitation
>   (decision 4).
>
> **Revised on 2026-11-23** with the author's answer for AVL-46: skipping the tour applies only to the
> device where it was skipped; finishing it applies on every device (decision 6). Also that day, with the
> author's agreement to the rest of the AVL-46 research: what the MVP's first stage ships, and what
> waits for the next stage or the paid plan (decision 10).
>
> **Revised on 2026-12-11** with the agreements of 2026-12-09 recorded in the AVL-30 plan and the
> author's decisions of 2026-12-11:
>
> - an **e-sports team** is a kind of group of its own, with its game (decision 2);
> - **only a person's first organization is free**; every other is paid, per person (decision 8);
> - **one member per person**: an invitation creates the invitee's account, so the same email is always the
>   same person (decision 4);
> - the free plan has **five people**, the creator included, confirmed by the author the same day
>   (decision 8; it said three since 2026-11-21).
>
> **Revised on 2026-12-13 by AVL-80** with the author's decisions of 2026-12-12 and 2026-12-13, taken from the
> onboarding design while reviewing AVL-30:
>
> - the kind of group has **two levels**, 4 categories and 9 kinds, each with optional details; a
>   company's sector is gone (decision 2);
> - **only free organizations count** toward a person's free one: paying for it gives the place back
>   (decision 8);
> - **the starting values depend on the category**, five per category, from the design (decision 9);
> - the categories, kinds, values and plans are served by a **catalogue module**, in English, and the web
>   translates them (decisions 2 and 9).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).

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
     the organization's data. The lists aim to cover every kind of group and can grow without a new
     decision. _Since 2026-12-12_ (the onboarding design) the person first picks a **category**, then a
     **kind** inside it, and **every detail is optional**:
     - **Work** (a company or a team inside one): **a company** — which company, and how many people work
       there, as a range; **a team in a company** — which company;
     - **Sports and esports** (a team, club or gaming roster): **a sports team or club** — which sport;
       **an esports team** — which game;
     - **Education** (students, a class or a course): **students** — the school or university; **a class
       or course** — the school or course;
     - **Community and personal** (volunteers, friends, family and more): **volunteers or a non-profit** —
       which cause; **friends and family** — nothing more; **something else** — what brings them together.

     Until 2026-12-12 the list had seven kinds, a company with its sector among them; the sector is gone.

   - The kind of group describes the organization. _Since 2026-12-13_ its category chooses the values it
     starts with (decision 9).
   - The time zone is still detected from the browser
     ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)), and it is required.
   - The machine names are upper case (since 2026-12-12): the categories `WORK`, `SPORTS`, `EDUCATION` and
     `COMMUNITY`, and the kinds `COMPANY`, `COMPANY_TEAM`, `SPORTS_TEAM`, `ESPORTS_TEAM`, `STUDENTS`,
     `CLASS`, `VOLUNTEERS`, `FRIENDS_FAMILY` and `OTHER`, stored as the organization's `category` and
     `kind` with that kind's fields in `kindDetails`
     ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 5). A catalogue
     module lists them with English names, and the web translates them; the backend keeps one language.

3. **Teams group members inside an organization.**
   - A team is a named group, for example Platform or HR. A member may belong to several teams.
   - Kudos remain organization-wide ([BDR-001](BDR-001-kudos-recognition-rules.md) rule 1): a team never
     limits who can be recognised.
   - **A team's feed shows the kudos its members received**, by the teams they belonged to when each
     kudo was given (decided 2026-11-21).
   - Teams have no roles of their own in the MVP.
   - **On the free plan an organization has one team** (decided 2026-11-22); more teams belong to the paid
     plan.
4. **Administrators add members, one by one or in bulk.**
   - One by one: name, email, teams, role in the organization
     ([BDR-002](BDR-002-roles-and-paying-entity.md)) and, optionally, the member's **title**, such as
     "Product designer". The title is information on the member's profile and grants nothing (decided
     2026-11-21).
   - **In bulk: a CSV file, one row per member with every field of the one-by-one form** (decided
     2026-11-21). Any spreadsheet exports CSV, and the platform offers a template to download. **Bulk
     import belongs to the paid plan** (decided 2026-11-22); on the free plan members are added one by
     one.
   - The person receives an invitation, and completes or edits their data when joining. The person is
     still created by the person; the invitation only pre-fills it. _Since 2026-12-11_ the invitation also
     creates the person's account when they have none, and a new account's invitation brings a temporary
     password, replaced at the first sign-in
     ([ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md)).
   - **A pending invitation does not count toward the plan's people limit**; the limit is checked when
     one is accepted, as [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md) decision 6
     already does (decided 2026-11-21).
   - **One member per email in an organization** (decided 2026-11-22), which since 2026-12-11 is one
     member per person: an email leads to one account. Adding again, one by one or in
     bulk, someone who was invited and has not joined sends the invitation again, with a new link that
     voids the previous one. Someone who already joined, or was inactivated, receives nothing. A member
     held by the tour receives their invitation.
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
   - The person can skip or close the tour at any point. Skipping it hides the tour only on that device;
     finishing it hides it for that person in that organization on every device (decided 2026-11-23).
7. **The dashboard looks like a social feed** (the author's reference is Instagram on the web):
   - the organization's kudo feed, newest first;
   - a prominent "give a kudo" button;
   - the active values as a horizontal menu where a social feed shows stories, each filtering the feed;
   - a team filter and a left-hand navigation.

   A received kudo offers "give one back". It is a manual action under the normal rules; nothing replies
   automatically.

8. **Plans in the MVP.** Every organization is on the free plan of
   [BDR-003](BDR-003-plans-priced-per-person.md), the entry plan, with these numbers (decided 2026-11-21,
   replacing the 5 people and 20 kudos of 2026-11-17; the people set back to five on 2026-12-11):
   - **at most five people** in the organization, the person who created it included;
   - **ten kudos per person a month**, high fives included
     ([BDR-001](BDR-001-kudos-recognition-rules.md) rule 7). It is the default quota and the most the
     organization can set;
   - **kudos not given in a month are lost.** Nothing carries over to the next month;
   - **it does not expire**, for now: an organization may stay on it as long as it wants;
   - **one team** (decided 2026-11-22);
   - **no bulk import**: members are added one by one (decided 2026-11-22);
   - **one free organization per person** (decided 2026-12-09 as "the first"). An organization always
     starts on the free plan of its creator's individual subscriber
     ([BDR-002](BDR-002-roles-and-paying-entity.md) decision 5); a further one is paid, per person, and
     creating it is refused until the payment flow exists (open item 3). _Since 2026-12-12_ only free
     organizations count: a person who pays for their free group may create another free one, and raising
     the number of free organizations is a change of the plan catalogue only.

   The numbers let a small group try the product and give a larger one a reason to pay. Once paying, the
   organization sets the kudos per member or per team as it wants, and the price grows with its members,
   which is what BDR-003 already decided for the paid plan.

9. **The values to give kudos with depend on the plan** (decided 2026-11-21).
   - **Every organization starts with the five values of its category** (decided 2026-12-13, from the
     onboarding design; until then every group started with the same five: teamwork, effort, creativity, a
     positive attitude and excellence). Every kind of a category starts with the same five:
     - **Work:** Ownership, Customer first, Teamwork, Bold ideas, Integrity;
     - **Sports and esports:** Effort, Team play, Good comms, Leadership, Clutch moment;
     - **Education:** Helping out, Curiosity, Perseverance, Teamwork, Great idea;
     - **Community and personal:** Showing up, Kindness, Initiative, Generosity, Teamwork.

     The screen says the group can rename or replace them at any time. The catalogue module serves them;
     their descriptions are still to be written. This answers
     [BDR-001](BDR-001-kudos-recognition-rules.md) open item 1.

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

10. **The MVP ships in stages** (decided 2026-11-23).
    - **First stage, all on the free plan:** organizations with their slug and kind of group, one team,
      members added one by one, invitations, email notifications, kudos, the feed with its value and
      team filters, the quota and the product tour.
    - **Next stage:** likes, high fives, comments and rankings
      ([BDR-001](BDR-001-kudos-recognition-rules.md) rules 7 to 9), and in-app notifications. A high five
      gives again a kudo someone else gave and consumes the giver's quota; a like is a reaction and
      consumes nothing.
    - **With the paid plan:** more teams, team values, more than five values and bulk import.

    The rules above that concern the later stages, such as the rankings by value, stay decided and apply
    when those stages ship.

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
- Bulk import is a paid-plan capability (decided 2026-11-22), so the free plan never sends invitations
  that its five-person limit could not accept.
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
- The free plan allows at most five people and ten kudos per person a month. Kudos not given in a month
  are lost. The free plan does not expire. It allows one team and no bulk import. Only a person's first
  organization is on it.
- An organization has at most one member per email. Adding again an invited member who has not joined
  resends the invitation; a member who joined receives nothing.
- On the free plan an organization has at most five values, editable and organization-wide; values per
  team, and more than five, belong to the paid plan.
- Every team value is aligned with exactly one organization value, and counts toward it in the rankings.
  An organization value is removed or replaced only after its team values are reassigned.
- A kudo's value is an active value of the organization, of a team the giver belongs to, or of a team
  the recipient belongs to. Every kudo of a send to several people meets this on its own.
- A kudo counts in the rankings under the alignment its value had when the kudo was given.

## Open items

1. **How a paying organization limits kudos per team**, beside the per-member quota of
   [BDR-001](BDR-001-kudos-recognition-rules.md) rule 5. Decided in a revision of
   [BDR-003](BDR-003-plans-priced-per-person.md); it does not block the MVP.
2. ~~The free plan's people: 3 or 5~~ — decided on 2026-12-11: **five**, the creator included
   (decision 8).
3. **What a person sees when they create a second organization in the first stage** (added 2026-12-11),
   while there is no payment flow: the creation answers `403`, and the screen has to say why.

## Realized By (Architecture Decisions)

Drafted in AVL-43 on 2026-11-21, all `proposed`:

- [ADR-018](../decisions/ADR-018-teams-and-team-feed.md) — teams and team memberships in
  `svc-organizations`, and each team's feed, indexed from the kudos stream (decision 3); since
  2026-11-22, the free plan's single team (decision 7).
- [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decisions 11 and 15 — members
  known by their `personId` from the invitation (since 2026-12-11), their statuses, deleting and inactivating them, invitations
  that pre-fill the person, one by one or from a CSV, and members held by the tour (decisions 4 to 6);
  since 2026-11-22, one member per email with resends, the derived invitation link and bulk import on the
  paid plan (decision 11).
- [ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md) — the notifications module that
  sends the invitations (decision 4), added on 2026-11-22.
- [ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md) — members
  are persons, and an invitation creates the invitee's account, with Cognito's invitation for a new one
  (decision 4), added on 2026-12-11.
- [ADR-020](../decisions/ADR-020-documents-module-and-asynchronous-member-import.md) — the documents
  module and the asynchronous member import of the paid plan (decisions 4 and 10), added on 2026-11-23.
- [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md) — the organization screen's slug and
  kind of group, and the tour's progress kept as a UI preference except its completion (decisions 2 and
  6).
- [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) decisions 3, 5, 7, 12 and 13 — kudos by
  `personId` (since 2026-12-11), the values a kudo may use, team values and the free plan's cap of five, rankings by
  organization value, the tour's quota exemption, and the kudos of a deleted member (decisions 5, 6
  and 9).
- [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md) — the free plan's entitlements
  (decision 8).
- The data models and flows of the first stage are drafted as **target** descriptions on 2026-11-23,
  so the agreed design can be rebuilt from this repository, and are reconciled with the code when each
  ticket ships ([ADR-018](../methodology/ADR-018-versioning-main-source-of-truth.md)).

## References

- [BDR-001](BDR-001-kudos-recognition-rules.md) — kudo rules, quota, suggested values.
- [BDR-002](BDR-002-roles-and-paying-entity.md) — the roles a member can be given.
- [BDR-003](BDR-003-plans-priced-per-person.md) — the free and paid plans, and the pricing benchmark.
- [BDR-004](BDR-004-mobile-first-kudos-and-chat-channels.md) — a kudo as easy as a like.
- [`flows/onboarding.md`](../flows/onboarding.md) — the onboarding this record extends.
- [`flows/product-tour.md`](../flows/product-tour.md) and [`flows/invite-and-join.md`](../flows/invite-and-join.md)
  — the tour and the invitation of the first stage, drafted as target on 2026-11-23.
