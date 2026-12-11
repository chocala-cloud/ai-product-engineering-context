---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-12-11
status: proposed
authors: []
tags:
  [
    documents,
    s3,
    presigned-urls,
    uploads,
    member-import,
    step-functions,
    distributed-map,
    eventbridge,
    paid-plan,
    modulith,
  ]
related_docs:
  [
    business-decisions/BDR-005-mvp-first-steps.md,
    decisions/ADR-001-separate-aws-accounts-per-environment.md,
    decisions/ADR-009-authorization-with-cedar-policies.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    decisions/ADR-019-notifications-module-command-queue-ses.md,
    patterns/communication-across-boundaries.md,
  ]
---

# ADR-020: Files go through a documents module that signs direct uploads to S3 by organization and purpose; a member import is a Step Functions workflow started by the uploaded document

**Status:** Proposed
**Date:** 2026-11-23 (revised 2026-12-11)
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-11-23 for AVL-46 from the designs the author approved on 2026-11-22 (the documents
> module, option U2 of the research, and the import parsed in the backend) and agreed on 2026-11-23. It
> is the ADR that [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 11 asks for
> before bulk import ships. **Bulk import belongs to the paid plan**
> ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decisions 4, 8 and 10), so nothing here is
> built in the MVP's first stage. A named human must own this record — verify every claim and fill
> **Authors** — before it is accepted (ADR-015). No code exists.
>
> **Revised on 2026-12-11 for AVL-46** (still `proposed`), from the author's decision of that day
> ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)): adding a member finds or creates the invitee's Cognito user and identity, and members are keyed
> `orgId` / `personId` with no `memberEmails` guard. Each imported row does the same, so a batch also
> respects Cognito's quota for creating users (decision 1, step 5).

## Overview

Every file a person gives the platform, starting with the member import of the paid plan, goes through
one module, `documents`, in `cdk-modulith-core`. The browser never sends a file through a Lambda
function: `documents` signs a short-lived upload to an S3 key that encodes the organization and the
file's purpose, and the browser uploads straight to S3. When the object lands, `documents` publishes
`document.uploaded` on the platform bus. A member import is then a Step Functions workflow of the
organizations module, started by that event, which normalizes the file and adds its rows in batches
through the same use case as adding one member.

## Motivation / Context

