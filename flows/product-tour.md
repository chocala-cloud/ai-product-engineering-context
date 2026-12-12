---
type: flow
scope: system-wide
section_path: arc42/§6-runtime
last_updated: 2026-12-11
status: needs-review
tags:
  [product-tour, onboarding, nextjs, ssr, members, teams, kudos, quota, target]
related_docs:
  [
    business-decisions/BDR-005-mvp-first-steps.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    decisions/ADR-016-nextjs-server-is-the-web-view-bff.md,
    decisions/ADR-018-teams-and-team-feed.md,
    flows/onboarding.md,
    flows/invite-and-join.md,
    flows/send-kudos.md,
    data-models/member.md,
  ]
---

# Flow: Product tour — from a new organization to its first kudo, through the real screens

> `status` is `needs-review`, and this flow is **target**: it describes the agreed design of
> 2026-11-20 to 2026-11-23 ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 6,
> [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 11,
> [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md) decision 5,
> [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) decision 12). No code exists. AI-drafted on
> 2026-11-23 from the AVL-46 research; awaiting a named human's curation (ADR-015). Revised on
> 2026-12-11 from [ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md): a held member is a person whose account exists, with no message sent, until the
> tour sends the invitation.

## Summary

Right after creating an organization, a guided tour takes the person to their first kudo through the
product's real screens. They create a team, add a colleague, Ana, who receives no email yet, give Ana a
kudo that consumes no quota, see it in the feed and filter it by value and by team. At the end they
either send Ana her invitation or delete her. The tour creates nothing by itself and holds no step of its
own: the web's server derives the step from what exists in the organization, and the browser adds only
two flags. Skipping the tour hides it on that device; finishing it hides it for that person in that
organization on every device.

## Actors

- The person who created the organization, its `org_admin`.
- `web-subscriptions`: the organization layout on the Next.js server and the `<Tour>` component in the
  browser.
- The BFF's organization authorizer.
- The organizations and kudos modules of `cdk-modulith-core`.

## Repositories Involved

| Repository              | Role in this flow                                                                                                 |
| ----------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `web-subscriptions`     | Derives the step on the server, draws the tour over the real screens, keeps two local flags                       |
| `cdk-bff-subscriptions` | The organization authorizer adds `orgId` and `role` to every request; the shared `auth` library                   |
| `cdk-modulith-core`     | organizations writes the team, the held member, the invitation and `tourCompletedAt`; kudos writes the trial kudo |

## Preconditions

- The person has just created the organization ([`flows/onboarding.md`](onboarding.md)) and is its
  first member.
- The organization is on the free plan: one team, organization values only
  ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decisions 8 and 9).

## How the step is decided

The organization layout, the App Router layout of the `/org/<slug>` segment (not built yet), is a server
component. On every render it reads,
through the BFF with the request's cookie and `X-Org`, the facts the tour needs:

- the organization's teams;
- its held members, those the tour added (`GET /v1/members?held=true`);
- the person's own member, which carries `tourCompletedAt` (`GET /v1/members/me`);
- the first page of the organization's feed.

A pure function in the web's core package, `resolveTourStep`, turns those facts into the server's step,
like the onboarding's `ResolveAccessUseCase`: the step is derived from the data, never stored
([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md) decision 5).

| Facts                                     | Step                                   |
| ----------------------------------------- | -------------------------------------- |
| The person's member has `tourCompletedAt` | No tour                                |
| No team, no held member and no kudo       | 1 · welcome, then create a team        |
| A team, and no held member                | 3 · add a member                       |
| A held member without its trial kudo      | 4 · give that member a kudo            |
| The held member has its trial kudo        | 5 · see the feed (6 if `filtersTried`) |
| Kudos, and no held member                 | No tour                                |

The `'use client'` `<Tour>` receives that step as a prop and never copies it into its own state. In each
render it combines it with two flags it keeps in `localStorage`, under a key per person and
organization: `skipped` hides the tour, and `filtersTried` moves step 5 to step 6. It reads them only
after hydration, through `useSyncExternalStore` with a server snapshot of `null`, so the server's HTML
and the browser's first render match. The overlay mounts in the browser, because it measures the real
buttons it highlights; the panel underneath comes whole from the server.

