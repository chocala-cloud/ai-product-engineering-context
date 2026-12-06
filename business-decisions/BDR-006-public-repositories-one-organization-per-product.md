---
type: bdr
scope: business
section_path: business-decisions
last_updated: 2026-12-06
status: proposed
tags:
  [
    portfolio,
    public-repositories,
    copyright,
    all-rights-reserved,
    github-organization,
    chocala-cloud,
    branding,
    avila-labs,
  ]
related_docs:
  [
    business-decisions/README.md,
    business-decisions/BDR-003-plans-priced-per-person.md,
    decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md,
    decisions/ADR-006-github-actions-oidc-to-aws.md,
    decisions/ADR-021-rename-github-organization-to-chocala-cloud.md,
    risks/prod-release-gate-is-the-tag-ruleset.md,
    repos.md,
  ]
---

# BDR-006: Chocala's repositories become public as a portfolio, all rights reserved, in a GitHub organization named after the product

**Status:** Proposed
**Date:** 2026-12-01

> AI-drafted on 2026-12-01 from the owner's decisions of that day. Updated on 2026-12-06 with the owner's
> decision on the AWS account IDs (Consequences) and the secret scan of the five repositories: `gitleaks`
> over every branch found no secret; its only findings, in `cdk-bff-subscriptions`, were test fixtures
> (signed test tokens from a local issuer and a CDK logical ID). The five repositories went public that
> day, one at a time, each with private vulnerability reporting, secret scanning with push protection,
> Dependabot and a `main` ruleset; the organization's profile is `chocala-cloud/.github`. A named human
> must own this record and verify every claim before it is accepted (ADR-015).

## Context

Chocala is built to earn money and, at the same time, to show the owner's work as a portfolio. On
2026-12-01 every repository of the GitHub organization `avila-labs-dev` is private: eight of them, on
GitHub's free plan. A visitor to the organization's page therefore sees an empty organization, and nothing
in the code can be shown or checked by a reader.

GitHub has no visibility setting for an organization as a whole. The organization's page is always
public, and each repository is public or private on its own. Making the work visible is therefore a
choice per repository, not a switch on the organization.

The organization also mixes things that will not share a future. It holds Chocala's repositories (the
ones registered in [`repos.md`](../repos.md) and this context repository), `avila-server-ai-agents`,
which belongs to another product the owner is building, and two repositories that are neither:
GitHub's sample `demo-repository` and `cdk-bff-web`, which `repos.md` does not register. Its name
says "Avila Labs", the owner's name as a maker, while the product's name is Chocala and its domain
is `chocala.cloud`.

Publishing code is a commercial question as much as a technical one. Code without a licence is
protected by copyright: anyone may read it on GitHub, but nobody may reuse it without the owner's
permission. An open-source licence grants that permission for good. Every version published under such a
licence stays reusable even if the licence later changes.

## Decision

1. **Chocala's repositories become public, one at a time.** This covers the repositories registered in
   [`repos.md`](../repos.md) and this context repository. Each one goes public only after its full Git
   history has passed a secret scan and the owner has reviewed it. Repositories that are not Chocala's
   stay private or leave the organization; see point 3.
2. **All rights reserved, no open-source licence.** Every public repository's README carries a copyright
   notice in the owner's name with the words "All rights reserved". No `LICENSE` file that grants rights
   is added.
3. **One GitHub organization per product.** Chocala's organization takes the product's name and becomes
   `chocala-cloud`, matching the domain `chocala.cloud`; the name `chocala` belongs to someone else. The
   organization holds Chocala's repositories only. `avila-server-ai-agents` moves to its own
   organization, because it is another product. It stays private and moves last, after the rename. Practice and experiments live in the owner's personal
   GitHub account, not in a product's organization. How the rename happens without breaking deploys is
   [ADR-021](../decisions/ADR-021-rename-github-organization-to-chocala-cloud.md).
4. **Avila Labs stays the operator's name.** Avila Labs is who builds and runs the product, and Chocala is
   the product. The following keep their "avila" names:
   - the AWS accounts and their SSO profiles;
   - the SSM Parameter Store and Secrets Manager names under `avila-labs/`
     ([ADR-002](../decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md));
   - the `AVL-` ticket prefix;
   - the `__Host-avl-` cookie prefix.

   None of these is shown to a customer.

5. **The portfolio's entry point is the owner's personal GitHub profile.** It links to `chocala-cloud`
   and highlights the work. The organization gets a profile README of its own that explains the product,
   its architecture and what each repository does.

## Alternatives Considered

### Alternative A: Merge every repository into one public monorepo

- **Description:** Move every repository into a single repository and make that one public.
- **Pros:** One link to share and one place to look.
- **Cons:**
  - Each repository has its own pipelines and its own deploy roles, trusted per repository
    ([ADR-006](../decisions/ADR-006-github-actions-oidc-to-aws.md)), and all of them would have to be
    rebuilt.
  - Cross-repository references are anchored on repository names
    ([`methodology/ADR-024-env-anchored-repo-references.md`](../methodology/ADR-024-env-anchored-repo-references.md)).
  - Every `AVL-` ticket is an issue in its own repository.
  - The multi-repository design, kept consistent through this context repository, is itself what the
    portfolio shows.
  - A migration of that size brings nothing to the product. Rejected.

