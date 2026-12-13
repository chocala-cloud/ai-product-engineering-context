---
type: bdr
scope: business
section_path: business-decisions
last_updated: 2026-12-13
status: proposed
tags:
  [
    pricing,
    plans,
    freemium,
    seats,
    add-ons,
    integrations,
    rewards,
    kudos,
    quota,
  ]
related_docs:
  [
    business-decisions/README.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    business-decisions/BDR-002-roles-and-paying-entity.md,
    business-decisions/BDR-004-mobile-first-kudos-and-chat-channels.md,
    business-decisions/BDR-005-mvp-first-steps.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
  ]
---

# BDR-003: Plans are priced per person; only the free plan caps kudos; integrations and rewards are add-ons

**Status:** Proposed
**Date:** 2026-11-17 (revised 2026-11-20, 2026-11-21 and 2026-12-11)
**Supersedes:** —

> AI-drafted on 2026-11-17 from the author's decisions of that day and a search of 2026 recognition
> pricing. Decisions 1–3 were taken by the author. **Revised the same day** (still `proposed`): the author
> fixed the free plan's numbers (decision 1) and the launch price (decision 4), and chose custom rewards as
> the starting point (decision 5). The rewards mechanics are still a direction. Market prices come from
> aggregators and vendor blogs; verify before relying on them.
>
> **Revised on 2026-11-20** (still `proposed`) by [BDR-005](BDR-005-mvp-first-steps.md): in the MVP
> every organization is on the free plan, with no trial. Revised on 2026-11-21: after the MVP the entry
> plan gives a number of people and kudos chosen to let a group try the product while giving it a reason
> to pay; a paying organization sets the kudos per member or per team, and the price grows with its
> members. The free plan allows at most five values, for the whole organization and editable; values per
> team, and more than five, are capabilities of the paid plan (BDR-005 decision 9).
>
> **Revised again on 2026-11-21** with the author's numbers (BDR-005 decision 8): the free plan, which is
> the entry plan, allows **3 people and 10 kudos per member a month**, down from 5 and 20, and kudos not
> given in a month are lost (decision 1 and the table in decision 4). The free plan does not expire, for
> now. Kudos limits per team on the paid plan are decided after the MVP (BDR-005 open item 1).
>
> **Revised on 2026-12-11** with the agreements of 2026-12-09 recorded in the AVL-30 plan: **only a
> subscriber's first organization is on the free plan**; every other is paid, per person, with no cap
> (decision 1). The free plan belongs only to an individual subscriber
> ([BDR-002](BDR-002-roles-and-paying-entity.md) decision 5). The author confirmed the same day that the
> free plan has **5 people**, the creator included; the 10 kudos a month stay (decision 1).

## Context

The platform is product-led: a company finds it, tries it free with a few colleagues and upgrades if it
earns it ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)). Kudos are already limited
by a quota each organization configures
([BDR-001](BDR-001-kudos-recognition-rules.md) rule 5). What was open was what a plan sells. The catalogue
and its limits are ADR-014's open item 4.

**How the market prices recognition (2026).** Recognition and engagement products price **per person and
month**. None found uses the number of recognitions as the price lever; how much people recognise each
other is the customer's policy.

| Segment                                   | Examples                                                                                                                                                                | Price per person and month        |
| ----------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------- |
| Recognition inside Slack or Teams         | Matter (free, $1, $3), HeyTaco ($3, $5), Disco ($3), Bonusly ($3, or $5 with AI; free for very small teams)                                                             | **$1–3**, with $5 at the top tier |
| Recognition with rewards                  | Applauz ($3.75–6.50), Nectar ($5–6), Guusto ($4–6 per sender, or a flat $125–150 a month), Assembly ($2–5 plus rewards), Motivosity (quote, $3,000 a year minimum)      | **$3–6**                          |
| Engagement and performance suites         | Lattice (from $4, $4,000 a year minimum), 15Five ($4 / $10–11 / $16), Culture Amp (about $5–9), Leapsome ($3–8)                                                         | **$4–16**                         |
| Spanish HR suites (the local competition) | Factorial (from €5.5), Sesame (€4.75–8, 15-person minimum), Kenjo (€5.40–6, €10 Growth), Nailted (annual licence per employee, quoted; recognition is one module of 16) | **€5–10** for most of HR          |

Two consequences for this product:

- **$5 is the top of the range for recognition alone.** Lightweight tools cluster at $1–3; $5–6 is paid
  when rewards, analytics and integrations are bundled.
- **In Spain a whole HR suite costs about €5–6 per person,** so a recognition product priced the same
  would look expensive.

**Rewards in the market.** Bonusly, Assembly and others let received points be redeemed:

