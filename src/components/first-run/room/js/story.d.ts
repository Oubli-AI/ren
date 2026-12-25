/** The types of the website's own `story.js` (unchanged, see ../SOURCE.txt), as far as the family's opening uses it. */
export interface Written { readonly events: readonly (readonly [number, string])[]; readonly marks: Readonly<Record<string, number>>; readonly end: number }
export const BLINK: number
/** When each part of the film starts. The opening uses `write`, `keep` and `flood`. */
export const AT: { readonly write: number; readonly keep: number; readonly flood: number } & Readonly<Record<string, number>>
export const LINES: { readonly open: Written; readonly keep: Written } & Readonly<Record<string, Written>>
/** What a written line says at `t`, and whether its caret is lit. */
export function reading(line: Written, t: number): { text: string; on: boolean }
