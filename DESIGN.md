# DESIGN.md — Oubli

Art direction and design system for **Oubli**, on desktop and on the phone. One idea drives every decision: Oubli
is French for forgetting, so the design shows work being handed over and leaving your mind.

## Concept Card

```
Idea:        Hand it over and forget it. The page is calm because the work is somewhere safe.
Metaphor:    An editor's page: ink on paper, one orange proof mark.
Signature:   The meridian, a single 1px electric orange line. It passes over what is on your mind
             in the opening, underlines the sign-in poster, and travels along every composer while
             Oubli works. Nothing else on a view is orange except the I of the wordmark.
Emotion:     Quiet, exact, expensive. Type does the work; nothing glows.
Motion verb: Forget. What you hand over lifts off, blurs and is gone (`.oubli-forget`); what
             arrives settles (`.oubli-settle`). Transform and opacity only.
Screenshot:  The opening: a ledger of everyday tasks in Clash Display, the orange meridian passing
             over it, each line dissolving as Oubli takes it, then O U B L I and "Forget the busywork."
```

## Rules

1. **One orange mark per view.** A hairline, the wordmark's I, a caret, an active edge. Never a button fill, never
   a gradient, never a glow or bloom.
2. **Ink does the work.** The main action is flat ink on paper (bone on obsidian): `.oubli-cta`, `.btn-primary`. The
   `blurple-*` classes the pages are written in are that ink accent (`INK_ACCENT` in `tailwind.config.ts`: 500-900 ink
   for Light, 200-400 bone for Dark), so pair every Light class with its `dark:` one. Orange is `ember-*` and `volt-*`.
3. **Hairlines, not boxes.** 1px rules and flat sheets (`.oubli-smoke-glass`, `.card`, `.input`). No specular rims, no
   drop shadows on resting surfaces.
4. **Type carries the hierarchy.** Clash Display at 400/500, large and tight; never bold. Fragment Mono only for small
   indices and labels; Panchang only for the wordmark.
5. **Motion is cheap.** CSS transforms and opacity, one easing (`cubic-bezier(0.19, 1, 0.22, 1)`). No canvas, no WebGL.

## Palette — Obsidian Smoke & Electric Orange

`ember` and `volt` are **Electric Orange**, kept for the one mark a view carries. `blurple` is the ink accent (rule 2), and the pages are written in it. The older `accent`, `royal`, `indigo`, `violet` and `purple` names still resolve to orange in `tailwind.config.ts`; no page uses them for a working control, so write `blurple-*` with its `dark:` pair instead.

| Role | Light ("Alabaster & Ember") | Dark ("Smoked Obsidian") | Hex / Value |
|---|---|---|---|
| Electric Orange 400 (Dark primary) | — | Primary, focus, active | `#FF832B` |
| Electric Orange 500 (Signature) | The meridian, the mark's I | The meridian, the mark's I | `#FF6B1A` |
| Electric Orange 600 (Light primary) | Primary, links, active | — | `#F05206` |
| Electric Orange 700 (Light hover/ink) | Hover, AA text on paper | — | `#C93E04` |
| Ground (`surface-0` / `surface-900`) | `#FAF9F7` warm alabaster | `#101115` smoked obsidian | — |
| Elevated (`surface-50` / `surface-850`) | `#F4F2EE` | `#16181E` smoked glass | — |
| Chrome (`--ron-chrome`) | `#EFECE7` warm stone | `#090A0D` deep obsidian | — |
| Ink (`ink` / `ink-inverse`) | `#111114` carbon ink | `#F5F3EF` warm bone | — |
| Hairline (`border`) | `#DCD8D0` / `ink 9%` | `#232630` / `bone 8%` | — |
| Success / Warning / Danger | `#1EB96B` / `#F5B71B` / `#F03E47` | `#26D07C` / `#F7C948` / `#F5555D` | — |

## Surfaces

- **Sheets**: flat paper (`#FAF9F7`) or obsidian (`#16181E`) with one hairline. Blur stays only where a layer floats
  over page content (menus, the native Glass theme).
- **Native Glass theme (`html.glass`)**: the shell sits over macOS vibrancy; fields stay dark islands.
- **Accessibility**: `prefers-reduced-motion: reduce` shows every composition complete and still;
  `prefers-contrast: more` strengthens hairlines.

## Typography — Editorial Contrast (ITF + Google Self-Hosted)

All `.woff2` files are self-hosted in `src/assets/fonts/`.

| Role | Family | Weights | Use |
|---|---|---|---|
| **Masthead / Wordmark** (`font-masthead`) | **Panchang** | 200, 300, 700, 800 | Thin architectural uppercase `O U B L I` logotype (`default` 300 tracked +240 in chrome/sidebar/tabs/auth, `hairline` 200 tracked +360 in Home & editorial heroes, with the final `I` ignited in Electric Orange) |
| **Display** (`font-display`) | **Clash Display** | 400, 500, 600, 700 | Headlines, hero titles, card and dialog titles at 400/500 (`-0.02em` to `-0.04em` tracking, `0.94`–`1.12` leading); never bold |
| **UI & Body** (`font-sans`) | **Switzer** | 300–800 + Italic | Crisp Swiss neo-grotesk for navigation, tabs, body prose, and italicized editorial pull quotes |
| **Technical Mono** (`font-mono`) | **Fragment Mono** | 400 + Italic | Shortcuts (`⌘K`, `⌘J`), step counters (`01 / 06`), URL hints, coordinates, timestamps, code |

## Shape & Motion

- **Radius**: full pills for buttons and capsules, `12px` cards, `16–22px` composers. Exported documents use `4px`.
- **Motion**: one easing, `cubic-bezier(0.19, 1, 0.22, 1)`. Buttons change opacity, links draw an orange underline
  (`.link-underline`), the composer's sent words lift off, the meridian travels while Oubli works.

## Signature pieces

- **The first-run show** (`src/components/first-run/`): choose a look, then the slogan, the storm, the name and the logo;
  see `docs/brand.md`. It is the one place that uses a canvas.
- **The earlier opening, "The Forgetting"** (`src/components/brand/OpeningSequence.tsx`, `#forgetting` only): a ledger of nine everyday tasks rises
  in; the meridian passes down it and each task dissolves, leaving one orange word for what Oubli did; the line folds
  into the I of the wordmark; the tagline and one input line arrive. Type a first ask or press Enter. Plain DOM and CSS.
- **The mark** (`OubliMark`): the first and last letters, a bone Panchang O and an orange I bar, on a flat obsidian tile.
- **The meridian** (`.oubli-meridian`): `data-state="working"` travels, `"still"` rests. On every composer.
- **Lift-off** (`PanelComposer`): the words you send lift off the box as it empties.
- **The sign-in poster** (`AuthPageLayout`): the logo and the slogan under the meridian with the dictionary entry for *oubli*.

## Internal vs. Visible Boundaries

- **User-visible**: Everything people read says **Oubli** / **oubli** (wordmark, toolbar, sidebar, Home, Discover, Onboarding, Sign-In, Agent Panel, notifications, Electron menus, window titles, favicon, Dock icon).
- **Internal plumbing (unchanged)**: `ron://` protocol URLs, `ron-*` storage keys, `RON_*` env vars, the `X-Ren-*` request headers, the Mac bundle id and API routes stay as they are, because they are saved or wired into other processes. Nothing people read says Ren.
