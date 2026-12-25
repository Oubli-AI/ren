/*
 * The forty-seven notes, as paper. A sheet is thin: it curves round the caret while it stands, opens outward like a petal
 * when it is let go, and narrows to a strip where the caret takes it in. In the flood they are flat, one on top of another.
 */
import { BufferAttribute, CustomBlending, AddEquation, DoubleSide, GLSL3, InstancedBufferGeometry, Mesh, OneFactor, Quaternion, RawShaderMaterial, Vector3, Vector4 } from '../vendor/three.js'
import { COMMON, LIT, instanced } from './light.js'
import { NOTES } from './notes.js'

const STEPS = 8, MOUTH = 0.26, ONE_MINUS_ALPHA = 205 // three's OneMinusSrcAlphaFactor

/** Where the edge of a sheet `h` tall is once it has turned through `bend` on its way up, and `tip` more toward its end: along itself, and out from its written side. */
export function run(h, bend, tip, share = 1) {
  let along = 0, out = 0
  const step = (h * share) / STEPS
  for (let k = 0; k < STEPS; k++) { const u = ((k + 0.5) / STEPS) * share, a = bend * u + tip * u * u * u; along += Math.cos(a) * step; out += Math.sin(a) * step }
  return [along, out]
}

/** What is on a note, whichever way it is lit. `p` is the spot on it from its lower left corner, in the room's own units. */
const FACE = /* glsl */ `
uniform sampler2D uSheet;
flat in vec4 vNote, vCell; // what kind, how wide, how tall; where it is on the picture
flat in vec2 vBlur;
const vec3 LINE = vec3(220., 216., 208.) / 255., INK = vec3(17., 17., 20.) / 255., QUIET = vec3(118., 115., 110.) / 255.;
float soft(float d) { float w = max(fwidth(d), 1e-5); return smoothstep(w, -w, d); }
vec3 paper(vec2 p) {
  vec2 uv = p / vNote.yz, at = vCell.xy + vec2(clamp(uv.x, .004, .996), 1. - clamp(uv.y, .003, .997)) * vCell.zw; // pictures are kept top row first
  float kind = vNote.x, ink = 0.;
  vec3 tone = kind < .5 ? vec3(1.) : kind < 1.5 ? vec3(.992, .99, .984) : kind < 2.5 ? vec3(.965, .957, .94) : kind < 3.5 ? vec3(.945, .933, .905) : vec3(1.);
  vec3 c = tone;
  if (kind > .5 && kind < 1.5) {
    // Ruled, as wide as the writing, with a margin.
    float y = (vNote.z - p.y - .435) / .25, k = max(fwidth(y), 1e-5), line = y > -.4 ? smoothstep(.022 + k, .022, abs(fract(y + .5) - .5)) * min(.05 / k, 1.) : 0.;
    c = mix(c, LINE, .85 * line * (1. - vBlur.y * 2.)); c = mix(c, LINE, .9 * soft(abs(p.x - .165) - .004));
  }
  if (vBlur.x + vBlur.y > 0.) {
    float jog = grain(gl_FragCoord.xy);
    for (int i = 0; i < 14; i++) {
      vec2 q = uv + ((float(i) + jog) / 14. - .5) * vBlur * 2. / vNote.yz;
      if (q.x > 0. && q.x < 1. && q.y > 0. && q.y < 1.) ink += smoothstep(.4, .6, textureLod(uSheet, vCell.xy + vec2(q.x, 1. - q.y) * vCell.zw, 0.).r) / 14.;
    }
  } else {
    vec2 gx = dFdx(p) / vNote.yz * vCell.zw, gy = dFdy(p) / vNote.yz * vCell.zw; gx.y = -gx.y; gy.y = -gy.y;
    float w = clamp(length(vec2(length(dFdx(p)), length(dFdy(p)))) * 26., .05, .5);
    ink = smoothstep(.5 - w, .5 + w, textureGrad(uSheet, at, gx, gy).r);
  }
  c = mix(c, uv.y < .1 && kind != 2. && kind != 4. ? QUIET : INK, ink);
  // Its own edge, a hairline.
  vec2 q = min(p, vNote.yz - p);
  float k = max(fwidth(p.x) + fwidth(p.y), 1e-5) * .7;
  return mix(c, LINE, smoothstep(.0055 + k, .0055, min(q.x, q.y)) * (1. - min(1., (vBlur.x + vBlur.y) * 6.)));
}
/** A receipt is torn off along a saw. */
bool torn(vec2 p) { return vNote.x > 1.5 && vNote.x < 2.5 && min(p.y, vNote.z - p.y) < .03 * abs(fract(p.x / .0617) * 2. - 1.); }
/** Blurred, a sheet's ends thin out to nothing. */
float there(vec2 p) {
  vec2 a = vBlur.x > 0. ? vec2(p.x, vNote.y) : vec2(p.y, vNote.z); float b = max(vBlur.x, vBlur.y);
  return b > 0. ? clamp((a.y * .5 + b - abs(a.x - a.y * .5)) / (2. * b), 0., 1.) : 1.;
}
`
const LOOKUP = /* glsl */ `uniform vec4 uNote[${NOTES.length}], uCell[${NOTES.length}];`
const notes = () => ({ uNote: { value: NOTES.map(([kind, w, h]) => new Vector4(kind, w, h, 0)) }, uCell: { value: NOTES.map((n) => new Vector4(...n.slice(3))) } })

