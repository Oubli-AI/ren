/**
 * Preload of the screen access helper (`screen-access-surface.ts`): the page can only start dragging Ren's app and
 * close itself.
 */
import { contextBridge, ipcRenderer } from 'electron'

const api = {
  /** Hands the drag the page started to macOS, carrying Ren's app bundle. */
  drag: () => ipcRenderer.send('screen-access:drag'),
  close: () => ipcRenderer.send('screen-access:close'),
}

contextBridge.exposeInMainWorld('screenAccess', api)

export type ScreenAccessAPI = typeof api
