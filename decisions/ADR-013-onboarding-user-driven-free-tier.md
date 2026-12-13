---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-12-13
status: proposed
authors: []
tags:
  [
    onboarding,
    provisioning,
    registration,
    free-tier,
    product-led-growth,
    person,
    organization,
    invitation,
    events,
  ]
related_docs:
  [
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    flows/onboarding.md,
    data-models/person.md,
    data-models/organization.md,
    data-models/invitation.md,
    glossary/organizations.md,
    glossary/subscriptions.md,
    repos.md,
    business-decisions/BDR-005-mvp-first-steps.md,
    decisions/ADR-015-kudos-service-and-tables.md,
  ]
---

# ADR-013: Onboarding is user-driven and synchronous — a person exists only when the human provides their data; what has one correct answer (the free subscription) is provisioned asynchronously from the organization's creation event

**Status:** Proposed
**Date:** 2026-09-29 (revised 2026-11-17, 2026-11-20, 2026-11-21 and 2026-12-11)
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-29 from the author's decisions of 2026-09-28/29 and a short review of the industry
> guidance cited under _References_. A named human must own this record — verify every claim and fill
> **Authors** — before it is accepted (ADR-015).
>
> **Revised on 2026-11-17 for AVL-28** (still `proposed`): the routes follow the code built in AVL-5 —
> the person is created by **`POST /v1/people`** (it was `POST /v1/me`) and the identity is read by
> **`GET /v1/identities/me`**. The routes that read and update one's own person are not named yet.
>
> **Revised on 2026-11-20 for AVL-29** (still `proposed`), aligned with the merged code of AVL-16 and
> AVL-21: the identity is created in-process by the auth component and carries its derived `personId`
> from the first login, so the onboarding step is derived from whether the person exists, not from the
> session's `personId` (decisions 1, 2 and 5); `person.created` and its link were removed (decisions 7
> and 8). The web's side of decision 5 ships in AVL-25. AI-drafted from the merged code; verify before
> relying on it (ADR-015).
>
> **Revised on 2026-11-21 for AVL-43** (still `proposed`), from
> [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md):
>
> - **Creating the organization also asks for its slug and its kind of group**, with that kind's fields
>   (decision 2 and the last constraint).
> - **The creator is the organization's first member**
>   ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 15), and administrators add
>   members, whose invitations pre-fill the person (decisions 1, 4 and 6).
> - **The product tour needs no server-side state.** Its quota exemption is derived from the members it
>   holds ([ADR-015](ADR-015-kudos-service-and-tables.md) decision 12), so its progress stays a UI
>   preference (decision 5).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).
>
> **Revised on 2026-11-22 for AVL-29** (still `proposed`), aligned with the merged code of AVL-45
> (`cdk-modulith-core`) and AVL-25 (`web-subscriptions`): the read of whether the person exists is
> `GET /v1/people/me`, and the web derives the first two steps from it with no polling (decision 5). The
> memberships read is still target, so today every person with a person row lands on the organization
> step. AI-drafted from the merged code; verify before relying on it (ADR-015).
>
> **Revised on 2026-11-23 for AVL-46** (still `proposed`), from the author's answer that day: skipping the
> product tour applies only to the device where it was skipped, while finishing it applies on every
> device, so the person's member records `tourCompletedAt` (decision 5). AI-drafted from the author's
> answer; verify before relying on it (ADR-015).
>
> **Revised on 2026-12-11 for AVL-30 and AVL-46** (still `proposed`), from the author's decisions of
> 2026-12-09 to 2026-12-11:
>
> - **`organization.created` carries the platform's envelope**, with `createdByPersonId`, `subscriberId` and
>   `timeZone` in `data`, and the subscriptions module also creates the individual subscriber from it
>   (decision 3; [ADR-014](ADR-014-subscriptions-and-billing-boundary.md)).
> - **Nothing assumes the free plan while its limits travel**: a join fails until `subscription.changed`
>   has been processed (decision 3; [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 15).
> - **The organizations read is `GET /v1/people/me/organizations`** (it was `/v1/me/memberships`)
>   (decision 5).
> - **An invitation creates the invitee's identity, never their person** ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)): a new user gets Cognito's
>   invitation with a temporary password, sets their password in managed login and creates their person in
>   that first session (decisions 1, 5 and 6).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).
>
> **Revised on 2026-12-13 for AVL-30 and AVL-46, by AVL-80** (still `proposed`), from the author's
> decisions of 2026-12-12 and 2026-12-13:
>
> - **`organization.created` carries the organization**: `data` = `slug`, `name`, `category`, `kind`,
>   `timeZone`, `createdByPersonId`, `subscriberId` and `createdAt`, so its consumers need no read back
>   (decision 3).
> - **No `member.created` yet**: the creator's member, and every other, is published when a consumer needs
>   it. `membership.created` is gone with the `memberships` table (decision 7; [ADR-012](ADR-012-organizations-resolved-by-authorizers.md)).
> - **The creator's member is the access**: one `members` item, `ORG_ADMIN`, `ACTIVE` (decisions 1 and 4).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).

