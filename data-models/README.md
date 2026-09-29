# Data Models — arc42 §5 (Building Blocks)

Core domain entities, their relationships, and the **business meaning** of their fields and states. The business meaning is authored here; the mechanical schema (columns, types, migrations) lives in the code and is **referenced, not copied** ([ADR-013](../methodology/ADR-013-content-origin.md)).

- One entity (or tightly-related cluster) per file. Use [`_template.md`](_template.md).
- Define lifecycle states using the same terms as the [glossary](../glossary/README.md) (the relevant bounded context's file).
- Capture relationships and invariants that are not obvious from the schema.

## Documents

Organizations context ([`glossary/organizations.md`](../glossary/organizations.md); decided in [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md), no code yet):

- [Identity](identity.md) — one way a person signs in; created at registration; the only place a Cognito `sub` is stored (`svc-identity`).
- [Person](person.md) — one human as the platform knows them, created by the person themselves; their data lives here, not in Cognito (`svc-person`).
- [Organization](organization.md) — the customer company (the subscriber), or a holding that groups companies (`svc-organizations`).
- [Membership](membership.md) — a person's role and scope in one organization; the source of truth the authorizers check (`svc-organizations`).
- [Invitation](invitation.md) — an administrator's offer to an address on a channel to join an organization (`svc-organizations`).

Subscriptions context ([`glossary/subscriptions.md`](../glossary/subscriptions.md); decided in [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md), created with the first paid plan):

- [Subscription](subscription.md) — the paid plan an organization is on; the free tier has no row (`svc-subscriptions`).
- [Billing account](billing-account.md) — the organization's account in the external payment engine, created at upgrade (`svc-billing`).
