/** The types of the website's own `stage.js` (unchanged, see ../SOURCE.txt): what `createStage` gives, as far as the opening uses it. */
import type { Matrix4, PerspectiveCamera, Texture, Vector2, Vector3, Vector4 } from 'three'

export const CARET: { readonly width: number; readonly height: number; readonly depth: number }

export interface Uniform<T> { value: T }
export interface Solid { mesh: { visible: boolean }; place: Matrix4; size: Vector3 }
export interface Caret extends Solid { bend: Vector4; thick: Vector2 }
export interface Screen extends Solid {
  pane: { x: number; y: number; w: number; h: number }
  across: readonly [number, number]
  uniforms: { uPicture: Uniform<Texture>; uAcross: Uniform<Vector2> }
}
export interface Lid extends Screen { uniforms: Screen['uniforms'] & { uDim: Uniform<number> } }
export type Deck = Solid
export interface Stage {
  camera: PerspectiveCamera
  caret: Caret
  lid: Lid
  deck: Deck
  phone: Screen
  tablet: Screen
  paper: { mesh: { visible: boolean } }
  wall: { mesh: { visible: boolean } }
  uniforms: { uShade: Uniform<number>; uSoft: Uniform<number>; uWarm: Uniform<Vector3> }
  size: { w: number; h: number; ratio: number }
  focus: Vector3
  blank: Texture
  picture(url: string, width?: number): Promise<Texture>
  prepare(): Promise<void>
  resize(w: number, h: number, ratio: number): void
  sun(bearing: number, height: number): void
  project(x: number, y: number, z: number): { x: number; y: number; z: number }
  render(): void
  dispose(): void
}
export function createStage(canvas: HTMLCanvasElement, files: { paper: string }): Promise<Stage>
