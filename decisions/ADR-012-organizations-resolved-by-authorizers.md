---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-12-13
status: proposed
authors: []
tags:
  [
    organizations,
    person,
    identity,
    membership,
    multi-tenancy,
    authorization,
    authorizer,
    user-context,
    dynamodb,
    holding,
    naming,
  ]
related_docs:
  [
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-009-authorization-with-cedar-policies.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    patterns/dynamodb-table-per-entity.md,
    flows/onboarding.md,
    glossary/organizations.md,
    data-models/person.md,
    data-models/identity.md,
    data-models/organization.md,
    data-models/invitation.md,
    integrations/amazon-cognito.md,
    architecture/system-landscape.md,
    repos.md,
    business-decisions/BDR-005-mvp-first-steps.md,
    decisions/ADR-018-teams-and-team-feed.md,
    decisions/ADR-019-notifications-module-command-queue-ses.md,
  ]
---

# ADR-012: Customers are organizations — several per person, named on every request (`X-Org`, the organization's slug) and resolved by the API authorizers from members; identity, person and organization are separate services

**Status:** Proposed
**Date:** 2026-09-28 (revised 2026-10-05, 2026-10-18, 2026-11-06, 2026-11-16, twice on 2026-11-17, on
2026-11-20, on 2026-11-21, on 2026-12-11 and on 2026-12-13)
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-28 from the author's design note of 2026-09-26 in the `web-subscriptions`
> repository (git-ignored, not linkable) and the author's decisions of 2026-09-27 to 2026-09-29. A named
> human must own this record — verify every claim and fill **Authors** — before it is accepted (ADR-015).
> Revised in place on 2026-10-05 (still `proposed`): the role vocabulary is decided
> ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)), decision 14.
>
> **Revised on 2026-10-18** (still `proposed`): the author replaced "one repository per stack" with
> **one repository for all the domain services, one stack per service** (decision 12, Alternative G).
> The web entry, `cdk-bff-subscriptions`, keeps its own repository. AI-drafted; verify before relying on
> it (ADR-015).
>
> **Revised on 2026-11-06** (still `proposed`) after a review of the `identities` and `persons` tables
> against the platform's DynamoDB modelling method:
>
> - **One person per identity is enforced by a key.** `svc-person` derives `personId` from `identityId`
>   and creates the person with a conditional put, so a repeated `POST /v1/people` returns the same person
>   instead of creating a second one (decisions 3 and 5). Until then the only guard was the conditional
>   link in `svc-identity`, applied after the fact by event.
> - **`identities` loses `type` and `lastLoginAt`.** A person signs in through one Cognito user, so the
>   methods belong to Cognito (decision 8); and nothing could write `lastLoginAt`, because `lambda-auth`
>   only reads the table.
> - **`personId` is absent until linked**, not `null`, so the link's `attribute_not_exists` condition holds.
>
> AI-drafted from the author's decisions of that day; verify before relying on it (ADR-015).
>
> **Amended on 2026-11-16 by [ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md)**
> (still `proposed`). The amendments, agreed by the author:
>
> - **Functions are grouped per module**, not one per use case (decision 12).
> - **No function invokes another synchronously.**
> - **The identity mapping moves to the auth component**, shared by both entries.
> - **The derived `personId` removes the person↔identity link**, its event consumer and the web's polling.
>
> Decisions 3, 5, 8 and 12 were aligned with the built code on 2026-11-20 (see the last revision note).
>
> **Revised on 2026-11-17** (still `proposed`): the author decided that **organizations are named by a
> slug**. The slug is created with the organization, screens and URLs work with it, and the header is
> `X-Org` (it was `X-Org-Id`). The authorizers resolve the slug to `orgId` and put **both** in the user
> context (decisions 2, 4 and 6). AI-drafted from the author's decision; verify before relying on it
> (ADR-015).
>
> **Revised on 2026-11-17 for AVL-28** (still `proposed`): the routes follow the code built in AVL-5 —
> the person is created by **`POST /v1/people`** (it was `POST /v1/me`) and the identity is read by
> **`GET /v1/identities/me`**. The routes that read and update one's own person are not named yet.
>
> **Revised on 2026-11-20 for AVL-29** (still `proposed`), aligned with the merged code of AVL-11, AVL-16,
> AVL-20 and AVL-21, which implement [ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md)
> decisions 6b, 6c, 6e, 6f and 6j as the author agreed them:
>
> - **The identity mapping lives in the auth component of `cdk-bff-subscriptions`** (it was `svc-identity`):
>   the `auth` function creates the identity in-process at the first login (decisions 3 and 5).
> - **The identity carries its derived `personId` from creation**, and nothing links identity and person
>   afterwards: `person.created` and its consumer were removed (decisions 3 and 5, constraints).
> - **The person module serves one HTTP function and registers its own route** (decision 12).
>
> AI-drafted from the merged code; verify before relying on it (ADR-015).
>
> **Revised on 2026-11-21 for AVL-43** (still `proposed`) from
> [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md), with the author's choice of a member
> identifier:
>
> - **A member has its own `memberId`**, created when an administrator adds them, before any person
>   exists (decision 15). Kudos, teams and rankings refer to `memberId`; the person is attached when the
>   member joins.
> - **The roster is the new `members` table; `memberships` stays the access the authorizers read**, now
>   with `memberId` (decisions 5 and 6).
> - **Statuses are named** (open item 2): a member is `INVITED`, `ACTIVE` or `INACTIVE`; a membership
>   `ACTIVE` or `INACTIVE`.
> - **The user context carries `memberId`** (decisions 2 and 6).
> - **An invitation belongs to a member.** It pre-fills the person; members are added one by one or from
>   a CSV; a member added during the product tour gets no invitation until the person confirms it
>   (decision 11).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).
>
> **Revised on 2026-11-22 for AVL-29** (still `proposed`), aligned with the merged code of AVL-17, AVL-23
> and AVL-45:
>
> - **The person-scoped read of one's own person is `GET /v1/people/me`**, served by the person module
>   (decision 4). Updating it is still not named.
> - **The `identities` row stores `email` and `emailVerified`** from the ID token, and its `byIdentityId`
>   index projects `ALL`, confirmed by the author on 2026-11-22: with `INCLUDE`, every new attribute read by
>   `identityId` would need another index rebuild, and the rows are small (decision 5; ADR-017 decision 6d).
> - **The modulith's former `identities` table and its module are gone** from the code (decision 5, next
>   steps).
>
> AI-drafted from the merged code; verify before relying on it (ADR-015).
>
> **Revised on 2026-11-22 for AVL-46** (still `proposed`), from the author's answers that day:
>
> - **The web route segment is `/org/<slug>/…`** (decision 4; open item 4 closed).
> - **The Lambda constraint follows ADR-017**: one function per module's HTTP surface, as decision 12
>   already says, replacing the stale "one Lambda per use case" line under Constraints.
> - **The invitation token is derived from the invitation's identifier**, so the organizations module
>   can rebuild the link from the stream and send it through notifications
>   ([ADR-019](ADR-019-notifications-module-command-queue-ses.md)) (decision 11).
> - **One member per email in an organization**, through a `memberEmails` item; adding again an invited
>   member who has not joined resends the invitation (decisions 5 and 11).
> - **Bulk import belongs to the paid plan** and is an asynchronous job, decided in its own ADR
>   (decision 11).
> - **The organization counts its teams** (`teamCount`) for the free plan's limit of one
>   ([ADR-018](ADR-018-teams-and-team-feed.md) decision 7) (decision 5).
>
> AI-drafted from the author's answers; verify before relying on it (ADR-015).
>
> **Revised on 2026-11-23 for AVL-46** (still `proposed`), from the author's answer that day:
> **finishing the product tour is recorded on the person's own member** (`tourCompletedAt`), so the tour
> does not return on another device; skipping it stays in the browser (decisions 5 and 11;
> [ADR-013](ADR-013-onboarding-user-driven-free-tier.md) decision 5). AI-drafted from the author's
> answer; verify before relying on it (ADR-015).
>
> Also on 2026-11-23, with the author's agreement to the rest of the AVL-46 research:
>
> - **A resend waits 24 hours** after the member's last invitation (decision 11; open item 7 closed).
> - **Person-scoped routes see the verified email.** The session carries `email` and `emailVerified`,
>   and the session authorizer adds them to the context, so accepting an invitation can check the
>   address (decisions 6 and 11). The session authorizer reads only the session on each request, so the
>   values travel there and not through a read of `identities`.
>
> **Revised on 2026-12-11 for AVL-30 and AVL-46** (still `proposed`), from the author's decisions of
> 2026-12-10 and 2026-12-11:
>
> - **A member is a person** ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)): `members` is keyed `orgId` / `personId`, and `memberId` and
>   `memberEmails` are gone. Inviting finds or creates the invitee's identity, so their `personId` exists
>   before they sign in (decisions 1, 2, 3, 5, 6, 11 and 15).
> - **The slug has a life of its own**: an organization may change it, and deleting the organization
>   releases it. `organizationSlugs` keeps each slug's status, and the authorizers keep it in memory for
>   minutes only (decisions 4, 5 and 6). A released slug stays reserved for **5 days**, set by the author
>   the same day; whether it redirects meanwhile is open item 8.
> - **The caller's organizations are `GET /v1/people/me/organizations`** (it was `/v1/me/memberships`),
>   served by the organizations module (decision 4).
> - **The slug check `GET /v1/organizations/slugs/{slug}` reveals that a slug exists**, accepted because a
>   slug is public in every URL (decision 4).
> - **An organization has a kind of group and a subscriber**: `kind` and `kindDetails`
>   ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 2), and `subscriberId`, the individual or legal entity it belongs to
>   ([ADR-014](ADR-014-subscriptions-and-billing-boundary.md), revised that day). The subscriber is no longer the organization (decisions 1 and 5).
> - **Only a subscriber's first organization is free**: the organizations module counts each subscriber's
>   organizations, and a second free one answers `403` (decisions 4 and 5).
> - **A join waits for the plan's limits**: the people limit is the organization's `maxPeople`, copied from
>   `subscription.changed`, and a join fails while it is missing (decision 15).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).
>
> **Revised on 2026-12-13 for AVL-30 and AVL-46, by AVL-80** (still `proposed`), from the author's
> decisions of 2026-12-12 and 2026-12-13, taken while reviewing AVL-30's plan and code:
>
> - **One `members` table holds the roster and the access** (2026-12-12); there is no `memberships`
>   table. The authorizers read `members[orgId, personId]`, strongly consistent, and admit only an
>   `ACTIVE` member; the GSI `byPerson` lists a person's organizations. Alternative H's objections all
>   came from `memberId`, which ADR-023 removed (decisions 4, 5, 6, 14 and 15; Alternative H).
> - **A member holds no copy of the person** (2026-12-13): the item keeps the `personId`, never the name
>   or the email, which the person module owns. Where an invitee's or a held member's name lives before
>   they have a person is open item 9 (decisions 11 and 15).
> - **Only free organizations count** (2026-12-12): `subscriberCounters` counts the free organizations a
>   subscriber holds now, the organization says whether it holds a free place (`countedAsFree`), a paid
>   one never counts, and one that goes paid gives its place back (decisions 4 and 5).
> - **The kind of group has two levels** (2026-12-12): the organization stores `category`, `kind` and
>   `kindDetails` ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 2), and `type` is `SINGLE` or `HOLDING` (2026-12-13), so it no longer
>   collides with the kind `COMPANY` (decision 5).
> - **One slug status** (2026-12-12 and 2026-12-13): the item stores `TAKEN` or `RETIRED`, and the check
>   answers `AVAILABLE`, `RESERVED` or `TAKEN`; a slug that breaks the rules answers `400 slug_invalid`
>   (decisions 4 and 5).
> - **Every constant, enum value and status is upper case** (2026-12-12, extended on 2026-12-13 to every
>   module); error codes stay lower case (decisions 2 and 14).
> - **`GET /v1/people/me/organizations` returns organizations** (2026-12-12), each with the creation's
>   body, and no caller's role: each organization-scoped request gets it from the authorizer (decision 4).
> - **No shared `auth` library for now** (2026-12-13): `auth` stays a module of the BFF until the mobile
>   app, so how an invitation creates the invitee's identity is [ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md) open item 6
>   (decisions 3 and 11).
> - **No `member.created` yet** (2026-12-13): it waits for its first consumer (decision 15).
> - **`categories` and `slugs` are reserved slugs** (2026-12-13): they are static segments under
>   `/v1/organizations/`, where AVL-75 put `GET /v1/organizations/categories` (decision 4).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).

