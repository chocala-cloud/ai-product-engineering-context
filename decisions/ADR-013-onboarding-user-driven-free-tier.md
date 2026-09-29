---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-09-29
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
  ]
---

# ADR-013: Onboarding is user-driven and synchronous — a person exists only when the human provides their data, the free tier is the absence of a paid subscription, and nothing is provisioned ahead of the user

**Status:** Proposed
**Date:** 2026-09-29
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-29 from the author's decisions of 2026-09-28/29 and a short review of the industry
> guidance cited under _References_. A named human must own this record — verify every claim and fill
> **Authors** — before it is accepted (ADR-015).

## Overview

A company reaches the platform through one of its employees: that person registers, gives their name and
the company's name in one screen, uses the product on the free tier with one or two colleagues, and — if
the product earns it — upgrades. Every step of that funnel is a **request the user makes**, handled
synchronously by the service that owns the data it creates: identity at registration, person and
organization on the first screen, memberships through invitations, a paid subscription at upgrade. **No
provisioning workflow runs ahead of the user**, no record is created "just in case", and no wizard
state is stored: what the user still has to do is **derived from the data** (is there a person? a
membership? a paid plan?) and is therefore resumable at any time. Creation events are still emitted at
each step, as the seam for automation that may come later.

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
   an identity (`svc-identity`, [ADR-012](ADR-012-organizations-resolved-by-authorizers.md)); the first
   screen after registration creates the person (`POST /v1/me`, `svc-person`) and the organization with
   its owner membership (`POST /v1/organizations`, `svc-organizations`); invitations create memberships on
   acceptance. Each write is one request with a visible result the user can retry; nothing runs in the
   background on their behalf.
2. **A person exists only once the human provides their mandatory data.** Registration returns an
   identity without a person; the person is created by `POST /v1/me`. There is no `incomplete` person: if
   the record exists, the mandatory data was given. **What is mandatory is minimal**: the person's name
   and the company's name, in one screen; everything else (phone, role, size, tax data) is collected
   later, where it is needed — tax and billing details by the payment provider at upgrade.
3. **The free tier is the absence of a paid subscription.** No `subscriptions` row and no billing object
   is created for a new organization; the plan is `free` when no active paid subscription exists, and its
   limits are configuration of `svc-subscriptions`. `organization.createdAt` is the start of the free
   period. A subscription row and a billing account appear only at upgrade, created from the payment
   provider's webhook ([ADR-014](ADR-014-subscriptions-and-billing-boundary.md)).
4. **Automate only what has one correct answer.** When an organization is created its creator is its
   `owner`; an organization starts on the free tier; defaults are defaults. Ask only what only the user
   knows: their name, the company's name, whom to invite, which plan.
5. **The next onboarding step is derived, never stored.** The web derives it from two reads —
   `GET /api/auth/session` (`bff-web`: `identityId`, `personId` or null) and `GET /api/v1/me/memberships`
   (`svc-organizations`) — and from whether the login's `returnTo` carries an invitation token:

   | `personId` | memberships | invitation token in `returnTo` | Next step                                                    |
   | ---------- | ----------- | ------------------------------ | ------------------------------------------------------------ |
   | null       | —           | —                              | person screen (name + company; two requests from one screen) |
   | set        | 0           | yes                            | accept the invitation, then enter that organization          |
   | set        | 0           | no                             | organization screen                                          |
   | set        | 1           | —                              | enter the organization                                       |
   | set        | > 1         | —                              | organization selector                                        |

   No flag in `persons`, `identities` or the session records "where the user is"; the same rule serves any
   future client. Purely UI preferences (a dismissed tour) may live client-side.

6. **Invitations travel by link, not by lookup.** The invitation link `app.<zone>/invite/<token>` goes
   through login as `returnTo`; the invitee registers, creates their person if needed, and accepts. The
   platform does not pre-create a person for the invitee and does not search invitations by email in v1.
7. **Creation events are emitted at every step** — `person.created`, `organization.created`,
   `membership.created`, `subscription.changed` — even where nothing consumes them yet. They are the seam
   for later automation (sample data, analytics, CRM sync) that must not require changing the synchronous
   flow. The event bus is platform infrastructure ([`patterns/cross-repo-infrastructure-contracts.md`](../patterns/cross-repo-infrastructure-contracts.md)).
8. **Asynchrony is reserved for what is asynchronous by nature:** the `person.created` link in
   `svc-identity`, e-mail delivery of invitations, and the payment provider's webhooks.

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
  workflow.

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
- **Rejected because:** Free is the default state, not a product to provision.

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

- No provisioning workflow, queue or scheduled job creates persons, organizations, memberships,
  subscriptions or billing accounts on a user's behalf; each is created by a user request, by its owner.
- A person is created only through `POST /v1/me` with the mandatory data; no `incomplete` state exists.
- No `subscriptions` row and no billing account exist for an organization on the free tier; "free" is
  computed, never stored.
- The next onboarding step is derived from data by the rule in decision 5; no onboarding flag is stored
  server-side.
- Every service emits a creation event for its entities on the platform bus, whether or not a consumer
  exists.
- Mandatory registration data is limited to the person's name and the organization's name until a
  decision extends it.

## Open items before acceptance

1. Whether the person and organization screens are one request through a small orchestration in
   `bff-web` (one `POST /api/onboarding`) rather than two client calls — a convenience for future clients,
   not a change of ownership.
2. The exact list of profile fields collected after onboarding, and when.

## Next Steps

- Implement the flow in [`flows/onboarding.md`](../flows/onboarding.md) once `svc-identity`,
  `svc-person` and `svc-organizations` exist.
- Name the authors and accept.

## References

- [`flows/onboarding.md`](../flows/onboarding.md) — the runtime flow this decision shapes.
- AWS whitepaper — _SaaS Storage Strategies: Finding the right fit_ (pool versus silo onboarding); AWS APN blog — _Tenant onboarding best practices in SaaS with the AWS Well-Architected SaaS Lens_; AWS Prescriptive Guidance — _Tenant onboarding in SaaS architecture for the silo model_ (the Step Functions pattern this record does not adopt).
- Stripe resources — _Freemium pricing explained_; PriceWell — _How to build a SaaS freemium model using Stripe Billing_ (billing integration starts at upgrade).
- Product-led onboarding guidance — Raze, _SaaS sign-up flow UX patterns_; Journey Engine, _B2B SaaS customer onboarding: the product-led way_; PLG News, _The ultimate guide to product-led onboarding_ (minimum fields, progressive profiling).
