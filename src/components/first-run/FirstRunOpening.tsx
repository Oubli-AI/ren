/**
 * Oubli's first run, before the Create account form (Tim's brief, 2026-12-25).
 *
 * It plays in the website's own room: its laptop, phone, rigid orange caret, paper floor and sun, copied byte for byte
 * into ./room, with the real app's pictures on the screens. The phone shows the approved voice screen (the app's copy
 * of the design, ../agent-panel/voice-screen), driven through the design's own list of states (./voice/states.js).
 *
 * 0. The family, as the website's film introduces them (its own story.js, people.js and figures, byte for byte): the
 *    caret writes the day a line at a time, and You, Maya, Ellie, Theo, Mom and Dad step up as they are named, then
 *    everyone together with Sam: "So you write it all down."
 * 1. The caret on paper writes "Forget the busywork."; the afternoon's messages, calls, clashes and tabs fly in, and
 *    the caret takes them.
 * 2. Say it: the phone in front, the laptop behind. Oubli calls Maya and asks before it moves anything; Approve (or a
 *    short wait) sends one orange pulse into the laptop.
 * 3. Done for you: square on to the laptop, the calendar, the deck and the brief, while the ask oubli rail checks off.
 * 4. Remembered: Build, Vibe and People, then both devices at rest: Library on the laptop, the recap on the phone.
 * 5. The caret sweeps across and leaves the Create account form behind it.
 *
 * Nothing here calls a model or a server. Skip, Escape, the chapters and the arrow keys are always there.
 */
import { useEffect, useRef, useState } from 'react'
import { Matrix4, Quaternion, Vector3 } from './room/vendor/three.js'
import { CARET, createStage, type Screen, type Stage } from './room/js/stage.js'
import { clamp, cubicIn, cubicInOut, mix, ramp, settle, smooth, spring } from './room/js/choreo.js'
import { AT, LINES as FILM, reading as said } from './room/js/story.js'
import { createCast } from './room/js/people.js'
import castHtml from './room/cast.html?raw'
import { createPanel, type Panel, type PanelSay } from '../agent-panel/voice-screen/js/panel.js'
import { LINES, STATES, type VoiceState } from './voice/states.js'
import '../agent-panel/voice-screen/css/panel.css'
import './first-run.css'
import paperUrl from './room/img/paper.webp?url'
import paperSmallUrl from './room/img/paper-small.webp?url'
import homeUrl from './room/img/home.webp?url'
import movedUrl from './room/img/moved.webp?url'
import issueUrl from './room/img/issue.webp?url'
import documentsUrl from './room/img/documents.webp?url'
import buildUrl from './room/img/build.webp?url'
import vibeUrl from './room/img/vibe.webp?url'
import peopleUrl from './room/img/mom2.webp?url'
import libraryUrl from './room/img/library.webp?url'
import recapUrl from './img/phone-recap.webp?url'
import orbUrl from '../agent-panel/voice-screen/img/orb-listening.webp?url'

export type Finish = 'paper' | 'obsidian' | 'glass'

const RAD = Math.PI / 180
/** The family's figures. One object for good, so React never writes them again after they have been placed. */
const CAST = { __html: castHtml }
const BLINK = 1.06
const HEADLINE = 'Forget the busywork.'

// ---- The voice screen's part: the design's own states, in the order the call goes, and how long each stays. ----------

const SAY_IT: readonly (readonly [string, number])[] = [
  ['ready', 0.9], ['listening', 3.9], ['thinking', 0.8], ['speaking', 2.8], ['calling', 2], ['maya', 2.6], ['ended', 1.1], ['approve', 1.7], ['approved', 2.2],
]
/** In the approve state: when the clock waits for your tap, and when the tap lands if you leave it to Oubli. */
const ASKS_AT = 1.3, TAPPED = 0.05
const VOICE = SAY_IT.map(([id, long]) => {
  const state = STATES.find((s) => s.id === id)
  if (!state) throw new Error(`voice screen has no state ${id}`)
  return { state, long }
})
const VOICE_LONG = VOICE.reduce((sum, v) => sum + v.long, 0)

// ---- The clock -------------------------------------------------------------------------------------------------------

