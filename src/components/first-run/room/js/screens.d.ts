/** The types of the website's own `screens.js` (unchanged, see ../SOURCE.txt): what is on the laptop at any moment of the film. */
import type { Texture } from 'three'
import type { Stage } from './stage.js'
export function createScreens(stage: Stage, pictures: Readonly<Record<string, Texture>>, clips: Readonly<Record<string, never>>): { works(t: number): void }
