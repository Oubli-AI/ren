import { contextBridge, ipcRenderer } from 'electron'

export interface TakeoverBreadcrumb {
  url: string
  title: string
  at: number
}

export interface TakeoverStatePayload {
  success?: boolean
  active: boolean
  url: string
  title: string
  breadcrumbs: TakeoverBreadcrumb[]
}

const electronAPI = {
  minimizeWindow: () => ipcRenderer.send('window-minimize'),
  maximizeWindow: () => ipcRenderer.send('window-maximize'),
  closeWindow: () => ipcRenderer.send('window-close'),

  getTheme: () => ipcRenderer.invoke('get-theme'),
  setTheme: (theme: 'light' | 'dark' | 'glass' | 'system') =>
    ipcRenderer.invoke('set-theme', theme),

  defaultBrowser: {
    get: (): Promise<boolean> => ipcRenderer.invoke('default-browser:get'),
    set: (): Promise<boolean> => ipcRenderer.invoke('default-browser:set'),
  },

  onDeepLink: (callback: (url: string) => void) => {
    const handler = (_: unknown, url: string) => callback(url)
    ipcRenderer.on('deep-link', handler)
    return () => ipcRenderer.removeListener('deep-link', handler)
  },

  // The shortcut's prompt window (Option+Space): `send` hands the prompt to the main window's Agent Panel.
  quickAgent: {
    send: (request: unknown): Promise<void> => ipcRenderer.invoke('quick-agent:send', request),
    hide: () => ipcRenderer.send('quick-agent:hide'),
    onShown: (callback: () => void) => {
      const handler = () => callback()
      ipcRenderer.on('quick-agent:shown', handler)
      return () => ipcRenderer.removeListener('quick-agent:shown', handler)
    },
    onSend: (callback: (request: unknown) => void) => {
      const handler = (_: unknown, request: unknown) => callback(request)
      ipcRenderer.on('quick-agent:send', handler)
      return () => ipcRenderer.removeListener('quick-agent:send', handler)
    },
  },

  // Supabase OAuth: a loopback redirect URL for signInWithOAuth. The provider page opens as a Ron tab.
  auth: {
    oauthRedirect: (): Promise<string> => ipcRenderer.invoke('auth:oauth-redirect'),
  },

  screenShare: {
    onChoose: (callback: (request: unknown) => void) => {
      const handler = (_: unknown, request: unknown) => callback(request)
      ipcRenderer.on('screen-share:choose', handler)
      return () => ipcRenderer.removeListener('screen-share:choose', handler)
    },
    choose: (requestId: string, sourceId: string | null) => ipcRenderer.send('screen-share:chosen', requestId, sourceId),
  },

  // The ElevenLabs agents' browser_* client tools, run on this window's tabs.
  agentBrowser: {
    run: (name: string, parameters: unknown): Promise<string> => ipcRenderer.invoke('agent-browser:run', name, parameters),
  },

  // Keeps the computer from sleeping while a voice conversation is on.
  voiceAwake: (on: boolean): void => ipcRenderer.send('voice:awake', on),

  media: {
    ensureAccess: (kind: 'microphone' | 'camera'): Promise<{ status: string; granted: boolean }> =>
      ipcRenderer.invoke('media:ensure-access', kind),
    openSettings: (kind: 'microphone' | 'camera'): Promise<boolean> =>
      ipcRenderer.invoke('media:open-settings', kind),
  },

  browser: {
    navigate: (url: string) => ipcRenderer.invoke('browser:navigate', url),
    search: (query: string, level?: string) => ipcRenderer.invoke('browser:search', query, level),
    goBack: () => ipcRenderer.invoke('browser:go-back'),
    goForward: () => ipcRenderer.invoke('browser:go-forward'),
    reload: () => ipcRenderer.invoke('browser:reload'),
    getUrl: () => ipcRenderer.invoke('browser:get-url'),
    screenshot: (options?: { maxEdge?: number; quality?: number }) => ipcRenderer.invoke('browser:screenshot', options),
    screenshotBytes: (options?: { maxEdge?: number; quality?: number }) =>
      ipcRenderer.invoke('browser:screenshot-bytes', options) as Promise<Uint8Array>,
    startFrameStream: (options?: { maxEdge?: number; quality?: number; minIntervalMs?: number }) =>
      ipcRenderer.send('browser:frame-stream-start', options),
    stopFrameStream: () => ipcRenderer.send('browser:frame-stream-stop'),
    onFrame: (callback: (dataUrl: string) => void) => {
      const handler = (_: unknown, dataUrl: string) => callback(dataUrl)
      ipcRenderer.on('browser:frame', handler)
      return () => ipcRenderer.removeListener('browser:frame', handler)
    },
    preconnect: (url: string) => ipcRenderer.send('browser:preconnect', url),
    cacheStats: (): Promise<{ httpCacheBytes: number } | null> => ipcRenderer.invoke('browser:cache-stats'),
    clearCodeCache: (): Promise<boolean> => ipcRenderer.invoke('browser:clear-code-cache'),
    canGoBack: () => ipcRenderer.invoke('browser:can-go-back'),
    canGoForward: () => ipcRenderer.invoke('browser:can-go-forward'),
    setPanelOpen: (isOpen: boolean) => ipcRenderer.send('browser:set-panel-open', isOpen),
    setSideInset: (width: number) => ipcRenderer.send('browser:set-side-inset', width),
    setShellMounted: (mounted: boolean) => ipcRenderer.invoke('browser:set-shell-mounted', mounted),
    setAgentCursor: (point: { x: number; y: number } | null) => ipcRenderer.send('browser:set-agent-cursor', point),
    setTakeover: (active: boolean): Promise<TakeoverStatePayload> =>
      ipcRenderer.invoke('browser:set-takeover', active),
    getTakeover: (): Promise<TakeoverStatePayload> =>
      ipcRenderer.invoke('browser:get-takeover'),
    onTakeoverChanged: (callback: (state: TakeoverStatePayload) => void) => {
      const handler = (_: unknown, state: TakeoverStatePayload) => callback(state)
      ipcRenderer.on('browser:takeover-changed', handler)
      return () => ipcRenderer.removeListener('browser:takeover-changed', handler)
    },
    setDrawerHeight: (height: number) => ipcRenderer.send('browser:set-drawer-height', height),
    setChromeHeight: (height: number) => ipcRenderer.send('browser:set-chrome-height', height),
    setSidebarWidth: (width: number) => ipcRenderer.send('browser:set-sidebar-width', width),
    onChromeShortcut: (callback: (data: { shortcut: 'ask-ron' | 'search' | 'toggle-sidebar' | 'focus-url' | 'new-tab'; selectionText?: string; sourceUrl?: string }) => void) => {
      const handler = (_: unknown, data: { shortcut: 'ask-ron' | 'search' | 'toggle-sidebar' | 'focus-url'; selectionText?: string; sourceUrl?: string }) => callback(data)
      ipcRenderer.on('chrome:shortcut', handler)
      return () => ipcRenderer.removeListener('chrome:shortcut', handler)
    },
    setInterestMenu: (payload: unknown) => ipcRenderer.send('interests:set-menu', payload),
    setInterestInset: (width: number) => ipcRenderer.send('interests:set-inset', width),
    onInterestAction: (callback: (action: unknown) => void) => {
      const handler = (_: unknown, action: unknown) => callback(action)
      ipcRenderer.on('interests:action', handler)
      return () => ipcRenderer.removeListener('interests:action', handler)
    },
    // "Add to Ron context" from a page's context menu (selection, link, image, video, page, screenshot).
    onContextAdd: (callback: (payload: unknown) => void) => {
      const handler = (_: unknown, payload: unknown) => callback(payload)
      ipcRenderer.on('context:add', handler)
      return () => ipcRenderer.removeListener('context:add', handler)
    },
    // Native repair surface (electron/repair-surface.ts): the shell mirrors the current
    // investigation in; the surface's decisions come back here and the shell calls the API.
    setRepairSurface: (state: unknown) => ipcRenderer.send('repair-surface:update', state),
    onRepairAction: (callback: (action: unknown) => void) => {
      const handler = (_: unknown, action: unknown) => callback(action)
      ipcRenderer.on('repair-surface:action', handler)
      return () => ipcRenderer.removeListener('repair-surface:action', handler)
    },
    // Native ContextSurface (electron/context-surface.ts): persistent full-shell Context Widget
    // bridged directly renderer-to-renderer via MessageChannelMain (main sees only `{ layout }`).
    setContextSurface: (state: unknown) => {
      lastSurfaceState = state
      for (const port of surfacePorts.values()) {
        port.postMessage({ kind: 'state', state })
      }
      if (state && typeof state === 'object' && 'layout' in state) {
        ipcRenderer.send('context-surface:update', { layout: (state as { layout: unknown }).layout })
      }
    },
    replyContextSurfaceAction: (requestId: string, result: unknown) => {
      const send = pendingSurfaceReplies.get(requestId)
      if (!send) return
      pendingSurfaceReplies.delete(requestId)
      send(result)
    },
    onContextSurfaceAction: (callback: (envelope: { requestId: string; payload: unknown }) => void) => {
      ctxActionCbs.add(callback)
      return () => { ctxActionCbs.delete(callback) }
    },
    onContextSurfaceSendToIssue: (callback: (envelope: { requestId: string; payload: unknown }) => void) => {
      ctxIssueCbs.add(callback)
      return () => { ctxIssueCbs.delete(callback) }
    },
    onContextSurfaceOpenSignIn: (callback: () => void) => {
      const handler = () => callback()
      ipcRenderer.on('context-surface:open-sign-in', handler)
      return () => ipcRenderer.removeListener('context-surface:open-sign-in', handler)
    },

    onUrlChanged: (callback: (url: string) => void) => {
      const handler = (_: unknown, url: string) => callback(url)
      ipcRenderer.on('browser:url-changed', handler)
      return () => ipcRenderer.removeListener('browser:url-changed', handler)
    },

    onNavigationComplete: (callback: (url: string) => void) => {
      const handler = (_: unknown, url: string) => callback(url)
      ipcRenderer.on('browser:navigation-complete', handler)
      return () => ipcRenderer.removeListener('browser:navigation-complete', handler)
    },

    onNavigationError: (callback: (error: { errorCode: number; errorDescription: string; url: string }) => void) => {
      const handler = (_: unknown, error: { errorCode: number; errorDescription: string; url: string }) => callback(error)
      ipcRenderer.on('browser:navigation-error', handler)
      return () => ipcRenderer.removeListener('browser:navigation-error', handler)
    },

    onExternalMode: (callback: (isExternal: boolean) => void) => {
      const handler = (_: unknown, isExternal: boolean) => callback(isExternal)
      ipcRenderer.on('browser:external-mode', handler)
      return () => ipcRenderer.removeListener('browser:external-mode', handler)
    },

    onAskRon: (callback: (data: { selectionText: string; sourceUrl: string; x?: number; y?: number; mode?: 'text' | 'voice' }) => void) => {
      const handler = (_: unknown, data: { selectionText: string; sourceUrl: string; x?: number; y?: number; mode?: 'text' | 'voice' }) => callback(data)
      ipcRenderer.on('agent:ask-ron', handler)
      return () => ipcRenderer.removeListener('agent:ask-ron', handler)
    },
    getPanelContext: () => ipcRenderer.invoke('browser:get-panel-context'),
    setPanelMode: (mode: 'narrow' | 'wide' | 'fullscreen') => ipcRenderer.invoke('browser:set-panel-mode', mode),
    onPanelModeChanged: (callback: (data: { mode: 'narrow' | 'wide' | 'fullscreen'; width: number }) => void) => {
      const handler = (_: unknown, data: { mode: 'narrow' | 'wide' | 'fullscreen'; width: number }) => callback(data)
      ipcRenderer.on('browser:panel-mode-changed', handler)
      return () => ipcRenderer.removeListener('browser:panel-mode-changed', handler)
    },
  },

  onUrlChanged: (callback: (url: string) => void) => {
    const handler = (_: unknown, url: string) => callback(url)
    ipcRenderer.on('browser:url-changed', handler)
    return () => ipcRenderer.removeListener('browser:url-changed', handler)
  },
  onNavigationComplete: (callback: (url: string) => void) => {
    const handler = (_: unknown, url: string) => callback(url)
    ipcRenderer.on('browser:navigation-complete', handler)
    return () => ipcRenderer.removeListener('browser:navigation-complete', handler)
  },
  onNavigationError: (callback: (error: { errorCode: number; errorDescription: string; url: string }) => void) => {
    const handler = (_: unknown, error: { errorCode: number; errorDescription: string; url: string }) => callback(error)
    ipcRenderer.on('browser:navigation-error', handler)
    return () => ipcRenderer.removeListener('browser:navigation-error', handler)
  },

  tabs: {
    create: (url?: string, clientTabId?: string) => ipcRenderer.invoke('create-tab', url, clientTabId),
    close: (tabId: string) => ipcRenderer.invoke('close-tab', tabId),
    switch: (tabId: string) => ipcRenderer.invoke('switch-tab', tabId),
    list: () => ipcRenderer.invoke('tabs:list'),
    split: (tabId: string, zone: string, source?: 'strip' | 'pane') =>
      ipcRenderer.invoke('tabs:split', tabId, zone, source),
    unsplit: (tabId?: string, all?: boolean) => ipcRenderer.invoke('tabs:unsplit', tabId, all),
    getSplit: () => ipcRenderer.invoke('tabs:get-split'),
    onSplitUpdated: (callback: (split: unknown) => void) => {
      const handler = (_: unknown, split: unknown) => callback(split)
      ipcRenderer.on('tabs:split-updated', handler)
      return () => ipcRenderer.removeListener('tabs:split-updated', handler)
    },
    navigateTab: (tabId: string, url: string) => ipcRenderer.invoke('tabs:navigate', tabId, url),
    previewSplitDrop: (zone: string | null) => ipcRenderer.send('tabs:preview-split-drop', zone),
    watchAgent: (tabId: string | null) => ipcRenderer.invoke('tabs:watch-agent', tabId) as Promise<boolean>,
    getContext: (tabId: string) => ipcRenderer.invoke('tabs:get-context', tabId) as Promise<{ success: boolean; context?: unknown; error?: string }>,
    onUpdated: (callback: (tabs: unknown[]) => void) => {
      const handler = (_: unknown, tabs: unknown[]) => callback(tabs)
      ipcRenderer.on('tabs:updated', handler)
      return () => ipcRenderer.removeListener('tabs:updated', handler)
    },
  },

  navigation: {
    navigate: (url: string) => ipcRenderer.invoke('browser:navigate', url),
    goBack: () => ipcRenderer.invoke('browser:go-back'),
    goForward: () => ipcRenderer.invoke('browser:go-forward'),
    reload: () => ipcRenderer.invoke('browser:reload'),
  },

  mcpApps: {
    sandboxOrigin: (): Promise<string> => ipcRenderer.invoke('mcp-apps:sandbox-origin'),
  },

  secrets: {
    get: (key: string): Promise<string | null> => ipcRenderer.invoke('secrets:get', key),
    set: (key: string, value: string): Promise<boolean> => ipcRenderer.invoke('secrets:set', key, value),
    remove: (key: string): Promise<boolean> => ipcRenderer.invoke('secrets:remove', key),
  },

  perf: {
    snapshot: () => ipcRenderer.invoke('perf:snapshot'),
    trace: (action: 'start' | 'stop'): Promise<string | null> => ipcRenderer.invoke('perf:trace', action),
  },
}

