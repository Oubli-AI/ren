/** The types of the website's own `phone.js` (unchanged, see ../SOURCE.txt): Oubli's voice screen, told by the film's clock what to be. */
export interface Phone { el: HTMLElement; draw(t: number, height?: number): void; wake(): Promise<void> }
export function createPhone(options?: { calm?: boolean }): Phone
