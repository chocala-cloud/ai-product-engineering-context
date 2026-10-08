---
type: bdr
scope: business
section_path: business-decisions
last_updated: 2026-10-05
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
    data-models/membership.md,
    data-models/organization.md,
    data-models/billing-account.md,
    data-models/subscription.md,
  ]
---

# BDR-002: Three roles — company admin, intranet admin, member — and the billing account as the entity that pays, one per company by default and shared by a holding

**Status:** Proposed
**Date:** 2026-10-05
**Supersedes:** —

> AI-drafted on 2026-10-05 from the author's answers of that day. A named human must own this record —
> verify every rule below — before it is accepted (ADR-015). No code exists.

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
5. **The entity that pays is the billing account.** It stands for the paying legal entity; its legal and
   tax data are collected by the payment engine at checkout, as already decided. A billing account is
   created when an organization first moves to a paid plan, by a company admin.
6. **One billing account per company by default; a holding's account may pay for its companies.**
   Subscriptions stay **one per company**, each with its own plan; when a holding pays for several, their
   subscriptions are all charged to the holding's billing account (consolidated billing).
7. **The legal representative is not modelled yet.** Whoever completes the checkout acts for the paying
   entity.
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
- **Rejected because:** The billing account already is the paying entity; a separate record waits until a
  contract or a legal representative needs it.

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

- The proof of acceptance names the person who completed the checkout, not a legal representative, until
  one is modelled.
- Consolidated billing needs the payment engine to hold several subscriptions under one customer.

### Constraints Introduced

- A membership has exactly one role: `org_admin`, `member_admin` or `member`.
- Every permission of `member_admin` is also granted to `org_admin`.
- The creator of an organization receives `org_admin`.
- No write may leave an organization without an `org_admin`.
- Only an `org_admin` changes roles, the plan or billing; only an `org_admin` or an
  `member_admin` invites and administers the kudos context.
- The billing account records the `personId` that accepted the terms and when.
- Every organization has its own subscription; a billing account may pay for several organizations, the
  one that opened it or the companies of the holding that opened it.

## Open items before acceptance

1. ~~The machine names of the roles~~ — decided on 2026-10-05: `org_admin` (company admin),
   `member_admin` (intranet admin), `member`.
2. ~~A record of who accepted the terms~~ — decided on 2026-10-05 (decision 8).
3. Who attaches a company to its holding's billing account, and whether a company can leave it.
4. The legal representative: whether, when and where it is ever modelled.

## Realized By (Architecture Decisions)

- [`decisions/ADR-012-organizations-resolved-by-authorizers.md`](../decisions/ADR-012-organizations-resolved-by-authorizers.md) —
  the role vocabulary and the "at least one company admin" invariant.
- [`decisions/ADR-014-subscriptions-and-billing-boundary.md`](../decisions/ADR-014-subscriptions-and-billing-boundary.md) —
  a billing account paying for several organizations.

## References

- [BDR-001](BDR-001-kudos-recognition-rules.md) — the kudos context, administered by the intranet admin.
- [`glossary/organizations.md`](../glossary/organizations.md), [`glossary/subscriptions.md`](../glossary/subscriptions.md).