const q = new Quaternion(), c = new Vector3(), a = new Vector3(), b = new Vector3(), n = new Vector3(), foot = new Vector3()

/** Sheets that stand, fall and are taken in. */
export class Paper {
  constructor(count, uniforms, sheet, across = 16, up = 22) {
    const g = new InstancedBufferGeometry(), pos = [], idx = []
    for (let y = 0; y <= up; y++) for (let x = 0; x <= across; x++) pos.push(x / across - 0.5, y / up)
    for (let y = 0; y < up; y++) for (let x = 0; x < across; x++) { const i = y * (across + 1) + x, j = i + across + 1; idx.push(i, i + 1, j + 1, i, j + 1, j) }
    g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 2)); g.setIndex(idx)
    this.at = instanced(g, 'iAt', 4, count) // where its foot is, and how big it is
    this.turn = instanced(g, 'iTurn', 4, count)
    this.curl = instanced(g, 'iCurl', 4, count) // how round it is across, how far it bends on the way up, how much more at its end, how much it narrows
    this.look = instanced(g, 'iLook', 4, count) // which note, how much of it is in the caret, how shut in it is, its blur (below zero, sideways)
    g.instanceCount = 0
    this.geometry = g
    const vertex = /* glsl */ `
      precision highp float; precision highp int;
      in vec2 position; in vec4 iAt, iTurn, iCurl, iLook;
      uniform mat4 uView; uniform float uAside; ${LOOKUP}
      out vec2 vSpot; out vec3 vN, vP; flat out vec4 vNote, vCell, vLook; flat out vec2 vBlur;
      vec3 turn(vec4 q, vec3 v) { return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
      void main() {
        int i = int(iLook.x + .5);
        vNote = uNote[i]; vCell = uCell[i]; vLook = iLook; vBlur = vec2(max(-iLook.w, 0.), max(iLook.w, 0.));
        // Out of the caret's side it comes left edge first, still the right way up.
        vec2 size = uAside > .5 ? vNote.zy : vNote.yz, p = vec2(position.x * (size.x + 2. * vBlur.x), position.y * (size.y + 2. * vBlur.y) - vBlur.y);
        vSpot = uAside > .5 ? vec2(size.y - p.y, p.x + size.x * .5) : vec2(p.x + size.x * .5, p.y);
        // What has gone into the caret is gone, and what is about to go in is as narrow as the caret is.
        float y = vBlur.y > 0. ? p.y : max(p.y - iLook.y, 0.);
        p.x *= mix(1., mix(${MOUTH.toFixed(3)} / size.x, 1., smoothstep(0., 1.15, y)), iCurl.w);
        float bow = iCurl.x, turn_ = bow * p.x, sa = sin(turn_), ca = cos(turn_);
        vec2 over = abs(bow) < .001 ? vec2(p.x, 0.) : vec2(sa, 1. - ca) / bow, up = vec2(0.);
        float step_ = y / ${STEPS}.;
        for (int k = 0; k < ${STEPS}; k++) { float u = (float(k) + .5) * step_ / size.y, t = iCurl.y * u + iCurl.z * u * u * u; up += vec2(cos(t), sin(t)) * step_; }
        float u = y / size.y, t = iCurl.y * u + iCurl.z * u * u * u, s = sin(t), co = cos(t);
        vN = turn(iTurn, vec3(-sa, -s * ca, co * ca));
        vP = turn(iTurn, vec3(over.x, up.x - over.y * s, up.y + over.y * co) * iAt.w) + iAt.xyz;
        gl_Position = uView * vec4(vP, 1.);
        if (iAt.w <= 0. || iLook.y >= size.y) gl_Position = vec4(2., 2., 2., 1.);
      }`
    this.uniforms = { ...uniforms, ...notes(), uSheet: { value: sheet }, uAside: { value: 0 } }
    this.material = new RawShaderMaterial({
      glslVersion: GLSL3, side: DoubleSide, uniforms: this.uniforms, vertexShader: vertex,
      fragmentShader: COMMON + LIT + FACE + /* glsl */ `
      in vec2 vSpot; in vec3 vN, vP; flat in vec4 vLook; out vec4 o;
      void main() {
        if (torn(vSpot) || there(vSpot) < grain(gl_FragCoord.xy + 5.)) discard;
        vec3 n = normalize(vN);
        float back = dot(n, uEye - vP) < 0. ? -1. : 1.;
        n *= back;
        vec3 c = paper(back < 0. ? vec2(vNote.y - vSpot.x, vSpot.y) : vSpot);
        // Below zero it keeps a light of its own, to be read by.
        float shut = max(vLook.z, 0.), own = max(-vLook.z, 0.);
        float ao = mix(1., mix(.5, 1., smoothstep(-.1, 2.3, vP.y)), shut) * mix(.74, 1., smoothstep(0., .4, vP.y + 1. - shut));
        vec3 e = light(n, sunlight(vP, n, gl_FragCoord.xy), ao, vP.y);
        // The sun comes through paper, a little.
        float behind = max(-dot(n, uSun), 0.);
        if (behind > 0.) e += vec3(.34, .315, .27) * behind * sunlight(vP, -n, gl_FragCoord.xy);
        e = mix(e, vec3(1.), own * .85);
        c = mix(c, srgb(lin(c) * e), uShade);
        o = vec4(c + (grain(gl_FragCoord.xy + 17.) - .5) / 255., 1.);
      }`,
    })
    this.depth = new RawShaderMaterial({ glslVersion: GLSL3, side: DoubleSide, uniforms: this.uniforms, vertexShader: vertex.replace('uniform mat4 uView', 'uniform mat4 uSunView').replace('uView * vec4', 'uSunView * vec4'), fragmentShader: 'precision highp float; out vec4 o; void main() { o = vec4(1.); }' })
    this.mesh = new Mesh(g, this.material)
    this.mesh.frustumCulled = false
  }
  /** Write sheet `i`: `p` where its foot is, `turn` which way it stands, `s` its size, `note` which one it is, and what shape it is in. */
  set(i, p, turn, s, note, { bow = 0, bend = 0, tip = 0, narrow = 0, slide = 0, shut = 0, blur = 0 } = {}) {
    this.at.setXYZW(i, p.x, p.y, p.z, s)
    this.turn.setXYZW(i, turn.x, turn.y, turn.z, turn.w)
    this.curl.setXYZW(i, bow, bend, tip, narrow)
    this.look.setXYZW(i, note, slide, shut, blur)
  }
  show(count, aside = 0) {
    this.geometry.instanceCount = count
    this.mesh.visible = count > 0
    this.uniforms.uAside.value = aside
    for (const k of ['at', 'turn', 'curl', 'look']) this[k].needsUpdate = true
  }
  /** What each sheet is to the light on the floor: a flat piece, or two where it is round. */
  shade(light) {
    for (let i = 0, count = this.mesh.visible ? this.geometry.instanceCount : 0; i < count; i++) {
      const note = NOTES[this.look.getX(i)], [w, h] = this.uniforms.uAside.value ? [note[2], note[1]] : [note[1], note[2]], k = this.at.getW(i), long = h - this.look.getY(i)
      if (k <= 0 || long <= 0) continue
      q.set(this.turn.getX(i), this.turn.getY(i), this.turn.getZ(i), this.turn.getW(i)); foot.set(this.at.getX(i), this.at.getY(i), this.at.getZ(i))
      const bow = this.curl.getX(i), narrow = this.curl.getW(i), wide = w * (1 - 0.35 * narrow), [along, out] = run(h, this.curl.getY(i), this.curl.getZ(i), long / h), reach = Math.hypot(along, out)
      const halves = Math.abs(bow * w) > 0.45 ? [-0.25, 0.25] : [0], part = wide / halves.length / 2, chord = bow ? Math.sin(bow * part) / bow : part
      for (const m of halves) {
        const t = bow * m * wide
        a.set(0, along / 2, out / 2).multiplyScalar(k).applyQuaternion(q)
        b.set(Math.cos(t), 0, Math.sin(t)).multiplyScalar(chord * k).applyQuaternion(q)
        c.set(bow ? (Math.sin(t) * Math.cos(bow * part)) / bow : 0, along / 2, out / 2 + (bow ? (1 - Math.cos(t) * Math.cos(bow * part)) / bow : 0)).multiplyScalar(k).applyQuaternion(q).add(foot)
        n.crossVectors(b, a).normalize().multiplyScalar(0.004)
        // Lying down, it leaves the floor beside it as bright as it was.
        const standing = Math.min(1, Math.abs(a.y) / (reach * k * 0.25))
        light.add(c, a, b, n, 1, true, 0, 0.1 + 0.9 * standing)
      }
    }
  }
}

