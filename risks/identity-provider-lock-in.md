---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-17
status: needs-review
risk_status: accepted
severity: low
owner: "@avila-labs-dev/platform"
tags: [risk, cognito, identity-provider, lock-in, pricing, social-login]
related_docs:
  [
    risks/README.md,
    integrations/amazon-cognito.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
  ]
---

# Leaving Cognito gets harder with every user, so the choice of identity provider should be settled early

> `status` is `needs-review`: AI-drafted on 2026-11-16 from a search of 2026 sources, many of them vendors
> competing with Cognito; awaiting a named human's curation (ADR-015).

The platform authenticates with Cognito on the Essentials plan, which managed login and refresh-token
rotation need. As far as is known, and not re-verified in this review, Cognito does not export password
hashes. A later move to another provider would therefore force password resets or a gradual migration
through a trigger. The cost of moving grows with every user.

- **Pricing.** Reported in 2026 by a competitor: Essentials at about $0.015 per monthly active user after
  10,000 free; Plus at $0.02; adaptive authentication priced on top. One vendor claims a free tier up to
  1 million monthly active users. Verify both on the vendors' own pages.
- **Social sign-in.** By default each federated provider creates its own Cognito user. One human must stay
  one Cognito user, by linking federated identities to the existing user with `AdminLinkProviderForUser`
  in the Pre sign-up trigger, and only when the provider has verified the email. Otherwise people get
  duplicate accounts, and the derived `personId` of ADR-012 splits them into two persons.
- **Risk:** The provider choice hardens silently as users sign up.
- **Impact:** A forced migration later is expensive and visible to users.
- **Mitigation / owner:** Decide consciously, before launch, to keep Cognito. Model its cost at the
  expected number of monthly active users. Design the federated-linking trigger with the first social
  provider.
- **Decision (2026-11-17):** the author keeps Cognito. The risk is accepted; what remains is modelling
  its cost and building the federated-linking trigger with the first social provider.

  References: [Cognito pricing (Frontegg)](https://frontegg.com/guides/aws-cognito-pricing);
  [Is Cognito still the right fit as you scale (Skycloak)](https://skycloak.io/blog/is-cognito-still-the-right-fit-as-you-scale/);
  [Cognito alternatives in 2026](https://guptadeepak.com/top-5-alternatives-to-aws-cognito-customer-identity/);
  [WorkOS — Next.js authentication in 2026](https://workos.com/blog/top-authentication-solutions-nextjs-2026).
