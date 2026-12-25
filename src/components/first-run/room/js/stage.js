/*
 * The white room: one floor, one sun, one orange caret, paper, and Oubli's laptop, tablet and phone as solid things.
 *
 * The floor is the page. With no light on it, it is exactly the page's paper colour, so a flat scene in here and the
 * HTML over it read as one sheet. Shadows on the floor are solved per pixel from the slabs themselves (they start sharp
 * and soften with distance), so they never pixelate however close the camera comes.
 */
import {
  WebGLRenderer, Scene, PerspectiveCamera, OrthographicCamera, Mesh, InstancedBufferGeometry, BufferAttribute,
  RawShaderMaterial, WebGLRenderTarget, DepthTexture, Texture, Vector2, Vector3, Matrix4,
  Quaternion, Vector4, GLSL3, CustomBlending, MinEquation, AddEquation, OneFactor, ZeroFactor, SrcAlphaFactor,
  LinearSRGBColorSpace, NoColorSpace, BufferGeometry, NoToneMapping, HalfFloatType, UnsignedByteType, LessEqualCompare, LinearFilter,
  LinearMipmapLinearFilter, DoubleSide, NoBlending, RedFormat, RGBAFormat,
} from '../vendor/three.js'
import { COMMON, LIT, instanced } from './light.js'
import { Paper, Wall } from './paper.js'

export const CARET = { width: 0.3, height: 3.47, depth: 0.2 }

/** A rounded slab lying in x (length) and y (width), with a small bevel, as an instanced geometry. */
function slab(length, width, depth, radius, bevel, steps = 5) {
  const outline = []
  const hx = length / 2, hy = width / 2
  for (const [cx, cy, a0] of [[hx - radius, hy - radius, 0], [-hx + radius, hy - radius, 1], [-hx + radius, -hy + radius, 2], [hx - radius, -hy + radius, 3]]) {
    for (let i = 0; i <= steps; i++) {
      const a = (a0 + i / steps) * Math.PI / 2
      outline.push([cx, cy, Math.cos(a), Math.sin(a)])
    }
  }
  const pos = [], nor = [], idx = []
  const ring = (inset, z, nz) => {
    const start = pos.length / 3, nr = Math.sqrt(Math.max(0, 1 - nz * nz))
    for (const [cx, cy, c, s] of outline) {
      pos.push(cx + c * (radius - inset), cy + s * (radius - inset), z)
      nor.push(c * nr, s * nr, nz)
    }
    return start
  }
  const n = outline.length, hz = depth / 2, k = Math.SQRT1_2
  const cap = (z, nz) => {
    const start = ring(bevel, z, nz), mid = pos.length / 3
    pos.push(0, 0, z); nor.push(0, 0, nz)
    for (let i = 0; i < n; i++) nz > 0 ? idx.push(mid, start + i, start + (i + 1) % n) : idx.push(mid, start + (i + 1) % n, start + i)
  }
  const strip = (a, b) => {
    for (let i = 0; i < n; i++) { const j = (i + 1) % n; idx.push(a + i, b + j, b + i, a + i, a + j, b + j) }
  }
  cap(hz, 1)
  strip(ring(0, hz - bevel, k), ring(bevel, hz, k))
  strip(ring(0, -hz + bevel, 0), ring(0, hz - bevel, 0))
  strip(ring(bevel, -hz, -k), ring(0, -hz + bevel, -k))
  cap(-hz, -1)
  const g = new InstancedBufferGeometry()
  g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 3))
  g.setAttribute('normal', new BufferAttribute(new Float32Array(nor), 3))
  g.setIndex(idx)
  return g
}

/** One solid slab: the caret, the window or the phone. */
class Slab {
  constructor(size, uniforms, { radius, bevel, fragment, extra = {}, steps }) {
    this.size = size; this.radius = radius
    const g = slab(size.x, size.y, size.z, radius, bevel, steps)
    g.instanceCount = 1
    const vertex = /* glsl */ `
      precision highp float;
      in vec3 position; in vec3 normal;
      uniform mat4 uView; uniform mat4 uPlace;
      out vec3 vLocal, vN, vP;
      void main() {
        vLocal = position; vN = mat3(uPlace) * normal; vP = (uPlace * vec4(position, 1.)).xyz;
        gl_Position = uView * vec4(vP, 1.);
      }`
    this.place = new Matrix4()
    this.uniforms = { ...uniforms, uPlace: { value: this.place }, ...extra }
    this.material = new RawShaderMaterial({ glslVersion: GLSL3, uniforms: this.uniforms, vertexShader: vertex, fragmentShader: COMMON + LIT + 'in vec3 vLocal, vN, vP; out vec4 o;' + fragment })
    this.depth = new RawShaderMaterial({ glslVersion: GLSL3, uniforms: this.uniforms, vertexShader: vertex.replace('uniform mat4 uView', 'uniform mat4 uSunView').replace('uView * vec4', 'uSunView * vec4'), fragmentShader: 'precision highp float; out vec4 o; void main() { o = vec4(1.); }' })
    this.mesh = new Mesh(g, this.material)
    this.mesh.frustumCulled = false
    this.mesh.visible = false
  }
}

const v = () => new Vector3(), clamp_ = (x, a, b) => Math.min(b, Math.max(a, x))
const MAX_CASTERS = 118 // forty-seven sheets in two halves, the laptop's two, the phone, the tablet, and the caret in fourteen pieces when it bows

