/**
 * Oubli's first run, before the Create account form (Tim's brief, 2026-12-25).
 *
 * It is the website's film (its fifth cut) taken into the app. The room, laptop, phone, caret, family, the laptop's pages and
 * the phone's voice screen are the film's own files, byte for byte, in ./room (SHA256SUMS), and they run to the film's own
 * clock. This file only chooses which stretches of that clock play, and what lies around them.
 *
 * 0. The family, as the film introduces them: the caret writes the day a line at a time, and You, Maya, Ellie, Theo, Mom and
 *    Dad step up as they are named, then everyone together with Sam: "So you write it all down."
 * 1. The caret writes "Forget the busywork."; the afternoon's messages, calls, clashes and tabs fly in, and it takes them.
 * 2. The film from "You just say it" until Squad: the phone alone, People calling Maya on the laptop, both of them when she
 *    says yes. The clock waits at Approve for your tap (or a short wait). Then Calendar, Execute and Documents.
 * 3. The film's Build, Vibe and People.
 * 4. Its last look at both: Library on the laptop, "Thursday, handled." on the phone. The caret sweeps across and leaves the
 *    Create account form behind it.
 *
 * Nothing here calls a model or a server. Skip, Escape, the chapters and the arrow keys are always there.
 */
import { useEffect, useRef, useState } from 'react'
import { Matrix4, Quaternion, Vector3 } from './room/vendor/three.js'
import { CARET, createStage, type Screen, type Stage } from './room/js/stage.js'
import { clamp, cubicIn, cubicInOut, cubicOut, mix, placeCaret, ramp, settle, smooth, spring } from './room/js/choreo.js'
import { AT, LINES as FILM, LOG, PULSES, S, at, reading as said } from './room/js/story.js'
import { createCast } from './room/js/people.js'
import { createPhone, type Phone } from './room/js/phone.js'
import { createScreens } from './room/js/screens.js'
import castHtml from './room/cast.html?raw'
import './room/css/panel.css'
import './first-run.css'
import paperUrl from './room/img/paper.webp?url'
import paperSmallUrl from './room/img/paper-small.webp?url'
import orbUrl from './room/img/orb-listening.webp?url'

export type Finish = 'paper' | 'obsidian' | 'glass'

const RAD = Math.PI / 180
const BLINK = 1.06
const HEADLINE = 'Forget the busywork.'
/** The family's figures. One object for good, so React never writes them again after they have been placed. */
const CAST = { __html: castHtml }

/** The film's pictures of Oubli's own pages that the stretches below show. */
const PAGES = import.meta.glob<string>('./room/img/*.webp', { query: '?url', import: 'default', eager: true })
const PICTURES = ['home', 'context', 'context0', 'maya', 'maya0', 'maya2', 'wave', 'empty', 'clash', 'moved', 'project', 'issue', 'deck', 'documents', 'documents2', 'build', 'build2', 'game-q0', 'game-q1', 'song', 'song2', 'mom', 'mom1', 'mom2', 'library']

// ---- The clock -------------------------------------------------------------------------------------------------------

/** The stretches of the film's clock that play, one after another: from, to. */
const STRETCHES: readonly (readonly [number, number])[] = [[S.voice - 0.6, S.squad], [S.build, S.tie], [S.last - 1.5, S.last + 5.4]]

const T = (() => {
  // The family's opening is the film's own, to its own clock; the rest follows it.
  const family = AT.flood, type = family + 0.9, signals = family + 2.7, take = family + 5.7, desk = family + 6.5, call = desk + 1.9
  const starts: number[] = []
  let now = call
  for (const [from, to] of STRETCHES) { starts.push(now); now += to - from }
  /** Our time for a moment of the film's, inside a stretch that plays. */
  const mine = (film: number) => { let x = call; STRETCHES.forEach(([from, to], i) => { if (film >= from && film <= to) x = (starts[i] ?? call) + film - from }); return x }
  const sweep = now - 0.6
  return { family, type, signals, take, desk, call, starts, mine, hold: mine(at.approve - 0.15), done: mine(S.calendar), remembered: starts[1] ?? call, last: starts[2] ?? call, sweep, end: sweep + 1.9 }
})()

/** Where in the film's clock we are at `t` of ours. Before the first stretch it waits at its start. */
function filmAt(t: number) {
  let f = STRETCHES[0]?.[0] ?? 0
  STRETCHES.forEach(([from], i) => { const start = T.starts[i]; if (start !== undefined && t >= start) f = from + t - start })
  return f
}
const plays = (film: number) => STRETCHES.some(([from, to]) => film >= from && film < to)

