/**
 * Oubli's first run, before the Create account form: a show, not a film of the product (Tim, 2026-12-25: "make really
 * beautiful visuals that still have some communicative properties of the product but mainly we want to give the new user
 * a show and excite them to use Oubli. And it should end with Welcome to Oubli.").
 *
 * 1. The orange caret writes "You carry everything." and a storm of the things a life holds swirls in around it.
 * 2. "Let Oubli hold it.": the storm settles into slow rings round the caret, like the face of a clock.
 * 3. Four beats, each a word the caret writes and one of Oubli's real pages: it calls, it plans, it makes, it remembers.
 *    Each page draws its share of the rings into itself.
 * 4. "Nothing moves without you.": one card asks first, and waits for your tap (or a short wait). Approve sends a ripple
 *    through everything.
 * 5. It all falls into the caret, bursts out as OUBLI with the caret for its I, lifts away, and the caret writes
 *    "Welcome to Oubli." Then it sweeps across and leaves the Create account form behind it.
 *
 * Nothing here calls a model or a server. Skip and Escape are always there; Paper, Obsidian and Glass carry into the app.
 */
import { useEffect, useRef, useState } from 'react'
import {
  BoxGeometry, CanvasTexture, Color, InstancedBufferAttribute, InstancedBufferGeometry, LinearMipmapLinearFilter, Mesh,
  MeshBasicMaterial, PerspectiveCamera, Plane, PlaneGeometry, Raycaster, Scene, ShaderMaterial, SRGBColorSpace, Texture,
  TextureLoader, Vector2, Vector3, WebGLRenderer,
} from 'three'
import callsUrl from './img/maya2.webp?url'
import plansUrl from './img/moved.webp?url'
import makesUrl from './img/build2.webp?url'
import remembersUrl from './img/library.webp?url'
import './first-run.css'

export type Finish = 'paper' | 'obsidian' | 'glass'

const RAD = Math.PI / 180
const FOV = 28
const DIST = 40
const BLINK = 1.06
const CARET_RATIO = 0.08646
const ORANGE = new Color('#f05206')
const INK: Record<Finish, Color> = { paper: new Color('#111114'), obsidian: new Color('#f5f3ef'), glass: new Color('#111114') }

// ---- What a life holds -----------------------------------------------------------------------------------------------

/** The storm's words, each with the beat that takes it: 0 calls, 1 plans, 2 makes, 3 remembers, -1 none. Mono ones are set in Fragment Mono. */
const WORDS: readonly (readonly [string, number, boolean?])[] = [
  ['Call Mom back', 0], ['Reply to Maya', 0], ['Nine missed calls', 0], ['Text the babysitter', 0], ['Call the plumber', 0],
  ['Voicemail 0:42', 0, true], ['RSVP Saturday', 0], ['Where’s the remote?', 0], ['Ask Dad to stand up', 0], ['Book the dentist', 0],
  ['Thank-you note', 0], ['Call the bank', 0], ['Pitch at 4:00', 1], ['Ellie’s recital, 4:00', 1], ['Carpool, Thursday', 1],
  ['Flights to Buffalo', 1], ['Pizza at 6:10', 1], ['Car inspection', 1], ['Soccer practice', 1], ['Board meeting', 1],
  ['Haircut, Friday', 1], ['Vet at 9:30', 1], ['Thu 17', 1, true], ['3:04 PM', 1, true], ['5:00 PM', 1, true], ['Parent night', 1],
  ['Pitch deck, draft nine', 2], ['Slides 4 to 9', 2], ['Theo’s history test', 2], ['Crimean War quiz', 2], ['A song for Ellie', 2],
  ['Expense report', 2], ['Tax receipts', 2], ['Update the résumé', 2], ['Grocery list', 2], ['Birthday card for Sam', 2],
  ['Order printer ink', 2], ['One-pager', 2], ['Passport renewal', 3], ['Insurance renewal', 3], ['The garage code', 3],
  ['Wi-Fi password', 3], ['Recital video', 3], ['Photos from June', 3], ['Sam’s ring size', 3], ['Lunch money', 3],
  ['Return the shoes', 3], ['Water the plants', 3], ['Library books due', 3], ['Tie: blue or grey?', 3], ['Row three', 3],
  ['Gift ideas', 3], ['47 tabs', -1, true], ['Inbox 1,204', -1, true], ['Unread 38', -1, true], ['12 notifications', -1, true],
  ['Don’t forget', -1], ['Later', -1], ['Tomorrow', -1], ['Today', -1], ['Snoozed', -1, true], ['Remind me', -1],
]
/** The ones in orange: the afternoon Oubli is about to sort out. */
const HOT = new Set(['Pitch at 4:00', 'Ellie’s recital, 4:00', 'Row three', '5:00 PM', 'Where’s the remote?'])

const COUNT = 1500

// ---- The script --------------------------------------------------------------------------------------------------------

