# Oubli — brand identity

Oubli is a local-first, editorial agentic browser for people who make things: builders, researchers,
and creators who want their browser to handle the busywork so their mind stays clear.

## Name

**Oubli.** French for *forgetting* — the relief of letting go. Oubli's agent remembers, researches,
coordinates, and builds in the background so you can forget everything except the work in front of you.

- Product: **Oubli**. Agent: **Oubli** ("Ask Oubli", "Teach Oubli", "Oubli is working").
- Wordmark: thin architectural uppercase **O U B L I** set in exact Panchang outlines (`default` 300 tracked +240, `hairline` 200 tracked +360) with an Electric Orange final *I* (`OubliWordmark` / `RenWordmark`), unifying every surface directly with the Sign-In and Opening mastheads.
- Tagline: *Forget the busywork.* Build agent hook: *Let Oubli cook.*
- Internal identifiers keep the `ron` spelling: the `ron://` scheme, `ron-*` storage keys, `RON_*`
  env vars, Python modules, API routes and component file names. They are persisted or wired into
  other processes; renaming them would lose user state. Only what people read says Oubli.

## Voice

Editorial, crisp, calm, confident. Verbs first. Sentence case for body and UI; tracked uppercase for
micro-indices and mastheads. No filler buzzwords ("AI-powered", "magic", "supercharge"). Errors say
what happened and what to do.

## Colour — Obsidian Smoke & Electric Orange

One electric colour, used with conviction: primary actions, focus rings, active indicators, agent
activity, editorial highlights, and the signature meridian split. Everything else is smoked obsidian
and warm alabaster paper.

| Token | Light | Dark | Use |
|---|---|---|---|
| Electric Orange (`ember` / `volt`) | 600 `#F05206` | 400 `#FF832B` / 500 `#FF6B1A` | primary, focus ring, active, luminous CTA |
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
- **Display**: Clash Display (400/500/600/700). Headings 600–700, tracking −0.025em to −0.035em, line-height 0.94–1.08.
- **UI & Body**: Switzer (300–800 + italic), 13–14px for controls and body, 12px for secondary.
- **Mono**: Fragment Mono (400 + italic) for code, numbers in data, shortcuts, and editorial tag labels.

## Shape, Smoked Glass & Depth

- Radius: 8px controls (`rounded-lg`), 12px cards (`rounded-xl`), 18–22px smoked glass monoliths and dialogs, full pills for docks and focus capsules.
- Smoked glass surfaces (`.oubli-glass` / `.ren-glass` / `.ron-glass-panel`): translucent smoked obsidian with subtle 1px top specular highlight (`inset 0 1px 0 rgba(255,255,255,0.08)`), deep soft shadow, and restrained electric orange edge glow on primary action hover/focus.
- Motion: 150–240ms, `ease-out-expo` (`cubic-bezier(0.19, 1, 0.22, 1)`).

## Logo

The logo is thin architectural uppercase **O U B L I** set in exact Panchang outlines (`Panchang 300`
for crisp UI/chrome sizing and `Panchang 200` hairline for monumental heroes) with the final `I`
ignited in Electric Orange, stored as vector outlines in `src/components/brand/logotype.ts` so it
renders identically before fonts load.

- `OubliWordmark` (aliased as `RenWordmark`): inline thin tracked `O U B L I` logotype in `currentColor` with Electric Orange `I` (`variant="default" | "hairline"`).
- `OubliMark` (aliased as `RenMark`): `tile` — a miniature twin of the Sign-In poster: 50/50 Electric Orange & Smoked Obsidian split tile with a sculptural matte-obsidian dark-matter cloud straddling the meridian seam and the centered thin Panchang `O` floating in warm alabaster; `glyph` — the thin `O U B L I` logotype fitted to the square.
- `OubliIcon` (aliased as `RenIcon`): wide architectural Panchang `O` straddling a subtle meridian axis with a centered dark-matter core point on the 24-unit icon grid.
- App icon `public/ren-app-icon.png` (kept at that path for Electron build config; rendered with the real raymarched 3D WebGL2 Dark-Matter sculpture over the 50/50 Sign-In split and thin Panchang `O`); favicon `public/ren-mark.svg` (matching vector mark).

## Opening

A first-time user's first screen is the **Oubli Meridian Opening** (`src/components/brand/OpeningSequence.tsx`),
an editorial full-viewport installation inspired by sculptural dark matter on a 50/50 electric orange & smoked
obsidian canvas:

1. A real-time WebGL2 sculptural dark-matter smoke plume drifts over the exact vertical split between luminous
   electric orange (`#FF6B1A`) and deep smoked obsidian (`#14151A`), reacting subtly to pointer parallax.
2. Across the meridian sits ultra-tracked `O  U  B  L  I` (`Panchang 200`), framed by four-corner editorial
   metadata (geometric `oubli` mark top-left, hairline rule + live cycling capabilities top-right, and a
   centered hairline bottom axis `skip ——— ( ▸ ) ——— enter oubli`).
3. Clicking the meridian trigger (or pressing Enter) smoothly parts the split curtains with an electric orange
   ignition flash straight into the app. Skip or Esc exits immediately; reduced motion renders the complete
   editorial frame with a crisp static sculptural dark-matter emblem.

## Themes

- **Dark (default)**: Smoked obsidian surfaces (`#101115` on `#090A0D` chrome), warm bone ink (`#F5F3EF`), electric orange (`#FF832B` / `#FF6B1A`) with smoked glass depth.
- **Light**: Warm alabaster paper (`#FAF9F7` on `#EFECE7` chrome), deep carbon ink (`#111114`), electric orange (`#F05206`).
- **Glass**: Smoked obsidian translucent shell over native macOS vibrancy (warm charcoal veil in Dark, soft frosted alabaster in Light) with hairline edges and electric orange focus sparks.