/** The flood: the notes again and again, flat, each with its own soft shadow on the ones underneath. */
export class Wall {
  constructor(count, uniforms, sheet) {
    const g = new InstancedBufferGeometry()
    // The shadow first, then the sheet over it.
    g.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0, -1, -1, 1, 1, -1, 1, 1, 1, 1, -1, 1, 1]), 3))
    g.setIndex([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7])
    this.at = instanced(g, 'iAt', 4, count) // its middle, its tilt, its size
    this.look = instanced(g, 'iLook', 2, count) // which note, its blur sideways
    g.instanceCount = 0
    this.geometry = g
    this.uniforms = { ...uniforms, ...notes(), uSheet: { value: sheet } }
    this.material = new RawShaderMaterial({
      glslVersion: GLSL3, side: DoubleSide, depthTest: false, depthWrite: false, transparent: true, uniforms: this.uniforms,
      blending: CustomBlending, blendEquation: AddEquation, blendSrc: OneFactor, blendDst: ONE_MINUS_ALPHA,
      vertexShader: /* glsl */ `
      precision highp float; precision highp int;
      in vec3 position; in vec4 iAt; in vec2 iLook;
      uniform mat4 uView; ${LOOKUP}
      out vec2 vSpot; flat out vec4 vNote, vCell; flat out vec2 vBlur; flat out float vShadow;
      void main() {
        int i = int(iLook.x + .5);
        vNote = uNote[i]; vCell = uCell[i]; vBlur = vec2(iLook.y, 0.); vShadow = 1. - position.z;
        vec2 size = vNote.yz, p = position.xy * (size * .5 + vBlur + vShadow * .22);
        vSpot = p + size * .5;
        p = mat2(cos(iAt.z), sin(iAt.z), -sin(iAt.z), cos(iAt.z)) * (p * iAt.w) + iAt.xy + vShadow * vec2(.035, -.06);
        gl_Position = uView * vec4(p, 0., 1.);
      }`,
      fragmentShader: COMMON + FACE + /* glsl */ `
      in vec2 vSpot; flat in float vShadow; out vec4 o;
      float s_(float z) { z = clamp(z * .5 + .5, 0., 1.); return z * z * (3. - 2. * z); }
      float cover(float x, float w, float r) { return s_((x + w) / r) - s_((x - w) / r); }
      void main() {
        vec2 h = vNote.yz * .5, d = vSpot - h;
        if (vShadow > .5) { o = vec4(vec3(.10, .09, .08), 1.) * .2 * cover(d.x, h.x, .17 + vBlur.x) * cover(d.y, h.y, .17) * (1. - min(vBlur.x * 1.5, .8)); return; }
        if (torn(vSpot)) discard;
        // A little lighter where it lifts.
        o = vec4(paper(vSpot) * mix(.965, 1., smoothstep(-1., .7, d.x / h.x * .4 + d.y / h.y * .6)), 1.) * there(vSpot);
      }`,
    })
    this.mesh = new Mesh(g, this.material)
    this.mesh.frustumCulled = false
  }
  /** Write sheet `i`: its middle, how far it is tilted, its size, which note it is, and its blur. The last written lies on top. */
  set(i, x, y, tilt, s, note, blur) {
    this.at.setXYZW(i, x, y, tilt, s)
    this.look.setXY(i, note, blur)
  }
  show(count) {
    this.geometry.instanceCount = count
    this.mesh.visible = count > 0
    this.at.needsUpdate = this.look.needsUpdate = true
  }
}
