# Flows — arc42 §6 (Runtime)

End-to-end runtime flows across services: how a capability actually works today, step by step. **This is where an implemented feature's flow is reflected.**

A flow is a _description_ (current-state), not a decision: it is created/updated at a feature's Definition of Done and follows implementation ([ADR-018](../methodology/ADR-018-versioning-main-source-of-truth.md), [ADR-017](../methodology/ADR-017-feature-lifecycle.md)). The _why_ lives in the ADRs it links to.

- One flow per file. Use [`_template.md`](_template.md).
- Specify per step: protocol (gRPC/GraphQL/REST/event), data exchanged (business level), auth context.
- **Reference contracts** (gRPC method, endpoint) — never copy the spec ([ADR-013](../methodology/ADR-013-content-origin.md)).
- Link the decisions that shaped it under _Related Decisions_.
- Naming: `<capability>.md` (e.g., `booking.md`).

## Documents

- [Sign-in](sign-in.md) — log in through Cognito managed login and the BFF, the session on every page and API call, refresh and sign-out; **implemented** (AVL-5, read from the code on 2026-11-17).
- [Onboarding](onboarding.md) — register (identity), create the person and the organization, invite and join; **target** (agreed 2026-09-28/29), with the sign-in and person steps **implemented** since AVL-5 (see its _Implemented so far_ section).
- [Send kudos](send-kudos.md) — one message to one or several colleagues within the sender's quota; **target** (agreed 2026-09-29, not implemented).
- [React to a kudo](react-to-kudo.md) — like, high five and comment, and their undo; **target** (agreed 2026-09-29, not implemented).
- [Invite and join](invite-and-join.md) — an administrator adds a member, which creates the invitee's account; Cognito emails a temporary password and the link, and the person sets their password, creates their person and accepts; **target** (agreed 2026-11-21 to 2026-12-11, not implemented).
- [Product tour](product-tour.md) — from a new organization to its first kudo through the real screens, with the step derived on the web's server; **target** (agreed 2026-11-20 to 2026-11-23, not implemented).
- [Deliver a notification](deliver-notification.md) — a module's command becomes one email through SES, recorded once; **target** (agreed 2026-11-22, not implemented).
