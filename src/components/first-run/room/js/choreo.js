/*
 * Where the forty-seven notes stand, how they drop in, how they open and how the caret takes them home.
 * Everything here is worked out from the film's clock, so any moment can be drawn on its own.
 */
import { Quaternion, Vector3, Matrix4 } from '../vendor/three.js'
import { CARET } from './stage.js'
import { NOTES } from './notes.js'

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x))
export const ramp = (t, a, b) => clamp((t - a) / (b - a))
export const smooth = (x) => x * x * (3 - 2 * x)
export const mix = (a, b, x) => a + (b - a) * x
/** Oubli's own curve, cubic-bezier(0.19, 1, 0.22, 1), as the function it approximates. */
export const settle = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : 1 - Math.pow(2, -10 * x))
export const cubicIn = (x) => x * x * x
export const cubicOut = (x) => 1 - Math.pow(1 - x, 3)
export const cubicInOut = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2)
/** A knock that dies away: 0 before it, then a swing that starts at once. */
export const knock = (s, f = 6, d = 7) => (s <= 0 ? 0 : Math.exp(-d * s) * Math.sin(s * f * Math.PI * 2))

/** A spring let go at 0: past 1, back, and still. */
export const spring = (s, f = 2.2, d = 6) => (s <= 0 ? 0 : 1 - Math.exp(-d * s) * Math.cos(s * f * Math.PI * 2))
/** Up and down again once, between `a` and `b`. */
export const nod = (t, a, b, hold = 0) => { const h = (b - a) * (1 - hold) / 2; return smooth(ramp(t, a, a + h)) * (1 - smooth(ramp(t, b - h, b))) }

