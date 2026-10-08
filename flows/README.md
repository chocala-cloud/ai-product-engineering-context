# Flows — arc42 §6 (Runtime)

End-to-end runtime flows across services: how a capability actually works today, step by step. **This is where an implemented feature's flow is reflected.**

A flow is a _description_ (current-state), not a decision: it is created/updated at a feature's Definition of Done and follows implementation ([ADR-018](../methodology/ADR-018-versioning-main-source-of-truth.md), [ADR-017](../methodology/ADR-017-feature-lifecycle.md)). The _why_ lives in the ADRs it links to.

- One flow per file. Use [`_template.md`](_template.md).
- Specify per step: protocol (gRPC/GraphQL/REST/event), data exchanged (business level), auth context.
- **Reference contracts** (gRPC method, endpoint) — never copy the spec ([ADR-013](../methodology/ADR-013-content-origin.md)).
- Link the decisions that shaped it under _Related Decisions_.
- Naming: `<capability>.md` (e.g., `booking.md`).

## Documents

- [Onboarding](onboarding.md) — register (identity), create the person and the organization, invite and join; **target** (agreed 2026-09-28/29, not implemented) — re-verified against code when the services exist.
- [Send kudos](send-kudos.md) — one message to one or several colleagues within the sender's quota; **target** (agreed 2026-09-29, not implemented).
- [React to a kudo](react-to-kudo.md) — like, high five and comment, and their undo; **target** (agreed 2026-09-29, not implemented).