## Overview

The customer of the platform is an **organization**: the company whose employees use the subscriptions
area. A human is a **person** of the domain — with their own `personId`, contact data and profile, kept in
the platform's tables, never in Cognito — reached through an **identity** (their Cognito user: one `sub`,
whichever way they sign in with; several only under the fallback of open item 3) and belonging to
**several organizations** from day one through
**memberships**. The organization a request acts on is **named explicitly on every organization-scoped
request** (`X-Org`, carrying the organization's slug); the API authorizers — the session authorizer for the web, the JWT authorizer for
the public entry — check the caller's membership in it against DynamoDB, the source of truth, and hand
every Lambda one user context: `{ identityId, personId?, orgId?, orgSlug?, role?, via? }`. Cognito answers only
"who authenticated"; nothing about persons or organizations lives in Cognito groups, attributes or tokens.
Identity, person and organizations are **three services in three stacks**, side by side in the
domain-services repository (`cdk-modulith-core`)
(`svc-identity`, `svc-person`, `svc-organizations`); organizations can be grouped under a **holding**
(two levels at most) and platform staff act through a separate back-office — both in a later phase. The
word **tenant** is retired: it meant "brand" in the web code and "customer" in the notes
([`glossary/organizations.md`](../glossary/organizations.md)).

## Motivation / Context

[ADR-003](ADR-003-authenticate-with-cognito-managed-login.md), [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md)
and [ADR-009](ADR-009-authorization-with-cedar-policies.md) fixed that the authorizers resolve the customer
into the user context and that Cedar policies compare it, but left open **what** the customer is, **how**
it is resolved and **what** the context carries — the items that block `cdk-bff-subscriptions` and the first business
Lambda. The author's note of 2026-09-26 compared the two patterns the industry uses — the organization
**in the credential** (Auth0 Organizations, WorkOS, Clerk, AWS's SaaS guidance with `custom:tenant_id`)
versus the organization **in the request, validated against memberships** (GitHub `/orgs/{org}`, Stripe
`Stripe-Account`, Slack and Atlassian by subdomain) — and chose the second: Cognito does not issue tokens
per organization, and moving from "one person, one organization" to "several" later would force a
migration of data, tokens and APIs, while the reverse costs nothing.

The discussion of 2026-09-28/29 added the second axis: the person of the domain must not be keyed by the
identity provider's subject. With `userId = sub` a second way of signing in (Google, Apple, a phone)
would have been a second user, a staff pool or a migration away from Cognito would have rewritten every
key, and the person's data would have ended up in Cognito attributes. The author therefore separated
**identity** (how one signs in), **person** (who one is) and **organization** (where one acts), each in
its own service, and fixed that a person is created only when the human provides their data — never as a
side effect of a login ([ADR-013](ADR-013-onboarding-user-driven-free-tier.md)).

Nothing of this exists as code on 2026-09-29: `cdk-bff-subscriptions`, `svc-identity`, `svc-person` and
`svc-organizations` have no repository content; the web app has no organization-scoped routes.

## Decision

1. **Vocabulary.** _Organization_ (org): the group whose members use the platform — a company, a team, a
   school, among the kinds of group of [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 2. It belongs to one _subscriber_,
   the individual or legal entity that holds its subscription ([ADR-014](ADR-014-subscriptions-and-billing-boundary.md), revised
   2026-12-11; until then the organization was its own subscriber). _Holding_: an organization that groups other
   organizations; two levels at most. _Person_: one human as the domain knows them. _Identity_: one way a
   person signs in, recorded as the Cognito `sub` it produces. _Member_: a person on an organization's
   roster, known by their `personId`, invited before they first sign in (decision 15; [ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md),
   since 2026-12-11). _Membership_: the access a member's person has to the organization — its role,
   scope and status, held on the member's own item since 2026-12-12. _Brand_: the look and feel
   of the web (one today) — what the web code still calls "tenant". _Tenant_ is not used for any of them.
   The full Ubiquitous Language is [`glossary/organizations.md`](../glossary/organizations.md).
2. **Naming.** Entities and Cedar types `Organization`, `Person`; identifiers `orgId`, `personId`,
   `identityId` (TypeScript, JSON, DynamoDB attributes) / `org_id`, `person_id`, `identity_id` (Python
   code); Cedar principal `Person::"<personId>"`; organization slug `slug` (`orgSlug` in the context); request header `X-Org`; user context
   `{ identityId, personId?, orgId?, orgSlug?, role?, via? }`. Data and payloads are **camelCase**; identifiers are
   ULIDs, never sequential; **no identity or billing provider is named in an attribute or a table**
   ([`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md)). _Since
   2026-12-12_ **every constant, enum value and status is upper case** (`ORG_ADMIN`, `ACTIVE`, `TAKEN`,
   `FREE`, `DIRECT`), and **error codes lower case** (`slug_taken`). Code built before then follows in its
   own tickets: the person's `status` is `ACTIVE` since AVL-76, and the identity's `status` in
   `cdk-bff-subscriptions` follows in AVL-81.
3. **Identity is separate from person.** Cognito's `sub` appears in exactly one place, the `identities`
   table of the auth component in `cdk-bff-subscriptions` (it was `svc-identity` until AVL-16), keyed by
   the composite provider subject so that one `sub` maps to one identity only. **Registration creates an
   identity, not a person**: on a login whose `sub` is unknown, the `auth` function's callback calls
   `create_identity` in-process ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md)
   decisions 6b and 6j), a conditional put that writes
   `identities[sub] = { identityId, personId, username, status, createdAt }`; on a lost race it reads the
   winner's row, so two concurrent first logins end on one identity. The `personId` is **derived from `identityId`** — a ULID that keeps the identity's 48-bit
   timestamp and takes its 80 random bits from `SHA-256("person:" + identityId)` — and written once, at
   creation, before any person exists. The person is created later, by the person, when they provide their
   mandatory data (`POST /v1/people` in `svc-person`), on that same derived key with a conditional put: a
   repeated or concurrent `POST /v1/people` fails the condition and gets the existing person back (`201`),
   after `svc-person` checks that the stored `identityId` is the caller's (a mismatch would be an 80-bit
   hash collision, and fails loudly). **One person per identity is enforced by `persons`' key**, and
   **nothing links them afterwards**: both repositories derive the same `personId` with the same function,
   pinned by the same test vectors, so the `person.created` link of the earlier design is gone (AVL-21). An
   unknown `sub` is **never merged into an existing person by matching the email** — the classic
   account-takeover path with providers that do not verify email. _Since 2026-12-11_ ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)),
   **an invitation also creates an identity**: the organizations module finds the invitee's Cognito user by
   email or creates it, and creates its identity as `create_identity` does, so the invitee's `personId`
   exists before their first sign-in. The person is still created by the human, in their first session.
   _Since 2026-12-13_ the `auth` code stays a module of the BFF until the mobile app, not a shared
   library, so how the organizations module creates that identity is [ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md) open item 6.
4. **Several organizations per person from day one**, each through a membership; another invitation adds
   a membership, never a second person. The organization a request acts on travels as its **slug** in the `X-Org`
   header on every **organization-scoped** call, from the browser and from the SSR alike, and in the web
   URL (`/org/<slug>/…`, decided 2026-11-22) so that each tab is bound to one
   organization. The slug is **created with the organization**: `POST /v1/organizations` writes the
   organization, its first member (decision 15) and an `organizationSlugs` item (`slug` → `orgId`, `TAKEN`) in one
   transaction, the last with `attribute_not_exists(slug)`, so two organizations never share a slug and a
   taken slug answers `409`. _Since 2026-12-11_ the slug has a **life of its own**: an organization may
   change it, and deleting the organization releases it. Each is one transaction — the new slug written
   `TAKEN` under `attribute_not_exists`, the old one marked `RETIRED` with `retiredAt` and a `ttl` that
   frees it when its reservation ends, **5 days** after `retiredAt` (decided 2026-12-11), and the
   organization updated. DynamoDB deletes an expired item some time after its `ttl`, not at once, so the
   condition that writes a slug also accepts a `RETIRED` item whose `ttl` has passed (2026-12-13). While `orgId` is a ULID
   and the slug can change, only an item keyed by the slug keeps it unique. `GET /v1/organizations/slugs/{slug}`
   tells the creation screen a slug's status — `{ slug, status, suggestions }`, `status` being `AVAILABLE`,
   `RESERVED` (a reserved word) or `TAKEN`, and `suggestions` only for `TAKEN` (decided 2026-12-12 and
   2026-12-13) — so it reveals that a slug exists; that is accepted, since a slug is public in every URL, and the web API's stage throttles the route.
   A slug that breaks the rules (its length or its characters) has no status: it answers `400` with
   `slug_invalid`, in the check and in the creation. A reserved word answers `400` with `slug_reserved` in
   the creation. _Since 2026-12-13_ the reserved words include `categories` and `slugs`, the static
   segments under `/v1/organizations/`, so a future `GET /v1/organizations/{slug}` never loses to them
   (owner); the list lives in `${AVILA_REPOS_ROOT}/cdk-modulith-core/modules/organizations/src/modulith_core/organizations/domain/service/slug_service.py`.
   Creating a free organization also counts it on its subscriber (`subscriberCounters`, decision 5),
   conditioned on `freeOrganizationsCount < maxFreeOrganizations`, the free plan's number (1 today), so **a
   subscriber holds at most that many free organizations**; one more answers `403` with
   `organization_limit_reached` (what the web shows while there is no payment flow is
   [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) open item). _Since 2026-12-12_ only free organizations count: a paid one never
   touches the counter, and one that goes paid gives its place back when `subscription.changed` says so
   ([ADR-014](ADR-014-subscriptions-and-billing-boundary.md) decision 6), so raising the free plan's number is a change of the catalogue only. Screens and URLs work with the slug; services key data by `orgId`. Nothing about the
   active organization is stored in the session or in a token. Routes come in three classes and declare
   which they are: **identity-only** (creating the person), **person-scoped** (reading one's own person, `GET /v1/people/me`, and updating it — not named
   yet — `GET /v1/people/me/organizations` (the organizations where the person is an `ACTIVE` member, each
   with the creation's body and `createdByPersonId`, read from the `byPerson` index; no caller's role since
   2026-12-12, because each organization-scoped request gets it from the authorizer; it was
   `/v1/me/memberships` until 2026-12-11), creating an organization, accepting an invitation — no header) and
   **organization-scoped** (everything else — header required).
5. **Tables — one per entity, each with its owner** ([`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md)):

   | Table                | Owner                                        | Partition key / sort key                                   | Attributes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | Indexes                                                                    |
   | -------------------- | -------------------------------------------- | ---------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
   | `identities`         | the auth component (`cdk-bff-subscriptions`) | `providerSubject` = `cognito#<poolId>#<sub>`               | `identityId`, `personId` (derived, written at creation), `username`, `email`, `emailVerified` (from the ID token, since AVL-17), `status`, `createdAt`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | GSI `byIdentityId` (projects `ALL` since AVL-17)                           |
   | `persons`            | `svc-person`                                 | `personId`, derived from `identityId` (decision 3)         | `identityId`, `email`, `name`, `phone`, `status`, `createdAt`, `updatedAt`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | —                                                                          |
   | `organizations`      | `svc-organizations`                          | `orgId`                                                    | `name`, `slug` (its current slug), `category`, `kind` and `kindDetails` (the kind of group in two levels and that kind's own fields; added 2026-12-11, `category` on 2026-12-12), `subscriberId` (added 2026-12-11, [ADR-014](ADR-014-subscriptions-and-billing-boundary.md)), `type` (`SINGLE` \| `HOLDING`; `company` \| `holding` until 2026-12-13), `countedAsFree` (whether it holds one of its subscriber's free places, added 2026-12-12), `parentOrgId`, `orgAdminCount` (added 2026-10-05, decision 14), `teamCount` (added 2026-11-22, [ADR-018](ADR-018-teams-and-team-feed.md) decision 7), `activeMemberCount`, `maxPeople`, `maxTeams` and `subscriptionVersion` (the plan's limits copied from `subscription.changed`, absent until it arrives; added 2026-12-11, `maxTeams` on 2026-12-13), `timeZone` (IANA, required at creation; added 2026-09-30 for [ADR-015](ADR-015-kudos-service-and-tables.md)), `createdAt`, `updatedAt` — no `status`: the customer's state is its subscription's ([ADR-014](ADR-014-subscriptions-and-billing-boundary.md)) | GSI `byParent`                                                             |
   | `organizationSlugs`  | `svc-organizations`                          | `slug`                                                     | `orgId`, `status` (`TAKEN` \| `RETIRED`), `createdAt`, `retiredAt`, `ttl` (the slug's own life, added 2026-12-11, decision 4)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | DynamoDB TTL on `ttl`                                                      |
   | `subscriberCounters` | `svc-organizations`                          | `subscriberId`                                             | `freeOrganizationsCount` (`organizationsCount` until 2026-12-12), `maxFreeOrganizations` (added 2026-12-11, decision 4)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | —                                                                          |
   | `members`            | `svc-organizations`                          | `orgId` / `personId` (since 2026-12-11; it was `memberId`) | `title`, `role`, `scope` (`SELF` \| `DESCENDANTS`; moved from `memberships` on 2026-12-12), `teamIds`, `status` (`INVITED` \| `ACTIVE` \| `INACTIVE`), `held`, `createdAt`, `joinedAt`, `updatedAt` (added 2026-11-21, decision 15), `tourCompletedAt` (added 2026-11-23, decision 11), `invitationId`, `invitedAt` (added 2026-11-23, decision 11), `sourceRef` (the import row that wrote it; moved from `memberEmails` on 2026-12-11) — no `name` or `email` since 2026-12-13: the person module owns them                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | GSI `byPerson` (`personId` / `orgId`, projects `status`; added 2026-12-12) |
   | `invitations`        | `svc-organizations`                          | `tokenHash`                                                | `orgId`, `personId` (the invitee's; it was `memberId` from 2026-11-21 to 2026-12-11), `role`, `channel` (`EMAIL` today), `address`, `status`, `invitedByPersonId`, `createdAt`, `expiresAt`, `ttl`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | GSI `byOrg`; DynamoDB TTL on `ttl`                                         |

   The tables' ARNs are published to SSM under the owner's area
   ([ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)); readers get read-only IAM grants —
   a stack boundary is not a data boundary. Writes go only through the owner. Since AVL-16 the owner of
   `identities` is the auth component, so `lambda-auth` reads and writes it in-process; the modulith's
   former `identities` table left the code with its module (AVL-23).

6. **Resolution, in the authorizers.** After the entry's secret-header check
   ([ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md)) and the identity step (web: cookie →
   session → `identityId`, `personId`; public entry: JWT → `sub` → `identities[sub]` → `identityId`,
   `personId`):

   1. If the route is identity-only or person-scoped: the context is
      `{ identityId, personId?, email?, emailVerified? }`, and a person-scoped route with `personId` null
      is refused. _Since 2026-11-23_
      `email` and `emailVerified` come from the session, which login writes from the ID token and each
      hourly revalidation rewrites ([ADR-003](ADR-003-authenticate-with-cognito-managed-login.md)
      decision 7). Accepting an invitation needs them (decision 11), and the session authorizer reads only
      the session on each request.
   2. Otherwise `orgSlug` = the `X-Org` header; missing or malformed → rejection. `orgId` =
      `organizationSlugs[orgSlug]` when the slug is `TAKEN`, kept in the authorizer's memory for a few
      minutes, since a slug can change (decision 4); a `RETIRED` slug is treated as unknown. An unknown slug answers `403`, exactly like a non-member, so slugs reveal no customer.
   3. One strongly consistent `BatchGetItem`: `members[orgId, personId]` and `organizations[orgId]`
      (`memberships[personId, orgId]` until 2026-12-12).
   4. An `ACTIVE` member → allow with `via: DIRECT` and its `role`; an `INVITED` or `INACTIVE` member is
      not admitted.
   5. Otherwise, if the organization has a `parentOrgId`: `GetItem members[parentOrgId, personId]`; an
      `ACTIVE` member with `scope: DESCENDANTS` → allow with `via: HOLDING` and the holding's `role`.
   6. Otherwise → `403`.
   7. Context `{ identityId, personId, orgId, orgSlug, role, via }` — the single shape both authorizers produce
      ([ADR-009](ADR-009-authorization-with-cedar-policies.md)).

   The authorizer cache is keyed by the cookie (or token) **and** `X-Org`, so a cached result for
   organization A never serves organization B; the route is not part of the key
   ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md), decision 6h). On the web
   entry, organization-scoped routes use their own authorizer, whose identity sources include `X-Org`
   ([ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md), decision 5). Revocation takes up to the
   cache TTL (about 5 minutes).

   The session id is rotated on every explicit refresh, never on the hourly revalidation
   ([ADR-003](ADR-003-authenticate-with-cognito-managed-login.md), decision 7). So a state change the
   web wants seen at once (the person just created) is one `POST /api/auth/refresh` away.

7. **Isolation rule.** A service takes `orgId` **only** from the authorizer context — never from the body,
   the query or a path segment it parses itself — and every organization-scoped table uses `orgId` as its
   partition key (or a key that begins with it), so that IAM `dynamodb:LeadingKeys` conditions can enforce
   the isolation in a later phase. Fine-grained permissions stay with Cedar in each service; the
   authorizer only answers who, in which organization, with which role.
8. **A second way of signing in is linked in Cognito, at the person's request.** While signed in, the
   person chooses "link Google" (or Apple), authenticates with that provider through managed
   login, and the auth component links the provider identity to the person's native Cognito user
   (`AdminLinkProviderForUser`, deleting the federated user Cognito created for the attempt) — so the
   person keeps **one `sub`** and one `identities` row, and Cognito's own `identities` attribute lists the
   linked providers. Email and phone need no linking: they are sign-in aliases of the native user itself.
   This is why `identities` has no `type` (revised 2026-11-06): the ways a person signs in are read from
   Cognito, never mirrored in the table. Never automatic, never by email match. The platform-side alternative (one Cognito
   user per provider, several `identities` rows per person) is the fallback if Cognito's linking proves
   unreliable (open item 3).
9. **Holding (phase 2).** The holding's role is inherited identically in every child organization; a
   direct membership in a child **takes precedence**. Removing a child from a holding changes its
   `parentOrgId` and the inherited access disappears by itself (within the cache TTL). Group-wide
   operations live under explicit routes `/v1/holdings/{id}/…` with their own check.
10. **Platform administrators (phase 2)** are not members. They use a separate back-office with its own
    Cognito client, mandatory MFA and, ideally, a **separate User Pool** for staff; they "act as" an
    organization explicitly, stating a reason, for a bounded time; the context then carries
    `via: PLATFORM` and an `actorId`, so services and audit logs can tell staff from customers.
11. **Invitations.** A company admin or an intranet admin (decision 14) invites an address on a channel (`channel: EMAIL`,
    `address: <email>`; `PHONE` and an open `LINK` later); `svc-organizations` stores the invitation by
    the hash of its token (seven-day expiry, `invitedByPersonId`) and sends the link
    `app.<zone>/invite/<token>`. The invitee follows it, signs in or registers, creates their person if
    they have none, and accepts: `svc-organizations` checks that the accepter's **verified email** (the
    identity's claim, verified by Cognito or by the federated provider) equals `address`, then creates
    makes the member `ACTIVE` and marks the invitation `ACCEPTED` in one `TransactWriteItems`. No person is
    pre-created for an invitee; `invitedPersonId` for inviting an existing person is a later option.
    _Since 2026-12-11_ ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)) the invitee's **identity** is: inviting finds or creates their Cognito user
    and identity, so the member carries their `personId` from the start and someone who already has an
    account is invited as themselves. A new account's invitation is Cognito's own message, with a
    temporary password and our link; managed login asks for a new password at the first sign-in.

    _Revised on 2026-11-21_ ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decisions 4 to
    6):
    - **An invitation belongs to a member.** Inviting is adding a member (decision 15): the member
      (`INVITED`) and its invitation, with the invitee's `personId` (the member's `memberId` until
      2026-12-11), are written in one transaction, and
      the link is sent from the `invitations` stream.
    - **One by one or, on the paid plan, in bulk.** A bulk file has one row per member with every field
      of the one-by-one form, and the platform offers a template to download. Each row is its own
      transaction. _Amended on 2026-11-22:_ the bulk mechanism is an asynchronous job (below), not the
      web sending the rows.
    - **The person is pre-filled from the member.** The person screen proposes the member's name and
      email, which the person may change; the `title` stays on the member. _Since 2026-12-13_ the member
      holds no name or email, so where the screen finds the name is open item 9; the email is the
      identity's.
    - **A member added during the product tour is held.** It is written with `held: true` and no
      invitation, so no email leaves. When the tour ends, the person either sends the invitation, which
      creates it and clears `held` in one transaction, or deletes the member. _Since 2026-11-23_, finishing
      the tour sets `tourCompletedAt` once on the person's own member, through a route on their own member
      that only the person may call. It hides the tour on every device; no rule reads it
      ([ADR-013](ADR-013-onboarding-user-driven-free-tier.md) decision 5).
    - **Accepting is joining** (decision 15). A pending invitation does not count toward the people
      limit; the acceptance does.

    _Amended on 2026-11-22_ (AVL-46; [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md)
    decision 4, revised that day):
    - **The link's token is derived, so its owner can rebuild it.** The token is HMAC-SHA-256 of the
      `invitationId` under a secret of the organizations module, kept in an SSM `SecureString`; the table
      still stores only `tokenHash`, the SHA-256 of the token. `invitation-emails`, a consumer of the
      `invitations` stream in the organizations module, rebuilds the link for each new pending invitation
      and sends the email through the notifications module
      ([ADR-019](ADR-019-notifications-module-command-queue-ses.md)). The stream alone could not, because
      it carries only the hash. _Since 2026-12-11_ it sends an account that never signed in Cognito's own
      invitation instead, resent with a new temporary password ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md) decision 3).
    - **One member per person in an organization.** _Since 2026-12-11_ the member is keyed `orgId` /
      `personId`, and an invited email leads to one identity, so adding someone already on the roster
      finds their member instead of creating one (until then a `memberEmails` item guarded the email):
      - a member who joined, or is inactive, receives nothing;
      - an `INVITED` member who has not joined receives the invitation again, as a new invitation with a
        new token; the previous one is marked `SUPERSEDED`, so its link stops working;
      - a held member receives their invitation, as at the end of the product tour.

      _Decided on 2026-11-23:_ a resend waits **24 hours** after the member's last invitation, so that
      neither anyone's inbox nor the SES reputation is flooded. The member keeps its current invitation's
      `invitationId` and `invitedAt`. The resend's transaction conditions `invitedAt` on being older than
      24 hours, and marks the previous invitation `SUPERSEDED` by its key: the hash of the token derived
      from that `invitationId`. One by one, a refused resend answers `409` with `invitation_recently_sent`
      and the time the next one is allowed; in a bulk import it is that row's result.

    - **Bulk import belongs to the paid plan.** On the free plan members are added one by one. A bulk
      import is an asynchronous job, not one request per file, and its mechanism is decided in its own
      ADR before the paid plan ships. Each imported row follows the rule above, and a retried row is
      recognised by the `sourceRef` (`documentId#row`) its member keeps, so it never resends twice.