/** The caret: one straight bar, cut fine enough along its height to bow. Its foot is at the origin. */
class Bar {
  constructor(uniforms) {
    const { width, height, depth } = CARET, STEPS = 44, cut = 0.005, x = width / 2, z = depth / 2, pos = [], nor = [], idx = []
    const add = (p, n) => { pos.push(...p); nor.push(...n); return pos.length / 3 - 1 }
    const round = [[x, -z + cut], [x, z - cut], [x - cut, z], [-x + cut, z], [-x, z - cut], [-x, -z + cut], [-x + cut, -z], [x - cut, -z]]
    round.forEach((a, i) => {
      const b = round[(i + 1) % 8], l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = [(b[1] - a[1]) / l, 0, -(b[0] - a[0]) / l]
      for (let k = 0; k <= STEPS; k++) {
        const y = cut + ((height - 2 * cut) * k) / STEPS, p = add([a[0], y, a[1]], n); add([b[0], y, b[1]], n)
        if (k) idx.push(p - 2, p, p - 1, p - 1, p, p + 1)
      }
    })
    for (const [y, up] of [[height, 1], [0, -1]]) {
      const inner = round.map(([a, b]) => [a * (1 - cut / x), b * (1 - cut / z)]), cap = inner.map(([a, b]) => add([a, y, b], [0, up, 0]))
      for (let i = 1; i < 7; i++) up > 0 ? idx.push(cap[0], cap[i + 1], cap[i]) : idx.push(cap[0], cap[i], cap[i + 1])
      round.forEach((a, i) => {
        const j = (i + 1) % 8, b = round[j], l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = [((b[1] - a[1]) / l) * 0.707, 0.707 * up, (-(b[0] - a[0]) / l) * 0.707]
        const q = [add([a[0], y - cut * up, a[1]], n), add([b[0], y - cut * up, b[1]], n), add([inner[j][0], y, inner[j][1]], n), add([inner[i][0], y, inner[i][1]], n)]
        up > 0 ? idx.push(q[0], q[2], q[1], q[0], q[3], q[2]) : idx.push(q[0], q[1], q[2], q[0], q[2], q[3])
      })
    }
    const g = new BufferGeometry()
    g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 3)); g.setAttribute('normal', new BufferAttribute(new Float32Array(nor), 3)); g.setIndex(idx)
    this.place = new Matrix4()
    this.bend = new Vector4(0, 0.4, 0, 1) // how far it is bent over, from what share of its height, and which way (x, z)
    this.thick = new Vector2(1, 1) // its height and its girth: it stretches and squashes, and never changes how much of it there is
    const vertex = /* glsl */ `
      precision highp float;
      in vec3 position; in vec3 normal;
      uniform mat4 uView; uniform mat4 uPlace; uniform vec4 uBend; uniform vec2 uThick;
      out vec3 vLocal, vN, vP;
      void main() {
        vLocal = position; vec3 p = position * uThick.yxy, n = normal;
        float tall = ${CARET.height.toFixed(3)} * uThick.x, from = tall * uBend.y, over = p.y - from;
        if (abs(uBend.x) > .0005 && over > 0.) {
          float k = uBend.x / (tall - from), a = k * over, c = cos(a), s = sin(a), w = dot(p.xz, uBend.zw), m = dot(n.xz, uBend.zw);
          p = vec3(p.xz - uBend.zw * w, 0.).xzy; p.y = from; // what lies across the bend stays; the rest turns with it
          p.xz += uBend.zw * ((1. - c) / k + w * c); p.y += s / k - w * s;
          float ny = n.y; n.xz += uBend.zw * (m * c + ny * s - m); n.y = ny * c - m * s;
        }
        vN = mat3(uPlace) * n; vP = (uPlace * vec4(p, 1.)).xyz;
        gl_Position = uView * vec4(vP, 1.);
      }`
    this.uniforms = { ...uniforms, uPlace: { value: this.place }, uBend: { value: this.bend }, uThick: { value: this.thick }, uInk: { value: new Vector3(240 / 255, 82 / 255, 6 / 255) } }
    this.material = new RawShaderMaterial({
      glslVersion: GLSL3, uniforms: this.uniforms, vertexShader: vertex, fragmentShader: COMMON + LIT + /* glsl */ `
      in vec3 vLocal, vN, vP; out vec4 o; uniform vec3 uInk;
      void main() {
        vec3 n = normalize(vN), c = uInk;
        if (uShade > 0.) {
          // The sunlit face is the brand's orange, untouched; the others fall away from it.
          float s = max(dot(n, uSun), 0.) * sunlight(vP, n, gl_FragCoord.xy);
          float side = abs(vLocal.x) < .1485 || n.y > .5 ? 1. : .66; // the broad faces carry the colour, the narrow ones give it its edge
          float shade = side * mix(.95, 1., smoothstep(0., .5, s)) * mix(.93, 1., smoothstep(0., .7, vP.y));
          c = mix(c, srgb(lin(c) * min(shade, 1.)), uShade);
        }
        o = vec4(c, 1.);
      }`,
    })
    this.depth = new RawShaderMaterial({ glslVersion: GLSL3, uniforms: this.uniforms, vertexShader: vertex.replace('uniform mat4 uView', 'uniform mat4 uSunView').replace('uView * vec4', 'uSunView * vec4'), fragmentShader: 'precision highp float; out vec4 o; void main() { o = vec4(1.); }' })
    this.mesh = new Mesh(g, this.material)
    this.mesh.frustumCulled = false
    this.mesh.visible = false
  }
  /** A point `u` of the way up its middle, and which way it runs there, in its own space. */
  spine(u, p, along) {
    const tall = CARET.height * this.thick.x, { x: bend, y: share, z: dx, w: dz } = this.bend, from = tall * share, over = u * tall - from
    if (over <= 0 || Math.abs(bend) < 0.0005) { p.set(0, u * tall, 0); along.set(0, 1, 0); return }
    const k = bend / (tall - from), a = k * over, off = (1 - Math.cos(a)) / k
    p.set(dx * off, from + Math.sin(a) / k, dz * off); along.set(dx * Math.sin(a), Math.cos(a), dz * Math.sin(a))
  }
}

