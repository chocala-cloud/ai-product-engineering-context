---
type: flow
scope: system-wide
section_path: arc42/§6-runtime
last_updated: 2026-12-13
status: needs-review
tags:
  [
    flow,
    onboarding,
    registration,
    login,
    person,
    organization,
    invitation,
    session,
    target,
  ]
related_docs:
  [
    business-decisions/BDR-002-roles-and-paying-entity.md,
    flows/README.md,
    flows/invite-and-join.md,
    flows/product-tour.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    data-models/person.md,
    data-models/identity.md,
    data-models/organization.md,
    data-models/member.md,
    data-models/invitation.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    flows/sign-in.md,
    integrations/amazon-cognito.md,
    architecture/api-request-path.md,
    repos.md,
  ]
---

# Flow: Onboarding — register, create the person and the organization, invite and join

> `status` is `needs-review`, and this flow is **partly target**: it describes the agreed design of
> 2026-09-28/29 ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md),
> [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)), as revised by
> [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md). The registration
> and the person step are built (_Implemented so far_, steps 1 and 3–9); the organization, the free tier
> and invitations are not.
> The folder's rule that a flow follows implementation still applies — this document exists so that the
> implementation has one description to match, and it will be re-verified against code at that point.
>
> Updated on 2026-10-12 from the merged code of `web-subscriptions` AVL-2 to AVL-4 (HEAD `feab636`) and `cdk-platform-infra` AVL-2 to AVL-4 (`main` at `10afadc`): environment-slug names, the Amplify alpha L2 rebuild without the `/api/*` proxy, the wildcard certificate, the GitHub Free release gates; deployed state read from both accounts that day. AI-drafted; verify before relying on it (ADR-015).
>
> Updated on 2026-11-17 from the merged code for AVL-5 and AVL-6 (`web-subscriptions` `a591e7a`,
> `cdk-bff-subscriptions` `e74c30d`, `cdk-modulith-core` `eced951`): the first two steps — sign in and
> create the person — are implemented; see _Implemented so far_. The rest of this page is still target.
> AI-drafted; verify before relying on it (ADR-015).
>
> Updated on 2026-11-22 from the merged code for AVL-16, AVL-17, AVL-21, AVL-25 and AVL-45
> (`cdk-bff-subscriptions` `f194fa2`, `cdk-modulith-core` `ff97262`, `web-subscriptions` `212641a`): the
> identity is created in-process by the auth component with its derived `personId`, nothing links it to
> the person, and the web derives the step from `GET /v1/people/me` with no polling. Steps 4–9 now
> describe that, as built. AI-drafted; verify before relying on it (ADR-015).
>
> Updated on 2026-12-01 (AVL-49): _Implemented so far_ no longer says production is behind `main`; which
> tag each environment runs is left to the repositories' release tags (ADR-018). AI-drafted; verify
> before relying on it (ADR-015).
>
> Updated on 2026-11-23 for AVL-46 (target, no code): the organization's transaction writes its first
> member too, the organization authorizer adds `memberId`, the product tour starts in the organization,
> and inviting is now adding a member, described in [`flows/invite-and-join.md`](invite-and-join.md)
> (steps 10 to 14). AI-drafted; verify before relying on it (ADR-015).
>
> Updated on 2026-12-11 for AVL-30 and AVL-46 (target, no code): the organizations read is
> `GET /v1/people/me/organizations`; creating an organization also asks for its kind of group, names its
> subscriber and is free only for a person's first; `organization.created` carries the platform's
> envelope; nothing assumes the free plan before `subscription.changed`; and an invited colleague's
> account exists before they sign in ([ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md)). AI-drafted; verify before relying on it (ADR-015).
>
> Updated on 2026-12-13 by AVL-80 (AVL-30 is being built): one `members` table holds the access, so there
> is no `memberships` table and no `membership.created`; only free organizations count; the kind of group
> has a category; the slug is `TAKEN` or `RETIRED`; `organization.created` carries the organization; and
> no `member.created` is published until a consumer needs it. AI-drafted; verify before relying on it
> (ADR-015).

## Summary

A person from a company registers on the web, gives their name and the company's name, lands in the
company's workspace on the free tier, and invites one or two colleagues, who follow a link, register and
join. Every step is a request the person makes; what the app shows next is derived from what exists
(identity, person, members), so the flow can be abandoned and resumed at any point.

## Implemented so far (2026-11-22)

Built on `main` of the three repositories, which their release workflows deploy to both environments.
The sign-in itself is
[`flows/sign-in.md`](sign-in.md).

