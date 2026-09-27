---
type: reference
scope: system-wide
section_path: arc42/§12-glossary
last_updated: 2026-09-24
status: needs-review
tags: [glossary, ubiquitous-language, subscriptions, bounded-context]
related_docs:
  [
    glossary/README.md,
    glossary/shared-kernel.md,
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

The platform offers a service **by subscription**: a public landing site presents the offering and its
plans and sends a visitor to sign up; once authenticated, a **subscriber** manages their subscription in
the subscriptions app. What is sold, how plans differ, how billing works and what a tenant is in
business terms are **not recorded anywhere yet** — the code holds shapes, not meaning. Ask the domain
owner before inferring them.

## Terms (owned by this context)

| Term           | Definition                                                                                                                                                                                                                                       |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| _Subscription_ | _Candidate._ The agreement between a user and the service, identified by an `id` and carrying a lifecycle `status` (see Enumerations). Source: `${AVILA_REPOS_ROOT}/web-subscriptions/packages/types/src/subscription.ts`.                       |
| _Plan_         | _Candidate._ Appears only in the landing copy ("plans and benefits") and the repository README; no type or rule exists. Presumably the offering a subscription is taken on — to be defined with the domain owner.                                |
| _Subscriber_   | _Candidate._ The authenticated user who holds a subscription; the term is used in prose (app description) but has no type of its own — see _User_.                                                                                               |
| _User_         | _Candidate._ An identity with `id`, `email` and optional `name`. Source: `${AVILA_REPOS_ROOT}/web-subscriptions/packages/types/src/user.ts`. Authentication is delegated to Amazon Cognito; whether "user" equals "Cognito user" is not decided. |
| _Tenant_       | _Candidate._ A customer organisation served by the platform, with `id` and `name`. Source: `${AVILA_REPOS_ROOT}/web-subscriptions/packages/types/src/tenant.ts`. The UI is tenant-ready (per-tenant themes) but no tenant exists.                |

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

None recorded. Identity is provided by Amazon Cognito ([`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md));
whether an `identity` bounded context exists separately from `subscriptions` is an open question for the
domain owner.

| Concept | Owned by | How this context relates to it |
| ------- | -------- | ------------------------------ |
| _—_     | _—_      | _Nothing recorded yet._        |
