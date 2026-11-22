---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-22
status: needs-review
risk_status: open
severity: medium
owner: "@avila-labs-dev/platform"
tags: [risk, identity, cutover, manual-deploy, production]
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

# The identity move leaves manual steps and a production rollout behind it

> `status` is `needs-review`: AI-drafted from the merged code and pull requests for AVL-16 and AVL-21 on
> 2026-11-20 (`cdk-bff-subscriptions` `de954ad`, `cdk-modulith-core` `bc81d90`), updated on 2026-11-22 from
> those for AVL-17, AVL-23 and AVL-25 (`cdk-bff-subscriptions` `f194fa2`, `cdk-modulith-core` `ff97262`,
> `web-subscriptions` `212641a`); awaiting a named human's curation (ADR-015). Verify every claim below
> before relying on it.

AVL-16 moved the identity mapping into the BFF and AVL-21 removed the person link. **Status on
2026-11-22:** the three tickets that completed the move in code have merged — AVL-17, AVL-23 and AVL-25 —
and two of the original gaps are closed:

- _Closed by AVL-17:_ `GET /v1/identities/me` missed identities created after the switch, because the
  modulith served it from its old table. The `auth` function now serves it from the BFF's table. An
  identity created before AVL-17 has no email until its next login or revalidation, so the route answers
  `404` for it, at most an hour; the web then leaves the email field empty.
- _Closed by AVL-25:_ new sign-ups could skip the person step, because the web decided it from
  `session.personId`. The web now asks `GET /v1/people/me` (AVL-45).

What remains is operational, each item named in the pull requests that created it:

- **No migration, and the modulith's stacks.** The owner confirmed on 2026-11-22 that no identity needed
  migrating, so `${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/scripts/migrate_identities.py` is never run; an
  identity that existed only in the modulith's old table is created again at its next login.
  `cdk-bff-subscriptions#24`, still open, removes the script, the last reader of the modulith's
  `identity/identities-table-arn`. The modulith's pull request orders the cleanup: merge #24 first, then
  delete `ModulithCoreIdentity-<env-slug>` and `ModulithCoreIdentityData-<env-slug>` by hand, then the
  `RETAIN` table, whose deletion protection must be turned off first. Whether dev's stacks are gone was
  not read here.
- **Destructive deploys are manual.** AVL-11, AVL-15, AVL-16, AVL-17, AVL-21 and AVL-23 delete stacks,
  functions, queues, parameters or an index (AVL-17 rebuilds `byIdentityId` with `ALL`, which
  CloudFormation cannot change in place). The workflows refuse them on purpose, so the owner deploys from
  a workstation in the order each pull request records, and deletes the old stacks
  (`BffSubscriptionsIdentityRoutes-<env-slug>` and the two modulith identity stacks, with termination
  protection in production).
- **Production is behind `main`** in the BFF (not deployed since before AVL-11) and the modulith (AVL-20,
  AVL-21 and AVL-23 not deployed there), per the pull requests; it was not read in AWS. The modulith's
  production identity stacks may go only once the BFF in production runs AVL-17.

- **Risk:** An environment is left half-deployed: stacks of the old shape left behind, or production
  deployed out of the order the pull requests record.
- **Impact:** Medium while production is behind; low once it catches up, since no real traffic exists yet.
  A human may lower the severity once production is rolled out.
- **Mitigation / owner:** Owner of `cdk-bff-subscriptions` and `cdk-modulith-core`.
  - Merge `cdk-bff-subscriptions#24`, then delete the modulith's identity stacks and table in dev.
  - Roll production out in the order the pull requests record (AVL-11, AVL-16 and AVL-17 in the BFF,
    then the modulith); no migration step is needed.
  - Read production's stacks after the manual deploys and record the result here.