12. **Repositories, stacks and Lambdas** (revised 2026-10-18).
    - **Repositories.** The domain services (`svc-person`, `svc-organizations`, and later
      `svc-subscriptions`, `svc-billing`, `svc-kudos` and every business domain) live in **one
      repository**, `cdk-modulith-core`. The identity mapping is not one of them since AVL-16: it belongs
      to the auth component of `cdk-bff-subscriptions` (ADR-017 decisions 6b and 6j). It is a `uv` workspace with one package per service and one
      shared package. The entries keep repositories of their own: `cdk-bff-subscriptions` for the web,
      the public-entry repository for the mobile app, and `cdk-platform-infra` for the platform base
      ([`repos.md`](../repos.md)).
    - **One CDK stack pair per service**, deployed independently: a data stack and a function stack
      (`ModulithCorePersonData-<env-slug>` and `ModulithCorePerson-<env-slug>`, …). The separation the author wanted visible on 2026-09-29 is kept by
      everything except the repository boundary:
      - each service its own stack and tables;
      - no write to another service's table;
      - contracts only through SSM, function ARNs and events, never by importing another service's code;
      - an import-linter `independence` contract between the service packages, checked in CI.
    - **Why one repository.** The base every Python repository carries (tooling, test pyramid, rules,
      CI) is paid once instead of once per service. Shared code (the `WebApiRoute` construct of
      [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md), the Lambda runtime setup, the test
      support) is a workspace package instead of a published library. A service can still be extracted
      to its own repository later, at the cost of moving one package.
    - **Lambdas.** _Amended on 2026-11-16 by
      [ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md):_ one function per
      module's HTTP surface, routing in-process to its use cases. Separate functions are kept only for
      authorizers, event consumers, jobs or a measured need
      ([`patterns/lambda-function-granularity.md`](../patterns/lambda-function-granularity.md)). The
      original rule was one Lambda per use case, with no router Lambda per stack. Built for the person
      module on 2026-11-20 (AVL-20).
