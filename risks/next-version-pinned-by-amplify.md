---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-09-24
status: needs-review
risk_status: accepted
severity: low
owner: "@avila-labs-dev/platform"
tags: [risk, nextjs, typescript, amplify, dependencies, currency]
related_docs:
  [
    risks/README.md,
    decisions/ADR-004-host-frontends-on-amplify-hosting.md,
    repos/web-subscriptions/CONTEXT.md,
  ]
---

# Next.js and TypeScript are pinned to the majors Amplify Hosting supports

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24; awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.

`web-subscriptions` runs Next.js 15.5 and TypeScript 6 rather than the newer majors that were available when it was scaffolded, because Amplify Hosting's documentation supports Next.js up to 15 and Next 15 loads its configuration through TypeScript's JavaScript API, which TypeScript 7 no longer provides — the author verified that the build fails with TS 7 ([ADR-004](../decisions/ADR-004-host-frontends-on-amplify-hosting.md)). The pin is visible in the app manifests (e.g. `${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/package.json`) and shaped smaller choices: route protection in `middleware.ts` (the Next 15 name), Turbopack in `dev` only, `outputFileTracingRoot` at the monorepo root. The risk is **accepted**: it is the cost of the hosting decision, and it is reversible.

- **Risk:** The project stays one major behind on its framework and on TypeScript for as long as Amplify lags; security fixes depend on the 15.x line continuing to receive patches, and features or fixes that only land in Next 16 are unavailable. A related, already-visible symptom is the `postcss` override in `${AVILA_REPOS_ROOT}/web-subscriptions/pnpm-workspace.yaml`, needed because Next 15.5 pins a `postcss` version with open advisories.
- **Impact:** Low today — the 15 line is maintained — rising over time if Amplify's support for Next 16 is slow to arrive; a forced jump later means migrating two majors (Next and TypeScript) at once.
- **Mitigation / owner:** Watch Amplify Hosting's supported-versions page; when Next 16 is supported, upgrade Next and TypeScript together, rename `middleware.ts` to Next 16's `proxy.ts`, and re-evaluate Turbopack for `build`. Owner: whoever owns `web-subscriptions` ([`repos/web-subscriptions/CONTEXT.md`](../repos/web-subscriptions/CONTEXT.md)).