const BEATS = [
  { word: 'It calls.', line: 'Say it once. Oubli makes the call and tells you what they said.', url: callsUrl },
  { word: 'It plans.', line: 'Your calendar moves when your day does.', url: plansUrl },
  { word: 'It makes.', line: 'Games, songs, decks and apps, from one sentence.', url: makesUrl },
  { word: 'It remembers.', line: 'Everything you’d hate to lose, kept for you.', url: remembersUrl },
] as const
const BEAT0 = 11.8
const BEAT = 4.2
const ASK = BEAT0 + BEATS.length * BEAT + 0.2
const HOLD = ASK + 1.6
/** After Approve, our clock runs on from HOLD. */
const A = {
  ripple: HOLD, out: HOLD + 0.6, pull: HOLD + 1.2, burst: HOLD + 2.6, ash: HOLD + 6.4,
  welcome: HOLD + 8.0, sweep: HOLD + 12.1, end: HOLD + 13.9,
}
/** The lines the caret writes: when it writes them, how fast, and when they go. */
interface Line { id: string; text: string; from: number; rate: number; out: number }
const LINES: readonly Line[] = [
  { id: 'carry', text: 'You carry everything.', from: 1.0, rate: 15, out: 5.6 },
  ...BEATS.map((b, i) => ({ id: `beat${i}`, text: b.word, from: BEAT0 + i * BEAT + 0.35, rate: 13, out: BEAT0 + i * BEAT + 3.55 })),
  { id: 'ask', text: 'Nothing moves without you.', from: ASK + 0.1, rate: 22, out: A.out },
  { id: 'welcome', text: 'Welcome to Oubli.', from: A.welcome, rate: 12, out: A.end + 60 },
]
const typed = (l: Line, t: number) => clamp(Math.floor((t - l.from) * l.rate), 0, l.text.length)
const WELCOME = LINES[LINES.length - 1] ?? { id: 'welcome', text: '', from: A.welcome, rate: 12, out: A.end + 60 }

// ---- Small maths -------------------------------------------------------------------------------------------------------

const clamp = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x))
const ramp = (t: number, a: number, b: number) => clamp((t - a) / (b - a), 0, 1)
const smooth = (x: number) => x * x * (3 - 2 * x)
const inOut = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2)
const out3 = (x: number) => 1 - (1 - x) ** 3
const mix = (a: number, b: number, e: number) => a + (b - a) * e
/** A seeded random, so every run of the show is the same show. */
function seeded(seed: number) { let s = seed >>> 0; return () => { s = (s + 0x6d2b79f5) >>> 0; let x = Math.imul(s ^ (s >>> 15), 1 | s); x ^= x + Math.imul(x ^ (x >>> 7), 61 | x); return ((x ^ (x >>> 14)) >>> 0) / 4294967296 } }

// ---- The words, drawn once into one texture ----------------------------------------------------------------------------

interface Atlas { texture: CanvasTexture; rects: { u: number; v: number; w: number; h: number; aspect: number }[] }
function drawAtlas(): Atlas {
  const size = 2048, rowH = 76, pad = 18, canvas = document.createElement('canvas')
  canvas.width = canvas.height = size
  const g = canvas.getContext('2d')
  const rects: Atlas['rects'] = []
  if (g) {
    g.fillStyle = '#fff'
    g.textBaseline = 'middle'
    let x = pad, y = pad
    for (const [text, , mono] of WORDS) {
      g.font = mono ? '400 40px "Fragment Mono", ui-monospace, monospace' : '500 50px "Switzer", system-ui, sans-serif'
      const label = mono ? text.toUpperCase() : text
      const w = Math.ceil(g.measureText(label).width) + 8
      if (x + w + pad > size) { x = pad; y += rowH + pad }
      g.fillText(label, x + 4, y + rowH / 2 + 2)
      rects.push({ u: x / size, v: 1 - (y + rowH) / size, w: w / size, h: rowH / size, aspect: w / rowH })
      x += w + pad
    }
  }
  const texture = new CanvasTexture(canvas)
  texture.minFilter = LinearMipmapLinearFilter
  texture.anisotropy = 4
  return { texture, rects }
}

/** OUBL in Clash Display, as points on a grid: where the words land when they spell the name. Its I is the caret. */
function letters(target: number) {
  const canvas = document.createElement('canvas'), W = 1800, H = 520
  canvas.width = W; canvas.height = H
  const g = canvas.getContext('2d')
  const none: Vector2[] = []
  if (!g) return { points: none, width: 1, height: 1 }
  g.font = '600 440px "Clash Display", sans-serif'
  g.letterSpacing = '30px'
  g.textBaseline = 'alphabetic'
  const width = g.measureText('OUBL').width
  g.fillStyle = '#000'
  g.fillText('OUBL', 20, 450)
  const data = g.getImageData(0, 0, W, H).data
  let filled = 0
  for (let i = 3; i < data.length; i += 16) if ((data[i] ?? 0) > 128) filled++
  const step = Math.max(3, Math.round(Math.sqrt((filled * 4) / target)))
  const points: Vector2[] = []
  for (let y = 0; y < H; y += step) for (let x = 0; x < W; x += step) if ((data[(y * W + x) * 4 + 3] ?? 0) > 128) points.push(new Vector2(x - 20, 450 - y))
  // Cap height of Clash Display is about 0.7 of its size.
  return { points, width, height: 440 * 0.7 }
}

