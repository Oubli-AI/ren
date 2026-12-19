# DESIGN.md — Oubli

Art direction and design system for the **Oubli** desktop browser (rebranded from Ren). Every visual decision derives from the brief's two reference plates — architectural electric-orange / obsidian split minimalism and luminous smoked-glass window framing.

## Concept Card

```
Idea:        A threshold between luminous electric orange intent and velvety smoked obsidian glass,
             where busywork dissolves into smoke and only the active focus ignites.
Metaphor:    Obsidian Smoke & Incandescent Meridian — a darkroom stage bisected by electric orange
             energy and sculptural dark-matter fluid, with floating smoked-glass panes.
Signature:   Full-viewport real-time WebGL2 sculptural dark-matter smoke plume hovering over a 50/50
             electric orange & smoked obsidian meridian split in the Opening Sequence, echoed in
             the Auth split poster and ambient smoked-glass Home horizon.
Emotion:     Architectural, razor-sharp, editorial calm with a sudden electric pulse.
Motion verb: Part like smoke, lock with a spark (expo-out settle + crisp 160ms mechanical lock).
Screenshot:  The Opening Sequence's 50/50 electric-orange / obsidian meridian split with sculptural
             3D dark-matter smoke, ultra-tracked O U B L I masthead, and hairline axis trigger.
```

## Palette — Obsidian Smoke & Electric Orange

All electric accent tokens (`ember`, `volt`, `blurple`, `indigo`, `violet`, `purple`) map to **Electric Orange** so every existing utility across the codebase inherits the identity cleanly.

| Role | Light ("Alabaster & Ember") | Dark ("Smoked Obsidian") | Hex / Value |
|---|---|---|---|
| Electric Orange 400 (Dark primary) | — | Primary, focus, active | `#FF832B` |
| Electric Orange 500 (Signature field) | Glow, split poster, gradients | Meridian, glow CTA | `#FF6B1A` |
| Electric Orange 600 (Light primary) | Primary, links, active | — | `#F05206` |
| Electric Orange 700 (Light hover/ink) | Hover, AA text on paper | — | `#C93E04` |
| Ground (`surface-0` / `surface-900`) | `#FAF9F7` warm alabaster | `#101115` smoked obsidian | — |
| Elevated (`surface-50` / `surface-850`) | `#F4F2EE` | `#16181E` smoked glass | — |
| Chrome (`--ron-chrome`) | `#EFECE7` warm stone | `#090A0D` deep obsidian | — |
| Ink (`ink` / `ink-inverse`) | `#111114` carbon ink | `#F5F3EF` warm bone | — |
| Hairline (`border`) | `#DCD8D0` / `ink 9%` | `#232630` / `bone 8%` | — |
| Success / Warning / Danger | `#1EB96B` / `#F5B71B` / `#F03E47` | `#26D07C` / `#F7C948` / `#F5555D` | — |

## Smoked Glassmorphism

- **Dark & Glass Floating Surfaces**: Deep smoked obsidian veil (`rgb(16 18 24 / 0.72)`), `backdrop-filter: blur(28px) saturate(140%)`, 1px top specular sheen (`inset 0 1px 0 rgb(255 255 255 / 0.08)`), dark drop shadow, and subtle warm ember edge bloom (`rgb(255 107 26 / 0.35)`) only on focus or primary CTA hover.
- **Native Glass Theme (`html.glass`)**: Replaces Ren's ice-blue glass with **Smoked Obsidian Glass** — neutral dark smoked charcoal over macOS vibrancy in Dark, soft warm frosted alabaster in Light, with electric orange hairlines on active/focused controls.
- **Accessibility**: `prefers-reduced-transparency: reduce` turns glass opaque; `prefers-contrast: more` boosts contrast & hairlines; `prefers-reduced-motion: reduce` disables WebGL animation and motion transitions while keeping the complete composition visible.

## Typography — Editorial Contrast (ITF + Google Self-Hosted)

Zero Inter, zero Bricolage Grotesque, zero JetBrains Mono. All `.woff2` files are self-hosted in `src/assets/fonts/`.

| Role | Family | Weights | Use |
|---|---|---|---|
| **Masthead / Wordmark** (`font-masthead`) | **Panchang** | 200, 300, 700, 800 | Thin architectural uppercase `O U B L I` logotype (`default` 300 tracked +240 in chrome/sidebar/tabs/auth, `hairline` 200 tracked +360 in Home & editorial heroes, with the final `I` ignited in Electric Orange) |
| **Display** (`font-display`) | **Clash Display** | 400, 500, 600, 700 | Editorial page headlines, hero titles, card headlines, modal titles (`-0.025em` to `-0.035em` tracking, `0.94`–`1.06` leading) |
| **UI & Body** (`font-sans`) | **Switzer** | 300–800 + Italic | Crisp Swiss neo-grotesk for navigation, tabs, body prose, and italicized editorial pull quotes |
| **Technical Mono** (`font-mono`) | **Fragment Mono** | 400 + Italic | Shortcuts (`⌘K`, `⌘J`), step counters (`01 / 06`), URL hints, coordinates, timestamps, code |

## Shape, Depth & Motion

- **Radius**: Crisp architectural geometry — `8px` controls (`rounded-lg`), `12px` cards (`rounded-xl`), `18px–22px` smoked glass monoliths, full pills for docks and focus capsules.
- **Motion**: Single easing family `cubic-bezier(0.19, 1, 0.22, 1)` (`ease-out-expo`). Primary buttons respond with subtle lift + electric orange glow bloom; nav links draw a crisp orange active edge; opening sequence runs live WebGL smoke at 60fps with cursor parallax and pauses off-screen / under reduced motion.
- **Genericness Check**: Replaced generic blurred blob gradients with a true sculptural dark-matter WebGL smoke shader over an exact 50/50 editorial meridian split; replaced SaaS purple-blue glass with high-contrast smoked obsidian glass and calibrated electric orange glow only where action lives.

## Internal vs. Visible Boundaries

- **User-visible**: Everything people read says **Oubli** / **oubli** (wordmark, toolbar, sidebar, Home, Discover, Onboarding, Sign-In, Agent Panel, notifications, Electron menus, window titles, favicon, Dock icon).
- **Internal plumbing (unchanged)**: `ron://` protocol URLs, `ron-*` storage keys, `RON_*` env vars, API routes, and exported component names (`RenWordmark`, `RenMark`, `RenIcon` retained alongside `OubliWordmark`, `OubliMark`, `OubliIcon` aliases) remain untouched so zero state or functionality breaks.