1. **The web derives the step from whether the person exists** (AVL-25): `ResolveAccessUseCase` in
   `@repo/core`
   (`${AVILA_REPOS_ROOT}/web-subscriptions/packages/core/src/onboarding/domain/usecase/resolve-access-use-case.ts`)
   asks `GET /v1/people/me` server-side, a route of the `person` module (AVL-45). `401` → sign in; `404`
   with `code: person_not_found` → `/onboarding/person`; `200` → `/onboarding/organization`. A `404`
   without that code is the HTTP API's own, for a route it lacks, and fails the page instead of sending
   the person to a step. `/` and `/onboarding` only redirect, and each step's page sends the person to the
   step the answer asks for, so each entry calls the route twice.
2. **The person step** pre-fills the email from `GET /v1/identities/me`, which the `auth` function serves
   from the identity row (AVL-17); any failure, such as the `404` of an identity whose email is not stored
   yet, only leaves the field empty. The browser then posts the form to `POST /api/v1/people` through the
   proxy. The `person` module writes the person at the `personId` derived from the `identityId`, in one
   conditional write, and answers `201` for a new and for an existing person, so the form goes straight
   to the organization step (AVL-21, AVL-25).
3. **Nothing waits for a link**: the identity carries the derived `personId` from the first login
   (AVL-16) and nothing links it to the person (AVL-21). The session refresh polling, the **Try again**
   button and the web's `session` module are gone (AVL-25).
4. **The organization step is a screen only**: there is no organizations module or API yet, so every
   person with a person row stops there (AVL-6).

Not built: the organization, the free subscription, invitations, `X-Org` and the organization authorizer.
The phone field and the done page were dropped from the screens (ADR-013).

## Actors

- **Person** — the human in the browser (first the founder, then an invited colleague).
- **Amazon Cognito managed login** — renders sign-up and sign-in; issues the `sub`.
- **`subscriptions` web app** (`web-subscriptions`) — Next.js middleware and screens; proxies `/api/*`.
- **`lambda-auth` and the session authorizer** (`cdk-bff-subscriptions`).
- **The auth component** (`cdk-bff-subscriptions`, the former `svc-identity`), **`svc-person`** (the
  `person` module of `cdk-modulith-core`) and **`svc-organizations`** (the `organizations` module, built
  by AVL-30 without invitations) — the owners of
  identities, persons, and organizations / members / invitations.

## Repositories Involved

| Repository                         | Role in this flow                                                                                                                                                                           |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `web-subscriptions`                | Middleware redirects to login; screens for person, organization, invitations; derives the next step                                                                                         |
| `cdk-bff-subscriptions`            | `lambda-auth` (login, callback, refresh, logout, `GET /auth/session`, `GET /v1/identities/me`), the session authorizer, `sessions`, the identity mapping (`identities`, created in-process) |
| `svc-person` (`cdk-modulith-core`) | `persons`; `POST /v1/people`, `GET /v1/people/me`; no event                                                                                                                                 |
| `svc-organizations`                | `organizations`, `members`, `invitations`; creates the organization, invites, accepts                                                                                                       |
| `cdk-platform-infra`               | The User Pool and managed-login domain; the event bus                                                                                                                                       |

## Preconditions

The User Pool and `auth.<zone>` exist; `cdk-bff-subscriptions` is deployed with its confidential client, KMS key and
`sessions` table; the domain modules are deployed and have registered their routes on the web API
(ADR-017 decision 6e); the web's `/api/*` proxy rule (`webApi.enabled`, on in both environments since
AVL-5) reaches the web HTTP API's `execute-api` URL; and — target — the platform's Amplify web ACL is
associated and inserts the origin header.

## Step-by-Step Flow

**Register or sign in (identical for the platform)**

1. The person opens `app.<zone>/…` without a session cookie. The Next.js middleware redirects to
   `/api/auth/login?returnTo=<path>` — same origin.
2. The Amplify WAF inserts `x-amzn-waf-origin-verify`; Amplify's rewrite rule forwards to
   `<web API URL>/auth/login`; the origin authorizer checks the header and the HTTP API invokes `lambda-auth`, which generates `state` and the PKCE verifier, seals
   `{ state, codeVerifier, returnTo }` into the `__Host-avl-login` cookie (KMS, ten minutes) and answers
   `302` to Cognito's `/oauth2/authorize` (auth context: none yet).
   The browser follows that redirect directly to `auth.<zone>`; Amplify never calls Cognito, and
   `lambda-auth` talks to it only server to server, in step 4.
3. Cognito managed login shows sign-in or **sign-up** — this is where a new person's Cognito user is
   created and their email verified; the platform never sees a password. Cognito answers `302` to
   `app.<zone>/api/auth/callback?code=…&state=…`; the browser follows it with the login cookie.
4. `lambda-auth /auth/callback` opens the cookie, checks `state`, exchanges the code at Cognito's token
   endpoint (client id + secret + verifier + the `redirect_uri` it sent), verifies the ID token and reads
   `sub`, `email` and `email_verified` from it.
