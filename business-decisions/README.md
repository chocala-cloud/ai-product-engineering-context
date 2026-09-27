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

_No BDRs yet. Start from [`_template.md`](_template.md)._