13. **Phases.** v1: identity → person → organization with members and invitations, `X-Org` (the slug) on
    organization-scoped routes, `orgId` only from the context, `orgId` as partition key, the shared
    context contract, linking in Cognito on request. Later: holdings and the organization selector; the
    staff back-office with "act as" and audit; IAM-enforced isolation with `dynamodb:LeadingKeys`;
    `PHONE` and `LINK` invitations.
14. **Roles** ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)). A member has
    exactly one `role`: `ORG_ADMIN`, `MEMBER_ADMIN` or `ORG_MEMBER` (`ORG_ADMIN`, `MEMBER_ADMIN` and
    `member` until 2026-12-12). `ORG_ADMIN` includes every
    permission of `MEMBER_ADMIN` (the Cedar policies grant both roles what `MEMBER_ADMIN` may), plus
    roles, plan and billing. The organization's creator receives `ORG_ADMIN` in the transaction that
    creates the organization. An organization always keeps at least one `ORG_ADMIN`: the
    `organizations` item carries `orgAdminCount`, every write that grants, revokes or removes
    `ORG_ADMIN` updates it in the same transaction, and revoking or removing one is conditioned on
    `orgAdminCount > 1` — a count of members cannot be a write condition. All roles use the same
    web application; the role travels in the user context and Cedar decides.