const surfacePorts = new Map<string, MessagePort>()
let lastSurfaceState: unknown = null
let surfaceReplySeq = 0
const pendingSurfaceReplies = new Map<string, (result: unknown) => void>()
const ctxActionCbs = new Set<(envelope: { requestId: string; payload: unknown }) => void>()
const ctxIssueCbs = new Set<(envelope: { requestId: string; payload: unknown }) => void>()

ipcRenderer.on('context-surface:port', (event, meta: { surface?: string }) => {
  const port = event.ports[0]
  const surface = meta?.surface
  if (!port || !surface) return
  surfacePorts.get(surface)?.close()
  surfacePorts.set(surface, port)
  port.onmessage = ({ data }: MessageEvent) => {
    if (data?.kind !== 'action' && data?.kind !== 'send-to-issue') return
    const requestId = `port-${++surfaceReplySeq}`
    pendingSurfaceReplies.set(requestId, (result: unknown) => {
      port.postMessage({ kind: 'reply', id: data.id, result })
    })
    const cbs = data.kind === 'action' ? ctxActionCbs : ctxIssueCbs
    if (cbs.size === 0) {
      pendingSurfaceReplies.delete(requestId)
      port.postMessage({ kind: 'reply', id: data.id, result: null })
      return
    }
    for (const cb of cbs) cb({ requestId, payload: data.payload })
  }
  port.start()
  if (lastSurfaceState !== null) {
    port.postMessage({ kind: 'state', state: lastSurfaceState })
  }
})

if (process.contextIsolated) {
  try {
    contextBridge.exposeInMainWorld('electron', electronAPI)
  } catch (error) {
    console.error(error)
  }
} else {
  // @ts-ignore
  window.electron = electronAPI
}

export type ElectronAPI = typeof electronAPI