const CHAPTERS = [
  { name: 'Your family', at: 0 },
  { name: 'Your day', at: T.family },
  { name: 'Say it', at: T.call },
  { name: 'Done for you', at: T.done },
  { name: 'Remembered', at: T.remembered },
] as const

/** The floating pill: the film's own time and line for each moment that plays, and its last one. */
const PILLS: readonly (readonly [number, string, string])[] = [
  [T.signals, LOG[0]?.[1] ?? '', LOG[0]?.[2] ?? ''],
  ...LOG.flatMap(([when, time, line]) => (time && line && plays(when) ? [[T.mine(when), time, line] as const] : [])),
  [T.last, '8:40', 'Library keeps it all.'],
]

/** What flies in before you have signed up: the afternoon as it arrives, in Oubli's own words for it. */
const SIGNALS = [
  { kind: 'text', app: 'Messages', who: 'Mom', body: 'It’s urgent. Where’s the remote?', at: [0.17, 0.2], from: [-0.4, -0.3], tilt: -3 },
  { kind: 'text', app: 'Voicemail', who: 'Mom', body: 'Nine missed calls today', meta: '0:42', at: [0.81, 0.19], from: [0.4, -0.35], tilt: 2.5 },
  { kind: 'clash', at: [0.76, 0.79], from: [0.45, 0.4], tilt: -2 },
  { kind: 'tabs', at: [0.25, 0.8], from: [-0.45, 0.4], tilt: 1.5 },
  { kind: 'text', app: 'Calendar', who: 'Theo’s history test', body: 'Tomorrow · The Crimean War', at: [0.5, 0.15], from: [0, -0.5], tilt: 1 },
  { kind: 'orb', at: [0.075, 0.5], from: [-0.3, 0], tilt: 0 },
] as const

// ---- The room, placed and looked at the way the film does it ---------------------------------------------------------

interface Seat { x: number; z: number; yaw: number; scale: number }
interface Cam { x: number; y: number; z: number; yaw: number; pitch: number; roll: number; fov: number; sx: number; sy: number }
/** A shot (the film's): what it looks at, where on the page that falls, how many pixels a unit takes there, and where the phone stands. */
interface Shot { x: number; y: number; z: number; X: number; Y: number; px: number; fov: number; ox: number; oy: number; dim: number; away: number; phone?: Seat | undefined; aside?: Seat | undefined }
const EDGE = 3.9 // the front of the laptop's keys
const LAPTOP: Seat = { x: -2, z: 0, yaw: 0, scale: 1 }
const glide = (x: number) => x * x * x * (x * (6 * x - 15) + 10)
const seatBetween = (a: Seat, b: Seat, e: number): Seat => ({ x: mix(a.x, b.x, e), z: mix(a.z, b.z, e), yaw: mix(a.yaw, b.yaw, e), scale: mix(a.scale, b.scale, e) })
/** The film's between_: the phone waits off to the side while the view is on the laptop. */
function shotBetween(a: Shot, b: Shot, e: number): Shot {
  const phone = a.phone && b.phone ? seatBetween(a.phone, b.phone, e) : b.phone ? (b.aside ? seatBetween(b.aside, b.phone, e) : b.phone) : a.phone && (a.aside ? seatBetween(a.phone, a.aside, e) : a.phone)
  return {
    ...b, phone, px: Math.exp(mix(Math.log(a.px), Math.log(b.px), e)), x: mix(a.x, b.x, e), y: mix(a.y, b.y, e), z: mix(a.z, b.z, e),
    X: mix(a.X, b.X, e), Y: mix(a.Y, b.Y, e), fov: mix(a.fov, b.fov, e), ox: mix(a.ox, b.ox, e), oy: mix(a.oy, b.oy, e), dim: mix(a.dim, b.dim, e), away: mix(a.away, b.away, e),
  }
}

/** The map from a w x h box onto four points on the page, as a CSS transform. */
function onto(w: number, h: number, p: readonly { x: number; y: number }[]): string {
  const [a, b, c, d] = p
  if (!a || !b || !c || !d) return 'scale(0)'
  const dx1 = b.x - c.x, dx2 = d.x - c.x, dy1 = b.y - c.y, dy2 = d.y - c.y, sx = a.x - b.x + c.x - d.x, sy = a.y - b.y + c.y - d.y
  const den = dx1 * dy2 - dx2 * dy1 || 1e-9
  const g = (sx * dy2 - dx2 * sy) / den, k = (dx1 * sy - sx * dy1) / den
  const m = [(b.x - a.x + g * b.x) / w, (b.y - a.y + g * b.y) / w, 0, g / w, (d.x - a.x + k * d.x) / h, (d.y - a.y + k * d.y) / h, 0, k / h, 0, 0, 1, 0, a.x, a.y, 0, 1]
  return `matrix3d(${m.map((v) => v.toFixed(6)).join(',')})`
}