15. **Members: the organization's roster of persons** (added 2026-11-21 for
    [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md); keyed by person since 2026-12-11,
    [ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)). An administrator adds a member before the person joins, to put them in teams or to give them a
    kudo during the product tour. Until 2026-12-11 the member had an identifier of its own, because a
    person's id existed only once the human registered; since then the invitation provisions the
    invitee's identity (decision 11), so the member is known by the invitee's `personId` from the start.
    - **`members`** (`orgId` / `personId`) is the roster and, since 2026-12-12, the access: optional
      `title` (profile information that grants nothing), `role`, `scope`, `teamIds`
      ([ADR-018](ADR-018-teams-and-team-feed.md)), `status` and `held` (decision 11). _Since 2026-12-13_
      it holds no name or email: the person module owns them, so nothing keeps a copy in step.
    - **Statuses.** A member is `INVITED` from creation until the person joins, `ACTIVE` once joined,
      and `INACTIVE` when an administrator inactivates them. A member who never joined can be
      **deleted**; one who joined can only be inactivated.
    - **Joining** is one transaction:
      - the member gets `status: ACTIVE`, conditioned on `status = INVITED`, which is what admits them
        in the authorizers;
      - the invitation is marked `ACCEPTED`;
      - the organization's `activeMemberCount` grows by 1, conditioned on its `maxPeople`, the plan's
        people limit copied from `subscription.changed`
        ([ADR-014](ADR-014-subscriptions-and-billing-boundary.md) decision 6), and `orgAdminCount` too
        when the role is `ORG_ADMIN`. _Since 2026-12-11_ a join fails while `maxPeople` is missing; the
        free plan's number is no longer assumed.
    - **One item, since 2026-12-12.** `members` is what the organization manages, what kudos, teams and
      rankings refer to, and the access the authorizers read, in a strongly consistent `BatchGetItem`
      (decision 6). Until then a `memberships` item held the access, and every change of `role` or
      `status` wrote both items.
    - **Inactivating** sets `INACTIVE` on the member and subtracts 1 from the active-member counter. The
      authorizers then refuse the member, who leaves the pickers, the people limit and billing and keeps
      their kudos. Reactivating reverses it, under the people limit.
    - **Deleting a member who never joined** is one transaction: the member (conditioned on
      `status = INVITED`), its invitation if any, and its team memberships. The `members` stream publishes
      `member.deleted`, from which `svc-kudos` removes the kudos given to that member
      ([ADR-015](ADR-015-kudos-service-and-tables.md)). Adding the same person again reuses the key, so
      `member.deleted`'s consumers remove only what predates the deletion.
    - **The organization's creator is its first member**, written in the transaction of decision 4 with
      `status: ACTIVE`, `role: ORG_ADMIN` and `scope: SELF`. No `member.created` is published for it, nor
      for any member, until a consumer needs one (decided 2026-12-13; [ADR-013](ADR-013-onboarding-user-driven-free-tier.md) decision 7).
    - **Organization-scoped data in other modules refers to a member by `personId`**, always within the
      organization's partition (since 2026-12-11; it was `memberId`).

