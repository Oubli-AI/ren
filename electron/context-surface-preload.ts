/**
 * Preload of the native ContextSurface (`widgetView` and `discoveryView` WebContentsViews).
 *
 * Caches the latest `context-surface:state` snapshot immediately at preload initialization
 * and sends `context-surface:ready` on subscription so zero state frames are ever lost if
 * `did-finish-load` fires before React's `useEffect` mounts.
 */
import { contextBridge, ipcRenderer } from 'electron'

export type ContextSurfaceKind = 'widget' | 'discovery'

export interface ContextSurfaceMetrics {
  pillWidth?: number | undefined
  noticeHeight?: number | undefined
  orbHovered?: boolean | undefined
}

let hasLatestState = false
let latestState: unknown = null
const listeners = new Set<(state: unknown) => void>()
let shellPort: MessagePort | null = null
let rpcSeq = 0
const pendingRpc = new Map<number, (result: unknown) => void>()

function clearPendingRpc(): void {
  for (const [, resolve] of pendingRpc) resolve(null)
  pendingRpc.clear()
}

ipcRenderer.on('context-surface:port', (event) => {
  shellPort?.close()
  clearPendingRpc()
  const port = event.ports[0] ?? null
  shellPort = port
  if (!port) return
  port.onmessage = ({ data }: MessageEvent) => {
    if (data?.kind === 'state') {
      hasLatestState = true
      latestState = data.state
      for (const listener of listeners) listener(data.state)
    } else if (data?.kind === 'reply') {
      pendingRpc.get(data.id)?.(data.result)
      pendingRpc.delete(data.id)
    }
  }
  port.start()
})

function rpc(kind: 'action' | 'send-to-issue', payload: unknown): Promise<unknown> {
  if (!shellPort) return Promise.resolve(kind === 'send-to-issue' ? { error: 'Context bridge not connected.' } : null)
  if (kind === 'action' && payload && typeof payload === 'object') {
    const type = (payload as { type?: unknown }).type
    if (type === 'panel:open' || type === 'panel:send' || type === 'ask-ron-items') {
      ipcRenderer.send('context-surface:focus-panel')
    }
  }
  return new Promise((resolve) => {
    const id = ++rpcSeq
    pendingRpc.set(id, resolve)
    shellPort!.postMessage({ kind, id, payload })
  })
}

const api = {
  onState: (callback: (state: unknown) => void) => {
    listeners.add(callback)
    if (hasLatestState) {
      callback(latestState)
    }
    return () => {
      listeners.delete(callback)
    }
  },
  dispatch: (action: unknown): Promise<unknown> => rpc('action', action),
  sendToIssue: (payload: unknown): Promise<{ message?: string; error?: string }> =>
    rpc('send-to-issue', payload) as Promise<{ message?: string; error?: string }>,
  triggerGesture: (kind: 'upload' | 'record'): void => {
    ipcRenderer.send('context-surface:gesture', kind)
  },
  reportMetrics: (metrics: ContextSurfaceMetrics): void => {
    ipcRenderer.send('context-surface:metrics', metrics)
  },
  dragStart: (surface: ContextSurfaceKind): void => {
    ipcRenderer.send('context-surface:drag-start', surface)
  },
  dragMove: (surface: ContextSurfaceKind): void => {
    ipcRenderer.send('context-surface:drag-move', surface)
  },
  dragEnd: (surface: ContextSurfaceKind): void => {
    ipcRenderer.send('context-surface:drag-end', surface)
  },
  openSignIn: (): void => {
    ipcRenderer.send('context-surface:open-sign-in')
  },
}

contextBridge.exposeInMainWorld('contextSurface', api)

export type ContextSurfaceAPI = typeof api