// ---- The words' shader -------------------------------------------------------------------------------------------------

const VERT = /* glsl */ `
attribute vec4 aRect;      // where its word is in the texture
attribute vec2 aSize;      // its width and height
attribute vec4 aSeed;      // four randoms
attribute vec4 aRing;      // radius, angle, turn speed, 1 if it sits on a ring (else it drifts far behind)
attribute vec4 aLetter;    // where it lands in OUBL, and 1 if it does
attribute vec2 aKind;      // the beat that takes it (or -1), and 1 if it is orange
uniform float uTime, uStorm, uOrder, uDim, uPull, uBurst, uAsh, uRipple, uFar;
uniform float uTake[4];
uniform vec3 uPane[4];
uniform vec3 uCaret;
varying vec2 vUv;
varying float vAlpha, vHot;

vec2 turn(vec2 p, float a) { float c = cos(a), s = sin(a); return vec2(c * p.x - s * p.y, s * p.x + c * p.y); }
float stagger(float e, float s, float spread) { return smoothstep(0.0, 1.0, clamp((e * (1.0 + spread) - s * spread), 0.0, 1.0)); }

void main() {
  vUv = aRect.xy + uv * aRect.zw;
  float hot = aKind.y;
  // The storm: a wide, slow vortex round the caret, deep in front and behind.
  float r = mix(2.2, 17.0, pow(aSeed.x, 0.8));
  float ang = aSeed.z * 6.2832 + uTime * (0.55 / (0.9 + r * 0.22)) * (aSeed.w > 0.15 ? 1.0 : -0.6);
  vec3 storm = vec3(cos(ang) * r * 1.35, sin(ang) * r * 0.78, mix(-30.0, 14.0, aSeed.y));
  float come = stagger(uStorm, aSeed.w, 1.4);
  vec3 from = vec3(storm.xy * 2.6, -95.0 + aSeed.x * 20.0);
  vec3 p = mix(from, storm, come);
  float roll = (aSeed.y - 0.5) * 0.5 + sin(uTime * 0.3 + aSeed.x * 9.0) * 0.08;
  float size = 1.0;

  // Order: the ring words take their places; the rest drift far behind, small and quiet.
  float a = aRing.y + uTime * aRing.z;
  vec3 ring = vec3(cos(a) * aRing.x, sin(a) * aRing.x, -uDim * 9.0);
  vec3 far = vec3(storm.xy * 1.6, -40.0 - aSeed.y * 40.0 - uDim * 10.0);
  float o = stagger(uOrder, fract(aSeed.w * 7.31), 1.2);
  p = mix(p, aRing.w > 0.5 ? ring : far, o);
  roll = mix(roll, aRing.w > 0.5 ? a - 1.5708 : roll * 0.4, o);
  size = mix(size, aRing.w > 0.5 ? 0.62 : 0.8, o);
  float alpha = come * mix(1.0, aRing.w > 0.5 ? mix(1.0, 0.42, uDim) : 0.35, o);

  // A beat's page draws its words into itself.
  for (int i = 0; i < 4; i++) {
    if (abs(aKind.x - float(i)) < 0.5 && aRing.w > 0.5) {
      float k = stagger(uTake[i], fract(aSeed.x * 13.7), 2.2);
      vec3 into = uPane[i] + vec3((aSeed.z - 0.5) * 3.0, (aSeed.y - 0.5) * 2.0, 0.0);
      p = mix(p, into, smoothstep(0.0, 1.0, k));
      size *= 1.0 - 0.6 * k;
      alpha *= 1.0 - smoothstep(0.6, 1.0, k);
    }
  }

  // Approve: a ripple runs out from the card.
  float d = length(p.xy);
  float wave = exp(-pow((d - uRipple * 15.0) * 0.9, 2.0)) * (1.0 - uRipple);
  p.z += wave * 3.0;
  hot = max(hot, wave);

  // Everything falls into the caret ...
  float fall = stagger(uPull, aSeed.x, 0.9);
  vec2 spun = turn(p.xy - uCaret.xy, fall * 2.4) * (1.0 - fall);
  p = mix(p, vec3(uCaret.xy + spun, uCaret.z), fall);
  size *= 1.0 - 0.85 * fall;
  // ... and bursts out as the name, or is gone.
  float burst = stagger(uBurst, aSeed.y, 0.7);
  p = mix(p, aLetter.xyz, burst * aLetter.w);
  roll = mix(roll, (aSeed.z - 0.5) * 0.2, burst);
  size = mix(size, 0.3 + aSeed.x * 0.12, burst * aLetter.w);
  alpha *= mix(1.0, aLetter.w, step(0.001, uPull) * smoothstep(0.85, 1.0, fall));
  alpha = mix(alpha, 1.0, burst * aLetter.w);
  // The name lifts away like paper on a draught.
  float ash = stagger(uAsh, fract(p.x * 0.05 + 0.5 + aSeed.w * 0.3), 1.6);
  p += vec3(sin(aSeed.z * 20.0) * 2.0, 6.0 + aSeed.y * 9.0, 8.0 * aSeed.x) * ash;
  roll += (aSeed.w - 0.5) * 3.0 * ash;
  alpha *= 1.0 - ash;

  // Far is soft, near is gone before it fills the lens.
  alpha *= smoothstep(-110.0, -40.0, p.z) * (1.0 - smoothstep(uFar - 16.0, uFar - 6.0, p.z));
  vAlpha = alpha;
  vHot = hot;
  vec2 corner = turn(position.xy * aSize * size, roll);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(p + vec3(corner, 0.0), 1.0);
}`
const FRAG = /* glsl */ `
uniform sampler2D uMap;
uniform vec3 uInk, uOrange;
varying vec2 vUv;
varying float vAlpha, vHot;
void main() {
  float a = texture2D(uMap, vUv).a * vAlpha;
  if (a < 0.01) discard;
  gl_FragColor = vec4(mix(uInk, uOrange, clamp(vHot, 0.0, 1.0)), a);
  #include <colorspace_fragment>
}`

