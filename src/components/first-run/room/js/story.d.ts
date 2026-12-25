/** The types of the website's own `story.js` (unchanged, see ../SOURCE.txt), as far as the opening uses it. */
export interface Written { readonly events: readonly (readonly [number, string])[]; readonly marks: Readonly<Record<string, number>>; readonly end: number }
export const BLINK: number
/** When each part of the film starts. The opening uses `write`, `keep` and `flood`. */
export const AT: { readonly write: number; readonly keep: number; readonly flood: number } & Readonly<Record<string, number>>
/** When each scene of the day starts, in the film's own clock. */
export const S: Readonly<Record<'context' | 'voice' | 'people' | 'approve' | 'calendar' | 'execute' | 'documents' | 'squad' | 'idea' | 'build' | 'vibe' | 'mom' | 'tie' | 'go' | 'route' | 'four' | 'pitch' | 'news' | 'pizza' | 'library' | 'last', number>>
/** The moments something is pressed, said, sent or answered. */
export const at: Readonly<Record<'voice' | 'approve' | 'approved' | 'calendar' | 'day', number>> & Readonly<Record<string, number>>
/** The time and what Oubli is doing, a line at a time: a line with an empty time is a note, and one with none hides the pill. */
export const LOG: readonly (readonly [number, string | null, string?, number?])[]
export const LINES: { readonly open: Written; readonly keep: Written } & Readonly<Record<string, Written>>
/** What a written line says at `t`, and whether its caret is lit. */
export function reading(line: Written, t: number): { text: string; on: boolean }
/** What crosses from one device to the other: when it leaves, when it arrives, which way, and what it carries. */
export const PULSES: readonly (readonly [number, number, 'laptop' | 'phone', string])[]
