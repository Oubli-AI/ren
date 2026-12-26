# Oubli — brand identity

Oubli is a local-first, editorial agentic browser for people who make things: builders, researchers,
and creators who want their browser to handle the busywork so their mind stays clear.

## Name

**Oubli.** French for *forgetting* — the relief of letting go. Oubli's agent remembers, researches,
coordinates, and builds in the background so you can forget everything except the work in front of you.

- Product: **Oubli**. Agent: **Oubli** ("Ask Oubli", "Teach Oubli", "Oubli is working").
- Wordmark: thin architectural uppercase **O U B L I** set in exact Panchang outlines (`default` 300 tracked +240, `hairline` 200 tracked +360) with an Electric Orange final *I* (`OubliWordmark`).
- Slogan: *In a world of to-do's, you need an AI Agent Browser that does...* (first-run show, sign-in page).
- Tagline: *Forget the busywork.* Build agent hook: *Let Oubli cook.*
- Internal identifiers keep the `ron` spelling: the `ron://` scheme, `ron-*` storage keys, `RON_*`
  env vars, Python modules and API routes. They are persisted or wired into
  other processes; renaming them would lose user state. Only what people read says Oubli.

## Voice

Editorial, crisp, calm, confident. Verbs first. Sentence case for body and UI; tracked uppercase for
micro-indices and mastheads. No filler buzzwords ("AI-powered", "magic", "supercharge"). Errors say
what happened and what to do.

## Colour — Obsidian Smoke & Electric Orange

One electric colour, used once per view: the meridian hairline, the wordmark's I, a caret, an active
edge. Never a button fill, a gradient or a glow. Everything else is ink on warm alabaster paper, or
bone on smoked obsidian.

| Token | Light | Dark | Use |
|---|---|---|---|
| Electric Orange (`ember` / `volt`) | 600 `#F05206` | 400 `#FF832B` / 500 `#FF6B1A` | the meridian, focus hairline, active edge |
| Ink | `#111114` | `#F5F3EF` | text, ink buttons, hairlines |
| Ground (`surface-0` / `surface-900`) | `#FAF9F7` | `#101115` | smoked obsidian / warm alabaster content |
| Chrome (`--ron-chrome`) | `#EFECE7` | `#090A0D` | tab strip, toolbar, sidebar |
| Hairline | ink 9% | bone 8% | crisp architectural 1px rules |
| Success | `#1EB96B` | `#26D07C` | done, connected |
| Warning (`amber`/`yellow`) | `#D99B08` | `#F5B71B` | warnings: rich gold, distinct from electric orange |
| Danger | `#E6323C` | `#F5555D` | errors, destructive |

Electric Orange scale: 50 `#FFF5EC` · 100 `#FFE7D1` · 200 `#FFCCA0` · 300 `#FFA763` · 400 `#FF832B` ·
500 `#FF6B1A` · 600 `#F05206` · 700 `#C93E04` · 800 `#9F3108` · 900 `#7E2A0C` · 950 `#451304`.
`ember`, `volt`, `blurple`, `indigo`, `violet`, `purple` and `orange` classes resolve to it; `zinc`,
`slate`, `gray`, `neutral`, `stone` resolve to smoked obsidian neutrals; `amber` and `yellow` resolve
to signal gold. Use `text-volt` / `bg-volt` (or `text-ember` / `bg-ember`) when the shade must follow
the theme (600 on alabaster, 400 on obsidian).

## Type

All fonts are self-hosted in `src/assets/fonts/` (`src/styles/fonts.css`):

- **Masthead**: Panchang (200/300 ultra-tracked uppercase `O U B L I`, 700/800 sculptural wordmark).
- **Display**: Clash Display. Headings 400–500, never bold, tracking −0.02em to −0.04em, line-height 0.94–1.12.
- **UI & Body**: Switzer (300–800 + italic), 13–14px for controls and body, 12px for secondary.
- **Mono**: Fragment Mono (400 + italic) for code, numbers in data, shortcuts, and editorial tag labels.

## Shape & Depth

- Radius: full pills for buttons and capsules, 12px cards, 16–22px composers and dialogs.
- Surfaces are flat sheets with one hairline (`.oubli-smoke-glass`, `.card`). No specular rims, no glow.
- Motion: one easing, `cubic-bezier(0.19, 1, 0.22, 1)`; things handed over lift off (`.oubli-forget`), things arriving
  settle (`.oubli-settle`).

## Logo

The logo is thin architectural uppercase **O U B L I** in exact Panchang outlines with the final `I` in Electric
Orange, stored as vector outlines in `src/components/brand/logotype.ts` so it renders identically before fonts load.

- `OubliWordmark`: the tracked logotype in `currentColor` with the orange `I` (`variant="default" | "hairline"`).
- `OubliMark`: `tile` is the monogram, a bone Panchang `O` and an orange `I` bar on a flat obsidian tile; `glyph` is the
  logotype fitted to the square.
- `OubliIcon`: the same `O` and `I` as a stroke icon on the 24-unit grid.
- App icon `public/oubli-app-icon.png` and favicon `public/oubli-mark.svg` are the same monogram.

## Opening

A first-time user's first screen is **the first-run show** (`src/components/first-run/`, three.js). It plays once on a
fresh install (`ron-intro-seen-v1`), before the sign-in page, and again with `#intro`:

1. You choose how Oubli looks: Paper, Obsidian or Glass. The choice is the app's theme and the show runs in it.
2. The orange caret writes "In a world of to-do's," as a storm of to-dos swirls in; it settles into rings while the caret
   writes "you need an AI Agent Browser that does...".
3. Everything falls into the caret and bursts out as OUBLI. Under it, on one line, "The browser that" and one orange word
   at a time: builds, remembers, plans, executes and so on.
4. The name lifts away, the logo fades in, then the sign-in page. Skip and Esc go straight there. Reduced motion, or a
   machine without WebGL, leaves out the storm.

The earlier opening, **The Forgetting** (`src/components/brand/OpeningSequence.tsx`), plays only with `#forgetting`.

## Themes

- **Dark (default)**: Smoked obsidian surfaces (`#101115` on `#090A0D` chrome), warm bone ink (`#F5F3EF`), electric orange (`#FF832B` / `#FF6B1A`) as the one mark.
- **Light**: Warm alabaster paper (`#FAF9F7` on `#EFECE7` chrome), deep carbon ink (`#111114`), electric orange (`#F05206`).
- **Glass**: Smoked obsidian translucent shell over native macOS vibrancy (warm charcoal veil in Dark, soft frosted alabaster in Light) with hairline edges.