## Overview

A company reaches the platform through one of its employees: that person registers, gives their name and
the company's name in one screen, uses the product on the free tier with one or two colleagues, and — if
the product earns it — upgrades. Every step of that funnel is a **request the user makes**, handled
synchronously by the service that owns the data it creates: identity at registration, person and
organization on the first screen, memberships through invitations, a paid subscription at upgrade.
**Nothing the user must decide is provisioned ahead of them**, and no wizard state is stored: what the
user still has to do is **derived from the data** (is there a person? a membership?) and is therefore
resumable at any time. What has **one correct answer** is provisioned by the system, asynchronously,
from the creation event of the record that implies it: every new organization gets its `free`
subscription from `organization.created`. Creation events come from each table's stream — never from
code that might forget to publish them — and are the seam for any automation that comes later.

## Motivation / Context

The author raised the question directly on 2026-09-29: should the platform provision person,
organization, membership, subscription and billing asynchronously when someone registers — or only some
of them, or let the user create each? The business the platform serves is product-led: companies find it,
try it free with a couple of employees, and are then won over. Two things decide the answer.

First, the AWS SaaS guidance on tenant onboarding recommends an orchestrated, asynchronous workflow (Step
Functions) when onboarding creates **infrastructure** per tenant — the _silo_ model, with its own tables,
keys or stacks — or spans many services with compensation; in the _pool_ model this platform uses, "there
is nothing to provision" and onboarding is a handful of writes. Asynchrony here would add eventual
consistency the UI must hide, dead-letter queues, idempotency and event contracts, for no visible gain.

Second, the guidance on product-led onboarding and on freemium billing points the same way: ask the
minimum before the first useful action (email and password, then one or two questions), collect the rest
progressively; and do not create billing objects in the payment provider until the customer upgrades —
the billing integration starts at the plan picker, not at sign-up.

## Decision

1. **Every provisioning step is a user request, served synchronously by its owner.** Registration creates
   an identity (the auth component of `cdk-bff-subscriptions`, in-process at the first login;
   [ADR-012](ADR-012-organizations-resolved-by-authorizers.md)); the first
   screen after registration creates the person (`POST /v1/people`, `svc-person`) and the organization with
   its `ORG_ADMIN` member (`POST /v1/organizations`, `svc-organizations`; a member and a membership until
   2026-12-12); invitations make members `ACTIVE` on acceptance. _Since 2026-11-21:_ an administrator adds
   members, each an `INVITED` member with its
   invitation, and accepting the invitation is joining
   ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 15). _Since 2026-12-11_ adding a
   member also creates the invitee's identity when they have none ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)), never their person. Each write is one request with a visible result the user can retry; the only thing that
   runs in the background is what the write implies with certainty (decision 3).
2. **A person exists only once the human provides their mandatory data.** Registration returns an
   identity without a person — the identity already carries the `personId` the person will have, but no
   person record exists yet; the person is created by `POST /v1/people`. There is no `incomplete` person: if
   the record exists, the mandatory data was given. **What is mandatory is minimal**: the person's name
   and the company's name, in one screen; everything else (phone, role, size, tax data) is collected
   later, where it is needed — tax and billing details by the payment provider at upgrade. _Extended on
   2026-11-21_ by [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 2: the
   organization screen also asks for the slug, typed and checked like a repository name, and the kind of
   group with that kind's fields.
3. **The free tier is a subscription the system provisions, asynchronously, from the organization's
   creation.** `free` is a product of the plan catalogue. When `svc-organizations` writes an organization,
   the `organizations` table's DynamoDB stream — the owner's change feed, the analogue of a change stream —
   feeds an EventBridge Pipe that publishes `organization.created` on the platform
   bus — since 2026-12-11 in the platform's envelope (`id`, `type`, `version`, `occurredAt`, `orgId`,
   `correlationId`) with `data` = `slug`, `name`, `category`, `kind`, `timeZone`, `createdByPersonId`,
   `subscriberId` and `createdAt` (the organization, since 2026-12-13). `svc-subscriptions` consumes it
   (rule → SQS → Lambda, retries, dead-letter queue), creates the individual subscriber if it does not exist
   yet, and writes the organization's free subscription, with a snapshot of the plan's limits, with
   conditional puts, so retries are harmless. No billing account and no payment-provider object are created; those
   appear at upgrade ([ADR-014](ADR-014-subscriptions-and-billing-boundary.md)). The window between the
   two writes is milliseconds. _Since 2026-12-11_ nothing enforces a limit from an assumption in it: the
   subscription emits `subscription.changed` with its limits, the organizations module copies them, and a
   join fails until they arrive ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 15). This is the transactional-outbox pattern by change data capture: the event cannot be lost
   after the write succeeded, and no consumer ever attaches to another service's stream — only to the bus.
