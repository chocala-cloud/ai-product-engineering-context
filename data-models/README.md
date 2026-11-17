# Data Models — arc42 §5 (Building Blocks)

Core domain entities, their relationships, and the **business meaning** of their fields and states. The business meaning is authored here; the mechanical schema (columns, types, migrations) lives in the code and is **referenced, not copied** ([ADR-013](../methodology/ADR-013-content-origin.md)).

- One entity (or tightly-related cluster) per file. Use [`_template.md`](_template.md).
- Define lifecycle states using the same terms as the [glossary](../glossary/README.md) (the relevant bounded context's file).
- Capture relationships and invariants that are not obvious from the schema.

## Documents

Web entry (`cdk-bff-subscriptions`, implemented in AVL-5):

- [Session](session.md) — a person's signed-in presence on the web: the opaque cookie, the server-side tokens, its lifetime and revalidation.

Organizations context ([`glossary/organizations.md`](../glossary/organizations.md); decided in [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md); identity and person implemented in `cdk-modulith-core` since AVL-5, the rest not yet):

- [Identity](identity.md) — the account a person signs in with (one Cognito user); created at registration; the only place a Cognito `sub` is stored (module `identity` of `cdk-modulith-core`).
- [Person](person.md) — one human as the platform knows them, created by the person themselves; their data lives here, not in Cognito (module `person` of `cdk-modulith-core`).
- [Organization](organization.md) — the customer company (the subscriber), or a holding that groups companies (`svc-organizations`).
- [Membership](membership.md) — a person's role and scope in one organization; the source of truth the authorizers check (`svc-organizations`).
- [Invitation](invitation.md) — an administrator's offer to an address on a channel to join an organization (`svc-organizations`).

Subscriptions context ([`glossary/subscriptions.md`](../glossary/subscriptions.md); decided in [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md); `svc-subscriptions` exists from the first organization, `svc-billing` from the first paid plan):

- [Subscription](subscription.md) — the one current subscription every organization has: `free` provisioned from `organization.created`, a paid plan after an upgrade; its `status` is the customer's state (`svc-subscriptions`).
- [Billing account](billing-account.md) — the organization's account in the external payment engine, created at upgrade (`svc-billing`).

Kudos context ([`glossary/kudos.md`](../glossary/kudos.md); decided in [BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md) and [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md); `svc-kudos`, no code yet):

- [Kudo](kudo.md) — a permanent recognition from one member to another for one of the company's values; one per recipient.
- [Value](value.md) — a principle the organization defines; created inactive, at most a configured number active; every kudo names an active one.
- [Like](like.md) — a free reaction anyone can give and remove; counts only in the most-liked ranking.
- [High five](high-five.md) — "chócala": joining a kudo; consumes quota and counts as one more kudo in the rankings.
- [Comment](comment.md) — a reply to a kudo.
- [Kudos settings](kudos-settings.md) — the organization's quota (20 a month by default), maximum of active values (5 by default) and time zone.
- [Quota usage](quota-usage.md) — what a member used in one quota period.
- [Member ranking](member-ranking.md) — precomputed given/received counts per window and value.
- [Kudo ranking](kudo-ranking.md) — precomputed most-liked kudos per window and value.