/** A real page of Oubli's on rounded glass. */
const PANE_FRAG = /* glsl */ `
uniform sampler2D uMap;
uniform float uOpacity, uAspect;
varying vec2 vUv;
void main() {
  vec2 q = abs(vUv - 0.5) * vec2(uAspect, 1.0) - vec2(uAspect * 0.5 - 0.035, 0.5 - 0.035);
  float edge = length(max(q, 0.0)) - 0.035;
  float a = (1.0 - smoothstep(-0.002, 0.002, edge)) * uOpacity;
  if (a < 0.01) discard;
  gl_FragColor = vec4(texture2D(uMap, vUv).rgb, a);
  #include <colorspace_fragment>
}`
const PANE_VERT = /* glsl */ `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`
/** The soft shadow under a pane. */
const SHADE_FRAG = /* glsl */ `
uniform float uOpacity, uAspect;
varying vec2 vUv;
void main() {
  vec2 q = abs(vUv - 0.5) * vec2(uAspect, 1.0) - vec2(uAspect * 0.5 - 0.18, 0.5 - 0.18);
  float d = length(max(q, 0.0)) - 0.06;
  gl_FragColor = vec4(0.0, 0.0, 0.0, (1.0 - smoothstep(-0.05, 0.12, d)) * 0.26 * uOpacity);
}`

// ---- The show ----------------------------------------------------------------------------------------------------------

function Typed({ id }: { id: string }) {
  return <>{[...(LINES.find((l) => l.id === id)?.text ?? '')].map((c, i) => <b key={i}>{c}</b>)}</>
}