const T = (() => {
  // The family's opening is the film's own, to its own clock; the rest follows it.
  const family = AT.flood, type = family + 0.9, signals = family + 2.7, take = family + 5.7, desk = family + 6.5, say = family + 8.3
  const starts: number[] = []
  let at = say
  for (const v of VOICE) { starts.push(at); at += v.long }
  const approve = starts[SAY_IT.findIndex(([id]) => id === 'approve')] ?? say
  const approved = starts[SAY_IT.findIndex(([id]) => id === 'approved')] ?? say
  const work = say + VOICE_LONG, read = work + 1.5
  const deck = read + 2.6, brief = deck + 2.6, build = brief + 2.8, vibe = build + 2.2, people = vibe + 2.2, rest = people + 2.4, handled = rest + 1.4
  const sweep = handled + 3.4, end = sweep + 1.9
  return { family, type, signals, take, desk, say, starts, hold: approve + ASKS_AT, approved, pulse: approved + 0.15, arrive: approved + 0.95, work, read, deck, brief, build, vibe, people, rest, handled, sweep, end }
})()

const CHAPTERS = [
  { name: 'Your family', at: 0 },
  { name: 'Your day', at: T.family },
  { name: 'Say it', at: T.desk },
  { name: 'Done for you', at: T.work },
  { name: 'Remembered', at: T.build },
] as const

/** The floating pill: the time, and what is happening. */
const PILLS: readonly (readonly [number, string, string])[] = [
  [T.say + 0.6, '3:05', 'You just say it.'],
  [T.starts[7] ?? T.hold, '3:06', 'Nothing changes until you approve.'],
  [T.read, '3:07', 'Oubli moves the pitch, the deck and your brief.'],
  [T.build, '3:18', 'Theo’s study game, built.'],
  [T.vibe, '3:21', 'A song for Ellie’s recital.'],
  [T.people, '3:24', 'Mom’s remote, found.'],
  [T.handled, '4:00', 'Thursday, handled.'],
]

