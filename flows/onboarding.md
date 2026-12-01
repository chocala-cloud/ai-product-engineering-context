---
type: flow
scope: system-wide
section_path: arc42/§6-runtime
last_updated: 2026-12-01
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
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    data-models/person.md,
    data-models/identity.md,
    data-models/organization.md,
    data-models/membership.md,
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

## Summary

A person from a company registers on the web, gives their name and the company's name, lands in the
company's workspace on the free tier, and invites one or two colleagues, who follow a link, register and
join. Every step is a request the person makes; what the app shows next is derived from what exists
(identity, person, memberships), so the flow can be abandoned and resumed at any point.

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
  `person` module of `cdk-modulith-core`) and **`svc-organizations`** (not built) — the owners of
  identities, persons, and organizations / memberships / invitations.

## Repositories Involved

| Repository                         | Role in this flow                                                                                                                                                                           |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `web-subscriptions`                | Middleware redirects to login; screens for person, organization, invitations; derives the next step                                                                                         |
| `cdk-bff-subscriptions`            | `lambda-auth` (login, callback, refresh, logout, `GET /auth/session`, `GET /v1/identities/me`), the session authorizer, `sessions`, the identity mapping (`identities`, created in-process) |
| `svc-person` (`cdk-modulith-core`) | `persons`; `POST /v1/people`, `GET /v1/people/me`; no event                                                                                                                                 |
| `svc-organizations`                | `organizations`, `memberships`, `invitations`; creates the organization, invites, accepts                                                                                                   |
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
   present from the first login. With a person, it calls `GET /v1/me/memberships` (`svc-organizations`,
   person-scoped) → the person's memberships. The rule of
   [ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md) decides: no person → step 8; person
   without membership and an invitation token in `returnTo` → step 13; person without membership → step
   10; one membership → the organization; several → the selector. _Built: the person read (AVL-45,
   AVL-25); the memberships read is target, so today every person goes to step 10's screen._

**Create the person and the organization (one screen, two requests)**

8. `POST /api/v1/people { name }` — identity-only route (cookie; context `{ identityId, personId }`, the
   person not created yet). `svc-person` derives `personId` from `identityId` and writes
   `persons[personId]` (with `identityId`) only if that key does not exist yet; a repeated request answers
   `201` with the existing person. No event is published (AVL-21). The app keeps the `personId` it
   receives for step 9.
9. **Nothing to link.** The identity already carries the same `personId` (step 5), so there is no event,
   no consumer and no session refresh: the next `GET /v1/people/me`, read strongly consistent, answers
   `200` at once, and the app goes on to step 10 without asking (AVL-21, AVL-25, AVL-45).
10. `POST /api/v1/organizations { name, slug, timeZone }` — person-scoped (cookie; context `{ identityId, personId }`).
    The screen proposes the slug from the name and the person may edit it. `svc-organizations` writes
    `organizations[orgId]`, `organizationSlugs[slug] = { orgId }` (only if the slug is free; a taken one
    answers `409`) and `memberships[personId, orgId] = { role: org_admin,
scope: self, status: active }` in one `TransactWriteItems`, emits `organization.created` and
    `membership.created` (from its tables' streams), and returns `orgId` and `slug`. `svc-subscriptions` consumes
    `organization.created` and provisions the `free` subscription within milliseconds; until then readers
    treat the organization as `free` / `active`; `svc-kudos` consumes the same event and provisions the
    default kudos settings (10 kudos a month and 5 active values, in the organization's `timeZone` — detected from the browser
    and confirmed on the same screen)
    ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md), [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md), [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md)).
11. The app navigates to the organization's URL (its slug); every organization-scoped call from now on
    carries the slug in `X-Org`, and the session authorizer resolves it to `orgId` and the membership into
    `{ identityId, personId, orgId, orgSlug, role, via }`.

**Invite a colleague and join**

12. From the organization, the company admin calls `POST /api/v1/organizations/{orgId}/invitations
{ channel: EMAIL, address, role }` (organization-scoped: cookie + `X-Org`; the authorizer requires a
    membership that may invite — Cedar). `svc-organizations` writes `invitations[tokenHash]` with
    `invitedByPersonId`, a seven-day `expiresAt` and `ttl`, and sends the email with
    `app.<zone>/invite/<token>` (e-mail delivery is asynchronous by nature).
13. The colleague opens the link. Without a session, steps 1–6 run with `returnTo=/invite/<token>`; a
    new colleague also passes step 8. The app then calls
    `POST /api/v1/invitations/{token}/accept` — person-scoped. `svc-organizations` hashes the token, checks
    the invitation is `pending` and unexpired and that the accepter's **verified email** (from the
    identity's claims, passed in the context) equals `address`, and writes `memberships[personId, orgId]`
    plus `status: accepted` in one transaction; emits `membership.created`.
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

| Step | Contract                                                                                                             | Data (business level)                                                       | Auth context                               |
| ---- | -------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- | ------------------------------------------ |
| 2–4  | Cognito `/oauth2/authorize`, `/oauth2/token` ([`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md)) | authorization code, tokens (read once)                                      | client secret + PKCE                       |
| 5    | the auth component's `identities` (in-process, `cdk-bff-subscriptions`)                                              | `sub`, `email`, `email_verified` → `identityId` with its derived `personId` | `lambda-auth`'s own table                  |
| 7    | `GET /v1/people/me` (`svc-person`), `GET /v1/me/memberships` (target)                                                | person presence; memberships                                                | session cookie                             |
| 8    | `POST /v1/people`                                                                                                    | name → `personId`; no event                                                 | cookie; context `{ identityId, personId }` |
| 10   | `POST /v1/organizations`                                                                                             | name, slug, time zone → `orgId`, `slug`; company admin membership; events   | cookie; context `{ identityId, personId }` |
| 12   | `POST /v1/organizations/{orgId}/invitations`                                                                         | channel, address, role → invitation; email sent                             | cookie + `X-Org`; owner role               |
| 13   | `POST /v1/invitations/{token}/accept`                                                                                | token → membership                                                          | cookie; verified email in context          |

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
- **Organization created, membership write failed**: impossible by construction — one transaction.
- **Invitation expired, already used, or the accepter's verified email differs**: `svc-organizations`
  answers a clear error; the person may ask for a new invitation. No person is created by an invitation.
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