### Alternative B: Keep one umbrella organization for every product

- **Description:** Keep a single organization, named after Avila Labs, that holds Chocala, Avila Server
  and anything else.
- **Pros:** One organization to maintain, and every project in one place.
- **Cons:** Products cannot be separated later. Selling Chocala, bringing in a partner or hiring for one
  product means handing over or sharing an organization that holds the others too. The name does not
  match the product either, and `avila-labs` and `avilalabs` are both taken on GitHub. Rejected.

### Alternative C: An open-source licence (MIT, Apache-2.0)

- **Description:** Publish under a permissive licence.
- **Pros:** Others may reuse the code, which some readers value.
- **Cons:** It cannot be taken back for what is already published, and it allows anyone to run a
  competing copy of a product meant to earn money. Opening later remains possible; closing later is
  not. Rejected for now. A source-available licence, such as the Functional Source License or PolyForm
  Noncommercial, can be reconsidered in a new BDR.

### Alternative D: Keep everything private and show the work through write-ups

- **Description:** Describe the project in articles or screenshots without opening any code.
- **Pros:** Nothing is exposed.
- **Cons:** A reader cannot verify anything, which is what makes code worth showing. Rejected.

## Consequences

### Positive

- The work can be read and checked by anyone, linked from the owner's profile.
- **Free protections:** public repositories get repository rulesets, branch protection and required
  reviewers on GitHub environments, all of which the free plan denies to private repositories. The
  API answered "Upgrade to GitHub Pro or make this repository public" on 2026-12-01. These are the
  mitigations
  [`risks/prod-release-gate-is-the-tag-ruleset.md`](../risks/prod-release-gate-is-the-tag-ruleset.md)
  lists for the production release gate.
- **Free Actions minutes:** GitHub Actions minutes on standard GitHub-hosted runners are free for public
  repositories.
- The organization, the domain and the product share one name, and each product can be handed over on its
  own.

### Negative

- Everything in a published repository's history becomes public, including commit author emails.
- **The AWS account IDs become public** (accepted by the owner on 2026-12-06). The development and
  production account IDs appear in the code repositories' configuration, workflows and tests, and
  throughout their history; this context repository has none. AWS does not treat an account ID as a
  secret: knowing one grants no access, and the deploy roles trust only each repository's OIDC subject.
  The cost is a target for phishing and reconnaissance. Removing them would mean rewriting every
  repository's history, which breaks every clone, pull request and link to a commit.
- This context repository's business decisions become public, including the list prices of
  [BDR-003](BDR-003-plans-priced-per-person.md).
- Anyone can read the code. Copying it is not permitted, but it cannot be prevented technically.
- Publishing cannot be undone in practice. Clones and forks made while a repository is public survive
  making it private again.

### Constraints Introduced

- A repository goes public only after a secret scan of its full history and the owner's review.
- Nothing goes into a public repository that should not be public. For this context repository, this
  tightens the "company-wide-visible" rule in
  [`business-decisions/README.md`](README.md) to "public".
- Every public repository's README carries the owner's copyright notice with "All rights reserved". A
  licence that grants rights needs a new BDR.
- Once ADR-021's last step is done, `chocala-cloud` holds Chocala's repositories only. A new product
  gets its own organization.
- Renaming the GitHub organization does not rename anything in AWS (point 4).

## Open items before acceptance

1. **AWS accounts dedicated to Chocala.** Recommended on 2026-12-01 and not yet confirmed by the owner.
   The dev and prod accounts would host Chocala only, and another product would get its own accounts.
   That way the accounts can later move whole to another owner or AWS Organization, without migrating
   resources.
2. **Avila Server's organization name.** `avila-server` was free on 2026-12-01. On 2026-12-06 the owner
   kept `avila-server-ai-agents` private in `chocala-cloud`, to move it later.
3. ~~**`demo-repository` and `cdk-bff-web`.**~~ Closed: neither is in the organization on 2026-12-06.
4. **Project boards.** Whether Chocala's project board (project 5) becomes public to show how the work is
   run. A project's visibility is separate from its repositories'.

## Realized By (Architecture Decisions)

- [`decisions/ADR-021-rename-github-organization-to-chocala-cloud.md`](../decisions/ADR-021-rename-github-organization-to-chocala-cloud.md):
  renames the organization to `chocala-cloud` without breaking a deploy, and leaves the AWS names as they
  are.

## References

- [BDR-003](BDR-003-plans-priced-per-person.md): the list prices this decision makes public.
- [ADR-006](../decisions/ADR-006-github-actions-oidc-to-aws.md): the deploy roles trusted per repository.
- [`risks/prod-release-gate-is-the-tag-ruleset.md`](../risks/prod-release-gate-is-the-tag-ruleset.md):
  the release gates that become available once a repository is public.
