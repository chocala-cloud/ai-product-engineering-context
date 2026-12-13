---
type: bdr
scope: business
section_path: business-decisions
last_updated: 2026-12-13
status: proposed
tags:
  [
    roles,
    company-admin,
    intranet-admin,
    member,
    billing,
    paying-entity,
    holding,
    organizations,
    subscriptions,
  ]
related_docs:
  [
    business-decisions/README.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-009-authorization-with-cedar-policies.md,
    glossary/organizations.md,
    glossary/subscriptions.md,
    data-models/member.md,
    data-models/organization.md,
    data-models/billing-account.md,
    data-models/subscription.md,
  ]
---

# BDR-002: Three roles — company admin, intranet admin, member — and the billing account as the entity that pays, one per company by default and shared by a holding

**Status:** Proposed
**Date:** 2026-10-05 (revised 2026-12-11)
**Supersedes:** —

> AI-drafted on 2026-10-05 from the author's answers of that day. A named human must own this record —
> verify every rule below — before it is accepted (ADR-015). No code exists.
>
> **Revised on 2026-12-11 for AVL-30 and AVL-46** (still `proposed`), from the agreements of 2026-12-09
> in the AVL-30 plan and the author's decisions of 2026-12-11:
>
> - **The paying party is the subscriber**, abstract, with two kinds: an _individual_ (a person paying for
>   themself) and a _legal entity_ (a company or any legal person, with its legal representative). An
>   organization belongs to exactly one subscriber (decisions 5 to 7; [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md) decision 8).
> - **A legal entity is modelled** (decision 7), so Alternative B is no longer rejected: its own record
>   holds what an individual does not have, and its legal representative is a person.
> - **Creating an organization is always free and personal**: it belongs to its creator's individual
>   subscriber, and only that subscriber's first organization is free. A legal entity appears at the first
>   payment (decision 5).
>
> AI-drafted from the agreements and the author's decisions; verify before relying on it (ADR-015).
>
> **Revised on 2026-12-13 by AVL-80** with the author's decisions of 2026-12-12: **only free
> organizations count** toward an individual's free one, so paying for it gives the place back
> (decision 5), and the roles' machine names are **upper case**, `ORG_ADMIN`, `MEMBER_ADMIN` and
> `ORG_MEMBER` (decision 1; open item 1).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).

## Context

The person who signs a company up is often not the company itself: someone in human resources creates
the account and runs the intranet, while the company — a legal entity, represented by its owner or
management — is who pays. The product has to let the first operate the platform without being the
second, and let a company hand the commercial side (plan, payment) to the right people. Until now the
model had a single `owner` membership and an open role vocabulary
([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)), and one billing account per
organization ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)) with no answer for a
holding that pays for its companies.

## Decision

1. **Three roles per organization**, from most to least privileged:

   | Role               | May                                                                                                                            |
   | ------------------ | ------------------------------------------------------------------------------------------------------------------------------ |
   | **Company admin**  | Everything an intranet admin may, plus the plan, payment and billing data, members' roles, and appointing other company admins |
   | **Intranet admin** | Run the product inside the company: invite members, manage the kudos values and settings, moderate comments                    |
   | **Member**         | Use the product                                                                                                                |

   **A company admin includes the intranet admin**: one role per membership is enough, and a company admin
   never needs a second role to run the intranet.

2. **Whoever creates the organization becomes its company admin.** That person may invite people with a
   specific role — member, intranet admin or another company admin — or change a member's role later.
3. **An organization always has at least one company admin.** The last one cannot be removed or demoted.
4. **One site.** Every role uses the same application; it shows more according to the role, and the
   backend authorises every request by role (Cedar). The platform's own back-office for Avila Labs staff
   stays separate (ADR-012).
5. **The entity that pays is the subscriber** (revised 2026-12-11; until then it was the billing
   account). A subscriber is an _individual_ — a person, for the organizations they create — or a _legal
   entity_. Creating an organization is always free and personal: it belongs to its creator's individual
   subscriber, which holds at most the free plan's number of free organizations (one today); since
   2026-12-12 only free ones count, so a free organization that starts paying gives its place back.
   "Personally or as a legal entity"
   is asked at the first payment, so paying for an organization may move it to a new legal entity, and a
   new paid organization is created with its subscriber chosen first. A billing account is the
   subscriber's account with the payment engine, created at its first payment.
6. **One billing account per subscriber; it pays for all of that subscriber's organizations.**
   Subscriptions stay **one per organization**, each with its own plan; a legal entity paying for three
   organizations has three subscriptions and one billing account (consolidated billing). _Revised on
   2026-12-11:_ this replaces "one billing account per company, and a holding's may pay for its
   companies"; a holding is one more organization of its subscriber.
