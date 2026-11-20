---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-20
status: needs-review
risk_status: open
severity: medium
owner: "@avila-labs-dev/platform"
tags: [risk, identity, onboarding, migration, cutover, manual-deploy]
related_docs:
  [
    risks/README.md,
    risks/identity-ownership-crosses-repositories.md,
    risks/person-identity-link-eventual-consistency.md,
    data-models/identity.md,
    flows/sign-in.md,
    flows/onboarding.md,
    repos/cdk-bff-subscriptions/CONTEXT.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
  ]
---

# The identity move leaves gaps until AVL-17, AVL-23 and AVL-25 ship

> `status` is `needs-review`: AI-drafted from the merged code and pull requests for AVL-16 and AVL-21 on
> 2026-11-20 (`cdk-bff-subscriptions` `de954ad`, `cdk-modulith-core` `bc81d90`); awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.

AVL-16 moved the identity mapping into the BFF and AVL-21 removed the person link, but three tickets
that complete the move are still open. Until they ship, the platform runs with two `identities` tables
and a web that still reasons about the old shape. Each gap below is a known, temporary degradation, named
in the pull requests that created it.

- **`GET /v1/identities/me` misses new identities.** The route is still served by the modulith's
  `get_identity`, which reads the modulith's old table. Identities created since the switch exist only in
  the BFF's table, so the route answers `404` for them. The web loses only the email prefill of the
  person form; nothing blocks. AVL-17 serves the route from the `auth` function.
- **New sign-ups can skip the person step.** The web decides the onboarding step from
  `session.personId === null`, but since AVL-16 every session carries a derived `personId` from the
  first login. A new person can therefore reach the next step without a person row. AVL-25 derives the
  step from whether the person exists.
- **The migration has a manual order.** For each environment the owner deploys the BFF's data stack
  alone, runs `make migrate-identities-<env>` (a dry run, then `APPLY=1`), deploys the rest, and runs
  the migration again. A person who signs in during the gap gets a second identity, which the script
  reports as a `conflict`. Dev's 4 identities were checked on 2026-11-20; production was not.
- **Destructive deploys are manual.** AVL-11, AVL-15, AVL-16 and AVL-21 delete stacks, functions,
  queues or a parameter. The workflows refuse them on purpose, so the owner deletes the old route stacks
  (with termination protection in production) and deploys from a workstation, in the order each pull
  request records. Production's state after these changes was not read here.
- **The modulith's identity module is still deployed**, with `create_identity` no longer called. AVL-23
  removes it, after which its `identities-table-arn` parameter can go too.

- **Risk:** A person or an environment falls into one of the gaps above: an empty prefill, a skipped
  onboarding step, a duplicated identity, or an environment left half-deployed.
- **Impact:** Medium while there is no real traffic; it would confuse a real first user.
- **Mitigation / owner:** Owner of `cdk-bff-subscriptions` and `web-subscriptions`.
  - Ship AVL-17, AVL-25 and AVL-23, in that order of user impact.
  - Run the migration as the BFF's README describes, dry run first, in production too.
  - Read production's stacks after the manual deploys and record the result here.