/** The floor's light: every slab darkens a rectangle of floor with its own soft shadow and the dimness beside it. */
class FloorLight {
  constructor(uniforms) {
    const g = new InstancedBufferGeometry()
    g.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 1, -1, 1, 1, -1, 1]), 2))
    g.setIndex([0, 1, 2, 0, 2, 3])
    this.rect = instanced(g, 'iRect', 4, MAX_CASTERS)
    this.half = instanced(g, 'iHalf', 4, MAX_CASTERS)
    this.c = instanced(g, 'iC', 4, MAX_CASTERS)
    this.a = instanced(g, 'iA', 3, MAX_CASTERS)
    this.b = instanced(g, 'iB', 3, MAX_CASTERS)
    this.n = instanced(g, 'iN', 3, MAX_CASTERS)
    this.dim = instanced(g, 'iDim', 1, MAX_CASTERS)
    this.geometry = g
    this.material = new RawShaderMaterial({
      glslVersion: GLSL3, uniforms, depthTest: false, depthWrite: false, side: DoubleSide,
      blending: CustomBlending, blendEquation: MinEquation, blendSrc: OneFactor, blendDst: OneFactor,
      blendEquationAlpha: AddEquation, blendSrcAlpha: ZeroFactor, blendDstAlpha: SrcAlphaFactor,
      vertexShader: /* glsl */ `
      precision highp float;
      in vec2 position; in vec4 iRect, iHalf, iC; in vec3 iA, iB, iN; in float iDim;
      uniform mat4 uView;
      out vec2 vP; flat out vec4 vC; flat out vec3 vA, vB, vN; flat out vec2 vMode; flat out float vDim;
      void main() {
        vec2 d = iRect.zw, p = iRect.xy + d * position.x * iHalf.x + vec2(-d.y, d.x) * position.y * iHalf.y;
        vP = p; vC = iC; vA = iA; vB = iB; vN = iN; vMode = iHalf.zw; vDim = iDim;
        gl_Position = uView * vec4(p.x, 0., p.y, 1.);
      }`,
      fragmentShader: /* glsl */ `
      precision highp float;
      in vec2 vP; flat in vec4 vC; flat in vec3 vA, vB, vN; flat in vec2 vMode; flat in float vDim; out vec4 o; // vMode: broad or slender, corner radius
      uniform vec3 uSun; uniform float uSoft;
      float s_(float z) { z = clamp(z * .5 + .5, 0., 1.); return z * z * (3. - 2. * z); }
      float cover(float x, float w, float r) { return s_((x + w) / r) - s_((x - w) / r); }
      void main() {
        vec3 p = vec3(vP.x, 0., vP.y), d = p - vC.xyz;
        vec3 h = vec3(length(vA), length(vB), length(vN)), a = vA / h.x, b = vB / h.y, n = vN / h.z;
        float c;
        if (vMode.x < .5) {
          // A slender slab: how much of the sun's disc its length hides, seen from this point of the floor.
          vec3 e = normalize(cross(uSun, a)), f = cross(e, uSun);
          float af = dot(a, f), y = dot(d, f);
          float u = clamp(y / (abs(af) < .05 ? sign(af + 1e-6) * .05 : af), -h.x, h.x);
          float s = dot(d - a * u, -uSun);
          float r = max(s, 0.) * uSoft + .004;
          c = cover(dot(d, e), h.y * abs(dot(b, e)) + h.z * abs(dot(n, e)), r)
            * cover(y, h.x * abs(af) + h.y * abs(dot(b, f)) + h.z * abs(dot(n, f)), r) * smoothstep(-.02, .02, s);
        } else {
          // A broad one: where the line to the sun crosses it, and how far that is from its edges.
          float ln = dot(uSun, n); ln = abs(ln) < .04 ? sign(ln + 1e-6) * .04 : ln;
          float s = -dot(d, n) / ln, r = max(s, 0.) * uSoft + .004;
          vec3 q = d + uSun * s; float la = dot(uSun, a) / ln, lb = dot(uSun, b) / ln;
          // Its rounded corners let the light in under them.
          float round_ = max(vMode.y - h.y + abs(dot(q, b)), 0.), in_ = vMode.y - sqrt(max(vMode.y * vMode.y - round_ * round_, 0.));
          c = cover(dot(q, a), h.x - in_ + h.z * abs(la), r * sqrt(1. + la * la)) * cover(dot(q, b), h.y + h.z * abs(lb), r * sqrt(1. + lb * lb)) * smoothstep(-.02, .02, s);
        }
        vec3 q = abs(vec3(dot(d, a), dot(d, b), dot(d, n))) - h;
        q.x = length(max(q.xy + vMode.y, 0.)) - vMode.y;
        float near = length(max(q.xz, 0.));
        float size = clamp(h.y * 3., .3, 1.);
        float ao = 1. - vDim * vC.w * (.5 * exp(-near * 7. / size) + .2 * exp(-near * 2. / size) * smoothstep(1.6, .6, near));
        o = vec4(1. - c * vC.w, 0., 0., ao);
      }`,
    })
    this.mesh = new Mesh(g, this.material)
    this.mesh.frustumCulled = false
    this.count = 0
    this.corner = v(); this.dir = new Vector2()
  }
  begin(sun, soft) { this.count = 0; this.sun = sun; this.soft = soft }
  /** `c` centre; `a`, `b`, `n` half axes, longest first; `on` strength; `broad` for screens and paper, whose corners are `round`; `dim` how much it darkens the floor right beside it. */
  add(c, a, b, n, on = 1, broad = false, round = 0, dim = 1) {
    const i = this.count
    if (i >= MAX_CASTERS || on <= 0) return
    const { sun, soft } = this, len = Math.hypot(sun.x, sun.z), dx = -sun.x / len, dz = -sun.z / len
    let lo = Infinity, hi = -Infinity, left = Infinity, right = -Infinity
    for (let k = 0; k < 8; k++) {
      const p = this.corner.copy(c).addScaledVector(a, k & 1 ? 1 : -1).addScaledVector(b, k & 2 ? 1 : -1).addScaledVector(n, k & 4 ? 1 : -1)
      const y = Math.max(p.y, 0), s = y / sun.y, r = s * soft
      const gx = p.x * dx + p.z * dz, gz = -p.x * dz + p.z * dx
      lo = Math.min(lo, gx - 0.9); hi = Math.max(hi, gx + 0.9, gx + s * len + r / sun.y)
      left = Math.min(left, gz - Math.max(0.9, r)); right = Math.max(right, gz + Math.max(0.9, r))
    }
    const m = (lo + hi) / 2, w = (left + right) / 2
    this.rect.setXYZW(i, m * dx - w * dz, m * dz + w * dx, dx, dz)
    this.half.setXYZW(i, (hi - lo) / 2, (right - left) / 2, broad ? 1 : 0, round)
    this.c.setXYZW(i, c.x, c.y, c.z, on)
    this.a.setXYZ(i, a.x, a.y, a.z); this.b.setXYZ(i, b.x, b.y, b.z); this.n.setXYZ(i, n.x, n.y, n.z); this.dim.setX(i, dim)
    this.count++
  }
  end() {
    this.geometry.instanceCount = this.count
    for (const k of ['rect', 'half', 'c', 'a', 'b', 'n', 'dim']) this[k].needsUpdate = true
  }
}

