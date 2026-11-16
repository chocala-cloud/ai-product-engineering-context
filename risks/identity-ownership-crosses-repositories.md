---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-16
status: needs-review
risk_status: open
severity: medium
owner: "@avila-labs-dev/platform"
tags: [risk, identity, coupling, ownership, lambda, dynamodb, bff, modulith]
related_docs:
  [
    risks/README.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    patterns/communication-across-boundaries.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    data-models/identity.md,
  ]
---

# The identity mapping is split between the BFF and the modulith, joined by a direct table read and a synchronous Lambda call

> `status` is `needs-review`: AI-drafted from the code on 2026-11-16; awaiting a named human's curation
> (ADR-015).

`cdk-modulith-core` owns the `identities` table, which maps a Cognito subject to the platform's
`identityId`. `cdk-bff-subscriptions` couples to it in two ways:

- **It reads that table directly.** A `GetItem` on the key format `cognito#<poolId>#<sub>` and a `Query`
  on the `byIdentityId` index.
- **It invokes the modulith's `create_identity` function synchronously** at a first login
  (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/src/bff_subscriptions/adapter/outbound/identity/modulith_identity_client.py`;
  grants in `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/infra/stacks/bff_subscriptions_stack.py`).

**Security is sound.** The read and invoke permissions are narrowly scoped, and no modulith function has a
Function URL. The issue is **coupling**: the modulith's key format is an undeclared API of the login, and a
schema change there breaks sign-in.

- **Risk:** Every change to `identities` needs coordinated changes and deploys in two repositories. The
  synchronous invocation is an anti-pattern for AWS: the caller pays while waiting, and its availability is
  bounded by the callee.
- **Impact:** Sign-in breaks on a schema or deploy mismatch. The mobile entry would have to copy the same
  coupling.
- **Mitigation / owner:** Owner: whoever owns `cdk-bff-subscriptions`.
  - Move the identity mapping to the **auth component**, shared by the web's token handler and, later,
    the mobile entry's authorizer
    ([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6b,
    agreed 2026-11-16).
  - Create identities with an idempotent `ensure_identity(sub)` (a conditional put) inside the auth
    function.
  - Write the derived `personId` into the row once.
  - Backfill ADR-012 decisions 5 and 12, and
    [`data-models/identity.md`](../data-models/identity.md), when implemented.
  - Reference:
    [AWS — Operating Lambda: anti-patterns, Part 3](https://aws.amazon.com/blogs/compute/operating-lambda-anti-patterns-in-event-driven-architectures-part-3).
