---
type: pattern
scope: system-wide
section_path: arc42/§8-crosscutting
last_updated: 2026-12-06
status: needs-review
tags:
  [readme, documentation, portfolio, public-repositories, standard, onboarding]
related_docs:
  [
    patterns/README.md,
    business-decisions/BDR-006-public-repositories-one-organization-per-product.md,
    decisions/ADR-021-rename-github-organization-to-chocala-cloud.md,
    methodology/ADR-028-diagrams-drawio-svg.md,
    methodology/ADR-009-context-md-agent-skills.md,
    methodology/ADR-013-content-origin.md,
    infrastructure/aws-architecture.md,
    repos.md,
  ]
---

# Pattern: The README every repository carries

> `status` is `needs-review`: AI-drafted on 2026-12-02 from the owner's guideline of 2026-12-01 (AVL-51),
> which builds on [Make a README](https://www.makeareadme.com); awaiting a named human's curation
> (ADR-015).

## Summary

Every repository in the `chocala-cloud` organization has a `README.md` at its root, written for a human
who arrives with no context. That reader may be an engineer evaluating the portfolio, a newcomer, or the
owner a year from now. The README says what the repository does, why it exists, what it deploys, how to
run, test and deploy it, and where the decisions behind it live. This standard lists the sections, their
order, which ones are required, and the rules a README must pass before its repository goes public
([BDR-006](../business-decisions/BDR-006-public-repositories-one-organization-per-product.md)). It is a
floor: a README may do more, never less.

## How It Works Here

Three surfaces describe a repository, and none of them copies another:

| Surface                                    | Reader                          | Holds                                                            |
| ------------------------------------------ | ------------------------------- | ---------------------------------------------------------------- |
| The repository's `README.md`               | A human, on GitHub              | What it is, why, how to run, test and deploy it, what it costs   |
| `repos/<repo>/CONTEXT.md` (this repo)      | An AI assistant working in code | Commands, conventions, forbidden actions, odd tooling (ADR-009)  |
| ADRs, BDRs, flows and patterns (this repo) | Both                            | Why it is built this way, how the system behaves across services |

The README links to the decisions instead of retelling them. Linking to the decisions is what sets this
portfolio apart: a reader can follow every choice to the record that made it.

### Sections, in order

| #   | Section                    | Required                           | Done when                                                                                                                                                                                         |
| --- | -------------------------- | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Title and one-line summary | Yes                                | The H1 is the repository's name; one sentence says what it does. The CI badges follow it.                                                                                                         |
| 2   | Why it exists              | Yes                                | The problem it solves and what it covers, in a short paragraph, plus links to the BDRs and ADRs that decided its shape.                                                                           |
| 3   | Architecture               | Yes                                | One diagram of this repository's part of the system, with prose naming each component and why it is there. Links to the system-wide views in this repository; the whole system is never redrawn.  |
| 4   | Costs                      | Yes, for a repository that deploys | Measured from AWS Cost Explorer for a stated month, shown as the table the rules below define.                                                                                                    |
| 5   | Getting started            | Yes                                | Prerequisites with minimum versions, linked to the file that pins them, then the commands to install and run locally, in order.                                                                   |
| 6   | Deploy                     | Yes, for a repository that deploys | What deploys it (the workflows and their triggers), how credentials reach AWS, and how a release reaches production, linked to the workflow files.                                                |
| 7   | Usage                      | Yes                                | A concrete, minimal example of what the repository offers its consumers: a request to a route, a screenshot of a screen, or the parameters another repository reads.                              |
| 8   | Tests                      | Yes                                | How to run them, and the philosophy: which layers exist and what each one proves, so a new feature follows it.                                                                                    |
| 9   | Security                   | Yes                                | How credentials flow (OIDC from GitHub Actions, SSO locally), where secrets live (SSM Parameter Store and Secrets Manager), what is never committed, and how to report a vulnerability privately. |
| 10  | Contributing               | Yes                                | Contributions are by invitation and issues are welcome; the conventions link to this repository's `CONTRIBUTING.md`.                                                                              |
| 11  | Status and roadmap         | No                                 | What works today and what is next, linked to the issues or the project, never a list that will go stale.                                                                                          |
| 12  | Licence                    | Yes                                | The notice "© <year> <owner>. All rights reserved." (BDR-006). No `LICENSE` file that grants rights.                                                                                              |
| 13  | Credits, FAQ               | No                                 | Only when there is something to say.                                                                                                                                                              |

### What changes per kind of repository

- **Shared infrastructure** (`cdk-platform-infra`). The diagram shows the stacks and what each creates.
  Usage is what other repositories consume from it: the SSM parameter prefix they read, linked to the
  stack that publishes it.
- **Backend services** (`cdk-bff-subscriptions`, `cdk-modulith-core`). The diagram shows the stacks and
  the request path through them. Usage is one `curl` example per kind of route, such as an anonymous route
  and a route behind the session, with the route table linked rather than copied.
- **The web monorepo** (`web-subscriptions`). Screenshots of the main screens come first in Usage. The
  local run includes the mock mode, so a reader can try it without an AWS account.
- **This context repository** (`ai-product-engineering-context`). It is the portfolio's start page: what
  Chocala is, the deployed architecture, where it is heading (in prose, linked to
  [`architecture/target-system.md`](../architecture/target-system.md), never drawn), the repositories
  with one line each, how to read the decisions, and the method. It deploys nothing, so it has no Costs or Deploy section; its tests are `make check`.

### The organization's profile README

`chocala-cloud/.github` holds `profile/README.md`, the page GitHub shows on the organization. It follows
the same sections as a repository's README, in the same order, consolidated for the whole organization:

- **Title and summary**: what Chocala is in two sentences, then a table of the repositories, one line
  each, with their CI badges; the context repository comes first, as the place to start.
- **Architecture**: the deployed view, linked from the context repository's image rather than copied,
  with one line per repository, and a link to the agreed target.
- **Costs**: one table in the standard's shape, with one row per repository instead of per service, a
  row for the shared services and one for tax, summing to the whole organization's total per
  environment. Each repository's README breaks its own row down.
- **Getting started, deploy, tests and security**: what all the repositories share, with one row or line
  per repository where they differ, and links to each repository's README for the details.

It follows the rules below, and it links rather than repeats.

## Rules and Conventions

- **Every section the table marks as required is present**, under a heading a reader can find, in the
  table's order.
- **Reference, never copy** ([ADR-013](../methodology/ADR-013-content-origin.md)). Values the code
  defines, such as routes, SSM parameter names, environment variables, tool versions and stack lists,
  are summarised in a sentence and linked to the file that defines them. A README never carries a full
  copy of a route table, a parameter contract or a configuration file.
- **Every command works when pasted.** Each command is run before the pull request merges, and the README
  states the date: "Commands verified on YYYY-MM-DD".
- **The diagram shows what is deployed, never the target**, and states the date it was read from the
  code. The target lives in this repository's documents. The diagram is a `*.drawio.svg`
  ([ADR-028](../methodology/ADR-028-diagrams-drawio-svg.md)), with alt text and with prose that names the
  same components.
- **Costs are measured, not estimated**, from Cost Explorer, per environment, with the month stated. The
  owner approves any figure before it is published.
- **Costs are always one table**, the same in every repository: a sentence naming the month and the
  currency, then the columns `Service and resource`, `Development` and `Production`, with the figures
  right-aligned; one row per service the repository runs, a bold `This repository` total, and a last row
  for the whole account, every repository and tax included. A note under the table says how the split
  was made (by service, or by the `Project` cost allocation tag once it is active) and that every figure
  but the last row is before tax.
- **No secrets and nothing that identifies an account**: no AWS account IDs, no ARNs that contain one, no
  tokens, no personal email addresses. Public domain names such as `chocala.cloud` are fine.
- **Images live in `.github/readme/`.** `docs/` is git-ignored in every repository, so an image there
  would not reach GitHub. This context repository is the exception: its README links the image of the
  document that owns the view, so one view stays one file.
- **Links to other repositories are absolute**, `https://github.com/chocala-cloud/<repo>`, because a
  README is read on GitHub, where `${AVILA_REPOS_ROOT}` means nothing.
- **Written in English**, front-loaded and plain: short sentences, no jargon a newcomer cannot look up.
- **Kept current in the same pull request.** A change to the commands, the architecture, the deploy or
  the tests updates the README in the pull request that makes it.
- **The owner reviews every README before its repository goes public**, and any README that names
  money or people.

## Exceptions

- **This context repository** has no Costs or Deploy section, because it deploys nothing.
- **A repository that is not public yet** may keep a shorter README until its turn in AVL-50's phase 4;
  it meets this standard before it goes public.

## Related Decisions

- [BDR-006](../business-decisions/BDR-006-public-repositories-one-organization-per-product.md): the
  repositories go public, all rights reserved, one organization per product.
- [ADR-021](../decisions/ADR-021-rename-github-organization-to-chocala-cloud.md): the organization is
  `chocala-cloud`, which the absolute links use.
- [ADR-028](../methodology/ADR-028-diagrams-drawio-svg.md): every diagram is a draw.io SVG with the
  diagram embedded.
- [ADR-009](../methodology/ADR-009-context-md-agent-skills.md): `CONTEXT.md` is for agents, so the README
  does not repeat it.
- [ADR-013](../methodology/ADR-013-content-origin.md): reference, never copy.
