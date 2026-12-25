/** The types of the website's own `people.js` (unchanged, see ../SOURCE.txt): the family, who step up as they are named. */
export type Put = (el: HTMLElement, name: 'visibility' | 'transform', value: string) => void
/** `box` is the cast's markup (../cast.html). The result draws them at `t` on a `W` x `H` page. */
export function createCast(box: Element, put: Put): (t: number, W: number, H: number, tall: boolean) => void