function room(stage: Stage) {
  const { camera, lid, deck } = stage
  const seat = new Matrix4(), step = new Matrix4(), place = new Vector3(), turn = new Quaternion(), size = new Vector3(), up = new Vector3(0, 1, 0), side = new Vector3(1, 0, 0)
  return {
    /** The laptop, `open` from 0 (shut) to 1 (its screen upright, as the film stands it). */
    laptop({ x, z, yaw, scale }: Seat, open: number) {
      lid.mesh.visible = deck.mesh.visible = true
      seat.compose(place.set(x, 0, z), turn.setFromAxisAngle(up, yaw), size.setScalar(scale))
      deck.place.compose(place.set(0, deck.size.z / 2, deck.size.y / 2), turn.setFromAxisAngle(side, -90 * RAD), size.setScalar(1)).premultiply(seat)
      lid.place.makeTranslation(0, lid.size.y / 2, -lid.size.z / 2).premultiply(step.makeRotationX(90 * RAD * (1 - open))).premultiply(step.makeTranslation(0, deck.size.z + 0.004, 0)).premultiply(seat)
    },
    /** The phone, on its end. */
    upright(slab: Screen, { x, z, yaw, scale }: Seat) {
      slab.mesh.visible = true
      seat.compose(place.set(x, 0, z), turn.setFromAxisAngle(up, yaw), size.setScalar(scale))
      slab.place.makeTranslation(0, slab.size.y / 2, 0).premultiply(seat)
    },
    /** Where a spot of a screen, in that screen's own pixels, is on the page. */
    onPage(screen: Screen, px: number, py: number) {
      const { pane, size: s, across } = screen, k = pane.w / across[0]
      const p = new Vector3(pane.x + px * k - pane.w / 2, pane.y + pane.h / 2 - py * k, s.z / 2).applyMatrix4(screen.place)
      return stage.project(p.x, p.y, p.z)
    },
    look(c: Cam, W: number, H: number) {
      camera.fov = c.fov
      camera.position.set(c.x, c.y, c.z)
      const away = Math.hypot(c.x, c.y, c.z)
      camera.near = Math.max(0.02, (away - 20) * 0.3); camera.far = away + 120
      camera.rotation.set(c.pitch * RAD, c.yaw * RAD, c.roll * RAD)
      camera.setViewOffset(W, H, -c.sx * W, c.sy * H, W, H)
      camera.updateMatrixWorld()
    },
  }
}

// ---- The opening -----------------------------------------------------------------------------------------------------