/** Load a picture as a texture, straight (no colour conversion: the shaders do it). */
async function picture(url, { format = RGBAFormat, anisotropy = 8, width } = {}) {
  const response = await fetch(url)
  if (!response.ok) throw new Error(`${url}: ${response.status}`)
  const image = await createImageBitmap(await response.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none', ...(width && { resizeWidth: width, resizeQuality: 'high' }) })
  const t = new Texture(image)
  t.flipY = false
  t.format = format
  t.colorSpace = NoColorSpace
  t.generateMipmaps = true
  t.minFilter = LinearMipmapLinearFilter
  t.magFilter = LinearFilter
  t.anisotropy = anisotropy
  t.needsUpdate = true
  return t
}

export async function createStage(canvas, files) {
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'high-performance', stencil: false })
  renderer.outputColorSpace = LinearSRGBColorSpace // the shaders write finished colour
  renderer.toneMapping = NoToneMapping
  renderer.autoClear = false
  renderer.sortObjects = false
  const gl = renderer.getContext()
  const soft = !!(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'))
  const small = Math.min(screen.width, screen.height) < 700

  const camera = new PerspectiveCamera(30, 1, 0.02, 120)
  const sunCamera = new OrthographicCamera(-5, 5, 5, -5, 0.1, 40)
  const sunSize = small ? 1536 : 2048
  const sunMap = new WebGLRenderTarget(sunSize, sunSize, { depthBuffer: true })
  sunMap.depthTexture = new DepthTexture(sunSize, sunSize)
  sunMap.depthTexture.compareFunction = LessEqualCompare
  sunMap.depthTexture.minFilter = sunMap.depthTexture.magFilter = LinearFilter
  const floorMask = new WebGLRenderTarget(4, 4, { type: soft ? HalfFloatType : UnsignedByteType, depthBuffer: false, minFilter: LinearFilter, magFilter: LinearFilter })

  const uniforms = {
    uView: { value: new Matrix4() }, uSunView: { value: new Matrix4() }, uSunMap: { value: sunMap.depthTexture }, uSunTexel: { value: 1 / sunSize },
    uSun: { value: new Vector3(0, 1, 0) }, uSoft: { value: 0.045 }, uEye: { value: new Vector3() }, uShade: { value: 1 },
  }
  const sheet = await picture(files.paper, { format: RedFormat })

  const paper = new Paper(47, uniforms, sheet), wall = new Wall(420, uniforms, sheet)
  const caret = new Bar(uniforms)
  // The laptop is a lid, with Oubli's window behind its glass, and the keys it folds down onto. The phone is all screen, and so nearly is the tablet.
  const LID = new Vector3(5.8, 3.72, 0.09), DECK = new Vector3(5.8, 3.9, 0.15), PHONE = new Vector3(1.26, 2.73, 0.1), TABLET = new Vector3(2.93, 3.87, 0.08)
  const blank = new Texture(new ImageData(new Uint8ClampedArray([16, 17, 21, 255]), 1, 1))
  blank.needsUpdate = true
  const off = () => new Vector4(2, 2, 3, 3)
  // A lit screen: its picture as it is, only softened where a shadow crosses it. `pane` is where on the slab the picture
  // lies (its middle and its size); `across` is how big it is in the app's own pixels.
  const screenSlab = (size, { edge, empty, pane, corner = 0, across, ...shape }) => {
    const s = new Slab(size, uniforms, {
      ...shape,
      extra: {
        uPicture: { value: blank }, uSecond: { value: blank }, uClose: { value: blank }, uCloseAt: { value: off() }, uCloseFrom: { value: new Vector2(0, 1) }, uCut: { value: off() }, uShift: { value: new Vector3() }, uMix: { value: 0 }, uPress: { value: off() }, uPressed: { value: 0 },
        uCover: { value: Array.from({ length: 7 }, off) }, uVeil: { value: [off(), off()] }, uVeilInk: { value: new Vector3() }, uPane: { value: new Vector4(pane.x, pane.y, pane.w / 2, pane.h / 2) }, uCorner: { value: corner }, uAcross: { value: new Vector2(...across) },
        uInset: { value: blank }, uInsetAt: { value: off() }, uInsetHow: { value: new Vector2() }, uFilm: { value: blank }, uFilmAt: { value: off() }, uFilmHow: { value: new Vector2() }, uDots: { value: new Array(49).fill(0) }, uDotsAt: { value: new Vector3() },
        uEdge: { value: new Vector3(...edge) }, uSize: { value: size }, uEmpty: { value: new Vector3(...empty).divideScalar(255) },
      },
      fragment: /* glsl */ `
      uniform sampler2D uPicture, uSecond, uClose, uInset, uFilm; uniform vec4 uCloseAt, uCut, uPress, uCover[7], uVeil[2], uPane, uInsetAt, uFilmAt;
      uniform vec3 uEdge, uSize, uEmpty, uVeilInk, uDotsAt, uShift; uniform vec2 uCloseFrom, uAcross, uInsetHow, uFilmHow; uniform float uMix, uPressed, uCorner, uDots[49];
      bool within(vec2 p, vec4 r) { return p.x > r.x && p.x < r.z && p.y > r.y && p.y < r.w; }
      vec2 inside(vec2 p, vec4 r) { return (p - r.xy) / (r.zw - r.xy); }
      vec3 shot(sampler2D s, vec2 p) { return texture(s, vec2(p.x, 1. - p.y)).rgb; }
      // How much of this spot a rounded card covers: its box as shares of the screen, its corners in the app's own pixels.
      float card(vec2 at, vec4 r, float k) {
        vec2 h = (r.zw - r.xy) * .5 * uAcross; k = min(k, min(h.x, h.y));
        vec2 q = abs(at * uAcross - (r.xy + r.zw) * .5 * uAcross) - h + k;
        float d = min(max(q.x, q.y), 0.) + length(max(q, 0.)) - k;
        return clamp(.5 - d / max(fwidth(d), 1e-4), 0., 1.);
      }
      // ElevenLabs UI's Matrix, sixteen-pixel dots six apart: left, foot, and how far it is lit.
      vec3 matrix(vec2 at, vec3 c) {
        vec2 p = at * uAcross - uDotsAt.xy; p.y = 148. - p.y;
        float w = .5 * (fwidth(p.x) + fwidth(p.y));
        vec2 cell = clamp(floor((p + 3.) / 22.), 0., 6.);
        float v = uDots[int(cell.y) * 7 + int(cell.x)], r = 7.2 * (1. + .1 * smoothstep(.42, .58, v)), d = length(p - cell * 22. - 8.), k = d / r;
        float on = clamp(.5 - (d - r) / max(w, 1e-4), 0., 1.), past = max(d - r, 0.);
        vec3 ink = vec3(1., .514, .169), m = mix(c, vec3(.58), .1 * on * (1. - v));
        m += ink * v * smoothstep(.42, .8, v) * .42 * exp(-past * past / 7.) * (1. - on) * smoothstep(11.6, 9., d);
        m = mix(m, ink, on * v * (k < .7 ? mix(1., .85, k / .7) : mix(.85, .6, (k - .7) / .3)));
        return mix(c, m, uDotsAt.z);
      }
      void main() {
        vec3 n = normalize(vN), c;
        if (vLocal.z > uSize.z * .5 - .0006) {
          vec2 from = vLocal.xy - uPane.xy, at = from / uPane.zw * .5 + .5, near = inside(at, uCloseAt);
          // A second picture can show through a cut in the first, moved along by the shift, and be mixed in above the cut.
          vec3 first = shot(uPicture, at), second = shot(uSecond, vec2(at.x, max(at.y, uShift.x))), moved = shot(uSecond, vec2(at.x + uShift.z, at.y + uShift.y));
          // A smaller one can lie over them, or run past a window in them like a conversation.
          vec3 fine = texture(uClose, vec2(near.x, uCloseFrom.x + (1. - near.y) * uCloseFrom.y)).rgb;
          vec3 inset = shot(uInset, inside(at, uInsetAt)), film = shot(uFilm, inside(at, uFilmAt));
          c = within(at, uCut) ? moved : mix(first, second, uMix);
          if (within(near, vec4(0., 0., 1., 1.))) c = fine;
          // What Oubli hasn't said yet is still the screen's own blank.
          for (int i = 0; i < 7; i++) if (within(at, uCover[i])) c = uEmpty;
          if (within(at, uVeil[0]) || within(at, uVeil[1])) c = uVeilInk;
          if (uDotsAt.z > 0.) c = matrix(at, c);
          vec4 lip = uInsetAt + vec4(-1., -1., 1., 1.) / uAcross.xyxy;
          c = mix(c, vec3(.17, .175, .2), uInsetHow.y * card(at, lip, uInsetHow.x + 1.));
          c = mix(c, inset, card(at, uInsetAt, uInsetHow.x));
          c = mix(c, film, card(at, uFilmAt, uFilmHow.x) * uFilmHow.y);
          // Pressed: something light goes darker, something dark lights up.
          float press = uPressed * card(at, uPress, 99.);
          c = press > 0. ? c * (1. - .3 * press) : c - vec3(.13) * press;
          // The glass runs on past the picture, black.
          vec2 q = abs(from) - uPane.zw + uCorner;
          float d = min(max(q.x, q.y), 0.) + length(max(q, 0.)) - uCorner, w = max(fwidth(d), 1e-5);
          if (uCorner > 0.) c = mix(c, vec3(.032, .033, .039), smoothstep(-w, w, d));
          c *= mix(1., mix(.8, 1., sunlight(vP, n, gl_FragCoord.xy)), uShade * smoothstep(0., .25, dot(n, uSun)));
          float facing = max(dot(n, normalize(uEye - vP)), 0.);
          c = mix(c, vec3(.96), .42 * pow(1. - facing, 5.) * uShade);
        } else {
          vec3 e = light(n, sunlight(vP, n, gl_FragCoord.xy), mix(.6, 1., smoothstep(0., .6, vP.y)), vP.y);
          c = srgb(lin(uEdge) * e * 1.5);
        }
        o = vec4(c, 1.);
      }`,
    })
    return Object.assign(s, { pane, across })
  }
  const METAL = [0.66, 0.655, 0.64]
  const lid = screenSlab(LID, { edge: METAL, empty: [16, 17, 21], pane: { x: 0, y: 0.02, w: 5.6, h: 3.5 }, corner: 0.05, across: [1200, 750], radius: 0.13, bevel: 0.012, steps: 7 })
  const phone = screenSlab(PHONE, { edge: [0.62, 0.61, 0.59], empty: [16, 17, 21], pane: { x: 0, y: 0, w: PHONE.x, h: PHONE.y }, across: [360, 780], radius: 0.17, bevel: 0.018, steps: 8 })
  const tablet = screenSlab(TABLET, { edge: METAL, empty: [16, 17, 21], pane: { x: 0, y: 0, w: 2.79, h: 3.72 }, corner: 0.09, across: [900, 1200], radius: 0.16, bevel: 0.014, steps: 7 })
  const deck = new Slab(DECK, uniforms, {
    radius: 0.13, bevel: 0.014, steps: 7,
    extra: { uEdge: { value: new Vector3(...METAL) }, uSize: { value: DECK }, uOpen: { value: 1 } },
    fragment: /* glsl */ `
      uniform vec3 uEdge, uSize; uniform float uOpen;
      float box(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return min(max(q.x, q.y), 0.) + length(max(q, 0.)) - r; }
      // How far the nearest key's edge is. Fourteen keys' width to a row, the wide ones at its ends.
      float keys(vec2 p) {
        const float U = .3636;
        float y = p.y / U, row = y < .62 ? 0. : floor(y - .62) + 1., x = p.x / U;
        if (row > 5.) row = 5.;
        vec2 ends = row < 2. ? vec2(1.) : row < 3. ? vec2(1.5) : row < 4. ? vec2(1.75, 2.25) : row < 5. ? vec2(2.25, 2.75) : vec2(1.);
        float a = x < ends.x ? 0. : x > 14. - ends.y ? 14. - ends.y : ends.x + floor(x - ends.x), b = x < ends.x ? ends.x : x > 14. - ends.y ? 14. : a + 1.;
        if (row > 4.) {
          a = x < 3. ? floor(max(x, 0.)) : x < 4.25 ? 3. : x < 9.25 ? 4.25 : x < 10.5 ? 9.25 : x < 11.5 ? 10.5 : 11.5 + floor(min(x - 11.5, 2.49) / .8334) * .8334;
          b = x < 3. ? a + 1. : x < 4.25 ? 4.25 : x < 9.25 ? 9.25 : x < 10.5 ? 10.5 : x < 11.5 ? 11.5 : a + .8334;
        }
        float top = row < 1. ? 0. : row - 1. + .62, tall = row < 1. ? .62 : 1.;
        return box((vec2(x, y) - vec2((a + b) * .5, top + tall * .5)) * U, vec2(b - a, tall) * U * .5 - .022, .035);
      }
      float soft(float d) { float w = max(fwidth(d) * .8, 1e-5); return smoothstep(w, -w, d); }
      void main() {
        vec3 n = normalize(vN), metal = lin(uEdge) * 1.5, c = metal;
        float top = step(uSize.z * .5 - .0006, vLocal.z), ao = mix(mix(.62, .9, smoothstep(0., .2, vP.y)), 1., top);
        if (top > .5) {
          vec2 p = vLocal.xy;
          float key = soft(keys(vec2(p.x + 2.545, 1.56 - p.y))), pad = box(p - vec2(0., -1.23), vec2(1.12, .58), .09), line = 1. - smoothstep(0., .012 + fwidth(pad), abs(pad));
          c = mix(c, lin(vec3(.085, .086, .096)), key);
          c = mix(c, c * .8, line * .6);
          c = mix(c, lin(vec3(.05)), soft(box(p - vec2(0., 1.9), vec2(2.5, .035), .03))); // the hinge
          // The open lid keeps some of the sky off the back of the keys.
          ao *= 1. - .34 * uOpen * exp(-(uSize.y * .5 - p.y) * 1.1);
        }
        o = vec4(srgb(c * light(n, sunlight(vP, n, gl_FragCoord.xy), ao, vP.y)), 1.);
      }`,
  })

  const floorLight = new FloorLight(uniforms)
  const floor = new Mesh(new InstancedBufferGeometry(), new RawShaderMaterial({
    glslVersion: GLSL3, depthTest: false, depthWrite: false, blending: NoBlending,
    uniforms: { ...uniforms, uMask: { value: floorMask.texture }, uSize: { value: new Vector2() }, uPaper: { value: new Vector3(250 / 255, 249 / 255, 247 / 255) } },
    vertexShader: 'precision highp float; in vec2 position; void main() { gl_Position = vec4(position, 1., 1.); }',
    fragmentShader: COMMON + /* glsl */ `
      uniform sampler2D uMask; uniform vec2 uSize; uniform float uShade; uniform vec3 uPaper; out vec4 o;
      void main() {
        vec4 m = texture(uMask, gl_FragCoord.xy / uSize);
        vec3 e = SKY * m.a + (vec3(1.) - SKY) * m.r * mix(1., m.a, .35);
        vec3 c = srgb(lin(uPaper) * mix(vec3(1.), e, uShade));
        float dark = 1. - e.g;
        o = vec4(c + (grain(gl_FragCoord.xy) - .5) * min(dark * 40., 1.) / 255. * 1.5, 1.);
      }`,
  }))
  floor.geometry.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 3, -1, -1, 3]), 2))
  floor.geometry.instanceCount = 1
  floor.frustumCulled = false
  floor.renderOrder = -1

  const world = new Scene(), floorScene = new Scene()
  const slabs = [lid, deck, phone, tablet], solids = [caret, ...slabs]
  world.add(floor, wall.mesh, paper.mesh, ...solids.map((s) => s.mesh))
  floorScene.add(floorLight.mesh)
  const casters = [paper, ...solids]

  const ax = v(), ay = v(), az = v(), end = v(), focus = v(), pos = v(), q = new Quaternion(), scale = v(), m4 = new Matrix4()
  const size = { w: 1, h: 1, ratio: 1 }

  return {
    camera, paper, wall, caret, lid, deck, phone, tablet, renderer, uniforms, size,
    /** The middle of what the sun's own view takes in: shadows that fall on things are worked out ten units across, here. */
    focus,
    /** Fetch a picture, no wider than it needs to be, and put it on the graphics card, ready to be worn. */
    async picture(url, width) {
      const t = await picture(url, { width })
      renderer.initTexture(t)
      return t
    },
    /** What a screen shows where it has nothing to show. */
    blank,
    /** Give a picture's room on the graphics card back. */
    drop(t) {
      // A screen that still has it on goes dark rather than ask for something that is gone.
      for (const s of slabs) for (const u of Object.values(s.uniforms)) if (u.value === t) u.value = blank
      t.dispose(); t.image?.close?.()
    },
    /** A moving picture: silent, and told by the film's own clock where to be. `wake` is called when a still one has arrived. */
    async clip(name, wake) {
      const video = document.createElement('video')
      Object.assign(video, { muted: true, playsInline: true, preload: 'auto' })
      video.setAttribute('muted', ''); video.setAttribute('playsinline', '')
      video.src = `${name}.${video.canPlayType('video/mp4; codecs="avc1.64001f"') ? 'mp4' : 'webm'}`
      await new Promise((ok, no) => {
        video.addEventListener('loadeddata', ok, { once: true }); video.addEventListener('error', () => no(new Error(`${name}: no film`)), { once: true })
        video.load()
        // Some phones fetch nothing until they are asked to play.
        video.play().then(() => video.pause(), () => {})
      })
      Object.assign(video, { width: video.videoWidth, height: video.videoHeight })
      const t = new Texture(video)
      Object.assign(t, { flipY: false, colorSpace: NoColorSpace, generateMipmaps: true, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, anisotropy: 4, needsUpdate: true })
      renderer.initTexture(t)
      let shown = video.currentTime, refused = false
      video.addEventListener('seeked', () => { t.needsUpdate = true; if (video.paused) wake() })
      return {
        texture: t,
        get busy() { return video.seeking },
        /** Be at `s` seconds, and running at `rate` if the film is. */
        at(s, rate) {
          const to = clamp_(s, 0, video.duration - 0.05), off = Math.abs(video.currentTime - to)
          if (rate && !refused && to === s) {
            video.playbackRate = rate
            if (video.paused) { if (off > 0.1) video.currentTime = to; video.play().catch(() => { refused = true }) } else if (off > 0.3) video.currentTime = to
          } else {
            if (!video.paused) video.pause()
            if (off > 0.05 && !video.seeking) video.currentTime = to
          }
          if (video.currentTime !== shown && video.readyState > 1) { shown = video.currentTime; t.needsUpdate = true }
        },
        rest() { if (!video.paused) video.pause() },
      }
    },
    /** Build every shader before the film needs it. */
    async prepare() {
      const seen = [paper.mesh, wall.mesh, ...solids.map((s) => s.mesh)].map((m) => [m, m.visible])
      for (const [m] of seen) m.visible = true
      await renderer.compileAsync(world, camera)
      for (const c of casters) c.mesh.material = c.depth
      await renderer.compileAsync(world, sunCamera)
      for (const c of casters) c.mesh.material = c.material
      await renderer.compileAsync(floorScene, camera)
      // One lit frame, so the sun's own view exists before anything asks for it.
      uniforms.uShade.value = 1
      this.render()
      for (const [m, v] of seen) m.visible = v
    },
    resize(w, h, ratio) {
      Object.assign(size, { w, h, ratio })
      renderer.setPixelRatio(ratio)
      renderer.setSize(w, h, false)
      const s = Math.min(1, Math.sqrt(9e5 / (w * h)) / ratio) // shadows are soft: they don't need every pixel
      floorMask.setSize(Math.round(w * ratio * s), Math.round(h * ratio * s))
      floor.material.uniforms.uSize.value.set(Math.round(w * ratio), Math.round(h * ratio))
      camera.aspect = w / h
    },
    /** The sun's bearing and height, in degrees; 0 is behind the viewer's right shoulder, turning clockwise from above. */
    sun(bearing, height) {
      const b = bearing * Math.PI / 180, e = height * Math.PI / 180
      uniforms.uSun.value.set(Math.sin(b) * Math.cos(e), Math.sin(e), Math.cos(b) * Math.cos(e))
    },
    /** Where a point of the room falls on the page, in CSS pixels. */
    project(x, y, z) {
      camera.updateProjectionMatrix(); camera.updateMatrixWorld()
      const p = new Vector3(x, y, z).project(camera)
      return { x: (p.x * 0.5 + 0.5) * size.w, y: (0.5 - p.y * 0.5) * size.h, z: p.z }
    },
    render() {
      camera.updateProjectionMatrix(); camera.updateMatrixWorld()
      uniforms.uView.value.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
      uniforms.uEye.value.copy(camera.position)
      const lit = uniforms.uShade.value > 0.001
      if (lit) {
        // The sun's own view, for shadows that fall on the slabs.
        const sun = uniforms.uSun.value
        sunCamera.position.copy(sun).multiplyScalar(16).add(focus); sunCamera.lookAt(focus); sunCamera.updateMatrixWorld(); sunCamera.updateProjectionMatrix()
        uniforms.uSunView.value.multiplyMatrices(sunCamera.projectionMatrix, sunCamera.matrixWorldInverse)
        const showing = wall.mesh.visible
        wall.mesh.visible = false; floor.visible = false
        for (const c of casters) c.mesh.material = c.depth
        renderer.setRenderTarget(sunMap); renderer.clear(); renderer.render(world, sunCamera)
        for (const c of casters) c.mesh.material = c.material
        wall.mesh.visible = showing; floor.visible = true
        // The same slabs' shadows on the floor.
        floorLight.begin(sun, uniforms.uSoft.value)
        for (const s of slabs) {
          if (!s.mesh.visible) continue
          s.place.decompose(pos, q, scale)
          ax.set(s.size.x / 2 * scale.x, 0, 0).applyQuaternion(q); ay.set(0, s.size.y / 2 * scale.y, 0).applyQuaternion(q); az.set(0, 0, s.size.z / 2 * scale.z).applyQuaternion(q)
          floorLight.add(pos, ax, ay, az, 1, true, s.radius * scale.x)
        }
        if (caret.mesh.visible) {
          // The caret is one shadow while it is straight, and a chain of short ones while it bows.
          caret.place.decompose(pos, q, scale)
          const g = caret.thick.y, parts = Math.abs(caret.bend.x) > 0.002 ? 14 : 1, a = v(), b = v(), dir = v(), r = uniforms.uSoft.value / sun.y
          for (let i = 0; i < parts; i++) {
            const u0 = i / parts, u1 = (i + 1) / parts
            caret.spine(u0, a, dir); caret.spine(u1, b, dir); dir.subVectors(b, a).normalize()
            // Neighbours reach into each other by as much as their edges blur, so the chain has no gaps.
            const reach = parts === 1 ? 0 : 0.02 + Math.max(0, (a.y + b.y) / 2) * r * 1.1
            if (i > 0) a.addScaledVector(dir, -reach); if (i < parts - 1) b.addScaledVector(dir, reach)
            const long = a.distanceTo(b) / 2
            end.addVectors(a, b).multiplyScalar(0.5)
            ay.copy(dir); az.set(caret.bend.z, 0, caret.bend.w); ax.crossVectors(ay, az)
            if (parts === 1 || ax.lengthSq() < 1e-6) { ax.set(1, 0, 0); az.set(0, 0, 1) } else {
              // Across the bend it keeps its own faces.
              ax.set(1, 0, 0).addScaledVector(dir, -dir.x).normalize(); az.crossVectors(ax, dir).normalize()
            }
            end.multiply(scale).applyQuaternion(q).add(pos)
            floorLight.add(end, ay.multiplyScalar(long).multiply(scale).applyQuaternion(q), ax.multiplyScalar(CARET.width / 2 * g).multiply(scale).applyQuaternion(q), az.multiplyScalar(CARET.depth / 2 * g).multiply(scale).applyQuaternion(q), 1)
          }
        }
        paper.shade(floorLight)
        floorLight.end()
        renderer.setClearColor(0xffffff, 1)
        renderer.setRenderTarget(floorMask); renderer.clear(); renderer.render(floorScene, camera)
      }
      renderer.setRenderTarget(null); renderer.clear(); renderer.render(world, camera)
    },
    dispose() { renderer.dispose(); sunMap.dispose(); floorMask.dispose() },
  }
}
