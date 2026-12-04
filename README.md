# Chocala — product and engineering context

[![validate](https://github.com/chocala-cloud/ai-product-engineering-context/actions/workflows/validate.yml/badge.svg)](https://github.com/chocala-cloud/ai-product-engineering-context/actions/workflows/validate.yml)

The design, the decisions and the working method behind Chocala, written down as code so that people
and AI assistants read the same source of truth. Start here to see what the system is, what runs in
AWS today, and why it is built the way it is.

## Why this repository exists

A system's code shows what it does, not why. The reasons end up scattered across tickets, chats and
people's heads, and they get lost. This repository keeps them in one place, reviewed like code:

- **The decisions**, as immutable records: architecture decisions (ADRs) in
  [`decisions/`](decisions/README.md) and business decisions (BDRs) in
  [`business-decisions/`](business-decisions/README.md).
- **How the system works**: its architecture, its runtime flows, its data models and the rules every
  repository follows.
- **The method** that keeps all of this current, in [`methodology/`](methodology/README.md).

It is written for two readers at once. A person reads it to understand the system before changing it.
An AI assistant reads it, live and on demand, to design and review changes that stay consistent with
what was already decided. Every choice in the code repositories can be followed back to the record
that made it.

## Chocala in one minute

Chocala is a SaaS where the members of an organization recognise each other with kudos, against the
values their company chooses ([BDR-001](business-decisions/BDR-001-kudos-recognition-rules.md)). Plans
are priced per person, and the free plan caps the kudos
([BDR-003](business-decisions/BDR-003-plans-priced-per-person.md)).

What works today is the base every feature builds on:

- the public landing page;
- sign-in through Amazon Cognito's managed login, with the session kept on the server, so the browser
  holds only a cookie ([ADR-003](decisions/ADR-003-authenticate-with-cognito-managed-login.md));
- the first onboarding step, which creates the person's profile
  ([`flows/onboarding.md`](flows/onboarding.md)).

Organizations, the product tour and the kudos themselves are agreed in the decisions and not built
yet ([BDR-005](business-decisions/BDR-005-mvp-first-steps.md)).

## Architecture

### What is deployed

[![Chocala on AWS: what is deployed, by repository and CloudFormation stack](infrastructure/aws-architecture-current.drawio.svg)](infrastructure/aws-architecture-current.drawio.svg)

The diagram shows what runs in AWS, read from `main` of each repository on 2026-12-01. Development and
production are identical, each in its own AWS account
([ADR-001](decisions/ADR-001-separate-aws-accounts-per-environment.md)), in `eu-west-1`; only the
wildcard certificate and the origin-verify secret are created in `us-east-1`. Each coloured
box is a repository and each dashed box is a CloudFormation stack it deploys.

- **`web-subscriptions`** deploys **Amplify Hosting**, which serves the landing page and the
  subscriptions app with server-side rendering
  ([ADR-004](decisions/ADR-004-host-frontends-on-amplify-hosting.md)).
- **`cdk-bff-subscriptions`** is the web's entry to the API. It has an **API Gateway HTTP API** and two
  **Lambda** functions. The `auth` function serves the five `/auth/*` routes and
  `GET /v1/identities/me`; the session authorizer runs before every `/v1/*` route. Sessions and
  identities live in **DynamoDB**, refresh tokens are encrypted with **KMS**, and the client secret and
  login-state secret are in **Secrets Manager**. **CloudWatch** alarms publish to an **SNS** topic.
- **`cdk-modulith-core`** holds the domain modules. Today that is the person module: one **Lambda**
  function that serves `POST /v1/people` and `GET /v1/people/me` on the BFF's HTTP API and writes the
  `persons` table in **DynamoDB**.
- **`cdk-platform-infra`** is the shared base. It has **Route 53** for `chocala.cloud` and
  `dev.chocala.cloud`, the **Cognito** User Pool with its managed login at `auth.<zone>`, **SES** for
  its email, an **ACM** wildcard certificate, and the **EventBridge** platform bus, which has no
  publisher yet.

A request goes like this. The browser loads the apps from Amplify and signs in on Cognito's managed
login. The subscriptions app forwards the browser's `/api/*` calls to the HTTP API, and its server-side
rendering calls the API directly. The `auth` function exchanges the code at Cognito's token endpoint and
keeps the session. Each `/v1/*` route checks the session in the authorizer first, then reaches the
function that owns it.

This view, its legend and the agreed target, drawn apart from it, are in
[`infrastructure/aws-architecture.md`](infrastructure/aws-architecture.md). The system context and the
containers are in [`architecture/`](architecture/README.md). Every diagram in this repository is a
draw.io file that draw.io opens and edits directly
([ADR-028](methodology/ADR-028-diagrams-drawio-svg.md)).

### Where it is heading

The target agreed in the decisions so far is told in one view,
[`architecture/target-system.md`](architecture/target-system.md), with each piece linked to the decision
behind it. In short:

- **Channels.** The mobile app becomes the main place to give a kudo, as quickly as a like, and Slack and
  Teams let people give one without leaving the chat. The web stays the home of administration and comes
  first ([BDR-004](business-decisions/BDR-004-mobile-first-kudos-and-chat-channels.md)).
- **Entries.** A public API entry, behind CloudFront and WAF, serves the mobile app with the same user
  context as the web entry ([ADR-007](decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)).
- **Domain.** The modulith grows to five modules (person, organizations with their teams, subscriptions,
  billing and kudos), each one HTTP function, with side effects as events on the platform bus
  ([ADR-017](decisions/ADR-017-function-granularity-and-cross-boundary-communication.md)) and Stripe as
  the payment engine ([ADR-014](decisions/ADR-014-subscriptions-and-billing-boundary.md)).
- **Next.** The MVP's first steps: the organization, its teams, the guided tour and the first kudo
  ([BDR-005](business-decisions/BDR-005-mvp-first-steps.md)).

The target's AWS picture is in [`infrastructure/aws-architecture.md`](infrastructure/aws-architecture.md).
This README draws only what is deployed
([ADR-028](methodology/ADR-028-diagrams-drawio-svg.md)).

## The repositories

| Repository                                                                                          | What it does                                                                                         | Guide for its code                                     |
| --------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| [`web-subscriptions`](https://github.com/chocala-cloud/web-subscriptions)                           | The landing page and the subscriptions app: Next.js in a Turborepo monorepo, on Amplify Hosting      | [`CONTEXT.md`](repos/web-subscriptions/CONTEXT.md)     |
| [`cdk-bff-subscriptions`](https://github.com/chocala-cloud/cdk-bff-subscriptions)                   | The web's API entry: the HTTP API, sign-in, sessions and the session authorizer                      | [`CONTEXT.md`](repos/cdk-bff-subscriptions/CONTEXT.md) |
| [`cdk-modulith-core`](https://github.com/chocala-cloud/cdk-modulith-core)                           | The domain modules as a modular monolith; each module registers its own routes on the web's HTTP API | [`CONTEXT.md`](repos/cdk-modulith-core/CONTEXT.md)     |
| [`cdk-platform-infra`](https://github.com/chocala-cloud/cdk-platform-infra)                         | The shared base: DNS, certificates, the Cognito User Pool and its email, the event bus               | [`CONTEXT.md`](repos/cdk-platform-infra/CONTEXT.md)    |
| [`ai-product-engineering-context`](https://github.com/chocala-cloud/ai-product-engineering-context) | This repository: the decisions, the architecture and the method                                      | [`AGENTS.md`](AGENTS.md)                               |

The infrastructure is AWS CDK in every repository, deployed by GitHub Actions through OIDC, with no
long-lived credentials ([ADR-006](decisions/ADR-006-github-actions-oidc-to-aws.md)). Repositories share
values through SSM Parameter Store, never through CloudFormation exports
([ADR-002](decisions/ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)). The full map is
[`repos.md`](repos.md).

## How to read this repository

To understand the system in half an hour, read these in order:

1. [`architecture/system-landscape.md`](architecture/system-landscape.md): every component and what
   talks to what, current and target.
2. [`infrastructure/aws-architecture.md`](infrastructure/aws-architecture.md): the AWS services and
   the calls between them.
3. [`flows/sign-in.md`](flows/sign-in.md): one journey end to end, across three repositories.
4. [`decisions/README.md`](decisions/README.md) and
   [`business-decisions/README.md`](business-decisions/README.md): the index of every decision.

Before changing a repository, read its `CONTEXT.md` under [`repos/`](repos/README.md) and the rules in
[`patterns/`](patterns/README.md). An AI assistant starts at [`AGENTS.md`](AGENTS.md).

The folders follow [arc42](https://arc42.org), a standard template for architecture documentation:

| Path                                                  | What's inside                                            | arc42 |
| ----------------------------------------------------- | -------------------------------------------------------- | ----- |
| [`methodology/`](methodology/README.md)               | How this repository is built and maintained              | —     |
| [`skills/`](skills/README.md)                         | How this repository is operated: the four procedures     | —     |
| [`decisions/`](decisions/README.md)                   | Architecture Decision Records (ADRs)                     | §9    |
| [`business-decisions/`](business-decisions/README.md) | Business Decision Records (BDRs)                         | §1/§2 |
| [`architecture/`](architecture/README.md)             | System context and containers: what talks to what        | §3/§5 |
| [`flows/`](flows/README.md)                           | End-to-end runtime flows across services                 | §6    |
| [`data-models/`](data-models/README.md)               | Core domain entities and their relationships             | §5    |
| [`patterns/`](patterns/README.md)                     | Rules every repository follows                           | §8    |
| [`infrastructure/`](infrastructure/README.md)         | Deployment, environments and AWS services                | §7    |
| [`integrations/`](integrations/README.md)             | External systems                                         | §3    |
| [`tenants/`](tenants/README.md)                       | Per-tenant customizations                                | §8    |
| [`repos/`](repos/README.md)                           | One `CONTEXT.md` per repository, for working in its code | §1/§5 |
| [`engineering-corpus/`](engineering-corpus/README.md) | General engineering principles                           | §8    |
| [`prompts/`](prompts/README.md)                       | Versioned system prompts for agents                      | —     |
| [`glossary/`](glossary/README.md)                     | The domain's vocabulary, one file per bounded context    | §12   |
| [`risks/`](risks/README.md)                           | Known risks and technical debt, one per file             | §11   |
| [`repos.md`](repos.md)                                | Map of every repository                                  | §1/§5 |
| [`AGENTS.md`](AGENTS.md)                              | The entry point for AI assistants                        | —     |
| [`CONTRIBUTING.md`](CONTRIBUTING.md)                  | Branches, commits and the checks before a pull request   | —     |

`docs/` is a local scratch space: it is git-ignored and nothing in it is a source of truth.

## The method

The method is itself a set of decisions, the methodology ADRs in [`methodology/`](methodology/README.md).
In short:

- **Documentation as code.** Markdown in Git, changed by pull request and checked in CI
  ([ADR-001](methodology/ADR-001-docs-as-code.md)).
- **Decisions are immutable.** An accepted ADR is never edited; a new one supersedes it
  ([ADR-004](methodology/ADR-004-adrs-immutable.md)). Architecture and business decisions are separate
  series ([ADR-012](methodology/ADR-012-decision-records-architecture-and-business.md)).
- **Reference, never copy.** Code, API specs and configuration are linked at their source, never pasted
  here, so nothing drifts ([ADR-013](methodology/ADR-013-content-origin.md)).
- **Decisions lead; descriptions follow.** A decision lands before the code that applies it. A flow or a
  data model is updated once the code ships, and a feature is not done until this repository reflects it
  ([ADR-017](methodology/ADR-017-feature-lifecycle.md),
  [ADR-018](methodology/ADR-018-versioning-main-source-of-truth.md)).
- **Written for people and agents.** Every document has frontmatter, opens with what it covers, is prose
  first and holds one subject ([ADR-006](methodology/ADR-006-writing-conventions.md)). Agents read it
  live, with no vector index ([ADR-007](methodology/ADR-007-ai-consumption-retrieval-strategy.md)).
- **AI drafts, a person owns.** An AI assistant may draft a document, but a named person curates it
  before it counts as current ([ADR-015](methodology/ADR-015-authorship-human-owned-ai-assisted.md)).

Four procedures operate the repository: understand, plan a feature, document, and backfill after a
ticket ships ([`skills/README.md`](skills/README.md)).

## Local setup

You need [direnv](https://direnv.net), Node.js 20 with npm, and Python 3.13 with PyYAML. CI pins the
same versions in [`.github/workflows/validate.yml`](.github/workflows/validate.yml); with
[uv](https://docs.astral.sh/uv/), PyYAML needs no install.

Documents cite files in the code repositories as `${AVILA_REPOS_ROOT}/<repo>/<path>`
([ADR-024](methodology/ADR-024-env-anchored-repo-references.md)). `AVILA_REPOS_ROOT` is the folder that
holds the repositories side by side, one folder per repository, named as on GitHub. Set it once:

```bash
direnv allow                                          # once, from the repository root
cp dotenvs/local/example.env dotenvs/local/local.env  # then set AVILA_REPOS_ROOT in local.env
make require-env                                      # prints AVILA_REPOS_ROOT=…
npm ci                                                # Prettier and markdownlint
```

`.envrc` loads `dotenvs/default.env`, then the git-ignored `dotenvs/local/local.env`. There is no default
for `AVILA_REPOS_ROOT`: if it is unset, `.envrc` stops with an error. Without direnv, export the variable
in your shell instead.

## Checks

```bash
make check PYTHON="uv run --no-project --quiet --with pyyaml python3"
```

Without uv, `make check` uses `python3` with PyYAML installed. It runs every blocking check:

- the frontmatter of every document;
- every link inside the repository;
- every `${AVILA_REPOS_ROOT}` reference, which must be concrete and resolve on disk when the variable is
  set;
- the always-loaded digest of the methodology's constraints, which must match the ADRs
  ([ADR-027](methodology/ADR-027-always-loaded-constraints-digest.md));
- Prettier formatting and markdownlint.

The [`validate`](.github/workflows/validate.yml) workflow runs the same checks on every pull request, and
weekly flags documents older than 90 days
([ADR-016](methodology/ADR-016-freshness-review-gate.md)). `make test-ci` tests the validators
themselves.

Commands verified on 2026-12-02.

## Using it with an AI assistant

- **Interactively:** open the code repository you are working in with Claude Code or Cursor, and add a
  local clone of this repository with `/add-dir`
  ([ADR-019](methodology/ADR-019-discoverability.md)). The assistant starts at [`AGENTS.md`](AGENTS.md).
- **In review:** a CI review agent is to check each pull request against this repository, advising and
  blocking only on a clear contradiction of an ADR. The agent is not chosen yet
  ([ADR-011](methodology/ADR-011-ai-mr-review-against-context.md)).

## Security

This repository holds no secrets, no credentials and no AWS account IDs. It names AWS resources by their
SSM Parameter Store paths and records only content anyone in the company may see
([ADR-012](methodology/ADR-012-decision-records-architecture-and-business.md)). To report a vulnerability
in any Chocala repository, use the repository's **Security** tab and choose **Report a vulnerability**,
rather than opening a public issue.

## Contributing

Contributions are by invitation; issues are welcome. Branches, commit messages and the checks a pull
request must pass are in [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Status

The method and the decisions are `proposed`. A person ratifies each one by merging the pull request that
marks it `accepted`, then runs `make constraints` to regenerate the digest. Most documents are
`needs-review`: an AI assistant drafted them from the code, and each says when it was drafted and what
it was read from. Each repository's tickets are GitHub issues named `AVL-<n>`.

## Licence

© 2026 Anderson Gonzalez. All rights reserved.