- **Bulk import needs a file.** [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decision 4
  imports a CSV (any spreadsheet exports one) with one row per member. The author asked on 2026-11-22
  that the backend, not the browser, parse it, and that a `documents` module generate the upload link.
- **Thousands of rows do not fit one request.** Each row is its own transaction (ADR-012 decision 11):
  the member and its invitation (the `memberEmails` guard until 2026-12-11). Thousands in series exceed an API request's
  time and risk a Lambda function's fifteen-minute limit, with no progress to show and no way to resume.
- **More files will come.** Avatars, exports and attachments will each need signing, a key layout,
  access rules and a lifecycle. A module per capability would repeat them.
- **Rules already in force.**
  - No Lambda function waits on another, and long multi-step processes use Step Functions
    ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decisions 2 and 5).
  - A module writes only its own data
    ([`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md)).
  - Each environment is its own AWS account
    ([ADR-001](ADR-001-separate-aws-accounts-per-environment.md)).

## Decision

1. **`documents` is a module of `cdk-modulith-core`**, with its own data and function stacks per the
   repository's convention. It owns one S3 bucket per environment: encrypted, public access blocked,
   TLS only. Its HTTP surface is one function
   ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decision 1) with an
   organization-scoped route to request an upload link (provisional name
   `POST /v1/documents/upload-links`, fixed with the other route names).
2. **The key encodes the organization and the purpose**:
   `<orgId>/<purpose>/<level>=<value>/…/<name>.<ext>`.
   - No environment prefix, since each environment is its own account.
   - The key is immutable, so only stable attributes enter it, and never personal data. Each purpose
     names its levels, such as `stage=original`; a prefix filters only from left to right.
   - A path is refused if it has more than eight segments, more than 900 characters, or control
     characters or quotes.
   - `documentId` is the base64url of the path below `<orgId>`. The `orgId` always comes from the
     authorizer context, never from the identifier
     ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 7).
3. **A purpose registry in code** declares, for each purpose:
   - who may upload, decided by Cedar ([ADR-009](ADR-009-authorization-with-cedar-policies.md));
   - the maximum size and the allowed content types;
   - its levels and how its file is named;
   - which module may read or write which of its stages.

   The first purpose is `member-import`, for `org_admin` and `member_admin`, with the stages
   `original`, `normalized` and `errors` and a ULID as its file name.

4. **Uploads use a presigned POST valid for five minutes** (the valet-key pattern). The policy fixes the
   exact key, a `content-length-range` and the content type, so S3 itself refuses anything else.
   Downloads, when a purpose needs them, are presigned GETs of at most five minutes, served as
   attachments.
5. **`document.uploaded` announces a stored file, never its content** (the claim-check pattern). S3
   publishes `Object Created` to the account's default EventBridge bus. A rule of `documents` sends it
   to `publish-uploaded`, which reads the organization, the purpose and the `documentId` from the key,
   and puts `document.uploaded { orgId, purpose, documentId, size, contentType }` on the platform bus.
   `documents` does not know who consumes it.
6. **Access to a purpose's stages is granted by the bucket policy.** For `member-import`, the
   organizations module's import functions may read `stage=original` and write `stage=normalized` and
   `stage=errors`, and nothing else. Because the key begins with `orgId`, lifecycle rules select a
   purpose by object tag, not by prefix.
7. **No catalog table yet.** Nothing lists documents in the first screens, so the S3 listing is the
   index. A catalog, a table or S3 Metadata queried with Athena, arrives with the first screen that
   lists or filters documents.
8. **A member import is a Step Functions Standard workflow of the organizations module**, started by
   `document.uploaded` with `purpose = member-import`:
   1. An EventBridge rule of organizations starts the workflow directly, with no function in between.
      The rule retries, and keeps an event it cannot deliver in its dead-letter queue.
   2. The first state writes the `memberImports` item (key `orgId` / `documentId`, `status: importing`)
      under `attribute_not_exists`. A repeated event ends there.
   3. `import-normalize` reads the original file, CSV or Excel, checks its columns and formats, and
      writes a clean CSV to `stage=normalized`. A file that is wrong as a whole ends the import as
      `failed`, with its reason, and creates nothing.
   4. A Distributed Map reads the clean CSV and hands batches of 25 rows, with the `orgId` and the
      `documentId`, to `import-batch`, with a few batches at a time so DynamoDB is not flooded. It
      tolerates failed rows and can be redriven.
   5. `import-batch` calls, for each row, the same use case as adding one member: one transaction
      writes the member and its invitation, after finding or creating the invitee's identity
      ([ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md)), and the resend rules of ADR-012 decision 11 apply. `sourceRef` (`documentId#row`), kept
      on the member, recognises a retried row. Creating Cognito users has a per-second quota of its own,
      so the Map's concurrency and the batch size respect it. A row that
      fails is recorded in the result and does not stop the batch.
   6. At the end of its batch, `import-batch` makes one update to `memberImports`. It adds the rows that
      succeeded and failed, conditioned on that batch's marker not being in `processedBatches`, so a
      retried batch is not counted twice. It does not change the import's status.
   7. The last state marks the import `completed` and writes the failed rows, with their reasons, to
      `stage=errors`.

   While it runs, the web asks for its progress every few seconds through an organization-scoped route
   (provisional name `GET /v1/member-imports/{documentId}`). Before the item exists, because the event
   is still travelling, the screen shows "processing". Each invitation the import writes is emailed
   through the notifications module, at the rate SES accepts
   ([ADR-019](ADR-019-notifications-module-command-queue-ses.md) decision 5).

9. **`memberImports`** (`orgId` / `documentId`), owned by organizations, holds `status` (`importing`,
   `completed`, `failed`), the counts of rows `succeeded` and `failed`, `processedBatches`, the reason
   of a failed file, the member who started it, and timestamps.

### Monitoring

The workflow's failed and timed-out executions alarm, as do the rule's dead-letter queue and
`publish-uploaded`'s errors. The organizations dashboard shows imports by status.

## Alternatives Considered

### Alternative A: The upload stays in organizations (option U1 of the research)

- **Description:** The organizations module signs its own upload link and owns a bucket for imports.
- **Pros:** One module less while imports are the only files.
- **Cons:** Every later capability with files repeats the signing, the key layout, the bucket policy
  and the lifecycle.
- **Rejected because:** The author chose a `documents` module on 2026-11-22. The research rated U2 at 75%
  and U1 at 55%.

### Alternative B: The browser parses the file and sends the rows

- **Description:** The web reads the CSV or Excel file and sends the rows in requests.
- **Pros:** No upload and no workflow.
- **Cons:** Parsing Excel in the browser is heavy; the backend must validate every row anyway; a closed
  tab stops the import halfway.
- **Rejected because:** The author asked that the backend parse the file (2026-11-22).

### Alternative C: One function processes the whole file

- **Description:** A single Lambda function reads the file and adds every row.
- **Pros:** The simplest code.
- **Cons:** Thousands of transactions in series risk the fifteen-minute limit, and there is no partial
  progress, no tolerated failure and no redrive.
- **Rejected because:** The Distributed Map gives batching, tolerated failures and redrive.

### Alternative D: S3 notifies organizations directly

- **Description:** The bucket's notification starts the import, with no `document.uploaded`.
- **Pros:** One hop less.
- **Cons:** organizations would depend on the documents bucket and its key format, and the fact that a
  document was stored would not belong to its owner.
- **Rejected because:** The owner of a resource publishes its facts
  ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decision 4).

### Alternative E: A queue message per row

- **Description:** A function fans the rows out to SQS, and a consumer adds each one.
- **Pros:** No Step Functions.
- **Cons:** Nothing knows when the import ends, and the progress and the error file need custom code.
- **Rejected because:** The import is a real multi-step process with an end, which is what ADR-017
  decision 5 keeps Step Functions for.

## Risk Assessment — ITsec

- **Information impacted:** the imported files, which hold names, emails and titles, and the error
  file.
- **Trust principles at risk:** Confidentiality, Privacy, Integrity.
- **Risk rating:** MEDIUM.
- **Mitigation:**
  - an encrypted bucket with public access blocked and TLS only;
  - five-minute presigned links bound to one key, size and type;
  - no personal data in keys or events;
  - read and write grants per purpose and stage;
  - a lifecycle that expires each purpose's files (open item 2);
  - optional malware scanning (open item 1).

## Consequences

### Positive

- One place signs uploads, lays out keys and decides who reads what, for every future file.
- No function receives a file; S3 enforces the signed size and type.
- An import shows its progress, tolerates bad rows, never counts a batch twice and can be redriven.
- Importing and adding one member share the use case, so the rules of ADR-012 decision 11 hold for
  both.

### Negative

- A second module and a workflow before the first import works.
- The event travels for a moment after the upload, so the screen must accept an import that does not
  exist yet.
- The key layout is a contract: changing it later means moving objects.

### Constraints Introduced

- Files are uploaded straight to S3 with a presigned POST signed by `documents`; no Lambda function
  receives a file's body.
- An object key begins with `orgId` and the purpose, holds no personal data, and the `orgId` of a
  `documentId` is taken only from the authorizer context.
- A module reads or writes another module's files only through the stages the purpose registry and the
  bucket policy grant it.
- `document.uploaded` carries a reference to the file, never its content or a secret.
- A member import adds rows only through the use case that adds one member, and counts each batch once
  through `processedBatches`.
- Bulk import is offered only on the paid plan.

## Open items before acceptance

1. **Malware scanning**: whether uploads pass GuardDuty Malware Protection for S3 before
   `publish-uploaded` announces them.
2. **Retention** of each `member-import` stage.
3. **The import's limits**: the largest file and number of rows, and the sending rate SES needs for them
   ([ADR-019](ADR-019-notifications-module-command-queue-ses.md) decision 9).

## Next Steps

- With the paid plan: the documents module, then the import workflow in organizations, then the import
  screen in `web-subscriptions`.
- Name the routes with the rest of the route names.

## References

- [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) — bulk import and its plan (decisions 4,
  8 and 10).
- [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) — adding a member and resends (decision 11).
- [ADR-023](ADR-023-members-are-persons-and-invitations-provision-the-identity.md) — the invitee's
  identity, created when they are added.
- [ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) — one HTTP function per
  module, no chains, events from the owner, Step Functions for long processes (decisions 1, 2, 4 and 5).
- [ADR-019](ADR-019-notifications-module-command-queue-ses.md) — how each invitation is emailed.
- The key layout follows one the author has run in production before (2026-11-22).
- Patterns — Azure Architecture Center (vendor-neutral):
  [Valet Key](https://learn.microsoft.com/azure/architecture/patterns/valet-key) and
  [Claim Check](https://learn.microsoft.com/azure/architecture/patterns/claim-check).
- AWS — multi-tenant S3:
  [Partitioning and isolating multi-tenant SaaS data with Amazon S3](https://aws.amazon.com/blogs/apn/partitioning-and-isolating-multi-tenant-saas-data-with-amazon-s3);
  [Design patterns for multi-tenant access control on Amazon S3](https://aws.amazon.com/blogs/storage/design-patterns-for-multi-tenant-access-control-on-amazon-s3);
  [S3 performance per prefix](https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance.html);
  [Hive-style partitions in Athena](https://docs.aws.amazon.com/athena/latest/ug/partitions.html);
  [S3 Metadata tables](https://docs.aws.amazon.com/AmazonS3/latest/userguide/metadata-tables-overview.html).
- AWS — uploads and scanning:
  [Presigned POST policies](https://docs.aws.amazon.com/AmazonS3/latest/API/sigv4-HTTPPOSTConstructPolicy.html);
  [GuardDuty Malware Protection for S3](https://docs.aws.amazon.com/guardduty/latest/ug/gdu-malware-protection-s3.html).
- AWS — the workflow:
  [Distributed Map](https://docs.aws.amazon.com/step-functions/latest/dg/state-map-distributed.html),
  [ItemReader](https://docs.aws.amazon.com/step-functions/latest/dg/input-output-itemreader.html),
  [ItemBatcher](https://docs.aws.amazon.com/step-functions/latest/dg/input-output-itembatcher.html) and
  [processing a CSV with Distributed Map](https://docs.aws.amazon.com/step-functions/latest/dg/sample-dist-map-csv-process.html);
  [Orchestrating Lambda functions with Step Functions](https://docs.aws.amazon.com/lambda/latest/dg/with-step-functions.html);
  [Serverless Lens — Step Functions](https://docs.aws.amazon.com/wellarchitected/latest/serverless-applications-lens/aws-step-functions.html).