- **The two balances.** A monthly _giving_ allowance, set by the company, is separate from the
  _redeemable_ balance a person accumulates.
- **What can be redeemed:** gift cards at face value through a points-to-money rate, donations, and
  **custom rewards** the company defines (a day off, merchandise).
- **Who pays: the customer.** It pays the face value of what is redeemed ("you only pay for the points
  your users have redeemed"). Payout providers such as Tremendous sell gift cards at face value from a
  prepaid balance.
- **Tax in Spain.** A gift card given as a reward is **income in kind** (article 42 of the IRPF law), and
  the employer makes the withholding payment.

## Decision

1. **A free plan caps people and kudos: up to 5 people and 10 kudos a month** (decided 2026-11-17 at 5
   people and 20 kudos; lowered on 2026-11-21 to 3 and 10, [BDR-005](BDR-005-mvp-first-steps.md)
   decision 8; people set back to 5 by the author on 2026-12-11). It is
   the **only plan whose kudos are capped**. The cap is per member, like the quota it bounds: the
   organization's own quota ([BDR-001](BDR-001-kudos-recognition-rules.md) rule 5) can be set only up to
   10 a month, which is also the default every organization starts with. Kudos not given in a month are
   lost. The 5 people include the person who created the organization. The free plan does not expire,
   for now (decided 2026-11-21). _Since 2026-12-09_ a subscriber has **one free organization**, its
   first; any other is on the paid plan. _Since 2026-12-12_ only free organizations count: a free one that
   starts paying gives its place back, and raising the number of free organizations is a change of the
   plan catalogue only.
2. **Paid plans are priced per person and month.** They are limited by **number of people**, never by
   kudos, so the organization's quota is entirely its own policy.
3. **Add-ons are sold on top of a plan:** integrations, first **Slack and Teams**, through which kudos
   can be given without leaving the chat ([BDR-004](BDR-004-mobile-first-kudos-and-chat-channels.md)).
   Rewards (decision 5) will be one too.
4. **One paid plan at launch: €1 (or $1) per person and month** (decided 2026-11-17). It includes
   everything the product does at that point, with no kudos cap. Tiers and add-ons come when there are
   features to sell as add-ons (decision 3), not before:

   | Plan    | Price per person and month | Includes                                                 |
   | ------- | -------------------------- | -------------------------------------------------------- |
   | Free    | 0                          | Up to 5 people, 10 kudos per member a month              |
   | Paid    | €1 / $1                    | Everything available, kudos set by the organization only |
   | Add-ons | later                      | Slack and Teams, then rewards with gift cards            |

   **The paid plan is billed per active member** (decided 2026-11-17), monthly in arrears: the
   organization pays for the members who used the product in the month, has no cap on members, and is
   never blocked from inviting. The free plan keeps its hard cap of 3 members, active or not, because it
   is the funnel's guardrail.

   The earlier proposal of two tiers (about €1.5–2.5 and €3–4) is the reference for when add-ons and
   analytics exist. Levers kept open: a flat price for small teams, an annual minimum, and charging only
   people who give recognition.

5. **Rewards** (direction, its own BDR when decided):
   - **What can be redeemed.** Kudos received can be redeemed for rewards. **The organization decides**
     which rewards exist, their price in points and, for money rewards, the points-to-money rate.
   - **What the platform decides:** the mechanics and the guardrails (approvals, minimums, protection
     against two people farming points from each other, expiry).
   - **Who pays: the customer** funds the reward value.
   - **Start with custom rewards only** (decided 2026-11-17): rewards the organization defines and
     delivers itself (a day off, merchandise). They involve no money, no regulation and no tax handling.
     Gift cards come later as a paid add-on, with a redemption report for payroll.

## Alternatives Considered

### Alternative A: Price by the number of kudos

- **Description:** Plans sell more kudos per person.
- **Pros:** It ties price to usage.
- **Cons:** It taxes exactly the behaviour the product sells, and no competitor does it.
- **Rejected because:** Recognition volume is the customer's policy
  ([BDR-001](BDR-001-kudos-recognition-rules.md)). The only kudos cap is the free plan's guardrail.

### Alternative B: Everything included, no add-ons

- **Description:** One price per tier with every integration included.
- **Pros:** Simple to explain.
- **Cons:** It raises the base price toward the $5–6 range, which is expensive against Spanish HR suites.
- **Rejected because:** Add-ons keep the base price low and charge for what only some customers use.

### Alternative C: Rewards with gift cards from the start

- **Description:** Launch with a gift-card catalogue funded by customers.
- **Pros:** It is the strongest differentiator in the market.
- **Cons:**
  - holding or advancing customers' money (payments regulation, credit risk);
  - tax reporting;
  - a payout provider integration, before validating interest.
- **Rejected for now:** Custom rewards validate interest first.

## Consequences

### Positive

- The price sits where the market expects recognition alone.
- Paid plans never limit recognition.
- The free plan's cap protects the funnel against abuse.

### Negative

- €1 sits at the bottom of the market's range, so revenue per customer is low until add-ons exist.
- The card network's fixed fee per charge weighs on small monthly invoices: a five-person team pays €5.
  Annual billing or a minimum invoice are the levers if it matters
  ([Stripe pricing](https://stripe.com/pricing)).
- The cheapest Slack-native competitors include Slack in their price. Here it is an add-on
  ([BDR-004](BDR-004-mobile-first-kudos-and-chat-channels.md) open items).

### Constraints Introduced

- A plan's limits are **people** and, only on the free plan, **kudos**. Any other limit needs a new BDR.
- A subscriber has at most one organization on the free plan, its first; only an individual subscriber
  holds the free plan.
- **The organization's kudos quota can never exceed its plan's kudos cap.**
- **Plan limits are entitlements of the subscription,** owned by the subscription's catalogue
  ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)). Other modules learn them
  through events, never by reading the catalogue.

## Open items

1. **What counts as an active member.** Billing per active member is decided (decision 4); the
   definition is not. The proposal: a member who signed in or acted (gave a kudo, reacted, commented)
   at least once in the calendar month; receiving a kudo alone does not count. Also open: a minimum
   monthly invoice against the card fee on small teams, and showing administrators the month's active
   count as it grows.
2. **What the free plan's sixth person sees.** An invitation that would exceed 5 people cannot be accepted
   ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md), decision 6). Whether the screen
   offers the upgrade at that point is a product decision.
