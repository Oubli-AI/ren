/** The types of the website's own `choreo.js` (unchanged, see ../SOURCE.txt): the curves the opening uses. */
export function clamp(x: number, a?: number, b?: number): number
export function ramp(t: number, a: number, b: number): number
export function smooth(x: number): number
export function mix(a: number, b: number, x: number): number
export function settle(x: number): number
export function cubicIn(x: number): number
export function cubicInOut(x: number): number
export function spring(s: number, f?: number, d?: number): number
