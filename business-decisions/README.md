# Business Decisions (BDRs)

This folder holds **Business Decision Records (BDRs)** — the product and business decisions that drive the system. It is established by [`methodology/ADR-012`](../methodology/ADR-012-decision-records-architecture-and-business.md).

BDRs and Architecture Decision Records (ADRs, in [`decisions/`](../decisions/)) are deliberately kept in separate folders but use the **same MADR template**. They are not the same thing:

- **BDR = Business Decision Record** — _why_ we are building something (market, customers, model, business constraints). Lives here.
- **ADR = Architecture Decision Record** — _how_ we realize it technically. Lives in `decisions/`.

## Business is upstream — cross-link direction is ADR → BDR

Architecture serves business goals, so business decisions are upstream. An ADR references the BDR(s) that motivate it ("this exists because of `business-decisions/BDR-007`"); a BDR lists, under **Realized By**, the ADRs that implement it. The chain is navigable in both directions: an engineer/agent goes up from _how_ to _why_; product goes down from _why_ to _how_.

## Conventions

- Use [`_template.md`](_template.md) — the same MADR structure as `decisions/`, with `type: bdr` and `scope: business`.
- **Immutable once accepted.** Supersede with a new BDR; never edit an accepted one (same rule as ADRs — see [`methodology/ADR-004`](../methodology/ADR-004-adrs-immutable.md)).
- One decision per file. Front-loaded, self-contained prose (see [`methodology/ADR-006`](../methodology/ADR-006-writing-conventions.md)).

## Visibility

Only **company-wide-visible** content goes here — everyone with access to this repository can read it. **Do not place sensitive business content here** (per-customer pricing, partner agreements, tenant-specific config). The mechanism for a future restricted tier (a separate access-controlled GitHub repository, with a non-sensitive stub here) is described under _Future Considerations_ in [`methodology/ADR-012`](../methodology/ADR-012-decision-records-architecture-and-business.md) — it is proposed, not built.

## Index

- [BDR-001: Kudos — members recognise each other against their company's values, within a quota the company sets, and a high five counts as one more kudo](BDR-001-kudos-recognition-rules.md) — `proposed` (AI-drafted 2026-09-30 from the author's answers of 2026-09-29); realised by [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md).
- [BDR-002: Three roles — company admin, intranet admin, member — and the billing account as the entity that pays, one per company by default and shared by a holding](BDR-002-roles-and-paying-entity.md) — `proposed` (AI-drafted 2026-10-05 from the author's answers); realised by [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) and [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md).
- [BDR-003: Plans are priced per person; only the free plan caps kudos; integrations and rewards are add-ons](BDR-003-plans-priced-per-person.md) — `proposed` (AI-drafted 2026-11-17 from the author's decisions and a 2026 pricing benchmark; free plan of 3 people and 10 kudos a month since 2026-11-21, one paid plan at €1 per person, custom rewards first); realised by [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md), [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) and [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md).
- [BDR-004: The mobile app is the main place to give kudos — as easy as a like — and Slack and Teams let people give one without leaving the chat](BDR-004-mobile-first-kudos-and-chat-channels.md) — `proposed` (AI-drafted 2026-11-17 from the author's decisions; open items on the optional message and Slack pricing); realised by [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md) and [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md).
- [BDR-005: The MVP's first steps — a simple organization, teams, a guided product tour and member management, on the free plan](BDR-005-mvp-first-steps.md) — `proposed` (AI-drafted 2026-11-20 and revised 2026-11-21 from the author's decisions; no open item blocks it; one question about the paid plan, kudos limits per team, is deferred past the MVP); to be realised by the ADRs drafted in AVL-43 (teams, member statuses and invitations, the tour's quota exemption).
- [BDR-006: Chocala's repositories become public as a portfolio, all rights reserved, in a GitHub organization named after the product](BDR-006-public-repositories-one-organization-per-product.md) — `proposed` (AI-drafted 2026-12-01 from the owner's decisions; open items: AWS accounts dedicated to Chocala, Avila Server's organization, two stray repositories, the project board's visibility); realised by [ADR-021](../decisions/ADR-021-rename-github-organization-to-chocala-cloud.md).