3. ~~The free plan's people: 3 or 5~~ — decided on 2026-12-11: **5**, the creator included
   (decision 1; [BDR-005](BDR-005-mvp-first-steps.md) decision 8).

## Realized By (Architecture Decisions)

- [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md) — the catalogue and the
  entitlements resolved into the subscription row (decision 6).
- [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) — `kudosSettings` keeps the free plan's
  cap.
- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) and
  [`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md) — how
  plan limits reach other modules (worked cases).

## References

- Slack and Teams recognition — [Matter: Slack apps for recognition 2026](https://matterapp.com/blog/slack-apps-for-employee-recognition); [Matter: recognition for Slack and Teams](https://matterapp.com/blog/best-employee-recognition-software-slack-teams); [HeyTaco (Capterra)](https://www.capterra.com/p/235373/HeyTaco); [HeyTaco vs Achievers](https://heytaco.com/alternatives/achievers).
- Recognition with rewards — [Bonusly pricing](https://bonusly.com/pricing); [Bonusly pricing 2026 (noon.ai)](https://www.noon.ai/blog/articles/448-bonusly-pricing-2026); [Applauz pricing](https://applauz.me/pricing); [Guusto pricing (Capterra)](https://www.capterra.com/p/186209/Guusto/pricing/); [Motivosity vs Guusto](https://matterapp.com/blog/motivosity-vs-guusto); [Kudos: 12 best platforms 2026](https://www.kudos.com/blog/best-employee-recognition-platforms); [Assembly rewards budget calculator](https://joinassembly.com/rewards-budget-calculator).
- Suites — [Lattice (G2)](https://www.g2.com/products/lattice-lattice/pricing); [Engagement pricing benchmarks 2026 (costbench)](https://costbench.com/stats/employee-engagement-pricing-2026/); [Engagement software pricing 2026 (happily.ai)](https://happily.ai/blog/employee-engagement-software-pricing-2026/).
- Spain — [Nailted pricing](https://nailted.com/pricing); [Nailted pricing history (PricingSaaS)](https://pricingsaas.com/companies/nailted); [Factorial: HR software](https://factorial.es/blog/?p=200548); [Factorial: Kenjo alternatives](https://factorial.es/blog/alternativas-kenjo/); [Sesame HR pricing (toolradar)](https://toolradar.com/tools/sesame-hr/pricing); [HR software for SMEs 2026 (Hackceleration)](https://hackceleration.com/es/labs/mejor/software-rrhh-pymes).
- Rewards — [Bonusly: how points work](https://help.bonus.ly/en/articles/357124-how-do-bonusly-points-work); [Bonusly: redeeming a reward](https://help.bonus.ly/en/articles/357138-redeeming-for-a-reward); [Tremendous pricing](https://tremendous.com/pricing); [Gift cards as a company reward (Asest)](https://asest.es/story/tarjeta-de-regalo-empresarial/); [Income in kind (Billeo)](https://www.billeo.es/blog/retribucion-en-especie).
