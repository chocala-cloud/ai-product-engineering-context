---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-22
status: needs-review
risk_status: mitigated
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

**Status on 2026-11-20: mitigating.** AVL-16 (`#23`) moved the identity mapping into the BFF's `auth` module and its own `identities` table: the callback creates identities in-process and no longer reads the modulith's table or invokes its function, and the IAM grants for both are gone. What remains: `GET /v1/identities/me` is still served by the modulith from its old table (AVL-17), the module is still deployed (AVL-23), and the migration script reads the modulith's table ARN ([`risks/identity-cutover-interim-gaps.md`](identity-cutover-interim-gaps.md)).

**Status on 2026-11-22: mitigated.** AVL-17 (`cdk-bff-subscriptions#25`) serves `GET /v1/identities/me` from the `auth` function and the BFF's own table, and AVL-23 (`cdk-modulith-core#18`) removed the modulith's identity module, its stacks and its three SSM parameters. The mapping now has one owner and one schema, the BFF's `auth` module. The only cross-repository reference left is the BFF's migration script, which reads `identity/identities-table-arn` and is never run, since the owner confirmed on 2026-11-22 that no migration was needed; `cdk-bff-subscriptions#24`, still open, removes it, and the modulith's stacks are deleted by hand after it merges ([`risks/identity-cutover-interim-gaps.md`](identity-cutover-interim-gaps.md)).

`cdk-modulith-core` owns the `identities` table, which maps a Cognito subject to the platform's
`identityId`. `cdk-bff-subscriptions` couples to it in two ways:

- **It reads that table directly.** A `GetItem` on the key format `cognito#<poolId>#<sub>` and a `Query`
  on the `byIdentityId` index.
- **It invokes the modulith's `create_identity` function synchronously** at a first login
  ([`modulith_identity_client.py` as it was at `048f8e5`](https://github.com/avila-labs-dev/cdk-bff-subscriptions/blob/048f8e5b548054a166fb4d3ac0b8e111418c7674/src/bff_subscriptions/adapter/outbound/identity/modulith_identity_client.py), removed by AVL-16;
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
  - Create identities with an idempotent `create_identity(sub)` (a conditional put) inside the auth
    function.
  - Let the mobile entry's authorizer use the same `auth` library in-process, never the web's function,
    and keep the library the single owner of the table's schema
    ([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6j,
    agreed 2026-11-18).
  - Write the derived `personId` into the row once.
  - Backfill ADR-012 decisions 5 and 12, and
    [`data-models/identity.md`](../data-models/identity.md), when implemented.
  - Reference:
    [AWS — Operating Lambda: anti-patterns, Part 3](https://aws.amazon.com/blogs/compute/operating-lambda-anti-patterns-in-event-driven-architectures-part-3).