## Alternatives Considered

### Alternative A: The organization in the credential (a claim or a session attribute)

- **Description:** Issue the token or the session bound to one organization — `org_id` as a Cognito
  claim, or an "active organization" stored in the session and switched through an endpoint.
- **Pros:** No membership lookup per request; a claim can drive IAM ABAC; the pattern of Auth0
  Organizations and WorkOS.
- **Cons:** Cognito cannot issue per-organization tokens for a person with several; switching means a
  new token or a rewritten session; several tabs share one active organization; the authorizer cache
  would have to be invalidated on every switch.
- **Rejected because:** Several organizations per person is the day-one requirement, and Cognito is the
  identity provider.
- **Industry check of 2026-11-16:**
  - **The organization in a signed claim is the majority practice.** WorkOS (May 2026) recommends it and
    says never to read the active organization from a request header, because unsigned values can be
    spoofed; switching mints a new token
    ([WorkOS — multi-tenant session management](https://workos.com/blog/multi-tenant-session-management)).
    Clerk keeps the active organization in the session token
    ([Clerk — Organizations](https://clerk.com/docs/organizations/overview)).
  - **A header is accepted when membership is checked on the server.** That is what this record does in
    decision 6 ([Auth0 community answer](https://community.auth0.com/t/help-with-multi-tenant-spa-rest-application/38893/2)).
  - **The choice is defensible but in the minority.** Its security rests on two things: the membership
    check on every authorizer miss, and an authorizer cache keyed by organization
    ([`risks/session-authorizer-cache-key.md`](../risks/session-authorizer-cache-key.md)). In exchange it
    gives tabs bound to different organizations and revocation within minutes.

### Alternative B: One subdomain per organization (`acme.chocala.cloud`)

- **Description:** Derive the organization from the host name; one `__Host-` cookie per organization.
- **Pros:** Natural isolation of cookies and bookmarks; the Slack and Atlassian pattern.
- **Cons:** Cognito does not accept wildcards in callback URLs; Amplify domain associations and the
  `/api/*` proxy multiply per organization; certificates and DNS per customer.
- **Rejected because:** The cost lands on the hosting layer for no functional gain today.

### Alternative C: Organizations in Cognito groups or custom attributes

- **Description:** Keep memberships as Cognito groups or a custom attribute, read from the token.
- **Pros:** No table; the token carries everything.
- **Cons:** Attributes go stale until the next refresh; groups cannot express a hierarchy, a scope or an
  invitation; nothing is transactional; the two authorizers would read different things.
- **Rejected because:** Cognito answers "who"; the platform answers "where and as what".

### Alternative D: One single-table design for the organizations data

- **Description:** One DynamoDB table with `PK`/`SK` prefixes (`ORG#`, `USER#`, `INVITE#`) — the layout
  the author's note sketched.
- **Pros:** One `Query` returns an organization with its memberships; one table to provision.
- **Cons:** Harder to read, shared TTL and streams across item types, IAM only by key prefix; the
  authorizer's read is one `BatchGetItem` either way.
- **Rejected because:** The author prefers one table per entity (2026-09-28) and the access patterns lose
  nothing by it — [`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md).

### Alternative E: The Cognito `sub` as the domain's person key

- **Description:** Use the `sub` directly as `userId` in memberships, sessions, the context and Cedar —
  the shape this record and ADR-003 had until 2026-09-28.
- **Pros:** One table fewer; no lookup at login.
- **Cons:** A second way of signing in creates a second `sub` unless linked in Cognito, and nothing in the
  domain can say "same person"; changing pools or merging accounts rewrites every key; person data ends
  up in Cognito attributes.
- **Rejected because:** The author wants the person's data in the platform's tables and Cognito limited
  to "who authenticated"; a two-column `identities` table buys that for one `GetItem` per login.

### Alternative F: A person created automatically at first login (synchronously, or from an event)

- **Description:** `Register` creates the `Person` shell together with the identity, or `svc-person`
  creates it from an `identity.registered` event and reports the `personId` back.
- **Pros:** `personId` exists from the first second; no "identity without person" state.
- **Cons:** Either the identity service mints an id the person service owns, or two events cross for a
  record nobody asked for; a person exists before the human gave any data or consent; the registration
  step becomes eventually consistent for no gain.
- **Rejected because:** The author decided (2026-09-29) that a person exists only once the human provides
  their mandatory data; the "identity without person" state is simply the first onboarding step
  ([ADR-013](ADR-013-onboarding-user-driven-free-tier.md)).

### Alternative G: One repository per service stack (the choice of 2026-09-29)

- **Description:** Every domain service in a repository of its own (`svc-identity`, `svc-person`,
  `svc-organizations`, …), each repeating the Python CDK base.
- **Pros:** The repository boundary makes the separation impossible to blur; each repository has its
  own pipeline and history.
- **Cons:** Seven or more copies of the same base (tooling, test pyramid, rules, CI), which drift apart;
  shared code needs a published package; a feature that touches two services (identity and person
  during onboarding) spans two pull requests.
- **Rejected because (2026-10-18):** for one developer building every service, the fixed cost per
  repository outweighs the gain. The separation is kept by stacks, tables, IAM, contracts and an
  import-linter `independence` contract instead. It remains the way out if a service needs its own team
  or release cadence.

### Alternative H: One `memberships` table keyed by `orgId` / `memberId`, with an index by person

- **Description:** No `members` table. `memberships` itself is re-keyed by `orgId` / `memberId`, holds
  the roster, and gains a GSI `byPerson` (`personId` / `orgId`) for the authorizers and the person's
  list of organizations (considered 2026-11-21).
- **Pros:** One item per member; `role` and `status` are written once.
- **Cons:**
  - A GSI is eventually consistent, so the authorizer could refuse a member for a moment right after
    they join.
  - An index cannot enforce one member per person per organization; a guard item would be needed anyway.
  - The authorizers' read changes shape (AVL-18).
- **Rejected because:** Two items keep the authorizers' read strongly consistent and unchanged, and the
  membership's key is the uniqueness guard.
- **Revisited on 2026-12-12:** chosen since then, keyed `orgId` / `personId` (one `members` table). Its
  cons came from `memberId`: the authorizer knows `orgId` and `personId`, so it reads the table itself,
  strongly consistent, never the index; the key keeps one member per person per organization; and AVL-18
  had no code yet.

### Alternative I: Kudos to a member who has not joined point to the invitation, and are re-keyed at joining

- **Description:** Keep `personId` everywhere; a kudo to an invitee records the invitation, and an
  asynchronous job rewrites those kudos and their rankings to the new `personId` once the person joins
  (considered 2026-11-21).
- **Pros:** Fewer records change their keys.
- **Cons:** A migration per person, and a window in which the rankings do not add up.
- **Rejected because:** The author chose a `memberId` that never changes (2026-11-21).

## Risk Assessment — ITsec

- **Information impacted:** every organization's data behind `/v1/*`; the members table; the
  identities table (the only place a Cognito `sub` is stored); invitation tokens; persons' contact data.
- **Trust principles at risk:** Confidentiality and Processing integrity (acting in an organization one
  does not belong to; cross-organization reads; attaching a login to someone else's person), Availability
  (a wrong membership state locks a customer out).
- **Risk rating:** HIGH by nature, reduced to MEDIUM by the design: the organization is validated on
  every request against the source of truth, the cache is keyed by organization, services never trust a
  client-supplied organization, partition keys are organization-first, an unknown `sub` never joins an
  existing person, invitations are accepted only by the verified address.
- **Mitigation:** `X-Org` in the authorizer's identity sources; an unknown slug refused like a non-member; `orgId` only from the context;
  `orgId` as partition key; `sub` confined to `identities`; one person per identity by `persons`'
  derived key, and a conditional update for the person link;
  invitation tokens stored hashed with a seven-day TTL and matched against the verified email; read-only,
  table-scoped grants for readers; a separate User Pool and explicit "act as" with audit for staff
  (phase 2).

## Consequences

### Positive

- One membership model serves the web and the public entry; the switch to several organizations per
  person never needs a migration.
- Adding a way of signing in, changing pools or merging accounts never touches a domain key.
- Each browser tab is bound to one organization through the URL; no hidden "active organization" state.
- Revocation is a table write, effective within the cache TTL.
- The vocabulary collisions ("tenant", "user", "subscriber") are closed before any API names them.

### Negative

- One `BatchGetItem` per authorizer invocation on organization-scoped routes (cached), two for holdings;
  one `GetItem` on `identities` per login.
- Three small services and repositories before the first business route works; the first-registration
  step is a cross-stack invocation, and person creation an event.
- The slug is visible in the URL and the browser's network tab — not a secret, and useless without a
  membership. Changing it in the URL is the organization switch, not an attack: the authorizer decides.
- One more read on an authorizer miss (`organizationSlugs`), absorbed by the in-memory slug map.
- The web code's "tenant" (brand) naming survives until renamed.
- A person's list of organizations reads the `byPerson` index, which lags a write by a fraction of a
  second; right after creating an organization, the web uses the creation's answer instead of re-reading
  the list (decision 4).

### Constraints Introduced

- The customer is called **organization** in every document, API, table, type and Cedar entity; the
  human is a **person**; the account a person signs in with (their Cognito user) is an **identity**; the
  relationship is a **membership**;
  **tenant** and bare **user** are not introduced in new code or documents.
- Every organization-scoped request carries `X-Org` with the organization's slug; both authorizers
  include it in their identity sources, resolve it to `orgId` and produce the same context
  `{ identityId, personId?, email?, emailVerified?, orgId?, orgSlug?, role?, via? }`
  (`email` and `emailVerified` since 2026-11-23); services key data by `orgId` from the
  context, never by the slug; person-scoped
  and identity-only routes carry no header.
- The Cognito `sub` appears only in the `identities` table; sessions, contexts, memberships, Cedar
  entities and API payloads carry `identityId` and `personId`.
- A person is created only by the person themselves (`POST /v1/people`), never on login and never by
  matching an unknown `sub` to an existing person's email. Nothing links it to its identity: both carry the
  same `personId`, derived from `identityId`.
- `personId` is derived from `identityId` and the person is written with `attribute_not_exists(personId)`:
  one identity yields at most one person. When the condition fails, `svc-person` returns the existing
  person only if its stored `identityId` is the caller's; otherwise it fails and alerts.
- Memberships live only in the `members` table of `svc-organizations`; no Cognito group, custom
  attribute or token claim is read to decide an organization.
- A service takes `orgId` only from the authorizer context, and every organization-scoped table has
  `orgId` as its partition key (or a key that begins with it).
- A second sign-in method is linked in Cognito only at the signed-in person's request.
- An invitation is accepted only by an identity whose verified address equals the invited `address`
  (channel `EMAIL`); no person is created for an invitee before their first session. An invitation
  provisions the invitee's identity ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md); how, without a shared `auth` library, is its
  open item 6).
- Group-wide operations use explicit `/v1/holdings/{id}/…` routes; platform staff never obtain
  memberships in customer organizations; "act as" is explicit, bounded in time and carries `actorId`.
- Organization, person, identity and invitation identifiers are never sequential; no provider is named
  in an attribute or table.
- The domain services share one repository (`cdk-modulith-core`), each its own package and its own
  CDK stack, deployed independently; no service package imports another (an import-linter
  `independence` contract). The API entries and the platform base keep repositories of their own.
- A module or service exposes one Lambda function per HTTP surface, with grants for its own module's
  tables only. Separate functions are kept for authorizers, event consumers, jobs or a measured need
  ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decision 1).
- A member's `role` is one of `ORG_ADMIN`, `MEMBER_ADMIN`, `ORG_MEMBER`; no write leaves an
  organization without an `ORG_ADMIN`, enforced by `orgAdminCount` in the same transaction.
- Every constant, enum value and status is upper case; error codes are lower case.
- Organization-scoped data refers to a member by `personId`, within the organization's partition;
  `members` is keyed `orgId` / `personId`. A member is
  `INVITED`, `ACTIVE` or `INACTIVE`; only an `INVITED` member is deleted, and a joined one is only
  inactivated. A member item holds no copy of the person's data.
- A person is at most one member of an organization, enforced by the key of `members`; the authorizers
  read the member itself, strongly consistent, and admit only an `ACTIVE` one.
- A member added during the product tour receives no invitation, and no email, until the person
  confirms it.
- Adding someone already on the roster finds their member: an `INVITED` member is sent the invitation
  again with a new token that supersedes the previous one; a member who joined receives nothing.
- A slug is unique through its `organizationSlugs` item. A changed or released slug stays `RETIRED` for
  5 days, until its `ttl`, and the authorizers resolve only `TAKEN` slugs.
- An organization's people limit is its `maxPeople`, copied from `subscription.changed`; a join fails
  while it is missing.
- A subscriber holds at most `maxFreeOrganizations` free organizations, enforced by `subscriberCounters`
  in the creation's transaction; only free organizations count.
- The invitation token is derived from `invitationId` with a secret of the organizations module, and only
  that module builds invitation links. The clear token is never stored.
- An invitation is resent at most once every 24 hours per member, enforced by a condition on the
  member's `invitedAt` in the resend's transaction.
- The verified email a use case checks comes only from the authorizer context (`email`,
  `emailVerified`), never from the request body.

## Open items before acceptance

1. ~~The role vocabulary~~ — decided on 2026-10-05 (decision 14), with the machine names `ORG_ADMIN`,
   `member_admin` and `member`, upper case since 2026-12-12: `ORG_ADMIN`, `MEMBER_ADMIN`, `ORG_MEMBER`.
2. **`status` values** for memberships and identities (`ACTIVE` is the only one named); organizations
   have none — their state is the subscription's. _Answered for members and memberships on 2026-11-21_ (upper case since 2026-12-12)
   (decision 15); still open for identities.
3. **Verifying Cognito's on-request linking** before a second provider is offered: Cognito documents
   linking from the `PreSignUp` trigger with a known quirk (the first federated sign-in after linking
   fails and is repeated); the on-request variant — let Cognito create the federated user, delete it, call
   `AdminLinkProviderForUser` against the native user — must be proven on a real pool. Also to prove: a
   person whose **first** sign-in is federated has no native user to link to, so their anchor is the
   federated user, and adding email and password to it later is not a plain link. Under the fallback model,
   `type` returns on each `identities` row and, with it, whether a person may hold two identities of the
   same `type` (the author's inclination: no).
4. ~~The web route segment~~ — decided on 2026-11-22: `/org/<slug>/…`, the slug decided on 2026-11-17
   (decision 4). `/t/<slug>/…` in the author's note predated the vocabulary, and `/o/<slug>/…` was the
   other candidate.
5. **Later options, not for v1:** `invitedPersonId` on invitations (invite an existing person; requires
   a `persons` index by email and a cross-stack read); a `byEmail` index on `invitations` to tell a person
   who registered without the link that an invitation awaits; `PHONE` and `LINK` channels.
6. **How holding access is granted (phase 2, to be discussed).** As written (decision 6, steps 4–5, and
   decision 9), the authorizer derives inherited access at read time from `parentOrgId` and a membership
   `scope`. The alternative on the table: keep `parentOrgId` (two levels) but **materialize** the
   inherited memberships in each child when a member joins the holding (`grantedByOrgId` instead of
   `scope`), so the authorizer only ever reads a direct membership and the holding logic lives in one
   write path. The author asked to defer the discussion; nothing in v1 depends on it.
7. ~~A limit on resends~~ — decided on 2026-11-23: 24 hours after the member's last invitation
   (decision 11).
8. **Whether a released slug redirects** to the organization's new one while it stays reserved, so that
   nobody else receives its links (decision 4; added 2026-12-11). How long it stays reserved was decided
   the same day: 5 days. The rename ticket also decides whether the check answers `RETIRED` or `TAKEN`
   for a retired slug; `TAKEN` is recommended, since `RETIRED` would reveal a recent rename.
9. **Where an invitee's or a held member's name lives** before they have a person (added 2026-12-13).
   The member holds only the `personId`, and the person is created in the invitee's first session, but the
   roster and the product tour show names before that (decisions 11 and 15). Proposed: on the
   invitation, held members' included.

## Next Steps

- Built: the identity mapping in the auth component (AVL-16) and `svc-person` (`persons`,
  `POST /v1/people`, AVL-5, AVL-20 and AVL-21).
- Create `svc-organizations` (`organizations`, `members`, `invitations`, `organizationSlugs`,
  teams, their routes; AVL-30 and the tickets planned after AVL-43) and the organization authorizer (AVL-18)
  ([`flows/onboarding.md`](../flows/onboarding.md)). The modulith's identity module was removed by AVL-23.
- Rename the web code's "tenant" (brand) naming (`@repo/types` `Tenant`, the design-token `tenants/`
  folder) to `Brand` when that code is next touched.
- Close the open items above, name the authors and accept.

## References

- [`glossary/organizations.md`](../glossary/organizations.md) — the vocabulary this record fixes.
- [`data-models/person.md`](../data-models/person.md), [`data-models/identity.md`](../data-models/identity.md), [`data-models/organization.md`](../data-models/organization.md), [`data-models/member.md`](../data-models/member.md), [`data-models/invitation.md`](../data-models/invitation.md) — the entities in business terms.
- [`flows/onboarding.md`](../flows/onboarding.md) — registration, person, organization and invitation, step by step.
- [`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md) — the data-modelling rules the tables follow.
- [ADR-003](ADR-003-authenticate-with-cognito-managed-login.md), [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md), [ADR-009](ADR-009-authorization-with-cedar-policies.md), [ADR-013](ADR-013-onboarding-user-driven-free-tier.md), [ADR-014](ADR-014-subscriptions-and-billing-boundary.md) — the records that consume or complete this one.
- The author's design note of 2026-09-26 in the `web-subscriptions` repository (git-ignored, not linkable) — the comparison of patterns, the data sketch and the phases this record follows.
- AWS — _SaaS Architecture Fundamentals_ (whitepaper); API Gateway developer guide — _HTTP API Lambda authorizers_ (identity sources and caching); DynamoDB developer guide — _Using IAM policy conditions for fine-grained access control_ (`dynamodb:LeadingKeys`); Cognito developer guide — _Linking federated users to an existing user profile_ (`AdminLinkProviderForUser`), _Pre token generation Lambda trigger_ (the rejected alternative).
- Sources behind the AVL-46 amendments of 2026-11-22 and 2026-11-23 (the research is in the issue of
  AVL-46): DynamoDB developer guide —
  [Transactions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html)
  and [conditional batch updates](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/BestPractices_ConditionalBatchUpdate.html)
  (the member and its invitation in one transaction); AWS Database blog —
  [Implement resource counters with Amazon DynamoDB](https://aws.amazon.com/blogs/database/implement-resource-counters-with-amazon-dynamodb)
  (`teamCount` and the people limit as conditioned counters) and
  [DynamoDB Streams use cases and design patterns](https://aws.amazon.com/blogs/database/dynamodb-streams-use-cases-and-design-patterns)
  (`invitation-emails` on the `invitations` stream); a third-party post,
  [Tenant-bound magic links for SaaS invites](https://dev.to/sophiax99/tenant-bound-magic-links-for-saas-invites-5g84)
  (a link bound to one organization and one address, stored only as a hash).
- Target descriptions drafted from this record on 2026-11-23:
  [`flows/invite-and-join.md`](../flows/invite-and-join.md),
  [`flows/product-tour.md`](../flows/product-tour.md), [`data-models/member.md`](../data-models/member.md)
  and [`data-models/team.md`](../data-models/team.md).
