---
type: pattern
scope: repo:web-subscriptions
section_path: arc42/§8-crosscutting
last_updated: 2026-10-12
status: needs-review
tags: [web-subscriptions, errors, AppError, ErrorMapper, user-facing-messages]
related_docs:
  [
    repos/web-subscriptions/CONTEXT.md,
    repos/web-subscriptions/patterns/env-validation-create-env.md,
  ]
---

# Pattern: Typed error hierarchy and user-facing mapping

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24; test path updated from the merged code for AVL-4 on 2026-10-12; awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.

## Summary

Every error the apps of `${AVILA_REPOS_ROOT}/web-subscriptions` raise or surface goes through two
small pieces of `@repo/utils`: a **typed hierarchy** rooted at `AppError` (a message, a stable `code`, an
HTTP-style `statusCode`) and an **`ErrorMapper`** that turns any thrown value into a message safe to show
a user, by code lookup with a conservative fallback — so internal detail never reaches the UI. A feature
that talks to a backend or a third party throws a subclass of `AppError`; the presentation layer maps it.

## How It Works Here

**The hierarchy** (`${AVILA_REPOS_ROOT}/web-subscriptions/packages/utils/src/errors/app-error.ts`):

- `AppError(message, code = 'APP_ERROR', statusCode = 500, options?)` — the base; keeps the native
  `cause` chain through `ErrorOptions`.
- `ConfigurationError(message, issues: string[])` — code `CONFIGURATION_ERROR`, status 500; carries
  the list of validation issues. Thrown by `createEnv()` when the environment is invalid
  ([`env-validation-create-env.md`](env-validation-create-env.md)).
- `BackendServiceError(message, backendError?, statusCode = 500)` — wraps a backend response payload
  (`code`, `message`, optional `details[]` of `{ name, reason }`); its `code` is the backend's code when
  present, else `BACKEND_ERROR`. Intended for the `IXxxService` adapters the repository's conventions
  describe — none exists yet.
- Type guards `isAppError(error)` and `isBackendErrorPayload(error)` (the latter accepts any object with
  a `code` or `message` key).

**The mapper** (`${AVILA_REPOS_ROOT}/web-subscriptions/packages/utils/src/errors/error-mapper.ts`):

`ErrorMapper` implements `IErrorMapper` with two operations. `extractErrorCode(error)` returns the code
of an `AppError`, the `code` of a raw backend payload, or `null`. `mapToUserMessage(error)` resolves in
order: a message registered for that code in the mapper's `messages` table → a fixed "service
unavailable" message when the error is an `AppError` with status 502–504 → the configurable fallback
("An unexpected error occurred. Please try again."). It never echoes `error.message`, which is the
point: internal text and backend details stay in logs.

A default instance `errorMapper` (no custom messages) is exported alongside the class; a feature with
domain-specific codes constructs its own `ErrorMapper({ messages: { PLAN_NOT_FOUND: '…' } })`, as the
package README shows.

Everything is exported from `${AVILA_REPOS_ROOT}/web-subscriptions/packages/utils/src/index.ts`; tests
live in `${AVILA_REPOS_ROOT}/web-subscriptions/packages/utils/src/__tests__/errors/errors.test.ts` (tests mirror the source folders since AVL-4) and count toward the 80% coverage gate.

**Where it is used today:** only `createEnv()` throws `ConfigurationError`. No component or route
handler maps errors yet — the pattern is in place ahead of the first backend integration.

## Rules and Conventions

- Throw subclasses of `AppError`, never bare `Error`, from anything a user action can reach. Give each
  a stable, upper-snake `code`; the code is the contract with the mapper, not the message.
- Anything rendered to a user passes through `ErrorMapper.mapToUserMessage()`. Do not interpolate
  `error.message` into JSX or a toast.
- Register user-facing texts per code in the mapper that owns the surface (a feature or a page), not in
  `@repo/utils`.
- Wrap backend/third-party failures in `BackendServiceError` with the original payload, preserving the
  upstream `code` so the mapper can act on it.
- Keep the 502–504 → "service unavailable" rule; it is the only status-based mapping and is
  deliberate.

## Exceptions

- Build-time configuration failures (`ConfigurationError` from `createEnv()`) are meant to be **loud and
  raw** in the build log — they are not mapped for users.
- `isBackendErrorPayload()` is intentionally loose (any object with `code` or `message`); do not rely on
  it to validate a payload shape.

## Related Decisions

- None recorded. The choice of a code-keyed mapper over per-component messages is a repository
  convention (`${AVILA_REPOS_ROOT}/web-subscriptions/CLAUDE.md`), not a decision record.