/** What the laptop shows, from when, and its address. */
const LID: readonly (readonly [number, string, string])[] = [
  [0, 'home', 'oubli://home'], [T.arrive, 'moved', 'oubli://calendar'], [T.deck, 'issue', 'oubli://execute'], [T.brief, 'documents', 'oubli://documents'],
  [T.build, 'build', 'oubli://build'], [T.vibe, 'vibe', 'oubli://vibe'], [T.people, 'people', 'oubli://people'], [T.rest - 0.3, 'library', 'oubli://library'],
]
/** The ask oubli rail on the laptop: each step, and when it is done. */
const STEPS: readonly (readonly [string, number])[] = [
  ['Move the Northwind pitch to 5:00', T.read + 1], ['Update the pitch deck', T.deck + 1.2], ['Draft your briefing for Maya', T.brief + 1.1], ['Tell Priya the new time', T.brief + 2.1],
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

// ---- The room's own geometry, as the website's film places it ---------------------------------------------------------

interface Seat { x: number; z: number; yaw: number; scale: number }
const SEATS = { laptop: { x: -2, z: 0, yaw: 0, scale: 1 }, phone: { x: 3.05, z: 3.2, yaw: -0.1, scale: 1.5 }, caret: { x: 1.5, z: 1.8 } }
const LEAN = 12 * RAD

interface Cam { x: number; y: number; z: number; yaw: number; pitch: number; roll: number; fov: number; sx: number; sy: number }
const between = (a: Cam, b: Cam, x: number): Cam => ({
  x: mix(a.x, b.x, x), y: mix(a.y, b.y, x), z: mix(a.z, b.z, x), yaw: mix(a.yaw, b.yaw, x), pitch: mix(a.pitch, b.pitch, x),
  roll: mix(a.roll, b.roll, x), fov: mix(a.fov, b.fov, x), sx: mix(a.sx, b.sx, x), sy: mix(a.sy, b.sy, x),
})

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
  const { camera, lid, deck, phone, caret } = stage
  const seat = new Matrix4(), step = new Matrix4(), at = new Vector3(), turn = new Quaternion(), size = new Vector3(), up = new Vector3(0, 1, 0), side = new Vector3(1, 0, 0)
  return {
    /** The laptop, `open` from 0 (shut) to 1. */
    laptop({ x, z, yaw, scale }: Seat, open: number) {
      lid.mesh.visible = deck.mesh.visible = true
      seat.compose(at.set(x, 0, z), turn.setFromAxisAngle(up, yaw), size.setScalar(scale))
      deck.place.compose(at.set(0, deck.size.z / 2, deck.size.y / 2), turn.setFromAxisAngle(side, -90 * RAD), size.setScalar(1)).premultiply(seat)
      lid.place.makeTranslation(0, lid.size.y / 2, -lid.size.z / 2).premultiply(step.makeRotationX(mix(90 * RAD, -LEAN, open))).premultiply(step.makeTranslation(0, deck.size.z + 0.004, 0)).premultiply(seat)
      deck.uniforms.uOpen.value = open
    },
    /** The phone, on its end. */
    handset({ x, z, yaw, scale }: Seat) {
      phone.mesh.visible = true
      seat.compose(at.set(x, 0, z), turn.setFromAxisAngle(up, yaw), size.setScalar(scale))
      phone.place.makeTranslation(0, phone.size.y / 2, 0).premultiply(seat)
    },
    /** The caret, standing straight, its foot at (x, z). */
    stand(x: number, z: number, on: boolean) {
      caret.mesh.visible = on
      caret.bend.set(0, 0.4, 0, 1)
      caret.thick.set(1, 1)
      caret.place.makeTranslation(x, 0, z)
    },
    /** Where a spot of a screen is in the room, given in that screen's own pixels. */
    spot(screen: Screen, px: number, py: number) {
      const { pane, size: s, across } = screen, k = pane.w / across[0]
      return new Vector3(pane.x + px * k - pane.w / 2, pane.y + pane.h / 2 - py * k, s.z / 2).applyMatrix4(screen.place)
    },
    /** The four corners of a screen on the page. */
    corners(screen: Screen) {
      const [w, h] = screen.across
      return [[0, 0], [w, 0], [w, h], [0, h]].map(([u = 0, v = 0]) => { const p = this.spot(screen, u, v); return stage.project(p.x, p.y, p.z) })
    },
    look(c: Cam, W: number, H: number) {
      camera.fov = c.fov
      camera.position.set(c.x, c.y, c.z)
      const away = Math.hypot(c.x, c.y, c.z)
      camera.near = Math.max(0.02, (away - 20) * 0.6); camera.far = away + 120
      camera.rotation.set(c.pitch * RAD, c.yaw * RAD, c.roll * RAD)
      camera.setViewOffset(W, H, -c.sx * W, c.sy * H, W, H)
    },
  }
}

/** A camera placed by what it has to see: `fit` units across and up around `at`, whatever shape the page is. */
function see(W: number, H: number, { at, az = 0, el = 0, fov = 28, fit, sx = 0, sy = 0 }: { at: readonly [number, number, number]; az?: number; el?: number; fov?: number; fit: readonly [number, number]; sx?: number; sy?: number }): Cam {
  const half = Math.tan((fov * RAD) / 2), d = Math.max(fit[1] / 2 / half, fit[0] / 2 / (half * (W / H))), c = Math.cos(el * RAD)
  return { x: at[0] + d * Math.sin(az * RAD) * c, y: at[1] + d * Math.sin(el * RAD), z: at[2] + d * Math.cos(az * RAD) * c, yaw: az, pitch: -el, roll: 0, fov, sx, sy }
}

// ---- The voice screen, worked out from the clock alone, so any moment can be drawn on its own -------------------------

const SOFT = { call: 3.6, show: 5, open: 5.5, type: 5.5, ring: 7, turn: 6, beside: 5, offered: 5, done: 6, shared: 5, over: 4 } as const
type SoftKey = keyof typeof SOFT
const goals = (s: VoiceState): Record<SoftKey, number> => {
  const g = { call: s.call ?? 0, show: s.show ?? 0, open: s.open ?? 0, type: s.type ?? 0, ring: s.ring ?? 0, turn: s.turn ?? 0, beside: s.aside ? 1 : 0, offered: s.offer ? 1 : 0, done: s.done ?? 0, shared: s.sharing ? 1 : 0, over: s.over ?? 0 }
  if (g.open && g.show) g.show = 0
  return g
}
const voiced = (t: number, long = 0) => (long && t > 0 && t < long ? 0.35 + 0.65 * Math.abs(Math.sin(t * 7.3) * Math.sin(t * 3.1 + 0.6)) : 0)