/** Small, repeatable chance: the same note always gets the same luck. */
export function chance(seed) {
  let a = (seed * 2654435761) >>> 0
  return () => {
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

/** The rings they stand in: how many, how far out, how far out they come to rest, how high they lie then, how late they go, and how much they open out to begin with. */
const RINGS = [
  { count: 13, radius: 0.82, rest: 0.86, lift: 0.1, lead: 0.12, flare: 0.1 },
  { count: 16, radius: 1.2, rest: 1.78, lift: 0.05, lead: 0.06, flare: 0.16 },
  { count: 18, radius: 1.6, rest: 2.72, lift: 0.012, lead: 0, flare: 0.22 },
]

function shuffle(list, luck) {
  for (let i = list.length - 1; i > 0; i--) { const j = Math.floor(luck() * (i + 1)); [list[i], list[j]] = [list[j], list[i]] }
  return list
}

/** The crowd, inner ring first. `order` is when each one lands. */
export const crowd = (() => {
  const luck = chance(47), kinds = [[], [], [], [], []]
  NOTES.forEach(([kind], i) => kinds[kind].push(i))
  const [plain, ruled, slips, cards, days] = kinds
  // The days and the long ruled pages close in, receipts sticking out behind them, the rest around.
  const rings = [[...days, ...ruled.slice(0, 8)], [...ruled.slice(8), ...slips, ...plain.slice(0, 5)], [...plain.slice(5), ...cards]].map((notes) => shuffle(notes, luck))
  const all = []
  RINGS.forEach((ring, r) => {
    for (let i = 0; i < ring.count; i++) {
      const a = ((i + (r === 1 ? 0.5 : 0) + (luck() - 0.5) * 0.16) / ring.count) * Math.PI * 2
      all.push({ ring: r, angle: a, note: rings[r][i], high: NOTES[rings[r][i]][2], luck: luck(), askew: luck() - 0.5, off: luck() - 0.5, tilt: (luck() - 0.5) * 0.13 })
    }
  })
  // They land spread round the circle, so it fills from every side.
  const order = all.map((_, i) => i).sort((a, b) => (all[a].ring - all[b].ring) * 0.55 + (all[a].luck - all[b].luck) * 1.9)
  order.forEach((i, k) => { all[i].order = k })
  return all
})()

const up = new Vector3(0, 1, 0), X = new Vector3(), Y = new Vector3(), Z = new Vector3(), m = new Matrix4()

/** Stand a sheet at bearing `angle`, leaning `lean` radians outward (0 up, PI/2 flat on the floor, its written side up), turned by `twist` about its own length and by `tilt` within its own plane. */
function pose(angle, lean, twist, tilt, turn) {
  const s = Math.sin(angle), c = Math.cos(angle), sl = Math.sin(lean), cl = Math.cos(lean)
  X.set(-c, 0, s); Y.set(s * sl, cl, c * sl); Z.crossVectors(X, Y)
  X.applyAxisAngle(Y, twist); Z.applyAxisAngle(Y, twist)
  X.applyAxisAngle(Z, tilt); Y.applyAxisAngle(Z, tilt)
  return turn.setFromRotationMatrix(m.makeBasis(X, Y, Z))
}

/** It hesitates, then goes. */
export function topple(x) { return x <= 0 ? 0 : x >= 1 ? 1 : (Math.cosh(3.4 * x) - 1) / (Math.cosh(3.4) - 1) }

/**
 * Write the crowd into the stage.
 * `drop` 0..1 how far the arrival has run, `fall` seconds since they were let go, `home` seconds since the caret called.
 */
export function placeCrowd(stage, { drop = 1, fall = -1, home = -1, shake = 0 }) {
  const { paper } = stage, q = new Quaternion(), p = new Vector3()
  crowd.forEach((t, i) => {
    const ring = RINGS[t.ring], flare = ring.flare + t.askew * 0.12, turned = 0.13 + t.luck * 0.09, shape = { bow: 1 / ring.radius, bend: -flare, tip: 0, narrow: 0, slide: 0, shut: 1, blur: 0 }
    let lean = 0, twist = turned, tilt = t.tilt, away = ring.radius + t.off * 0.16, foot = Math.abs(tilt) * 0.5, angle = t.angle
    if (drop < 1) {
      // Arrivals come faster and faster: the last ones land almost together.
      const start = Math.pow(t.order / 47, 0.62) * 0.86, x = (drop - start) / 0.14
      if (x <= 0) { paper.set(i, p.set(0, -50, 0), q.identity(), 0, 0); return }
      const y = x < 1 ? 1 - x * x : 0
      foot += y * 5.2
      shape.blur = x < 1 ? 0.5 * x * smooth(clamp(y * 6)) : 0
      // Paper gives when it lands.
      if (x >= 1) shape.bend -= 0.34 * Math.exp(-(x - 1) * 1.7) * Math.sin((x - 1) * 5.5)
    }
    if (fall >= 0) {
      // Its top goes first and the rest unrolls after it, like a petal. Then it lies there with its end a little up.
      const x = (fall - ring.lead - t.luck * 0.1) / 1.02, flat = topple(x), down = smooth(clamp(x / 0.8)), since = x - 1
      lean = (Math.PI / 2) * flat
      shape.bend = lean - mix(flare, Math.PI / 2, down) + (since > 0 ? 0.13 * Math.exp(-since * 6) * Math.sin(since * 13) ** 2 : 0)
      shape.tip = (0.16 + 0.3 * t.luck) * (since > 0 ? 1 - Math.exp(-since * 7) * Math.cos(since * 9) : 0)
      shape.bow = mix(1 / ring.radius, 0.07, smooth(clamp(x * 1.5)))
      shape.shut = 1 - smooth(clamp(x * 1.3))
      twist = mix(turned, 0.024, smooth(clamp(x))); tilt *= 1 - smooth(clamp(x * 1.4))
      away = mix(away, ring.rest, cubicOut(clamp((x - 0.3) / 0.95)))
      foot = mix(foot, ring.lift, smooth(clamp(x * 1.2 - 0.2)))
      angle += t.askew * 0.14 * smooth(clamp(x))
    } else if (shake) shape.bend -= shake * (0.5 + t.luck)
    if (home >= 0) {
      // Drawn along the floor to the caret, narrowing as it nears it, then in.
      const wait = (((t.angle / (Math.PI * 2)) % 1) + 1) % 1, x = clamp((home - wait * 0.5) / 0.66), way = away - 0.09, go = cubicIn(x) * (way + t.high + 0.03)
      away -= Math.min(go, way); shape.slide = Math.max(0, go - way); shape.narrow = smooth(clamp(go / way)); shape.tip *= 1 - shape.narrow; shape.bow *= 1 - shape.narrow
      foot *= 1 - shape.narrow * 0.8
      angle += 0.42 * cubicIn(x)
    }
    pose(angle, lean, twist, tilt, q)
    paper.set(i, p.set(Math.sin(angle) * away, foot, Math.cos(angle) * away), q, 1, t.note, shape)
  })
  paper.show(47)
}

const out = new Vector3(0, 0, 1), spin = new Quaternion(), tip = new Quaternion()
/**
 * Stand the caret on its foot: `turn` which way it faces, `lean` how far it tips to the left, `bow` how far it bends over
 * (from the share `from` of its height, toward `to`), `tall` how far it stretches. It never gains or loses any of itself.
 */
export function placeCaret(stage, { x = 0, y = 0, z = 0, turn = 0, lean = 0, scale = 1, bow = 0, from = 0.36, to = 0, tall = 1, on = true } = {}) {
  const { caret } = stage
  caret.mesh.visible = on
  caret.place.compose(new Vector3(x, y, z), spin.setFromAxisAngle(up, turn).multiply(tip.setFromAxisAngle(out, lean)), new Vector3(scale, scale, scale))
  caret.bend.set(bow, from, Math.sin(to), Math.cos(to))
  caret.thick.set(tall, 1 / Math.sqrt(tall))
}
