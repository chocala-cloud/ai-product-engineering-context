---
type: pattern
scope: repo:web-subscriptions
section_path: arc42/§8-crosscutting
last_updated: 2026-09-24
status: needs-review
tags:
  [
    web-subscriptions,
    design-tokens,
    style-dictionary,
    tokens-studio,
    chakra-ui,
    theming,
    tenants,
    dark-mode,
  ]
related_docs:
  [
    repos/web-subscriptions/CONTEXT.md,
    repos/web-subscriptions/ARCHITECTURE.md,
    tenants/README.md,
    methodology/ADR-020-tenant-customizations.md,
  ]
---

# Pattern: Design tokens pipeline (Figma → JSON → Chakra theme)

> `status` is `needs-review`: AI-drafted from the code on 2026-09-24; awaiting a named human's
> curation (ADR-015). Verify every claim below before relying on it.

## Summary

Look and feel in `${AVILA_REPOS_ROOT}/web-subscriptions` is driven by **design tokens, never by values
written in components**: token JSON exported from Figma (Tokens Studio format) is compiled by Style
Dictionary into TypeScript, `@repo/ui` maps that output into a Chakra UI v3 theme with semantic tokens
for light and dark mode, and the apps only ever reference the semantic names. The pipeline already
supports per-tenant overrides, so the platform is single-brand today and tenant-ready by construction.
Restyling means editing JSON and rebuilding, not touching components.

## How It Works Here

**Sources** live in `${AVILA_REPOS_ROOT}/web-subscriptions/packages/design-tokens/tokens/`:

| File                | Holds                                                                                        |
| ------------------- | -------------------------------------------------------------------------------------------- |
| `primitives.json`   | Raw scales: colour ramps (50–950), spacing, radii, font sizes/weights, line heights, shadows |
| `semantic.json`     | Light-mode roles (`text.*`, `bg.*`, `border.*`, palette roles) referencing primitives        |
| `dark.json`         | Dark-mode overrides for the semantic roles                                                   |
| `tenants/<id>.json` | Optional per-tenant overrides; the folder holds only a `.gitkeep` today                      |

The `$description` of `semantic.json` records its origin: a Chakra UI Figma kit node.