4. **Automate only what has one correct answer.** When an organization is created its creator is its
   `ORG_ADMIN` ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)) and, since 2026-11-21, its first member; an organization starts on the free tier; defaults are defaults. Ask only what only the user
   knows: their name, the company's name, whom to invite, which plan.
5. **The next onboarding step is derived, never stored.** The web derives it from two reads —
   whether the person exists (`GET /v1/people/me` of `svc-person`, AVL-45; since AVL-16 every session
   carries a derived `personId`, so the session cannot tell) and `GET /api/v1/people/me/organizations`
   (`svc-organizations`; `/v1/me/memberships` until 2026-12-11) — and from whether the login's `returnTo`
   carries an invitation token:

   | person | organizations | invitation token in `returnTo` | Next step                                                    |
   | ------ | ------------- | ------------------------------ | ------------------------------------------------------------ |
   | none   | —             | —                              | person screen (name + company; two requests from one screen) |
   | exists | 0             | yes                            | accept the invitation, then enter that organization          |
   | exists | 0             | no                             | organization screen                                          |
   | exists | 1             | —                              | enter the organization                                       |
   | exists | > 1           | —                              | organization selector                                        |

   An invitee's first session starts on the first row: the invitation created their identity, so they
   have a `personId` and no person; with the token in `returnTo`, the person screen is pre-filled from the
   member and asks for no company (since 2026-12-11).

   No flag in `persons`, `identities` or the session records "where the user is"; the same rule serves any
   future client. Purely UI preferences (a dismissed tour) may live client-side. The product tour's
   progress is one of them (since 2026-11-21): its quota exemption is derived from the members the tour
   holds ([ADR-015](ADR-015-kudos-service-and-tables.md) decision 12), never from a tour flag.
   _Amended on 2026-11-23:_ finishing the tour is the one exception. Its completion cannot be derived,
   because a person who deletes the trial member at the end leaves the same data as one who has not
   added it yet. The person's member records `tourCompletedAt` when the tour ends
   ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 11), and only the tour reads it.
   Skipping the tour stays client-side, per device.

6. **Invitations travel by link, not by lookup.** The invitation link `app.<zone>/invite/<token>` goes
   through login as `returnTo`; the invitee registers, creates their person if needed, and accepts. The
   platform does not pre-create a person for the invitee and does not search invitations by email in v1.
   _Since 2026-12-11_ ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)) the invitee's account exists before they open the link: a new user receives
   Cognito's invitation with a temporary password and our link, signs in on managed login, sets their own
   password, creates their person and accepts. Someone who already has an account is invited as
   themselves.
   _Since 2026-11-21:_ the invitation belongs to a member, and the person screen proposes the member's
   name and email, which the person may change. _Since 2026-12-13_ the member holds no name or email;
   where the name waits is [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) open item 9. A member added during the tour gets no invitation, and no
   email, until the person confirms it at the end
   ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 11).