function voiceAt(t: number, calm: boolean) {
  const soft: Record<SoftKey, number> = { call: 0, show: 0, open: 0, type: 0, ring: 0, turn: 0, beside: 0, offered: 0, done: 0, shared: 0, over: 0 }
  let says: PanelSay[] = [], kept = { aside: '', offer: '', sharing: '' }, current = VOICE[0]?.state, local = 0, previous: VoiceState | undefined
  for (let i = 0; i < VOICE.length; i++) {
    const v = VOICE[i], start = T.starts[i]
    if (!v || start === undefined || t < start) break
    const s = v.state, next = T.starts[i + 1], spent = Math.min(t, next ?? Infinity) - start
    const same = says.find((x) => x.until === undefined && s.say && x.text === s.say[1] && s.say[2] === 0)
    for (const x of says) if (x.until === undefined && x !== same) x.until = start
    if (s.say && !same) { const [who, text, each, small] = s.say; says.push({ who, text, small, each, at: start + (previous ? 0.32 : 0) + (s.call && !previous?.call ? 0.45 : 0) }) }
    says = says.filter((x) => x.until === undefined || start - x.until < 1)
    const g = goals(s)
    for (const k of Object.keys(SOFT) as SoftKey[]) soft[k] += (g[k] - soft[k]) * (calm ? 1 : 1 - Math.exp(-Math.max(0, spent) * SOFT[k]))
    kept = { aside: s.aside ?? kept.aside, offer: s.offer ?? kept.offer, sharing: s.sharing ?? kept.sharing }
    current = s; local = spent; previous = s
  }
  const s = current ?? STATES[0]
  if (!s) return null
  const press = s.id === 'approve' ? smooth(clamp((local - ASKS_AT - TAPPED) / 0.16)) : s.done ? 1 - smooth(clamp(local / 0.3)) : 0
  const count = (s.since ?? 0) + Math.floor(local), length = s.since === undefined ? '' : `${Math.floor(count / 60)}:${String(count % 60).padStart(2, '0')}`
  return {
    ...s, ...soft, ...kept, with: s.with ?? 'maya', says, now: t, voice: voiced(local - 0.4, s.loud), press, length,
    lines: LINES.slice(0, s.heard), typed: '', height: 780,
  }
}

// ---- The opening -----------------------------------------------------------------------------------------------------