The tour advances because each screen calls `router.refresh()` after its write succeeds, which it needs
anyway to show the new data. Next.js re-renders the server components of the current route, so the
layout derives the next step, without reloading the page or losing the client's state. Layouts do not
re-render on a normal navigation, which is why the tour advances with a refresh and not with a link.
React's `cache()` lets the layout and the page share each read within one request, so the tour adds no
call to what the dashboard already reads.

## Step-by-Step Flow

**Welcome**

1. The browser opens `/org/<slug>` after creating the organization. Next.js renders it on the server
   (Amplify Hosting SSR), and the layout reads the facts above in parallel. Nothing exists yet, so the
   step is the welcome.
2. After hydration, `<Tour>` reads its flags; none is set. It shows "Let's give your first kudo", with
   Start and Skip. Skip sets `skipped` on this device only.

**Create the team**

3. The tour highlights the real Create team button, and the person names the team, say Product.
4. The screen sends the normal create-team request. organizations writes, in one transaction, the team
   and `teamCount + 1` on the organization, conditioned on the free plan's limit of one, and answers
   `201` ([ADR-018](../decisions/ADR-018-teams-and-team-feed.md) decision 7).
5. The screen calls `router.refresh()`. The layout sees a team and no held member: step 3.

**Add a member**

6. The tour opens the normal member form with Product already chosen, and a note that nothing will be
   sent yet. The person writes Ana's name, email and, optionally, her title.
7. The screen sends `POST /v1/members` with `held: true` and the team, the only thing the tour changes
   in the request. organizations finds or creates Ana's account and identity, with no message sent
   ([ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md) decision 3), then writes, in one transaction, the `invited` member (`orgId` / Ana's
   `personId`) with `held: true` and its team membership, and no invitation, so no email leaves
   ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 11).
8. After the refresh, the layout sees a held member without a kudo: step 4, with Ana as the recipient,
   taken from the held members the server read.

**Give the kudo**

9. The tour opens the normal give-a-kudo dialog with Ana chosen. The person picks one of the
   organization's values and writes a message.
10. The screen sends the normal kudo request, with no tour flag: the server would not trust one.
11. kudos reads Ana from `members`, sees `held: true` and her team, and writes in one transaction the
    kudo, with `toTeamIds` set to Product, and the marker `quotaUsage[orgId#<Ana's personId>, tour]`
    under `attribute_not_exists`. It is Ana's trial kudo and consumes no quota; it answers `201` with
    `quota.consumed: false` ([ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) decision 12,
    [`flows/send-kudos.md`](send-kudos.md)).
12. The kudos stream brings the kudo to `index-team-feed`, which writes it into Product's feed a moment
    after the `201` ([ADR-018](../decisions/ADR-018-teams-and-team-feed.md) decision 5).
13. After the refresh, the organization's feed shows the kudo at the top, and the step is 5.

**See and filter the feed**

14. The tour highlights the kudo, then the row of values, shown like stories, and the team filter. The
    person tries a value and then the team.
15. The screen asks for the filtered feeds. If the team feed does not yet hold the kudo, because the
    stream runs a moment behind, the screen shows it optimistically: it knows Ana's team.
16. The screen emits `filtersTried`, a browser event, and the tour stores it in `localStorage`. It is the
    only step that leaves nothing on the server, so on another device only this step repeats.

**Close**

17. The closing panel lists the held members, here only Ana, each with Send invitation or Delete.
18. Send invitation calls `POST /v1/members/{personId}/invitation`. organizations writes, in one
    transaction, the invitation and `held: false` on the member, conditioned on it still being held,
    and answers `200`. The email leaves from the invitations stream, Cognito's own for an account never
    used ([`flows/invite-and-join.md`](invite-and-join.md) step 3). Delete calls
    `DELETE /v1/members/{personId}` instead; `member.deleted` removes the trial kudo, and Ana's unused
    account is removed later by the cleanup of accounts nobody used
    ([ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) decision 13).
19. The tour records that it ended through a route on the person's own member, provisionally
    `PUT /v1/members/me/tour`, which answers `204`. organizations sets
    `tourCompletedAt = if_not_exists(tourCompletedAt, :now)` on the member in the context. No business
    rule reads it ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 11).
    Finishing cannot be derived from the data: a person who deletes Ana leaves the organization as it was
    at step 3.
