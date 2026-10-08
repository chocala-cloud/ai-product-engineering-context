---
type: reference
scope: system-wide
section_path: arc42/§12-glossary
last_updated: 2026-10-05
status: needs-review
tags: [glossary, ubiquitous-language, subscriptions, bounded-context]
related_docs:
  [
    business-decisions/BDR-002-roles-and-paying-entity.md,
    glossary/README.md,
    glossary/shared-kernel.md,
    glossary/organizations.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    data-models/subscription.md,
    data-models/billing-account.md,
    methodology/ADR-005-glossary-ubiquitous-language.md,
    methodology/ADR-021-bounded-contexts-vs-repositories.md,
    repos/web-subscriptions/CONTEXT.md,
  ]
---

# Glossary — subscriptions

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24; awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.

The Ubiquitous Language of the **subscriptions** bounded context (arc42 §12) — the domain the avila-labs
platform exists for: a customer subscribes to a service and manages that subscription in the
authenticated web area. These definitions are authoritative _within this context_; the same word may mean
something different in another context — if so, record the collision in the [Context Map](README.md).

**Every entry below is a candidate.** On 2026-09-24 the only domain vocabulary in code is the shared
type package `${AVILA_REPOS_ROOT}/web-subscriptions/packages/types/src/subscription.ts` and its
siblings, which no application consumes yet, plus the placeholder copy of the public landing page. No
domain owner has defined these terms (ADR-005, ADR-015); the table records what the code says, not what
the business means.

## Business overview

The platform offers a service **by subscription** to companies: a public landing site presents the
offering and its plans and sends a visitor to sign up; once authenticated, a member of an organization
manages the organization's subscription in the subscriptions app. The **subscriber is the organization**,
not the person (decided 2026-09-29); every organization holds exactly one current subscription — `free`
from its creation, a paid product after an upgrade — and that subscription's `status` is the customer's
state ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)). What is sold, how plans differ and how billing works are **not recorded anywhere
yet** — the code holds shapes, not meaning. Ask the domain owner before inferring them. Who the customer
is — an _organization_ — is defined in [`glossary/organizations.md`](organizations.md).

## Terms (owned by this context)

| Term              | Definition                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| _Subscription_    | _Candidate._ The agreement between a user and the service, identified by an `id` and carrying a lifecycle `status` (see Enumerations). Source: `${AVILA_REPOS_ROOT}/web-subscriptions/packages/types/src/subscription.ts`.                                                                                                                                                                                                                                                              |
| _Plan_            | _Candidate._ Appears only in the landing copy ("plans and benefits") and the repository README; no type or rule exists. Presumably the offering a subscription is taken on — to be defined with the domain owner.                                                                                                                                                                                                                                                                       |
| _Subscriber_      | **Decided 2026-09-29:** the organization that holds a subscription — never a person. The earlier candidate ("the authenticated user who holds a subscription") is retired; the person acting for the subscriber is a _member_ ([`glossary/organizations.md`](organizations.md)).                                                                                                                                                                                                        |
| _User_            | _Candidate._ An identity with `id`, `email` and optional `name`. Source: `${AVILA_REPOS_ROOT}/web-subscriptions/packages/types/src/user.ts`. Authentication is delegated to Amazon Cognito; whether "user" equals "Cognito user" is not decided.                                                                                                                                                                                                                                        |
| _Tenant_          | **Retired (2026-09-28).** The type in `${AVILA_REPOS_ROOT}/web-subscriptions/packages/types/src/tenant.ts` (`id`, `name`) predates the vocabulary: the customer company is an _Organization_ ([`glossary/organizations.md`](organizations.md), [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)) and the UI's "per-tenant themes" are _brands_. The type is to be renamed when the package is next touched.                                                     |
| _Organization_    | Owned by the organizations context ([`glossary/organizations.md`](organizations.md)); here it is the _subscriber_: a subscription belongs to one organization (`orgId`).                                                                                                                                                                                                                                                                                                                |
| _Free tier_       | A subscription on the `free` product of the catalogue, provisioned by `svc-subscriptions` from `organization.created` when the organization is created; open-ended (a _free trial_ would be the same row with `status: trialing` and a `currentPeriodEnd`); no billing account and no `externalId` ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md), [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)).                                        |
| _Billing account_ | The entity that pays: the account in the external payment engine, opened by a company admin at an organization's first upgrade and referenced by `externalId`; it pays for that organization and, for a holding, optionally for its companies, each keeping its own subscription ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)); owned by `svc-billing`, never named after the provider ([`data-models/billing-account.md`](../data-models/billing-account.md)). |

## Enumerations (controlled vocabularies)

| Enum                 | Values                                                                                                                                                                                                                    |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| _SubscriptionStatus_ | `active` · `trialing` · `past_due` · `canceled` — the only lifecycle vocabulary in code (`${AVILA_REPOS_ROOT}/web-subscriptions/packages/types/src/subscription.ts`). Meanings and transitions are not documented.        |
| _Status_ (generic)   | `active` · `inactive` · `pending` · `archived` — a generic entity status in `${AVILA_REPOS_ROOT}/web-subscriptions/packages/types/src/common.ts`, distinct from `SubscriptionStatus`; which entities use it is undefined. |

## Lifecycle states (if any)

`SubscriptionStatus` names four states but no transition is defined in code or prose. A subscription
lifecycle (when it becomes `trialing`, `past_due`, `canceled`; whether `canceled` is terminal) belongs in
`data-models/` once the domain owner defines it — not here.

## Relationships to other contexts

Identity is provided by Amazon Cognito ([`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md));
who may act where is the organizations context.

| Concept        | Owned by                                               | How this context relates to it                                                                       |
| -------------- | ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------- |
| _Organization_ | organizations ([`organizations.md`](organizations.md)) | _Candidate:_ a subscription belongs to one organization; `orgId` is its partition key (ADR-012).     |
| _User_         | identity (Cognito) / organizations                     | The subscriber is a user acting in an organization; the authorizer context carries both identifiers. |