5. `lambda-auth` reads `identities[cognito#<pool>#<sub>]` **in-process**: the table belongs to the auth
   component of `cdk-bff-subscriptions` ([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md)
   decisions 6b and 6j).
   - Found → `identityId` and its `personId`; the email and its verification are rewritten from the token.
   - Not found → **first registration**: a conditional put creates the identity with its derived
     `personId` and the email, and returns `identityId`. No other service is called.
6. `lambda-auth` creates the session — `sessions[sha256(sessionId)] = { identityId, personId, refreshToken
(encrypted), createdAt, updatedAt, lastSeenAt, expiresAt, ttl }` — sets `__Host-avl-session`, deletes
   the login cookie and answers `302` to `returnTo` (auth context from here: session cookie).

**Derive the next step**

7. The app's server asks `GET /v1/people/me` (`svc-person`, person-scoped: cookie, no `X-Org`) → the
   person, or `404` with `code: person_not_found`; the session's `personId` cannot tell, because it is
   present from the first login. With a person, it calls `GET /v1/people/me/organizations`
   (`svc-organizations`, person-scoped; `/v1/me/memberships` until 2026-12-11) → the organizations where
   the person is an `ACTIVE` member, each with the creation's body (no role: an organization-scoped
   request gets it from the authorizer), read from the `members` table's `byPerson` index. The rule of
   [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md) decides: no person → step 8; person
   in no organization and an invitation token in `returnTo` → step 13; person in no organization → step
   10; one organization → it; several → the selector. _Built: the person read (AVL-45, AVL-25); the
   organizations read comes with AVL-30, so until then every person goes to step 10's screen._

**Create the person and the organization (one screen, two requests)**

8. `POST /api/v1/people { name }` — identity-only route (cookie; context `{ identityId, personId }`, the
   person not created yet). `svc-person` derives `personId` from `identityId` and writes
   `persons[personId]` (with `identityId`) only if that key does not exist yet; a repeated request answers
   `201` with the existing person. No event is published (AVL-21). The app keeps the `personId` it
   receives for step 9.
9. **Nothing to link.** The identity already carries the same `personId` (step 5), so there is no event,
   no consumer and no session refresh: the next `GET /v1/people/me`, read strongly consistent, answers
   `200` at once, and the app goes on to step 10 without asking (AVL-21, AVL-25, AVL-45).
10. `POST /api/v1/organizations { name, slug, kind, kindDetails, timeZone }` — person-scoped (cookie;
    context `{ identityId, personId }`). The screen proposes the slug from the name, checks it as the
    person types (`GET /v1/organizations/slugs/{slug}`) and the person may edit it. `svc-organizations`
    writes `organizations[orgId]` (with `subscriberId` = the person's `personId`, their individual
    subscriber, `type: SINGLE`, the `category` and `kind`, and `countedAsFree: true`),
    `organizationSlugs[slug] = { orgId, status: TAKEN }` (only if the slug is free; a taken one answers
    `409` with suggestions, an invalid one `400 slug_invalid`), the subscriber's count of free
    organizations (conditioned on `freeOrganizationsCount < maxFreeOrganizations`, 1 today; one more
    answers `403 organization_limit_reached`) and the organization's first member (`orgId` / `personId`,
    `ACTIVE`, `ORG_ADMIN`, `SELF`, holding only the `personId`; ADR-012 decision 15), which is also the
    access the authorizers read, in one `TransactWriteItems`. It emits `organization.created` from the
    `organizations` table's stream (envelope plus `slug`, `name`, `category`, `kind`, `timeZone`,
    `createdByPersonId`, `subscriberId`, `createdAt`) and returns the organization. No `member.created`
    is published until a consumer needs one (decided 2026-12-13). `svc-subscriptions` consumes `organization.created`, creates the individual subscriber if
    missing and provisions the `FREE` subscription within milliseconds, then emits `subscription.changed`,
    from which organizations copies `maxPeople`; nothing assumes the free plan meanwhile. `svc-kudos`
    consumes both events and writes its kudos settings and the five values of the group's category,
    asked to the catalogue module (10 kudos a month, in the organization's `timeZone` — detected from the
    browser and confirmed on the same screen); a kudo before the settings exist answers
    `409 kudos_not_ready`
    ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md), [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md), [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md)).
11. The app navigates to the organization's URL (its slug); every organization-scoped call from now on
    carries the slug in `X-Org`, and the organization authorizer resolves it to `orgId` and the person's
    `ACTIVE` member into `{ identityId, personId, orgId, orgSlug, role, via }`. The product tour starts here
    ([`flows/product-tour.md`](product-tour.md)).

**Invite a colleague and join**