7. **Creation events come from the owner's table stream, at every step** — `organization.created`, `subscription.changed` — published on the platform bus
   through an EventBridge Pipe per table, never by application code after a write. _Since 2026-12-13_ an
   event is published once it has a consumer: `member.created` waits for its first one, and
   `membership.created` went with the `memberships` table ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md), revised that day). They are the seam for
   later automation (sample data, analytics, CRM sync) that must not require changing the synchronous
   flow. `person.created` existed until AVL-21 removed it: with `personId` derived on both sides, nothing
   consumed it. The event bus is platform infrastructure ([`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md)).
8. **Asynchrony is used where the outcome is certain or external:** provisioning the `free`
   subscription, e-mail delivery of invitations, and the
   payment provider's webhooks. Decisions only the user can take (their data, their company, whom to
   invite, which plan) stay synchronous requests.

## Alternatives Considered

### Alternative A: Asynchronous provisioning workflow at registration

- **Description:** On registration, an orchestrated workflow (Step Functions or a chain of events)
  creates person, organization, membership, free subscription and billing account.
- **Pros:** One entry point; the user lands in a "ready" workspace; the pattern AWS documents for SaaS
  onboarding.
- **Cons:** Justified by per-tenant infrastructure the pool model does not have; creates records for data
  the user has not given (which company?); eventual consistency in the first screens; DLQs, idempotency
  and compensation to build and operate.
- **Rejected because:** Three DynamoDB writes do not need a workflow; the user's own requests are the
  workflow. The one step that is provisioned — the `free` subscription — is a single event consumer, not
  a workflow.

### Alternative B: Pre-created person (and organization) at first login

- **Description:** `Register` or an `identity.registered` event creates a person shell, possibly an
  organization, before the human says anything.
- **Pros:** `personId` exists from the first second.
- **Cons:** Records without consent or data; a person minted by the wrong owner or through two crossing
  events; the "incomplete" state has to be modelled and cleaned up.
- **Rejected because:** The author decided the person is created by the person ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md), Alternative F).

### Alternative C: A stored onboarding state

- **Description:** An `onboardingStep` attribute on the person, the identity or the session, advanced by
  each screen.
- **Pros:** One read tells the UI where the user is.
- **Cons:** A second source of truth that drifts (a revoked membership, a deleted organization) and must
  be updated from several stacks; mobile would need the same writes.
- **Rejected because:** The data already says where the user is.

### Alternative D: Billing objects at sign-up

- **Description:** Create the payment-provider customer and a free-plan subscription for every new
  organization.
- **Pros:** Every organization has a subscription row from day one; upgrade is a plan change.
- **Cons:** Billing infrastructure and provider objects for customers who may never pay; the freemium
  guidance from the provider ecosystem recommends starting the billing integration at upgrade.
- **Rejected because:** The `free` subscription is domain state the platform provisions itself; the
  payment provider's objects are not needed until someone pays.

## Consequences

### Positive

- The shortest path to first value: two fields after sign-up, then the product.
- Every partial state is a valid, resumable state; funnel analytics fall out of the data.
- No workflow engine, no DLQs, no compensation logic in v1.
- Billing cost and complexity start only with the first paying customer.

### Negative

- The web app orchestrates the first screen (two requests: person, organization); a future client
  repeats that sequence.
- "Identity without person" and "person without membership" are states every person-scoped route must
  accept or refuse deliberately.
- Later automation must be attached to the emitted events; nothing is wired today.

### Constraints Introduced

- No workflow, queue or scheduled job creates persons, organizations, memberships or billing accounts on
  a user's behalf; each is created by a user request, by its owner. The first payment's workflow, which
  the user starts at upgrade, creates the billing account
  ([ADR-014](ADR-014-subscriptions-and-billing-boundary.md)); an invitation creates the invitee's identity,
  never their person.
- A person is created only through `POST /v1/people` with the mandatory data; no `incomplete` state exists.
- Every organization has exactly one current subscription; the `free` one is provisioned by
  `svc-subscriptions` from `organization.created`, idempotently, with the individual subscriber it
  belongs to. No limit is assumed before `subscription.changed` has been processed. No billing account
  exists before an upgrade.
- The next onboarding step is derived from data by the rule in decision 5; no onboarding flag is stored
  server-side.
- Every creation event is published from the owning table's stream through an EventBridge Pipe onto the
  platform bus, whether or not a consumer exists; application code never publishes a creation event by
  hand, and no service attaches to another service's stream.
- Mandatory registration data is limited to the person's name and the organization's name until a
  decision extends it. [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 2 extends it
  with the organization's slug and kind of group (2026-11-21).
- A member added by an administrator is an invitation to a person, never a person; the product tour
  creates nothing invented.

## Open items before acceptance

1. Whether the person and organization screens are one request through a small orchestration in
   `cdk-bff-subscriptions` (one `POST /api/onboarding`) rather than two client calls — a convenience for future clients,
   not a change of ownership.
2. The exact list of profile fields collected after onboarding, and when.

## Next Steps

- Implement the flow in [`flows/onboarding.md`](../flows/onboarding.md) once `svc-organizations` exists;
  the identity mapping and `svc-person` are built (AVL-16, AVL-20, AVL-21, AVL-45), and the web derives
  the step from `GET /v1/people/me` since AVL-25.
- Name the authors and accept.

## References

- [`flows/onboarding.md`](../flows/onboarding.md) — the runtime flow this decision shapes.
- AWS whitepaper — _SaaS Storage Strategies: Finding the right fit_ (pool versus silo onboarding); AWS APN blog — _Tenant onboarding best practices in SaaS with the AWS Well-Architected SaaS Lens_; AWS Prescriptive Guidance — _Tenant onboarding in SaaS architecture for the silo model_ (the Step Functions pattern this record does not adopt).
- Stripe resources — _Freemium pricing explained_; PriceWell — _How to build a SaaS freemium model using Stripe Billing_ (billing integration starts at upgrade).
- Product-led onboarding guidance — Raze, _SaaS sign-up flow UX patterns_; Journey Engine, _B2B SaaS customer onboarding: the product-led way_; PLG News, _The ultimate guide to product-led onboarding_ (minimum fields, progressive profiling).
- [`flows/product-tour.md`](../flows/product-tour.md) — the tour, with its step derived on the web's
  server and only its completion recorded (decision 5, amended 2026-11-23), drafted as target that day.