20. The screen refreshes; the layout sees `tourCompletedAt` and does not mount the tour, on any device.

## Data Exchanged

| Step | Contract                                                                     | Data (business level)                               | Auth context                              |
| ---- | ---------------------------------------------------------------------------- | --------------------------------------------------- | ----------------------------------------- |
| 1    | `GET /v1/teams`, `GET /v1/members?held=true`, `GET /v1/members/me`, the feed | teams, held members, `tourCompletedAt`, first kudos | cookie + `X-Org`, from the Next.js server |
| 4    | `POST /v1/teams` (organizations)                                             | name → `teamId`; `409 plan_limit` above one         | cookie + `X-Org`                          |
| 7    | `POST /v1/members` (organizations)                                           | name, email, team, `held: true` → Ana's `personId`  | cookie + `X-Org`                          |
| 10   | the kudos route (name open, ADR-015 open item 2)                             | recipient, value, message → kudo, `quota.consumed`  | cookie + `X-Org`                          |
| 18   | `POST /v1/members/{personId}/invitation` or `DELETE /v1/members/{personId}`  | the invitation, or the deletion                     | cookie + `X-Org`; administrator role      |
| 19   | `PUT /v1/members/me/tour` (provisional)                                      | → `204`                                             | cookie + `X-Org`; own member only         |

Route names other than the teams' are provisional until they are fixed together; the web's BFF reads
must add `X-Org`, since `bffGet`
(`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/adapter/outbound/bff/bff-get.ts`) forwards
only the cookie today.

## Edge Cases and Error Handling

- **Skipped on one device**: the tour stays hidden there; another device shows it until the person
  finishes it or does the steps on their own.
- **`localStorage` cleared or unavailable**: only step 5's flag is lost, so that step repeats, or a
  skipped tour shows again.
- **A second team on the free plan** (step 4): `409 plan_limit`; the screen offers the paid plan.
- **Ana already has her trial kudo**: a second kudo to her consumes quota as usual.
- **The person does the steps without the tour**: once kudos exist and no member is held, the tour no
  longer shows.
- **The completion write fails** (step 19): the closing panel returns on the next load, and the person
  can close it again; the write is idempotent.
- **`router.refresh()` and the layout**: Next.js documents that a refresh re-renders the route's server
  components; that it re-renders the layout too is believed, not verified, and the first screen proves
  it.

## Related Decisions

- [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 6: the tour, its trial kudo
  without quota, skipping and finishing.
- [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md) decision 5: the step derived from
  data; completion is the one server-side record.
- [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 11: held members and
  `tourCompletedAt`.
- [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) decisions 12 and 13: the quota exemption
  and the kudos of a deleted member.
- [ADR-016](../decisions/ADR-016-nextjs-server-is-the-web-view-bff.md): the Next.js server reads the BFF
  for the view.
- [ADR-018](../decisions/ADR-018-teams-and-team-feed.md) decisions 5 and 7: the team feed and the single
  team.

## Sources

- React — [`useSyncExternalStore`](https://react.dev/reference/react/useSyncExternalStore) (the server
  snapshot during hydration) and [`cache`](https://react.dev/reference/react/cache).
- Next.js —
  [`useRouter` and `router.refresh()`](https://nextjs.org/docs/app/api-reference/functions/use-router)
  and [`layout.js`](https://nextjs.org/docs/app/api-reference/file-conventions/layout) (layouts do not
  re-render on navigation).
- Onboarding practice, third-party —
  [Appcues, user onboarding guide](https://www.appcues.com/blog/user-onboarding-guide),
  [Appcues, value-first onboarding](https://www.appcues.com/product-adoption-academy/value-first-onboarding)
  and [Userpilot, onboarding process](https://userpilot.com/blog/user-onboarding-process/).
- Tour libraries, third-party and not chosen yet —
  [a driver.js tour in Next.js](https://www.buildwithmatija.com/blog/build-driverjs-product-tour-nextjs-16)
  and [LogRocket's comparison of tour libraries](https://blog.logrocket.com/best-product-tour-js-libraries-frontend-apps/).
- The AVL-46 research of 2026-11-23, whose 48-arrow tour diagram this flow condenses.