12. From the organization, an administrator adds the colleague as a member with `POST /api/v1/members`
    (organization-scoped). organizations finds or creates the colleague's account and identity, then
    writes the `INVITED` member and its invitation in one transaction, and the invitation's stream sends
    the link `app.<zone>/invite/<token>`: Cognito's invitation with a temporary password for a new
    account, the notifications module's email otherwise. One member per person, resends and the 24-hour
    limit are in
    [`flows/invite-and-join.md`](invite-and-join.md) steps 1–4.
13. The colleague opens the link. Without a session, steps 1–6 run with `returnTo=/invite/<token>`; a
    new colleague signs in with the temporary password and sets their own in managed login, step 5 finds
    the identity the invitation created, and they pass step 8, pre-filled from the member. The app then calls
    `POST /api/v1/invitations/{token}/accept`, person-scoped. organizations checks that the invitation
    is pending, unexpired and not superseded, and that the verified email in the context equals the
    invited address. In one transaction it makes the member `ACTIVE`, which is their access, marks the
    invitation accepted and counts the person toward the plan's limit
    ([`flows/invite-and-join.md`](invite-and-join.md) steps 5–14).
14. The app navigates to that organization (step 11).

**Keep the session alive; leave**

15. Once an hour the session authorizer revalidates the session inline: it exchanges the refresh
    token at Cognito, rewrites the identity's email from the new ID token and updates `updatedAt`,
    without rotating the session id. The app takes no part. A
    refused refresh deletes the session; the next call gets `401`/`403`, and the app returns the person to
    step 1 ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md) decision 7).
16. `POST /api/auth/logout` deletes the session, expires the cookie and redirects to Cognito's `/logout`,
    then to the landing site.

## Data Exchanged

| Step | Contract                                                                                                             | Data (business level)                                                                       | Auth context                               |
| ---- | -------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- | ------------------------------------------ |
| 2–4  | Cognito `/oauth2/authorize`, `/oauth2/token` ([`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md)) | authorization code, tokens (read once)                                                      | client secret + PKCE                       |
| 5    | the auth component's `identities` (in-process, `cdk-bff-subscriptions`)                                              | `sub`, `email`, `email_verified` → `identityId` with its derived `personId`                 | `lambda-auth`'s own table                  |
| 7    | `GET /v1/people/me` (`svc-person`), `GET /v1/people/me/organizations` (AVL-30)                                       | person presence; the person's organizations                                                 | session cookie                             |
| 8    | `POST /v1/people`                                                                                                    | name → `personId`; no event                                                                 | cookie; context `{ identityId, personId }` |
| 10   | `POST /v1/organizations`                                                                                             | name, slug, kind and its details, time zone → the organization; company admin member; event | cookie; context `{ identityId, personId }` |
| 12   | `POST /v1/members`                                                                                                   | name, email, role, teams → member and invitation; email from the stream                     | cookie + `X-Org`; administrator role       |
| 13   | `POST /v1/invitations/{token}/accept`                                                                                | token → active member                                                                       | cookie; verified email in context          |

Route definitions are the services' public interface and are referenced from [`repos.md`](../repos.md)
once they exist; nothing is copied here.

## Edge Cases and Error Handling

- **Registration retried** (step 5): creating the identity is idempotent by `sub` — a conditional put,
  and the loser of a race reads the winner's row — so a second login returns the same `identityId`.
- **The step right after creating the person** (steps 8–9): `GET /v1/people/me` reads strongly
  consistent, so it answers `200` as soon as the `201` returns; the web does not even ask, it goes
  straight to the organization step. A `404` without `code: person_not_found` — the HTTP API's own, for a
  route it lacks — fails the page instead of meaning "no person", so a missing route cannot loop the
  person between the steps.
- **Second person for the same identity** (a double click, a retry after a timeout, two tabs): impossible
  by construction. Every attempt computes the same derived `personId`, so the second write fails its
  condition and the request returns the person the first one created
  ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md), decision 3).
- **Organization created, member write failed**: impossible by construction — one transaction.
- **Invitation expired, already used, superseded by a resend, or the accepter's verified email
  differs**: `svc-organizations` answers a clear error; the person may ask for a new invitation. No
  person is created by an invitation ([`flows/invite-and-join.md`](invite-and-join.md)).
- **Invitee registered without the link**: they land on the organization screen; a `byEmail` index to
  tell them an invitation awaits is a later option ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md), open item 5).
- **Refresh refused by Cognito** (disabled user, global sign-out): session deleted, `401`, login.
- **Session or login cookie missing at the callback**: the callback rejects the request; the person
  starts again from step 1.

## Related Decisions

- [ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md): the BFF login, the login cookie, the session standard and its rotation.
- [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md): identity, person, organization, membership, invitation; the authorizer's resolution and the context.
- [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md): user-driven, synchronous steps; the derived next step; the free tier.
- [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md): why nothing billing-related happens here.
- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md): the identity mapping in the auth component (6b, 6j), the derived `personId` with no link or polling (6c), the email on the identity row (6d).