const lidPicture = (t: number) => { let pick: readonly [number, string, string] = [0, 'home', 'oubli://home']; for (const l of LID) if (t >= l[0]) pick = l; return pick }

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
    const signals = [...el.querySelectorAll<HTMLElement>('.fr-signal')], phoneHost = $<HTMLElement>('.fr-phone'), lidHost = $<HTMLElement>('.fr-lid')
    const address = $<HTMLElement>('.fr-address-text'), dim = $<HTMLElement>('.fr-dim'), rail = $<HTMLElement>('.fr-rail'), steps = [...rail.querySelectorAll<HTMLElement>('li')]
    const pill = $<HTMLElement>('.fr-pill'), pillTime = $<HTMLElement>('.fr-pill b'), pillLine = $<HTMLElement>('.fr-pill span')
    const big = $<HTMLElement>('.fr-big'), ground = $<HTMLElement>('.fr-cast'), sayOpen = $<HTMLElement>('.say-open'), sayKeep = $<HTMLElement>('.say-keep')
    const cast = createCast($('.cast'), (node, name, value) => { node.style.setProperty(name, value) })
    const pulse = $<SVGPathElement>('.fr-pulse path'), chapters = [...el.querySelectorAll<HTMLButtonElement>('.fr-chapters button')]
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    let stage: Stage | undefined, panel: Panel | undefined, frame = 0, gone = false
    let W = 1, H = 1, t = calm ? T.handled + 0.5 : 0, before = 0, waited = 0, approved = false, shown = ''
    const textures = new Map<string, Stage['blank']>()
    let giant = { w: 1, h: 1 }, stands = 1, restOpen = { x: 0, y: 0, w: 1, h: 1 }, tall = false
    let caretShot = { big: null as Cam | null, x0: 0, x1: 0, y: 0, px: 0 }, deskShot: Cam | null = null, readShot: Cam | null = null, restShot: Cam | null = null

    const finishNow = () => { if (gone) return; gone = true; cancelAnimationFrame(frame); done.current() }
    const jump = (to: number) => { t = to; if (to > T.hold) approved = true; waited = 0 }
    const approve = () => { if (!approved && t >= T.hold - 0.01) { approved = true } }

    function layout() {
      if (!stage) return
      W = el.clientWidth || innerWidth; H = el.clientHeight || innerHeight
      stage.resize(W, H, Math.min(devicePixelRatio || 1, 2))
      // The film's own measures: its giant caret, and where the caret rests before the day is written.
      tall = H > W * 1.05
      stands = ground.clientHeight || H // the family stands on the chapters' line, not under it
      giant.h = Math.min(H * (tall ? 0.42 : 0.5), 620); giant.w = (giant.h * CARET.width) / CARET.height
      const line = sayOpen.firstElementChild, was = line?.textContent ?? '', o = el.getBoundingClientRect()
      if (line) line.textContent = ''
      const m = sayOpen.lastElementChild?.getBoundingClientRect()
      if (m) restOpen = { x: m.left - o.left, y: m.top - o.top, w: m.width, h: m.height }
      if (line) line.textContent = was
      // The headline, and the caret standing at the end of what is typed.
      const box = headline.getBoundingClientRect(), last = letters[letters.length - 1]?.getBoundingClientRect()
      const px = box.height * 0.84
      caretShot = {
        big: see(W, H, { at: [SEATS.caret.x, CARET.height / 2, SEATS.caret.z], fov: 26, fit: [0.01, CARET.height / Math.min(0.5, 620 / H)] }),
        x0: box.left, x1: last ? last.right : box.right, y: box.top + box.height * 0.53, px,
      }
      const room_ = { w: 12.6, h: 5.7 }
      deskShot = see(W, H, { at: [-0.6, 2.1, 1.6], az: SEATS.phone.yaw / RAD, fov: 28, fit: [room_.w, room_.h], sy: 0.035 })
      restShot = see(W, H, { at: [-0.6, 2.1, 1.6], az: SEATS.phone.yaw / RAD, el: 4, fov: 28, fit: [room_.w * 1.02, room_.h * 1.02], sy: 0.04 })
      const r = room(stage)
      r.laptop(SEATS.laptop, 1)
      const middle = r.spot(stage.lid, 600, 375)
      readShot = see(W, H, { at: [middle.x, middle.y, middle.z], el: 12, fov: 26, fit: [stage.lid.pane.w * 1.1, stage.lid.pane.h * 1.3], sy: -0.045 })
    }

    /** The caret close to, at the end of the first `n` letters (or, before them, big in the middle). */
    function caretCam(typedTo: number, grow: number): Cam {
      const { big, x0, x1, y, px } = caretShot
      const end = typedTo <= 0 ? x0 : (letters[typedTo - 1]?.getBoundingClientRect().right ?? x1) - el.getBoundingClientRect().left
      const X = end + px * 0.06 + (CARET.width / CARET.height) * px / 2
      const close = see(W, H, { at: [SEATS.caret.x, CARET.height / 2, SEATS.caret.z], fov: 26, fit: [0.01, CARET.height * H / px], sx: X / W - 0.5, sy: y / H - 0.5 })
      return big ? between(big, close, grow) : close
    }

    function draw() {
      if (!stage || !deskShot || !readShot || !restShot) return
      const r = room(stage)
      // 0. The family, the way the film brings them in.
      const write = (host: HTMLElement, line: { text: string; on: boolean }) => {
        const words = host.firstElementChild, caret = host.lastElementChild
        if (words && words.textContent !== line.text) words.textContent = line.text
        if (caret instanceof HTMLElement) caret.style.opacity = line.on ? '1' : '0'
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
      const blinkOn = !idle || (t % BLINK) < BLINK / 2
      letters.forEach((b, i) => {
        const shown_ = i < typedTo, gone_ = settle(ramp(t, T.take + 0.03 * i, T.take + 0.03 * i + 0.7))
        b.style.opacity = shown_ ? String(1 - gone_) : '0'
        b.style.filter = gone_ > 0 ? `blur(${(gone_ * 7).toFixed(2)}px)` : ''
        b.style.transform = gone_ > 0 ? `translateY(${(-gone_ * 10).toFixed(2)}px)` : ''
      })
      headline.style.visibility = t < T.take + 1.2 ? 'visible' : 'hidden'
      const caretAt = stage.project(SEATS.caret.x, CARET.height / 2, SEATS.caret.z)
      signals.forEach((s, i) => {
        const spec = SIGNALS[i]
        if (!spec) return
        const arrive = T.signals + i * 0.32, p = spring(t - arrive, 1.1, 6.5), q = cubicIn(ramp(t, T.take + i * 0.05, T.take + i * 0.05 + 0.6))
        const bx = spec.at[0] * W, by = spec.at[1] * H
        const x = mix(bx + spec.from[0] * W * (1 - p), caretAt.x, q), y = mix(by + spec.from[1] * H * (1 - p), caretAt.y, q)
        s.style.visibility = t >= arrive && q < 1 ? 'visible' : 'hidden'
        s.style.opacity = String(clamp(p * 2) * (1 - q))
        s.style.filter = q > 0 ? `blur(${(q * 8).toFixed(2)}px)` : ''
        s.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, -50%) rotate(${(spec.tilt * (1 - q)).toFixed(2)}deg) scale(${(1 - 0.75 * q).toFixed(3)})`
      })

      // 2. Where we look from.
      let cam: Cam
      const pull = cubicInOut(ramp(t, T.desk, T.desk + 1.7)), toRead = cubicInOut(ramp(t, T.work, T.work + 1.5)), toRest = cubicInOut(ramp(t, T.rest, T.rest + 1.6))
      if (t < T.desk) cam = caretCam(typedTo, grow)
      else if (t < T.work) cam = between(caretCam(letters.length, 1), deskShot, pull)
      else if (t < T.rest) cam = between(deskShot, readShot, toRead)
      else cam = between(readShot, restShot, toRest)
      r.look(cam, W, H)

      // 3. What stands in the room.
      const devices = t >= T.desk
      if (devices) {
        r.laptop(SEATS.laptop, settle(ramp(t, T.desk + 0.35, T.desk + 1.6)))
        const slide = 1 - settle(ramp(t, T.desk + 0.2, T.desk + 1.5))
        r.handset({ ...SEATS.phone, x: SEATS.phone.x + slide * 6 })
      } else stage.lid.mesh.visible = stage.deck.mesh.visible = stage.phone.mesh.visible = false
      const sweeping = ramp(t, T.sweep, T.end)
      const reading = t >= T.work + 0.6 && t < T.rest + 0.4
      if (sweeping > 0) r.stand(mix(9, -9, cubicInOut(sweeping)), 4.7, true)
      else r.stand(SEATS.caret.x, SEATS.caret.z, t >= T.family && (t < T.take + 0.9 ? blinkOn : true) && !reading && !(t > T.take + 0.25 && t < T.desk + 0.6))

      // 4. The screens.
      const [, name, url] = lidPicture(t)
      const pic = textures.get(name)
      if (pic && stage.lid.uniforms.uPicture.value !== pic) stage.lid.uniforms.uPicture.value = pic
      const recap = textures.get('recap')
      stage.phone.uniforms.uPicture.value = t >= T.work + 1 && recap ? recap : stage.blank
      if (url !== shown) { shown = url; const [scheme, rest] = url.split('://'); address.innerHTML = ''; const a = document.createElement('i'); a.textContent = `${scheme}://`; address.append(a, rest ?? '') }

      stage.render()

      // 5. What lies on the glass: the voice screen on the phone, the address and the rail on the laptop.
      if (devices) {
        const phoneOn = t < T.work + 1
        phoneHost.style.visibility = phoneOn ? 'visible' : 'hidden'
        if (phoneOn) phoneHost.style.transform = onto(360, 780, r.corners(stage.phone))
        lidHost.style.visibility = 'visible'
        lidHost.style.transform = onto(1200, 750, r.corners(stage.lid))
        dim.style.opacity = String(0.28 * (1 - toRead) * (t < T.rest ? 1 : 1 - toRest))
        rail.style.opacity = String(smooth(ramp(t, T.read - 0.4, T.read + 0.2)) * (1 - smooth(ramp(t, T.build - 0.6, T.build))))
        steps.forEach((li, i) => { const at = STEPS[i]?.[1] ?? Infinity; li.toggleAttribute('data-done', t >= at) ; li.toggleAttribute('data-now', t >= (STEPS[i - 1]?.[1] ?? T.read) && t < at) })
      } else { phoneHost.style.visibility = 'hidden'; lidHost.style.visibility = 'hidden' }
      if (panel && t >= T.desk) { const m = voiceAt(t, calm); if (m) panel.draw(m) }

      // 6. The orange pulse, from your Approve into the laptop.
      const run = ramp(t, T.pulse, T.arrive)
      if (run > 0 && run < 1 && panel) {
        const yes = panel.el.querySelector('.panel-yes')?.getBoundingClientRect(), o = el.getBoundingClientRect()
        const lidMid = r.spot(stage.lid, 600, 375), to = stage.project(lidMid.x, lidMid.y, lidMid.z)
        const from = yes ? { x: yes.left + yes.width / 2 - o.left, y: yes.top + yes.height / 2 - o.top } : to
        pulse.setAttribute('d', `M${from.x.toFixed(1)} ${from.y.toFixed(1)} Q${((from.x + to.x) / 2).toFixed(1)} ${(Math.min(from.y, to.y) - H * 0.22).toFixed(1)} ${to.x.toFixed(1)} ${to.y.toFixed(1)}`)
        const length = pulse.getTotalLength(), head = settle(run) * 1.15
        pulse.style.strokeDasharray = `${(length * 0.2).toFixed(1)} ${(length * 2).toFixed(1)}`
        pulse.style.strokeDashoffset = String((-(head - 0.2) * length).toFixed(1))
        pulse.style.opacity = String(1 - smooth(ramp(run, 0.8, 1)))
      } else pulse.style.opacity = '0'

      // 7. The pill, the chapters, and the sweep that leaves the account form behind.
      let p: (typeof PILLS)[number] | undefined
      for (const x of PILLS) if (t >= x[0]) p = x
      const pillOn = p && t < T.sweep
      pill.style.opacity = pillOn ? '1' : '0'
      if (p && pillTime.textContent !== p[1]) { pillTime.textContent = p[1]; pillLine.textContent = p[2] }
      chapters.forEach((b, i) => b.setAttribute('aria-current', String(t >= (CHAPTERS[i]?.at ?? 0) && t < (CHAPTERS[i + 1]?.at ?? Infinity))))
      if (sweeping > 0) {
        const edge = stage.project(mix(9, -9, cubicInOut(sweeping)) + CARET.width / 2, CARET.height / 2, 4.7).x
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
        let now = 0
        CHAPTERS.forEach((c, i) => { if (t >= c.at) now = i })
        const to = e.key === 'ArrowRight' ? now + 1 : t - (CHAPTERS[now]?.at ?? 0) > 1.2 ? now : now - 1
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
      stage.paper.mesh.visible = false
      stage.wall.mesh.visible = false
      stage.tablet.mesh.visible = false
      stage.uniforms.uShade.value = 1
      stage.focus.set(-1.2, 1.2, 1.4)
      stage.sun(-128, 28)
      const pictures: readonly (readonly [string, string, number])[] = [
        ['home', homeUrl, 2160], ['moved', movedUrl, 2160], ['issue', issueUrl, 2160], ['documents', documentsUrl, 2160], ['build', buildUrl, 2160],
        ['vibe', vibeUrl, 2160], ['people', peopleUrl, 2160], ['library', libraryUrl, 2160], ['recap', recapUrl, 720],
      ]
      await Promise.all(pictures.map(async ([name, url, width]) => { textures.set(name, await made.picture(url, width)) }))
      panel = createPanel({ calm })
      phoneHost.append(panel.el)
      void panel.wake()
      panel.el.querySelector('.panel-yes')?.addEventListener('click', approve)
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
      <div className="fr-lid" aria-hidden="true">
        <div className="fr-dim" />
        <div className="fr-address"><span className="fr-address-text" /></div>
        <aside className="fr-rail">
          <header><b />ask oubli</header>
          <ol>{STEPS.map(([step]) => <li key={step}><svg viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 7.5" /></svg>{step}</li>)}</ol>
        </aside>
      </div>
      <div className="fr-phone oubli-first-run-voice" />
      <svg className="fr-pulse" aria-hidden="true"><path /></svg>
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