7. **A legal entity has a legal representative** (revised 2026-12-11; until then the representative was
   not modelled). The representative is a person, and they and the people they assign may create
   organizations on the legal entity's account and pay for them. A person may represent several legal
   entities, and holds one individual subscriber besides.
8. **The billing account records who accepted the terms, and when**: the `personId` of the org admin
   who completed the checkout and the moment, as the proof of acceptance on behalf of the paying entity.

## Alternatives Considered

### Alternative A: One subscription for the whole holding

- **Description:** The holding holds the only subscription; its companies inherit the plan.
- **Pros:** One plan and one invoice for the group.
- **Cons:** Companies cannot be on different plans; the rule "every organization has exactly one current
  subscription" (ADR-014) breaks for children.
- **Rejected because:** The author chose a subscription per company with consolidated billing.

### Alternative B: A separate legal-entity record

- **Description:** A new entity holding legal name, tax id, address and legal representative, next to
  the organization and the billing account.
- **Pros:** Explicit modelling of who contracts.
- **Cons:** Duplicates what the payment engine already collects; a third concept to keep in sync.
- **Rejected because (2026-10-05):** The billing account already is the paying entity; a separate record
  waits until a contract or a legal representative needs it.
- **Revisited on 2026-12-11:** adopted. A legal entity needs a representative and data an individual does
  not have, so it has its own record ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md) decision 8); the payment engine still collects what it needs
  for its invoices.

### Alternative C: Independent admin roles (company admin does not include intranet admin)

- **Description:** Two roles that must both be granted to run everything.
- **Pros:** Strict separation of duties.
- **Cons:** The founder of a new organization could not manage values or invite without granting
  themself a second role.
- **Rejected because:** The author chose inclusion.

## Consequences

### Positive

- The person who signs up can run the product without being the payer, and can hand the commercial side
  to the right people.
- A holding can pay for its companies while each keeps its own plan.
- Every organization always has someone who can manage it.

### Negative

- The proof of acceptance names the person who completed the checkout; for a legal entity it is its
  representative or someone they assigned.
- Consolidated billing needs the payment engine to hold several subscriptions under one customer.

### Constraints Introduced

- A member has exactly one role: `ORG_ADMIN`, `MEMBER_ADMIN` or `ORG_MEMBER`.
- Every permission of `MEMBER_ADMIN` is also granted to `ORG_ADMIN`.
- The creator of an organization receives `ORG_ADMIN`.
- No write may leave an organization without an `ORG_ADMIN`.
- Only an `ORG_ADMIN` changes roles, the plan or billing; only an `ORG_ADMIN` or a
  `MEMBER_ADMIN` invites and administers the kudos context.
- The billing account records the `personId` that accepted the terms and when.
- Every organization has its own subscription and belongs to exactly one subscriber, an individual or a
  legal entity; a subscriber's billing account pays for all of its organizations.
- Creating an organization is free and personal; an individual subscriber holds at most the free plan's
  number of free organizations, only free ones count, and a legal entity exists only once it pays.

## Open items before acceptance

1. ~~The machine names of the roles~~ — decided on 2026-10-05: `ORG_ADMIN` (company admin),
   `member_admin` (intranet admin), `member`; upper case since 2026-12-12: `ORG_ADMIN`, `MEMBER_ADMIN`,
   `ORG_MEMBER`.
2. ~~A record of who accepted the terms~~ — decided on 2026-10-05 (decision 8).
3. Who moves an organization to another subscriber (a legal entity paying for it), and whether it can
   leave it.
4. ~~The legal representative~~ — decided on 2026-12-11: a legal entity has one, a person (decision 7).
   Still open: how the representative assigns other people, and what those people may do.

## Realized By (Architecture Decisions)

- [`decisions/ADR-012-organizations-resolved-by-authorizers.md`](../decisions/ADR-012-organizations-resolved-by-authorizers.md) —
  the role vocabulary and the "at least one company admin" invariant.
- [`decisions/ADR-014-subscriptions-and-billing-boundary.md`](../decisions/ADR-014-subscriptions-and-billing-boundary.md) —
  a billing account paying for several organizations.

## References

- [BDR-001](BDR-001-kudos-recognition-rules.md) — the kudos context, administered by the intranet admin.
- [`glossary/organizations.md`](../glossary/organizations.md), [`glossary/subscriptions.md`](../glossary/subscriptions.md).
