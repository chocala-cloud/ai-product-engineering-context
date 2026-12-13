---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-12-13
status: needs-review
tags: [data-model, subscriber, legal-entity, subscriptions, billing, target]
related_docs:
  [
    business-decisions/BDR-002-roles-and-paying-entity.md,
    business-decisions/BDR-003-plans-priced-per-person.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    data-models/README.md,
    data-models/subscription.md,
    data-models/billing-account.md,
    data-models/organization.md,
    data-models/person.md,
    glossary/subscriptions.md,
  ]
---

# Data Model: Subscriber

> `status` is `needs-review`, and this model is **target**: AI-drafted on 2026-12-11 from
> [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md) decision 8 and
> [BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md) decisions 5 to 7, as revised that
> day from the author's decisions; no code exists. Awaiting a named human's curation (ADR-015). When this
> model and the ADR disagree, the ADR decides.

## Business Definition

A subscriber is who holds subscriptions and, once it pays, who is charged. It is abstract, with two
kinds. An **individual** is a person acting for themself: every person has one, and the organizations
they create belong to it. A **legal entity** is a company or any other legal person, acting through its
legal representative and the people they assign. Every organization belongs to exactly one subscriber,
and a subscriber holds one subscription per organization, so a legal entity paying for three
organizations has three subscriptions and one billing account. Vocabulary:
[`glossary/subscriptions.md`](../glossary/subscriptions.md).

## Key Fields

| Field                         | Business Meaning                                            | Constraints                                                                      |
| ----------------------------- | ----------------------------------------------------------- | -------------------------------------------------------------------------------- |
| `subscriberId`                | The subscriber's identity                                   | Required; an individual's is its person's `personId`; a legal entity's is a ULID |
| `kind`                        | `individual` or `legal_entity`                              | Required; never changes                                                          |
| `status`                      | Whether the subscriber may hold subscriptions               | Required; only `active` is defined                                               |
| `createdAt`                   | When it was created                                         | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                       |
| Legal name, tax id, address   | A legal entity's legal data: registered address and country | Legal entity only; an individual's personal data stays in the person             |
| `legalRepresentativePersonId` | The person who acts for the legal entity                    | Legal entity only; a person may represent several legal entities                 |

## State Lifecycle

1. **active** — an individual is created by the subscriptions module from the first `organization.created`
   of its person, in the same transaction as that organization's free subscription. A legal entity is
   created in the first payment's workflow, so it always pays.

Closing a subscriber, and what happens to its organizations, is not decided.

## Business Rules

- A person has exactly one individual subscriber and may represent any number of legal entities.
- An individual's id is its person's id, so creating it from an event needs no lookup and never
  duplicates it.
- Only an individual holds the free plan, for at most `maxFreeOrganizations` of its organizations (1
  today); the organizations module counts each subscriber's free organizations, and only free ones count:
  one that goes paid gives its place back (since 2026-12-12)
  ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 4).
- An organization belongs to exactly one subscriber; moving it to another (a legal entity paying for it)
  moves its count too.
- A subscriber's billing account is created at its first payment and pays for all of its organizations.

## Relationships

| Related Entity  | Relationship              | Business Meaning                                                                      |
| --------------- | ------------------------- | ------------------------------------------------------------------------------------- |
| Person          | is (individual)           | The person an individual stands for; same id                                          |
| Person          | is represented by (legal) | The legal representative of a legal entity                                            |
| Organization    | owns many                 | Every organization names its `subscriberId`                                           |
| Subscription    | holds many                | One per organization ([`data-models/subscription.md`](subscription.md))               |
| Billing account | has at most one           | Created at the first payment ([`data-models/billing-account.md`](billing-account.md)) |

## Where It Lives

Owned by the subscriptions module of `cdk-modulith-core` (not built yet; it ships right after AVL-30), in
the DynamoDB tables `subscribers` (partition key `subscriberId`) and `legalEntities` (partition key
`legalEntityId`, the legal entity's `subscriberId`, with an index by legal representative), written
together in one transaction, following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md).
