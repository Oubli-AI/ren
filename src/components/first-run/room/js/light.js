/* What every surface in the white room shares: its colours, the sun, the sky, and the light the floor throws back up. */
import { DynamicDrawUsage, InstancedBufferAttribute } from '../vendor/three.js'

export const COMMON = /* glsl */ `
precision highp float;
precision highp sampler2DShadow;
const vec3 PAPER = vec3(250., 249., 247.) / 255.;
vec3 lin(vec3 c) { return mix(c / 12.92, pow((c + .055) / 1.055, vec3(2.4)), step(.04045, c)); }
vec3 srgb(vec3 c) { c = clamp(c, 0., 1.); return mix(c * 12.92, 1.055 * pow(c, vec3(1. / 2.4)) - .055, step(.0031308, c)); }
float grain(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
// What the sun and the sky each give a surface; together they leave sunlit paper exactly its own colour.
const vec3 SKY = vec3(.500, .508, .528);
`

export const LIT = /* glsl */ `
uniform vec3 uSun;
uniform vec3 uEye;
uniform float uShade;      // 0: a flat page, 1: full daylight
uniform vec3 uWarm;        // what the hour does to the light: white at noon, honey at four
uniform sampler2DShadow uSunMap;
uniform mat4 uSunView;
uniform float uSunTexel;
float sunlight(vec3 p, vec3 n, vec2 px) {
  vec4 q = uSunView * vec4(p + n * .012, 1.);
  vec3 c = q.xyz / q.w * .5 + .5;
  if (c.x < 0. || c.x > 1. || c.y < 0. || c.y > 1.) return 1.;
  float a = grain(px) * 6.2831853, s = 0.;
  for (int i = 0; i < 9; i++) {
    float r = sqrt((float(i) + .5) / 9.) * uSunTexel * 3.2;
    s += texture(uSunMap, vec3(c.xy + r * vec2(cos(a), sin(a)), c.z - .0012));
    a += 2.3999632;
  }
  return s / 9.;
}
// Light on a face: sun, sky, and what the white floor throws back up.
vec3 light(vec3 n, float sun, float ao, float y) {
  float up = n.y * .5 + .5;
  vec3 sky = SKY * mix(.8, 1., up) * ao;
  vec3 floorGlow = vec3(.36, .354, .342) * (1. - up) * mix(.6, 1., exp(-max(y, 0.) * .45)) * ao;
  vec3 key = (vec3(1.) - SKY) * max(dot(n, uSun), 0.) / max(uSun.y, .3) * .94 * sun;
  return (sky + floorGlow + key) * uWarm;
}
`

/** A value each copy of a thing has of its own. */
export const instanced = (g, name, size, count) => {
  const a = new InstancedBufferAttribute(new Float32Array(size * count), size)
  a.setUsage(DynamicDrawUsage)
  g.setAttribute(name, a)
  return a
}