export function FirstRunOpening({ finish, onFinish, onDone }: { finish: Finish; onFinish: (finish: Finish) => void; onDone: () => void }) {
  const root = useRef<HTMLDivElement>(null)
  const [ready, setReady] = useState(false)
  const done = useRef(onDone)
  done.current = onDone

  useEffect(() => {
    const found = root.current
    if (!found) return
    const el: HTMLDivElement = found
    const $ = <E extends Element>(selector: string) => { const node = el.querySelector<E>(selector); if (!node) throw new Error(`first run: ${selector}`); return node }
    const canvas = $<HTMLCanvasElement>('.fr-stage'), headline = $<HTMLElement>('.fr-headline'), letters = [...headline.querySelectorAll<HTMLElement>('b')]
    const signals = [...el.querySelectorAll<HTMLElement>('.fr-signal')], phoneHost = $<HTMLElement>('.fr-phone')
    const pill = $<HTMLElement>('.fr-pill'), pillTime = $<HTMLElement>('.fr-pill b'), pillLine = $<HTMLElement>('.fr-pill span'), chapterBar = $<HTMLElement>('.fr-chapters')
    const big = $<HTMLElement>('.fr-big'), ground = $<HTMLElement>('.fr-cast'), sayOpen = $<HTMLElement>('.say-open'), sayKeep = $<HTMLElement>('.say-keep')
    const cast = createCast($('.cast'), (node, name, value) => { node.style.setProperty(name, value) })
    const pulse = $<HTMLElement>('.fr-pulse'), ring = $<HTMLElement>('.fr-pulse b'), beads = [...pulse.querySelectorAll<HTMLElement>('i')], carried = $<HTMLElement>('.fr-pulse p')
    const chapters = [...el.querySelectorAll<HTMLButtonElement>('.fr-chapters button')]
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    let stage: Stage | undefined, phone: Phone | undefined, works: ((t: number) => void) | undefined, frame = 0, gone = false
    let W = 1, H = 1, t = calm ? T.last + 2.6 : 0, before = 0, waited = 0, approved = false
    let giant = { w: 1, h: 1 }, stands = 1, restOpen = { x: 0, y: 0, w: 1, h: 1 }, tall = false
    let caretShot = { x0: 0, x1: 0, y: 0, px: 0 }
    let desk: { moves: readonly (readonly [number, Shot, number])[]; plain: Shot; caret: { x: number; z: number; scale: number; away: number } } | undefined

    const finishNow = () => { if (gone) return; gone = true; cancelAnimationFrame(frame); done.current() }
    const jump = (to: number) => { t = to; if (to > T.hold) approved = true; waited = 0 }
    const approve = () => { if (!approved && t >= T.hold - 0.01) approved = true }

    /** The film's aim(): a camera dead level and square, its lens shifted so `x, y, z` falls at `X, Y`, `px` pixels to a unit. */
    const aim = ({ x, y, z, X, Y, px, fov, ox, oy }: Shot): Cam => ({ x: x + ox, y: y + oy, z: z + H / (2 * Math.tan((fov * RAD) / 2) * px), yaw: 0, pitch: 0, roll: 0, fov, sx: (X - W / 2 + ox * px) / W, sy: -(Y - H / 2 - oy * px) / H })

    function layout() {
      if (!stage) return
      W = el.clientWidth || innerWidth; H = el.clientHeight || innerHeight
      stage.resize(W, H, Math.min(devicePixelRatio || 1, 2))
      const o = el.getBoundingClientRect()
      // The film's own measures: its giant caret, and where the caret rests before the day is written.
      tall = H > W * 1.05
      stands = ground.clientHeight || H // the family stands on the chapters' line, not under it
      giant = { h: Math.min(H * (tall ? 0.42 : 0.5), 620), w: 0 }; giant.w = (giant.h * CARET.width) / CARET.height
      const line = sayOpen.firstElementChild, was = line?.textContent ?? ''
      if (line) line.textContent = ''
      const m = sayOpen.lastElementChild?.getBoundingClientRect()
      if (m) restOpen = { x: m.left - o.left, y: m.top - o.top, w: m.width, h: m.height }
      if (line) line.textContent = was
      // The headline, and the caret standing at the end of what is typed.
      const box = headline.getBoundingClientRect(), last = letters[letters.length - 1]?.getBoundingClientRect()
      caretShot = { x0: box.left - o.left, x1: (last ? last.right : box.right) - o.left, y: box.top - o.top + box.height * 0.53, px: box.height * 0.84 }

      // The film's desks(): the laptop filling the page; both of them standing on one line with the caret in the gap; the phone alone.
      const MIDDLE = { x: -2, y: 2.034, z: 0 }, half8 = Math.tan(8 * RAD), AWAY = tall ? 4 : 1.2, size = stage.phone.size
      const roof = pill.getBoundingClientRect().bottom - o.top, sill = chapterBar.offsetTop + 7, edge = W * 0.044
      const top = tall ? 100 : Math.max(H * 0.14, roof + 8), foot = tall ? H - 52 : Math.min(H * 0.94, sill - 6)
      const whole: Shot = { ...MIDDLE, X: W / 2, Y: (top + foot) / 2, px: Math.min((foot - top) / 3.5, tall ? 250 : (W * 0.94) / 5.6), fov: 10, ox: 0, oy: 0.6 - MIDDLE.y, dim: 1, away: 1 }
      const high = tall ? Math.min(H * 0.7, (W * 0.78) / 0.475) : Math.min(H * 0.8, W * 0.5, sill - roof - 14), broad = high * 0.475, low = tall ? H - 54 : Math.min(H * 0.525 + high / 2, sill - 8)
      const gap = W * 0.085, pf = tall ? high / 4.2 : Math.min((W - 2 * edge - broad - gap) / 5.8, high / 4.6), pl = tall ? (W * 0.94) / 5.8 : pf / (1 + (2 * half8 * EDGE * pf) / H), left = (W - 5.8 * pf - gap - broad) / 2
      const d = H / (2 * half8 * pl), z = d * (1 - pl / pf), eye = tall ? (low - 3.874 * pl - 104) / (pf - pl) : 2.6, xl = tall ? W / 2 : left + 2.9 * pf, xp = tall ? W / 2 : W - left - broad / 2, scale = high / (size.y * pf)
      const stood: Seat = { x: -2 + (xp - xl) / pf, z: z - (size.z / 2) * scale, yaw: 0, scale }
      const both: Shot = { ...MIDDLE, X: xl, Y: low - eye * pf + (eye - MIDDLE.y) * pl, px: pl, fov: 16, ox: 0, oy: eye - MIDDLE.y, phone: stood, aside: { ...stood, x: stood.x + AWAY }, dim: 0.75, away: 0 }
      const zc = z - CARET.depth / 2, pc = (pl * d) / (d - zc), xc = tall ? (W + xp + broad / 2) / 2 : W - left - broad - gap / 2, sc = (tall ? eye * (pf - (pl * d) / (d - EDGE)) - 16 : eye * pf + (3.874 - eye) * pl) / (CARET.height * pc)
      const near = (pl * d) / (d - zc - (CARET.depth / 2) * sc), rear = (pl * d) / (d - zc + (CARET.depth / 2) * sc)
      const pa = (tall ? Math.min(H - 152, (W * 0.92) / 0.475) : Math.min(H * 0.82, W * 0.7, sill - roof - 12)) / 4.2
      const alone: Shot = { x: 9, y: 2.1, z: 3.075, X: W / 2, Y: tall ? (98 + H - 54) / 2 : Math.min(H * 0.54, sill - 2.1 * pa), px: pa, fov: 16, ox: 0, oy: 0.5, phone: { x: 9, z: 3, yaw: 0, scale: 1.5 }, dim: 1, away: 1 }
      const plain: Shot = { ...both, dim: 1 }
      desk = {
        plain,
        caret: { x: -2 + (2 * (xc - xl) - (CARET.width / 2) * sc * (near - rear)) / (near + rear), z: zc, scale: sc, away: AWAY },
        // The film's own moves, as far as the stretches that play reach.
        moves: [[STRETCHES[0]?.[0] ?? 0, plain, 0], [S.voice - 0.1, alone, 1.4], [S.people, whole, 1.4], [S.approve, both, 1.4], [S.calendar, whole, 1.3], [S.build + 2.8, both, 1.4], [S.vibe, whole, 1.3], [S.last - 1.5, plain, 1.5]],
      }
    }

    /** The film's shot(): where the camera is at film time `f`. At rest it still creeps in, a hair at a time, and never all the way. */
    function shotAt(f: number): Shot | undefined {
      if (!desk) return undefined
      const { moves, plain } = desk
      let i = 0
      moves.forEach(([from], j) => { if (f >= from) i = j })
      const creep = (s: Shot, age: number): Shot => { const k = 1 + 0.014 * (1 - Math.exp(-Math.max(0, age) / 8)); return { ...s, px: s.px * k, X: W / 2 + (s.X - W / 2) * k, Y: H / 2 + (s.Y - H / 2) * k } }
      const [from, to, over] = moves[i] ?? [0, plain, 0], here = creep(to, f - from), prev = moves[i - 1]
      if (!prev || f >= from + over) return here
      return shotBetween(creep(prev[1], f - prev[0]), here, glide(ramp(f, from, from + over)))
    }

    /**
     * The caret already stands where it will stand between the laptop and the phone. Before the desk the camera is close on it:
     * big in the middle of the page, then at the end of the first `n` letters of the headline. From there the desk is one move out.
     */
    function caretView(typedTo: number, grow: number): Shot {
      const c = desk?.caret ?? { x: 0, z: 0, scale: 1 }, { x0, x1, y, px } = caretShot, high = CARET.height * c.scale
      const end = typedTo <= 0 ? x0 : (letters[typedTo - 1]?.getBoundingClientRect().right ?? x1) - el.getBoundingClientRect().left
      const at_ = { x: c.x, y: high / 2, z: c.z, fov: 26, ox: 0, oy: 0, dim: 1, away: 0 }
      const big_: Shot = { ...at_, X: W / 2, Y: H / 2, px: giant.h / high }, close: Shot = { ...at_, X: end + px * 0.06 + ((CARET.width / CARET.height) * px) / 2, Y: y, px: px / high }
      return shotBetween(big_, close, grow)
    }

    /** The sweep's caret: from off the right of the page to off its left, in front of everything. */
    const sweepAt = (x: number) => { const c = desk?.caret ?? { x: 0, z: 0, scale: 1 }, reach = (W / (desk?.plain.px ?? 100)) * 0.75; return { x: mix(c.x + reach, c.x - reach * 1.9, cubicInOut(x)), z: c.z, scale: c.scale * 1.15 } }

    function draw() {
      if (!stage || !desk) return
      const r = room(stage), f = filmAt(t), { uniforms } = stage
      for (const s of [stage.paper, stage.wall, stage.caret, stage.lid, stage.deck, stage.tablet, stage.phone]) s.mesh.visible = false

      // 0. The family, the way the film brings them in.
      const write = (host: HTMLElement, line: { text: string; on: boolean }) => {
        const words = host.firstElementChild, mark = host.lastElementChild
        if (words && words.textContent !== line.text) words.textContent = line.text
        if (mark instanceof HTMLElement) mark.style.opacity = line.on ? '1' : '0'
      }
      if (t < AT.write + 0.3) {
        const x = settle(ramp(t, AT.write, AT.write + 0.3)), from = { x: (W - giant.w) / 2, y: (H - giant.h) / 2, w: giant.w, h: giant.h }
        const bx = mix(from.x, restOpen.x, x), by = mix(from.y, restOpen.y, x), bw = mix(from.w, restOpen.w, x), bh = mix(from.h, restOpen.h, x)
        big.style.visibility = t >= AT.write || t % BLINK < BLINK / 2 ? 'visible' : 'hidden'
        big.style.transform = `translate(${bx.toFixed(2)}px, ${by.toFixed(2)}px) scale(${(bw / 100).toFixed(5)}, ${(bh / 100).toFixed(5)})`
      } else big.style.visibility = 'hidden'
      const opening = t >= AT.write + 0.3 && t < AT.keep, keeping = t >= AT.keep && t < AT.flood
      sayOpen.style.visibility = opening ? 'visible' : 'hidden'
      if (opening) write(sayOpen, said(FILM.open, t))
      sayKeep.style.visibility = keeping ? 'visible' : 'hidden'
      if (keeping) write(sayKeep, said(FILM.keep, t))
      cast(t, W, stands, tall)

      // 1. The caret, the headline and what flies in.
      const typedTo = Math.floor(clamp((t - T.type) / 1.5) * letters.length), grow = settle(ramp(t, T.type - 0.35, T.type + 0.5))
      const idle = t < T.type || (t > T.type + 1.5 && t < T.take)
      const blinkOn = !idle || t % BLINK < BLINK / 2
      letters.forEach((b, i) => {
        const away = settle(ramp(t, T.take + 0.03 * i, T.take + 0.03 * i + 0.7))
        b.style.opacity = i < typedTo ? String(1 - away) : '0'
        b.style.filter = away > 0 ? `blur(${(away * 7).toFixed(2)}px)` : ''
        b.style.transform = away > 0 ? `translateY(${(-away * 10).toFixed(2)}px)` : ''
      })
      headline.style.visibility = t < T.take + 1.2 ? 'visible' : 'hidden'

      // 2. The light, where we look from, and what stands in the room: the film's white room, then its lamp round the laptop.
      const atDesk = t >= T.desk, s = !atDesk ? caretView(typedTo, grow) : t < T.call ? shotBetween(caretView(letters.length, 1), desk.plain, cubicInOut(ramp(t, T.desk, T.desk + 1.7))) : shotAt(f)
      uniforms.uShade.value = 1
      uniforms.uSoft.value = atDesk ? 0.4 : 0.045
      if (atDesk) { stage.focus.set(-0.4, 1.2, 2.6); stage.sun(180, 66) } else { stage.focus.set(0, 0, 0); stage.sun(-146, 32) }
      if (s) r.look(aim(s), W, H)
      const caretAt = stage.project(desk.caret.x, (CARET.height * desk.caret.scale) / 2, desk.caret.z)
      signals.forEach((n, i) => {
        const spec = SIGNALS[i]
        if (!spec) return
        const arrive = T.signals + i * 0.32, p = spring(t - arrive, 1.1, 6.5), q = cubicIn(ramp(t, T.take + i * 0.05, T.take + i * 0.05 + 0.6))
        const x = mix(spec.at[0] * W + spec.from[0] * W * (1 - p), caretAt.x, q), y = mix(spec.at[1] * H + spec.from[1] * H * (1 - p), caretAt.y, q)
        n.style.visibility = t >= arrive && q < 1 ? 'visible' : 'hidden'
        n.style.opacity = String(clamp(p * 2) * (1 - q))
        n.style.filter = q > 0 ? `blur(${(q * 8).toFixed(2)}px)` : ''
        n.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, -50%) rotate(${(spec.tilt * (1 - q)).toFixed(2)}deg) scale(${(1 - 0.75 * q).toFixed(3)})`
      })
      const sweeping = ramp(t, T.sweep, T.end)
      if (atDesk) {
        r.laptop(LAPTOP, settle(ramp(t, T.desk + 0.35, T.desk + 1.6)))
        stage.lid.uniforms.uDim.value = s?.dim ?? 1
        if (s?.phone) r.upright(stage.phone, s.phone)
        works?.(f)
      }
      if (sweeping > 0) placeCaret(stage, sweepAt(sweeping))
      else if (atDesk) placeCaret(stage, { x: desk.caret.x + (s?.away ?? 0) * desk.caret.away, z: desk.caret.z, scale: desk.caret.scale })
      else placeCaret(stage, { x: desk.caret.x, z: desk.caret.z, scale: desk.caret.scale, on: t >= T.family && blinkOn })
      stage.render()

      // 3. On the phone's glass: the film's own voice screen, at the film's own moment.
      const onPhone = atDesk && stage.phone.mesh.visible
      phoneHost.style.visibility = onPhone ? 'visible' : 'hidden'
      if (onPhone && phone) {
        const [w, h] = stage.phone.across
        phoneHost.style.transform = onto(360, 780, [r.onPage(stage.phone, 0, 0), r.onPage(stage.phone, w, 0), r.onPage(stage.phone, w, h), r.onPage(stage.phone, 0, h)])
        phone.draw(f)
      }

      // 4. The film's pulse: whatever crosses from one of them to the other, and what it carries.
      const p = atDesk ? PULSES.find(([a, b]) => plays(a) && f >= a && f < b + 0.6) : undefined
      pulse.style.visibility = p ? 'visible' : 'hidden'
      if (p) {
        const [from, to, toward, text] = p, there = r.onPage(stage.phone, 180, 330), here = r.onPage(stage.lid, 700, 330), [a, b] = toward === 'phone' ? [here, there] : [there, here]
        const high = Math.min(a.y, b.y) - H * 0.2, along = (x: number) => { const u = 1 - x; return { x: u * u * a.x + 2 * u * x * ((a.x + b.x) / 2) + x * x * b.x, y: u * u * a.y + 2 * u * x * high + x * x * b.y } }
        const reach = (s_: number) => glide(ramp(s_, from, to)), off = smooth(ramp(f, to - 0.05, to + 0.12)), come = smooth(ramp(f, from, from + 0.15))
        beads.forEach((bead, i) => { const q = along(reach(f - i * 0.026)); bead.style.transform = `translate(${q.x.toFixed(1)}px, ${q.y.toFixed(1)}px) scale(${((1 - i / 11) * come).toFixed(3)})`; bead.style.opacity = ((1 - off) * Math.pow(1 - i / 11, 1.6)).toFixed(3) })
        const q = along(reach(f)), rung = ramp(f, to - 0.03, to + 0.55)
        if (carried.textContent !== text) carried.textContent = text
        const wide = carried.offsetWidth / 2 + 12
        ring.style.transform = `translate(${b.x.toFixed(1)}px, ${b.y.toFixed(1)}px) scale(${(0.2 + 2.6 * cubicOut(rung)).toFixed(3)})`; ring.style.opacity = (rung > 0 ? 0.9 * (1 - rung) : 0).toFixed(3)
        carried.style.opacity = (come * (1 - off)).toFixed(3)
        carried.style.transform = `translate(${clamp(q.x, wide, W - wide).toFixed(1)}px, ${(q.y - 24).toFixed(1)}px) translate(-50%, -100%) scale(${(0.86 + 0.14 * come).toFixed(3)})`
      }

      // 5. The pill, the chapters, and the sweep that leaves the account form behind.
      let now: (typeof PILLS)[number] | undefined
      for (const x of PILLS) if (t >= x[0]) now = x
      pill.style.opacity = now && t < T.sweep ? '1' : '0'
      if (now && (pillTime.textContent !== now[1] || pillLine.textContent !== now[2])) { pillTime.textContent = now[1]; pillLine.textContent = now[2] }
      chapters.forEach((b, i) => b.setAttribute('aria-current', String(t >= (CHAPTERS[i]?.at ?? 0) && t < (CHAPTERS[i + 1]?.at ?? Infinity))))
      if (sweeping > 0) {
        const c = sweepAt(sweeping), edge = stage.project(c.x + (CARET.width * c.scale) / 2, 0, c.z).x
        el.style.clipPath = `inset(0 ${Math.max(0, W - edge).toFixed(1)}px 0 0)`
      } else el.style.clipPath = ''
      el.toggleAttribute('data-asking', t >= T.hold - 0.05 && !approved)
    }

    function tick(ms: number) {
      const step = Math.min(0.1, (ms - before) / 1000 || 0)
      before = ms
      if (!calm) {
        if (t < T.hold || approved) t += step
        else { waited += step; if (waited > 3.4) approved = true }
        if (approved && t < T.hold) t = T.hold
      }
      draw()
      if (t >= T.end) { finishNow(); return }
      frame = requestAnimationFrame(tick)
    }

    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { e.preventDefault(); finishNow() }
      else if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault()
        let here = 0
        CHAPTERS.forEach((c, i) => { if (t >= c.at) here = i })
        const to = e.key === 'ArrowRight' ? here + 1 : t - (CHAPTERS[here]?.at ?? 0) > 1.2 ? here : here - 1
        const chapter = CHAPTERS[clamp(to, 0, CHAPTERS.length - 1)]
        if (to >= CHAPTERS.length) jump(T.sweep); else if (chapter) jump(chapter.at)
      } else if ((e.key === 'Enter' || e.key === ' ') && el.hasAttribute('data-asking')) { e.preventDefault(); approve() }
    }
    addEventListener('keydown', onKey)
    chapters.forEach((b, i) => b.addEventListener('click', () => jump(CHAPTERS[i]?.at ?? 0)))
    const onResize = () => { layout(); if (calm) draw() }
    addEventListener('resize', onResize)

    void (async () => {
      const small = Math.min(screen.width, screen.height) < 700
      const made = await createStage(canvas, { paper: small ? paperSmallUrl : paperUrl })
      if (gone) { made.dispose(); return }
      stage = made
      // The film's own pictures, at the film's own widths.
      const pictures: Record<string, Stage['blank']> = {}
      await Promise.all(PICTURES.map(async (name) => {
        const url = PAGES[`./room/img/${name}.webp`]
        if (url) pictures[name] = await made.picture(url, small && !/^(deck|wave|game)/.test(name) ? 1800 : 0)
      }))
      works = createScreens(made, pictures, {}).works
      phone = createPhone({ calm })
      phoneHost.append(phone.el)
      void phone.wake()
      phone.el.querySelector('.panel-yes')?.addEventListener('click', approve)
      await made.prepare()
      if (gone) return
      layout()
      setReady(true)
      if (calm) draw(); else frame = requestAnimationFrame(tick)
    })().catch(() => finishNow())

    return () => {
      gone = true
      cancelAnimationFrame(frame)
      removeEventListener('keydown', onKey)
      removeEventListener('resize', onResize)
      stage?.dispose()
    }
  }, [])

  return (
    <div ref={root} className="oubli-first-run" data-finish={finish} data-ready={ready} role="dialog" aria-label="Welcome to Oubli">
      <canvas className="fr-stage" aria-hidden="true" />
      <i className="fr-wait" aria-hidden="true" />
      <div className="fr-film" aria-hidden="true">
        <i className="fr-big" />
        <p className="say say-open"><span /><i className="mark" /></p>
        <p className="say say-keep"><span /><i className="mark" /></p>
        <div className="fr-cast" dangerouslySetInnerHTML={CAST} />
      </div>
      <p className="fr-headline" aria-label={HEADLINE}>{[...HEADLINE].map((c, i) => <b key={i} aria-hidden="true">{c}</b>)}</p>
      <div className="fr-signals" aria-hidden="true">
        {SIGNALS.map((s, i) => (
          <div key={i} className="fr-signal" data-kind={s.kind}>
            {s.kind === 'text' && <><small>{s.app}{'meta' in s && <i>{s.meta}</i>}</small><strong>{s.who}</strong><span>{s.body}</span></>}
            {s.kind === 'clash' && <><small>Calendar<i>Today</i></small><p><b>4:00 PM</b>The pitch, Northwind</p><p><b>4:00 PM</b>Ellie’s recital, row three</p><em>Same time</em></>}
            {s.kind === 'tabs' && <>{['Pitch, draft nine', 'The Crimean War', 'Cedar Street School', 'Flights to Buffalo'].map((tab) => <span key={tab}>{tab}</span>)}</>}
            {s.kind === 'orb' && <><img src={orbUrl} alt="" /><small>Hey Oubli</small></>}
          </div>
        ))}
      </div>
      <div className="fr-phone oubli-first-run-voice" />
      <div className="fr-pulse" aria-hidden="true"><b />{Array.from({ length: 9 }, (_, i) => <i key={i} />)}<p /></div>
      <p className="fr-pill" aria-live="polite"><b /><span /></p>
      <button type="button" className="fr-skip" onClick={onDone}>Skip to account setup <span aria-hidden="true">→</span></button>
      <nav className="fr-chapters" aria-label="Chapters">{CHAPTERS.map((c) => <button key={c.name} type="button">{c.name}</button>)}</nav>
      <div className="fr-finish" role="radiogroup" aria-label="Finish">
        {(['paper', 'obsidian', 'glass'] as const).map((f, i) => (
          <span key={f}>{i > 0 && <i aria-hidden="true">·</i>}<button type="button" role="radio" aria-checked={finish === f} onClick={() => onFinish(f)}>{f[0]?.toUpperCase()}{f.slice(1)}</button></span>
        ))}
      </div>
    </div>
  )
}
