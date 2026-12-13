---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-12-13
status: needs-review
risk_status: open
severity: low
owner: "@chocala-cloud/platform"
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

# The identity move leaves manual steps behind it

> `status` is `needs-review`: AI-drafted from the merged code and pull requests for AVL-16 and AVL-21 on
> 2026-11-20 (`cdk-bff-subscriptions` `de954ad`, `cdk-modulith-core` `bc81d90`), updated on 2026-11-22 from
> those for AVL-17, AVL-23 and AVL-25 (`cdk-bff-subscriptions` `f194fa2`, `cdk-modulith-core` `ff97262`,
> `web-subscriptions` `212641a`), and on 2026-11-24 from the first production rollout (AVL-49): the
> _Deploy PROD_ runs of 2026-11-23 and the owner's inventory of the production account; on 2026-12-01 the
> owner lowered the severity to low. Awaiting a named human's curation (ADR-015). Verify every claim below before relying on it.

AVL-16 moved the identity mapping into the BFF and AVL-21 removed the person link. **Status on
2026-11-22:** the three tickets that completed the move in code have merged — AVL-17, AVL-23 and AVL-25 —
and two of the original gaps are closed. The production rollout of 2026-11-23 closed a third:

- _Closed by AVL-17:_ `GET /v1/identities/me` missed identities created after the switch, because the
  modulith served it from its old table. The `auth` function now serves it from the BFF's table. An
  identity created before AVL-17 has no email until its next login or revalidation, so the route answers
  `404` for it, at most an hour; the web then leaves the email field empty.
- _Closed by AVL-25:_ new sign-ups could skip the person step, because the web decided it from
  `session.personId`. The web now asks `GET /v1/people/me` (AVL-45).
- _Closed by the production rollout of 2026-11-23 (AVL-49):_ production was behind `main` in the BFF
  (not deployed since before AVL-11) and in the modulith (AVL-20, AVL-21 and AVL-23 missing). The owner
  deleted every stack of both repositories except their `GithubAccess*` stacks, then the `RETAIN` tables
  and the secrets those stacks left behind, scheduled the session key's deletion, and pushed `v0.1.0` in
  each: `cdk-bff-subscriptions` at `f350fb8` and `cdk-modulith-core` at `a619fa1`. Both _Deploy PROD_
  runs created every stack anew (each one reaches `CREATE_COMPLETE` in the run log), and
  `web-subscriptions` `v0.1.5` (`212641a`) followed. No identity was migrated.

What remains is operational, each item named in the pull requests that created it:

- **No migration, and the modulith's stacks.** The owner confirmed on 2026-11-22 that no identity needed
  migrating, so the migration script was never run; an identity that existed only in the modulith's old
  table is created again at its next login. [`cdk-bff-subscriptions#24`](https://github.com/chocala-cloud/cdk-bff-subscriptions/pull/24) removed the script on 2026-12-07; it was the last reader of the modulith's
  `identity/identities-table-arn`. The modulith's pull request orders the cleanup: merge #24 first, then
  delete `ModulithCoreIdentity-<env-slug>` and `ModulithCoreIdentityData-<env-slug>` by hand, then the
  `RETAIN` table, whose deletion protection must be turned off first. In production they are gone: the
  rollout of 2026-11-23 deleted them, per the owner, before #24 merged, which is harmless because the
  script is never run. Whether dev's stacks are gone was not read here.
- **Destructive deploys are manual.** AVL-11, AVL-15, AVL-16, AVL-17, AVL-21 and AVL-23 delete stacks,
  functions, queues, parameters or an index (AVL-17 rebuilds `byIdentityId` with `ALL`, which
  CloudFormation cannot change in place). The workflows refuse them on purpose, so the owner deploys from
  a workstation in the order each pull request records, and deletes the old stacks
  (`BffSubscriptionsIdentityRoutes-<env-slug>` and the two modulith identity stacks, with termination
  protection in production). The production rollout showed that the cleanup has an order too: a
  `RETAIN` table goes only after its stack. The modulith's `persons` table was deleted while
  `ModulithCorePersonData-production` was still alive, so the modulith's first _Deploy PROD_ run failed
  (`UPDATE_FAILED`: the table does not exist) until the owner deleted the stacks and re-ran it.

- **Risk:** Dev is left half-deployed, with the modulith's identity stacks of the old shape still in
  place, and the next destructive change repeats a manual teardown whose order nothing checks.
- **Impact:** Low: production has caught up and no real traffic exists yet. The owner lowered the
  severity from medium to low on 2026-12-01.
- **Mitigation / owner:** Owner of `cdk-bff-subscriptions` and `cdk-modulith-core`.
  - Merge `cdk-bff-subscriptions#24`, then delete the modulith's identity stacks and table in dev.
  - In the next destructive change, delete the stacks first and their retained resources after.