export function FirstRunOpening({ finish, onFinish, onDone }: { finish: Finish; onFinish: (finish: Finish) => void; onDone: () => void }) {
  const root = useRef<HTMLDivElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const [ready, setReady] = useState(false)
  const done = useRef(onDone)
  done.current = onDone
  const look = useRef(finish)
  look.current = finish
  const approve = useRef<() => void>(() => undefined)

  useEffect(() => {
    const el = root.current, cv = canvas.current
    if (!el || !cv) return
    let live = true, frame = 0
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches
    const renderer = new WebGLRenderer({ canvas: cv, antialias: true, alpha: true })
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
    renderer.setClearColor(0x000000, 0)
    const scene = new Scene()
    const camera = new PerspectiveCamera(FOV, 1, 0.1, 400)
    const caster = new Raycaster(), floor = new Plane(new Vector3(0, 0, 1), 0), hit = new Vector3(), ndc = new Vector2()
    let W = 1, H = 1

    const lines = new Map(LINES.map((l) => {
      const node = el.querySelector<HTMLElement>(`[data-line="${l.id}"]`)
      const state: { node: HTMLElement | null; letters: HTMLElement[]; shown: number } = { node, letters: node ? [...node.querySelectorAll<HTMLElement>('b')] : [], shown: -1 }
      return [l, state] as const
    }))
    const beats = [...el.querySelectorAll<HTMLElement>('.fr-beat')]
    const hold = el.querySelector<HTMLElement>('.fr-hold')
    const card = el.querySelector<HTMLElement>('.fr-card')
    const ask = el.querySelector<HTMLElement>('.fr-ask')
    const burstRing = el.querySelector<HTMLElement>('.fr-burst')

    // The caret: the show's one solid thing.
    const caret = new Mesh(new BoxGeometry(CARET_RATIO, 1, 0.12), new MeshBasicMaterial({ color: ORANGE }))
    caret.renderOrder = 3
    scene.add(caret)
    const at = { x: 0, y: 0, h: 1.4 }

    // The words.
    const atlas = drawAtlas()
    const geo = new InstancedBufferGeometry()
    const quad = new PlaneGeometry(1, 1)
    geo.index = quad.index
    geo.setAttribute('position', quad.getAttribute('position'))
    geo.setAttribute('uv', quad.getAttribute('uv'))
    geo.instanceCount = COUNT
    const rand = seeded(1712)
    const rect = new Float32Array(COUNT * 4), sz = new Float32Array(COUNT * 2), seed = new Float32Array(COUNT * 4), ring = new Float32Array(COUNT * 4), letter = new Float32Array(COUNT * 4), kind = new Float32Array(COUNT * 2)
    // Rings: each holds as many words as fit round it.
    const RINGS = [2.9, 3.9, 4.9, 5.9, 6.9, 7.9, 8.9, 9.9, 11.1]
    const slots: [number, number, number][] = []
    RINGS.forEach((r, k) => { const n = Math.floor((2 * Math.PI * r) / 1.75), off = rand() * 6.28, speed = (0.03 + 0.012 * (RINGS.length - k)) * (k % 2 ? -1 : 1); for (let j = 0; j < n; j++) slots.push([r, off + (j / n) * 2 * Math.PI, speed]) })
    const picks = Array.from({ length: COUNT }, () => ({ w: Math.floor(rand() * WORDS.length), h: 0.22 + rand() ** 4 * 0.75 }))
    /** Each word's place in the texture and its size, from the texture as drawn. */
    const fill = (rects: Atlas['rects']) => {
      picks.forEach(({ w, h }, i) => { const r = rects[w]; if (r) { rect.set([r.u, r.v, r.w, r.h], i * 4); sz.set([h * r.aspect, h], i * 2) } })
      geo.getAttribute('aRect').needsUpdate = true
      geo.getAttribute('aSize').needsUpdate = true
    }
    for (let i = 0; i < COUNT; i++) {
      const word = WORDS[picks[i]?.w ?? 0]
      if (!word) continue
      seed.set([rand(), rand(), rand(), rand()], i * 4)
      const slot = i < slots.length ? slots[i] : undefined
      ring.set(slot ? [slot[0], slot[1], slot[2], 1] : [0, 0, 0, 0], i * 4)
      kind.set([slot && rand() < 0.75 ? word[1] : -1, HOT.has(word[0]) ? 1 : 0], i * 2)
    }
    const attach = (name: string, data: Float32Array, n: number) => geo.setAttribute(name, new InstancedBufferAttribute(data, n))
    attach('aRect', rect, 4); attach('aSize', sz, 2); attach('aSeed', seed, 4); attach('aRing', ring, 4); attach('aLetter', letter, 4); attach('aKind', kind, 2)
    fill(atlas.rects)
    const wordsMap: Texture = atlas.texture
    const u = {
      uMap: { value: wordsMap }, uInk: { value: INK[look.current].clone() }, uOrange: { value: ORANGE },
      uTime: { value: 0 }, uStorm: { value: 0 }, uOrder: { value: 0 }, uDim: { value: 0 }, uPull: { value: 0 }, uBurst: { value: 0 }, uAsh: { value: 0 },
      uRipple: { value: 0 }, uFar: { value: DIST }, uTake: { value: [0, 0, 0, 0] }, uPane: { value: [new Vector3(), new Vector3(), new Vector3(), new Vector3()] }, uCaret: { value: new Vector3() },
    }
    const words = new Mesh(geo, new ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: u, transparent: true, depthWrite: false }))
    words.frustumCulled = false
    scene.add(words)

    // Where the name lands: OUBL, then a gap, then the caret as its I.
    let name = { left: 0, right: 0, cap: 2 }
    const spell = () => {
      const { points, width, height } = letters(1300)
      const span = 25, scale = span / (width + height * 0.5), left = -(span + 0.9) / 2
      name = { left, right: left + width * scale, cap: height * scale }
      const order = points.map((_, i) => [i, rand()] as const).sort((a, b) => a[1] - b[1])
      let j = 0
      for (let i = 0; i < COUNT && j < order.length; i++) {
        if ((kind[i * 2] ?? -1) >= 0) continue
        const p = points[order[j++]?.[0] ?? 0]
        if (p) letter.set([left + p.x * scale, p.y * scale - name.cap / 2, (rand() - 0.5) * 0.6, 1], i * 4)
      }
      geo.getAttribute('aLetter').needsUpdate = true
    }

    // The pages.
    const loader = new TextureLoader()
    const panes = BEATS.map((b) => {
      const map = loader.load(b.url)
      map.colorSpace = SRGBColorSpace
      map.anisotropy = 8
      const pageMap: Texture = map
      const aspect = 1.6, w = 13.2
      const shade = new Mesh(new PlaneGeometry(w * 1.25, (w / aspect) * 1.4), new ShaderMaterial({ vertexShader: PANE_VERT, fragmentShader: SHADE_FRAG, uniforms: { uOpacity: { value: 0 }, uAspect: { value: aspect } }, transparent: true, depthWrite: false }))
      const pane = new Mesh(new PlaneGeometry(w, w / aspect), new ShaderMaterial({ vertexShader: PANE_VERT, fragmentShader: PANE_FRAG, uniforms: { uMap: { value: pageMap }, uOpacity: { value: 0 }, uAspect: { value: aspect } }, transparent: true }))
      shade.renderOrder = 1; pane.renderOrder = 2
      scene.add(shade, pane)
      return { pane, shade }
    })

    const size = () => {
      W = el.clientWidth || innerWidth; H = el.clientHeight || innerHeight
      renderer.setSize(W, H, false)
      camera.aspect = W / H
      camera.updateProjectionMatrix()
    }
    size()
    addEventListener('resize', size)

    /** The point on the caret's plane under a point of the page. */
    const ground = (x: number, y: number) => {
      ndc.set((x / W) * 2 - 1, -(y / H) * 2 + 1)
      caster.setFromCamera(ndc, camera)
      return caster.ray.intersectPlane(floor, hit) ? hit.clone() : new Vector3()
    }
    const unitPx = () => ground(W / 2, H / 2 + 100).distanceTo(ground(W / 2, H / 2)) / 100
    const onPage = (x: number, y: number, z = 0) => { const v = new Vector3(x, y, z).project(camera); return { x: ((v.x + 1) / 2) * W, y: ((1 - v.y) / 2) * H } }

    let t = calm ? A.welcome - 0.4 : 0, waited = 0, approved = calm, last = performance.now(), finished = false
    approve.current = () => { approved = true }

    const tick = (now: number) => {
      if (!live) return
      const dt = Math.min(0.1, (now - last) / 1000)
      last = now
      t += dt
      if (!approved && t >= HOLD) { t = HOLD; waited += dt; if (waited > 3.4) approved = true }

      // The camera: a slow push in, a breath of drift, never more than a few degrees off square.
      const push = mix(DIST + 8, DIST, smooth(ramp(t, 0, 10)))
      camera.position.set(Math.sin(t * 0.11) * 0.8, 1.2 + Math.sin(t * 0.07) * 0.5, push)
      camera.lookAt(0, 0, 0)
      camera.updateMatrixWorld()
      u.uFar.value = camera.position.z

      // The lines: letters as the caret reaches them, the line's whole fade when it is done.
      let writer: Line | undefined
      for (const [l, s] of lines) {
        const n = typed(l, t)
        if (!s.node) continue
        if (n !== s.shown) { s.letters.forEach((b, i) => { b.style.opacity = i < n ? '1' : '0' }); s.shown = n }
        const fade = 1 - ramp(t, l.out, l.out + 0.6)
        s.node.style.opacity = String(t >= l.from - 0.4 ? fade : 0)
        s.node.style.filter = fade < 1 ? `blur(${((1 - fade) * 14).toFixed(1)}px)` : ''
        if (t >= l.from - 0.6 && t < l.out) writer = l
      }
      const beat = Math.floor((t - BEAT0) / BEAT), into = t - BEAT0 - beat * BEAT
      beats.forEach((b, i) => { b.style.opacity = i === beat ? String(ramp(into, 1.0, 1.6) * (1 - ramp(into, 3.5, 4.1))) : '0' })
      if (hold) { const e = ramp(t, 8.3, 9.3) * (1 - ramp(t, 11.0, 11.6)); hold.style.opacity = String(e); hold.style.transform = `translate(-50%, ${((1 - e) * 18).toFixed(1)}px)`; hold.style.filter = e < 1 ? `blur(${((1 - e) * 10).toFixed(1)}px)` : '' }
      if (ask && card) {
        const e = out3(ramp(t, ASK + 0.6, ASK + 1.5)) * (1 - ramp(t, A.out, A.out + 0.5))
        ask.style.opacity = String(t >= ASK ? 1 - ramp(t, A.out, A.out + 0.5) : 0)
        card.style.opacity = String(e)
        card.style.transform = `translateY(${((1 - e) * 40).toFixed(1)}px) scale(${(0.94 + 0.06 * e).toFixed(4)})`
        card.dataset['approved'] = String(approved && t > HOLD - 0.01)
        ask.style.pointerEvents = t >= ASK + 0.6 && !approved ? 'auto' : 'none'
      }

      // The words.
      u.uTime.value = t
      u.uStorm.value = ramp(t, 2.3, 7.2)
      u.uOrder.value = inOut(ramp(t, 6.8, 10.6))
      u.uDim.value = smooth(ramp(t, BEAT0 - 0.6, BEAT0 + 0.6)) * (1 - smooth(ramp(t, A.out, A.pull)))
      u.uRipple.value = ramp(t, A.ripple, A.ripple + 2.6)
      u.uPull.value = ramp(t, A.pull, A.burst)
      u.uBurst.value = out3(ramp(t, A.burst, A.burst + 1.6))
      u.uAsh.value = ramp(t, A.ash, A.ash + 2.2)

      // The pages: in from the depths, square on while they are read, then back into them.
      panes.forEach(({ pane, shade }, i) => {
        const s = t - BEAT0 - i * BEAT, inE = out3(ramp(s, 0.3, 1.5)), outE = inOut(ramp(s, 3.5, 4.4))
        const x = 6.2 + (1 - inE) * 5 + outE * 3, y = -0.2 + (1 - inE) * -1.5 + outE * 0.8, z = -36 * (1 - inE) - outE * 14
        pane.position.set(x, y, z)
        pane.rotation.set((1 - inE) * 6 * RAD, -(1 - inE) * 8 * RAD - outE * 7 * RAD, 0)
        shade.position.set(x + 0.2, y - 0.6, z - 0.4)
        shade.rotation.copy(pane.rotation)
        const o = s < 0 || s > 4.4 ? 0 : inE * (1 - ramp(s, 3.9, 4.4))
        const pu = pane.material.uniforms['uOpacity'], su = shade.material.uniforms['uOpacity']
        if (pu) pu.value = o
        if (su) su.value = o * (look.current === 'obsidian' ? 0.5 : 1)
        pane.visible = shade.visible = o > 0
        u.uPane.value[i]?.copy(pane.position)
        u.uTake.value[i] = ramp(s, 0.9, 3.0)
      })

      // The caret: it writes whatever is being written, holds the middle otherwise, and becomes the I of the name.
      const px = unitPx()
      let goal = { x: 0, y: 0, h: 1.6 }, snap = 5
      const capPx = (node: HTMLElement) => parseFloat(getComputedStyle(node).fontSize) * 0.98
      const written = writer && t < A.ash ? lines.get(writer) : undefined
      if (writer && written?.node) {
        const s = written, n = typed(writer, t), node = written.node
        const b = s.letters[Math.max(0, n - 1)], r = b?.getBoundingClientRect(), box = node?.getBoundingClientRect()
        if (r && box && node) {
          const edge = n > 0 ? r.right + capPx(node) * 0.06 : r.left - capPx(node) * 0.04
          const p = ground(edge, r.top + r.height * 0.52)
          goal = { x: p.x + (CARET_RATIO * capPx(node) * px) / 2, y: p.y, h: capPx(node) * px }
          snap = t >= writer.from ? 22 : 6
        }
      } else if (t >= A.burst && t < A.welcome - 0.6) {
        goal = { x: name.right + name.cap * 0.32, y: 0, h: name.cap }
        snap = t < A.ash ? 7 : 4
      } else if (t >= A.pull && t < A.burst) {
        goal = { x: 0, y: 0, h: mix(1.6, 3.4, smooth(ramp(t, A.pull, A.burst))) }
        snap = 6
      }
      if (t >= A.welcome - 0.6) { const s = lines.get(WELCOME), node = s?.node, n = typed(WELCOME, t), r = s?.letters[Math.max(0, n - 1)]?.getBoundingClientRect(); if (s && node && r) { const p = ground(n > 0 ? r.right + capPx(node) * 0.06 : s.letters[0]?.getBoundingClientRect().left ?? W / 2, r.top + r.height * 0.52); goal = { x: p.x + (CARET_RATIO * capPx(node) * px) / 2, y: p.y, h: capPx(node) * px }; snap = t >= A.welcome ? 22 : 5 } }
      const k = 1 - Math.exp(-dt * snap)
      at.x += (goal.x - at.x) * k; at.y += (goal.y - at.y) * k; at.h += (goal.h - at.h) * k
      const flash = Math.exp(-((t - A.burst) ** 2) * 30)
      let { x, y, h } = at
      const sweep = ramp(t, A.sweep, A.end)
      if (sweep > 0) {
        // The sweep: tall as the page, off the right, then across to the left.
        const tall = ground(W / 2, -20).y - ground(W / 2, H + 20).y, right = ground(W + 40, H / 2).x, leftEdge = ground(-80, H / 2).x
        const up = smooth(ramp(sweep, 0, 0.35))
        h = mix(at.h, tall * 1.05, up); y = mix(at.y, (ground(W / 2, -20).y + ground(W / 2, H + 20).y) / 2, up)
        x = sweep < 0.35 ? mix(at.x, right, up) : mix(right, leftEdge, inOut(ramp(sweep, 0.35, 1)))
      }
      caret.position.set(x, y, 0)
      caret.scale.set(h * (1 + flash * 0.6), h * (1 + flash * 0.25), h)
      u.uCaret.value.set(x, y, 0)
      const writing = writer !== undefined && t >= writer.from && typed(writer, t) < writer.text.length
      const moving = Math.abs(goal.x - at.x) + Math.abs(goal.h - at.h) > 0.05 * Math.max(1, at.h) || sweep > 0 || (t >= A.pull && t < A.welcome)
      caret.visible = writing || moving || (t % BLINK) < BLINK / 2

      // The name bursts out of the caret with a ring of orange.
      if (burstRing) {
        const e = ramp(t, A.burst - 0.05, A.burst + 1.4), c = onPage(0, 0)
        burstRing.style.opacity = e > 0 && e < 1 ? String((1 - e) ** 1.5) : '0'
        burstRing.style.transform = `translate(${c.x.toFixed(1)}px, ${c.y.toFixed(1)}px) translate(-50%, -50%) scale(${(0.05 + out3(e) * 2.6).toFixed(3)})`
      }

      // The sweep leaves the form behind it.
      if (sweep > 0.35) { const edge = onPage(x + (CARET_RATIO * h) / 2, y).x; el.style.clipPath = `inset(0 ${Math.max(0, W - edge).toFixed(1)}px 0 0)` } else el.style.clipPath = ''
      if (t >= A.end && !finished) { finished = true; done.current() }

      u.uInk.value.copy(INK[look.current])
      renderer.render(scene, camera)
      frame = requestAnimationFrame(tick)
    }

    // Start once the type has loaded, so the words are drawn in Oubli's own faces.
    void Promise.all(['500 50px Switzer', '400 40px "Fragment Mono"', '600 440px "Clash Display"'].map((f) => document.fonts.load(f))).catch(() => []).then(() => {
      if (!live) return
      const fresh = drawAtlas()
      atlas.texture.image = fresh.texture.image
      atlas.texture.needsUpdate = true
      fill(fresh.rects)
      spell()
      setReady(true)
      last = performance.now()
      frame = requestAnimationFrame(tick)
    })

    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { e.preventDefault(); done.current() }
      else if ((e.key === 'Enter' || e.key === ' ') && t >= ASK + 0.6 && !approved) { e.preventDefault(); approved = true }
    }
    addEventListener('keydown', onKey)
    return () => {
      live = false
      cancelAnimationFrame(frame)
      removeEventListener('resize', size)
      removeEventListener('keydown', onKey)
      renderer.dispose()
      atlas.texture.dispose()
      geo.dispose()
      panes.forEach(({ pane, shade }) => { pane.geometry.dispose(); shade.geometry.dispose() })
    }
  }, [])

  return (
    <div ref={root} className="oubli-first-run" data-finish={finish} data-ready={ready} role="dialog" aria-label="Welcome to Oubli">
      <canvas ref={canvas} className="fr-stage" aria-hidden="true" />
      <div className="fr-wait" aria-hidden="true" />
      <h1 className="fr-line fr-carry" data-line="carry"><Typed id="carry" /></h1>
      <p className="fr-hold">Let Oubli hold it.</p>
      {BEATS.map((b, i) => (
        <div key={b.word} className="fr-beat">
          <h2 className="fr-line" data-line={`beat${i}`}><Typed id={`beat${i}`} /></h2>
          <p>{b.line}</p>
        </div>
      ))}
      <div className="fr-ask">
        <h2 className="fr-line" data-line="ask"><Typed id="ask" /></h2>
        <div className="fr-card" data-approved="false">
          <small>Oubli <i>asks first</i></small>
          <strong>Move the pitch to 5:00 PM?</strong>
          <span>Maya says five works. Ellie’s recital stays at four.</span>
          <button type="button" className="fr-approve" onClick={() => approve.current()}><em>Approve</em><em>Approved</em></button>
        </div>
      </div>
      <i className="fr-burst" aria-hidden="true" />
      <h1 className="fr-line fr-welcome" data-line="welcome"><Typed id="welcome" /></h1>
      <button type="button" className="fr-skip" onClick={onDone}>Skip to account setup <span aria-hidden="true">→</span></button>
      <div className="fr-finish" role="radiogroup" aria-label="Finish">
        {(['paper', 'obsidian', 'glass'] as const).map((f, i) => (
          <span key={f}>{i > 0 && <i aria-hidden="true">·</i>}<button type="button" role="radio" aria-checked={finish === f} onClick={() => onFinish(f)}>{f[0]?.toUpperCase()}{f.slice(1)}</button></span>
        ))}
      </div>
    </div>
  )
}