**Build** — `${AVILA_REPOS_ROOT}/web-subscriptions/packages/design-tokens/scripts/build-tokens.js`
runs Style Dictionary 5 with the Tokens Studio transforms (`@tokens-studio/sd-transforms`) using three
configurations from `${AVILA_REPOS_ROOT}/web-subscriptions/packages/design-tokens/config.js`: the base
(primitives + semantic → `build/base/tokens.ts` and `tokens.css`), dark mode (→ `build/dark/tokens.ts`,
emitted in Chakra's `{ _dark: value }` shape), and one build per file discovered in `tokens/tenants/`
(→ `build/tenants/<id>/tokens.ts`). Two custom formats (`chakra/tokens`, `chakra/semantic-tokens`)
produce the nested `{ value }` objects Chakra expects. `build/` is git-ignored and regenerated on every
`turbo build` because every other task depends on `^build` — the apps cannot compile without it. A
`--watch` mode rebuilds on JSON changes.

**Theme mapping** — `${AVILA_REPOS_ROOT}/web-subscriptions/packages/ui/src/theme/base-theme.ts`
imports the generated `tokens`, converts each group generically with `toChakraTokens()` into Chakra
`theme.tokens` (colours = primitives ∪ semantic, spacing, radii, font sizes/weights, line heights,
shadows, fonts), and defines the **semantic tokens the components use** — `bg.canvas`, `bg.surface`,
`bg.muted`, `fg.default`, `fg.muted`, `fg.subtle`, `border.default`, `border.subtle`, `border.muted` —
each as `{ base, _dark }` referencing primitive colours. Breakpoints are fixed there too. The extraction
is deliberately brand-agnostic: **brand decisions live in the JSON, not in this file**.

**Tenants** — `${AVILA_REPOS_ROOT}/web-subscriptions/packages/ui/src/theme/tenant-themes.ts` keeps a
registry `tenantOverrides` (empty today) merged over the base config with Chakra's `mergeConfigs`;
`getTenantTheme(tenantId)` falls back to the base theme. `UIProvider`
(`${AVILA_REPOS_ROOT}/web-subscriptions/packages/ui/src/providers/ui-provider.tsx`) takes an optional
`tenantId`, so switching brand is a prop at the root of an app. Adding a tenant is three steps: the
override JSON, a registry entry, `<UIProvider tenantId="…">`.

**Colour mode** — `ColorModeProvider` wraps `next-themes` with `attribute="class"`, default `system`,
optional `forcedColorMode`; the class is set on `<html>`, so every root layout renders
`<html suppressHydrationWarning>` (both apps do). `useColorMode` / `useColorModeValue` and
`ColorModeToggle` come from `@repo/ui`.

**Operating procedure** — the repository ships a Claude Code skill for palette/typography changes and
tenant additions: `${AVILA_REPOS_ROOT}/web-subscriptions/.claude/skills/design-tokens-workflow/SKILL.md`.
It is the step list to follow; this document is the map.

```mermaid
flowchart LR
  figma["Figma · Tokens Studio"] --> json["tokens/*.json<br/>primitives · semantic · dark · tenants/"]
  json --> sd["Style Dictionary 5<br/>+ sd-transforms"]
  sd --> build["build/ (git-ignored)<br/>base · dark · tenants/&lt;id&gt;"]
  build --> theme["@repo/ui base-theme.ts<br/>tokens + semanticTokens {base,_dark}"]
  theme --> registry["tenant-themes.ts<br/>(empty registry)"]
  registry --> provider["UIProvider(tenantId)<br/>+ next-themes class on &lt;html&gt;"]
  provider --> apps["apps/landing · apps/subscriptions<br/>bg.canvas · fg.muted · border.default"]
```

The diagram restates the prose: JSON is the source, Style Dictionary generates, `@repo/ui` maps, the
provider selects a tenant, apps consume semantic names only.

## Rules and Conventions

- Components and apps use **semantic tokens only** (`bg.*`, `fg.*`, `border.*`); no hex, `rgba(`, or
  raw palette steps such as `red.500`.
- Never edit the generated `${AVILA_REPOS_ROOT}/web-subscriptions/packages/design-tokens/build` — git-ignored.
- Brand values change in the JSON files; `base-theme.ts` stays a generic extraction. A new brand scale
  is mapped to semantic roles in `base-theme.ts` once, then used by name.
- Keep WCAG AA contrast (4.5:1 for body text) in both light and dark.
- Per-tenant differences are overrides in `tokens/tenants/<id>.json` plus a registry entry — never a
  fork of components (this is the repository-level realisation of
  [`methodology/ADR-020-tenant-customizations.md`](../../../methodology/ADR-020-tenant-customizations.md)).
- After a token change: rebuild, run `@repo/ui` tests, review light and dark in Storybook, grep
  components for hardcoded colours.

## Exceptions

- `base-theme.ts` hardcodes **breakpoints** and the `{ base, _dark }` pairing of the nine semantic
  roles; those are structural, not brand, and are the accepted exception to "everything comes from JSON".
- The generated `build/dark/tokens.ts` exists but `base-theme.ts` defines its dark values inline via
  `_dark` references to primitives rather than importing the dark build. Whether the dark build is
  wired anywhere is **not verified** — a curator should confirm before relying on `dark.json` edits.

## Related Decisions

- None recorded for the pipeline itself (Tokens Studio + Style Dictionary + Chakra v3 is a repository
  choice described in its `README.md`). Tenant theming realises
  [`methodology/ADR-020-tenant-customizations.md`](../../../methodology/ADR-020-tenant-customizations.md)
  on the frontend axis; see [`tenants/README.md`](../../../tenants/README.md) for where a tenant's
  customizations are documented.
